#!/usr/bin/env python3
"""3D model steps, driven by the "model" section of modules/<name>/module.json.

  can        extract the shielding can from the vendor STEP assembly, moved from
             the vendor frame into the KiCad 3D frame (a quarter turn about Z
             followed by the module's vendor.translate)
  plain-can  write a plain shielding can, a block with rounded vertical and top
             edges, from model.plain_can
  assemble   build the module STEP: XCAF-coloured PCB box, shielding can, a
             rounded-rectangle label plate, and one face per filled label path.
  step-edit  write the STEP named by the module's reuse.model with the straight
             wall of one coloured part stretched along Z and, with --label, a
             label plate and its faces on top
  parametric write a STEP of the coloured shapes listed in the module's
             model.parts, plus those of one model.variants entry; a part with "step" is
             a fetched STEP placed at "at", a part with "file" is a STEP in the module
             directory whose named, coloured solids are copied unchanged. Each entry of
             model.labels is a label plate with the faces of the SVG given with --label
  register   write the module's model.base.file from a source STEP in another frame:
             a turn about Z and a translation, with each solid named and coloured

Usage:
  python tools/model.py can --module modules/9704 --vendor VENDOR.step --out can.step
  python tools/model.py plain-can --module modules/9704 --out can.step
  python tools/model.py assemble --module modules/9704 --label LABEL.svg --can CAN.step --out OUT.step
  python tools/model.py step-edit --module modules/9604 [--lib out] [--label LABEL.svg] --out OUT.step
  python tools/model.py parametric --module modules/9603N [--variant NAME] [--label NAME=LABEL.svg ...] --out OUT.step
  python tools/model.py register --module modules/9603N --source SOURCE.step --out modules/9603N/base.step
"""

import argparse
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

from OCP.BRep import BRep_Builder
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_GTransform, BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_MakeSolid, BRepBuilderAPI_MakeWire, BRepBuilderAPI_Sewing,
    BRepBuilderAPI_Transform,
)
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCP.BRepGProp import BRepGProp
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.BRepPrimAPI import (
    BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCone, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism, BRepPrimAPI_MakeRevol,
)
from OCP.Bnd import Bnd_Box
from OCP.GC import GC_MakeArcOfCircle
from OCP.GProp import GProp_GProps
from OCP.Geom import Geom_BezierCurve
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
from OCP.Interface import Interface_Static
from OCP.Message import Message, Message_Gravity
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB, Quantity_TOC_sRGB
from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.TColgp import TColgp_Array1OfPnt
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_SHELL, TopAbs_SOLID
from OCP.TopExp import TopExp, TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopTools import TopTools_IndexedMapOfShape
from OCP.TopoDS import TopoDS, TopoDS_Compound
from OCP.XCAFDoc import XCAFDoc_ColorTool, XCAFDoc_ColorType, XCAFDoc_DocumentTool, XCAFDoc_ShapeTool
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_GTrsf, gp_Mat, gp_Pln, gp_Pnt, gp_Trsf, gp_Vec, gp_XYZ
from shapely.geometry import Polygon

from kicad import LIB, load_module, upstream_path


# ----------------------------------------------------------------------
# Shielding can
# ----------------------------------------------------------------------

SIZE_TOL = 0.05


def die(msg):
    sys.exit(f"model: {msg}")


def load_model_spec(module_dir, kind="vendor-step+label"):
    with open(os.path.join(module_dir, "module.json")) as f:
        spec = json.load(f).get("model")
    if spec is None or spec.get("kind") != kind:
        die(f"{module_dir} has no {kind} model")
    return spec


def label_name(label):
    name = TDataStd_Name()
    if label.FindAttribute(TDataStd_Name.GetID_s(), name):
        return name.Get().ToExtString()
    return ""


def components(label):
    """Yield (referred label, location relative to `label`) per component."""
    seq = TDF_LabelSequence()
    XCAFDoc_ShapeTool.GetComponents_s(label, seq)
    for i in range(1, seq.Length() + 1):
        comp = seq.Value(i)
        ref = TDF_Label()
        if not XCAFDoc_ShapeTool.GetReferredShape_s(comp, ref):
            ref = comp
        yield ref, XCAFDoc_ShapeTool.GetLocation_s(comp)


def find_part(label, name, loc):
    """Depth-first search for a part named `name`; returns (label, location in the root frame)."""
    for ref, cloc in components(label):
        total = loc.Multiplied(cloc)
        if label_name(ref) == name:
            return ref, total
        found = find_part(ref, name, total)
        if found:
            return found
    return None


def vendor_to_kicad(translate):
    rot = gp_Trsf()
    rot.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), -math.pi / 2)
    move = gp_Trsf()
    move.SetTranslation(gp_Vec(*translate))
    return move.Multiplied(rot)


def main_can(args):
    vendor = load_model_spec(args.module)["vendor"]
    module_part, can_part = vendor["module_part"], vendor["can_part"]
    can_size = vendor["can_size"]
    doc = TDocStd_Document(TCollection_ExtendedString("STEP"))
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    print(f"Reading {args.vendor}")
    if not reader.ReadFile(args.vendor) == 1:
        die(f"cannot read {args.vendor}")
    if not reader.Transfer(doc):
        die(f"cannot transfer {args.vendor}")

    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    roots = TDF_LabelSequence()
    shape_tool.GetFreeShapes(roots)
    if roots.Length() < 1:
        die("vendor file has no shapes")

    module = find_part(roots.Value(1), module_part, TopLoc_Location())
    if module is None:
        die(f"component {module_part} not found")
    can = find_part(module[0], can_part, TopLoc_Location())
    if can is None:
        die(f"component {can_part} not found inside {module_part}")

    can_label, can_loc = can
    shape = XCAFDoc_ShapeTool.GetShape_s(can_label).Moved(can_loc)
    xf = BRepBuilderAPI_Transform(shape, vendor_to_kicad(vendor["translate"]), True)
    xf.Build()
    shape = xf.Shape()

    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box)
    x0, y0, z0, x1, y1, z1 = box.Get()
    size = (x1 - x0, y1 - y0, z1 - z0)
    if any(abs(a - b) > SIZE_TOL for a, b in zip(size, can_size)):
        die("can bbox %.3f x %.3f x %.3f does not match expected %.1f x %.1f x %.1f"
            % (*size, *can_size))

    write_can(shape, args.out)
    print("can bbox (%.3f, %.3f, %.3f) -> (%.3f, %.3f, %.3f)" % (x0, y0, z0, x1, y1, z1))


def write_can(shape, path):
    Interface_Static.SetCVal_s("write.step.schema", "AP214")
    writer = STEPControl_Writer()
    writer.Transfer(shape, STEPControl_AsIs)
    print(f"Writing {path}")
    if writer.Write(path) != 1:
        die(f"cannot write {path}")


def main_plain_can(args):
    spec = load_model_spec(args.module)["plain_can"]
    block = BRepPrimAPI_MakeBox(gp_Pnt(*spec["min"]), gp_Pnt(*spec["max"])).Shape()
    fillet = BRepFilletAPI_MakeFillet(block)
    edges = TopTools_IndexedMapOfShape()
    TopExp.MapShapes_s(block, TopAbs_EDGE, edges)
    for i in range(1, edges.Extent() + 1):
        edge = TopoDS.Edge_s(edges.FindKey(i))
        # Every edge but those of the bottom face
        if z_range(edge)[1] > spec["min"][2] + Z_TOL:
            fillet.Add(spec["radius"], edge)
    fillet.Build()
    if not fillet.IsDone() or not BRepCheck_Analyzer(fillet.Shape()).IsValid():
        die("plain can: rounding the edges failed")
    write_can(fillet.Shape(), args.out)


# ----------------------------------------------------------------------
# Module assembly
# ----------------------------------------------------------------------

SVG_NS = 'http://www.w3.org/2000/svg'


def srgb_to_linear(v):
    return v ** 2.2


def parse_svg_path(d_str):
    """Parse SVG path 'd' attribute into list of sub-paths.

    Each sub-path is a list of segments: ('L', x1,y1,x2,y2) or
    ('C', x1,y1,cx1,cy1,cx2,cy2,x2,y2) or ('Z',).

    Returns list of sub-paths. For compound paths (evenodd), first sub-path
    is the outer contour; subsequent are holes.
    """
    tokens = re.findall(r'[MLCSQZmlcsqz]|-?\d+\.?\d*(?:[eE][+-]?\d+)?', d_str)
    sub_paths = []
    current = []
    cx, cy = 0.0, 0.0
    sx, sy = 0.0, 0.0  # start of current sub-path
    i = 0

    while i < len(tokens):
        cmd = tokens[i]
        i += 1

        if cmd == 'M':
            if current:
                sub_paths.append(current)
                current = []
            cx, cy = float(tokens[i]), float(tokens[i + 1])
            sx, sy = cx, cy
            i += 2
            # Implicit L commands after M
            while i < len(tokens) and tokens[i] not in 'MLCSQZmlcsqz':
                nx, ny = float(tokens[i]), float(tokens[i + 1])
                current.append(('L', cx, cy, nx, ny))
                cx, cy = nx, ny
                i += 2

        elif cmd == 'm':
            if current:
                sub_paths.append(current)
                current = []
            dx, dy = float(tokens[i]), float(tokens[i + 1])
            cx, cy = cx + dx, cy + dy
            sx, sy = cx, cy
            i += 2
            while i < len(tokens) and tokens[i] not in 'MLCSQZmlcsqz':
                dx, dy = float(tokens[i]), float(tokens[i + 1])
                nx, ny = cx + dx, cy + dy
                current.append(('L', cx, cy, nx, ny))
                cx, cy = nx, ny
                i += 2

        elif cmd == 'L':
            while i < len(tokens) and tokens[i] not in 'MLCSQZmlcsqz':
                nx, ny = float(tokens[i]), float(tokens[i + 1])
                current.append(('L', cx, cy, nx, ny))
                cx, cy = nx, ny
                i += 2

        elif cmd == 'l':
            while i < len(tokens) and tokens[i] not in 'MLCSQZmlcsqz':
                dx, dy = float(tokens[i]), float(tokens[i + 1])
                nx, ny = cx + dx, cy + dy
                current.append(('L', cx, cy, nx, ny))
                cx, cy = nx, ny
                i += 2

        elif cmd == 'C':
            while i + 5 < len(tokens) and tokens[i] not in 'MLCSQZmlcsqz':
                cx1, cy1 = float(tokens[i]), float(tokens[i + 1])
                cx2, cy2 = float(tokens[i + 2]), float(tokens[i + 3])
                nx, ny = float(tokens[i + 4]), float(tokens[i + 5])
                current.append(('C', cx, cy, cx1, cy1, cx2, cy2, nx, ny))
                cx, cy = nx, ny
                i += 6

        elif cmd == 'c':
            while i + 5 < len(tokens) and tokens[i] not in 'MLCSQZmlcsqz':
                dcx1, dcy1 = float(tokens[i]), float(tokens[i + 1])
                dcx2, dcy2 = float(tokens[i + 2]), float(tokens[i + 3])
                dx, dy = float(tokens[i + 4]), float(tokens[i + 5])
                cx1, cy1 = cx + dcx1, cy + dcy1
                cx2, cy2 = cx + dcx2, cy + dcy2
                nx, ny = cx + dx, cy + dy
                current.append(('C', cx, cy, cx1, cy1, cx2, cy2, nx, ny))
                cx, cy = nx, ny
                i += 6

        elif cmd == 'S':
            while i + 3 < len(tokens) and tokens[i] not in 'MLCSQZmlcsqz':
                if current and current[-1][0] == 'C':
                    prev_cx2 = current[-1][5]
                    prev_cy2 = current[-1][6]
                    cx1 = 2 * cx - prev_cx2
                    cy1 = 2 * cy - prev_cy2
                else:
                    cx1, cy1 = cx, cy
                cx2, cy2 = float(tokens[i]), float(tokens[i + 1])
                nx, ny = float(tokens[i + 2]), float(tokens[i + 3])
                current.append(('C', cx, cy, cx1, cy1, cx2, cy2, nx, ny))
                cx, cy = nx, ny
                i += 4

        elif cmd == 's':
            while i + 3 < len(tokens) and tokens[i] not in 'MLCSQZmlcsqz':
                if current and current[-1][0] == 'C':
                    prev_cx2 = current[-1][5]
                    prev_cy2 = current[-1][6]
                    cx1 = 2 * cx - prev_cx2
                    cy1 = 2 * cy - prev_cy2
                else:
                    cx1, cy1 = cx, cy
                cx2 = cx + float(tokens[i])
                cy2 = cy + float(tokens[i + 1])
                nx = cx + float(tokens[i + 2])
                ny = cy + float(tokens[i + 3])
                current.append(('C', cx, cy, cx1, cy1, cx2, cy2, nx, ny))
                cx, cy = nx, ny
                i += 4

        elif cmd == 'Q':
            while i + 3 < len(tokens) and tokens[i] not in 'MLCSQZmlcsqz':
                qx, qy = float(tokens[i]), float(tokens[i + 1])
                nx, ny = float(tokens[i + 2]), float(tokens[i + 3])
                # Convert quadratic to cubic
                cx1 = cx + 2.0 / 3.0 * (qx - cx)
                cy1 = cy + 2.0 / 3.0 * (qy - cy)
                cx2 = nx + 2.0 / 3.0 * (qx - nx)
                cy2 = ny + 2.0 / 3.0 * (qy - ny)
                current.append(('C', cx, cy, cx1, cy1, cx2, cy2, nx, ny))
                cx, cy = nx, ny
                i += 4

        elif cmd == 'q':
            while i + 3 < len(tokens) and tokens[i] not in 'MLCSQZmlcsqz':
                dqx, dqy = float(tokens[i]), float(tokens[i + 1])
                dx, dy = float(tokens[i + 2]), float(tokens[i + 3])
                qx, qy = cx + dqx, cy + dqy
                nx, ny = cx + dx, cy + dy
                cx1 = cx + 2.0 / 3.0 * (qx - cx)
                cy1 = cy + 2.0 / 3.0 * (qy - cy)
                cx2 = nx + 2.0 / 3.0 * (qx - nx)
                cy2 = ny + 2.0 / 3.0 * (qy - ny)
                current.append(('C', cx, cy, cx1, cy1, cx2, cy2, nx, ny))
                cx, cy = nx, ny
                i += 4

        elif cmd in ('Z', 'z'):
            if abs(cx - sx) > 1e-6 or abs(cy - sy) > 1e-6:
                current.append(('L', cx, cy, sx, sy))
            cx, cy = sx, sy
            if current:
                current.append(('Z',))
                sub_paths.append(current)
                current = []

    if current:
        sub_paths.append(current)

    return sub_paths


def apply_svg_transform(x, y, matrix):
    """Apply SVG affine transform matrix(a,b,c,d,e,f) to a point."""
    a, b, c, d, e, f = matrix
    return a * x + c * y + e, b * x + d * y + f


def svg_display_to_step(svg_x, svg_y, offset):
    """Map SVG display coordinates to STEP model coordinates.

    x = svg_y + offset[0], y = svg_x + offset[1]; there is no negation, which
    would mirror the label.
    """
    return svg_y + offset[0], svg_x + offset[1]


def transform_point_to_step(src_x, src_y, matrix, offset):
    """Full pipeline: source SVG coords -> display -> STEP."""
    disp_x, disp_y = apply_svg_transform(src_x, src_y, matrix)
    return svg_display_to_step(disp_x, disp_y, offset)


def transform_segment_to_step(seg, matrix, offset):
    """Transform a path segment from SVG source coords to STEP coords."""
    if seg[0] == 'L':
        _, x1, y1, x2, y2 = seg
        sx1, sy1 = transform_point_to_step(x1, y1, matrix, offset)
        sx2, sy2 = transform_point_to_step(x2, y2, matrix, offset)
        return ('L', sx1, sy1, sx2, sy2)
    elif seg[0] == 'C':
        _, x1, y1, cx1, cy1, cx2, cy2, x2, y2 = seg
        sx1, sy1 = transform_point_to_step(x1, y1, matrix, offset)
        scx1, scy1 = transform_point_to_step(cx1, cy1, matrix, offset)
        scx2, scy2 = transform_point_to_step(cx2, cy2, matrix, offset)
        sx2, sy2 = transform_point_to_step(x2, y2, matrix, offset)
        return ('C', sx1, sy1, scx1, scy1, scx2, scy2, sx2, sy2)
    return seg


# ======================== OCP GEOMETRY ========================

def segments_to_wire(segments, z):
    """Create an OCP wire from a list of path segments at height z.
    Uses native bezier curves for compact, smooth STEP output.
    Returns wire or None on failure.
    """
    wire_builder = BRepBuilderAPI_MakeWire()
    edge_count = 0

    for seg in segments:
        if seg[0] == 'Z':
            continue
        elif seg[0] == 'L':
            _, x1, y1, x2, y2 = seg
            if (x2 - x1) ** 2 + (y2 - y1) ** 2 < 1e-10:
                continue
            edge = BRepBuilderAPI_MakeEdge(
                gp_Pnt(x1, y1, z), gp_Pnt(x2, y2, z)
            ).Edge()
            wire_builder.Add(edge)
            edge_count += 1
        elif seg[0] == 'C':
            _, x1, y1, cx1, cy1, cx2, cy2, x2, y2 = seg
            if (x2 - x1) ** 2 + (y2 - y1) ** 2 < 1e-10:
                continue
            poles = TColgp_Array1OfPnt(1, 4)
            poles.SetValue(1, gp_Pnt(x1, y1, z))
            poles.SetValue(2, gp_Pnt(cx1, cy1, z))
            poles.SetValue(3, gp_Pnt(cx2, cy2, z))
            poles.SetValue(4, gp_Pnt(x2, y2, z))
            bezier = Geom_BezierCurve(poles)
            edge = BRepBuilderAPI_MakeEdge(bezier).Edge()
            wire_builder.Add(edge)
            edge_count += 1

    if edge_count < 2 or not wire_builder.IsDone():
        return None
    return wire_builder.Wire()


def make_face_with_holes(outer_segments, hole_segment_lists, z):
    """Face from an outer contour with holes cut out; None if the outer wire fails."""
    outer_wire = segments_to_wire(outer_segments, z)
    if outer_wire is None:
        return None

    # Explicit +Z plane keeps the face normal pointing up
    plane = gp_Pln(gp_Pnt(0, 0, z), gp_Dir(0, 0, 1))
    face_maker = BRepBuilderAPI_MakeFace(plane, outer_wire)
    if not face_maker.IsDone():
        return None

    for hole_segments in hole_segment_lists:
        hole_wire = segments_to_wire(hole_segments, z)
        if hole_wire is None:
            continue
        face_maker = BRepBuilderAPI_MakeFace(face_maker.Face(), hole_wire)

    return face_maker.Face()


def make_rounded_rect_pts(xmin, xmax, ymin, ymax, r, n_arc=8):
    """Generate points for a rounded rectangle."""
    pts = []
    # Bottom-left corner
    for i in range(n_arc + 1):
        angle = math.pi + i * (math.pi / 2) / n_arc
        pts.append((xmin + r + r * math.cos(angle), ymin + r + r * math.sin(angle)))
    # Bottom-right corner
    for i in range(n_arc + 1):
        angle = 3 * math.pi / 2 + i * (math.pi / 2) / n_arc
        pts.append((xmax - r + r * math.cos(angle), ymin + r + r * math.sin(angle)))
    # Top-right corner
    for i in range(n_arc + 1):
        angle = 0 + i * (math.pi / 2) / n_arc
        pts.append((xmax - r + r * math.cos(angle), ymax - r + r * math.sin(angle)))
    # Top-left corner
    for i in range(n_arc + 1):
        angle = math.pi / 2 + i * (math.pi / 2) / n_arc
        pts.append((xmin + r + r * math.cos(angle), ymax - r + r * math.sin(angle)))
    return pts


def load_svg_faces(svg_path, label):
    """Return (faces, failed, too_small) for the filled paths in the SVG."""
    matrix, offset = label.get("svg_matrix", (1, 0, 0, 1, 0, 0)), label.get("svg_to_step_offset", (0, 0))
    z = label["z"]
    root = ET.parse(svg_path).getroot()
    faces = []
    failed = 0
    too_small = 0

    for elem in root.iter(f'{{{SVG_NS}}}path'):
        d_str = elem.get('d', '')
        if not d_str:
            continue
        sub_paths = [
            [transform_segment_to_step(seg, matrix, offset) for seg in sp]
            for sp in parse_svg_path(d_str)
        ]
        if not sub_paths:
            continue

        # First sub-path is the outer contour, the rest are holes
        if len(sub_paths) == 1:
            wire = segments_to_wire(sub_paths[0], z)
            maker = BRepBuilderAPI_MakeFace(wire) if wire is not None else None
            face = maker.Face() if maker is not None and maker.IsDone() else None
        else:
            face = make_face_with_holes(sub_paths[0], sub_paths[1:], z)
        if face is None:
            failed += 1
            continue

        props = GProp_GProps()
        BRepGProp.SurfaceProperties_s(face, props)
        if abs(props.Mass()) < 0.001:
            too_small += 1
            continue
        faces.append(face)

    return faces, failed, too_small


def load_can(can_path):
    reader = STEPControl_Reader()
    if reader.ReadFile(can_path) != 1:
        sys.exit(f"model: cannot read {can_path}")
    reader.TransferRoots()
    solids = []
    exp = TopExp_Explorer(reader.OneShape(), TopAbs_SOLID)
    while exp.More():
        solids.append(exp.Current())
        exp.Next()
    if len(solids) != 1:
        sys.exit(f"model: {can_path} has {len(solids)} solids, expected 1")
    # Coloured as a bare solid; XCAF does not propagate colours from compounds
    return solids[0]


def make_rounded_polygon_pts(outline, r):
    """Points of a polygon with its convex and concave corners rounded."""
    rounded = Polygon(outline).buffer(-r, join_style="mitre").buffer(2 * r, quad_segs=8).buffer(-r, quad_segs=8)
    return list(rounded.exterior.coords)[:-1]


def make_plate(plate):
    """A plate over the rectangle plate.x by plate.y or the polygon plate.outline."""
    z_min, z_max = plate["z"]
    if "outline" in plate:
        pts = make_rounded_polygon_pts(plate["outline"], plate["corner_r"])
    else:
        pts = make_rounded_rect_pts(*plate["x"], *plate["y"], plate["corner_r"])
    wire_builder = BRepBuilderAPI_MakeWire()
    for i, (x1, y1) in enumerate(pts):
        x2, y2 = pts[(i + 1) % len(pts)]
        if (x2 - x1) ** 2 + (y2 - y1) ** 2 < 1e-12:
            continue
        wire_builder.Add(BRepBuilderAPI_MakeEdge(
            gp_Pnt(x1, y1, z_min), gp_Pnt(x2, y2, z_min)
        ).Edge())
    face = BRepBuilderAPI_MakeFace(wire_builder.Wire()).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(0, 0, z_max - z_min)).Shape()


def srgb_gray(v):
    return Quantity_Color(*[srgb_to_linear(v)] * 3, Quantity_TOC_RGB)


PLATE_COLOR = Quantity_Color(1.0, 1.0, 1.0, Quantity_TOC_RGB)
# Pure black is dropped by XCAF
LABEL_COLOR = srgb_gray(0.10)


def add_colored(shape_tool, color_tool, items):
    """Add each (shape, colour) on its own; compound colours do not propagate."""
    for shape, color in items:
        color_tool.SetColor(shape_tool.AddShape(shape), color, XCAFDoc_ColorType.XCAFDoc_ColorSurf)


def quarter_turn(shape):
    """Rotate 90 degrees clockwise seen from above."""
    trsf = gp_Trsf()
    trsf.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), -math.pi / 2)
    return BRepBuilderAPI_Transform(shape, trsf, True).Shape()


def main_assemble(args):
    spec = load_model_spec(args.module)
    print(f"Reading {args.label}")
    label_faces, failed, too_small = load_svg_faces(args.label, spec["label"])
    print(f"Created {len(label_faces)} faces, {failed} failed, {too_small} too small")
    can = load_can(args.can)
    plate = make_plate(spec["label"]["plate"])
    pcb = BRepPrimAPI_MakeBox(gp_Pnt(*spec["pcb"]["min"]), gp_Pnt(*spec["pcb"]["max"])).Shape()

    doc = TDocStd_Document(TCollection_ExtendedString("STEP"))
    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    color_tool = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())

    def rgb(r, g, b):
        return Quantity_Color(srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), Quantity_TOC_RGB)

    pcb_color = rgb(0x14 / 255.0, 0x33 / 255.0, 0x24 / 255.0)
    can_color = srgb_gray(args.can_gray)

    print(f"Adding {len(label_faces) + 3} shapes")
    items = [(pcb, pcb_color), (can, can_color), (plate, PLATE_COLOR)]
    items += [(face, LABEL_COLOR) for face in label_faces]
    add_colored(shape_tool, color_tool, items)

    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetNameMode(True)
    Interface_Static.SetCVal_s("write.step.schema", "AP214")
    writer.Transfer(doc, STEPControl_AsIs)
    print(f"Writing {args.out}")
    if writer.Write(args.out) != 1:
        sys.exit(f"model: cannot write {args.out}")

    check = STEPControl_Reader()
    check.ReadFile(args.out)
    check.TransferRoots()
    box = Bnd_Box()
    BRepBndLib.Add_s(check.OneShape(), box)
    x0, y0, z0, x1, y1, z1 = box.Get()
    print(f"Wrote {args.out}, bbox ({x0:.2f},{y0:.2f},{z0:.2f}) -> ({x1:.2f},{y1:.2f},{z1:.2f})")


# ----------------------------------------------------------------------
# Reused STEP with a stretched part
# ----------------------------------------------------------------------

COLOR_TOL = 0.005
Z_TOL = 1e-3


def model_source(module, lib):
    """Path of the STEP named by reuse.model: a fetched upstream file or another module's built STEP."""
    source = module["reuse"]["model"]
    if "upstream" in source:
        return upstream_path(source["upstream"])
    other = load_module(os.path.join(os.path.dirname(os.path.normpath(module["dir"])), source["module"]))
    return os.path.join(lib, f"{LIB}.3dshapes", f"{other['name']}.step")


def read_colored_faces(path):
    """Return (faces, solid colour): each face with its Quantity_Color or None."""
    doc = TDocStd_Document(TCollection_ExtendedString("STEP"))
    reader = STEPCAFControl_Reader()
    reader.SetColorMode(True)
    if reader.ReadFile(path) != 1 or not reader.Transfer(doc):
        die(f"cannot read {path}")
    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    color_tool = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    roots = TDF_LabelSequence()
    shape_tool.GetFreeShapes(roots)
    if roots.Length() != 1:
        die(f"{path} has {roots.Length()} free shapes, expected 1")

    def color_of(item):
        color = Quantity_Color()
        for kind in (XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorGen):
            if color_tool.GetColor(item, kind, color):
                return color
        return None

    faces = []
    root = shape_tool.GetShape_s(roots.Value(1))
    exp = TopExp_Explorer(root, TopAbs_FACE)
    while exp.More():
        face = TopoDS.Face_s(exp.Current())
        faces.append((face, color_of(face)))
        exp.Next()
    return faces, color_of(root)


def z_range(shape):
    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box)
    return box.Get()[2], box.Get()[5]


def is_straight_wall(face):
    """True for a plane parallel to Z or a cylinder about a Z-parallel axis."""
    surface = BRepAdaptor_Surface(face)
    if surface.GetType() == GeomAbs_Plane:
        return abs(surface.Plane().Axis().Direction().Z()) < 1e-6
    if surface.GetType() == GeomAbs_Cylinder:
        return abs(surface.Cylinder().Axis().Direction().Z()) > 1 - 1e-6
    return False


def stretch_part(faces, stretch):
    """Lengthen the straight wall of the faces matching stretch.select.color by stretch.by.

    Faces up to stretch.from_z are scaled along Z about the part's lowest face; the radiused
    faces above it are moved up by stretch.by without scaling, so their radii are unchanged.
    """
    want, from_z, by = stretch["select"]["color"], stretch["from_z"], stretch["by"]

    def selected(color):
        return color is not None and all(
            abs(a - b) <= COLOR_TOL for a, b in zip(color.Values(Quantity_TOC_sRGB), want))

    part = [i for i, (_, color) in enumerate(faces) if selected(color)]
    if not part:
        die(f"no face has the colour {want}")
    base_z = min(z_range(faces[i][0])[0] for i in part)
    scale = (from_z + by - base_z) / (from_z - base_z)
    scale_z = gp_GTrsf()
    scale_z.SetVectorialPart(gp_Mat(1, 0, 0, 0, 1, 0, 0, 0, scale))
    scale_z.SetTranslationPart(gp_XYZ(0, 0, base_z * (1 - scale)))
    lift = gp_Trsf()
    lift.SetTranslation(gp_Vec(0, 0, by))

    out = list(faces)
    for i in part:
        face, color = faces[i]
        z0, z1 = z_range(face)
        if z1 <= from_z + Z_TOL:
            if not is_straight_wall(face):
                die(f"face {i} below from_z={from_z} is not a straight wall")
            moved = BRepBuilderAPI_GTransform(face, scale_z, True)
            moved.Build()
            out[i] = (TopoDS.Face_s(moved.Shape()), color)
        elif z0 >= from_z - Z_TOL:
            out[i] = (TopoDS.Face_s(BRepBuilderAPI_Transform(face, lift, True).Shape()), color)
        else:
            die(f"face {i} spans from_z={from_z} (z {z0:.3f} to {z1:.3f}); no straight wall to stretch")
    print(f"Stretched {len(part)} faces from z={base_z:.3f}, straight wall to z={from_z}, by {by}")
    return out


def sew_solid(faces):
    """Sew faces into one solid and return it with the old-to-new face mapping."""
    sewing = BRepBuilderAPI_Sewing(1e-5)
    for face, _ in faces:
        sewing.Add(face)
    sewing.Perform()
    if sewing.NbFreeEdges() or sewing.NbMultipleEdges():
        die(f"sewing left {sewing.NbFreeEdges()} free and {sewing.NbMultipleEdges()} multiple edges")
    shells = []
    exp = TopExp_Explorer(sewing.SewedShape(), TopAbs_SHELL)
    while exp.More():
        shells.append(TopoDS.Shell_s(exp.Current()))
        exp.Next()
    if len(shells) != 1:
        die(f"sewing gave {len(shells)} shells, expected 1")
    solid = BRepBuilderAPI_MakeSolid(shells[0]).Solid()
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid, props)
    if props.Mass() <= 0 or not BRepCheck_Analyzer(solid).IsValid():
        die("sewn solid is invalid")
    return solid, [(TopoDS.Face_s(sewing.Modified(face)) if sewing.IsModified(face) else face, color)
                   for face, color in faces]


def main_step_edit(args):
    module = load_module(args.module)
    spec = load_model_spec(args.module, "step-edit")
    source = model_source(module, args.lib)
    print(f"Reading {source}")
    faces, solid_color = read_colored_faces(source)
    solid, faces = sew_solid(stretch_part(faces, spec["stretch"]))

    doc = TDocStd_Document(TCollection_ExtendedString("STEP"))
    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    color_tool = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    root = shape_tool.AddShape(solid)
    if solid_color is not None:
        color_tool.SetColor(root, solid_color, XCAFDoc_ColorType.XCAFDoc_ColorGen)
    for face, color in faces:
        if color is not None:
            color_tool.SetColor(shape_tool.AddSubShape(root, face), color,
                                XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    if args.label:
        faces, failed, too_small = load_svg_faces(args.label, spec["label"])
        print(f"Created {len(faces)} faces, {failed} failed, {too_small} too small")
        if failed:
            die("label faces failed")
        add_colored(shape_tool, color_tool, [(make_plate(spec["label"]["plate"]), PLATE_COLOR)])
        # Two quarter turns: the label reads along -Y with its pin-1 dot at pad 1
        add_colored(shape_tool, color_tool, [(quarter_turn(quarter_turn(f)), LABEL_COLOR) for f in faces])

    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetNameMode(True)
    Interface_Static.SetCVal_s("write.step.schema", "AP214")
    writer.Transfer(doc, STEPControl_AsIs)
    print(f"Writing {args.out}")
    if writer.Write(args.out) != 1:
        die(f"cannot write {args.out}")

    check = STEPControl_Reader()
    check.ReadFile(args.out)
    check.TransferRoots()
    box = Bnd_Box()
    BRepBndLib.Add_s(check.OneShape(), box)
    got = box.Get()
    print("Wrote %s, bbox (%.3f,%.3f,%.3f) -> (%.3f,%.3f,%.3f)" % (args.out, *got))
    expect = spec["expect_bbox"]
    want = [*expect["min"], *expect["max"]]
    if any(abs(a - b) > expect["tolerance"] for a, b in zip(got, want)):
        die("bbox does not match expect_bbox %s" % want)


# ----------------------------------------------------------------------
# Parametric shapes
# ----------------------------------------------------------------------

# No. 2 pan head Phillips screw, in mm; heights are from the underside of the head
SCREW_SHANK_R, SCREW_TIP_R = 1.092, 0.639
HEAD_R, HEAD_EDGE_R, HEAD_SIDE_Z = 2.121, 0.114, 0.423
HEAD_DOME_R = 2.539
# Recess: each wall is [distance from the axis at the floor, growth per mm of height]
RECESS_FLOOR_Z = 0.64
RECESS_ARM, RECESS_CORNER, RECESS_END = [0.216, 0.0875], [0.4799, 0.0875], [1.2427, math.tan(math.radians(15))]


def make_pan_head_screw(x, y, z_tip, z_seat):
    """A pan head Phillips screw with a plain shank; z_seat is the height of the underside of its head."""
    def point(r, z):
        return gp_Pnt(r, 0, z)

    def line(a, b):
        return BRepBuilderAPI_MakeEdge(point(*a), point(*b)).Edge()

    def arc(center, r, start, end):
        """An arc from angle start to end, with the two end points."""
        pts = [(center[0] + r * math.cos(t), center[1] + r * math.sin(t)) for t in (start, (start + end) / 2, end)]
        return BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(*(point(*p) for p in pts)).Value()).Edge(), pts[0], pts[2]

    # The dome is tangent to the edge radius
    edge_x = HEAD_R - HEAD_EDGE_R
    blend = math.acos(edge_x / (HEAD_DOME_R - HEAD_EDGE_R))
    dome_z = HEAD_SIDE_Z - (HEAD_DOME_R - HEAD_EDGE_R) * math.sin(blend)
    lower, low0, low1 = arc((edge_x, HEAD_EDGE_R), HEAD_EDGE_R, -math.pi / 2, 0)
    upper, up0, _ = arc((edge_x, HEAD_SIDE_Z), HEAD_EDGE_R, 0, blend)
    dome, dome0, dome1 = arc((0, dome_z), HEAD_DOME_R, blend, math.pi / 2)
    tip = z_tip - z_seat
    chamfer = SCREW_SHANK_R - SCREW_TIP_R
    outline = [(0, tip), (SCREW_TIP_R, tip), (SCREW_SHANK_R, tip + chamfer), (SCREW_SHANK_R, 0), low0]
    wire = BRepBuilderAPI_MakeWire()
    for edge in (*(line(a, b) for a, b in zip(outline, outline[1:])), lower, line(low1, up0), upper, dome,
                 line(dome1, (0, tip))):
        wire.Add(edge)
    if not wire.IsDone():
        die("screw outline is not closed")
    axis = gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))
    body = BRepPrimAPI_MakeRevol(BRepBuilderAPI_MakeFace(wire.Wire()).Face(), axis).Shape()

    depth = dome_z + HEAD_DOME_R - RECESS_FLOOR_Z + 0.1
    cross = BRepOffsetAPI_ThruSections(True, True)
    c, s = math.cos(math.pi / 8), math.sin(math.pi / 8)
    for h in (0, depth):
        arm, corner = (base + slope * h for base, slope in (RECESS_ARM, RECESS_CORNER))
        shoulder, inner = (corner - c * arm) / s, corner / (c + s)
        quadrant = [(HEAD_R, arm), (shoulder, arm), (inner, inner), (arm, shoulder), (arm, HEAD_R)]
        section = BRepBuilderAPI_MakeWire()
        pts = []
        for turn in range(4):
            for px, py in quadrant:
                for _ in range(turn):
                    px, py = -py, px
                pts.append(gp_Pnt(px, py, RECESS_FLOOR_Z + h))
        for a, b in zip(pts, pts[1:] + pts[:1]):
            section.Add(BRepBuilderAPI_MakeEdge(a, b).Edge())
        cross.AddWire(section.Wire())
    cross.Build()
    end_r, end_slope = RECESS_END
    cone = BRepPrimAPI_MakeCone(gp_Ax2(point(0, RECESS_FLOOR_Z), gp_Dir(0, 0, 1)), end_r, end_r + end_slope * depth, depth)
    screw = BRepAlgoAPI_Cut(body, BRepAlgoAPI_Common(cross.Shape(), cone.Shape()).Shape()).Shape()
    move = gp_Trsf()
    move.SetTranslation(gp_Vec(x, -y, z_seat))
    return BRepBuilderAPI_Transform(screw, move, True).Shape()


def make_shape(item, module_dir):
    """A box ([x0, y0, z0, x1, y1, z1]), cylinder ([x, y, z0, z1, radius]), pan_head_screw ([x, y, z_tip, z_seat])
    or pad_boxes, with y as in the footprint.

    pad_boxes puts one box on each pad of the module's pads.json: x is the pad centre +- half_width,
    y runs from the row centre line out by y[0]..y[1] on the side of the pad, z is z[0]..z[1].
    """
    if "box" in item:
        x0, y0, z0, x1, y1, z1 = item["box"]
        # Footprint y runs down the board, model y runs up
        return BRepPrimAPI_MakeBox(gp_Pnt(x0, -y1, z0), gp_Pnt(x1, -y0, z1)).Shape()
    if "pad_boxes" in item:
        spec = item["pad_boxes"]
        with open(os.path.join(module_dir, "pads.json")) as f:
            pads = json.load(f)["pads"]
        compound = TopoDS_Compound()
        BRep_Builder().MakeCompound(compound)
        for pad in pads:
            sign = 1 if pad["y"] > 0 else -1
            y0, y1 = sorted((sign * spec["y"][0], sign * spec["y"][1]))
            BRep_Builder().Add(compound, make_shape(
                {"box": [pad["x"] - spec["half_width"], y0, spec["z"][0], pad["x"] + spec["half_width"], y1, spec["z"][1]]},
                module_dir))
        return compound
    if "pan_head_screw" in item:
        return make_pan_head_screw(*item["pan_head_screw"])
    x, y, z0, z1, radius = item["cylinder"]
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, -y, z0), gp_Dir(0, 0, 1)), radius, z1 - z0).Shape()


def make_part(part, module_dir):
    """The solids of the union of part.add minus the union of part.cut; there are part.solids of them (default 1)."""
    shapes = [make_shape(item, module_dir) for item in part["add"]]
    shape = shapes[0]
    for other in shapes[1:]:
        shape = BRepAlgoAPI_Fuse(shape, other).Shape()
    for item in part.get("cut", []):
        shape = BRepAlgoAPI_Cut(shape, make_shape(item, module_dir)).Shape()
    solids = []
    exp = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp.More():
        solids.append(exp.Current())
        exp.Next()
    want = part.get("solids", 1)
    if len(solids) != want:
        die(f"part {part['name']!r} has {len(solids)} solids, expected {want}")
    return solids


def add_step_part(shape_tool, color_tool, part):
    """Add a fetched STEP, turned about X and moved to part.at ([x, y, z], y as in the footprint).

    The solid and the colour of each of its faces are kept.
    """
    faces, _ = read_colored_faces(upstream_path(part["step"]))
    trsf = gp_Trsf()
    trsf.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)), math.radians(part.get("rotate_x", 0)))
    move = gp_Trsf()
    x, y, z = part["at"]
    move.SetTranslation(gp_Vec(x, -y, z))
    trsf = move.Multiplied(trsf)
    faces = [(TopoDS.Face_s(BRepBuilderAPI_Transform(face, trsf, True).Shape()), color) for face, color in faces]
    solid, faces = sew_solid(faces)
    root = shape_tool.AddShape(solid)
    TDataStd_Name.Set_s(root, TCollection_ExtendedString(part["name"]))
    for face, color in faces:
        if color is not None:
            color_tool.SetColor(shape_tool.AddSubShape(root, face), color, XCAFDoc_ColorType.XCAFDoc_ColorSurf)


def add_solid(shape_tool, color_tool, name, solid, color):
    """Add a solid named `name`; `color` is a Quantity_Color."""
    label = shape_tool.AddShape(solid)
    TDataStd_Name.Set_s(label, TCollection_ExtendedString(name))
    color_tool.SetColor(label, color, XCAFDoc_ColorType.XCAFDoc_ColorSurf)


def srgb_color(rgb):
    r, g, b = (srgb_to_linear(c) for c in rgb)
    return Quantity_Color(r, g, b, Quantity_TOC_RGB)


def read_solids(path):
    """Return the solids of a STEP in file order."""
    reader = STEPControl_Reader()
    if reader.ReadFile(path) != 1:
        die(f"cannot read {path}")
    reader.TransferRoots()
    solids = []
    exp = TopExp_Explorer(reader.OneShape(), TopAbs_SOLID)
    while exp.More():
        solids.append(TopoDS.Solid_s(exp.Current()))
        exp.Next()
    return solids


def main_register(args):
    """Write the module's base STEP: the source solids moved into the library frame, named and coloured."""
    spec = load_model_spec(args.module, "parametric")["base"]
    solids = read_solids(args.source)
    bodies = spec["bodies"]
    if len(solids) != len(bodies):
        die(f"{args.source} has {len(solids)} solids, model.base.bodies lists {len(bodies)}")
    rot = gp_Trsf()
    rot.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), math.radians(spec["rotate_z"]))
    move = gp_Trsf()
    move.SetTranslation(gp_Vec(*spec["translate"]))
    trsf = move.Multiplied(rot)
    doc = TDocStd_Document(TCollection_ExtendedString("STEP"))
    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    color_tool = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    for solid, body in zip(solids, bodies):
        moved = TopoDS.Solid_s(BRepBuilderAPI_Transform(solid, trsf, True).Shape())
        add_solid(shape_tool, color_tool, body["name"], moved, srgb_color(body["color"]))
    write_doc(doc, args.out, spec["expect_bbox"])


def add_file_part(shape_tool, color_tool, module_dir, part):
    """Add every named, coloured solid of part.file (relative to the module directory) unchanged."""
    path = os.path.join(module_dir, part["file"])
    doc = TDocStd_Document(TCollection_ExtendedString("STEP"))
    reader = STEPCAFControl_Reader()
    reader.SetColorMode(True)
    reader.SetNameMode(True)
    if reader.ReadFile(path) != 1 or not reader.Transfer(doc):
        die(f"cannot read {path}")
    src_shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    src_colors = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    roots = TDF_LabelSequence()
    src_shapes.GetFreeShapes(roots)
    for i in range(1, roots.Length() + 1):
        label = roots.Value(i)
        shape = src_shapes.GetShape_s(label)
        color = Quantity_Color()
        if not (XCAFDoc_ColorTool.GetColor_s(label, color) or src_colors.GetColor(shape, XCAFDoc_ColorType.XCAFDoc_ColorSurf, color)):
            die(f"{path}: solid {label_name(label)!r} has no colour")
        add_solid(shape_tool, color_tool, label_name(label), shape, color)


def write_doc(doc, out, expect):
    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetNameMode(True)
    Interface_Static.SetCVal_s("write.step.schema", "AP214")
    writer.Transfer(doc, STEPControl_AsIs)
    if writer.Write(out) != 1:
        die(f"cannot write {out}")

    check = STEPControl_Reader()
    check.ReadFile(out)
    check.TransferRoots()
    box = Bnd_Box()
    BRepBndLib.Add_s(check.OneShape(), box)
    got = box.Get()
    print("Wrote %s, bbox (%.3f,%.3f,%.3f) -> (%.3f,%.3f,%.3f)" % (out, *got))
    want = [*expect["min"], *expect["max"]]
    if any(abs(a - b) > expect["tolerance"] for a, b in zip(got, want)):
        die("bbox does not match expect_bbox %s" % want)


def main_parametric(args):
    spec = load_model_spec(args.module, "parametric")
    parts, expect = list(spec["parts"]), spec["expect_bbox"]
    if not args.variant:
        parts += spec.get("default_parts", [])
    else:
        parts += spec["variants"][args.variant]["parts"]
        expect = spec["expect_variant_bbox"][args.variant]
    doc = TDocStd_Document(TCollection_ExtendedString("STEP"))
    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    color_tool = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    for part in parts:
        if "step" in part:
            add_step_part(shape_tool, color_tool, part)
        elif "file" in part:
            add_file_part(shape_tool, color_tool, args.module, part)
        else:
            for solid in make_part(part, args.module):
                add_solid(shape_tool, color_tool, part["name"], solid, srgb_color(part["color"]))
    labels = dict(item.split("=", 1) for item in args.label)
    if labels.keys() != spec.get("labels", {}).keys():
        die(f"--label must name each of {sorted(spec.get('labels', {}))}")
    for name, svg in labels.items():
        faces, failed, too_small = load_svg_faces(svg, spec["labels"][name])
        print(f"{name} label: created {len(faces)} faces, {failed} failed, {too_small} too small")
        if failed or too_small:
            die(f"{name} label faces failed")
        add_colored(shape_tool, color_tool, [(make_plate(spec["labels"][name]["plate"]), PLATE_COLOR)])
        add_colored(shape_tool, color_tool, [(face, LABEL_COLOR) for face in faces])
    write_doc(doc, args.out, expect)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("can", help="extract the shielding can from the vendor STEP")
    p.add_argument("--module", required=True, help="module directory, e.g. modules/9704")
    p.add_argument("--vendor", required=True, help="vendor assembly STEP")
    p.add_argument("--out", required=True, help="output STEP with the can only")
    p = sub.add_parser("plain-can", help="write a plain shielding can from model.plain_can")
    p.add_argument("--module", required=True, help="module directory, e.g. modules/9704")
    p.add_argument("--out", required=True, help="output STEP with the can only")
    p = sub.add_parser("assemble", help="build the module STEP from the can and label")
    p.add_argument("--module", required=True, help="module directory, e.g. modules/9704")
    p.add_argument("--label", required=True, help="label SVG")
    p.add_argument("--can", required=True, help="shielding can STEP")
    p.add_argument("--can-gray", type=float, default=0.8, help="sRGB grey of the can, 0 to 1")
    p.add_argument("--out", required=True, help="output STEP")
    p = sub.add_parser("parametric", help="write a STEP of coloured solids from model.parts")
    p.add_argument("--module", required=True, help="module directory, e.g. modules/9603N")
    p.add_argument("--variant", help="model.variants key whose parts are added; without it, model.default_parts")
    p.add_argument("--label", action="append", default=[], metavar="NAME=SVG", help="label SVG of a model.labels entry")
    p.add_argument("--out", required=True, help="output STEP")
    p = sub.add_parser("register", help="write the module's base STEP from a source STEP in another frame")
    p.add_argument("--module", required=True, help="module directory, e.g. modules/9603N")
    p.add_argument("--source", required=True, help="source STEP")
    p.add_argument("--out", required=True, help="output STEP, normally the module's model.base.file")
    p = sub.add_parser("step-edit", help="write the reused STEP with the stretched part")
    p.add_argument("--module", required=True, help="module directory, e.g. modules/9604")
    p.add_argument("--lib", default="out", help="built library directory, for reuse.model.module")
    p.add_argument("--label", help="label SVG, placed on the plate of model.label")
    p.add_argument("--out", required=True, help="output STEP")
    args = ap.parse_args()
    # The STEP writer prints a statistics banner per transferred shape
    for printer in Message.DefaultMessenger_s().Printers():
        printer.SetTraceLevel(Message_Gravity.Message_Warning)
    {"can": main_can, "plain-can": main_plain_can, "assemble": main_assemble, "step-edit": main_step_edit,
     "parametric": main_parametric, "register": main_register}[args.cmd](args)


if __name__ == "__main__":
    main()

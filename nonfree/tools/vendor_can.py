#!/usr/bin/env python3
"""Extract the shielding can from a vendor STEP assembly into the KiCad 3D frame.

The can is moved from the vendor frame by a quarter turn about Z followed by the config's "translate".

Usage: python nonfree/tools/vendor_can.py --config nonfree/modules/9704/vendor.json --vendor VENDOR.step --out can.step
"""

import argparse
import json
import math
import os
import sys

from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.Bnd import Bnd_Box
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.TopLoc import TopLoc_Location
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool
from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from model import SIZE_TOL, die, label_name, write_can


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


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", required=True, help="JSON with module_part, can_part, can_size and translate")
    ap.add_argument("--vendor", required=True, help="vendor assembly STEP")
    ap.add_argument("--out", required=True, help="output STEP with the can only")
    args = ap.parse_args()
    with open(args.config) as f:
        vendor = json.load(f)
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


if __name__ == "__main__":
    main()

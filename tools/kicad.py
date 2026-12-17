#!/usr/bin/env python3
"""Generate the KiCad footprints and symbols for the Iridium modules.

Each module lives in modules/<name>/ (module.json plus its pad file).

  footprint  .kicad_mod for one module, following the Astrocast_AST50147-00
             footprint conventions
  symbol     one .kicad_sym holding a symbol per module, following the
             AST50147-xx KLC pattern from the kicad-symbols library

Usage:
  python tools/kicad.py footprint --module modules/9704 [--variant NAME] --out RF_Module_Iridium.pretty/Iridium_9704.kicad_mod
  python tools/kicad.py symbol --module modules/9704 [--module ...] --out RF_Module_Iridium.kicad_sym
"""

import argparse
import json
import math
import os
import re
import uuid as _uuid

LIB = "RF_Module_Iridium"
MANUFACTURER = "Iridium"
MODEL_DIR_VAR = "RF_MODULE_IRIDIUM_3DMODEL_DIR"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _merge(base, override):
    """`base` with the values of `override`, merging nested objects."""
    out = dict(base)
    for key, value in override.items():
        out[key] = _merge(base[key], value) if isinstance(value, dict) and isinstance(base.get(key), dict) else value
    return out


def load_module(path):
    """Read modules/<name>/module.json and attach its pad data as "pad_data".

    A module with "extends" takes every value it does not set from that module.

    The footprint comes from exactly one of footprint.pads (a pad file), reuse.pads (another
    module's pad data) and reuse.footprint (derived from a fetched upstream footprint, which
    has no pad data here).
    """
    with open(os.path.join(path, "module.json")) as f:
        module = json.load(f)
    expected = os.path.basename(os.path.normpath(path))
    if module["name"] != expected:
        raise SystemExit(f"{path}: name {module['name']!r} must be {expected!r}")
    if "extends" in module:
        parent = load_module(os.path.join(os.path.dirname(os.path.normpath(path)), module["extends"]))
        if "extends" in parent:
            raise SystemExit(f"{path}: {module['extends']!r} is derived itself")
        return _merge(parent, module) | {"dir": path}
    module["dir"] = path
    reuse = module.get("reuse", {})
    sources = [name for name, present in (("footprint.pads", "pads" in module["footprint"]),
                                          ("reuse.pads", "pads" in reuse),
                                          ("reuse.footprint", "footprint" in reuse)) if present]
    if len(sources) != 1:
        raise SystemExit(f"{path}: needs exactly one of footprint.pads, reuse.pads and "
                         f"reuse.footprint, found {', '.join(sources) or 'none'}")
    if "pads" in module["footprint"]:
        with open(os.path.join(path, module["footprint"]["pads"])) as f:
            module["pad_data"] = json.load(f)
    elif "pads" in reuse:
        other = load_module(os.path.join(os.path.dirname(os.path.normpath(path)), reuse["pads"]["module"]))
        if "pad_data" not in other:
            raise SystemExit(f"{path}: reuse.pads.module {reuse['pads']['module']!r} has no pad data")
        module["pad_data"] = other["pad_data"]
    return module


def footprint_name(module, variant=None):
    """Name of a footprint and of its 3D model: the manufacturer, the part number and any variant."""
    return f"{MANUFACTURER}_{module['name']}" + (f"_{variant}" if variant else "")


def model_lines(name):
    """The 3D model entries of footprint `name`: the non-free model, then the free one.

    KiCad draws every visible entry, so the free one is hidden.
    """
    out = []
    for file, hidden in ((f"{name}_Nonfree.step", False), (f"{name}.step", True)):
        out += [f'\t(model "${{{MODEL_DIR_VAR}}}/{LIB}.3dshapes/{file}"', *(["\t\t(hide yes)"] if hidden else []),
                "\t\t(offset", "\t\t\t(xyz 0 0 0)", "\t\t)", "\t\t(scale", "\t\t\t(xyz 1 1 1)", "\t\t)",
                "\t\t(rotate", "\t\t\t(xyz 0 0 0)", "\t\t)", "\t)"]
    return out


def upstream_path(name):
    """Path of the fetched assets.lock entry `name` under the third_party directory."""
    with open(os.path.join(ROOT, "assets.lock")) as f:
        entries = {e["name"]: e for e in json.load(f)["entries"]}
    if name not in entries:
        raise SystemExit(f"assets.lock has no entry {name!r}")
    third_party = os.environ.get("THIRD_PARTY") or os.path.join(ROOT, "third_party")
    path = os.path.join(third_party, entries[name]["dest"])
    if not os.path.isfile(path):
        raise SystemExit(f"{path} is missing; run: python tools/fetch.py {name}")
    return path


def board_bounds(module):
    """Corners of the module's footprint as placed on the board, relative to the footprint origin."""
    if module["footprint"].get("kind") == "connector":
        return module["footprint"]["envelope"]
    if "footprint" in module.get("reuse", {}):
        width, height = module["reuse"]["footprint"]["body"]
    else:
        width, height = module["pad_data"]["mod_w"], module["pad_data"]["mod_h"]
    return [-width / 2, -height / 2], [width / 2, height / 2]


def _write(path, content):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)


# ---------------------------------------------------------------------------
# Footprint
# ---------------------------------------------------------------------------

def _make_u(namespace):
    """Return a UUID generator; ids are uuid5(namespace, key) so output is reproducible."""
    n = [0]

    def _u(key=None):
        if key is None:
            n[0] += 1
            key = f"item:{n[0]}"
        return str(_uuid.uuid5(namespace, key))
    return _u


def _n(v, digits=6):
    """Format a number the way KiCad writes it: no trailing zeros, no "-0"."""
    t = f"{v:.{digits}f}".rstrip("0").rstrip(".")
    return "0" if t in ("", "-0") else t


# KiCad's layer order, which sorts the graphic items within a footprint
_LAYER_ORDER = ["F.Cu", "B.Cu", "B.Adhes", "F.Adhes", "B.Paste", "F.Paste",
                "B.SilkS", "F.SilkS", "B.Mask", "F.Mask", "Dwgs.User",
                "Cmts.User", "Eco1.User", "Eco2.User", "Edge.Cuts", "Margin",
                "B.CrtYd", "F.CrtYd", "B.Fab", "F.Fab"]
_SHAPE_ORDER = ["fp_line", "fp_rect", "fp_arc", "fp_circle", "fp_poly"]
_FP_HEAD = ("version", "generator", "generator_version", "layer", "descr",
            "tags", "property", "attr", "duplicate_pad_numbers_are_jumpers")


def _nm(value):
    return round(float(value) * 1e6)


def _kind(block):
    return block[0].strip()[1:].split()[0]


def _fp_sort_key(block):
    """Sort key placing a footprint item where KiCad's serializer would."""
    text = "\n".join(block)
    kind = _kind(block)

    def nums(tag):
        m = re.search(rf"\({tag} ([^)]*)\)", text)
        return tuple(_nm(v) for v in m.group(1).split()) if m else ()

    if kind == "pad":
        number = re.match(r'\t\(pad "([^"]*)"', block[0]).group(1)
        return (2, int(number) if number.isdigit() else -1, nums("at"), nums("size"))
    layer = _LAYER_ORDER.index(re.search(r'\(layer "([^"]+)"\)', text).group(1))
    if kind == "fp_text":
        return (1, layer, 0, nums("at"))
    pts = tuple(_nm(v) for v in re.findall(r"\(xy ([^)]*)\)", text)
                for v in v.split()) if kind == "fp_poly" else ()
    return (0, layer, _SHAPE_ORDER.index(kind),
            nums("start") or nums("center"), nums("end"), pts)


def _fp_blocks(lines):
    """The top-level items of a footprint, each as its list of lines."""
    blocks = []
    for line in lines[1:-1]:
        if line.startswith("\t(") and not line.startswith("\t\t"):
            blocks.append([])
        blocks[-1].append(line)
    return blocks


def _zone_sort_key(block):
    """KiCad orders these zones by layer set, then by corners."""
    layer = re.search(r'\(layers? "([^"]+)"', "\n".join(block)).group(1)
    return ("F.Cu", "B.Cu", "In1.Cu").index(layer), [(_nm(x), _nm(y)) for x, y in re.findall(r"\(xy (\S+) ([^\s)]+)\)", "\n".join(block))]


def _fp_sort(lines):
    """Order the items of a footprint the same way KiCad saves them."""
    blocks = _fp_blocks(lines)
    head = [b for b in blocks if _kind(b) in _FP_HEAD]
    body = sorted((b for b in blocks if _kind(b) in _SHAPE_ORDER + ["fp_text", "pad"]),
                  key=_fp_sort_key)
    zones = sorted((b for b in blocks if _kind(b) == "zone"), key=_zone_sort_key)
    tail = zones + [b for b in blocks if b not in head and b not in body and b not in zones]
    return [lines[0]] + [l for b in head + body + tail for l in b] + [lines[-1]]


SILK_WIDTH = 0.12     # KLC F5.1 nominal line width
SILK_GAP = SILK_WIDTH  # silk to silk, edge to edge
FAB_WIDTH = 0.1
COURTYARD_OFFSET = 0.25  # KLC F5.3 default clearance
# The KiCad generator's medium pin-1 triangle
ARROW_WIDTH, ARROW_LENGTH = 0.48, 0.33
CORNER_ARROW_SIZE = 0.5  # leg of the right-angled corner triangle in most KiCad library footprints
PAD_RADIUS = 0.25  # KLC F6.3 maximum corner radius
ARROW_MARGIN = SILK_WIDTH / 2 + 0.02  # courtyard to the triangle's outline
# Line centre outside the body edge, so the silkscreen is visible after assembly
SILK_OFFSET = SILK_WIDTH / 2 + FAB_WIDTH / 2


def _silk_lines(sx, sy, tri_size, uid):
    """A silkscreen rectangle with the pin-1 triangle's tip on its (-sx, -sy) corner.

    The two lines meeting at that corner stop SILK_GAP clear of the triangle.
    """
    inset = SILK_GAP + SILK_WIDTH
    segments = [
        ((-sx + inset, -sy), (sx, -sy)),    # top
        ((sx, -sy), (sx, sy)),              # right
        ((sx, sy), (-sx, sy)),              # bottom
        ((-sx, sy), (-sx, -sy + inset)),    # left
    ]
    corner = [(-sx, -sy), (-sx - tri_size, -sy), (-sx, -sy - tri_size), (-sx, -sy)]
    return _silk(segments, corner, uid)


def _silk_beside_pin1(sx, sy, pin_y, uid):
    """A silkscreen rectangle with a triangle beside it, tip on the outline level with pin 1."""
    gap = (SILK_GAP + SILK_WIDTH) * math.hypot(ARROW_LENGTH, ARROW_WIDTH / 2) / ARROW_LENGTH
    gap = math.ceil(gap * 100) / 100  # up to the 0.01 mm grid
    segments = [
        ((-sx, -sy), (sx, -sy)),
        ((sx, -sy), (sx, sy)),
        ((sx, sy), (-sx, sy)),
        ((-sx, sy), (-sx, pin_y + gap)),
        ((-sx, pin_y - gap), (-sx, -sy)),
    ]
    base = -sx - ARROW_LENGTH
    triangle = [(-sx, pin_y), (base, pin_y - ARROW_WIDTH / 2), (base, pin_y + ARROW_WIDTH / 2), (-sx, pin_y)]
    return _silk(segments, triangle, uid)


def _silk(segments, triangle, uid):
    tail = ['\t\t(layer "F.SilkS")']
    stroke = ["\t\t(stroke", f"\t\t\t(width {SILK_WIDTH})", "\t\t\t(type solid)", "\t\t)"]
    out = []
    for (x1, y1), (x2, y2) in segments:
        out += ["\t(fp_line", f"\t\t(start {_n(x1, 3)} {_n(y1, 3)})", f"\t\t(end {_n(x2, 3)} {_n(y2, 3)})",
                *stroke, *tail, f'\t\t(uuid "{uid()}")', "\t)"]
    points = " ".join(f"(xy {_n(x, 3)} {_n(y, 3)})" for x, y in triangle)
    out += ["\t(fp_poly", "\t\t(pts", f"\t\t\t{points}", "\t\t)",
            *stroke, "\t\t(fill yes)", *tail, f'\t\t(uuid "{uid()}")', "\t)"]
    return out


def _closed_lines(points, layer, width, uid):
    out = []
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        out += ["\t(fp_line", f"\t\t(start {_n(x1, 3)} {_n(y1, 3)})", f"\t\t(end {_n(x2, 3)} {_n(y2, 3)})",
                "\t\t(stroke", f"\t\t\t(width {width})", "\t\t\t(type solid)", "\t\t)",
                f'\t\t(layer "{layer}")', f'\t\t(uuid "{uid()}")', "\t)"]
    return out


def _stepped_courtyard(hw, hh, sx, pin_y, uid):
    """A 0.25 mm courtyard around the body, stepped out around the pin-1 triangle."""
    cx, cy = hw + COURTYARD_OFFSET, hh + COURTYARD_OFFSET
    margin = ARROW_MARGIN
    ox = sx + ARROW_LENGTH + margin
    top, bottom = pin_y - ARROW_WIDTH / 2 - margin, pin_y + ARROW_WIDTH / 2 + margin
    points = [(-cx, -cy), (cx, -cy), (cx, cy), (-cx, cy), (-cx, bottom), (-ox, bottom), (-ox, top), (-cx, top)]
    return _closed_lines(points, "F.CrtYd", 0.05, uid)


def _corner_courtyard(hw, hh, sx, sy, tri_size, uid):
    """A 0.25 mm courtyard around the body, stepped out around the triangle of _silk_lines."""
    cx, cy = hw + COURTYARD_OFFSET, hh + COURTYARD_OFFSET
    ox, oy = sx + tri_size + ARROW_MARGIN, sy + tri_size + ARROW_MARGIN
    ix, iy = sx - ARROW_MARGIN, sy - ARROW_MARGIN
    points = [(-ix, -cy), (cx, -cy), (cx, cy), (-cx, cy), (-cx, -iy), (-ox, -iy), (-ox, -oy), (-ix, -oy)]
    return _closed_lines(points, "F.CrtYd", 0.05, uid)


def _pad_box(text, number):
    """Centre and size on the board of one pad of a .kicad_mod."""
    m = re.search(rf'\(pad "{number}" smd \w+\s*\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)\s*\(size ([-\d.]+) ([-\d.]+)\)', text)
    if not m:
        raise SystemExit(f"upstream footprint has no SMD pad {number}")
    x, y, angle, w, h = (float(v or 0) for v in m.groups())
    return (x, y, h, w) if angle % 180 == 90 else (x, y, w, h)


def _layer_lines(layers):
    """A zone's layer item, wrapped as KiCad saves it."""
    if len(layers) == 1:
        return [f'\t\t(layer "{layers[0]}")']
    lines, line = [], "\t\t(layers"
    for name in layers:
        line += f'"{name}"' if line.endswith("\t") else f' "{name}"'
        if len(line) >= 72:
            lines.append(line)
            line = "\t\t\t"
    if line.strip():
        lines.append(line)
    return lines + ["\t\t)"]


def _rule_area(layers, blocked, points, uid):
    keepout = [f"\t\t\t({item} {'not_allowed' if item in blocked else 'allowed'})"
               for item in ("tracks", "vias", "pads", "copperpour", "footprints")]
    return ["\t(zone", *_layer_lines(layers), f'\t\t(uuid "{uid()}")', '\t\t(name "Antenna Keepout")', "\t\t(hatch full 0.5)",
            "\t\t(connect_pads", "\t\t\t(clearance 0)", "\t\t)", "\t\t(min_thickness 0.25)",
            "\t\t(keepout", *keepout, "\t\t)",
            "\t\t(placement", "\t\t\t(enabled no)", '\t\t\t(sheetname "")', "\t\t)",
            "\t\t(fill", "\t\t\t(thermal_gap 0.5)", "\t\t\t(thermal_bridge_width 0.5)", "\t\t\t(island_removal_mode 0)",
            "\t\t)", "\t\t(polygon", "\t\t\t(pts", f"\t\t\t\t{points}", "\t\t\t)", "\t\t)", "\t)"]


def _antenna_keepout(x, y, w, h, uid, label_at=None):
    """Rule areas around an antenna pad, whose long side points at the body edge, and their label.

    No copper pour on the pad's layer, and no tracks or vias on the layers below it.
    """
    side, inner, outer = 0.3, 0.4, 0.25
    if w > h:
        inward = -1 if x > 0 else 1
        x0, x1 = sorted((x - inward * (w / 2 + outer), x + inward * (w / 2 + inner)))
        y0, y1 = y - h / 2 - side, y + h / 2 + side
    else:
        inward = -1 if y > 0 else 1
        x0, x1 = x - w / 2 - side, x + w / 2 + side
        y0, y1 = sorted((y - inward * (h / 2 + outer), y + inward * (h / 2 + inner)))
    label_x, label_y = label_at or (0, inward * -7.5)
    points = " ".join(f"(xy {_n(px, 3)} {_n(py, 3)})" for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))
    label = ["\t(fp_text user \"Antenna Keepout\"", f"\t\t(at {_n(label_x, 3)} {_n(label_y, 3)} 0)", '\t\t(layer "Cmts.User")',
             f'\t\t(uuid "{uid()}")', "\t\t(effects", "\t\t\t(font", "\t\t\t\t(size 0.5 0.5)",
             "\t\t\t\t(thickness 0.08)", "\t\t\t)", "\t\t)", "\t)"]
    # B.Cu has its own area: sharing one with the inner layers, KiCad drops it on a 2-layer board
    internal = [f"In{n}.Cu" for n in range(1, 31)]
    return (label + _rule_area(["F.Cu"], {"copperpour"}, points, uid)
            + _rule_area(["B.Cu"], {"tracks", "vias"}, points, uid)
            + _rule_area(internal, {"tracks", "vias"}, points, uid))


def derive_footprint(module):
    """Return the upstream footprint named by reuse.footprint, renamed for this module.

    The name, description, tags, Value text, 3D model entries and ids change; the rest is copied,
    except that reuse.footprint.redraw_outline replaces the silkscreen, fab outline and courtyard
    and turns the fab reference along the longer side.
    """
    with open(upstream_path(module["reuse"]["footprint"]["upstream"])) as f:
        text = f.read()
    name = footprint_name(module)

    def replace_once(pattern, repl):
        nonlocal text
        text, count = re.subn(pattern, repl, text, count=1)
        if count != 1:
            raise SystemExit(f"upstream footprint has no match for {pattern!r}")

    replace_once(r'(?m)^\(footprint "[^"]*"', lambda m: f'(footprint "{name}"')
    replace_once(r'(?m)^\t\(descr "[^"]*"\)', lambda m: f'\t(descr "{module["footprint_description"]}")')
    replace_once(r'(?m)^\t\(tags "[^"]*"\)', lambda m: f'\t(tags "{module["tags"]}")')
    replace_once(r'\(property "Value" "[^"]*"', lambda m: f'(property "Value" "{name}"')
    replace_once(r'(?ms)^\t\(model .*?^\t\)$', lambda m: "\n".join(model_lines(name)))
    _u = _make_u(_uuid.UUID(module["uuid_namespace"]))
    text = re.sub(r'\(uuid "[^"]+"\)', lambda m: f'(uuid "{_u()}")', text)
    spec = module["reuse"]["footprint"]
    if not spec.get("redraw_outline"):
        return text

    def is_outline(block):
        return block[0] in ("\t(fp_line", "\t(fp_poly") and any(
            f'\t\t(layer "{layer}")' in block for layer in ("F.SilkS", "F.Fab", "F.CrtYd"))

    lines = text.rstrip("\n").split("\n")
    width, height = spec["body"]
    kept = []
    for block in _fp_blocks(lines):
        if is_outline(block):
            continue
        if height > width and block[0] == '\t(fp_text user "${REFERENCE}"':
            block = [line.replace("(at 0 0 0)", "(at 0 0 90)") for line in block]
        kept += block
    hw, hh = width / 2, height / 2
    sx, sy = hw + SILK_OFFSET, hh + SILK_OFFSET
    pin_x, pin_y = _pad_box(text, "1")[:2]
    if pin_x > 0:
        raise SystemExit("redraw_outline expects pin 1 on the left")
    bevel = min(1.0, min(width, height) / 4)
    fab = [(-hw + bevel, -hh), (hw, -hh), (hw, hh), (-hw, hh), (-hw, -hh + bevel)]
    # New ids follow the copied ones, so the pads keep theirs
    drawn = (_silk_beside_pin1(sx, sy, pin_y, _u) + _closed_lines(fab, "F.Fab", FAB_WIDTH, _u)
             + _stepped_courtyard(hw, hh, sx, pin_y, _u))
    for number in spec.get("antenna_keepout", []):
        drawn += _antenna_keepout(*_pad_box(text, number), _u)
    return "\n".join(_fp_sort([lines[0], *kept, *drawn, lines[-1]])) + "\n"


def _paste_windows(pad, fp, uid):
    """The two solder paste apertures of a pad, side by side along its long axis.

    Their outer edges follow the pad outline at footprint.paste.inset. The windows of pin 1 are
    split along X instead, and the outer one follows the pad's chamfer.
    """
    spec = fp["paste"]
    inset = spec["inset"]
    pin, w, h = pad["pin"], pad["w"], pad["h"]
    px, py = pad["cx"], -pad["cy"]
    ex, ey = w / 2 - inset, h / 2 - inset
    lo, hi = spec["pin1_gap"] if pin == 1 else spec["gap"]
    if pin == 1 or w > h:
        boxes = [(-ex, -ey, lo, ey), (hi, -ey, ex, ey)]
    else:
        boxes = [(-ex, -ey, ex, lo), (-ex, hi, ex, ey)]
    out = []
    for i, (x0, y0, x1, y1) in enumerate(boxes):
        x, y = px + (x0 + x1) / 2, py + (y0 + y1) / 2
        chamfered = pin == 1 and i == 0
        if chamfered:
            # On the inset chamfer, x + y = edge
            edge = fp["pin1_chamfer"] - (w + h) / 2 + inset * math.sqrt(2)
            corners = [(x1, edge - x1), (x1, y1), (x0, y1), (x0, edge - x0)]
            size = (0.5, 0.5)
        else:
            size = (x1 - x0, y1 - y0)
        out += [f'\t(pad "" smd {"custom" if chamfered else "roundrect"}', f"\t\t(at {_n(x, 3)} {_n(y, 3)})",
                f"\t\t(size {_n(size[0], 3)} {_n(size[1], 3)})", '\t\t(layers "F.Paste")']
        if chamfered:
            points = " ".join(f"(xy {_n(cx + px - x, 3)} {_n(cy + py - y, 3)})" for cx, cy in corners)
            out += ["\t\t(options", "\t\t\t(clearance outline)", "\t\t\t(anchor circle)", "\t\t)",
                    "\t\t(primitives", "\t\t\t(gr_poly", "\t\t\t\t(pts", f"\t\t\t\t\t{points}", "\t\t\t\t)",
                    "\t\t\t\t(width 0)", "\t\t\t\t(fill yes)", "\t\t\t)", "\t\t)"]
        else:
            out.append(f'\t\t(roundrect_rratio {spec["rratio"]})')
        out += [f'\t\t(uuid "{uid(f"paste:{pin}:{i}")}")', "\t)"]
    return out


def generate_footprint(module):
    """Build the complete .kicad_mod content string."""
    name = footprint_name(module)
    pin_data = module["pad_data"]
    fp = module["footprint"]

    # KLC-driven parameters

    # ==================================================================
    # KLC F5.2: Fabrication layer requirements
    # Ordered first as other sections reference the mechanical outline
    # ==================================================================

    # KLC F5.2.1.a: Outline uses line width between {0.10mm and 0.15mm}
    # (recommended 0.10mm)
    fab_line_width = FAB_WIDTH

    # KLC F5.2.2.b: Bevel should be 1mm or 25% of package size
    # (whichever is smaller)
    fab_chamfer = 1.0

    # ==================================================================
    # KLC F5.1: Silkscreen layer requirements
    # ==================================================================

    # KLC F5.1.1.a: Text size = 1.00mm
    silk_font_sz = (1, 1)

    # KLC F5.1.1.b: Text thickness = 0.15mm
    silk_font_thickness = 0.15

    # KLC F5.1.4: For SMD footprints, silkscreen must be fully visible
    # after boards assembly (no silkscreen allowed under component)
    #
    # + KLC F5.4: Elements on the graphic layer should not overlap
    silk_offset = SILK_OFFSET

    pads_raw = pin_data["pads"]
    half_w = pin_data["mod_w"] / 2
    half_h = pin_data["mod_h"] / 2

    out = []
    _u = _make_u(_uuid.UUID(module["uuid_namespace"]))

    def w(line, indent=0):
        out.append("\t" * indent + line)

    # ------------------------------------------------------------------
    # Header
    # ------------------------------------------------------------------
    w(f'(footprint "{name}"')
    w('(version 20260206)', 1)
    w('(generator "pcbnew")', 1)
    w('(generator_version "10.0")', 1)
    w('(layer "F.Cu")', 1)
    w(f'(descr "{module["footprint_description"]}")', 1)
    w(f'(tags "{module["tags"]}")', 1)

    # ------------------------------------------------------------------
    # Properties (each with unlocked + uuid)
    # ------------------------------------------------------------------

    def _prop(name, value, at_x, at_y, layer, hide=False, font_sz=silk_font_sz):
        w(f'(property "{name}" "{value}"', 1)
        w(f'(at {_n(at_x)} {_n(at_y)} 0)', 2)
        w('(unlocked yes)', 2)
        w(f'(layer "{layer}")', 2)
        if hide:
            w('(hide yes)', 2)
        w(f'(uuid "{_u()}")', 2)
        w('(effects', 2)
        w('(font', 3)
        w(f'(size {font_sz[0]} {font_sz[1]})', 4)
        w(f'(thickness {silk_font_thickness})', 4)
        w(')', 3)
        w(')', 2)
        w(')', 1)

    text_y = half_h + COURTYARD_OFFSET + 1  # 1 mm beyond the courtyard

    # KLC F5.1.1: Reference Designator must be drawn on F.SilkS layer
    _prop("Reference", "REF**",          0, -text_y, "F.SilkS")

    # KLC F5.2.3: Component value (footprint name) must be displayed on the F.Fab layer
    _prop("Value",     name,             0,  text_y, "F.Fab")

    _prop("Datasheet", "",               0,   0.0, "F.Fab", hide=True,
          font_sz=(1.27, 1.27))
    _prop("Description", "",             0,   0.0, "F.Fab", hide=True,
          font_sz=(1.27, 1.27))

    # ------------------------------------------------------------------
    # Attributes
    # ------------------------------------------------------------------

    # KLC F6.1: Footprint component type must be set to surface mount
    w('(attr smd)', 1)

    w('(duplicate_pad_numbers_are_jumpers no)', 1)

    # ------------------------------------------------------------------
    # KLC F5.1 Silkscreen layer requirements:
    # The silkscreen is printed to the external surface of a PCB to aid
    # in component identification and orientation. Typically this layer
    # contains the component RefDes to locate components on the board
    # after assembly.
    # ------------------------------------------------------------------
    sx = half_w + silk_offset
    sy = half_h + silk_offset

    # KLC F5.1.6: the pin-1 designator is drawn on F.SilkS
    # KLC F5.1: pin 1 is in the corner, so the triangle points at it from the corner
    out += _silk_lines(sx, sy, CORNER_ARROW_SIZE, _u)

    # ------------------------------------------------------------------
    # KLC F5.2: Fabrication layer requirements
    # The fabrication layers are used to display the simplified
    # mechanical outline of components on the PCB.
    # ------------------------------------------------------------------

    # KLC F5.2.2: Footprint polarisation / location of pin-1 is drawn
    fab_verts = [
        (-half_w + fab_chamfer, -half_h               ),    # after chamfer on top edge
        ( half_w,               -half_h               ),    # top-right
        ( half_w,                half_h               ),    # bottom-right
        (-half_w,                half_h               ),    # bottom-left
        (-half_w,              -(half_h - fab_chamfer)),    # left edge up to chamfer
        (-half_w + fab_chamfer, -half_h               ),    # close back to start
    ]
    for i in range(len(fab_verts) - 1):
        (x1, y1), (x2, y2) = fab_verts[i], fab_verts[i + 1]
        w('(fp_line', 1)
        w(f'(start {_n(x1, 3)} {_n(y1, 3)})', 2)
        w(f'(end {_n(x2, 3)} {_n(y2, 3)})', 2)
        w('(stroke', 2)
        w(f'(width {fab_line_width})', 3)
        w('(type solid)', 3)
        w(')', 2)
        w('(layer "F.Fab")', 2)
        w(f'(uuid "{_u()}")', 2)
        w(')', 1)

    # ------------------------------------------------------------------
    # F5.3 Courtyard layer requirements:
    # The component courtyard is defined as the smallest rectangular
    # area that provides a minimum electrical and mechanical clearance
    # around the combined component body and land pattern boundaries. It
    # is allowed to create a contoured courtyard area using a polygon
    # instead of a simple rectangle. (IPC-7351C)
    #
    # The courtyard should include any extra required clearance for
    # mating connectors (for example).
    # ------------------------------------------------------------------
    out += _corner_courtyard(half_w, half_h, sx, sy, CORNER_ARROW_SIZE, _u)

    # ------------------------------------------------------------------
    # User reference text on F.Fab
    # ------------------------------------------------------------------
    w('(fp_text user "${REFERENCE}"', 1)
    w('(at 0 0 90)', 2)  # KLC F5.2.4: along the longer side
    w('(unlocked yes)', 2)
    w('(layer "F.Fab")', 2)
    w(f'(uuid "{_u()}")', 2)
    w('(effects', 2)
    w('(font', 3)
    w(f'(size {silk_font_sz[0]} {silk_font_sz[1]})', 4)
    w(f'(thickness {silk_font_thickness})', 4)
    w(')', 3)
    w(')', 2)
    w(')', 1)

    # ------------------------------------------------------------------
    # Copper pads, each with its own paste windows
    # ------------------------------------------------------------------
    for pad in pads_raw:
        pin, pw, ph = pad["pin"], pad["w"], pad["h"]
        x, y = pad["cx"], -pad["cy"]   # negate Y for KiCad footprint coords
        short = min(pw, ph)
        w(f'(pad "{pin}" smd roundrect', 1)
        w(f'(at {_n(x, 3)} {_n(y, 3)})', 2)
        w(f'(size {_n(pw, 3)} {_n(ph, 3)})', 2)
        w('(layers "F.Cu" "F.Mask")', 2)
        w(f'(roundrect_rratio {_n(min(0.25, PAD_RADIUS / short))})', 2)
        if pin == 1:
            w(f'(chamfer_ratio {_n(fp["pin1_chamfer"] / short)})', 2)
            w('(chamfer top_left)', 2)
        w(f'(uuid "{_u(f"pad:{pin}")}")', 2)
        w(')', 1)
        out += _paste_windows(pad, fp, _u)

    for keepout in fp.get("antenna_keepout", []):
        pad = next(p for p in pads_raw if p["pin"] == keepout["pad"])
        out += _antenna_keepout(pad["cx"], -pad["cy"], pad["w"], pad["h"], _u, keepout["label"])

    # ------------------------------------------------------------------
    # Module mechanical hole references on Dwgs.User
    # (module has alignment holes but PCB does not need NPTH drills)
    # ------------------------------------------------------------------
    for hx, hy in fp["alignment_holes"]:
        r = fp["alignment_hole_radius"]
        w('(fp_circle', 1)
        w(f'(center {_n(hx)} {_n(hy)})', 2)
        w(f'(end {_n(hx + r)} {_n(hy)})', 2)
        w('(stroke', 2)
        w('(width 0.1)', 3)
        w('(type solid)', 3)
        w(')', 2)
        w('(fill no)', 2)
        w('(layer "Dwgs.User")', 2)
        w(f'(uuid "{_u()}")', 2)
        w(')', 1)

    # ------------------------------------------------------------------
    # Ground stitching vias (2 per pad, +/-0.5 mm along long axis)
    # ------------------------------------------------------------------
    pad_by_pin = {p["pin"]: p for p in pads_raw}

    for vp in sorted(fp["via_pins"]):
        pad = pad_by_pin[vp]
        vx0 = pad["cx"]
        vy0 = -pad["cy"]
        pw  = pad["w"]
        ph  = pad["h"]

        if pw >= ph:
            # long axis is X
            offsets = [(vx0 - 0.5, vy0), (vx0 + 0.5, vy0)]
        else:
            # long axis is Y
            offsets = [(vx0, vy0 - 0.5), (vx0, vy0 + 0.5)]

        for vi, (vx, vy) in enumerate(offsets):
            w(f'(pad "{pad["pin"]}" thru_hole circle', 1)
            w(f'(at {_n(vx, 2)} {_n(vy, 2)})', 2)
            w('(size 0.5 0.5)', 2)
            w('(drill 0.2)', 2)
            w('(property pad_prop_mechanical)', 2)  # KLC F6.3: through-hole pads of an SMD footprint
            w('(layers "*.Cu")', 2)
            w('(remove_unused_layers no)', 2)
            w(f'(uuid "{_u(f"via:{vp}:{vi}")}")', 2)
            w(')', 1)

    # ------------------------------------------------------------------
    # 3D model + footer
    # ------------------------------------------------------------------
    w('(embedded_fonts no)', 1)
    out += model_lines(name)
    w(')')

    return "\n".join(_fp_sort(out)) + "\n"


def standoff_pads(spec, holes, _u, pin=""):
    """Return the pad blocks of the upstream standoff footprint, repeated at each hole.

    The upstream solder ring is numbered "1", which would join connector pin 1, so it takes `pin`
    instead: a ground pin bonds the standoff to GND, and an empty number leaves it without a net. Its
    three small circle pads lie inside the ring pad's own outline, so they are dropped; the ring is
    then one pad.
    """
    with open(upstream_path(spec["upstream"])) as f:
        lines = f.read().rstrip("\n").split("\n")
    blocks = []
    for line in lines:
        if line.startswith("\t(") and not line.startswith("\t\t"):
            blocks.append([])
        if blocks:
            blocks[-1].append(line)
    pads = ["\n".join(b) for b in blocks if _kind(b) == "pad" and not b[0].startswith('\t(pad "1" smd circle')]
    if not pads:
        raise SystemExit(f"{spec['upstream']}: no pads")
    out = []
    for h, (hx, hy) in enumerate(holes):
        for i, pad in enumerate(pads):
            pad = re.sub(r'(?m)^\t\t\(at (\S+) (\S+)\)',
                         lambda m: f"\t\t(at {_n(float(m[1]) + hx)} {_n(float(m[2]) + hy)})", pad, count=1)
            pad = re.sub(r'^\t\(pad "1"', f'\t(pad "{pin}"', pad)
            uid = f'(uuid "{_u(f"standoff:{h}:{i}")}")'
            if "(uuid" in pad:
                pad = re.sub(r'\(uuid "[^"]+"\)', uid, pad)
            else:
                pad = re.sub(r'\n\t\)$', f"\n\t\t{uid}\n\t)", pad)
            out.extend(pad.split("\n"))
    return out


def generate_connector_footprint(module, variant=None):
    """Build the .kicad_mod of a board-to-board connector whose module mounts on two standoffs.

    The origin is the centre of the pad array, so a placement file reports the connector's
    position. The module outline, mounting holes and keep-outs are drawn relative to it.
    """
    fp = module["footprint"]
    spec = fp["variants"][variant] if variant else None
    name = footprint_name(module, variant)
    descr = spec["description"] if spec else module["footprint_description"]
    tags = module["tags"] + (f" {spec['tags']}" if spec else "")
    holes = fp["mounting_holes"]
    (ex0, ey0), (ex1, ey1) = fp["envelope"]
    (cx0, cy0), (cx1, cy1) = fp["courtyard"]
    embedded = bool(spec and "upstream" in spec)
    holes_drilled = spec is None
    (bx0, by0), (bx1, by1) = fp["body"]

    # KLC parameters, as in generate_footprint
    fab_width, silk_width, crt_width, thickness = 0.1, 0.12, 0.05, 0.15
    layers_smd = '"F.Cu" "F.Mask" "F.Paste"'

    out = []
    # Each variant has its own ids
    _u = _make_u(_uuid.uuid5(_uuid.UUID(module["uuid_namespace"]), name))

    def w(line, indent=0):
        out.append("\t" * indent + line)

    def prop(prop_name, value, x, y, layer, hide=False, size=1.0):
        w(f'(property "{prop_name}" "{value}"', 1)
        w(f'(at {_n(x)} {_n(y)} 0)', 2)
        w('(unlocked yes)', 2)
        w(f'(layer "{layer}")', 2)
        if hide:
            w('(hide yes)', 2)
        w(f'(uuid "{_u()}")', 2)
        w('(effects', 2)
        w('(font', 3)
        w(f'(size {size} {size})', 4)
        w(f'(thickness {thickness})', 4)
        w(')', 3)
        w(')', 2)
        w(')', 1)

    def line(x1, y1, x2, y2, layer, width):
        w('(fp_line', 1)
        w(f'(start {_n(x1, 3)} {_n(y1, 3)})', 2)
        w(f'(end {_n(x2, 3)} {_n(y2, 3)})', 2)
        w('(stroke', 2)
        w(f'(width {width})', 3)
        w('(type solid)', 3)
        w(')', 2)
        w(f'(layer "{layer}")', 2)
        w(f'(uuid "{_u()}")', 2)
        w(')', 1)

    def rect(x0, y0, x1, y1, layer, width):
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            line(*a, *b, layer, width)

    def circle(x, y, radius, layer, width, fill=False):
        w('(fp_circle', 1)
        w(f'(center {_n(x)} {_n(y)})', 2)
        w(f'(end {_n(x + radius)} {_n(y)})', 2)
        w('(stroke', 2)
        w(f'(width {width})', 3)
        w('(type solid)', 3)
        w(')', 2)
        w(f'(fill {"yes" if fill else "no"})', 2)
        w(f'(layer "{layer}")', 2)
        w(f'(uuid "{_u()}")', 2)
        w(')', 1)

    def text(value, x, y, layer, size):
        w(f'(fp_text user "{value}"', 1)
        w(f'(at {_n(x)} {_n(y)} 0)', 2)
        w('(unlocked yes)', 2)
        w(f'(layer "{layer}")', 2)
        w(f'(uuid "{_u()}")', 2)
        w('(effects', 2)
        w('(font', 3)
        w(f'(size {size} {size})', 4)
        w(f'(thickness {thickness if size >= 1 else 0.1})', 4)
        w(')', 3)
        w(')', 2)
        w(')', 1)

    w(f'(footprint "{name}"')
    w('(version 20260206)', 1)
    w('(generator "pcbnew")', 1)
    w('(generator_version "10.0")', 1)
    w('(layer "F.Cu")', 1)
    w(f'(descr "{descr}")', 1)
    w(f'(tags "{tags}")', 1)

    mid_x = (ex0 + ex1) / 2
    prop("Reference", "REF**", (cx0 + cx1) / 2, cy0 - 1.0, "F.SilkS")
    prop("Value", name, (cx0 + cx1) / 2, ey1 + 1.0, "F.Fab")
    prop("Datasheet", "", 0, 0, "F.Fab", hide=True, size=1.27)
    prop("Description", "", 0, 0, "F.Fab", hide=True, size=1.27)
    w('(attr smd)', 1)
    w('(duplicate_pad_numbers_are_jumpers no)', 1)

    # Socket body outline; the key tab marks the pin 1 end
    shoulder, key_y = fp["body_key"]["shoulder_x"], fp["body_key"]["width"] / 2

    def key_end(d):
        """The pin 1 end of the body, moved outward by d."""
        x0, x1, y = bx0 - d, shoulder - d, key_y + d
        return [(x1, by0), (x1, -y), (x0, -y), (x0, y), (x1, y), (x1, by1)]

    verts = [*key_end(0), (bx1, by1), (bx1, by0), (shoulder, by0)]
    for (x1, y1), (x2, y2) in zip(verts, verts[1:]):
        line(x1, y1, x2, y2, "F.Fab", fab_width)
    text("${REFERENCE}", (bx0 + bx1) / 2, 0, "F.Fab", 1.0)

    # The silkscreen's inner edge is on the connector outline; the long sides would cross the pads
    silk_d = silk_width / 2
    silk = key_end(silk_d)
    for a, b in [*zip(silk, silk[1:]), ((bx1 + silk_d, by0), (bx1 + silk_d, by1))]:
        line(*a, *b, "F.SilkS", silk_width)
    # The pin 1 marker is the one on the KiCad RF_Module ESP-12E footprint (0.48 x 0.336 mm), just
    # outside pad 1 and pointing at it
    p1 = min(module["pad_data"]["pads"], key=lambda p: p["pin"])
    tip = p1["y"] + p1["h"] / 2 + 0.3
    tri = [(p1["x"], tip), (p1["x"] - 0.24, tip + 0.336), (p1["x"] + 0.24, tip + 0.336), (p1["x"], tip)]
    w('(fp_poly', 1)
    w('(pts', 2)
    w(' '.join(f'(xy {_n(x, 3)} {_n(y, 3)})' for x, y in tri), 3)
    w(')', 2)
    w('(stroke', 2)
    w(f'(width {silk_width})', 3)
    w('(type solid)', 3)
    w(')', 2)
    w('(fill yes)', 2)
    w('(layer "F.SilkS")', 2)
    w(f'(uuid "{_u()}")', 2)
    w(')', 1)

    # The courtyard covers the socket and, where hardware is drilled or soldered, a circle at each hole
    # on the side of the board where the hardware sits
    rect(cx0, cy0, cx1, cy1, "F.CrtYd", crt_width)
    radii = spec if embedded else fp
    front_radius = radii["courtyard_radius" if embedded else "hole_courtyard_radius"]
    back_radius = radii["back_courtyard_radius" if embedded else "hole_back_courtyard_radius"]
    for crt_layer, crt_radius in (("F.CrtYd", front_radius), ("B.CrtYd", back_radius)):
        for hx, hy in holes:
            w('(fp_circle', 1)
            w(f'(center {_n(hx)} {_n(hy)})', 2)
            w(f'(end {_n(hx + crt_radius)} {_n(hy)})', 2)
            w('(stroke', 2)
            w(f'(width {crt_width})', 3)
            w('(type default)', 3)
            w(')', 2)
            w('(fill no)', 2)
            w(f'(layer "{crt_layer}")', 2)
            w(f'(uuid "{_u()}")', 2)
            w(')', 1)

    # The envelope is both the module's mechanical outline and the clearance limit, so it is on F.Fab and Dwgs.User.
    # Drawings: height zones, RF connector and the standoff positions. Notes are all caps.
    for layer in ("F.Fab", "Dwgs.User"):
        rect(ex0, ey0, ex1, ey1, layer, fab_width)
    zone = fp["height_zones"]
    band_y = zone["connector_band_y"]
    line(ex0, band_y, ex1, band_y, "Dwgs.User", fab_width)

    def stack(lines, x, y, size):
        """One text element with its anchor on the 1 mm grid; KiCad sets the line spacing."""
        text("\\n".join(lines), round(x), round(y), "Dwgs.User", size)

    rf = fp["rf_connector"]
    cx, cy = rf["center"]
    half = rf["body"] / 2
    rect(cx - half, cy - half, cx + half, cy + half, "Dwgs.User", fab_width)
    circle(cx, cy, rf["shell"] / 2, "Dwgs.User", fab_width)
    circle(cx, cy, (rf["contact"] - fab_width) / 2, "Dwgs.User", fab_width, fill=True)
    band_mid = (band_y + ey1) / 2
    stack([f"{zone['module']} MM CLEARANCE UNDER MODULE"], mid_x, (ey0 + band_y) / 2, 0.7)
    stack([f"{zone['connector']} MM", "CLEARANCE"], (cx1 + ex1) / 2, band_mid, 0.6)
    stack([f"{zone['rf']} MM", "CLEARANCE", "UNDER RF", "CONNECTOR/", "CABLE"],
          (ex0 + cx - half) / 2, band_mid, 0.6)
    for hx, hy in [] if embedded else holes:
        w('(fp_circle', 1)
        w(f'(center {_n(hx)} {_n(hy)})', 2)
        w(f'(end {_n(hx + fp["keepout_diameter"] / 2)} {_n(hy)})', 2)
        w('(stroke', 2)
        w(f'(width {fab_width})', 3)
        w('(type solid)', 3)
        w(')', 2)
        w('(fill no)', 2)
        w('(layer "Dwgs.User")', 2)
        w(f'(uuid "{_u()}")', 2)
        w(')', 1)
        line(hx - 3.2, hy, hx + 3.2, hy, "Dwgs.User", fab_width)
        line(hx, hy - 3.2, hx, hy + 3.2, "Dwgs.User", fab_width)

    if not embedded:
        # One note for the hardware, midway between the holes. Each leader is a horizontal tail, then a
        # 45 degree run to an arrow tip on the grid just outside the hole and clear of the crosshair arms
        note = fp["hardware_note"]
        size, tail = 0.7, 1.0
        nx = round(sum(h[0] for h in holes) / len(holes))
        ny = round(holes[0][1] + 2.5)
        stack(note, nx, ny, size)
        for hx, hy in holes:
            side = 1 if hx < nx else -1
            tip_x, tip_y = round(hx + side * 1.5), round(hy + 1.5)
            x1 = tip_x + side * (ny - tip_y)
            x0 = x1 + side * tail
            if max(len(s) for s in note) * size * 0.99 / 2 + 0.3 > abs(x0 - nx):
                raise SystemExit("hardware_note is too wide for its leaders")
            line(x0, ny, x1, ny, "Dwgs.User", fab_width)
            line(x1, ny, tip_x, tip_y, "Dwgs.User", fab_width)
            ux, uy = -side * math.sqrt(0.5), -math.sqrt(0.5)
            for sign in (-1, 1):
                ang = math.radians(20) * sign
                bx = -(ux * math.cos(ang) - uy * math.sin(ang)) * 0.7
                by = -(ux * math.sin(ang) + uy * math.cos(ang)) * 0.7
                line(tip_x, tip_y, tip_x + bx, tip_y + by, "Dwgs.User", fab_width)

    for pad in module["pad_data"]["pads"]:
        w(f'(pad "{pad["pin"]}" smd roundrect', 1)
        w(f'(at {_n(pad["x"], 3)} {_n(pad["y"], 3)})', 2)
        w(f'(size {_n(pad["w"], 3)} {_n(pad["h"], 3)})', 2)
        w(f'(layers {layers_smd})', 2)
        w('(roundrect_rratio 0.25)', 2)
        w(f'(solder_paste_margin {fp["paste_margin"]})', 2)
        w(f'(uuid "{_u(f"pad:{pad["pin"]}")}")', 2)
        w(')', 1)

    if embedded:
        out.extend(standoff_pads(spec, holes, _u, str(fp.get("hole_pad", {}).get("pin", ""))))
    elif holes_drilled:
        plated = fp.get("hole_pad")
        for h, (hx, hy) in enumerate(holes):
            if plated:
                # Numbered as a ground pin so the hardware bonds the module case to GND
                w(f'(pad "{plated["pin"]}" thru_hole circle', 1)
                w(f'(at {_n(hx)} {_n(hy)})', 2)
                w(f'(size {plated["size"]} {plated["size"]})', 2)
            else:
                w('(pad "" np_thru_hole circle', 1)
                w(f'(at {_n(hx)} {_n(hy)})', 2)
                w(f'(size {fp["hole_drill"]} {fp["hole_drill"]})', 2)
            w(f'(drill {fp["hole_drill"]})', 2)
            w('(layers "*.Cu" "*.Mask")', 2)
            if plated:
                w('(remove_unused_layers no)', 2)
            w(f'(uuid "{_u(f"hole:{h}")}")', 2)
            w(')', 1)

    w('(embedded_fonts no)', 1)
    out += model_lines(name)
    w(')')
    return "\n".join(_fp_sort(out)) + "\n"


# ---------------------------------------------------------------------------
# Symbol
# ---------------------------------------------------------------------------
# Geometry constants (all in mm, KiCad symbol coords: +Y up)
# ---------------------------------------------------------------------------
SPACING    = 2.54
PIN_LENGTH = 2.54
FONT_SIZE  = 1.27

BODY_LEFT   = -15.24
BODY_RIGHT  =  15.24

# Left / right pin stub X
LEFT_X  = BODY_LEFT  - PIN_LENGTH
RIGHT_X = BODY_RIGHT + PIN_LENGTH


class _Geometry:
    """Symbol outline and pin row positions, derived from the module's layouts."""

    def __init__(self, left_layout, right_layout, margin_rows):
        n_rows = len(left_layout)
        # Left rows are centred on y = 0, topmost first
        self.left_y = [(n_rows - 1) / 2.0 * SPACING - i * SPACING for i in range(n_rows)]
        # Room above and below for the power pin names
        self.body_top = self.left_y[0] + margin_rows * SPACING
        # Right rows are top-aligned with the left side
        self.right_y = [self.left_y[0] - i * SPACING for i in range(len(right_layout))]
        self.body_bottom = min(self.left_y[-1], self.right_y[-1]) - margin_rows * SPACING
        # Centre the body on the origin; an odd shift in half rows would move the pins off the grid
        if round(-(self.body_top + self.body_bottom) / SPACING) % 2:
            self.body_bottom -= SPACING
        shift = -(self.body_top + self.body_bottom) / 2.0
        self.body_top += shift
        self.body_bottom += shift
        self.left_y = [y + shift for y in self.left_y]
        self.right_y = [y + shift for y in self.right_y]
        self.top_y = self.body_top + SPACING
        self.bottom_y = self.body_bottom - SPACING


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _r(v):
    """Format a float to 2 decimal places to avoid FP noise."""
    return _n(v, 2)


def _unstack(number):
    """Return the pin numbers covered by a plain or native-stack number."""
    if not number.startswith("["):
        return [number]
    out = []
    for part in number[1:-1].split(","):
        lo, _, hi = part.partition("-")
        out.extend(range(int(lo), int(hi or lo) + 1))
    return out


def _stack(numbers):
    """Return the native pin stack number for a sorted list of pin numbers."""
    runs, i = [], 0
    while i < len(numbers):
        j = i
        while j + 1 < len(numbers) and numbers[j + 1] == numbers[j] + 1:
            j += 1
        if j - i >= 2:
            runs.append(f"{numbers[i]}-{numbers[j]}")
        else:
            runs.extend(str(n) for n in numbers[i:j + 1])
        i = j + 1
    return "[" + ",".join(runs) + "]"


def _pin(pin_type, name, number, x, y, angle, hidden=False):
    """Return the s-expression block for one KiCad symbol pin."""
    hide = "\n\t\t\t\t(hide yes)" if hidden else ""
    return (
        f"\t\t\t(pin {pin_type} line\n"
        f"\t\t\t\t(at {_r(x)} {_r(y)} {angle})\n"
        f"\t\t\t\t(length {PIN_LENGTH}){hide}\n"
        f"\t\t\t\t(name \"{name}\"\n"
        f"\t\t\t\t\t(effects\n"
        f"\t\t\t\t\t\t(font\n"
        f"\t\t\t\t\t\t\t(size {FONT_SIZE} {FONT_SIZE})\n"
        f"\t\t\t\t\t\t)\n"
        f"\t\t\t\t\t)\n"
        f"\t\t\t\t)\n"
        f"\t\t\t\t(number \"{number}\"\n"
        f"\t\t\t\t\t(effects\n"
        f"\t\t\t\t\t\t(font\n"
        f"\t\t\t\t\t\t\t(size {FONT_SIZE} {FONT_SIZE})\n"
        f"\t\t\t\t\t\t)\n"
        f"\t\t\t\t\t)\n"
        f"\t\t\t\t)\n"
        f"\t\t\t)"
    )


def _pin_sort_key(block):
    """Sort native pin stacks after plain pins, each group by number."""
    stacked, first = re.search(r'\(number "(\[?)(\d+)', block).groups()
    return bool(stacked), int(first)


def _property(name, value, x, y, hidden=False, justify=None):
    """Return one property s-expression block."""
    align = f"\t\t\t\t(justify {justify})\n" if justify else ""
    hide = "\t\t\t(hide yes)\n" if hidden else ""
    return (
        f"\t\t(property \"{name}\" \"{value}\"\n"
        f"\t\t\t(at {_r(x)} {_r(y)} 0)\n"
        f"\t\t\t(show_name no)\n"
        f"\t\t\t(do_not_autoplace no)\n"
        f"{hide}"
        f"\t\t\t(effects\n"
        f"\t\t\t\t(font\n"
        f"\t\t\t\t\t(size {FONT_SIZE} {FONT_SIZE})\n"
        f"\t\t\t\t)\n"
        f"{align}"
        f"\t\t\t)\n"
        f"\t\t)"
    )


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------
def _symbol_block(module):
    """Return the s-expression text of one symbol, without a trailing newline."""
    name = module["name"]
    sym = module["symbol"]
    derived = "extends" in module
    g = _Geometry(sym["left_layout"], sym["right_layout"], sym.get("margin_rows", 4))
    signals = {int(p): v for p, v in sym["signals"].items()}
    parts = []

    parts.append(f"\t(symbol \"{name}\"\n\t\t(extends \"{module['extends']}\")" if derived else
        f"\t(symbol \"{name}\"\n"
        "\t\t(exclude_from_sim no)\n"
        "\t\t(in_bom yes)\n"
        "\t\t(on_board yes)\n"
        "\t\t(in_pos_files yes)\n"
        "\t\t(duplicate_pin_numbers_are_jumpers no)"
    )

    ref_y = g.body_top + 1.27    # just above the body rectangle
    parts.append(_property("Reference",   "U",  BODY_LEFT,  ref_y, justify="left"))
    parts.append(_property("Value",       name, BODY_RIGHT, ref_y, justify="right"))
    parts.append(_property("Footprint",   f"{LIB}:{footprint_name(module)}", 0, -5.08, hidden=True))
    parts.append(_property("Datasheet",   module["datasheet"], 0, -7.62, hidden=True))
    parts.append(_property("Description", module["description"], 0, 0, hidden=True))
    parts.append(_property("ki_keywords", module["keywords"], 0, 0, hidden=True))
    parts.append(_property("ki_fp_filters", module["ki_fp_filters"], 0, 0, hidden=True))
    if derived:
        return "\n".join([*parts, "\t\t(embedded_fonts no)", "\t)"])

    # --- unit-0 drawing: body rectangle ---
    parts.append(
        f"\t\t(symbol \"{name}_0_1\"\n"
        f"\t\t\t(rectangle\n"
        f"\t\t\t\t(start {_r(BODY_LEFT)} {_r(g.body_top)})\n"
        f"\t\t\t\t(end {_r(BODY_RIGHT)} {_r(g.body_bottom)})\n"
        f"\t\t\t\t(stroke\n"
        f"\t\t\t\t\t(width 0.254)\n"
        f"\t\t\t\t\t(type default)\n"
        f"\t\t\t\t)\n"
        f"\t\t\t\t(fill\n"
        f"\t\t\t\t\t(type background)\n"
        f"\t\t\t\t)\n"
        f"\t\t\t)\n"
        f"\t\t)"
    )

    # --- unit-1 pins ---
    pins = []

    for i, pin_num in enumerate(sym["left_layout"]):
        if pin_num is None:
            continue
        pin_name, ptype = signals[pin_num]
        pins.append(_pin(ptype, pin_name, str(pin_num), LEFT_X, g.left_y[i], 0))

    for i, pin_num in enumerate(sym["right_layout"]):
        if pin_num is None:
            continue
        pin_name, ptype = signals[pin_num]
        pins.append(_pin(ptype, pin_name, str(pin_num), RIGHT_X, g.right_y[i], 180))

    # Power groups: one native pin stack per net
    for net, group in sym["power"].items():
        numbers = group["pins"]
        number = str(numbers[0]) if len(numbers) == 1 else _stack(numbers)
        pins.append(_pin("power_in", net, number, group["top_x"], g.top_y, 270))

    pins.append(_pin("power_in", "GND", _stack(sym["gnd"]), 0, g.bottom_y, 90))

    # NC pins: hidden, spread in a grid inside the body
    nc_cols = 6
    nc_x0 = BODY_LEFT + 2.54
    nc_y0 = g.body_top - 2.54
    for idx, p in enumerate(sym.get("nc", [])):
        col = idx % nc_cols
        row = idx // nc_cols
        nx = nc_x0 + col * 2.54
        ny = nc_y0 - row * 2.54
        pins.append(_pin("no_connect", "NC", str(p), nx, ny, 270, hidden=True))

    pins.sort(key=_pin_sort_key)

    unit1 = f"\t\t(symbol \"{name}_1_1\"\n"
    unit1 += "\n".join(pins)
    unit1 += "\n\t\t)"
    parts.append(unit1)

    parts.append("\t\t(embedded_fonts no)")
    parts.append("\t)")
    return "\n".join(parts)


def generate_symbols(modules):
    """Build the complete .kicad_sym content string for the given modules."""
    header = (
        "(kicad_symbol_lib\n"
        "\t(version 20251024)\n"
        "\t(generator \"kicad_symbol_editor\")\n"
        "\t(generator_version \"10.0\")"
    )
    names = {m["name"] for m in modules}
    for m in modules:
        if m.get("extends", m["name"]) not in names:
            raise SystemExit(f"symbol {m['name']} needs {m['extends']} in the library")
    # KiCad saves derived symbols after all others
    blocks = [_symbol_block(m) for m in sorted(modules, key=lambda m: ("extends" in m, m["name"]))]
    return "\n".join([header] + blocks + [")"]) + "\n"


def main_footprint(module_path, out_path, variant=None):
    module = load_module(module_path)
    if module["footprint"].get("kind") == "connector":
        content = generate_connector_footprint(module, variant)
    elif variant:
        raise SystemExit(f"{module['name']}: footprint variants need footprint.kind connector")
    elif "footprint" in module.get("reuse", {}):
        content = derive_footprint(module)
    else:
        content = generate_footprint(module)
    _write(out_path, content)
    print(f"Footprint written to {out_path}")

    expect = (module["footprint"]["variants"][variant] if variant else {}).get("expect") or module["footprint"]["expect"]
    counts = {
        "smd": len(re.findall(r'\(pad "[0-9]+" smd', content)),
        "npth": content.count("np_thru_hole"),
        "vias": len(re.findall(r'\(pad "[^"]*" thru_hole circle', content)),
    }
    print(f"SMD pads:     {counts['smd']}  (expected {expect['smd']})")
    print(f"NPTH holes:   {counts['npth']}  (expected {expect['npth']})")
    print(f"Vias:         {counts['vias']}  (expected {expect['vias']})")
    for key, want in expect.items():
        assert counts[key] == want, f"Expected {want} {key}, got {counts[key]}"
    print("All counts OK.")


def main_symbol(module_paths, out_path):
    modules = [load_module(p) for p in module_paths]
    content = generate_symbols(modules)
    _write(out_path, content)
    print(f"Symbol library written to {out_path}")

    for module in modules:
        block = _symbol_block(module)
        pin_count = sum(len(_unstack(n)) for n in re.findall(r'\(number "([^"]+)"', block))
        want = 0 if "extends" in module else module["symbol"]["expect_pins"]
        print(f"{module['name']}: {pin_count} pins (expected {want})")
        assert pin_count == want, f"{module['name']}: expected {want} pins, got {pin_count}"
    print("Pin counts OK.")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    fp = sub.add_parser("footprint")
    fp.add_argument("--module", required=True)
    fp.add_argument("--variant", help="footprint.variants key; omit for the default footprint")
    fp.add_argument("--out", required=True)
    sym = sub.add_parser("symbol")
    sym.add_argument("--module", action="append", required=True)
    sym.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.cmd == "footprint":
        main_footprint(args.module, args.out, args.variant)
    else:
        main_symbol(args.module, args.out)


if __name__ == "__main__":
    main()

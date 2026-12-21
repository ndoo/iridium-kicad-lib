"""Path, glyph and SVG helpers shared by the module label generators.

A sub-path is a list of ('M'|'L'|'C', points).
"""

import argparse
import importlib.util
import math
import os
import re
import xml.etree.ElementTree as ET

import uharfbuzz as hb
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse(d):
    """Path 'd' -> list of sub-paths, each a list of ('M'|'L'|'C', points)."""
    tok = re.findall(r"[MLCZ]|-?\d+\.?\d*(?:[eE][+-]?\d+)?", d)
    subs, cur, cmd, i = [], None, None, 0
    while i < len(tok):
        if tok[i] in "MLCZ":
            cmd = tok[i]
            i += 1
        if cmd == "M":
            cur = [("M", [(float(tok[i]), float(tok[i + 1]))])]
            subs.append(cur)
            i += 2
            cmd = "L"
        elif cmd == "L":
            cur.append(("L", [(float(tok[i]), float(tok[i + 1]))]))
            i += 2
        elif cmd == "C":
            cur.append(("C", [(float(tok[i + k]), float(tok[i + k + 1])) for k in (0, 2, 4)]))
            i += 6
        else:
            cmd = None
    return subs


def arcs_to_curves(d):
    """Rewrite an absolute M/L/H/V/A/C/Z path using only M/L/C/Z (arcs become cubic Beziers)."""
    tok = re.findall(r"[MLHVACZ]|-?\d+\.?\d*(?:[eE][+-]?\d+)?", d)
    out, i, cmd, cx, cy, sx, sy = [], 0, None, 0.0, 0.0, 0.0, 0.0
    f = lambda v: "%.6f" % v
    while i < len(tok):
        if tok[i] in "MLHVACZ":
            cmd = tok[i]
            i += 1
            if cmd == "Z":
                out.append("Z")
                cx, cy = sx, sy
                continue
        if cmd == "M":
            cx, cy = float(tok[i]), float(tok[i + 1])
            sx, sy = cx, cy
            out.append(f"M {f(cx)} {f(cy)}")
            i += 2
            cmd = "L"
        elif cmd == "L":
            cx, cy = float(tok[i]), float(tok[i + 1])
            out.append(f"L {f(cx)} {f(cy)}")
            i += 2
        elif cmd == "H":
            cx = float(tok[i])
            out.append(f"L {f(cx)} {f(cy)}")
            i += 1
        elif cmd == "V":
            cy = float(tok[i])
            out.append(f"L {f(cx)} {f(cy)}")
            i += 1
        elif cmd == "C":
            out.append("C " + " ".join(f(float(t)) for t in tok[i:i + 6]))
            cx, cy = float(tok[i + 4]), float(tok[i + 5])
            i += 6
        elif cmd == "A":
            rx, ry, rot, large, sweep, x, y = (float(t) for t in tok[i:i + 7])
            i += 7
            if rx != ry or rot != 0:
                raise ValueError("only circular arcs are supported")
            # endpoint -> centre parameterisation
            dx, dy = (cx - x) / 2, (cy - y) / 2
            r = rx
            q = dx * dx + dy * dy
            if q > r * r:
                r = math.sqrt(q)
            k = math.sqrt(max(r * r / q - 1, 0)) if q else 0
            if bool(large) == bool(sweep):
                k = -k
            ccx = k * dy + (cx + x) / 2
            ccy = -k * dx + (cy + y) / 2
            a0 = math.atan2(cy - ccy, cx - ccx)
            a1 = math.atan2(y - ccy, x - ccx)
            da = a1 - a0
            if sweep and da < 0:
                da += 2 * math.pi
            if not sweep and da > 0:
                da -= 2 * math.pi
            n = max(1, math.ceil(abs(da) / (math.pi / 2) - 1e-9))
            step = da / n
            t = 4 / 3 * math.tan(step / 4)
            for s in range(n):
                b0, b1 = a0 + s * step, a0 + (s + 1) * step
                p0 = (ccx + r * math.cos(b0), ccy + r * math.sin(b0))
                p3 = (ccx + r * math.cos(b1), ccy + r * math.sin(b1))
                p1 = (p0[0] - t * r * math.sin(b0), p0[1] + t * r * math.cos(b0))
                p2 = (p3[0] + t * r * math.sin(b1), p3[1] - t * r * math.cos(b1))
                out.append("C " + " ".join(f(v) for v in (*p1, *p2, *p3)))
            cx, cy = x, y
    return " ".join(out)


def flatten(sub, n=24):
    pts = [sub[0][1][0]]
    for cmd, p in sub[1:]:
        if cmd == "L":
            pts.append(p[0])
        else:
            (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts[-1], *p
            for k in range(1, n + 1):
                t = k / n
                u = 1 - t
                pts.append((u**3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t**3 * x3,
                            u**3 * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t**3 * y3))
    return pts


def inside(pt, poly):
    x, y = pt
    ins, j = False, len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            ins = not ins
        j = i
    return ins


def to_d(sub, fmt):
    return " ".join(cmd + " " + " ".join(fmt(x, y) for x, y in pts) for cmd, pts in sub) + " Z"


def group_paths(subs, fmt):
    """One 'd' string per outer contour (even nesting depth), followed by its direct holes."""
    polys = [flatten(s) for s in subs]
    depth = [sum(inside(polys[i][0], polys[j]) for j in range(len(subs)) if j != i)
             for i in range(len(subs))]
    out = []
    for i, s in enumerate(subs):
        if depth[i] % 2:
            continue
        d = to_d(s, fmt)
        for j, h in enumerate(subs):
            if j != i and depth[j] == depth[i] + 1 and inside(polys[j][0], polys[i]):
                d += " " + to_d(h, fmt)
        out.append(d)
    return out


def _ring_d(coords):
    pts = list(coords)[:-1]
    return "M " + " L ".join("%.5f %.5f" % p for p in pts) + " Z"


def polygon_d(poly):
    """'d' string of a shapely polygon and its holes."""
    return " ".join([_ring_d(poly.exterior.coords)] + [_ring_d(r.coords) for r in poly.interiors])


def outline(font, glyph_name, glyphset):
    """Glyph outline as sub-paths of ('M'|'L'|'C', pts) in font units (y up)."""
    rec = DecomposingRecordingPen(glyphset)
    glyphset[glyph_name].draw(rec)
    subs, cur, pos = [], None, None
    for op, args in rec.value:
        if op == "moveTo":
            cur = [("M", [args[0]])]
            subs.append(cur)
            pos = args[0]
        elif op == "lineTo":
            cur.append(("L", [args[0]]))
            pos = args[0]
        elif op == "curveTo":
            cur.append(("C", list(args)))
            pos = args[2]
        elif op == "qCurveTo":
            pts = list(args)
            if pts[-1] is None:  # all off-curve contour
                raise ValueError("contour without on-curve points")
            for off, on in decomposeQuadraticSegment(pts):
                p0 = pos
                cur.append(("C", [(p0[0] + 2 / 3 * (off[0] - p0[0]), p0[1] + 2 / 3 * (off[1] - p0[1])),
                                  (on[0] + 2 / 3 * (off[0] - on[0]), on[1] + 2 / 3 * (off[1] - on[1])), on]))
                pos = on
    return subs


def _glyph_height(font, char, glyphset):
    """Height of a glyph's ink, for fonts whose OS/2 table has no sCapHeight."""
    pts = [p for s in outline(font, font.getBestCmap()[ord(char)], glyphset) for p in flatten(s, 12)]
    return max(p[1] for p in pts) - min(p[1] for p in pts)


def font_glyphs(font_path, text):
    """[(sub-paths, advance, ink centre x, ink bbox)] in font units, plus capHeight and unitsPerEm."""
    font = TTFont(font_path)
    cmap, hmtx, gs = font.getBestCmap(), font["hmtx"], font.getGlyphSet()
    out, pen = [], 0
    for ch in text:
        name = cmap[ord(ch)]
        subs = outline(font, name, gs)
        pts = [p for s in subs for p in flatten(s, 12)]
        if pts:
            x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
            y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
        else:
            x0 = x1 = y0 = y1 = 0
        out.append((subs, pen, (x0 + x1) / 2, (x0, y0, x1, y1)))
        pen += hmtx[name][0]
    cap = getattr(font["OS/2"], "sCapHeight", 0) or _glyph_height(font, "H", gs)
    return out, cap, font["head"].unitsPerEm


_fonts = {}


def _font(path, weight=None):
    """(TTFont, glyph set, HarfBuzz font); weight sets the wght axis of a variable font."""
    if (path, weight) not in _fonts:
        axes = {} if weight is None else {"wght": weight}
        tt = TTFont(path)
        if axes and "fvar" not in tt:
            raise ValueError(f"{path} is not a variable font")
        hbfont = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
        hbfont.set_variations(axes)
        _fonts[path, weight] = (tt, tt.getGlyphSet(location=axes), hbfont)
    return _fonts[path, weight]


def _shape(font_path, text, weight=None):
    """[(pen x, sub-paths)] per glyph, kerned, in font units (y up)."""
    tt, glyphset, hbfont = _font(font_path, weight)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hbfont, buf, {"kern": True, "liga": False})
    order = tt.getGlyphOrder()
    glyphs, pen_x = [], 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        glyphs.append((pen_x + pos.x_offset, outline(tt, order[info.codepoint], glyphset)))
        pen_x += pos.x_advance
    return glyphs


def _map(subs, fn):
    return [[(cmd, [fn(x, y) for x, y in pts]) for cmd, pts in s] for s in subs]


def fit_line(font_path, text, ink, stretch=False, weight=None, caps=None):
    """Sub-paths of each glyph of `text`, fitted to ink = (x0, y0, x1, y1) with y down.

    The height sets the scale and tracking fills the box; with stretch=True the text is
    scaled to the box on both axes instead. caps = (top, baseline) of the capitals replaces
    the box's height, for a font whose ascenders and descenders differ from the original's.
    """
    glyphs = _shape(font_path, text, weight)
    natural = [p for dx, subs in glyphs for s in _map(subs, lambda x, y: (x + dx, y)) for p in flatten(s, 16)]
    xs, ys = [p[0] for p in natural], [p[1] for p in natural]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    top, bottom = ink[1], ink[3]
    if caps:
        tt, glyphset, _ = _font(font_path, weight)
        (top, bottom), y0, y1 = caps, 0, _glyph_height(tt, "H", glyphset)
    sy = (bottom - top) / (y1 - y0)
    if stretch:
        sx, track = (ink[2] - ink[0]) / (x1 - x0), 0
    else:
        sx = sy
        # font units added to every pen advance
        track = ((ink[2] - ink[0]) / sx - (x1 - x0)) / max(len(glyphs) - 1, 1)

    def place(x, y):
        return ink[0] + (x - x0) * sx, bottom - (y - y0) * sy

    return [_map(_map(subs, lambda x, y: (x + (dx + i * track), y)), place) for i, (dx, subs) in enumerate(glyphs)]


def write_svg(paths, out, size, viewbox, transform=None):
    ns = "http://www.w3.org/2000/svg"
    ET.register_namespace("", ns)
    root = ET.Element("{%s}svg" % ns, {
        "width": str(size[0]), "height": str(size[1]),
        "viewBox": " ".join("%.2f" % v for v in viewbox), "version": "1.1"})
    for d in paths:
        attrs = {"d": d, "fill": "rgb(0%, 0%, 0%)", "fill-rule": "evenodd", "stroke": "none"}
        if transform:
            attrs["transform"] = transform
        ET.SubElement(root, "{%s}path" % ns, attrs)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    ET.ElementTree(root).write(out, xml_declaration=True, encoding="utf-8")


def import_file(path):
    """The Python file at `path` as a module, for a label.py that builds on another one."""
    spec = importlib.util.spec_from_file_location(os.path.basename(os.path.dirname(path)) + "_label", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def label_main(doc, build, frame, sides=False, assets=False):
    """Command line of a module's label.py.

    build(fonts_dir) returns the paths and frame() the write_svg size, viewbox and optional transform.
    With sides, both take the label side first; with assets, build also takes the directory of logo SVGs.
    """
    third_party = os.path.join(ROOT, "third_party")
    ap = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    if sides:
        ap.add_argument("--side", choices=("top", "bottom"), required=True)
    ap.add_argument("--fonts", default=os.path.join(third_party, "fonts"))
    if assets:
        ap.add_argument("--assets", default=os.path.join(third_party, "logos"), help="directory holding the fetched logo SVGs")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    side = (args.side,) if sides else ()
    paths = build(*side, args.fonts, *((args.assets,) if assets else ()))
    write_svg(paths, args.out, *frame(*side))
    print(f"{len(paths)} paths written to {args.out}")

"""Path, glyph and SVG helpers shared by the module label generators.

A sub-path is a list of ('M'|'L'|'C', points).
"""

import argparse
import math
import os
import re
import xml.etree.ElementTree as ET

import uharfbuzz as hb
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont


# ----------------------------------------------------------------------
# SVG path helpers
# ----------------------------------------------------------------------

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


# ----------------------------------------------------------------------
# Glyph outlines
# ----------------------------------------------------------------------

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


# ----------------------------------------------------------------------
# Text lines
# ----------------------------------------------------------------------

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


# ----------------------------------------------------------------------
# Iridium logo
# ----------------------------------------------------------------------

# Net translation of the logo's two nested <g transform="translate()"> groups
GROUP_TX, GROUP_TY = -234 + 235.39561, -594.00154 + 596.32755


def _logo_data(svg_file):
    return [p.get("d") for p in ET.parse(svg_file).getroot().iter() if p.tag.endswith("path")]


def logo_bounds(svg_file):
    """(x0, y0, x1, y1) of Iridium_Satellite_LLC_logo.svg in its group coordinates."""
    pts = [p for d in _logo_data(svg_file) for s in parse(d) for p in flatten(s)]
    xs, ys = [p[0] + GROUP_TX for p in pts], [p[1] + GROUP_TY for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def logo_paths(svg_file, fmt):
    """'d' strings of the logo; fmt(x, y) maps group coordinates to 'X Y'."""
    shifted = lambda x, y: fmt(x + GROUP_TX, y + GROUP_TY)
    return [d for data in _logo_data(svg_file) for d in group_paths(parse(data), shifted)]


# ----------------------------------------------------------------------
# Regulatory marks
# ----------------------------------------------------------------------

def mark_paths(svg_file, ink, fmt):
    """'d' strings of a filled SVG mark scaled to ink = (x0, y0, x1, y1)."""
    curves = [arcs_to_curves(p.get("d"))
              for p in ET.parse(svg_file).getroot().iter() if p.tag.endswith("path")]
    pts = [p for d in curves for s in parse(d) for p in flatten(s, 60)]
    mx0, my0 = min(p[0] for p in pts), min(p[1] for p in pts)
    mx1, my1 = max(p[0] for p in pts), max(p[1] for p in pts)
    sx = (ink[2] - ink[0]) / (mx1 - mx0)
    sy = (ink[3] - ink[1]) / (my1 - my0)
    place = lambda x, y: fmt(ink[0] + (x - mx0) * sx, ink[1] + (y - my0) * sy)
    return [d for curve in curves for d in group_paths(parse(curve), place)]


# GMPCS-MoU roundel, in mm from its centre
ROUNDEL_RADIUS, R_IN = 2.4841, 1.5739
CAP_HEIGHT = 0.5447
RING_FONT_FILE = "MyriadPro-Semibold.otf"
# text: (string, glyph centre angles in degrees (y up), baseline radius, clockwise with letters pointing outward?)
# the cap-height band is centred between the ring's inner and outer edges
R_MID = (ROUNDEL_RADIUS + R_IN) / 2
TOP = ("GMPCS-MOU", [164.224, 142.437, 121.764, 104.444, 87.637, 73.459, 55.723, 33.849, 13.649],
       R_MID - CAP_HEIGHT / 2, True)
BOTTOM = ("REGISTRY", [-147.655, -130.165, -111.925, -96.048, -82.433, -65.278, -47.363, -30.112],
          R_MID + CAP_HEIGHT / 2, False)
DOTS = [(-171.6, R_MID), (-11.2, R_MID)]

ITU_TEXT = "ITU"
ITU_FONT_FILE = "timesbd.ttf"

KAPPA = 0.5522847498


def _circle(cx, cy, r):
    p = [(cx + r, cy), (cx, cy + r), (cx - r, cy), (cx, cy - r)]
    k = KAPPA * r
    segs = [("M", [p[0]])]
    for i in range(4):
        a, b = p[i], p[(i + 1) % 4]
        # tangent directions for a counter-clockwise walk
        ta = (-(a[1] - cy), a[0] - cx)
        tb = (-(b[1] - cy), b[0] - cx)
        n = r
        segs.append(("C", [(a[0] + ta[0] / n * k, a[1] + ta[1] / n * k),
                           (b[0] - tb[0] / n * k, b[1] - tb[1] / n * k), b]))
    return segs


def _ring_text(fonts_dir, text, angles, r_base, clockwise, center):
    """Glyph contours (y down), one list per glyph, set on an arc at the given centre angles in degrees (y up)."""
    glyphs, cap, _ = font_glyphs(os.path.join(fonts_dir, RING_FONT_FILE), text)
    scale = CAP_HEIGHT / cap
    out = []
    for (subs, _, xc, _), deg in zip(glyphs, angles):
        phi = math.radians(deg)
        er = (math.cos(phi), math.sin(phi))
        et = (math.sin(phi), -math.cos(phi)) if clockwise else (-math.sin(phi), math.cos(phi))
        up = 1 if clockwise else -1

        def place(x, y):
            u = (x - xc) * scale
            v = y * scale
            px = er[0] * (r_base + up * v) + et[0] * u
            py = er[1] * (r_base + up * v) + et[1] * u
            return (center[0] + px, center[1] - py)

        out.append([[(cmd, [place(*p) for p in pts]) for cmd, pts in s] for s in subs])
    return out


def _itu(fonts_dir, ink):
    glyphs, cap, _ = font_glyphs(os.path.join(fonts_dir, ITU_FONT_FILE), ITU_TEXT)
    ys = [g[3][1] for g in glyphs] + [g[3][3] for g in glyphs]
    y0, y1 = min(ys), max(ys)
    scale = (ink[3] - ink[1]) / (y1 - y0)
    gap = (ink[2] - ink[0]) / scale
    first, last = glyphs[0], glyphs[-1]
    natural = (last[1] + last[3][2]) - (first[1] + first[3][0])
    track = (gap - natural) / (len(glyphs) - 1)
    out = []
    left = first[1] + first[3][0]
    for i, (subs, pen, _, _) in enumerate(glyphs):
        for s in subs:
            out.append([(cmd, [(ink[0] + (x + pen + i * track - left) * scale,
                                ink[3] - (y - y0) * scale) for x, y in pts]) for cmd, pts in s])
    return out


def roundel_paths(fonts_dir, fmt, center, itu_size, dot_diameter, outline=None):
    """'d' strings (even-odd fill) of the roundel: a solid ring with the lettering cut out of it, or with
    outline = line width, two circles with filled lettering between them."""
    cx, cy = center
    # An outline takes its width from the gap between the circles, on the outer side
    shift = (outline or 0) / 2
    lettering = []
    for text, angles, rb, cw in (TOP, BOTTOM):
        for glyph in _ring_text(fonts_dir, text, angles, rb - shift, cw, center):
            lettering += glyph
    for ang, r in DOTS:
        px = cx + (r - shift) * math.cos(math.radians(ang))
        py = cy - (r - shift) * math.sin(math.radians(ang))
        lettering.append(_circle(px, py, dot_diameter / 2))
    w, h = itu_size
    itu = _itu(fonts_dir, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
    circles = [_circle(cx, cy, ROUNDEL_RADIUS), _circle(cx, cy, R_IN)]
    if outline is None:
        return group_paths(circles + lettering + itu, fmt)
    rings = [[_circle(cx, cy, r), _circle(cx, cy, r - outline)] for r in (ROUNDEL_RADIUS, R_IN)]
    return [d for subs in (*rings, lettering, itu) for d in group_paths(subs, fmt)]


# ----------------------------------------------------------------------
# SVG output
# ----------------------------------------------------------------------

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


def label_main(doc, free_help, build, frame, sides=False):
    """Command line of a module's label.py.

    build(fonts_dir, assets_dir, free) returns the paths and frame() the write_svg size, viewbox and
    optional transform; with sides, both take the label side first.
    """
    third_party = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "third_party")
    ap = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    if sides:
        ap.add_argument("--side", choices=("top", "bottom"), required=True)
    ap.add_argument("--fonts", default=os.path.join(third_party, "fonts"))
    ap.add_argument("--assets", default=os.path.join(third_party, "logos"), help="directory holding the fetched logo SVGs")
    ap.add_argument("--free", action="store_true", help=free_help)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    side = (args.side,) if sides else ()
    paths = build(*side, args.fonts, args.assets, args.free)
    write_svg(paths, args.out, *frame(*side))
    print(f"{len(paths)} paths written to {args.out}")

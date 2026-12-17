#!/usr/bin/env python3
"""Build the label SVG (artwork for the 3D model) from fetched fonts and logos.

Inputs outside the repository:
  --assets DIR  Iridium_Satellite_LLC_logo.svg, Conformite_Europeenne_logo.svg
  --fonts DIR   MyriadPro-Regular.otf, MyriadPro-Semibold.otf, MyriadPro-Bold.otf, timesbd.ttf

With --free, the text is set in Source Sans 3, the logo is reduced to its wordmark set in Figtree, and the CE
mark and the GMPCS-MoU roundel are left out; only those fonts are read.

Output: filled paths in source coordinates with a shared transform, fill-rule evenodd.
"""

import argparse
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

from shapely.geometry import LineString, MultiPolygon, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import labellib
from labellib import fit_line, flatten, font_glyphs, group_paths, parse, polygon_d, write_svg


# ----------------------------------------------------------------------
# Label geometry measured from the printed label in Iridium's manual
# ----------------------------------------------------------------------

MATRIX = (0.11336544, 0.08415391, 0.12969845, -0.17843548, -92.83972366, 44.27718702)
VIEWBOX = (5.48, -32.31, 36.50, 25.50)
SIZE_PX = (730, 510)

# Ink box (x0, y0, x1, y1) of each text line, in display coordinates
TEXT_INK = {
    "model": (5.92998, -25.59107, 18.71573, -23.80405),
    "fcc": (5.92080, -23.16351, 18.78242, -21.74270),
    "ic": (5.92086, -21.56941, 17.67706, -20.33941),
    "assembled": (5.87402, -19.64825, 18.96768, -18.62784),
    "contact": (5.80219, -18.06558, 21.86957, -17.04382),
    "phone": (5.86107, -16.58683, 15.39150, -15.63406),
    "rohs": (26.39228, -16.65433, 40.67794, -15.37338),
    "irid": (13.96892, -14.08113, 22.16390, -12.85720),
    "sn": (13.92396, -12.15125, 23.24116, -10.86964),
    "imei": (13.96956, -10.19226, 32.73712, -8.97883),
    "iccid": (13.96870, -8.27054, 38.47207, -7.03781),
}

# Top and baseline of each line's capitals, display coordinates, for the free label
TEXT_CAPS = {
    "model": (-25.502, -23.831),
    "fcc": (-23.144, -21.948),
    "ic": (-21.550, -20.359),
    "assembled": (-19.597, -18.643),
    "contact": (-18.015, -17.059),
    "phone": (-16.605, -15.650),
    "rohs": (-16.604, -15.653),
    "irid": (-14.072, -12.877),
    "sn": (-12.132, -10.940),
    "imei": (-10.192, -8.998),
    "iccid": (-8.251, -7.057),
}

CE_INK = (26.28659, -24.06151, 33.29127, -19.05565)

# GMPCS-MoU roundel: centre and outer radius, display coordinates
SEAL_CENTER = (38.1691, -21.5598)
SEAL_RADIUS = 2.4841

# Stroked outlines, in source coordinates
STROKE_WIDTH = 0.71
LEFT_BOX = [(350.969699, 453.216532), (320.972872, 479.435363),
            (362.243115, 498.900744), (392.239941, 472.674342)]
RIGHT_BOX = [(518.973124, 554.192723), (534.622655, 561.574577),
             (523.182674, 571.576043), (507.533143, 564.194189)]

# Corner mark: rounded square (centre, side, corner radius in display coordinates), stroked
CORNER_MARK = ((40.7301, -31.0612), 1.0, 0.25)


# ----------------------------------------------------------------------
# SVG path helpers
# ----------------------------------------------------------------------

def arcs_to_curves(d):
    """Rewrite an absolute M/L/H/V/A/C/Z path using only M/L/C/Z (arcs become cubic Beziers)."""
    import math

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


def source_formatter(matrix):
    """Return fmt(x, y) mapping label display coordinates to source coordinates as 'X Y'."""
    a, b, c, d, e, f = matrix
    det = a * d - b * c

    def fmt(x, y):
        X, Y = x - e, y - f
        return "%.5f %.5f" % ((d * X - c * Y) / det, (-b * X + a * Y) / det)

    return fmt


# ----------------------------------------------------------------------
# Text lines
# ----------------------------------------------------------------------

FONT_FILES = {"regular": "MyriadPro-Regular.otf", "semibold": "MyriadPro-Semibold.otf", "bold": "MyriadPro-Bold.otf"}

# The variable font has overlapping contours, which even-odd filling would cut out
FREE_FONT_FILES = {"regular": "SourceSans3-Regular.otf", "bold": "SourceSans3-Bold.otf"}

# name: (text, weight); ink boxes are in TEXT_INK
LINES = {
    "model": ("Model 9704", "bold"),
    "fcc": ("FCC ID: Q639704", "bold"),
    "ic": ("IC: 4629A-9704", "bold"),
    "assembled": ("Assembled in Thailand", "regular"),
    "contact": ("To Contact Iridium Satellite:", "regular"),
    "phone": ("+1.480.752.5155", "regular"),
    "rohs": ("RoHS Compliant/Pb Free", "regular"),
    "irid": ("IRID0258A", "bold"),
    "sn": ("S/N: 000000", "bold"),
    "imei": ("IMEI: " + "0" * 15, "bold"),
    "iccid": ("ICCID: " + "0" * 20, "bold"),
}

def font_path(fonts_dir, weight):
    return os.path.join(fonts_dir, FONT_FILES[weight])


def line_paths(font, text, ink, matrix, **fit):
    """Return 'd' strings (source coords) for `text` fitted to ink = (x0, y0, x1, y1) in display coords."""
    to_source = source_formatter(matrix)
    return [d for glyph in fit_line(font, text, ink, **fit) for d in group_paths(glyph, to_source)]


# ----------------------------------------------------------------------
# GMPCS-MoU roundel
# ----------------------------------------------------------------------

CENTER = SEAL_CENTER
R_OUT, R_IN = SEAL_RADIUS, 1.5739

CAP_HEIGHT = 0.5447
RING_WEIGHT = "semibold"
# text: (string, glyph centre angles in degrees (y up), baseline radius, clockwise with letters pointing outward?)
# the cap-height band is centred between the ring's inner and outer edges
R_MID = (R_OUT + R_IN) / 2
TOP = ("GMPCS-MOU", [164.224, 142.437, 121.764, 104.444, 87.637, 73.459, 55.723, 33.849, 13.649],
       R_MID - CAP_HEIGHT / 2, True)
BOTTOM = ("REGISTRY", [-147.655, -130.165, -111.925, -96.048, -82.433, -65.278, -47.363, -30.112],
          R_MID + CAP_HEIGHT / 2, False)
DOTS = [(-171.6, R_MID), (-11.2, R_MID)]
DOT_DIAMETER = 0.194

ITU_TEXT = "ITU"
ITU_WIDTH, ITU_HEIGHT = 2.8098, 1.0992
ITU_INK = (CENTER[0] - ITU_WIDTH / 2, CENTER[1] - ITU_HEIGHT / 2,
           CENTER[0] + ITU_WIDTH / 2, CENTER[1] + ITU_HEIGHT / 2)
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


def _linear_angles(glyphs, a_first, a_last):
    centres = [g[1] + g[2] for g in glyphs]
    return [a_first + (c - centres[0]) / (centres[-1] - centres[0]) * (a_last - a_first) for c in centres]


def _ring_text(fonts_dir, text, weight, angles, r_base, clockwise, cap_height=None):
    """Glyph contours (display coords, y down), one list per glyph, set on an arc.

    angles: centre angle of each glyph in degrees (y up), or (first, last) to space by advance widths.
    """
    path = font_path(fonts_dir, weight)
    glyphs, cap, _ = font_glyphs(path, text)
    scale = (cap_height or CAP_HEIGHT) / cap
    if len(angles) == 2:
        angles = _linear_angles(glyphs, *angles)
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
            return (CENTER[0] + px, CENTER[1] - py)

        out.append([[(cmd, [place(*p) for p in pts]) for cmd, pts in s] for s in subs])
    return out


def _itu(fonts_dir):
    glyphs, cap, _ = font_glyphs(os.path.join(fonts_dir, ITU_FONT_FILE), ITU_TEXT)
    ink = ITU_INK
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


def _roundel_contours(fonts_dir):
    subs = [_circle(*CENTER, R_OUT), _circle(*CENTER, R_IN)]
    for text, angles, rb, cw in (TOP, BOTTOM):
        for glyph in _ring_text(fonts_dir, text, RING_WEIGHT, angles, rb, cw):
            subs += glyph
    for ang, r in DOTS:
        px = CENTER[0] + r * math.cos(math.radians(ang))
        py = CENTER[1] - r * math.sin(math.radians(ang))
        subs.append(_circle(px, py, DOT_DIAMETER / 2))
    return subs + _itu(fonts_dir)


def roundel_paths(fonts_dir, matrix):
    """'d' strings (source coords, even-odd fill) for the roundel at its display position."""
    return group_paths(_roundel_contours(fonts_dir), source_formatter(matrix))


# ----------------------------------------------------------------------
# Iridium logo
# ----------------------------------------------------------------------

# Logo -> label display coordinates: uniform scale (from the horizontal extent) and
# translation, matching the measured extremes: left edge of the first dot,
# right edge of the registered mark, and the vertical centre of the top/bottom extremes
SCALE = 0.1024620125
OFFSET_X, OFFSET_Y = 13.4746503138, -31.6385244965

# Ink box of the logo's lettering, display coordinates, for the free label
WORDMARK = ("iridium", (19.5802, -30.9095, 30.7531, -28.2232))
WORDMARK_FONT_FILE, WORDMARK_WEIGHT = "Figtree[wght].ttf", 625  # as on the 9604


def logo_paths(svg_file, matrix):
    """svg_file: Iridium_Satellite_LLC_logo.svg; matrix: label source -> display."""
    to_source = source_formatter(matrix)
    fmt = lambda x, y: to_source(SCALE * x + OFFSET_X, SCALE * y + OFFSET_Y)

    return labellib.logo_paths(svg_file, fmt)


# ----------------------------------------------------------------------
# CE mark
# ----------------------------------------------------------------------

def mark_paths(svg_file, ink, matrix):
    """ink = (x0, y0, x1, y1) in label display coordinates."""
    to_source = source_formatter(matrix)

    curves = [arcs_to_curves(p.get("d"))
              for p in ET.parse(svg_file).getroot().iter() if p.tag.endswith("path")]
    subs = [s for d_str in curves for s in parse(d_str)]
    pts = [p for s in subs for p in flatten(s, 60)]
    mx0, my0 = min(p[0] for p in pts), min(p[1] for p in pts)
    mx1, my1 = max(p[0] for p in pts), max(p[1] for p in pts)
    sx = (ink[2] - ink[0]) / (mx1 - mx0)
    sy = (ink[3] - ink[1]) / (my1 - my0)

    fmt = lambda x, y: to_source(ink[0] + (x - mx0) * sx, ink[1] + (y - my0) * sy)
    out = []
    for d_str in curves:
        out += group_paths(parse(d_str), fmt)
    return out


# ----------------------------------------------------------------------
# Stroked boxes and corner mark
# ----------------------------------------------------------------------

def _to_source(x, y):
    a, b, c, d, e, f = MATRIX
    det = a * d - b * c
    X, Y = x - e, y - f
    return (d * X - c * Y) / det, (-b * X + a * Y) / det


def box_paths():
    """'d' strings (even-odd fill) for the two boxes and the corner mark."""
    half = STROKE_WIDTH / 2
    shapes = [LineString(pts + pts[:1]).buffer(half, quad_segs=8) for pts in (LEFT_BOX, RIGHT_BOX)]

    (cx, cy), side, radius = CORNER_MARK
    inner = side / 2 - radius
    square = box(cx - inner, cy - inner, cx + inner, cy + inner).buffer(radius, quad_segs=16)
    mark = Polygon([_to_source(x, y) for x, y in square.exterior.coords])
    shapes.append(mark.buffer(half, quad_segs=8))

    merged = unary_union(shapes)
    polys = merged.geoms if isinstance(merged, MultiPolygon) else [merged]
    return [polygon_d(p) for p in polys if not p.is_empty]


# ----------------------------------------------------------------------
# SVG assembly and CLI
# ----------------------------------------------------------------------

def build_free(fonts_dir):
    paths = line_paths(os.path.join(fonts_dir, WORDMARK_FONT_FILE), *WORDMARK, MATRIX, weight=WORDMARK_WEIGHT)
    for name, (text, weight) in LINES.items():
        paths += line_paths(os.path.join(fonts_dir, FREE_FONT_FILES[weight]), text, TEXT_INK[name], MATRIX,
                            caps=TEXT_CAPS[name])
    return paths + box_paths()


def build(fonts_dir, assets_dir):
    m = MATRIX
    paths = logo_paths(os.path.join(assets_dir, "Iridium_Satellite_LLC_logo.svg"), m)
    paths += mark_paths(os.path.join(assets_dir, "Conformite_Europeenne_logo.svg"), CE_INK, m)
    paths += roundel_paths(fonts_dir, m)
    for name, (text, weight) in LINES.items():
        paths += line_paths(font_path(fonts_dir, weight), text, TEXT_INK[name], m)
    paths += box_paths()
    return paths


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    third_party = os.path.join(os.path.dirname(os.path.dirname(here)), "third_party")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fonts", default=os.path.join(third_party, "fonts"))
    ap.add_argument("--assets", default=os.path.join(third_party, "logos"), help="directory holding the fetched logo SVGs")
    ap.add_argument("--free", action="store_true", help="use openly licensed fonts, without the logo graphic, CE mark and roundel")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    paths = build_free(args.fonts) if args.free else build(args.fonts, args.assets)
    transform = "matrix(%s)" % ",".join("%.8f" % v for v in MATRIX)
    write_svg(paths, args.out, SIZE_PX, VIEWBOX, transform)
    print(f"{len(paths)} paths written to {args.out}")


if __name__ == "__main__":
    main()

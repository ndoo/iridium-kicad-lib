#!/usr/bin/env python3
"""Build the 9604 label SVG (artwork for the 3D model) from fetched fonts and the Iridium logo.

With --free, only openly licensed fonts are used, the logo is reduced to its wordmark set in one of them,
and an empty frame replaces the Data Matrix.

Geometry is in pixels of Iridium's 9604 label mockup (Iridium-9604-label-mockup-module-top-bottom_0.png).
Output: filled paths in mm, origin at the label centre, y down, fill-rule evenodd.
"""

import argparse
import os
import sys

from ppf.datamatrix import DataMatrix
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from labellib import fit_line, flatten, group_paths, logo_bounds, logo_paths, polygon_d, write_svg


PX_PER_MM = 39.5
CENTRE = (927.25, 809.75)
LABEL_SIZE_MM = (23.86, 13.48)

SANS, SERIF = "arialbd.ttf", "times.ttf"
FREE_SANS, FREE_SERIF, FREE_WORDMARK = "texgyreheros-bold.otf", "texgyretermes-regular.otf", "Figtree[wght].ttf"
WORDMARK_WEIGHT = 625  # closest match to the logo's lettering

# (text, ink box (x0, y0, x1, y1)); glyphs keep their own width and only tracking varies
LINES = [
    ("01", (939, 572, 980, 603)),
    ("25/47", (1049, 572, 1156, 603)),
    ("00B-00", (1016, 628, 1156, 659)),
    ("Model 9604", (496, 670, 800, 718)),
    ("IRID0275A", (495, 729, 712, 764)),
    ("895730.0101.000", (493, 777, 883, 812)),
    # The IMEI prefixes and digits are fitted apart to keep the gap after the colon
    ("S-IMEI:", (493, 824, 636, 859)),
    ("000000000000000", (656, 824, 1028, 859)),
    ("C-IMEI:", (493, 871, 640, 906)),
    ("000000000000000", (656, 872, 1028, 907)),
    ("S/N: 000000", (493, 918, 741, 954)),
    ("Made in Austria", (1059, 1022, 1310, 1048)),
]

LOGO_BOX = (478, 565, 899, 643)
# Ink box of the logo's lettering, for the free label
WORDMARK = ("iridium", (620.4, 578.6, 887.3, 641.9))

# Pb-free mark: ring (centre, outer radius, width), slash end points and lettering
PB_RING = ((1250.3, 635.9), 30.4, 3.5)
PB_SLASH = ((1229.5, 615.0), (1270.8, 656.8))
PB_TEXT = (1231.0, 623.0, 1271.4, 648.6)

# e4 mark: ring (centre, outer radii, width) and lettering
E4_RING = ((1336.4, 634.3), (43.4, 27.8), 3.0)
E4_TEXT = (1313.5, 616.8, 1351.0, 646.8)

PIN1_DOT = ((494.5, 1049.5), 15.5)

DATAMATRIX_BOX = (1097, 698, 1324, 933)
DATAMATRIX_SIZE = 36
# The mockup symbol's codewords, as it mixes encodings that the library does not choose itself
DATAMATRIX_CODEWORDS = bytes.fromhex(
    "e667a6ca5057b5c96f1bc3fe8c60a58c86b18292d3356084989985564359cee4608ea4bae64503ebefd6fe"
    "2161a3260a5d3a5257b5d6fe2161fe4e8360888281c960f68e25bb52e87f17ad44da71099f36cc63f99128")


def fmt(x, y):
    """Mockup pixels -> 'X Y' in mm from the label centre."""
    return "%.5f %.5f" % ((x - CENTRE[0]) / PX_PER_MM, (y - CENTRE[1]) / PX_PER_MM)


def _mm(geom):
    geom = affinity.translate(geom, -CENTRE[0], -CENTRE[1])
    return affinity.scale(geom, 1 / PX_PER_MM, 1 / PX_PER_MM, origin=(0, 0))


def _polygons_d(geom):
    geom = _mm(geom)
    return [polygon_d(p) for p in getattr(geom, "geoms", [geom]) if not p.is_empty]


def _area(subs):
    """Even-odd area of a glyph's contours."""
    area = Polygon()
    for sub in subs:
        area = area.symmetric_difference(Polygon(flatten(sub, 8)))
    return area


def text_paths(font_path, text, ink, weight=None):
    placed = fit_line(font_path, text, ink, weight=weight)
    areas = [_area(g) for g in placed]
    # Tight tracking can overlap neighbours, which would give overlapping faces
    if any(a.intersection(b).area > 0 for a, b in zip(areas, areas[1:])):
        return _polygons_d(unary_union(areas))
    return [d for g in placed for d in group_paths(g, fmt)]


def iridium_logo(svg_file):
    x0, y0, x1, y1 = logo_bounds(svg_file)
    scale = (LOGO_BOX[2] - LOGO_BOX[0]) / (x1 - x0)
    top = (LOGO_BOX[1] + LOGO_BOX[3]) / 2 - scale * (y1 - y0) / 2
    return logo_paths(svg_file, lambda x, y: fmt(LOGO_BOX[0] + (x - x0) * scale, top + (y - y0) * scale))


def pb_mark(sans):
    centre, radius, width = PB_RING
    disc = Point(centre).buffer(radius, quad_segs=24)
    ring = disc.difference(Point(centre).buffer(radius - width, quad_segs=24))
    slash = LineString(PB_SLASH).buffer(width / 2, cap_style="flat").intersection(disc)
    letters = [_area(g) for g in fit_line(sans, "Pb", PB_TEXT, stretch=True)]
    return _polygons_d(unary_union([ring, slash] + letters))


def e4_mark(serif):
    centre, (rx, ry), width = E4_RING
    unit = Point(0, 0).buffer(1, quad_segs=32)
    ring = affinity.scale(unit, rx, ry).difference(affinity.scale(unit, rx - width, ry - width))
    paths = _polygons_d(affinity.translate(ring, *centre))
    for glyph in fit_line(serif, "e4", E4_TEXT, stretch=True):
        paths += group_paths(glyph, fmt)
    return paths


def pin1_dot():
    centre, radius = PIN1_DOT
    return _polygons_d(Point(centre).buffer(radius, quad_segs=16))


def datamatrix():
    """One rectangle per horizontal run of dark modules."""
    symbol = DataMatrix(DATAMATRIX_CODEWORDS.decode("latin-1"))
    symbol.codecs = ["latin-1"]  # emit the codewords as they are
    rows = symbol.matrix
    if (len(rows), len(rows[0])) != (DATAMATRIX_SIZE, DATAMATRIX_SIZE):
        sys.exit(f"label: Data Matrix is {len(rows)}x{len(rows[0])}, expected {DATAMATRIX_SIZE}")
    x0, y0, x1, y1 = DATAMATRIX_BOX
    dx, dy = (x1 - x0) / DATAMATRIX_SIZE, (y1 - y0) / DATAMATRIX_SIZE
    paths = []
    for r, row in enumerate(rows):
        start = None
        for c, dark in enumerate(list(row) + [0]):
            if dark and start is None:
                start = c
            elif not dark and start is not None:
                paths += _polygons_d(box(x0 + start * dx, y0 + r * dy, x0 + c * dx, y0 + (r + 1) * dy))
                start = None
    return paths


def datamatrix_outline():
    """Frame on the Data Matrix area, one module thick."""
    x0, y0, x1, y1 = DATAMATRIX_BOX
    dx, dy = (x1 - x0) / DATAMATRIX_SIZE, (y1 - y0) / DATAMATRIX_SIZE
    return _polygons_d(box(x0, y0, x1, y1).difference(box(x0 + dx, y0 + dy, x1 - dx, y1 - dy)))


def build(fonts_dir, assets_dir, free=False):
    sans, serif = (os.path.join(fonts_dir, f) for f in ((FREE_SANS, FREE_SERIF) if free else (SANS, SERIF)))
    if free:
        paths = text_paths(os.path.join(fonts_dir, FREE_WORDMARK), *WORDMARK, weight=WORDMARK_WEIGHT)
    else:
        paths = iridium_logo(os.path.join(assets_dir, "Iridium_Satellite_LLC_logo.svg"))
    for text, ink in LINES:
        paths += text_paths(sans, text, ink)
    code = datamatrix_outline() if free else datamatrix()
    return paths + pb_mark(sans) + e4_mark(serif) + pin1_dot() + code


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    third_party = os.path.join(os.path.dirname(os.path.dirname(here)), "third_party")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fonts", default=os.path.join(third_party, "fonts"))
    ap.add_argument("--assets", default=os.path.join(third_party, "logos"), help="directory holding the fetched logo SVGs")
    ap.add_argument("--free", action="store_true", help="use openly licensed fonts, no logo graphic and no Data Matrix")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    paths = build(args.fonts, args.assets, args.free)
    w, h = LABEL_SIZE_MM
    write_svg(paths, args.out, (round(w * PX_PER_MM), round(h * PX_PER_MM)), (-w / 2, -h / 2, w, h))
    print(f"{len(paths)} paths written to {args.out}")


if __name__ == "__main__":
    main()

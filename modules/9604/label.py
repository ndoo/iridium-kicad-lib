#!/usr/bin/env python3
"""Build the 9604 label SVG (artwork for the 3D model) from fetched, openly licensed fonts.

The logo is reduced to its wordmark set in one of them, and an empty frame replaces the Data Matrix.

Geometry is in pixels of Iridium's 9604 label mockup (Iridium-9604-label-mockup-module-top-bottom_0.png).
Output: filled paths in mm, origin at the label centre, y down, fill-rule evenodd.
"""

import os
import sys

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from labellib import fit_line, flatten, group_paths, label_main, polygon_d


PX_PER_MM = 39.5
CENTRE = (927.25, 809.75)
LABEL_SIZE_MM = (23.86, 13.48)

SANS, SERIF, WORDMARK_FONT = "texgyreheros-bold.otf", "texgyretermes-regular.otf", "Figtree[wght].ttf"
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

# Ink box of the logo's lettering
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


def datamatrix_outline():
    """Frame on the Data Matrix area, one module thick."""
    x0, y0, x1, y1 = DATAMATRIX_BOX
    dx, dy = (x1 - x0) / DATAMATRIX_SIZE, (y1 - y0) / DATAMATRIX_SIZE
    return _polygons_d(box(x0, y0, x1, y1).difference(box(x0 + dx, y0 + dy, x1 - dx, y1 - dy)))


def wordmark(fonts_dir):
    return text_paths(os.path.join(fonts_dir, WORDMARK_FONT), *WORDMARK, weight=WORDMARK_WEIGHT)


def build(fonts_dir, sans=SANS, serif=SERIF, logo=wordmark, code=datamatrix_outline):
    """The label's paths; `logo` and `code` build the logo and the Data Matrix area."""
    sans, serif = os.path.join(fonts_dir, sans), os.path.join(fonts_dir, serif)
    paths = logo(fonts_dir)
    for text, ink in LINES:
        paths += text_paths(sans, text, ink)
    return paths + pb_mark(sans) + e4_mark(serif) + pin1_dot() + code()


def frame():
    w, h = LABEL_SIZE_MM
    return (round(w * PX_PER_MM), round(h * PX_PER_MM)), (-w / 2, -h / 2, w, h)


def main():
    label_main(__doc__, build, frame)


if __name__ == "__main__":
    main()

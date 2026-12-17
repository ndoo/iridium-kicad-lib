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
import os
import sys

from shapely.geometry import LineString, MultiPolygon, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import labellib
from labellib import fit_line, group_paths, mark_paths, polygon_d, roundel_paths, write_svg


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

# GMPCS-MoU roundel: centre, size of the ITU lettering and dot diameter, display coordinates
SEAL_CENTER = (38.1691, -21.5598)
SEAL_ITU = (2.8098, 1.0992)
SEAL_DOT = 0.194

# Stroked outlines, in source coordinates
STROKE_WIDTH = 0.71
LEFT_BOX = [(350.969699, 453.216532), (320.972872, 479.435363),
            (362.243115, 498.900744), (392.239941, 472.674342)]
RIGHT_BOX = [(518.973124, 554.192723), (534.622655, 561.574577),
             (523.182674, 571.576043), (507.533143, 564.194189)]

# Corner mark: rounded square (centre, side, corner radius in display coordinates), stroked
CORNER_MARK = ((40.7301, -31.0612), 1.0, 0.25)


# ----------------------------------------------------------------------
# Coordinates
# ----------------------------------------------------------------------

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

FONT_FILES = {"regular": "MyriadPro-Regular.otf", "bold": "MyriadPro-Bold.otf"}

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
    paths += mark_paths(os.path.join(assets_dir, "Conformite_Europeenne_logo.svg"), CE_INK, source_formatter(m))
    paths += roundel_paths(fonts_dir, source_formatter(m), SEAL_CENTER, SEAL_ITU, SEAL_DOT)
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

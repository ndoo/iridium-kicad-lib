#!/usr/bin/env python3
"""Build the 9604 label SVG with the fonts of Iridium's label mockup, the Iridium logo and the Data Matrix.

The layout comes from modules/9604/label.py.
"""

import os
import sys

from ppf.datamatrix import DataMatrix
from shapely.geometry import box

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
from artwork import logo_bounds, logo_paths
from labellib import ROOT, import_file, label_main

base = import_file(os.path.join(ROOT, "modules", "9604", "label.py"))

SANS, SERIF = "arialbd.ttf", "times.ttf"
LOGO_BOX = (478, 565, 899, 643)

# The mockup symbol's codewords, as it mixes encodings that the library does not choose itself
DATAMATRIX_CODEWORDS = bytes.fromhex(
    "e667a6ca5057b5c96f1bc3fe8c60a58c86b18292d3356084989985564359cee4608ea4bae64503ebefd6fe"
    "2161a3260a5d3a5257b5d6fe2161fe4e8360888281c960f68e25bb52e87f17ad44da71099f36cc63f99128")


def iridium_logo(svg_file):
    x0, y0, x1, y1 = logo_bounds(svg_file)
    scale = (LOGO_BOX[2] - LOGO_BOX[0]) / (x1 - x0)
    top = (LOGO_BOX[1] + LOGO_BOX[3]) / 2 - scale * (y1 - y0) / 2
    return logo_paths(svg_file, lambda x, y: base.fmt(LOGO_BOX[0] + (x - x0) * scale, top + (y - y0) * scale))


def datamatrix():
    """One rectangle per horizontal run of dark modules."""
    size = base.DATAMATRIX_SIZE
    symbol = DataMatrix(DATAMATRIX_CODEWORDS.decode("latin-1"))
    symbol.codecs = ["latin-1"]  # emit the codewords as they are
    rows = symbol.matrix
    if (len(rows), len(rows[0])) != (size, size):
        sys.exit(f"label: Data Matrix is {len(rows)}x{len(rows[0])}, expected {size}")
    x0, y0, x1, y1 = base.DATAMATRIX_BOX
    dx, dy = (x1 - x0) / size, (y1 - y0) / size
    paths = []
    for r, row in enumerate(rows):
        start = None
        for c, dark in enumerate(list(row) + [0]):
            if dark and start is None:
                start = c
            elif not dark and start is not None:
                paths += base._polygons_d(box(x0 + start * dx, y0 + r * dy, x0 + c * dx, y0 + (r + 1) * dy))
                start = None
    return paths


def build(fonts_dir, assets_dir):
    logo = os.path.join(assets_dir, "Iridium_Satellite_LLC_logo.svg")
    return base.build(fonts_dir, SANS, SERIF, logo=lambda fonts: iridium_logo(logo), code=datamatrix)


def main():
    label_main(__doc__, build, base.frame, assets=True)


if __name__ == "__main__":
    main()

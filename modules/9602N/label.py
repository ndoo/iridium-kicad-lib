#!/usr/bin/env python3
"""Build the 9602N label SVGs (artwork for the 3D model) from fetched, openly licensed fonts.

--side top is the IMEI label on the front of the casework, --side bottom the product approval label on its back,
without the approval marks.

Geometry is in mm from the top left corner of the 41.0 x 23.0 label, x right and y down, as on the label drawings.
Output: filled paths in the same coordinates, fill-rule evenodd.
"""

import os
import sys

from shapely.geometry import box

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from labellib import ROOT, import_file, label_main, polygon_d

shared = import_file(os.path.join(ROOT, "modules", "9603N", "label.py"))
fmt, code39 = shared.fmt, shared.code39

FONT_FILES = {"bold": "SourceSans3-Bold.otf", "regular": "SourceSans3-Regular.otf"}

MODEL, SERIAL, IMEI = "SBDN9602X", "00000000000", "300234060000000"

TITLE_CAPS, BODY_CAPS, IMEI_CAPS = 1.43, 1.19, 2.14

# (text, font, ink x0, ink x1, baseline, height of the capitals); only tracking varies to fill the width
LINES = {
    "top": [
        ("IRIDIUM SATELLITE LLC", "bold", 1.74, 29.01, 3.14, IMEI_CAPS),
        ("SN:", "regular", 1.70, 5.99, 15.70, IMEI_CAPS),
        ("IMEI:", "regular", 1.81, 8.23, 21.98, IMEI_CAPS),
    ],
    "bottom": [
        ("IRIDIUM SATELLITE LLC", "bold", 1.14, 22.72, 2.49, TITLE_CAPS),
        ("Transceiver Model", "regular", 1.00, 16.82, 4.98, TITLE_CAPS),
        ("9602N", "regular", 18.48, 23.97, 4.98, TITLE_CAPS),
        ("IC: 4629A-9603N", "regular", 1.13, 12.98, 9.21, BODY_CAPS),
        ("FCCID: Q639603N", "regular", 1.13, 13.83, 11.33, BODY_CAPS),
        ("RoHS Compliant.", "regular", 1.13, 13.29, 13.43, BODY_CAPS),
        ("CAUTION :", "bold", 1.06, 9.03, 15.55, BODY_CAPS),
        ("Read instructions on use", "regular", 9.37, 26.76, 15.55, BODY_CAPS),
        ("& disposal.", "regular", 1.05, 8.60, 17.68, BODY_CAPS),
        ("Assembled in Thailand.", "regular", 10.13, 27.02, 17.68, BODY_CAPS),
        ("To contact Iridium telephone", "regular", 1.00, 22.17, 19.80, BODY_CAPS),
        ("+1.480.752.5155", "regular", 23.90, 35.79, 19.80, BODY_CAPS),
        ("No User Serviceable Parts - Warranty void if opened", "regular", 1.13, 37.51, 21.92, BODY_CAPS),
    ],
}

# The printer sets the model, serial number and IMEI: (text, font, ink x0, ink x1, baseline, height of the capitals)
VALUES = [
    (MODEL, "regular", 1.70, 17.90, 9.42, IMEI_CAPS),
    (SERIAL, "regular", 7.52, 25.00, 15.70, IMEI_CAPS),
    (IMEI, "regular", 9.06, 32.90, 21.98, IMEI_CAPS),
]

# Filled rectangles: x0, y0, x1, y1
BARS = {"top": [], "bottom": [(36.25, 18.78, 39.72, 19.78)]}

# Code 39 below each line of the IMEI label: (text, top); the drawing allows 3.0 x 37.5 mm
BARCODES = [(MODEL, 3.62), (SERIAL, 9.90), (IMEI, 16.18)]
BARCODE_X, BARCODE_HEIGHT, BARCODE_MODULE = 1.70, 3.0, 0.1633


def barcode_paths(barcodes):
    paths = []
    for text, top in barcodes:
        widths = code39(text)
        paths += shared.barcode_paths(widths, BARCODE_X, BARCODE_X + sum(widths) * BARCODE_MODULE, top, BARCODE_HEIGHT)
    return paths


def text_paths(fonts_dir, files, lines):
    return [d for text, font, *place in lines for d in shared.text_paths(os.path.join(fonts_dir, files[font]), text, *place)]


def build(side, fonts_dir, files=FONT_FILES, lines=LINES, values=VALUES, bars=BARS, barcodes=BARCODES):
    paths = text_paths(fonts_dir, files, lines[side])
    paths += [polygon_d(box(*bar)) for bar in bars[side]]
    if side == "top":
        paths += text_paths(fonts_dir, files, values) + barcode_paths(barcodes)
    return paths


LABEL_SIZE = (41.0, 23.0)
PX_PER_MM = 40


def frame(side):
    return tuple(round(v * PX_PER_MM) for v in LABEL_SIZE), (0, 0, *LABEL_SIZE)


def main():
    label_main(__doc__, build, frame, sides=True)


if __name__ == "__main__":
    main()

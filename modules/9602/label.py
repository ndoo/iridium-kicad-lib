#!/usr/bin/env python3
"""Build the 9602 label SVGs (artwork for the 3D model) from fetched, openly licensed fonts.

The 9602 has the labels of the 9602N with its own texts; the code and the frame are those of
modules/9602N/label.py, and --side is as there.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from labellib import ROOT, import_file, label_main

base = import_file(os.path.join(ROOT, "modules", "9602N", "label.py"))

MODEL, SERIAL, IMEI = "SBD9602", base.SERIAL, "300234010000000"

LINES = {
    "top": base.LINES["top"],
    "bottom": [
        ("IRIDIUM SATELLITE LLC", "bold", 1.15, 21.34, 2.49, base.TITLE_CAPS),
        ("Transceiver Model 9602", "regular", 1.04, 23.04, 4.98, base.TITLE_CAPS),
        ("IC: 4629A-9602", "regular", 1.15, 12.66, 9.21, base.BODY_CAPS),
        ("FCCID: Q639602", "regular", 1.15, 13.30, 11.33, base.BODY_CAPS),
        ("RoHS Compliant.", "regular", 1.15, 13.97, 13.43, base.BODY_CAPS),
        ("N12037", "regular", 18.75, 23.49, 13.41, 1.10),
        ("CAUTION :", "bold", 1.07, 8.83, 15.55, base.BODY_CAPS),
        ("Read instructions on use", "regular", 9.39, 27.92, 15.55, base.BODY_CAPS),
        ("& disposal.  Assembled in Malaysia.", "regular", 1.10, 28.16, 17.68, base.BODY_CAPS),
        ("To Contact Iridium Satellite: +1.480.752.5155", "regular", 1.03, 34.26, 19.80, base.BODY_CAPS),
        ("No User Serviceable Parts - Warranty void if opened", "regular", 1.15, 39.83, 21.92, base.BODY_CAPS),
    ],
}

VALUES = [
    (MODEL, "regular", 1.70, 14.10, 9.42, base.IMEI_CAPS),
    (SERIAL, *base.VALUES[1][1:]),
    (IMEI, *base.VALUES[2][1:]),
]

BARS = {"top": [], "bottom": [(35.72, 18.78, 39.72, 19.78)]}

BARCODES = [(text, top) for text, (_, top) in zip((MODEL, SERIAL, IMEI), base.BARCODES)]


def build(side, fonts_dir, files=base.FONT_FILES):
    return base.build(side, fonts_dir, files, LINES, VALUES, BARS, BARCODES)


def main():
    label_main(__doc__, build, base.frame, sides=True)


if __name__ == "__main__":
    main()

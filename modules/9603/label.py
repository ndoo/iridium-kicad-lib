#!/usr/bin/env python3
"""Build the 9603 label SVGs (artwork for the 3D model) from fetched, openly licensed fonts.

The 9603 has the labels of the 9603N with its own texts and a larger print on the top label; the code and the
frame are those of modules/9603N/label.py, and --side is as there.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from labellib import ROOT, import_file, label_main

base = import_file(os.path.join(ROOT, "modules", "9603N", "label.py"))

FONT_FILES = base.FONT_FILES | {"bold-italic": "SourceSans3-BoldIt.otf", "sans": "texgyreheros-regular.otf"}

# The printed serial number repeats the IMEI
IMEI = "300434000000000"

# The top label's text is printed taller than its fonts
TITLE_STRETCH, TOP_STRETCH = 1.28, 1.40

LINES = {
    "top": [
        ("IRIDIUM SATELLITE LLC", "bold-italic", 0.11, 19.17, -10.82, 1.62, TITLE_STRETCH),
        ("SBD9603X", "bold", -1.47, 5.84, -7.27, 1.39, TOP_STRETCH),
        ("SERIAL #", "bold", -1.34, 4.60, -1.48, 1.39, TOP_STRETCH),
        (IMEI, "bold", 5.55, 18.82, -1.48, 1.39, TOP_STRETCH),
        ("IMEI:", "bold", -1.46, 1.89, 4.33, 1.39, TOP_STRETCH),
        (IMEI, "bold", 2.85, 16.13, 4.33, 1.39, TOP_STRETCH),
    ],
    "bottom": [
        ("FCC ID: Q639603", "bold", -14.714, -2.025, 5.630, 1.183),
        ("IC: 4629A-9603", "bold", -14.714, -3.175, 7.900, 1.183),
        ("Assembled in Thailand", "bold", -14.800, 2.690, 10.165, 1.183),
        ("Model 9603", "bold", -14.740, -5.800, 12.735, 1.183),
        ("RoHS Compliant / Pb Free", "bold", -14.714, 4.926, 15.265, 1.183),
        ("To Contact Iridium Satellite,", "italic", -14.721, 3.920, 17.405, 1.113),
        ("Call +1.480.752.5155", "italic", -14.749, -0.290, 19.435, 1.113),
        ("N12037", "sans", 0.77, 6.14, 26.28, 1.10),
    ],
}

BARCODE_HEIGHT = 2.76
BARCODES = [
    (base.code39("SBD9603X"), -1.91, 25.28, -6.68, BARCODE_HEIGHT),
    (base.code39(IMEI), -1.89, 21.24, -1.03, BARCODE_HEIGHT),
    (base.code39(IMEI), -1.91, 21.27, 4.81, BARCODE_HEIGHT),
]


def build(side, fonts_dir, files=FONT_FILES):
    return base.build(side, fonts_dir, files, LINES, BARCODES)


def main():
    label_main(__doc__, build, base.frame, sides=True)


if __name__ == "__main__":
    main()

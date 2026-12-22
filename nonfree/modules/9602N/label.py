#!/usr/bin/env python3
"""Build the 9602N label SVGs from the artwork of the fetched label drawings.

The approval label is the print of drawing P2049-AW-001. The 9602N has no IMEI label drawing: the fixed print is
that of the 9602 drawing C7893-AW-003, and the model, serial number and IMEI are set in Arial, which that drawing
allows. The layout comes from modules/9602N/label.py; --side is as there.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
from labellib import ROOT, import_file, label_main
from pdf_paths import label_paths

base = import_file(os.path.join(ROOT, "modules", "9602N", "label.py"))

FONT_FILES = {"regular": "arial.ttf"}
ARIAL_CAPS = 2.02
VALUES = [
    (base.MODEL, "regular", 1.70, 17.60, 9.42, ARIAL_CAPS),
    (base.SERIAL, "regular", 7.52, 24.50, 15.70, ARIAL_CAPS),
    (base.IMEI, "regular", 9.06, 32.40, 21.98, ARIAL_CAPS),
]

IMEI_DRAWING = "9602-imei-label-C7893-AW-003.pdf"
# (file, which of the drawing's label outlines): the 9602N drawing's third one is its example for Thailand
APPROVAL_DRAWING = ("9602N-approval-label-P2049-AW-001.pdf", 2)


def placeholder(bounds):
    """True for the drawing's # runs after SN: and IMEI:."""
    return bounds[0] > 7 and bounds[1] > 12


def model_line(bounds):
    return 6.5 < bounds[1] and bounds[3] < 10


def build(side, fonts_dir, assets_dir, layout=base, values=VALUES, approval=APPROVAL_DRAWING, skip_model=True):
    drawings = os.path.join(os.path.dirname(os.path.normpath(assets_dir)), "drawings")
    if side == "bottom":
        return label_paths(os.path.join(drawings, approval[0]), base.LABEL_SIZE, approval[1], base.fmt)
    skip = lambda bounds: placeholder(bounds) or (skip_model and model_line(bounds))
    paths = label_paths(os.path.join(drawings, IMEI_DRAWING), base.LABEL_SIZE, 0, base.fmt, skip)
    return paths + base.text_paths(fonts_dir, FONT_FILES, values) + base.barcode_paths(layout.BARCODES)


def main():
    label_main(__doc__, build, base.frame, sides=True, assets=True)


if __name__ == "__main__":
    main()

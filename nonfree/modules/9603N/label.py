#!/usr/bin/env python3
"""Build the 9603N label SVGs with the fonts of the printed labels, the GMPCS-MoU roundel and the CE mark.

The layout comes from modules/9603N/label.py; --side is as there.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
from artwork import mark_paths, roundel_paths
from labellib import ROOT, import_file, label_main

base = import_file(os.path.join(ROOT, "modules", "9603N", "label.py"))

FONT_FILES = {
    "sans-bold": "arialbd.ttf", "sans-bold-italic": "arialbi.ttf",
    "bold": "MyriadPro-Bold.otf", "italic": "MyriadPro-SemiboldIt.otf",
}

SEAL_CENTRE = (-8.48, 22.84)
SEAL_ITU = (2.62, 1.07)
SEAL_DOT = 0.30
SEAL_LINE = 0.09
CE_INK = (-5.56, 20.68, 0.14, 24.78)


def build(side, fonts_dir, assets_dir, layout=base, files=FONT_FILES):
    paths = layout.build(side, fonts_dir, files)
    if side == "bottom":
        paths += roundel_paths(fonts_dir, base.fmt, SEAL_CENTRE, SEAL_ITU, SEAL_DOT, outline=SEAL_LINE)
        paths += mark_paths(os.path.join(assets_dir, "Conformite_Europeenne_logo.svg"), CE_INK, base.fmt)
    return paths


def main():
    label_main(__doc__, build, base.frame, sides=True, assets=True)


if __name__ == "__main__":
    main()

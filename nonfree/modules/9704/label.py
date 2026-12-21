#!/usr/bin/env python3
"""Build the 9704 label SVG with the fonts of the printed label, the Iridium logo, the CE mark and the
GMPCS-MoU roundel.

The layout comes from modules/9704/label.py.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
from artwork import logo_paths, mark_paths, roundel_paths
from labellib import ROOT, import_file, label_main

base = import_file(os.path.join(ROOT, "modules", "9704", "label.py"))

FONT_FILES = {"regular": "MyriadPro-Regular.otf", "bold": "MyriadPro-Bold.otf"}

# Logo -> label display coordinates: uniform scale (from the horizontal extent) and
# translation, matching the measured extremes: left edge of the first dot,
# right edge of the registered mark, and the vertical centre of the top/bottom extremes
SCALE = 0.1024620125
OFFSET_X, OFFSET_Y = 13.4746503138, -31.6385244965

CE_INK = (26.28659, -24.06151, 33.29127, -19.05565)

# GMPCS-MoU roundel: centre, size of the ITU lettering and dot diameter, display coordinates
SEAL_CENTER = (38.1691, -21.5598)
SEAL_ITU = (2.8098, 1.0992)
SEAL_DOT = 0.194


def build(fonts_dir, assets_dir):
    fmt = base.fmt
    logo = os.path.join(assets_dir, "Iridium_Satellite_LLC_logo.svg")
    paths = logo_paths(logo, lambda x, y: fmt(SCALE * x + OFFSET_X, SCALE * y + OFFSET_Y))
    paths += mark_paths(os.path.join(assets_dir, "Conformite_Europeenne_logo.svg"), CE_INK, fmt)
    paths += roundel_paths(fonts_dir, fmt, SEAL_CENTER, SEAL_ITU, SEAL_DOT)
    for name, (text, weight) in base.LINES.items():
        paths += base.line_paths(os.path.join(fonts_dir, FONT_FILES[weight]), text, base.TEXT_INK[name])
    return paths + base.box_paths()


def main():
    label_main(__doc__, build, base.frame, assets=True)


if __name__ == "__main__":
    main()

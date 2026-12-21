#!/usr/bin/env python3
"""Build the 9603 label SVGs with the fonts of the printed labels and their approval marks.

The layout comes from modules/9603/label.py and the marks of the 9603N from nonfree/modules/9603N/label.py;
--side is as there.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
from artwork import a_tick_paths
from labellib import ROOT, import_file, label_main

layout = import_file(os.path.join(ROOT, "modules", "9603", "label.py"))
marks = import_file(os.path.join(ROOT, "nonfree", "modules", "9603N", "label.py"))

FONT_FILES = marks.FONT_FILES | {"bold-italic": "MyriadPro-BoldIt.otf", "sans": "arial.ttf"}

A_TICK_INK = (0.78, 19.92, 5.95, 24.22)


def build(side, fonts_dir, assets_dir):
    paths = marks.build(side, fonts_dir, assets_dir, layout, FONT_FILES)
    if side == "bottom":
        paths += a_tick_paths(A_TICK_INK, layout.base.fmt)
    return paths


def main():
    label_main(__doc__, build, layout.base.frame, sides=True, assets=True)


if __name__ == "__main__":
    main()

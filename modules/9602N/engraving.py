#!/usr/bin/env python3
"""Build the SVG of the lettering recessed in the top of the 9602N casework.

Millimetres from the top left corner of the casework seen from above, with the header side on the left.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from labellib import ROOT, fit_line, group_paths, write_svg

SIZE = (45.0, 41.0)
TEXT, FONT = "iridium", "SourceSans3-Bold.otf"
INK = (17.95, 3.13, 37.34, 7.70)


def build(fonts_dir):
    fmt = lambda x, y: f"{x:.4f} {y:.4f}"
    return [d for glyph in fit_line(os.path.join(fonts_dir, FONT), TEXT, INK) for d in group_paths(glyph, fmt)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fonts", default=os.path.join(ROOT, "third_party", "fonts"))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    paths = build(args.fonts)
    write_svg(paths, args.out, SIZE, (0, 0, *SIZE))
    print(f"{len(paths)} paths written to {args.out}")


if __name__ == "__main__":
    main()

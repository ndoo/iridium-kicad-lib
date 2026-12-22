#!/usr/bin/env python3
"""Build the SVG of the Iridium logo recessed in the top of the 9602N casework.

The position comes from the casework view in the label drawing C7893-AW-003, in millimetres from that view's
top left corner.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
from artwork import logo_bounds, logo_paths
from labellib import ROOT, write_svg

SIZE = (45.0, 41.0)
LEFT, TOP, WIDTH = 7.62, 2.20, 29.72


def build(svg_file):
    """The logo without its registered mark, as the casework has it."""
    x0, y0, x1, _ = logo_bounds(svg_file, registered=False)
    scale = WIDTH / (x1 - x0)
    fmt = lambda x, y: f"{LEFT + (x - x0) * scale:.4f} {TOP + (y - y0) * scale:.4f}"
    return logo_paths(svg_file, fmt, registered=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fonts", help="unused; the free script takes it")
    ap.add_argument("--assets", default=os.path.join(ROOT, "third_party", "logos"), help="directory holding the fetched logo SVGs")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    paths = build(os.path.join(args.assets, "Iridium_Satellite_LLC_logo.svg"))
    write_svg(paths, args.out, SIZE, (0, 0, *SIZE))
    print(f"{len(paths)} paths written to {args.out}")


if __name__ == "__main__":
    main()

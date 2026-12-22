#!/usr/bin/env python3
"""Build the 9602 label SVGs from the artwork of the fetched label drawings C7893-AW-002 and C7893-AW-003.

The serial number and IMEI are set in Arial, which the IMEI label drawing allows. The layout comes from
modules/9602/label.py and the code from nonfree/modules/9602N/label.py; --side is as there.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
from labellib import ROOT, import_file, label_main

layout = import_file(os.path.join(ROOT, "modules", "9602", "label.py"))
shared = import_file(os.path.join(ROOT, "nonfree", "modules", "9602N", "label.py"))

VALUES = [(layout.SERIAL, *shared.VALUES[1][1:]), (layout.IMEI, *shared.VALUES[2][1:])]
APPROVAL_DRAWING = ("9602-approval-label-C7893-AW-002.pdf", 0)


def build(side, fonts_dir, assets_dir):
    return shared.build(side, fonts_dir, assets_dir, layout, VALUES, APPROVAL_DRAWING, skip_model=False)


def main():
    label_main(__doc__, build, layout.base.frame, sides=True, assets=True)


if __name__ == "__main__":
    main()

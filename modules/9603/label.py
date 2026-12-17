#!/usr/bin/env python3
"""Build the 9603N label SVGs (artwork for the 3D model) from fetched fonts and the CE logo.

--side top is the label with the barcodes, --side bottom the one with the approvals. With --free, only openly
licensed fonts are used and the GMPCS-MoU and CE marks are left out.

Geometry is in mm, measured from photos rectified to the shield outline, in the reader's view of each label:
x right, y down. x is the model's Y on the top label and its X on the bottom one; y is the other axis.
Output: filled paths in the same coordinates, fill-rule evenodd.
"""

import argparse
import os
import sys

from shapely.geometry import box

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from labellib import fit_line, group_paths, mark_paths, polygon_d, roundel_paths, write_svg


FONT_FILES = {
    "sans-bold": "arialbd.ttf", "sans-bold-italic": "arialbi.ttf",
    "bold": "MyriadPro-Bold.otf", "italic": "MyriadPro-SemiboldIt.otf",
}
FREE_FONT_FILES = {
    "sans-bold": "texgyreheros-bold.otf", "sans-bold-italic": "texgyreheros-bolditalic.otf",
    "bold": "SourceSans3-Bold.otf", "italic": "SourceSans3-SemiboldIt.otf",
}

SERIAL, IMEI = "000000", "300015010001100"

# (text, font, ink x0, ink x1, baseline, height of the capitals); only tracking varies to fill the width
LINES = {
    "top": [
        ("IRIDIUM SATELLITE LLC", "sans-bold-italic", -1.67, 21.45, -11.77, 1.389),
        ("SBD9603N", "sans-bold", -1.20, 6.62, -6.80, 1.093),
        ("SERIAL # " + SERIAL, "sans-bold", -1.19, 11.67, -1.87, 1.093),
        ("IMEI: " + IMEI, "sans-bold", -1.04, 16.46, 3.08, 1.093),
    ],
    "bottom": [
        ("FCC ID: Q639603N", "bold", -14.714, 0.000, 5.630, 1.183),
        ("IC: 4629A-9603N", "bold", -14.714, -1.885, 7.900, 1.183),
        ("Assembled in Thailand", "bold", -14.800, 2.690, 10.165, 1.183),
        ("Model 9603N", "bold", -14.740, -4.521, 12.735, 1.183),
        ("RoHS Compliant / Pb Free", "bold", -14.714, 4.926, 15.265, 1.183),
        ("To Contact Iridium Satellite,", "italic", -14.721, 3.920, 17.405, 1.113),
        ("Call +1.480.752.5155", "italic", -14.749, -0.290, 19.435, 1.113),
    ],
}

BARCODE_HEIGHT = 2.42

SEAL_CENTRE = (-8.48, 22.84)
SEAL_ITU = (2.62, 1.07)
SEAL_DOT = 0.30
SEAL_LINE = 0.09
CE_INK = (-5.56, 20.68, 0.14, 24.78)


def fmt(x, y):
    return "%.5f %.5f" % (x, y)


def text_paths(font, text, x0, x1, baseline, cap_height):
    caps = (baseline - cap_height, baseline)
    glyphs = fit_line(font, text, (x0, caps[0], x1, baseline), caps=caps)
    return [d for glyph in glyphs for d in group_paths(glyph, fmt)]


# ----------------------------------------------------------------------
# Barcodes
# ----------------------------------------------------------------------

CODE39_WIDE = 2.2  # width of a wide element in narrow ones
# Bars and spaces of each character, narrow (n) or wide (w)
CODE39 = dict(zip("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ*", (
    "nnnwwnwnn wnnwnnnnw nnwwnnnnw wnwwnnnnn nnnwwnnnw wnnwwnnnn nnwwwnnnn nnnwnnwnw wnnwnnwnn nnwwnnwnn "
    "wnnnnwnnw nnwnnwnnw wnwnnwnnn nnnnwwnnw wnnnwwnnn nnwnwwnnn nnnnnwwnw wnnnnwwnn nnwnnwwnn nnnnwwwnn "
    "wnnnnnnww nnwnnnnww wnwnnnnwn nnnnwnnww wnnnwnnwn nnwnwnnwn nnnnnnwww wnnnnnwwn nnwnnnwwn nnnnwnwwn "
    "wwnnnnnnw nwwnnnnnw wwwnnnnnn nwnnwnnnw wwnnwnnnn nwwnwnnnn nwnnwnwnn").split()))

# Element widths of each symbol value, in modules
CODE128 = (
    "212222 222122 222221 121223 121322 131222 122213 122312 132212 221213 221312 231212 112232 122132 122231 "
    "113222 123122 123221 223211 221132 221231 213212 223112 312131 311222 321122 321221 312212 322112 322211 "
    "212123 212321 232121 111323 131123 131321 112313 132113 132311 211313 231113 231311 112133 112331 132131 "
    "113123 113321 133121 313121 211331 231131 213113 213311 213131 311123 311321 331121 312113 312311 332111 "
    "314111 221411 431111 111224 111422 121124 121421 141122 141221 112214 112412 122114 122411 142112 142211 "
    "241211 221114 413111 241112 134111 111242 121142 121241 114212 124112 124211 411212 421112 421211 212141 "
    "214121 412121 111143 111341 131141 114113 114311 411113 411311 113141 114131 311141 411131 211412 211214 "
    "211232").split()
CODE128_START_C, CODE128_CODE_B, CODE128_STOP = 105, 100, "2331112"


def code39(text):
    """Widths of alternating bars and spaces."""
    widths = []
    for char in f"*{text}*":
        widths += [CODE39_WIDE if e == "w" else 1 for e in CODE39[char]] + [1]
    return widths[:-1]


def code128(digits):
    """Widths of alternating bars and spaces: digit pairs in code set C, an odd last digit in set B."""
    paired = len(digits) // 2 * 2
    values = [CODE128_START_C] + [int(digits[i:i + 2]) for i in range(0, paired, 2)]
    if digits[paired:]:
        values += [CODE128_CODE_B, ord(digits[-1]) - 32]
    check = (values[0] + sum(i * v for i, v in enumerate(values))) % 103
    return [int(w) for w in "".join(CODE128[v] for v in values + [check]) + CODE128_STOP]


# (element widths, x0, x1, top)
BARCODES = [
    (code39("SBD9603N"), -1.25, 24.06, -6.52),
    (code39(SERIAL), -1.25, 18.94, -1.56),
    (code128(IMEI), -1.19, 20.04, 3.39),
]


def barcode_paths(widths, x0, x1, top):
    """One rectangle per bar, scaled to x0..x1."""
    unit, pos, paths = (x1 - x0) / sum(widths), x0, []
    for i, width in enumerate(widths):
        if i % 2 == 0:
            paths.append(polygon_d(box(pos, top, pos + width * unit, top + BARCODE_HEIGHT)))
        pos += width * unit
    return paths


def build(side, fonts_dir, assets_dir, free=False):
    files = FREE_FONT_FILES if free else FONT_FILES
    paths = []
    for text, font, *place in LINES[side]:
        paths += text_paths(os.path.join(fonts_dir, files[font]), text, *place)
    if side == "top":
        for barcode in BARCODES:
            paths += barcode_paths(*barcode)
    elif not free:
        paths += roundel_paths(fonts_dir, fmt, SEAL_CENTRE, SEAL_ITU, SEAL_DOT, outline=SEAL_LINE)
        paths += mark_paths(os.path.join(assets_dir, "Conformite_Europeenne_logo.svg"), CE_INK, fmt)
    return paths


# Flat face of each shield: x, y, width, height
VIEWBOX = {"top": (-2.76, -16.40, 30.20, 28.20), "bottom": (-16.40, 3.24, 28.20, 24.20)}
PX_PER_MM = 40


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    third_party = os.path.join(os.path.dirname(os.path.dirname(here)), "third_party")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--side", choices=("top", "bottom"), required=True)
    ap.add_argument("--fonts", default=os.path.join(third_party, "fonts"))
    ap.add_argument("--assets", default=os.path.join(third_party, "logos"), help="directory holding the fetched logo SVGs")
    ap.add_argument("--free", action="store_true", help="use openly licensed fonts and leave out the approval marks")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    paths = build(args.side, args.fonts, args.assets, args.free)
    viewbox = VIEWBOX[args.side]
    write_svg(paths, args.out, tuple(round(v * PX_PER_MM) for v in viewbox[2:]), viewbox)
    print(f"{len(paths)} paths written to {args.out}")


if __name__ == "__main__":
    main()

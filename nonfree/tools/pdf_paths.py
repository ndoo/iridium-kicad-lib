"""Filled outlines of the artwork inside a label outline of a fetched drawing PDF, in label millimetres.

Reads the page's content stream: filled and stroked paths, and text set in embedded Type 1 fonts.
"""

import os
import sys
import tempfile

from fontTools.agl import UV2AGL
from fontTools.pens.recordingPen import RecordingPen
from fontTools.t1Lib import T1Font
from pypdf import PdfReader
from pypdf.generic import ContentStream
from shapely.geometry import LineString

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from labellib import flatten, group_paths, polygon_d

PT_PER_MM = 72 / 25.4
IDENTITY = (1, 0, 0, 1, 0, 0)
BASE_CODECS = {"/WinAnsiEncoding": "cp1252", "/MacRomanEncoding": "mac_roman"}


def mul(m, n):
    """The matrix that applies m, then n."""
    return (m[0] * n[0] + m[1] * n[2], m[0] * n[1] + m[1] * n[3],
            m[2] * n[0] + m[3] * n[2], m[2] * n[1] + m[3] * n[3],
            m[4] * n[0] + m[5] * n[2] + n[4], m[4] * n[1] + m[5] * n[3] + n[5])


def apply(m, p):
    return (m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5])


class Type1:
    """An embedded Type 1 font: glyph outlines and advances by character code, in thousandths of the size."""

    def __init__(self, font):
        descriptor = font["/FontDescriptor"]
        if "/FontFile" not in descriptor:
            raise ValueError(f"{font['/BaseFont']} has no embedded Type 1 program")
        # T1Font reads a file only
        with tempfile.NamedTemporaryFile(suffix=".pfa") as tmp:
            tmp.write(descriptor["/FontFile"].get_data())
            tmp.flush()
            t1 = T1Font(tmp.name, encoding="latin-1")
            t1.parse()
        self.glyphs = t1.getGlyphSet()
        names = list(t1["Encoding"])
        encoding = font.get("/Encoding")
        base = encoding if isinstance(encoding, str) else (encoding or {}).get("/BaseEncoding")
        if base in BASE_CODECS:
            for code in range(256):
                try:
                    names[code] = UV2AGL.get(ord(bytes([code]).decode(BASE_CODECS[base])), ".notdef")
                except UnicodeDecodeError:
                    names[code] = ".notdef"
        if encoding is not None and not isinstance(encoding, str):
            code = 0
            for item in encoding.get("/Differences", []):
                if isinstance(item, int):
                    code = item
                else:
                    names[code] = item[1:]
                    code += 1
        self.names = names
        self.first = font["/FirstChar"]
        self.widths = [float(w) for w in font["/Widths"]]
        self.cache = {}

    def advance(self, code):
        return self.widths[code - self.first]

    def outline(self, code):
        if code not in self.cache:
            pen = RecordingPen()
            self.glyphs[self.names[code]].draw(pen)
            subs = []
            for op, args in pen.value:
                if op == "moveTo":
                    subs.append([("M", [args[0]])])
                elif op == "lineTo":
                    subs[-1].append(("L", [args[0]]))
                elif op == "curveTo":
                    subs[-1].append(("C", list(args)))
            self.cache[code] = subs
        return self.cache[code]


def page_items(pdf_file):
    """The page's painted shapes in order, in points with y up.

    Each is (kind, sub-paths, colour, line width): kind "fill" or "stroke", colour the CMYK tuple, and for a
    text item kind "fill" with one item per string shown.
    """
    reader = PdfReader(pdf_file)
    page = reader.pages[0]
    fonts = {name: ref.get_object() for name, ref in page["/Resources"].get("/Font", {}).items()}
    loaded = {}
    items = []
    ctm, stack = IDENTITY, []
    fill, stroke, width = (0, 0, 0, 1), (0, 0, 0, 1), 1.0
    subs, start = [], None
    font, size, tc, tw, th, leading = None, 0, 0, 0, 1, 0
    tm = tlm = IDENTITY

    def show(codes):
        nonlocal tm
        if font not in loaded:
            loaded[font] = Type1(fonts[font]) if fonts[font]["/Subtype"] == "/Type1" else None
        face, glyphs = loaded[font], []
        for code in codes:
            if face is None:
                return
            trm = mul((size * th / 1000, 0, 0, size / 1000, 0, 0), mul(tm, ctm))
            glyphs += [[(cmd, [apply(trm, p) for p in pts]) for cmd, pts in s] for s in face.outline(code)]
            shift = (face.advance(code) / 1000 * size + tc + (tw if code == 32 else 0)) * th
            tm = mul((1, 0, 0, 1, shift, 0), tm)
        if glyphs:
            items.append(("fill", glyphs, fill, 0))

    def newline(tx, ty):
        nonlocal tm, tlm
        tm = tlm = mul((1, 0, 0, 1, tx, ty), tlm)

    for operands, op in ContentStream(page.get_contents(), reader).operations:
        op = op.decode()
        nums = [float(o) for o in operands] if op in ("cm", "m", "l", "c", "v", "y", "re", "k", "K", "w", "Td", "TD",
                                                      "Tm", "Tc", "Tw", "Tz", "TL") else []
        if op == "q":
            stack.append((ctm, fill, stroke, width))
        elif op == "Q":
            ctm, fill, stroke, width = stack.pop()
        elif op == "cm":
            ctm = mul(tuple(nums), ctm)
        elif op == "k":
            fill = tuple(nums)
        elif op == "K":
            stroke = tuple(nums)
        elif op == "w":
            width = nums[0]
        elif op == "m":
            start = apply(ctm, nums)
            subs.append([("M", [start])])
        elif op == "l":
            subs[-1].append(("L", [apply(ctm, nums)]))
        elif op == "c":
            subs[-1].append(("C", [apply(ctm, nums[i:i + 2]) for i in (0, 2, 4)]))
        elif op in ("v", "y"):
            last = subs[-1][-1][1][-1]
            end = apply(ctm, nums[2:])
            subs[-1].append(("C", [last, apply(ctm, nums[:2]), end] if op == "v" else [apply(ctm, nums[:2]), end, end]))
        elif op == "re":
            x, y, w, h = nums
            corners = [apply(ctm, p) for p in ((x, y), (x + w, y), (x + w, y + h), (x, y + h))]
            subs.append([("M", [corners[0]]), *(("L", [p]) for p in corners[1:]), ("L", [corners[0]])])
        elif op == "h":
            if subs and subs[-1][-1][1][-1] != subs[-1][0][1][0]:
                subs[-1].append(("L", [subs[-1][0][1][0]]))
        elif op in ("f", "F", "f*", "B", "B*", "b", "b*", "S", "s", "n"):
            if op in ("f", "F", "f*", "B", "B*", "b", "b*"):
                items.append(("fill", subs, fill, 0))
            if op in ("S", "s", "B", "B*", "b", "b*"):
                scale = abs(ctm[0] * ctm[3] - ctm[1] * ctm[2]) ** 0.5
                items.append(("stroke", subs, stroke, width * scale))
            subs = []
        elif op == "BT":
            tm = tlm = IDENTITY
        elif op == "Tf":
            font, size = operands[0], float(operands[1])
        elif op == "Tc":
            tc = nums[0]
        elif op == "Tw":
            tw = nums[0]
        elif op == "Tz":
            th = nums[0] / 100
        elif op == "TL":
            leading = nums[0]
        elif op == "Td":
            newline(*nums)
        elif op == "TD":
            leading = -nums[1]
            newline(*nums)
        elif op == "Tm":
            tm = tlm = tuple(nums)
        elif op == "T*":
            newline(0, -leading)
        elif op == "Tj":
            show(operands[0].original_bytes)
        elif op == "'":
            newline(0, -leading)
            show(operands[0].original_bytes)
        elif op == "TJ":
            for item in operands[0]:
                if isinstance(item, (int, float)):
                    tm = mul((1, 0, 0, 1, -float(item) / 1000 * size * th, 0), tm)
                else:
                    show(item.original_bytes)
    return items


def bounds(subs):
    pts = [p for s in subs for p in flatten(s, 8)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def label_outlines(items, size):
    """Bounds of the stroked outlines of `size` = (width, height) in mm, left to right and top to bottom."""
    want = [v * PT_PER_MM for v in size]
    found = []
    for kind, subs, _, _ in items:
        if kind != "stroke":
            continue
        for sub in subs:
            x0, y0, x1, y1 = bounds([sub])
            if abs(x1 - x0 - want[0]) < 0.5 and abs(y1 - y0 - want[1]) < 0.5:
                found.append((x0, y0, x1, y1))
    return sorted(set(found), key=lambda b: (-round(b[3]), b[0]))


def is_ink(colour):
    return sum(colour[:3]) / 3 + colour[3] > 0.5


def label_items(pdf_file, size, index):
    """(kind, sub-paths in label mm with y down, line width in mm) of the ink inside the index-th outline of `size`."""
    items = page_items(pdf_file)
    x0, y0, x1, y1 = label_outlines(items, size)[index]

    def to_label(p):
        return ((p[0] - x0) / PT_PER_MM, (y1 - p[1]) / PT_PER_MM)

    out = []
    for kind, subs, colour, width in items:
        subs = [s for s in subs if len(s) > 1]
        if not subs:
            continue
        bx0, by0, bx1, by1 = bounds(subs)
        inside = x0 - 0.1 <= bx0 and bx1 <= x1 + 0.1 and y0 - 0.1 <= by0 and by1 <= y1 + 0.1
        outline = abs(bx1 - bx0 - (x1 - x0)) < 0.5 and abs(by1 - by0 - (y1 - y0)) < 0.5
        if not inside or outline:
            continue
        if not is_ink(colour):
            raise ValueError(f"{pdf_file}: a paint without ink lies inside the label outline")
        out.append((kind, [[(cmd, [to_label(p) for p in pts]) for cmd, pts in s] for s in subs], width / PT_PER_MM))
    return out


def label_paths(pdf_file, size, index, fmt, skip=lambda bounds: False):
    """'d' strings of the ink inside the index-th outline of `size`; skip(bounds) leaves an item out."""
    paths = []
    for kind, subs, width in label_items(pdf_file, size, index):
        if skip(bounds(subs)):
            continue
        if kind == "fill":
            paths += group_paths(subs, fmt)
        else:
            for sub in subs:
                line = LineString(flatten(sub, 16)).buffer(width / 2, cap_style="flat", join_style="mitre")
                paths.append(polygon_d(line))
    return paths

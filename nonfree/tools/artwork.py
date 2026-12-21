"""Logo, approval mark and roundel outlines for the nonfree labels, read from the fetched SVGs and fonts."""

import math
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from labellib import arcs_to_curves, flatten, font_glyphs, group_paths, parse


# Net translation of the logo's two nested <g transform="translate()"> groups
GROUP_TX, GROUP_TY = -234 + 235.39561, -594.00154 + 596.32755


def _logo_data(svg_file):
    return [p.get("d") for p in ET.parse(svg_file).getroot().iter() if p.tag.endswith("path")]


def logo_bounds(svg_file):
    """(x0, y0, x1, y1) of Iridium_Satellite_LLC_logo.svg in its group coordinates."""
    pts = [p for d in _logo_data(svg_file) for s in parse(d) for p in flatten(s)]
    xs, ys = [p[0] + GROUP_TX for p in pts], [p[1] + GROUP_TY for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def logo_paths(svg_file, fmt):
    """'d' strings of the logo; fmt(x, y) maps group coordinates to 'X Y'."""
    shifted = lambda x, y: fmt(x + GROUP_TX, y + GROUP_TY)
    return [d for data in _logo_data(svg_file) for d in group_paths(parse(data), shifted)]


def mark_paths(svg_file, ink, fmt):
    """'d' strings of a filled SVG mark scaled to ink = (x0, y0, x1, y1)."""
    curves = [arcs_to_curves(p.get("d"))
              for p in ET.parse(svg_file).getroot().iter() if p.tag.endswith("path")]
    pts = [p for d in curves for s in parse(d) for p in flatten(s, 60)]
    mx0, my0 = min(p[0] for p in pts), min(p[1] for p in pts)
    mx1, my1 = max(p[0] for p in pts), max(p[1] for p in pts)
    sx = (ink[2] - ink[0]) / (mx1 - mx0)
    sy = (ink[3] - ink[1]) / (my1 - my0)
    place = lambda x, y: fmt(ink[0] + (x - mx0) * sx, ink[1] + (y - my0) * sy)
    return [d for curve in curves for d in group_paths(parse(curve), place)]


# GMPCS-MoU roundel, in mm from its centre
ROUNDEL_RADIUS, R_IN = 2.4841, 1.5739
CAP_HEIGHT = 0.5447
RING_FONT_FILE = "MyriadPro-Semibold.otf"
# text: (string, glyph centre angles in degrees (y up), baseline radius, clockwise with letters pointing outward?)
# the cap-height band is centred between the ring's inner and outer edges
R_MID = (ROUNDEL_RADIUS + R_IN) / 2
TOP = ("GMPCS-MOU", [164.224, 142.437, 121.764, 104.444, 87.637, 73.459, 55.723, 33.849, 13.649],
       R_MID - CAP_HEIGHT / 2, True)
BOTTOM = ("REGISTRY", [-147.655, -130.165, -111.925, -96.048, -82.433, -65.278, -47.363, -30.112],
          R_MID + CAP_HEIGHT / 2, False)
DOTS = [(-171.6, R_MID), (-11.2, R_MID)]

ITU_TEXT = "ITU"
ITU_FONT_FILE = "timesbd.ttf"

KAPPA = 0.5522847498


def _circle(cx, cy, r):
    p = [(cx + r, cy), (cx, cy + r), (cx - r, cy), (cx, cy - r)]
    k = KAPPA * r
    segs = [("M", [p[0]])]
    for i in range(4):
        a, b = p[i], p[(i + 1) % 4]
        # tangent directions for a counter-clockwise walk
        ta = (-(a[1] - cy), a[0] - cx)
        tb = (-(b[1] - cy), b[0] - cx)
        n = r
        segs.append(("C", [(a[0] + ta[0] / n * k, a[1] + ta[1] / n * k),
                           (b[0] - tb[0] / n * k, b[1] - tb[1] / n * k), b]))
    return segs


def _ring_text(fonts_dir, text, angles, r_base, clockwise, center):
    """Glyph contours (y down), one list per glyph, set on an arc at the given centre angles in degrees (y up)."""
    glyphs, cap, _ = font_glyphs(os.path.join(fonts_dir, RING_FONT_FILE), text)
    scale = CAP_HEIGHT / cap
    out = []
    for (subs, _, xc, _), deg in zip(glyphs, angles):
        phi = math.radians(deg)
        er = (math.cos(phi), math.sin(phi))
        et = (math.sin(phi), -math.cos(phi)) if clockwise else (-math.sin(phi), math.cos(phi))
        up = 1 if clockwise else -1

        def place(x, y):
            u = (x - xc) * scale
            v = y * scale
            px = er[0] * (r_base + up * v) + et[0] * u
            py = er[1] * (r_base + up * v) + et[1] * u
            return (center[0] + px, center[1] - py)

        out.append([[(cmd, [place(*p) for p in pts]) for cmd, pts in s] for s in subs])
    return out


def _itu(fonts_dir, ink):
    glyphs, cap, _ = font_glyphs(os.path.join(fonts_dir, ITU_FONT_FILE), ITU_TEXT)
    ys = [g[3][1] for g in glyphs] + [g[3][3] for g in glyphs]
    y0, y1 = min(ys), max(ys)
    scale = (ink[3] - ink[1]) / (y1 - y0)
    gap = (ink[2] - ink[0]) / scale
    first, last = glyphs[0], glyphs[-1]
    natural = (last[1] + last[3][2]) - (first[1] + first[3][0])
    track = (gap - natural) / (len(glyphs) - 1)
    out = []
    left = first[1] + first[3][0]
    for i, (subs, pen, _, _) in enumerate(glyphs):
        for s in subs:
            out.append([(cmd, [(ink[0] + (x + pen + i * track - left) * scale,
                                ink[3] - (y - y0) * scale) for x, y in pts]) for cmd, pts in s])
    return out


def roundel_paths(fonts_dir, fmt, center, itu_size, dot_diameter, outline=None):
    """'d' strings (even-odd fill) of the roundel: a solid ring with the lettering cut out of it, or with
    outline = line width, two circles with filled lettering between them."""
    cx, cy = center
    # An outline takes its width from the gap between the circles, on the outer side
    shift = (outline or 0) / 2
    lettering = []
    for text, angles, rb, cw in (TOP, BOTTOM):
        for glyph in _ring_text(fonts_dir, text, angles, rb - shift, cw, center):
            lettering += glyph
    for ang, r in DOTS:
        px = cx + (r - shift) * math.cos(math.radians(ang))
        py = cy - (r - shift) * math.sin(math.radians(ang))
        lettering.append(_circle(px, py, dot_diameter / 2))
    w, h = itu_size
    itu = _itu(fonts_dir, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
    circles = [_circle(cx, cy, ROUNDEL_RADIUS), _circle(cx, cy, R_IN)]
    if outline is None:
        return group_paths(circles + lettering + itu, fmt)
    rings = [[_circle(cx, cy, r), _circle(cx, cy, r - outline)] for r in (ROUNDEL_RADIUS, R_IN)]
    return [d for subs in (*rings, lettering, itu) for d in group_paths(subs, fmt)]

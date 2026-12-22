"""Logo, approval mark and roundel outlines for the nonfree labels, read from the fetched SVGs and fonts."""

import math
import os
import sys
import xml.etree.ElementTree as ET

from shapely.geometry import LineString, box

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from labellib import arcs_to_curves, flatten, font_glyphs, group_paths, parse


# Net translation of the logo's two nested <g transform="translate()"> groups
GROUP_TX, GROUP_TY = -234 + 235.39561, -594.00154 + 596.32755


def _logo_data(svg_file, registered=True):
    """The logo's path data; its last path is the registered mark."""
    data = [p.get("d") for p in ET.parse(svg_file).getroot().iter() if p.tag.endswith("path")]
    return data if registered else data[:-1]


def logo_bounds(svg_file, registered=True):
    """(x0, y0, x1, y1) of Iridium_Satellite_LLC_logo.svg in its group coordinates."""
    pts = [p for d in _logo_data(svg_file, registered) for s in parse(d) for p in flatten(s)]
    xs, ys = [p[0] + GROUP_TX for p in pts], [p[1] + GROUP_TY for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def logo_paths(svg_file, fmt, registered=True):
    """'d' strings of the logo; fmt(x, y) maps group coordinates to 'X Y'."""
    shifted = lambda x, y: fmt(x + GROUP_TX, y + GROUP_TY)
    return [d for data in _logo_data(svg_file, registered) for d in group_paths(parse(data), shifted)]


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


# A-Tick mark: centre lines of the outline (start of the base, two rounded corners, right leg) and of the
# tick, in units of the mark's own drawing with y down; the foot of the right leg is cut level with the base
A_TICK_LINE = [(533, 624), (75, 624), (355, 93), (711, 695)]
A_TICK_CORNER_R, A_TICK_WIDTH = (55, 40), 62
A_TICK_TICK, A_TICK_TICK_WIDTH = [(230, 482), (307, 562), (447, 357)], 24


def _fillet(a, corner, b, r, n=16):
    """Points of the arc of radius r that rounds `corner` between the lines to a and b."""
    ua, ub = ([(p[i] - corner[i]) / math.dist(p, corner) for i in (0, 1)] for p in (a, b))
    half = math.acos(ua[0] * ub[0] + ua[1] * ub[1]) / 2
    reach, bisect = r / math.tan(half), [ua[i] + ub[i] for i in (0, 1)]
    centre = [corner[i] + bisect[i] / math.hypot(*bisect) * r / math.sin(half) for i in (0, 1)]
    start, end = ([corner[i] + u[i] * reach for i in (0, 1)] for u in (ua, ub))
    a0 = math.atan2(start[1] - centre[1], start[0] - centre[0])
    sweep = (math.atan2(end[1] - centre[1], end[0] - centre[0]) - a0 + math.pi) % (2 * math.pi) - math.pi
    return [(centre[0] + r * math.cos(a0 + sweep * i / n), centre[1] + r * math.sin(a0 + sweep * i / n))
            for i in range(n + 1)]


def a_tick_paths(ink, fmt):
    """'d' strings of the A-Tick mark scaled to ink = (x0, y0, x1, y1)."""
    start, left, apex, foot = A_TICK_LINE
    line = [start, *_fillet(start, left, apex, A_TICK_CORNER_R[0]), *_fillet(left, apex, foot, A_TICK_CORNER_R[1]), foot]
    outline = LineString(line).buffer(A_TICK_WIDTH / 2, cap_style="flat", quad_segs=16)
    mx0, my0, mx1, _ = outline.bounds
    outline = outline.intersection(box(mx0, my0, mx1, start[1] + A_TICK_WIDTH / 2))
    tick = LineString(A_TICK_TICK).buffer(A_TICK_TICK_WIDTH / 2, cap_style="flat", join_style="mitre")
    mx0, my0, mx1, my1 = outline.bounds
    sx, sy = (ink[2] - ink[0]) / (mx1 - mx0), (ink[3] - ink[1]) / (my1 - my0)
    place = lambda x, y: fmt(ink[0] + (x - mx0) * sx, ink[1] + (y - my0) * sy)
    return ["M " + " L ".join(place(*p) for p in poly.exterior.coords[:-1]) + " Z" for poly in (outline, tick)]

"""Small geometric contour kit used to draw the new glyphs (Cyrillic, Vietnamese, currency).

The base Wanted Sans is a geometric sans built from true quadratic curves: a circle-like
`O` is 8 on-curve + 8 off-curve points (two 45-degree quadratic arcs per quadrant), stems have
constant thickness (s) and flat terminals.  Everything here follows the same recipe:

* `ellipse` / `ring`  : quadratic ellipse with `n` on-curve points (n=8 like base `O`, n=6..8
  for bowls; `ry` may differ from `rx` for slight oval bowls like base `o`).
* `dshape`            : a "D bowl" — flat vertical left edge + quadratic elliptical right side
  whose wall is `s` thick on the right and `t` thick at top and bottom.  Fonts with geometric
  constructions use this for B/P/R/D bowls; we use it for the Cyrillic hard-sign / yer letters.
* `rect`, `poly`      : straight stems and bars with flat (unstroked) terminals.

All contours are lists of (x, y, on_curve).  Outer contours are clockwise (TrueType
convention), counters are counter-clockwise.
"""
import math

N_ARC = 12  # quadratic segments per full ellipse (base O: 4 on-curve + 12 off-curve points)


def _r(v):
    return int(round(v))


def _area2(pts):
    a = 0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i][0], pts[i][1]
        x1, y1 = pts[(i + 1) % n][0], pts[(i + 1) % n][1]
        a += x0 * y1 - x1 * y0
    return a


def _finish(pts, clockwise=True):
    """pts: [(x,y[,flag]), ...] -> contour oriented clockwise (outer) or counter-clockwise."""
    out = [(_r(p[0]), _r(p[1]), p[2] if len(p) > 2 else 1) for p in pts]
    # signed area > 0 => counter-clockwise in y-up coordinates
    if (_area2(out) > 0) == clockwise:
        out.reverse()
    return out


def cw(pts):
    return _finish(pts, True)


def ccw(pts):
    return _finish(pts, False)


def rect(x0, y0, x1, y1):
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    return cw([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def poly(pts, clockwise=True):
    return _finish(pts, clockwise)


def qarc(cx, cy, rx, ry, a0, a1, n=4, include_start=True):
    """Quadratic arc from angle a0 to a1 (degrees, y-up).

    Returns [(x, y, flag), ...] with on-curve points at the segment ends and off-curve
    control points (tangent intersections) in between, exactly like TrueType quadratics.
    """
    pts = []
    da = math.radians((a1 - a0) / n)
    half = abs(da) / 2.0
    k = 1.0 / math.cos(half) if half > 0 else 1.0
    for i in range(n + 1):
        a = math.radians(a0) + da * i
        if i == 0:
            if include_start:
                pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a), 1))
        else:
            am = a - da / 2.0
            pts.append((cx + rx * k * math.cos(am), cy + ry * k * math.sin(am), 0))
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a), 1))
    return pts


def arc(cx, cy, rx, ry, a0, a1, n=4, clockwise=True):
    """Compatibility helper: quadratic arc points (same as qarc with sign handling)."""
    return qarc(cx, cy, rx, ry, a0, a1, n=n)


def ellipse_pts(cx, cy, rx, ry, n=N_ARC, clockwise=True):
    a0, a1 = (90.0, -270.0) if clockwise else (-270.0, 90.0)
    pts = qarc(cx, cy, rx, ry, a0, a1, n=n)
    return pts[:-1]  # drop duplicated closing point


def ellipse(cx, cy, rx, ry, n=N_ARC, clockwise=True):
    return _finish(ellipse_pts(cx, cy, rx, ry, n=n, clockwise=clockwise), clockwise)


def ring(cx, cy, rx, ry, rx_in, ry_in, n=N_ARC):
    return [ellipse(cx, cy, rx, ry, n=n, clockwise=True),
            ellipse(cx, cy, rx_in, ry_in, n=n, clockwise=False)]


def dshape(x_left, y0, y1, x_max, s, t, n=6):
    """Flat-left 'D' bowl with an elliptical right side (geometric B/P/D construction).

    Outer right extent x_max; right wall is s thick, top/bottom walls are t thick.
    Returns [outer clockwise, inner counter-clockwise].
    """
    rx = x_max - x_left
    ry = (y1 - y0) / 2.0
    cy = (y0 + y1) / 2.0
    outer = qarc(x_left, cy, rx, ry, 90, -90, n=n)            # top-left -> right -> bottom-left
    inner = qarc(x_left, cy, rx - s, ry - t, -90, 90, n=n)    # bottom-left -> right -> top-left
    return [outer, inner]


def mirror_x(contours, width):
    """Reflect contours about x = width/2.  A reflected closed contour reverses orientation,
    so each contour's point order is reversed to keep outer=clockwise / counter=counter-clockwise."""
    out = []
    for c in contours:
        pts = [(width - x, y, on) for x, y, on in c]
        pts.reverse()
        out.append(pts)
    return out


def shift(contours, dx, dy):
    return [[(_r(x + dx), _r(y + dy), on) for x, y, on in c] for c in contours]


def bbox(contours):
    xs = [p[0] for c in contours for p in c]
    ys = [p[1] for c in contours for p in c]
    return min(xs), min(ys), max(xs), max(ys)


def xform(contours, sx=1.0, sy=1.0, dx=0.0, dy=0.0):
    out = []
    for c in contours:
        pts = [(_r(x * sx + dx), _r(y * sy + dy), on) for x, y, on in c]
        if sx * sy < 0:
            pts.reverse()
        out.append(pts)
    return out

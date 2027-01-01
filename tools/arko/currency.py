"""Extra currency signs for Arkotery Sans, drawn with the same geometric kit as the
base Latin and the Cyrillic/Vietnamese extensions (constant stems, flat terminals,
quadratic bowls; base letters are reused where the sign is built on them).
"""
import math

from . import geo
from .skeleton import CAP, XH


def _cb(m):
    """thickness of added horizontal overlay bars (slightly lighter than the main cap bar)"""
    return m.mix(124, 146, thin=73)


def _cv(m):
    """thickness of added vertical overlay stems"""
    return m.mix(124, 146, thin=80)


def _cs(m):
    """stroke thickness for currency signs built entirely from custom geometry"""
    return m.mix(176, 300, thin=80)


def _slash(xb, yb, yt, slant, w):
    """parallelogram band, horizontal width w, running from (xb, yb) to (xb+slant, yt)."""
    return geo.cw([(xb - w / 2.0, yb), (xb + w / 2.0, yb),
                   (xb + slant + w / 2.0, yt), (xb + slant - w / 2.0, yt)])


def _hband(x0, x1, yc, h):
    return geo.rect(x0, yc - h / 2.0, x1, yc + h / 2.0)


def _copy_shift(m, name, dx=0):
    return geo.shift(m.base(name), dx, 0)


def _bbox(m, name):
    return geo.bbox(m.base(name))


def _band(xL, xR, ycL, slope, t):
    """Diagonal band from xL to xR rising to the right, perpendicular thickness t."""
    ycR = ycL + slope * (xR - xL)
    L = math.hypot(xR - xL, ycR - ycL)
    nx, ny = -(ycR - ycL) / L, (xR - xL) / L
    h = t / 2.0
    return geo.cw([
        (xL - nx * h, ycL - ny * h), (xR - nx * h, ycR - ny * h),
        (xR + nx * h, ycR + ny * h), (xL + nx * h, ycL + ny * h),
    ])


def _quad_pts(p0, p1, p2, n=10):
    out = []
    for i in range(n + 1):
        t = i / float(n)
        x = (1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1]
        out.append((x, y))
    return out


def _cubic_pts(p0, p1, p2, p3, n=12):
    out = []
    for i in range(n + 1):
        t = i / float(n)
        s = 1 - t
        x = s**3*p0[0] + 3*s*s*t*p1[0] + 3*s*t*t*p2[0] + t**3*p3[0]
        y = s**3*p0[1] + 3*s*s*t*p1[1] + 3*s*t*t*p2[1] + t**3*p3[1]
        out.append((x, y))
    return out


def _stroke_polyline(pts, t, flat_end=False):
    """Outline of a constant-thickness stroke along a polyline (miter joins)."""
    n = len(pts)
    dirs = []
    for i in range(n - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        L = math.hypot(dx, dy) or 1.0
        dirs.append((dx / L, dy / L))
    norms = [(-d[1], d[0]) for d in dirs]
    left, right = [], []
    for i in range(n):
        if i == 0:
            nx, ny = norms[0]
            sc = t / 2.0
        elif i == n - 1:
            nx, ny = norms[-1]
            sc = t / 2.0
        else:
            nx = norms[i - 1][0] + norms[i][0]
            ny = norms[i - 1][1] + norms[i][1]
            L = math.hypot(nx, ny) or 1.0
            nx /= L
            ny /= L
            dot = nx * norms[i][0] + ny * norms[i][1]
            sc = (t / 2.0) / max(dot, 0.3)
        left.append((pts[i][0] + nx * sc, pts[i][1] + ny * sc))
        right.append((pts[i][0] - nx * sc, pts[i][1] - ny * sc))
    if flat_end:
        y_end = pts[-1][1]
        d = dirs[-1]
        nrm = norms[-1]
        for i, arr in enumerate((left, right)):
            sign = 1.0 if i == 0 else -1.0
            x0 = pts[-2][0] + sign * nrm[0] * t / 2.0
            y0 = pts[-2][1] + sign * nrm[1] * t / 2.0
            s = (y_end - y0) / d[1] if abs(d[1]) > 1e-9 else 0.0
            arr[-1] = (x0 + d[0] * s, y_end)
    return geo.cw(left + list(reversed(right)))


# --------------------------------------------------------------------------- signs
def u20A1(m):  # ₡ colon: C with two parallel slashes
    adv = m.adv("C") + m.mix(110, 150)
    c = list(m.base("C"))
    w = m.mix(124, 136, thin=73)
    yb, yt = -m.mix(140, 160), CAP + m.mix(150, 180)
    sl = m.mix(350, 390)
    sep = m.mix(360, 300)
    frac = (CAP / 2.0 - yb) / (yt - yb)
    xm = adv / 2.0 - frac * sl
    c.append(_slash(xm - sep / 2.0, yb, yt, sl, w))
    c.append(_slash(xm + sep / 2.0, yb, yt, sl, w))
    return adv, c


def u20A3(m):  # ₣ franc: F with a crossbar through the lower stem
    adv = m.adv("F")
    c = list(m.base("F"))
    b = _bbox(m, "F")
    w = _cb(m)
    yc = CAP * 0.228
    c.append(_hband(b[0] - m.mix(140, 170), b[0] + m.mix(480, 560), yc, w))
    return adv, c


def u20A4(m):  # ₤ lira: sterling-form stem and foot with two horizontal bars
    adv = m.adv("sterling")
    cs = list(m.base("sterling"))
    # The base sterling has one crossbar (a separate 4-point contour); replace it
    # with the two bars of the lira sign.
    bar = cs.pop(1)
    bx0 = min(p[0] for p in bar)
    bx1 = max(p[0] for p in bar)
    w = m.mix(124, 144, thin=73)
    foot_top = m.mix(204, 424)
    yc_low = foot_top + m.mix(264, 128) + w / 2.0
    yc_hi = yc_low + w + m.mix(158, 96)
    for yc in (yc_hi, yc_low):
        cs.append(_hband(bx0, bx1, yc, w))
    return adv, cs


def u20A6(m):  # ₦ naira: N with two horizontal bars
    adv = m.adv("N")
    c = list(m.base("N"))
    b = _bbox(m, "N")
    w = _cb(m)
    for yc in (CAP * 0.42, CAP * 0.66):
        c.append(_hband(b[0] - m.mix(40, 30), b[2] + m.mix(40, 30), yc, w))
    return adv, c


def u20A7(m):  # ₧ peseta: P + t
    P_adv = m.adv("P")
    pb = _bbox(m, "P")
    tb = _bbox(m, "t")
    t_adv = m.adv("t")
    gap = m.mix(40, 36)
    dx = pb[2] + gap - tb[0]
    adv = P_adv + t_adv - tb[0]
    return adv, list(m.base("P")) + _copy_shift(m, "t", dx)


def u20A8(m):  # ₨ rupee (Rs): R + s
    R_adv = m.adv("R")
    rb = _bbox(m, "R")
    sb = _bbox(m, "s")
    s_adv = m.adv("s")
    gap = m.mix(36, 76)
    dx = rb[2] + gap - sb[0]
    adv = R_adv + s_adv - sb[0]
    return adv, list(m.base("R")) + _copy_shift(m, "s", dx)


def u20AA(m):  # ₪ shekel: two interlocking rounded hooks (as in the official sign)
    adv = m.mix(1480, 1700)
    x0 = m.mix(118, 96)
    cs = _cs(m)
    cx = adv / 2.0
    gap = m.mix(184, 220)
    x_outer = cx + gap / 2.0 + cs        # outer edge of the left hook's right leg
    r_o = m.mix(380, 520)                # outer corner radius
    r_i = r_o - cs
    yc = CAP - r_o                       # centre of both quarter-round corners
    xc = x_outer - r_o
    y_low = m.mix(520, 500)              # free end of the left hook's right leg
    # left hook: square top-left corner, rounded top-right bend, long left stem
    outer = geo.qarc(xc, yc, r_o, r_o, 90, 0, n=4)      # top edge -> right edge
    inner = geo.qarc(xc, yc, r_i, r_i, 0, 90, n=4)      # right edge -> top edge
    pts = [(x0, 0, 1), (x0, CAP, 1)] + outer[1:]
    pts += [(x_outer, y_low, 1), (x_outer - cs, y_low, 1)]
    pts += inner
    pts += [(x0 + cs, CAP - cs, 1), (x0 + cs, 0, 1)]
    left = geo.cw(pts)
    # right hook is the left hook rotated 180 degrees about the glyph centre
    right = geo.cw([(adv - x, CAP - y, on) for x, y, on in left])
    return adv, [left, right]


def u20AB(m):  # ₫ dong: d with a high crossbar on the ascender and an underline
    adv = m.adv("d")
    c = list(m.base("d"))
    db = _bbox(m, "d")
    w = _cb(m)
    wd = db[2] - db[0]

    def ccw_band(x0, x1, y0, y1):
        # base d has CCW outer contours, so its overlays must be CCW too
        return geo.ccw([(x0, y1), (x1, y1), (x1, y0), (x0, y0)])

    # crossbar high on the ascender (as in Noto's dong sign)
    yc = CAP * 0.894
    c.append(ccw_band(db[0] + 0.366 * wd, db[0] + 1.16 * wd, yc - w / 2.0, yc + w / 2.0))
    # underline below the descender
    u0 = db[0] + 0.10 * wd
    u1 = db[0] + 1.07 * wd
    uy = -m.mix(235, 250)
    c.append(ccw_band(u0, u1, uy - w / 2.0, uy + w / 2.0))
    return adv, c


def u20AD(m):  # ₭ kip: K with a mid-height horizontal stroke across its full width
    adv = m.adv("K")
    c = list(m.base("K"))
    b = _bbox(m, "K")
    w = _cb(m)
    x0 = max(0.0, b[0] - m.mix(130, 112))
    x1 = b[2] - m.mix(100, 130)
    c.append(_hband(x0, x1, CAP * 0.508, w))
    return adv, c


def u20AE(m):  # ₮ tugrik: T crossed by two parallel diagonal strokes
    adv = m.adv("T")
    c = list(m.base("T"))
    b = _bbox(m, "T")
    cx = (b[0] + b[2]) / 2.0
    w = _cb(m)
    half = m.mix(385, 392)
    slope = m.mix(0.686, 0.52)
    y0 = m.mix(230, 150)
    sep = m.mix(350, 320)
    for k in (0, 1):
        c.append(_band(cx - half, cx + half, y0 + k * sep, slope, w))
    return adv, c


def u20B1(m):  # ₱ peso: P with two horizontal bars through the bowl
    adv = m.adv("P") + m.mix(120, 150)
    c = list(m.base("P"))
    b = _bbox(m, "P")
    # keep the two bars thin enough to leave three visible bowl openings at Black
    w = m.mix(124, 96, thin=73)
    x0 = b[0] - m.mix(150, 150)
    x1 = b[2] + m.mix(120, 140)
    for yc in (m.mix(880, 875), m.mix(1130, 1010)):
        c.append(_hband(x0, x1, yc, w))
    return adv, c


def u20B2(m):  # ₲ guarani: G crossed by a vertical stem
    adv = m.adv("G") + m.mix(40, 70)
    c = list(m.base("G"))
    b = _bbox(m, "G")
    w = _cv(m)
    cx = (b[0] + b[2]) / 2.0
    c.append(m.rect(cx - w / 2.0, -m.mix(150, 170), cx + w / 2.0, CAP + m.mix(140, 160)))
    return adv, c


def u20B4(m):  # ₴ hryvnia: two opposing hooks joined by two horizontal bars
    adv = m.mix(1240, 1400)
    xL = m.mix(92, 72)
    xR = adv - xL
    cx = adv / 2.0
    cs = _cs(m)
    cb = _cb(m)
    ymid = CAP / 2.0
    dybar = m.mix(166, 160)
    yU = ymid - dybar
    yL = ymid + dybar
    c = [
        m.rect(xL, yU - cb / 2.0, xR, yU + cb / 2.0),
        m.rect(xL, yL - cb / 2.0, xR, yL + cb / 2.0),
    ]
    rx_o = (xR - cx) - m.mix(70, 90)
    ry_o = (CAP + m.mix(22, 26)) - yL
    outer = geo.qarc(cx, yL, rx_o, ry_o, 140, 0, n=7)
    inner = geo.qarc(cx, yL, rx_o - cs, ry_o - cs, 0, 140, n=7)
    top_hook = geo.cw(outer + inner)
    c.append(top_hook)
    c.append(geo.cw([(adv - x, CAP - y, on) for x, y, on in top_hook]))
    return adv, c


def u20B5(m):  # ₵ cedi: C with a vertical stroke
    adv = m.adv("C") + m.mix(50, 80)
    c = list(m.base("C"))
    b = _bbox(m, "C")
    w = _cv(m)
    cx = (b[0] + b[2]) / 2.0
    c.append(m.rect(cx - w / 2.0, -m.mix(130, 150), cx + w / 2.0, CAP + m.mix(140, 160)))
    return adv, c


def u20B8(m):  # ₸ tenge: T with a second top bar
    adv = m.adv("T")
    c = list(m.base("T"))
    b = _bbox(m, "T")
    w = _cb(m)
    gap = m.mix(130, 120)
    top = CAP - m.t - gap
    c.append(m.rect(b[0] - m.mix(0, 10), top - w, b[2] + m.mix(20, 30), top))
    return adv, c


def u20B9(m):  # ₹ rupee: two top bars with a curved spine and diagonal leg
    adv = m.mix(1200, 1360)
    x0 = m.mix(146, 116)
    xR = adv - x0
    W = xR - x0
    cb = _cb(m)
    gap = m.mix(205, 235)
    y2t = CAP - cb - gap
    y2b = y2t - cb
    c = [
        m.rect(x0, CAP - cb, xR, CAP),
        m.rect(x0, y2b, xR, y2t),
    ]
    ts = m.mix(120, 174, thin=80)
    y_start = CAP - cb
    y_join = 0.47 * CAP
    y_max = (y2t + y2b) / 2.0
    a = (x0 + 0.43 * W, y_start)
    mx = x0 + 0.585 * W
    mid = (mx, y_max)
    e = (x0 + 0.22 * W, y_join)
    p3 = (x0 + 0.57 * W, 0)
    s1 = _cubic_pts(a, (x0 + 0.62 * W, y_start - 0.35 * (y_start - y_max)),
                    (mx, y_max + 0.45 * (y_start - y_max)), mid, n=8)
    s2 = _cubic_pts(mid, (mx, y_max - 0.35 * (y_max - y_join)),
                    (e[0], y_join + 0.35 * (y_max - y_join)), e, n=8)
    pts = s1 + s2[1:] + [p3]
    c.append(_stroke_polyline(pts, ts, flat_end=True))
    return adv, c


def u20BA(m):  # ₺ lira: J-hook stem with horizontal terminal + two slanted bars
    adv = m.mix(1220, 1400)
    x0 = m.mix(230, 215)
    cs = _cs(m)
    rx = m.mix(400, 470)
    ry = m.mix(700, 760)
    cx = x0 + rx
    outer = geo.qarc(cx, ry, rx, ry, 180, 360, n=7)
    inner = geo.qarc(cx, ry, rx - cs, ry - cs, 360, 180, n=7, include_start=False)
    contour = [(x0, CAP, 1)] + outer + [(cx + rx - cs, ry, 1)] + inner + [(x0 + cs, CAP, 1)]
    c = [geo.cw(contour)]
    w = _cb(m)
    xL = x0 - m.mix(190, 205)
    xR = x0 + m.mix(570, 650)
    slope = m.mix(0.80, 0.74)
    yL = m.mix(575, 555)
    dy = m.mix(295, 300)
    for k in (0, 1):
        c.append(_band(xL, xR, yL + k * dy, slope, w))
    return adv, c


def u20BC(m):  # ₼ manat: arch with a tall central stem
    adv = m.mix(1300, 1480)
    x0 = m.mix(120, 96)
    cx = adv / 2.0
    cs = _cs(m)
    cb = _cb(m)
    rx = cx - x0
    yc = m.mix(600, 660)
    y_top = m.mix(1020, 1060)
    ry = y_top - yc
    outer = geo.qarc(cx, yc, rx, ry, 180, 0, n=6)
    inner = geo.qarc(cx, yc, rx - cs, ry - cb, 0, 180, n=6)
    contour = [(cx - rx, 0, 1)] + outer + [(cx + rx, 0, 1), (cx + rx - cs, 0, 1)] + inner + [(cx - rx + cs, 0, 1)]
    c = [geo.cw(contour)]
    c.append(m.rect(cx - cs / 2.0, m.mix(330, 340), cx + cs / 2.0, CAP))
    return adv, c


def u20BD(m):  # ₽ ruble: P with bowl-foot extension left and a bar below the bowl
    adv = m.adv("P") + m.mix(30, 60)
    c = list(m.base("P"))
    b = _bbox(m, "P")
    w = _cb(m)
    # upper stroke extends the bowl's bottom wall to the left of the stem
    yo = m.mix(568, 412)
    yi = m.mix(732, 788)
    c.append(m.rect(b[0] - m.mix(160, 180), yo, b[0] + m.s * 0.5, yi))
    # lower crossbar through the stem below the bowl
    c.append(_hband(b[0] - m.mix(160, 180), b[0] + m.mix(500, 580), m.mix(336, 250), w))
    return adv, c


def u20BE(m):  # ₾ lari: 270-degree arc open lower-right, baseline foot, two top bars
    adv = m.adv("C") + m.mix(90, 120)
    cx = adv / 2.0
    cs = _cs(m)
    cb = _cb(m)
    rx = m.mix(650, 710)
    ry = m.mix(660, 700)
    cy = m.mix(760, 740)
    outer = geo.qarc(cx, cy, rx, ry, 270, 0, n=8)
    inner = geo.qarc(cx, cy, rx - cs, ry - cs, 0, 270, n=8)
    arc = geo.cw(outer + inner)
    wf = m.mix(154, 250, thin=73)
    foot = m.rect(cx - rx + m.mix(95, 120), 0, cx + rx - m.mix(90, 110), wf)
    y1 = CAP + m.mix(112, 140)
    bars = []
    cbar = _cv(m)
    for dx in (-m.mix(148, 160), m.mix(148, 160)):
        bars.append(m.rect(cx + dx - cbar / 2.0, cy, cx + dx + cbar / 2.0, y1))
    return adv, [arc, foot] + bars


def u20BF(m):  # ₿ bitcoin: B with two vertical bars protruding above and below
    adv = m.adv("B") + m.mix(40, 70)
    c = list(m.base("B"))
    b = _bbox(m, "B")
    w = m.mix(112, 140, thin=80)
    wd = b[2] - b[0]
    y_top = CAP + m.mix(150, 180)
    y_bot = -m.mix(150, 170)
    for frac in (0.34, 0.55):
        cx = b[0] + wd * frac
        # top bar attaches to the top bowl stroke, bottom bar to the base stroke
        c.append(m.rect(cx - w / 2.0, CAP - m.mix(180, 240), cx + w / 2.0, y_top))
        c.append(m.rect(cx - w / 2.0, y_bot, cx + w / 2.0, m.mix(180, 240)))
    return adv, c


GLYPHS = [
    ("uni20A1", 0x20A1, u20A1), ("uni20A3", 0x20A3, u20A3), ("uni20A4", 0x20A4, u20A4),
    ("uni20A6", 0x20A6, u20A6), ("uni20A7", 0x20A7, u20A7), ("uni20A8", 0x20A8, u20A8),
    ("uni20AA", 0x20AA, u20AA), ("uni20AB", 0x20AB, u20AB), ("uni20AD", 0x20AD, u20AD),
    ("uni20AE", 0x20AE, u20AE), ("uni20B1", 0x20B1, u20B1), ("uni20B2", 0x20B2, u20B2),
    ("uni20B4", 0x20B4, u20B4), ("uni20B5", 0x20B5, u20B5), ("uni20B8", 0x20B8, u20B8),
    ("uni20B9", 0x20B9, u20B9), ("uni20BA", 0x20BA, u20BA), ("uni20BC", 0x20BC, u20BC),
    ("uni20BD", 0x20BD, u20BD), ("uni20BE", 0x20BE, u20BE), ("uni20BF", 0x20BF, u20BF),
]


def add_currency(adder):
    for name, cp, fn in GLYPHS:
        adder.add(name, fn, cmap=cp, kind="base")

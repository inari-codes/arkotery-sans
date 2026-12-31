"""Cyrillic glyph set for Arkotery Sans.

Russian alphabet + Ukrainian (Є І Ї Ґ), Belarusian (Ў), Serbian/Macedonian
(Ђ Ћ Љ Њ Џ Ѕ Ј Ѓ Ќ).  Shapes identical to Latin letters reuse the base outlines; the rest are
built from the geometric kit (constant stems, D-bowls with flat left edge, straight bars).
"""
from . import geo
from .skeleton import CAP, XH


# --------------------------------------------------------------------------- helpers
def _copy(m, name, adv_delta=0):
    return m.adv(name) + adv_delta, m.base(name)


def accent(m, base_contours, markname, cap=True, stack=0, dx_extra=0, dy_extra=0):
    bc = geo.bbox(base_contours)
    mk = m.base(markname)
    mc = geo.bbox(mk)
    dx = int(round((bc[0] + bc[2]) / 2.0 - (mc[0] + mc[2]) / 2.0)) + dx_extra
    dy = (416 if cap else 0) + stack + dy_extra
    return geo.shift(mk, dx, dy)


def with_marks(m, base_name, marks, advance=None, cap=True, stack_marks=()):
    """base glyph copied by name + marks placed by centre.  marks: list of mark glyph names.
    stack_marks: tuples (index, extra_dy) for marks that sit above another mark."""
    contours = list(m.base(base_name))
    adv = m.adv(base_name) if advance is None else advance
    for i, mk in enumerate(marks):
        extra = 0
        for idx, val in stack_marks:
            if idx == i:
                extra = val
        contours += accent(m, m.base(base_name), mk, cap=cap, dx_extra=0, dy_extra=extra)
    return adv, contours


def _tb(m):
    """bar thickness for x-height letters (slightly lighter than cap bars at heavy weights)"""
    return m.mix(158, 330, thin=73)


def _bowl_tb(m):
    """horizontal wall thickness of closed x-height bowls (smaller so counters stay open)"""
    return m.mix(158, 300, thin=80)


# --------------------------------------------------------------------------- uppercase
def uA(m):
    return _copy(m, "A")


def uB(m):
    return _copy(m, "B")


def uBe(m):  # Б
    adv = m.mix(1232, 1356)
    x0 = m.mix(142, 116)
    right = adv - m.mix(150, 116)
    y1 = m.mix(770, 930)
    c = [m.rect(x0, CAP - m.t, right, CAP),
         m.rect(x0, 0, x0 + m.s, CAP)]
    c += m.dshape(x0 + m.s, 0, y1, right)
    return adv, c


def uGhe(m):  # Г
    adv = m.mix(1044, 1128)
    x0 = m.mix(142, 116)
    right = adv - m.mix(146, 120)
    return adv, [m.rect(x0, 0, x0 + m.s, CAP), m.rect(x0, CAP - m.t, right, CAP)]


def uGe(m):  # Ґ (Г with upward turn at the right end of the bar)
    adv = m.mix(1044, 1128)
    x0 = m.mix(142, 116)
    right = adv - m.mix(146, 120)
    up = m.mix(300, 360)
    return adv, [m.rect(x0, 0, x0 + m.s, CAP), m.rect(x0, CAP - m.t, right, CAP),
                 m.rect(right - m.s, CAP - m.t, right, CAP + up)]


def uDe(m):  # Д
    adv = m.mix(1424, 1624)
    x0 = m.mix(104, 80)
    d = m.mix(230, 340)          # foot depth below baseline
    bd = m.mix(120, 220, thin=73)  # bottom bar thickness
    top_inset = m.mix(100, 70)
    Ltop = x0 + top_inset
    Rtop = adv - x0 - top_inset
    fw = m.s * 1.02
    c = [
        m.rect(Ltop, CAP - m.t, Rtop, CAP),
        geo.cw([(Ltop, CAP), (Ltop + m.s, CAP), (x0 + m.s * 1.18, 0), (x0, 0)]),
        geo.cw([(Rtop, CAP), (Rtop - m.s, CAP), (adv - x0 - m.s * 1.18, 0), (adv - x0, 0)]),
        m.rect(x0, -bd, adv - x0, 0),
        m.rect(x0, -d, x0 + fw, 0),
        m.rect(adv - x0 - fw, -d, adv - x0, 0),
    ]
    return adv, c


def uE(m):
    return _copy(m, "E")


def uYo(m):  # Ё
    adv, c = _copy(m, "E")
    c = c + accent(m, m.base("E"), "uni0308", cap=True)
    return adv, c


def uZhe(m):  # Ж
    """Vertical stem + two diagonal arm bands; widths tuned so counters survive at Black."""
    adv = m.mix(1520, 1960)
    x0 = m.mix(130, 96)
    x1 = adv - x0
    cx = adv / 2.0
    wd = m.mix(158, 246, thin=100)  # horizontal thickness of each diagonal band
    ws = m.mix(176, 300, thin=80)   # central stem
    b1 = geo.cw([(x0, CAP), (x0 + wd, CAP), (x1, 0), (x1 - wd, 0)])
    b2 = geo.cw([(x0, 0), (x0 + wd, 0), (x1, CAP), (x1 - wd, CAP)])
    return adv, [b1, b2, m.rect(cx - ws / 2.0, 0, cx + ws / 2.0, CAP)]


def uZe(m):  # З = base digit three
    return _copy(m, "three")


def uI(m):  # И = mirrored N
    adv = m.adv("N")
    return adv, geo.mirror_x(m.base("N"), adv)


def uIShort(m):  # Й
    adv, c = uI(m)
    c = c + accent(m, c, "uni0306", cap=True)
    return adv, c


def uKa(m):
    return _copy(m, "K")


def uEl(m):  # Л
    adv = m.mix(1344, 1504)
    x0 = m.mix(76, 44)
    xR = adv - m.mix(142, 116)
    Ltop = m.mix(252, 330)
    c = [
        m.rect(Ltop, CAP - m.t, xR, CAP),
        geo.cw([(Ltop, CAP), (Ltop + m.s, CAP), (x0 + m.s * 1.16, 0), (x0, 0)]),
        m.rect(xR - m.s, 0, xR, CAP),
    ]
    return adv, c


def uEm(m):
    return _copy(m, "M")


def uEn(m):
    return _copy(m, "H")


def uO(m):
    return _copy(m, "O")


def uPe(m):  # П
    x0 = m.mix(142, 116)
    W = m.mix(1120, 1352)
    x1 = x0 + W
    adv = x1 + x0
    return adv, [m.rect(x0, CAP - m.t, x1, CAP), m.rect(x0, 0, x0 + m.s, CAP), m.rect(x1 - m.s, 0, x1, CAP)]


def uEr(m):
    return _copy(m, "P")


def uEs(m):
    return _copy(m, "C")


def uTe(m):
    return _copy(m, "T")


def uU(m):
    return _copy(m, "Y")


def uEf(m):  # Ф
    """Circular O-bowl with a vertical bar through the centre; bowl and bar are balanced at
    every weight so the two half-counters stay open (the Black O hole is too narrow for a
    full-thickness stem)."""
    rx = m.mix(752, 820)
    ry = m.mix(752, 770)
    lsb = m.mix(94, 60)
    adv = 2 * (lsb + rx)
    cx = adv / 2.0
    cy = 724
    wb = m.mix(176, 300, thin=80)
    e = geo.ring(cx, cy, rx, ry, rx - m.s, ry - m.t, n=geo.N_ARC)
    e.append(m.rect(cx - wb / 2.0, cy - ry - m.mix(160, 90), cx + wb / 2.0, cy + ry + m.mix(170, 90)))
    return adv, e


def uHa(m):
    return _copy(m, "X")


def uTse(m):  # Ц
    adv = m.mix(1396, 1592)
    x0 = m.mix(142, 116)
    x1 = adv - x0
    c = [
        m.rect(x0, 0, x1, m.t),
        m.rect(x0, 0, x0 + m.s, CAP),
        m.rect(x1 - m.s, 0, x1, CAP),
        m.rect(x0, CAP - m.t, x1, CAP),
        m.rect(x1 - m.s, -m.mix(190, 250), x1, 0),
    ]
    return adv, c


def uChe(m):  # Ч
    adv = m.mix(1220, 1380)
    x0 = m.mix(142, 116)
    xR = adv - m.mix(150, 128)
    yj = m.mix(580, 680)
    c = [
        m.rect(xR - m.s, 0, xR, CAP),
        m.rect(x0, yj, x0 + m.s, CAP),
        m.rect(x0, yj, xR, yj + m.t),
    ]
    return adv, c


def uSha(m):  # Ш
    x0 = m.mix(142, 116)
    gap = m.mix(424, 230)
    W = 3 * m.s + 2 * gap
    adv = 2 * x0 + W
    xR = x0 + W
    c = [m.rect(x0, 0, xR, m.t)]
    for k in range(3):
        xs = x0 + k * (m.s + gap)
        c.append(m.rect(xs, 0, xs + m.s, CAP))
    return adv, c


def uShcha(m):  # Щ
    adv, c = uSha(m)
    x0 = m.mix(142, 116)
    xR = adv - x0
    c = c + [m.rect(xR - m.s, -m.mix(200, 260), xR, 0)]
    return adv, c


def uHard(m):  # Ъ
    adv = m.mix(1356, 1520)
    x0 = m.mix(142, 116)
    armW = m.mix(430, 580)
    xS = x0 + armW
    y1 = m.mix(770, 930)
    c = [
        m.rect(x0, CAP - m.t, xS, CAP),
        m.rect(xS - m.s, 0, xS, CAP),
    ]
    c += m.dshape(xS, 0, y1, adv - m.mix(150, 116))
    return adv, c


def uYer(m):  # Ь
    adv = m.mix(1216, 1336)
    x0 = m.mix(142, 116)
    y1 = m.mix(770, 930)
    c = [m.rect(x0, 0, x0 + m.s, CAP)]
    c += m.dshape(x0 + m.s, 0, y1, adv - m.mix(150, 116))
    return adv, c


def uYery(m):  # Ы
    x0 = m.mix(142, 116)
    bowlW = m.mix(600, 680)
    gap = m.mix(200, 220)
    adv = 2 * x0 + m.s + bowlW + gap + m.s
    xS = x0 + m.s
    y1 = m.mix(760, 920)
    c = [
        m.rect(x0, 0, x0 + m.s, CAP),
        m.rect(adv - x0 - m.s, 0, adv - x0, CAP),
    ]
    c += m.dshape(xS, 0, y1, xS + bowlW)
    return adv, c


def uErev(m):  # Э
    adv = m.adv("C")
    C = geo.mirror_x(m.base("C"), adv)
    bar_l = int(round(adv * 0.24))
    bar_r = int(round(adv * 0.60))
    c = C + [m.rect(bar_l, CAP * 0.5 - m.t / 2.0, bar_r, CAP * 0.5 + m.t / 2.0)]
    return adv, c


def uYu(m):  # Ю
    x0 = m.mix(142, 116)
    W_O = m.adv("O")
    gap = m.mix(180, 220)
    adv = x0 + m.s + gap + W_O + x0
    Ox = adv - x0 - W_O
    c = list(m.base("O"))
    c = geo.shift(c, Ox, 0)
    c.append(m.rect(x0, 0, x0 + m.s, CAP))
    c.append(m.rect(x0, CAP * 0.5 - m.t / 2.0, Ox + m.s * 1.25, CAP * 0.5 + m.t / 2.0))
    return adv, c


def uYa(m):  # Я
    adv = m.adv("R")
    return adv, geo.mirror_x(m.base("R"), adv)


# --------------------------------------------------------------------------- lowercase
def lA(m):
    return _copy(m, "a")


def lBe(m):  # б
    adv_o, o = _copy(m, "o")
    bc = geo.bbox(o)
    adv = adv_o + m.mix(40, 24)
    xL = bc[0]
    top_r = adv - m.mix(170, 140)
    c = list(o)
    c.append(m.rect(xL, m.mix(280, 340), xL + m.s, CAP))
    c.append(m.rect(xL, CAP - m.t, top_r, CAP))
    return adv, c


def lVe(m):  # в
    adv = m.mix(1210, 1310)
    x0 = m.mix(140, 114)
    xl = x0 + m.s
    tb = m.mix(158, 246, thin=80)      # horizontal bowl wall
    H = 1060 + 28
    ch = (H - 3 * tb) / 2.0            # height of each counter
    y_split_lo = -28 + 2 * tb + ch     # top of lower bowl
    y_split_hi = 1060 - 2 * tb - ch    # bottom of upper bowl
    c = [m.rect(x0, 0, x0 + m.s, 1060)]
    c += geo.dshape(xl, -28, y_split_lo, adv - m.mix(176, 136), m.s, tb, n=6)
    c += geo.dshape(xl, y_split_hi, 1060, adv - m.mix(206, 166), m.s, tb, n=6)
    return adv, c


def lGhe(m):  # г
    adv = m.mix(950, 1040)
    x0 = m.mix(134, 106)
    tb = _tb(m)
    return adv, [m.rect(x0, 0, x0 + m.s, XH), m.rect(x0, XH - tb, adv - m.mix(150, 126), XH)]


def lGe(m):  # ґ
    adv = m.mix(950, 1040)
    x0 = m.mix(134, 106)
    right = adv - m.mix(150, 126)
    tb = _tb(m)
    up = m.mix(230, 280)
    return adv, [m.rect(x0, 0, x0 + m.s, XH), m.rect(x0, XH - tb, right, XH),
                 m.rect(right - m.s, XH - tb, right, XH + up)]


def lDe(m):  # д
    adv = m.mix(1270, 1440)
    x0 = m.mix(96, 72)
    d = m.mix(225, 320)
    bd = m.mix(122, 215, thin=73)
    tb = _tb(m)
    inset = m.mix(90, 60)
    Ltop = x0 + inset
    Rtop = adv - x0 - inset
    fw = m.s * 1.0
    c = [
        m.rect(Ltop, XH - tb, Rtop, XH),
        geo.cw([(Ltop, XH), (Ltop + m.s, XH), (x0 + m.s * 1.18, 0), (x0, 0)]),
        geo.cw([(Rtop, XH), (Rtop - m.s, XH), (adv - x0 - m.s * 1.18, 0), (adv - x0, 0)]),
        m.rect(x0, -bd, adv - x0, 0),
        m.rect(x0, -d, x0 + fw, 0),
        m.rect(adv - x0 - fw, -d, adv - x0, 0),
    ]
    return adv, c


def lE(m):
    return _copy(m, "e")


def lYo(m):  # ё
    adv, c = _copy(m, "e")
    c = c + accent(m, m.base("e"), "uni0308", cap=False)
    return adv, c


def lZhe(m):  # ж
    adv = m.mix(1250, 1660)
    x0 = m.mix(124, 88)
    x1 = adv - x0
    cx = adv / 2.0
    wd = m.mix(150, 224, thin=102)
    ws = m.mix(176, 290, thin=80)
    b1 = geo.cw([(x0, XH), (x0 + wd, XH), (x1, 0), (x1 - wd, 0)])
    b2 = geo.cw([(x0, 0), (x0 + wd, 0), (x1, XH), (x1 - wd, XH)])
    return adv, [b1, b2, m.rect(cx - ws / 2.0, 0, cx + ws / 2.0, XH)]


def lZe(m):  # з = digit three scaled to x-height
    sx = 0.86
    three = m.base("three")
    c = geo.xform(three, sx=sx, sy=0.7234, dx=0, dy=0)
    # base three spans -28..1476 -> -20..1048 ; align bottom/top overshoot to -28..1060
    c = geo.shift(c, 0, -8)
    return int(round(m.adv("three") * 0.86)), c


def lI(m):  # и
    adv = m.mix(1200, 1420)
    x0 = m.mix(134, 106)
    xR = adv - x0
    c = [
        m.rect(x0, 0, x0 + m.s, XH),
        m.rect(xR - m.s, 0, xR, XH),
        geo.cw([(x0, 0), (x0 + m.s * 1.02, 0), (xR, XH), (xR - m.s * 1.02, XH)]),
    ]
    return adv, c


def lIShort(m):  # й
    adv, c = lI(m)
    c = c + accent(m, c, "uni0306", cap=False)
    return adv, c


def lKa(m):
    return _copy(m, "k")


def lEl(m):  # л
    adv = m.mix(1140, 1320)
    x0 = m.mix(110, 82)
    xR = adv - m.mix(134, 106)
    tb = _tb(m)
    Ltop = m.mix(226, 304)
    c = [
        m.rect(Ltop, XH - tb, xR, XH),
        geo.cw([(Ltop, XH), (Ltop + m.s, XH), (x0 + m.s * 1.16, 0), (x0, 0)]),
        m.rect(xR - m.s, 0, xR, XH),
    ]
    return adv, c


def lEm(m):  # м = base M scaled to x-height
    sx = 0.84
    sy = XH / CAP
    c = geo.xform(m.base("M"), sx=sx, sy=sy)
    return int(round(m.adv("M") * sx)), c


def lEn(m):  # н
    adv = m.mix(1150, 1380)
    x0 = m.mix(134, 106)
    xR = adv - x0
    tb = _tb(m)
    ybar = int(round(XH * 0.52))
    c = [
        m.rect(x0, 0, x0 + m.s, XH),
        m.rect(xR - m.s, 0, xR, XH),
        m.rect(x0, ybar - tb / 2.0, xR, ybar + tb / 2.0),
    ]
    return adv, c


def lO(m):
    return _copy(m, "o")


def lPe(m):  # п
    adv = m.mix(1130, 1360)
    x0 = m.mix(134, 106)
    xR = adv - x0
    tb = _tb(m)
    return adv, [m.rect(x0, 0, x0 + m.s, XH), m.rect(xR - m.s, 0, xR, XH),
                 m.rect(x0, XH - tb, xR, XH)]


def lEr(m):
    return _copy(m, "p")


def lEs(m):
    return _copy(m, "c")


def lTe(m):  # т
    adv = m.mix(1040, 1200)
    x0 = m.mix(108, 88)
    tb = _tb(m)
    c = [m.rect(adv / 2.0 - m.s / 2.0, 0, adv / 2.0 + m.s / 2.0, XH),
         m.rect(x0, XH - tb, adv - x0, XH)]
    return adv, c


def lU(m):
    return _copy(m, "y")


def lEf(m):  # ф
    rx = m.mix(530, 700)
    ry = m.mix(544, 544)
    lsb = m.mix(86, 52)
    adv = 2 * (lsb + rx)
    cx = adv / 2.0
    cy = 516
    wb = m.mix(176, 300, thin=80)
    e = geo.ring(cx, cy, rx, ry, rx - m.s, ry - m.t, n=geo.N_ARC)
    e.append(m.rect(cx - wb / 2.0, -m.mix(190, 230), cx + wb / 2.0, m.mix(1400, 1420)))
    return adv, e


def lHa(m):
    return _copy(m, "x")


def lTse(m):  # ц
    adv = m.mix(1130, 1340)
    x0 = m.mix(134, 106)
    xR = adv - x0
    tb = _tb(m)
    c = [
        m.rect(x0, 0, xR, tb),
        m.rect(x0, 0, x0 + m.s, XH),
        m.rect(xR - m.s, 0, xR, XH),
        m.rect(xR - m.s, -m.mix(190, 230), xR, 0),
    ]
    return adv, c


def lChe(m):  # ч
    adv = m.mix(1070, 1220)
    x0 = m.mix(134, 106)
    xR = adv - x0
    tb = _tb(m)
    yj = m.mix(470, 580)
    c = [
        m.rect(xR - m.s, 0, xR, XH),
        m.rect(x0, yj, x0 + m.s, XH),
        m.rect(x0, yj, xR, yj + tb),
    ]
    return adv, c


def _sha_parts(m):
    x0 = m.mix(134, 106)
    gap = m.mix(360, 196)
    W = 3 * m.s + 2 * gap
    adv = 2 * x0 + W
    xR = x0 + W
    return x0, xR, adv, gap


def lSha(m):  # ш
    x0, xR, adv, gap = _sha_parts(m)
    tb = _tb(m)
    c = [m.rect(x0, 0, xR, tb)]
    for k in range(3):
        xs = x0 + k * (m.s + gap)
        c.append(m.rect(xs, 0, xs + m.s, XH))
    return adv, c


def lShcha(m):  # щ
    adv, c = lSha(m)
    x0, xR, adv, gap = _sha_parts(m)
    c = c + [m.rect(xR - m.s, -m.mix(190, 230), xR, 0)]
    return adv, c


def lHard(m):  # ъ
    adv = m.mix(1216, 1360)
    x0 = m.mix(134, 106)
    armW = m.mix(360, 480)
    xS = x0 + armW
    tb = _bowl_tb(m)
    y1 = m.mix(680, 860)
    c = [
        m.rect(x0, XH - tb, xS, XH),
        m.rect(xS - m.s, 0, xS, XH),
    ]
    c += geo.dshape(xS, 0, y1, adv - m.mix(140, 116), m.s, tb, n=6)
    return adv, c


def lYer(m):  # ь
    adv = m.mix(1140, 1250)
    x0 = m.mix(134, 106)
    tb = _bowl_tb(m)
    y1 = m.mix(680, 860)
    c = [m.rect(x0, 0, x0 + m.s, XH)]
    c += geo.dshape(x0 + m.s, 0, y1, adv - m.mix(140, 116), m.s, tb, n=6)
    return adv, c


def lYery(m):  # ы
    x0 = m.mix(134, 106)
    bowlW = m.mix(540, 640)
    gap = m.mix(186, 200)
    adv = 2 * x0 + m.s + bowlW + gap + m.s
    tb = _bowl_tb(m)
    y1 = m.mix(680, 860)
    c = [
        m.rect(x0, 0, x0 + m.s, XH),
        m.rect(adv - x0 - m.s, 0, adv - x0, XH),
    ]
    c += geo.dshape(x0 + m.s, 0, y1, x0 + m.s + bowlW, m.s, tb, n=6)
    return adv, c


def lErev(m):  # э
    adv = m.adv("c")
    cc = geo.mirror_x(m.base("c"), adv)
    tb = _tb(m)
    bar_l = int(round(adv * 0.25))
    bar_r = int(round(adv * 0.61))
    c = cc + [m.rect(bar_l, XH * 0.5 - tb / 2.0, bar_r, XH * 0.5 + tb / 2.0)]
    return adv, c


def lYu(m):  # ю
    x0 = m.mix(134, 106)
    W_O = m.adv("o")
    gap = m.mix(186, 210)
    adv = x0 + m.s + gap + W_O + x0
    Ox = adv - x0 - W_O
    tb = _tb(m)
    c = geo.shift(m.base("o"), Ox, 0)
    c.append(m.rect(x0, 0, x0 + m.s, XH))
    c.append(m.rect(x0, XH * 0.5 - tb / 2.0, Ox + m.s * 1.25, XH * 0.5 + tb / 2.0))
    return adv, c


def lYa(m):  # я = mirrored R scaled to x-height
    advR = m.adv("R")
    c = geo.mirror_x(m.base("R"), advR)
    sx = 0.90
    sy = XH / CAP
    c = geo.xform(c, sx=sx, sy=sy)
    return int(round(advR * sx)), c


# --------------------------------------------------------------------------- Serbian / Macedonian
def _tshe(m, upper, dje=False):
    """Ћ / ћ (and Ђ / ђ: same shape with the right leg curling left below the baseline).
    A T-like top bar over a left stem, plus a shoulder arching from the stem into a
    right leg.  Uppercase carries the bar at cap height; lowercase has an ascender stem
    with the crossbar near the top, like base `h`."""
    s = m.s
    t = m.t
    if upper:
        ytop = CAP
        bar_top = CAP
        bar_t = t
        x0 = m.mix(142, 116)
        overhang = m.mix(270, 350)
        bar_w = m.mix(915, 1130)
        xr_off = m.mix(1215, 1440)
        sh_y = m.mix(880, 940)
        rx, ry = m.mix(250, 500), m.mix(400, 540)
        hook_bottom = -m.mix(150, 300)
        r_hook = m.mix(300, 500)
        arm = m.mix(250, 330)               # how far the hook reaches back left
    else:
        ytop = CAP
        bar_top = CAP - m.mix(160, 110)
        bar_t = _tb(m)
        x0 = m.mix(134, 106)
        overhang = m.mix(215, 300)
        bar_w = m.mix(760, 940)
        xr_off = m.mix(1010, 1300)
        sh_y = m.mix(980, 900)
        rx, ry = m.mix(250, 470), m.mix(380, 500)
        hook_bottom = -m.mix(330, 470)
        r_hook = m.mix(280, 500)
        arm = m.mix(220, 300)

    adv = 2 * x0 + xr_off
    xs = x0 + overhang
    xR = x0 + xr_off
    cx_arc = xR - rx
    cy_arc = sh_y - ry
    x_att = xs + s * 0.55                   # buried inside the stem
    # top bar + vertical stem
    c = [
        m.rect(x0, bar_top - bar_t, x0 + bar_w, bar_top),
        m.rect(xs, 0, xs + s, ytop),
    ]
    # shoulder arch + right leg as one closed contour
    outer = geo.qarc(cx_arc, cy_arc, rx, ry, 90, 0, n=4)      # top -> right
    inner = geo.qarc(cx_arc, cy_arc, rx - s, ry - s, 0, 90, n=4)  # right -> top
    if dje:
        # outer leg runs into a quarter-round hook turning left below the baseline
        yb = hook_bottom
        cy_h = yb + r_hook
        loop_left = xR - r_hook
        # keep the terminal clear of the stem in all weights
        x_bot_term = max(loop_left - arm, xs + s + m.mix(40, 65))
        if x_bot_term > loop_left - m.mix(120, 90):
            x_bot_term = loop_left - m.mix(120, 90)
        out_hook = geo.qarc(loop_left, cy_h, r_hook, r_hook, 0, -90, n=4)
        in_hook = geo.qarc(loop_left, cy_h, r_hook - s, r_hook - s, -90, 0, n=4)
        pts = [(x_att, sh_y, 1)] + outer
        pts += out_hook                           # straight leg, then around the bend
        pts += [(x_bot_term, yb, 1), (x_bot_term, yb + s, 1)]
        pts += in_hook                            # bottom arm, back up the inner bend
        pts += inner
        pts += [(x_att, sh_y - s, 1)]
    else:
        pts = [(x_att, sh_y, 1)] + outer
        pts += [(xR, 0, 1), (xR - s, 0, 1)]
        pts += inner
        pts += [(x_att, sh_y - s, 1)]
    c.append(geo.cw(pts))
    return adv, c


def uTshe(m): return _tshe(m, True, False)
def uDje(m): return _tshe(m, True, True)
def lTshe(m): return _tshe(m, False, False)
def lDje(m): return _tshe(m, False, True)


def uLje(m):  # Љ
    adv = m.mix(1700, 1960)
    x0 = m.mix(142, 116)
    bowlW = m.mix(560, 660)
    xR = adv - x0 - bowlW
    Ltop = m.mix(252, 330)
    y1 = m.mix(770, 930)
    c = [
        m.rect(Ltop, CAP - m.t, xR, CAP),
        geo.cw([(xR - m.s * 1.0, CAP), (xR, CAP), (xR, 0), (xR - m.s, 0)]),
        geo.cw([(Ltop, CAP), (Ltop + m.s, CAP), (x0 + m.s * 1.16, 0), (x0, 0)]),
    ]
    c += geo.dshape(xR, 0, y1, xR + bowlW, m.s, m.t, n=6)
    return adv, c


def lLje(m):  # љ
    adv = m.mix(1420, 1660)
    x0 = m.mix(110, 82)
    bowlW = m.mix(500, 590)
    xR = adv - m.mix(134, 106) - bowlW
    Ltop = m.mix(226, 304)
    tb = _bowl_tb(m)
    y1 = m.mix(680, 860)
    c = [
        m.rect(Ltop, XH - tb, xR, XH),
        geo.cw([(Ltop, XH), (Ltop + m.s, XH), (x0 + m.s * 1.16, 0), (x0, 0)]),
        m.rect(xR - m.s, 0, xR, XH),
    ]
    c += geo.dshape(xR, 0, y1, xR + bowlW, m.s, tb, n=6)
    return adv, c


def uNje(m):  # Њ
    adv = m.mix(1560, 1800)
    x0 = m.mix(142, 116)
    bowlW = m.mix(560, 660)
    xR = adv - x0 - bowlW
    y1 = m.mix(720, 880)
    ylo = m.mix(678, 564)
    yhi = m.mix(842, 956)
    c = [
        m.rect(x0, 0, x0 + m.s, CAP),
        m.rect(xR - m.s, 0, xR, CAP),
        m.rect(x0, ylo, xR, yhi),
    ]
    c += geo.dshape(xR, 0, y1, xR + bowlW, m.s, m.t, n=6)
    return adv, c


def lNje(m):  # њ
    adv = m.mix(1300, 1520)
    x0 = m.mix(134, 106)
    bowlW = m.mix(490, 580)
    xR = adv - x0 - bowlW
    tb = _bowl_tb(m)
    y1 = m.mix(670, 860)
    ybar = XH * 0.52
    c = [
        m.rect(x0, 0, x0 + m.s, XH),
        m.rect(xR - m.s, 0, xR, XH),
        m.rect(x0, ybar - tb / 2.0, xR, ybar + tb / 2.0),
    ]
    c += geo.dshape(xR, 0, y1, xR + bowlW, m.s, tb, n=6)
    return adv, c


def uDzhe(m):  # Џ
    adv = m.mix(1500, 1710)
    x0 = m.mix(142, 116)
    xR = adv - x0
    cx = adv / 2.0
    tw = m.s * 0.86
    c = [
        m.rect(x0, 0, x0 + m.s, CAP),
        m.rect(xR - m.s, 0, xR, CAP),
        m.rect(x0, 0, xR, m.t),
        m.rect(cx - tw / 2.0, -m.mix(200, 260), cx + tw / 2.0, 0),
    ]
    return adv, c


def lDzhe(m):  # џ
    adv = m.mix(1220, 1420)
    x0 = m.mix(134, 106)
    xR = adv - x0
    cx = adv / 2.0
    tb = _tb(m)
    tw = m.s * 0.86
    c = [
        m.rect(x0, 0, x0 + m.s, XH),
        m.rect(xR - m.s, 0, xR, XH),
        m.rect(x0, 0, xR, tb),
        m.rect(cx - tw / 2.0, -m.mix(190, 235), cx + tw / 2.0, 0),
    ]
    return adv, c


def uYe(m):  # Є
    adv = m.adv("C")
    C = m.base("C")
    c = list(C) + [m.rect(int(round(adv * 0.27)), CAP * 0.5 - m.t / 2.0,
                          int(round(adv * 0.63)), CAP * 0.5 + m.t / 2.0)]
    return adv, c


def lYe(m):  # є
    adv = m.adv("c")
    tb = _tb(m)
    c = list(m.base("c")) + [m.rect(int(round(adv * 0.27)), XH * 0.5 - tb / 2.0,
                                     int(round(adv * 0.63)), XH * 0.5 + tb / 2.0)]
    return adv, c


def uIcyr(m):  # І
    return _copy(m, "I")


def lIcyr(m):  # і
    return _copy(m, "i")


def uYI(m):  # Ї
    adv, c = _copy(m, "I")
    c = c + accent(m, m.base("I"), "uni0308", cap=True)
    return adv, c


def lYI(m):  # ї
    return with_marks(m, "dotlessi", ["uni0308"], advance=m.adv("i"), cap=False)


def uJe(m):  # Ј
    return _copy(m, "J")


def lJe(m):  # ј
    return _copy(m, "j")


def uDze(m):  # Ѕ
    return _copy(m, "S")


def lDze(m):  # ѕ
    return _copy(m, "s")


def uShortU(m):  # Ў
    adv, c = _copy(m, "Y")
    c = c + accent(m, m.base("Y"), "uni0306", cap=True)
    return adv, c


def lShortU(m):  # ў
    adv, c = _copy(m, "y")
    c = c + accent(m, m.base("y"), "uni0306", cap=False)
    return adv, c


def uGje(m):  # Ѓ
    adv, c = uGhe(m)
    c = c + accent(m, c, "acutecomb", cap=True)
    return adv, c


def lGje(m):  # ѓ
    adv, c = lGhe(m)
    c = c + accent(m, c, "acutecomb", cap=False)
    return adv, c


def uKje(m):  # Ќ
    adv, c = _copy(m, "K")
    c = c + accent(m, m.base("K"), "acutecomb", cap=True)
    return adv, c


def lKje(m):  # ќ
    adv, c = _copy(m, "k")
    c = c + accent(m, m.base("k"), "acutecomb", cap=False)
    return adv, c


# --------------------------------------------------------------------------- table
# (glyph name, unicode, spec function)
GLYPHS = [
    ("uni0410", 0x0410, uA), ("uni0430", 0x0430, lA),
    ("uni0411", 0x0411, uBe), ("uni0431", 0x0431, lBe),
    ("uni0412", 0x0412, uB), ("uni0432", 0x0432, lVe),
    ("uni0413", 0x0413, uGhe), ("uni0433", 0x0433, lGhe),
    ("uni0490", 0x0490, uGe), ("uni0491", 0x0491, lGe),
    ("uni0414", 0x0414, uDe), ("uni0434", 0x0434, lDe),
    ("uni0415", 0x0415, uE), ("uni0435", 0x0435, lE),
    ("uni0401", 0x0401, uYo), ("uni0451", 0x0451, lYo),
    ("uni0416", 0x0416, uZhe), ("uni0436", 0x0436, lZhe),
    ("uni0417", 0x0417, uZe), ("uni0437", 0x0437, lZe),
    ("uni0418", 0x0418, uI), ("uni0438", 0x0438, lI),
    ("uni0419", 0x0419, uIShort), ("uni0439", 0x0439, lIShort),
    ("uni041A", 0x041A, uKa), ("uni043A", 0x043A, lKa),
    ("uni041B", 0x041B, uEl), ("uni043B", 0x043B, lEl),
    ("uni041C", 0x041C, uEm), ("uni043C", 0x043C, lEm),
    ("uni041D", 0x041D, uEn), ("uni043D", 0x043D, lEn),
    ("uni041E", 0x041E, uO), ("uni043E", 0x043E, lO),
    ("uni041F", 0x041F, uPe), ("uni043F", 0x043F, lPe),
    ("uni0420", 0x0420, uEr), ("uni0440", 0x0440, lEr),
    ("uni0421", 0x0421, uEs), ("uni0441", 0x0441, lEs),
    ("uni0422", 0x0422, uTe), ("uni0442", 0x0442, lTe),
    ("uni0423", 0x0423, uU), ("uni0443", 0x0443, lU),
    ("uni0424", 0x0424, uEf), ("uni0444", 0x0444, lEf),
    ("uni0425", 0x0425, uHa), ("uni0445", 0x0445, lHa),
    ("uni0426", 0x0426, uTse), ("uni0446", 0x0446, lTse),
    ("uni0427", 0x0427, uChe), ("uni0447", 0x0447, lChe),
    ("uni0428", 0x0428, uSha), ("uni0448", 0x0448, lSha),
    ("uni0429", 0x0429, uShcha), ("uni0449", 0x0449, lShcha),
    ("uni042A", 0x042A, uHard), ("uni044A", 0x044A, lHard),
    ("uni042B", 0x042B, uYery), ("uni044B", 0x044B, lYery),
    ("uni042C", 0x042C, uYer), ("uni044C", 0x044C, lYer),
    ("uni042D", 0x042D, uErev), ("uni044D", 0x044D, lErev),
    ("uni042E", 0x042E, uYu), ("uni044E", 0x044E, lYu),
    ("uni042F", 0x042F, uYa), ("uni044F", 0x044F, lYa),
    # extended
    ("uni0402", 0x0402, uDje), ("uni0452", 0x0452, lDje),
    ("uni040B", 0x040B, uTshe), ("uni045B", 0x045B, lTshe),
    ("uni0409", 0x0409, uLje), ("uni0459", 0x0459, lLje),
    ("uni040A", 0x040A, uNje), ("uni045A", 0x045A, lNje),
    ("uni040F", 0x040F, uDzhe), ("uni045F", 0x045F, lDzhe),
    ("uni0404", 0x0404, uYe), ("uni0454", 0x0454, lYe),
    ("uni0406", 0x0406, uIcyr), ("uni0456", 0x0456, lIcyr),
    ("uni0407", 0x0407, uYI), ("uni0457", 0x0457, lYI),
    ("uni0408", 0x0408, uJe), ("uni0458", 0x0458, lJe),
    ("uni0405", 0x0405, uDze), ("uni0455", 0x0455, lDze),
    ("uni040E", 0x040E, uShortU), ("uni045E", 0x045E, lShortU),
    ("uni0403", 0x0403, uGje), ("uni0453", 0x0453, lGje),
    ("uni040C", 0x040C, uKje), ("uni045C", 0x045C, lKje),
]


def add_cyrillic(adder):
    for name, cp, fn in GLYPHS:
        adder.add(name, fn, cmap=cp, kind="base")

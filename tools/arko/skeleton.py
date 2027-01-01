"""Infrastructure to add new variable glyphs to the font.

Every new glyph is defined by a function spec(master) -> (advance, contours) evaluated at the
Regular master (wght 400), the Black master (wght 900, i.e. base at old wght 1000), and the
Thin master (wght 100, matched to build/base_thin.ttf).  The contours must have identical
topology at all three masters.  The default `glyf` entry is the Regular outline; `gvar` gets:
    (0, 1, 1)  delta = black - regular
    (-1,-1, 0) delta = thin - regular
The Thin master is explicit (not only a linear extrapolation) so hairlines in the added
scripts keep the same 80-unit stems / 73-unit bars as the base Latin Thin master.
"""
import pathops
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation

from . import geo

# How far the Thin (wght 100) master extrapolates from Regular towards Black.
# Matches base_thin.ttf, which is built at old-axis normalised -0.4.
THIN_FACTOR = 0.4

CAP = 1448
XH = 1032
DESC = -432
OV = 28

# master parameters (measured from the base Latin: stem width of H, bar thickness of E)
PARAMS = {
    100: dict(s=80, t=73),      # matches the extrapolated base Thin master (H stem 80, E bar 73)
    400: dict(s=176, t=164),
    900: dict(s=416, t=392),
}


def contours_from_glyph(glyph_set, name):
    """Return contours [(x,y,on), ...] of a glyph (decomposing composites)."""
    rec = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(rec)
    contours = []
    cur = None
    for op, args in rec.value:
        if op == "moveTo":
            cur = [(float(args[0][0]), float(args[0][1]), 1)]
        elif op == "lineTo":
            cur.append((float(args[0][0]), float(args[0][1]), 1))
        elif op == "qCurveTo":
            # A run of consecutive off-curve controls stays a run: TrueType does not store the
            # implied on-curve points between them, and neither should we (otherwise the point
            # counts no longer match the compiled glyf outline / gvar deltas).
            pts = list(args)
            for c in pts[:-1]:
                cur.append((float(c[0]), float(c[1]), 0))
            end = pts[-1]
            if end is not None:
                cur.append((float(end[0]), float(end[1]), 1))
        elif op == "curveTo":
            pts = list(args)
            # cubic -> sample as quadratic points (rare; not produced by TrueType sources)
            for p in pts:
                cur.append((float(p[0]), float(p[1]), 1))
        elif op in ("closePath", "endPath"):
            if cur:
                # a closed contour's final on-curve point repeats the first one; TrueType
                # stores it once, so drop the duplicate
                if (len(cur) > 1 and cur[-1][2] and cur[0][2]
                        and round(cur[-1][0]) == round(cur[0][0])
                        and round(cur[-1][1]) == round(cur[0][1])):
                    cur.pop()
                contours.append(cur)
            cur = None
    if cur:
        contours.append(cur)
    return contours


def emit_glyph(contours):
    pen = TTGlyphPen(None)
    for contour in contours:
        pts = list(contour)
        on_idx = next((i for i, p in enumerate(pts) if p[2]), None)
        if on_idx is None:
            # all off-curve: insert implied on-curve points between each pair
            newpts = []
            n = len(pts)
            for i in range(n):
                a, b = pts[i], pts[(i + 1) % n]
                newpts.append(((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0, 1))
                newpts.append((a[0], a[1], 0))
            pts = newpts
            on_idx = 0
        pts = pts[on_idx:] + pts[:on_idx]
        sx, sy = int(round(pts[0][0])), int(round(pts[0][1]))
        pen.moveTo((sx, sy))
        pending = []
        for x, y, on in pts[1:]:
            xi, yi = int(round(x)), int(round(y))
            if on:
                if pending:
                    pen.qCurveTo(*pending, (xi, yi))
                    pending = []
                else:
                    pen.lineTo((xi, yi))
            else:
                pending.append((xi, yi))
        if pending:
            pen.qCurveTo(*pending, (sx, sy))
        pen.closePath()
    return pen.glyph()


def rotate_to_oncurve(contours):
    """Rotate each contour so its first point is on-curve.  emit_glyph() does this too;
    doing it before building gvar deltas keeps the stored outline point order identical to
    the order used for the master-to-master deltas (mirrored contours otherwise start
    with off-curve points and their deltas land on the wrong points at Black/Thin)."""
    out = []
    for c in contours:
        idx = next((i for i, p in enumerate(c) if p[2]), 0)
        out.append(list(c[idx:]) + list(c[:idx]))
    return out


def normalize_topology(contours):
    """Rotate each contour to start at an on-curve point (so extracted base outlines can be
    compared/passed through geometry helpers consistently)."""
    out = []
    for c in contours:
        c = list(c)
        idx = next((i for i, p in enumerate(c) if p[2]), None)
        if idx:
            c = c[idx:] + c[:idx]
        out.append(c)
    return out


def _area(contours):
    """Signed area (sum over contours; clockwise outer = negative in y-up)."""
    total = 0.0
    for c in contours:
        n = len(c)
        for i in range(n):
            x0, y0 = c[i][0], c[i][1]
            x1, y1 = c[(i + 1) % n][0], c[(i + 1) % n][1]
            total += x0 * y1 - x1 * y0
    return total / 2.0


def _glyph_contours(glyph):
    coords, ends, flags = glyph.getCoordinates(None)
    out, start = [], 0
    for e in ends:
        out.append([(float(coords[i][0]), float(coords[i][1]), 1 if flags[i] & 1 else 0)
                    for i in range(start, e + 1)])
        start = e + 1
    return out


def _simplify_contours(contours):
    """TrueType contour union via skia-pathops (removes overlapping strokes)."""
    path = pathops.Path()
    pen = path.getPen(glyphSet=None)
    for contour in contours:
        pts = list(contour)
        on_idx = next((i for i, p in enumerate(pts) if p[2]), None)
        if on_idx is None:
            continue
        pts = pts[on_idx:] + pts[:on_idx]
        sx, sy = int(round(pts[0][0])), int(round(pts[0][1]))
        pen.moveTo((sx, sy))
        pending = []
        for x, y, on in pts[1:]:
            xi, yi = int(round(x)), int(round(y))
            if on:
                if pending:
                    pen.qCurveTo(*pending, (xi, yi))
                    pending = []
                else:
                    pen.lineTo((xi, yi))
            else:
                pending.append((xi, yi))
        if pending:
            pen.qCurveTo(*pending, (sx, sy))
        pen.closePath()
    simplified = pathops.simplify(path, clockwise=path.clockwise)
    ttpen = TTGlyphPen(None)
    simplified.draw(ttpen)
    g = ttpen.glyph()
    return _glyph_contours(g)


def _canonicalize(contours):
    """Rotate each contour to start at an on-curve point (lowest y, then x), and sort
    contours by (winding, centre) so both masters can be compared point by point."""
    out = []
    for c in contours:
        idx = None
        for i, p in enumerate(c):
            if p[2]:
                key = (p[1], p[0])
                if idx is None or key < idx[0]:
                    idx = (key, i)
        if idx is not None:
            c = c[idx[1]:] + c[:idx[1]]
        a = _area([c])
        cx = sum(p[0] for p in c) / len(c)
        cy = sum(p[1] for p in c) / len(c)
        out.append(((1 if a > 0 else 0, round(cx), round(cy)), c))
    out.sort(key=lambda t: t[0])
    return [c for _, c in out]


def merge_masters(name, c4, c9, c100=None, log=None):
    """Union overlapping strokes at every master; accept only if the merged outlines are
    point-compatible (same contours / on-off pattern), else keep originals."""
    if c100 is None:
        # legacy two-master path: derive the thin outline by linear extrapolation
        c100 = [[(x - THIN_FACTOR * (x9 - x), y - THIN_FACTOR * (y9 - y), on)
                  for (x, y, on), (x9, y9, _) in zip(a, b)]
                for a, b in zip(c4, c9)]
    if len(c4) < 2 or len(c9) < 2:
        return c4, c9, c100, False
    try:
        s4 = _simplify_contours(c4)
        s9 = _simplify_contours(c9)
        s100 = _simplify_contours(c100)
    except Exception as e:  # pathops failure: keep separate contours
        if log:
            log(f"merge: {name}: pathops failed ({e}); keeping separate contours")
        return c4, c9, c100, False
    a4, a9 = abs(_area(c4)), abs(_area(c9))
    b4, b9 = abs(_area(s4)), abs(_area(s9))
    if a4 <= 0 or a9 <= 0:
        return c4, c9, c100, False
    # union area equals sum of contour areas when nothing overlaps
    ov4 = (a4 - b4) / a4
    ov9 = (a9 - b9) / a9
    if ov4 < 0.003 and ov9 < 0.003:
        return c4, c9, c100, False
    canon = []
    for s in (s4, s9, s100):
        cs = _canonicalize(s)
        canon.append(cs)
    ref, ref9, ref100 = canon
    ok = len(ref) == len(ref9) == len(ref100)
    if ok:
        for a, b, c in zip(ref, ref9, ref100):
            if (len(a) != len(b) or len(a) != len(c)
                    or [p[2] for p in a] != [p[2] for p in b]
                    or [p[2] for p in a] != [p[2] for p in c]):
                ok = False
                break
    if not ok:
        if log:
            log(f"merge: {name}: masters incompatible after union "
                f"({[len(c) for c in ref]} vs {[len(c) for c in ref9]} vs {[len(c) for c in ref100]}); keeping separate")
        return c4, c9, c100, False
    return ref, ref9, ref100, True


class Master:
    """Per-master geometry context handed to glyph spec functions."""

    def __init__(self, adder, w):
        self.adder = adder
        self.w = w
        p = PARAMS[w]
        self.s = p["s"]
        self.t = p["t"]
        self.cap = CAP
        self.xh = XH
        self.desc = DESC
        self.ov = OV
        if w == 400:
            self.lsb, self.lsb_round = 142, 94        # straight / round side bearing
        elif w == 900:
            self.lsb, self.lsb_round = 116, 60
        else:                                         # extrapolated Thin (wght 100)
            self.lsb, self.lsb_round = 152, 108

    def mix(self, a, b, thin=None):
        """Pick the value for this master: a at Regular (400), b at Black (900),
        linear extrapolation at Thin (100).  Pass `thin` to give the Thin master an
        explicit stroke thickness or other optically normalised value."""
        if self.w == 100:
            return a - THIN_FACTOR * (b - a) if thin is None else thin
        return a if self.w == 400 else b

    # ---- base outline access -----------------------------------------------------------------
    def base(self, name):
        return normalize_topology(self.adder.base_contours(name, self.w))

    def adv(self, name):
        return self.adder.base_adv(name, self.w)

    def mark(self, name, dx=0, dy=0):
        return geo.shift(self.base(name), dx, dy)

    # ---- geometry shortcuts -------------------------------------------------------------------
    def rect(self, x0, y0, x1, y1):
        return geo.rect(x0, y0, x1, y1)

    def dshape(self, x_left, y0, y1, x_max, n=6):
        return geo.dshape(x_left, y0, y1, x_max, self.s, self.t, n=n)

    def ring(self, cx, cy, rx, ry, n=geo.N_ARC):
        return geo.ring(cx, cy, rx, ry, rx - self.s, ry - self.t, n=n)


class Adder:
    def __init__(self, font, base1000_path, log=print, base_thin_path=None):
        self.font = font
        self.log = log
        self.gvar_variations = font["gvar"].variations
        for k in list(self.gvar_variations.keys()):
            _ = self.gvar_variations[k]          # decompile everything
        self.gs400 = font.getGlyphSet()
        self.b1000 = TTFont(base1000_path)
        self.gs900 = self.b1000.getGlyphSet()
        self.bthin = TTFont(base_thin_path) if base_thin_path else None
        self.gs100 = self.bthin.getGlyphSet() if self.bthin is not None else None
        self.orig900 = {}                         # final glyph name -> name in the un-swapped base masters
        self.order = list(font.getGlyphOrder())
        self.added = []
        self.merged = []                          # glyphs whose overlapping contours were unioned
        # name -> (contours400, contours900, contours100, adv400, adv900, adv100)
        self.specs = {}
        self._base_cache = {}

    def set_swap_map(self, rename):
        self.orig900.update(rename)

    def base_contours(self, name, w):
        key = (name, w)
        if key not in self._base_cache:
            if w == 400:
                self._base_cache[key] = contours_from_glyph(self.gs400, name)
            elif w == 900:
                orig = self.orig900.get(name, name)
                self._base_cache[key] = contours_from_glyph(self.gs900, orig)
            elif w == 100:
                if self.gs100 is None:
                    raise ValueError("Thin master not available (pass base_thin_path)")
                orig = self.orig900.get(name, name)
                self._base_cache[key] = contours_from_glyph(self.gs100, orig)
            else:
                raise ValueError(f"unsupported master weight {w}")
        return [[(x, y, on) for x, y, on in c] for c in self._base_cache[key]]

    def base_adv(self, name, w):
        if w == 400:
            return self.font["hmtx"][name][0]
        if name in self.specs:
            return self.specs[name][{900: 4, 100: 5, 400: 3}[w]]
        orig = self.orig900.get(name, name)
        if w == 900:
            return self.b1000["hmtx"][orig][0]
        if w == 100:
            if self.bthin is None:
                raise ValueError("Thin master not available (pass base_thin_path)")
            return self.bthin["hmtx"][orig][0]
        raise ValueError(f"unsupported master weight {w}")

    def add(self, name, spec, cmap=None, kind="base", merge=True):
        """Add one glyph.  `spec(master)` must return (advance, contours) and is
        evaluated at Regular (400), Black (900), and the extrapolated Thin (100)
        master so thin strokes can be optically normalised independently."""
        m4, m9, m100 = Master(self, 400), Master(self, 900), Master(self, 100)
        adv4, c4 = spec(m4)
        adv9, c9 = spec(m9)
        adv100, c100 = spec(m100)
        c4 = rotate_to_oncurve(c4)
        c9 = rotate_to_oncurve(c9)
        c100 = rotate_to_oncurve(c100)
        self._check_topology(name, c4, c9, c100)
        merged = False
        if merge:
            c4, c9, c100, merged = merge_masters(name, c4, c9, c100, log=self.log)
            if merged:
                self.merged.append(name)
        self.added.append(name)
        # store specs for reuse (composites of new glyphs)
        self.specs[name] = (c4, c9, c100, int(adv4), int(adv9), int(adv100))
        self._install(name, c4, c9, c100, int(adv4), int(adv9), int(adv100), cmap, kind)

    def add_ready(self, name, c4, c9, adv4, adv9, cmap=None, kind="base", merge=True):
        c100 = [[(x - THIN_FACTOR * (x9 - x), y - THIN_FACTOR * (y9 - y), on)
                 for (x, y, on), (x9, y9, _) in zip(a, b)]
                for a, b in zip(c4, c9)]
        adv100 = int(round(adv4 - THIN_FACTOR * (adv9 - adv4)))
        c4 = rotate_to_oncurve(c4)
        c9 = rotate_to_oncurve(c9)
        c100 = rotate_to_oncurve(c100)
        self._check_topology(name, c4, c9, c100)
        if merge:
            c4, c9, c100, merged = merge_masters(name, c4, c9, c100, log=self.log)
            if merged:
                self.merged.append(name)
        self.added.append(name)
        self.specs[name] = (c4, c9, c100, int(adv4), int(adv9), int(adv100))
        self._install(name, c4, c9, c100, int(adv4), int(adv9), int(adv100), cmap, kind)

    def _check_topology(self, name, c4, c9, c100=None):
        masters = [("Regular", c4), ("Black", c9)]
        if c100 is not None:
            masters.append(("Thin", c100))
        ref_name, ref = masters[0]
        for other_name, other in masters[1:]:
            if len(ref) != len(other):
                raise ValueError(f"{name}: contour count differs {ref_name} {len(ref)} vs {other_name} {len(other)}")
            for i, (a, b) in enumerate(zip(ref, other)):
                if len(a) != len(b):
                    raise ValueError(f"{name}: contour {i} point count differs {ref_name} {len(a)} vs {other_name} {len(b)}")
                fa = [p[2] for p in a]
                fb = [p[2] for p in b]
                if fa != fb:
                    # allow rotation mismatch (starting point) by checking counts only
                    if sum(fa) != sum(fb):
                        raise ValueError(f"{name}: contour {i} on/off pattern differs")

    def add_composite(self, name, comps, cmap=None, kind="base", adv_base=None, adv_delta=(0, 0)):
        """Add a composite glyph (base letter + marks).  `comps` is a list of
        (glyphName, dx400, dy400[, dx900, dy900]); component offsets may vary between the
        Regular and Black masters just like the base's own precomposed letters.  The first
        component carries the advance (taken from the base glyph at each master, plus
        adv_delta)."""
        norm = []
        for c in comps:
            if len(c) == 3:
                gn, dx4, dy4 = c
                dx9, dy9 = dx4, dy4
            else:
                gn, dx4, dy4, dx9, dy9 = c
            norm.append((gn, int(dx4), int(dy4), int(dx9), int(dy9)))
        if adv_base is None:
            adv_base = norm[0][0]
        adv4 = self.base_adv(adv_base, 400) + adv_delta[0]
        adv9 = self.base_adv(adv_base, 900) + adv_delta[1]
        pen = TTGlyphPen(set(self.font.getGlyphOrder()) | set(self.added) | {name})
        for gn, dx4, dy4, dx9, dy9 in norm:
            pen.addComponent(gn, (1, 0, 0, 1, dx4, dy4))
        glyph = pen.glyph()
        self.font["glyf"].glyphs[name] = glyph
        self.font["hmtx"].metrics[name] = (int(adv4), 0)
        # composite gvar: per-component offset delta + four phantom points
        d_adv = int(adv9 - adv4)
        deltas = [(dx9 - dx4, dy9 - dy4) for _, dx4, dy4, dx9, dy9 in norm]
        deltas += [(0, 0), (d_adv, 0), (0, 0), (0, 0)]
        if any(d != (0, 0) for d in deltas):
            thin = [(int(round(-dx * THIN_FACTOR)), int(round(-dy * THIN_FACTOR))) for dx, dy in deltas]
            self.gvar_variations[name] = [
                TupleVariation({"wght": (-1.0, -1.0, 0.0)}, thin),
                TupleVariation({"wght": (0.0, 1.0, 1.0)}, deltas),
            ]
        self.added.append(name)
        self.specs[name] = (None, None, None, int(adv4), int(adv9), int(adv4))
        self._register_cmap_gdef(name, cmap, kind)

    def _register_cmap_gdef(self, name, cmap, kind):
        if cmap is not None:
            cps = [cmap] if isinstance(cmap, int) else list(cmap)
            for cp in cps:
                for t in self.font["cmap"].tables:
                    if t.isUnicode():
                        t.cmap[cp] = name
        gdef = self.font["GDEF"].table
        if gdef.GlyphClassDef is not None:
            gdef.GlyphClassDef.classDefs[name] = 3 if kind == "mark" else 1

    def _install(self, name, c4, c9, c100, adv4, adv9, adv100, cmap, kind):
        glyf = self.font["glyf"]
        glyph = emit_glyph(c4)
        n_expected = sum(len(c) for c in c4)
        n_got = len(glyph.getCoordinates(glyf)[0]) if glyph.numberOfContours > 0 else 0
        if n_got != n_expected:
            raise ValueError(f"{name}: emitted {n_got} points but deltas expect {n_expected}")
        glyf.glyphs[name] = glyph
        # bounds for lsb
        xs = [p[0] for c in c4 for p in c]
        ys = [p[1] for c in c4 for p in c]
        glyph.xMin, glyph.xMax = int(round(min(xs))), int(round(max(xs)))
        glyph.yMin, glyph.yMax = int(round(min(ys))), int(round(max(ys)))
        lsb = glyph.xMin
        self.font["hmtx"].metrics[name] = (adv4, lsb)

        # gvar: point coordinate deltas Regular->Black and Regular->Thin.  The Thin
        # outline is generated explicitly (not just extrapolated) so hairline stroke
        # weights stay consistent across scripts at weights 100-300.
        pts4 = [(p[0], p[1]) for c in c4 for p in c]
        pts9 = [(p[0], p[1]) for c in c9 for p in c]
        pts100 = [(p[0], p[1]) for c in c100 for p in c]
        delta9 = [(int(round(x9 - x4)), int(round(y9 - y4))) for (x4, y4), (x9, y9) in zip(pts4, pts9)]
        delta100 = [(int(round(x100 - x4)), int(round(y100 - y4)))
                    for (x4, y4), (x100, y100) in zip(pts4, pts100)]
        # four phantom points: left, right, top, bottom
        delta9 += [(0, 0), (adv9 - adv4, 0), (0, 0), (0, 0)]
        delta100 += [(0, 0), (adv100 - adv4, 0), (0, 0), (0, 0)]
        if any(d != (0, 0) for d in delta9 + delta100):
            tvs = []
            if any(d != (0, 0) for d in delta100):
                tvs.append(TupleVariation({"wght": (-1.0, -1.0, 0.0)}, delta100))
            if any(d != (0, 0) for d in delta9):
                tvs.append(TupleVariation({"wght": (0.0, 1.0, 1.0)}, delta9))
            self.gvar_variations[name] = tvs
        self._register_cmap_gdef(name, cmap, kind)

    def finish(self):
        order = self.order + self.added
        self.font.setGlyphOrder(order)
        self.font["maxp"].numGlyphs = len(order)
        # ensure glyf/hmtx/gvar are keyed in the new order on save
        self.log(f"added {len(self.added)} glyphs ({len(self.merged)} with unioned contours); total {len(order)}")


def vox(contours):
    return geo.bbox(contours)

"""Vietnamese extension for Arkotery Sans.

Adds the two missing combining marks (U+0309 hook above, U+031B horn) and every
precomposed Vietnamese letter that the base font lacks.  Horned base letters
(Ơ ơ Ư ư) are new parametric variable glyphs built from the corresponding base
letter plus a geometric horn; all tone-marked letters are composites so they
inherit the base letter's variable outlines and mark placements.
"""
from . import geo
from .skeleton import CAP, XH

# stacked accent placed this far above the first accent (breve / circumflex)
STACK = 340
# extra clearance for the tone mark at the Black master, where the marks grow taller
STACK_EXTRA_900 = 60
# Circumflex + acute/grave/hook: cascade the tone mark onto the upper-right shoulder
# of the circumflex instead of stacking it dead-centre (visual study of Google Sans).
# Values per tone: (extra dx at 400, extra dx at 900, tone dy offset at 400/900).
CIRC_CASCADE = {
    "acutecomb": (260, 326, 259, 293),
    "gravecomb": (348, 454, 259, 293),
    "hookabovecomb": (283, 382, 251, 255),
}


# --------------------------------------------------------------------------- marks
def _hook_shape(m):
    """Hook above (dấu hỏi): an open question-mark arc with a flat-cut upper-left
    terminal and a lower tail that curls back to the left, in the spirit of Google
    Sans and built from the same quadratic arcs as the rest of the font.

    The stroke grows with the weight, but the Thin master is normalised to the
    base hairline (75 units radial) and the inner counter is kept open explicitly
    (inner radius 97 at Thin, 60 at Regular, 100 at Black), so it neither turns
    into a heavy blob at Thin nor collapses to a solid pac-man wedge at Black."""
    rx_o = m.mix(207, 295, thin=172)
    ry_o = m.mix(220, 280, thin=196)
    rx_i = m.mix(60, 100, thin=97)
    ry_i = m.mix(65, 95, thin=121)
    cy = 1365
    a0, a1 = 150.0, -112.0
    cos_a0 = geo.math.cos(geo.math.radians(a0))
    cx = -rx_o * (1.0 + cos_a0) / 2.0      # centre the visible bbox on x = 0
    n = 8
    outer = geo.qarc(cx, cy, rx_o, ry_o, a0, a1, n=n)
    inner = geo.qarc(cx, cy, rx_i, ry_i, a1, a0, n=n)
    pts = outer + inner[1:-1]
    return [geo.cw(pts)]


def hookabovecomb(m):
    return 0, _hook_shape(m)


def _horn_mark_shape(m):
    """Standalone horn mark (U+031B): small curved horn pointing up-right."""
    w = m.mix(140, 280, thin=80)
    tip_y = m.mix(1460, 1500)
    tip_x = m.mix(250, 300)
    return [geo.cw([
        (-130, 1210, 1),
        (70, 1220, 0), (tip_x, tip_y, 1),
        (tip_x - w, tip_y, 1),
        (30, 1300, 0), (-130, 1330, 1),
    ])]


def horncomb(m):
    return 0, _horn_mark_shape(m)


# --------------------------------------------------------------------------- horn letters
def _horn_on_round(m, letter):
    """Horn attached to the upper-right shoulder of a round O/o bowl."""
    adv = m.adv(letter)
    b = geo.bbox(m.base(letter))
    x0, y0, x1, y1 = b
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    rx, ry = (x1 - x0) / 2.0, (y1 - y0) / 2.0
    tip_y = y1 + (m.mix(100, 130) if letter == "O" else m.mix(120, 150))
    tip_r = adv + (m.mix(30, 80) if letter == "O" else m.mix(28, 70))
    tip_w = m.mix(155, 318, thin=76)
    rfac = 0.88
    bx_out, by_out = cx + rx * rfac * geo.math.cos(geo.math.radians(32)), cy + ry * rfac * geo.math.sin(geo.math.radians(32))
    bx_in, by_in = cx + rx * rfac * geo.math.cos(geo.math.radians(50)), cy + ry * rfac * geo.math.sin(geo.math.radians(50))
    c_out = (cx + rx * 1.08, cy + ry * 0.55)
    c_in = (cx + rx * 0.80, cy + ry * 0.60)
    horn = geo.cw([
        (bx_out, by_out, 1),
        c_out + (0,), (tip_r, tip_y, 1),
        (tip_r - tip_w, tip_y, 1),
        c_in + (0,), (bx_in, by_in, 1),
    ])
    return adv, [horn]


def _horn_on_stem(m, letter):
    """Horn attached to the top of the right stem of U/u."""
    adv = m.adv(letter)
    b = geo.bbox(m.base(letter))
    x1, y1 = b[2], b[3]
    top = CAP if letter == "U" else XH
    x_in = x1 - m.s * 0.70
    tip_r = adv + (m.mix(40, 90) if letter == "U" else m.mix(35, 80))
    tip_y = top + (m.mix(150, 170) if letter == "U" else m.mix(130, 150))
    reach = tip_r - x1
    tip_w = m.mix(155, 306, thin=76)
    if letter == "U":
        p0 = (x_in, top - m.mix(430, 480))
        c1 = (x1 + reach * 0.55, top - m.mix(120, 80))
        c2 = (x1 + reach * 0.15, top - m.mix(120, 100))
        p3 = (x_in, top - m.mix(230, 260))
    else:
        p0 = (x_in, top - m.mix(370, 410))
        c1 = (x1 + reach * 0.55, top - m.mix(105, 70))
        c2 = (x1 + reach * 0.15, top - m.mix(105, 90))
        p3 = (x_in, top - m.mix(200, 220))
    horn = geo.cw([
        p0 + (1,),
        c1 + (0,), (tip_r, tip_y, 1),
        (tip_r - tip_w, tip_y, 1),
        c2 + (0,), p3 + (1,),
    ])
    return adv, [horn]


def _with_horn(adder, letter, lower):
    def spec(m):
        adv, horn = _horn_on_round(m, letter) if letter in ("O", "o") else _horn_on_stem(m, letter)
        return adv, m.base(letter) + horn
    return spec


# --------------------------------------------------------------------------- composites
# (glyph name, unicode, base glyph, [(mark, dx, dy), ...])
def _composites():
    out = []

    def add(name, cp, base, marks):
        out.append((name, cp, base, marks))

    # --- breve + tone (A/a) ---
    breve = [
        ("uni1EB0", 0x1EB0, "A", 0x0300, True), ("uni1EAE", 0x1EAE, "A", 0x0301, True),
        ("uni1EB2", 0x1EB2, "A", 0x0309, True), ("uni1EB4", 0x1EB4, "A", 0x0303, True),
        ("uni1EB1", 0x1EB1, "a", 0x0300, False), ("uni1EAF", 0x1EAF, "a", 0x0301, False),
        ("uni1EB3", 0x1EB3, "a", 0x0309, False), ("uni1EB5", 0x1EB5, "a", 0x0303, False),
    ]
    # --- circumflex + tone (A/a, E/e, O/o) ---
    circ = [
        ("uni1EA6", 0x1EA6, "A", 0x0300, True, 710), ("uni1EA4", 0x1EA4, "A", 0x0301, True, 710),
        ("uni1EA8", 0x1EA8, "A", 0x0309, True, 710), ("uni1EAA", 0x1EAA, "A", 0x0303, True, 710),
        ("uni1EA7", 0x1EA7, "a", 0x0300, False, 634), ("uni1EA5", 0x1EA5, "a", 0x0301, False, 634),
        ("uni1EA9", 0x1EA9, "a", 0x0309, False, 634), ("uni1EAB", 0x1EAB, "a", 0x0303, False, 634),
        ("uni1EC0", 0x1EC0, "E", 0x0300, True, 598), ("uni1EBE", 0x1EBE, "E", 0x0301, True, 598),
        ("uni1EC2", 0x1EC2, "E", 0x0309, True, 598), ("uni1EC4", 0x1EC4, "E", 0x0303, True, 598),
        ("uni1EC1", 0x1EC1, "e", 0x0300, False, 596), ("uni1EBF", 0x1EBF, "e", 0x0301, False, 596),
        ("uni1EC3", 0x1EC3, "e", 0x0309, False, 596), ("uni1EC5", 0x1EC5, "e", 0x0303, False, 596),
        ("uni1ED2", 0x1ED2, "O", 0x0300, True, 846), ("uni1ED0", 0x1ED0, "O", 0x0301, True, 846),
        ("uni1ED4", 0x1ED4, "O", 0x0309, True, 846), ("uni1ED6", 0x1ED6, "O", 0x0303, True, 846),
        ("uni1ED3", 0x1ED3, "o", 0x0300, False, 616), ("uni1ED1", 0x1ED1, "o", 0x0301, False, 616),
        ("uni1ED5", 0x1ED5, "o", 0x0309, False, 616), ("uni1ED7", 0x1ED7, "o", 0x0303, False, 616),
    ]
    mark_names = {0x0300: "gravecomb", 0x0301: "acutecomb", 0x0303: "tildecomb", 0x0309: "hookabovecomb"}
    for name, cp, base, tone, cap in breve:
        dx = 710 if cap else 634
        dy = 416 if cap else 0
        add(name, cp, base, [("uni0306", dx, dy), (mark_names[tone], dx, dy + STACK)])
    for name, cp, base, tone, cap, dx in circ:
        dy = 416 if cap else 0
        add(name, cp, base, [("uni0302", dx, dy), (mark_names[tone], dx, dy + STACK)])

    # --- horn + tone ---
    for name, cp, base, tone, cap, dx in [
        ("uni1EDA", 0x1EDA, "Ohorn", 0x0301, True, 846), ("uni1EDC", 0x1EDC, "Ohorn", 0x0300, True, 846),
        ("uni1EDE", 0x1EDE, "Ohorn", 0x0309, True, 846), ("uni1EE0", 0x1EE0, "Ohorn", 0x0303, True, 846),
        ("uni1EDB", 0x1EDB, "ohorn", 0x0301, False, 616), ("uni1EDD", 0x1EDD, "ohorn", 0x0300, False, 616),
        ("uni1EDF", 0x1EDF, "ohorn", 0x0309, False, 616), ("uni1EE1", 0x1EE1, "ohorn", 0x0303, False, 616),
        ("uni1EE8", 0x1EE8, "Uhorn", 0x0301, True, 694), ("uni1EEA", 0x1EEA, "Uhorn", 0x0300, True, 694),
        ("uni1EEC", 0x1EEC, "Uhorn", 0x0309, True, 694), ("uni1EEE", 0x1EEE, "Uhorn", 0x0303, True, 694),
        ("uni1EE9", 0x1EE9, "uhorn", 0x0301, False, 554), ("uni1EEB", 0x1EEB, "uhorn", 0x0300, False, 554),
        ("uni1EED", 0x1EED, "uhorn", 0x0309, False, 554), ("uni1EEF", 0x1EEF, "uhorn", 0x0303, False, 554),
    ]:
        dy = 416 if cap else 0
        add(name, cp, base, [(mark_names[tone], dx, dy)])
    # horn + dot below
    add("uni1EE2", 0x1EE2, "Ohorn", [("dotbelowcomb", 846, 0)])
    add("uni1EE3", 0x1EE3, "ohorn", [("dotbelowcomb", 616, 0)])
    add("uni1EF0", 0x1EF0, "Uhorn", [("dotbelowcomb", 694, 0)])
    add("uni1EF1", 0x1EF1, "uhorn", [("dotbelowcomb", 554, 0)])

    # --- single letters with hook above ---
    add("uni1EA2", 0x1EA2, "A", [("hookabovecomb", 710, 416)])
    add("uni1EA3", 0x1EA3, "a", [("hookabovecomb", 634, 0)])
    add("uni1EBA", 0x1EBA, "E", [("hookabovecomb", 598, 416)])
    add("uni1EBB", 0x1EBB, "e", [("hookabovecomb", 596, 0)])
    add("uni1ECE", 0x1ECE, "O", [("hookabovecomb", 846, 416)])
    add("uni1ECF", 0x1ECF, "o", [("hookabovecomb", 616, 0)])
    add("uni1EC8", 0x1EC8, "I", [("hookabovecomb", 230, 416)])
    add("uni1EC9", 0x1EC9, "dotlessi", [("hookabovecomb", 218, 0)])
    add("uni1EE6", 0x1EE6, "U", [("hookabovecomb", 694, 416)])
    add("uni1EE7", 0x1EE7, "u", [("hookabovecomb", 554, 0)])
    add("uni1EF6", 0x1EF6, "Y", [("hookabovecomb", 662, 416)])
    add("uni1EF7", 0x1EF7, "y", [("hookabovecomb", 546, 0)])
    return out


# How far each base letter's mark centre moves from Regular (400) to Black (900).
# Taken from the base font's own precomposed Latin/Vietnamese composites so the added
# letters track the same optical centring at every weight.
MARK_X_DELTA = {
    "A": 90, "a": 38, "E": 12, "e": 14, "I": 94, "dotlessi": 90,
    "O": -22, "o": -6, "U": 60, "u": 114, "Y": 156, "y": 116,
    "Ohorn": -22, "ohorn": -6, "Uhorn": 60, "uhorn": 114,
}


def add_vietnamese(adder):
    # combining marks
    adder.add("hookabovecomb", hookabovecomb, cmap=0x0309, kind="mark")
    adder.add("horncomb", horncomb, cmap=0x031B, kind="mark")
    # horn letters (simple variable glyphs)
    for name, cp, letter in [("Ohorn", 0x01A0, "O"), ("ohorn", 0x01A1, "o"),
                             ("Uhorn", 0x01AF, "U"), ("uhorn", 0x01B0, "u")]:
        adder.add(name, _with_horn(adder, letter, letter.islower()), cmap=cp, kind="base")
    for name, cp, base, marks in _composites():
        shift9 = MARK_X_DELTA[base]
        comps = [(base, 0, 0, 0, 0)]
        circ_cascade = None
        if len(marks) == 2 and marks[0][0] == "uni0302":
            circ_cascade = CIRC_CASCADE.get(marks[1][0])
        for i, (mk, dx, dy) in enumerate(marks):
            dx4, dy4 = dx, dy
            dx9 = dx + shift9
            dy9 = dy + (STACK_EXTRA_900 if (len(marks) > 1 and i > 0) else 0)
            if circ_cascade and i == 1:
                ex4, ex9, off4, off9 = circ_cascade
                dx4 += ex4
                dx9 += ex9
                base_dy = marks[0][2]
                dy4 = base_dy + off4
                dy9 = base_dy + off9
            comps.append((mk, dx4, dy4, dx9, dy9))
        adder.add_composite(name, comps, cmap=cp, kind="base")


# --------------------------------------------------------------------------- GPOS
def glyph_base_map():
    """Map every added Vietnamese glyph to the base Latin letter whose kerning and
    mark anchors it should inherit.  Composites built on horn letters resolve through
    them (uni1EDA -> Ohorn -> O) so the target always exists in the base GPOS tables."""
    horn = {"Ohorn": "O", "ohorn": "o", "Uhorn": "U", "uhorn": "u"}
    direct = {name: base for name, cp, base, marks in _composites()}

    def resolve(name):
        seen = set()
        while name in horn or name in direct:
            if name in seen:
                raise ValueError(f"cyclic Vietnamese base mapping at {name}")
            seen.add(name)
            name = horn[name] if name in horn else direct[name]
        return name

    out = {name: resolve(name) for name in list(horn) + list(direct)}
    return out


def _sort_parallel(names, records, gid):
    order = sorted(range(len(names)), key=lambda i: gid[names[i]])
    return [names[i] for i in order], [records[i] for i in order]


def extend_mark_positioning(font):
    """Let the added Vietnamese glyphs take part in the base's GPOS:

    * every new letter/composite is added to the matching PairPos class definitions
      (left and right side, in both Format 1 pair sets and Format 2 class kerning)
      and contextual coverages, so it kerns exactly like the Latin base letter;
    * the same letters are added to every MarkBasePos lookup as mark bases with the
      anchors of their base letter, and hookabovecomb joins the above-mark class
      with acutecomb's anchor.
    """
    from fontTools.ttLib.tables import otTables as ot
    from copy import deepcopy

    base_of = glyph_base_map()
    gid = {name: i for i, name in enumerate(font.getGlyphOrder())}
    gpos = font["GPOS"].table
    lookups = gpos.LookupList.Lookup

    # ---- kerning: PairPos Format 1 / Format 2 -----------------------------------------
    for lk in lookups:
        if lk.LookupType != 2:
            continue
        for st in lk.SubTable:
            if st.Format == 1:
                cov = list(st.Coverage.glyphs)
                psets = list(st.PairSet)
                if not cov:
                    continue
                # right side: for every pair record of a base letter, add a record with
                # the same values for each added glyph derived from that base.
                for ps in psets:
                    recs = ps.PairValueRecord
                    by_second = {r.SecondGlyph: r for r in recs}
                    added = []
                    for new, base in base_of.items():
                        if new in by_second or base not in by_second:
                            continue
                        nr = deepcopy(by_second[base])
                        nr.SecondGlyph = new
                        added.append(nr)
                    if added:
                        recs.extend(added)
                        recs.sort(key=lambda r: gid[r.SecondGlyph])
                        ps.PairValueCount = len(recs)
                # left side: every added glyph whose base has a PairSet gets a copy of
                # the (already extended) PairSet.
                cov_index = {g: i for i, g in enumerate(cov)}
                items = list(zip(cov, psets))
                existing = set(cov)
                changed = False
                for new, base in base_of.items():
                    if new in existing or base not in cov_index:
                        continue
                    items.append((new, deepcopy(psets[cov_index[base]])))
                    existing.add(new)
                    changed = True
                if changed:
                    items.sort(key=lambda t: gid[t[0]])
                    st.Coverage.glyphs = [t[0] for t in items]
                    st.PairSet = [t[1] for t in items]
                    st.PairSetCount = len(items)
            elif st.Format == 2:
                cov = st.Coverage.glyphs
                cov_set = set(cov)
                c1 = st.ClassDef1.classDefs
                c2 = st.ClassDef2.classDefs
                orig_c1 = dict(c1)
                orig_c2 = dict(c2)
                changed = False
                for new, base in base_of.items():
                    # left side: only letters present in Coverage take part in PairPos.
                    if new not in cov_set and base in cov_set:
                        cov.append(new)
                        cov_set.add(new)
                        changed = True
                        cls1 = orig_c1.get(base, 0)
                        if cls1:
                            c1[new] = cls1
                    # right side is class-defined whether or not the base is in
                    # Coverage (e.g. punctuation lookups kern against all letters).
                    cls2 = orig_c2.get(base, 0)
                    if cls2:
                        c2[new] = cls2
                if changed:
                    cov.sort(key=gid.__getitem__)

    # ---- contextual positioning coverages ---------------------------------------------
    for lk in lookups:
        if lk.LookupType != 8:
            continue
        for st in lk.SubTable:
            for attr in ("BacktrackCoverage", "InputCoverage", "LookAheadCoverage"):
                covs = getattr(st, attr, None)
                if not covs:
                    continue
                if isinstance(covs, ot.Coverage):
                    covs = [covs]
                for cov in covs:
                    if not isinstance(cov, ot.Coverage):
                        continue
                    present = set(cov.glyphs)
                    extra = [new for new, base in base_of.items()
                             if base in present and new not in present]
                    if extra:
                        cov.glyphs = sorted(cov.glyphs + extra, key=gid.__getitem__)

    # ---- mark attachment: MarkBasePos ------------------------------------------------
    for lk in lookups:
        if lk.LookupType != 4:
            continue
        for st in lk.SubTable:
            if st.Format != 1:
                continue
            # hook above joins every mark lookup that has the acute above it.
            marks = list(st.MarkCoverage.glyphs)
            if "acutecomb" in marks and "hookabovecomb" not in marks:
                acute = marks.index("acutecomb")
                mr = deepcopy(st.MarkArray.MarkRecord[acute])
                marks.append("hookabovecomb")
                recs = list(st.MarkArray.MarkRecord) + [mr]
                marks, recs = _sort_parallel(marks, recs, gid)
                st.MarkCoverage.glyphs = marks
                st.MarkArray.MarkRecord = recs
                st.MarkArray.MarkCount = len(recs)
            # every added letter copies the anchors of its base letter in this lookup.
            bases = list(st.BaseCoverage.glyphs)
            base_index = {g: i for i, g in enumerate(bases)}
            base_recs = list(st.BaseArray.BaseRecord)
            existing = set(bases)
            items = list(zip(bases, base_recs))
            changed = False
            for new, base in base_of.items():
                if new in existing or base not in base_index:
                    continue
                items.append((new, deepcopy(base_recs[base_index[base]])))
                existing.add(new)
                changed = True
            if changed:
                items.sort(key=lambda t: gid[t[0]])
                st.BaseCoverage.glyphs = [t[0] for t in items]
                st.BaseArray.BaseRecord = [t[1] for t in items]
                st.BaseArray.BaseCount = len(items)

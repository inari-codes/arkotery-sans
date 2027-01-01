"""Validate the packaged Arkotery Sans release and write proof renders to checks/.

Usage:  python tools/check.py [--skip-instances]
Checks: dist/ArkoterySans-VF.{ttf,woff2} and the nine static families in dist/static/.
Exits non-zero if any gate fails.
"""
import datetime
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
CHECKS = os.path.join(ROOT, "checks")

sys.path.insert(0, os.path.join(ROOT, "tools"))
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

from arko import naming

TTF = os.path.join(DIST, "ArkoterySans-VF.ttf")
WOFF2 = os.path.join(DIST, "ArkoterySans-VF.woff2")
STATIC = os.path.join(DIST, "static")

FAILS = []
NOTES = []


def check(ok, msg):
    if ok:
        return True
    FAILS.append(msg)
    print("  FAIL:", msg)
    return False


def section(t):
    print(f"\n== {t}", flush=True)


VIET = ("ÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝàáâãèéêìíòóôõùúýĂăĐđĨĩŨũƠơƯư"
        "ẠạẢảẤấẦầẨẩẪẫẬậẮắẰằẲẳẴẵẶặẸẹẺẻẼẽẾếỀềỂểỄễỆệỈỉỊịỌọỎỏỐốỒồỔổỖỗỘộỚớỜờỞởỠỡỢợỤụỦủỨứỪừỬửỮữỰựỲỳỴỵỶỷỸỹ")
CURRENCY_NEW = [0x20A1, 0x20A3, 0x20A4, 0x20A6, 0x20A7, 0x20A8, 0x20AA, 0x20AB, 0x20AD, 0x20AE,
                0x20B1, 0x20B2, 0x20B4, 0x20B5, 0x20B8, 0x20B9, 0x20BA, 0x20BC, 0x20BD, 0x20BE, 0x20BF]
CURRENCY_BASE = "$\u00a2\u00a3\u00a4\u00a5\u20a9\u20ac"
CYR_EXTRA = ("ЄєІіЇїҐґЎўЂђЋћЉљЊњЏџЅѕЈјЃѓЌќ")
RUS = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя"
UKR = "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯабвгґдеєжзиіїйклмнопрстуфхцчшщьюя"
HANGUL = "다람쥐헌쳇바퀴에타고파한글은아름답고과학적입니다가나다라마바사아자차카타파하"


def check_files():
    section("files and licence")
    expected = {"ArkoterySans-VF.ttf", "ArkoterySans-VF.woff2", "fonts.css", "OFL.txt",
                "FONTLOG.txt", "README.md", "specimen.html", "static"}
    present = set(os.listdir(DIST))
    check(expected <= present, f"dist missing: {sorted(expected - present)}")
    static_present = set(os.listdir(STATIC)) if os.path.isdir(STATIC) else set()
    static_expected = {f"{naming.PS_FAMILY}-{style}.{ext}" for _, style in naming.STYLES
                       for ext in ("ttf", "woff2")} | {"fonts.css"}
    check(static_expected <= static_present,
          f"dist/static missing: {sorted(static_expected - static_present)}")
    all_paths = []
    for base, _, files in os.walk(DIST):
        for fn in files:
            all_paths.append(os.path.relpath(os.path.join(base, fn), DIST))
    check(not any("Wanted" in p or "wanted" in p for p in all_paths), "base-named file in dist")
    font_paths = [p for p in all_paths if p.lower().endswith((".ttf", ".otf", ".woff", ".woff2"))]
    check(all(os.path.basename(p).startswith("ArkoterySans") for p in font_paths),
          "unexpected font file in dist")
    check(len(font_paths) == 20, f"expected 20 font files in dist (2 VF + 18 static), got {len(font_paths)}")
    ofl = open(os.path.join(DIST, "OFL.txt"), encoding="utf-8").read()
    base_ofl = open(os.path.join(ROOT, "base", "OFL.txt"), encoding="utf-8").read()
    year = datetime.date.today().year
    check(ofl.startswith(f"Copyright {year} The Arkotery Sans Project Authors (modifications)\n"),
          "OFL.txt missing modification copyright line")
    check(ofl.endswith(base_ofl), "OFL.txt does not contain the base licence byte for byte")
    check("SIL OPEN FONT LICENSE Version 1.1" in ofl, "OFL.txt missing OFL text")


# Pretendard Variable 1.3.9 vertical metrics at UPM 2048.
PRETENDARD_ASCENT = 1950
PRETENDARD_DESCENT = -494
PRETENDARD_WIN_DESCENT = 494


def check_vertical_metrics(font, label):
    o = font["OS/2"]
    h = font["hhea"]
    check(o.version >= 4, f"{label}: OS/2 version {o.version} < 4 needed for USE_TYPO_METRICS")
    check(h.ascent == PRETENDARD_ASCENT and h.descent == PRETENDARD_DESCENT and h.lineGap == 0,
          f"{label}: hhea metrics {h.ascent}/{h.descent}/{h.lineGap} != Pretendard 1950/-494/0")
    check(o.sTypoAscender == PRETENDARD_ASCENT and o.sTypoDescender == PRETENDARD_DESCENT
          and o.sTypoLineGap == 0,
          f"{label}: typo metrics {o.sTypoAscender}/{o.sTypoDescender}/{o.sTypoLineGap} "
          "!= Pretendard 1950/-494/0")
    check(o.usWinAscent == PRETENDARD_ASCENT and o.usWinDescent == PRETENDARD_WIN_DESCENT,
          f"{label}: win metrics {o.usWinAscent}/{o.usWinDescent} != Pretendard 1950/494")
    check(bool(o.fsSelection & (1 << 7)),
          f"{label}: USE_TYPO_METRICS bit not set (fsSelection {o.fsSelection:#x})")


def check_font(font, label="ttf"):
    section(f"fonts: {label}")
    cmap = font.getBestCmap()
    order = font.getGlyphOrder()
    check(len(order) == 12844, f"{label}: expected 12844 glyphs, got {len(order)}")
    check(set(order) == set(font["glyf"].glyphs) == set(font["hmtx"].metrics),
          f"{label}: glyph order / glyf / hmtx mismatch")
    check(font["OS/2"].achVendID == "ARKO", f"{label}: vendor id {font['OS/2'].achVendID!r}")
    check(font["OS/2"].usWeightClass == 400, f"{label}: usWeightClass")
    check(font["OS/2"].fsSelection & (1 << 6), f"{label}: REGULAR style bit not set")
    o = font["OS/2"]
    check(o.sxHeight == 1032, f"{label}: x-height {o.sxHeight} != base 1032")
    check(o.sCapHeight == 1448, f"{label}: cap height {o.sCapHeight} != base 1448")
    check(font["glyf"]["x"].yMax == 1032,
          f"{label}: default x glyph top {font['glyf']['x'].yMax} != base 1032")
    check_vertical_metrics(font, label)
    check(bool(o.ulUnicodeRange1 & (1 << 9)), f"{label}: Cyrillic Unicode range bit missing")
    check(bool(o.ulUnicodeRange3 & (1 << 3)), f"{label}: Latin Extended Additional bit missing")

    # names
    names = font["name"]
    all_names = [(r.nameID, r.toUnicode(errors="replace")) for r in names.names]
    check(not any(nid == 7 for nid, _ in all_names), f"{label}: trademark record 7 present")
    check(not any(nid == 11 for nid, _ in all_names), f"{label}: base URL record 11 present")
    c0 = names.getDebugName(0) or ""
    check("Copyright 2024 The Wanted Sans Project Authors" in c0 and "Arkotery Sans" in c0,
          f"{label}: copyright line incomplete")
    d13 = names.getDebugName(13) or ""
    d14 = names.getDebugName(14) or ""
    check("Open Font License" in d13 and d14 == "https://openfontlicense.org",
          f"{label}: OFL notice in name 13/14")
    bad = [(nid, s) for nid, s in all_names
           if nid not in (0, 9) and any(t in s for t in ("Wanted", "WANTED", "WNTD", "Source Han"))]
    check(not bad, f"{label}: base names outside credits: {bad[:3]}")
    check(names.getDebugName(1) == "Arkotery Sans", f"{label}: family name")
    check(names.getDebugName(6) == "ArkoterySans-Regular", f"{label}: PS name")
    check(not any(n.startswith("uF000") for n in order), f"{label}: base logo glyphs present")
    check(0xF0000 not in cmap, f"{label}: base logo PUA mapping present")
    gsub_tags = sorted({fr.FeatureTag for fr in font["GSUB"].table.FeatureList.FeatureRecord})
    check("liga" not in gsub_tags, f"{label}: base logo liga feature still present")
    # FeatureVariations (base) must still point at real feature/lookup indices and at the
    # heavy-weight Q/cent/dollar alternates, not at whatever lookups moved into those slots.
    for tag in ("GSUB", "GPOS"):
        if tag not in font:
            continue
        t = font[tag].table
        fv = getattr(t, "FeatureVariations", None)
        if fv is None or not getattr(fv, "FeatureVariationRecord", None):
            continue
        for vr in fv.FeatureVariationRecord:
            fts = getattr(vr, "FeatureTableSubstitution", None)
            if fts is None:
                continue
            for sr in fts.SubstitutionRecord:
                check(0 <= sr.FeatureIndex < len(t.FeatureList.FeatureRecord),
                      f"{label}: {tag} FeatureVariations feature index {sr.FeatureIndex} out of range")
                for li in sr.Feature.LookupListIndex:
                    check(0 <= li < len(t.LookupList.Lookup),
                          f"{label}: {tag} FeatureVariations lookup {li} out of range")
    fv = getattr(font["GSUB"].table, "FeatureVariations", None)
    varmaps = []
    if fv is not None and getattr(fv, "FeatureVariationRecord", None):
        for vr in fv.FeatureVariationRecord:
            fts = getattr(vr, "FeatureTableSubstitution", None)
            if fts is None:
                continue
            for sr in fts.SubstitutionRecord:
                for li in sr.Feature.LookupListIndex:
                    if not (0 <= li < len(font["GSUB"].table.LookupList.Lookup)):
                        continue
                    for st in font["GSUB"].table.LookupList.Lookup[li].SubTable:
                        m = getattr(st, "mapping", None)
                        if isinstance(m, dict):
                            varmaps.append(m)
    varmerged = {}
    for m in varmaps:
        varmerged.update(m)
    check(varmerged.get("Q") == "Q.varAlt01",
          f"{label}: heavy-weight variation does not map Q -> Q.varAlt01 ({varmerged.get('Q')})")
    check("J" not in varmerged and "j" not in varmerged,
          f"{label}: heavy-weight variation substitutes J/j ({varmerged.get('J')}, {varmerged.get('j')})")

    # fvar / STAT
    fvar = font["fvar"]
    axes = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in fvar.axes]
    check(axes == [("wght", 100.0, 400.0, 900.0)], f"{label}: fvar axes {axes}")
    check(len(fvar.instances) == 9, f"{label}: expected 9 fvar instances")
    inames = [names.getDebugName(i.subfamilyNameID) for i in fvar.instances]
    check(inames == ["Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold",
                     "ExtraBold", "Black"], f"{label}: instance names {inames}")
    check("STAT" in font, f"{label}: STAT table missing")
    if "STAT" in font:
        tags = [font["STAT"].table.DesignAxisRecord.Axis[0].AxisTag]
        check(tags == ["wght"], f"{label}: STAT axes {tags}")

    # coverage
    missing = [c for c in range(0x20, 0x7F) if c not in cmap]
    check(not missing, f"{label}: ASCII missing {missing}")
    check(not [c for c in RUS if ord(c) not in cmap], f"{label}: Russian missing")
    check(not [c for c in UKR if ord(c) not in cmap], f"{label}: Ukrainian missing")
    check(not [c for c in CYR_EXTRA if ord(c) not in cmap], f"{label}: Cyrillic extras missing")
    missing_v = [c for c in VIET if ord(c) not in cmap]
    check(not missing_v, f"{label}: Vietnamese missing {''.join(missing_v)}")
    check(0x0309 in cmap and 0x031B in cmap, f"{label}: combining hook/horn missing")
    check(not [c for c in CURRENCY_NEW if c not in cmap], f"{label}: currency missing "
          f"{[hex(c) for c in CURRENCY_NEW if c not in cmap]}")
    check(not [c for c in CURRENCY_BASE if ord(c) not in cmap], f"{label}: base currency missing")
    check(not [c for c in HANGUL if ord(c) not in cmap], f"{label}: Hangul missing")

    # GDEF
    gdef = font["GDEF"].table.GlyphClassDef.classDefs if "GDEF" in font and font["GDEF"].table.GlyphClassDef else {}
    check(gdef.get("hookabovecomb") == 3 and gdef.get("horncomb") == 3,
          f"{label}: new marks not classed as marks in GDEF")
    check(gdef.get("uni1EA2") == 1 and gdef.get("Ohorn") == 1,
          f"{label}: new letters/composites not classed as bases in GDEF")
    added_base_chars = "".join(dict.fromkeys(RUS + UKR + CYR_EXTRA + "".join(chr(c) for c in CURRENCY_NEW)))
    bad_gdef = [ch for ch in added_base_chars if gdef.get(cmap[ord(ch)]) != 1]
    check(not bad_gdef, f"{label}: added Cyrillic/currency glyphs not GDEF bases: {''.join(bad_gdef[:8])}")

    # gvar sanity
    if "gvar" in font:
        gv = font["gvar"].variations
        extra = set(gv) - set(order)
        check(not extra, f"{label}: gvar has unknown glyphs {list(extra)[:3]}")
        badaxes = 0
        for gn, vars_ in gv.items():
            for var in vars_:
                axes_ = var.axes
                if "wght" not in axes_:
                    badaxes += 1
                    continue
                lo, peak, hi = axes_["wght"]
                if not (-1.0 <= lo <= peak <= hi <= 1.0):
                    badaxes += 1
        check(badaxes == 0, f"{label}: {badaxes} gvar tuples with bad wght support")
        notes = f"{label}: {len(gv)} glyphs with gvar data."
        NOTES.append(notes)
        print("  ", notes)
    return cmap


def shape(font, text, feats=None, variations=None):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, feats or {})
    return [(font.glyph_to_string(i.codepoint), p.x_advance, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def check_shaping(path):
    section("shaping and OpenType features (HarfBuzz)")
    blob = hb.Blob.from_file_path(path)
    hbf = hb.Font(hb.Face(blob))

    def names(text, feats=None):
        return [g for g, *_ in shape(hbf, text, feats)]

    check(names("a") == ["a"], f"default a maps to {names('a')}")
    check(names("4") == ["four"], f"default 4 maps to {names('4')}")
    check(names("a", {"ss07": 1}) == ["a.cv03"], f"ss07 a -> {names('a', {'ss07': 1})}")
    check(names("a", {"cv10": 1}) == ["a"], f"cv10 a -> {names('a', {'cv10': 1})}")
    check(names("4", {"cv03": 1}) == ["four"], f"cv03 4 -> {names('4', {'cv03': 1})}")
    check(names("4", {"cv23": 1}) == ["four.cv10"], f"cv23 4 -> {names('4', {'cv23': 1})}")
    check(names("u", {"cv04": 1}) == ["u.cv04"], f"cv04 u -> {names('u', {'cv04': 1})}")
    # default outlines: double-storey a and closed 4 differ from single-storey / open alternates
    check(names("a") != names("a", {"ss07": 1}), "default a is same glyph as single-storey a")
    check(names("4") != names("4", {"cv23": 1}), "default 4 is same glyph as open 4")
    # tabular figures have equal advances
    adv = [a for _, a, _, _ in shape(hbf, "1111", {"tnum": 1})]
    check(len(adv) == 4 and len(set(adv)) == 1, f"tnum advances not equal: {adv}")
    check(names("wanted_logo") == ['w', 'a', 'n', 't', 'e', 'd', 'underscore', 'l', 'o', 'g', 'o'],
          f"wanted_logo still ligates: {names('wanted_logo')}")
    check(names("fi", {"dlig": 1}) == ["fi.dlig"], f"dlig fi -> {names('fi', {'dlig': 1})}")
    # Vietnamese composition from decomposed input
    for s, want in (("a\u0309", "uni1EA3"), ("o\u031b", "ohorn"), ("O\u031b\u0309", "uni1EDE"),
                    ("u\u031b\u0301", "uni1EE9"), ("e\u0302\u0309", "uni1EC3"), ("a\u0302\u0309", "uni1EA9")):
        got = names(s)
        check(got == [want], f"decomposed {s!r} -> {got}, expected {want}")
    # mark fallback on arbitrary base
    res = shape(hbf, "b\u0309")
    check(len(res) == 2 and res[1][0] == "hookabovecomb" and res[1][1] == 0 and
          res[1][2] + res[0][1] > 0, f"hook above fallback on b: {res}")
    # mark positioning on horn letters for non-precomposed mark
    res = shape(hbf, "\u01a1\u0304")
    check(len(res) == 2 and res[1][0] == "uni0304" and res[1][1] == 0, f"macron on ohorn: {res}")
    # locl features and Hangul compose
    check(len(names("한국어")) == 3, "Hangul syllables not shaped one-to-one")
    # Cyrillic shaping
    check(len(names("Привет, мир!")) == 12, "Russian phrase glyph count")
    # Every added Cyrillic letter and currency sign must shape to one real base glyph
    # with a positive advance (no fallback, mark decomposition or blank sign).
    for label, chars in (("Cyrillic", RUS + UKR + CYR_EXTRA),
                         ("currency", "".join(chr(c) for c in CURRENCY_NEW))):
        bad = []
        for ch in dict.fromkeys(chars):
            res = shape(hbf, ch)
            if len(res) != 1 or res[0][0] in (".notdef", "") or res[0][1] <= 0:
                bad.append((ch, res))
        check(not bad, f"{label}: added characters do not shape to one positive-advance glyph: {bad[:4]}")
    # weight-dependent FeatureVariations: below ~608 the default Q/cent/dollar apply;
    # from 609 up the heavy alternates do, while J/j must never gain a locl acute or
    # any other substitution.
    vf = hb.Font(hb.Face(blob))

    def var_names(text, w):
        vf.set_variations({"wght": w})
        return [g for g, *_ in shape(vf, text)]

    for w in (100, 400, 600, 608):
        got = var_names("JjQq$¢", w)
        check(got == ["J", "j", "Q", "q", "dollar", "cent"],
              f"wght {w}: unexpected substitution {got}")
    for w in (609, 700, 800, 900):
        got = var_names("JjQq$¢", w)
        check(got == ["J", "j", "Q.varAlt01", "q", "dollar.varAlt01", "cent.varAlt01"],
              f"wght {w}: heavy substitution {got}")
    # Vietnamese kerning and mark-class inheritance from the Latin base letters.
    from arko import vietnamese
    vmap = vietnamese.glyph_base_map()
    fcmap = TTFont(path).getBestCmap()
    rev = {gn: chr(cp) for cp, gn in fcmap.items() if gn in vmap}
    bchar = {}
    for cp, gn in fcmap.items():
        if gn in set(vmap.values()):
            if gn not in bchar or cp < bchar[gn][0]:
                bchar[gn] = (cp, chr(cp))
    check(len(vmap) == 68 and len(rev) == 68,
          f"Vietnamese base map covers {len(rev)}/{len(vmap)} added glyphs in cmap")
    missing_bases = sorted(set(vmap.values()) - set(bchar))
    check(not missing_bases, f"Vietnamese base letters missing from cmap: {missing_bases}")

    def base_char(ch):
        gn = fcmap[ord(ch)]
        return bchar[vmap[gn]][1] if gn in vmap else ch

    kern_bad = []
    mark_bad = []
    kern_seen = 0
    for w in (400, 900):
        vf.set_variations({"wght": w})

        def total(text):
            return sum(a for _, a, _, _ in shape(vf, text))

        def pair_adv(ch1, ch2):
            return total(ch1 + ch2) - total(ch1) - total(ch2)

        for new, base in vmap.items():
            if base not in bchar:
                continue
            gch, bch = rev[new], bchar[base][1]
            for left, right in (("{0}", "T"), ("T", "{0}"), ("{0}", "V"),
                                ("V", "{0}"), (".", "{0}"), ("{0}", ".")):
                tn = (gch if left == "{0}" else left) + (gch if right == "{0}" else right)
                tb = (bch if left == "{0}" else left) + (bch if right == "{0}" else right)
                rn, rb = shape(vf, tn), shape(vf, tb)
                if (len(rn) != len(rb)
                        or sum(a for _, a, _, _ in rn) != sum(a for _, a, _, _ in rb)):
                    kern_bad.append((w, new, left, right,
                                     sum(a for _, a, _, _ in rn), sum(a for _, a, _, _ in rb)))
            # External accents on added letters must attach at the base letter's anchor.
            rn = shape(vf, gch + "\u0301\u0300")
            rb = shape(vf, bch + "\u0301\u0300")
            if len(rn) < 2 or len(rb) < 2 or rn[-1] != rb[-1] or rn[-1][0] != "gravecomb":
                mark_bad.append((w, new, base, rn[-2:], rb[-2:]))
        # Representative added pairs must really kern, matching their base letters.
        for a, b in (("\u1EA2", "V"), ("T", "\u1EA2"), ("\u1EA3", "T"),
                     ("T", "\u1EA3"), ("\u01A0", "T"), ("T", "\u01A0")):
            want = pair_adv(a, b)
            base_k = pair_adv(base_char(a), base_char(b))
            if want != base_k or want >= 0:
                kern_bad.append((w, a, b, want, base_k))
            if want < 0:
                kern_seen += 1
    check(not kern_bad, f"Vietnamese kerning differs from Latin base: {kern_bad[:5]}")
    check(kern_seen > 0, "Vietnamese kerning pairs never receive a negative adjustment")
    check(not mark_bad, f"Vietnamese added letters lose mark attachment: {mark_bad[:3]}")
    # Vietnamese hook above must grow in weight like the base marks (not stay a hairline)
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.pens.areaPen import AreaPen
    from fontTools.pens.boundsPen import BoundsPen

    def var_outline(ch, w):
        vf.set_variations({"wght": w})
        gid = vf.get_nominal_glyph(ord(ch))
        rec = RecordingPen()
        vf.draw_glyph_with_pen(gid, rec)
        ap = AreaPen()
        rec.replay(ap)
        bp = BoundsPen(None)
        rec.replay(bp)
        return abs(ap.value), bp.bounds

    hk4_a, hk4_b = var_outline("\u0309", 400)
    hk9_a, hk9_b = var_outline("\u0309", 900)
    ac9_a, _ = var_outline("\u0301", 900)
    check(hk4_b[2] - hk4_b[0] >= 340 and hk9_b[2] - hk9_b[0] >= 480,
          f"hook above too narrow: {hk4_b} / {hk9_b}")
    check(hk9_a >= hk4_a * 1.6,
          f"hook above does not gain weight: area {hk4_a:.0f} -> {hk9_a:.0f}")
    check(hk9_a >= ac9_a * 1.05,
          f"hook above lighter than acute at 900: {hk9_a:.0f} vs {ac9_a:.0f}")
    hk9_fill = hk9_a / ((hk9_b[2] - hk9_b[0]) * (hk9_b[3] - hk9_b[1]))
    check(hk9_fill <= 0.57,
          f"hook above closes into a solid pac-man blob at 900 (fill {hk9_fill:.2f})")
    print("  shaping checks done")


def check_thin(path):
    section("thin weight consistency (wght 100-300)")
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.pens.areaPen import AreaPen
    from fontTools.pens.boundsPen import BoundsPen
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np

    blob = hb.Blob.from_file_path(path)
    hbf = hb.Font(hb.Face(blob))

    def outline(ch, w):
        hbf.set_variations({"wght": w})
        gid = hbf.get_nominal_glyph(ord(ch))
        rec = RecordingPen()
        hbf.draw_glyph_with_pen(gid, rec)
        ap = AreaPen()
        rec.replay(ap)
        bp = BoundsPen(None)
        rec.replay(bp)
        return abs(ap.value), bp.bounds

    # Hook above must stay a hairline at Thin and keep the same growth as base marks.
    hk1_a, hk1_b = outline("\u0309", 100)
    hk3_a, _ = outline("\u0309", 300)
    ac1_a, _ = outline("\u0301", 100)
    tl1_a, _ = outline("\u0303", 100)
    check(hk1_a <= ac1_a * 2.0,
          f"thin hook above too heavy vs acute: area {hk1_a:.0f} vs {ac1_a:.0f}")
    check(hk1_a <= tl1_a * 1.05,
          f"thin hook above heavier than tilde: area {hk1_a:.0f} vs {tl1_a:.0f}")
    hk1_fill = hk1_a / ((hk1_b[2] - hk1_b[0]) * (hk1_b[3] - hk1_b[1]))
    check(hk1_fill <= 0.46, f"thin hook above too solid (fill {hk1_fill:.2f})")
    check(hk3_a >= hk1_a * 1.45,
          f"hook above does not thin down at 100: area {hk1_a:.0f} -> {hk3_a:.0f}")

    # Raster stroke thickness: 25th/75th percentiles of horizontal+vertical runs in font units.
    def run_stats(text, weight, size=1024):
        ft = ImageFont.truetype(path, size)
        ft.set_variation_by_axes([weight])
        res = {}
        for ch in dict.fromkeys(text):
            im = Image.new("L", (size * 2, size * 2), 0)
            ImageDraw.Draw(im).text((int(size * 0.5), int(size * 0.35)), ch, font=ft, fill=255)
            a = np.asarray(im) > 127
            ys, xs = np.nonzero(a)
            if not len(xs):
                continue
            x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
            runs = []
            crop = a[y0:y1 + 1, x0:x1 + 1]
            for arr in (crop, crop.T):
                for row in arr:
                    d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
                    idx = np.flatnonzero(d)
                    if len(idx) > 1:
                        runs.extend((idx[1::2] - idx[0::2]).tolist())
            u = np.array([r / size * 2048 for r in runs if 20 <= r / size * 2048 <= 180])
            if len(u):
                res[ch] = (float(np.percentile(u, 25)), float(np.median(u)),
                           float(np.percentile(u, 75)))
        return res

    cur_text = "₡₣₤₦₧₨₪₫₭₮₱₲₴₵₸₹₺₼₽₾₿"
    cur_curated = "₤₦₪₴₵₱₲₫₸₽₾₹₿"      # non-diagonal overlay strokes should be ~73-80 units
    cyr_diag = "Жж"
    cyr_bowl = "фФв"
    for w in (100, 200, 300):
        st = run_stats(cur_text + cyr_diag + cyr_bowl + "HE", w)
        h25 = st["H"][0]
        for ch in cur_text:
            q25 = st[ch][0]
            check(h25 * 0.65 <= q25 <= h25 * 1.08,
                  f"wght {w}: currency {ch} hairline inconsistent with H "
                  f"(q25 {q25:.0f} vs {h25:.0f})")
        if w == 100:
            for ch in cur_curated:
                q75 = st[ch][2]
                check(q75 <= h25 * 1.35,
                      f"wght 100: currency {ch} has heavy overlay strokes "
                      f"(q75 {q75:.0f} vs H {h25:.0f})")
        for ch in cyr_diag:
            q25 = st[ch][0]
            check(q25 <= h25 * 1.25,
                  f"wght {w}: Cyrillic {ch} diagonal too heavy (q25 {q25:.0f} vs H {h25:.0f})")
        for ch in cyr_bowl:
            q75 = st[ch][2]
            check(q75 <= h25 * 1.45,
                  f"wght {w}: Cyrillic {ch} bowl/stem too heavy (q75 {q75:.0f} vs H {h25:.0f})")
    print("  thin consistency checks done")


def check_statics(vf):
    section("static fonts (9 named weights)")
    css = open(os.path.join(STATIC, "fonts.css"), encoding="utf-8").read()
    vf_cmap = vf.getBestCmap()
    vf_order = vf.getGlyphOrder()
    vf_hb = hb.Font(hb.Face(hb.Blob.from_file_path(TTF)))
    sample_texts = [
        "JjQq$¢ Arkotery Sans 0123456789 a4g l1",
        "Съешь ещё этих мягких французских булок, да выпей чаю.",
        "Tiếng Việt: Trăm năm trong cõi người ta, Ảả Ẩẩ Ơơ Ưư Ởở",
        "₡ ₣ ₤ ₦ ₪ ₴ ₽ ₾ ₿ $ ¢ £ ¥ € ₩",
        "다람쥐 헌 쳇바퀴에 타고파.",
    ]
    for weight, style in naming.STYLES:
        ttf = os.path.join(STATIC, f"{naming.PS_FAMILY}-{style}.ttf")
        woff = os.path.join(STATIC, f"{naming.PS_FAMILY}-{style}.woff2")
        label = f"static {style} {weight}"
        f = TTFont(ttf)
        check(f.getGlyphOrder() == vf_order, f"{label}: glyph order differs from VF")
        check(not any(t in f for t in ("fvar", "gvar", "avar", "HVAR", "MVAR", "VVAR", "cvar")),
              f"{label}: variation table left in static font")
        check(f["OS/2"].achVendID == "ARKO", f"{label}: vendor id")
        check(f["OS/2"].usWeightClass == weight,
              f"{label}: usWeightClass {f['OS/2'].usWeightClass} != {weight}")
        fs = f["OS/2"].fsSelection
        is_bold = style == "Bold"
        check(bool(fs & (1 << (5 if is_bold else 6))) and
              not bool(fs & (1 << (6 if is_bold else 5))),
              f"{label}: RIBBI style bit wrong (fsSelection {fs:#x})")
        check(f["head"].macStyle & 0x3 == (0x1 if is_bold else 0x0),
              f"{label}: macStyle bold/italic bits wrong ({f['head'].macStyle})")
        check_vertical_metrics(f, label)
        check(f["OS/2"].sxHeight == 1032 and f["OS/2"].sCapHeight == 1448,
              f"{label}: x/cap height {f['OS/2'].sxHeight}/{f['OS/2'].sCapHeight} != 1032/1448")
        check(f["glyf"]["x"].yMax == 1032,
              f"{label}: x glyph top {f['glyf']['x'].yMax} != base 1032")
        check(f.getBestCmap() == vf_cmap, f"{label}: cmap differs from VF")

        # Names follow the RIBBI model: legacy family groups Regular+Bold,
        # other weights get their own legacy family, all share typographic family.
        plain = style in ("Regular", "Bold")
        legacy_family = "Arkotery Sans" if plain else f"Arkotery Sans {style}"
        legacy_subfamily = "Bold" if is_bold else "Regular"
        full_name = f"Arkotery Sans {style}"
        ps_name = f"{naming.PS_FAMILY}-{style}"
        want_names = {
            1: legacy_family, 2: legacy_subfamily, 3: f"1.000;ARKO;{ps_name}",
            4: full_name, 5: f"Version 1.000;ARKO;{ps_name}", 6: ps_name,
            16: "Arkotery Sans", 17: style, 25: naming.PS_FAMILY,
        }
        nm = f["name"]
        for nid, want in want_names.items():
            got = nm.getDebugName(nid)
            check(got == want, f"{label}: name ID {nid} is {got!r}, expected {want!r}")
        check(not (nm.getDebugName(7) or ""), f"{label}: trademark record 7 present")
        check(not (nm.getDebugName(11) or ""), f"{label}: base URL record 11 present")
        d13 = nm.getDebugName(13) or ""
        d14 = nm.getDebugName(14) or ""
        check("Open Font License" in d13 and d14 == "https://openfontlicense.org",
              f"{label}: OFL notice in name 13/14")
        c0 = nm.getDebugName(0) or ""
        check("Copyright 2024 The Wanted Sans Project Authors" in c0 and "Arkotery Sans" in c0,
              f"{label}: copyright line incomplete")
        bad = [(r.nameID, r.toUnicode(errors="replace")) for r in nm.names
               if r.nameID not in (0, 9) and any(t in r.toUnicode(errors="replace")
                                                 for t in ("Wanted", "WANTED", "WNTD", "Source Han"))]
        check(not bad, f"{label}: base names outside credits: {bad[:3]}")
        check("uF0000" not in f.getGlyphOrder() and 0xF0000 not in vf_cmap,
              f"{label}: base logo glyph present")

        # STAT keeps exactly the selected weight value.
        check("STAT" in f, f"{label}: STAT table missing")
        if "STAT" in f:
            st = f["STAT"].table
            tags = [a.AxisTag for a in st.DesignAxisRecord.Axis]
            vals = st.AxisValueArray.AxisValue if st.AxisValueArray else []
            check(tags == ["wght"], f"{label}: STAT axes {tags}")
            check(len(vals) == 1 and vals[0].Value == weight,
                  f"{label}: STAT values {[(getattr(v, 'Value', None)) for v in vals]}")
            if len(vals) == 1:
                check(nm.getDebugName(vals[0].ValueNameID) == style,
                      f"{label}: STAT value name {nm.getDebugName(vals[0].ValueNameID)!r} != {style!r}")

        # WOFF2 counterpart
        w = TTFont(woff)
        check(w.flavor == "woff2", f"{label}: WOFF2 flavor")
        check(w["OS/2"].usWeightClass == weight and w["OS/2"].achVendID == "ARKO",
              f"{label}: WOFF2 weight/vendor")
        check(w["name"].getDebugName(6) == ps_name, f"{label}: WOFF2 PS name")
        check(len(w.getGlyphOrder()) == len(vf_order), f"{label}: WOFF2 glyph count")
        check(f"{ps_name}.woff2" in css and f"{ps_name}.ttf" in css and
              f"font-weight: {weight};" in css, f"{label}: missing/incorrect static CSS rule")

        # Shaping must match the variable font at the same weight (including the
        # baked FeatureVariations heavy Q/cent/dollar substitutions at 700+).
        shb = hb.Font(hb.Face(hb.Blob.from_file_path(ttf)))
        vf_hb.set_variations({"wght": weight})
        for text in sample_texts:
            got = shape(shb, text)
            ref = shape(vf_hb, text)
            same_glyphs = [g for g, *_ in got] == [g for g, *_ in ref]
            check(same_glyphs, f"{label}: glyphs differ from VF for {text[:20]!r}")
            if same_glyphs:
                check(all(abs(a[1] - b[1]) <= 1 and abs(a[2] - b[2]) <= 2 and abs(a[3] - b[3]) <= 2
                          for a, b in zip(got, ref)),
                      f"{label}: advance/offset differs from VF for {text[:20]!r}")
        got = [g for g, *_ in shape(shb, "JjQq$¢")]
        heavy = weight >= 700
        want = ["J", "j", "Q.varAlt01" if heavy else "Q", "q",
                "dollar.varAlt01" if heavy else "dollar",
                "cent.varAlt01" if heavy else "cent"]
        check(got == want, f"{label}: conditional Q/cent/dollar substitution {got}")
        check([g for g, *_ in shape(shb, "a")] == ["a"] and
              [g for g, *_ in shape(shb, "4")] == ["four"] and
              [g for g, *_ in shape(shb, "a", {"ss07": 1})] == ["a.cv03"] and
              [g for g, *_ in shape(shb, "4", {"cv23": 1})] == ["four.cv10"],
              f"{label}: default/alternate features wrong")
        adv = [a for _, a, _, _ in shape(shb, "1111", {"tnum": 1})]
        check(len(adv) == 4 and len(set(adv)) == 1, f"{label}: tnum advances not equal: {adv}")
    print("  static family checks done")


def render_checks():
    section("proof renders")
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(CHECKS, exist_ok=True)

    def render(lines, out, weights=(100, 400, 900), size=64):
        probe = ImageFont.truetype(TTF, size)
        width = max(1900, int(max(len(l) for l in lines) * size * 0.62) + 60)
        height = 80 + len(weights) * len(lines) * (size + 34)
        im = Image.new("RGB", (width, height), "white")
        d = ImageDraw.Draw(im)
        y = 16
        for w in weights:
            ft = ImageFont.truetype(TTF, size)
            try:
                ft.set_variation_by_axes([w])
            except Exception:
                pass
            d.text((12, y), f"wght {w}", font=ImageFont.load_default(), fill=(190, 40, 40))
            y += 18
            for line in lines:
                d.text((12, y), line, font=ft, fill="black")
                y += size + 16
            y += 10
        im.save(out)
        print("  wrote", os.path.relpath(out, ROOT))

    render(["Arkotery Sans 0123456789 — Sphinx of black quartz, judge my vow.",
            "The quick brown fox jumps over the lazy dog. $ ¢ £ ¤ ¥ ₩ €",
            "Съешь же ещё этих мягких французских булок, да выпей чаю.",
            "Відлітають журавлі · Ўсё добра · Београд · Скопје · Єє Іі Її Ґґ Ђђ Ћћ Љљ Њњ Џџ Ѕѕ Јј Ѓѓ Ќќ"],
           os.path.join(CHECKS, "proof_latin_cyrillic.png"))
    render(["Tiếng Việt: Trăm năm trong cõi người ta, chữ tài chữ mệnh khéo là ghét nhau.",
            "Ảả Ẻẻ Ỏỏ Ằắ Ẳẳ Ẵẵ Ầấ Ẩẩ Ẫẫ Ềế Ểể Ễễ Ồố Ổổ Ỗỗ Ơơ Ớớ Ờờ Ởở Ỡỡ Ợợ",
            "Ưư Ứứ Ừừ Ửử Ữữ Ựự Ỉỉ Ủủ Ỷỷ Ạạ Ẹẹ Ọọ Ụụ"],
           os.path.join(CHECKS, "proof_vietnamese.png"))
    render(["₡ ₣ ₤ ₦ ₧ ₨ ₪ ₫ ₭ ₮ ₱ ₲ ₴ ₵ ₸ ₹ ₺ ₼ ₽ ₾ ₿ $ ¢ £ ¤ ¥ ₩ €"],
           os.path.join(CHECKS, "proof_currency.png"), size=72)
    render(["₡₣₤₦₧₨₪₫₭₮₱₲₴₵₸₹₺₼₽₾₿ $¢£¥₩€"],
           os.path.join(CHECKS, "proof_currency_small.png"), weights=(400, 900), size=26)
    render(["Arkotery Sans — Thin stroke consistency: HIOE $ ¢ £ ¥ € ₡ ₣ ₤ ₦ ₧ ₨ ₪ ₫",
            "Съешь же ещё этих мягких французских булок: Ж ж Ф ф В в Д д Л л",
            "Ả ả Ẩ ẩ Ẫ ẫ Ơ ơ Ư ư Ở ở Ỡ ỡ Ử ử Ữ ữ",
            "₭ ₮ ₱ ₲ ₴ ₵ ₸ ₹ ₺ ₼ ₽ ₾ ₿"],
           os.path.join(CHECKS, "proof_thin.png"), weights=(100, 200, 300), size=58)
    render(["J j Q q $ ¢ Ả ả Ấ ấ Ầ ầ Ẩ ẩ Ộ ộ Ệ ệ Ằ ằ Ẳ ẳ",
            "Tiếng Việt: Trăm năm trong cõi người ta, chữ tài chữ mệnh khéo là ghét nhau."],
           os.path.join(CHECKS, "proof_weights.png"),
           weights=(400, 600, 608, 609, 700, 900), size=56)
    render(["다람쥐 헌 쳇바퀴에 타고파. 한글은 아름답고 과학적입니다."],
           os.path.join(CHECKS, "proof_hangul.png"), size=64)

    # feature proof: add temporary PUA mappings for the alternate glyphs so Pillow can draw them
    tmp = TTFont(TTF)
    alts = {0xE000: "a.cv03", 0xE001: "four.cv10", 0xE002: "u.cv04"}
    for t in tmp["cmap"].tables:
        if t.isUnicode():
            for cp, gn in alts.items():
                t.cmap[cp] = gn
    from io import BytesIO
    tmp_path = BytesIO()
    tmp.save(tmp_path)
    tmp_path.seek(0)
    im = Image.new("RGB", (1700, 620), "white")
    d = ImageDraw.Draw(im)
    ft = ImageFont.truetype(tmp_path, 72)
    ft.set_variation_by_axes([400])
    rows = [("default: double-storey a, closed 4, plain u", "a 4 u Ả ả Ở ở"),
            ("ss07 single-storey a  (a -> a.cv03)", "\ue000 4 u Ả ả Ở ở"),
            ("cv23 open 4  (4 -> four.cv10)", "a \ue001 u Ả ả Ở ở"),
            ("cv04 geometric u  (u -> u.cv04)", "a 4 \ue002 Ả ả Ở ở")]
    y = 20
    for label, text in rows:
        d.text((16, y), label, font=ImageFont.load_default(), fill=(190, 40, 40))
        y += 22
        d.text((16, y), text, font=ft, fill="black")
        y += 120
    im.save(os.path.join(CHECKS, "proof_variants.png"))
    print("  wrote checks/proof_variants.png")

    # static family proof: each row is rendered from its standalone TTF, no variation calls
    size = 46
    rows = 9
    im = Image.new("RGB", (2300, 16 + rows * (size + 34)), "white")
    d = ImageDraw.Draw(im)
    y = 12
    sample = "Sphinx of black quartz — Съешь ещё — Tiếng Việt Ảả Ẩẩ — ₪ ₴ ₽ ₿ — 다람쥐"
    for weight, style in naming.STYLES:
        static_path = os.path.join(STATIC, f"{naming.PS_FAMILY}-{style}.ttf")
        ft = ImageFont.truetype(static_path, size)
        d.text((14, y), f"{style} {weight} (static)", font=ImageFont.load_default(),
               fill=(190, 40, 40))
        y += 16
        d.text((14, y), sample, font=ft, fill="black")
        y += size + 14
    im.save(os.path.join(CHECKS, "proof_statics.png"))
    print("  wrote checks/proof_statics.png")


def check_instances():
    section("variable instances (100 / 400 / 900)")
    src = TTFont(TTF)
    for w in (100, 400, 900):
        t = time.time()
        inst = instantiateVariableFont(src, {"wght": w}, inplace=False)
        check("fvar" not in inst and "gvar" not in inst, f"wght {w}: variation tables left")
        gs = inst["glyf"]
        ymax = max((g.yMax, gn) for gn, g in gs.glyphs.items()
                   if hasattr(g, "yMax") and getattr(g, "numberOfContours", 0) not in (0, None))
        ymin = min((g.yMin, gn) for gn, g in gs.glyphs.items()
                   if hasattr(g, "yMin") and getattr(g, "numberOfContours", 0) not in (0, None))
        check_vertical_metrics(inst, f"wght {w}")
        check(inst["OS/2"].sxHeight == 1032 and inst["OS/2"].sCapHeight == 1448,
              f"wght {w}: OS/2 x/cap {inst['OS/2'].sxHeight}/{inst['OS/2'].sCapHeight} != 1032/1448")
        check(inst["glyf"]["x"].yMax == 1032,
              f"wght {w}: x top {inst['glyf']['x'].yMax} != base 1032")
        # hmtx advance matches glyf xMax-based aei? at least all advances positive
        gdef_cls = inst["GDEF"].table.GlyphClassDef.classDefs if "GDEF" in inst and inst["GDEF"].table.GlyphClassDef else {}
        bad_adv = [(gn, a) for gn, (a, lsb) in inst["hmtx"].metrics.items()
                   if a < 0 or (a == 0 and gn not in ("uni200B", "uni00AD", "uni030C.alt") and gdef_cls.get(gn) != 3)]
        check(not bad_adv, f"wght {w}: invalid advances {bad_adv[:3]}")
        # composites must still reference the intended base letters
        comps = {gn: [c.glyphName for c in inst["glyf"][gn].components]
                 for gn in ("uni1EF0", "uni1EE8", "uni1EA2", "uni1EC9")}
        check(comps["uni1EF0"][0] == "Uhorn" and comps["uni1EE8"][0] == "Uhorn" and
              comps["uni1EA2"][1] == "hookabovecomb" and comps["uni1EC9"][1] == "hookabovecomb",
              f"wght {w}: composite component corruption {comps}")
        # instancing a few glyph probes: Cyrillic, Vietnamese, currency
        cmap = inst.getBestCmap()
        for cp in (0x0416, 0x0490, 0x1EA3, 0x1EAF, 0x1EDE, 0x20B9, 0x20BF):
            check(cp in cmap, f"wght {w}: missing U+{cp:04X}")
        print(f"  wght {w}: top {ymax[0]} ({ymax[1]}), bottom {ymin[0]} ({ymin[1]}), {time.time()-t:.1f}s", flush=True)


def main():
    t0 = time.time()
    os.makedirs(CHECKS, exist_ok=True)
    check_files()
    f = TTFont(TTF)
    check_font(f, "ArkoterySans-VF.ttf")
    w = TTFont(WOFF2)
    check(w.flavor == "woff2", "WOFF2 flavor")
    check(len(w.getGlyphOrder()) == len(f.getGlyphOrder()), "WOFF2 glyph count differs from TTF")
    check(w["OS/2"].achVendID == "ARKO", "WOFF2 vendor")
    check_shaping(TTF)
    check_thin(TTF)
    check_statics(f)
    if "--skip-instances" not in sys.argv:
        check_instances()
    render_checks()
    # write report
    static_files = []
    if os.path.isdir(STATIC):
        static_files = [os.path.join(STATIC, n) for n in sorted(os.listdir(STATIC))
                        if n.endswith((".ttf", ".woff2"))]
    lines = ["Arkotery Sans checks", f"run: {time.strftime('%Y-%m-%d %H:%M:%S')}",
             f"font: {os.path.relpath(TTF, ROOT)}", f"glyphs: {len(f.getGlyphOrder())}",
             f"TTF bytes: {os.path.getsize(TTF)}", f"WOFF2 bytes: {os.path.getsize(WOFF2)}",
             f"static files: {len(static_files)} ({sum(os.path.getsize(p) for p in static_files)} bytes)",
             f"result: {'PASS' if not FAILS else 'FAIL'} ({len(FAILS)} failures)", ""]
    lines += NOTES
    if FAILS:
        lines += ["", "Failures:"] + ["- " + x for x in FAILS]
    with open(os.path.join(CHECKS, "report.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n" + lines[7], f"({time.time()-t0:.1f}s)")
    if FAILS:
        for x in FAILS:
            print(" -", x)
        sys.exit(1)


if __name__ == "__main__":
    main()

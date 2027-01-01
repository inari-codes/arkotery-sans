"""Package Arkotery Sans: finalize the variable font, build the nine static
instances, compile WOFF2, and write the release files (OFL, FONTLOG, README,
CSS, specimen) into dist/.

Usage:  python tools/package.py [--skip-statics]
Reads:  build/ArkoterySans-VF.ttf, base/OFL.txt
Writes: dist/ArkoterySans-VF.ttf, dist/ArkoterySans-VF.woff2, dist/fonts.css,
        dist/static/ArkoterySans-{Thin,ExtraLight,Light,Regular,Medium,SemiBold,
        Bold,ExtraBold,Black}.{ttf,woff2}, dist/static/fonts.css,
        dist/OFL.txt, dist/FONTLOG.txt, dist/README.md, dist/specimen.html
"""
import concurrent.futures
import datetime
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

from arko import naming

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "build", "ArkoterySans-VF.ttf")
BASE_OFL = os.path.join(ROOT, "base", "OFL.txt")
DIST = os.path.join(ROOT, "dist")
STATIC = os.path.join(DIST, "static")
YEAR = datetime.date.today().year

# Vertical metrics matched to Pretendard Variable 1.3.9 (UPM 2048): hhea and OS/2
# typo 1950/-494 with line gap 0, win 1950/494, USE_TYPO_METRICS set.  The line box
# is 2444 units (1.193 em), matching Pretendard; tall stacked marks and icon glyphs
# may paint outside it, just as Pretendard's own 2172-unit ascender does.
HHEA_ASCENT = 1950
HHEA_DESCENT = -494
TYPO_ASCENT = 1950
TYPO_DESCENT = -494
TYPO_LINE_GAP = 0
WIN_ASCENT = 1950
WIN_DESCENT = 494


def log(*a):
    print("[package]", *a, flush=True)



BRAND_GLYPHS = ("uF0000", "uF0001", "uF0002", "uF0003")   # Wanted logo / wordmark
BRAND_LOOKUPS = (6, 7, 8)                                 # logo ligature + contextual variants


def _remap_feature_variations(table, feature_map=None, lookup_map=None):
    """Keep FeatureVariations (e.g. the base's weight-dependent Q/cent/dollar
    alternates in `rlig`) in sync when feature or lookup indices are renumbered."""
    fv = getattr(table, "FeatureVariations", None)
    if fv is None or not getattr(fv, "FeatureVariationRecord", None):
        return
    for vr in fv.FeatureVariationRecord:
        fts = getattr(vr, "FeatureTableSubstitution", None)
        if fts is None:
            continue
        kept = []
        for sr in fts.SubstitutionRecord:
            if feature_map is not None:
                if sr.FeatureIndex not in feature_map:
                    # variation refers to a feature that was removed (e.g. logo liga)
                    continue
                sr.FeatureIndex = feature_map[sr.FeatureIndex]
            if lookup_map is not None:
                old = list(sr.Feature.LookupListIndex or [])
                missing = [i for i in old if i not in lookup_map]
                if missing:
                    raise SystemExit(f"FeatureVariations references removed lookup(s) {missing}")
                sr.Feature.LookupListIndex = [lookup_map[i] for i in old]
                sr.Feature.LookupCount = len(sr.Feature.LookupListIndex)
            kept.append(sr)
        fts.SubstitutionRecord = kept
        fts.SubstitutionCount = len(kept)


def strip_base_branding(f):
    """Remove the base's brand easter egg: the PUA logo/wordmark glyphs, their cmap
    mappings and the `liga` rule that turns `wanted_logo` into the logo."""
    order = f.getGlyphOrder()
    gsub = f["GSUB"].table
    # 1. drop the `liga` feature record and repair every index that points into the
    #    feature list (LangSys and GSUB FeatureVariations)
    feats = gsub.FeatureList.FeatureRecord
    drop = {i for i, fr in enumerate(feats) if fr.FeatureTag == "liga"}
    old_nfeat = len(feats)
    feature_map = {old: new for new, old in enumerate(i for i in range(old_nfeat) if i not in drop)}
    gsub.FeatureList.FeatureRecord = [fr for i, fr in enumerate(feats) if i not in drop]
    feats = gsub.FeatureList.FeatureRecord
    gsub.FeatureList.FeatureCount = len(feats)
    for sr in gsub.ScriptList.ScriptRecord:
        ls = [sr.Script.DefaultLangSys] if sr.Script.DefaultLangSys else []
        ls += [lr.LangSys for lr in (sr.Script.LangSysRecord or [])]
        for l in ls:
            l.FeatureIndex = [feature_map[x] for x in l.FeatureIndex if x in feature_map]
            l.FeatureCount = len(l.FeatureIndex)
    _remap_feature_variations(gsub, feature_map=feature_map)
    # 2. remove the logo lookups and renumber every lookup reference
    remap = {}
    kept = []
    for old, lk in enumerate(gsub.LookupList.Lookup):
        if old in BRAND_LOOKUPS:
            continue
        remap[old] = len(kept)
        kept.append(lk)
    gsub.LookupList.Lookup = kept
    gsub.LookupList.LookupCount = len(kept)
    for fr in feats:
        fr.Feature.LookupListIndex = [remap[i] for i in fr.Feature.LookupListIndex if i in remap]
        fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)
    _remap_feature_variations(gsub, lookup_map=remap)
    def fix_refs(obj, depth=0):
        if depth > 25 or obj is None:
            return
        if isinstance(obj, list):
            for x in obj:
                fix_refs(x, depth + 1)
        elif isinstance(obj, dict):
            for x in obj.values():
                fix_refs(x, depth + 1)
        elif hasattr(obj, "__dict__"):
            for k, v in list(vars(obj).items()):
                if k == "LookupListIndex" and isinstance(v, int):
                    if v not in remap:
                        raise SystemExit(f"stale lookup reference {v} after branding strip")
                    setattr(obj, k, remap[v])
                else:
                    fix_refs(v, depth + 1)
    fix_refs(kept)

    # 2b. prune the logo glyphs from GPOS (kerning) coverages/class definitions
    if "GPOS" in f:
        gpos = f["GPOS"].table
        for lk in gpos.LookupList.Lookup:
            new_subs = []
            for st in lk.SubTable:
                if hasattr(st, "PairSet"):
                    keep = [i for i, g in enumerate(st.Coverage.glyphs) if g not in BRAND_GLYPHS]
                    st.Coverage.glyphs = [g for g in st.Coverage.glyphs if g not in BRAND_GLYPHS]
                    st.PairSet = [st.PairSet[i] for i in keep]
                    st.PairSetCount = len(st.PairSet)
                    for ps in st.PairSet:
                        ps.PairValueRecord = [r for r in ps.PairValueRecord
                                              if r.SecondGlyph not in BRAND_GLYPHS]
                        ps.PairValueCount = len(ps.PairValueRecord)
                if hasattr(st, "ClassDef1"):
                    for cd_attr in ("ClassDef1", "ClassDef2"):
                        cd_obj = getattr(st, cd_attr)
                        if cd_obj is not None and cd_obj.classDefs:
                            for g in BRAND_GLYPHS:
                                cd_obj.classDefs.pop(g, None)
                if hasattr(st, "Coverage") and st.Coverage is not None:
                    st.Coverage.glyphs = [g for g in st.Coverage.glyphs if g not in BRAND_GLYPHS]
                    if not st.Coverage.glyphs:
                        continue
                new_subs.append(st)
            lk.SubTable = new_subs
        gremap = {}
        gkept = []
        for old, lk in enumerate(gpos.LookupList.Lookup):
            if not lk.SubTable:
                continue
            gremap[old] = len(gkept)
            gkept.append(lk)
        gpos.LookupList.Lookup = gkept
        gpos.LookupList.LookupCount = len(gkept)
        for fr in gpos.FeatureList.FeatureRecord:
            fr.Feature.LookupListIndex = [gremap[i] for i in fr.Feature.LookupListIndex if i in gremap]
            fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)
        _remap_feature_variations(gpos, lookup_map=gremap)
        fix_refs(gkept)
    # 3. drop glyphs everywhere (decompile tables while the full order still exists)
    hmtx = f["hmtx"]
    gvar = f["gvar"]
    cmap_tables = f["cmap"].tables
    cd = f["GDEF"].table.GlyphClassDef.classDefs
    for n in BRAND_GLYPHS:
        f["glyf"].glyphs.pop(n, None)
        hmtx.metrics.pop(n, None)
        gvar.variations.pop(n, None)
        for t in cmap_tables:
            for cp in [c for c, g in t.cmap.items() if g == n]:
                del t.cmap[cp]
        cd.pop(n, None)
    # expand every glyph under the old order before renumbering composites
    gs = f["glyf"]
    for name in list(gs.glyphs):
        gs[name]
    order = [n for n in order if n not in BRAND_GLYPHS]
    f.setGlyphOrder(order)
    f["maxp"].numGlyphs = len(order)
    if "post" in f and getattr(f["post"], "extraNames", None):
        f["post"].extraNames = [n for n in f["post"].extraNames if n not in BRAND_GLYPHS]

    # guard: no table may still reference the removed glyphs
    def scan(obj, path, depth=0):
        if depth > 25 or obj is None:
            return []
        hits = []
        if isinstance(obj, str):
            if obj in BRAND_GLYPHS:
                hits.append((path, obj))
        elif isinstance(obj, list):
            for i, x in enumerate(obj):
                hits += scan(x, f"{path}[{i}]", depth + 1)
        elif isinstance(obj, dict):
            for k, x in obj.items():
                hits += scan(x, f"{path}.{k}", depth + 1)
        elif hasattr(obj, "__dict__"):
            for k, x in vars(obj).items():
                hits += scan(x, f"{path}.{k}", depth + 1)
        return hits
    for tag in ("GSUB", "GPOS", "GDEF"):
        if tag in f:
            left = scan(f[tag].table, tag)
            if left:
                raise SystemExit(f"branding glyph references left in {tag}: {left[:5]}")


def finalize(f):
    """Metadata that the build leaves for release."""
    os2 = f["OS/2"]
    os2.achVendID = naming.VENDOR
    os2.usWinAscent = WIN_ASCENT
    os2.usWinDescent = WIN_DESCENT
    os2.sTypoAscender = TYPO_ASCENT
    os2.sTypoDescender = TYPO_DESCENT
    os2.sTypoLineGap = TYPO_LINE_GAP
    if os2.version < 4:
        os2.version = 4                  # bits 7-9 valid from OS/2 version 4
    os2.fsSelection |= 1 << 7          # USE_TYPO_METRICS
    os2.recalcUnicodeRanges(f)
    strip_base_branding(f)
    f["hhea"].ascent = HHEA_ASCENT
    f["hhea"].descent = HHEA_DESCENT
    f["hhea"].lineGap = 0
    # drop the base's URL record; no project URL is shipped
    f["name"].names = [r for r in f["name"].names if r.nameID != 11]
    f["head"].fontRevision = 1.0
    # make sure every name record outside copyright/design credit is clean
    bad = []
    for r in f["name"].names:
        if r.nameID in (0, 9):
            continue
        try:
            s = r.toUnicode()
        except Exception:
            s = ""
        if any(tok in s for tok in ("Wanted", "WANTED", "WNTD", "Source Han")):
            bad.append((r.nameID, s))
    if bad:
        raise SystemExit(f"base name left in name records: {bad}")


def _build_static_one(job):
    src, out_dir, weight, style = job
    t0 = time.time()
    f = TTFont(src)
    inst = instantiateVariableFont(f, {"wght": weight}, inplace=False, static=True)
    naming.set_static_names(inst, weight, style)
    ttf = os.path.join(out_dir, f"{naming.PS_FAMILY}-{style}.ttf")
    inst.save(ttf)
    w = TTFont(ttf)
    w.flavor = "woff2"
    woff = os.path.join(out_dir, f"{naming.PS_FAMILY}-{style}.woff2")
    w.save(woff)
    return style, weight, os.path.getsize(ttf), os.path.getsize(woff), time.time() - t0


def build_statics(src):
    """Instantiate the nine named weights from the finalized variable font."""
    os.makedirs(STATIC, exist_ok=True)
    jobs = [(src, STATIC, w, style) for w, style in naming.STYLES]
    workers = max(1, min(len(jobs), os.cpu_count() or 1))
    log(f"building {len(jobs)} static instances with {workers} workers")
    results = {}
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_build_static_one, job) for job in jobs]
        for fut in concurrent.futures.as_completed(futures):
            style, weight, tb, wb, dt = fut.result()
            results[style] = (weight, tb, wb)
            log(f"static {style} ({weight}): TTF {tb/1e6:.2f} MB, WOFF2 {wb/1e6:.2f} MB in {dt:.1f}s")
    expected = {f"{naming.PS_FAMILY}-{style}.{ext}"
                for _, style in naming.STYLES for ext in ("ttf", "woff2")}
    for name in os.listdir(STATIC):
        if name.lower().endswith((".ttf", ".otf", ".woff", ".woff2")) and name not in expected:
            os.remove(os.path.join(STATIC, name))
    return results


def write_ofl():
    licence = open(BASE_OFL, encoding="utf-8").read()
    header = f"Copyright {YEAR} The Arkotery Sans Project Authors (modifications)\n"
    with open(os.path.join(DIST, "OFL.txt"), "w", encoding="utf-8") as fh:
        fh.write(header + licence)


def fontlog(font):
    b = {r.nameID: r.toUnicode() for r in font["name"].names if r.platformID == 3}
    today = datetime.date.today().isoformat()
    lines = [
        "FONTLOG for Arkotery Sans",
        "",
        "Basic font information",
        "-" * 22,
        "Arkotery Sans is a variable sans-serif family (weight axis 100-900, default 400) for Latin,",
        "Cyrillic, Vietnamese and Hangul, with extra currency signs, released with nine matching",
        "static instances (Thin 100 through Black 900). It is a modified version of",
        "Wanted Sans Variable, released under the SIL Open Font License 1.1.",
        "",
        "Every outline comes from the open base or from parametric geometry drawn for this project.",
        "No outline, point or kerning pair was taken from any other font.",
        "",
        "Files: ArkoterySans-VF.ttf, ArkoterySans-VF.woff2, static/ArkoterySans-{Thin,ExtraLight,",
        "Light,Regular,Medium,SemiBold,Bold,ExtraBold,Black}.{ttf,woff2}, static/fonts.css, fonts.css,",
        "specimen.html, OFL.txt, README.md",
        "",
        "ChangeLog",
        "-" * 9,
        f"{today} (version 1.000)",
        "",
        "  1. Base: WantedSansVariable.ttf (Wanted Sans Variable; wght 100-1000, default 400; Latin,",
        "     Hangul; SIL OFL 1.1, no Reserved Font Name).",
        "  2. Renamed to Arkotery Sans (PostScript family ArkoterySans, vendor ARKO, version 1.000);",
        "     trademark name record removed, base URL name record removed, OFL notice in name IDs 13/14,",
        "     original copyright and design credit kept.",
        "  3. Weight axis remapped to 100-900 with default 400: new 400-900 map linearly onto base",
        "     400-1000, and new values below 400 extrapolate toward an extrapolated thin master at",
        "     old-axis normalised -0.4 (one extra negative gvar tuple per glyph). The nine named instances are",
        "     Thin 100, ExtraLight 200, Light 300, Regular 400, Medium 500, SemiBold 600, Bold 700,",
        "     ExtraBold 800 and Black 900; STAT and fvar updated to match.",
        "  4. Defaults and character variants: default 'a' is double-storey and default '4' is closed.",
        "     cv03 is now 'Closed 4', cv10 'Double-storey a', cv23 (new) 'Open 4' and ss07",
        "     'Single-storey a'; cv04 remains 'Geometric u'. Other cv/ss features are unchanged.",
        "  5. Cyrillic extension: 94 glyphs (Russian, Ukrainian, Belarusian, Serbian, Macedonian,",
        "     including new parametric Ge with upturned bar, U+0490/U+0491). Shapes are reused from the",
        "     matching Latin forms where identical, with new geometric forms drawn on the same 176-unit",
        "     stems at Regular (416 at Black), 164-unit cap bars (392 at Black), cap height 1448 and x-height 1032.",
        "  6. Vietnamese extension: 70 glyphs. Adds combining hook above (U+0309) and horn (U+031B),",
        "     four new variable horn letters (Ohorn, ohorn, Uhorn, uhorn), 64 precomposed composites",
        "     (all 134 precomposed Vietnamese letters are now covered). GPOS mark",
        "     attachment and kerning are extended to all added letters, composites, hook",
        "     above and horn letters so they kern and attach marks like their Latin base.",
        "     The hook-above mark is a rounded question-mark arc; circumflex with",
        "     acute/grave/hook cascades the tone onto the circumflex's upper-right",
        "     shoulder (visual study of Google Sans). Its outer radius and stroke grow",
        "     with weight while keeping the inner counter open (60->100 units), so the heavy hook",
        "     never turns into a solid pac-man wedge; the horn mark/letters thicken at heavy weights",
        "     too. Other stacked marks keep 340 units at Regular and gain 60 units of",
        "     extra clearance at Black.",
        "  7. Currency extension: 21 new signs (U+20A1 U+20A3 U+20A4 U+20A6 U+20A7 U+20A8 U+20AA",
        "     U+20AB U+20AD U+20AE U+20B1 U+20B2 U+20B4 U+20B5 U+20B8 U+20B9 U+20BA U+20BC U+20BD",
        "     U+20BE U+20BF), built from the base letters where the sign is based on one and otherwise",
        "     from the same geometric outline kit.",
        "  8. Thin-weight normalisation: the added Cyrillic, currency and Vietnamese outlines are",
        "     evaluated at an explicit Thin master matched to the base Thin (80-unit stems,",
        "     73-unit bars); the hook above keeps an open inner counter at Thin (inner radius 97)",
        "     and horn marks/letters use a 76-80 unit tip, so hairline strokes stay consistent",
        "     across scripts at weights 100-300. Overlap removal unions 38 of the 185 added glyphs",
        "     (Cyrillic, Vietnamese horn letters, currency) with skia-pathops where all three",
        "     masters are point-compatible; glyphs whose masters cannot be unioned compatibly, and",
        "     direct copies of base shapes, keep the base's same-winding overlap convention.",
        "  9. OS/2 Unicode ranges recalculated (adds Cyrillic and Latin Extended Additional bits).",
        " 10. Base brand assets removed: the PUA logo/wordmark glyphs U+F0000-U+F0003 (the 'wanted'",
        "     wordmark and logo), their cmap mappings, the 'wanted_logo' ligature rule and its",
        "     contextual lookups, and their kerning entries. The final font has 12,844 glyphs.",
        " 11. Static instances: nine static TTFs (Thin 100, ExtraLight 200, Light 300, Regular 400,",
        "     Medium 500, SemiBold 600, Bold 700, ExtraBold 800, Black 900) are instantiated from",
        "     the finalized variable font. Each has no fvar/gvar tables, weight class and RIBBI",
        "     Regular/Bold bits set, a single-weight STAT table, and shared typographic family",
        "     'Arkotery Sans' with weight-specific legacy family names except Regular and Bold.",
        "     Each static weight is also shipped as WOFF2 with a static/fonts.css stylesheet.",
        " 12. Vertical metrics match Pretendard Variable (UPM 2048): hhea and OS/2 typo",
        "     ascender/descender/line gap 1950/-494/0, usWinAscent/usWinDescent 1950/494,",
        "     and OS/2 version 4 with USE_TYPO_METRICS set, giving the same 2444-unit line box instead of",
        "     the previous expanded 2480/-600 line box. Tall stacked accents and icon",
        "     glyphs may extend beyond the line box, as in Pretendard.",
        "",
        "Acknowledgements",
        "-" * 16,
        "Original design (Wanted Sans): Kil Hyung-jin and Kang Hanbin, Wanted Lab, Inc.",
        "Hangul (from Source Han Sans): Jang Soo-young and Kang Joo-yeon, Sandoll Communications.",
        "Copyright 2024 The Wanted Sans Project Authors.",
        "Modifications: The Arkotery Sans Project Authors.",
        "",
    ]
    with open(os.path.join(DIST, "FONTLOG.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def write_css():
    css = """/* Variable font. For the nine static weights, use static/fonts.css instead. */
@font-face {
  font-family: "Arkotery Sans";
  src: url("ArkoterySans-VF.woff2") format("woff2-variations"),
       url("ArkoterySans-VF.woff2") format("woff2"),
       url("ArkoterySans-VF.ttf") format("truetype-variations");
  font-weight: 100 900;
  font-style: normal;
  font-display: swap;
}
"""
    with open(os.path.join(DIST, "fonts.css"), "w", encoding="utf-8") as fh:
        fh.write(css)


def write_static_css():
    rules = ["/* Arkotery Sans static fonts, one face per named weight.",
             "   Use this file instead of ../fonts.css for the same family. */"]
    for weight, style in naming.STYLES:
        base = f"{naming.PS_FAMILY}-{style}"
        rules.append(f"""@font-face {{
  font-family: "{naming.FAMILY}";
  src: url("{base}.woff2") format("woff2"),
       url("{base}.ttf") format("truetype");
  font-weight: {weight};
  font-style: normal;
  font-display: swap;
}}""")
    with open(os.path.join(STATIC, "fonts.css"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(rules) + "\n")


def write_readme(glyph_count):
    readme = f"""# Arkotery Sans

A sans-serif type family in variable and static formats, with weights from Thin (100) to Black
(900), default Regular (400). Arkotery Sans is a modified version of Wanted Sans Variable
(SIL OFL 1.1) with new Cyrillic and Vietnamese coverage, 21 extra currency signs, a remapped
weight axis and new defaults for `a` and `4`.

- **Family:** Arkotery Sans (PostScript: `ArkoterySans`)
- **Axis:** `wght` 100-900, default 400
- **Instances:** Thin 100, ExtraLight 200, Light 300, Regular 400, Medium 500, SemiBold 600,
  Bold 700, ExtraBold 800, Black 900
- **Scripts:** Latin (incl. Vietnamese and Latin Extended), Cyrillic (Russian, Ukrainian,
  Belarusian, Serbian, Macedonian), Hangul, currency signs, symbols
- **Glyphs:** {glyph_count} (12,663 base glyphs minus 4 removed base-logo glyphs, plus 185 additions)
- **Format:** variable TrueType (`fvar`/`gvar`/`STAT`), plus nine static TrueType instances,
  each with TTF and WOFF2
- **Vertical metrics:** match Pretendard Variable (`hhea`/typo 1950/-494/0, `usWin` 1950/494,
  `USE_TYPO_METRICS` set; 2444-unit line box at UPM 2048)

## Files

| File | Purpose |
| --- | --- |
| `ArkoterySans-VF.ttf` | Variable desktop font. Install by opening it. |
| `ArkoterySans-VF.woff2` | Variable web font (full character set). |
| `static/ArkoterySans-*.ttf` | Nine static desktop fonts, one per weight (Thin through Black). |
| `static/ArkoterySans-*.woff2` | The same nine weights as static web fonts. |
| `fonts.css` | `@font-face` rule for the variable font. |
| `static/fonts.css` | `@font-face` rules for the nine static weights. |
| `specimen.html` | Interactive specimen: weight slider, scripts, OpenType features. |
| `OFL.txt` | SIL Open Font License 1.1, with original and modification copyright lines. |
| `FONTLOG.txt` | What changed relative to the base, with numbers. |

## Use on the web

Copy `ArkoterySans-VF.woff2` and `fonts.css` next to your stylesheet, then:

```css
@import url("fonts.css");
body {{
  font-family: "Arkotery Sans", system-ui, sans-serif;
  font-weight: 400; /* any value from 100 to 900 */
}}
```

## Using the static fonts

The nine static weights live in `static/`. Install the TTFs you need, or use the static web
stylesheet instead of the variable one (use one or the other, not both for the same family):

```css
@import url("static/fonts.css");
body {{
  font-family: "Arkotery Sans", system-ui, sans-serif;
  font-weight: 400; /* 100, 200, ... 900 */
}}
```

Each static font has the same character set and OpenType features as the variable font.

## OpenType features

- `cv03` Closed 4, `cv23` Open 4 (default is closed), `cv10` Double-storey a, `ss07` Single-storey a
  (default is double-storey), `cv04` Geometric u, plus the base's other `cv01`-`cv22` and
  `ss01`-`ss16` sets, `tnum`, `pnum`, `zero`, `frac`, `sups`, `subs`, `case`, `locl` (and more).
- Combining U+0309 (hook above) and U+031B (horn) are included and take part in mark positioning;
  all 134 precomposed Vietnamese letters are present and kern like their Latin base letters.

## Building

The tools use Python with `fonttools`, `brotli`, `skia-pathops`, `uharfbuzz`, `numpy` and `pillow`.

```sh
python tools/build.py       # writes build/ArkoterySans-VF.ttf (use --reuse-core for a fast rebuild)
python tools/package.py     # writes dist/ (variable + static fonts; --skip-statics omits static)
python tools/check.py       # validation and proof renders in checks/
```

`base/` holds the unmodified upstream OFL base (Wanted Sans Variable) used as build input; the
base font files are not part of the release in `dist/`.

## Licence

SIL Open Font License 1.1. You may use, embed, modify and redistribute the fonts, and sell them
only as part of a larger work. A modified version must keep this licence and the copyright lines
and use a new name. The base declares no Reserved Font Name.

Original design: Kil Hyung-jin and Kang Hanbin, Wanted Lab, Inc. Hangul from Source Han Sans by
Jang Soo-young and Kang Joo-yeon, Sandoll Communications. Copyright 2024 The Wanted Sans Project
Authors. Modifications copyright {YEAR} The Arkotery Sans Project Authors.
"""
    with open(os.path.join(DIST, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(readme)


def write_specimen():
    html = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Arkotery Sans - Specimen</title>
<style>
  @font-face {
    font-family: "Arkotery Sans";
    src: url("ArkoterySans-VF.woff2") format("woff2-variations"),
         url("ArkoterySans-VF.woff2") format("woff2");
    font-weight: 100 900;
    font-style: normal;
  }
  :root { --w: 400; }
  * { box-sizing: border-box; }
  body { margin: 0; padding: 32px clamp(16px, 5vw, 64px); background: #f4f1ea; color: #17161a;
         font-family: "Arkotery Sans", system-ui, sans-serif; font-weight: var(--w); }
  h1 { font-size: clamp(28px, 5vw, 56px); letter-spacing: -0.02em; margin: 0 0 8px; }
  h2 { font-size: 15px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; margin: 40px 0 12px;
       border-top: 1px solid #17161a; padding-top: 10px; opacity: .65; }
  .meta { font-size: 15px; opacity: .7; }
  .controls { display: flex; flex-wrap: wrap; gap: 12px 24px; align-items: center; margin: 24px 0 8px;
              font-size: 15px; }
  input[type=range] { width: min(420px, 70vw); accent-color: #17161a; }
  .small { font-size: 60%; opacity: .7; }
  .stack > div { margin: 0 0 .18em; line-height: 1.15; }
  .giant { font-size: clamp(56px, 12vw, 160px); line-height: .95; letter-spacing: -0.03em; }
  .mid { font-size: clamp(22px, 3.4vw, 46px); line-height: 1.22; }
  .row { display: flex; flex-wrap: wrap; gap: 8px 26px; font-size: clamp(20px, 3vw, 40px); }
  .chips span { display: inline-block; padding: 4px 10px; border: 1px solid #17161a; border-radius: 999px;
                margin: 3px 4px 3px 0; font-size: 14px; }
  .hibit { display: flex; flex-wrap: wrap; gap: 12px; }
  .hibit button { font: inherit; font-size: 14px; padding: 6px 12px; border-radius: 8px; border: 1px solid #17161a;
                  background: transparent; cursor: pointer; }
  .hibit button[aria-pressed=true] { background: #17161a; color: #f4f1ea; }
  code { font-family: ui-monospace, monospace; font-size: 85%; }
</style>
</head>
<body>
<h1>Arkotery Sans</h1>
<div class="meta">Variable weight 100-900 &middot; Latin, Cyrillic, Vietnamese, Hangul, currency</div>

<div class="controls">
  <label>Weight <output id="wout">400</output>
    <input id="wght" type="range" min="100" max="900" step="1" value="400"></label>
  <span class="chips">
    <span style="font-weight:100">Thin</span><span style="font-weight:300">Light</span>
    <span style="font-weight:400">Regular</span><span style="font-weight:600">SemiBold</span>
    <span style="font-weight:800">ExtraBold</span><span style="font-weight:900">Black</span>
  </span>
</div>

<h2>Weights</h2>
<div class="stack" id="weights">
  <div style="font-weight:100">Thin 100 &mdash; Sphinx of black quartz, judge my vow.</div>
  <div style="font-weight:200">ExtraLight 200 &mdash; Sphinx of black quartz, judge my vow.</div>
  <div style="font-weight:300">Light 300 &mdash; Sphinx of black quartz, judge my vow.</div>
  <div style="font-weight:400">Regular 400 &mdash; Sphinx of black quartz, judge my vow.</div>
  <div style="font-weight:500">Medium 500 &mdash; Sphinx of black quartz, judge my vow.</div>
  <div style="font-weight:600">SemiBold 600 &mdash; Sphinx of black quartz, judge my vow.</div>
  <div style="font-weight:700">Bold 700 &mdash; Sphinx of black quartz, judge my vow.</div>
  <div style="font-weight:800">ExtraBold 800 &mdash; Sphinx of black quartz, judge my vow.</div>
  <div style="font-weight:900">Black 900 &mdash; Sphinx of black quartz, judge my vow.</div>
</div>

<h2>Latin &amp; figures</h2>
<div class="giant">Arkotery Sans 0123</div>
<div class="mid">The quick brown fox jumps over the lazy dog. 0123456789 &amp; #@?!()[]{} &pound; &euro; &yen; &cent;</div>

<h2>Vietnamese</h2>
<div class="mid">Tiếng Việt: Trăm năm trong cõi người ta, chữ tài chữ mệnh khéo là ghét nhau.<br>
Trải qua một cuộc bể dâu, những điều trông thấy mà đau đớn lòng.<br>
Ả ả Ẻ ẻ Ỏ ỏ Ằ ắ Ẳ ẳ Ẵ ẵ Ầ ấ Ẩ ẩ Ẫ ẫ Ề ế Ể ể Ễ ễ Ồ ố Ổ ổ Ỗ ỗ Ơ ơ Ớ ớ Ờ ờ Ở ở Ỡ ỡ Ợ ợ Ư ư Ứ ứ Ừ ừ Ử ử Ữ ữ Ự ự</div>

<h2>Cyrillic</h2>
<div class="mid">Съешь же ещё этих мягких французских булок, да выпей чаю.<br>
Відлітають журавлі й не вертаються &middot; Ўсё добра &middot; Београд &middot; Скопје<br>
Аа Бб Вв Гг Ґґ Дд Ее Ёё Жж Зз Ии Йй Кк Лл Мм Нн Оо Пп Рр Сс Тт Уу Фф Хх Цц Чч Шш Щщ Ъъ Ыы Ьь Ээ Юю Яя<br>
Єє Іі Її Ђђ Ћћ Љљ Њњ Џџ Ѕѕ Јј Ѓѓ Ќќ</div>

<h2>Hangul</h2>
<div class="mid">다람쥐 헌 쳇바퀴에 타고파. 한글은 아름답고 과학적입니다.<br>
가나다라마바사 아자차카타파하 &middot; 0123456789</div>

<h2>Currency</h2>
<div class="row">$ &cent; &pound; &yen; &euro; &#x20A9; &#x20A1; &#x20A3; &#x20A4; &#x20A6; &#x20A7; &#x20A8; &#x20AA; &#x20AB; &#x20AD; &#x20AE; &#x20B1; &#x20B2; &#x20B4; &#x20B5; &#x20B8; &#x20B9; &#x20BA; &#x20BC; &#x20BD; &#x20BE; &#x20BF;</div>

<h2>Character variants</h2>
<div class="row" id="variants">
  <span>a 4 g l 1</span>
  <span style="font-feature-settings:'cv23' 1">a 4 g l 1 <span class="small">cv23 Open 4</span></span>
  <span style="font-feature-settings:'ss07' 1">a 4 g l 1 <span class="small">ss07 Single-storey a</span></span>
  <span style="font-feature-settings:'cv04' 1">a 4 g l 1 <span class="small">cv04 Geometric u</span></span>
  <span style="font-feature-settings:'tnum' 1">1111 9999 <span class="small">tnum</span></span>
</div>

<script>
  const slider = document.getElementById('wght');
  const out = document.getElementById('wout');
  slider.addEventListener('input', () => {
    document.documentElement.style.setProperty('--w', slider.value);
    out.textContent = slider.value;
  });
</script>
</body>
</html>
"""
    with open(os.path.join(DIST, "specimen.html"), "w", encoding="utf-8") as fh:
        fh.write(html)


def main():
    t0 = time.time()
    os.makedirs(DIST, exist_ok=True)
    log("loading", SRC)
    f = TTFont(SRC)
    finalize(f)
    ttf = os.path.join(DIST, "ArkoterySans-VF.ttf")
    f.save(ttf)
    log(f"wrote {ttf} ({os.path.getsize(ttf)/1e6:.2f} MB)")
    w = TTFont(ttf)
    w.flavor = "woff2"
    woff = os.path.join(DIST, "ArkoterySans-VF.woff2")
    w.save(woff)
    log(f"wrote {woff} ({os.path.getsize(woff)/1e6:.2f} MB) in {time.time()-t0:.1f}s")
    if "--skip-statics" not in sys.argv:
        ts = time.time()
        build_statics(ttf)
        write_static_css()
        log(f"wrote static fonts and static/fonts.css in {time.time()-ts:.1f}s")
    write_ofl()
    fontlog(f)
    write_css()
    write_readme(len(f.getGlyphOrder()))
    write_specimen()
    log("wrote OFL.txt, FONTLOG.txt, fonts.css, README.md, specimen.html")


if __name__ == "__main__":
    main()

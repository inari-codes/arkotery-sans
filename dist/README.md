# Arkotery Sans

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
- **Glyphs:** 12844 (12,663 base glyphs minus 4 removed base-logo glyphs, plus 185 additions)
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
body {
  font-family: "Arkotery Sans", system-ui, sans-serif;
  font-weight: 400; /* any value from 100 to 900 */
}
```

## Using the static fonts

The nine static weights live in `static/`. Install the TTFs you need, or use the static web
stylesheet instead of the variable one (use one or the other, not both for the same family):

```css
@import url("static/fonts.css");
body {
  font-family: "Arkotery Sans", system-ui, sans-serif;
  font-weight: 400; /* 100, 200, ... 900 */
}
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
Authors. Modifications copyright 2027 The Arkotery Sans Project Authors.

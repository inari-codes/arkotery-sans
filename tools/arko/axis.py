"""Weight-axis rework: 400-1000 base  ->  100-900 Arkotery Sans, default 400.

Mapping of user weights
-----------------------
new 400..900  <->  old 400..1000 (linear), new 900 <-> old 1000 (base's ExtraBlack becomes Black)
new 100..400  <->  linear extrapolation below old 400, so new 100 is an extrapolated thin
                   master at old-axis normalised -0.4 (0.4 of the way from old 400 toward 0).

Consequences for gvar
---------------------
* existing positive tuples: normalised peak/start/end n -> min(1.0, 1.2*n)   (0.5833 -> 0.7, 1 -> 1)
* a new negative tuple (-1, -1, 0) per glyph carries (thin - regular), where `thin` is the
  extrapolated static master from `thin_path`.  At new weight w <= 400 the scalar is
  (w-400)/300 so weight 100 evaluates to `thin` and intermediate weights interpolate linearly.
"""
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._f_v_a_r import Axis, NamedInstance
from fontTools.otlLib.builder import buildStatTable

from . import naming

NEW_MIN, NEW_DEF, NEW_MAX = 100.0, 400.0, 900.0
OLD_MIN, OLD_DEF, OLD_MAX = 400.0, 400.0, 1000.0


def _pos_map(n):
    return min(1.0, 1.2 * n)


def _map_tuple_axes(axes):
    out = {}
    for tag, (a, p, e) in axes.items():
        if tag == "wght":
            out[tag] = tuple(_pos_map(v) if v > 0 else v for v in (a, p, e))
        else:
            out[tag] = (a, p, e)
    return out


def remap_axes(font, thin_path, log=print):
    gvar = font["gvar"]
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    order = font.getGlyphOrder()

    # make sure every entry is decompiled before we touch anything
    gv = gvar.variations
    for gn in list(gv.keys()):
        _ = gv[gn]

    thin = None
    if thin_path is not None:
        from fontTools.ttLib import TTFont
        thin = TTFont(thin_path)
        assert not ("gvar" in thin), "thin master must be static"

    axis_tags = [a.axisTag for a in font["fvar"].axes]
    assert axis_tags == ["wght"], axis_tags

    n_new_tuples = 0
    n_remapped = 0
    for gn in order:
        tvs = gv.get(gn, [])
        new_tvs = []
        for tv in tvs:
            mapped = _map_tuple_axes(tv.axes)
            if mapped != tv.axes:
                tv.axes = mapped
                n_remapped += 1
            new_tvs.append(tv)
        if thin is not None:
            c_base, _ = glyf._getCoordinatesAndControls(gn, hmtx)
            c_thin, _ = thin["glyf"]._getCoordinatesAndControls(gn, thin["hmtx"])
            if c_base is not None and c_thin is not None and len(c_base) == len(c_thin):
                deltas = [(int(t[0] - b[0]), int(t[1] - b[1])) for t, b in zip(c_thin, c_base)]
                if any(d != (0, 0) for d in deltas):
                    new_tvs.insert(0, TupleVariation({"wght": (-1.0, -1.0, 0.0)}, deltas))
                    n_new_tuples += 1
        if new_tvs:
            gv[gn] = new_tvs
    log(f"gvar: remapped {n_remapped} positive tuples; added {n_new_tuples} negative (thin) tuples")

    # ---- fvar axis & instances ---------------------------------------------------------------
    fvar = font["fvar"]
    ax = fvar.axes[0]
    ax.axisTag, ax.minValue, ax.defaultValue, ax.maxValue = "wght", NEW_MIN, NEW_DEF, NEW_MAX
    ax.axisNameID = 256  # "Weight"
    style_ids = naming.add_style_name_records(font)
    fvar.instances = []
    for (w, style, sub_id, ps_id) in style_ids:
        inst = NamedInstance()
        inst.subfamilyNameID = sub_id
        inst.postscriptNameID = ps_id
        inst.flags = 0
        inst.coordinates = {"wght": float(w)}
        fvar.instances.append(inst)

    # ---- STAT ---------------------------------------------------------------------------------
    values = []
    for w, style in naming.STYLES:
        v = {"value": float(w), "name": style, "flags": 2 if w == 400 else 0}
        values.append(v)
    axes = [{
        "tag": "wght",
        "name": "Weight",
        "ordering": 0,
        "values": values,
    }]
    buildStatTable(font, axes, elidedFallbackName=2, windowsNames=True, macNames=False)

    font["OS/2"].usWeightClass = 400
    log(f"fvar: wght {NEW_MIN:g}..{NEW_MAX:g} default {NEW_DEF:g}; {len(fvar.instances)} named instances; STAT rebuilt")
    return font

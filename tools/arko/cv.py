"""Character-variant rework for Arkotery Sans (applied to the Wanted Sans VF).

User request
------------
* The DEFAULT shapes become the double-storey 'a' (base's cv03 alternate) and the
  closed '4' (base's cv10 alternate).
* The roles of the two character-variant features are switched:
      cv10 -> "Double-storey a"   (was cv03)
      cv03 -> "Closed 4"          (was cv10)
* The base's cv04 ("Geometric u") is left alone.
* Old defaults stay reachable: ss07 becomes "Single-storey a"; a new cv23 "Open 4"
  brings back the old open 4.

How
---
The base names the default shapes `a` / `four` (in cmap); the alternates are
`a.cv03` / `four.cv10`.  We keep cmap untouched and swap the *glyph data*
(outline, metrics, gvar deltas) between every (default, alternate) pair.  The
same involution `f` is applied to GPOS/GDEF glyph references so kerning and mark
anchors follow the shapes they belong to.  Composite glyphs need their component
references remapped through `f` as well, otherwise e.g. `four.tf` would point at
the wrong shape after the swap.
"""
from copy import deepcopy

from fontTools.ttLib.tables import otTables as ot


# --------------------------------------------------------------------------- #
# generic helpers
# --------------------------------------------------------------------------- #
def _feature_record(gsub, tag):
    for i, fr in enumerate(gsub.FeatureList.FeatureRecord):
        if fr.FeatureTag == tag:
            return i, fr
    raise KeyError(tag)


def _lookup_owner(gsub):
    owner = {}
    for fr in gsub.FeatureList.FeatureRecord:
        for li in fr.Feature.LookupListIndex:
            owner.setdefault(li, []).append(fr.FeatureTag)
    return owner


def _single_maps(gsub, li):
    out = {}
    for st in gsub.LookupList.Lookup[li].SubTable:
        m = getattr(st, "mapping", None)
        if isinstance(m, dict):
            out.update(m)
    return out


def _set_single_mapping(lookup, mapping):
    """Make `lookup` a type-1 lookup with one Format-2 subtable containing mapping."""
    st = ot.SingleSubst()
    st.mapping = dict(sorted(mapping.items()))
    lookup.LookupType = 1
    lookup.SubTable = [st]
    lookup.SubTableCount = 1


def _drop_mapping_keys(gsub, li, drop):
    n = 0
    for st in gsub.LookupList.Lookup[li].SubTable:
        m = getattr(st, "mapping", None)
        if isinstance(m, dict):
            for k in list(m):
                if k in drop:
                    del m[k]
                    n += 1
    return n


def _rename_strings(obj, rename, seen=None):
    """Recursively apply `rename` to every glyph-name string in a fontTools ot table."""
    if seen is None:
        seen = set()
    if isinstance(obj, str):
        return rename.get(obj, obj)
    if isinstance(obj, (int, float, bool, bytes, type(None))):
        return obj
    if id(obj) in seen:
        return obj
    if isinstance(obj, list):
        seen.add(id(obj))
        for i, v in enumerate(obj):
            obj[i] = _rename_strings(v, rename, seen)
        return obj
    if isinstance(obj, tuple):
        return tuple(_rename_strings(v, rename, seen) for v in obj)
    if isinstance(obj, dict):
        seen.add(id(obj))
        items = [(_rename_strings(k, rename, seen), _rename_strings(v, rename, seen))
                 for k, v in obj.items()]
        obj.clear()
        obj.update(items)
        return obj
    if hasattr(obj, "__dict__"):
        seen.add(id(obj))
        for k, v in list(obj.__dict__.items()):
            setattr(obj, k, _rename_strings(v, rename, seen))
        return obj
    return obj


def _fix_gpos_order(font, log=print):
    """Renaming glyphs inside GPOS can unsort Coverage tables.  Re-sort every Coverage together
    with its parallel array (and warn if anything is left out of order)."""
    from fontTools.ttLib.tables import otTables as ot

    gid = {n: i for i, n in enumerate(font.getGlyphOrder())}

    def sort_cov(cov):
        glyphs = getattr(cov, "glyphs", None)
        if glyphs is not None:
            cov.glyphs = sorted(glyphs, key=gid.__getitem__)

    def fix_pair(cov, items):
        record_attr = None
        # items is a list of records parallel to cov.glyphs
        order = sorted(range(len(cov.glyphs)), key=lambda i: gid[cov.glyphs[i]])
        if any(gid[cov.glyphs[i]] > gid[cov.glyphs[i + 1]] for i in range(len(cov.glyphs) - 1)):
            cov.glyphs = [cov.glyphs[i] for i in order]
            new_items = [items[i] for i in order]
            items[:] = new_items
            return True
        return False

    nfixed = 0
    for lk in font["GPOS"].table.LookupList.Lookup:
        for st in lk.SubTable:
            tname = type(st).__name__
            if tname == "MarkBasePos":
                if fix_pair(st.MarkCoverage, st.MarkArray.MarkRecord):
                    nfixed += 1
                if fix_pair(st.BaseCoverage, st.BaseArray.BaseRecord):
                    nfixed += 1
            elif tname == "MarkLigPos":
                if fix_pair(st.MarkCoverage, st.MarkArray.MarkRecord):
                    nfixed += 1
                if fix_pair(st.LigatureCoverage, st.LigatureArray.LigatureAttach):
                    nfixed += 1
                # component records inside each LigatureAttach are indexed by component, not coverage
            elif tname == "MarkMarkPos":
                if fix_pair(st.Mark1Coverage, st.Mark1Array.MarkRecord):
                    nfixed += 1
                if fix_pair(st.Mark2Coverage, st.Mark2Array.Mark2Record):
                    nfixed += 1
            elif tname == "PairPos":
                if getattr(st, "Format", None) == 1:
                    if fix_pair(st.Coverage, st.PairSet):
                        nfixed += 1
                    # the second glyphs of every pair set are sorted by glyph id too
                    for ps in st.PairSet:
                        recs = ps.PairValueRecord
                        gs = [r.SecondGlyph for r in recs]
                        if any(gid[gs[i]] > gid[gs[i + 1]] for i in range(len(gs) - 1)):
                            recs.sort(key=lambda r: gid[r.SecondGlyph])
                            nfixed += 1
                else:
                    before = list(st.Coverage.glyphs)
                    sort_cov(st.Coverage)
                    nfixed += int(before != st.Coverage.glyphs)
            elif tname == "SinglePos":
                before = list(st.Coverage.glyphs)
                sort_cov(st.Coverage)
                if before != st.Coverage.glyphs:
                    # Value may be parallel (list) or shared; a single Value applies to all glyphs
                    if isinstance(getattr(st, "Value", None), list):
                        order = sorted(range(len(before)), key=lambda i: gid[before[i]])
                        st.Value = [st.Value[i] for i in order]
                        st.ValueCount = len(st.Value)
                    nfixed += 1
            else:
                # contextual formats: independent coverages only
                for attr in list(vars(st).keys()):
                    v = getattr(st, attr)
                    if isinstance(v, ot.Coverage):
                        before = list(v.glyphs)
                        sort_cov(v)
                        nfixed += int(before != v.glyphs)
                    elif attr.endswith("Coverage") and isinstance(v, list):
                        for c in v:
                            if isinstance(c, ot.Coverage):
                                before = list(c.glyphs)
                                sort_cov(c)
                                nfixed += int(before != c.glyphs)
    log(f"GPOS: re-sorted {nfixed} coverage tables")


def _set_name_all(name_table, name_id, value):
    from fontTools.ttLib.tables._n_a_m_e import NameRecord
    recs = [r for r in name_table.names if r.nameID == name_id]
    if not recs:
        rec = NameRecord()
        rec.nameID = name_id
        rec.platformID, rec.platEncID, rec.langID = 3, 1, 0x409
        name_table.names.append(rec)
        recs = [rec]
    for r in recs:
        try:
            r.string = value.encode("utf-16-be") if r.platformID == 3 else value.encode("latin-1")
        except Exception:
            r.string = value


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def apply_cv_changes(font, log=print):
    gsub = font["GSUB"].table
    owner = _lookup_owner(gsub)

    i_cv03, rec_cv03 = _feature_record(gsub, "cv03")
    i_cv10, rec_cv10 = _feature_record(gsub, "cv10")
    _, rec_ss02 = _feature_record(gsub, "ss02")
    _, rec_ss06 = _feature_record(gsub, "ss06")
    i_ss07, rec_ss07 = _feature_record(gsub, "ss07")

    li_a = rec_cv03.Feature.LookupListIndex[0]   # old cv03: base a -> double-storey a.cv03
    li_4 = rec_cv10.Feature.LookupListIndex[0]   # old cv10: base four -> closed four.cv10
    assert owner[li_a] == ["cv03"], owner[li_a]
    assert owner[li_4] == ["cv10"], owner[li_4]

    a_map = _single_maps(gsub, li_a)
    f_map = _single_maps(gsub, li_4)
    a_pairs = list(a_map.items())       # (default_name, alternate_name)
    f_pairs = list(f_map.items())
    a_sources = [k for k, _ in a_pairs]
    f_sources = [k for k, _ in f_pairs]
    log(f"a family: {len(a_pairs)} pairs; four family: {len(f_pairs)} pairs")

    # ---- 1. swap glyph data (outline/metrics/gvar) between default and alternate -------------
    glyf, hmtx, gvar = font["glyf"], font["hmtx"], font["gvar"]
    glyphs = glyf.glyphs
    metrics = hmtx.metrics
    variants = gvar.variations
    # decompile every gvar entry while glyf still holds the original point counts
    for k in list(variants.keys()):
        _ = variants[k]
    rename = {}
    for x, y in a_pairs + f_pairs:
        assert x in glyphs and y in glyphs, (x, y)
        glyphs[x], glyphs[y] = glyphs[y], glyphs[x]
        metrics[x], metrics[y] = metrics[y], metrics[x]
        if x in variants or y in variants:
            variants[x], variants[y] = list(variants.get(y, [])), list(variants.get(x, []))
        rename[x] = y
        rename[y] = x
    swapped = set(rename)

    # composites: component references must follow the shape, not the name
    for name in swapped:
        g = glyphs[name]
        if g.isComposite():
            for c in g.components:
                c.glyphName = rename.get(c.glyphName, c.glyphName)
    font["maxp"].recalc(font) if hasattr(font["maxp"], "recalc") else None

    # ---- 2. GPOS / GDEF: references follow the shape ------------------------------------------
    _rename_strings(font["GPOS"].table, rename)
    _rename_strings(font["GDEF"].table, rename)
    _fix_gpos_order(font, log=log)

    # ---- 3. GSUB ------------------------------------------------------------------------------
    L = gsub.LookupList.Lookup

    # cv03 (now "Closed 4"): open forms (named *.cv10 after the swap) -> closed defaults
    _set_single_mapping(L[li_a], {y: x for x, y in f_pairs})
    # cv04 "Geometric u" stays as it is.
    # cv10 (now "Double-storey a"): single-storey forms (named *.cv03 after the swap) -> double
    _set_single_mapping(L[li_4], {y: x for x, y in a_pairs})

    # FeatureParam label IDs and names.
    #   cv03 UI label -> "Closed 4"      (name 288)
    #   cv10 UI label -> "Double-storey a" (name 295)
    #   ss07 UI label -> "Single-storey a" (name 276)
    names = font["name"]
    _set_name_all(names, 288, "Closed 4")          # UI label referenced by feature cv03
    _set_name_all(names, 295, "Double-storey a")   # UI label referenced by feature cv10
    _set_name_all(names, 276, "Single-storey a")   # UI label referenced by feature ss07

    # ss07 keeps its lookup (old default -> old cv03 alternate, which now means double -> single).

    # ss06 "High legibility": drop a-family entries (double-storey a is the default now).
    n_ss06 = _drop_mapping_keys(gsub, rec_ss06.Feature.LookupListIndex[0], set(a_sources))
    # ss02 "Common numerics": drop four-family entries (closed 4 is the default now).
    n_ss02 = _drop_mapping_keys(gsub, rec_ss02.Feature.LookupListIndex[0], set(f_sources))
    log(f"ss06: dropped {n_ss06} a entries; ss02: dropped {n_ss02} four entries (now default shapes)")

    # ---- 4. new cv23 "Open 4" (brings back the old open 4 as a variant) ------------------------
    new_li = len(L)
    lk = ot.Lookup()
    lk.LookupType = 1
    lk.LookupFlag = 0
    _set_single_mapping(lk, {x: y for x, y in f_pairs})
    L.append(lk)

    if not any(fr.FeatureTag == "cv23" for fr in gsub.FeatureList.FeatureRecord):
        _set_name_all(names, 308, "Open 4")
        rec = ot.FeatureRecord()
        rec.FeatureTag = "cv23"
        feat = ot.Feature()
        feat.FeatureParams = ot.FeatureParamsCharacterVariants()
        feat.FeatureParams.Format = 0
        feat.FeatureParams.FeatUILabelNameID = 308
        feat.FeatureParams.FeatUITooltipTextNameID = 0
        feat.FeatureParams.SampleTextNameID = 0
        feat.FeatureParams.NumNamedParameters = 0
        feat.FeatureParams.FirstParamUILabelNameID = 0
        feat.FeatureParams.CharCount = 0
        feat.FeatureParams.Character = []
        feat.LookupListIndex = [new_li]
        feat.LookupCount = 1
        rec.Feature = feat
        feats = gsub.FeatureList.FeatureRecord
        # insert alphabetically (cv23 goes after cv22)
        pos = len(feats)
        for i, fr in enumerate(feats):
            if fr.FeatureTag > "cv23":
                pos = i
                break
        feats.insert(pos, rec)
        gsub.FeatureList.FeatureCount = len(feats)
        # remap every LangSys feature index because indices shifted by one
        for sr in gsub.ScriptList.ScriptRecord:
            langs = [sr.Script.DefaultLangSys] + [r.LangSys for r in sr.Script.LangSysRecord]
            for ls in langs:
                if ls is None:
                    continue
                idx = []
                for fi in ls.FeatureIndex:
                    if fi >= pos:
                        fi += 1
                    idx.append(fi)
                if pos not in idx:
                    idx.append(pos)
                ls.FeatureIndex = sorted(idx)
                ls.FeatureCount = len(ls.FeatureIndex)
        # feature index of the existing base feature is 46 (rlig); adding cv23 at pos 28
        # moved it to 47.  FeatureVariations (the base's weight-dependent Q/cent/dollar
        # alternates) still points at the old index and must follow the shift too.
        fv = getattr(gsub, "FeatureVariations", None)
        if fv is not None and getattr(fv, "FeatureVariationRecord", None):
            for vr in fv.FeatureVariationRecord:
                fts = getattr(vr, "FeatureTableSubstitution", None)
                if fts is None:
                    continue
                for sr in fts.SubstitutionRecord:
                    if sr.FeatureIndex >= pos:
                        sr.FeatureIndex += 1
        # the cv03/cv10 record objects moved?  their FeatureRecord objects are still in `feats`,
        # only their positions changed; lookups are referenced by index so nothing else to do.
        log(f"added feature cv23 'Open 4' at feature index {pos} using lookup {new_li}")

    # make sure every LangSys that knows cv03 also knows cv23 (done above)
    return {"a_pairs": a_pairs, "f_pairs": f_pairs}

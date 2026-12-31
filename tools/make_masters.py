"""Create the two static reference masters used while building new glyphs.

build/base_thin.ttf  : base extrapolated to new wght=100 (old normalised -0.4)
build/base_1000.ttf  : base instantiated at old wght=1000 (= new wght 900, the Black master)

Run from project root:  python tools/make_masters.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.varLib import instancer
from fontTools.varLib.iup import iup_delta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "base", "WantedSansVariable.ttf")
BUILD = os.path.join(ROOT, "build")


def scalar_negative(tv, n):
    """Linear extrapolation below the axis used by the Thin master.

    Only tuples whose region starts at the default (lower == 0, e.g. the main (0,1,1)
    master and the (0,0.583,1) tent) are extrapolated; tuples that start above the default
    (e.g. the (0.583,1,1) ramp) contribute 0 below 400.
    """
    lower, peak, upper = tv.axes["wght"]
    if peak == 0:
        return 0.0
    if n < 0:
        return n / peak if (lower == 0 and peak > 0) else 0.0
    if n == peak:
        return 1.0
    if n < lower or n > upper:
        return 0.0
    if n < peak:
        return (n - lower) / (peak - lower)
    return (upper - n) / (upper - peak)


def make_thin(out, target_old_n=-0.4):
    font = TTFont(BASE)
    glyf, hmtx, gvar = font["glyf"], font["hmtx"], font["gvar"]
    for gn in font.getGlyphOrder():
        coords, controls = glyf._getCoordinatesAndControls(gn, hmtx)
        if coords is None:
            continue
        tvars = gvar.variations.get(gn, [])
        if not tvars:
            continue
        ctrl = controls
        end_pts = (ctrl.endPts if ctrl.numberOfContours >= 1
                   else list(range(len(coords))))
        x = [float(c[0]) for c in coords]
        y = [float(c[1]) for c in coords]
        for tv in tvars:
            sc = scalar_negative(tv, target_old_n)
            if sc == 0:
                continue
            # gvar tuples store only the touched points; the rest are reconstructed by
            # IUP against the default outline.  Skipping None here (as an earlier version
            # did) leaves untouched points at the default, which extrapolates stems
            # asymmetrically and breaks stroke weight below 400.
            deltas = tv.coordinates
            if None in deltas:
                deltas = iup_delta(deltas, coords, end_pts)
            for i, d in enumerate(deltas):
                if d is None:
                    continue
                x[i] += sc * d[0]
                y[i] += sc * d[1]
        new = GlyphCoordinates([(round(a), round(b)) for a, b in zip(x, y)])
        glyf._setCoordinates(gn, new, hmtx)
    for t in ("gvar", "fvar", "STAT", "HVAR", "MVAR"):
        if t in font:
            del font[t]
    font["OS/2"].usWeightClass = 100
    font.save(out)


def make_black(out):
    f = TTFont(BASE)
    g = instancer.instantiateVariableFont(f, {"wght": 1000}, inplace=False,
                                          updateFontNames=False, optimize=False)
    g.save(out)


if __name__ == "__main__":
    os.makedirs(BUILD, exist_ok=True)
    if "--thin" in sys.argv or len(sys.argv) == 1:
        make_thin(os.path.join(BUILD, "base_thin.ttf"))
    if "--black" in sys.argv or len(sys.argv) == 1:
        make_black(os.path.join(BUILD, "base_1000.ttf"))
    print("masters written to", BUILD)

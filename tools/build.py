"""Build Arkotery Sans variable font from the OFL Wanted Sans variable base.

Usage:  python tools/build.py [--reuse-core]
        python tools/build.py --no-additions
Outputs: build/ArkoterySans-VF.ttf (working VF).  dist/ files are produced by package.py.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))

from fontTools.ttLib import TTFont

from arko import axis, cv, naming

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "base", "WantedSansVariable.ttf")
THIN = os.path.join(ROOT, "build", "base_thin.ttf")   # extrapolated static master
WORK = os.path.join(ROOT, "build")
CORE = os.path.join(WORK, "core.ttf")
PAIRS = os.path.join(WORK, "core_pairs.json")


def log(*a):
    print("[build]", *a, flush=True)


def build_core():
    f = TTFont(BASE)
    naming.vf_names(f)
    log("names set")
    axis.remap_axes(f, THIN if os.path.exists(THIN) else None, log=log)
    log("axes remapped")
    res = cv.apply_cv_changes(f, log=log)
    log("cv features applied")
    return f, res


def _pairs(res):
    return list(res["a_pairs"]) + list(res["f_pairs"])


def main():
    t0 = time.time()
    os.makedirs(WORK, exist_ok=True)
    # Reference masters are generated locally and are excluded from version control.
    from make_masters import make_thin, make_black
    if not os.path.exists(THIN):
        log("generating thin reference master")
        make_thin(THIN)
    black = os.path.join(WORK, "base_1000.ttf")
    if "--no-additions" not in sys.argv and not os.path.exists(black):
        log("generating black reference master")
        make_black(black)
    reuse = "--reuse-core" in sys.argv
    if reuse and os.path.exists(CORE) and os.path.exists(PAIRS):
        f = TTFont(CORE)
        pairs = [tuple(p) for p in json.load(open(PAIRS))]
        log("reusing cached core")
    else:
        f, res = build_core()
        pairs = _pairs(res)
        f.save(CORE)
        json.dump(pairs, open(PAIRS, "w"))
        log(f"core saved ({len(pairs)} swap pairs) in {time.time()-t0:.1f}s")
    if "--no-additions" not in sys.argv:
        from arko import additions
        additions.add_all(f, BASE, os.path.join(WORK, "base_1000.ttf"), swap_pairs=pairs, log=log,
                          base_thin_path=THIN if os.path.exists(THIN) else None)
    out = os.path.join(WORK, "ArkoterySans-VF.ttf")
    f.save(out)
    log(f"saved {out} in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()

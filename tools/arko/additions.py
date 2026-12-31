"""Adds the Arkotery extensions (Cyrillic, Vietnamese, currency) to the swapped/remapped VF."""
import os

from .skeleton import Adder


def add_all(font, base_path, base1000_path, swap_pairs=(), log=print, base_thin_path=None):
    adder = Adder(font, base1000_path, log=log, base_thin_path=base_thin_path)
    rename = {}
    for x, y in swap_pairs:
        rename[x] = y
        rename[y] = x
    adder.set_swap_map(rename)

    from . import cyrillic
    cyrillic.add_cyrillic(adder)

    # optional modules (present once written)
    try:
        from . import vietnamese
        vietnamese.add_vietnamese(adder)
    except ImportError:
        pass
    try:
        from . import currency
        currency.add_currency(adder)
    except ImportError:
        pass

    adder.finish()
    vietnamese.extend_mark_positioning(font)
    return adder

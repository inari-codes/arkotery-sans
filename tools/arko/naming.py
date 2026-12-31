"""Name-table, licence and metadata handling for Arkotery Sans.

Rules (OFL + project decisions):
* keep the original copyright line, add our own line, never claim the base's name;
* no trademark record (the base has a "Wanted ... is a trademark of ..." name record 7);
* OFL notice in name IDs 13/14, licence URL too;
* remove every other occurrence of the base font name from name records.
"""
from fontTools.ttLib.tables._n_a_m_e import NameRecord

FAMILY = "Arkotery Sans"
PS_FAMILY = "ArkoterySans"
VENDOR = "ARKO"
VERSION = "1.000"

COPYRIGHT = (
    "Copyright 2024 The Wanted Sans Project Authors (https://github.com/wanteddev/wanted-sans)\n"
    "Copyright 2026 The Arkotery Sans Project Authors"
)
LICENSE_DESC = (
    "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
    "This license is available with a FAQ at: https://openfontlicense.org"
)
LICENSE_URL = "https://openfontlicense.org"
DESIGNER = (
    "Original design by Kil Hyung-jin and Kang Hanbin, Wanted Lab, Inc; "
    "Hangeul from Source Han Sans by Jang Soo-young and Kang Joo-yeon, Sandoll Communications; "
    "extended (Cyrillic, Vietnamese, currency, weight range and alternate defaults) for Arkotery Sans"
)
MANUFACTURER = "The Arkotery Sans Project Authors"

# style list for the weight axis
STYLES = [
    (100, "Thin"),
    (200, "ExtraLight"),
    (300, "Light"),
    (400, "Regular"),
    (500, "Medium"),
    (600, "SemiBold"),
    (700, "Bold"),
    (800, "ExtraBold"),
    (900, "Black"),
]

# name IDs used by this project for fvar instances / style names
STYLE_NAME_BASE = 320          # 320..329 subfamily/style names
PS_NAME_BASE = 330             # 330..339 postscript names


def encode(platformID, value):
    if platformID == 3 or platformID == 0:
        return value.encode("utf-16-be")
    return value.encode("latin-1", errors="replace")


def set_name(font, name_id, value, platforms=((3, 1, 0x409),)):
    """Replace all records for name_id with a single record per listed platform (or update existing)."""
    name = font["name"]
    existing = [r for r in name.names if r.nameID == name_id]
    if existing:
        # update every existing record in place, keep its platform
        for r in existing:
            r.string = encode(r.platformID, value)
    else:
        for pid, eid, lid in platforms:
            rec = NameRecord()
            rec.nameID = name_id
            rec.platformID, rec.platEncID, rec.langID = pid, eid, lid
            rec.string = encode(pid, value)
            name.names.append(rec)


def remove_name(font, name_id):
    name = font["name"]
    name.names = [r for r in name.names if r.nameID != name_id]


def set_names(font, *, subfamily="Regular", ps_name=None, typographic_family=FAMILY,
              typographic_subfamily="Regular", full_name=None, is_vf=True, version=VERSION,
              legacy_family=None, legacy_subfamily=None):
    """Rewrites the naming records for the variable font or a static instance."""
    name = font["name"]
    if ps_name is None:
        ps_name = f"{PS_FAMILY}-{subfamily.replace(' ', '')}"
    legacy_family = legacy_family or typographic_family
    legacy_subfamily = legacy_subfamily or subfamily

    # Drop base-specific records we do not want to carry over.
    for nid in (7, 10, 12, 18, 19, 20, 21, 22, 23, 24):
        remove_name(font, nid)

    set_name(font, 0, COPYRIGHT)
    set_name(font, 1, legacy_family)
    set_name(font, 2, legacy_subfamily)
    set_name(font, 3, f"{version};{VENDOR};{ps_name}")
    set_name(font, 4, full_name or f"{typographic_family} {subfamily}")
    set_name(font, 5, f"Version {version};{VENDOR};{ps_name}")
    set_name(font, 6, ps_name)
    set_name(font, 8, MANUFACTURER)
    set_name(font, 9, DESIGNER)
    remove_name(font, 11)
    set_name(font, 13, LICENSE_DESC)
    set_name(font, 14, LICENSE_URL)
    set_name(font, 16, typographic_family)
    set_name(font, 17, typographic_subfamily)
    set_name(font, 25, ps_name.split("-")[0])

    # Remove any remaining name that mentions the base family outside copyright/design credit.
    clean = []
    for r in name.names:
        if r.nameID not in (0, 9):
            try:
                s = r.toUnicode()
            except Exception:
                s = ""
            if any(tok in s for tok in ("Wanted", "WANTED", "WNTD")):
                continue
        clean.append(r)
    name.names = clean


def vf_names(font):
    set_names(font, subfamily="Regular", ps_name=f"{PS_FAMILY}-Regular",
              typographic_family=FAMILY, typographic_subfamily="Regular",
              full_name=f"{FAMILY} Regular", is_vf=True)
    # typographic family / full name for variable fonts: keep family simple
    set_name(font, 4, f"{FAMILY} Regular")


def set_static_names(font, weight, style):
    """Name and style-bit a static instance following the RIBBI model.

    Regular (400) and Bold (700) use the plain legacy family 'Arkotery Sans';
    every other weight gets its own legacy family ('Arkotery Sans Thin', etc.)
    while the typographic family (ID 16) stays 'Arkotery Sans' with the weight
    name as ID 17.  This keeps all nine instances grouped in modern apps and in
    the classic Regular/Bold menu groups.
    """
    is_bold = style == "Bold"
    is_plain = style in ("Regular", "Bold")
    legacy_family = FAMILY if is_plain else f"{FAMILY} {style}"
    legacy_subfamily = "Bold" if is_bold else "Regular"
    ps_name = f"{PS_FAMILY}-{style}"
    set_names(font, subfamily=legacy_subfamily, ps_name=ps_name,
              typographic_family=FAMILY, typographic_subfamily=style,
              full_name=f"{FAMILY} {style}", is_vf=False,
              legacy_family=legacy_family, legacy_subfamily=legacy_subfamily)
    font["OS/2"].usWeightClass = weight
    # fsSelection: clear italic/oblique, bold and regular bits, then set RIBBI bit.
    fs = font["OS/2"].fsSelection
    fs &= ~((1 << 0) | (1 << 5) | (1 << 6) | (1 << 9))
    fs |= (1 << 5) if is_bold else (1 << 6)
    font["OS/2"].fsSelection = fs
    # head.macStyle: only bold and italic bits; weight name lives in the name table.
    mac = font["head"].macStyle
    mac &= ~0x3
    if is_bold:
        mac |= 0x1
    font["head"].macStyle = mac


def add_style_name_records(font):
    """Creates the name records used by the fvar instances; returns list of (weight, subfamily, subID, psID)."""
    out = []
    for i, (w, style) in enumerate(STYLES):
        sub_id = STYLE_NAME_BASE + i
        ps_id = PS_NAME_BASE + i
        set_name(font, sub_id, style)
        set_name(font, ps_id, f"{PS_FAMILY}-{style}")
        out.append((w, style, sub_id, ps_id))
    return out

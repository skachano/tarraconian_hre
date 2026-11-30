"""9th-12th century Wave 5 Historical Phonology Decoders for South Asia:
  - Indo-Aryan (Sanskrit, Pali, Prakrit/Apabhramsa & Early NIA:
    san, pli, pra, hin, ben, snd, raj, mar, guj, pan, ori, asm, sin, nep, div, kas)
  - Dravidian (Old/Medieval Kannada, Tamil, Telugu, Malayalam:
    kan, tam, tel, mal)
"""

from __future__ import annotations

import re

from .common import (
    SHARED_NON_NATIVE_TOKENS,
    cap_match,
    dispatch_phrase,
    split_glued_tarr_suffix,
)

INDIC_ISOS: set[str] = {
    "san", "pli", "pra", "hin", "ben", "snd", "raj", "mar",
    "guj", "pan", "ori", "asm", "sin", "nep", "div", "kas",
}
DRAVIDIAN_ISOS: set[str] = {"kan", "tam", "tel", "mal"}

_INDIC_EXEMPT: set[str] = SHARED_NON_NATIVE_TOKENS | {
    "sindh", "sri", "schri", "malayu", "dholka", "kolî", "koli",
    "nalsarovar", "andhre", "pinakini", "thar", "bôlân", "bolan",
    "padmâ", "padma", "dâmôdare", "damodara", "sâmbhare", "sambhara",
    "tungabhadre", "tungabhadra",
}

_INDIC_DIACRITICS: dict[str, str] = {
    "ā": "â", "Ā": "Â",
    "ē": "ê", "Ē": "Ê",
    "ī": "î", "Ī": "Î",
    "ō": "ô", "Ō": "Ô",
    "ū": "û", "Ū": "Û",
    "ś": "sch", "Ś": "Sch",
    "ṣ": "sch", "Ṣ": "Sch",
    "ṭ": "t", "Ṭ": "T",
    "ḍ": "d", "Ḍ": "D",
    "ṇ": "n", "Ṇ": "N",
    "ñ": "nj", "Ñ": "Nj",
    "ṃ": "m", "Ṃ": "M",
    "ṁ": "m", "Ṁ": "M",
    "ḥ": "h", "Ḥ": "H",
    "ẏ": "j", "Ẏ": "J",
    "ḷ": "l", "Ḷ": "L",
}


def _apply_indic_diacritics(s: str) -> str:
    # Handle velar nasal ṅ before g/k without creating double-g/k (Gaṅgā -> Gangâ, not Ganggâ)
    s = re.sub(r"ṅ(?=[gGkK])", "n", s)
    s = s.replace("ṅ", "ng").replace("Ṅ", "Ng")
    # Vocalic ṛ/ṝ: word-initial or between consonants -> ri; post-vocalic NIA flap -> r
    s = re.sub(r"(?<=[aeiouāēīōūâêîôûAEIOUĀĒĪŌŪÂÊÎÔÛ])[ṛṝ]", "r", s)
    s = s.replace("ṛ", "ri").replace("Ṛ", "Ri").replace("ṝ", "rî").replace("Ṝ", "Rî")
    # Palatal nasal ñ before c/ch/j -> n (e.g. Pāñcāla -> Pântschâla, not Pânjtschâla)
    s = re.sub(r"ñ(?=[cCjJ])", "n", s)
    return "".join(_INDIC_DIACRITICS.get(c, c) for c in s)


def adapt_indic_word(token: str) -> str | None:
    """
    Decode Sanskrit / Prakrit / Early NIA (12th-century) IAST & Romanized stems
    into Tarraconian Chancellery phonology:
      - IAST c / ch / cch -> tsch (palatal affricate [tʃ], eliminating bare c & cts)
      - ś / ṣ / sh -> sch; j -> dsch (while Bengali ẏ [j] stays j)
      - ṅg/ṅk -> ng/nk (avoiding Ganggâ); ñc/ñj -> ntsch/ndsch
      - macrons -> circumflex
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _INDIC_EXEMPT:
        return None

    s = _apply_indic_diacritics(base)
    # Palatal affricates: cch / chh / ch / bare IAST c -> tsch (never touch sch or existing tsch)
    s = re.sub(r"(?:chchh?|cchh?)", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])chh?", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])c(?![hkHK])", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    # Sibilants & voiced palatal affricate
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"(?<!dsch)(?<!d)j(?![âêîôûa])", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    # Also convert initial/intervocalic Indic j (excluding Bengali ẏ already converted to j)
    if "ẏ" not in base.lower():
        s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    # Clean accidental double-t in ttsch
    s = re.sub(r"(?:tschtsch|ttsch)", "tsch", s, flags=re.I)

    if s == base:
        return None
    return s + suf


def adapt_dravidian_word(token: str) -> str | None:
    """
    Decode Old/Medieval Dravidian (Tamil, Kannada, Telugu, Malayalam) stems:
      - Tamil/Malayalam retroflex approximant zh / ḻ [ɻ] -> l (never Slavic dsch!)
      - IAST c / ch / cch -> tsch; ś / ṣ / sh -> sch; j -> dsch
      - macrons & retroflex dots normalized cleanly
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _INDIC_EXEMPT:
        return None

    s = base
    # Dravidian retroflex approximant zh / ḻ -> l (BEFORE any generic z/sh rules)
    s = s.replace("ḻ", "l").replace("Ḻ", "L")
    s = re.sub(r"zh", lambda m: cap_match(m.group(0), "l"), s, flags=re.I)
    s = _apply_indic_diacritics(s)
    s = re.sub(r"(?:chchh?|cchh?)", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])chh?", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])c(?![hkHK])", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = re.sub(r"(?:tschtsch|ttsch)", "tsch", s, flags=re.I)

    if s == base:
        return None
    return s + suf


def adapt_indic_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_indic_word)


def adapt_dravidian_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_dravidian_word)

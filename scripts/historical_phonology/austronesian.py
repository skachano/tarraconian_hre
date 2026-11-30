"""9th-12th century Wave 5 Historical Phonology Decoders for Austronesian:
  - Old Malay / Javanese / Sundanese / Acehnese / Banjarese / Bugis / Cham
    (msa, jav, sun, bjn, ace, ban, bug, mak, cjm, map)
  - Philippine Austronesian (tgl, ceb, war)
"""

from __future__ import annotations

import re

from .common import (
    SHARED_NON_NATIVE_TOKENS,
    cap_match,
    dispatch_phrase,
    split_glued_tarr_suffix,
)

MALAYIC_NUSANTARA_ISOS: set[str] = {
    "msa", "kaw", "jav", "sun", "min", "bjn", "ace", "ban", "bug", "mak", "cjm", "map",
}
PHILIPPINE_ISOS: set[str] = {"tgl", "ceb", "war"}
AUSTRONESIAN_ISOS: set[str] = MALAYIC_NUSANTARA_ISOS | PHILIPPINE_ISOS

_AUSTRO_EXEMPT: set[str] = SHARED_NON_NATIVE_TOKENS | {
    "duncan", "flores", "baschi", "hinako", "bugis", "malayu",
    "sunda", "kalapa", "segara", "bali", "tetun", "sibuyan", "balintang",
    "mainit", "dabaw",
}

_AUSTRO_DIACRITICS: dict[str, str] = {
    "è": "e", "È": "E",
    "é": "ê", "É": "Ê",
    "ā": "â", "Ā": "Â",
    "ī": "î", "Ī": "Î",
    "ū": "û", "Ū": "Û",
    "ō": "ô", "Ō": "Ô",
}


def adapt_malayic_word(token: str) -> str | None:
    """
    Decode Old Malay / Javanese / Sundanese / Acehnese / Nusantara stems into
    12th-century Austronesian -> Tarraconian phonology:
      - Bare Malayic/Sundanese/Javanese c = [tʃ] -> tsch (Ciremai -> Tschiremai,
        Bacan -> Batschan, Acèh -> Atscheh, Kerinci -> Kerintschi)
      - j -> dsch (before ny -> nj); ny -> nj; sy / sh -> sch; kh -> ch; ch -> tsch
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _AUSTRO_EXEMPT:
        return None

    s = "".join(_AUSTRO_DIACRITICS.get(c, c) for c in base)
    # Historical Dutch-era spellings if present (dj -> dsch, tj -> tsch)
    s = re.sub(r"dj", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = re.sub(r"tj", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    # j -> dsch BEFORE ny -> nj so Banyak -> Banjak, not Bandschak
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = re.sub(r"ny", lambda m: cap_match(m.group(0), "nj"), s, flags=re.I)
    s = re.sub(r"(?:sy|(?<!c)sh)", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"kh", lambda m: cap_match(m.group(0), "ch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])ch", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    # Bare Malayic/Sundanese/Javanese c [tʃ] -> tsch
    s = re.sub(r"(?<![stST])c(?![hkHK])", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"tschtsch|ttsch", "tsch", s, flags=re.I)

    if s == base:
        return None
    return s + suf


def adapt_philippine_word(token: str) -> str | None:
    """
    Decode Philippine Austronesian (Tagalog / Cebuano / Waray) stems:
      - Spanish-orthography c before a/o/u -> k; qu -> k; ch -> tsch; j -> dsch; ny -> nj; sh -> sch
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _AUSTRO_EXEMPT:
        return None

    s = "".join(_AUSTRO_DIACRITICS.get(c, c) for c in base)
    s = re.sub(r"qu(?=[eiEI])", lambda m: cap_match(m.group(0), "k"), s, flags=re.I)
    s = re.sub(r"dj", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = re.sub(r"ny|ñ", lambda m: cap_match(m.group(0), "nj"), s, flags=re.I)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])ch", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])c(?=[aouAOU])", lambda m: cap_match(m.group(0), "k"), s, flags=re.I)

    if s == base:
        return None
    return s + suf


def adapt_malayic_to_tarraconian(stem: str) -> tuple[str, bool]:
    # Strip Sundanese hydronym headword "Walungan " before decoding (e.g. Walungan Cisadane -> Tschisadane)
    cleaned = re.sub(r"^Walungan\s+", "", stem, flags=re.I)
    out, changed = dispatch_phrase(cleaned, adapt_malayic_word)
    return out, (changed or cleaned != stem)


def adapt_philippine_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_philippine_word)

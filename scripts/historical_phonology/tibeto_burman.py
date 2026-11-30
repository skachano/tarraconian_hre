"""9th-12th century Wave 5 Historical Phonology Decoders for Tibeto-Burman:
  - Early Classical / Old Tibetan (bod, otb, lbj)
  - Pagan-Era Old Burmese & Tibeto-Burman (mya, sit)
"""

from __future__ import annotations

import re

from .common import (
    SHARED_NON_NATIVE_TOKENS,
    cap_match,
    dispatch_phrase,
    split_glued_tarr_suffix,
)

TIBETIC_ISOS: set[str] = {"bod", "otb", "lbj"}
BURMIC_ISOS: set[str] = {"mya", "obr", "sit"}

_TIBETIC_EXEMPT: set[str] = SHARED_NON_NATIVE_TOKENS | {
    "dangs", "ra", "ma", "pham", "yu", "tscho", "yar", "lung", "zang", "po",
    "tsang", "lhachang", "niantschînglhachang", "lho", "bumthang", "thang",
    "lha", "seng", "ge", "gangs", "ti", "se", "powo", "schiaojangtong",
    "yaluzangbudschiâng", "njantempel", "tôrnflôz",
}

_BURMIC_EXEMPT: set[str] = SHARED_NON_NATIVE_TOKENS | {
    "halin", "sangu", "kabaw", "lemro", "sittaung", "bilauktaung",
    "taping", "uyu", "gyaing", "pyu", "pao", "bama", "sweli",
}

# Curated Pagan-era (11th-12th c.) Old Burmese forms reversing 18th-20th c.
# r->y, s->th, and modern SLORC/English-style orthographies
_OLD_BURMESE_CURATED: dict[str, str] = {
    "ayeyarwady": "Irâwatî",
    "irrawaddy": "Irâwatî",
    "rakhine": "Rachaing",
    "tanintharyi": "Tanangsarî",
    "thanlwin": "Salwîn",
    "bago": "Paykô",
    "jinghpaw": "Dschingpaw",
    "dschinghpaw": "Dschingpaw",
    "myitwakyunpaw": "Mritwakjunpaw",
}


def adapt_tibetic_word(token: str) -> str | None:
    """
    Decode 12th-century Tibetan (bod/otb/lbj) transliterations into
    Tarraconian Chancellery phonology while preserving established Tibetan
    aspirate/lateral spellings (lh, th, ph):
      - sh / zh -> sch; ch (non-sch/tsch) -> tsch; ny -> nj; kh -> ch; j -> dsch
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _TIBETIC_EXEMPT:
        return None

    # Recurse cleanly on hyphenated Tibetan compounds (e.g. Gya-Sher-Brum, Nyan-Chen)
    if "-" in base and not base.startswith("-") and not base.endswith("-"):
        parts = base.split("-")
        out_parts = []
        changed = False
        for part in parts:
            res = adapt_tibetic_word(part)
            if res is not None:
                out_parts.append(res)
                changed = True
            else:
                out_parts.append(part)
        if not changed:
            return None
        return "-".join(out_parts) + suf

    s = base
    s = re.sub(r"zh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])ch", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = re.sub(r"ny", lambda m: cap_match(m.group(0), "nj"), s, flags=re.I)
    s = re.sub(r"kh", lambda m: cap_match(m.group(0), "ch"), s, flags=re.I)
    s = re.sub(r"tschtsch|ttsch", "tsch", s, flags=re.I)

    if s == base:
        return None
    return s + suf


def adapt_burmic_word(token: str) -> str | None:
    """
    Decode modern Burmese / Tibeto-Burman (mya/sit) stems into Pagan-era
    12th-century Old Burmese -> Tarraconian phonology:
      - Curated 12c Old Burmese forms (Ayeyarwady -> Irâwatî, Rakhine -> Rachaing,
        Tanintharyi -> Tanangsarî, Thanlwin -> Salwîn, Bago -> Paykô)
      - Modern Burmese aspirated digraph hp -> p; sh -> sch; ch -> tsch; kh -> ch; j -> dsch
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _BURMIC_EXEMPT:
        return None

    if low in _OLD_BURMESE_CURATED:
        return cap_match(base, _OLD_BURMESE_CURATED[low]) + suf

    s = base
    # Burmese aspirated stop spellings (hp -> p, ht -> t, hk -> ch)
    s = re.sub(r"hp", lambda m: cap_match(m.group(0), "p"), s, flags=re.I)
    s = re.sub(r"hk", lambda m: cap_match(m.group(0), "ch"), s, flags=re.I)
    s = re.sub(r"kh", lambda m: cap_match(m.group(0), "ch"), s, flags=re.I)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])ch", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = re.sub(r"tschtsch|ttsch", "tsch", s, flags=re.I)

    if s == base:
        return None
    return s + suf


def adapt_tibetic_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_tibetic_word)


def adapt_burmic_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_burmic_word)


def is_tibetic_stem(rec: dict) -> bool:
    """True when ISO is Tibetic and stem is not a Pinyin/already-adapted exonym."""
    if (rec.get("selected_iso") or "") not in TIBETIC_ISOS:
        return False
    stem = (rec.get("clean_source_stem") or "").strip()
    if stem.lower().startswith("xiao ") or stem == "Ma-Pham-Yu-Tscho":
        return False
    return True

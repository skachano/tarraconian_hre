"""9th-12th century Wave 5 Historical Phonology Decoders for Mainland Southeast Asia:
  - Early Southwestern Tai & Shan (tai, shn)
  - Angkorian Old Khmer & Old Mon (khm, mnw)
"""

from __future__ import annotations

import re

from .common import (
    SHARED_NON_NATIVE_TOKENS,
    cap_match,
    dispatch_phrase,
    split_glued_tarr_suffix,
)

TAI_ISOS: set[str] = {"tai", "shn"}
MON_KHMER_ISOS: set[str] = {"khm", "okz", "mnw"}
MAINLAND_SEA_ISOS: set[str] = TAI_ISOS | MON_KHMER_ISOS

_MSEA_EXEMPT: set[str] = SHARED_NON_NATIVE_TOKENS | {
    "chorat", "khorat", "angkawîe", "angka", "yonaka", "annam",
    "mekong", "ping", "yom", "sap", "kampong", "som", "mongkol", "borey",
    "bolaven", "damrei", "hariharalaya", "naravaranagara", "tanaosri",
    "prasat", "chouay", "khouay", "muttame", "muttama",
}

_MSEA_CURATED: dict[str, str] = {
    # Modern "Thai" -> 12th-century Early Tai ethnonym "Tai"
    "thai": "Tai",
    # Modern Khmer "Kampuchea" -> Angkorian Old Khmer / Sanskrit "Kambudscha"
    "kampuchea": "Kambudscha",
    # Modern Khmer "Phnom" -> Old Khmer "Penom"
    "phnom": "Penom",
    # Modern Thai/Khmer aspirated stops & vowels
    "phraya": "Praya",
    "sankamphaeng": "Sankampäng",
}


def adapt_tai_word(token: str) -> str | None:
    """
    Decode modern Thai/Shan RTGS Romanization into 12th-century Early Tai ->
    Tarraconian Chancellery phonology:
      - Thai -> Tai; aspirated RTGS ph -> p, th -> t, kh -> ch; ch -> tsch; ae -> ä; j -> dsch
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _MSEA_EXEMPT:
        return None
    if low in _MSEA_CURATED:
        return cap_match(base, _MSEA_CURATED[low]) + suf

    s = base
    s = re.sub(r"ph", lambda m: cap_match(m.group(0), "p"), s, flags=re.I)
    s = re.sub(r"th", lambda m: cap_match(m.group(0), "t"), s, flags=re.I)
    s = re.sub(r"khw", lambda m: cap_match(m.group(0), "kw"), s, flags=re.I)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])ch", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"kh", lambda m: cap_match(m.group(0), "ch"), s, flags=re.I)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = re.sub(r"ae", lambda m: cap_match(m.group(0), "ä"), s, flags=re.I)
    s = re.sub(r"tschtsch|ttsch", "tsch", s, flags=re.I)

    if s == base:
        return None
    return s + suf


def adapt_mon_khmer_word(token: str) -> str | None:
    """
    Decode Khmer / Mon Romanizations into Angkorian-era 12th-century Mon-Khmer
    -> Tarraconian Chancellery phonology:
      - Kampuchea -> Kambudscha; Phnom -> Penom
      - Aspirated ph -> p, th -> t, kh -> ch; ch / bare Indic-Mon c -> tsch; ae -> ä; j -> dsch
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _MSEA_EXEMPT:
        return None
    if low in _MSEA_CURATED:
        return cap_match(base, _MSEA_CURATED[low]) + suf

    s = base
    s = re.sub(r"\bphnom", lambda m: cap_match(m.group(0), "penom"), s, flags=re.I)
    s = re.sub(r"ph", lambda m: cap_match(m.group(0), "p"), s, flags=re.I)
    s = re.sub(r"th", lambda m: cap_match(m.group(0), "t"), s, flags=re.I)
    s = re.sub(r"khw", lambda m: cap_match(m.group(0), "kw"), s, flags=re.I)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])ch", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"kh", lambda m: cap_match(m.group(0), "ch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])c(?![hkHK])", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = re.sub(r"ae", lambda m: cap_match(m.group(0), "ä"), s, flags=re.I)
    s = re.sub(r"tschtsch|ttsch", "tsch", s, flags=re.I)

    if s == base:
        return None
    return s + suf


def adapt_tai_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_tai_word)


def adapt_mon_khmer_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_mon_khmer_word)

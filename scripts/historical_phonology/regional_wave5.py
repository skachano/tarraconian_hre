"""9th-12th century Wave 5 Historical Phonology Decoders for Remaining Regional Families:
  - Middle Mongolian & Tungusic (mon, bua, gld, evn, juc, niv)
  - Uralic / Finnic / Sámi / Ob-Ugric (fin, est, smi, sme, kca, mns, udm, vep, krl, urj, sms)
  - Baltic, Caucasus (Armenian/Georgian), Basque & Albanian (hye, xcl, kat, lit, lav, prg, bat, eus, sqi)
  - Sub-Saharan West, Central & East African (yor, mnk, hau, aka, swa, bam, mos, snk, wol, kau, ...)
"""

from __future__ import annotations

import re

from .common import (
    SHARED_NON_NATIVE_TOKENS,
    cap_match,
    dispatch_phrase,
    split_glued_tarr_suffix,
)

MONGOLIC_TUNGUSIC_ISOS: set[str] = {"mon", "xng", "bua", "gld", "evn", "juc", "niv"}
URALIC_FINNIC_ISOS: set[str] = {
    "fin", "est", "smi", "sme", "kca", "mns", "udm", "vep", "krl", "urj", "sms",
}
CAUCASUS_ISOS: set[str] = {"hye", "xcl", "kat"}
BALTIC_BALKAN_ISOS: set[str] = {"lit", "lav", "prg", "bat", "eus", "sqi"}
BALTIC_CAUCASUS_BALKAN_ISOS: set[str] = CAUCASUS_ISOS | BALTIC_BALKAN_ISOS
AFRICAN_ISOS: set[str] = {
    "yor", "mnk", "hau", "aka", "swa", "bam", "mos", "snk", "wol", "kau",
    "sus", "bba", "ibo", "ewe", "fon", "ful", "any", "klu", "bin", "zag",
    "bci", "ssa", "grb", "kpe", "kno", "dyo", "son", "bnt", "nic", "ses",
}

_REGIONAL_EXEMPT: set[str] = SHARED_NON_NATIVE_TOKENS | {
    "pandivere", "okadon", "benin", "buba", "densu", "karakoro",
    "kolinbinê", "mandingues", "lacahêmê", "zanzibar", "oduduwa",
    "inzi", "sankarani", "innîdî", "seeburg", "as", "jaca", "jake",
    "agadir", "birni", "madinat", "karewîe", "demir", "jidschou", "mtskheta", "novgorod",
}

_DOUBLE_VOWEL_RE = re.compile(r"(aa|ee|ii|oo|uu|Aa|Ee|Ii|Oo|Uu)")
_DOUBLE_VOWEL_SUB: dict[str, str] = {
    "aa": "â", "Aa": "Â",
    "ee": "ê", "Ee": "Ê",
    "ii": "î", "Ii": "Î",
    "oo": "ô", "Oo": "Ô",
    "uu": "û", "Uu": "Û",
}

_REGIONAL_DIACRITICS: dict[str, str] = {
    "ā": "â", "Ā": "Â",
    "ē": "ê", "Ē": "Ê",
    "ī": "î", "Ī": "Î",
    "ō": "ô", "Ō": "Ô",
    "ū": "û", "Ū": "Û",
    "á": "â", "Á": "Â",
    "é": "ê", "É": "Ê",
    "í": "î", "Í": "Î",
    "ó": "ô", "Ó": "Ô",
    "ú": "û", "Ú": "Û",
    "å": "ô", "Å": "Ô",
    "ė": "ê", "Ė": "Ê",
    "š": "sch", "Š": "Sch",
    "ž": "sch", "Ž": "Sch",
    "č": "tsch", "Č": "Tsch",
    "ç": "tsch", "Ç": "Tsch",
    "đ": "d", "Đ": "D",
    "ŧ": "t", "Ŧ": "T",
    "ŋ": "ng", "Ŋ": "Ng",
    "ɲ": "nj", "Ɲ": "Nj",
    "ɔ": "o", "Ɔ": "O",
    "ɛ": "e", "Ɛ": "E",
    "ɗ": "d", "Ɗ": "D",
    "ɓ": "b", "Ɓ": "B",
    "į": "i", "Į": "I",
    "ų": "u", "Ų": "U",
    "ą": "a", "Ą": "A",
    "ę": "e", "Ę": "E",
    "ë": "e", "Ë": "E",
    "ò": "o", "Ò": "O",
    "à": "a", "À": "A",
    "è": "e", "È": "E",
    "ì": "i", "Ì": "I",
    "ù": "u", "Ù": "U",
    "ẹ": "e", "Ẹ": "E",
    "ọ": "o", "Ọ": "O",
    "ṣ": "sch", "Ṣ": "Sch",
}


def _collapse_long_vowels(s: str) -> str:
    s = _DOUBLE_VOWEL_RE.sub(lambda m: _DOUBLE_VOWEL_SUB[m.group(0)], s)
    s = re.sub(r"âa|aâ", "â", s)
    s = re.sub(r"êe|eê", "ê", s)
    s = re.sub(r"îi|iî", "î", s)
    s = re.sub(r"ôo|oô", "ô", s)
    s = re.sub(r"ûu|uû", "û", s)
    return s


def _apply_diacritics(s: str) -> str:
    return "".join(_REGIONAL_DIACRITICS.get(c, c) for c in s)


def adapt_mongolic_tungusic_word(token: str) -> str | None:
    """Decode Middle Mongolian / Tungusic stems (kh->ch, sh->sch, ch->tsch, q->k, j->dsch, long vowels)."""
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    if base.lower() in _REGIONAL_EXEMPT:
        return None

    s = _apply_diacritics(base)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])ch", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"kh", lambda m: cap_match(m.group(0), "ch"), s, flags=re.I)
    s = re.sub(r"gh", lambda m: cap_match(m.group(0), "g"), s, flags=re.I)
    s = re.sub(r"q", lambda m: cap_match(m.group(0), "k"), s, flags=re.I)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = _collapse_long_vowels(s)
    s = re.sub(r"tschtsch|ttsch", "tsch", s, flags=re.I)

    if s == base:
        return None
    return s + suf


def adapt_uralic_finnic_word(token: str) -> str | None:
    """
    Decode Uralic / Finnic / Sámi / Ob-Ugric stems:
      - Preserve palatal approximant j = [j] (never English/Arabic dsch!)
      - š/ž/sh -> sch; č/ch -> tsch; kh -> ch; å -> ô; double vowels -> circumflex
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    if base.lower() in _REGIONAL_EXEMPT:
        return None

    s = re.sub(r"['’]", "", base)
    s = _apply_diacritics(s)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])ch", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"kh", lambda m: cap_match(m.group(0), "ch"), s, flags=re.I)
    s = _collapse_long_vowels(s)
    s = re.sub(r"tschtsch|ttsch", "tsch", s, flags=re.I)

    if s == base:
        return None
    return s + suf


def adapt_caucasus_word(token: str) -> str | None:
    """Decode Armenian / Georgian stems (gh->g, kh->ch, ch->tsch, sh->sch, j->dsch)."""
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    if base.lower() in _REGIONAL_EXEMPT:
        return None

    s = _apply_diacritics(base)
    s = re.sub(r"zh|(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"chkh", lambda m: cap_match(m.group(0), "tschk"), s, flags=re.I)
    s = re.sub(r"(?<![stST])ch", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"kh", lambda m: cap_match(m.group(0), "ch"), s, flags=re.I)
    s = re.sub(r"gh", lambda m: cap_match(m.group(0), "g"), s, flags=re.I)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = re.sub(r"(?<=[a-zA-Zâêîôûäöü])ts(?!ch)", "tz", s, flags=re.I)
    s = re.sub(r"tschtsch|ttsch", "tsch", s, flags=re.I)

    if s == base:
        return None
    return s + suf


def adapt_baltic_caucasus_word(token: str) -> str | None:
    """Decode Baltic, Basque & Albanian stems (v->w, š/ž->sch, č/ç/tx->tsch, xh->dsch; j stays j)."""
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    if base.lower() in _REGIONAL_EXEMPT:
        return None

    s = _apply_diacritics(base)
    s = re.sub(r"xh", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = re.sub(r"zh|(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"tx", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])ch", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"v", lambda m: cap_match(m.group(0), "w"), s, flags=re.I)
    # Baltic -ckas / -skas (< East Slavic -tsk / -sk, where Baltic c = [ts]) -> -tzich
    s = re.sub(r"[cs]kas$", "tzich", s, flags=re.I)
    s = re.sub(r"tschtsch|ttsch", "tsch", s, flags=re.I)

    if s == base:
        return None
    return s + suf


def adapt_african_word(token: str) -> str | None:
    """
    Decode West/Central/East African stems into Tarraconian phonology:
      - Normalize IPA/tone diacritics (ɔ->o, ɛ->e, ɗ->d, ɓ->b, ŋ->ng, ṣ->sch)
      - j -> dsch (before ny -> nj); sh -> sch; ch -> tsch; kh -> ch; long vowels -> circumflex
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    if base.lower() in _REGIONAL_EXEMPT:
        return None

    s = re.sub(r"['’`]", "", base)
    s = _apply_diacritics(s)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = re.sub(r"ny", lambda m: cap_match(m.group(0), "nj"), s, flags=re.I)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"(?<![stST])ch", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"kh", lambda m: cap_match(m.group(0), "ch"), s, flags=re.I)
    s = re.sub(r"gh", lambda m: cap_match(m.group(0), "g"), s, flags=re.I)
    s = re.sub(r"q", lambda m: cap_match(m.group(0), "k"), s, flags=re.I)
    s = _collapse_long_vowels(s)
    s = re.sub(r"tschtsch|ttsch", "tsch", s, flags=re.I)

    if s == base:
        return None
    return s + suf


def adapt_mongolic_tungusic_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_mongolic_tungusic_word)


def adapt_uralic_finnic_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_uralic_finnic_word)


def adapt_caucasus_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_caucasus_word)


def adapt_baltic_caucasus_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_baltic_caucasus_word)


def adapt_african_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_african_word)

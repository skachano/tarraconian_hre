"""9th-12th century Wave 5 Historical Phonology Decoders for Afroasiatic:
  - Medieval / Andalusi & Maghrebi Arabic & Syriac (ara, syc)
  - Medieval Amazigh / Berber (ber, tzm, shi, kab)
  - Ethiopic / Ge'ez & Tigrinya (gez, tir)
  - Horn of Africa Cushitic (Somali som, Oromo orm, Afar aar, Beja bej)
"""

from __future__ import annotations

import re

from .common import (
    SHARED_NON_NATIVE_TOKENS,
    cap_match,
    dispatch_phrase,
    split_glued_tarr_suffix,
)

ARABIC_ISOS: set[str] = {"ara", "syc"}
BERBER_ISOS: set[str] = {"ber", "tzm", "shi", "kab"}
ETHIOPIC_ISOS: set[str] = {"gez", "tir"}
SOMALI_ISOS: set[str] = {"som"}
OROMO_ISOS: set[str] = {"orm"}
CUSHITIC_ISOS: set[str] = {"som", "orm", "aar", "bej"}

_AFRO_EXEMPT: set[str] = SHARED_NON_NATIVE_TOKENS | {
    "antequera", "guadalquivir", "guadalete", "guadiana", "guadalajara",
    "al", "el", "ul", "bin", "ibn", "abu", "umm", "ras", "dar",
    "madinat", "qasr", "hisn", "jabal", "wadi", "bahr", "nahr",
    "schatt", "agadir", "birni", "kale", "guban", "sus", "tansift",
    "barbaren", "ozecar", "marija", "amûr", "amur", "adscher",
}

_MACRON_TO_CIRC: dict[str, str] = {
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
}

_SEMITIC_DIACRITIC_MAP: dict[str, str] = {
    **_MACRON_TO_CIRC,
    "ḥ": "h", "Ḥ": "H",
    "ḫ": "ch", "Ḫ": "Ch",
    "ġ": "g", "Ġ": "G",
    "ḍ": "d", "Ḍ": "D",
    "ṭ": "t", "Ṭ": "T",
    "ţ": "t", "Ţ": "T",
    "ṣ": "s", "Ṣ": "S",
    "ẓ": "z", "Ẓ": "Z",
    "ḏ": "d", "Ḏ": "D",
    "ṯ": "t", "Ṯ": "T",
    "š": "sch", "Š": "Sch",
    "č": "tsch", "Č": "Tsch",
    "ž": "sch", "Ž": "Sch",
    "ñ": "nj", "Ñ": "Nj",
    "ğ": "g", "Ğ": "G",
}

_DOUBLE_VOWEL_RE = re.compile(r"(aa|ee|ii|oo|uu|Aa|Ee|Ii|Oo|Uu)")
_DOUBLE_VOWEL_SUB: dict[str, str] = {
    "aa": "â", "Aa": "Â",
    "ee": "ê", "Ee": "Ê",
    "ii": "î", "Ii": "Î",
    "oo": "ô", "Oo": "Ô",
    "uu": "û", "Uu": "Û",
}


def _apply_semitic_diacritics(s: str) -> str:
    return "".join(_SEMITIC_DIACRITIC_MAP.get(c, c) for c in s)


def _collapse_double_vowels(s: str) -> str:
    s = _DOUBLE_VOWEL_RE.sub(lambda m: _DOUBLE_VOWEL_SUB[m.group(0)], s)
    # Prevent doubled circumflex+plain vowel artifacts like âa -> â
    s = re.sub(r"âa|aâ", "â", s)
    s = re.sub(r"êe|eê", "ê", s)
    s = re.sub(r"îi|iî", "î", s)
    s = re.sub(r"ôo|oô", "ô", s)
    s = re.sub(r"ûu|uû", "û", s)
    return s


def _strip_ayn_hamza(s: str) -> str:
    return re.sub(r"[ʿʾʻʼ'’`]", "", s)


def adapt_arabic_word(token: str) -> str | None:
    """
    Decode 12th-century Andalusi/Mediterranean Arabic transliterations into
    Tarraconian Chancellery phonology:
      - q -> k (uvular stop, never Latin qu)
      - kh / ḫ -> ch; gh / ġ -> g; sh / š -> sch; dh / ḏ -> d; th / ṯ -> t
      - j -> dsch (voiced postalveolar affricate [dʒ])
      - strip ʿayn/hamza marks; collapse macrons & double vowels to circumflex
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _AFRO_EXEMPT:
        return None
    # Preserve hyphenated al-/ar-/as-/at-/ad-/az-/an-/ash- prefixes cleanly by recursing on parts
    if "-" in base and not base.startswith("-") and not base.endswith("-"):
        parts = base.split("-")
        out_parts = []
        changed = False
        for idx, part in enumerate(parts):
            pl = part.lower()
            if idx == 0 and pl in {"al", "el", "ar", "as", "at", "ad", "az", "an", "ash", "ath"}:
                if pl == "ash":
                    out_parts.append(cap_match(part, "asch"))
                    changed = True
                elif pl == "ath":
                    out_parts.append(cap_match(part, "at"))
                    changed = True
                else:
                    out_parts.append(part)
                continue
            res = adapt_arabic_word(part)
            if res is not None:
                out_parts.append(res)
                changed = True
            else:
                out_parts.append(part)
        if not changed:
            return None
        return "-".join(out_parts) + suf

    s = _strip_ayn_hamza(base)
    s = _apply_semitic_diacritics(s)
    # Digraphs (ordered longest/most specific first)
    s = re.sub(r"kh", lambda m: cap_match(m.group(0), "ch"), s, flags=re.I)
    s = re.sub(r"gh", lambda m: cap_match(m.group(0), "g"), s, flags=re.I)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"dh", lambda m: cap_match(m.group(0), "d"), s, flags=re.I)
    s = re.sub(r"th", lambda m: cap_match(m.group(0), "t"), s, flags=re.I)
    # Uvular q -> k (avoid double-k if already kk, and collapse qq -> kk)
    s = re.sub(r"qq", lambda m: cap_match(m.group(0), "kk"), s, flags=re.I)
    s = re.sub(r"q", lambda m: cap_match(m.group(0), "k"), s, flags=re.I)
    # Arabic jim [dʒ] -> dsch (avoid double dsch if already dsch)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = _collapse_double_vowels(s)

    if s == base:
        return None
    return s + suf


def adapt_berber_word(token: str) -> str | None:
    """
    Decode 12th-century Amazigh / Berber stems into Tarraconian phonology:
      - gh / ġ -> g; kh / ḫ -> ch; sh / š -> sch; th / ṯ -> t; dh / ḏ -> d
      - q -> k; j -> dsch (Maghrebi postalveolar); strip ʿayn/hamza; macrons -> circumflex
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _AFRO_EXEMPT:
        return None
    s = _strip_ayn_hamza(base)
    s = _apply_semitic_diacritics(s)
    s = re.sub(r"kh", lambda m: cap_match(m.group(0), "ch"), s, flags=re.I)
    s = re.sub(r"gh", lambda m: cap_match(m.group(0), "g"), s, flags=re.I)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"dh", lambda m: cap_match(m.group(0), "d"), s, flags=re.I)
    s = re.sub(r"th", lambda m: cap_match(m.group(0), "t"), s, flags=re.I)
    s = re.sub(r"q", lambda m: cap_match(m.group(0), "k"), s, flags=re.I)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = _collapse_double_vowels(s)

    if s == base:
        return None
    return s + suf


def adapt_ethiopic_word(token: str) -> str | None:
    """
    Decode Ge'ez / Ethiopic (and Mode-A-normalized ex-Amharic) stems into
    12th-century Ethio-Semitic -> Tarraconian phonology.
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _AFRO_EXEMPT:
        return None
    s = _strip_ayn_hamza(base)
    s = _apply_semitic_diacritics(s)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"(?<![ts])ch", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"q", lambda m: cap_match(m.group(0), "k"), s, flags=re.I)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = _collapse_double_vowels(s)

    if s == base:
        return None
    return s + suf


def adapt_somali_word(token: str) -> str | None:
    """
    Decode 1972-orthography Somali stems into 12th-century Cushitic -> Tarraconian:
      - Somali c = voiced pharyngeal [ʕ] -> silent (dropped, e.g. Calmadow -> Almadow)
      - Somali x = voiceless pharyngeal [ħ] -> h (e.g. Dooxada -> Dôhada)
      - Somali dh = retroflex [ɖ] -> d; kh -> ch; sh -> sch; q -> k; j -> dsch
      - Somali double vowels aa/ee/ii/oo/uu -> â/ê/î/ô/û
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _AFRO_EXEMPT:
        return None
    s = _strip_ayn_hamza(base)
    s = _apply_semitic_diacritics(s)
    # Somali c [ʕ] (never touch ch/sch)
    if re.match(r"^[cC](?![hH])", s) and len(s) >= 3:
        was_upper = s[0].isupper()
        s = s[1:]
        if was_upper and s:
            s = s[0].upper() + s[1:]
    s = re.sub(r"(?<![sS])[cC](?![hH])", "", s)
    # Somali x [ħ] -> h
    s = re.sub(r"x", lambda m: cap_match(m.group(0), "h"), s, flags=re.I)
    s = re.sub(r"dh", lambda m: cap_match(m.group(0), "d"), s, flags=re.I)
    s = re.sub(r"kh", lambda m: cap_match(m.group(0), "ch"), s, flags=re.I)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"q", lambda m: cap_match(m.group(0), "k"), s, flags=re.I)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = _collapse_double_vowels(s)

    if s == base:
        return None
    return s + suf


def adapt_oromo_word(token: str) -> str | None:
    """
    Decode Qubee Oromo stems into 12th-century Cushitic -> Tarraconian:
      - Oromo x = ejective [tʼ] -> t (xx -> t, e.g. Inxooxxoo -> Intôtô)
      - Oromo c = ejective [tʃʼ] -> tsch (e.g. Cilaaloo -> Tschilâlô, Wancii -> Wantschî)
      - Oromo ch -> tsch; sh -> sch; dh -> d; ny -> nj; ph -> p; q -> k; j -> dsch
      - Oromo double vowels aa/ee/ii/oo/uu -> â/ê/î/ô/û
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _AFRO_EXEMPT:
        return None
    s = _strip_ayn_hamza(base)
    s = _apply_semitic_diacritics(s)
    # Oromo digraphs & ejectives
    s = re.sub(r"xx", lambda m: cap_match(m.group(0), "t"), s, flags=re.I)
    s = re.sub(r"x", lambda m: cap_match(m.group(0), "t"), s, flags=re.I)
    s = re.sub(r"ch", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"(?<![tsTS])c(?![hH])", lambda m: cap_match(m.group(0), "tsch"), s, flags=re.I)
    s = re.sub(r"dh", lambda m: cap_match(m.group(0), "d"), s, flags=re.I)
    s = re.sub(r"ny", lambda m: cap_match(m.group(0), "nj"), s, flags=re.I)
    s = re.sub(r"ph", lambda m: cap_match(m.group(0), "p"), s, flags=re.I)
    s = re.sub(r"qq", lambda m: cap_match(m.group(0), "kk"), s, flags=re.I)
    s = re.sub(r"q", lambda m: cap_match(m.group(0), "k"), s, flags=re.I)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = _collapse_double_vowels(s)

    if s == base:
        return None
    return s + suf


def adapt_cushitic_generic_word(token: str) -> str | None:
    """Decode Afar / Beja stems (double vowels, ʿayn/hamza, sh/q/j/dh)."""
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _AFRO_EXEMPT:
        return None
    s = _strip_ayn_hamza(base)
    s = _apply_semitic_diacritics(s)
    s = re.sub(r"dh", lambda m: cap_match(m.group(0), "d"), s, flags=re.I)
    s = re.sub(r"(?<!c)sh", lambda m: cap_match(m.group(0), "sch"), s, flags=re.I)
    s = re.sub(r"q", lambda m: cap_match(m.group(0), "k"), s, flags=re.I)
    s = re.sub(r"(?<!dsch)(?<!d)j", lambda m: cap_match(m.group(0), "dsch"), s, flags=re.I)
    s = _collapse_double_vowels(s)

    if s == base:
        return None
    return s + suf


def adapt_arabic_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_arabic_word)


def adapt_berber_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_berber_word)


def adapt_ethiopic_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_ethiopic_word)


def adapt_somali_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_somali_word)


def adapt_oromo_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_oromo_word)


def adapt_cushitic_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_cushitic_generic_word)

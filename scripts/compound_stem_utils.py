#!/usr/bin/env python3
"""
Shared multi-word stem reduction utilities for Stages 2, 3, 4, and 6 of the
Tarraconian Barony Naming Pipeline.

Enforces the Single-Stem Compounding Law: bound derivational suffixes
(`-burch`, `-stat`, `-tempel`, `-ostrog`, `-la`, etc.) may only attach to a
single phonological word (`" " not in stem`).
"""

from __future__ import annotations

import re
import unicodedata

# Trailing Arabic postnominal adjectives stripped BEFORE head generics so
# `Al-Irk al-Scharkî al-Kabîr` -> `Al-Irk` -> `Irk` and `al-Nîl al-Abyat` -> `Nîl`.
ARABIC_ADJ_TAIL = re.compile(
    r"\b(?:al-)?(?:"
    r"Kabir|Saghir|Sagir|Scharki|Sharki|Sharqi|Garbi|Gharbi|"
    r"Scharkiyya|Sharqiyya|Garbiyya|Gharbiyya|Abyat|Abyad|Azrak|Azraq|"
    r"Azam|Bahriyya|Dschunubiyya|Schamaliyya|Aswad|Ahmar|Kubra|Sughra"
    r")$",
    re.I,
)

# Unified diacritic-insensitive leading geographic/ethnolinguistic classifiers & articles.
EXPANDED_HEAD_PAT = re.compile(
    r"^(?:"
    r"(?:Northern|Southern|Eastern|Western)\s+border\s+of|"
    r"Gunung\s+Bukit|Doi\s+Luang|Doi\s+Phu|Phou\s+Luang|Phou\s+Khao|Mae\s+Nam|Lam\s+Nam|"
    r"Thi\s+Rap\s+Sung|Thio\s+Khao\s+Phu|Thio\s+Khao|Chuor\s+Phnom|Chhoung\s+Samut|"
    r"Al-Bahr\s+al-|Al-Sahra\s+al-|Al-Wahat\s+al-|Al-Rimal\s+al-|"
    r"Schatt\s+al-|Shatt\s+al-|Chott\s+al-|Hadabat\s+al-|Hawr\s+al-|"
    r"Jazirat\s+al-|Dschazirat\s+al-|Batn\s+al-|Kudyat\s+al-|Umm\s+al-|Ras\s+al-|"
    r"Milima\s+ya|Mfereji\s+wa|Monts\s+du|Monts\s+de|Plateau\s+de|Falaise\s+de|"
    r"Massif\s+des?|Mer\s+de|Golfu\s+de|Picos\s+de|Strasse\s+von|Ports?\s+de|Portz\s+de|Koad\s+ar|Koat\s+ar|"
    r"Kipot\s+ng|Golpo\s+ng|Gulpo\s+sa|Look\s+ng|Lawa\s+ng|Tangway\s+ng|Suba\s+sang|Suba\s+sa|Isla\s+sa|"
    r"Cnoic\s+na|Sliav\s+an|Sliabh\s+an|Slieve|Carrick|Monadh|Uisge|Bog\s+of|"
    r"Daryatsche-?ye|Daryatsche-?je|Daryacheh?-?ye|Kuhha-?ye|Kuhha-?je|Hamun-?e|Dasht-?e|Rud-?e|Kuh-?e|Koh-?e|"
    r"Nahr\s+al-|Nahr|Wadi|Bahr\s+al-|Bahr|Jabal|Jibal|Khalij|Munkhafad|"
    r"Qatorkuhi|Vodii|Puszcza|Fforest|Fadamar|"
    r"Laut|Dagat|Sungai|Bukit|Bukid|Bulkang|Gunung|Gunong|Pegunungan|Kepulauan|Semenanjung|"
    r"Danau|Selat|Pulau|Teluk|Tanjung|Kuala|Muara|Suku|Urang|Bundok|"
    r"Foho|Mota|Kali|Batang|Tasik|Tasich|Lanaw|Krueng|Segenting|Song|Nui|Ao|Prey|Daen|"
    r"Boeung|Stueng|Tonle|Mae|Nam|Doi|Phu|Khao|"
    r"Webi|Kogin|Mto|Odo|Laga|Ilog|Asif\s+n|Adrar\s+n|Idraren\s+n|Aglan\s+n|Tasili\s+n|Asif|Adrar|Muntii|Muntzii|"
    r"Shatt|Schatt|Chott|Hadabat|Hawr|Chawr|Khawr|Jazirat|Dschazirat|Juzur|Dschuzur|Batn|Kudyat|Ras|"
    r"Loch(?:\s+(?:na|an|a'))?|Glen|Strath|Port|Plain\s+of|Gulf\s+of|Bay\s+of|Bight\s+of|Strait\s+of|"
    r"Lake|Mount|Mountain|River|Island|Inner|"
    r"Ozero|Reka|Gora|Zaliv|Ostrov|"
    r"Rio(?:\s+Grande\s+de|\s+de(?:\s+(?:l[ao]s?|el))?)?|Lago|Monte|Sierra(?:\s+de(?:\s+(?:l[ao]s?|el))?)?|"
    r"Sliabh|Sliav|Cnoc|Bae|Sistema|Meseta|Urbs|Ri-o|"
    r"Omo|Clann|Ait|Bani|Skitike|Scythian|Magna|Grand|Grant|Hornja|Uttara|"
    r"Am|An|Y|Al|El|La|Le|Les|Des"
    r")\b",
    re.I,
)

# Unified diacritic-insensitive trailing geographic/administrative/ethnonym classifiers.
EXPANDED_TAIL_PAT = re.compile(
    r"\b(?:"
    r"people|tribe|group|river|lake|sea|mountain|mountains|range|hills|hill|plain|basin|valley|"
    r"gulf|bay|strait|island|islands|peninsula|channel|upland|uplands|lowland|lowlands|levels|"
    r"water|bight|commandery|prefecture|province|district|downs|delta|"
    r"vozvyshennost|wozwyschennost|vysochyna|khrebet|dolina|reka|bardzravandak|hegyseg|"
    r"srnkhala|schrngchala|kafetana\s+botawoc|kalquligi|"
    r"Gol|Nuruu|Nuru|Ula|Uul|Ul|Nuur|Nur|Kuh|Nadi|Yoma|Denu|Doab|Pahariya|"
    r"Taung|Tscho|Tsho|Take|Oypaty|Tizmisi|Eremos|Central|Prebetic|"
    r"Slovene|Slowene|Dschun|Jun|Dao|Dschimi|Jimi"
    r")$",
    re.I,
)

PREP_TAIL_PAT = re.compile(
    r"\s+(?:di|de|do|del|du|des|da|ad|at|von|am|im|an\s+der|no|na|ibn|bin)\s+.+$",
    re.I,
)

STOP_TOKENS = {
    "al", "el", "an", "am", "y", "n", "no", "de", "di", "do",
    "des", "du", "da", "von", "a", "i", "e", "ar", "na", "at", "ad",
}

HEAD_INITIAL_FAMILIES = {
    "arabic", "berber", "austronesian", "mon_khmer", "tai_hmong",
    "goidelic", "brythonic", "ibero_romance", "gallo_romance",
    "italo_romance", "occitano_catalan", "ethiopic_cushitic",
    "west_central_african", "east_bantu_swahili",
}

BOUND_TARR_SUFFIX_RE = re.compile(
    r"(?:burch|stat|stein|tempel|veste|meschit|kirchen|marct|ribât|"
    r"hâven|wîe|wart|march|zelle|flôz|wal|castel|klûse|vurt|"
    r"munde|palz|tôr)$",
    re.I,
)


def strip_diacritics(s: str) -> str:
    """Fold diacritics and Semitic/special letters to ASCII for classifier matching."""
    nfd = unicodedata.normalize("NFD", s)
    out = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    return (
        out.replace("ʾ", "")
        .replace("ʿ", "")
        .replace("’", "'")
        .replace("ł", "l")
        .replace("Ł", "L")
        .replace("đ", "d")
        .replace("Đ", "D")
        .replace("ß", "ss")
    )


def _alpha_len(s: str) -> int:
    return len(re.sub(r"[^A-Za-zÀ-ɏ]", "", s))


def match_prefix_diacritic_insensitive(s: str, pat: re.Pattern[str]) -> str | None:
    """Match a leading classifier on a diacritic-stripped mirror while slicing original tokens."""
    tokens = s.split()
    if len(tokens) < 2:
        return None
    norm = " ".join(strip_diacritics(t) for t in tokens)
    m = pat.match(norm)
    if not m:
        return None
    matched_words = len(m.group(0).strip().split())
    rest = " ".join(tokens[matched_words:]).strip()
    # Guard against exposing illicit word-initial nasal+obstruent clusters (e.g. 'Asif n Nfis' -> 'Nfis')
    if _alpha_len(rest) >= 3 and not re.match(r"^(?:nf|ng|mb|nd|nk|nt|nz|mp|mg|mv|ml|mr|mn)", strip_diacritics(rest), re.I):
        return rest
    return None


def match_suffix_diacritic_insensitive(s: str, pat: re.Pattern[str]) -> str | None:
    """Match a trailing classifier on a diacritic-stripped mirror while slicing original tokens."""
    tokens = s.split()
    if len(tokens) < 2:
        return None
    norm = " ".join(strip_diacritics(t) for t in tokens)
    m = pat.search(norm)
    if not m:
        return None
    matched_words = len(m.group(0).strip().split())
    rest = " ".join(tokens[:-matched_words]).strip(" -")
    if _alpha_len(rest) >= 3:
        return rest
    return None


def strip_leading_al_prefix(tok: str) -> str:
    """Strip residual Arabic 'Al-' / 'al-' prefix on a single compound stem when >= 3 chars remain."""
    if tok.lower().startswith("al-") and _alpha_len(tok[3:]) >= 3:
        t = tok[3:]
        return t[:1].upper() + t[1:]
    return tok


def strip_classifiers_diacritic_insensitive(s: str, *, max_passes: int = 3) -> str:
    """Run Arabic postnominal adjective + leading/trailing geographic classifier stripping."""
    cur = s.strip()
    if " " not in cur:
        return cur
    _BARE_ARABIC_GENERICS = {
        "schatt", "shatt", "chott", "bahr", "al-bahr", "jabal", "wadi",
        "nahr", "sahra", "al-sahra", "hawr", "hadabat", "jazirat", "ras",
    }
    for _ in range(max_passes):
        nxt_adj = match_suffix_diacritic_insensitive(cur, ARABIC_ADJ_TAIL)
        if nxt_adj and nxt_adj != cur and strip_diacritics(nxt_adj).lower() not in _BARE_ARABIC_GENERICS:
            cur = nxt_adj
        else:
            break
    for _ in range(max_passes):
        nxt = match_prefix_diacritic_insensitive(cur, EXPANDED_HEAD_PAT)
        if nxt and nxt != cur:
            cur = nxt
            continue
        nxt2 = match_suffix_diacritic_insensitive(cur, EXPANDED_TAIL_PAT)
        if nxt2 and nxt2 != cur:
            # Also trim Slavic relational adjective endings exposed by stripping an ethnonym tail (e.g. Ilmenskiye slovene -> Ilmen)
            nxt2 = re.sub(r"([A-Za-zÀ-ɏ]{3,})(?:skoye|skaya|skiye|skiy|sky)$", r"\1", nxt2, flags=re.I)
            cur = nxt2
            continue
        break
    return cur



PRESERVED_HYPHEN_PREFIX_RE = re.compile(
    r"^(?:Nordôst|Nordwest|Sûtôst|Sûtwest|Nord|Nort|Sût|Ôst|West|Ober|Nider|Mittel|Alt|Nîe|Neu|"
    r"Swartz|Wîz|Rôt|Blou|Grôz|Klein|Hilich|Hilig|Zant|Sankt|Saint|San|Castel|"
    r"Al|El|As|Ar|At|Ad|An|Az|Ash|Aš|Asch|Atz)-",
    re.I,
)

HYPHEN_TAIL_STRIP_RE = re.compile(
    r"-(?:hyeon|hjôn|hjon|gun|r[ûu]d|r[ûu]t|gawa|k[ûu]h|k[ôo]h|m?tsho|tscho|tschu|chu|"
    r"k[öo]l|g[öo]l|t?schai|chai|dascht|dasht|schatt|shatt|hegys[ée]g|k[öo]z[êe]phedjsch[êe]g|"
    r"k[öo]z[ée]phegys[ée]g|fjorden|fjort|fjord)$",
    re.I,
)

HYPHEN_PREP_LINK_RE = re.compile(r"-(?:e|ye|je|n|de|du|des|al|l)-.+$", re.I)


def _fuse_hyphen_parts(parts: list[str]) -> str:
    """Fuse hyphenated syllable parts cleanly (lowercasing non-initial parts, avoiding vowel/consonant clashes)."""
    if not parts:
        return ""
    res = parts[0]
    for p in parts[1:]:
        if not p:
            continue
        low_p = p[:1].lower() + p[1:]
        # Avoid creating aa/oo/uu double vowels at seam
        if res[-1].lower() == low_p[0].lower() and res[-1].lower() in "aou":
            low_p = low_p[1:]
        res = res + low_p
    return res


def reduce_hyphenated_stem(stem: str, *, morphology_family: str = "") -> tuple[str, str]:
    """
    Clean non-prefix hyphenated stems before bound suffixation:
    - Preserves Germanic/Latin/Arabic prefixes (Zant-, Castel-, Nord-, Al-, etc.).
    - Strips hyphenated Korean admin tags (-hyeon/-gun) and geo generic tails (-rūd/-gawa/-tscho/-chu).
    - Strips hyphenated prepositional tails (-e-Shatt, -n-Taghes).
    - Reduces reduplicated forms (Hilong-Hilong -> Hilong).
    - Fuses clean syllable-hyphenated stems (Yar-Lung -> Yarlung, Seng-Ge -> Sengge) unless fusing
      would create a >3-consonant medial cluster or an overlong (>14-char) compound.
    """
    s = stem.strip()
    if "-" not in s:
        return s, "no_hyphen"

    # Extract and preserve any leading directional/Zant/Castel/Al- prefix
    pref = ""
    m_pref = PRESERVED_HYPHEN_PREFIX_RE.match(s)
    if m_pref:
        pref = m_pref.group(0)
        s = s[len(pref):]
        if "-" not in s:
            return pref + s, "preserved_prefix"

    # 1. Strip hyphenated prepositional tails (-e-Shatt, -n-Taghes, -l-Marwa)
    m_pl = HYPHEN_PREP_LINK_RE.search(s)
    if m_pl:
        head = s[: m_pl.start()].strip("-")
        if _alpha_len(head) >= 3:
            s = head
            if "-" not in s:
                return pref + s, "hyphen_prep_clipped"

    # 2. Iteratively strip hyphenated admin/geographic generic tails (-Hjôn, -Gun, -Rûd, -Gawa, -Tschu, -Tscho)
    for _ in range(2):
        m_ht = HYPHEN_TAIL_STRIP_RE.search(s)
        if not m_ht:
            break
        rest = s[: m_ht.start()].strip("-")
        if _alpha_len(rest) >= 3:
            s = rest
        else:
            break
    if "-" not in s:
        return pref + s, "hyphen_tail_stripped"

    parts = [p for p in s.split("-") if p]
    if len(parts) == 1:
        return pref + parts[0], "hyphen_single"

    # 3. Reduplicated Austronesian stems (Hilong-Hilong -> Hilong, Waray-Waray -> Waray)
    if len(parts) == 2 and parts[0].lower() == parts[1].lower() and _alpha_len(parts[0]) >= 3:
        return pref + parts[0], "hyphen_reduplicated_trimmed"

    # 4. Fuse syllable-hyphenated stems (Tibetan/Sinosphere/Turkic) if compact & phonotactically safe
    fused = _fuse_hyphen_parts(parts)
    consonant_run = max((len(m.group(0)) for m in re.finditer(r"[bcdfghjklmnpqrstvwxz]+", strip_diacritics(fused).lower())), default=0)
    if _alpha_len(fused) <= 14 and consonant_run <= 3 and not re.search(r"(?:aa|oo|(?<!q)uu|ts(?![ch]))", fused.lower()):
        return pref + fused, "hyphen_fused"

    # 5. Long/heavy hyphenated compound -> take first salient part if >= 3 letters, else last
    picked = parts[0] if _alpha_len(parts[0]) >= 3 else parts[-1]
    return pref + picked, "hyphen_head_selected"


def reduce_stem_for_suffixing(
    stem: str,
    *,
    is_ruler_eponym: bool = False,
    morphology_family: str = "",
) -> tuple[str, str]:
    """
    Reduce any multi-word or hyphenated compound stem to a clean single phonological word
    before bound suffixation.

    Returns `(reduced_stem, rule_applied)`.
    """
    s = stem.strip()
    if not s:
        return s, "empty"
    if " " not in s:
        if "-" in s and not is_ruler_eponym:
            red_h, h_rule = reduce_hyphenated_stem(s, morphology_family=morphology_family)
            return strip_leading_al_prefix(red_h), h_rule
        return strip_leading_al_prefix(s), "already_single"

    # 1. Ruler eponyms: extract personal/clan head token rather than Dynasty + GivenName
    if is_ruler_eponym:
        tok = s.split()[-1]
        return strip_leading_al_prefix(tok), "ruler_eponym_head"

    # 2 & 3. Arabic postnominal adjectives + diacritic-insensitive generic/article stripping
    cur = strip_classifiers_diacritic_insensitive(s, max_passes=3)
    if " " not in cur:
        return strip_leading_al_prefix(cur), "generic_stripped"

    # 4. Prepositional tail clipping (Alba di Monferrato -> Alba, Asama no Take -> Asama)
    m_prep = PREP_TAIL_PAT.search(cur)
    if m_prep:
        head = cur[: m_prep.start()].strip()
        if head and _alpha_len(head) >= 3:
            cur = head
            if " " not in cur:
                return strip_leading_al_prefix(cur), "prep_tail_clipped"

    # 5. Short opaque 2-word pair -> univerbate (no hyphens, no stop-words, <= 11 letters)
    toks = cur.split()
    if (
        len(toks) == 2
        and "-" not in cur
        and _alpha_len(cur) <= 11
        and not any(t.lower() in STOP_TOKENS for t in toks)
    ):
        fused = toks[0] + toks[1][:1].lower() + toks[1][1:]
        return strip_leading_al_prefix(fused), "univerbated_short_pair"

    # 6. Head-select salient proper token based on language family headedness
    content_toks = [t for t in toks if t.lower() not in STOP_TOKENS] or toks
    is_head_initial = (morphology_family or "").lower() in HEAD_INITIAL_FAMILIES
    picked = content_toks[-1] if is_head_initial else content_toks[0]
    if "-" in picked:
        picked, _ = reduce_hyphenated_stem(picked, morphology_family=morphology_family)
    return strip_leading_al_prefix(picked), (
        "head_select_last" if is_head_initial else "head_select_first"
    )


# ---------------------------------------------------------------------------
# Tribal Ethnonym Stem Normalization & Germanic Linking (Barony Pipeline)
# ---------------------------------------------------------------------------
SLAVIC_ISOS = {
    "rus", "bel", "ukr", "orv", "pol", "ces", "slk", "hsb", "dsb",
    "chu", "bul", "srp", "hrv", "slv", "sla-pro",
}
TURKIC_ISOS = {
    "tat", "bak", "kaz", "uzb", "kir", "tuk", "aze", "tur", "otk",
    "uig", "chv", "sah", "kum", "krc", "nog",
}
URALIC_ISOS = {
    "udm", "krl", "fin", "est", "sme", "smn", "sms", "hun", "mns",
    "kca", "kpv", "koi", "mhr", "mrj", "myv", "mdf",
}
BALTIC_ISOS = {"lit", "lav", "prg"}
CLASSICAL_ISOS = {"lat", "grc", "ell"}
GERMANIC_NORDIC_ISOS = {"non", "nor", "swe", "dan", "isl", "deu", "gmh", "goh", "ang", "nld"}
TIBETAN_ISOS = {"bod", "dzo"}
AKAN_ISOS = {"aka", "twi", "fat"}

GERMANIC_LINKABLE_GENERICS = {
    "burch", "veste", "werc", "wart", "kirchen", "stat", "heim", "stein",
    "march", "hof", "dorf", "vurt", "berch", "tâl", "zelle", "clôster",
    "marct", "tor", "tôr", "wal", "torn", "tempel", "meschit", "klûse",
    "ribât", "altburch", "schans", "grot", "bühil", "hêl", "wîe",
}


def normalize_tribal_ethnonym_stem(
    stem: str,
    iso_code: str | None,
    *,
    is_capital: bool = False,
) -> tuple[str, str, str]:
    """
    Strip language-specific nominative-plural / gentilic inflections from a
    tribal ethnonym before compounding in Tarraconian.

    Returns `(normalized_stem, linking_mode, rule_applied)` where `linking_mode`
    is one of:
      - `"bare"`          : attach generic directly (`Baschkort` + `burch`)
      - `"weak_en"`       : insert Germanic weak genitive plural `-en-` before bound Germanic generic
      - `"standalone_itz"`: Slavic patronymic `-itz`/`-witz` standing alone without `-burch`
    """
    s = (stem or "").lstrip("*").strip()
    if not s:
        return s, "bare", "empty"
    iso = (iso_code or "").lower().strip()

    # Preserve multi-word stems by normalizing only the final token if needed,
    # though Stage 2/3 tribal stems are normally single words.
    if " " in s:
        return s, "bare", "multi_word_unchanged"

    # 1. Slavic ethnonyms
    if iso in SLAVIC_ISOS:
        # Patronymic -ovichi / -evichi / -avichy / -ichi / -ichy / -itji / -utji
        m_pat = re.search(r"(?:[oae]v)?(?:ich[iy]|ych[iy]|itji|utji)$", s, re.I)
        if m_pat:
            # Build Germanized -itz / -witz form for standalone capital settlements
            if is_capital:
                stem_itz = re.sub(r"(?:ich[iy]|ych[iy]|itji|utji)$", "itz", s, flags=re.I)
                if _alpha_len(stem_itz) >= 5:
                    return stem_itz, "standalone_itz", "slavic_patronymic_itz"
            root = s[: m_pat.start()]
            if _alpha_len(root) >= 3:
                return root, "weak_en", "slavic_patronymic_stripped"
            root2 = re.sub(r"(?:ich[iy]|ych[iy]|itji|utji)$", "", s, flags=re.I)
            if _alpha_len(root2) >= 3:
                return root2, "weak_en", "slavic_patronymic_root"

        # Collective -anie / -jane / -yane / -enjo / -any / -yany
        m_col = re.search(r"(?:[jy]?an(?:ie|e|y)|enjo)$", s, re.I)
        if m_col:
            root = s[: m_col.start()].rstrip("ĭŭ")
            if _alpha_len(root) >= 3:
                return root, "weak_en", "slavic_collective_stripped"

        # Trailing Slavic nominative plural -y / -i
        if re.search(r"[bcdfghjklmnpqrstvwxzžčš][iy]$", s, re.I):
            root = s[:-1]
            if _alpha_len(root) >= 3:
                return root, "weak_en", "slavic_nom_pl_stripped"

    # 2. Turkic plurals (-lar / -ler / -tar / -ter / -dar / -der)
    if iso in TURKIC_ISOS:
        m_tk = re.search(r"(?:l[aeä]r|t[aeä]r|d[aeä]r)$", s, re.I)
        if m_tk:
            root = s[: m_tk.start()]
            if _alpha_len(root) >= 3:
                return root, "bare", "turkic_pl_stripped"

    # 3. Uralic / Finnic / Permic / Hungarian plurals
    if iso in URALIC_ISOS:
        if iso == "udm" and s.lower().endswith("jos"):
            root = s[:-3]
            if _alpha_len(root) >= 3:
                return root, "bare", "udmurt_jos_stripped"
        if iso in {"krl", "fin", "est"}:
            m_fn = re.search(r"(?:l[aeä]i[žzs]et|i[žzs]et|[žzs]et)$", s, re.I)
            if m_fn:
                root = s[: m_fn.start()]
                if _alpha_len(root) >= 3:
                    return root, "bare", "finnic_pl_stripped"
        if iso in {"sme", "smn", "sms"} and s.lower().endswith("it"):
            root = s[:-2]
            if _alpha_len(root) >= 3:
                return root, "bare", "sami_it_stripped"
        if iso == "hun":
            m_hu = re.search(r"(?:ák|ek|ok|ök)$", s, re.I)
            if m_hu:
                root = s[: m_hu.start()]
                if _alpha_len(root) >= 3:
                    return root, "weak_en", "hungarian_pl_stripped"

    # 4. Baltic nominative plurals (-iai / -ai / -ei)
    if iso in BALTIC_ISOS:
        m_ba = re.search(r"(?:čiai|iai|ai|ei)$", s, re.I)
        if m_ba:
            tail = m_ba.group(0).lower()
            root = s[: m_ba.start()] + ("t" if tail == "čiai" else "")
            if _alpha_len(root) >= 3:
                return root, "weak_en", "baltic_pl_stripped"

    # 5. Classical Latin / Greek plurals (-oi / -ai / -ae / -i)
    if iso in CLASSICAL_ISOS:
        m_cl = re.search(r"(?:oi|ai|ae|i)$", s, re.I)
        if m_cl:
            root = s[: m_cl.start()]
            if _alpha_len(root) >= 3:
                return root, "weak_en", "classical_pl_stripped"

    # 6. Nordic / Germanic nominative plurals (-ar / -er / -ir); preserve already -en forms
    if iso in GERMANIC_NORDIC_ISOS:
        if s.lower().endswith("en"):
            return s, "bare", "germanic_already_en"
        m_gn = re.search(r"(?:ar|er|ir)$", s, re.I)
        if m_gn:
            root = s[: m_gn.start()]
            if _alpha_len(root) >= 3:
                return root, "weak_en", "nordic_germanic_pl_stripped"

    # 7. Tibetan gentilic (-pa / -ba)
    if iso in TIBETAN_ISOS:
        m_tb = re.search(r"-?(?:pa|ba)$", s, re.I)
        if m_tb:
            root = s[: m_tb.start()].rstrip("-")
            if _alpha_len(root) >= 3:
                return root, "bare", "tibetan_gentilic_stripped"

    # 8. Akan plural (-fo)
    if iso in AKAN_ISOS and s.lower().endswith("fo"):
        root = s[:-2]
        if _alpha_len(root) >= 3:
            return root, "bare", "akan_fo_stripped"

    # 9. Persian plural (-hā)
    if iso == "fas":
        m_fa = re.search(r"-?h[āa]$", s, re.I)
        if m_fa:
            root = s[: m_fa.start()].rstrip("-")
            if _alpha_len(root) >= 3:
                return root, "bare", "persian_ha_stripped"

    # 10. Arabic sound masculine plural (-iyyūn / -ūn / -īn)
    if iso == "ara":
        m_ar = re.search(r"(?:iyy[ūu]n|[ūu]n|[īi]n)$", s, re.I)
        if m_ar:
            root = s[: m_ar.start()]
            if _alpha_len(root) >= 4:
                return root, "bare", "arabic_pl_stripped"

    return s, "bare", "unchanged"


def apply_ethnonym_linking(stem: str, g_clean: str, linking_mode: str = "bare") -> str:
    """
    Join a normalized ethnonym stem to a bound Tarraconian generic `g_clean`,
    inserting the Germanic weak genitive plural `-en-` when `linking_mode == 'weak_en'`
    and phonotactically clean.
    """
    if linking_mode != "weak_en" or not stem or not g_clean:
        return f"{stem}{g_clean}"
    g_low = g_clean.lower().lstrip("-")
    if g_low not in GERMANIC_LINKABLE_GENERICS:
        return f"{stem}{g_clean}"
    s_low = strip_diacritics(stem).lower()
    if s_low.endswith(("n", "en", "in", "an", "on", "un", "yn")):
        return f"{stem}{g_clean}"
    if s_low.endswith("e"):
        return f"{stem}n{g_clean}"
    if s_low[-1] in "aiouy":
        return f"{stem}{g_clean}"
    return f"{stem}en{g_clean}"

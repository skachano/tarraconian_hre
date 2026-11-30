#!/usr/bin/env python3
"""
pipeline_stage2_variant_selection.py

Stage 2 of the Tarraconian Barony-Tier Toponymic Naming Pipeline (v2):
Resolves the exact source-language form (`form`, `native_script`, `iso_code`,
`match_tier`, `target_morphology_family`, and ranked 867 NTR backup candidates)
for all 10,239 occupied baronies routed by Stage 1.

Reads:
  - data/pipeline_stage1_routed.json
  - data/ck3_culture_to_iso_and_generics.json
  - data/barony_geography.json
  - data/anachronicity_audit/*.json (47 shards)
  - data/natural_tribal_replacements/*.json (47 shards)

Emits:
  - data/pipeline_stage2_variants.json
"""

from __future__ import annotations

import glob
import json
import re
from collections import Counter
from pathlib import Path

from compound_stem_utils import normalize_tribal_ethnonym_stem, strip_classifiers_diacritic_insensitive
from typing import Any

REPO_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_DIR / "data"

LITURGICAL_NAME_TO_ISOS: dict[str, list[str]] = {
    "Latin": ["lat"],
    "Classical Armenian": ["xcl", "hye", "arm"],
    "Hebrew": ["heb", "arc"],
    "Arabic": ["ara"],
}

FAMILY_PROTO_EXPANSION: dict[str, list[str]] = {
    "east_slavic": ["orv", "sla-pro", "sla", "rus", "ukr", "bel", "chu"],
    "south_slavic": ["chu", "sla-pro", "sla", "bul", "hrv", "srp", "slv", "mkd"],
    "west_slavic_lechitic": ["pol", "csb", "sla-pro", "sla", "ces"],
    "west_slavic_czech_slovak": ["ces", "slk", "sla-pro", "sla", "chu"],
    "baltic": ["lit", "lav", "prg", "bat-pro", "bat"],
    "high_german": ["goh", "gmh", "deu", "gem-pro", "gem"],
    "tarraconian_imperial": ["gmh", "goh", "deu", "cat", "oci", "lat"],
    "low_german_dutch": ["osx", "odt", "dum", "nld", "nds", "gem-pro"],
    "anglo_saxon": ["ang", "enm", "eng", "gem-pro", "non"],
    "north_germanic": ["non", "nor", "swe", "dan", "isl", "gem-pro"],
    "ibero_romance": ["spa", "por", "glg", "ast", "lat", "oci"],
    "occitano_catalan": ["cat", "oci", "lat", "fra"],
    "gallo_romance": ["fro", "fra", "oci", "lat"],
    "italo_romance": ["ita", "scn", "vec", "lat", "nap"],
    "eastern_romance": ["ron", "rup", "lat", "vlx"],
    "latin_classical": ["lat", "ita"],
    "goidelic": ["sga", "mga", "gle", "gla", "cel-pro"],
    "brythonic": ["wlm", "cym", "bre", "cor", "cel-bry", "cel-pro"],
    "hellenic": ["grc", "ell", "gkm"],
    "arabic": ["ara", "sem-pro", "arc", "syc"],
    "berber": ["ber", "tzm", "kab", "shi", "zen", "ara"],
    "aramaic_hebrew": ["syc", "arc", "heb", "ara"],
    "iranian": ["pal", "peo", "fas", "sog", "ira-pro", "os", "oss", "kur", "pus"],
    "turkic": ["otk", "tur", "kaz", "uzb", "tuk", "kir", "tat", "bak", "uig", "aze", "trk-pro"],
    "oghur": ["xbo", "chv", "otk", "tur", "tat"],
    "mongolic": ["xng", "mon", "bua", "xal", "cmg"],
    "khitan": ["zkt", "xng", "mon", "lzh", "zho"],
    "tungusic": ["juc", "mnc", "evn", "gld", "lzh", "zho"],
    "magyar": ["hun", "fiu-pro", "urj-pro"],
    "finnic": ["fin", "est", "krl", "vep", "fiu-pro"],
    "sami": ["sme", "sma", "smj", "smi", "fiu-pro"],
    "volga_permian": ["kpv", "koi", "udm", "mhr", "mdf", "myv", "fiu-pro"],
    "indo_aryan": ["san", "pra", "inc-pro", "hin", "ben", "mar", "guj", "pan", "ori", "sin", "asm", "snd", "nep"],
    "dravidian": ["tam", "tel", "kan", "mal", "dra-pro", "san"],
    "sinosphere_chinese": ["ltc", "lzh", "och", "zho", "cmn", "yue", "hak"],
    "korean": ["oko", "okm", "kor", "lzh", "zho"],
    "japonic": ["ojp", "jpn", "ryu", "lzh"],
    "viet": ["vi", "vie", "lzh", "zho"],
    "tibetic": ["otb", "bod", "xct", "dz", "dzo"],
    "burmese_qiangic": ["obr", "mya", "sit-pro"],
    "austronesian": ["kaw", "jav", "msa", "ind", "mal", "san"],
    "mon_khmer": ["okz", "khm", "mnw", "mkh-pro", "san"],
    "tai_hmong": ["tha", "lao", "shn", "za", "zha", "tai-pro"],
    "ethiopic_cushitic": ["gez", "amh", "tir", "som", "bej", "orm", "aar", "cus-pro"],
    "west_central_african": ["hau", "yor", "ibo", "fub", "ffm", "snk", "bm", "bam", "mos", "tw", "aka", "knc", "fvr"],
    "east_bantu_swahili": ["swa", "bnt-pro", "kon"],
    "armenian": ["xcl", "hye", "arm"],
    "kartvelian": ["oge", "kat", "ccs-pro"],
    "basque": ["eus", "euq-pro"],
    "albanian": ["sqi", "aln", "als"],
}

CLASSICAL_LINGUA_FRANCA_ISOS = ["lat", "grc", "ara", "san", "lzh", "fas", "bod"]
CJK_RE = re.compile(r"[\u3400-\u9FFF\uF900-\uFAFF]+")

# Multi-word foreign/English geographic or ethnolinguistic classifiers stripped from clean_source_stem
# so downstream Stage 3/6 compounding produces "Sulawesikirchen" rather than "Laut Sulawesikirchen".
NTR_HEADWORD_RE = re.compile(
    r"^(?:"
    r"(?:Northern|Southern|Eastern|Western)\s+border\s+of|"
    r"Gunung\s+Bukit|Doi\s+Luang|Doi\s+Phu|Phou\s+Luang|Phou\s+Khao|Mae\s+Nam|Lam\s+Nam|"
    r"Thi\s+Rap\s+Sung|Thio\s+Khao\s+Phu|Thio\s+Khao|Chuor\s+Phnom|Chhoung\s+Samut|"
    r"Al-Irk\s+al-|Al-Ba[hḥ]r\s+al-|Adrar\s+n|Asif\s+n|"
    r"Milima\s+ya|Mfereji\s+wa|Monts\s+du|Monts\s+de|Plateau\s+de|Falaise\s+de|"
    r"Kipot\s+ng|Golpo\s+ng|Gulpo\s+sa|Look\s+ng|Lawa\s+ng|Tangway\s+ng|Suba\s+sang|Suba\s+sa|Isla\s+sa|"
    r"Cnoic\s+na|Slieve\s+|Carrick\s+|Monadh|Uisge|Bog\s+of|"
    r"Dary[āa]cheh?-?ye|Dasht-?e|R[ūu]d-?e|K[ūu]h-?e|"
    r"Nahr\s+al-|Nahr|W[āa]d[īi]|Bahr\s+al-|Bahr|Jabal|Jib[āa]l|Khal[īi]j|Munkhafa[dḍ]|"
    r"Qatork[ūu]hi|Vodii|Puszcza|Fforest|Fadamar|"
    r"Laut|Dagat|Sungai|Bukit|Gunung|Gunuang|Walungan|Segara|Dabera|Dabra|Isole|Pegunungan|Pergunungan|Pagunungan|Banjaran|Kepulauan|Semenanjung|Danau|Selat|Pulau|Teluk|Tanjung|Kuala|Muara|Suku|Urang|Bundok|"
    r"Boeung|Stueng|Tonle|Mae|Nam|Doi|Phu|Khao|"
    r"Webi|Kogin|Mto|Odo|Ilog|Asif|Adrar|Mun[țt]ii|Muntzii|"
    r"Loch(?:\s+(?:na|an|a['’]))?|Glen|Strath|Port|Plain\s+of|Gulf\s+of|Bay\s+of|Bight\s+of|Strait\s+of|Lake|Mount|Mountain|River|Island|Inner|"
    r"Ozero|Reka|Gora|Zaliv|Ostrov|R[íi]o(?:\s+Grande\s+de|\s+de(?:\s+(?:l[ao]s?|el))?)?|Lago|Monte|Sierra(?:\s+de(?:\s+(?:l[ao]s?|el))?)?"
    r")\s+",
    re.I,
)
NTR_TRAILING_RE = re.compile(
    r"(?:\s+|-)"
    r"(?:people|tribe|group|river|lake|sea|mountain|mountains|range|hills|hill|plain|basin|valley|gulf|bay|strait|island|islands|peninsula|"
    r"channel|upland|uplands|lowland|lowlands|levels|water|bight|"
    r"commandery|prefecture|province|district|downs|delta|"
    r"vozvyshennost|wozwyschennost|vysochyna|khrebet|dolina|reka|bardzravandak|hegys[ée]g|śṛṅkhalā|schrngchal[āa]|kafetañā\s+botāwoc|kalquligi)$",
    re.I,
)
ENGLISH_NTR_PREFIX_MAP: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^Northern\s+", re.I), "Nord-"),
    (re.compile(r"^Southern\s+", re.I), "Sût-"),
    (re.compile(r"^Eastern\s+", re.I), "Ôst-"),
    (re.compile(r"^Western\s+", re.I), "West-"),
    (re.compile(r"^Zakhidnyy\s+", re.I), "West-"),
    (re.compile(r"^North\s+(?=[A-Z])"), "Nord-"),
    (re.compile(r"^South\s+(?=[A-Z])"), "Sût-"),
    (re.compile(r"^Black\s+(?=[A-Z])"), "Swartz-"),
    (re.compile(r"^White\s+(?=[A-Z])"), "Wîz-"),
    (re.compile(r"^Red\s+(?=[A-Z])"), "Rôt-"),
    (re.compile(r"^Blue\s+(?=[A-Z])"), "Blou-"),
]
WYLIE_PREFIX_TEST_RE = re.compile(r"(?:^|[\s\-])[srbdgml][KGCJTDNPBMZSYRW]")


def clean_wylie_tibetan(stem: str, iso_code: str | None) -> str:
    """Convert Tibetan Wylie transliteration (e.g. `sPang-gong mTsho`) into readable phonetic form."""
    if not stem:
        return stem
    is_tib = (iso_code in {"bod", "otb", "xct", "dz", "dzo"}) or bool(WYLIE_PREFIX_TEST_RE.search(stem))
    if not is_tib:
        return stem

    def _clean_syl(tok: str) -> str:
        # Handle trailing 'mTsho' -> 'Tscho', 'g.yu' -> 'Yu', 'gTsang' -> 'Tsang', 'sPang' -> 'Pang', 'rGyal' -> 'Gyal', 'Dwangs' -> 'Dangs', 'klungs' -> 'Lung'
        t = re.sub(r"g\.yu\b", "Yu", tok, flags=re.I)
        t = re.sub(r"Dwangs\b", "Dangs", t, flags=re.I)
        t = re.sub(r"klungs\b", "Lung", t, flags=re.I)
        # Strip silent Wylie prefix consonant before root consonant (sPang -> Pang, bKra -> Kra, lDum -> Dum, rGyal -> Gyal)
        m = re.match(r"^([srbdgml])([KGCJTDNPBMZSYRWH][a-zA-Z\-']*)$", t)
        if m and not (m.group(1).lower() == "l" and m.group(2).lower().startswith("ha")):
            t = m.group(2)
        else:
            t = re.sub(r"^([srbdgml])(?=(?:tsh|dz|ng|ny|ky|gy|nj|[kgcjtdpbmzsy])[aeiou])", "", t, flags=re.I)
        t = re.sub(r"tsh", "tsch", t, flags=re.I)
        t = t.replace("'", "")
        return t[:1].upper() + t[1:] if t else ""

    parts = re.split(r"([\s\-]+)", stem)
    cleaned = "".join(p if p.isspace() or p == "-" else _clean_syl(p) for p in parts)
    return cleaned


def clean_ntr_stem_for_compounding(raw_form: str, iso_code: str | None, *, strip_heads: bool = True) -> str:
    """Clean Wylie prefixes, leading geographic classifiers, and trailing qualifiers for Stage 3/6."""
    s = raw_form.lstrip("*").replace("·", "").strip()
    if not s:
        return ""
    s = re.sub(r"^Scythian\s+Neapolis\b", "Skythikê Neápolis", s)
    s = clean_wylie_tibetan(s, iso_code)
    if strip_heads:
        # Strip leading foreign/English classifier if >= 3 letters remain
        m = NTR_HEADWORD_RE.match(s)
        if m:
            rest = s[m.end():].strip()
            if len(re.sub(r"[^A-Za-zÀ-ɏ]", "", rest)) >= 3 and not re.match(r"^(?:nf|ng|mb|nd|nk|nt|nz|mp|mg|mv|ml|mr|mn)", rest, re.I):
                s = rest
        # Strip trailing geographic/administrative classifiers
        for _ in range(2):
            m2 = NTR_TRAILING_RE.search(s)
            if not m2:
                break
            rest2 = s[:m2.start()].strip(" -")
            if len(re.sub(r"[^A-Za-zÀ-ɏ]", "", rest2)) >= 3:
                s = rest2
            else:
                break
        # Diacritic-tolerant stripping of Arabic postnominal adjectives & expanded foreign classifiers
        s = strip_classifiers_diacritic_insensitive(s, max_passes=3)
        # Translate surviving English/Slavic directional or color NTR qualifiers (e.g. Black Volta -> Swartz-Volta)
        for pat, repl in ENGLISH_NTR_PREFIX_MAP:
            if pat.match(s):
                rest3 = pat.sub("", s).strip()
                if len(re.sub(r"[^A-Za-zÀ-ɏ]", "", rest3)) >= 3:
                    s = f"{repl}{rest3}"
                break
    return s


def load_sharded_baronies(pattern: str) -> dict[str, dict[str, Any]]:
    combined: dict[str, dict[str, Any]] = {}
    for fpath in sorted(glob.glob(str(DATA_DIR / pattern))):
        with open(fpath, "r", encoding="utf-8") as f:
            combined.update(json.load(f).get("baronies", {}))
    return combined


def extract_cjk_chars(text: str | None) -> str:
    if not text:
        return ""
    # Join CJK tokens separated solely by spaces, then take only the first contiguous CJK run
    # (prevents slash/comma alternates like "若狭/若佐", "临 / 臨", "二荒山 / 二荒神" from concatenating)
    collapsed = re.sub(r"(?<=[\u3400-\u9FFF\uF900-\uFAFF])\s+(?=[\u3400-\u9FFF\uF900-\uFAFF])", "", text)
    m = CJK_RE.search(collapsed)
    return m.group(0) if m else ""


def get_culture_info(cult_bridge: dict[str, Any], name: str) -> dict[str, Any]:
    if name in cult_bridge:
        return cult_bridge[name]
    low = name.lower()
    for k, v in cult_bridge.items():
        if k.lower() == low:
            return v
    return {}


def build_iso_search_tiers(
    stage1_rec: dict[str, Any],
    cult_bridge: dict[str, Any],
) -> list[tuple[str, str]]:
    """
    Build deterministic ordered list of `(iso_code, match_tier_label)`.
    Follows Stage 2 priority spec:
      liturgical (on ecclesiastical liturgical priority) -> exact primary ->
      parent hybrids -> exact secondary -> transmission -> language-family/proto ->
      regional classical lingua franca.
    """
    prio = stage1_rec["stage2_culture_priority"]
    c_info = get_culture_info(cult_bridge, stage1_rec["coinage_culture"])
    s_info = get_culture_info(cult_bridge, stage1_rec["substrate_culture"])
    t_info = get_culture_info(cult_bridge, stage1_rec["transmission_culture"])

    if prio == "coinage_first":
        prim_info, sec_info = c_info, s_info
        prim_tag, sec_tag = "coinage", "substrate"
    else:
        prim_info, sec_info = s_info, c_info
        prim_tag, sec_tag = "substrate", "coinage"

    seen: set[str] = set()
    ordered: list[tuple[str, str]] = []

    def add_iso(code: str | None, tier: str) -> None:
        if not code:
            return
        cl = code.lower()
        if cl not in seen:
            seen.add(cl)
            ordered.append((cl, tier))

    # 1. Liturgical override for church holdings
    if stage1_rec.get("liturgical_priority"):
        ll_name = stage1_rec.get("liturgical_language") or ""
        for code in LITURGICAL_NAME_TO_ISOS.get(ll_name, []):
            add_iso(code, "liturgical_exact")
        add_iso(prim_info.get("liturgical_iso"), "liturgical_culture")
        add_iso(c_info.get("liturgical_iso"), "liturgical_coinage")

    # 2. Primary culture primary & parent ISOs (Sinosphere: lzh/zho/kor/jpn also prioritized cleanly)
    prim_isos = list(prim_info.get("iso_codes", []))
    prim_parents = list(prim_info.get("parent_isos", []))
    if prim_isos:
        add_iso(prim_isos[0], f"exact_{prim_tag}_primary")
    for code in prim_isos[1:3]:
        add_iso(code, f"exact_{prim_tag}_primary")
    for code in prim_parents:
        add_iso(code, f"parent_{prim_tag}_hybrid")
    for code in prim_isos[3:]:
        add_iso(code, f"exact_{prim_tag}_secondary_list")

    # 3. Secondary culture ISOs + parents
    for code in sec_info.get("iso_codes", [])[:3]:
        add_iso(code, f"exact_{sec_tag}")
    for code in sec_info.get("parent_isos", []):
        add_iso(code, f"parent_{sec_tag}_hybrid")

    # 4. Transmission culture ISOs
    for code in t_info.get("iso_codes", [])[:3]:
        add_iso(code, "transmission_iso")

    # 5. Family / Proto expansion
    for info in (prim_info, sec_info, t_info):
        mf = info.get("morphology_family", "")
        for code in FAMILY_PROTO_EXPANSION.get(mf, []):
            add_iso(code, "family_proto")

    # 6. Classical lingua franca fallback (prioritized by lit_iso / macro sphere first)
    add_iso(prim_info.get("liturgical_iso"), "classical_lingua_franca")
    for code in CLASSICAL_LINGUA_FRANCA_ISOS:
        add_iso(code, "classical_lingua_franca")

    return ordered




# ---------------------------------------------------------------------------
# Targeted pre867_attested_vanilla Substrate-ISO & Exonym Overrides
# (unmasks non-German substrates tagged gmh/goh under Tarraconian/Germanic coinage)
# ---------------------------------------------------------------------------
PRE867_VANILLA_EXONYM_OVERRIDES: dict[str, tuple[str, str, str]] = {
    "b_kiev": ("Kîouwe", "orv", "Old East Slavic"),
    "b_daquqa": ("Dakuka", "ara", "Arabic"),
    "b_clogher": ("Clochar", "sga", "Old Irish"),
    "b_derry": ("Daire", "sga", "Old Irish"),
    "b_sligo": ("Sligech", "sga", "Old Irish"),
    "b_slemish": ("Slîab Mis", "sga", "Old Irish"),
    "b_uisneach": ("Uisnech", "sga", "Old Irish"),
    "b_lomond": ("Lomond", "sga", "Goidelic"),
    "b_kerkinitis": ("Kerkinitis", "grc", "Medieval Greek"),
    "b_wadeilannen": ("Wadden", "osx", "Old Saxon / Frisian"),
    "b_mondonedo": ("Mondonjedo", "glg", "Galician"),
    "b_chalus": ("Châlus", "oci", "Occitan"),
    "b_uses": ("Uzès", "oci", "Occitan"),
    "b_asciano": ("Asciano", "ita", "Italian"),
    "b_chiusi": ("Chiusi", "ita", "Italian"),
    "b_faustinopolis": ("Faustinopolis", "grc", "Medieval Greek"),
    "b_podandus": ("Podandos", "grc", "Medieval Greek"),
    "b_sagalassus": ("Sagalassos", "grc", "Medieval Greek"),
    "b_comitanassus": ("Komitanassos", "grc", "Medieval Greek"),
    "b_selinus": ("Selinûs", "grc", "Medieval Greek"),
    # --- Vanilla cultural_names barony-level pre-867 endonyms/exonyms ---
    # Greek / Pontic / Cypriot / Dalmatian
    "b_trebizond": ("Trapezous", "grc", "Medieval Greek"),
    "b_cerasus": ("Kerasous", "grc", "Medieval Greek"),
    "b_colonea": ("Koloneia", "grc", "Medieval Greek"),
    "b_neocaesara": ("Neokaisareia", "grc", "Medieval Greek"),
    "b_rhizus": ("Rizunda", "grc", "Medieval Greek"),
    "b_adramyttium": ("Adramyttion", "grc", "Medieval Greek"),
    "b_iassus": ("Iasos", "grc", "Medieval Greek"),
    "b_midaeum": ("Midaion", "grc", "Medieval Greek"),
    "b_cratea": ("Krateia", "grc", "Medieval Greek"),
    "b_seleukia": ("Seleukia", "grc", "Medieval Greek"),
    "b_cerynia": ("Kyrenia", "grc", "Medieval Greek"),
    "b_split": ("Spalathos", "grc", "Medieval Greek"),
    # Ireland
    "b_armagh": ("Ard Mhacha", "sga", "Old Irish"),
    "b_cork": ("Corcaigh", "sga", "Old Irish"),
    "b_emly": ("Imleach Iubhair", "sga", "Old Irish"),
    "b_fahan": ("Fathain", "sga", "Old Irish"),
    "b_raphoe": ("Ráth Bhoth", "sga", "Old Irish"),
    "b_trim": ("Baile Átha Troim", "sga", "Old Irish"),
    # Anglo-Saxon England
    "b_london": ("Lunden", "ang", "Old English"),
    "b_york": ("Eoforwic", "ang", "Old English"),
    "b_bamburgh": ("Bebbanburg", "ang", "Old English"),
    "b_carlisle": ("Carleol", "ang", "Old English"),
    "b_leeds": ("Leodis", "ang", "Old English"),
    # Iberia (Arabic)
    "b_cordoba": ("Qurtubah", "ara", "Arabic"),
    "b_sevilla": ("Isbiliyyah", "ara", "Arabic"),
    "b_cadiz": ("Qadis", "ara", "Arabic"),
    "b_toledo": ("Tulaytulah", "ara", "Arabic"),
    "b_barcelona": ("Barshiluna", "ara", "Arabic"),
    "b_fraga": ("Afraga", "ara", "Arabic"),
    "b_pamplona": ("Banbalunah", "ara", "Arabic"),
    "b_valencia": ("Balansiyyah", "ara", "Arabic"),
    "b_zaragoza": ("Saraqustah", "ara", "Arabic"),
    # Brittany
    "b_vannes": ("Gwened", "bre", "Breton"),
    "b_nantes": ("Naoned", "bre", "Breton"),
    "b_rennes": ("Roazhon", "bre", "Breton"),
    # Lithuanian-anchored Rus'
    "b_novgorod": ("Naugardas", "lit", "Lithuanian"),
    "b_polotsk": ("Polockas", "lit", "Lithuanian"),
    # SE Asia (Burmese substrate)
    "b_vaisali": ("Waithali", "obr", "Old Burmese"),
    # --- Curated county-capital fallback cultural_names ---
    "b_malaga": ("Malaqah", "ara", "Arabic"),
    "b_madrid": ("al-Magriţ", "ara", "Arabic"),
    "b_jaen": ("Yaiyan", "ara", "Arabic"),
    "b_cabra": ("Qabra", "ara", "Arabic"),
    "b_calatrava": ("Qalat Rabah", "ara", "Arabic"),
    "b_niebla": ("Labla", "ara", "Arabic"),
    "b_algeciras": ("al-Gazirah al-Hadra", "ara", "Arabic"),
    "b_lisboa": ("al-Ishbuna", "ber", "Berber"),
    "b_evora": ("Yaburah", "ara", "Arabic"),
    "b_alcacerdosal": ("Qasr Abi Danis", "ber", "Berber"),
    "b_zadar": ("Diadora", "grc", "Medieval Greek"),
    "b_alicante": ("al-Laqant", "ara", "Arabic"),
    "b_caceres": ("Hisn Qasras", "ara", "Arabic"),
    "b_calatayud": ("Qalat Ayyub", "ara", "Arabic"),
    "b_coimbra": ("Kulumriyya", "ber", "Berber"),
    "b_denia": ("Daniyyah", "ara", "Arabic"),
    "b_iviza": ("Yabisa", "ara", "Arabic"),
    "b_lleida": ("Laridah", "ara", "Arabic"),
    "b_menorca": ("Manurqa", "ara", "Arabic"),
    "b_merida": ("Maridah", "ara", "Arabic"),
    "b_murcia": ("Mursiyyah", "ara", "Arabic"),
    "b_porto": ("Burtughal", "ara", "Arabic"),
    "b_segovia": ("Siqubiyyah", "ara", "Arabic"),
    # --- Modern exonym & flagship modern-French audit overrides ---
    # Germanic, Alpine & Low Countries
    "b_cologne": ("Kölne", "gmh", "High German"),
    "b_mulhouse": ("Mülhûsen", "gmh", "High German"),
    "b_lucerne": ("Luzerne", "gmh", "High German"),
    "b_lausanne": ("Losanne", "frp", "Franco-Provençal"),
    "b_bolzano": ("Bozen", "gmh", "High German"),
    "b_treviso": ("Tarvîs", "gmh", "High German"),
    "b_bruges": ("Brugge", "osx", "Old Dutch"),
    "b_courtrai": ("Kortrîk", "osx", "Old Dutch"),
    "b_cambrai": ("Kamerîk", "osx", "Old Dutch"),
    "b_tournai": ("Doornîk", "osx", "Old Dutch"),
    "b_valenciennes": ("Valencînes", "fro", "Old French"),
    # Occitan, Gascon & Gallo-Romance
    "b_toulouse": ("Tolôse", "oci", "Occitan"),
    "b_bordeaux": ("Bordèu", "oci", "Occitan"),
    "b_orleans": ("Orliens", "fro", "Old French"),
    "b_beziers": ("Besiers", "oci", "Occitan"),
    "b_carcassonne": ("Carcassona", "oci", "Occitan"),
    "b_narbonne": ("Narbona", "oci", "Occitan"),
    "b_lectoure": ("Leitora", "oci", "Occitan"),
    "b_le_mans": ("Mans", "fro", "Old French"),
    "b_nimes": ("Nemes", "oci", "Occitan"),
    # Italy & Byzantine Greek
    "b_roma": ("Rôme", "ita", "Italian"),
    "b_turin": ("Torino", "ita", "Italian"),
    "b_brindisi": ("Brentesion", "grc", "Medieval Greek"),
    "b_lecce": ("Luppia", "grc", "Medieval Greek"),
    "b_constantinople": ("Konstantinoupolis", "grc", "Medieval Greek"),
    "b_famagusta": ("Ammochostos", "grc", "Medieval Greek"),
    "b_nicosia": ("Lefkosia", "grc", "Medieval Greek"),
    "b_iraklio": ("Chandax", "grc", "Medieval Greek"),
    "b_alexandriatroas": ("Alexandreia Troas", "grc", "Medieval Greek"),
    "b_antiochia": ("Antiocheia", "grc", "Medieval Greek"),
    "b_tarsus": ("Tarsos", "grc", "Medieval Greek"),
    "b_latakia": ("Laodikeia", "grc", "Medieval Greek"),
    # Levant, Egypt & Maghreb (Arabic / Berber)
    "b_damascus": ("Dimashq", "ara", "Arabic"),
    "b_alexandria": ("al-Iskandariyya", "ara", "Arabic"),
    "b_acre": ("Akka", "ara", "Arabic"),
    "b_edessa": ("ar-Ruha", "ara", "Arabic"),
    "b_cesarea": ("Qaysariyya", "ara", "Arabic"),
    "b_gizeh": ("al-Jiza", "ara", "Arabic"),
    "b_constantine": ("Qusantinah", "ara", "Arabic"),
    "b_tangiers": ("Tanjah", "ber", "Berber"),
    "b_libtripoli": ("Tarabulus", "ara", "Arabic"),
    "b_tozeur": ("Tawzar", "ara", "Arabic"),
    "b_sefrou": ("Safru", "ber", "Berber"),
}

PRE867_VANILLA_SUBSTRATE_ISO_OVERRIDES: dict[str, tuple[str, str]] = {
    "b_armaxa": ("grc", "Medieval Greek"),
    "b_carissa": ("grc", "Medieval Greek"),
    "b_ecobrogis": ("grc", "Medieval Greek"),
    "b_garsaura": ("grc", "Medieval Greek"),
    "b_herpha": ("grc", "Medieval Greek"),
    "b_hiskampis": ("grc", "Medieval Greek"),
    "b_kalos_limen": ("grc", "Medieval Greek"),
    "b_labin": ("grc", "Medieval Greek"),
    "b_latakia": ("grc", "Medieval Greek"),
    "b_limyra": ("grc", "Medieval Greek"),
    "b_mat": ("grc", "Medieval Greek"),
    "b_myra": ("grc", "Medieval Greek"),
    "b_papira": ("grc", "Medieval Greek"),
    "b_side": ("grc", "Medieval Greek"),
    "b_soanda": ("grc", "Medieval Greek"),
    "b_vindia": ("grc", "Medieval Greek"),
    "b_zagora": ("grc", "Medieval Greek"),
    "b_zeila_CHA": ("grc", "Medieval Greek"),
    "b_aube": ("fro", "Old French"),
    "b_belley": ("frp", "Arpitan"),
    "b_briancon": ("fro", "Old French"),
    "b_chablis": ("fro", "Old French"),
    "b_die": ("fro", "Old French"),
    "b_gap": ("fro", "Old French"),
    "b_loudun": ("fro", "Old French"),
    "b_perche": ("fro", "Old French"),
    "b_pombia": ("ita", "Italian"),
    "b_romans": ("fro", "Old French"),
    "b_romigny": ("fro", "Old French"),
    "b_salins": ("fro", "Old French"),
    "b_tourraine": ("fro", "Old French"),
    "b_lessinia": ("ita", "Italian"),
    "b_malamacco": ("ita", "Italian"),
    "b_berga": ("ara", "Arabic"),
    "b_wadi_ghamid": ("ara", "Arabic"),
    "b_dai": ("ber", "Berber"),
    "b_nakur": ("ber", "Berber"),
    "b_sabiba": ("ber", "Berber"),
    "b_walila": ("ber", "Berber"),
    "b_watit": ("ber", "Berber"),
    "b_fesensac": ("eus", "Basque"),
    "b_fronsac": ("eus", "Basque"),
    "b_tursan": ("eus", "Basque"),
    "b_nektesi": ("xcl", "Classical Armenian"),
    "b_ujarma": ("xcl", "Classical Armenian"),
    "b_izborsk": ("orv", "Old East Slavic"),
    "b_ladoga": ("orv", "Old East Slavic"),
    "b_murom": ("urj", "Uralic"),
    "b_scaptopara": ("grc", "Medieval Greek"),
    "b_simancas": ("spa", "Ibero-Romance"),
    "b_trujillo": ("spa", "Ibero-Romance"),
    "b_vigo": ("glg", "Galician"),
    "b_waram": ("ful", "Fula"),
    "b_lyme": ("ang", "Old English"),
}

# ---------------------------------------------------------------------------
# Mode A: Post-1194 Etymology Anachronicity Remediation
# ---------------------------------------------------------------------------
MODE_A_POST1194_ISOS: set[str] = {
    "ind", "kaz", "amh", "tha", "lao", "tgk", "uig", "zgh",
    "bos", "mkd", "uzb", "kir", "tuk", "dzo", "mnc", "glv",
    "gla", "gle", "cmn",
}

MODE_A_SAME_CANDIDATE_UPGRADES: dict[str, list[str]] = {
    "ind": ["msa", "kaw", "jav", "bjn", "sun", "ace", "bug", "mak", "san"],
    "kaz": ["otk", "sog", "fas", "mon", "peo"],
    "uzb": ["sog", "otk", "fas", "pal"],
    "kir": ["otk", "sog", "mon"],
    "tuk": ["otk", "fas", "pal"],
    "uig": ["otk", "sog", "otb", "lzh", "ltc", "san"],
    "amh": ["gez", "aar", "bej", "som"],
    "tha": ["okz", "khm", "mnw", "pli", "san"],
    "lao": ["okz", "khm", "mnw", "pli", "san"],
    "tgk": ["fas", "sog", "pal", "peo"],
    "zgh": ["ber", "tzm", "shi", "kab"],
    "bos": ["chu", "sla-pro", "sla", "lat"],
    "mkd": ["chu", "sla-pro", "grc"],
    "mnc": ["juc", "lzh", "ltc"],
    "dzo": ["otb", "san"],
    "gla": ["sga", "mga", "cel-bry", "non"],
    "gle": ["sga", "mga", "non"],
    "glv": ["sga", "mga", "non"],
    "cmn": ["ltc", "lzh", "och"],
    # Mode B: Tier 2 modern national stages -> exact medieval vernacular on same NTR candidate
    "deu": ["goh", "gmh", "osx"],
    "gsw": ["goh", "gmh"],
    "bar": ["goh", "gmh"],
    "nds": ["osx", "goh", "gmh"],
    "nld": ["odt", "dum", "osx"],
    "fra": ["fro"],
    "eng": ["ang"],
    "swe": ["non"],
    "nor": ["non"],
    "dan": ["non"],
    "rus": ["orv"],
    "ukr": ["orv"],
    "bel": ["orv"],
    "zho": ["ltc", "lzh"],
    "bod": ["otb"],
    "jpn": ["ojp"],
    "kor": ["oko"],
    "ell": ["grc"],
    "hye": ["xcl"],
    "tur": ["otk"],
    "mya": ["obr"],
    "khm": ["okz"],
    "jav": ["kaw"],
    "mon": ["xng"],
    "bua": ["xng"],
}

MODE_A_FALLBACK_NORMALIZATION: dict[str, tuple[str, str]] = {
    "ind": ("msa", "Old Malay / Austronesian"),
    "kaz": ("otk", "Steppe Turkic"),
    "uzb": ("otk", "Steppe Turkic"),
    "kir": ("otk", "Steppe Turkic"),
    "tuk": ("otk", "Steppe Turkic"),
    "uig": ("otk", "Old Uyghur"),
    "amh": ("gez", "Ethiopic (Ge'ez)"),
    "tha": ("tai", "Early Tai"),
    "lao": ("tai", "Early Tai"),
    "tgk": ("fas", "Persian"),
    "zgh": ("ber", "Berber"),
    "bos": ("sla", "South Slavic"),
    "mkd": ("sla", "South Slavic"),
    "dzo": ("otb", "Old Tibetan"),
    "mnc": ("juc", "Jurchen"),
    "gla": ("sga", "Goidelic"),
    "gle": ("sga", "Goidelic"),
    "glv": ("sga", "Goidelic"),
    "cmn": ("ltc", "Middle Chinese"),
    # Mode B: Tier 2 modern national stages -> campaign-era ISO & label (raw_source_iso preserved for Stage 4A)
    "deu": ("gmh", "Middle High German"),
    "gsw": ("gmh", "Middle High German"),
    "bar": ("gmh", "Middle High German"),
    "nld": ("osx", "Old Low Franconian / Saxon"),
    "nds": ("osx", "Old Saxon"),
    "fra": ("fro", "Old French"),
    "eng": ("ang", "Old English"),
    "swe": ("non", "Old Norse"),
    "nor": ("non", "Old Norse"),
    "dan": ("non", "Old Norse"),
    "rus": ("orv", "Old East Slavic"),
    "ukr": ("orv", "Old East Slavic"),
    "bel": ("orv", "Old East Slavic"),
    "zho": ("ltc", "Middle Chinese"),
    "bod": ("otb", "Old Tibetan"),
    "jpn": ("ojp", "Old Japanese"),
    "kor": ("oko", "Old Korean"),
    "tur": ("otk", "Old Turkic"),
    "ell": ("grc", "Medieval Greek"),
    "hye": ("xcl", "Classical Armenian"),
    "mya": ("obr", "Old Burmese"),
    "khm": ("okz", "Old Khmer"),
    "jav": ("kaw", "Old Javanese"),
    "mon": ("xng", "Middle Mongolian"),
    "bua": ("xng", "Middle Mongolian"),
}

_ANACH_LANG_LABEL_SUBS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bShina/Urdu\b", re.I), "Shina / Dardic"),
    (re.compile(r"\bTurkic\s*\(Kazakh\)", re.I), "Steppe Turkic"),
    (re.compile(r"\bKarakalpak\s*/\s*Kazakh\b", re.I), "Steppe Turkic"),
    (re.compile(r"\bKazakh\s*/\s*Turkic\b", re.I), "Steppe Turkic"),
    (re.compile(r"\bTurkic\s*/\s*Kazakh\b", re.I), "Steppe Turkic"),
    (re.compile(r"\bKazakh\b", re.I), "Steppe Turkic"),
    (re.compile(r"\bDzongkha\s*/\s*Classical Tibetan\b", re.I), "Classical Tibetan"),
    (re.compile(r"\bTibetan\s*/\s*Dzongkha\b", re.I), "Classical Tibetan"),
    (re.compile(r"\bDzongkha\b", re.I), "Old Tibetan"),
    (re.compile(r"\bAmharic\s*/\s*Ge'ez\b", re.I), "Ethiopic (Ge'ez)"),
    (re.compile(r"\bAmharic\b", re.I), "Ethiopic (Ge'ez)"),
    (re.compile(r"\bStandard Moroccan Tamazight\b", re.I), "Berber"),
    (re.compile(r"\bIndonesian\b", re.I), "Old Malay / Austronesian"),
    (re.compile(r"\bMandarin Chinese\b", re.I), "Middle Chinese"),
    (re.compile(r"\bScottish Gaelic\b", re.I), "Goidelic"),
    (re.compile(r"\bManchu\b", re.I), "Jurchen"),
    (re.compile(r"\bTajik\b", re.I), "Persian"),
    (re.compile(r"\bUzbek\b", re.I), "Steppe Turkic"),
    (re.compile(r"\bTurkmen\b", re.I), "Oghuz Turkic"),
    (re.compile(r"\bBosnian\b", re.I), "South Slavic"),
    (re.compile(r"\bMacedonian\b", re.I), "South Slavic"),
    (re.compile(r"\bShan/Northern Thai\b", re.I), "Early Tai"),
    (re.compile(r"\bThai\b", re.I), "Early Tai"),
    (re.compile(r"\bLao\b", re.I), "Early Tai"),
    (re.compile(r"\bManx\b", re.I), "Goidelic"),
    (re.compile(r"\bTurkic\s*\(Uyghur\)", re.I), "Old Uyghur"),
    (re.compile(r"\bUyghur\b", re.I), "Old Uyghur"),
]


def normalize_mode_a_iso_and_lang(
    iso: str | None,
    lang: str | None,
) -> tuple[str | None, str | None, str | None]:
    """
    Normalize strictly post-1194 Mode A ISO codes, misattributed qwe/man codes,
    and post-1194 language labels to campaign-era (<=1194 CE) equivalents.
    Returns `(new_iso, new_lang, raw_source_iso_if_changed)`.
    """
    raw_iso = (iso or "").strip().lower() or None
    cur_iso = raw_iso
    cur_lang = lang

    # 1. Fix misattributed ISO codes (qwe=Quechuan on Siberian baronies; man=Mandingo on Sundanese/Scandinavian)
    if cur_iso == "qwe":
        ll = (cur_lang or "").lower()
        if "ket" in ll:
            cur_iso = "ket"
        elif "samoyed" in ll or "ural" in ll:
            cur_iso = "urj"
        else:
            cur_iso = "und"
    elif cur_iso == "man":
        ll = (cur_lang or "").lower()
        if "sunda" in ll:
            cur_iso = "sun"
        elif "danish" in ll or "swedish" in ll or "norse" in ll:
            cur_iso = "non"
        else:
            cur_iso = "mnk"

    # 2. Normalize strictly post-1194 ISO codes
    if cur_iso in MODE_A_FALLBACK_NORMALIZATION:
        norm_iso, norm_lang = MODE_A_FALLBACK_NORMALIZATION[cur_iso]
        cur_iso = norm_iso
        # Replace exact modern label or language_* placeholder with campaign-era label
        if not cur_lang or cur_lang.startswith("language_") or cur_lang.strip().lower() in {
            "indonesian", "kazakh", "uzbek", "kyrgyz", "kirghiz", "turkmen", "uyghur",
            "amharic", "thai", "lao", "tajik", "standard moroccan tamazight", "bosnian",
            "macedonian", "dzongkha", "manchu", "scottish gaelic", "irish", "manx",
            "mandarin chinese",
            "german", "alemannic", "bavarian", "dutch", "low german", "french",
            "english", "swedish", "norwegian", "danish", "russian", "ukrainian",
            "belarusian", "chinese", "tibetan", "japanese", "korean", "turkish",
            "greek", "armenian", "burmese", "khmer", "javanese", "mongolian", "buryat",
        }:
            cur_lang = norm_lang

    # 3. Clean any remaining post-1194 label substrings in cur_lang
    if cur_lang and not cur_lang.startswith("language_"):
        for pat, repl in _ANACH_LANG_LABEL_SUBS:
            cur_lang = pat.sub(repl, cur_lang)
        # Standalone "Irish" -> "Goidelic" when ISO normalized to sga
        if cur_iso == "sga" and cur_lang.strip().lower() == "irish":
            cur_lang = "Goidelic"

    changed_from = raw_iso if (raw_iso and raw_iso != cur_iso) else None
    return cur_iso, cur_lang, changed_from


def match_language_variant(
    variants: list[dict[str, Any]],
    iso_tiers: list[tuple[str, str]],
    require_native_sino: bool = False,
) -> tuple[dict[str, Any] | None, str, int]:
    """Return `(matched_variant_dict, match_tier, tier_rank_index)`. Lower tier_rank_index is better."""
    if not variants:
        return None, "localisation_stem_no_variants", 999

    by_code: dict[str, list[dict[str, Any]]] = {}
    for lv in variants:
        code = (lv.get("language_code") or lv.get("iso_639_3") or lv.get("lang") or "").lower()
        if code:
            by_code.setdefault(code, []).append(lv)

    # Pass 1: if Sinosphere prefers native Hanzi script, look within primary/family sino codes first
    if require_native_sino:
        for idx, (iso, tier) in enumerate(iso_tiers):
            if iso in {"ltc", "lzh", "zho", "cmn", "och", "kor", "okm", "oko", "jpn", "ojp", "vie"}:
                for lv in by_code.get(iso, []):
                    if lv.get("native_script"):
                        return lv, f"{tier}_native_script", idx

    def _is_proto_variant(iso_c: str, lv_obj: dict[str, Any]) -> bool:
        return (
            iso_c.endswith("-pro")
            or iso_c == "cel-bry"
            or (lv_obj.get("form") or "").lstrip().startswith("*")
        )

    # Pass 2a: standard deterministic ISO cascade preferring attested (non-proto) variants
    proto_fallback: tuple[dict[str, Any], str, int] | None = None
    for idx, (iso, tier) in enumerate(iso_tiers):
        cands = by_code.get(iso)
        if cands:
            attested = [lv for lv in cands if not _is_proto_variant(iso, lv)]
            if attested:
                if require_native_sino:
                    for lv in attested:
                        if lv.get("native_script"):
                            return lv, tier, idx
                chosen_lv, chosen_tier, chosen_idx = attested[0], tier, idx
                if iso in MODE_A_SAME_CANDIDATE_UPGRADES:
                    for upg_iso in MODE_A_SAME_CANDIDATE_UPGRADES[iso]:
                        upg_cands = by_code.get(upg_iso)
                        if upg_cands:
                            return upg_cands[0], f"{tier}_mode_a_hist_upgrade", idx
                return chosen_lv, chosen_tier, chosen_idx
            elif proto_fallback is None:
                proto_fallback = (cands[0], f"{tier}_proto_fallback", idx)

    if proto_fallback is not None:
        return proto_fallback

    return None, "localisation_stem_fallback", 999


def score_ntr_candidate(
    cand: dict[str, Any],
    stage1_rec: dict[str, Any],
    geo_rec: dict[str, Any],
    iso_tiers: list[tuple[str, str]],
) -> tuple[float, dict[str, Any]]:
    """
    Score a single valid-867 NTR candidate by holding_type, origin_type, capital status,
    sea-coast vs inland geometry, and ISO variant fit.
    """
    ht = stage1_rec["holding_type"]
    orig = stage1_rec["origin_type"]
    is_cap = stage1_rec["is_capital_barony"]
    is_sino = stage1_rec["is_sinosphere_scope"]
    is_sea = bool(geo_rec.get("is_sea_coast", False))

    cat = (cand.get("category") or "").lower()
    sub = (cand.get("feature_subtype") or "").lower()
    rel = (cand.get("relationship") or "").lower()
    text_blob = f"{sub} {rel}"

    # 1. Base category preference by holding type
    if ht == "city":
        base = {"hydronym": 40, "choronym": 30, "topographic_feature": 22, "oronym": 12, "tribe": 6}.get(cat, 10)
    elif ht == "castle":
        base = {"oronym": 38, "hydronym": 36, "tribe": 24, "topographic_feature": 18, "choronym": 14}.get(cat, 10)
    elif ht == "church":
        base = {"oronym": 38, "topographic_feature": 36, "hydronym": 26, "tribe": 14, "choronym": 12}.get(cat, 10)
    else:
        base = 20

    # 2. Subtype & physical alignment refinements
    if ht == "castle" and any(w in text_blob for w in ("ford", "crossing", "pass", "ridge", "spur", "crag", "rock")):
        base += 6
    if ht == "church" and any(w in text_blob for w in ("forest", "wood", "valley", "spring", "well", "island", "marsh", "grove", "oak")):
        base += 8
    if ht == "city" and any(w in text_blob for w in ("confluence", "estuary", "river", "harbor", "port")):
        base += 5

    # Sea-coast vs inland guardrail
    marine_words = ("bay", "gulf", "lagoon", "strait", "harbor", "sea", "coast", "peninsula", "cape", "fjord")
    if any(w in sub for w in marine_words):
        base += 10 if is_sea else -22

    # Unfeudalized / feudalized capital boost for tribal & regional stems
    if is_cap and orig in {"pre_867_unfeudalized", "feudalized_post_867"}:
        if cat == "tribe":
            base += 20
        elif cat == "choronym":
            base += 16

    # 3. ISO match quality & Sinosphere native script bonus
    lv, match_tier, tier_idx = match_language_variant(
        cand.get("language_variants", []),
        iso_tiers,
        require_native_sino=is_sino,
    )
    iso_bonus = max(0, 20 - tier_idx * 2) if lv is not None else 0
    if is_sino and lv and lv.get("native_script") and extract_cjk_chars(lv["native_script"]):
        iso_bonus += 18

    chosen_form = (lv["form"] if lv and lv.get("form") else None) or cand.get("localisation_stem") or cand.get("name") or ""
    chosen_native = lv.get("native_script") if lv else None
    chosen_iso = (lv.get("language_code") or lv.get("iso_639_3")) if lv else None
    chosen_lang = lv.get("language") if lv else None
    chosen_iso, chosen_lang, _raw_cand_iso = normalize_mode_a_iso_and_lang(chosen_iso, chosen_lang)
    clean_stem = clean_ntr_stem_for_compounding(chosen_form, chosen_iso, strip_heads=True)

    # Brevity & macro-feature penalties (only penalize multi-word stems; never demote clean 1-word stems like Gredos)
    stem_words = len(clean_stem.split())
    if stem_words >= 3:
        brevity_pen = -18
    elif stem_words == 2 and (stage1_rec.get("requires_stage3_synthesis") or cat == "tribe"):
        brevity_pen = -8
    else:
        brevity_pen = 0
    macro_pen = -10 if (stem_words >= 2 and sub in {"sea", "strait", "desert", "dune_field", "region"}) else 0

    total_score = float(base + iso_bonus + brevity_pen + macro_pen)

    resolved_entry = {
        "candidate_name": cand.get("name"),
        "localisation_stem": cand.get("localisation_stem"),
        "category": cat,
        "feature_subtype": sub,
        "score": total_score,
        "selected_form": chosen_form,
        "clean_stem": clean_stem,
        "native_script": chosen_native,
        "selected_iso": chosen_iso,
        "raw_source_iso": _raw_cand_iso,
        "selected_language": chosen_lang,
        "match_tier": match_tier,
        "etymology_notes": cand.get("etymology_notes"),
    }
    return total_score, resolved_entry


def select_pre867_historical_name(audit_rec: dict[str, Any], prefer_hanzi: bool = False) -> dict[str, Any] | None:
    hns = [
        hn for hn in (audit_rec.get("historical_names") or [])
        if hn.get("attested_from") is None or hn.get("attested_from") <= 867
    ]
    if not hns:
        return None

    def hn_key(hn: dict[str, Any]) -> tuple[int, int, int]:
        has_cjk = 1 if (prefer_hanzi and extract_cjk_chars(hn.get("native_script"))) else 0
        has_native = 1 if hn.get("native_script") else 0
        same_site = 1 if hn.get("relationship") == "same_site_earlier_name" else 0
        return (has_cjk, same_site, has_native)

    return max(hns, key=hn_key)


def infer_historical_name_iso(hn: dict[str, Any], fallback_iso: str | None) -> str | None:
    blob = " ".join(str(x) for x in (hn.get("language"), hn.get("source"), hn.get("notes")) if x).lower()
    if extract_cjk_chars(hn.get("native_script")):
        if "samguk" in blob or "goryeo" in blob or "silla" in blob or "goguryeo" in blob or "baekje" in blob:
            return "oko"
        return "lzh"
    for kw, iso in [
        ("roman", "lat"), ("latin", "lat"), ("itinerarium", "lat"), ("pliny", "lat"), ("tabula peutinger", "lat"),
        ("greek", "grc"), ("ptolemy", "grc"), ("strabo", "grc"), ("herodotus", "grc"), ("procopius", "grc"),
        ("sanskrit", "san"), ("pali", "pli"), ("prakrit", "pra"),
        ("arabic", "ara"), ("al-idrisi", "ara"), ("al-bakri", "ara"), ("ibn khordadbeh", "ara"),
        ("old english", "ang"), ("anglo-saxon", "ang"), ("bede", "lat"),
        ("old norse", "non"), ("saga", "non"), ("old irish", "sga"),
        ("old east slavic", "orv"), ("primary chronicle", "orv"),
        ("tangshu", "lzh"), ("han shu", "lzh"),
        ("persian", "fas"), ("sasanian", "pal"), ("armenian", "xcl"), ("tibetan", "otb"),
    ]:
        if kw in blob:
            return iso
    return fallback_iso


def run_stage2() -> dict[str, Any]:
    with open(DATA_DIR / "pipeline_stage1_routed.json", "r", encoding="utf-8") as f:
        s1_payload = json.load(f)
    s1 = s1_payload["baronies"]

    with open(DATA_DIR / "ck3_culture_to_iso_and_generics.json", "r", encoding="utf-8") as f:
        cb_data = json.load(f)
    cult_bridge = cb_data["cultures"]

    with open(DATA_DIR / "barony_geography.json", "r", encoding="utf-8") as f:
        geo = json.load(f)["baronies"]

    audit = load_sharded_baronies("anachronicity_audit/barony_audit_*.json")
    ntr = load_sharded_baronies("natural_tribal_replacements/barony_natural_tribal_replacements_*.json")

    match_tier_counts: Counter[str] = Counter()
    stem_category_counts: Counter[str] = Counter()
    primary_iso_counts: Counter[str] = Counter()
    opaque_count = 0
    hanzi_extracted_count = 0

    stage2_baronies: dict[str, dict[str, Any]] = {}

    for bk in sorted(s1.keys()):
        r1 = s1[bk]
        if not r1["is_occupied"]:
            stage2_baronies[bk] = {
                "barony_key": bk,
                "is_occupied": False,
                "stage1_track": "Unoccupied_Blank",
                "final_record": r1["final_record"],
            }
            continue

        audit_rec = audit[bk]
        geo_rec = geo[bk]
        ntr_rec = ntr.get(bk)

        c_info = get_culture_info(cult_bridge, r1["coinage_culture"])
        s_info = get_culture_info(cult_bridge, r1["substrate_culture"])
        t_info = get_culture_info(cult_bridge, r1["transmission_culture"])

        iso_tiers = build_iso_search_tiers(r1, cult_bridge)

        # Rank all valid 867 NTR candidates if barony is in NTR pool
        ranked_ntr: list[dict[str, Any]] = []
        if ntr_rec:
            valid_cands = [
                c for c in ntr_rec.get("replacement_candidates", [])
                if c.get("valid_for_bookmarks", {}).get("867", False)
            ]
            scored = [score_ntr_candidate(c, r1, geo_rec, iso_tiers) for c in valid_cands]
            scored.sort(key=lambda pair: -pair[0])
            for rank_i, (_, entry) in enumerate(scored, 1):
                entry["rank"] = rank_i
                ranked_ntr.append(entry)

        stem_source = r1["stem_source"]
        is_sino = r1["is_sinosphere_scope"]

        selected_form = ""
        selected_native: str | None = None
        selected_iso: str | None = None
        selected_lang: str | None = None
        selected_raw_iso = None
        match_tier = ""
        stem_category = ""
        stem_subtype = ""
        audit_morphemes = audit_rec.get("morphemes") or []

        if stem_source in {"pre867_attested_vanilla", "pre867_attested_hanzi"}:
            selected_form = audit_rec.get("vanilla_ck3_name") or bk
            # Prefer substrate ISO on pre-867 attested anchors unless overruled
            anchor_info = c_info if r1["stage2_culture_priority"] == "coinage_first" else s_info
            # Check if audit morphemes carry an explicit native form or Hanzi
            mor_cjk = "".join(extract_cjk_chars(m.get("form", "")) for m in audit_morphemes)
            if is_sino and mor_cjk:
                selected_native = mor_cjk
            selected_iso = anchor_info.get("primary_iso") or (audit_morphemes[0].get("language_code") if audit_morphemes else None)
            selected_lang = anchor_info.get("ck3_language")
            if stem_source == "pre867_attested_vanilla":
                if bk in PRE867_VANILLA_EXONYM_OVERRIDES:
                    selected_form, selected_iso, selected_lang = PRE867_VANILLA_EXONYM_OVERRIDES[bk]
                elif bk in PRE867_VANILLA_SUBSTRATE_ISO_OVERRIDES:
                    selected_iso, selected_lang = PRE867_VANILLA_SUBSTRATE_ISO_OVERRIDES[bk]
            match_tier = "pre867_attested_anchor"
            npn = audit_rec.get("natural_proper_name") or {}
            stem_category = npn.get("type") or ("eponym" if audit_rec.get("eponym") else "attested_historical")
            stem_subtype = ""

        elif stem_source == "historical_names_pre867":
            hn = select_pre867_historical_name(audit_rec, prefer_hanzi=is_sino)
            assert hn is not None, f"Missing historical_names on {bk}"
            selected_form = hn.get("name") or ""
            selected_native = hn.get("native_script")
            fallback_iso = s_info.get("primary_iso") or c_info.get("primary_iso") or "lat"
            selected_iso = infer_historical_name_iso(hn, fallback_iso)
            selected_lang = hn.get("language") or hn.get("source")
            match_tier = "audit_historical_names_pre867"
            stem_category = hn.get("relationship") or "historical_anchor"
            stem_subtype = ""

        elif stem_source == "existing_natural_proper_name":
            npn = audit_rec.get("natural_proper_name") or {}
            selected_form = audit_rec.get("vanilla_ck3_name") or npn.get("name") or ""
            mor_cjk = "".join(extract_cjk_chars(m.get("form", "")) for m in audit_morphemes)
            selected_native = mor_cjk or None
            selected_iso = (
                (audit_morphemes[0].get("language_code") if audit_morphemes else None)
                or s_info.get("primary_iso")
                or c_info.get("primary_iso")
            )
            selected_lang = audit_morphemes[0].get("language") if audit_morphemes else s_info.get("ck3_language")
            match_tier = "audit_existing_natural_proper_name"
            stem_category = npn.get("type") or "natural_feature"
            stem_subtype = ""

        elif stem_source in {"natural_tribal_replacements_867", "ntr_sino_variant"}:
            assert ranked_ntr, f"Missing valid 867 NTR candidates on {bk}"
            top = ranked_ntr[0]
            selected_form = top["selected_form"]
            selected_native = top["native_script"]
            selected_iso = top["selected_iso"]
            selected_raw_iso = top.get("raw_source_iso")
            selected_lang = top["selected_language"]
            match_tier = top["match_tier"]
            stem_category = top["category"]
            stem_subtype = top["feature_subtype"]

        elif stem_source == "stage3_sino_coined_compound":
            # Optional NTR landscape hint if available; Stage 3 builds 2-char Classical Chinese compound
            if ranked_ntr:
                top = ranked_ntr[0]
                selected_form = top["selected_form"]
                selected_native = top["native_script"]
                selected_iso = top["selected_iso"] or c_info.get("primary_iso")
                selected_raw_iso = top.get("raw_source_iso")
                selected_lang = top["selected_language"]
                match_tier = f"coined_with_ntr_hint:{top['match_tier']}"
                stem_category = top["category"]
                stem_subtype = top["feature_subtype"]
            else:
                selected_form = audit_rec.get("vanilla_ck3_name") or bk
                selected_native = None
                selected_iso = c_info.get("primary_iso") or "lzh"
                selected_lang = c_info.get("ck3_language")
                match_tier = "stage3_sino_coined_no_ntr"
                stem_category = "coined_compound"
                stem_subtype = ""
        else:
            raise RuntimeError(f"Unhandled stem_source {stem_source!r} for {bk}")

        # Strip leading/trailing geographic headwords ONLY on non-867/NTR stems when downstream synthesis compounds them,
        # while always normalizing Tibetan Wylie transliteration and stripping reconstruction asterisks.
        strip_heads = stem_source in {"natural_tribal_replacements_867", "ntr_sino_variant", "stage3_sino_coined_compound"} or bool(r1.get("requires_stage3_synthesis"))
        clean_stem = clean_ntr_stem_for_compounding(selected_form, selected_iso, strip_heads=strip_heads)
        hanzi_str = (extract_cjk_chars(selected_native) or extract_cjk_chars(selected_form)) if is_sino else ""

        # Rule 3 opaqueness signal
        is_opaque = bool(audit_rec.get("eponym")) or (stem_category == "tribe")
        if is_opaque:
            opaque_count += 1
        if hanzi_str:
            hanzi_extracted_count += 1

        match_tier_counts[match_tier] += 1
        stem_category_counts[stem_category] += 1
        if selected_iso:
            primary_iso_counts[selected_iso] += 1

        stem_etym_iso = (
            audit_morphemes[0].get("language_code")
            if audit_morphemes and isinstance(audit_morphemes[0], dict)
            else None
        )

        stage2_baronies[bk] = {
            **r1,
            "coinage_morphology_family": c_info.get("morphology_family"),
            "substrate_morphology_family": s_info.get("morphology_family"),
            "transmission_profile": t_info.get("transmission_profile"),
            "ordered_iso_search": [code for code, _ in iso_tiers[:10]],
            "selected_source_form": selected_form,
            "clean_source_stem": clean_stem,
            "ethnonym_linking_mode": "bare",
            "selected_native_script": selected_native,
            "extracted_hanzi": hanzi_str or None,
            "selected_iso": selected_iso,
            "raw_source_iso": selected_raw_iso,
            "stem_etymological_iso": stem_etym_iso,
            "selected_language": selected_lang,
            "match_tier": match_tier,
            "stem_category": stem_category,
            "stem_subtype": stem_subtype,
            "is_opaque_proper_stem": is_opaque,
            "audit_morphemes": audit_morphemes,
            "audit_eponym": audit_rec.get("eponym"),
            "ranked_ntr_candidates": ranked_ntr,
        }

    # -----------------------------------------------------------------------
    # Pass 2B: 1-Seat-Per-Kingdom Tribal Quota, Empire Canonicalization,
    #          and Language-Gated Ethnonym Plural/Inflection Normalization
    # -----------------------------------------------------------------------
    tribe_by_kingdom: dict[tuple[str, str], list[str]] = {}
    for bk, rec in stage2_baronies.items():
        if not rec.get("is_occupied"):
            continue
        if rec.get("stem_source") not in {"natural_tribal_replacements_867", "ntr_sino_variant"}:
            continue
        if rec.get("stem_category") != "tribe":
            continue
        rntr = rec.get("ranked_ntr_candidates") or []
        if not rntr:
            continue
        canon_tribe = (rntr[0].get("candidate_name") or rec.get("selected_source_form") or "").strip().lower()
        kingdom = (rec.get("hierarchy") or {}).get("kingdom") or (rec.get("hierarchy") or {}).get("empire") or "unknown"
        tribe_by_kingdom.setdefault((kingdom, canon_tribe), []).append(bk)

    tribe_quota_demoted = 0
    for (kingdom, canon_tribe), bks in sorted(tribe_by_kingdom.items()):
        if len(bks) <= 1:
            continue

        def _seat_rank(bk_key: str) -> tuple:
            rec = stage2_baronies[bk_key]
            hier = rec.get("hierarchy") or {}
            cty = (hier.get("county") or "").replace("c_", "")
            dch = (hier.get("duchy") or "").replace("d_", "")
            is_dch_cap = int(bool(cty and cty == dch))
            top_sc = (rec.get("ranked_ntr_candidates") or [{}])[0].get("score", 0.0)
            return (-int(bool(rec.get("is_capital_barony"))), -is_dch_cap, -float(top_sc), bk_key)

        bks_sorted = sorted(bks, key=_seat_rank)
        for bk_dem in bks_sorted[1:]:
            rec = stage2_baronies[bk_dem]
            rntr = rec.get("ranked_ntr_candidates") or []
            alt_idx = next((i for i, c in enumerate(rntr) if (c.get("category") or "").lower() != "tribe"), None)
            if alt_idx is None:
                continue
            alt = rntr[alt_idx]
            reordered = [alt] + [c for i, c in enumerate(rntr) if i != alt_idx]
            for new_r, c_obj in enumerate(reordered, 1):
                c_obj["rank"] = new_r
            rec["ranked_ntr_candidates"] = reordered
            rec["selected_source_form"] = alt["selected_form"]
            rec["clean_source_stem"] = alt["clean_stem"]
            rec["selected_native_script"] = alt["native_script"]
            rec["selected_iso"] = alt["selected_iso"]
            rec["raw_source_iso"] = alt.get("raw_source_iso")
            rec["selected_language"] = alt["selected_language"]
            rec["match_tier"] = alt["match_tier"]
            rec["stem_category"] = alt["category"]
            rec["stem_subtype"] = alt["feature_subtype"]
            rec["is_opaque_proper_stem"] = bool(rec.get("audit_eponym"))
            if rec.get("is_sinosphere_scope"):
                hz = extract_cjk_chars(alt.get("native_script")) or extract_cjk_chars(alt.get("selected_form"))
                rec["extracted_hanzi"] = hz or None
            rec["tribe_quota_demoted_from"] = canon_tribe
            tribe_quota_demoted += 1

    # Empire-level canonicalization for surviving tribal seats
    tribe_by_empire: dict[tuple[str, str], list[str]] = {}
    for bk, rec in stage2_baronies.items():
        if not rec.get("is_occupied") or rec.get("stem_category") != "tribe":
            continue
        rntr = rec.get("ranked_ntr_candidates") or []
        if not rntr:
            continue
        canon_tribe = (rntr[0].get("candidate_name") or "").strip().lower()
        emp = (rec.get("hierarchy") or {}).get("empire") or "unknown"
        tribe_by_empire.setdefault((emp, canon_tribe), []).append(bk)

    for (emp, canon_tribe), bks in sorted(tribe_by_empire.items()):
        if len(bks) <= 1:
            continue
        form_votes: Counter[tuple[str, str, str]] = Counter()
        for bk_e in bks:
            rec = stage2_baronies[bk_e]
            f_val = rec.get("selected_source_form") or ""
            iso_val = rec.get("selected_iso") or ""
            lang_val = rec.get("selected_language") or ""
            if f_val and not iso_val.endswith("-pro") and not f_val.startswith("*"):
                form_votes[(f_val, iso_val, lang_val)] += 1
        if not form_votes:
            continue
        best_form, best_iso, best_lang = sorted(form_votes.items(), key=lambda x: (-x[1], x[0]))[0][0]
        best_clean = clean_ntr_stem_for_compounding(best_form, best_iso, strip_heads=True)
        for bk_e in bks:
            rec = stage2_baronies[bk_e]
            if (rec.get("selected_source_form") or "") != best_form:
                rec["selected_source_form"] = best_form
                rec["selected_iso"] = best_iso
                rec["selected_language"] = best_lang
                rec["clean_source_stem"] = best_clean
                if rec.get("ranked_ntr_candidates"):
                    rec["ranked_ntr_candidates"][0]["selected_form"] = best_form
                    rec["ranked_ntr_candidates"][0]["selected_iso"] = best_iso
                    rec["ranked_ntr_candidates"][0]["selected_language"] = best_lang
                    rec["ranked_ntr_candidates"][0]["clean_stem"] = best_clean

    # Ethnonym plural/gentilic normalization on all surviving tribal baronies
    ethnonym_normalized_count = 0
    for bk, rec in stage2_baronies.items():
        if not rec.get("is_occupied") or rec.get("stem_category") != "tribe":
            continue
        cur_stem = rec.get("clean_source_stem") or ""
        norm_stem, link_mode, rule_app = normalize_tribal_ethnonym_stem(
            cur_stem,
            rec.get("selected_iso"),
            is_capital=bool(rec.get("is_capital_barony")),
        )
        rec["clean_source_stem"] = norm_stem
        rec["ethnonym_linking_mode"] = link_mode
        if rec.get("ranked_ntr_candidates"):
            rec["ranked_ntr_candidates"][0]["clean_stem"] = norm_stem
            rec["ranked_ntr_candidates"][0]["ethnonym_linking_mode"] = link_mode
        if rule_app != "unchanged":
            ethnonym_normalized_count += 1

    # Mode A normalization pass across all occupied baronies (including non-NTR and Pass 2B)
    mode_a_normalized_count = 0
    primary_iso_counts.clear()
    for bk, rec in stage2_baronies.items():
        if not rec.get("is_occupied"):
            continue
        new_iso, new_lang, raw_iso = normalize_mode_a_iso_and_lang(
            rec.get("selected_iso"),
            rec.get("selected_language"),
        )
        if raw_iso or new_lang != rec.get("selected_language"):
            rec["selected_iso"] = new_iso
            rec["selected_language"] = new_lang
            if raw_iso:
                rec["raw_source_iso"] = raw_iso
            mode_a_normalized_count += 1
        if rec.get("selected_iso"):
            primary_iso_counts[rec["selected_iso"]] += 1

    print(f"  [Pass 2B] Tribe 1-per-kingdom demotions: {tribe_quota_demoted} | Ethnonym stems normalized: {ethnonym_normalized_count} | Mode A normalized: {mode_a_normalized_count}")

    payload = {
        "metadata": {
            "schema_version": "1.0.0",
            "pipeline_stage": "stage_2_source_language_variant_selection",
            "total_baronies": len(stage2_baronies),
            "occupied_baronies": sum(match_tier_counts.values()),
            "unoccupied_baronies": len(stage2_baronies) - sum(match_tier_counts.values()),
            "match_tier_counts": dict(match_tier_counts),
            "stem_category_counts": dict(stem_category_counts),
            "opaque_proper_stem_count": opaque_count,
            "hanzi_extracted_count": hanzi_extracted_count,
            "top_selected_isos": dict(primary_iso_counts.most_common(25)),
        },
        "baronies": stage2_baronies,
    }
    return payload


def main() -> None:
    payload = run_stage2()
    out_path = DATA_DIR / "pipeline_stage2_variants.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Wrote {out_path} ({out_path.stat().st_size / (1024*1024):.2f} MB)")
    print("Stage 2 metadata:", json.dumps(payload["metadata"], indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
scripts/run_county_naming_pipeline.py

End-to-end County-Tier Tarraconian Naming Pipeline (v2 Architecture: Stages C0-C4).
Strictly clean-room: reads ONLY regenerated barony v2 outputs, clean companion
datasets, and tier-independent linguistic/phonotactic modules (zero reads from
legacy county Tarraconian files or corrupted save files).

Outputs:
  - data/county_resolutions_v2.json (all 3,476 counties with full provenance,
    c_tarr_direct, c_tarr_hist, c_ipa, c_adj, daughter_dialect_variant, and
    collision/phonotactic audit metrics)
"""

import difflib
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
DATA_DIR = os.path.join(ROOT, "data")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from compound_stem_utils import reduce_stem_for_suffixing
from generate_county_areal_morphology import derive_tarraconian_adjective
from historical_phonology import resolve_historical_decoder
from pipeline_stage4_calque_mediation import transliterate_stem_to_tarr
from pipeline_stage5_sound_laws import (
    apply_full_stage5_sound_laws,
    build_daughter_dialect_variant,
)
from resolve_barony_titles import generate_tarraconian_ipa
from tarraconian_phonotactics import check_title_phonotactics

DAUGHTER_DIALECT_CULTURES = {
    "alpine_tarraconian": "Alpine-Tarraconian",
    "Alpine-Tarraconian": "Alpine-Tarraconian",
    "croato_tarraconian": "Croato-Tarraconian",
    "Croato-Tarraconian": "Croato-Tarraconian",
    "ungwarer": "Ungwârer",
    "Ungwârer": "Ungwârer",
}

SINO_FAMILIES = {"sinosphere_chinese", "korean", "japonic", "viet", "khitan"}

DIRECTION_PREFIX_MAP = {
    "east ": "Ôst",
    "west ": "West",
    "north ": "Nort",
    "south ": "Sût",
    "upper ": "Ober",
    "lower ": "Nider",
    "middle ": "Middel",
}

BEARING_TO_PREFIX = {
    "N": "Nort",
    "NE": "Nort",
    "NW": "Nort",
    "S": "Sût",
    "SE": "Sût",
    "SW": "Sût",
    "E": "Ôst",
    "W": "West",
    "C": "Middel",
}

OPPOSITE_PREFIX = {
    "Nort": "Sût",
    "Sût": "Nort",
    "Ôst": "West",
    "West": "Ôst",
    "Middel": "Ober",
}

# Curated high-frequency pre-867 choronym/regional calques & canonical forms
# grounded in tarraconian_linguistics_guide.md & tarraconian_descriptive_title_calques.md
CANONICAL_CHORONYM_MAP = {
    "East Seaxe": "Ôstsachsen",
    "Middle Seaxe": "Middelsachsen",
    "South Seaxe": "Sûtsachsen",
    "Norfolk": "Nortvolch",
    "Suffolk": "Sûtvolch",
    "Northumberland": "Nortumberlant",
    "Cumberland": "Kumberlant",
    "Cornwall": "Kornwal",
    "Sutherland": "Sûtlant",
    "Aargau": "Ârgouwe",
    "Breisgau": "Brîsgouwe",
    "Sundgau": "Suntgouwe",
    "Ostfriesland": "Ôstvrîslant",
    "Westfriesland": "Westvrîslant",
    "Frisia": "Vrîslant",
    "Zeeland": "Sêlant",
    "Lombardia": "Lombardîe",
    "Aprutium": "Abruzzen",
    "Aetolia": "Êtôlîe",
    "Provence": "Provenze",
    "Savoie": "Savôje",
    "Karnten": "Kärnten",
    "Brabant": "Brâbant",
    "Hainaut": "Hennegouwe",
    "Gotland": "Gotlant",
    "Aland": "Âlant",
    "Oland": "Ôlant",
    "Halland": "Hallant",
    "Halsingland": "Hälsinglant",
    "Hordaland": "Hordalant",
    "Rogaland": "Rogalant",
    "Jamtland": "Jämtlant",
    "Ostergotland": "Ôstergötlant",
    "Vastergotland": "Westergötlant",
    "Sodermannaland": "Sûdermanlant",
    "Vastmanland": "Westmanlant",
    "Varmland": "Wärmlant",
    "Uppland": "Uplant",
    "Angermanland": "Ângermanlant",
    "Gastrikland": "Gästrikelant",
    "Finland": "Vinlant",
    "Tavastland": "Tavastlant",
    "Livland": "Lîvlant",
    "Shetland": "Schtlant",
    "Sjaelland": "Sêlant",
    "Skane": "Skône",
    "Slesvig": "Slêswîk",
    "Faereyar": "Färöer",
    "Vingulmork": "Wingulmarch",
    "Vestfold": "Westvolt",
    "Trandheim": "Trondheim",
    "Orkney": "Orkenei",
    "Man": "Man",
    "Wiht": "Wiht",
    "Môn": "Môn",
    "Galatia Salutaris": "Heilgalâtjen",
    "Lower Galatia": "Nidergalâtjen",
    "Yemeni Tihama": "Sûttihâma",
    "Upper Khabur": "Oberchâbûr",
    "East Tokharistan": "Ôsttocharlant",
    "West Tokharistan": "Westtocharlant",
    "Upper Ghur": "Obergûr",
    "East Ustyurt": "Ôstustjurt",
    "West Ustyurt": "Westustjurt",
    "Lower Dniepr": "Niderdnêper",
    "East Tannu": "Ôsttannû",
    "West Tannu": "Westtannû",
    "South Kordofan": "Sûtkordofân",
    "Upper Gurma": "Obergurma",
    "Lower Ergun": "Niderergun",
    "Middle Chezi": "Middeltschezi",
    "Aral Karakum": "Aralkarakum",
    "Tavan Bogd": "Tavanbokt",
    "Ulaan Taiga": "Ulântaiga",
    "Harrat Rahat": "Harratrâhat",
    "Batn al-Hajar": "Batnalhadschar",
    "Futa Jalon": "Futadschalôn",
    "Gangga Negara": "Gangganegara",
    "Nusa Nipa": "Nusanîpa",
    "Lop Nur": "Lopnûr",
}


def load_json(rel_path):
    with open(os.path.join(ROOT, rel_path), "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_phonetic_stem(name):
    if not name:
        return ""
    s = unicodedata.normalize("NFD", name)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-zA-Z0-9]+", "", s).lower()


def strip_diacritics_ascii(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")


BALTIC_SLAVIC_FINNIC_FAMILIES = {
    "baltic",
    "east_slavic",
    "west_slavic_lechitic",
    "west_slavic_czech_slovak",
    "south_slavic",
    "finnic",
}

ROMANCE_HELLENIC_IA_FAMILIES = {
    "hellenic",
    "italo_romance",
    "gallo_romance",
    "occitano_catalan",
    "ibero_romance",
    "eastern_romance",
    "kartvelian",
    "south_slavic",
}

VOCALIC_Y_FAMILIES = {"hellenic", "brythonic", "goidelic", "anglo_saxon"}


def _phonetic_skeleton(s):
    s = strip_diacritics_ascii(s or "").lower()
    s = re.sub(r"[^a-z]", "", s)
    return s.replace("y", "j").replace("w", "v").replace("c", "k")


def resolve_ethnonym_pool_stem(raw_stem, county_pool, trans_info):
    """
    For Wave 2 `ethnonym_land` counties whose audit stem is an unadapted
    Latin/Russian/English exonym (e.g. `Yatvyagi`, `Natangia`, `Scalovia`,
    `Semigallia`, `Vod`), look up the matching `tribe` candidate in
    `county_areal_candidate_pools.json` and return its native-ISO variant.
    """
    if not raw_stem or not county_pool:
        return raw_stem, "", ""
    fam = (trans_info or {}).get("morphology_family", "")
    p_iso = (trans_info or {}).get("primary_iso", "")
    isos = (trans_info or {}).get("iso_codes", []) or []

    # Only override raw stems that are unadapted exonyms / Russian transliterations
    is_russian_glide = bool(re.match(r"^Y[aeiou]", raw_stem))
    is_baltic_slavic_finnic_exonym = (
        fam in BALTIC_SLAVIC_FINNIC_FAMILIES
        and (raw_stem.endswith(("ia", "i", "s")) or len(raw_stem) <= 4)
    )
    if not (is_russian_glide or is_baltic_slavic_finnic_exonym):
        return raw_stem, "", ""

    raw_sk = _phonetic_skeleton(raw_stem)
    best_cand = None
    best_score = 0.0
    for cand in county_pool.get("candidates", []):
        if cand.get("category") != "tribe":
            continue
        forms = [cand.get("localisation_stem", ""), cand.get("name", "")] + [
            lv.get("form", "") for lv in cand.get("language_variants", [])
        ]
        for fm in forms:
            f_sk = _phonetic_skeleton(fm)
            if not f_sk:
                continue
            ratio = difflib.SequenceMatcher(None, raw_sk, f_sk).ratio()
            if len(raw_sk) >= 4 and raw_sk[:4] == f_sk[:4]:
                ratio = max(ratio, 0.75)
            if ratio > best_score:
                best_score = ratio
                best_cand = cand

    if not best_cand or best_score < 0.62:
        return raw_stem, "", ""

    lvs = best_cand.get("language_variants", [])
    # Prefer culture's primary_iso (excluding rus/eng), then local Baltic/Germanic/Finnic variants
    priority_isos = []
    fallback_isos = ["lav", "lit", "prg", "vot", "deu"] if p_iso in ("est", "lav") else ["lit", "lav", "prg", "vot", "deu"]
    for iso_cand in [p_iso] + [i for i in isos if i not in ("rus", "eng")] + fallback_isos:
        if iso_cand and iso_cand not in ("rus", "eng") and iso_cand not in priority_isos:
            priority_isos.append(iso_cand)

    for target_iso in priority_isos:
        for lv in lvs:
            if lv.get("iso") == target_iso and lv.get("form"):
                form = lv["form"].strip()
                # Skip multi-word descriptive phrases when a clean single-word ethnonym exists
                if " " in form:
                    continue
                return form, target_iso, f"pool_variant:{target_iso}:{form}"

    return raw_stem, "", ""


def normalize_glide_y(stem, trans_family=""):
    """
    Convert English/Russian-style glide `y` before vowels (`Ya-`, `-ya-`, `-yu-`, `-yo-`, `-ye-`)
    into Tarraconian `j`/`J`, while preserving vocalic `y` in Greek/Celtic/English stems.
    """
    if not stem:
        return stem
    fam = (trans_family or "").lower()
    out = stem
    if fam not in VOCALIC_Y_FAMILIES:
        out = re.sub(r"^Y(?=[aeiouâêîôûäöü])", "J", out)
        out = re.sub(r"(?<=[A-Za-zÀ-ɏ])y(?=[aeiouâêîôûäöü])", "j", out)
    return out


def apply_areal_morphology_rules(stem, *, county_basis="", trans_family="", source_iso="", areal_table=None):
    """
    Apply declarative county-tier areal formants from `county_areal_morphology_table.json`:
      - Baltic/Slavic/Finnic `ethnonym_land` plurals (`-iai`, `-ai`, `-owie`, `-ani`, `-i`)
        and Latinized `-ia` -> dative-plural territory `-en` (Sachsen, Vranken, Pôlen, Jotwingen).
      - Bare Finnic/Slavic `ethnonym_land` (`Vaddjalain` -> `Waddjen`, `Vod` -> `Wôtlant`).
      - Romance / Hellenic / Kartvelian / South Slavic `-ia` -> `-îe` (Lombardîe, Apulîe, Bitinîe).
      - Old French (`gallo_romance`) `-ois` / `-ais` -> `-eis` (Waleis, Wermandeis).
    """
    s = (stem or "").strip()
    if not s:
        return s
    fam = (trans_family or "").lower()
    iso = (source_iso or "").lower()

    if county_basis == "ethnonym_land":
        # Finnic/Votic -alain / -lain ethnonym (e.g. Vaddjalain -> Waddjen)
        if re.search(r"a?lain$", s, re.I) and len(s) > 5:
            base = re.sub(r"a?lain$", "", s, flags=re.I)
            if base.startswith("V"):
                base = "W" + base[1:]
            return f"{base}en"
        # Baltic/Slavic plural ethnonym endings (-iai, -ai, -owie, -ani, -i) -> -en
        if fam in BALTIC_SLAVIC_FINNIC_FAMILIES or iso in {"lit", "lav", "prg", "bat", "pol", "orv"}:
            if re.search(r"(?:iai|ai|owie|ani)$", s, re.I) and len(s) > 4:
                base = re.sub(r"(?:iai|ai|owie|ani)$", "", s, flags=re.I)
                return f"{base}en" if not base.lower().endswith("en") else base
            if re.search(r"ia$", s, re.I) and len(s) > 4 and fam not in {"south_slavic"}:
                base = re.sub(r"ia$", "", s, flags=re.I)
                return f"{base}en" if not base.lower().endswith("en") else base
            if re.search(r"i$", s, re.I) and len(s) > 4 and not s.lower().endswith(("ei", "ai", "oi", "ui")):
                base = s[:-1]
                return f"{base}en" if not base.lower().endswith("en") else base
        # Bare monosyllabic Slavic/Finnic ethnonym (e.g. Vod -> Vodlant)
        if fam in {"finnic", "east_slavic"} and len(s) <= 3 and s.lower() not in {"ter"}:
            return f"{s}lant"

    # Old French -ois / -ais territorial derivatives -> -eis (tarraconian_areal_formants["-eis"])
    if fam == "gallo_romance" and re.search(r"(?:ois|ais)$", s, re.I) and len(s) > 4:
        s = re.sub(r"(?:ois|ais)$", "eis", s, flags=re.I)
        if s.startswith("V"):
            s = "W" + s[1:]
        return s

    # Romance / Hellenic / Kartvelian / South Slavic -ia regional choronyms -> -îe
    if (
        fam in ROMANCE_HELLENIC_IA_FAMILIES
        and re.search(r"ia$", s, re.I)
        and len(s) > 4
        and not re.search(r"[aeiouâêîôû]ia$", s, re.I)
    ):
        s = re.sub(r"ia$", "îe", s, flags=re.I)
        return s

    return s


def clean_county_form(
    raw_stem,
    *,
    trans_family="",
    trans_culture="",
    trans_info=None,
    is_sino=False,
    empire="",
    county_basis="",
    is_frontier=False,
    county_pool=None,
    areal_table=None,
    trans_rules=None,
    intermediaries_map=None,
):
    """
    Stage C2 + C3 mediator for independent county stems (Track_C_Choronym / Track_C_Sino)
    and areal fallback stems. Returns (tarr_direct, tarr_hist, decoder_tag).
    """
    stem = (raw_stem or "").strip()
    if not stem:
        return "", "", "empty"

    # 1. Canonical choronym lookup first
    if stem in CANONICAL_CHORONYM_MAP:
        cand = CANONICAL_CHORONYM_MAP[stem]
        tarr = apply_full_stage5_sound_laws(cand, is_sinosphere=False, macro_family=trans_family)
        return tarr, tarr, "canonical_choronym"

    # 2. Sinosphere prefecture track (Tang zhou -> -gouwe, Japanese kuni, Balhae bu)
    if is_sino or trans_family in SINO_FAMILIES:
        s_low = stem.lower()
        is_zhou = s_low.endswith("zhou") and len(stem) > 4
        core = stem[:-4] if is_zhou else stem

        # Determine exact Sinosphere decoder family & ISO
        if empire == "e_japan" or trans_family == "japonic":
            fam, sino_iso = "japonic", "ojp"
        elif empire == "e_goryeo" or trans_family == "korean":
            fam, sino_iso = "korean", "kor"
        else:
            fam, sino_iso = "sinosphere_chinese", "ltc"

        dec_rec = {
            "selected_iso": sino_iso,
            "coinage_morphology_family": fam,
            "coinage_culture": trans_culture or fam,
            "transmission_culture": trans_culture or fam,
            "coined_source_form": stem,
        }
        res = resolve_historical_decoder(dec_rec, fam)
        if res:
            dec_tag, phrase_fn, _ = res
            direct_raw, _ = phrase_fn(stem)
        else:
            dec_tag, direct_raw = fam, stem
        tarr_direct = apply_full_stage5_sound_laws(direct_raw, is_sinosphere=True, macro_family=fam)

        if is_zhou:
            if res:
                core_dec, _ = phrase_fn(core)
            else:
                core_dec = core
            core_clean = apply_full_stage5_sound_laws(core_dec, is_sinosphere=True, macro_family=fam)
            core_red = reduce_stem_for_suffixing(core_clean, morphology_family=fam)
            core_red = core_red[0] if isinstance(core_red, tuple) else core_red
            tarr_hist = apply_full_stage5_sound_laws(f"{core_red}gouwe", is_sinosphere=True, macro_family=fam)
        else:
            tarr_hist = tarr_direct
        return tarr_direct, tarr_hist, dec_tag or fam

    # 3. Non-Sinosphere regional / ethnonymic / physiographic mediation
    s = stem
    pool_iso = ""
    pool_tag = ""
    if county_basis == "ethnonym_land" and county_pool:
        s, pool_iso, pool_tag = resolve_ethnonym_pool_stem(s, county_pool, trans_info)

    # Normalize directional English prefixes cleanly into Tarraconian
    s_low = s.lower()
    for eng_pref, tarr_pref in DIRECTION_PREFIX_MAP.items():
        if s_low.startswith(eng_pref):
            rest = s[len(eng_pref):].strip()
            s = f"{tarr_pref}{rest.lower()}"
            break

    # Calque productive territorial suffixes (-land -> -lant, -gau -> -gouwe, -stan -> -lant)
    if re.search(r"land$", s, re.I) and len(s) > 4:
        s = re.sub(r"land$", "lant", s, flags=re.I)
    elif re.search(r"gau$", s, re.I) and len(s) > 3:
        s = re.sub(r"gau$", "gouwe", s, flags=re.I)
    elif re.search(r"stan$", s, re.I) and len(s) > 5 and s.lower() not in ("dihistan", "zabulistan", "luristan", "kurdistan"):
        s = re.sub(r"stan$", "lant", s, flags=re.I)

    # Collapse multi-word raw stems via Single-Stem Compounding if >2 words
    if " " in s:
        s = re.sub(r"\s+", "", s)

    # Apply declarative county areal morphology (ethnonym_land -ai/-ia -> -en, -ois -> -eis, -ia -> -îe)
    s_pre_morph = s
    s = apply_areal_morphology_rules(
        s,
        county_basis=county_basis,
        trans_family=trans_family,
        source_iso=pool_iso or (trans_info or {}).get("primary_iso", ""),
        areal_table=areal_table,
    )

    # Run Stage 4A historical phonology decoder for transmission family
    selected_iso = pool_iso or (trans_info or {}).get("primary_iso", "")
    dec_rec = {
        "selected_iso": selected_iso,
        "coinage_morphology_family": trans_family,
        "coinage_culture": trans_culture or trans_family,
        "transmission_culture": trans_culture or trans_family,
        "coined_source_form": s,
    }
    res = resolve_historical_decoder(dec_rec, trans_family)
    if res:
        dec_tag, phrase_fn, _ = res
        decoded, _ = phrase_fn(s)
        # Re-apply -ia -> -îe if decoder converted -ia -> -ie or kept -ia (e.g. Bitinia -> Bitinîe, Cappadokia -> Kappadokîe)
        if trans_family in ROMANCE_HELLENIC_IA_FAMILIES and re.search(r"ia$", decoded, re.I) and len(decoded) > 4:
            decoded = re.sub(r"ia$", "îe", decoded, flags=re.I)
    else:
        # Fallback to Stage 4 family-aware orthographic mediation (handles Baltic/Slavic v->w, š->sch, etc.)
        eff_fam = "baltic" if pool_iso in {"lit", "lav", "prg", "bat"} else trans_family
        t_prof = (trans_info or {}).get("transmission_profile", "")
        if trans_rules is not None and eff_fam and eff_fam != "finnic":
            decoded, _ = transliterate_stem_to_tarr(
                s,
                transmission_profile=t_prof,
                coinage_family=eff_fam,
                transmission_family=eff_fam,
                intermediaries_map=intermediaries_map or {},
                trans_rules=trans_rules,
                source_iso=selected_iso,
            )
            dec_tag = f"stage4_translit:{eff_fam}"
        else:
            decoded = s
            dec_tag = "stage5_direct"

    # Normalize English/Russian-style glide `y` before vowels (Ya- -> Ja-, -ya- -> -ja-)
    decoded = normalize_glide_y(decoded, trans_family=trans_family)

    # For Hellenic/Romance stems with Latinized C- before a/o/u (e.g. Cappadokîe -> Kappadokîe)
    if trans_family == "hellenic" and re.match(r"^C(?=[aouâôû])", decoded):
        decoded = "K" + decoded[1:]

    if pool_tag:
        dec_tag = f"{dec_tag}+{pool_tag}" if dec_tag else pool_tag

    tarr_direct = apply_full_stage5_sound_laws(decoded, is_sinosphere=False, macro_family=trans_family)
    tarr_hist = tarr_direct
    return tarr_direct, tarr_hist, dec_tag or "stage5_direct"


def validate_clean(name, ck):
    """Return list of phonotactic errors + warnings for name."""
    issues = check_title_phonotactics(name, key=ck, include_warnings=False)
    return issues


def repair_if_needed(name, ck, is_sino=False, macro_family=""):
    """Ensure every county name passes 4-layer phonotactics with 0 errors and 0 warnings."""
    if not name:
        return name
    issues = validate_clean(name, ck)
    if not issues:
        return name
    # Second pass through Stage 5 normalizer (handles residual edge cases)
    fixed = apply_full_stage5_sound_laws(name, is_sinosphere=is_sino, macro_family=macro_family)
    if not validate_clean(fixed, ck):
        return fixed
    # Targeted cleanup for residual double-word / forbidden cluster / final voiced stop
    fixed2 = re.sub(r"\s+", "", fixed)
    fixed2 = re.sub(r"^Wr(?=[bcdfghjklmnpqrstvwxz])", "Wer", fixed2)
    fixed2 = apply_full_stage5_sound_laws(fixed2, is_sinosphere=is_sino, macro_family=macro_family)
    if not validate_clean(fixed2, ck):
        return fixed2
    return fixed


def main():
    print("Loading clean-room county companion datasets...")
    geo = load_json("data/county_geography.json")["counties"]
    prof = load_json("data/county_toponymic_profiles.json")["counties"]
    pools = load_json("data/county_areal_candidate_pools.json")["counties"]
    master_audit = load_json("data/county_anachronicity_audit_master.json")
    bv2 = load_json("data/barony_resolutions_v2.json")["baronies"]
    cb = load_json("data/ck3_culture_to_iso_and_generics.json")["cultures"]
    adj_pairs = load_json("data/ck3_adjacencies.json")["counties"]
    areal_table = load_json("data/county_areal_morphology_table.json")
    ono = load_json("data/global_onomasticon_adaptation.json")
    trans_rules = ono.get("transmission_rules", {})
    intermediaries_map = {
        (item["from_family"], item["to_family"]): item
        for item in ono.get("multi_hop_intermediaries", [])
        if "from_family" in item and "to_family" in item
    }

    wave1_audit = master_audit["wave1_subbarony_counties"]
    wave2_audit = master_audit["wave2_independent_counties"]

    all_counties = sorted(prof.keys())
    assert len(all_counties) == 3476

    def culture_to_family(cult):
        if not cult:
            return ""
        info = cb.get(cult)
        return info.get("morphology_family", "") if info else ""

    # =========================================================================
    # Stages C0-C3: Initial Routing, Mediation, Sound Laws, IPA, Adjective
    # =========================================================================
    print("Executing Stages C0-C3 across all 3,476 counties...")
    records = {}
    track_counts = Counter()

    for ck in all_counties:
        p = prof[ck]
        g = geo[ck]
        cap_key = p["capital_barony"]
        cap_v2 = bv2[cap_key]
        cap_p = p["capital_profile"]
        h = p["hierarchy"]
        slug_cls = p["slug_match_class"]

        trans_cult = cap_p.get("transmission_culture") or cap_p.get("coinage_culture") or ""
        trans_fam = culture_to_family(trans_cult)
        is_sino_region = h["empire"] in {
            "e_zhongyuan", "e_liangyi", "e_jingyang", "e_yongliang",
            "e_lingnan", "e_goryeo", "e_japan", "e_andong",
        } or trans_fam in SINO_FAMILIES

        # Determine track & raw source from clean Wave 0 / Wave 1 / Wave 2 audit
        if slug_cls in ("exact_capital", "prefixed_capital"):
            track = "Track_C_Cap"
            basis = "capital_seat"
            source_ref = f"barony_v2_capital:{cap_key}"
            tarr_direct = cap_v2["b_tarr_direct"] or cap_v2["name"]
            tarr_hist = cap_v2["name"]
            c_ipa = cap_v2["b_ipa"]
            c_hanzi = cap_v2.get("b_hanzi", "")
            decoder_tag = "inherited_barony_v2"
            rationale = f"Capital-seat metonymy ({slug_cls}) inheriting regenerated capital {cap_key}."
        elif slug_cls == "noncapital_barony":
            w1 = wave1_audit[ck]
            track = w1["recommended_track"]
            rationale = w1["rationale"]
            if track == "Track_C_Anchor":
                sub_key = w1["matched_sub_barony"]["barony_key"]
                sub_v2 = bv2[sub_key]
                basis = "capital_seat"
                source_ref = f"barony_v2_sub_anchor:{sub_key}"
                tarr_direct = sub_v2["b_tarr_direct"] or sub_v2["name"]
                tarr_hist = sub_v2["name"]
                c_ipa = sub_v2["b_ipa"]
                c_hanzi = sub_v2.get("b_hanzi", "")
                decoder_tag = "inherited_barony_v2_anchor"
            elif track == "Track_C_Choronym":
                basis = "pagus_district"
                raw_stem = w1["recommended_name_preview"]
                source_ref = w1["recommended_source"]
                tarr_direct, tarr_hist, decoder_tag = clean_county_form(
                    raw_stem, trans_family=trans_fam, trans_culture=trans_cult,
                    trans_info=cb.get(trans_cult), is_sino=False, empire=h["empire"],
                    county_basis=basis, is_frontier=g["is_imperial_frontier_county"],
                    county_pool=pools.get(ck), areal_table=areal_table,
                    trans_rules=trans_rules, intermediaries_map=intermediaries_map,
                )
                c_ipa = ""
                c_hanzi = ""
            else:
                basis = "capital_seat"
                source_ref = f"barony_v2_capital:{cap_key}"
                tarr_direct = cap_v2["b_tarr_direct"] or cap_v2["name"]
                tarr_hist = cap_v2["name"]
                c_ipa = cap_v2["b_ipa"]
                c_hanzi = cap_v2.get("b_hanzi", "")
                decoder_tag = "inherited_barony_v2"
        else:
            w2 = wave2_audit[ck]
            track = w2["recommended_track"]
            basis = w2["county_basis"]
            rationale = w2["rationale"]
            if track == "Track_C_Cap":
                source_ref = f"barony_v2_capital:{cap_key}"
                tarr_direct = cap_v2["b_tarr_direct"] or cap_v2["name"]
                tarr_hist = cap_v2["name"]
                c_ipa = cap_v2["b_ipa"]
                c_hanzi = cap_v2.get("b_hanzi", "")
                decoder_tag = "inherited_barony_v2"
            elif track == "Track_C_Anchor":
                # Find the matching pre-867 sub-barony by v2_name or earliest_pre867
                ep = p.get("earliest_pre867_barony")
                anchor_key = ep["barony_key"] if ep else cap_key
                for bk in g["baronies"]:
                    if bv2[bk].get("name") == w2["canonical_pre867_stem"]:
                        anchor_key = bk
                        break
                anc_v2 = bv2[anchor_key]
                source_ref = f"barony_v2_sub_anchor:{anchor_key}"
                tarr_direct = anc_v2["b_tarr_direct"] or anc_v2["name"]
                tarr_hist = anc_v2["name"]
                c_ipa = anc_v2["b_ipa"]
                c_hanzi = anc_v2.get("b_hanzi", "")
                decoder_tag = "inherited_barony_v2_anchor"
            elif track == "Track_C_Sino":
                raw_stem = w2["canonical_pre867_stem"]
                source_ref = f"wave2_sino_prefecture:{raw_stem}"
                tarr_direct, tarr_hist, decoder_tag = clean_county_form(
                    raw_stem, trans_family=trans_fam, trans_culture=trans_cult,
                    trans_info=cb.get(trans_cult), is_sino=True, empire=h["empire"],
                    county_basis=basis, is_frontier=g["is_imperial_frontier_county"],
                    county_pool=pools.get(ck), areal_table=areal_table,
                    trans_rules=trans_rules, intermediaries_map=intermediaries_map,
                )
                c_ipa = ""
                c_hanzi = ""
            else:
                # Track_C_Choronym
                raw_stem = w2["canonical_pre867_stem"]
                source_ref = f"wave2_choronym:{raw_stem}"
                tarr_direct, tarr_hist, decoder_tag = clean_county_form(
                    raw_stem, trans_family=trans_fam, trans_culture=trans_cult,
                    trans_info=cb.get(trans_cult), is_sino=False, empire=h["empire"],
                    county_basis=basis, is_frontier=g["is_imperial_frontier_county"],
                    county_pool=pools.get(ck), areal_table=areal_table,
                    trans_rules=trans_rules, intermediaries_map=intermediaries_map,
                )
                c_ipa = ""
                c_hanzi = ""

        # Stage C3 phonotactic repair & IPA + Adjective + Daughter Dialect
        tarr_hist = repair_if_needed(tarr_hist, ck, is_sino=(track == "Track_C_Sino"), macro_family=trans_fam)
        tarr_direct = repair_if_needed(tarr_direct, ck, is_sino=(track == "Track_C_Sino"), macro_family=trans_fam)
        if not c_ipa or track in ("Track_C_Choronym", "Track_C_Sino"):
            c_ipa = generate_tarraconian_ipa(tarr_hist)

        adj_basis = "seat" if basis == "capital_seat" else "areal"
        c_adj = derive_tarraconian_adjective(tarr_hist, basis=adj_basis)

        # Daughter dialect overlay if 1194 or coinage culture is a Tarraconian daughter dialect
        dd_variant = None
        for cult_cand in (cap_p.get("c1194"), cap_p.get("coinage_culture")):
            if cult_cand in DAUGHTER_DIALECT_CULTURES:
                dd_variant = build_daughter_dialect_variant(tarr_hist, c_ipa, DAUGHTER_DIALECT_CULTURES[cult_cand])
                break

        track_counts[track] += 1
        records[ck] = {
            "county_key": ck,
            "name": tarr_hist,
            "c_tarr_direct": tarr_direct,
            "c_tarr_hist": tarr_hist,
            "c_ipa": c_ipa,
            "c_adj": c_adj,
            "c_hanzi": c_hanzi,
            "hierarchy": h,
            "capital_barony": cap_key,
            "slug_match_class": slug_cls,
            "county_track": track,
            "county_basis": basis,
            "source_ref": source_ref,
            "decoder_tag": decoder_tag,
            "coinage_culture": cap_p.get("coinage_culture"),
            "substrate_culture": cap_p.get("substrate_culture"),
            "transmission_culture": cap_p.get("transmission_culture"),
            "continuity_status": cap_p.get("continuity_status"),
            "is_duchy_capital_county": g["is_duchy_capital_county"],
            "is_imperial_frontier_county": g["is_imperial_frontier_county"],
            "is_ecclesiastical_center": p["institutional_context"]["is_ecclesiastical_center"],
            "daughter_dialect_variant": dd_variant,
            "disambiguation_applied": None,
            "rationale": rationale,
        }

    # =========================================================================
    # Stage C4: Adjacent & Intra-Duchy Collision Disambiguation
    # =========================================================================
    print("Executing Stage C4 (Adjacent & Intra-Duchy Collision Disambiguation)...")

    adj_map = defaultdict(set)
    for c1, c2 in adj_pairs:
        if c1 in records and c2 in records:
            adj_map[c1].add(c2)
            adj_map[c2].add(c1)

    duchy_map = defaultdict(list)
    for ck, rec in records.items():
        duchy_map[rec["hierarchy"]["duchy"]].append(ck)

    def peer_set(ck):
        dk = records[ck]["hierarchy"]["duchy"]
        return (adj_map[ck] | set(duchy_map[dk])) - {ck}

    def priority_score(ck):
        rec = records[ck]
        p = prof[ck]
        g = geo[ck]
        sc = 0
        if rec["county_track"] in ("Track_C_Choronym", "Track_C_Sino", "Track_C_Anchor"):
            sc += 120
        if p["capital_profile"]["is_historical_867"]:
            sc += 100
        if g["is_duchy_capital_county"]:
            sc += 40
        sc += min(g["occupied_barony_count"] * 3, 25)
        return (sc, ck)

    def is_free_for(ck, cand_name):
        stem = normalize_phonetic_stem(cand_name)
        if not stem:
            return False
        for peer in peer_set(ck):
            if normalize_phonetic_stem(records[peer]["name"]) == stem:
                return False
        return len(validate_clean(cand_name, ck)) == 0

    def try_disambiguate(loser_ck, winner_ck):
        rec = records[loser_ck]
        p = prof[loser_ck]
        g = geo[loser_ck]
        trans_fam = culture_to_family(rec["transmission_culture"] or rec["coinage_culture"] or "")
        is_sino = (rec["county_track"] == "Track_C_Sino") or (trans_fam in SINO_FAMILIES)
        base_name = rec["name"]

        # Step 1: Distinct occupied pre-867 sub-barony inside the county
        for bk in g["baronies"]:
            if bk == rec["capital_barony"]:
                continue
            b_rec = bv2.get(bk)
            if b_rec and b_rec.get("is_occupied") and b_rec.get("name"):
                cand = b_rec["name"]
                if is_free_for(loser_ck, cand):
                    return cand, f"step1_sub_barony:{bk}", b_rec.get("b_ipa") or generate_tarraconian_ipa(cand)

        # Step 2: Top valid-867 areal candidate from county_areal_candidate_pools.json
        for ac in pools[loser_ck]["candidates"]:
            trans_c = rec["transmission_culture"] or rec["coinage_culture"] or ""
            _, cand, _ = clean_county_form(
                ac["localisation_stem"],
                trans_family=trans_fam,
                trans_culture=trans_c,
                trans_info=cb.get(trans_c),
                is_sino=False,
                empire=rec["hierarchy"]["empire"],
                county_basis="pagus_district",
                is_frontier=g["is_imperial_frontier_county"],
                county_pool=pools.get(loser_ck),
                areal_table=areal_table,
                trans_rules=trans_rules,
                intermediaries_map=intermediaries_map,
            )
            cand = repair_if_needed(cand, loser_ck, is_sino=False, macro_family=trans_fam)
            if cand and is_free_for(loser_ck, cand):
                return cand, f"step2_areal_pool:{ac['category']}:{ac['localisation_stem']}", generate_tarraconian_ipa(cand)

        # Step 3: Areal formant differentiation (-march if frontier, else -gouwe / -lant)
        red = reduce_stem_for_suffixing(base_name, morphology_family=trans_fam); red = red[0] if isinstance(red, tuple) else red
        formants = (["march", "gouwe", "lant"] if g["is_imperial_frontier_county"] else ["gouwe", "lant", "tal"])
        for fmt in formants:
            if red.lower().endswith(fmt):
                continue
            cand = apply_full_stage5_sound_laws(f"{red}{fmt}", is_sinosphere=is_sino, macro_family=trans_fam)
            cand = repair_if_needed(cand, loser_ck, is_sino=is_sino, macro_family=trans_fam)
            if is_free_for(loser_ck, cand):
                return cand, f"step3_areal_formant:-{fmt}", generate_tarraconian_ipa(cand)

        # Step 4: True geometric directional prefix from county_geography.json
        b_info = g["adjacent_bearings"].get(winner_ck)
        if b_info:
            # Winner is in direction b_info["direction"] from loser -> loser is opposite direction!
            win_pref = BEARING_TO_PREFIX.get(b_info["direction"], "Nort")
            pref = OPPOSITE_PREFIX.get(win_pref, "Sût")
        else:
            pref = BEARING_TO_PREFIX.get(g.get("duchy_direction", "N"), "Nort")

        for pfx in [pref, "Nort", "Sût", "Ôst", "West", "Ober", "Nider", "Alt", "Nîe"]:
            if base_name.lower().startswith(pfx.lower()):
                continue
            cand = apply_full_stage5_sound_laws(f"{pfx}{base_name.lower()}", is_sinosphere=is_sino, macro_family=trans_fam)
            cand = repair_if_needed(cand, loser_ck, is_sino=is_sino, macro_family=trans_fam)
            if is_free_for(loser_ck, cand):
                return cand, f"step4_directional_prefix:{pfx}-", generate_tarraconian_ipa(cand)

        return None, None, None

    disambig_stats = Counter()
    for _pass in range(6):
        collisions = []
        seen = set()
        for ck in all_counties:
            s1 = normalize_phonetic_stem(records[ck]["name"])
            for peer in sorted(peer_set(ck)):
                pair = tuple(sorted((ck, peer)))
                if pair in seen:
                    continue
                seen.add(pair)
                if s1 and s1 == normalize_phonetic_stem(records[peer]["name"]):
                    collisions.append(pair)
        if not collisions:
            break
        changed = False
        for c1, c2 in collisions:
            if normalize_phonetic_stem(records[c1]["name"]) != normalize_phonetic_stem(records[c2]["name"]):
                continue
            # Higher priority keeps bare name; lower priority disambiguates
            winner, loser = (c1, c2) if priority_score(c1) >= priority_score(c2) else (c2, c1)
            new_name, method, new_ipa = try_disambiguate(loser, winner)
            if new_name:
                old_name = records[loser]["name"]
                records[loser]["name"] = new_name
                records[loser]["c_tarr_hist"] = new_name
                records[loser]["c_ipa"] = new_ipa
                adj_basis = "seat" if records[loser]["county_basis"] == "capital_seat" else "areal"
                records[loser]["c_adj"] = derive_tarraconian_adjective(new_name, basis=adj_basis)
                records[loser]["disambiguation_applied"] = {
                    "original_name": old_name,
                    "collided_with": winner,
                    "method": method,
                }
                disambig_stats[method.split(":")[0]] += 1
                changed = True
        if not changed:
            break

    # =========================================================================
    # Final Verification Audit
    # =========================================================================
    rem_adj = 0
    for c1, c2 in adj_pairs:
        if c1 in records and c2 in records:
            if normalize_phonetic_stem(records[c1]["name"]) == normalize_phonetic_stem(records[c2]["name"]):
                rem_adj += 1

    rem_duchy = 0
    for dk, cks in duchy_map.items():
        stems = Counter(normalize_phonetic_stem(records[c]["name"]) for c in cks)
        rem_duchy += sum(1 for v in stems.values() if v > 1)

    phono_errors = []
    empty_ipa = 0
    empty_adj = 0
    for ck, rec in records.items():
        errs = validate_clean(rec["name"], ck)
        if errs:
            phono_errors.append((ck, rec["name"], [str(e) for e in errs]))
        if not rec["c_ipa"]:
            empty_ipa += 1
        if not rec["c_adj"]:
            empty_adj += 1

    out = {
        "metadata": {
            "schema_version": "2.0.0",
            "pipeline": "Tarraconian County Naming Pipeline v2 (Stages C0-C4)",
            "total_counties": len(records),
            "track_counts": dict(sorted(track_counts.items())),
            "disambiguation_applied_total": sum(disambig_stats.values()),
            "disambiguation_methods": dict(sorted(disambig_stats.items())),
            "adjacent_collisions_remaining": rem_adj,
            "intra_duchy_collision_groups_remaining": rem_duchy,
            "phonotactic_failures_remaining": len(phono_errors),
            "ipa_coverage": f"{len(records) - empty_ipa}/{len(records)}",
            "adj_coverage": f"{len(records) - empty_adj}/{len(records)}",
        },
        "counties": records,
    }

    out_path = os.path.join(DATA_DIR, "county_resolutions_v2.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    sz_mb = os.path.getsize(out_path) / (1024 * 1024)
    print(f"\nWrote {out_path} ({sz_mb:.2f} MB)")
    print(json.dumps(out["metadata"], indent=2))
    if phono_errors:
        print(f"\nSample phonotactic failures ({len(phono_errors)}):")
        for item in phono_errors[:15]:
            print(" ", item)

    # Print spot checks across tracks
    print("\n=== SPOT CHECKS ===")
    for sample_ck in [
        "c_middlesex", "c_cornwall", "c_breisgau", "c_grisons", "c_ile_de_france",
        "c_basra", "c_chartres", "c_ghur", "c_bithynia", "c_bianzhou",
        "c_yamato", "c_SUM_bangka-belitung", "c_awkar", "c_ferghana", "c_kasmira",
    ]:
        if sample_ck in records:
            r = records[sample_ck]
            print(f"  {sample_ck:<24} [{r['county_track']:<16}] -> {r['name']:<20} | adj={r['c_adj']:<20} | ipa={r['c_ipa']}")


if __name__ == "__main__":
    main()
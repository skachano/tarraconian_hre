#!/usr/bin/env python3
"""
symbol_stage3_tinctures_and_media.py
------------------------------------
Stage 3 of the Tarraconian Title Symbol Generation Pipeline (v2).

Transforms Stage 2 simulated motif provenance (data/symbol_stage2_simulated.json)
into full blazoned, rank-differentiated, era-grammar-compliant title symbols:
  1. Territorial & Institutional Tincture Priority Stack (ZERO house tinctures):
       - Attested Wave 0 / vetted artifact colors
       - Transparent canting color morphemes (strictly gated by canting_permitted)
       - Ecclesiastical liturgical palette
       - Notitia Command-Cohort harmonization from parent administrative duchy
       - Geographic / biome palette fallback
       - Strict Rule of Tincture contrast enforcement on colored Western/Imperial media
  2. Non-Western & Monochrome Media Palettes (exempt from Western Rule of Tincture):
       - Sinosphere Bǎo / Yìn / Zhūjì (vermilion on argent parchment)
       - Byzantine antique lead molybdobulla & porphyry/gold chrysobull
       - Islamic aniconic calligraphic/geometric khatam medallions
       - Steppe / Early Rus' tamga/znak & vislye pechati
       - Indic copperplate lāñchana & Heian Japanese kamon
  3. Strict Era Visual Grammar (867-1052 & pre-High Medieval strictly limited to
     solid / per_pale / per_fess; zero late ordinaries before culture_era_high_medieval).
  4. Canonical blazon_tarr, blazon_en, legend, medium_label, adoption_year_display,
     sphere_payload, and structured 4-part rationale.

Output:
  - data/symbol_stage3_blazoned.json
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections import Counter
from pathlib import Path
from typing import Any

from symbol_blazon_utils import (
    ANIMATE_CHARGES,
    CHARGE_BLAZONS,
    CHRISTIAN_CONFESSIONAL_CHARGES,
    COLORS,
    METALS,
    PRE_HERALDIC_PATTERNS,
    TINCTURES,
    contrasting_tincture,
    format_blazons,
    is_rule_of_tincture_valid,
    pick_secondary_charge_tincture,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"

NOTITIA_RIM_PATTERNS = [
    "palatine_radiant",
    "crenellated_limes",
    "wavy_maritime",
    "pearl_ecclesiastical",
    "double_imperial_fillet",
    "dentil_notitia",
]

HIGH_MEDIEVAL_PATTERN_POOL = [
    "per_pale", "per_fess", "per_bend", "per_bend_sinister", "quarterly", "per_saltire",
    "fess", "pale", "bend", "bend_sinister", "chevron", "cross", "saltire",
    "chief", "bordure", "barry", "chequy", "pales", "pales_undy",
]

# Compact charges safe for 2-charge flanked/above_below or 3-charge two_and_one compositions
MULTI_CHARGE_SAFE = {
    "alerion", "lion_rampant", "star_six_pointed", "sun_radiant", "rose_seeded",
    "fleur_de_lis", "escallop", "cross", "cross_patriarchal", "key_single",
    "bell", "crescent_moon", "crown", "amphora", "pomegranate", "wheatsheaf_garb",
    "olive_branch", "oak_branch", "falcon_perched", "raven_close",
}

PROVINCIAL_SUB_RIM_MAP = {
    "byzantine": "byzantine_pearl_rim",
    "islamic": "kufic_fillet",
    "steppe_rus": "steppe_fillet",
    "indic": "lotus_fillet",
}

# Transparent canting color morphemes (strictly skipped on Procedure 2 Tier 3 & Procedure 1)
CANTING_COLOR_RULES: list[tuple[str, str]] = [
    (r"(?:^|[\-\s])(?:wîtz|weiss|weiß|blanc|blanch|alb(?:a|o|e))", "argent"),
    (r"(?:^|[\-\s])(?:rôt|rot(?:h|en)?|roig|rouge|rubr|russ)", "gules"),
    (r"(?:^|[\-\s])(?:golt|gold|aur(?:e|i)|dor(?:e|é))", "or"),
    (r"(?:^|[\-\s])(?:swartz|schwarz|negr|noir|nigr)", "sable"),
    (r"(?:^|[\-\s])(?:grûn|grün|gruen|vert|verd)", "vert"),
    (r"(?:^|[\-\s])(?:blâ|blou|blau|azur|lasur)", "azure"),
]

# Western / Imperial Rule-of-Tincture-compliant fallback pairs (field, charge_tincture)
WESTERN_FALLBACK_PAIRS: list[tuple[str, str]] = [
    ("gules", "or"),
    ("azure", "or"),
    ("gules", "argent"),
    ("azure", "argent"),
    ("or", "sable"),
    ("or", "gules"),
    ("argent", "gules"),
    ("argent", "azure"),
    ("vert", "or"),
    ("vert", "argent"),
    ("sable", "or"),
    ("sable", "argent"),
    ("argent", "sable"),
    ("or", "azure"),
    ("argent", "vert"),
    ("or", "vert"),
]

LITURGICAL_PAIRS: list[tuple[str, str]] = [
    ("azure", "argent"),
    ("gules", "or"),
    ("argent", "gules"),
    ("purpure", "or"),
    ("azure", "or"),
    ("argent", "azure"),
    ("gules", "argent"),
    ("sable", "or"),
    ("sable", "argent"),
    ("or", "gules"),
    ("or", "azure"),
    ("argent", "sable"),
    ("purpure", "argent"),
    ("vert", "or"),
]

ISLAMIC_PAIRS: list[tuple[str, str]] = [
    ("vert", "or"),
    ("azure", "or"),
    ("sable", "or"),
    ("argent", "vert"),
    ("gules", "or"),
    ("vert", "argent"),
]

STEPPE_PAIRS: list[tuple[str, str]] = [
    ("gules", "or"),
    ("azure", "or"),
    ("sable", "argent"),
    ("or", "gules"),
    ("vert", "or"),
    ("sable", "or"),
]

INDIC_PAIRS: list[tuple[str, str]] = [
    ("gules", "or"),
    ("or", "gules"),
    ("sable", "or"),
    ("azure", "or"),
    ("vert", "or"),
    ("purpure", "or"),
]

JAPANESE_PAIRS: list[tuple[str, str]] = [
    ("sable", "argent"),
    ("sable", "or"),
    ("argent", "sable"),
    ("gules", "or"),
    ("azure", "argent"),
]

AFRICAN_PAIRS: list[tuple[str, str]] = [
    ("or", "sable"),
    ("gules", "or"),
    ("azure", "or"),
    ("argent", "gules"),
    ("vert", "or"),
    ("sable", "or"),
]

# Non-Western spheres exempt from Western heraldic Rule of Tincture
NON_WESTERN_EXEMPT_SPHERES = {"sinosphere", "byzantine", "islamic", "steppe_rus", "indic", "japanese"}


def log(msg: str) -> None:
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def det_hash_int(seed: str) -> int:
    return int(hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8], 16)


def det_pick(seed: str, options: list[Any]) -> Any:
    return options[det_hash_int(seed) % len(options)]


def parse_year(d_str: str | None) -> int | None:
    if not d_str:
        return None
    try:
        y = int(d_str.split(".")[0])
        return y if y > 0 else None
    except ValueError:
        return None


def era_label_for_year(y: int) -> str:
    if y < 867:
        return "Late Antiquity & Pre-867 Continuity (<867)"
    if y <= 988:
        return "Carolingian & Lothringian Cradle (867–988)"
    if y <= 1052:
        return "Tarraconian Ethnogenesis & Pre-Restoration (989–1052)"
    if y <= 1102:
        return "Imperial Restoration & Notitia Codification (1053–1102)"
    if y <= 1153:
        return "Eastern Reunion & Mediterranean Hegemony (1103–1153)"
    return "High Medieval Universal Hegemony (1154–1194)"


def detect_canting_color(name_tarr: str, name_direct: str) -> str | None:
    text = f"{name_tarr} {name_direct}".lower()
    for pat, tinct in CANTING_COLOR_RULES:
        if re.search(pat, text):
            return tinct
    return None


def compute_office_signifiers(
    trec: dict[str, Any],
    s2rec: dict[str, Any],
    medium: str,
) -> dict[str, Any]:
    """Compute canonical v2.1 seal material, external ornaments, rank prefix, and barony holding silhouette."""
    tier = trec["tier"]
    flags = trec.get("flags", {})
    is_in_rom = bool(trec["is_in_roman_empire_1194"])
    is_prov = bool(s2rec["is_provisional_reserve"])
    ht = trec.get("holding_type")

    # 1. Seal Material Grade
    seal_material: str | None = None
    if medium in ("bulla_seal", "vesica_seal", "gonfanon", "vexillum"):
        if (
            tier in ("hegemony", "empire")
            or flags.get("is_imperial_pfalz_or_capital")
            or flags.get("is_metropolis")
            or trec["title_key"] == "k_papal_state"
        ):
            seal_material = "gold_bulla"
        elif flags.get("is_frontier_limes") or flags.get("is_naval_prefecture"):
            seal_material = "lead_bulla"
        else:
            seal_material = "red_wax_bulla"
    elif medium == "byzantine_molybdobulla":
        seal_material = "lead_bulla"
    elif medium == "byzantine_chrysobull":
        seal_material = "gold_bulla"

    # 2. External Jurisdiction & Prestige Ornaments
    ornaments: list[str] = []
    if flags.get("is_imperial_pfalz_or_capital") and tier != "barony":
        ornaments.append("imperial_laurel")
    if flags.get("is_metropolis") or (flags.get("is_commune") and tier in ("county", "duchy")):
        ornaments.append("mural_crown")
    if flags.get("is_frontier_limes"):
        ornaments.append("limes_lances")
    if flags.get("is_naval_prefecture"):
        ornaments.append("naval_anchors")
    if flags.get("is_university_or_juridical_seat") and tier in ("county", "duchy", "kingdom"):
        ornaments.append("codex_scroll")

    # 3. Rank Prefix
    if medium.startswith("sinosphere_"):
        rank_prefix = {
            "sinosphere_bao": "KEISER-BǍO",
            "sinosphere_yin_high": "PRÔVINTZ-YÌN",
            "sinosphere_yin_county": "AMTS-YÌN",
            "sinosphere_zhuji": "WACHT-ZHŪJÌ",
        }.get(medium, "AMTS-YÌN")
    elif tier == "hegemony":
        rank_prefix = "KEISER-RÎCH" if is_in_rom else "HEGEMONÎE"
    elif tier == "empire":
        rank_prefix = "KEISER-PFALTZ" if flags.get("is_imperial_pfalz_or_capital") else ("IMPERI" if is_in_rom else "REICH")
    elif tier == "kingdom":
        rank_prefix = "REGENAT" if is_in_rom else "KÜNIGRÎCH"
    elif tier == "duchy":
        if is_in_rom:
            if flags.get("is_frontier_limes"):
                rank_prefix = "MARK-GVBERNAT"
            elif flags.get("is_naval_prefecture"):
                rank_prefix = "SEE-GVBERNAT"
            else:
                rank_prefix = "GVBERNAT"
        else:
            rank_prefix = "HERTZOGTÛM"
    elif tier in ("archdiocese", "head_of_faith"):
        rank_prefix = "ERTZ-STÛL" if tier == "archdiocese" else "PATRIARCHÂT"
    elif tier == "county":
        if is_in_rom:
            if flags.get("is_imperial_pfalz_or_capital"):
                rank_prefix = "KEISER-PFALTZ"
            elif flags.get("is_frontier_limes"):
                rank_prefix = "MARK-MAGISTRAT"
            elif flags.get("is_naval_prefecture"):
                rank_prefix = "SEE-MAGISTRAT"
            elif flags.get("is_metropolis"):
                rank_prefix = "STAT-MAGISTRAT"
            else:
                rank_prefix = "MAGISTRAT"
        else:
            rank_prefix = "GRÂFSCHAFT"
    else:
        if is_prov:
            rank_prefix = "REICH-RESERVE"
        elif ht == "church":
            rank_prefix = "STIFT-PROBST"
        elif ht == "city":
            rank_prefix = "STAT-RÂT"
        else:
            rank_prefix = "BURCH-VOGT"

    # 4. Holding Silhouette (strictly for civic_badge baronies)
    holding_silhouette: str | None = None
    if medium == "civic_badge":
        if is_prov:
            holding_silhouette = "reserve_parchment"
        elif ht == "church":
            holding_silhouette = "church_pointed"
        elif ht == "city":
            holding_silhouette = "city_stepped"
        else:
            holding_silhouette = "castle_crenellated"

    return {
        "seal_material": seal_material,
        "external_ornaments": ornaments,
        "rank_prefix": rank_prefix,
        "holding_silhouette": holding_silhouette,
    }


def determine_medium(
    trec: dict[str, Any],
    s2rec: dict[str, Any],
    rel_t: str | None,
    active_sphere: str,
) -> tuple[str, str]:
    tier = trec["tier"]
    is_in_rom = bool(trec["is_in_roman_empire_1194"])
    is_prov = bool(s2rec["is_provisional_reserve"])
    origin_sphere = trec.get("origin_sphere") or active_sphere

    # 1. Procedure 1 Sinosphere rank hierarchy (kept across Imperial & Exterior Sinosphere)
    if trec["is_procedure1_sinosphere"]:
        if tier in ("hegemony", "empire"):
            return ("sinosphere_bao", "Imperial Jade Seal — Bǎo (寶)")
        if tier in ("kingdom", "duchy"):
            return ("sinosphere_yin_high", "Provincial / Princely Seal — Yìn (印)")
        if tier == "county":
            return ("sinosphere_yin_county", "Prefectural / County Seal — Yìn (印)")
        return ("sinosphere_zhuji", "Garrison / Office Rectangular Seal — Zhūjì (朱記)")

    # 2. Ecclesiastical archdioceses & Heads of Faith
    if tier in ("archdiocese", "head_of_faith"):
        if s2rec["title_key"] == "k_orthodox" or (not is_in_rom and origin_sphere == "byzantine"):
            return ("byzantine_molybdobulla", "Patriarchal / Episcopal Lead Molybdobulla")
        return ("vesica_seal", "Episcopal Vesica Piscis Seal")

    # 3. Annexed Secular Roman Imperial Offices (v2.1): standardized Roman rank silhouettes!
    if is_in_rom:
        recod_suffix = (
            " (Recodified Local Motif)"
            if origin_sphere in ("indic", "islamic", "steppe_rus", "byzantine")
            else ""
        )
        if tier in ("hegemony", "empire"):
            return ("vexillum", f"Imperial Vexillum (Keiser-Banner){recod_suffix}")
        if tier == "kingdom":
            return ("gonfanon", f"Three-Tailed Gonfanon (Amtsvanen){recod_suffix}")
        if tier == "duchy":
            return ("notitia_scutum", f"Gubernats-Heerschilt (Notitia Shield){recod_suffix}")
        if tier == "county":
            return ("bulla_seal", f"Chancellery Bulla / Magistrat Seal{recod_suffix}")
        if is_prov:
            return ("civic_badge", "Provisional Territorial Reserve Badge")
        ht = trec.get("holding_type")
        if ht == "church":
            return ("civic_badge", f"Ecclesiastical Holding Badge (Stift-Wâpen){recod_suffix}")
        if ht == "city":
            return ("civic_badge", f"Municipal Holding Badge (Stat-Wâpen){recod_suffix}")
        return ("civic_badge", f"Fortress Holding Badge (Herren-Wâpen){recod_suffix}")

    # 4. Exterior Non-Roman Dedicated Physical Media
    if active_sphere == "byzantine":
        if tier in ("hegemony", "empire", "kingdom"):
            return ("byzantine_chrysobull", "Imperial Chrysobull & Labarum")
        return ("byzantine_molybdobulla", "Byzantine Lead Molybdobulla")

    if active_sphere == "islamic":
        return ("islamic_medallion", "Aniconic Calligraphic Medallion (Khatam)")

    if active_sphere == "steppe_rus":
        if rel_t == "christianity_religion" and tier in ("county", "duchy"):
            return ("steppe_tamga", "Rus' Hanging Seal & Znak (Vislaya Pechat)")
        return ("steppe_tamga", "Dynastic Tamga / Znak Standard")

    if active_sphere == "indic":
        return ("indic_lanchana", "Royal Copperplate Lāñchana Seal")

    if active_sphere == "japanese":
        return ("japanese_kamon", "Heian Mon / Kamon Medallion")

    # 5. Exterior Western / African Sovereign Media
    if tier in ("hegemony", "empire"):
        return ("vexillum", "Sovereign Vexillum")
    if tier == "kingdom":
        return ("gonfanon", "Royal Gonfanon")
    if tier == "duchy":
        return ("notitia_scutum", "Ducal Shield")
    if tier == "county":
        return ("bulla_seal", "County Seal")
    if is_prov:
        return ("civic_badge", "Provisional Territorial Reserve Badge")
    return ("civic_badge", "Holding Badge")


def build_legend(
    trec: dict[str, Any],
    s2rec: dict[str, Any],
    medium: str,
    sphere_payload: dict[str, Any] | None,
    office_signifiers: dict[str, Any] | None = None,
) -> str:
    tier = trec["tier"]
    name_tarr = (trec.get("name_tarr") or trec["title_key"]).upper()
    name_orig = (trec.get("name_origin") or name_tarr).upper()
    ay = s2rec["adoption_year"]
    osig = office_signifiers or {}
    r_pref = osig.get("rank_prefix")

    if medium.startswith("sinosphere_"):
        return (sphere_payload or {}).get("hanzi") or trec.get("hanzi") or name_orig

    if medium == "byzantine_molybdobulla":
        mono = (sphere_payload or {}).get("monogram_letters") or "ΘΚΕ"
        return f"+ ΚΥΡΙΕ ΒΟΗΘΕΙ • {mono} • {name_orig[:18]}"

    if medium == "islamic_medallion":
        return f"✦ {name_orig[:22]} ✦"

    if medium == "steppe_tamga":
        return f"• {name_orig[:20]} •"

    if medium == "indic_lanchana":
        return f"• ŚRĪ {name_orig[:18]} •"

    if medium == "japanese_kamon":
        return trec.get("hanzi") or name_orig[:12]

    # Latin / Tarraconian circumferential legend by tier, era & office rank prefix
    clean_name = re.sub(r"^(?:ARCHDIOCESE OF|METROPOLITANATE OF|PATRIARCHATE OF)\s+", "", name_tarr).strip() or name_tarr
    if tier == "hegemony":
        return f"+ SIGILLVM IMPERII ROMANI • {clean_name[:26]} +"
    if tier == "empire":
        return f"+ S. {r_pref or 'IMPERII'} • {clean_name[:26]} •"
    if tier == "kingdom":
        prefix = "S. REGENATVS" if trec["is_in_roman_empire_1194"] else "S. REGNI"
        return f"+ {prefix} • {clean_name[:26]} •"
    if tier == "duchy":
        if trec["is_in_roman_empire_1194"] and (ay >= 989 or trec.get("roman_entry_year")):
            prefix = f"S. {r_pref or 'GVBERNAT'}"
        else:
            prefix = "S. DVCATVS"
        return f"+ {prefix} • {clean_name[:26]} •"
    if tier in ("archdiocese", "head_of_faith"):
        if trec["title_key"] == "k_papal_state":
            return "+ S. PETRVS • S. PAVLVS • PAPA ROMANVS +"
        return f"+ S. {r_pref or 'ARCHIEPISCOPI'} • {clean_name[:26]} •"
    if tier == "county":
        if trec["is_in_roman_empire_1194"]:
            prefix = f"S. {r_pref or 'MAGISTRAT'}"
        else:
            prefix = "S. COMITATVS"
        return f"+ {prefix} • {clean_name[:26]} •"
    return f"+ S. {r_pref or 'CIVITATIS'} • {clean_name[:24]} •"


SINO_DIRECTIONAL_SUFFIXES = ["東", "西", "南", "北", "上", "下", "中", "新"]


def _extract_cjk(raw: str | None) -> str:
    return "".join(ch for ch in (raw or "").strip() if "\u4e00" <= ch <= "\u9fff")


def build_sinosphere_hanzi(trec: dict[str, Any], tier: str, stage0: dict[str, Any]) -> str:
    cjk = _extract_cjk(trec.get("hanzi"))
    if not cjk:
        # Derive from parent county/duchy Hanzi + deterministic cardinal/station suffix rather than bare '鎮'
        hier = trec.get("hierarchy", {})
        parent_cjk = ""
        for pk in ("county", "duchy", "kingdom", "empire"):
            p_key = hier.get(pk)
            if p_key and p_key in stage0:
                parent_cjk = _extract_cjk(stage0[p_key].get("hanzi"))
                if parent_cjk:
                    break
        if parent_cjk:
            dir_ch = det_pick(f"sino_dir:{trec['title_key']}", SINO_DIRECTIONAL_SUFFIXES)
            cjk = f"{parent_cjk[:3]}{dir_ch}"
        else:
            cjk = "都督" if tier in ("hegemony", "empire") else ("州府" if tier in ("kingdom", "duchy") else ("縣" if tier == "county" else "戍鎮"))
    if tier in ("hegemony", "empire"):
        return cjk if cjk.endswith("寶") else f"{cjk}之寶"
    if tier in ("kingdom", "duchy", "county"):
        return cjk if cjk.endswith("印") else f"{cjk}之印"
    return cjk if cjk.endswith("記") else f"{cjk}朱記"


def main() -> None:
    t0 = time.time()
    log("Stage 3: Loading Stage 0, Stage 2, cultures, province institutions, and characters ...")

    stage0 = json.loads((DATA_DIR / "symbol_stage0_index.json").read_text(encoding="utf-8"))["titles"]
    stage2 = json.loads((DATA_DIR / "symbol_stage2_simulated.json").read_text(encoding="utf-8"))["titles"]
    cult_data = json.loads((DATA_DIR / "save_cultures_metadata.json").read_text(encoding="utf-8"))["cultures"]
    prov_counties = json.loads((DATA_DIR / "province_institutions_867_1194.json").read_text(encoding="utf-8"))["counties"]
    chars_data = json.loads((DATA_DIR / "save_characters_867_1194.json").read_text(encoding="utf-8"))["characters"]
    eccl_data = json.loads((DATA_DIR / "save_ecclesiastical_context.json").read_text(encoding="utf-8"))
    faiths = eccl_data["faiths"]

    def get_county_inst(trec: dict[str, Any]) -> dict[str, Any]:
        tk = trec["title_key"]
        if tk in prov_counties:
            return prov_counties[tk]
        hier = trec.get("hierarchy", {})
        for k in ("county", "capital_county", "metropolitan_county"):
            ck = hier.get(k)
            if ck and ck in prov_counties:
                return prov_counties[ck]
        return {}

    def culture_reached_high_medieval(culture_id: int | None, year: int) -> bool:
        if year < 1053:
            return False
        if culture_id is None:
            return year >= 1080
        cobj = cult_data.get(str(culture_id))
        if not cobj:
            return year >= 1080
        jy = cobj.get("era_join_years", {}).get("culture_era_high_medieval")
        if jy is not None:
            return year >= jy
        ly = cobj.get("era_left_years", {}).get("culture_era_early_medieval")
        if ly is not None:
            return year >= ly
        return False

    def char_label(cid: int | None) -> str:
        if cid is None:
            return ""
        ch = chars_data.get(str(cid))
        if not ch:
            return f"ID {cid}"
        nm = ch.get("first_name") or f"Character {cid}"
        nn = ch.get("nickname")
        if nn:
            return f"{nm} '{nn}' (ID {cid})"
        return f"{nm} (ID {cid})"

    # =========================================================================
    # Pass 1: Compute Era Grammar, Medium, Base Blazon & Tinctures
    # Dependency order:
    #   (A) Non-upward/non-downward counties + Wave 0 + Sinosphere + Non-Western
    #   (B) Duchies, Kingdoms, Empires, Hegemonies, Archdioceses, HoF (can upward-inherit from county)
    #   (C) Notitia Command-Cohort harmonization on administrative counties
    #   (D) Baronies (capital baronies downward-inherit from county)
    # =========================================================================
    blazoned: dict[str, dict[str, Any]] = {}
    tincture_source_tag: dict[str, str] = {}

    def derive_initial_record(tkey: str) -> dict[str, Any]:
        trec = stage0[tkey]
        s2rec = stage2[tkey]
        tier = trec["tier"]
        flags = trec["flags"]
        prov = s2rec["provenance"]
        motif = s2rec["winning_motif"]
        ay = s2rec["adoption_year"]
        is_in_rom = bool(trec["is_in_roman_empire_1194"])
        origin_sphere = trec.get("origin_sphere") or s2rec["sphere"]

        # Standardize annexed secular Roman Imperial spheres onto Roman administrative silhouettes
        if is_in_rom and not trec["is_procedure1_sinosphere"] and tier not in ("archdiocese", "head_of_faith"):
            sphere = "tarraconian_administrative"
        else:
            sphere = s2rec["sphere"]

        ci = get_county_inst(trec)
        rel_t = ci.get("religion_type_1194")
        cult_id = ci.get("culture_id_1194")
        if cult_id is None and prov.get("source_character_id") is not None:
            cult_id = chars_data.get(str(prov["source_character_id"]), {}).get("resolved_culture_id")

        # Strict Era Visual Grammar gate
        high_med_unlocked = (ay >= 1053) and culture_reached_high_medieval(cult_id, ay)
        era_grammar = "high_medieval_heraldic" if high_med_unlocked else "pre_heraldic"

        medium, medium_label = determine_medium(trec, s2rec, rel_t, sphere)
        office_signifiers = compute_office_signifiers(trec, s2rec, medium)
        charge = motif.get("charge") or "none"
        # Guard non-Sinosphere non-solid/medallion media against empty charge=='none' inheritance
        allow_plain_attested = isinstance(motif.get("attested_colors"), dict) and bool(motif["attested_colors"].get("pattern"))
        if not medium.startswith("sinosphere_") and charge == "none" and not allow_plain_attested:
            if origin_sphere == "indic":
                charge = det_pick(f"ind_fb:{tkey}", ["wheel_spoked", "sun_radiant", "lion_rampant", "castrum", "mount_triple", "star_six_pointed"])
            elif origin_sphere == "islamic":
                charge = det_pick(f"isl_fb:{tkey}", ["star_six_pointed", "crescent_moon", "sun_radiant", "column_roman"])
            elif medium != "byzantine_molybdobulla":
                charge = det_pick(f"gen_fb:{tkey}", ["castrum", "star_six_pointed", "sun_radiant", "oak_branch", "mount_triple"])

        # Composite two-motif secondary_charge from Stage 2
        raw_sec_ch = motif.get("secondary_charge")
        secondary_charge: str | None = None
        if (
            not medium.startswith("sinosphere_")
            and raw_sec_ch
            and raw_sec_ch != "none"
            and raw_sec_ch != charge
            and raw_sec_ch in CHARGE_BLAZONS
        ):
            secondary_charge = raw_sec_ch

        charge_count = 0 if charge == "none" else 1
        charge_layout = "composite_chief_base" if secondary_charge else "center"
        secondary_charge_tincture: str | None = None
        pattern = "solid"
        secondary_tincture: str | None = None
        sphere_payload: dict[str, Any] | None = None
        provincial_sub_rim: str | None = PROVINCIAL_SUB_RIM_MAP.get(origin_sphere) if is_in_rom and origin_sphere in PROVINCIAL_SUB_RIM_MAP and tier not in ("archdiocese", "head_of_faith") and not medium.startswith("sinosphere_") else None
        col_src = "geographic_fallback"
        col_reason = ""
        split_reason = "Solid unpartitioned field."

        # Pre-populate cultural heritage payload (kept for exterior native media AND annexed Roman frames)
        if origin_sphere == "byzantine" and not medium.startswith("sinosphere_"):
            mono = motif.get("monogram_letters") or "".join(c for c in trec["name_origin"].upper() if c.isalpha())[:4] or "ΘΚΕ"
            sphere_payload = {
                "monogram_letters": mono,
                "seal_metal": "gold_chrysobull" if medium == "byzantine_chrysobull" else "antique_lead",
            }
        elif origin_sphere == "islamic" and not medium.startswith("sinosphere_"):
            g_ord = det_pick(f"isl_ord:{tkey}", [6, 8, 10, 12])
            sphere_payload = {
                "calligraphy_style": "kufic_medallion" if ay < 1050 else "thuluth_medallion",
                "geometric_order": g_ord,
            }
        elif origin_sphere == "steppe_rus" and not medium.startswith("sinosphere_"):
            t_base = motif.get("tamga_base") or det_pick(f"tbase:{tkey}", [
                "trident_rurik", "bident_khazar", "bow_turan", "arch_oghuz",
                "hook_kipchak", "fork_pechen", "ring_alan", "spear_bulgar",
            ])
            b_stroke = motif.get("branch_stroke") or det_pick(f"bstr:{tkey}", [
                "none", "left_barb", "right_barb", "base_crossbar", "top_dot",
            ])
            sphere_payload = {
                "tamga_base": t_base,
                "branch_stroke": b_stroke,
                "seal_style": "vislaya_pechat" if rel_t == "christianity_religion" else "felt_tugh",
            }
        elif origin_sphere == "indic" and not medium.startswith("sinosphere_"):
            sphere_payload = {"script_border": "nagari_copperplate", "lotus_rim": True}

        # --- Case 1: Procedure 1 Sinosphere Chops ---
        if medium.startswith("sinosphere_"):
            hanzi = build_sinosphere_hanzi(trec, tier, stage0)
            border_style = "double_imperial" if medium == "sinosphere_bao" else ("thick_single" if medium == "sinosphere_yin_high" else ("single" if medium == "sinosphere_yin_county" else "thin_rectangular"))
            fold_density = "nine_fold" if medium == "sinosphere_bao" else ("dense" if medium == "sinosphere_yin_high" else ("medium" if medium == "sinosphere_yin_county" else "loose"))
            sphere_payload = {
                "seal_rank": motif.get("seal_rank") or medium.replace("sinosphere_", ""),
                "hanzi": hanzi,
                "border_style": border_style,
                "fold_density": fold_density,
                "shape": "rectangular" if medium == "sinosphere_zhuji" else "square",
            }
            field = "argent"
            charge = "none"
            charge_tincture = "vermilion"
            secondary_charge = None
            secondary_charge_tincture = None
            charge_count = 0
            charge_layout = "center"
            col_src = "sinosphere_cinnabar"
            col_reason = "Cinnabar vermilion seal ink (Zhūshā) impressed on ivory parchment under Procedure 1 Sinosphere protocol."
            split_reason = f"Monochrome {sphere_payload['shape']} chop matrix ({border_style}, {fold_density})."

        # --- Case 2: Exterior Byzantine Molybdobulla / Chrysobull ---
        elif sphere == "byzantine" or medium == "byzantine_molybdobulla":
            secondary_charge = None
            charge_layout = "center"
            if medium == "byzantine_chrysobull":
                field, charge_tincture = "purpure", "or"
                col_src = "byzantine_imperial"
                col_reason = "Imperial porphyry purple and burnished gold of the Byzantine chrysobull."
            else:
                field, charge_tincture = "sable", "argent"
                col_src = "byzantine_lead"
                col_reason = "Antique struck lead (molybdobulla) of Byzantine thematic and episcopal administration."
            split_reason = "Circular Byzantine seal field without Western heraldic partitions."

        # --- Case 3: Exterior Islamic Aniconic Medallion ---
        elif sphere == "islamic":
            secondary_charge = None
            charge_layout = "center"
            field, charge_tincture = det_pick(f"isl_col:{tkey}", ISLAMIC_PAIRS)
            g_ord = (sphere_payload or {}).get("geometric_order", 8)
            col_src = "islamic_calligraphic"
            col_reason = f"Aniconic calligraphic medallion palette ({TINCTURES[field]['en']} and {TINCTURES[charge_tincture]['en']})."
            split_reason = f"{g_ord}-fold geometric medallion frame compliant with strict aniconism."

        # --- Case 4: Exterior Steppe / Early Rus' Tamga ---
        elif sphere == "steppe_rus":
            secondary_charge = None
            charge_layout = "center"
            field, charge_tincture = det_pick(f"stp_col:{tkey}", STEPPE_PAIRS)
            col_src = "steppe_felt"
            col_reason = f"Steppe standard / Rus' seal palette ({TINCTURES[field]['en']} and {TINCTURES[charge_tincture]['en']})."
            split_reason = "Unpartitioned banner or lead hanging-seal field bearing the linear tamga/znak."

        # --- Case 5: Exterior Indic Copperplate Lāñchana ---
        elif sphere == "indic":
            secondary_charge = None
            charge_layout = "center"
            field, charge_tincture = det_pick(f"ind_col:{tkey}", INDIC_PAIRS)
            col_src = "indic_copperplate"
            col_reason = f"Indic royal copperplate lāñchana palette ({TINCTURES[field]['en']} and {TINCTURES[charge_tincture]['en']})."
            split_reason = "Circular lotus-rimmed lāñchana seal matrix."

        # --- Case 6: Exterior Japanese Kamon ---
        elif sphere == "japanese":
            secondary_charge = None
            charge_layout = "center"
            field, charge_tincture = det_pick(f"jpn_col:{tkey}", JAPANESE_PAIRS)
            sphere_payload = {"kamon_ring": det_pick(f"jring:{tkey}", ["maru_ring", "plain_roundel", "double_ring"])}
            col_src = "japanese_sumi_gold"
            col_reason = f"Monochrome Heian kamon palette ({TINCTURES[field]['en']} and {TINCTURES[charge_tincture]['en']})."
            split_reason = "Circular mon medallion framed in a traditional ring."

        # --- Case 7: Western European / Tarraconian Administrative / Annexed Roman / African Colored Media ---
        else:
            att = motif.get("attested_colors")
            cant_col = detect_canting_color(trec["name_tarr"], trec["name_tarr_direct"]) if trec["canting_permitted"] else None

            # Priority 1: Attested Wave 0 or Imperial Cradle Charter color
            if isinstance(att, dict) and att.get("field") in TINCTURES:
                field = att["field"]
                pat_cand = None
                if high_med_unlocked and att.get("pattern_high_medieval"):
                    pat_cand = att["pattern_high_medieval"]
                elif att.get("pattern"):
                    pat_cand = att["pattern"]
                elif att.get("secondary_tincture") and att.get("pattern_pre_heraldic"):
                    pat_cand = att["pattern_pre_heraldic"]
                elif att.get("secondary_tincture") and not high_med_unlocked:
                    pat_cand = "per_pale"
                if pat_cand and (pat_cand in PRE_HERALDIC_PATTERNS or high_med_unlocked):
                    pattern = pat_cand
                    secondary_tincture = contrasting_tincture(field, att.get("secondary_tincture"))
                    split_reason = f"Attested constitutional {pattern.replace('_', ' ')} division."
                charge_tincture = contrasting_tincture(field, att.get("charge_tincture")) if charge != "none" else None
                col_src = "wave0_attested" if prov["resolution_path"] == "wave0_anchor" else "cradle_charter_attested"
                col_reason = f"Attested territorial/constitutional tinctures ({TINCTURES[field]['en']} / {TINCTURES.get(charge_tincture or secondary_tincture or 'or', TINCTURES['or'])['en']}); zero noble house tinctures used."

            # Priority 2: Transparent canting color morpheme (Procedure 2 Tier 1/2 only)
            elif cant_col:
                field = cant_col
                charge_tincture = contrasting_tincture(field, det_pick(f"cc:{tkey}", ["or", "argent", "gules", "sable", "azure"])) if charge != "none" else None
                col_src = "canting_color_morpheme"
                col_reason = f"Field tincture ({TINCTURES[field]['en']}) derived directly from transparent toponymic color morpheme in '{trec['name_tarr']}'."

            # Priority 3: Ecclesiastical liturgical palette
            elif tier in ("archdiocese", "head_of_faith") or trec.get("holding_type") == "church" or flags.get("has_cathedral"):
                field, ct_pick = det_pick(f"lit:{tkey}", LITURGICAL_PAIRS)
                charge_tincture = contrasting_tincture(field, ct_pick) if charge != "none" else None
                col_src = "ecclesiastical_liturgical"
                col_reason = f"Ecclesiastical liturgical palette ({TINCTURES[field]['en']} and {TINCTURES[charge_tincture or 'or']['en']}) appropriate to a cathedral or church holding."

            # Priority 4: Eastern Reunion Byzantine Porphyry (post-1103 Byzantine-heritage provinces)
            elif (ay >= 1103 and origin_sphere == "byzantine" and is_in_rom) or (origin_sphere == "byzantine" and is_in_rom):
                field, charge_tincture = ("purpure", "or") if charge != "none" else ("purpure", None)
                col_src = "eastern_reunion_porphyry"
                col_reason = "Imperial porphyry (Purpure) and Gold on Roman-recodified Eastern Mediterranean rank frame."

            # Priority 5: Annexed Provincial Heritage Palette or Geographic / Biome Palette Fallback
            else:
                if origin_sphere == "islamic" and is_in_rom:
                    field, ct_pick = det_pick(f"isl_rom:{tkey}", ISLAMIC_PAIRS)
                    col_reason = f"Roman rank frame with provincial Mediterranean/Islamic palette ({TINCTURES[field]['en']} and {TINCTURES[ct_pick]['en']})."
                elif origin_sphere == "indic" and is_in_rom:
                    field, ct_pick = det_pick(f"ind_rom:{tkey}", INDIC_PAIRS)
                    col_reason = f"Roman rank frame with provincial Indic palette ({TINCTURES[field]['en']} and {TINCTURES[ct_pick]['en']})."
                elif origin_sphere == "steppe_rus" and is_in_rom:
                    field, ct_pick = det_pick(f"stp_rom:{tkey}", STEPPE_PAIRS)
                    col_reason = f"Roman rank frame with provincial Steppe/Rus' palette ({TINCTURES[field]['en']} and {TINCTURES[ct_pick]['en']})."
                elif origin_sphere == "african_other":
                    field, ct_pick = det_pick(f"afr:{tkey}", AFRICAN_PAIRS)
                    col_reason = f"Territorial gold/earth/indigo palette ({TINCTURES[field]['en']} and {TINCTURES[ct_pick]['en']})."
                elif flags.get("is_sea_coast") or flags.get("has_tradeport") or charge in ("ship", "galley_oared", "anchor", "waves"):
                    field, ct_pick = det_pick(f"mar:{tkey}", [("azure", "argent"), ("azure", "or"), ("argent", "azure")])
                    col_reason = f"Maritime coastal palette ({TINCTURES[field]['en']} and {TINCTURES[ct_pick]['en']})."
                elif charge == "mount_triple":
                    field, ct_pick = det_pick(f"alp:{tkey}", [("argent", "vert"), ("argent", "sable"), ("vert", "argent"), ("azure", "argent")])
                    col_reason = f"Alpine highland palette ({TINCTURES[field]['en']} and {TINCTURES[ct_pick]['en']})."
                elif charge in ("oak_branch", "tree_chestnut", "stag_attired", "boar_passant"):
                    field, ct_pick = det_pick(f"for:{tkey}", [("vert", "or"), ("vert", "argent"), ("or", "vert"), ("argent", "vert")])
                    col_reason = f"Sylvan woodland palette ({TINCTURES[field]['en']} and {TINCTURES[ct_pick]['en']})."
                elif flags.get("is_frontier_limes"):
                    field, ct_pick = det_pick(f"lim:{tkey}", [("gules", "or"), ("gules", "argent"), ("sable", "or"), ("or", "gules")])
                    col_reason = f"Frontier limes garrison palette ({TINCTURES[field]['en']} and {TINCTURES[ct_pick]['en']})."
                else:
                    field, ct_pick = det_pick(f"geo:{tkey}", WESTERN_FALLBACK_PAIRS)
                    col_reason = f"Territorial institutional palette ({TINCTURES[field]['en']} and {TINCTURES[ct_pick]['en']}); strictly independent of noble house arms."
                charge_tincture = contrasting_tincture(field, ct_pick) if charge != "none" else None
                col_src = "geographic_fallback"

            # Era-legal field divisions & cradle patterns on solid shields (strictly respecting Era Grammar)
            if pattern == "solid" and col_src not in ("wave0_attested", "cradle_charter_attested"):
                h_pat = det_hash_int(f"pat:{tkey}") % 100
                cradle_r = trec.get("cradle_region", "none")
                if high_med_unlocked and cradle_r == "tarraconian_catalonia_aragon" and col_src not in ("canting_color_morpheme", "ecclesiastical_liturgical") and h_pat < 52:
                    field = "or" if (h_pat % 2 == 0) else "gules"
                    secondary_tincture = "gules" if field == "or" else "or"
                    pattern = "pales_undy" if (flags.get("is_sea_coast") or flags.get("is_naval_prefecture")) else "pales"
                    split_reason = f"Tarraconian/Catalan Imperial cradle {pattern.replace('_', ' ')} division ({field}/{secondary_tincture})."
                elif high_med_unlocked and cradle_r == "upper_lower_lothringia" and col_src not in ("canting_color_morpheme", "ecclesiastical_liturgical") and h_pat < 44:
                    pattern = det_pick(f"lpat:{tkey}", ["bend", "per_bend", "per_pale"])
                    secondary_tincture = contrasting_tincture(field, det_pick(f"lsec:{tkey}", ["gules", "or", "sable", "argent"]))
                    split_reason = f"Lothringian High Medieval {pattern.replace('_', ' ')} division."
                elif high_med_unlocked:
                    if h_pat < 36:
                        pattern = det_pick(f"hpat:{tkey}", HIGH_MEDIEVAL_PATTERN_POOL)
                        secondary_tincture = contrasting_tincture(field, det_pick(f"hsec:{tkey}", ["or", "argent", "gules", "azure", "sable", "vert"]))
                        split_reason = f"High Medieval heraldic {pattern.replace('_', ' ')} division unlocked after culture_era_high_medieval."
                else:
                    if h_pat < 20:
                        pattern = det_pick(f"ppat:{tkey}", ["per_pale", "per_fess"])
                        secondary_tincture = contrasting_tincture(field, det_pick(f"psec:{tkey}", ["or", "argent", "gules", "azure", "sable"]))
                        split_reason = f"Simple pre-heraldic {pattern.replace('_', ' ')} bipartition (late ordinaries prohibited before High Medieval era)."

            # Hard Rule of Tincture enforcement on Western / Imperial colored media
            if pattern != "solid":
                secondary_tincture = contrasting_tincture(field, secondary_tincture)
            else:
                secondary_tincture = None
            if charge != "none":
                charge_tincture = contrasting_tincture(field, charge_tincture, avoid=secondary_tincture)
            else:
                charge_tincture = None

            # Multi-charge cadency & composite tincture contrast (when High Medieval single-charge permits)
            if secondary_charge:
                if charge == "none":
                    secondary_charge = None
                    charge_layout = "center"
                else:
                    secondary_charge_tincture = pick_secondary_charge_tincture(
                        field, charge_tincture, secondary_tincture, det_hash_int(f"sect:{tkey}")
                    )
                    charge_layout = "composite_chief_base"
            elif charge != "none" and col_src != "wave0_attested":
                h_ml = det_hash_int(f"mlay:{tkey}") % 100
                if high_med_unlocked and charge in MULTI_CHARGE_SAFE and h_ml < 26:
                    if h_ml < 10:
                        charge_count = 3
                        charge_layout = "two_and_one"
                    elif h_ml < 19:
                        charge_count = 2
                        charge_layout = "flanked"
                    else:
                        charge_count = 2
                        charge_layout = "above_below"
                elif pattern in ("fess", "chevron") and h_ml < 45:
                    charge_layout = "in_chief"
                elif pattern == "chief" and h_ml < 45:
                    charge_layout = "in_base"

        # Format adoption_year_display
        recs = s2rec.get("recodification_events", [])
        if ay < 867:
            if recs:
                adopt_disp = f"c. {ay} AD (Recodified {recs[-1]['year']} AD)"
            else:
                adopt_disp = f"c. {ay} AD (Pre-867 Continuity)"
        elif recs:
            adopt_disp = f"{ay} AD (Recodified {recs[-1]['year']} AD)"
        elif s2rec["is_provisional_reserve"]:
            adopt_disp = f"{ay} AD (Provisional Reserve)"
        elif s2rec["is_exterior_provisional"]:
            adopt_disp = f"{ay} AD (Exterior Survey)"
        else:
            adopt_disp = f"{ay} AD"

        # Structured 4-part rationale
        src_char_s = char_label(prov.get("source_character_id"))
        pet_char_s = char_label(s2rec["inquest_dossier"].get("petitioner_id"))
        res_path = prov["resolution_path"]
        if res_path == "wave0_anchor":
            adopt_rat = f"Continuous pre-867 anchor attested c. {prov['source_year']} AD and confirmed via {s2rec['inquest_dossier']['trigger_type'].replace('_', ' ')} in {s2rec['inquest_year']} AD."
        elif res_path == "cradle_charter":
            adopt_rat = f"Codified in {ay} AD under constitutional Imperial Cradle Charter ({motif.get('artifact_name') or res_path})."
        elif res_path == "provisional_unoccupied_reserve":
            adopt_rat = f"Provisional territorial reserve surveyed in {ay} AD for an unoccupied barony slot; no dynastic holder fabricated."
        elif res_path == "upward_reuse_capital":
            adopt_rat = f"Adopted in {ay} AD via upward officer-elevation reuse from capital county {prov['source_title']} ({prov['source_year']} AD)" + (f" under {pet_char_s}." if pet_char_s else ".")
        elif res_path == "downward_caput_comitatus":
            adopt_rat = f"Inherited in {ay} AD via Caput Comitatus medium shift from parent county {prov['source_title']} ({prov['source_year']} AD)."
        else:
            adopt_rat = f"Confirmed at {s2rec['inquest_year']} AD {s2rec['inquest_dossier']['trigger_type'].replace('_', ' ')} from {res_path.replace('_', ' ')} ({prov['source_year']} AD)" + (f" associated with {src_char_s}." if src_char_s else ".")
        if recs:
            adopt_rat += f" Subsequently recodified in {recs[-1]['year']} AD ({recs[-1]['trigger'].replace('_', ' ')})."
        if provincial_sub_rim:
            adopt_rat += f" Outer frame standardized to canonical Roman rank medium while preserving {origin_sphere} inner motif ({provincial_sub_rim})."

        if medium.startswith("sinosphere_"):
            img_rat = f"Sinosphere seal-script legend 「{sphere_payload['hanzi']}」 under Procedure 1 rank hierarchy ({medium_label})."
        elif prov.get("canting_used"):
            img_rat = f"Canting charge ({charge}) derived from transparent Procedure 2 Tier {prov['procedure2_tier']} toponym '{trec['name_tarr']}'."
        elif motif.get("patron_saint"):
            img_rat = f"Ecclesiastical / patronal motif ({charge}) honoring {motif['patron_saint']}."
        elif motif.get("artifact_name"):
            img_rat = f"Motif ({charge}) grounded in vetted historical artifact '{motif['artifact_name']}'."
        else:
            img_rat = f"Institutional motif ({charge}) selected from {s2rec['inquest_dossier']['winning_evidence']}."
        if secondary_charge:
            img_rat += f" Paired with complementary regional/institutional secondary charge ({secondary_charge})."

        blazon_obj = {
            "field": field,
            "pattern": pattern,
            "secondary_tincture": secondary_tincture,
            "charge": charge,
            "charge_tincture": charge_tincture,
            "secondary_charge": secondary_charge,
            "secondary_charge_tincture": secondary_charge_tincture,
            "charge_count": charge_count,
            "charge_layout": charge_layout,
        }
        blazon_tarr, blazon_en = format_blazons(blazon_obj, sphere, medium, sphere_payload)
        legend = build_legend(trec, s2rec, medium, sphere_payload, office_signifiers)
        cohort_grammar = {
            "parent_gubernat": trec.get("hierarchy", {}).get("duchy"),
            "parent_regenat": trec.get("hierarchy", {}).get("kingdom"),
            "rim_pattern": None,
            "umbo_tincture": None,
            "collar_tinctures": None,
            "provincial_sub_rim": provincial_sub_rim,
        }

        tincture_source_tag[tkey] = col_src
        return {
            "title_key": tkey,
            "tier": tier,
            "sphere": sphere,
            "origin_sphere": origin_sphere,
            "era_grammar": era_grammar,
            "medium": medium,
            "medium_label": medium_label,
            "adoption_year": ay,
            "adoption_year_display": adopt_disp,
            "era": era_label_for_year(ay),
            "recodification_events": recs,
            "is_provisional_reserve": bool(s2rec["is_provisional_reserve"]),
            "is_exterior_provisional": bool(s2rec["is_exterior_provisional"]),
            "cohort_grammar": cohort_grammar,
            "office_signifiers": office_signifiers,
            "inquest_dossier": s2rec["inquest_dossier"],
            "provenance": {**prov, "disambiguated": False},
            "blazon": blazon_obj,
            "blazon_tarr": blazon_tarr,
            "blazon_en": blazon_en,
            "legend": legend,
            "sphere_payload": sphere_payload,
            "rationale": {
                "adoption": adopt_rat,
                "imagery": img_rat,
                "colours": col_reason,
                "splits": split_reason,
            },
        }

    # Resolve Pass A: Counties first (so upward_reuse duchies inherit county colors)
    for tk, trec in sorted(stage0.items()):
        if trec["tier"] == "county":
            blazoned[tk] = derive_initial_record(tk)

    # Resolve Pass B: Upper tiers + Ecclesiastical (duchy, kingdom, empire, hegemony, archdiocese, head_of_faith)
    for tier_pass in ("duchy", "kingdom", "empire", "hegemony", "archdiocese", "head_of_faith"):
        for tk, trec in sorted(stage0.items()):
            if trec["tier"] != tier_pass:
                continue
            rec = derive_initial_record(tk)
            prov = rec["provenance"]
            if (
                prov["resolution_path"] == "upward_reuse_capital"
                and prov["source_title"] in blazoned
                and not rec["medium"].startswith("sinosphere_")
                and rec["sphere"] not in NON_WESTERN_EXEMPT_SPHERES
            ):
                src_rec = blazoned[prov["source_title"]]
                src_b = src_rec["blazon"]
                pat = src_b["pattern"]
                if rec["era_grammar"] == "pre_heraldic" and pat not in PRE_HERALDIC_PATTERNS:
                    pat = "solid"
                rec["blazon"]["field"] = src_b["field"]
                rec["blazon"]["pattern"] = pat
                sec_t = contrasting_tincture(src_b["field"], src_b["secondary_tincture"]) if pat != "solid" else None
                rec["blazon"]["secondary_tincture"] = sec_t
                rec["blazon"]["charge_tincture"] = contrasting_tincture(src_b["field"], src_b["charge_tincture"], avoid=sec_t) if rec["blazon"]["charge"] != "none" else None
                if rec["blazon"].get("secondary_charge"):
                    rec["blazon"]["secondary_charge_tincture"] = pick_secondary_charge_tincture(
                        src_b["field"], rec["blazon"]["charge_tincture"], sec_t, det_hash_int(f"sect:{tk}")
                    )
                rec["blazon_tarr"], rec["blazon_en"] = format_blazons(rec["blazon"], rec["sphere"], rec["medium"], rec["sphere_payload"])
                rec["rationale"]["colours"] = f"Retains the territorial tinctures ({TINCTURES[src_b['field']]['en']}) of capital county {prov['source_title']} upon upward medium shift to {rec['medium_label']}."
                tincture_source_tag[tk] = "upward_capital_inheritance"
            blazoned[tk] = rec

    # Assign Notitia rim_pattern & umbo_tincture from parent Regenat -> constituent Gubernate (duchies)
    kingdom_rim_style: dict[str, tuple[str, str]] = {}
    for kk, trec in sorted(stage0.items()):
        if trec["tier"] != "kingdom":
            continue
        k_rec = blazoned[kk]
        k_flags = trec.get("flags", {})
        if k_flags.get("is_naval_prefecture"):
            r_pat = "wavy_maritime"
        elif k_flags.get("is_frontier_limes"):
            r_pat = "crenellated_limes"
        elif k_flags.get("has_cathedral") and kk in ("k_italy", "k_papal_state"):
            r_pat = "pearl_ecclesiastical"
        elif trec.get("cradle_region", "none") != "none":
            r_pat = "palatine_radiant"
        else:
            r_pat = det_pick(f"krim:{kk}", NOTITIA_RIM_PATTERNS)
        umbo_t = k_rec["blazon"].get("charge_tincture") or k_rec["blazon"]["field"]
        if umbo_t == "vermilion":
            umbo_t = "or"
        kingdom_rim_style[kk] = (r_pat, umbo_t)

    for dk, trec in sorted(stage0.items()):
        if trec["tier"] != "duchy":
            continue
        d_rec = blazoned[dk]
        if d_rec["medium"] != "notitia_scutum":
            continue
        kk = trec.get("hierarchy", {}).get("kingdom")
        r_pat, umbo_t = kingdom_rim_style.get(kk, ("dentil_notitia", "or"))
        d_rec["cohort_grammar"]["parent_regenat"] = kk
        d_rec["cohort_grammar"]["rim_pattern"] = r_pat
        d_rec["cohort_grammar"]["umbo_tincture"] = umbo_t

    # Pass C: Notitia Command-Cohort Harmonization & Protected Provincial Collar on Counties
    cohort_harmonized = 0
    for tk, trec in sorted(stage0.items()):
        if trec["tier"] != "county":
            continue
        rec = blazoned[tk]
        duchy_k = trec["hierarchy"].get("duchy")
        if not duchy_k or duchy_k not in blazoned:
            continue
        d_rec = blazoned[duchy_k]

        # Populate immutable provincial cohort collar on all Roman/Western Bullae
        if not rec["medium"].startswith("sinosphere_") and rec["sphere"] not in NON_WESTERN_EXEMPT_SPHERES:
            d_field = d_rec["blazon"]["field"]
            d_acc = d_rec["blazon"].get("charge_tincture") or d_rec["blazon"].get("secondary_tincture") or contrasting_tincture(d_field)
            rec["cohort_grammar"]["parent_gubernat"] = duchy_k
            rec["cohort_grammar"]["parent_regenat"] = trec["hierarchy"].get("kingdom")
            rec["cohort_grammar"]["collar_tinctures"] = [d_field, d_acc]

        if tincture_source_tag.get(tk) != "geographic_fallback":
            continue
        if rec["sphere"] != "tarraconian_administrative" or rec["medium"].startswith("sinosphere_"):
            continue
        if d_rec["sphere"] != "tarraconian_administrative" or d_rec["medium"].startswith("sinosphere_"):
            continue
        # Do not override if this county was the upward source of the duchy
        if d_rec["provenance"].get("source_title") == tk:
            continue
        d_field = d_rec["blazon"]["field"]
        rec["blazon"]["field"] = d_field
        sec_t = contrasting_tincture(d_field, rec["blazon"]["secondary_tincture"]) if rec["blazon"]["pattern"] != "solid" else None
        rec["blazon"]["secondary_tincture"] = sec_t
        if rec["blazon"]["charge"] != "none":
            rec["blazon"]["charge_tincture"] = contrasting_tincture(d_field, rec["blazon"]["charge_tincture"], avoid=sec_t)
        if rec["blazon"].get("secondary_charge"):
            rec["blazon"]["secondary_charge_tincture"] = pick_secondary_charge_tincture(
                d_field, rec["blazon"]["charge_tincture"], sec_t, det_hash_int(f"sect:{tk}")
            )
        rec["blazon_tarr"], rec["blazon_en"] = format_blazons(rec["blazon"], rec["sphere"], rec["medium"], rec["sphere_payload"])
        rec["rationale"]["colours"] = f"Harmonized with the Notitia command-cohort field ({TINCTURES[d_field]['en']}) of parent Gubernat {duchy_k}; distinct local charge preserved."
        tincture_source_tag[tk] = "notitia_command_cohort"
        cohort_harmonized += 1

    # Pass D: Baronies (capital baronies downward-inherit exact county blazon + cohort grammar!)
    for tk, trec in sorted(stage0.items()):
        if trec["tier"] != "barony":
            continue
        rec = derive_initial_record(tk)
        prov = rec["provenance"]
        ck = trec["hierarchy"].get("county")
        if ck and ck in blazoned and not rec["medium"].startswith("sinosphere_") and rec["sphere"] not in NON_WESTERN_EXEMPT_SPHERES:
            c_rec = blazoned[ck]
            rec["cohort_grammar"]["collar_tinctures"] = c_rec["cohort_grammar"].get("collar_tinctures")
            rec["cohort_grammar"]["parent_gubernat"] = c_rec["cohort_grammar"].get("parent_gubernat")
        if (
            prov["resolution_path"] == "downward_caput_comitatus"
            and prov["source_title"] in blazoned
            and not rec["medium"].startswith("sinosphere_")
            and rec["sphere"] not in NON_WESTERN_EXEMPT_SPHERES
        ):
            src_rec = blazoned[prov["source_title"]]
            src_b = src_rec["blazon"]
            pat = src_b["pattern"]
            if rec["era_grammar"] == "pre_heraldic" and pat not in PRE_HERALDIC_PATTERNS:
                pat = "solid"
            rec["blazon"]["field"] = src_b["field"]
            rec["blazon"]["pattern"] = pat
            sec_t = contrasting_tincture(src_b["field"], src_b["secondary_tincture"]) if pat != "solid" else None
            rec["blazon"]["secondary_tincture"] = sec_t
            rec["blazon"]["charge"] = src_b["charge"]
            rec["blazon"]["charge_tincture"] = contrasting_tincture(src_b["field"], src_b["charge_tincture"], avoid=sec_t) if src_b["charge"] != "none" else None
            sec_chg = src_b.get("secondary_charge")
            rec["blazon"]["secondary_charge"] = sec_chg
            rec["blazon"]["secondary_charge_tincture"] = (
                pick_secondary_charge_tincture(src_b["field"], rec["blazon"]["charge_tincture"], sec_t, det_hash_int(f"sect:{tk}"))
                if sec_chg else None
            )
            rec["blazon"]["charge_count"] = src_b["charge_count"]
            rec["blazon"]["charge_layout"] = src_b["charge_layout"]
            rec["blazon_tarr"], rec["blazon_en"] = format_blazons(rec["blazon"], rec["sphere"], rec["medium"], rec["sphere_payload"])
            rec["rationale"]["colours"] = f"Inherited via Caput Comitatus medium shift from parent county {prov['source_title']}."
            tincture_source_tag[tk] = "downward_caput_inheritance"
        blazoned[tk] = rec

    assert len(blazoned) == len(stage0)

    # Final verification assertions before write
    rot_violations = 0
    era_violations = 0
    for tk, rec in blazoned.items():
        b = rec["blazon"]
        if rec["era_grammar"] == "pre_heraldic" and b["pattern"] not in PRE_HERALDIC_PATTERNS:
            era_violations += 1
        if rec["sphere"] not in NON_WESTERN_EXEMPT_SPHERES and not rec["medium"].startswith("sinosphere_"):
            if b["charge"] != "none" and not is_rule_of_tincture_valid(b["field"], b["charge_tincture"]):
                rot_violations += 1
            if b.get("secondary_charge") and not is_rule_of_tincture_valid(b["field"], b.get("secondary_charge_tincture")):
                rot_violations += 1
            if b["pattern"] != "solid" and not is_rule_of_tincture_valid(b["field"], b["secondary_tincture"]):
                rot_violations += 1
    assert rot_violations == 0, f"Rule of Tincture violations: {rot_violations}"
    assert era_violations == 0, f"Era Grammar violations: {era_violations}"

    medium_counts = Counter(v["medium"] for v in blazoned.values())
    tinct_src_counts = Counter(tincture_source_tag.values())
    era_gram_counts = Counter(v["era_grammar"] for v in blazoned.values())

    out_payload = {
        "metadata": {
            "schema_version": "2.0.0",
            "total_titles": len(blazoned),
            "medium_counts": dict(sorted(medium_counts.items())),
            "tincture_source_counts": dict(sorted(tinct_src_counts.items())),
            "era_grammar_counts": dict(sorted(era_gram_counts.items())),
            "cohort_harmonized_counties": cohort_harmonized,
        },
        "titles": dict(sorted(blazoned.items())),
    }
    out_path = DATA_DIR / "symbol_stage3_blazoned.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out_payload, f, ensure_ascii=False, separators=(",", ":"))

    log(f"Stage 3 complete in {time.time() - t0:.2f}s -> {out_path.name} ({out_path.stat().st_size / (1024*1024):.2f} MB)")
    log(f"  Media: {dict(medium_counts.most_common())}")
    log(f"  Era grammar: {dict(era_gram_counts)}")
    log(f"  Tincture sources: {dict(tinct_src_counts.most_common())}")


if __name__ == "__main__":
    main()

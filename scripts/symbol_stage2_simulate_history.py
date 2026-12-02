#!/usr/bin/env python3
"""
symbol_stage2_simulate_history.py
---------------------------------
Stage 2 of the Tarraconian Title Symbol Generation Pipeline (v2).

Runs a deterministic, chronological event-driven simulation from 867.01.01 to
1194.07.28 across all 16,098 canonical titles:
  1. Seeds vetted Wave 0 pre-867 anchors (data/pre867_vetted_symbols.json).
  2. Processes historical tenures, personal seal commissioning (colorless seals
     using the finalized 281-trait matrix, personal artifacts, name-saints,
     nicknames, and kin/tamga lineage), era-gated artifact deposition (preventing
     retroactive 1194 leakage), 40-year immobilization checks, Class II deposition
     invalidation on conquest/deposition, vetted CK3 save-artifact events, and
     Local Visual Inquests (Inquisitio Sigillorum) with multi-trigger recodification.
  3. Resolves Archdioceses (d_et_*), Heads of Faith, capital baronies (downward
     Caput Comitatus reuse), unoccupied provisional reserves, and exterior 1194+
     titles deterministically.

Outputs:
  - data/character_personal_seals.json
  - data/local_visual_artifacts_log.json
  - data/symbol_stage2_simulated.json
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from symbol_blazon_utils import ANIMATE_CHARGES, CHRISTIAN_CONFESSIONAL_CHARGES

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"

IMPERIAL_CULTURE_NAMES = {
    "Tarraconian",
    "Lothringian",
    "Croato-Tarraconian",
    "Alpine-Tarraconian",
    "Ungwârer",
    "Alpine-Lothringian",
}

# =============================================================================
# Finalized Personal Seal Trait Matrix (vetted from all 281 save traits)
# =============================================================================
TRAIT_POPULIST = {"populist_leader", "peasant_leader"}
TRAIT_IMPERIAL_OFFICE = {
    "augustus", "born_in_the_purple", "governor", "administrator", "architect",
    "overseer", "just", "administrative_court_1", "administrative_court_2",
    "education_stewardship_4", "education_stewardship_5", "lifestyle_surveyor",
}
TRAIT_DIPLOMATIC = {
    "diplomat", "august", "family_first", "herald", "diplomatic_court_1",
    "diplomatic_court_2", "education_diplomacy_4", "education_diplomacy_5",
    "generous", "paragon", "extolled", "legend",
}
TRAIT_ECCLESIASTICAL = {
    "saint", "consecrated_blood", "faith_warrior", "order_member", "theologian",
    "cleric", "devoted", "celibate", "lifestyle_seasoned_pastor", "pilgrim",
    "hajjaj", "sayyid", "zealous", "humble",
}
TRAIT_MARTIAL_HUNT = {
    "conqueror", "brave", "gallant", "strategist", "holy_warrior",
    "unyielding_defender", "aggressive_attacker", "military_engineer", "reaver",
    "organizer", "berserker", "warlike_court_1", "warlike_court_2",
    "education_martial_4", "education_martial_5", "lifestyle_blademaster",
    "tourney_participant", "lifestyle_hunter", "viking", "varangian",
    "charioteer_blue", "charioteer_green", "charioteer_red", "charioteer_white",
}
TRAIT_LEARNING_BOTANICAL = {
    "confucian_education", "lifestyle_scholar", "erudite", "scholarly_court_1",
    "scholarly_court_2", "education_learning_4", "education_learning_5",
    "lifestyle_gardener", "lifestyle_herbalist", "lifestyle_poet", "lifestyle_physician",
}
TRAIT_INTRIGUE_SECRETUM = {
    "schemer", "intrigue_court_1", "intrigue_court_2",
    "education_intrigue_4", "education_intrigue_5",
}
# Explicitly excluded (0% self-chosen seal motifs): ailments, weaknesses, crimes
TRAIT_EXCLUDED = {
    "craven", "lazy", "gluttonous", "drunkard", "fickle", "profligate", "arbitrary",
    "callous", "sadistic", "greedy", "paranoid", "torturer", "murderer", "deceitful",
    "witch", "adulterer", "cannibal", "fornicator", "incestuous", "sodomite",
    "deviant", "infirm", "fragile_bones", "faltering_heart", "clouded_eyes",
    "withering_mind", "smallpox", "cancer", "leper", "maimed", "scarred",
    "hunchbacked", "clubfooted", "disfigured", "lunatic_1", "lunatic_genetic",
    "possessed_1", "possessed_genetic", "excommunicated", "kinslayer_1",
    "kinslayer_2", "kinslayer_3",
}

# Baptismal name -> Christian patron saint & attribute charge
NAME_SAINT_MAP = {
    "peter": ("Saint Peter", "keys_st_peter"),
    "petros": ("Saint Peter", "keys_st_peter"),
    "pierre": ("Saint Peter", "keys_st_peter"),
    "paul": ("Saint Paul", "sword_crossed"),
    "paulos": ("Saint Paul", "sword_crossed"),
    "stephen": ("Saint Stephen", "cross"),
    "stephan": ("Saint Stephen", "cross"),
    "etienne": ("Saint Stephen", "cross"),
    "george": ("Saint George", "lions_affronted"),
    "georgios": ("Saint George", "lions_affronted"),
    "jordi": ("Saint George", "cross"),
    "michael": ("Archangel Michael", "scales_justice"),
    "martin": ("Saint Martin of Tours", "sword_crossed"),
    "john": ("Saint John the Baptist", "agnus_dei"),
    "johann": ("Saint John the Baptist", "agnus_dei"),
    "ioannes": ("Saint John", "alerion"),
    "mark": ("Saint Mark", "lion_rampant"),
    "andrew": ("Saint Andrew", "cross"),
    "andreas": ("Saint Andrew", "cross"),
    "james": ("Saint James", "escallop"),
    "jakob": ("Saint James", "escallop"),
    "jaume": ("Saint James", "escallop"),
    "nicholas": ("Saint Nicholas", "anchor"),
    "nikolaos": ("Saint Nicholas", "anchor"),
    "demetrios": ("Saint Demetrius", "spear"),
    "demetrius": ("Saint Demetrius", "spear"),
    "lambert": ("Saint Lambert", "mitre_episcopal"),
    "arnulf": ("Saint Arnulf of Metz", "crozier"),
    "arnold": ("Saint Arnulf of Metz", "crozier"),
    "humbert": ("Saint Hubert", "stag_attired"),
    "hubert": ("Saint Hubert", "stag_attired"),
    "maurice": ("Saint Maurice", "holy_lance"),
    "lawrence": ("Saint Lawrence", "codex_open"),
    "catherine": ("Saint Catherine", "catherine_wheel"),
    "helena": ("Saint Helena", "cross_patriarchal"),
    "constantine": ("Saint Constantine", "cross_patriarchal"),
    "konstantinos": ("Saint Constantine", "cross_patriarchal"),
    "mary": ("Saint Mary (Theotokos)", "fleur_de_lis"),
    "maria": ("Saint Mary (Theotokos)", "fleur_de_lis"),
}

# Concrete nickname canting -> charge
NICKNAME_CHARGE_MAP = [
    ("bear", "bear_rampant"),
    ("lion", "lion_rampant"),
    ("wolf", "wolf_statant"),
    ("eagle", "alerion"),
    ("hawk", "falcon_perched"),
    ("falcon", "falcon_perched"),
    ("swan", "swan_naiant"),
    ("raven", "raven_close"),
    ("bull", "bull_passant"),
    ("ox", "bull_passant"),
    ("dragon", "dragon"),
    ("stag", "stag_attired"),
    ("boar", "boar_passant"),
    ("ram", "ram_statant"),
    ("horse", "horse_courant"),
    ("hammer", "war_hammer"),
    ("axe", "battleaxe"),
    ("sword", "sword_crossed"),
    ("lance", "spear"),
    ("builder", "aqueduct_roman"),
    ("architect", "castrum"),
    ("law", "codex_open"),
    ("scholar", "codex_open"),
    ("holy", "agnus_dei"),
    ("pious", "cross"),
    ("saint", "mitre_episcopal"),
    ("confessor", "cross"),
    ("pilgrim", "escallop"),
    ("crusader", "cross_jerusalem"),
    ("conqueror", "sword_crossed"),
    ("great", "lions_affronted"),
    ("magnanimous", "sun_radiant"),
    ("wise", "codex_open"),
    ("just", "scales_justice"),
    ("iron", "pick_and_hammer"),
    ("peace", "olive_branch"),
    ("rose", "rose_seeded"),
    ("flower", "fleur_de_lis"),
]

# Transparent Tarraconian / Germanic / Romance canting toponym morphemes -> charge choices
# (STRICTLY skipped for Tier 3 Semantic Rupture and Procedure 1 Sinosphere titles!)
CANTING_MORPHEME_RULES: list[tuple[str, list[str]]] = [
    (r"(?:saltz|salz|hall(?:stat|e)?)", ["salt_pan"]),
    (r"(?:öl|oel|oliv)", ["olive_branch"]),
    (r"(?:granat|apfel|pomm)", ["pomegranate"]),
    (r"(?:bûch|buoch|schrift|recht|gericht|wâge|waage)", ["codex_open", "scales_justice"]),
    (r"(?:slüttel|schlüssel|clavis)", ["keys_crossed", "key_single"]),
    (r"(?:wasserleite|aquä|rör|aqueduct)", ["aqueduct_roman"]),
    (r"(?:eber|swîn|schwein|wild)", ["boar_passant"]),
    (r"(?:ochs|stîr|stier|rind|kuh)", ["bull_passant"]),
    (r"(?:widder|schâf|schaf|lamm)", ["ram_statant", "agnus_dei"]),
    (r"(?:swan|schwan)", ["swan_naiant"]),
    (r"(?:rab(?:e|en)|kroh|kräh)", ["raven_close"]),
    (r"(?:spitz|hake|bergwerk|îsen|eisen|erz|silber|kupfer)", ["pick_and_hammer", "war_hammer"]),
    (r"(?:kîrch|kirch|münster|munster|dom|klôster|kloster|abtei|zant[\-\s]|sanct|sankt|saint)",
     ["cross_patriarchal", "mitre_episcopal", "agnus_dei", "chalice", "crozier", "bell", "codex_open"]),
    (r"(?:burch|burg|kastel|castel|veste|turm|tûrn|warte|schantz|gorot|grad)",
     ["castrum", "roman_gate", "bridge_towered", "key_single", "shield_escutcheon"]),
    (r"(?:tor|porte|port|pforte|gasse)", ["roman_gate", "keys_crossed", "key_single"]),
    (r"(?:brücke|bruck|brück|pont)", ["bridge_towered", "bridge", "aqueduct_roman"]),
    (r"(?:berch|berg|fels|stein|höhe|alp|horn|kamm|spitz)", ["mount_triple", "pick_and_hammer", "ram_statant"]),
    (r"(?:vort|furt|bach|fluss|flûs|see|sê|wâser|wasser|brunn|quelle|münde|münd|strand|hafen|havn|meer|mêr|wôg)",
     ["waves", "aqueduct_roman", "galley_oared", "swan_naiant", "bridge_towered"]),
    (r"(?:walt|wald|holz|holtz|forst|hâg|hain|eich|linden|buch|tann|esche|birke)",
     ["oak_branch", "boar_passant", "olive_branch"]),
    (r"(?:kesten|kastan)", ["tree_chestnut"]),
    (r"(?:wîn|wein|reb)", ["grape_cluster", "amphora"]),
    (r"(?:rôse|rosen)", ["rose_seeded", "pomegranate"]),
    (r"(?:lîlje|lilie)", ["fleur_de_lis"]),
    (r"(?:korn|weitz|feld|velt|acker|au|wîse|garb)", ["wheatsheaf_garb", "bull_passant"]),
    (r"(?:adler|aar|arn|aler)", ["alerion"]),
    (r"(?:löw|lew|leu)", ["lion_rampant", "lions_affronted"]),
    (r"(?:bär|ber(?:en|n))", ["bear_rampant"]),
    (r"(?:wolf|wulf)", ["wolf_statant"]),
    (r"(?:hirsch|hirtz|reh)", ["stag_attired"]),
    (r"(?:ross|pferd|hengst)", ["horse_courant"]),
    (r"(?:fisch|visch|lachs|hecht)", ["fish_twin"]),
    (r"(?:falk|valk|habicht)", ["falcon_perched"]),
    (r"(?:drach|lindwurm)", ["dragon"]),
    (r"(?:krôn|kron|künig|könig|keiser)", ["crown", "crown_imperial"]),
    (r"(?:glock|klock|swen|zven)", ["bell"]),
    (r"(?:rad|mühl|mül|wagen)", ["wheel_spoked"]),
    (r"(?:schiff|anker|kiel|gal)", ["galley_oared", "anchor", "ship"]),
    (r"(?:sûl|säul|stûl|stul)", ["column_roman", "scales_justice"]),
    (r"(?:stern|stêrn|lûn|mônd|mond)", ["star_six_pointed"]),
    (r"(?:sonn|sunn)", ["sun_radiant"]),
    (r"(?:krütz|kreuz)", ["cross", "cross_patriarchal"]),
    (r"(?:schwert|swert|waffen|wîg)", ["sword_crossed"]),
    (r"(?:hammer|schmid)", ["war_hammer", "pick_and_hammer"]),
]

# Steppe / Rus' base tamga glyphs (deterministic per dynasty_id)
STEPPE_TAMGA_BASES = [
    "trident_rurik",
    "bident_khazar",
    "bow_turan",
    "arch_oghuz",
    "hook_kipchak",
    "cross_nestorian_steppe",
    "crescent_tamga",
    "fork_pechen",
    "ring_alan",
    "spear_bulgar",
    "sun_wheel_saka",
    "chevron_karluk",
]
STEPPE_BRANCH_STROKES = [
    "none",
    "left_barb",
    "right_barb",
    "base_crossbar",
    "top_dot",
    "double_barb",
    "lower_hook",
    "crescent_foot",
]

# Regional 867 baseline development estimates for anti-retroactive-leakage interpolation
SPHERE_BASE_DEV_867 = {
    "byzantine": 14.0,
    "sinosphere": 13.0,
    "islamic": 11.0,
    "indic": 10.0,
    "japanese": 9.0,
    "western_european": 6.0,
    "tarraconian_administrative": 6.0,
    "steppe_rus": 3.0,
    "african_other": 4.0,
}

# Heraldic beast animal_type -> charge
BEAST_TO_CHARGE = {
    "stag": "stag_attired",
    "hart": "stag_attired",
    "deer": "stag_attired",
    "elk": "stag_attire",
    "boar": "boar_passant",
    "bear": "bear_rampant",
    "wolf": "wolf_statant",
    "lion": "lion_rampant",
    "tiger": "lions_affronted",
    "leopard": "lion_rampant",
    "aurochs": "bull_passant",
    "bison": "bull_passant",
    "falcon": "falcon_perched",
    "eagle": "alerion",
}


def log(msg: str) -> None:
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def parse_date_tuple(d_str: str | None) -> tuple[int, int, int]:
    if not d_str:
        return (0, 0, 0)
    parts = d_str.split(".")
    try:
        y = int(parts[0]) if len(parts) > 0 else 0
        m = int(parts[1]) if len(parts) > 1 else 1
        d = int(parts[2]) if len(parts) > 2 else 1
        return (y, m, d)
    except ValueError:
        return (0, 0, 0)


def parse_year(d_str: str | None) -> int | None:
    y, _, _ = parse_date_tuple(d_str)
    return y if y > 0 else None


def det_pick(seed_key: str, options: list[str]) -> str:
    h = int(hashlib.sha256(seed_key.encode("utf-8")).hexdigest()[:8], 16)
    return options[h % len(options)]


def estimated_dev_at_year(dev_1194: float, sphere_867: str, year: int) -> float:
    """Monotonic interpolated county development preventing retroactive 1194 snapshot leakage."""
    base = SPHERE_BASE_DEV_867.get(sphere_867, 5.0)
    if year <= 867:
        return min(dev_1194, base)
    if year >= 1194:
        return float(dev_1194)
    frac = ((year - 867.0) / (1194.0 - 867.0)) ** 1.35
    val = base + max(0.0, dev_1194 - base) * frac
    return max(1.0, min(float(dev_1194), val))


def sino_seal_rank(tier: str) -> str:
    if tier in ("hegemony", "empire"):
        return "bao_imperial"
    if tier in ("kingdom", "duchy"):
        return "yin_kingdom_duchy"
    if tier == "county":
        return "yin_county"
    return "zhuji_barony"


def non_christian_ecclesiastical_charge(tk: str, religion_type: str | None, is_aniconic: bool = False) -> str:
    """Return an authentic non-Christian sacred/institutional charge for a non-Christian faith."""
    if religion_type == "islam_religion":
        return det_pick(f"sac_isl:{tk}", ["crescent_moon", "star_six_pointed", "column_roman", "codex_open", "scales_justice", "olive_branch"])
    if religion_type == "judaism_religion":
        return det_pick(f"sac_jud:{tk}", ["star_six_pointed", "column_roman", "chalice", "mount_triple", "codex_open", "olive_branch", "scales_justice"])
    if religion_type in ("buddhism_religion", "hinduism_religion", "jainism_religion", "bon_religion"):
        pool = ["wheel_spoked", "sun_radiant", "rose_seeded", "mount_triple", "pomegranate", "codex_open"]
        if not is_aniconic:
            pool.extend(["lion_rampant", "bull_passant", "swan_naiant"])
        return det_pick(f"sac_dh:{tk}", pool)
    if religion_type in ("zoroastrianism_religion", "dualism_religion", "yazidism_religion"):
        return det_pick(f"sac_zor:{tk}", ["sun_radiant", "star_six_pointed", "mount_triple", "pomegranate"])
    # Confucian, Taoist, Shinto, Siberian, Tengri, Pagan
    return det_pick(f"sac_oth:{tk}", ["sun_radiant", "star_six_pointed", "oak_branch", "mount_triple", "chalice", "codex_open"])


def christian_ecclesiastical_charge(tk: str, tier: str, is_aniconic: bool = False) -> str:
    """Diversify Christian cathedral/church charges so baronies & churches do not clone crosses."""
    if tier in ("archdiocese", "head_of_faith"):
        hi_pool = ["cross_patriarchal", "mitre_episcopal", "crozier", "chalice", "codex_open", "keys_crossed", "cross"]
        if not is_aniconic:
            hi_pool.append("agnus_dei")
        return det_pick(f"chr_hi:{tk}", hi_pool)
    pool = [
        "cross", "crozier", "chalice", "bell", "cross_patriarchal",
        "mitre_episcopal", "codex_open", "fleur_de_lis", "olive_branch",
    ]
    if not is_aniconic:
        pool.extend(["agnus_dei", "escallop"])
    return det_pick(f"chr_lo:{tk}", pool)


def sanitize_aniconic_charge(charge: str, religion_type: str | None, is_aniconic: bool, tk: str = "") -> str:
    # 1. Strip animate charges under aniconism / iconoclasm
    if is_aniconic and charge in ANIMATE_CHARGES:
        if religion_type == "christianity_religion":
            charge = "cross"
        elif religion_type == "islam_religion":
            charge = det_pick(f"an_isl:{tk or charge}", ["crescent_moon", "star_six_pointed", "olive_branch", "codex_open"])
        else:
            charge = det_pick(f"an_gen:{tk or charge}", ["star_six_pointed", "sun_radiant", "olive_branch"])
    # 2. Strip Christian confessional charges from non-Christian titles/characters
    if religion_type and religion_type != "christianity_religion" and charge in CHRISTIAN_CONFESSIONAL_CHARGES:
        return non_christian_ecclesiastical_charge(tk or religion_type, religion_type, is_aniconic)
    return charge


def detect_canting_charge(
    name_tarr: str,
    name_direct: str,
    tk: str = "",
    is_aniconic: bool = False,
    religion_type: str | None = None,
) -> str | None:
    text = f"{name_tarr} {name_direct}".lower()
    for pat, choices in CANTING_MORPHEME_RULES:
        if re.search(pat, text):
            raw = det_pick(f"cant:{tk}:{pat[:12]}", choices)
            return sanitize_aniconic_charge(raw, religion_type, is_aniconic, tk)
    return None


def pick_geographic_charge(trec: dict[str, Any], is_aniconic: bool, religion_type: str | None) -> str:
    flags = trec.get("flags", {})
    ht = trec.get("holding_type")
    tk = trec["title_key"]
    tags = set(trec.get("biome_economic_tags") or [])
    is_med = "mediterranean_zone" in tags or trec.get("cradle_region") in ("tarraconian_catalonia_aragon", "septimania")

    if flags.get("has_saint_shrine") and not is_aniconic:
        if not religion_type or religion_type == "christianity_religion":
            return christian_ecclesiastical_charge(tk, trec["tier"], is_aniconic)
        return non_christian_ecclesiastical_charge(tk, religion_type, is_aniconic)
    if flags.get("has_cathedral") or ht == "church":
        if not religion_type or religion_type == "christianity_religion":
            return christian_ecclesiastical_charge(tk, trec["tier"], is_aniconic)
        return non_christian_ecclesiastical_charge(tk, religion_type, is_aniconic)
    if flags.get("has_mine") or flags.get("has_quarry") or "mining_quarry" in tags:
        return det_pick(f"mine:{tk}", ["pick_and_hammer", "salt_pan", "war_hammer"])
    if flags.get("has_university") or flags.get("is_university_or_juridical_seat") or "learning_juridical" in tags:
        return sanitize_aniconic_charge(
            det_pick(f"uni:{tk}", ["codex_open", "scales_justice", "star_six_pointed", "sun_radiant", "aqueduct_roman"]),
            religion_type, is_aniconic, tk,
        )
    if flags.get("has_tradeport") or flags.get("is_sea_coast") or flags.get("is_naval_prefecture"):
        if is_med:
            pool = ["galley_oared", "anchor", "waves", "amphora", "olive_branch"]
        else:
            pool = ["ship", "anchor", "waves", "salt_pan"]
        if not is_aniconic:
            pool.extend(["swan_naiant", "fish_twin"])
        return sanitize_aniconic_charge(det_pick(f"sea:{tk}", pool), religion_type, is_aniconic, tk)
    if flags.get("has_holy_order"):
        return "cross_jerusalem" if (not religion_type or religion_type == "christianity_religion") else "sword_crossed"
    if flags.get("is_frontier_limes") or "frontier_fortification" in tags:
        pool = ["key_single", "keys_crossed", "bridge_towered", "spear", "sword_crossed", "flanged_mace", "shield_escutcheon", "castrum"]
        if not is_aniconic:
            pool.append("lions_affronted")
        return sanitize_aniconic_charge(det_pick(f"lim:{tk}", pool), religion_type, is_aniconic, tk)
    if "watermill_hydraulics" in tags:
        return det_pick(f"hyd:{tk}", ["aqueduct_roman", "bridge_towered", "wheel_spoked", "waves"])
    if "orchards_viticulture" in tags:
        if is_med:
            return det_pick(f"orc_m:{tk}", ["olive_branch", "pomegranate", "amphora", "grape_cluster"])
        return det_pick(f"orc_t:{tk}", ["grape_cluster", "pomegranate", "oak_branch", "tree_chestnut"])
    if "hunting_grounds" in tags and not is_aniconic:
        return det_pick(f"hnt:{tk}", ["boar_passant", "stag_attired", "falcon_perched", "wolf_statant"])
    if "pastures_livestock" in tags and not is_aniconic:
        return det_pick(f"pas:{tk}", ["bull_passant", "ram_statant", "horse_courant", "wheatsheaf_garb"])
    if "timber_forestry" in tags:
        tpool = ["oak_branch", "tree_chestnut"]
        if not is_aniconic:
            tpool.extend(["bear_rampant", "raven_close", "boar_passant"])
        return det_pick(f"tim:{tk}", tpool)
    if flags.get("is_metropolis") or ht == "city" or "civic_guild" in tags:
        pool = [
            "scales_justice", "keys_crossed", "key_single", "aqueduct_roman",
            "bridge_towered", "codex_open", "salt_pan", "amphora",
            "roman_gate", "wheel_spoked", "bell", "column_roman",
        ]
        return det_pick(f"city:{tk}", pool)
    if ht == "castle":
        pool = [
            "key_single", "shield_escutcheon", "bridge_towered", "spear",
            "sword_crossed", "mount_triple", "olive_branch", "castrum",
        ]
        if not is_aniconic:
            pool.extend(["boar_passant", "lions_affronted", "raven_close", "bull_passant"])
        return sanitize_aniconic_charge(det_pick(f"cas:{tk}", pool), religion_type, is_aniconic, tk)

    # Biome / general fallback spread across diverse glyphs (keeping c_*/b_* rich)
    pool = [
        "mount_triple", "oak_branch", "wheatsheaf_garb", "star_six_pointed",
        "sun_radiant", "rose_seeded", "waves", "column_roman",
        "aqueduct_roman", "scales_justice", "key_single", "olive_branch",
        "pomegranate", "amphora", "pick_and_hammer", "castrum",
    ]
    if not is_aniconic:
        pool.extend([
            "stag_attired", "falcon_perched", "lion_rampant", "wolf_statant",
            "alerion", "boar_passant", "bull_passant", "ram_statant",
            "swan_naiant", "raven_close",
        ])
    return sanitize_aniconic_charge(det_pick(tk, pool), religion_type, is_aniconic, tk)


def pick_composite_secondary_charge(
    trec: dict[str, Any],
    primary_charge: str,
    is_aniconic: bool,
    religion_type: str | None,
    seal_charge: str | None = None,
) -> str | None:
    """
    Deterministically select a complementary secondary_charge to build a
    two-motif composite emblem when a title carries clear dual context
    (geography + civic/institutional seat). Strictly != primary_charge.
    """
    if not primary_charge or primary_charge == "none" or trec.get("is_procedure1_sinosphere"):
        return None
    flags = trec.get("flags", {})
    tags = set(trec.get("biome_economic_tags") or [])
    tk = trec["title_key"]
    tier = trec["tier"]

    # Composite candidates ordered by natural geographic + institutional complementarity
    cands: list[str] = []
    if flags.get("is_sea_coast") or flags.get("has_tradeport") or flags.get("is_naval_prefecture"):
        cands.extend(["waves", "anchor", "star_six_pointed", "keys_crossed"])
    if "highland_topography" in tags or primary_charge in ("castrum", "pick_and_hammer", "ram_statant"):
        cands.extend(["mount_triple", "star_six_pointed", "sun_radiant"])
    if flags.get("is_frontier_limes") or "frontier_fortification" in tags:
        cands.extend(["spear", "key_single", "star_six_pointed", "shield_escutcheon"])
    if flags.get("is_metropolis") or flags.get("is_commune"):
        cands.extend(["scales_justice", "keys_crossed", "codex_open", "roman_gate", "olive_branch"])
    if flags.get("has_cathedral") or trec.get("holding_type") == "church":
        if not religion_type or religion_type == "christianity_religion":
            cands.extend(["cross", "olive_branch", "star_six_pointed", "codex_open"])
        else:
            cands.extend(["star_six_pointed", "olive_branch", "crescent_moon"])
    if flags.get("has_university") or flags.get("is_university_or_juridical_seat"):
        cands.extend(["codex_open", "star_six_pointed", "scales_justice", "sun_radiant"])
    if seal_charge and seal_charge not in ("none", primary_charge):
        cands.append(seal_charge)

    # Filter distinct & confessional/aniconic safe
    filtered: list[str] = []
    for cand in cands:
        safe = sanitize_aniconic_charge(cand, religion_type, is_aniconic, f"sec:{tk}")
        if safe and safe != "none" and safe != primary_charge and safe not in filtered:
            filtered.append(safe)
    if not filtered:
        return None

    # Emit composites selectively so single-charge and multi-charge forms remain balanced:
    # ~55% of non-Sinosphere duchies/kingdoms/counties with dual signals, ~22% of baronies
    h = int(hashlib.sha256(f"comp:{tk}".encode("utf-8")).hexdigest()[:8], 16) % 100
    thresh = 55 if tier in ("empire", "kingdom", "duchy", "county") else 22
    if h >= thresh:
        return None
    return filtered[h % len(filtered)]


# Class I 989-1059 Imperial Cradle Charter definitions (strictly territorial/constitutional, zero house tinctures)
CRADLE_CHARTER_DEFS: dict[str, dict[str, Any]] = {
    # Metz & Lothringian Imperial Heritage
    "c_metz": {
        "year": 867,
        "label": "Metz Civic Bipartition Charter",
        "charge": "none",
        "attested_colors": {"field": "argent", "pattern": "per_pale", "secondary_tincture": "sable"},
    },
    "d_upper_lorraine": {
        "year": 1059,
        "label": "Ober-Lôtringen Gubernat Charter",
        "charge": "alerion",
        "secondary_charge": "sword_crossed",
        "attested_colors": {"field": "or", "secondary_tincture": "gules", "charge_tincture": "argent", "pattern_high_medieval": "bend"},
    },
    "k_lotharingia": {
        "year": 1069,
        "label": "Lôtringen Imperial Regenat Charter",
        "charge": "alerion",
        "attested_colors": {"field": "or", "secondary_tincture": "gules", "charge_tincture": "argent", "pattern_high_medieval": "bend"},
    },
    "c_nancy": {
        "year": 1069,
        "label": "Nancey Lothringian Alerion Charter",
        "charge": "alerion",
        "attested_colors": {"field": "or", "secondary_tincture": "gules", "charge_tincture": "argent", "pattern_high_medieval": "bend"},
    },
    "d_bar": {
        "year": 1069,
        "label": "Barrois Lothringian March Charter",
        "charge": "fish_twin",
        "attested_colors": {"field": "azure", "secondary_tincture": "or", "charge_tincture": "or"},
    },
    # Tarraconian Catalonia & Aragon (Senyera Gold & Gules / Maritime Pales Undy)
    "c_tarragona": {
        "year": 1059,
        "label": "Tarracôna Imperial Metropolis Charter",
        "charge": "aqueduct_roman",
        "secondary_charge": "waves",
        "attested_colors": {"field": "or", "secondary_tincture": "gules", "charge_tincture": "gules", "pattern_high_medieval": "pales_undy"},
    },
    "c_barcelona": {
        "year": 1059,
        "label": "Barschilune Maritime Prefecture Charter",
        "charge": "galley_oared",
        "secondary_charge": "roman_gate",
        "attested_colors": {"field": "or", "secondary_tincture": "gules", "charge_tincture": "sable", "pattern_high_medieval": "pales_undy"},
    },
    "d_barcelona": {
        "year": 1059,
        "label": "Barschilune Core Gubernat Charter",
        "charge": "crown_imperial",
        "attested_colors": {"field": "or", "secondary_tincture": "gules", "charge_tincture": "gules", "pattern_high_medieval": "pales"},
    },
    "c_girona": {
        "year": 1059,
        "label": "Gîrôna Onyar Bridge Charter",
        "charge": "bridge_towered",
        "secondary_charge": "cross",
        "attested_colors": {"field": "or", "secondary_tincture": "gules", "charge_tincture": "sable", "pattern_high_medieval": "pales"},
    },
    "c_lleida": {
        "year": 1059,
        "label": "Lleida Imperial Studium Charter",
        "charge": "olive_branch",
        "secondary_charge": "codex_open",
        "attested_colors": {"field": "or", "secondary_tincture": "gules", "charge_tincture": "vert", "pattern_high_medieval": "pales"},
    },
    "c_urgell": {
        "year": 1059,
        "label": "Urgel Pyrenean Episcopal Charter",
        "charge": "mitre_episcopal",
        "secondary_charge": "mount_triple",
        "attested_colors": {"field": "gules", "secondary_tincture": "or", "charge_tincture": "or"},
    },
    "d_aragon": {
        "year": 1022,
        "label": "Aragôn Pyrenean Cross Charter",
        "charge": "cross_patriarchal",
        "attested_colors": {"field": "azure", "charge_tincture": "argent"},
    },
    "c_zaragoza": {
        "year": 1059,
        "label": "Caesaraugusta Imperial Gate Charter",
        "charge": "roman_gate",
        "secondary_charge": "lions_affronted",
        "attested_colors": {"field": "gules", "secondary_tincture": "or", "charge_tincture": "or", "pattern_high_medieval": "pales"},
    },
    "d_valencia": {
        "year": 1059,
        "label": "Valenzîa Huerta Charter",
        "charge": "pomegranate",
        "secondary_charge": "galley_oared",
        "attested_colors": {"field": "or", "secondary_tincture": "gules", "charge_tincture": "vert", "pattern_high_medieval": "pales_undy"},
    },
    "c_valencia": {
        "year": 1059,
        "label": "Valenzîa City Sea-Gate Charter",
        "charge": "galley_oared",
        "secondary_charge": "pomegranate",
        "attested_colors": {"field": "or", "secondary_tincture": "gules", "charge_tincture": "sable", "pattern_high_medieval": "pales_undy"},
    },
    "k_valencia": {
        "year": 1059,
        "label": "Valenzîa Royal Governorate Charter",
        "charge": "keys_crossed",
        "attested_colors": {"field": "or", "secondary_tincture": "gules", "charge_tincture": "sable", "pattern_high_medieval": "pales"},
    },
    "d_mallorca": {
        "year": 1080,
        "label": "Mallorca Maritime Armada Charter",
        "charge": "galley_oared",
        "attested_colors": {"field": "or", "secondary_tincture": "gules", "charge_tincture": "sable", "pattern_high_medieval": "pales_undy"},
    },
    # Septimania
    "d_languedoc": {
        "year": 1059,
        "label": "Septimânjen Consular Cross Charter",
        "charge": "cross_patriarchal",
        "secondary_charge": "olive_branch",
        "attested_colors": {"field": "gules", "charge_tincture": "or"},
    },
    "c_montpellier": {
        "year": 1059,
        "label": "Montpelliêr Juridical Seat Charter",
        "charge": "codex_open",
        "secondary_charge": "scales_justice",
        "attested_colors": {"field": "gules", "charge_tincture": "or"},
    },
}


def infer_relic_charge(art: dict[str, Any], is_aniconic: bool, religion_type: str | None) -> str:
    nl = (art.get("name") or "").lower()
    dl = (art.get("description") or "").lower()
    if "crozier" in nl or "staff" in nl or "pallium" in nl:
        return sanitize_aniconic_charge("crozier", religion_type, is_aniconic, nl)
    if "sword" in nl or "dhulfiqar" in nl:
        return "sword_crossed"
    if "lance" in nl or "spear" in nl or "trishul" in nl:
        return "holy_lance"
    if "crown" in nl:
        return "crown_imperial"
    if "chalice" in nl or "cup" in nl or "myron" in nl:
        return "chalice"
    if "miraculous water" in dl or "spring" in dl:
        return "waves"
    if "cross" in nl:
        return sanitize_aniconic_charge("cross_patriarchal", religion_type, is_aniconic, nl)
    if "tooth" in nl or "vajrasana" in nl or "wheel" in nl or "buddha" in nl:
        return "wheel_spoked"
    if "derafsh kaviani" in nl:
        return "star_six_pointed"
    if "stele" in nl or "pillar" in nl:
        return "column_roman"
    if "tree" in nl or "oak" in nl or "branch" in nl:
        return "oak_branch"
    if "mirror" in nl or "kagami" in nl:
        return "sun_radiant"
    if religion_type == "islam_religion":
        return "crescent_moon"
    return sanitize_aniconic_charge("cross_patriarchal", religion_type, is_aniconic, nl)


def main() -> None:
    t0 = time.time()
    log("Stage 2: Loading Stage 0 index, Wave 0 registry, and Phase 1 save datasets ...")

    stage0 = json.loads((DATA_DIR / "symbol_stage0_index.json").read_text(encoding="utf-8"))["titles"]
    wave0 = json.loads((DATA_DIR / "pre867_vetted_symbols.json").read_text(encoding="utf-8"))["symbols"]
    titles_hist = json.loads((DATA_DIR / "title_sovereign_histories.json").read_text(encoding="utf-8"))["titles"]
    chars_data = json.loads((DATA_DIR / "save_characters_867_1194.json").read_text(encoding="utf-8"))["characters"]
    cult_data = json.loads((DATA_DIR / "save_cultures_metadata.json").read_text(encoding="utf-8"))["cultures"]
    eccl_data = json.loads((DATA_DIR / "save_ecclesiastical_context.json").read_text(encoding="utf-8"))
    artifacts_data = json.loads((DATA_DIR / "save_artifacts_867_1194.json").read_text(encoding="utf-8"))["artifacts"]
    prov_counties = json.loads((DATA_DIR / "province_institutions_867_1194.json").read_text(encoding="utf-8"))["counties"]

    faiths = eccl_data["faiths"]
    rites = eccl_data.get("rites", {})

    def get_title_county_inst(trec: dict[str, Any]) -> dict[str, Any]:
        tk = trec["title_key"]
        if tk in prov_counties:
            return prov_counties[tk]
        hier = trec.get("hierarchy", {})
        for k in ("county", "capital_county", "metropolitan_county"):
            ck = hier.get(k)
            if ck and ck in prov_counties:
                return prov_counties[ck]
        return {}

    def get_title_religion_and_aniconism(trec: dict[str, Any]) -> tuple[str | None, bool]:
        ci = get_title_county_inst(trec)
        fid = ci.get("faith_id_1194")
        rid = ci.get("rite_id_1194")
        rel_t = ci.get("religion_type_1194")
        fobj = faiths.get(str(fid), {}) if fid is not None else {}
        robj = rites.get(str(rid), {}) if rid is not None else {}
        if not rel_t:
            rel_t = fobj.get("religion_type")
        # Fallback to current 1194 holder if title has no county record (e.g. HoF)
        if not rel_t:
            th = titles_hist.get(trec["title_key"], {})
            hid = th.get("holder_id")
            if hid is not None:
                ch = chars_data.get(str(hid), {})
                cfid = ch.get("faith_id")
                crid = ch.get("rite_id")
                fobj = faiths.get(str(cfid), {}) if cfid is not None else fobj
                robj = rites.get(str(crid), {}) if crid is not None else robj
                rel_t = fobj.get("religion_type")
        sphere = trec.get("civilizational_sphere")
        is_anic = (
            bool(fobj.get("is_aniconic"))
            or bool(robj.get("is_aniconic"))
            or rel_t == "islam_religion"
            or sphere == "islamic"
        )
        return rel_t, is_anic

    def get_char_religion(ch: dict[str, Any]) -> str | None:
        fid = ch.get("faith_id")
        if fid is not None and str(fid) in faiths:
            return faiths[str(fid)].get("religion_type")
        return None

    # Index personal-seal-eligible CK3 artifacts by owner_id and creator/recipient
    char_personal_artifacts: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for a in artifacts_data.values():
        if not a.get("personal_seal_eligible"):
            continue
        if a["artifact_class"] in ("personal_pilgrimage_badge", "legendary_hunt_trophy"):
            oid = a.get("owner_id")
            if oid is not None:
                char_personal_artifacts[oid].append(a)
            cid = a.get("creator_id")
            if cid is not None and cid != oid:
                char_personal_artifacts[cid].append(a)

    # Precompute deterministic sibling birth-order per dynasty for Steppe/Rus' tamga branch strokes
    dynasty_members: dict[int, list[tuple[tuple[int, int, int], int]]] = defaultdict(list)
    for cid_s, ch in chars_data.items():
        did = ch.get("dynasty_id")
        if did is not None:
            dynasty_members[did].append((parse_date_tuple(ch.get("birth")), int(cid_s)))
    char_branch_rank: dict[int, int] = {}
    for did, members in dynasty_members.items():
        members.sort()
        for idx_m, (_, cid) in enumerate(members):
            char_branch_rank[cid] = idx_m

    # Helper: exact era check using culture_era_data join years
    def culture_reached_era(culture_id: int | None, era_name: str, year: int) -> bool:
        if culture_id is None:
            return year >= (950 if era_name == "culture_era_early_medieval" else 1080)
        cobj = cult_data.get(str(culture_id))
        if not cobj:
            return year >= (950 if era_name == "culture_era_early_medieval" else 1080)
        join_years = cobj.get("era_join_years", {})
        if era_name in join_years:
            return year >= join_years[era_name]
        # If culture started in or already left tribal before join was recorded
        left_years = cobj.get("era_left_years", {})
        if era_name == "culture_era_early_medieval":
            if "culture_era_tribal" in left_years:
                return year >= left_years["culture_era_tribal"]
            # Check if culture already has early_medieval progress > 0 at creation
            for ed in cobj.get("culture_era_data", []):
                if ed.get("type") == "culture_era_early_medieval" and ed.get("progress", 0) > 0:
                    cr_y = parse_year(cobj.get("created")) or 867
                    return year >= cr_y
        if era_name == "culture_era_high_medieval":
            if "culture_era_early_medieval" in left_years:
                return year >= left_years["culture_era_early_medieval"]
        return False

    # =========================================================================
    # Live World State Registries
    # =========================================================================
    active_personal_seals: dict[int, dict[str, Any]] = {}
    local_visual_artifacts: dict[str, list[dict[str, Any]]] = defaultdict(list)
    kin_tenure_log: dict[str, dict[str, Any]] = {}  # title_key -> {dynasty_id, house_id, streak, last_motif, last_char_id, first_year}
    adopted_title_symbols: dict[str, dict[str, Any]] = {}
    house_last_seal: dict[int, dict[str, Any]] = {}  # house_id -> last personal seal motif (for kin continuity)

    # Helper: commission a colorless personal seal for char_id at date year
    def maybe_commission_personal_seal(
        char_id: int,
        year: int,
        title_key: str,
        tier: str,
        sphere: str,
        is_independent: bool,
        tenure_years: float,
        kin_streak: int,
        government: str | None,
    ) -> dict[str, Any] | None:
        if char_id in active_personal_seals:
            return active_personal_seals[char_id]

        ch = chars_data.get(str(char_id))
        if not ch:
            return None

        # Enforce causal bounds: birth_year <= seal_year <= death_year
        by = parse_year(ch.get("birth"))
        dy = parse_year(ch.get("death"))
        seal_y = year
        if by is not None and seal_y < by:
            seal_y = by
        if dy is not None and seal_y > dy:
            seal_y = dy
        if by is not None and dy is not None and seal_y < by:
            return None

        # Holder sanity guards: age >= 14 (except child monarch King+ regency) & tenure >= 1y (except King+/Wave0)
        age = (seal_y - by) if by is not None else 25
        is_high_monarch = tier in ("hegemony", "empire", "kingdom")
        if age < 14 and not is_high_monarch:
            return None
        if tenure_years < 1.0 and not is_high_monarch:
            return None

        cult_id = ch.get("resolved_culture_id")
        traits = set(ch.get("traits", []))
        hid = ch.get("dynasty_house_id")
        did = ch.get("dynasty_id")
        fid = ch.get("faith_id")
        rid = ch.get("rite_id")
        fobj = faiths.get(str(fid), {}) if fid is not None else {}
        robj = rites.get(str(rid), {}) if rid is not None else {}
        rel_t = fobj.get("religion_type")
        is_aniconic = (
            bool(ch.get("is_aniconic_faith"))
            or bool(fobj.get("is_aniconic"))
            or bool(robj.get("is_aniconic"))
            or rel_t == "islam_religion"
            or sphere == "islamic"
        )

        # Sphere x Era x Rank eligibility gate
        if sphere == "sinosphere":
            # Regular magistrates use office chops; only sovereigns/princes get personal seals
            if not is_high_monarch and not is_independent:
                return None
        elif sphere == "western_european":
            if not (
                is_high_monarch
                or tier in ("archdiocese", "head_of_faith")
                or is_independent
                or (tier == "duchy" and (culture_reached_era(cult_id, "culture_era_early_medieval", seal_y) or kin_streak >= 2))
                or (tier in ("county", "barony") and (culture_reached_era(cult_id, "culture_era_high_medieval", seal_y) or (seal_y >= 989 and government == "administrative_government")))
            ):
                return None
        elif sphere == "african_other":
            if not (is_high_monarch or is_independent):
                return None

        # Determine physical personal-seal format (ALWAYS colorless!)
        if sphere == "steppe_rus":
            fmt = "tamga_znak"
        elif sphere == "byzantine":
            fmt = "byzantine_molybdobulla"
        elif sphere == "islamic":
            fmt = "khatam_signet"
        elif sphere == "indic":
            fmt = "lanchana_mudra"
        elif sphere == "japanese":
            fmt = "kamon_mon"
        else:
            fmt = "sigillum_wax_lead"

        # Build Personal Seal Motif following the finalized Priority Stack
        is_bastard_founder = "bastard_founder" in traits
        is_populist = bool(traits & TRAIT_POPULIST)
        fname = ch.get("first_name") or ""
        nname = ch.get("nickname") or ""

        motif_type = "monogram_cruciform"
        charge = "none"
        patron_saint: str | None = None
        source_signals: list[str] = []
        tamga_base: str | None = None
        branch_stroke: str | None = None

        # Step 1: Kin / predecessor continuity (broken by bastard_founder or populist)
        if fmt == "tamga_znak" and did is not None:
            tamga_base = STEPPE_TAMGA_BASES[did % len(STEPPE_TAMGA_BASES)]
            br_idx = char_branch_rank.get(char_id, 0)
            if is_bastard_founder:
                br_idx = (br_idx + 3) % len(STEPPE_BRANCH_STROKES)
                source_signals.append("bastard_founder_branch_break")
            branch_stroke = STEPPE_BRANCH_STROKES[br_idx % len(STEPPE_BRANCH_STROKES)]
            motif_type = "tamga_znak"
            charge = "bow_and_arrow" if not is_aniconic else "star_six_pointed"
            source_signals.append("dynastic_tamga_lineage")
        elif hid is not None and hid in house_last_seal and not is_bastard_founder and not is_populist:
            prev = house_last_seal[hid]
            if prev.get("patron_saint"):
                patron_saint = prev["patron_saint"]
                charge = prev.get("secondary_charge", "cross")
                source_signals.append("kin_patron_continuity")

        # Step 2: Christian baptismal name-saint, concrete nickname canting, & owned personal artifacts
        if not patron_saint and rel_t == "christianity_religion" and not is_aniconic:
            fn_l = fname.lower().split()[0] if fname else ""
            if fn_l in NAME_SAINT_MAP:
                patron_saint, st_charge = NAME_SAINT_MAP[fn_l]
                if charge == "none":
                    charge = st_charge
                source_signals.append(f"name_saint:{patron_saint}")

        if nname and not is_populist:
            nn_l = nname.lower()
            for kw, nc in NICKNAME_CHARGE_MAP:
                if kw in nn_l:
                    charge = nc
                    source_signals.append(f"nickname_canting:{kw}")
                    break

        # Check owned personal artifacts (pilgrimage badges, legendary hunt trophies created <= seal_y)
        for pa in char_personal_artifacts.get(char_id, []):
            py = pa.get("created_year") or 0
            if py > seal_y:
                continue
            if pa["artifact_class"] == "legendary_hunt_trophy" and not is_aniconic:
                atype = (pa.get("animal_type") or "").lower()
                if atype in BEAST_TO_CHARGE:
                    charge = BEAST_TO_CHARGE[atype]
                    source_signals.append(f"hunt_trophy:{atype}")
                    break
            elif pa["artifact_class"] == "personal_pilgrimage_badge":
                if rel_t == "christianity_religion":
                    charge = "cross_jerusalem" if "jerusalem" in (pa.get("name") or "").lower() else "escallop"
                    source_signals.append("pilgrimage_badge")
                    break

        # Step 3: Finalized Personal Seal Trait Matrix (strictly ignoring TRAIT_EXCLUDED)
        vetted_traits = traits - TRAIT_EXCLUDED
        if is_populist:
            motif_type = "civic_communal_seal"
            charge = det_pick(f"pop:{char_id}", ["wheatsheaf_garb", "oak_branch", "cross", "scales_justice"])
            source_signals.append("populist_leader_civic")
        elif charge == "none":
            if vetted_traits & {"augustus", "born_in_the_purple"}:
                motif_type = "imperial_monogram"
                charge = "alerion" if not is_aniconic else "cross_patriarchal"
                source_signals.append("imperial_dignity_trait")
            elif "architect" in vetted_traits:
                motif_type = "architectural_seal"
                charge = det_pick(f"arch:{char_id}", ["aqueduct_roman", "bridge_towered", "castrum", "roman_gate", "column_roman"])
                source_signals.append("trait:architect")
            elif vetted_traits & {"lifestyle_hunter"} and not is_aniconic:
                motif_type = "venatic_signet"
                charge = det_pick(f"hunt:{char_id}", ["stag_attired", "boar_passant", "stag_attire", "falcon_perched"])
                source_signals.append("trait:lifestyle_hunter")
            elif vetted_traits & {"viking", "varangian"}:
                motif_type = "maritime_martial_seal"
                charge = "ship" if "viking" in vetted_traits else "battleaxe"
                source_signals.append("trait:viking_varangian")
            elif vetted_traits & {"charioteer_blue", "charioteer_green", "charioteer_red", "charioteer_white"} and not is_aniconic:
                motif_type = "hippodrome_monogram"
                charge = "horse_courant"
                source_signals.append("trait:byzantine_charioteer")
            elif vetted_traits & {"confucian_education"}:
                motif_type = "scholarly_chop_monogram"
                charge = "none"
                source_signals.append("trait:confucian_education")
            elif vetted_traits & TRAIT_ECCLESIASTICAL:
                motif_type = "devotional_seal"
                if rel_t == "christianity_religion" or not rel_t:
                    if vetted_traits & {"cleric", "lifestyle_seasoned_pastor"}:
                        cl_pool = ["mitre_episcopal", "crozier", "chalice", "codex_open", "cross"]
                        if not is_aniconic:
                            cl_pool.append("agnus_dei")
                        charge = det_pick(f"ecc_cl:{char_id}", cl_pool)
                    elif vetted_traits & {"pilgrim"}:
                        charge = "escallop"
                    elif vetted_traits & {"faith_warrior", "order_member"}:
                        charge = "cross_jerusalem"
                    else:
                        charge = det_pick(f"ecc_ch:{char_id}", ["cross", "chalice", "olive_branch", "bell", "mitre_episcopal", "cross_patriarchal"])
                else:
                    charge = non_christian_ecclesiastical_charge(f"ps:{char_id}", rel_t, is_aniconic)
                source_signals.append("trait:ecclesiastical")
            elif vetted_traits & TRAIT_IMPERIAL_OFFICE:
                motif_type = "administrative_monogram"
                if "just" in vetted_traits:
                    charge = "scales_justice"
                elif vetted_traits & {"administrator", "governor", "overseer"}:
                    charge = det_pick(f"adm_gov:{char_id}", ["scales_justice", "keys_crossed", "codex_open", "column_roman"])
                else:
                    charge = det_pick(f"adm:{char_id}", ["column_roman", "wheel_spoked", "wheatsheaf_garb", "aqueduct_roman", "key_single", "sword_crossed"])
                source_signals.append("trait:imperial_administrative")
            elif vetted_traits & TRAIT_DIPLOMATIC:
                motif_type = "courtly_signet"
                dp_pool = ["fleur_de_lis", "rose_seeded", "olive_branch", "oak_branch", "sun_radiant", "star_six_pointed"]
                if not is_aniconic:
                    dp_pool.append("swan_naiant")
                charge = det_pick(f"dip:{char_id}", dp_pool)
                source_signals.append("trait:diplomatic_courtly")
            elif vetted_traits & TRAIT_LEARNING_BOTANICAL:
                motif_type = "scholarly_botanical_seal"
                if vetted_traits & {"lifestyle_gardener", "lifestyle_herbalist", "lifestyle_poet"}:
                    charge = det_pick(f"bot:{char_id}", ["olive_branch", "pomegranate", "rose_seeded", "amphora", "grape_cluster", "fleur_de_lis"])
                else:
                    charge = det_pick(f"sch:{char_id}", ["codex_open", "star_six_pointed", "sun_radiant", "olive_branch"])
                source_signals.append("trait:learning_botanical")
            elif vetted_traits & TRAIT_MARTIAL_HUNT:
                motif_type = "martial_equestrian_seal"
                m_pool = ["sword_crossed", "spear", "battleaxe", "flanged_mace", "shield_escutcheon", "castrum"]
                if not is_aniconic:
                    m_pool.extend(["lion_rampant", "lions_affronted", "alerion", "dragon", "boar_passant"])
                charge = det_pick(f"mar:{char_id}", m_pool)
                source_signals.append("trait:martial")
            elif vetted_traits & TRAIT_INTRIGUE_SECRETUM:
                motif_type = "secretum_intaglio"
                s_pool = ["crescent_moon", "star_six_pointed", "key_single"] if rel_t == "islam_religion" else ["key_single", "star_six_pointed", "column_roman"]
                if not is_aniconic:
                    s_pool.extend(["wolf_statant", "falcon_perched", "raven_close"])
                charge = det_pick(f"sec:{char_id}", s_pool)
                source_signals.append("trait:intrigue_secretum")
            else:
                motif_type = "monogram_cruciform"
                def_pool = ["star_six_pointed", "sun_radiant", "oak_branch", "olive_branch", "key_single"]
                if rel_t == "christianity_religion" or not rel_t:
                    def_pool.append("cross")
                charge = det_pick(f"def:{char_id}", def_pool)
                source_signals.append("topographic_monogram_default")

        # Step 4: Strict faith aniconism & confessional guardrail
        charge = sanitize_aniconic_charge(charge, rel_t, is_aniconic, f"ps:{char_id}")
        if is_aniconic:
            if rel_t == "islam_religion":
                motif_type = "aniconic_khatam_calligraphy"
            source_signals.append("guardrail:aniconism")

        monogram_letters = "".join(c for c in fname.upper() if c.isalpha())[:4] or "SIG"

        seal_rec: dict[str, Any] = {
            "char_id": char_id,
            "name": fname,
            "nickname": nname,
            "birth_year": by,
            "death_year": dy,
            "dynasty_id": did,
            "house_id": hid,
            "seal_adopted_year": seal_y,
            "sphere": sphere,
            "format": fmt,
            "is_colorless": True,  # HARD INVARIANT: personal seals are ALWAYS colorless
            "motif": {
                "type": motif_type,
                "secondary_charge": charge,
                "patron_saint": patron_saint,
                "monogram_letters": monogram_letters,
                "tamga_base": tamga_base,
                "branch_stroke": branch_stroke,
                "source_signal": " + ".join(source_signals) if source_signals else "monogram_default",
            },
            "transmission_channels": [],
        }
        active_personal_seals[char_id] = seal_rec
        if hid is not None and not is_populist:
            house_last_seal[hid] = seal_rec["motif"]
        return seal_rec

    # =========================================================================
    # Build Time-Sorted Deterministic Event Queue (867.01.01 -> 1194.07.28)
    # =========================================================================
    # Event tuple: (year, month, day, priority, title_key, seq, event_kind, payload)
    # Priority: 0=WAVE0, 1=SAVE_ARTIFACT, 2=CONQUEST_DEPOSITION, 3=TENURE_START,
    #           4=PRE_TARR_SEAL, 5=IMMOBILIZATION, 6=TARRACONIAN_ADOPTION
    events: list[tuple[int, int, int, int, str, int, str, dict[str, Any]]] = []

    # 1. Seed Wave 0 (t < 867)
    for tkey, wrec in sorted(wave0.items()):
        ay = wrec["attestation_year"]
        events.append((ay, 1, 1, 0, tkey, 0, "SEED_WAVE_0", wrec))

    # 1b. Seed 989-1059 / Early Cradle Charters (Class I Imperial Constitution & Civic Traditions)
    for tkey, cdef in sorted(CRADLE_CHARTER_DEFS.items()):
        if tkey not in stage0:
            continue
        trec = stage0[tkey]
        rom_y = trec.get("roman_entry_year")
        cy = min(cdef["year"], rom_y) if rom_y is not None else cdef["year"]
        cy = max(867, cy)
        events.append((cy, 1, 1, 1, tkey, 0, "CRADLE_CHARTER_DEPOSIT", cdef))

    # 2. Seed vetted CK3 save artifacts at exact created/enshrined dates
    for tkey, trec in sorted(stage0.items()):
        t_rel, _ = get_title_religion_and_aniconism(trec)
        for aid in trec.get("linked_artifact_ids", []):
            art = artifacts_data.get(str(aid))
            if not art:
                continue
            cls = art["artifact_class"]
            # Enforce strict faith alignment & anti-stolen guard on title-symbol artifacts
            if art.get("is_stolen"):
                continue
            a_rel = art.get("relic_religion_type")
            if cls == "enshrined_holy_relic" and a_rel and t_rel and a_rel != t_rel:
                continue
            ev_date = art.get("enshrined_date") or art.get("created_date") or "867.1.1"
            y, m, d = parse_date_tuple(ev_date)
            if y == 0:
                y, m, d = 867, 1, 1
            if cls in ("enshrined_holy_relic", "imperial_seal_of_investiture", "campaign_legend_chronicle", "historical_unique_standard_or_regalia") and art.get("title_symbol_eligible"):
                events.append((y, m, d, 1, tkey, aid, "SAVE_ARTIFACT_DEPOSIT", {"artifact": art}))
            elif art.get("hunt_site_fallback_eligible") and trec["tier"] in ("barony", "county"):
                events.append((y, m, d, 1, tkey, aid, "SAVE_HUNT_SITE_DEPOSIT", {"artifact": art}))

    # 3. Title tenure & regime events from title_sovereign_histories.json
    for tkey, trec in sorted(stage0.items()):
        tier = trec["tier"]
        th = titles_hist.get(tkey)
        ivs = th.get("tenure_intervals", []) if th else []

        # Sparse barony fallback: if occupied barony has no history intervals, use coinage_ruler
        if tier == "barony" and not ivs and trec["is_occupied"] and trec.get("coinage_ruler_id") is not None:
            cy = trec.get("coinage_year") or trec.get("roman_entry_year") or 1059
            ivs = [{
                "start": f"{cy}.1.1",
                "end": "1194.7.28",
                "holder_id": trec["coinage_ruler_id"],
                "start_event": "coinage_foundation",
                "end_event": "incumbent_1194",
                "is_independent": False,
            }]

        prev_holder: int | None = None
        for idx_iv, iv in enumerate(ivs):
            hid = iv.get("holder_id")
            if hid is None:
                continue
            sy, sm, sd = parse_date_tuple(iv.get("start"))
            ey, em, ed = parse_date_tuple(iv.get("end"))
            # Skip historical tenures that completely ended BEFORE 867.1.1!
            if ey > 0 and ey < 867:
                continue
            if sy < 867:
                sy, sm, sd = 867, 1, 1
            if sy > 1194:
                continue
            dur = max(0.0, (ey - sy) + (em - sm) / 12.0) if ey >= sy else 0.0

            ev_type = iv.get("start_event", "holder")
            # Deposition / conquest check when holder changes
            if prev_holder is not None and prev_holder != hid:
                events.append((sy, sm, sd, 2, tkey, idx_iv, "CONQUEST_OR_DEPOSITION", {
                    "old_holder": prev_holder,
                    "new_holder": hid,
                    "event_type": ev_type,
                }))

            events.append((sy, sm, sd, 3, tkey, idx_iv, "TENURE_START", {
                "char_id": hid,
                "event_type": ev_type,
                "is_independent": bool(iv.get("is_independent")),
                "tenure_years": dur,
            }))

            # Check if this tenure represents Tarraconian / Imperial Roman entry or recodification
            ch = chars_data.get(str(hid), {})
            cid = ch.get("resolved_culture_id")
            cname = cult_data.get(str(cid), {}).get("name") if cid is not None else None
            is_imp = (cname in IMPERIAL_CULTURE_NAMES) or (ch.get("dynasty_id") == 1582)
            if is_imp and trec["is_in_roman_empire_1194"]:
                trig = "roman_annexation_inquest"
                if ev_type == "created":
                    trig = "gubernat_creation_officer_elevation" if tier == "duchy" else "title_creation_inquest"
                elif ev_type in ("appointment", "appointment_succession"):
                    trig = "administrative_appointment_inquest"
                events.append((sy, sm, sd, 6, tkey, idx_iv, "TARRACONIAN_ADOPTION_TRIGGER", {
                    "petitioner_id": hid,
                    "trigger_type": trig,
                }))
            prev_holder = hid

        # Explicit 1053 / 1059 recodification pulse for early Roman-core titles
        rom_y = trec.get("roman_entry_year")
        if trec["is_in_roman_empire_1194"] and rom_y is not None:
            # Ensure adoption trigger fires at roman_entry_year if no holder interval fired it
            pet_id = None
            for iv in ivs:
                sy = parse_year(iv.get("start")) or 0
                ey = parse_year(iv.get("end")) or 1194
                if sy <= rom_y <= ey and iv.get("holder_id") is not None:
                    pet_id = iv["holder_id"]
                    break
            if pet_id is None and trec.get("coinage_ruler_id") is not None:
                pet_id = trec["coinage_ruler_id"]
            if pet_id is None and th and th.get("holder_id") is not None:
                pet_id = th["holder_id"]
            events.append((max(867, rom_y), 6, 1, 6, tkey, 9000, "TARRACONIAN_ADOPTION_TRIGGER", {
                "petitioner_id": pet_id,
                "trigger_type": "roman_annexation_inquest",
            }))
            if rom_y < 1059 and tier in ("hegemony", "empire", "kingdom", "duchy", "county"):
                # Find 1059 holder for Imperial Restoration recodification
                rec_pet = pet_id
                for iv in ivs:
                    sy = parse_year(iv.get("start")) or 0
                    ey = parse_year(iv.get("end")) or 1194
                    if sy <= 1059 <= ey and iv.get("holder_id") is not None:
                        rec_pet = iv["holder_id"]
                        break
                events.append((1059, 3, 13, 6, tkey, 9500, "TARRACONIAN_ADOPTION_TRIGGER", {
                    "petitioner_id": rec_pet,
                    "trigger_type": "imperial_restoration_recodification",
                }))

    # Sort deterministically
    events.sort(key=lambda e: (e[0], e[1], e[2], e[3], e[4], e[5]))
    log(f"  Event queue built: {len(events)} chronological events.")

    # Helper: run immobilization check up to year `now_y` for a title
    def check_immobilization(tkey: str, now_y: int) -> None:
        for art in local_visual_artifacts.get(tkey, []):
            if art["status"] != "active" or art["immobilized"]:
                continue
            if art["artifact_type"] in ("mint_die", "cathedral_seal", "abbey_seal", "commune_seal", "cradle_charter"):
                if now_y - art["created_year"] >= 40:
                    art["immobilized"] = True

    # Helper: execute Simulated Local Visual Inquest (Inquisitio Sigillorum)
    def run_inquest(tkey: str, now_y: int, petitioner_id: int | None, trigger_type: str) -> None:
        trec = stage0[tkey]
        tier = trec["tier"]
        sphere = trec["civilizational_sphere"]
        flags = trec["flags"]
        check_immobilization(tkey, now_y)

        # If already adopted, only append recodification event (preserving canonical Class I motif!)
        if tkey in adopted_title_symbols:
            existing = adopted_title_symbols[tkey]
            if now_y > existing["adoption_year"] and trigger_type in (
                "imperial_restoration_recodification",
                "administrative_appointment_inquest",
            ):
                rec_list = existing["recodification_events"]
                if not any(r["year"] == now_y and r["trigger"] == trigger_type for r in rec_list):
                    rec_list.append({
                        "year": now_y,
                        "trigger": trigger_type,
                        "petitioner_id": petitioner_id,
                    })
            return

        # Audit all artifacts on the ground at date t (strictly created_year <= now_y)
        present = [a for a in local_visual_artifacts.get(tkey, []) if a["created_year"] <= now_y]
        examined: list[dict[str, Any]] = []
        rejected: list[dict[str, Any]] = []
        candidates: list[tuple[int, int, str, dict[str, Any], str]] = []  # (score, created_year, aid, artifact, label)

        for a in present:
            summary = {
                "artifact_id": a["artifact_id"],
                "artifact_type": a["artifact_type"],
                "durability_class": a["durability_class"],
                "source_title": a.get("source_title", tkey),
                "created_year": a["created_year"],
                "immobilized": a["immobilized"],
                "status": a["status"],
            }
            if a["status"] in ("invalidated_deposed", "invalidated_confessional_rupture") or a["durability_class"] == "class_2_regime":
                reason = (
                    "invalidated_confessional_rupture" if a["status"] == "invalidated_confessional_rupture"
                    else "invalidated_deposed_dynastic" if a["status"] == "invalidated_deposed"
                    else "class_2_regime_unconfirmable"
                )
                rejected.append({**summary, "reject_reason": reason})
                continue

            examined.append(summary)
            atype = a["artifact_type"]
            score = 0
            if atype == "wave0_anchor":
                score = 100
            elif atype == "cradle_charter":
                score = 92
            elif atype in ("mint_die", "cathedral_seal", "abbey_seal", "commune_seal") and a["immobilized"]:
                score = 90
            elif atype in ("cathedral_seal", "abbey_seal", "commune_seal", "enshrined_holy_relic", "campaign_legend_chronicle"):
                score = 85
            elif atype in ("byzantine_theme_seal", "byzantine_imperial_bulla", "episcopal_molybdobulla", "papal_bulla", "office_chop", "imperial_seal_of_investiture", "historical_unique_standard_or_regalia"):
                score = 80
            elif atype in ("magistrat_bulla", "mint_die"):
                score = 72
            elif atype == "charter_counterseal":
                score = 62
            elif atype == "legendary_hunt_site":
                score = 56
            if score >= 55:
                candidates.append((score, a["created_year"], a["artifact_id"], a, f"{atype} ({a.get('source_title', tkey)})"))

        # Tier 4 (Score 75): Upward Reuse from capital_county (for duchy/kingdom/empire/archdiocese)
        cap_c = trec.get("hierarchy", {}).get("capital_county") or trec.get("hierarchy", {}).get("metropolitan_county")
        if tier in ("duchy", "kingdom", "empire", "archdiocese") and cap_c and cap_c in adopted_title_symbols:
            cap_sym = adopted_title_symbols[cap_c]
            cap_y = cap_sym["adoption_year"]
            cap_charge = (cap_sym.get("winning_motif") or {}).get("charge")
            # Do not inherit empty chop (charge=='none') into a non-Sinosphere title
            if cap_y <= now_y and (trec["is_procedure1_sinosphere"] or (cap_charge and cap_charge != "none")):
                up_art = {
                    "artifact_id": f"upward_{cap_c}",
                    "artifact_type": "upward_reuse_capital",
                    "durability_class": "class_1_institutional",
                    "source_title": cap_c,
                    "created_year": cap_y,
                    "immobilized": True,
                    "status": "active",
                    "motif": cap_sym["winning_motif"],
                    "source_char_id": cap_sym["provenance"].get("source_character_id"),
                }
                examined.append({k: up_art[k] for k in ("artifact_id", "artifact_type", "durability_class", "source_title", "created_year", "immobilized", "status")})
                candidates.append((75, cap_y, up_art["artifact_id"], up_art, f"upward_reuse_officer_elevation ({cap_c})"))

        # Tier 4 (Score 75): Downward Caput Comitatus Reuse for capital barony
        parent_c = trec.get("hierarchy", {}).get("county")
        if tier == "barony" and flags.get("is_capital_barony") and parent_c and parent_c in adopted_title_symbols:
            p_sym = adopted_title_symbols[parent_c]
            p_y = p_sym["adoption_year"]
            p_charge = (p_sym.get("winning_motif") or {}).get("charge")
            # Do not inherit empty chop (charge=='none') into a non-Sinosphere barony
            if p_y <= now_y and (trec["is_procedure1_sinosphere"] or (p_charge and p_charge != "none")):
                dn_art = {
                    "artifact_id": f"caput_{parent_c}",
                    "artifact_type": "downward_caput_comitatus",
                    "durability_class": "class_1_institutional",
                    "source_title": parent_c,
                    "created_year": p_y,
                    "immobilized": True,
                    "status": "active",
                    "motif": p_sym["winning_motif"],
                    "source_char_id": p_sym["provenance"].get("source_character_id"),
                }
                examined.append({k: dn_art[k] for k in ("artifact_id", "artifact_type", "durability_class", "source_title", "created_year", "immobilized", "status")})
                candidates.append((75, p_y, dn_art["artifact_id"], dn_art, f"downward_caput_comitatus ({parent_c})"))

        # Tier 5 (Score 60): Multi-generational kin_patronage_drift (>= 2 consecutive dynastic tenures)
        klog = kin_tenure_log.get(tkey)
        if klog and klog["streak"] >= 2 and klog.get("last_motif") and klog["first_year"] <= now_y:
            kin_art = {
                "artifact_id": f"kin_drift_{tkey}_{klog['first_year']}",
                "artifact_type": "kin_patronage_drift",
                "durability_class": "class_1_institutional",
                "source_title": tkey,
                "created_year": klog["first_year"],
                "immobilized": False,
                "status": "active",
                "motif": klog["last_motif"],
                "source_char_id": klog.get("last_char_id"),
            }
            examined.append({k: kin_art[k] for k in ("artifact_id", "artifact_type", "durability_class", "source_title", "created_year", "immobilized", "status")})
            candidates.append((60, klog["first_year"], kin_art["artifact_id"], kin_art, f"kin_patronage_drift ({klog['streak']} gens)"))

        # Determine winning evidence (deterministic tie-break: score DESC, created_year ASC, artifact_id ASC)
        rel_t, is_aniconic = get_title_religion_and_aniconism(trec)

        canting_used = False
        if candidates:
            candidates.sort(key=lambda x: (-x[0], x[1], x[2]))
            best_score, src_year, _, win_art, win_label = candidates[0]
            win_motif = dict(win_art["motif"])
            res_path = win_art["artifact_type"]
            src_title = win_art.get("source_title", tkey)
            src_char = win_art.get("source_char_id")
            trans_chan = (
                "wave0_antiquity_continuity" if res_path == "wave0_anchor"
                else "officer_elevation_medium_shift" if res_path == "upward_reuse_capital"
                else "caput_comitatus_inheritance" if res_path == "downward_caput_comitatus"
                else "kin_patronage_drift" if res_path == "kin_patronage_drift"
                else f"inquisitio_confirmation:{res_path}"
            )
            # Track transmission channel back on the character's personal seal if applicable
            if src_char is not None and src_char in active_personal_seals:
                ch_list = active_personal_seals[src_char]["transmission_channels"]
                if res_path not in ch_list:
                    ch_list.append(res_path)
            # Exterior Wave 0 active pre-867 seals (Papal bullae, Tang/Silla/Heian chops)
            # preserve their historical attestation_year rather than the 1194 fallback sweep!
            if res_path == "wave0_anchor" and trigger_type == "exterior_1194_provisional_survey":
                inquest_y = src_year
                adopt_y = src_year
                examined = [e for e in examined if e["created_year"] <= inquest_y]
                rejected = [r for r in rejected if r["created_year"] <= inquest_y]
            else:
                adopt_y = now_y
                inquest_y = now_y
        else:
            # Petitioner Proposal (no artifact scored >= 55)
            src_year = now_y
            adopt_y = now_y
            inquest_y = now_y
            src_title = tkey
            src_char = petitioner_id
            win_motif = {}

            if trec["is_procedure1_sinosphere"]:
                win_motif = {
                    "charge": "none",
                    "seal_rank": sino_seal_rank(tier),
                    "hanzi": trec.get("hanzi") or trec.get("name_origin") or tkey,
                }
                res_path = "procedure1_sinosphere_investiture"
                win_label = f"procedure1_sinosphere_chop ({tkey})"
                trans_chan = "imperial_chancellery_chop"
            else:
                # 1. Canting Toponym ONLY if canting_permitted (Procedure 2 Tier 1/2, NEVER Tier 3 Semantic Rupture!)
                cant_ch = detect_canting_charge(trec["name_tarr"], trec["name_tarr_direct"], tkey, is_aniconic, rel_t) if trec["canting_permitted"] else None
                pet_seal = active_personal_seals.get(petitioner_id) if petitioner_id is not None else None
                pet_sec = (pet_seal.get("motif") or {}).get("secondary_charge") if pet_seal else None
                if cant_ch:
                    cant_ch = sanitize_aniconic_charge(cant_ch, rel_t, is_aniconic, tkey)
                    win_motif = {"charge": cant_ch}
                    sec_ch = pick_composite_secondary_charge(trec, cant_ch, is_aniconic, rel_t, pet_sec)
                    if sec_ch:
                        win_motif["secondary_charge"] = sec_ch
                    canting_used = True
                    res_path = "petitioner_canting_toponym"
                    win_label = f"canting_toponym ({cant_ch}{'+' + sec_ch if sec_ch else ''})"
                    trans_chan = "chancellery_canting_proposal"
                else:
                    # 2. Shrine / Geography / Economy weighted by petitioner seal/archetype
                    geo_ch = pick_geographic_charge(trec, is_aniconic, rel_t)
                    p_saint = flags.get("saint_name")
                    win_motif = {"charge": geo_ch}
                    sec_ch = pick_composite_secondary_charge(trec, geo_ch, is_aniconic, rel_t, pet_sec)
                    if sec_ch:
                        win_motif["secondary_charge"] = sec_ch
                    if p_saint:
                        win_motif["patron_saint"] = p_saint
                    res_path = "petitioner_geographic_institutional"
                    win_label = f"petitioner_proposal ({geo_ch}{'+' + sec_ch if sec_ch else ''})"
                    trans_chan = "chancellery_inquest_proposal"

        # Enforce aniconism & confessional appropriateness on final winning motif
        allow_plain_attested = isinstance(win_motif.get("attested_colors"), dict) and bool(win_motif["attested_colors"].get("pattern"))
        if win_motif.get("charge") == "none" and not trec["is_procedure1_sinosphere"] and res_path != "wave0_anchor" and not allow_plain_attested:
            win_motif["charge"] = pick_geographic_charge(trec, is_aniconic, rel_t)
        if win_motif.get("charge") and win_motif["charge"] != "none":
            win_motif["charge"] = sanitize_aniconic_charge(win_motif["charge"], rel_t, is_aniconic, tkey)
        if win_motif.get("secondary_charge"):
            safe_sec = sanitize_aniconic_charge(win_motif["secondary_charge"], rel_t, is_aniconic, f"sec:{tkey}")
            if not safe_sec or safe_sec == "none" or safe_sec == win_motif.get("charge"):
                win_motif.pop("secondary_charge", None)
            else:
                win_motif["secondary_charge"] = safe_sec

        # Guarantee strict causal monotonicity: source_year <= inquest_year <= adoption_year
        if src_year > inquest_y:
            src_year = inquest_y
        if inquest_y > adopt_y:
            adopt_y = inquest_y

        adopted_title_symbols[tkey] = {
            "title_key": tkey,
            "tier": tier,
            "sphere": sphere,
            "adoption_year": adopt_y,
            "inquest_year": inquest_y,
            "recodification_events": [],
            "is_provisional_reserve": bool(trec["is_provisional_reserve"]),
            "is_exterior_provisional": not bool(trec["is_in_roman_empire_1194"]),
            "winning_motif": win_motif,
            "inquest_dossier": {
                "inquest_year": inquest_y,
                "trigger_type": trigger_type,
                "petitioner_id": petitioner_id,
                "artifacts_examined": examined,
                "artifacts_rejected": rejected,
                "winning_evidence": win_label,
            },
            "provenance": {
                "resolution_path": res_path,
                "source_title": src_title,
                "source_character_id": src_char,
                "source_year": src_year,
                "transmission_channel": trans_chan,
                "procedure2_tier": trec["procedure2_tier"],
                "canting_used": canting_used,
            },
        }

    # =========================================================================
    # Execute Chronological Simulation Loop
    # =========================================================================
    for y, m, d, prio, tkey, seq, kind, payload in events:
        trec = stage0.get(tkey)
        if not trec:
            continue
        tier = trec["tier"]
        flags = trec["flags"]

        if kind == "SEED_WAVE_0":
            local_visual_artifacts[tkey].append({
                "artifact_id": f"w0_{tkey}",
                "artifact_type": "wave0_anchor",
                "wave0_sub_type": payload["artifact_type"],
                "durability_class": "class_1_institutional",
                "owner_class": "territorial",
                "source_title": tkey,
                "source_char_id": None,
                "created_year": payload["attestation_year"],
                "immobilized": True,
                "status": "active",
                "motif": {**payload["motif"], "attested_colors": payload.get("attested_colors")},
            })

        elif kind == "CRADLE_CHARTER_DEPOSIT":
            c_motif: dict[str, Any] = {
                "charge": payload["charge"],
                "artifact_name": payload["label"],
                "attested_colors": payload.get("attested_colors"),
            }
            if payload.get("secondary_charge"):
                c_motif["secondary_charge"] = payload["secondary_charge"]
            local_visual_artifacts[tkey].append({
                "artifact_id": f"cradle_{tkey}_{y}",
                "artifact_type": "cradle_charter",
                "durability_class": "class_1_institutional",
                "owner_class": "territorial",
                "source_title": tkey,
                "source_char_id": None,
                "created_year": y,
                "immobilized": False,
                "status": "active",
                "motif": c_motif,
            })

        elif kind == "SAVE_ARTIFACT_DEPOSIT":
            art = payload["artifact"]
            a_cls = art["artifact_class"]
            rel_t, is_anic = get_title_religion_and_aniconism(trec)
            ch_motif = infer_relic_charge(art, is_anic, rel_t)
            att_cols = {"field": "gules", "charge_tincture": "or"} if art.get("tincture_eligible") else None
            motif = {"charge": ch_motif, "artifact_name": art["name"]}
            if att_cols:
                motif["attested_colors"] = att_cols
            local_visual_artifacts[tkey].append({
                "artifact_id": f"ck3art_{art['artifact_id']}",
                "artifact_type": a_cls,
                "durability_class": "class_1_institutional",
                "owner_class": "ecclesiastical" if a_cls in ("enshrined_holy_relic", "campaign_legend_chronicle") else "bureaucratic",
                "source_title": tkey,
                "source_char_id": art.get("creator_id") or art.get("owner_id"),
                "created_year": y,
                "immobilized": a_cls in ("enshrined_holy_relic", "imperial_seal_of_investiture"),
                "status": "active",
                "motif": motif,
            })

        elif kind == "SAVE_HUNT_SITE_DEPOSIT":
            art = payload["artifact"]
            rel_t, is_anic = get_title_religion_and_aniconism(trec)
            if is_anic:
                continue  # Aniconic realms do not adopt animate hunt trophies as title symbols
            atype = (art.get("animal_type") or "").lower()
            ch_motif = BEAST_TO_CHARGE.get(atype, "stag_attired")
            local_visual_artifacts[tkey].append({
                "artifact_id": f"ck3hunt_{art['artifact_id']}",
                "artifact_type": "legendary_hunt_site",
                "durability_class": "class_1_institutional",
                "owner_class": "territorial",
                "source_title": tkey,
                "source_char_id": art.get("creator_id") or art.get("owner_id"),
                "created_year": y,
                "immobilized": False,
                "status": "active",
                "motif": {"charge": ch_motif, "artifact_name": art["name"]},
            })

        elif kind == "CONQUEST_OR_DEPOSITION":
            check_immobilization(tkey, y)
            old_h = payload["old_holder"]
            new_h = payload["new_holder"]
            old_ch = chars_data.get(str(old_h), {})
            new_ch = chars_data.get(str(new_h), {})
            old_dyn = old_ch.get("dynasty_id")
            new_dyn = new_ch.get("dynasty_id")
            old_rel = get_char_religion(old_ch)
            new_rel = get_char_religion(new_ch)
            confessional_rupture = bool(old_rel and new_rel and old_rel != new_rel)
            if old_dyn != new_dyn or new_dyn is None:
                for a in local_visual_artifacts.get(tkey, []):
                    if a["durability_class"] == "class_2_regime" and a["status"] == "active" and not a["immobilized"]:
                        a["status"] = "invalidated_deposed"
            if confessional_rupture:
                # Religious/confessional conquest melts & re-strikes opposing-faith mint dies & confessional seals
                # (Wave 0 vetted antiquity anchors & aligned relics are preserved)
                for a in local_visual_artifacts.get(tkey, []):
                    if a["status"] != "active":
                        continue
                    if a["artifact_type"] in ("mint_die", "cathedral_seal", "charter_counterseal", "byzantine_theme_seal"):
                        a_char = a.get("source_char_id")
                        a_rel = get_char_religion(chars_data.get(str(a_char), {})) if a_char is not None else None
                        if a_rel and a_rel != new_rel:
                            a["status"] = "invalidated_confessional_rupture"

        elif kind == "TENURE_START":
            check_immobilization(tkey, y)
            hid = payload["char_id"]
            ev_type = payload["event_type"]
            is_indep = payload["is_independent"]
            dur = payload["tenure_years"]
            ch = chars_data.get(str(hid), {})
            cult_id = ch.get("resolved_culture_id")
            cobj = cult_data.get(str(cult_id), {}) if cult_id is not None else {}
            gov = ch.get("government")
            did = ch.get("dynasty_id")
            house_id = ch.get("dynasty_house_id")
            traits = set(ch.get("traits", []))
            is_pop = bool(traits & TRAIT_POPULIST)

            # Determine active sphere at date y
            cur_sphere = trec["historical_sphere_867"] if y < (trec.get("roman_entry_year") or 9999) else trec["civilizational_sphere"]
            if cobj.get("name") in IMPERIAL_CULTURE_NAMES:
                cur_sphere = "tarraconian_administrative" if (gov == "administrative_government" or y >= 989) else "western_european"

            # Update kin_tenure_log (non-dynastic/populist/transient tenures do not form dynastic streaks)
            klog = kin_tenure_log.get(tkey)
            if did is not None and not is_pop and dur >= 1.0:
                if klog and klog["dynasty_id"] == did:
                    klog["streak"] += 1
                    klog["last_char_id"] = hid
                else:
                    kin_tenure_log[tkey] = {
                        "dynasty_id": did,
                        "house_id": house_id,
                        "streak": 1,
                        "last_motif": None,
                        "last_char_id": hid,
                        "first_year": y,
                    }
                    klog = kin_tenure_log[tkey]
            elif did is None and dur >= 2.0:
                kin_tenure_log.pop(tkey, None)
                klog = None

            streak = klog["streak"] if klog else 1
            pseal = maybe_commission_personal_seal(hid, y, tkey, tier, cur_sphere, is_indep, dur, streak, gov)
            if pseal and klog and klog["dynasty_id"] == did:
                klog["last_motif"] = {
                    "charge": pseal["motif"]["secondary_charge"],
                    "patron_saint": pseal["motif"].get("patron_saint"),
                    "monogram_letters": pseal["motif"].get("monogram_letters"),
                }

            # Era-gated institutional & ruler-driven artifact deposition (anti-retroactive 1194 guard!)
            existing_types = {a["artifact_type"] for a in local_visual_artifacts.get(tkey, []) if a["status"] == "active"}
            ci = get_title_county_inst(trec)
            dev_1194 = ci.get("development_1194", 10)
            est_dev = estimated_dev_at_year(dev_1194, trec["historical_sphere_867"], y)
            in_early_med = culture_reached_era(cult_id, "culture_era_early_medieval", y)
            in_high_med = culture_reached_era(cult_id, "culture_era_high_medieval", y)
            founding_y = trec.get("coinage_year") or 867

            if pseal:
                p_motif = {
                    "charge": pseal["motif"]["secondary_charge"],
                    "patron_saint": pseal["motif"].get("patron_saint"),
                    "monogram_letters": pseal["motif"].get("monogram_letters"),
                    "tamga_base": pseal["motif"].get("tamga_base"),
                    "branch_stroke": pseal["motif"].get("branch_stroke"),
                }
                # 1. Mint die deposition (era-gated!)
                if (
                    flags.get("has_mint_profile")
                    and "mint_die" not in existing_types
                    and "wave0_anchor" not in existing_types
                    and (in_early_med or est_dev >= 10.0)
                    and y >= founding_y
                ):
                    local_visual_artifacts[tkey].append({
                        "artifact_id": f"mint_{tkey}_{y}_{hid}",
                        "artifact_type": "mint_die",
                        "durability_class": "class_1_institutional",
                        "owner_class": "territorial",
                        "source_title": tkey,
                        "source_char_id": hid,
                        "created_year": y,
                        "immobilized": False,
                        "status": "active",
                        "motif": p_motif,
                    })
                    if "mint_immobilization" not in pseal["transmission_channels"]:
                        pseal["transmission_channels"].append("mint_immobilization")

                # 2. Pre-Tarraconian / Organic Class I institutional seals (§2.3)
                if cur_sphere == "byzantine" and tier in ("duchy", "county", "archdiocese") and "wave0_anchor" not in existing_types and "byzantine_theme_seal" not in existing_types:
                    local_visual_artifacts[tkey].append({
                        "artifact_id": f"byz_{tkey}_{y}_{hid}",
                        "artifact_type": "episcopal_molybdobulla" if tier == "archdiocese" else "byzantine_theme_seal",
                        "durability_class": "class_1_institutional",
                        "owner_class": "bureaucratic",
                        "source_title": tkey,
                        "source_char_id": hid,
                        "created_year": y,
                        "immobilized": False,
                        "status": "active",
                        "motif": p_motif,
                    })
                elif trec["is_procedure1_sinosphere"] and "wave0_anchor" not in existing_types and "office_chop" not in existing_types:
                    local_visual_artifacts[tkey].append({
                        "artifact_id": f"chop_{tkey}_{y}",
                        "artifact_type": "office_chop",
                        "durability_class": "class_1_institutional",
                        "owner_class": "bureaucratic",
                        "source_title": tkey,
                        "source_char_id": None,
                        "created_year": y,
                        "immobilized": True,
                        "status": "active",
                        "motif": {"charge": "none", "seal_rank": sino_seal_rank(tier), "hanzi": trec.get("hanzi") or trec.get("name_origin") or tkey},
                    })
                elif flags.get("has_cathedral") and "cathedral_seal" not in existing_types and (in_early_med or y >= 950):
                    local_visual_artifacts[tkey].append({
                        "artifact_id": f"cath_{tkey}_{y}_{hid}",
                        "artifact_type": "cathedral_seal",
                        "durability_class": "class_1_institutional",
                        "owner_class": "ecclesiastical",
                        "source_title": tkey,
                        "source_char_id": hid,
                        "created_year": y,
                        "immobilized": False,
                        "status": "active",
                        "motif": p_motif,
                    })
                elif flags.get("is_commune") and "commune_seal" not in existing_types and in_high_med and est_dev >= 15.0 and y >= founding_y:
                    # Strictly gated by BOTH High Medieval era join year AND interpolated development >= 15!
                    comm_motif = dict(p_motif)
                    t_rel_c, t_anic_c = get_title_religion_and_aniconism(trec)
                    c_sec = pick_composite_secondary_charge(trec, comm_motif["charge"], t_anic_c, t_rel_c)
                    if c_sec:
                        comm_motif["secondary_charge"] = c_sec
                    local_visual_artifacts[tkey].append({
                        "artifact_id": f"comm_{tkey}_{y}_{hid}",
                        "artifact_type": "commune_seal",
                        "durability_class": "class_1_institutional",
                        "owner_class": "territorial",
                        "source_title": tkey,
                        "source_char_id": hid,
                        "created_year": y,
                        "immobilized": False,
                        "status": "active",
                        "motif": comm_motif,
                    })
                elif ev_type in ("created", "coinage_foundation") and "charter_counterseal" not in existing_types and y >= founding_y:
                    chrt_motif = dict(p_motif)
                    t_rel_h, t_anic_h = get_title_religion_and_aniconism(trec)
                    h_sec = pick_composite_secondary_charge(trec, chrt_motif["charge"], t_anic_h, t_rel_h)
                    if h_sec:
                        chrt_motif["secondary_charge"] = h_sec
                    local_visual_artifacts[tkey].append({
                        "artifact_id": f"chrt_{tkey}_{y}_{hid}",
                        "artifact_type": "charter_counterseal",
                        "durability_class": "class_1_institutional",
                        "owner_class": "territorial",
                        "source_title": tkey,
                        "source_char_id": hid,
                        "created_year": y,
                        "immobilized": False,
                        "status": "active",
                        "motif": chrt_motif,
                    })
                    if "charter_counterseal" not in pseal["transmission_channels"]:
                        pseal["transmission_channels"].append("charter_counterseal")

                # 3. Class II regime-bound dynastic devices (for non-admin feudal/steppe/indic realms)
                if cur_sphere in ("steppe_rus", "indic", "western_european") and gov != "administrative_government" and did is not None:
                    c2_type = "steppe_tamga" if cur_sphere == "steppe_rus" else ("lanchana_mudra" if cur_sphere == "indic" else "dynastic_banner")
                    local_visual_artifacts[tkey].append({
                        "artifact_id": f"c2_{c2_type}_{tkey}_{y}_{hid}",
                        "artifact_type": c2_type,
                        "durability_class": "class_2_regime",
                        "owner_class": "dynastic",
                        "source_title": tkey,
                        "source_char_id": hid,
                        "created_year": y,
                        "immobilized": False,
                        "status": "active",
                        "motif": p_motif,
                    })

        elif kind == "TARRACONIAN_ADOPTION_TRIGGER":
            run_inquest(tkey, y, payload.get("petitioner_id"), payload.get("trigger_type", "roman_annexation_inquest"))

    # =========================================================================
    # Final Sweep at 1194.7.28 for Remaining Unadopted Titles
    # Order: counties -> duchies -> kingdoms -> empires -> hegemonies -> archdioceses/HoF -> baronies
    # so upward reuse (county -> duchy) and downward reuse (county -> capital barony) resolve cleanly!
    # =========================================================================
    TIER_SWEEP_ORDER = ["county", "duchy", "kingdom", "empire", "hegemony", "archdiocese", "head_of_faith", "barony"]
    by_tier: dict[str, list[str]] = defaultdict(list)
    for tkey, trec in sorted(stage0.items()):
        if tkey not in adopted_title_symbols:
            by_tier[trec["tier"]].append(tkey)

    for tier in TIER_SWEEP_ORDER:
        for tkey in by_tier[tier]:
            trec = stage0[tkey]
            th = titles_hist.get(tkey, {})
            if trec["is_provisional_reserve"]:
                # Provisional unoccupied barony reserve (no forged personal seal or fake holder)
                parent_c = trec["hierarchy"]["county"]
                p_sym = adopted_title_symbols.get(parent_c)
                rel_t, is_anic = get_title_religion_and_aniconism(trec)
                if trec["is_procedure1_sinosphere"]:
                    motif = {
                        "charge": "none",
                        "seal_rank": "zhuji_barony",
                        "hanzi": trec.get("hanzi") or trec.get("name_origin") or tkey,
                    }
                    win_ev = f"provisional_sinosphere_zhuji ({tkey})"
                else:
                    geo_pr = pick_geographic_charge(trec, is_anic, rel_t)
                    motif = {"charge": geo_pr}
                    sec_pr = pick_composite_secondary_charge(trec, geo_pr, is_anic, rel_t)
                    if sec_pr:
                        motif["secondary_charge"] = sec_pr
                    win_ev = f"provisional_reserve_geography ({geo_pr}{'+' + sec_pr if sec_pr else ''})"
                adopt_y = (p_sym["adoption_year"] if p_sym else 1194)
                adopted_title_symbols[tkey] = {
                    "title_key": tkey,
                    "tier": "barony",
                    "sphere": trec["civilizational_sphere"],
                    "adoption_year": adopt_y,
                    "inquest_year": adopt_y,
                    "recodification_events": [],
                    "is_provisional_reserve": True,
                    "is_exterior_provisional": not bool(trec["is_in_roman_empire_1194"]),
                    "winning_motif": motif,
                    "inquest_dossier": {
                        "inquest_year": adopt_y,
                        "trigger_type": "provisional_unoccupied_reserve",
                        "petitioner_id": None,
                        "artifacts_examined": [],
                        "artifacts_rejected": [],
                        "winning_evidence": win_ev,
                    },
                    "provenance": {
                        "resolution_path": "provisional_unoccupied_reserve",
                        "source_title": tkey,
                        "source_character_id": None,
                        "source_year": adopt_y,
                        "transmission_channel": "territorial_reserve_survey",
                        "procedure2_tier": trec["procedure2_tier"],
                        "canting_used": False,
                    },
                }
            else:
                pet_id = trec.get("coinage_ruler_id") or th.get("holder_id")
                rom_y = trec.get("roman_entry_year")
                if trec["is_in_roman_empire_1194"]:
                    t_year = max(867, rom_y) if rom_y else 1194
                    trig = "roman_annexation_inquest"
                else:
                    # Exterior 1194+ title resolves from its latest Stage 2 non-Tarraconian state
                    t_year = 1194
                    trig = "exterior_1194_provisional_survey"
                run_inquest(tkey, t_year, pet_id, trig)

    assert len(adopted_title_symbols) == len(stage0), f"Missing titles: {len(stage0) - len(adopted_title_symbols)}"

    # =========================================================================
    # Write Stage 2 Outputs
    # =========================================================================
    seals_payload = {
        "metadata": {
            "schema_version": "2.0.0",
            "total_personal_seals": len(active_personal_seals),
            "all_colorless_verified": all(s["is_colorless"] for s in active_personal_seals.values()),
            "format_counts": dict(sorted(Counter(s["format"] for s in active_personal_seals.values()).items())),
        },
        "seals": {str(cid): active_personal_seals[cid] for cid in sorted(active_personal_seals.keys())},
    }
    seals_path = DATA_DIR / "character_personal_seals.json"
    with open(seals_path, "w", encoding="utf-8") as f:
        json.dump(seals_payload, f, ensure_ascii=False, separators=(",", ":"))

    art_log_payload = {
        "metadata": {
            "schema_version": "2.0.0",
            "titles_with_artifacts": len(local_visual_artifacts),
            "total_artifacts_deposited": sum(len(v) for v in local_visual_artifacts.values()),
            "invalidated_deposed_count": sum(1 for v in local_visual_artifacts.values() for a in v if a["status"] == "invalidated_deposed"),
            "immobilized_count": sum(1 for v in local_visual_artifacts.values() for a in v if a["immobilized"]),
        },
        "artifacts_by_title": dict(sorted(local_visual_artifacts.items())),
    }
    art_log_path = DATA_DIR / "local_visual_artifacts_log.json"
    with open(art_log_path, "w", encoding="utf-8") as f:
        json.dump(art_log_payload, f, ensure_ascii=False, separators=(",", ":"))

    res_counts = Counter(v["provenance"]["resolution_path"] for v in adopted_title_symbols.values())
    sim_payload = {
        "metadata": {
            "schema_version": "2.0.0",
            "save_date": "1194.7.28",
            "total_titles": len(adopted_title_symbols),
            "resolution_path_counts": dict(sorted(res_counts.items())),
            "canting_used_count": sum(1 for v in adopted_title_symbols.values() if v["provenance"]["canting_used"]),
            "titles_with_recodification": sum(1 for v in adopted_title_symbols.values() if v["recodification_events"]),
            "titles_with_rejected_class2": sum(1 for v in adopted_title_symbols.values() if v["inquest_dossier"]["artifacts_rejected"]),
        },
        "titles": dict(sorted(adopted_title_symbols.items())),
    }
    sim_path = DATA_DIR / "symbol_stage2_simulated.json"
    with open(sim_path, "w", encoding="utf-8") as f:
        json.dump(sim_payload, f, ensure_ascii=False, separators=(",", ":"))

    log(f"Stage 2 complete in {time.time() - t0:.2f}s:")
    log(f"  {seals_path.name}: {seals_path.stat().st_size / (1024*1024):.2f} MB ({len(active_personal_seals)} colorless seals)")
    log(f"  {art_log_path.name}: {art_log_path.stat().st_size / (1024*1024):.2f} MB ({art_log_payload['metadata']['total_artifacts_deposited']} artifacts, {art_log_payload['metadata']['invalidated_deposed_count']} invalidated)")
    log(f"  {sim_path.name}: {sim_path.stat().st_size / (1024*1024):.2f} MB ({len(adopted_title_symbols)} titles)")
    log(f"  Resolution paths: {dict(res_counts.most_common(12))}")


if __name__ == "__main__":
    main()

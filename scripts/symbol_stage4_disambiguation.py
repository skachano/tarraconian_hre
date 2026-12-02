#!/usr/bin/env python3
"""
symbol_stage4_disambiguation.py
-------------------------------
Stage 4 of the Tarraconian Title Symbol Generation Pipeline (v2).

Performs spatial & hierarchical collision detection and era-grammar-safe
iterative graph coloring across ALL 5 adjacency tiers in data/ck3_adjacencies.json
(empires, kingdoms, duchies, counties, baronies) plus intra-county sibling
baronies from data/symbol_stage0_index.json, using sphere-specific collision keys.

Guarantees:
  - 0 remaining sphere-appropriate collisions across all 5 tiers + sibling baronies
  - 0 Era-Grammar violations (pre-heraldic titles NEVER receive late ordinaries)
  - 0 Rule-of-Tincture violations on Western / Imperial colored media
  - 0 Aniconism violations on Islamic / Iconoclast / tenet_aniconism titles
  - Byte-identical determinism

Output:
  - data/title_symbols_v2.json
"""

from __future__ import annotations

import hashlib
import json
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from symbol_blazon_utils import (
    ANIMATE_CHARGES,
    CHRISTIAN_CONFESSIONAL_CHARGES as CHRISTIAN_ONLY_CHARGES,
    PRE_HERALDIC_PATTERNS,
    TINCTURES,
    contrasting_tincture,
    format_blazons,
    is_rule_of_tincture_valid,
    pick_secondary_charge_tincture,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"

NON_WESTERN_EXEMPT_SPHERES = {"sinosphere", "byzantine", "islamic", "steppe_rus", "indic", "japanese"}

WESTERN_COLOR_PAIRS: list[tuple[str, str]] = [
    ("gules", "or"), ("or", "gules"),
    ("azure", "or"), ("or", "azure"),
    ("gules", "argent"), ("argent", "gules"),
    ("azure", "argent"), ("argent", "azure"),
    ("sable", "or"), ("or", "sable"),
    ("sable", "argent"), ("argent", "sable"),
    ("vert", "or"), ("or", "vert"),
    ("vert", "argent"), ("argent", "vert"),
    ("purpure", "or"), ("or", "purpure"),
    ("purpure", "argent"), ("argent", "purpure"),
]

ISLAMIC_COLOR_PAIRS: list[tuple[str, str]] = [
    ("vert", "or"), ("azure", "or"), ("sable", "or"),
    ("argent", "vert"), ("gules", "or"), ("vert", "argent"),
    ("azure", "argent"), ("sable", "argent"), ("or", "vert"),
    ("gules", "argent"), ("purpure", "or"), ("or", "sable"),
    ("or", "azure"),
]

ISLAMIC_ANICONIC_CHARGES = [
    "star_six_pointed", "crescent_moon", "sun_radiant", "wheel_spoked",
    "castrum", "roman_gate", "column_roman", "waves", "mount_triple",
    "oak_branch", "rose_seeded", "sword_crossed", "spear", "anchor",
    "bridge", "bridge_towered", "aqueduct_roman", "scales_justice",
    "codex_open", "keys_crossed", "key_single", "olive_branch",
    "pomegranate", "amphora", "pick_and_hammer", "salt_pan",
    "bell", "flanged_mace", "war_hammer", "battleaxe",
    "wheatsheaf_garb", "grape_cluster", "fleur_de_lis", "crown",
    "ship", "galley_oared", "shield_escutcheon",
]

WESTERN_FALLBACK_CHARGES = [
    "scales_justice", "codex_open", "keys_crossed", "key_single",
    "mitre_episcopal", "agnus_dei", "aqueduct_roman", "bridge_towered",
    "galley_oared", "pick_and_hammer", "salt_pan", "olive_branch",
    "pomegranate", "amphora", "boar_passant", "bull_passant",
    "ram_statant", "swan_naiant", "raven_close", "lions_affronted",
    "castrum", "roman_gate", "mount_triple", "bridge", "waves", "bell",
    "cross", "cross_patriarchal", "sword_crossed", "battleaxe", "spear",
    "bow_and_arrow", "rose_seeded", "fleur_de_lis", "wheatsheaf_garb",
    "oak_branch", "grape_cluster", "sun_radiant", "star_six_pointed",
    "wheel_spoked", "anchor", "column_roman", "war_hammer", "ship",
    "stag_attired", "bear_rampant", "horse_courant", "wolf_statant",
    "falcon_perched", "lion_rampant", "alerion", "dragon",
]

STEPPE_TAMGA_BASES = [
    "trident_rurik", "bident_khazar", "bow_turan", "arch_oghuz",
    "hook_kipchak", "cross_nestorian_steppe", "crescent_tamga",
    "fork_pechen", "ring_alan", "spear_bulgar", "sun_wheel_saka", "chevron_karluk",
]
STEPPE_BRANCH_STROKES = [
    "none", "left_barb", "right_barb", "base_crossbar",
    "top_dot", "double_barb", "lower_hook", "crescent_foot",
]

SINO_DISAMBIG_PREFIXES = ["東", "西", "南", "北", "上", "下", "中", "左", "右", "新", "古", "大", "小", "平", "安", "定"]

BYZ_LEAD_CHARGES = [
    "cross_patriarchal", "cross_byzantine", "cross", "spear", "sword_crossed",
    "castrum", "column_roman", "star_six_pointed", "sun_radiant", "anchor",
    "crozier", "mitre_episcopal", "agnus_dei", "codex_open", "olive_branch",
    "bell", "wheel_spoked", "mount_triple", "galley_oared", "aqueduct_roman",
]

INDIC_CHARGES = [
    "wheel_spoked", "sun_radiant", "star_six_pointed", "lion_rampant",
    "lions_affronted", "bull_passant", "swan_naiant", "pomegranate",
    "olive_branch", "scales_justice", "codex_open", "pick_and_hammer",
    "bow_and_arrow", "sword_crossed", "spear", "castrum", "mount_triple",
    "waves", "rose_seeded", "tree_chestnut", "bell", "column_roman",
    "bridge", "anchor", "falcon_perched", "stag_attired", "horse_courant",
    "bear_rampant", "dragon", "war_hammer", "flanged_mace", "wheatsheaf_garb",
]

JAPANESE_CHARGES = [
    "rose_seeded", "oak_branch", "star_six_pointed", "sun_radiant",
    "waves", "mount_triple", "wheel_spoked", "bell", "anchor",
    "falcon_perched", "dragon", "fleur_de_lis",
]

HIGH_MEDIEVAL_PATTERNS = [
    "solid", "per_pale", "per_fess", "per_bend", "per_bend_sinister",
    "quarterly", "per_saltire", "fess", "pale", "bend", "bend_sinister",
    "chevron", "cross", "saltire", "chief", "bordure", "barry", "chequy",
    "pales", "pales_undy",
]
PRE_HERALDIC_PATTERN_LIST = ["solid", "per_pale", "per_fess"]


def log(msg: str) -> None:
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def det_hash_int(seed: str) -> int:
    return int(hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8], 16)


def collision_key(rec: dict[str, Any]) -> tuple[Any, ...]:
    """Sphere-appropriate collision key per §3 Stage 4 specification."""
    med = rec["medium"]
    b = rec["blazon"]
    sp = rec.get("sphere_payload") or {}
    osig = rec.get("office_signifiers") or {}

    if med.startswith("sinosphere_"):
        return ("sinosphere", med, sp.get("hanzi") or rec["legend"])

    if med == "steppe_tamga":
        return (
            "steppe_tamga",
            b["field"],
            b["charge_tincture"],
            sp.get("tamga_base"),
            sp.get("branch_stroke"),
        )

    if med == "byzantine_molybdobulla":
        return (
            "byzantine_molybdobulla",
            b["charge"],
            sp.get("monogram_letters"),
        )

    if med == "islamic_medallion":
        return (
            "islamic_medallion",
            b["field"],
            b["charge"],
            b["charge_tincture"],
            b["charge_count"],
            sp.get("geometric_order"),
        )

    if med in ("indic_lanchana", "japanese_kamon"):
        return (
            med,
            b["field"],
            b["charge"],
            b["charge_tincture"],
            b["charge_count"],
            sp.get("kamon_ring"),
        )

    return (
        "heraldic",
        b["field"],
        b["pattern"],
        b["secondary_tincture"],
        b["charge"],
        b["charge_tincture"],
        b.get("secondary_charge"),
        b.get("secondary_charge_tincture"),
        b["charge_count"],
        b["charge_layout"],
        osig.get("holding_silhouette"),
    )


def protection_priority(rec: dict[str, Any]) -> int:
    """Higher score = prefer to keep unchanged when resolving a colliding edge."""
    rp = rec["provenance"]["resolution_path"]
    if rp == "wave0_anchor":
        return 6
    if rp in ("cradle_charter", "enshrined_holy_relic", "imperial_seal_of_investiture", "historical_unique_standard_or_regalia", "campaign_legend_chronicle"):
        return 5
    if rp in ("mint_die", "cathedral_seal", "commune_seal", "office_chop"):
        return 4
    if rp in ("upward_reuse_capital", "downward_caput_comitatus"):
        return 3
    if rp == "petitioner_canting_toponym":
        return 2
    if rp == "provisional_unoccupied_reserve":
        return 0
    return 1


def mutate_to_resolve(
    tkey: str,
    rec: dict[str, Any],
    forbidden_keys: set[tuple[Any, ...]],
    is_aniconic: bool,
    is_non_christian: bool = False,
) -> str | None:
    """
    Mutate `rec` in-place to a deterministic candidate whose collision_key is not
    in `forbidden_keys`, strictly honoring Era Grammar, Rule of Tincture,
    Confessional alignment, and Aniconism. Returns a short description of the cadency applied, or None if failed.
    """
    med = rec["medium"]
    b = rec["blazon"]
    sp = rec.get("sphere_payload")
    seed_off = det_hash_int(f"disambig:{tkey}")

    def _charge_ok(chg: str) -> bool:
        if is_aniconic and chg in ANIMATE_CHARGES:
            return False
        if is_non_christian and chg in CHRISTIAN_ONLY_CHARGES:
            return False
        return True

    # --- 1. Sinosphere Chop Disambiguation ---
    if med.startswith("sinosphere_"):
        if sp is None:
            sp = {}
            rec["sphere_payload"] = sp
        orig_h = sp.get("hanzi") or rec["legend"]
        for i in range(len(SINO_DISAMBIG_PREFIXES) * len(SINO_DISAMBIG_PREFIXES)):
            p1 = SINO_DISAMBIG_PREFIXES[(seed_off + i) % len(SINO_DISAMBIG_PREFIXES)]
            if i < len(SINO_DISAMBIG_PREFIXES):
                cand_h = f"{p1}{orig_h}"
            else:
                p2 = SINO_DISAMBIG_PREFIXES[(seed_off // 7 + i // len(SINO_DISAMBIG_PREFIXES)) % len(SINO_DISAMBIG_PREFIXES)]
                cand_h = f"{p1}{p2}{orig_h}"
            sp["hanzi"] = cand_h
            if collision_key(rec) not in forbidden_keys:
                rec["legend"] = cand_h
                rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                return f"Sinosphere seal legend disambiguated to 「{cand_h}」"
        return None

    # --- 2. Steppe / Rus' Tamga Disambiguation ---
    if med == "steppe_tamga":
        if sp is None:
            sp = {"tamga_base": "trident_rurik", "branch_stroke": "none"}
            rec["sphere_payload"] = sp
        orig_f, orig_ct = b["field"], b["charge_tincture"]
        orig_tb, orig_bs = sp.get("tamga_base"), sp.get("branch_stroke")
        # Try branch stroke first, then field/tincture, then tamga_base
        for bi in range(len(STEPPE_BRANCH_STROKES)):
            bs = STEPPE_BRANCH_STROKES[(seed_off + bi) % len(STEPPE_BRANCH_STROKES)]
            sp["branch_stroke"] = bs
            if collision_key(rec) not in forbidden_keys:
                rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                return f"Differenced tamga branch stroke ({bs})"
        sp["branch_stroke"] = orig_bs
        for fi in range(len(WESTERN_COLOR_PAIRS)):
            nf, nct = WESTERN_COLOR_PAIRS[(seed_off + fi) % len(WESTERN_COLOR_PAIRS)]
            for bi in range(len(STEPPE_BRANCH_STROKES)):
                bs = STEPPE_BRANCH_STROKES[(seed_off + bi) % len(STEPPE_BRANCH_STROKES)]
                b["field"], b["charge_tincture"] = nf, nct
                sp["branch_stroke"] = bs
                if collision_key(rec) not in forbidden_keys:
                    rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                    return f"Differenced steppe standard ({nf}/{nct}, branch {bs})"
        for ti in range(len(STEPPE_TAMGA_BASES)):
            tb = STEPPE_TAMGA_BASES[(seed_off + ti) % len(STEPPE_TAMGA_BASES)]
            for fi in range(len(WESTERN_COLOR_PAIRS)):
                nf, nct = WESTERN_COLOR_PAIRS[(seed_off + fi) % len(WESTERN_COLOR_PAIRS)]
                for bi in range(len(STEPPE_BRANCH_STROKES)):
                    bs = STEPPE_BRANCH_STROKES[(seed_off + bi) % len(STEPPE_BRANCH_STROKES)]
                    sp["tamga_base"], sp["branch_stroke"] = tb, bs
                    b["field"], b["charge_tincture"] = nf, nct
                    if collision_key(rec) not in forbidden_keys:
                        rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                        return f"Differenced tamga glyph ({tb}, {bs}, {nf}/{nct})"
        return None

    # --- 3. Byzantine Lead Molybdobulla ---
    if med == "byzantine_molybdobulla":
        if sp is None:
            sp = {"monogram_letters": "ΘΚΕ", "seal_metal": "antique_lead"}
            rec["sphere_payload"] = sp
        orig_m = sp.get("monogram_letters") or "ΘΚΕ"
        pool = [c for c in BYZ_LEAD_CHARGES if _charge_ok(c)] or ["star_six_pointed"]
        for i in range(len(pool)):
            b["charge"] = pool[(seed_off + i) % len(pool)]
            if collision_key(rec) not in forbidden_keys:
                rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                return f"Byzantine lead seal motif differentiated ({b['charge']})"
        suffixes = ["Α", "Β", "Γ", "Δ", "Ε", "Ζ", "Η", "Θ", "Κ", "Λ", "Μ", "Ν", "Π", "Ρ", "Σ", "Τ"]
        for s in suffixes:
            sp["monogram_letters"] = f"{orig_m[:3]}{s}"
            if collision_key(rec) not in forbidden_keys:
                rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                return f"Byzantine monogram differentiated ({sp['monogram_letters']})"
        for s1 in suffixes:
            for s2 in suffixes:
                sp["monogram_letters"] = f"{orig_m[:2]}{s1}{s2}"
                if collision_key(rec) not in forbidden_keys:
                    rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                    return f"Byzantine monogram differentiated ({sp['monogram_letters']})"
        return None

    # --- 4. Islamic Aniconic Medallion ---
    if med == "islamic_medallion":
        if sp is None:
            sp = {"calligraphy_style": "kufic_medallion", "geometric_order": 8}
            rec["sphere_payload"] = sp
        for go in (6, 8, 10, 12):
            sp["geometric_order"] = go
            if collision_key(rec) not in forbidden_keys:
                rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                return f"Geometric medallion order differentiated ({go}-fold)"
        for pi in range(len(ISLAMIC_COLOR_PAIRS)):
            nf, nct = ISLAMIC_COLOR_PAIRS[(seed_off + pi) % len(ISLAMIC_COLOR_PAIRS)]
            for go in (6, 8, 10, 12):
                b["field"], b["charge_tincture"] = nf, nct
                sp["geometric_order"] = go
                if collision_key(rec) not in forbidden_keys:
                    rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                    return f"Aniconic medallion palette & rosette differentiated ({nf}/{nct}, {go}-fold)"
        for cnt, lay in ((1, "center"), (2, "flanked"), (3, "two_and_one")):
            for ci in range(len(ISLAMIC_ANICONIC_CHARGES)):
                nchg = ISLAMIC_ANICONIC_CHARGES[(seed_off + ci) % len(ISLAMIC_ANICONIC_CHARGES)]
                for pi in range(len(ISLAMIC_COLOR_PAIRS)):
                    nf, nct = ISLAMIC_COLOR_PAIRS[(seed_off + pi) % len(ISLAMIC_COLOR_PAIRS)]
                    for go in (6, 8, 10, 12):
                        b["charge"], b["charge_count"], b["charge_layout"] = nchg, cnt, lay
                        b["field"], b["charge_tincture"] = nf, nct
                        sp["geometric_order"] = go
                        if collision_key(rec) not in forbidden_keys:
                            rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                            return f"Aniconic motif & palette differentiated ({cnt}x {nchg}, {nf}/{nct}, {go}-fold)"
        return None

    # --- 5. Indic Lāñchana & Japanese Kamon ---
    if med in ("indic_lanchana", "japanese_kamon"):
        raw_pool = INDIC_CHARGES if med == "indic_lanchana" else JAPANESE_CHARGES
        pool_c = [c for c in raw_pool if _charge_ok(c)]
        rings = ["maru_ring", "plain_roundel", "double_ring"] if med == "japanese_kamon" else [None]
        for r in rings:
            if med == "japanese_kamon" and sp is not None:
                sp["kamon_ring"] = r
            for pi in range(len(WESTERN_COLOR_PAIRS)):
                nf, nct = WESTERN_COLOR_PAIRS[(seed_off + pi) % len(WESTERN_COLOR_PAIRS)]
                b["field"], b["charge_tincture"] = nf, nct
                if collision_key(rec) not in forbidden_keys:
                    rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                    return f"{med} palette differentiated ({nf}/{nct})"
        for ci in range(len(pool_c)):
            nchg = pool_c[(seed_off + ci) % len(pool_c)]
            for cnt, lay in ((1, "center"), (2, "flanked"), (3, "two_and_one")):
                for pi in range(len(WESTERN_COLOR_PAIRS)):
                    nf, nct = WESTERN_COLOR_PAIRS[(seed_off + pi) % len(WESTERN_COLOR_PAIRS)]
                    b["field"], b["charge_tincture"] = nf, nct
                    b["charge"], b["charge_count"], b["charge_layout"] = nchg, cnt, lay
                    if collision_key(rec) not in forbidden_keys:
                        rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                        return f"{med} motif differentiated ({cnt}x {nchg}, {nf}/{nct})"
        return None

    # --- 6. Western / Tarraconian Administrative / Chrysobull / African Heraldic Media ---
    legal_patterns = HIGH_MEDIEVAL_PATTERNS if rec["era_grammar"] == "high_medieval_heraldic" else PRE_HERALDIC_PATTERN_LIST
    orig_f = b["field"]
    orig_pat = b["pattern"]
    orig_sec = b["secondary_tincture"]
    orig_chg = b["charge"]
    orig_ct = b["charge_tincture"]
    orig_schg = b.get("secondary_charge")
    orig_sct = b.get("secondary_charge_tincture")
    orig_cnt = b["charge_count"]
    orig_lay = b["charge_layout"]

    def _sync_sec_tincture(nf: str, nsec: str | None) -> None:
        if b.get("secondary_charge"):
            b["secondary_charge_tincture"] = pick_secondary_charge_tincture(nf, b.get("charge_tincture"), nsec, seed_off)
        else:
            b["secondary_charge_tincture"] = None

    # Step 6a: Tincture inversion (swap field <-> charge_tincture)
    if orig_chg != "none" and orig_ct and orig_pat == "solid":
        if is_rule_of_tincture_valid(orig_ct, orig_f):
            b["field"], b["charge_tincture"] = orig_ct, orig_f
            _sync_sec_tincture(orig_ct, None)
            if collision_key(rec) not in forbidden_keys:
                rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                return f"Tinctures counterchanged ({orig_ct}/{orig_f}) to prevent collision"
            b["field"], b["charge_tincture"] = orig_f, orig_ct
            b["secondary_charge_tincture"] = orig_sct

    # Step 6b: Alternate Rule-of-Tincture-compliant (field, charge_tincture) pair keeping charge & pattern
    for pi in range(len(WESTERN_COLOR_PAIRS)):
        nf, nct = WESTERN_COLOR_PAIRS[(seed_off + pi) % len(WESTERN_COLOR_PAIRS)]
        nsec = contrasting_tincture(nf, orig_sec) if orig_pat != "solid" else None
        nct_use = contrasting_tincture(nf, nct, avoid=nsec) if orig_chg != "none" else None
        b["field"], b["secondary_tincture"], b["charge_tincture"] = nf, nsec, nct_use
        _sync_sec_tincture(nf, nsec)
        if collision_key(rec) not in forbidden_keys:
            rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
            return f"Field/charge tinctures cadenced ({nf}/{nct_use or nsec})"
    b["field"], b["secondary_tincture"], b["charge_tincture"], b["secondary_charge_tincture"] = orig_f, orig_sec, orig_ct, orig_sct

    # Step 6c: Era-legal field division (pre_heraldic -> ONLY per_pale/per_fess!)
    sec_candidates = ["or", "argent", "gules", "azure", "sable", "vert", "purpure"]
    for pat in legal_patterns:
        if pat == orig_pat:
            continue
        for si in range(len(sec_candidates)):
            sc = sec_candidates[(seed_off + si) % len(sec_candidates)]
            if pat != "solid" and not is_rule_of_tincture_valid(orig_f, sc):
                continue
            nsec = sc if pat != "solid" else None
            nct_use = contrasting_tincture(orig_f, orig_ct, avoid=nsec) if orig_chg != "none" else None
            b["pattern"], b["secondary_tincture"], b["charge_tincture"] = pat, nsec, nct_use
            _sync_sec_tincture(orig_f, nsec)
            if collision_key(rec) not in forbidden_keys:
                rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                return f"Era-legal territorial cadency ({pat.replace('_', ' ')}) applied"
    b["pattern"], b["secondary_tincture"], b["charge_tincture"], b["secondary_charge_tincture"] = orig_pat, orig_sec, orig_ct, orig_sct

    # Step 6d: Charge count & layout cadency (only when single-motif)
    if orig_chg != "none" and not orig_schg and orig_chg not in ("waves", "bridge", "mount_triple", "keys_st_peter", "fish_twin", "sword_crossed"):
        for cnt, lay in ((2, "flanked"), (3, "two_and_one"), (2, "above_below")):
            b["charge_count"], b["charge_layout"] = cnt, lay
            if collision_key(rec) not in forbidden_keys:
                rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                return f"Charge count cadenced to {cnt} ({lay.replace('_', ' ')})"
    b["charge_count"], b["charge_layout"] = orig_cnt, orig_lay

    # Step 6d2: Add complementary composite secondary_charge preserving primary charge
    chg_pool = [c for c in WESTERN_FALLBACK_CHARGES if _charge_ok(c)]
    if orig_chg != "none" and not orig_schg:
        for ci in range(len(chg_pool)):
            cand_sec = chg_pool[(seed_off + ci) % len(chg_pool)]
            if cand_sec == orig_chg:
                continue
            b["secondary_charge"] = cand_sec
            b["secondary_charge_tincture"] = pick_secondary_charge_tincture(orig_f, b.get("charge_tincture"), orig_sec, seed_off + ci)
            b["charge_count"] = 1
            b["charge_layout"] = "composite_chief_base"
            if collision_key(rec) not in forbidden_keys:
                rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                return f"Composite secondary charge ({cand_sec}) added"
        b["secondary_charge"], b["secondary_charge_tincture"] = orig_schg, orig_sct
        b["charge_count"], b["charge_layout"] = orig_cnt, orig_lay

    # Step 6e: Combined era-legal division + color pair + count + deterministic secondary local charge
    for cnt, lay in ((1, "center"), (2, "flanked"), (3, "two_and_one"), (1, "in_chief")):
        for pat in legal_patterns:
            for ci in range(len(chg_pool)):
                nchg = chg_pool[(seed_off + ci) % len(chg_pool)]
                if cnt > 1 and nchg in ("waves", "bridge", "mount_triple", "keys_st_peter", "fish_twin", "sword_crossed"):
                    continue
                for pi in range(len(WESTERN_COLOR_PAIRS)):
                    nf, nct = WESTERN_COLOR_PAIRS[(seed_off + pi) % len(WESTERN_COLOR_PAIRS)]
                    if pat == "solid":
                        b["field"] = nf
                        b["pattern"] = "solid"
                        b["secondary_tincture"] = None
                        b["charge"] = nchg
                        b["charge_tincture"] = contrasting_tincture(nf, nct)
                        b["secondary_charge"] = None
                        b["secondary_charge_tincture"] = None
                        b["charge_count"] = cnt
                        b["charge_layout"] = lay
                        if collision_key(rec) not in forbidden_keys:
                            rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                            return f"Secondary territorial motif ({cnt}x {nchg}, {nf}/{b['charge_tincture']}) assigned"
                    else:
                        for si in range(len(sec_candidates)):
                            sc = sec_candidates[(seed_off + si) % len(sec_candidates)]
                            if not is_rule_of_tincture_valid(nf, sc):
                                continue
                            nct_use = contrasting_tincture(nf, nct, avoid=sc)
                            b["field"] = nf
                            b["pattern"] = pat
                            b["secondary_tincture"] = sc
                            b["charge"] = nchg
                            b["charge_tincture"] = nct_use
                            b["secondary_charge"] = None
                            b["secondary_charge_tincture"] = None
                            b["charge_count"] = cnt
                            b["charge_layout"] = lay
                            if collision_key(rec) not in forbidden_keys:
                                rec["blazon_tarr"], rec["blazon_en"] = format_blazons(b, rec["sphere"], med, sp)
                                return f"Secondary territorial motif ({cnt}x {nchg}, {pat}, {nf}/{sc}) assigned"

    return None


def main() -> None:
    t0 = time.time()
    log("Stage 4: Loading Stage 3 blazons, Stage 0 index, province institutions, and 5-tier adjacencies ...")

    stage0 = json.loads((DATA_DIR / "symbol_stage0_index.json").read_text(encoding="utf-8"))["titles"]
    stage3 = json.loads((DATA_DIR / "symbol_stage3_blazoned.json").read_text(encoding="utf-8"))["titles"]
    adjs = json.loads((DATA_DIR / "ck3_adjacencies.json").read_text(encoding="utf-8"))
    prov_counties = json.loads((DATA_DIR / "province_institutions_867_1194.json").read_text(encoding="utf-8"))["counties"]
    eccl_data = json.loads((DATA_DIR / "save_ecclesiastical_context.json").read_text(encoding="utf-8"))
    faiths = eccl_data["faiths"]
    rites = eccl_data.get("rites", {})

    # Precompute aniconism & non-Christian confessional lookup per title
    title_aniconic: dict[str, bool] = {}
    title_non_christian: dict[str, bool] = {}
    for tk, trec in stage0.items():
        hier = trec["hierarchy"]
        ci = prov_counties.get(tk) or prov_counties.get(hier.get("county") or "") or prov_counties.get(hier.get("capital_county") or "") or {}
        fid = ci.get("faith_id_1194")
        rid = ci.get("rite_id_1194")
        rel_t = ci.get("religion_type_1194") or trec.get("religion_type")
        title_aniconic[tk] = (
            stage3[tk]["sphere"] == "islamic"
            or rel_t == "islam_religion"
            or (fid is not None and bool(faiths.get(str(fid), {}).get("is_aniconic")))
            or (rid is not None and bool(rites.get(str(rid), {}).get("is_aniconic")))
        )
        title_non_christian[tk] = bool(rel_t and rel_t != "christianity_religion")

    # Build combined adjacency graph across all 5 tiers + intra-county sibling baronies + same-tier cliques (hegemony/HoF)
    neighbors: dict[str, set[str]] = defaultdict(set)
    edge_counts_by_tier: dict[str, int] = {}
    for tier_name in ("empires", "kingdoms", "duchies", "counties", "baronies"):
        edges = adjs.get(tier_name, [])
        valid_edges = 0
        for u, v in edges:
            if u in stage3 and v in stage3 and u != v:
                neighbors[u].add(v)
                neighbors[v].add(u)
                valid_edges += 1
        edge_counts_by_tier[tier_name] = valid_edges

    # Add intra-county sibling baronies (so baronies within the same county never collide)
    county_baronies: dict[str, list[str]] = defaultdict(list)
    for tk, trec in stage0.items():
        if trec["tier"] == "barony":
            ck = trec["hierarchy"].get("county")
            if ck:
                county_baronies[ck].append(tk)
    sibling_edges = 0
    for ck, blist in county_baronies.items():
        blist.sort()
        for i in range(len(blist)):
            for j in range(i + 1, len(blist)):
                u, v = blist[i], blist[j]
                if v not in neighbors[u]:
                    neighbors[u].add(v)
                    neighbors[v].add(u)
                    sibling_edges += 1
    edge_counts_by_tier["intra_county_barony_siblings"] = sibling_edges

    # Add small same-tier cliques for hegemonies (6) and heads_of_faith (11)
    for special_tier in ("hegemony", "head_of_faith"):
        slist = sorted(tk for tk, tr in stage0.items() if tr["tier"] == special_tier)
        for i in range(len(slist)):
            for j in range(i + 1, len(slist)):
                neighbors[slist[i]].add(slist[j])
                neighbors[slist[j]].add(slist[i])

    # Add archdioceses within the same empire
    emp_archs: dict[str, list[str]] = defaultdict(list)
    for tk, tr in stage0.items():
        if tr["tier"] == "archdiocese":
            ek = tr["hierarchy"].get("empire") or "none"
            emp_archs[ek].append(tk)
    for ek, alist in emp_archs.items():
        alist.sort()
        for i in range(len(alist)):
            for j in range(i + 1, len(alist)):
                neighbors[alist[i]].add(alist[j])
                neighbors[alist[j]].add(alist[i])

    # Count initial collisions
    def find_colliding_edges() -> list[tuple[str, str]]:
        seen: set[tuple[str, str]] = set()
        cols: list[tuple[str, str]] = []
        for u in sorted(neighbors.keys()):
            ku = collision_key(stage3[u])
            for v in sorted(neighbors[u]):
                if u < v and ku == collision_key(stage3[v]):
                    pair = (u, v)
                    if pair not in seen:
                        seen.add(pair)
                        cols.append(pair)
        return cols

    initial_collisions = find_colliding_edges()
    log(f"  Adjacency edges loaded: {edge_counts_by_tier}")
    log(f"  Initial same-tier / sibling collisions: {len(initial_collisions)}")

    # Iterative Era-Grammar-Safe Graph Coloring
    mutated_titles: set[str] = set()
    max_rounds = 12
    for rnd in range(1, max_rounds + 1):
        cols = find_colliding_edges()
        if not cols:
            break
        resolved_in_round = 0
        for u, v in cols:
            # Re-verify still colliding (an earlier mutation in this round may have fixed it!)
            if collision_key(stage3[u]) != collision_key(stage3[v]):
                continue
            pu = protection_priority(stage3[u])
            pv = protection_priority(stage3[v])
            # Pick lower-priority node to mutate (tie-break: lexicographically greater key)
            target = v if pu >= pv else u
            other = u if target == v else v
            forb = {collision_key(stage3[nb]) for nb in neighbors[target]}
            note = mutate_to_resolve(target, stage3[target], forb, title_aniconic[target], title_non_christian[target])
            if note is None:
                # Fallback: try mutating the other endpoint
                forb2 = {collision_key(stage3[nb]) for nb in neighbors[other]}
                note2 = mutate_to_resolve(other, stage3[other], forb2, title_aniconic[other], title_non_christian[other])
                if note2 is not None:
                    stage3[other]["provenance"]["disambiguated"] = True
                    stage3[other]["rationale"]["splits"] += f" [Disambiguated: {note2}]"
                    mutated_titles.add(other)
                    resolved_in_round += 1
            else:
                stage3[target]["provenance"]["disambiguated"] = True
                stage3[target]["rationale"]["splits"] += f" [Disambiguated: {note}]"
                mutated_titles.add(target)
                resolved_in_round += 1
        log(f"  Round {rnd}: {len(cols)} colliding edges -> {resolved_in_round} resolved")
        if resolved_in_round == 0:
            break

    # Pass 2: Enforce 100% Global Within-Tier Uniqueness for ALL Upper Tiers (4,801 titles)
    # + Global Sinosphere Chop Uniqueness (across all 2,409 Sinosphere titles)
    GLOBAL_UNIQUE_UPPER_TIERS = ("hegemony", "head_of_faith", "empire", "kingdom", "archdiocese", "duchy", "county")
    global_tier_resolved = 0
    for tr in GLOBAL_UNIQUE_UPPER_TIERS:
        tkeys = sorted(
            (tk for tk, r in stage3.items() if r["tier"] == tr),
            key=lambda k: (-protection_priority(stage3[k]), k),
        )
        used_keys: set[tuple[Any, ...]] = set()
        for tk in tkeys:
            ck = collision_key(stage3[tk])
            if ck not in used_keys:
                used_keys.add(ck)
                continue
            forb = used_keys | {collision_key(stage3[nb]) for nb in neighbors[tk]}
            note = mutate_to_resolve(tk, stage3[tk], forb, title_aniconic[tk], title_non_christian[tk])
            assert note is not None, f"Failed global within-tier disambiguation for {tr}:{tk}"
            stage3[tk]["provenance"]["disambiguated"] = True
            stage3[tk]["rationale"]["splits"] += f" [Global {tr} uniqueness: {note}]"
            mutated_titles.add(tk)
            used_keys.add(collision_key(stage3[tk]))
            global_tier_resolved += 1

    # Also ensure all Sinosphere baronies (sinosphere_zhuji) have unique Hanzi legends
    sino_baronies = sorted(
        (tk for tk, r in stage3.items() if r["tier"] == "barony" and r["medium"].startswith("sinosphere_")),
        key=lambda k: (-protection_priority(stage3[k]), k),
    )
    used_sino_b: set[tuple[Any, ...]] = set()
    for tk in sino_baronies:
        ck = collision_key(stage3[tk])
        if ck not in used_sino_b:
            used_sino_b.add(ck)
            continue
        forb = used_sino_b | {collision_key(stage3[nb]) for nb in neighbors[tk]}
        note = mutate_to_resolve(tk, stage3[tk], forb, title_aniconic[tk], title_non_christian[tk])
        assert note is not None, f"Failed global Sinosphere barony uniqueness for {tk}"
        stage3[tk]["provenance"]["disambiguated"] = True
        stage3[tk]["rationale"]["splits"] += f" [Global Sinosphere uniqueness: {note}]"
        mutated_titles.add(tk)
        used_sino_b.add(collision_key(stage3[tk]))
        global_tier_resolved += 1

    log(f"  Global within-tier & Sinosphere uniqueness pass: {global_tier_resolved} titles cadenced")

    # Pass 3: Re-sync child county & barony cohort_grammar.collar_tinctures to their
    # parent Gubernat's final post-disambiguation [field, accent] blazon tinctures.
    collar_resynced = 0
    for tk, rec in stage3.items():
        if rec["tier"] not in ("county", "barony"):
            continue
        if rec["medium"].startswith("sinosphere_") or rec["sphere"] in NON_WESTERN_EXEMPT_SPHERES:
            continue
        cg = rec.get("cohort_grammar")
        if not cg or not cg.get("collar_tinctures"):
            continue
        dk = cg.get("parent_gubernat")
        if not dk or dk not in stage3:
            continue
        d_rec = stage3[dk]
        d_field = d_rec["blazon"]["field"]
        d_acc = (
            d_rec["blazon"].get("charge_tincture")
            or d_rec["blazon"].get("secondary_tincture")
            or contrasting_tincture(d_field)
        )
        new_collar = [d_field, d_acc]
        if cg["collar_tinctures"] != new_collar:
            cg["collar_tinctures"] = new_collar
            collar_resynced += 1
    log(f"  Post-disambiguation Gubernat collar sync: {collar_resynced} child offices aligned")

    final_collisions = find_colliding_edges()
    assert len(final_collisions) == 0, f"Unresolved collisions remain: {len(final_collisions)} sample={final_collisions[:5]}"

    # Assert 0 global within-tier duplicates across all 7 upper tiers
    for tr in GLOBAL_UNIQUE_UPPER_TIERS:
        seen_t: dict[tuple[Any, ...], str] = {}
        for tk, r in stage3.items():
            if r["tier"] == tr:
                k = collision_key(r)
                assert k not in seen_t, f"Global within-tier collision in {tr}: {seen_t[k]} vs {tk} ({k})"
                seen_t[k] = tk

    # Final hard invariant checks across all 16,098 titles
    rot_violations = 0
    era_violations = 0
    anic_violations = 0
    for tk, rec in stage3.items():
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
        if title_aniconic[tk] and (b["charge"] in ANIMATE_CHARGES or b.get("secondary_charge") in ANIMATE_CHARGES):
            anic_violations += 1

    assert rot_violations == 0, f"Post-disambiguation Rule of Tincture violations: {rot_violations}"
    assert era_violations == 0, f"Post-disambiguation Era Grammar violations: {era_violations}"
    assert anic_violations == 0, f"Post-disambiguation Aniconism violations: {anic_violations}"

    tier_counts = Counter(v["tier"] for v in stage3.values())
    medium_counts = Counter(v["medium"] for v in stage3.values())
    sphere_counts = Counter(v["sphere"] for v in stage3.values())

    out_payload = {
        "metadata": {
            "schema_version": "2.0.0",
            "save_date": "1194.7.28",
            "total_titles": len(stage3),
            "tier_counts": dict(sorted(tier_counts.items())),
            "sphere_counts": dict(sorted(sphere_counts.items())),
            "medium_counts": dict(sorted(medium_counts.items())),
            "initial_collisions": len(initial_collisions),
            "disambiguated_titles": len(mutated_titles),
            "remaining_collisions": len(final_collisions),
            "edge_counts_by_tier": edge_counts_by_tier,
        },
        "titles": dict(sorted(stage3.items())),
    }

    out_path = DATA_DIR / "title_symbols_v2.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out_payload, f, ensure_ascii=False, separators=(",", ":"))

    log(f"Stage 4 complete in {time.time() - t0:.2f}s -> {out_path.name} ({out_path.stat().st_size / (1024*1024):.2f} MB)")
    log(f"  Initial collisions: {len(initial_collisions)} -> Remaining: {len(final_collisions)} ({len(mutated_titles)} titles disambiguated)")
    log(f"  Hard checks: RoT={rot_violations}, EraGrammar={era_violations}, Aniconism={anic_violations}")


if __name__ == "__main__":
    main()

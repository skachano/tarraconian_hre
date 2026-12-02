"""
tests/test_symbols_v2.py
------------------------
Comprehensive verification suite enforcing all twelve hard invariants for the
Tarraconian Title Symbol Generation Pipeline (v2 + v2.1):

  1. 100% Title Coverage & Schema Completeness (16,098 canonical titles)
  2. Zero House-Tincture Leakage & Colorless Personal Seals
  3. Causal Monotonicity & No Retroactive 1194 Leakage
  4. Inquest Purge Integrity & 40-Year Immobilization Threshold
  5. Strict Pre-867 Purity (Wave 0 Registry)
  6. Procedure 1 Sinosphere, Procedure 2 Anti-Canting & Strict Aniconism
  7. Era-Grammar Compliance (Pre-Heraldic vs High Medieval Ordinaries)
  8. Zero 5-Tier Spatial/Sibling Collisions & 100% Rule of Tincture Contrast
  9. End-to-End Byte-Identical Determinism across Stages 0-4
 10. Imperial Chancellery Rank-Frame Standardization (v2.1)
 11. Provincial Cohort Preservation & Holding-Silhouette Alignment (v2.1)
 12. Compositional Diversity, Composite Contrast & Stock-Charge Ceiling (<= 6%) (v2.1)
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
SCRIPTS_DIR = REPO_ROOT / "scripts"

# Import shared heraldic tables & collision key directly from scripts/
sys.path.insert(0, str(SCRIPTS_DIR))
from symbol_blazon_utils import (  # noqa: E402
    CHARGE_BLAZONS,
    LATE_HERALDIC_PATTERNS,
    ORDINARY_BLAZONS,
    PRE_HERALDIC_PATTERNS,
    TINCTURES,
    contrasting_tincture,
    is_rule_of_tincture_valid,
)
from symbol_stage4_disambiguation import (  # noqa: E402
    ANIMATE_CHARGES,
    NON_WESTERN_EXEMPT_SPHERES,
    collision_key,
)

EXPECTED_TIER_COUNTS = {
    "hegemony": 6,
    "empire": 47,
    "kingdom": 213,
    "duchy": 970,
    "county": 3476,
    "barony": 11297,
    "archdiocese": 78,
    "head_of_faith": 11,
}
EXPECTED_TOTAL_TITLES = sum(EXPECTED_TIER_COUNTS.values())  # 16,098

VALID_CHARGE_LAYOUTS = {
    "center",
    "in_chief",
    "in_base",
    "above_below",
    "two_and_one",
    "flanked",
    "composite_chief_base",
}

VALID_MEDIA = {
    "vexillum",
    "gonfanon",
    "notitia_scutum",
    "bulla_seal",
    "vesica_seal",
    "civic_badge",
    "sinosphere_bao",
    "sinosphere_yin_high",
    "sinosphere_yin_county",
    "sinosphere_zhuji",
    "byzantine_chrysobull",
    "byzantine_molybdobulla",
    "islamic_medallion",
    "steppe_tamga",
    "indic_lanchana",
    "japanese_kamon",
}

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

VETTED_ARTIFACT_CLASSES = {
    "enshrined_holy_relic",
    "imperial_seal_of_investiture",
    "historical_unique_standard_or_regalia",
    "campaign_legend_chronicle",
    "personal_pilgrimage_badge",
    "legendary_hunt_trophy",
}


# =============================================================================
# Module-scoped fixtures (load each dataset once)
# =============================================================================
@pytest.fixture(scope="module")
def stage0_titles() -> dict[str, Any]:
    return json.loads((DATA_DIR / "symbol_stage0_index.json").read_text(encoding="utf-8"))["titles"]


@pytest.fixture(scope="module")
def wave0_data() -> dict[str, Any]:
    return json.loads((DATA_DIR / "pre867_vetted_symbols.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def personal_seals() -> dict[str, Any]:
    return json.loads((DATA_DIR / "character_personal_seals.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def artifact_log() -> dict[str, Any]:
    return json.loads((DATA_DIR / "local_visual_artifacts_log.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def save_artifacts() -> dict[str, Any]:
    return json.loads((DATA_DIR / "save_artifacts_867_1194.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def v2_payload() -> dict[str, Any]:
    return json.loads((DATA_DIR / "title_symbols_v2.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def v2_titles(v2_payload: dict[str, Any]) -> dict[str, Any]:
    return v2_payload["titles"]


@pytest.fixture(scope="module")
def prov_counties() -> dict[str, Any]:
    return json.loads((DATA_DIR / "province_institutions_867_1194.json").read_text(encoding="utf-8"))["counties"]


@pytest.fixture(scope="module")
def eccl_context() -> dict[str, Any]:
    return json.loads((DATA_DIR / "save_ecclesiastical_context.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def cultures_meta() -> dict[str, Any]:
    return json.loads((DATA_DIR / "save_cultures_metadata.json").read_text(encoding="utf-8"))["cultures"]


@pytest.fixture(scope="module")
def characters_data() -> dict[str, Any] | None:
    p = DATA_DIR / "save_characters_867_1194.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))["characters"]


@pytest.fixture(scope="module")
def adjacencies() -> dict[str, Any]:
    return json.loads((DATA_DIR / "ck3_adjacencies.json").read_text(encoding="utf-8"))


# =============================================================================
# Invariant 1: 100% Title Coverage & Schema Completeness
# =============================================================================
def test_invariant_1_full_title_coverage_and_tier_counts(
    stage0_titles: dict[str, Any],
    v2_titles: dict[str, Any],
) -> None:
    assert len(stage0_titles) == EXPECTED_TOTAL_TITLES
    assert len(v2_titles) == EXPECTED_TOTAL_TITLES
    assert set(v2_titles.keys()) == set(stage0_titles.keys())

    tier_counts = Counter(r["tier"] for r in v2_titles.values())
    assert dict(tier_counts) == EXPECTED_TIER_COUNTS

    provisional_baronies = sum(1 for r in v2_titles.values() if r["tier"] == "barony" and r["is_provisional_reserve"])
    occupied_baronies = EXPECTED_TIER_COUNTS["barony"] - provisional_baronies
    assert occupied_baronies == 10239
    assert provisional_baronies == 1058


def test_invariant_1_required_renderer_fields_and_valid_enums(v2_titles: dict[str, Any]) -> None:
    missing_fields: list[tuple[str, str]] = []
    invalid_enums: list[tuple[str, str, Any]] = []

    for tk, rec in v2_titles.items():
        for req in ("tier", "sphere", "era_grammar", "medium", "medium_label", "adoption_year",
                    "adoption_year_display", "era", "inquest_dossier", "provenance",
                    "blazon", "blazon_tarr", "blazon_en", "legend", "rationale"):
            val = rec.get(req)
            if val is None or (isinstance(val, str) and not val.strip()):
                missing_fields.append((tk, req))

        if rec["medium"] not in VALID_MEDIA:
            invalid_enums.append((tk, "medium", rec["medium"]))

        b = rec["blazon"]
        if b["field"] not in TINCTURES:
            invalid_enums.append((tk, "field", b["field"]))
        if b["pattern"] not in ORDINARY_BLAZONS:
            invalid_enums.append((tk, "pattern", b["pattern"]))
        if b["charge"] not in CHARGE_BLAZONS:
            invalid_enums.append((tk, "charge", b["charge"]))
        if b.get("secondary_charge") is not None and b["secondary_charge"] not in CHARGE_BLAZONS:
            invalid_enums.append((tk, "secondary_charge", b["secondary_charge"]))
        if b["charge_tincture"] is not None and b["charge_tincture"] not in TINCTURES:
            invalid_enums.append((tk, "charge_tincture", b["charge_tincture"]))
        if b.get("secondary_charge_tincture") is not None and b["secondary_charge_tincture"] not in TINCTURES:
            invalid_enums.append((tk, "secondary_charge_tincture", b["secondary_charge_tincture"]))
        if b["secondary_tincture"] is not None and b["secondary_tincture"] not in TINCTURES:
            invalid_enums.append((tk, "secondary_tincture", b["secondary_tincture"]))
        if b["charge_layout"] not in VALID_CHARGE_LAYOUTS:
            invalid_enums.append((tk, "charge_layout", b["charge_layout"]))

        rat = rec["rationale"]
        for rk in ("adoption", "imagery", "colours", "splits"):
            if not isinstance(rat.get(rk), str) or not rat[rk].strip():
                missing_fields.append((tk, f"rationale.{rk}"))

        # Non-Western / Sinosphere payload completeness
        sp = rec.get("sphere_payload")
        if rec["medium"].startswith("sinosphere_"):
            assert isinstance(sp, dict) and sp.get("hanzi") and sp.get("seal_rank") and sp.get("shape") in ("square", "rectangular"), f"{tk}: bad sinosphere payload {sp}"
        elif rec["medium"] == "steppe_tamga":
            assert isinstance(sp, dict) and sp.get("tamga_base") and sp.get("branch_stroke"), f"{tk}: bad steppe payload {sp}"
        elif rec["medium"] == "islamic_medallion":
            assert isinstance(sp, dict) and sp.get("geometric_order") in (6, 8, 10, 12), f"{tk}: bad islamic payload {sp}"
        elif rec["medium"] == "byzantine_molybdobulla":
            assert isinstance(sp, dict) and sp.get("monogram_letters"), f"{tk}: bad byz payload {sp}"

    assert not missing_fields, f"Missing renderer fields: {missing_fields[:10]}"
    assert not invalid_enums, f"Invalid heraldic enums: {invalid_enums[:10]}"


# =============================================================================
# Invariant 2: Zero House-Tincture Leakage & Colorless Personal Seals
# =============================================================================
def test_invariant_2_all_personal_seals_colorless_and_no_excluded_traits(personal_seals: dict[str, Any]) -> None:
    seals = personal_seals["seals"]
    assert len(seals) > 25000
    assert personal_seals["metadata"]["all_colorless_verified"] is True

    bad_colorless = []
    bad_tincture_keys = []
    bad_excluded_traits = []
    for cid, s in seals.items():
        if s.get("is_colorless") is not True:
            bad_colorless.append(cid)
        motif = s.get("motif", {})
        if any(k in motif for k in ("field", "tincture", "secondary_tincture", "charge_tincture", "house_tincture")):
            bad_tincture_keys.append(cid)
        sig = (motif.get("source_signal") or "").lower()
        for ex in TRAIT_EXCLUDED:
            if f"trait:{ex}" in sig:
                bad_excluded_traits.append((cid, ex))

    assert not bad_colorless, f"Non-colorless personal seals: {bad_colorless[:10]}"
    assert not bad_tincture_keys, f"Personal seals leaking color keys: {bad_tincture_keys[:10]}"
    assert not bad_excluded_traits, f"Excluded traits used in personal seals: {bad_excluded_traits[:10]}"


def test_invariant_2_zero_house_tincture_leakage_on_administrative_titles(v2_titles: dict[str, Any]) -> None:
    leaks = []
    for tk, rec in v2_titles.items():
        if rec["sphere"] != "tarraconian_administrative":
            continue
        col_r = rec["rationale"]["colours"].lower()
        # Allow negation phrases like "zero noble house tinctures used" / "independent of noble house arms"
        cleaned = col_r.replace("zero noble house tinctures", "").replace("independent of noble house", "")
        if "house tincture" in cleaned or "dynastic tincture" in cleaned or "dynastic color" in cleaned:
            leaks.append((tk, rec["rationale"]["colours"]))
    assert not leaks, f"House tincture leakage detected: {leaks[:10]}"


# =============================================================================
# Invariant 3: Causal Monotonicity & No Retroactive 1194 Leakage
# =============================================================================
def test_invariant_3_causal_monotonicity_titles_and_personal_seals(
    v2_titles: dict[str, Any],
    personal_seals: dict[str, Any],
) -> None:
    bad_title_chain = []
    bad_examined_dates = []
    bad_recod_dates = []

    for tk, rec in v2_titles.items():
        sy = rec["provenance"]["source_year"]
        iy = rec["inquest_dossier"]["inquest_year"]
        ay = rec["adoption_year"]
        if not (isinstance(sy, int) and isinstance(iy, int) and isinstance(ay, int) and sy <= iy <= ay):
            bad_title_chain.append((tk, sy, iy, ay))

        for ex in rec["inquest_dossier"]["artifacts_examined"]:
            if ex["created_year"] > iy:
                bad_examined_dates.append((tk, ex["artifact_id"], ex["created_year"], iy))

        for r_ev in rec["recodification_events"]:
            if r_ev["year"] <= ay:
                bad_recod_dates.append((tk, r_ev["year"], ay))

    assert not bad_title_chain, f"Causal monotonicity violations: {bad_title_chain[:10]}"
    assert not bad_examined_dates, f"Examined artifact post-dates inquest: {bad_examined_dates[:10]}"
    assert not bad_recod_dates, f"Recodification event not after adoption: {bad_recod_dates[:10]}"

    bad_seal_lifespan = []
    for cid, s in personal_seals["seals"].items():
        by = s.get("birth_year")
        dy = s.get("death_year")
        ay = s.get("seal_adopted_year")
        if ay is None or (by is not None and ay < by) or (dy is not None and ay > dy):
            bad_seal_lifespan.append((cid, by, ay, dy))
    assert not bad_seal_lifespan, f"Personal seal lifespan violations: {bad_seal_lifespan[:10]}"


def test_invariant_3_no_retroactive_1194_commune_seal_leakage(
    artifact_log: dict[str, Any],
    characters_data: dict[str, Any] | None,
    cultures_meta: dict[str, Any],
) -> None:
    if characters_data is None:
        pytest.skip("Optional raw extract data/save_characters_867_1194.json not present in CI")
    retroactive = []
    for tk, alist in artifact_log["artifacts_by_title"].items():
        for a in alist:
            if a["artifact_type"] != "commune_seal":
                continue
            cy = a["created_year"]
            cid = a.get("source_char_id")
            if cid is None:
                continue
            ch = characters_data.get(str(cid), {})
            cult_id = ch.get("resolved_culture_id")
            if cult_id is None:
                continue
            cobj = cultures_meta.get(str(cult_id), {})
            jy = cobj.get("era_join_years", {}).get("culture_era_high_medieval")
            ly = cobj.get("era_left_years", {}).get("culture_era_early_medieval")
            threshold = jy if jy is not None else ly
            if threshold is not None and cy < threshold:
                retroactive.append((tk, a["artifact_id"], cy, threshold))
    assert not retroactive, f"Retroactive pre-High-Medieval commune_seal deposits: {retroactive[:10]}"


def test_invariant_3_vetted_save_artifacts_clean(save_artifacts: dict[str, Any]) -> None:
    arts = save_artifacts["artifacts"]
    bad_cls = []
    ctrl_leaks = []
    for aid, a in arts.items():
        if a["artifact_class"] not in VETTED_ARTIFACT_CLASSES:
            bad_cls.append((aid, a["artifact_class"]))
        if "\x15" in (a.get("name") or "") or "\x15" in (a.get("description") or ""):
            ctrl_leaks.append(aid)
    assert not bad_cls, f"Unvetted CK3 artifact classes leaked: {bad_cls[:10]}"
    assert not ctrl_leaks, f"Paradox control-byte leaks in artifacts: {ctrl_leaks[:10]}"


# =============================================================================
# Invariant 4: Inquest Purge Integrity & 40-Year Immobilization
# =============================================================================
def test_invariant_4_inquest_purge_and_immobilization_threshold(
    v2_titles: dict[str, Any],
    artifact_log: dict[str, Any],
) -> None:
    bad_examined_status = []
    bad_immob_at_inquest = []

    for tk, rec in v2_titles.items():
        iy = rec["inquest_dossier"]["inquest_year"]
        for ex in rec["inquest_dossier"]["artifacts_examined"]:
            if ex["status"] in ("invalidated_deposed", "invalidated_confessional_rupture"):
                bad_examined_status.append((tk, ex["artifact_id"], ex["status"]))
            if ex["durability_class"] == "class_2_regime":
                bad_examined_status.append((tk, ex["artifact_id"], "class_2_regime"))
            if ex["immobilized"] and ex["artifact_type"] in ("mint_die", "cathedral_seal", "abbey_seal", "commune_seal"):
                if iy - ex["created_year"] < 40:
                    bad_immob_at_inquest.append((tk, ex["artifact_id"], ex["created_year"], iy))

    assert not bad_examined_status, f"Invalidated/Class II artifact admitted to inquest: {bad_examined_status[:10]}"
    assert not bad_immob_at_inquest, f"Sub-40y immobilized artifact examined: {bad_immob_at_inquest[:10]}"

    bad_log_immob = []
    for tk, alist in artifact_log["artifacts_by_title"].items():
        for a in alist:
            if a["immobilized"] and a["artifact_type"] in ("mint_die", "cathedral_seal", "abbey_seal", "commune_seal"):
                if 1194 - a["created_year"] < 40:
                    bad_log_immob.append((tk, a["artifact_id"], a["created_year"]))
    assert not bad_log_immob, f"Artifact immobilized with <40y span by 1194: {bad_log_immob[:10]}"


# =============================================================================
# Invariant 5: Strict Pre-867 Purity
# =============================================================================
def test_invariant_5_pre867_wave0_purity(
    wave0_data: dict[str, Any],
    v2_titles: dict[str, Any],
) -> None:
    syms = wave0_data["symbols"]
    assert len(syms) >= 2000

    post867 = []
    anachronisms = []
    for tk, w in syms.items():
        if w["attestation_year"] >= 867:
            post867.append((tk, w["attestation_year"]))
        if w["artifact_type"] == "commune_seal":
            anachronisms.append((tk, "commune_seal"))
        if (w.get("motif") or {}).get("charge") == "eagle_double":
            anachronisms.append((tk, "eagle_double"))
        # Every Wave 0 title in v2 must resolve cleanly and preserve pre-867 source_year
        assert tk in v2_titles
        assert v2_titles[tk]["provenance"]["source_year"] < 867

    assert not post867, f"Post-867 entries in pre867_vetted_symbols.json: {post867[:10]}"
    assert not anachronisms, f"Legacy anachronisms in Wave 0 registry: {anachronisms[:10]}"


# =============================================================================
# Invariant 6: Procedure 1, Procedure 2 & Strict Aniconism
# =============================================================================
def test_invariant_6_procedure1_procedure2_and_aniconism(
    stage0_titles: dict[str, Any],
    v2_titles: dict[str, Any],
    prov_counties: dict[str, Any],
    eccl_context: dict[str, Any],
    personal_seals: dict[str, Any],
    characters_data: dict[str, Any],
) -> None:
    faiths = eccl_context["faiths"]
    rites = eccl_context.get("rites", {})

    tier3_canting = []
    bad_p1_media = []
    aniconic_animate = []

    expected_sino_med = {
        "hegemony": "sinosphere_bao",
        "empire": "sinosphere_bao",
        "kingdom": "sinosphere_yin_high",
        "duchy": "sinosphere_yin_high",
        "county": "sinosphere_yin_county",
        "barony": "sinosphere_zhuji",
    }

    for tk, rec in v2_titles.items():
        s0 = stage0_titles[tk]
        # Procedure 2 Tier 3 anti-canting
        if s0["procedure2_tier"] == 3 and rec["provenance"]["canting_used"]:
            tier3_canting.append(tk)

        # Procedure 1 Sinosphere rank-differentiated chop compliance
        if s0["is_procedure1_sinosphere"]:
            exp_m = expected_sino_med.get(rec["tier"])
            if exp_m and rec["medium"] != exp_m:
                bad_p1_media.append((tk, rec["tier"], rec["medium"], exp_m))

        # Strict aniconism (Islamic / Iconoclast / tenet_aniconism)
        hier = s0["hierarchy"]
        ci = prov_counties.get(tk) or prov_counties.get(hier.get("county") or "") or prov_counties.get(hier.get("capital_county") or "") or {}
        fid = ci.get("faith_id_1194")
        rid = ci.get("rite_id_1194")
        is_anic = (
            rec["sphere"] == "islamic"
            or ci.get("religion_type_1194") == "islam_religion"
            or (fid is not None and bool(faiths.get(str(fid), {}).get("is_aniconic")))
            or (rid is not None and bool(rites.get(str(rid), {}).get("is_aniconic")))
        )
        if is_anic and rec["blazon"]["charge"] in ANIMATE_CHARGES:
            aniconic_animate.append((tk, rec["sphere"], rec["blazon"]["charge"]))

    assert not tier3_canting, f"Procedure 2 Tier 3 titles using canting: {tier3_canting[:10]}"
    assert not bad_p1_media, f"Procedure 1 Sinosphere wrong chop rank: {bad_p1_media[:10]}"
    assert not aniconic_animate, f"Animate charges on aniconic titles: {aniconic_animate[:10]}"

    # Non-Christian titles must not receive Christian-specific crosses/croziers/keys (outside Wave 0)
    christian_only = {"cross", "cross_patriarchal", "cross_jerusalem", "cross_byzantine", "keys_st_peter", "crozier"}
    non_christian_crosses = []
    for tk, rec in v2_titles.items():
        if rec["provenance"]["resolution_path"] == "wave0_anchor":
            continue
        s0 = stage0_titles[tk]
        hier = s0["hierarchy"]
        ci = prov_counties.get(tk) or prov_counties.get(hier.get("county") or "") or prov_counties.get(hier.get("capital_county") or "") or {}
        rel_t = ci.get("religion_type_1194") or s0.get("religion_type")
        if rel_t and rel_t != "christianity_religion" and rec["blazon"]["charge"] in christian_only:
            non_christian_crosses.append((tk, rel_t, rec["blazon"]["charge"]))
    assert not non_christian_crosses, f"Christian confessional charges on non-Christian titles: {non_christian_crosses[:10]}"

    # Personal seals aniconism check (full faith check when raw character extract is present, sphere check always)
    bad_seal_anim = []
    for cid, s in personal_seals["seals"].items():
        ch = characters_data.get(cid, {}) if characters_data is not None else {}
        fid = ch.get("faith_id")
        rid = ch.get("rite_id")
        fobj = faiths.get(str(fid), {}) if fid is not None else {}
        robj = rites.get(str(rid), {}) if rid is not None else {}
        is_anic = (
            s["sphere"] == "islamic"
            or fobj.get("religion_type") == "islam_religion"
            or bool(fobj.get("is_aniconic"))
            or bool(robj.get("is_aniconic"))
        )
        if is_anic and s["motif"].get("secondary_charge") in ANIMATE_CHARGES:
            bad_seal_anim.append((cid, s["motif"]["secondary_charge"]))
    assert not bad_seal_anim, f"Animate charges on aniconic personal seals: {bad_seal_anim[:10]}"


# =============================================================================
# Invariant 7: Era-Grammar Compliance
# =============================================================================
def test_invariant_7_era_grammar_compliance(v2_titles: dict[str, Any]) -> None:
    violations = []
    for tk, rec in v2_titles.items():
        pat = rec["blazon"]["pattern"]
        if rec["adoption_year"] <= 1052 or rec["era_grammar"] == "pre_heraldic":
            if pat not in PRE_HERALDIC_PATTERNS or pat in LATE_HERALDIC_PATTERNS:
                violations.append((tk, rec["adoption_year"], rec["era_grammar"], pat))
    assert not violations, f"Pre-heraldic titles with late ordinaries: {violations[:10]}"


# =============================================================================
# Invariant 8: Zero 5-Tier Spatial/Sibling Collisions & 100% Rule of Tincture
# =============================================================================
def test_invariant_8_zero_5tier_and_sibling_collisions(
    stage0_titles: dict[str, Any],
    v2_titles: dict[str, Any],
    adjacencies: dict[str, Any],
) -> None:
    collisions = []

    # All 5 map adjacency tiers
    for tier_name in ("empires", "kingdoms", "duchies", "counties", "baronies"):
        for u, v in adjacencies.get(tier_name, []):
            if u in v2_titles and v in v2_titles and u != v:
                if collision_key(v2_titles[u]) == collision_key(v2_titles[v]):
                    collisions.append((tier_name, u, v, collision_key(v2_titles[u])))

    # Intra-county sibling baronies
    county_baronies: dict[str, list[str]] = defaultdict(list)
    for tk, s0 in stage0_titles.items():
        if s0["tier"] == "barony" and s0["hierarchy"].get("county"):
            county_baronies[s0["hierarchy"]["county"]].append(tk)
    for ck, blist in county_baronies.items():
        seen: dict[tuple[Any, ...], str] = {}
        for bk in blist:
            k = collision_key(v2_titles[bk])
            if k in seen:
                collisions.append(("sibling_baronies", seen[k], bk, k))
            else:
                seen[k] = bk

    assert not collisions, f"Spatial/sibling collisions found ({len(collisions)}): {collisions[:10]}"

    # Global within-tier uniqueness across all 7 upper tiers (4,801 titles) + unique Sinosphere chops
    for upper_tier in ("hegemony", "head_of_faith", "empire", "kingdom", "archdiocese", "duchy", "county"):
        seen_t: dict[tuple[Any, ...], str] = {}
        for tk, rec in v2_titles.items():
            if rec["tier"] == upper_tier:
                k = collision_key(rec)
                assert k not in seen_t, f"Global within-tier collision in {upper_tier}: {seen_t[k]} vs {tk} ({k})"
                seen_t[k] = tk

    seen_sino_b: dict[tuple[Any, ...], str] = {}
    for tk, rec in v2_titles.items():
        if rec["tier"] == "barony" and rec["medium"].startswith("sinosphere_"):
            k = collision_key(rec)
            assert k not in seen_sino_b, f"Global Sinosphere barony chop collision: {seen_sino_b[k]} vs {tk} ({k})"
            seen_sino_b[k] = tk
            assert rec["sphere_payload"]["hanzi"] != "鎮朱記", f"{tk}: fell back to generic 鎮朱記"


def test_invariant_8_rule_of_tincture_compliance(v2_titles: dict[str, Any]) -> None:
    rot_errors = []
    same_sec_charge = []

    for tk, rec in v2_titles.items():
        if rec["sphere"] in NON_WESTERN_EXEMPT_SPHERES or rec["medium"].startswith("sinosphere_"):
            continue
        b = rec["blazon"]
        if b["charge"] != "none" and not is_rule_of_tincture_valid(b["field"], b["charge_tincture"]):
            rot_errors.append((tk, "charge", b["field"], b["charge_tincture"]))
        if b["pattern"] != "solid" and not is_rule_of_tincture_valid(b["field"], b["secondary_tincture"]):
            rot_errors.append((tk, "secondary", b["field"], b["secondary_tincture"]))
        if b["pattern"] != "solid" and b["charge"] != "none" and b["secondary_tincture"] == b["charge_tincture"]:
            same_sec_charge.append((tk, b["field"], b["pattern"], b["secondary_tincture"], b["charge_tincture"]))

    assert not rot_errors, f"Rule of Tincture violations: {rot_errors[:10]}"
    assert not same_sec_charge, f"Charge matches secondary_tincture on partitioned shield: {same_sec_charge[:10]}"


# =============================================================================
# Invariant 9: Byte-Identical Determinism across Stages 0-4
# =============================================================================
def test_invariant_9_byte_identical_determinism_stages_0_to_4() -> None:
    required_local_extracts = [
        DATA_DIR / "save_characters_867_1194.json",
        DATA_DIR / "title_sovereign_histories.json",
        DATA_DIR / "save_dynasties_and_houses.json",
    ]
    if not all(p.exists() for p in required_local_extracts):
        pytest.skip("Optional raw Phase 1 save extracts (.gitignored) not present in CI")

    tracked_outputs = [
        DATA_DIR / "symbol_stage0_index.json",
        DATA_DIR / "pre867_vetted_symbols.json",
        DATA_DIR / "character_personal_seals.json",
        DATA_DIR / "local_visual_artifacts_log.json",
        DATA_DIR / "symbol_stage2_simulated.json",
        DATA_DIR / "symbol_stage3_blazoned.json",
        DATA_DIR / "title_symbols_v2.json",
    ]
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked_outputs}

    for script_name in (
        "symbol_stage0_ingest.py",
        "symbol_stage1_pre867.py",
        "symbol_stage2_simulate_history.py",
        "symbol_stage3_tinctures_and_media.py",
        "symbol_stage4_disambiguation.py",
    ):
        res = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / script_name)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"{script_name} failed:\n{res.stdout}\n{res.stderr}"

    after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked_outputs}
    assert after == before, f"Non-deterministic stage output(s): { {k: (before[k][:12], after[k][:12]) for k in before if before[k] != after[k]} }"


# =============================================================================
# Invariant 10: Imperial Chancellery Rank-Frame Standardization (v2.1)
# =============================================================================
ROMAN_SECULAR_RANK_MEDIA = {
    "hegemony": "vexillum",
    "empire": "vexillum",
    "kingdom": "gonfanon",
    "duchy": "notitia_scutum",
    "county": "bulla_seal",
    "barony": "civic_badge",
}
FOREIGN_NON_ROMAN_MEDIA = {
    "indic_lanchana",
    "islamic_medallion",
    "steppe_tamga",
    "byzantine_molybdobulla",
    "japanese_kamon",
}


def test_invariant_10_imperial_rank_frame_standardization(
    stage0_titles: dict[str, Any],
    v2_titles: dict[str, Any],
) -> None:
    bad_frames = []
    missing_origin = []

    for tk, s0 in stage0_titles.items():
        if not s0.get("is_in_roman_empire_1194"):
            continue
        tier = s0["tier"]
        if tier in ("archdiocese", "head_of_faith"):
            continue
        rec = v2_titles[tk]
        med = rec["medium"]
        if med.startswith("sinosphere_"):
            continue
        expected_med = ROMAN_SECULAR_RANK_MEDIA[tier]
        if med != expected_med or med in FOREIGN_NON_ROMAN_MEDIA:
            bad_frames.append((tk, tier, med, expected_med))
        # Annexed foreign spheres retain origin_sphere metadata when applicable
        if rec.get("origin_sphere") and rec["origin_sphere"] not in (
            "tarraconian_administrative", "western_european", "african_other", "sinosphere",
            "byzantine", "islamic", "steppe_rus", "indic", "japanese",
        ):
            missing_origin.append((tk, rec.get("origin_sphere")))

    assert not bad_frames, f"Roman secular offices off canonical rank medium: {bad_frames[:10]}"
    assert not missing_origin, f"Invalid origin_sphere values: {missing_origin[:10]}"


# =============================================================================
# Invariant 11: Provincial Cohort Preservation & Holding-Silhouette Alignment
# =============================================================================
HOLDING_TO_SILHOUETTE = {
    "castle": "castle_crenellated",
    "church": "church_pointed",
    "city": "city_stepped",
    "unoccupied": "reserve_parchment",
}
VALID_NOTITIA_RIMS = {
    "palatine_radiant",
    "crenellated_limes",
    "wavy_maritime",
    "pearl_ecclesiastical",
    "double_imperial_fillet",
    "dentil_notitia",
}


def test_invariant_11_cohort_preservation_and_holding_silhouettes(
    stage0_titles: dict[str, Any],
    v2_titles: dict[str, Any],
) -> None:
    bad_duchy_cohorts = []
    bad_county_collars = []
    bad_holding_silhouettes = []
    gubernat_collars: dict[str, tuple[str, ...]] = {}

    for tk, s0 in stage0_titles.items():
        rec = v2_titles[tk]
        tier = rec["tier"]
        is_roman = bool(s0.get("is_in_roman_empire_1194"))
        med = rec["medium"]
        cg = rec.get("cohort_grammar") or {}
        sig = rec.get("office_signifiers") or {}

        if tier == "duchy" and is_roman and not med.startswith("sinosphere_") and rec["sphere"] not in NON_WESTERN_EXEMPT_SPHERES:
            if cg.get("rim_pattern") not in VALID_NOTITIA_RIMS or cg.get("umbo_tincture") not in TINCTURES:
                bad_duchy_cohorts.append((tk, cg.get("rim_pattern"), cg.get("umbo_tincture")))

        if tier == "county" and is_roman and not med.startswith("sinosphere_") and rec["sphere"] not in NON_WESTERN_EXEMPT_SPHERES:
            collar = cg.get("collar_tinctures")
            parent_d = cg.get("parent_gubernat")
            if not isinstance(collar, list) or len(collar) != 2 or any(t not in TINCTURES for t in collar):
                bad_county_collars.append((tk, collar, "invalid_shape"))
            else:
                if parent_d and parent_d in v2_titles:
                    d_blz = v2_titles[parent_d]["blazon"]
                    d_field = d_blz["field"]
                    d_acc = d_blz.get("charge_tincture") or d_blz.get("secondary_tincture") or contrasting_tincture(d_field)
                    expected_collar = [d_field, d_acc]
                    if collar != expected_collar:
                        bad_county_collars.append((tk, collar, f"expected_{expected_collar}_from_{parent_d}"))
                if parent_d:
                    prev = gubernat_collars.setdefault(parent_d, tuple(collar))
                    if tuple(collar) != prev:
                        bad_county_collars.append((tk, tuple(collar), f"cohort_mismatch_with_{prev}"))

        if tier == "barony" and med == "civic_badge":
            ht = s0.get("holding_type") or "unoccupied"
            expected_sil = HOLDING_TO_SILHOUETTE.get(ht, "reserve_parchment")
            if sig.get("holding_silhouette") != expected_sil:
                bad_holding_silhouettes.append((tk, ht, sig.get("holding_silhouette"), expected_sil))

    assert not bad_duchy_cohorts, f"Roman duchies missing Notitia rim/umbo cohort grammar: {bad_duchy_cohorts[:10]}"
    assert not bad_county_collars, f"Roman counties lost or altered Gubernat collar_tinctures: {bad_county_collars[:10]}"
    assert not bad_holding_silhouettes, f"Civic badge baronies mismatched holding silhouettes: {bad_holding_silhouettes[:10]}"


# =============================================================================
# Invariant 12: Compositional Diversity, Composites & Stock-Charge Ceiling
# =============================================================================
def test_invariant_12_compositional_diversity_stock_ceiling_and_composites(
    stage0_titles: dict[str, Any],
    v2_titles: dict[str, Any],
) -> None:
    roman_sec = [
        rec for tk, rec in v2_titles.items()
        if stage0_titles[tk].get("is_in_roman_empire_1194")
        and rec["tier"] not in ("archdiocese", "head_of_faith")
        and not rec["medium"].startswith("sinosphere_")
    ]
    assert len(roman_sec) > 10000

    charge_counts = Counter(
        rec["blazon"]["charge"] for rec in roman_sec if rec["blazon"].get("charge") not in (None, "none")
    )
    top_charge, top_count = charge_counts.most_common(1)[0]
    top_share = top_count / len(roman_sec)
    assert top_share <= 0.06, f"Stock charge '{top_charge}' exceeds 6% ceiling ({top_share:.2%}, {top_count}/{len(roman_sec)})"

    bad_composites = []
    composite_count = 0
    for tk, rec in v2_titles.items():
        b = rec["blazon"]
        sec_chg = b.get("secondary_charge")
        if not sec_chg or sec_chg == "none":
            continue
        composite_count += 1
        sec_tinc = b.get("secondary_charge_tincture")
        if sec_chg == b["charge"] or sec_chg not in CHARGE_BLAZONS or sec_tinc not in TINCTURES:
            bad_composites.append((tk, b["charge"], sec_chg, sec_tinc))
            continue
        if rec["sphere"] not in NON_WESTERN_EXEMPT_SPHERES and not rec["medium"].startswith("sinosphere_"):
            if not is_rule_of_tincture_valid(b["field"], sec_tinc):
                bad_composites.append((tk, "RoT_field", b["field"], sec_tinc))
            elif b["pattern"] != "solid" and b.get("secondary_tincture") == sec_tinc:
                bad_composites.append((tk, "matches_secondary_tincture", b.get("secondary_tincture"), sec_tinc))

    assert composite_count >= 1500, f"Expected substantial composite emblem adoption, found {composite_count}"
    assert not bad_composites, f"Invalid composite charge or contrast: {bad_composites[:10]}"

    # High Medieval ordinaries actively used in the atlas
    used_patterns = Counter(rec["blazon"]["pattern"] for rec in v2_titles.values())
    for pat in ("pales", "pales_undy", "barry", "chequy", "saltire", "per_bend", "per_saltire"):
        assert used_patterns[pat] > 0, f"Ordinary '{pat}' has 0 uses in v2_titles"

    # Historical cradle charter anchors intact
    assert v2_titles["c_metz"]["blazon"]["pattern"] == "per_pale"
    assert v2_titles["c_metz"]["blazon"]["field"] == "argent"
    assert v2_titles["c_metz"]["blazon"]["secondary_tincture"] == "sable"
    assert v2_titles["d_upper_lorraine"]["blazon"]["charge"] == "alerion"
    assert v2_titles["c_barcelona"]["blazon"]["field"] == "or"
    assert v2_titles["c_barcelona"]["blazon"]["secondary_tincture"] == "gules"
    assert v2_titles["c_tarragona"]["blazon"]["field"] == "or"
    assert v2_titles["c_tarragona"]["blazon"]["secondary_tincture"] == "gules"

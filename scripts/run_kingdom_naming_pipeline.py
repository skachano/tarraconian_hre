#!/usr/bin/env python3
"""
scripts/run_kingdom_naming_pipeline.py

End-to-end Kingdom-Tier Tarraconian Naming Pipeline (v2 Architecture: Stages K2-K4).
Strictly clean-room: reads ONLY duchy v2 outputs, kingdom companion datasets,
kingdom master audit, and tier-independent linguistic/phonotactic modules.

Outputs:
  - data/kingdom_resolutions_v2.json (all 213 kingdoms with full provenance,
    k_tarr_direct, k_tarr_hist, k_ipa, k_adj, chancellery_rank_frame,
    daughter_dialect_variant, and collision/phonotactic audit metrics)
"""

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

from generate_county_areal_morphology import derive_tarraconian_adjective
from pipeline_stage5_sound_laws import build_daughter_dialect_variant
from resolve_barony_titles import generate_tarraconian_ipa
from tarraconian_phonotactics import check_title_phonotactics
from pipeline_stage5_sound_laws import apply_full_stage5_sound_laws
from supra_barony_orthography import adapt_supra_barony_orthography

DAUGHTER_DIALECT_CULTURES = {
    "alpine_tarraconian": "Alpine-Tarraconian",
    "Alpine-Tarraconian": "Alpine-Tarraconian",
    "croato_tarraconian": "Croato-Tarraconian",
    "Croato-Tarraconian": "Croato-Tarraconian",
    "ungwarer": "Ungwârer",
    "Ungwârer": "Ungwârer",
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


def validate_clean(name, kk):
    return len(check_title_phonotactics(name, key=kk, include_warnings=False)) == 0


def repair_if_needed(name, kk, is_sino=False):
    if validate_clean(name, kk):
        return name
    s = adapt_supra_barony_orthography(name, is_sino=is_sino)
    if validate_clean(s, kk):
        return s
    return name


def main():
    print("Loading clean-room kingdom companion datasets...")
    kgeo = load_json("data/kingdom_geography.json")["kingdoms"]
    kprof = load_json("data/kingdom_toponymic_profiles.json")["kingdoms"]
    kpool = load_json("data/kingdom_areal_candidate_pools.json")["kingdoms"]
    kaudit = load_json("data/kingdom_anachronicity_audit_master.json")["kingdoms"]
    dv2 = load_json("data/duchy_resolutions_v2.json")["duchies"]

    all_kingdoms = sorted(kgeo.keys())
    print(f"Executing Stages K2-K3 across all {len(all_kingdoms)} kingdoms...")

    resolutions = {}
    for kk in all_kingdoms:
        g = kgeo[kk]
        p = kprof[kk]
        au = kaudit[kk]
        cap_d = p["capital_duchy"]
        cap_dr = dv2[cap_d]

        track = au["proposed_track"]
        stem = au["proposed_stem"]
        is_sino = track == "Track_K_Sino"

        if track == "Track_K_Cap" and au["verdict"] == "inherit_capital_duchy":
            final_name = cap_dr["name"]
            k_direct = cap_dr["d_tarr_direct"]
            k_hist = cap_dr["d_tarr_hist"]
            k_ipa = cap_dr["d_ipa"]
            k_hanzi = cap_dr.get("d_hanzi", "")
            k_adj = derive_tarraconian_adjective(final_name)
            source_ref = f"duchy_v2_capital:{cap_d}"
            decoder_tag = "inherited_duchy_v2"
        else:
            # Ensure orthographic hygiene on curated stems
            if track in ("Track_K_Choronym", "Track_K_Sino"):
                adapted = adapt_supra_barony_orthography(stem, is_sino=is_sino)
                # Keep curated accents/forms if already phonotactically valid
                final_name = stem if validate_clean(stem, kk) else repair_if_needed(adapted, kk, is_sino=is_sino)
            else:
                final_name = repair_if_needed(stem, kk, is_sino=is_sino)
            final_name = apply_full_stage5_sound_laws(final_name, is_sinosphere=is_sino)
            k_direct = final_name
            k_hist = final_name
            k_ipa = generate_tarraconian_ipa(final_name)
            k_adj = derive_tarraconian_adjective(final_name)
            k_hanzi = cap_dr.get("d_hanzi", "") if is_sino and au["verdict"] == "inherit_capital_duchy" else ""
            source_ref = f"kingdom_audit:{au['verdict']}"
            decoder_tag = "stage_k3_direct"

        # Daughter dialect variant if dominant culture is a Tarraconian daughter dialect
        dom_trans = p.get("dominant_transmission_culture", "")
        daughter_var = None
        if dom_trans in DAUGHTER_DIALECT_CULTURES:
            daughter_var = build_daughter_dialect_variant(final_name, DAUGHTER_DIALECT_CULTURES[dom_trans])

        resolutions[kk] = {
            "kingdom_key": kk,
            "name": final_name,
            "k_tarr_direct": k_direct,
            "k_tarr_hist": k_hist,
            "k_ipa": k_ipa,
            "k_adj": k_adj,
            "k_hanzi": k_hanzi,
            "chancellery_rank_frame": p["chancellery_rank_frame"],
            "hierarchy": g["hierarchy"],
            "capital_duchy": cap_d,
            "capital_county": g["capital_county"],
            "slug_match_class": p["slug_match_class"],
            "kingdom_track": track,
            "source_ref": source_ref,
            "decoder_tag": decoder_tag,
            "dominant_coinage_culture": p["dominant_coinage_culture"],
            "dominant_substrate_culture": p["dominant_substrate_culture"],
            "dominant_transmission_culture": dom_trans,
            "in_germany_hegemony": g["in_germany_hegemony"],
            "duchy_count": g["duchy_count"],
            "county_count": g["county_count"],
            "daughter_dialect_variant": daughter_var,
            "disambiguation_applied": None,
            "rationale": au["rationale"],
        }

    # =========================================================================
    # Stage K4: Adjacent-Kingdom & Intra-Empire Collision Disambiguation
    # =========================================================================
    print("Executing Stage K4 (Adjacent-Kingdom & Intra-Empire Collision Disambiguation)...")
    emp_groups = defaultdict(list)
    for kk, r in resolutions.items():
        emp_groups[r["hierarchy"]["empire"]].append(kk)

    def peer_set(kk):
        ek = resolutions[kk]["hierarchy"]["empire"]
        return set(kgeo[kk]["adjacent_kingdoms"]) | set(emp_groups[ek]) - {kk}

    def is_free_for(kk, cand_name):
        cand_stem = normalize_phonetic_stem(cand_name)
        if not cand_stem:
            return False
        for peer in peer_set(kk):
            if normalize_phonetic_stem(resolutions[peer]["name"]) == cand_stem:
                return False
        return True

    disamb_applied = 0
    for _pass in range(3):
        changed = False
        for kk in all_kingdoms:
            my_stem = normalize_phonetic_stem(resolutions[kk]["name"])
            colliders = [p for p in peer_set(kk) if normalize_phonetic_stem(resolutions[p]["name"]) == my_stem]
            if not colliders:
                continue
            # Try areal pool first
            resolved = False
            for cand in kpool[kk]["candidates"]:
                cname = adapt_supra_barony_orthography(cand["name"])
                if validate_clean(cname, kk) and is_free_for(kk, cname):
                    old_name = resolutions[kk]["name"]
                    resolutions[kk]["name"] = cname
                    resolutions[kk]["k_tarr_hist"] = cname
                    resolutions[kk]["k_ipa"] = generate_tarraconian_ipa(cname)
                    resolutions[kk]["k_adj"] = derive_tarraconian_adjective(cname)
                    resolutions[kk]["disambiguation_applied"] = f"areal_pool:{old_name}->{cname}"
                    disamb_applied += 1
                    changed = True
                    resolved = True
                    break
            if not resolved:
                # Try directional prefix
                dir_prefix = {"N": "Nort", "S": "Sût", "E": "Ôst", "W": "West", "NE": "Nortôst", "NW": "Nortwest", "SE": "Sûtôst", "SW": "Sûtwest"}.get(
                    kgeo[kk]["intra_empire_direction_8wind"], "Ober"
                )
                alt = dir_prefix + resolutions[kk]["name"].lower()
                alt = alt[0].upper() + alt[1:]
                if validate_clean(alt, kk) and is_free_for(kk, alt):
                    old_name = resolutions[kk]["name"]
                    resolutions[kk]["name"] = alt
                    resolutions[kk]["k_tarr_hist"] = alt
                    resolutions[kk]["k_ipa"] = generate_tarraconian_ipa(alt)
                    resolutions[kk]["k_adj"] = derive_tarraconian_adjective(alt)
                    resolutions[kk]["disambiguation_applied"] = f"directional:{old_name}->{alt}"
                    disamb_applied += 1
                    changed = True
        if not changed:
            break

    # Final Audit Metrics
    adj_collisions = 0
    seen_pairs = set()
    for kk in all_kingdoms:
        for nb in kgeo[kk]["adjacent_kingdoms"]:
            pair = tuple(sorted((kk, nb)))
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            if normalize_phonetic_stem(resolutions[pair[0]]["name"]) == normalize_phonetic_stem(resolutions[pair[1]]["name"]):
                adj_collisions += 1

    intra_emp_groups = 0
    for ek, kks in emp_groups.items():
        stems = Counter(normalize_phonetic_stem(resolutions[k]["name"]) for k in kks)
        intra_emp_groups += sum(1 for s, cnt in stems.items() if s and cnt > 1)

    phon_failures = []
    for kk, r in resolutions.items():
        errs = check_title_phonotactics(r["name"], key=kk, include_warnings=False)
        if errs:
            phon_failures.append((kk, r["name"], errs))

    track_counts = Counter(r["kingdom_track"] for r in resolutions.values())
    metadata = {
        "schema_version": "2.0.0",
        "pipeline": "Tarraconian Kingdom Naming Pipeline v2 (Stages K0-K4)",
        "total_kingdoms": len(resolutions),
        "track_counts": dict(sorted(track_counts.items())),
        "disambiguation_applied_total": disamb_applied,
        "adjacent_kingdom_collisions_remaining": adj_collisions,
        "intra_empire_collision_groups_remaining": intra_emp_groups,
        "phonotactic_failures_remaining": len(phon_failures),
        "ipa_coverage": f"{sum(1 for r in resolutions.values() if r['k_ipa'])}/{len(resolutions)}",
        "adj_coverage": f"{sum(1 for r in resolutions.values() if r['k_adj'])}/{len(resolutions)}",
    }

    out_path = os.path.join(DATA_DIR, "kingdom_resolutions_v2.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"metadata": metadata, "kingdoms": resolutions}, f, ensure_ascii=False, indent=2)

    print(f"\nWrote {out_path} ({os.path.getsize(out_path) / 1024:.1f} KB)")
    print(json.dumps(metadata, indent=2))
    if phon_failures:
        print("Phonotactic errors:", phon_failures)


if __name__ == "__main__":
    main()

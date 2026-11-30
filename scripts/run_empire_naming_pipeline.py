#!/usr/bin/env python3
"""
scripts/run_empire_naming_pipeline.py (Stages E2-E4)

End-to-end Empire-Tier Tarraconian Naming Pipeline (v2 Architecture).
Outputs data/empire_resolutions_v2.json covering all 47 de jure empires.
"""

import json
import os
import re
import sys
import unicodedata
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
DATA_DIR = os.path.join(ROOT, "data")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from generate_county_areal_morphology import derive_tarraconian_adjective
from resolve_barony_titles import generate_tarraconian_ipa
from tarraconian_phonotactics import check_title_phonotactics


def load_json(rel_path):
    with open(os.path.join(ROOT, rel_path), "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_phonetic_stem(name):
    if not name:
        return ""
    s = unicodedata.normalize("NFD", name)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-zA-Z0-9]+", "", s).lower()


def main():
    print("Loading clean-room empire companion datasets...")
    egeo = load_json("data/empire_geography.json")["empires"]
    eprof = load_json("data/empire_toponymic_profiles.json")["empires"]
    eaudit = load_json("data/empire_anachronicity_audit_master.json")["empires"]

    all_empires = sorted(egeo.keys())
    resolutions = {}
    phon_failures = []

    for ek in all_empires:
        g = egeo[ek]
        p = eprof[ek]
        au = eaudit[ek]

        final_name = au["proposed_name"]
        short_stem = au["short_stem"]
        e_ipa = generate_tarraconian_ipa(final_name)
        e_adj = derive_tarraconian_adjective(short_stem)

        errs = check_title_phonotactics(final_name, key=ek, include_warnings=False)
        if errs:
            phon_failures.append((ek, final_name, errs))

        resolutions[ek] = {
            "empire_key": ek,
            "name": final_name,
            "short_stem": short_stem,
            "e_tarr_direct": final_name,
            "e_tarr_hist": final_name,
            "e_ipa": e_ipa,
            "e_adj": e_adj,
            "imperial_frame": au["imperial_frame"],
            "chancellery_rank_frame": "Imperi",
            "capital_kingdom": g["capital_kingdom"],
            "capital_duchy": g["capital_duchy"],
            "capital_county": g["capital_county"],
            "empire_track": au["proposed_track"],
            "dominant_coinage_culture": p["dominant_coinage_culture"],
            "dominant_substrate_culture": p["dominant_substrate_culture"],
            "dominant_transmission_culture": p["dominant_transmission_culture"],
            "kingdom_count": g["kingdom_count"],
            "duchy_count": g["duchy_count"],
            "county_count": g["county_count"],
            "rationale": au["rationale"],
        }

    # Check adjacent empire collisions
    adj_collisions = 0
    seen = set()
    for ek in all_empires:
        for nb in egeo[ek]["adjacent_empires"]:
            pair = tuple(sorted((ek, nb)))
            if pair in seen:
                continue
            seen.add(pair)
            if normalize_phonetic_stem(resolutions[pair[0]]["name"]) == normalize_phonetic_stem(resolutions[pair[1]]["name"]):
                adj_collisions += 1

    # Check global uniqueness across all 47 empires
    unique_stems = len({normalize_phonetic_stem(r["name"]) for r in resolutions.values()})
    global_dups = len(resolutions) - unique_stems

    track_counts = Counter(r["empire_track"] for r in resolutions.values())
    metadata = {
        "schema_version": "2.0.0",
        "pipeline": "Tarraconian Empire Naming Pipeline v2 (Stages E0-E4)",
        "total_empires": len(resolutions),
        "track_counts": dict(sorted(track_counts.items())),
        "adjacent_empire_collisions_remaining": adj_collisions,
        "global_duplicate_empires_remaining": global_dups,
        "phonotactic_failures_remaining": len(phon_failures),
        "ipa_coverage": f"{sum(1 for r in resolutions.values() if r['e_ipa'])}/{len(resolutions)}",
        "adj_coverage": f"{sum(1 for r in resolutions.values() if r['e_adj'])}/{len(resolutions)}",
    }

    out_path = os.path.join(DATA_DIR, "empire_resolutions_v2.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"metadata": metadata, "empires": resolutions}, f, ensure_ascii=False, indent=2)

    print(f"\nWrote {out_path} ({os.path.getsize(out_path) / 1024:.1f} KB)")
    print(json.dumps(metadata, indent=2))
    if phon_failures:
        print("Phonotactic errors:", phon_failures)


if __name__ == "__main__":
    main()

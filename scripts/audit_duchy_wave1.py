#!/usr/bin/env python3
"""
scripts/audit_duchy_wave1.py

Audits all 104 Wave D1 duchies (slug_match_class == 'noncapital_county') strictly
from clean upstream v2 duchy companion datasets:
  - data/duchy_toponymic_profiles.json
  - data/duchy_geography.json
  - data/duchy_areal_candidate_pools.json

Outputs: data/duchy_wave1_constituent_audit.json
"""

import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")

PRE867_COUNTY_TRACKS = {"Track_C_Choronym", "Track_C_Sino", "Track_C_Anchor"}

# Curated overrides where eponymous constituent county carries a canonical pre-867 seat
ANCHOR_OVERRIDES = {
    "d_SUM_palembang": "Eponymous constituent county c_SUM_palembang carries pre-867 Srivijaya capital Schrîvidschaya (683 CE).",
}


def load_json(rel_path):
    with open(os.path.join(ROOT, rel_path), "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    dp = load_json("data/duchy_toponymic_profiles.json")["duchies"]
    dg = load_json("data/duchy_geography.json")["duchies"]
    dpools = load_json("data/duchy_areal_candidate_pools.json")["duchies"]

    wave1_keys = sorted(dk for dk, r in dp.items() if r["slug_match_class"] == "noncapital_county")
    records = {}
    bucket_counts = Counter()
    track_counts = Counter()

    for dk in wave1_keys:
        r = dp[dk]
        g = dg[dk]
        has_b = r["has_duchy_capital_building"]
        mc = r["matched_constituent_county"]
        cap = r["capital_county_profile"]
        mc_key = mc["county_key"]
        cap_key = cap["county_key"]

        mc_pre867 = bool(mc["capital_is_historical_867"] or mc["county_track"] in PRE867_COUNTY_TRACKS)
        cap_pre867 = bool(cap["capital_is_historical_867"] or cap["county_track"] in PRE867_COUNTY_TRACKS)

        if dk in ANCHOR_OVERRIDES:
            bucket = "4a_curated_pre867_eponymous_override"
            rec_track = "Track_D_Anchor"
            rec_county = mc_key
            rec_name = mc["v2_name"]
            rationale = ANCHOR_OVERRIDES[dk]
        elif not has_b:
            bucket = "1_no_bldg_eponymous_seat"
            rec_track = "Track_D_Anchor"
            rec_county = mc_key
            rec_name = mc["v2_name"]
            rationale = (
                f"No duchy_capital_building present (capital {cap_key} was a barony-count heuristic); "
                f"anchor duchy to its eponymous constituent county {mc_key} ({mc['v2_name']})."
            )
        elif mc_pre867 and not cap_pre867:
            bucket = "2_bldg_but_pre867_eponymous"
            rec_track = "Track_D_Anchor"
            rec_county = mc_key
            rec_name = mc["v2_name"]
            rationale = (
                f"Eponymous constituent county {mc_key} ({mc['v2_name']}) is pre-867 anchored while "
                f"building county {cap_key} ({cap['v2_name']}) is post-867; anchor to {mc_key}."
            )
        elif mc_pre867 and cap_pre867:
            bucket = "3_bldg_both_pre867"
            rec_track = "Track_D_Anchor"
            rec_county = mc_key
            rec_name = mc["v2_name"]
            rationale = (
                f"Both capital {cap_key} ({cap['v2_name']}) and eponymous constituent county {mc_key} "
                f"({mc['v2_name']}) are pre-867 anchored; preserve eponymous duchy seat {mc['v2_name']}."
            )
        elif not mc_pre867 and cap_pre867:
            bucket = "4_bldg_pre867_cap_vs_post867_eponymous"
            rec_track = "Track_D_Cap"
            rec_county = cap_key
            rec_name = cap["v2_name"]
            rationale = (
                f"Duchy capital building county {cap_key} ({cap['v2_name']}) is pre-867 anchored while "
                f"eponymous county {mc_key} is post-867; promote pre-867 capital {cap['v2_name']}."
            )
        else:
            bucket = "5_bldg_both_post867"
            rec_track = "Track_D_Cap"
            rec_county = cap_key
            rec_name = cap["v2_name"]
            rationale = (
                f"Both capital building county {cap_key} ({cap['v2_name']}) and constituent county {mc_key} "
                f"are post-867; follow the 1194 duchy capital building seat {cap['v2_name']}."
            )

        bucket_counts[bucket] += 1
        track_counts[rec_track] += 1

        records[dk] = {
            "duchy": dk,
            "kingdom": r["hierarchy"]["kingdom"],
            "empire": r["hierarchy"]["empire"],
            "bucket": bucket,
            "recommended_track": rec_track,
            "recommended_county_key": rec_county,
            "recommended_name_preview": rec_name,
            "rationale": rationale,
            "has_duchy_capital_building": has_b,
            "is_imperial_frontier_duchy": g["is_imperial_frontier_duchy"],
            "capital_county": {
                "county_key": cap_key,
                "v2_name": cap["v2_name"],
                "county_track": cap["county_track"],
                "pre867_anchored": cap_pre867,
            },
            "matched_constituent_county": {
                "county_key": mc_key,
                "v2_name": mc["v2_name"],
                "county_track": mc["county_track"],
                "pre867_anchored": mc_pre867,
            },
            "top_areal_candidates": [
                {"stem": c["localisation_stem"], "category": c["category"], "score": c["duchy_areal_score"]}
                for c in dpools[dk]["candidates"][:3]
            ],
        }

    out = {
        "metadata": {
            "schema_version": "1.0.0",
            "wave": "Wave D1 (noncapital_county duchy matches)",
            "total_wave_d1_duchies": len(records),
            "bucket_counts": dict(sorted(bucket_counts.items())),
            "recommended_track_counts": dict(sorted(track_counts.items())),
        },
        "duchies": records,
    }

    out_path = os.path.join(DATA_DIR, "duchy_wave1_constituent_audit.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"Wrote {out_path} ({os.path.getsize(out_path)/1024:.1f} KB)")
    print(json.dumps(out["metadata"], indent=2))


if __name__ == "__main__":
    main()

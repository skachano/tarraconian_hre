#!/usr/bin/env python3
"""
scripts/audit_county_wave1.py

Audits all 143 Wave 1 counties (slug_match_class == 'noncapital_barony') strictly
from clean upstream companion datasets:
  - data/county_toponymic_profiles.json
  - data/county_geography.json
  - data/county_areal_candidate_pools.json
  - data/county_collision_graph.json
  - data/anachronicity_audit/*.json

Outputs: data/county_wave1_subbarony_audit.json
"""

import glob
import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")

HIST_ANCHOR_TRACKS = {
    "Track_B_historical_names",
    "Track_S_post867_historical_anchor",
}


def load_json(rel_path):
    with open(os.path.join(ROOT, rel_path), "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    prof = load_json("data/county_toponymic_profiles.json")["counties"]
    geo = load_json("data/county_geography.json")["counties"]
    pools = load_json("data/county_areal_candidate_pools.json")["counties"]
    coll = load_json("data/county_collision_graph.json")

    b_audit = {}
    for p in sorted(glob.glob(os.path.join(DATA_DIR, "anachronicity_audit", "barony_audit_e_*.json"))):
        with open(p, "r", encoding="utf-8") as f:
            b_audit.update(json.load(f)["baronies"])

    # Index naive-capital-collision counties for diagnostic flagging
    colliding_counties = set()
    for rec in coll["adjacent_exact_collisions"] + coll["adjacent_phonetic_stem_collisions"]:
        colliding_counties.add(rec["county_a"]["county"])
        colliding_counties.add(rec["county_b"]["county"])
    for grp in coll["intra_duchy_collisions"]:
        for m in grp["members"]:
            colliding_counties.add(m["county"])

    wave1_keys = sorted(ck for ck, r in prof.items() if r["slug_match_class"] == "noncapital_barony")
    records = {}
    bucket_counts = Counter()
    track_counts = Counter()

    for ck in wave1_keys:
        r = prof[ck]
        g = geo[ck]
        ms = r["matched_sub_barony"]
        cap = r["capital_profile"]
        sub_key = ms["barony_key"]
        cap_key = r["capital_barony"]
        sub_a = b_audit.get(sub_key, {})
        cap_a = b_audit.get(cap_key, {})

        sub_occ = bool(ms["is_occupied"])
        sub_867 = bool(ms["is_historical_867"])
        cap_867 = bool(cap["is_historical_867"])
        sub_nat = bool(sub_a.get("natural_proper_name", {}).get("is_natural_name"))
        sub_has_hist_anchor = (ms.get("v2_track") in HIST_ANCHOR_TRACKS)
        cap_has_hist_anchor = (cap.get("pipeline_track") in HIST_ANCHOR_TRACKS)

        if not sub_occ:
            if sub_867:
                bucket = "4a_unoccupied_pre867_regional_sub"
                rec_track = "Track_C_Choronym"
                rec_source = f"unoccupied_pre867_sub_audit:{sub_key}"
                rec_name_preview = sub_a.get("vanilla_ck3_name") or ck[2:]
                rationale = (
                    f"Matched sub-barony {sub_key} is unoccupied in 1194 but attested pre-867 "
                    f"({sub_a.get('first_mention_year')}); route to Track_C_Choronym to preserve "
                    f"pre-867 regional name instead of post-867 capital {cap_key} ({cap['v2_name']})."
                )
            else:
                bucket = "4b_unoccupied_post867_sub"
                rec_track = "Track_C_Cap"
                rec_source = f"capital_barony_v2:{cap_key}"
                rec_name_preview = cap["v2_name"]
                rationale = (
                    f"Matched sub-barony {sub_key} is both unoccupied in 1194 and post-867 "
                    f"({sub_a.get('anachronism_type')}); inherit occupied capital {cap_key} ({cap['v2_name']})."
                )
        elif sub_867 and not cap_867:
            bucket = "1_pre867_sub_vs_post867_cap"
            rec_track = "Track_C_Anchor"
            rec_source = f"sub_barony_v2:{sub_key}"
            rec_name_preview = ms["v2_name"]
            rationale = (
                f"Matched sub-barony {sub_key} ({ms['v2_name']}) is occupied and attested pre-867 "
                f"({ms['first_mention_year']}), outranking post-867 capital {cap_key} ({cap['v2_name']})."
            )
        elif sub_867 and cap_867:
            bucket = "2_both_pre867_attested"
            rec_track = "Track_C_Anchor"
            rec_source = f"sub_barony_v2:{sub_key}"
            rec_name_preview = ms["v2_name"]
            rationale = (
                f"Both capital {cap_key} ({cap['first_mention_year']}) and eponymous sub-barony "
                f"{sub_key} ({ms['first_mention_year']}) are pre-867 attested; anchor county to "
                f"its eponymous pre-867 seat {ms['v2_name']}."
            )
        elif not sub_867 and cap_867:
            bucket = "3a_post867_sub_vs_pre867_cap"
            rec_track = "Track_C_Cap"
            rec_source = f"capital_barony_v2:{cap_key}"
            rec_name_preview = cap["v2_name"]
            rationale = (
                f"County key matches post-867 anachronistic sub-barony {sub_key} "
                f"({sub_a.get('anachronism_type')}), while capital {cap_key} ({cap['v2_name']}) "
                f"is attested pre-867 ({cap['first_mention_year']}); promote pre-867 capital."
            )
        else:
            # Both post-867
            if sub_has_hist_anchor and not cap_has_hist_anchor:
                bucket = "3b1_both_post867_sub_has_hist_anchor"
                rec_track = "Track_C_Anchor"
                rec_source = f"sub_barony_v2:{sub_key}"
                rec_name_preview = ms["v2_name"]
                rationale = (
                    f"Both seats are post-867, but sub-barony {sub_key} restored a pre-867 historical "
                    f"predecessor ({ms['v2_name']}, {ms['v2_track']}) while capital {cap_key} did not."
                )
            else:
                bucket = "3b2_both_post867_default_cap"
                rec_track = "Track_C_Cap"
                rec_source = f"capital_barony_v2:{cap_key}"
                rec_name_preview = cap["v2_name"]
                rationale = (
                    f"Both capital {cap_key} ({cap['v2_name']}) and sub-barony {sub_key} ({ms['v2_name']}) "
                    f"are post-867; default to capital barony v2 (with Stage C4 areal fallback if colliding)."
                )

        bucket_counts[bucket] += 1
        track_counts[rec_track] += 1

        records[ck] = {
            "county": ck,
            "empire": r["hierarchy"]["empire"],
            "duchy": r["hierarchy"]["duchy"],
            "bucket": bucket,
            "recommended_track": rec_track,
            "recommended_source": rec_source,
            "recommended_name_preview": rec_name_preview,
            "rationale": rationale,
            "in_naive_capital_collision": ck in colliding_counties,
            "is_duchy_capital_county": g["is_duchy_capital_county"],
            "capital": {
                "barony_key": cap_key,
                "v2_name": cap["v2_name"],
                "v2_track": cap["pipeline_track"],
                "is_historical_867": cap_867,
                "first_mention_year": cap["first_mention_year"],
                "anachronism_type": cap_a.get("anachronism_type"),
            },
            "matched_sub_barony": {
                "barony_key": sub_key,
                "is_occupied": sub_occ,
                "v2_name": ms["v2_name"],
                "v2_track": ms["v2_track"],
                "is_historical_867": sub_867,
                "first_mention_year": ms["first_mention_year"],
                "is_natural_name": sub_nat,
                "anachronism_type": sub_a.get("anachronism_type"),
            },
            "top_areal_candidates": [
                {"stem": c["localisation_stem"], "category": c["category"], "score": c["areal_score"]}
                for c in pools[ck]["candidates"][:3]
            ],
        }

    out = {
        "metadata": {
            "schema_version": "1.0.0",
            "wave": "Wave 1 (noncapital_barony slug matches)",
            "total_wave1_counties": len(records),
            "bucket_counts": dict(sorted(bucket_counts.items())),
            "recommended_track_counts": dict(sorted(track_counts.items())),
            "counties_in_naive_capital_collision": sum(1 for v in records.values() if v["in_naive_capital_collision"]),
        },
        "counties": records,
    }

    out_path = os.path.join(DATA_DIR, "county_wave1_subbarony_audit.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"Wrote {out_path} ({os.path.getsize(out_path)/1024:.1f} KB)")
    print(json.dumps(out["metadata"], indent=2))


if __name__ == "__main__":
    main()
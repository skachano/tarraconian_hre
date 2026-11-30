#!/usr/bin/env python3
"""
scripts/generate_empire_companion_datasets.py (Stage E0)

Generates the four automated global empire-tier companion datasets strictly from
clean upstream v2 kingdom, duchy, and topology sources:
  1. data/empire_geography.json
  2. data/empire_toponymic_profiles.json
  3. data/empire_areal_candidate_pools.json
  4. data/empire_collision_graph.json
"""

import json
import os
import re
import unicodedata
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_json(rel_path):
    with open(os.path.join(ROOT, rel_path), "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(rel_path, obj):
    out_path = os.path.join(ROOT, rel_path)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    return out_path


def normalize_phonetic_stem(name):
    if not name:
        return ""
    s = unicodedata.normalize("NFD", name)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-zA-Z0-9]+", "", s).lower()


def main():
    print("Loading clean upstream kingdom v2 & topology datasets...")
    kv2 = load_json("data/kingdom_resolutions_v2.json")["kingdoms"]
    kgeo = load_json("data/kingdom_geography.json")["kingdoms"]
    kprof = load_json("data/kingdom_toponymic_profiles.json")["kingdoms"]
    kpools = load_json("data/kingdom_areal_candidate_pools.json")["kingdoms"]
    adj_e = load_json("data/ck3_adjacencies.json")["empires"]

    e_kingdoms = defaultdict(list)
    for kk, r in kv2.items():
        e_kingdoms[r["hierarchy"]["empire"]].append(kk)

    all_empires = sorted(e_kingdoms.keys())

    e_adj_map = defaultdict(set)
    for e1, e2 in adj_e:
        if e1 in e_kingdoms and e2 in e_kingdoms:
            e_adj_map[e1].add(e2)
            e_adj_map[e2].add(e1)

    e_capital_kingdom = {}
    for ek in all_empires:
        kks = sorted(e_kingdoms[ek])
        cap_k = sorted(
            kks,
            key=lambda k: (-kgeo[k]["occupied_barony_count"], -kgeo[k]["county_count"], k),
        )[0]
        e_capital_kingdom[ek] = cap_k

    # 1. empire_geography.json
    print("Building data/empire_geography.json...")
    emp_geo = {}
    for ek in all_empires:
        kks = sorted(e_kingdoms[ek])
        total_area = 0.0
        wx, wy = 0.0, 0.0
        duchy_cnt = 0
        county_cnt = 0
        barony_cnt = 0
        occ_cnt = 0
        sea_coast = False
        roman = False
        minx, miny = float("inf"), float("inf")
        maxx, maxy = float("-inf"), float("-inf")

        for kk in kks:
            kg = kgeo[kk]
            area = kg.get("total_area_sq_px", 0.0) or 1.0
            total_area += kg.get("total_area_sq_px", 0.0)
            cx, cy = kg["centroid"]
            wx += cx * area
            wy += cy * area
            duchy_cnt += kg["duchy_count"]
            county_cnt += kg["county_count"]
            barony_cnt += kg["barony_count"]
            occ_cnt += kg["occupied_barony_count"]
            sea_coast = sea_coast or kg["has_sea_coast"]
            roman = roman or kg["in_roman_empire"]
            bminx, bminy, bmaxx, bmaxy = kg["bbox"]
            minx, miny = min(minx, bminx), min(miny, bminy)
            maxx, maxy = max(maxx, bmaxx), max(maxy, bmaxy)

        denom = total_area if total_area > 0 else len(kks)
        emp_geo[ek] = {
            "empire_key": ek,
            "kingdom_count": len(kks),
            "duchy_count": duchy_cnt,
            "county_count": county_cnt,
            "barony_count": barony_cnt,
            "occupied_barony_count": occ_cnt,
            "is_single_kingdom_empire": len(kks) == 1,
            "kingdoms": kks,
            "capital_kingdom": e_capital_kingdom[ek],
            "capital_duchy": kgeo[e_capital_kingdom[ek]]["capital_duchy"],
            "capital_county": kgeo[e_capital_kingdom[ek]]["capital_county"],
            "centroid": [round(wx / denom, 4), round(wy / denom, 4)],
            "bbox": [round(minx, 4), round(miny, 4), round(maxx, 4), round(maxy, 4)],
            "total_area_sq_px": round(total_area, 2),
            "has_sea_coast": sea_coast,
            "in_roman_empire": roman,
            "is_isolated_island": len(e_adj_map[ek]) == 0,
            "adjacent_empires": sorted(e_adj_map[ek]),
        }

    geo_summary = {
        "schema_version": "1.0.0",
        "sources": [
            "data/kingdom_resolutions_v2.json",
            "data/kingdom_geography.json",
            "data/ck3_adjacencies.json",
        ],
        "total_empires": len(all_empires),
        "single_kingdom_empires": sum(1 for r in emp_geo.values() if r["is_single_kingdom_empire"]),
        "sea_coast_empires": sum(1 for r in emp_geo.values() if r["has_sea_coast"]),
        "isolated_island_empires": sum(1 for r in emp_geo.values() if r["is_isolated_island"]),
        "total_adjacent_empire_pairs": sum(len(r["adjacent_empires"]) for r in emp_geo.values()) // 2,
    }
    save_json("data/empire_geography.json", {"summary": geo_summary, "empires": emp_geo})

    # 2. empire_toponymic_profiles.json
    print("Building data/empire_toponymic_profiles.json...")
    emp_prof = {}
    for ek in all_empires:
        kks = sorted(e_kingdoms[ek])
        cap_k = e_capital_kingdom[ek]
        coinage_ctr = Counter()
        sub_ctr = Counter()
        trans_ctr = Counter()
        track_ctr = Counter()
        for kk in kks:
            kr = kv2[kk]
            w = max(1, kgeo[kk]["county_count"])
            if kr.get("dominant_coinage_culture"):
                coinage_ctr[kr["dominant_coinage_culture"]] += w
            if kr.get("dominant_substrate_culture"):
                sub_ctr[kr["dominant_substrate_culture"]] += w
            if kr.get("dominant_transmission_culture"):
                trans_ctr[kr["dominant_transmission_culture"]] += w
            track_ctr[kr["kingdom_track"]] += 1

        emp_prof[ek] = {
            "empire_key": ek,
            "capital_kingdom": cap_k,
            "capital_kingdom_v2_name": kv2[cap_k]["name"],
            "chancellery_rank_frame": "Imperi",
            "dominant_coinage_culture": coinage_ctr.most_common(1)[0][0] if coinage_ctr else "",
            "dominant_substrate_culture": sub_ctr.most_common(1)[0][0] if sub_ctr else "",
            "dominant_transmission_culture": trans_ctr.most_common(1)[0][0] if trans_ctr else "",
            "kingdom_track_counts": dict(sorted(track_ctr.items())),
            "constituent_kingdoms_v2": [
                {
                    "kingdom_key": kk,
                    "name": kv2[kk]["name"],
                    "k_ipa": kv2[kk]["k_ipa"],
                    "k_adj": kv2[kk]["k_adj"],
                    "kingdom_track": kv2[kk]["kingdom_track"],
                    "county_count": kgeo[kk]["county_count"],
                    "is_capital_kingdom": kk == cap_k,
                }
                for kk in kks
            ],
        }

    prof_summary = {
        "schema_version": "1.0.0",
        "sources": [
            "data/kingdom_resolutions_v2.json",
            "data/kingdom_geography.json",
            "data/kingdom_toponymic_profiles.json",
        ],
        "total_empires": len(all_empires),
    }
    save_json("data/empire_toponymic_profiles.json", {"summary": prof_summary, "empires": emp_prof})

    # 3. empire_areal_candidate_pools.json
    print("Building data/empire_areal_candidate_pools.json...")
    cat_weights = {"choronym": 5.5, "tribe": 4.2, "hydronym": 2.5, "oronym": 2.0, "topographic_feature": 1.5}
    emp_pools = {}
    with_cands = 0
    total_dedup = 0
    for ek in all_empires:
        agg = {}
        for kk in sorted(e_kingdoms[ek]):
            for cand in kpools.get(kk, {}).get("candidates", []):
                key = (cand["name"].lower(), cand["category"])
                if key not in agg:
                    agg[key] = {"name": cand["name"], "category": cand["category"], "kingdoms": set(), "county_support": 0}
                agg[key]["kingdoms"].add(kk)
                agg[key]["county_support"] += cand.get("county_support", 1)
        ranked = [
            {
                "name": e["name"],
                "category": e["category"],
                "score": round(cat_weights.get(e["category"], 1.0) + len(e["kingdoms"]) * 3.0 + e["county_support"] * 0.3, 2),
                "kingdom_count": len(e["kingdoms"]),
                "county_support": e["county_support"],
            }
            for e in agg.values()
        ]
        ranked.sort(key=lambda x: (-x["score"], -x["kingdom_count"], x["name"]))
        if ranked:
            with_cands += 1
        total_dedup += len(ranked)
        emp_pools[ek] = {"empire_key": ek, "candidate_count": len(ranked), "candidates": ranked[:30]}

    pool_summary = {
        "schema_version": "1.0.0",
        "sources": ["data/kingdom_areal_candidate_pools.json", "data/empire_geography.json"],
        "total_empires": len(all_empires),
        "empires_with_areal_candidates": with_cands,
        "total_deduplicated_candidates": total_dedup,
    }
    save_json("data/empire_areal_candidate_pools.json", {"summary": pool_summary, "empires": emp_pools})

    # 4. empire_collision_graph.json
    print("Building data/empire_collision_graph.json...")
    naive = {ek: kv2[e_capital_kingdom[ek]]["name"] for ek in all_empires}
    adj_colls = []
    seen = set()
    for ek in all_empires:
        for nb in sorted(e_adj_map[ek]):
            pair = tuple(sorted((ek, nb)))
            if pair in seen:
                continue
            seen.add(pair)
            if normalize_phonetic_stem(naive[pair[0]]) == normalize_phonetic_stem(naive[pair[1]]):
                adj_colls.append({"empire_a": pair[0], "empire_b": pair[1], "naive_name": naive[pair[0]]})

    coll_summary = {
        "schema_version": "1.0.0",
        "total_empires": len(all_empires),
        "adjacent_empire_collisions": len(adj_colls),
    }
    save_json("data/empire_collision_graph.json", {"summary": coll_summary, "adjacent_collisions": adj_colls})

    print("Stage E0 complete:", json.dumps(geo_summary, indent=2))


if __name__ == "__main__":
    main()

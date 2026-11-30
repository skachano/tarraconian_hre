#!/usr/bin/env python3
"""
scripts/generate_kingdom_companion_datasets.py

Generates the four automated global kingdom-tier companion datasets strictly from
clean upstream v2 duchy, county, and topology sources (zero reads from legacy
kingdom Tarraconian resolutions or corrupted save files):

1. data/kingdom_geography.json
2. data/kingdom_toponymic_profiles.json
3. data/kingdom_areal_candidate_pools.json
4. data/kingdom_collision_graph.json
"""

import json
import math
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


def direction_8wind(dx, dy):
    """Map (dx, dy) where +x=East, +y=North to 8-wind compass direction."""
    if abs(dx) < 1e-6 and abs(dy) < 1e-6:
        return "C", 0.0
    angle = (math.degrees(math.atan2(dx, dy)) + 360.0) % 360.0
    dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    idx = int(((angle + 22.5) % 360.0) // 45.0)
    return dirs[idx], round(angle, 1)


def norm_slug(key):
    s = key[2:] if len(key) > 2 and key[1] == "_" else key
    raw = s.lower()
    s2 = re.sub(r"^(?:[A-Z]{2,5}_)+", "", s)
    s3 = re.sub(r"^(?:[A-Z][a-zA-Z0-9]{1,8}_)+", "", s2)
    return raw, s2.lower(), s3.lower()


def normalize_phonetic_stem(name):
    if not name:
        return ""
    s = unicodedata.normalize("NFD", name)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-zA-Z0-9]+", "", s).lower()


def main():
    print("Loading clean upstream duchy v2, county v2 & topology datasets...")
    dv2 = load_json("data/duchy_resolutions_v2.json")["duchies"]
    dgeo = load_json("data/duchy_geography.json")["duchies"]
    dprof = load_json("data/duchy_toponymic_profiles.json")["duchies"]
    dpools = load_json("data/duchy_areal_candidate_pools.json")["duchies"]
    cv2 = load_json("data/county_resolutions_v2.json")["counties"]
    cgeo = load_json("data/county_geography.json")["counties"]
    adj_k = load_json("data/ck3_adjacencies.json")["kingdoms"]

    # Group duchies and counties by kingdom
    k_duchies = defaultdict(list)
    k_counties = defaultdict(list)
    k_hierarchy = {}
    empire_kingdoms = defaultdict(list)

    for dk, r in dv2.items():
        h = r["hierarchy"]
        kk = h["kingdom"]
        k_duchies[kk].append(dk)
        k_hierarchy[kk] = {"kingdom": kk, "empire": h["empire"]}

    for ck, r in cv2.items():
        kk = r["hierarchy"]["kingdom"]
        k_counties[kk].append(ck)

    all_kingdoms = sorted(k_duchies.keys())
    for kk in all_kingdoms:
        empire_kingdoms[k_hierarchy[kk]["empire"]].append(kk)

    # Kingdom adjacency map
    k_adj_map = defaultdict(set)
    for k1, k2 in adj_k:
        if k1 in k_duchies and k2 in k_duchies:
            k_adj_map[k1].add(k2)
            k_adj_map[k2].add(k1)

    # Determine capital duchy & capital county per kingdom
    # Priority: duchy matching kingdom slug if present, else highest county/barony count with duchy capital building
    k_capital_duchy = {}
    k_capital_county = {}
    for kk in all_kingdoms:
        dks = sorted(k_duchies[kk])
        k_slug = norm_slug(kk)[2]
        slug_match_d = [d for d in dks if norm_slug(d)[2] == k_slug]
        if slug_match_d:
            cap_d = slug_match_d[0]
        else:
            cap_d = sorted(
                dks,
                key=lambda d: (
                    -int(dgeo[d]["has_duchy_capital_building"]),
                    -dgeo[d]["occupied_barony_count"],
                    -dgeo[d]["county_count"],
                    d,
                ),
            )[0]
        k_capital_duchy[kk] = cap_d
        k_capital_county[kk] = dgeo[cap_d]["capital_county"]

    # =========================================================================
    # 1. data/kingdom_geography.json
    # =========================================================================
    print("Building data/kingdom_geography.json...")
    kingdom_geo_records = {}

    for kk in all_kingdoms:
        dks = sorted(k_duchies[kk])
        cks = sorted(k_counties[kk])
        h = k_hierarchy[kk]

        total_area = 0.0
        wx = 0.0
        wy = 0.0
        total_baronies = 0
        occ_baronies = 0
        sea_coast = False
        roman = False
        frontier = False
        has_eccl = False
        minx, miny = float("inf"), float("inf")
        maxx, maxy = float("-inf"), float("-inf")
        terrain_counts = Counter()
        climate_counts = Counter()

        for dk in dks:
            dg = dgeo[dk]
            area = dg.get("area_px", 0.0) or 1.0
            total_area += dg.get("area_px", 0.0)
            cx, cy = dg["centroid"]
            wx += cx * area
            wy += cy * area
            total_baronies += dg["barony_count"]
            occ_baronies += dg["occupied_barony_count"]
            sea_coast = sea_coast or dg["is_sea_coast"]
            roman = roman or dg["is_in_roman_empire"]
            frontier = frontier or dg["is_imperial_frontier_duchy"]
            has_eccl = has_eccl or dg.get("has_ecclesiastical_center", False)
            bminx, bminy, bmaxx, bmaxy = dg["bbox"]
            minx = min(minx, bminx)
            miny = min(miny, bminy)
            maxx = max(maxx, bmaxx)
            maxy = max(maxy, bmaxy)
            for t, cnt in dg.get("terrain_counts", {}).items():
                terrain_counts[t] += cnt
            for cl, cnt in dg.get("climate_counts", {}).items():
                climate_counts[cl] += cnt

        denom = total_area if total_area > 0 else len(dks)
        k_centroid = [round(wx / denom, 4), round(wy / denom, 4)]

        # Intra-empire centroid for 8-wind direction
        ek = h["empire"]
        edks = [d for ek_k in empire_kingdoms[ek] for d in k_duchies[ek_k]]
        ex = sum(dgeo[d]["centroid"][0] for d in edks) / max(1, len(edks))
        ey = sum(dgeo[d]["centroid"][1] for d in edks) / max(1, len(edks))
        dir8, angle = direction_8wind(k_centroid[0] - ex, k_centroid[1] - ey)

        kingdom_geo_records[kk] = {
            "kingdom_key": kk,
            "hierarchy": h,
            "duchy_count": len(dks),
            "county_count": len(cks),
            "barony_count": total_baronies,
            "occupied_barony_count": occ_baronies,
            "is_single_duchy_kingdom": len(dks) == 1,
            "duchies": dks,
            "capital_duchy": k_capital_duchy[kk],
            "capital_county": k_capital_county[kk],
            "centroid": k_centroid,
            "bbox": [round(minx, 4), round(miny, 4), round(maxx, 4), round(maxy, 4)],
            "total_area_sq_px": round(total_area, 2),
            "has_sea_coast": sea_coast,
            "in_roman_empire": roman,
            "is_imperial_frontier": frontier,
            "in_germany_hegemony": ek == "e_germany",
            "has_ecclesiastical_center": has_eccl,
            "is_isolated_island": len(k_adj_map[kk]) == 0,
            "adjacent_kingdoms": sorted(k_adj_map[kk]),
            "intra_empire_direction_8wind": dir8,
            "intra_empire_angle_deg": angle,
            "terrain_counts": dict(sorted(terrain_counts.items())),
            "climate_counts": dict(sorted(climate_counts.items())),
        }

    geo_summary = {
        "schema_version": "1.0.0",
        "sources": [
            "data/duchy_resolutions_v2.json",
            "data/duchy_geography.json",
            "data/county_resolutions_v2.json",
            "data/ck3_adjacencies.json",
        ],
        "total_kingdoms": len(all_kingdoms),
        "single_duchy_kingdoms": sum(1 for r in kingdom_geo_records.values() if r["is_single_duchy_kingdom"]),
        "sea_coast_kingdoms": sum(1 for r in kingdom_geo_records.values() if r["has_sea_coast"]),
        "germany_hegemony_kingdoms": sum(1 for r in kingdom_geo_records.values() if r["in_germany_hegemony"]),
        "isolated_island_kingdoms": sum(1 for r in kingdom_geo_records.values() if r["is_isolated_island"]),
        "total_adjacent_kingdom_pairs": sum(len(r["adjacent_kingdoms"]) for r in kingdom_geo_records.values()) // 2,
    }
    save_json("data/kingdom_geography.json", {"summary": geo_summary, "kingdoms": kingdom_geo_records})

    # =========================================================================
    # 2. data/kingdom_toponymic_profiles.json
    # =========================================================================
    print("Building data/kingdom_toponymic_profiles.json...")
    kingdom_prof_records = {}
    slug_class_counts = Counter()
    rank_frame_counts = Counter()

    for kk in all_kingdoms:
        dks = sorted(k_duchies[kk])
        cks = sorted(k_counties[kk])
        cap_d = k_capital_duchy[kk]
        cap_c = k_capital_county[kk]
        k_raw, k_strip, k_clean = norm_slug(kk)

        coinage_ctr = Counter()
        sub_ctr = Counter()
        trans_ctr = Counter()
        track_ctr = Counter()
        frame_ctr = Counter()

        for dk in dks:
            dr = dv2[dk]
            w = max(1, dgeo[dk]["county_count"])
            if dr.get("dominant_coinage_culture"):
                coinage_ctr[dr["dominant_coinage_culture"]] += w
            if dr.get("dominant_substrate_culture"):
                sub_ctr[dr["dominant_substrate_culture"]] += w
            if dr.get("dominant_transmission_culture"):
                trans_ctr[dr["dominant_transmission_culture"]] += w
            track_ctr[dr["duchy_track"]] += 1
            frame_ctr[dr["chancellery_rank_frame"]] += 1

        # Determine slug match class
        is_dynamic = kk.startswith("x_script_")
        matching_duchy = next((d for d in dks if norm_slug(d)[2] == k_clean), None)
        matching_county = next((c for c in cks if norm_slug(c)[2] == k_clean), None)

        if is_dynamic:
            slug_match_class = "dynamic_x_script"
        elif matching_duchy == cap_d:
            slug_match_class = "exact_capital_duchy"
        elif matching_duchy is not None:
            slug_match_class = "noncapital_duchy"
        elif matching_county is not None:
            slug_match_class = "constituent_county"
        else:
            slug_match_class = "independent_kingdom"

        slug_class_counts[slug_match_class] += 1

        # Chancellery rank frame
        erz = frame_ctr.get("Erzbisdom", 0)
        mar = frame_ctr.get("March", 0)
        if mar > len(dks) / 2:
            rank_frame = "Markgraviât"
        elif erz > len(dks) / 2:
            rank_frame = "Erzprimat"
        else:
            rank_frame = "Könichrîch"
        rank_frame_counts[rank_frame] += 1

        constituent_duchies_v2 = [
            {
                "duchy_key": dk,
                "name": dv2[dk]["name"],
                "d_ipa": dv2[dk]["d_ipa"],
                "d_adj": dv2[dk]["d_adj"],
                "duchy_track": dv2[dk]["duchy_track"],
                "chancellery_rank_frame": dv2[dk]["chancellery_rank_frame"],
                "county_count": dgeo[dk]["county_count"],
                "is_capital_duchy": dk == cap_d,
            }
            for dk in dks
        ]

        kingdom_prof_records[kk] = {
            "kingdom_key": kk,
            "hierarchy": k_hierarchy[kk],
            "slug_tokens": {"raw": k_raw, "stripped_prefix": k_strip, "clean": k_clean},
            "slug_match_class": slug_match_class,
            "matching_duchy": matching_duchy,
            "matching_county": matching_county,
            "capital_duchy": cap_d,
            "capital_duchy_v2_name": dv2[cap_d]["name"],
            "capital_duchy_v2_ipa": dv2[cap_d]["d_ipa"],
            "capital_duchy_v2_adj": dv2[cap_d]["d_adj"],
            "capital_county": cap_c,
            "capital_county_v2_name": cv2[cap_c]["name"],
            "chancellery_rank_frame": rank_frame,
            "dominant_coinage_culture": coinage_ctr.most_common(1)[0][0] if coinage_ctr else "",
            "dominant_substrate_culture": sub_ctr.most_common(1)[0][0] if sub_ctr else "",
            "dominant_transmission_culture": trans_ctr.most_common(1)[0][0] if trans_ctr else "",
            "duchy_track_counts": dict(sorted(track_ctr.items())),
            "duchy_frame_counts": dict(sorted(frame_ctr.items())),
            "constituent_duchies_v2": constituent_duchies_v2,
        }

    prof_summary = {
        "schema_version": "1.0.0",
        "sources": [
            "data/duchy_resolutions_v2.json",
            "data/duchy_geography.json",
            "data/duchy_toponymic_profiles.json",
            "data/county_resolutions_v2.json",
        ],
        "total_kingdoms": len(all_kingdoms),
        "slug_match_class_counts": dict(sorted(slug_class_counts.items())),
        "chancellery_rank_frame_counts": dict(sorted(rank_frame_counts.items())),
    }
    save_json("data/kingdom_toponymic_profiles.json", {"summary": prof_summary, "kingdoms": kingdom_prof_records})

    # =========================================================================
    # 3. data/kingdom_areal_candidate_pools.json
    # =========================================================================
    print("Building data/kingdom_areal_candidate_pools.json...")
    cat_weights = {
        "choronym": 5.0,
        "tribe": 4.2,
        "hydronym": 2.5,
        "oronym": 2.0,
        "topographic_feature": 1.5,
    }
    kingdom_pool_records = {}
    with_candidates = 0
    total_dedup = 0
    top_cat_dist = Counter()

    for kk in all_kingdoms:
        dks = sorted(k_duchies[kk])
        agg = {}
        for dk in dks:
            dp = dpools.get(dk, {})
            for cand in dp.get("candidates", []):
                cname = cand["name"]
                cat = cand.get("category", "choronym")
                key = (cname.lower(), cat)
                if key not in agg:
                    agg[key] = {
                        "name": cname,
                        "category": cat,
                        "duchies": set(),
                        "county_support": 0,
                        "base_score_sum": 0.0,
                    }
                agg[key]["duchies"].add(dk)
                agg[key]["county_support"] += cand.get("county_count", 1)
                agg[key]["base_score_sum"] += cand.get("score", 1.0)

        ranked = []
        for entry in agg.values():
            duchy_cnt = len(entry["duchies"])
            cat_w = cat_weights.get(entry["category"], 1.0)
            score = round(cat_w + duchy_cnt * 2.5 + entry["county_support"] * 0.5, 2)
            ranked.append(
                {
                    "name": entry["name"],
                    "category": entry["category"],
                    "score": score,
                    "duchy_count": duchy_cnt,
                    "county_support": entry["county_support"],
                    "duchies": sorted(entry["duchies"]),
                }
            )
        ranked.sort(key=lambda x: (-x["score"], -x["duchy_count"], x["name"]))
        if ranked:
            with_candidates += 1
            top_cat_dist[ranked[0]["category"]] += 1
        total_dedup += len(ranked)
        kingdom_pool_records[kk] = {
            "kingdom_key": kk,
            "candidate_count": len(ranked),
            "candidates": ranked[:40],
        }

    pool_summary = {
        "schema_version": "1.0.0",
        "sources": [
            "data/duchy_areal_candidate_pools.json",
            "data/kingdom_geography.json",
        ],
        "category_weights": cat_weights,
        "total_kingdoms": len(all_kingdoms),
        "kingdoms_with_areal_candidates": with_candidates,
        "kingdoms_without_ntr_candidates": len(all_kingdoms) - with_candidates,
        "total_deduplicated_candidates": total_dedup,
        "top_ranked_category_distribution": dict(sorted(top_cat_dist.items())),
    }
    save_json("data/kingdom_areal_candidate_pools.json", {"summary": pool_summary, "kingdoms": kingdom_pool_records})

    # =========================================================================
    # 4. data/kingdom_collision_graph.json
    # =========================================================================
    print("Building data/kingdom_collision_graph.json...")
    naive_names = {kk: dv2[k_capital_duchy[kk]]["name"] for kk in all_kingdoms}
    naive_stems = {kk: normalize_phonetic_stem(nm) for kk, nm in naive_names.items()}

    adj_collisions = []
    seen_pairs = set()
    for kk in all_kingdoms:
        for nb in sorted(k_adj_map[kk]):
            pair = tuple(sorted((kk, nb)))
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            if naive_stems[kk] and naive_stems[kk] == naive_stems[nb]:
                adj_collisions.append(
                    {
                        "kingdom_a": pair[0],
                        "kingdom_b": pair[1],
                        "naive_name": naive_names[pair[0]],
                        "stem": naive_stems[pair[0]],
                    }
                )

    intra_empire_groups = []
    for ek, kks in sorted(empire_kingdoms.items()):
        by_stem = defaultdict(list)
        for kk in kks:
            by_stem[naive_stems[kk]].append(kk)
        for stem, group in sorted(by_stem.items()):
            if stem and len(group) > 1:
                intra_empire_groups.append(
                    {
                        "empire": ek,
                        "stem": stem,
                        "kingdoms": sorted(group),
                    }
                )

    coll_summary = {
        "schema_version": "1.0.0",
        "description": "Pre-run diagnostic of naive capital-duchy-inheritance kingdom collisions across adjacent kingdoms and intra-empire peers.",
        "sources": [
            "data/kingdom_geography.json",
            "data/kingdom_toponymic_profiles.json",
            "data/kingdom_areal_candidate_pools.json",
            "data/ck3_adjacencies.json",
        ],
        "adjacent_kingdom_collisions": len(adj_collisions),
        "intra_empire_collision_groups": len(intra_empire_groups),
        "intra_empire_kingdoms_involved": sum(len(g["kingdoms"]) for g in intra_empire_groups),
    }
    save_json(
        "data/kingdom_collision_graph.json",
        {
            "summary": coll_summary,
            "adjacent_collisions": adj_collisions,
            "intra_empire_collision_groups": intra_empire_groups,
        },
    )

    print("\n=== SUMMARY ===")
    for name, s in [
        ("data/kingdom_geography.json", geo_summary),
        ("data/kingdom_toponymic_profiles.json", prof_summary),
        ("data/kingdom_areal_candidate_pools.json", pool_summary),
        ("data/kingdom_collision_graph.json", coll_summary),
    ]:
        sz = os.path.getsize(os.path.join(ROOT, name)) / 1024
        print(f"{name} ({sz:.1f} KB):")
        print(json.dumps(s, indent=2))


if __name__ == "__main__":
    main()

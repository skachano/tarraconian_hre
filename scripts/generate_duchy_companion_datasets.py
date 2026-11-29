#!/usr/bin/env python3
"""
scripts/generate_duchy_companion_datasets.py

Generates the four automated global duchy-tier companion datasets strictly from
clean upstream v2 county & topology sources (zero reads from legacy duchy
Tarraconian resolutions or corrupted save files):

1. data/duchy_geography.json
2. data/duchy_toponymic_profiles.json
3. data/duchy_areal_candidate_pools.json
4. data/duchy_collision_graph.json
"""

import json
import math
import os
import re
import unicodedata
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")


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
    print("Loading clean upstream county v2 & topology datasets...")
    cv2 = load_json("data/county_resolutions_v2.json")["counties"]
    cgeo = load_json("data/county_geography.json")["counties"]
    cprof = load_json("data/county_toponymic_profiles.json")["counties"]
    cpools = load_json("data/county_areal_candidate_pools.json")["counties"]
    adj_d = load_json("data/ck3_adjacencies.json")["duchies"]

    # Group counties by duchy
    d_counties = defaultdict(list)
    d_hierarchy = {}
    kingdom_duchies = defaultdict(list)
    for ck, r in cv2.items():
        h = r["hierarchy"]
        dk = h["duchy"]
        d_counties[dk].append(ck)
        d_hierarchy[dk] = {
            "duchy": dk,
            "kingdom": h["kingdom"],
            "empire": h["empire"],
        }

    all_duchies = sorted(d_counties.keys())
    for dk in all_duchies:
        kingdom_duchies[d_hierarchy[dk]["kingdom"]].append(dk)

    # Build duchy adjacency map
    d_adj_map = defaultdict(set)
    for d1, d2 in adj_d:
        if d1 in d_counties and d2 in d_counties:
            d_adj_map[d1].add(d2)
            d_adj_map[d2].add(d1)

    # Determine capital county per duchy
    d_capital = {}
    d_has_cap_bldg = {}
    for dk in all_duchies:
        cks = sorted(d_counties[dk])
        bldg_cs = [c for c in cks if cgeo[c]["is_duchy_capital_county"]]
        if bldg_cs:
            cap_c = sorted(bldg_cs, key=lambda c: (-cgeo[c]["occupied_barony_count"], c))[0]
            d_has_cap_bldg[dk] = True
        else:
            cap_c = sorted(cks, key=lambda c: (-cgeo[c]["occupied_barony_count"], c))[0]
            d_has_cap_bldg[dk] = False
        d_capital[dk] = cap_c

    # =========================================================================
    # 1. data/duchy_geography.json
    # =========================================================================
    print("Building data/duchy_geography.json...")
    duchy_geo_records = {}

    for dk in all_duchies:
        cks = sorted(d_counties[dk])
        h = d_hierarchy[dk]
        total_area = 0.0
        wx = wy = 0.0
        min_x = min_y = float("inf")
        max_x = max_y = float("-inf")
        is_sea = False
        is_caspian = False
        is_roman = False
        is_frontier = False
        total_baronies = 0
        occ_baronies = 0

        for ck in cks:
            cg = cgeo[ck]
            area = float(cg["area_px"] or 1.0)
            cx, cy = cg["centroid"]
            total_area += area
            wx += cx * area
            wy += cy * area
            bx0, by0, bx1, by1 = cg["bbox"]
            min_x = min(min_x, bx0)
            min_y = min(min_y, by0)
            max_x = max(max_x, bx1)
            max_y = max(max_y, by1)
            if cg["is_sea_coast"]:
                is_sea = True
            if cg["is_caspian_coast"]:
                is_caspian = True
            if cg["is_in_roman_empire"]:
                is_roman = True
            if cg["is_imperial_frontier_county"]:
                is_frontier = True
            total_baronies += cg["barony_count"]
            occ_baronies += cg["occupied_barony_count"]

        centroid = [round(wx / total_area, 1), round(wy / total_area, 1)] if total_area > 0 else [0.0, 0.0]
        bbox = [round(min_x, 1), round(min_y, 1), round(max_x, 1), round(max_y, 1)] if total_area > 0 else [0.0, 0.0, 0.0, 0.0]
        neighbors = sorted(d_adj_map.get(dk, set()))
        coast_type = "sea_coast" if is_sea else ("caspian_coast" if is_caspian else "inland")

        duchy_geo_records[dk] = {
            "duchy": dk,
            "kingdom": h["kingdom"],
            "empire": h["empire"],
            "capital_county": d_capital[dk],
            "has_duchy_capital_building": d_has_cap_bldg[dk],
            "counties": cks,
            "county_count": len(cks),
            "barony_count": total_baronies,
            "occupied_barony_count": occ_baronies,
            "centroid": centroid,
            "area_px": round(total_area, 1),
            "bbox": bbox,
            "is_sea_coast": is_sea,
            "is_caspian_coast": is_caspian,
            "coast_type": coast_type,
            "is_in_roman_empire": is_roman,
            "is_imperial_frontier_duchy": is_frontier,
            "adjacent_duchies_count": len(neighbors),
            "is_isolated_island_duchy": len(neighbors) == 0,
            "adjacent_duchies": neighbors,
        }

    # Kingdom centroids & pairwise duchy bearings
    kingdom_centroids = {}
    for kk, dks in kingdom_duchies.items():
        ka = sum(duchy_geo_records[d]["area_px"] for d in dks)
        if ka > 0:
            kx = sum(duchy_geo_records[d]["centroid"][0] * duchy_geo_records[d]["area_px"] for d in dks) / ka
            ky = sum(duchy_geo_records[d]["centroid"][1] * duchy_geo_records[d]["area_px"] for d in dks) / ka
            kingdom_centroids[kk] = (kx, ky)
        else:
            kingdom_centroids[kk] = (0.0, 0.0)

    for dk, rec in duchy_geo_records.items():
        kcx, kcy = kingdom_centroids[rec["kingdom"]]
        cx, cy = rec["centroid"]
        odx, ody = round(cx - kcx, 1), round(cy - kcy, 1)
        kdir, _ = direction_8wind(odx, ody)
        rec["kingdom_offset"] = [odx, ody]
        rec["kingdom_direction"] = kdir

        bearings = {}
        for nb in rec["adjacent_duchies"]:
            nx, ny = duchy_geo_records[nb]["centroid"]
            ndx, ndy = round(nx - cx, 1), round(ny - cy, 1)
            ndir, nang = direction_8wind(ndx, ndy)
            bearings[nb] = {
                "direction": ndir,
                "bearing_deg": nang,
                "dx": ndx,
                "dy": ndy,
                "dist_px": round(math.hypot(ndx, ndy), 1),
            }
        rec["adjacent_bearings"] = bearings

    duchy_geo_out = {
        "metadata": {
            "schema_version": "1.0.0",
            "sources": [
                "data/county_resolutions_v2.json",
                "data/county_geography.json",
                "data/ck3_adjacencies.json",
            ],
            "total_duchies": len(duchy_geo_records),
            "with_duchy_capital_building": sum(1 for r in duchy_geo_records.values() if r["has_duchy_capital_building"]),
            "single_county_duchies": sum(1 for r in duchy_geo_records.values() if r["county_count"] == 1),
            "sea_coast_duchies": sum(1 for r in duchy_geo_records.values() if r["is_sea_coast"]),
            "imperial_frontier_duchies": sum(1 for r in duchy_geo_records.values() if r["is_imperial_frontier_duchy"]),
            "in_roman_empire_duchies": sum(1 for r in duchy_geo_records.values() if r["is_in_roman_empire"]),
            "isolated_island_duchies": sum(1 for r in duchy_geo_records.values() if r["is_isolated_island_duchy"]),
            "total_adjacent_duchy_pairs": len(adj_d),
        },
        "duchies": duchy_geo_records,
    }
    save_json("data/duchy_geography.json", duchy_geo_out)

    # =========================================================================
    # 2. data/duchy_toponymic_profiles.json
    # =========================================================================
    print("Building data/duchy_toponymic_profiles.json...")
    duchy_profiles = {}
    slug_counts = Counter()
    rank_counts = Counter()

    for dk in all_duchies:
        cks = sorted(d_counties[dk])
        cap_c = d_capital[dk]
        h = d_hierarchy[dk]
        dg = duchy_geo_records[dk]

        matched_sub_c = None
        if dk.startswith("x_"):
            slug_cls = "dynamic_x_script"
        else:
            d_raw, d_s2, d_s3 = norm_slug(dk)
            c_raw, c_s2, c_s3 = norm_slug(cap_c)
            if d_raw == c_raw:
                slug_cls = "exact_capital_county"
            elif (d_s2 and d_s2 == c_s2) or (d_s3 and d_s3 == c_s3) or (d_s3 and d_s3 == c_raw) or (d_raw == c_s3):
                slug_cls = "prefixed_capital_county"
            else:
                for oc in cks:
                    if oc == cap_c:
                        continue
                    oraw, os2, os3 = norm_slug(oc)
                    if d_raw in (oraw, os2, os3) or (d_s2 and d_s2 in (oraw, os2, os3)) or (d_s3 and d_s3 in (oraw, os2, os3)):
                        matched_sub_c = oc
                        break
                slug_cls = "noncapital_county" if matched_sub_c else "independent_duchy"
        slug_counts[slug_cls] += 1

        cap_v2 = cv2[cap_c]
        cap_p = cprof[cap_c]["capital_profile"]

        matched_sub_info = None
        if matched_sub_c:
            mc_v2 = cv2[matched_sub_c]
            mc_p = cprof[matched_sub_c]["capital_profile"]
            matched_sub_info = {
                "county_key": matched_sub_c,
                "v2_name": mc_v2["name"],
                "c_ipa": mc_v2["c_ipa"],
                "c_adj": mc_v2["c_adj"],
                "county_track": mc_v2["county_track"],
                "capital_is_historical_867": mc_p["is_historical_867"],
                "occupied_barony_count": cgeo[matched_sub_c]["occupied_barony_count"],
            }

        coin_c = Counter()
        sub_c = Counter()
        trans_c = Counter()
        track_c = Counter()
        pre867_counties = 0
        eccles_counties = 0
        for ck in cks:
            r = cv2[ck]
            track_c[r["county_track"]] += 1
            if cprof[ck]["capital_profile"]["is_historical_867"] or r["county_track"] in ("Track_C_Choronym", "Track_C_Sino", "Track_C_Anchor"):
                pre867_counties += 1
            if r["is_ecclesiastical_center"]:
                eccles_counties += 1
            if r["coinage_culture"]:
                coin_c[r["coinage_culture"]] += 1
            if r["substrate_culture"]:
                sub_c[r["substrate_culture"]] += 1
            if r["transmission_culture"]:
                trans_c[r["transmission_culture"]] += 1

        # Determine suggested Tarraconian chancellery rank frame
        if dg["is_imperial_frontier_duchy"]:
            rank_frame = "March"
        elif cap_v2["is_ecclesiastical_center"] and cprof[cap_c]["capital_profile"]["holding_type"] == "church":
            rank_frame = "Erzbisdom"
        else:
            rank_frame = "Gubernat"
        rank_counts[rank_frame] += 1

        duchy_profiles[dk] = {
            "duchy": dk,
            "hierarchy": h,
            "capital_county": cap_c,
            "has_duchy_capital_building": d_has_cap_bldg[dk],
            "slug_match_class": slug_cls,
            "matched_constituent_county": matched_sub_info,
            "chancellery_rank_frame": rank_frame,
            "capital_county_profile": {
                "county_key": cap_c,
                "v2_name": cap_v2["name"],
                "c_tarr_direct": cap_v2["c_tarr_direct"],
                "c_tarr_hist": cap_v2["c_tarr_hist"],
                "c_ipa": cap_v2["c_ipa"],
                "c_adj": cap_v2["c_adj"],
                "c_hanzi": cap_v2["c_hanzi"],
                "county_track": cap_v2["county_track"],
                "capital_is_historical_867": cap_p["is_historical_867"],
                "coinage_culture": cap_v2["coinage_culture"],
                "substrate_culture": cap_v2["substrate_culture"],
                "transmission_culture": cap_v2["transmission_culture"],
                "continuity_status": cap_v2["continuity_status"],
            },
            "county_consensus": {
                "county_count": len(cks),
                "pre867_anchored_counties": pre867_counties,
                "ecclesiastical_counties": eccles_counties,
                "dominant_coinage_culture": coin_c.most_common(1)[0][0] if coin_c else None,
                "dominant_substrate_culture": sub_c.most_common(1)[0][0] if sub_c else None,
                "dominant_transmission_culture": trans_c.most_common(1)[0][0] if trans_c else None,
                "county_track_distribution": dict(track_c),
            },
        }

    duchy_prof_out = {
        "metadata": {
            "schema_version": "1.0.0",
            "sources": [
                "data/county_resolutions_v2.json",
                "data/county_geography.json",
                "data/county_toponymic_profiles.json",
            ],
            "total_duchies": len(duchy_profiles),
            "slug_match_class_counts": dict(sorted(slug_counts.items())),
            "chancellery_rank_frame_counts": dict(sorted(rank_counts.items())),
        },
        "duchies": duchy_profiles,
    }
    save_json("data/duchy_toponymic_profiles.json", duchy_prof_out)

    # =========================================================================
    # 3. data/duchy_areal_candidate_pools.json
    # =========================================================================
    print("Building data/duchy_areal_candidate_pools.json...")
    CAT_WEIGHTS = {
        "choronym": 4.5,
        "tribe": 4.0,
        "hydronym": 2.5,
        "oronym": 2.0,
        "topographic_feature": 1.5,
    }
    duchy_areal_pools = {}
    duchies_with_cands = 0
    total_dedup = 0
    top_cat_counts = Counter()

    for dk in all_duchies:
        cks = sorted(d_counties[dk])
        cap_c = d_capital[dk]
        merged = {}

        for ck in cks:
            for cand in cpools[ck]["candidates"]:
                stem = cand["localisation_stem"]
                cat = cand["category"]
                dkey = (normalize_phonetic_stem(stem), cat)
                if dkey not in merged:
                    merged[dkey] = {
                        "localisation_stem": stem,
                        "name": cand["name"],
                        "category": cat,
                        "source_counties": [],
                        "includes_capital_county": False,
                        "total_barony_mentions": 0,
                    }
                e = merged[dkey]
                if ck not in e["source_counties"]:
                    e["source_counties"].append(ck)
                if ck == cap_c:
                    e["includes_capital_county"] = True
                e["total_barony_mentions"] += cand["barony_mention_count"]

        ranked = []
        for e in merged.values():
            n_c = len(e["source_counties"])
            cat_w = CAT_WEIGHTS.get(e["category"], 1.0)
            score = cat_w + 2.0 * (n_c - 1) + 0.35 * min(e["total_barony_mentions"], 10) + (0.75 if e["includes_capital_county"] else 0.0)
            ranked.append({
                "localisation_stem": e["localisation_stem"],
                "name": e["name"],
                "category": e["category"],
                "county_mention_count": n_c,
                "total_barony_mentions": e["total_barony_mentions"],
                "includes_capital_county": e["includes_capital_county"],
                "duchy_areal_score": round(score, 2),
                "source_counties": e["source_counties"],
            })

        ranked.sort(key=lambda x: (-x["duchy_areal_score"], -x["county_mention_count"], x["localisation_stem"]))
        if ranked:
            duchies_with_cands += 1
            total_dedup += len(ranked)
            top_cat_counts[ranked[0]["category"]] += 1

        duchy_areal_pools[dk] = {
            "duchy": dk,
            "total_valid_867_candidates": len(ranked),
            "candidates": ranked[:15],
        }

    duchy_areal_out = {
        "metadata": {
            "schema_version": "1.0.0",
            "sources": ["data/county_areal_candidate_pools.json", "data/duchy_geography.json"],
            "category_weights": CAT_WEIGHTS,
            "cross_county_consensus_boost": 2.0,
            "total_duchies": len(duchy_areal_pools),
            "duchies_with_areal_candidates": duchies_with_cands,
            "duchies_without_ntr_candidates": len(duchy_areal_pools) - duchies_with_cands,
            "total_deduplicated_candidates": total_dedup,
            "top_ranked_category_distribution": dict(sorted(top_cat_counts.items())),
        },
        "duchies": duchy_areal_pools,
    }
    save_json("data/duchy_areal_candidate_pools.json", duchy_areal_out)

    # =========================================================================
    # 4. data/duchy_collision_graph.json
    # =========================================================================
    print("Building data/duchy_collision_graph.json...")

    def duchy_diag(dk):
        dp = duchy_profiles[dk]
        dg = duchy_geo_records[dk]
        return {
            "duchy": dk,
            "kingdom": dg["kingdom"],
            "empire": dg["empire"],
            "capital_county": dg["capital_county"],
            "capital_county_v2_name": dp["capital_county_profile"]["v2_name"],
            "slug_match_class": dp["slug_match_class"],
            "has_duchy_capital_building": dg["has_duchy_capital_building"],
            "county_count": dg["county_count"],
            "is_imperial_frontier_duchy": dg["is_imperial_frontier_duchy"],
            "top_areal_candidates": [
                {"stem": c["localisation_stem"], "category": c["category"], "score": c["duchy_areal_score"]}
                for c in duchy_areal_pools[dk]["candidates"][:3]
            ],
        }

    adj_collisions = []
    seen_pairs = set()
    for d1, d2 in adj_d:
        if d1 not in duchy_profiles or d2 not in duchy_profiles:
            continue
        pair = tuple(sorted((d1, d2)))
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        n1 = duchy_profiles[d1]["capital_county_profile"]["v2_name"]
        n2 = duchy_profiles[d2]["capital_county_profile"]["v2_name"]
        if n1 and n2 and normalize_phonetic_stem(n1) == normalize_phonetic_stem(n2):
            adj_collisions.append({
                "duchy_a": duchy_diag(d1),
                "duchy_b": duchy_diag(d2),
                "same_kingdom": duchy_geo_records[d1]["kingdom"] == duchy_geo_records[d2]["kingdom"],
                "bearing_a_to_b": duchy_geo_records[d1]["adjacent_bearings"].get(d2, {}).get("direction"),
                "bearing_b_to_a": duchy_geo_records[d2]["adjacent_bearings"].get(d1, {}).get("direction"),
            })

    kg_groups = defaultdict(list)
    for dk in all_duchies:
        kk = duchy_geo_records[dk]["kingdom"]
        st = normalize_phonetic_stem(duchy_profiles[dk]["capital_county_profile"]["v2_name"])
        if st:
            kg_groups[(kk, st)].append(dk)

    intra_kingdom = []
    for (kk, st), dks in sorted(kg_groups.items()):
        if len(dks) > 1:
            intra_kingdom.append({
                "kingdom": kk,
                "empire": duchy_geo_records[dks[0]]["empire"],
                "normalized_stem": st,
                "member_count": len(dks),
                "members": [duchy_diag(d) for d in sorted(dks)],
            })

    duchy_coll_out = {
        "metadata": {
            "schema_version": "1.0.0",
            "description": "Pre-run diagnostic of naive capital-county-inheritance duchy collisions across adjacent duchies and intra-kingdom peers.",
            "sources": [
                "data/duchy_geography.json",
                "data/duchy_toponymic_profiles.json",
                "data/duchy_areal_candidate_pools.json",
                "data/ck3_adjacencies.json",
            ],
            "adjacent_duchy_collisions": len(adj_collisions),
            "intra_kingdom_collision_groups": len(intra_kingdom),
            "intra_kingdom_duchies_involved": sum(g["member_count"] for g in intra_kingdom),
        },
        "adjacent_duchy_collisions": adj_collisions,
        "intra_kingdom_collisions": intra_kingdom,
    }
    save_json("data/duchy_collision_graph.json", duchy_coll_out)

    print("\n=== SUMMARY ===")
    for name, obj in [
        ("data/duchy_geography.json", duchy_geo_out),
        ("data/duchy_toponymic_profiles.json", duchy_prof_out),
        ("data/duchy_areal_candidate_pools.json", duchy_areal_out),
        ("data/duchy_collision_graph.json", duchy_coll_out),
    ]:
        sz = os.path.getsize(os.path.join(ROOT, name)) / 1024.0
        print(f"{name} ({sz:.1f} KB):")
        print(json.dumps(obj["metadata"], indent=2))


if __name__ == "__main__":
    main()

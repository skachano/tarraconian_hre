#!/usr/bin/env python3
"""
scripts/generate_county_companion_datasets.py

Generates the four automated global county-tier companion datasets strictly from
clean upstream sources (zero reads from legacy county Tarraconian resolutions or
corrupted save files):

1. data/county_geography.json
2. data/county_toponymic_profiles.json
3. data/county_areal_candidate_pools.json
4. data/county_collision_graph.json
"""

import glob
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
    # Bearing in degrees: 0=N, 90=E, 180=S, 270=W
    angle = (math.degrees(math.atan2(dx, dy)) + 360.0) % 360.0
    dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    idx = int(((angle + 22.5) % 360.0) // 45.0)
    return dirs[idx], round(angle, 1)


def norm_slug(key):
    """Return (raw_lower, upper_prefix_stripped, title_prefix_stripped) for c_/b_ keys."""
    s = key[2:] if len(key) > 2 and key[1] == "_" else key
    raw = s.lower()
    s2 = re.sub(r"^(?:[A-Z]{2,5}_)+", "", s)
    s3 = re.sub(r"^(?:[A-Z][a-zA-Z0-9]{1,8}_)+", "", s2)
    return raw, s2.lower(), s3.lower()


def normalize_phonetic_stem(name):
    """Lightweight diacritic-stripped lowercase key for exact/near-homophonic collision detection."""
    if not name:
        return ""
    s = unicodedata.normalize("NFD", name)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"[^a-zA-Z0-9]+", "", s).lower()
    return s


def main():
    print("Loading clean upstream datasets...")
    stage0 = load_json("data/pipeline_stage0_state.json")["baronies"]
    bv2 = load_json("data/barony_resolutions_v2.json")["baronies"]
    b_geo = load_json("data/barony_geography.json")["baronies"]
    b_prof_all = load_json("data/barony_toponymic_profiles.json")
    b_prof = b_prof_all["baronies"]
    county_streaks_50 = b_prof_all.get("county_streaks_50", {})
    b_rulers = load_json("data/barony_coinage_rulers.json")["baronies"]
    b_ctx = load_json("data/barony_physical_and_event_context.json")["baronies"]
    saints_img = load_json("data/saint_holding_imagery.json")
    adjacencies = load_json("data/ck3_adjacencies.json")["counties"]

    # Load all 47 barony anachronicity audit shards
    b_audit = {}
    for p in sorted(glob.glob(os.path.join(DATA_DIR, "anachronicity_audit", "barony_audit_e_*.json"))):
        with open(p, "r", encoding="utf-8") as f:
            b_audit.update(json.load(f)["baronies"])

    # Load all 47 natural/tribal replacement shards
    b_ntr = {}
    for p in sorted(glob.glob(os.path.join(DATA_DIR, "natural_tribal_replacements", "barony_natural_tribal_replacements_e_*.json"))):
        with open(p, "r", encoding="utf-8") as f:
            b_ntr.update(json.load(f)["baronies"])

    # Group baronies by county
    c_baronies = defaultdict(list)
    c_capital = {}
    c_hierarchy = {}
    for bk, info in stage0.items():
        h = info["hierarchy"]
        ck = h["county"]
        c_baronies[ck].append(bk)
        c_hierarchy[ck] = {
            "county": ck,
            "duchy": h["duchy"],
            "kingdom": h["kingdom"],
            "empire": h["empire"],
        }
        if info.get("is_capital_barony"):
            c_capital[ck] = bk

    all_counties = sorted(c_baronies.keys())
    print(f"Loaded {len(all_counties)} counties, {len(stage0)} baronies, {len(b_audit)} audit records, {len(b_ntr)} NTR records.")

    # Build county adjacency map
    c_adj_map = defaultdict(set)
    for c1, c2 in adjacencies:
        if c1 in c_baronies and c2 in c_baronies:
            c_adj_map[c1].add(c2)
            c_adj_map[c2].add(c1)

    # =========================================================================
    # 1. data/county_geography.json
    # =========================================================================
    print("Building data/county_geography.json...")
    county_geo_records = {}
    duchy_counties = defaultdict(list)

    for ck in all_counties:
        bks = sorted(c_baronies[ck])
        h = c_hierarchy[ck]
        duchy_counties[h["duchy"]].append(ck)

        total_area = 0.0
        wx, wy = 0.0, 0.0
        min_x = min_y = float("inf")
        max_x = max_y = float("-inf")
        is_sea = False
        is_caspian = False
        is_roman = False
        is_frontier = False
        adj_non_roman = 0
        occ_count = 0
        duchy_cap_bldg = None

        for bk in bks:
            if stage0[bk].get("is_occupied"):
                occ_count += 1
            ctx = b_ctx.get(bk)
            if ctx and ctx.get("duchy_capital_building"):
                duchy_cap_bldg = ctx["duchy_capital_building"]
            g = b_geo.get(bk)
            if not g:
                continue
            area = float(g.get("area_px") or 1.0)
            cx, cy = g["centroid"]
            total_area += area
            wx += cx * area
            wy += cy * area
            bx0, by0, bx1, by1 = g["bbox"]
            min_x = min(min_x, bx0)
            min_y = min(min_y, by0)
            max_x = max(max_x, bx1)
            max_y = max(max_y, by1)
            if g.get("is_sea_coast") or g.get("county_is_sea_coast"):
                is_sea = True
            if g.get("is_caspian_coast"):
                is_caspian = True
            if g.get("is_in_roman_empire"):
                is_roman = True
            if g.get("is_imperial_frontier_county"):
                is_frontier = True
            adj_non_roman = max(adj_non_roman, int(g.get("adjacent_non_roman_counties") or 0))

        centroid = [round(wx / total_area, 1), round(wy / total_area, 1)] if total_area > 0 else [0.0, 0.0]
        bbox = [round(min_x, 1), round(min_y, 1), round(max_x, 1), round(max_y, 1)] if total_area > 0 else [0.0, 0.0, 0.0, 0.0]
        coast_type = "sea_coast" if is_sea else ("caspian_coast" if is_caspian else "inland")
        neighbors = sorted(c_adj_map.get(ck, set()))

        county_geo_records[ck] = {
            "county": ck,
            "duchy": h["duchy"],
            "kingdom": h["kingdom"],
            "empire": h["empire"],
            "capital_barony": c_capital[ck],
            "baronies": bks,
            "barony_count": len(bks),
            "occupied_barony_count": occ_count,
            "centroid": centroid,
            "area_px": round(total_area, 1),
            "bbox": bbox,
            "is_sea_coast": is_sea,
            "is_caspian_coast": is_caspian,
            "coast_type": coast_type,
            "is_in_roman_empire": is_roman,
            "is_imperial_frontier_county": is_frontier,
            "adjacent_non_roman_counties": adj_non_roman,
            "is_duchy_capital_county": duchy_cap_bldg is not None,
            "duchy_capital_building": duchy_cap_bldg,
            "adjacent_counties_count": len(neighbors),
            "is_isolated_island": len(neighbors) == 0,
            "adjacent_counties": neighbors,
        }

    # Compute duchy centroids & relative county-in-duchy offsets + pairwise neighbor bearings
    duchy_centroids = {}
    for dk, cks in duchy_counties.items():
        da = sum(county_geo_records[c]["area_px"] for c in cks)
        if da > 0:
            dx = sum(county_geo_records[c]["centroid"][0] * county_geo_records[c]["area_px"] for c in cks) / da
            dy = sum(county_geo_records[c]["centroid"][1] * county_geo_records[c]["area_px"] for c in cks) / da
            duchy_centroids[dk] = (dx, dy)
        else:
            duchy_centroids[dk] = (0.0, 0.0)

    for ck, rec in county_geo_records.items():
        dcx, dcy = duchy_centroids[rec["duchy"]]
        cx, cy = rec["centroid"]
        odx, ody = round(cx - dcx, 1), round(cy - dcy, 1)
        ddir, _ = direction_8wind(odx, ody)
        rec["duchy_offset"] = [odx, ody]
        rec["duchy_direction"] = ddir

        bearings = {}
        for nb in rec["adjacent_counties"]:
            nx, ny = county_geo_records[nb]["centroid"]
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

    county_geography_out = {
        "metadata": {
            "schema_version": "1.0.0",
            "sources": [
                "data/pipeline_stage0_state.json",
                "data/barony_geography.json",
                "data/barony_physical_and_event_context.json",
                "data/ck3_adjacencies.json",
            ],
            "total_counties": len(county_geo_records),
            "sea_coast_counties": sum(1 for r in county_geo_records.values() if r["is_sea_coast"]),
            "caspian_coast_counties": sum(1 for r in county_geo_records.values() if r["is_caspian_coast"]),
            "imperial_frontier_counties": sum(1 for r in county_geo_records.values() if r["is_imperial_frontier_county"]),
            "in_roman_empire_counties": sum(1 for r in county_geo_records.values() if r["is_in_roman_empire"]),
            "duchy_capital_counties_with_building": sum(1 for r in county_geo_records.values() if r["is_duchy_capital_county"]),
            "isolated_island_counties": sum(1 for r in county_geo_records.values() if r["is_isolated_island"]),
            "total_adjacent_county_pairs": len(adjacencies),
        },
        "counties": county_geo_records,
    }
    save_json("data/county_geography.json", county_geography_out)

    # =========================================================================
    # 2. data/county_toponymic_profiles.json
    # =========================================================================
    print("Building data/county_toponymic_profiles.json...")
    county_profiles = {}
    slug_class_counts = Counter()
    rural_div_sub = 0
    rural_div_coin = 0
    eccles_centers = 0

    for ck in all_counties:
        bks = sorted(c_baronies[ck])
        cap = c_capital[ck]
        h = c_hierarchy[ck]

        c_raw, c_s2, c_s3 = norm_slug(ck)
        b_raw, b_s2, b_s3 = norm_slug(cap)

        matched_sub = None
        if c_raw == b_raw:
            slug_class = "exact_capital"
        elif (c_s2 and c_s2 == b_s2) or (c_s3 and c_s3 == b_s3) or (c_s3 and c_s3 == b_raw) or (c_raw == b_s3):
            slug_class = "prefixed_capital"
        else:
            for ob in bks:
                if ob == cap:
                    continue
                oraw, os2, os3 = norm_slug(ob)
                if c_raw in (oraw, os2, os3) or (c_s2 and c_s2 in (oraw, os2, os3)) or (c_s3 and c_s3 in (oraw, os2, os3)):
                    matched_sub = ob
                    break
            slug_class = "noncapital_barony" if matched_sub else "independent_county"
        slug_class_counts[slug_class] += 1

        # Capital barony profile
        cap_v2 = bv2[cap]
        cap_p = b_prof.get(cap, {})
        cap_a = b_audit.get(cap, {})
        cap_r = b_rulers.get(cap, {})

        matched_sub_info = None
        if matched_sub:
            ms_v2 = bv2[matched_sub]
            ms_a = b_audit.get(matched_sub, {})
            matched_sub_info = {
                "barony_key": matched_sub,
                "is_occupied": bool(stage0[matched_sub].get("is_occupied")),
                "is_historical_867": bool(ms_a.get("is_historical_at", {}).get("867")),
                "first_mention_year": ms_a.get("first_mention_year"),
                "v2_name": ms_v2.get("name", ""),
                "v2_track": ms_v2.get("pipeline_track"),
                "holding_type": stage0[matched_sub].get("holding_type"),
            }

        # Roll up constituent baronies
        coin_counts = Counter()
        sub_counts = Counter()
        trans_counts = Counter()
        rural_sub_counts = Counter()
        rural_coin_counts = Counter()
        track_counts = Counter()
        pre867_occ = 0
        post867_occ = 0
        earliest_pre867 = None
        special_bldgs = []
        great_bldgs = []
        saint_shrines = []
        holy_order_leases = []
        battle_pois = []
        has_tradeport = False

        for bk in bks:
            is_occ = bool(stage0[bk].get("is_occupied"))
            ba = b_audit.get(bk, {})
            is_867 = bool(ba.get("is_historical_at", {}).get("867"))
            if is_occ:
                v2r = bv2[bk]
                bp = b_prof.get(bk, {})
                track_counts[v2r.get("pipeline_track") or "unknown"] += 1
                if is_867:
                    pre867_occ += 1
                    fmy = ba.get("first_mention_year")
                    sort_yr = fmy if isinstance(fmy, (int, float)) else 9999
                    cand_early = {
                        "barony_key": bk,
                        "v2_name": v2r.get("name", ""),
                        "v2_track": v2r.get("pipeline_track"),
                        "first_mention_year": fmy,
                        "is_capital": bk == cap,
                        "holding_type": stage0[bk].get("holding_type"),
                        "_sort": (sort_yr, 0 if bk == cap else 1, bk),
                    }
                    if earliest_pre867 is None or cand_early["_sort"] < earliest_pre867["_sort"]:
                        earliest_pre867 = cand_early
                else:
                    post867_occ += 1

                cc = bp.get("c")
                sc = bp.get("s")
                tc = bp.get("t")
                if cc:
                    coin_counts[cc] += 1
                    if bk != cap:
                        rural_coin_counts[cc] += 1
                if sc:
                    sub_counts[sc] += 1
                    if bk != cap:
                        rural_sub_counts[sc] += 1
                if tc:
                    trans_counts[tc] += 1

            ctx = b_ctx.get(bk)
            if ctx:
                if ctx.get("has_tradeport"):
                    has_tradeport = True
                if ctx.get("special_building_type"):
                    special_bldgs.append({"barony": bk, "type": ctx["special_building_type"]})
                if ctx.get("great_building_type"):
                    great_bldgs.append({"barony": bk, "type": ctx["great_building_type"]})
                if ctx.get("saint_shrine"):
                    saint_shrines.append({"barony": bk, "shrine": ctx["saint_shrine"]})
                if ctx.get("holy_order_lease"):
                    holy_order_leases.append({"barony": bk, "order": ctx["holy_order_lease"]})
                for poi in ctx.get("points_of_interest") or []:
                    if "battle" in str(poi).lower():
                        battle_pois.append({"barony": bk, "poi": poi})
            if bk in saints_img:
                si = saints_img[bk]
                saint_shrines.append({
                    "barony": bk,
                    "saint_name": si.get("saint_name"),
                    "shrine_type": si.get("shrine_type"),
                })

        if earliest_pre867 is not None:
            earliest_pre867.pop("_sort", None)

        dom_coin = coin_counts.most_common(1)[0][0] if coin_counts else None
        dom_sub = sub_counts.most_common(1)[0][0] if sub_counts else None
        dom_trans = trans_counts.most_common(1)[0][0] if trans_counts else None
        rural_dom_sub = rural_sub_counts.most_common(1)[0][0] if rural_sub_counts else None
        rural_dom_coin = rural_coin_counts.most_common(1)[0][0] if rural_coin_counts else None

        div_sub = bool(rural_dom_sub and cap_p.get("s") and rural_dom_sub != cap_p.get("s"))
        div_coin = bool(rural_dom_coin and cap_p.get("c") and rural_dom_coin != cap_p.get("c"))
        if div_sub:
            rural_div_sub += 1
        if div_coin:
            rural_div_coin += 1

        is_eccles = (
            stage0[cap].get("holding_type") == "church"
            or len(saint_shrines) > 0
            or any("cathedral" in str(x.get("type", "")).lower() or "temple" in str(x.get("type", "")).lower() for x in great_bldgs)
        )
        if is_eccles:
            eccles_centers += 1

        county_profiles[ck] = {
            "county": ck,
            "hierarchy": h,
            "capital_barony": cap,
            "slug_match_class": slug_class,
            "matched_sub_barony": matched_sub_info,
            "capital_profile": {
                "v2_name": cap_v2.get("name", ""),
                "b_tarr_direct": cap_v2.get("b_tarr_direct", ""),
                "b_tarr_hist": cap_v2.get("b_tarr_hist", ""),
                "b_ipa": cap_v2.get("b_ipa", ""),
                "b_hanzi": cap_v2.get("b_hanzi", ""),
                "pipeline_track": cap_v2.get("pipeline_track"),
                "holding_type": stage0[cap].get("holding_type"),
                "is_historical_867": bool(cap_a.get("is_historical_at", {}).get("867")),
                "first_mention_year": cap_a.get("first_mention_year"),
                "coinage_culture": cap_p.get("c"),
                "substrate_culture": cap_p.get("s"),
                "transmission_culture": cap_p.get("t"),
                "continuity_status": cap_p.get("cs"),
                "origin_type": cap_p.get("o"),
                "s867": cap_p.get("s867"),
                "c1194": cap_p.get("c1194"),
                "tarraconian_conquered": cap_p.get("tc"),
                "horizon_date": cap_p.get("hd"),
                "liturgical_language": cap_p.get("ll"),
                "coinage_ruler": {
                    "holder_id": cap_r.get("holder_id"),
                    "clean_first_name": cap_r.get("clean_first_name"),
                    "house_name": cap_r.get("house_name"),
                    "coinage_culture": cap_r.get("coinage_culture"),
                    "faith_type": cap_r.get("faith_type"),
                    "is_circular_house": cap_r.get("is_circular_house"),
                } if cap_r else None,
            },
            "county_streaks_50": county_streaks_50.get(ck, []),
            "barony_consensus": {
                "total_baronies": len(bks),
                "occupied_baronies": pre867_occ + post867_occ,
                "pre_867_occupied": pre867_occ,
                "post_867_occupied": post867_occ,
                "dominant_coinage_culture": dom_coin,
                "dominant_substrate_culture": dom_sub,
                "dominant_transmission_culture": dom_trans,
                "rural_dominant_substrate": rural_dom_sub,
                "rural_dominant_coinage": rural_dom_coin,
                "capital_diverges_from_rural_substrate": div_sub,
                "capital_diverges_from_rural_coinage": div_coin,
                "track_distribution": dict(track_counts),
            },
            "earliest_pre867_barony": earliest_pre867,
            "institutional_context": {
                "is_ecclesiastical_center": is_eccles,
                "has_tradeport_barony": has_tradeport,
                "special_buildings": special_bldgs,
                "great_buildings": great_bldgs,
                "saint_shrines": saint_shrines,
                "holy_order_leases": holy_order_leases,
                "battle_pois": battle_pois,
            },
        }

    county_profiles_out = {
        "metadata": {
            "schema_version": "1.0.0",
            "sources": [
                "data/pipeline_stage0_state.json",
                "data/barony_resolutions_v2.json",
                "data/barony_toponymic_profiles.json",
                "data/barony_coinage_rulers.json",
                "data/barony_physical_and_event_context.json",
                "data/saint_holding_imagery.json",
                "data/anachronicity_audit/*.json",
            ],
            "total_counties": len(county_profiles),
            "slug_match_class_counts": dict(slug_class_counts),
            "counties_with_50y_streaks": sum(1 for r in county_profiles.values() if r["county_streaks_50"]),
            "counties_with_pre867_barony": sum(1 for r in county_profiles.values() if r["earliest_pre867_barony"] is not None),
            "counties_capital_diverges_rural_substrate": rural_div_sub,
            "counties_capital_diverges_rural_coinage": rural_div_coin,
            "ecclesiastical_center_counties": eccles_centers,
        },
        "counties": county_profiles,
    }
    save_json("data/county_toponymic_profiles.json", county_profiles_out)

    # =========================================================================
    # 3. data/county_areal_candidate_pools.json
    # =========================================================================
    print("Building data/county_areal_candidate_pools.json...")
    CAT_WEIGHTS = {
        "choronym": 4.0,
        "tribe": 3.5,
        "hydronym": 2.5,
        "oronym": 2.0,
        "topographic_feature": 1.5,
    }
    county_areal_pools = {}
    counties_with_candidates = 0
    total_unique_candidates = 0
    top_cat_counts = Counter()

    for ck in all_counties:
        bks = sorted(c_baronies[ck])
        cap = c_capital[ck]
        merged = {}

        for bk in bks:
            ntr_rec = b_ntr.get(bk)
            if not ntr_rec:
                continue
            for cand in ntr_rec.get("replacement_candidates") or []:
                if not cand.get("valid_for_bookmarks", {}).get("867"):
                    continue
                stem = (cand.get("localisation_stem") or cand.get("name") or "").strip()
                cat = (cand.get("category") or "other").strip().lower()
                if not stem:
                    continue
                dedup_key = (normalize_phonetic_stem(stem), cat)
                if dedup_key not in merged:
                    merged[dedup_key] = {
                        "localisation_stem": stem,
                        "name": cand.get("name") or stem,
                        "category": cat,
                        "feature_subtypes": set(),
                        "source_baronies": [],
                        "includes_capital_barony": False,
                        "language_variants": {},
                        "etymology_notes": [],
                    }
                entry = merged[dedup_key]
                if bk not in entry["source_baronies"]:
                    entry["source_baronies"].append(bk)
                if bk == cap:
                    entry["includes_capital_barony"] = True
                fsub = cand.get("feature_subtype")
                if fsub:
                    entry["feature_subtypes"].add(fsub)
                enote = cand.get("etymology_notes")
                if enote and enote not in entry["etymology_notes"] and len(entry["etymology_notes"]) < 3:
                    entry["etymology_notes"].append(enote)
                for lv in cand.get("language_variants") or []:
                    iso = lv.get("iso_639_3") or lv.get("language_code") or lv.get("language") or "und"
                    form = lv.get("form") or lv.get("name") or ""
                    if form and iso not in entry["language_variants"]:
                        entry["language_variants"][iso] = {
                            "iso": iso,
                            "form": form,
                            "native_script": lv.get("native_script"),
                        }

        ranked = []
        for entry in merged.values():
            n_mentions = len(entry["source_baronies"])
            cat_w = CAT_WEIGHTS.get(entry["category"], 1.0)
            score = cat_w + 1.5 * (n_mentions - 1) + (0.75 if entry["includes_capital_barony"] else 0.0)
            ranked.append({
                "localisation_stem": entry["localisation_stem"],
                "name": entry["name"],
                "category": entry["category"],
                "feature_subtypes": sorted(entry["feature_subtypes"]),
                "barony_mention_count": n_mentions,
                "includes_capital_barony": entry["includes_capital_barony"],
                "areal_score": round(score, 2),
                "source_baronies": entry["source_baronies"],
                "language_variants": list(entry["language_variants"].values()),
                "etymology_notes": entry["etymology_notes"],
            })

        ranked.sort(key=lambda x: (-x["areal_score"], -x["barony_mention_count"], x["localisation_stem"]))
        best_by_cat = {}
        for item in ranked:
            if item["category"] not in best_by_cat:
                best_by_cat[item["category"]] = item["localisation_stem"]

        if ranked:
            counties_with_candidates += 1
            total_unique_candidates += len(ranked)
            top_cat_counts[ranked[0]["category"]] += 1

        county_areal_pools[ck] = {
            "county": ck,
            "total_valid_867_candidates": len(ranked),
            "best_by_category": best_by_cat,
            "candidates": ranked,
        }

    county_areal_out = {
        "metadata": {
            "schema_version": "1.0.0",
            "sources": [
                "data/pipeline_stage0_state.json",
                "data/natural_tribal_replacements/*.json",
            ],
            "category_weights": CAT_WEIGHTS,
            "consensus_boost_per_extra_barony": 1.5,
            "capital_barony_bonus": 0.75,
            "total_counties": len(county_areal_pools),
            "counties_with_areal_candidates": counties_with_candidates,
            "counties_without_ntr_candidates": len(county_areal_pools) - counties_with_candidates,
            "total_deduplicated_candidates": total_unique_candidates,
            "top_ranked_category_distribution": dict(top_cat_counts),
        },
        "counties": county_areal_pools,
    }
    save_json("data/county_areal_candidate_pools.json", county_areal_out)

    # =========================================================================
    # 4. data/county_collision_graph.json
    # =========================================================================
    print("Building data/county_collision_graph.json...")

    def county_priority(ck):
        prof = county_profiles[ck]
        geo = county_geo_records[ck]
        cap = prof["capital_profile"]
        score = 0
        if cap["is_historical_867"]:
            score += 100
        if prof["slug_match_class"] == "independent_county":
            score += 40
        elif prof["slug_match_class"] in ("exact_capital", "prefixed_capital"):
            score += 20
        if geo["is_duchy_capital_county"]:
            score += 30
        score += min(geo["occupied_barony_count"] * 3, 25)
        return score

    def county_diag_summary(ck):
        prof = county_profiles[ck]
        geo = county_geo_records[ck]
        pool = county_areal_pools[ck]
        ep = prof["earliest_pre867_barony"]
        return {
            "county": ck,
            "duchy": geo["duchy"],
            "empire": geo["empire"],
            "capital_barony": geo["capital_barony"],
            "capital_v2_name": prof["capital_profile"]["v2_name"],
            "slug_match_class": prof["slug_match_class"],
            "capital_track": prof["capital_profile"]["pipeline_track"],
            "capital_is_historical_867": prof["capital_profile"]["is_historical_867"],
            "is_duchy_capital_county": geo["is_duchy_capital_county"],
            "is_imperial_frontier_county": geo["is_imperial_frontier_county"],
            "occupied_barony_count": geo["occupied_barony_count"],
            "priority_score": county_priority(ck),
            "matched_sub_barony": prof["matched_sub_barony"]["barony_key"] if prof["matched_sub_barony"] else None,
            "distinct_pre867_sub_barony": ep["v2_name"] if (ep and not ep["is_capital"]) else None,
            "top_areal_candidates": [
                {"stem": c["localisation_stem"], "category": c["category"], "score": c["areal_score"]}
                for c in pool["candidates"][:3]
            ],
        }

    # Adjacent county collisions (exact & phonetic-stem)
    adj_exact = []
    adj_phonetic = []
    seen_pairs = set()
    for c1, c2 in adjacencies:
        if c1 not in county_profiles or c2 not in county_profiles:
            continue
        pair = tuple(sorted((c1, c2)))
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        n1 = county_profiles[c1]["capital_profile"]["v2_name"]
        n2 = county_profiles[c2]["capital_profile"]["v2_name"]
        if not n1 or not n2:
            continue
        s1 = normalize_phonetic_stem(n1)
        s2 = normalize_phonetic_stem(n2)
        if n1 == n2 or s1 == s2:
            b12 = county_geo_records[c1]["adjacent_bearings"].get(c2, {})
            b21 = county_geo_records[c2]["adjacent_bearings"].get(c1, {})
            rec = {
                "county_a": county_diag_summary(c1),
                "county_b": county_diag_summary(c2),
                "collision_type": "exact" if n1 == n2 else "phonetic_stem",
                "same_duchy": county_geo_records[c1]["duchy"] == county_geo_records[c2]["duchy"],
                "bearing_a_to_b": b12.get("direction"),
                "bearing_b_to_a": b21.get("direction"),
            }
            if n1 == n2:
                adj_exact.append(rec)
            else:
                adj_phonetic.append(rec)

    # Intra-duchy duplicate groups
    duchy_groups = defaultdict(list)
    for ck in all_counties:
        dk = county_geo_records[ck]["duchy"]
        stem = normalize_phonetic_stem(county_profiles[ck]["capital_profile"]["v2_name"])
        if stem:
            duchy_groups[(dk, stem)].append(ck)

    intra_duchy_collisions = []
    for (dk, stem), cks in sorted(duchy_groups.items()):
        if len(cks) > 1:
            members = sorted([county_diag_summary(c) for c in cks], key=lambda x: (-x["priority_score"], x["county"]))
            intra_duchy_collisions.append({
                "duchy": dk,
                "empire": members[0]["empire"],
                "normalized_stem": stem,
                "member_count": len(members),
                "members": members,
            })

    collision_out = {
        "metadata": {
            "schema_version": "1.0.0",
            "description": "Pre-run diagnostic of naive capital-inheritance county collisions across adjacent counties and intra-duchy peers.",
            "sources": [
                "data/county_geography.json",
                "data/county_toponymic_profiles.json",
                "data/county_areal_candidate_pools.json",
                "data/ck3_adjacencies.json",
            ],
            "adjacent_exact_collisions": len(adj_exact),
            "adjacent_phonetic_stem_collisions": len(adj_phonetic),
            "intra_duchy_collision_groups": len(intra_duchy_collisions),
            "intra_duchy_counties_involved": sum(g["member_count"] for g in intra_duchy_collisions),
        },
        "adjacent_exact_collisions": adj_exact,
        "adjacent_phonetic_stem_collisions": adj_phonetic,
        "intra_duchy_collisions": intra_duchy_collisions,
    }
    save_json("data/county_collision_graph.json", collision_out)

    print("\n=== SUMMARY ===")
    for name, obj in [
        ("data/county_geography.json", county_geography_out),
        ("data/county_toponymic_profiles.json", county_profiles_out),
        ("data/county_areal_candidate_pools.json", county_areal_out),
        ("data/county_collision_graph.json", collision_out),
    ]:
        sz = os.path.getsize(os.path.join(ROOT, name)) / (1024 * 1024)
        print(f"{name} ({sz:.2f} MB):")
        print(json.dumps(obj["metadata"], indent=2))


if __name__ == "__main__":
    main()
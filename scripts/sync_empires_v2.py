#!/usr/bin/env python3
"""
scripts/sync_empires_v2.py (Stage E5)

Synchronizes data/empire_resolutions_v2.json into:
  - data/ck3_counties.geojson & docs/data/ck3_counties.geojson
  - data/ck3_baronies.geojson & docs/data/ck3_baronies.geojson
  - data/ck3_title_tree.json & docs/data/ck3_title_tree.json
"""

import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
DOCS_DATA_DIR = os.path.join(ROOT, "docs", "data")


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path, obj, compact=False):
    with open(path, "w", encoding="utf-8") as f:
        if compact:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        else:
            json.dump(obj, f, ensure_ascii=False, indent=2)


def main():
    v2_path = os.path.join(DATA_DIR, "empire_resolutions_v2.json")
    v2 = load_json(v2_path)["empires"]
    assert len(v2) == 47, f"Expected 47 empires in empire_resolutions_v2.json, got {len(v2)}"

    # 1. Sync into data/ck3_counties.geojson
    gj_path = os.path.join(DATA_DIR, "ck3_counties.geojson")
    gj = load_json(gj_path)
    updated_gj = 0
    for feat in gj["features"]:
        props = feat["properties"]
        ek = props["empire"]
        if ek not in v2:
            continue
        r = v2[ek]
        props["e_tarr"] = r["name"]
        props["e_tarr_hist"] = r["e_tarr_hist"]
        props["e_tarr_direct"] = r["e_tarr_direct"]
        props["e_ipa"] = r["e_ipa"]
        props["e_adj"] = r["e_adj"]
        props["e_track"] = r["empire_track"]
        updated_gj += 1
    save_json(gj_path, gj, compact=True)
    shutil.copy2(gj_path, os.path.join(DOCS_DATA_DIR, "ck3_counties.geojson"))

    # 2. Sync into data/ck3_baronies.geojson
    bgj_path = os.path.join(DATA_DIR, "ck3_baronies.geojson")
    bgj = load_json(bgj_path)
    updated_bgj = 0
    for feat in bgj["features"]:
        props = feat["properties"]
        ek = props.get("empire")
        if ek not in v2:
            continue
        r = v2[ek]
        props["e_tarr"] = r["name"]
        updated_bgj += 1
    save_json(bgj_path, bgj, compact=True)
    shutil.copy2(bgj_path, os.path.join(DOCS_DATA_DIR, "ck3_baronies.geojson"))

    # 3. Sync into data/ck3_title_tree.json
    tree_path = os.path.join(DATA_DIR, "ck3_title_tree.json")
    tree = load_json(tree_path)
    updated_tree = 0
    for ek, ev in tree.items():
        if ek not in v2:
            continue
        r = v2[ek]
        ev["tarr"] = r["name"]
        ev["tarr_hist"] = r["e_tarr_hist"]
        ev["tarr_direct"] = r["e_tarr_direct"]
        ev["ipa"] = r["e_ipa"]
        ev["adj"] = r["e_adj"]
        ev["track"] = r["empire_track"]
        ev["rationale"] = r["rationale"]
        updated_tree += 1
    save_json(tree_path, tree, compact=False)
    shutil.copy2(tree_path, os.path.join(DOCS_DATA_DIR, "ck3_title_tree.json"))

    print(f"Synced empire v2 fields across {updated_gj} counties, {updated_bgj} baronies, and {updated_tree} empires (data/ + docs/data/).")


if __name__ == "__main__":
    main()

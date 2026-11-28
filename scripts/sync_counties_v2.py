#!/usr/bin/env python3
"""
scripts/sync_counties_v2.py

Stage C5 Synchronization Script:
Synchronizes data/county_resolutions_v2.json into:
  - data/ck3_counties.geojson & docs/data/ck3_counties.geojson
  - data/ck3_title_tree.json & docs/data/ck3_title_tree.json
  - docs/data/county_resolutions_v2.json

Preserves existing structural fields, duchy/kingdom/empire fields, colors, and
any existing non-empty c_hanzi where v2 does not supply a replacement Hanzi.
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
    v2_path = os.path.join(DATA_DIR, "county_resolutions_v2.json")
    v2 = load_json(v2_path)["counties"]
    assert len(v2) == 3476, f"Expected 3476 counties in county_resolutions_v2.json, got {len(v2)}"

    # 1. Sync into data/ck3_counties.geojson
    gj_path = os.path.join(DATA_DIR, "ck3_counties.geojson")
    gj = load_json(gj_path)
    updated_gj = 0
    for feat in gj["features"]:
        props = feat["properties"]
        ck = props["county"]
        if ck not in v2:
            continue
        r = v2[ck]
        props["tarr"] = r["name"]
        props["tarr_hist"] = r["c_tarr_hist"]
        props["tarr_direct"] = r["c_tarr_direct"]
        props["c_ipa"] = r["c_ipa"]
        props["c_adj"] = r["c_adj"]
        props["c_track"] = r["county_track"]
        if r.get("c_hanzi"):
            props["c_hanzi"] = r["c_hanzi"]
        props["c_anachronism"] = r["rationale"]
        updated_gj += 1

    save_json(gj_path, gj, compact=True)
    shutil.copy2(gj_path, os.path.join(DOCS_DATA_DIR, "ck3_counties.geojson"))

    # 2. Sync into data/ck3_title_tree.json
    tree_path = os.path.join(DATA_DIR, "ck3_title_tree.json")
    tree = load_json(tree_path)
    updated_tree = 0
    for ev in tree.values():
        for kv in ev.get("kingdoms", {}).values():
            for dv in kv.get("duchies", {}).values():
                for ck, cv in dv.get("counties", {}).items():
                    if ck not in v2:
                        continue
                    r = v2[ck]
                    cv["tarr"] = r["name"]
                    cv["tarr_hist"] = r["c_tarr_hist"]
                    cv["tarr_direct"] = r["c_tarr_direct"]
                    cv["ipa"] = r["c_ipa"]
                    cv["adj"] = r["c_adj"]
                    cv["track"] = r["county_track"]
                    if r.get("c_hanzi"):
                        cv["hanzi"] = r["c_hanzi"]
                    cv["anachronism"] = r["rationale"]
                    updated_tree += 1

    save_json(tree_path, tree, compact=False)
    shutil.copy2(tree_path, os.path.join(DOCS_DATA_DIR, "ck3_title_tree.json"))

    # 3. Mirror county_resolutions_v2.json to docs/data/
    shutil.copy2(v2_path, os.path.join(DOCS_DATA_DIR, "county_resolutions_v2.json"))

    print(f"Synced {updated_gj} counties to ck3_counties.geojson (data/ + docs/data/).")
    print(f"Synced {updated_tree} counties to ck3_title_tree.json (data/ + docs/data/).")
    print("Mirrored county_resolutions_v2.json to docs/data/.")


if __name__ == "__main__":
    main()
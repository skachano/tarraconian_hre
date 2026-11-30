#!/usr/bin/env python3
"""
scripts/sync_kingdoms_v2.py (Stage K5)

Synchronizes data/kingdom_resolutions_v2.json into:
  - data/ck3_counties.geojson & docs/data/ck3_counties.geojson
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
    v2_path = os.path.join(DATA_DIR, "kingdom_resolutions_v2.json")
    v2 = load_json(v2_path)["kingdoms"]
    assert len(v2) == 213, f"Expected 213 kingdoms in kingdom_resolutions_v2.json, got {len(v2)}"

    # 1. Sync into data/ck3_counties.geojson
    gj_path = os.path.join(DATA_DIR, "ck3_counties.geojson")
    gj = load_json(gj_path)
    updated_gj = 0
    for feat in gj["features"]:
        props = feat["properties"]
        kk = props["kingdom"]
        if kk not in v2:
            continue
        r = v2[kk]
        props["k_tarr"] = r["name"]
        props["k_tarr_hist"] = r["k_tarr_hist"]
        props["k_tarr_direct"] = r["k_tarr_direct"]
        props["k_ipa"] = r["k_ipa"]
        props["k_adj"] = r["k_adj"]
        props["k_track"] = r["kingdom_track"]
        props["k_rank_frame"] = r["chancellery_rank_frame"]
        if r.get("k_hanzi"):
            props["k_hanzi"] = r["k_hanzi"]
        updated_gj += 1

    save_json(gj_path, gj, compact=True)
    shutil.copy2(gj_path, os.path.join(DOCS_DATA_DIR, "ck3_counties.geojson"))

    # 2. Sync into data/ck3_title_tree.json
    tree_path = os.path.join(DATA_DIR, "ck3_title_tree.json")
    tree = load_json(tree_path)
    updated_tree = 0
    for ev in tree.values():
        for kk, kv in ev.get("kingdoms", {}).items():
            if kk not in v2:
                continue
            r = v2[kk]
            kv["tarr"] = r["name"]
            kv["tarr_hist"] = r["k_tarr_hist"]
            kv["tarr_direct"] = r["k_tarr_direct"]
            kv["ipa"] = r["k_ipa"]
            kv["adj"] = r["k_adj"]
            kv["track"] = r["kingdom_track"]
            kv["rank_frame"] = r["chancellery_rank_frame"]
            if r.get("k_hanzi"):
                kv["hanzi"] = r["k_hanzi"]
            kv["rationale"] = r["rationale"]
            updated_tree += 1

    save_json(tree_path, tree, compact=False)
    shutil.copy2(tree_path, os.path.join(DOCS_DATA_DIR, "ck3_title_tree.json"))

    print(f"Synced kingdom v2 fields across {updated_gj} county features in ck3_counties.geojson (data/ + docs/data/).")
    print(f"Synced {updated_tree} kingdoms in ck3_title_tree.json (data/ + docs/data/).")


if __name__ == "__main__":
    main()

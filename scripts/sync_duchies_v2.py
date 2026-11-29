#!/usr/bin/env python3
"""
scripts/sync_duchies_v2.py

Stage D5 Synchronization Script:
Synchronizes data/duchy_resolutions_v2.json into:
  - data/ck3_counties.geojson & docs/data/ck3_counties.geojson
  - data/ck3_title_tree.json & docs/data/ck3_title_tree.json

Preserves existing structural fields, county/kingdom/empire fields, colors, and
any existing non-empty d_hanzi where v2 does not supply a replacement Hanzi.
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
    v2_path = os.path.join(DATA_DIR, "duchy_resolutions_v2.json")
    v2 = load_json(v2_path)["duchies"]
    assert len(v2) == 970, f"Expected 970 duchies in duchy_resolutions_v2.json, got {len(v2)}"

    # 1. Sync into data/ck3_counties.geojson
    gj_path = os.path.join(DATA_DIR, "ck3_counties.geojson")
    gj = load_json(gj_path)
    updated_gj = 0
    for feat in gj["features"]:
        props = feat["properties"]
        dk = props["duchy"]
        if dk not in v2:
            continue
        r = v2[dk]
        props["d_tarr"] = r["name"]
        props["d_tarr_hist"] = r["d_tarr_hist"]
        props["d_tarr_direct"] = r["d_tarr_direct"]
        props["d_ipa"] = r["d_ipa"]
        props["d_adj"] = r["d_adj"]
        props["d_track"] = r["duchy_track"]
        props["d_rank_frame"] = r["chancellery_rank_frame"]
        if r.get("d_hanzi"):
            props["d_hanzi"] = r["d_hanzi"]
        props["d_anachronism"] = r["rationale"]
        updated_gj += 1

    save_json(gj_path, gj, compact=True)
    shutil.copy2(gj_path, os.path.join(DOCS_DATA_DIR, "ck3_counties.geojson"))

    # 2. Sync into data/ck3_title_tree.json
    tree_path = os.path.join(DATA_DIR, "ck3_title_tree.json")
    tree = load_json(tree_path)
    updated_tree = 0
    for ev in tree.values():
        for kv in ev.get("kingdoms", {}).values():
            for dk, dv in kv.get("duchies", {}).items():
                if dk not in v2:
                    continue
                r = v2[dk]
                dv["tarr"] = r["name"]
                dv["tarr_hist"] = r["d_tarr_hist"]
                dv["tarr_direct"] = r["d_tarr_direct"]
                dv["ipa"] = r["d_ipa"]
                dv["adj"] = r["d_adj"]
                dv["track"] = r["duchy_track"]
                dv["rank_frame"] = r["chancellery_rank_frame"]
                if r.get("d_hanzi"):
                    dv["hanzi"] = r["d_hanzi"]
                if dv.get("anachronism") == r.get("rationale"):
                    dv["anachronism"] = ""
                dv["rationale"] = r["rationale"]
                updated_tree += 1

    save_json(tree_path, tree, compact=False)
    shutil.copy2(tree_path, os.path.join(DOCS_DATA_DIR, "ck3_title_tree.json"))

    print(f"Synced duchy v2 fields across {updated_gj} county features in ck3_counties.geojson (data/ + docs/data/).")
    print(f"Synced {updated_tree} duchies in ck3_title_tree.json (data/ + docs/data/).")


if __name__ == "__main__":
    main()

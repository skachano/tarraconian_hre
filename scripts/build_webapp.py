#!/usr/bin/env python3
"""
build_webapp.py

Prepares and packages the Tarraconian Atlas web application for GitHub Pages.
Copies web assets and required map datasets into docs/ with a .nojekyll marker,
and builds the performance-split v2 title symbol bundles:
  - docs/data/title_symbols_v2_upper.json  (4,801 upper + ecclesiastical titles)
  - docs/data/symbols_baronies/<empire>.json (11,297 baronies sharded by empire)
  - docs/data/symbols_baronies/_index.json (barony -> shard lookup fallback)
"""

from __future__ import annotations

import json
import shutil
from collections import defaultdict
from pathlib import Path
from typing import Any

REPO_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = REPO_DIR / "web"
DATA_DIR = REPO_DIR / "data"
DOCS_DIR = REPO_DIR / "docs"


def compact_symbol_record(rec: dict[str, Any]) -> dict[str, Any]:
    """Compact a v2 record for fast web delivery while preserving full UI fidelity."""
    out = dict(rec)
    out.pop("title_key", None)

    dos = out.get("inquest_dossier")
    if isinstance(dos, dict):
        examined_compact = [
            {
                "artifact_type": a.get("artifact_type"),
                "source_title": a.get("source_title"),
                "created_year": a.get("created_year"),
                "immobilized": bool(a.get("immobilized")),
            }
            for a in dos.get("artifacts_examined", [])
        ]
        raw_rej = dos.get("artifacts_rejected", [])
        # Keep up to 5 most recent rejected artifacts for the sidebar dossier + exact total count
        rej_compact = [
            {
                "artifact_type": a.get("artifact_type"),
                "created_year": a.get("created_year"),
                "reject_reason": a.get("reject_reason"),
            }
            for a in raw_rej[-5:]
        ]
        out["inquest_dossier"] = {
            "inquest_year": dos.get("inquest_year"),
            "trigger_type": dos.get("trigger_type"),
            "petitioner_id": dos.get("petitioner_id"),
            "winning_evidence": dos.get("winning_evidence"),
            "artifacts_examined": examined_compact,
            "artifacts_rejected": rej_compact,
            "rejected_total": len(raw_rej),
        }

    recs = out.get("recodification_events", [])
    if len(recs) > 4:
        # Preserve imperial restoration + earliest + latest milestones
        key_recs = [r for r in recs if r.get("trigger") == "imperial_restoration_recodification"]
        trimmed = [recs[0]] + key_recs[:2] + [recs[-1]]
        seen = set()
        dedup = []
        for r in trimmed:
            rk = (r.get("year"), r.get("trigger"))
            if rk not in seen:
                seen.add(rk)
                dedup.append(r)
        out["recodification_events"] = dedup

    return out


def build_v2_symbol_bundles(docs_data: Path) -> None:
    v2_path = DATA_DIR / "title_symbols_v2.json"
    s0_path = DATA_DIR / "symbol_stage0_index.json"
    if not v2_path.exists() or not s0_path.exists():
        print("  Warning: title_symbols_v2.json or symbol_stage0_index.json not found; skipping v2 bundle split.")
        return

    v2_raw = json.loads(v2_path.read_text(encoding="utf-8"))
    s0_titles = json.loads(s0_path.read_text(encoding="utf-8"))["titles"]
    v2_titles = v2_raw["titles"]

    upper_titles: dict[str, Any] = {}
    barony_shards: dict[str, dict[str, Any]] = defaultdict(dict)
    barony_shard_index: dict[str, str] = {}

    for tkey, rec in sorted(v2_titles.items()):
        compact = compact_symbol_record(rec)
        if rec["tier"] == "barony":
            s0_rec = s0_titles.get(tkey, {})
            emp = (s0_rec.get("hierarchy") or {}).get("empire") or "_unassigned"
            barony_shards[emp][tkey] = compact
            barony_shard_index[tkey] = emp
        else:
            upper_titles[tkey] = compact

    upper_payload = {
        "metadata": {
            "schema_version": v2_raw["metadata"]["schema_version"],
            "save_date": v2_raw["metadata"]["save_date"],
            "bundle": "upper",
            "title_count": len(upper_titles),
            "barony_total": len(barony_shard_index),
            "shard_count": len(barony_shards),
        },
        "titles": upper_titles,
    }
    upper_out = docs_data / "title_symbols_v2_upper.json"
    upper_out.write_text(json.dumps(upper_payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  Built title_symbols_v2_upper.json ({upper_out.stat().st_size / 1024 / 1024:.2f} MB, {len(upper_titles)} titles)")

    shards_dir = docs_data / "symbols_baronies"
    if shards_dir.exists():
        shutil.rmtree(shards_dir)
    shards_dir.mkdir(parents=True, exist_ok=True)

    total_shard_bytes = 0
    for emp_key, titles_dict in sorted(barony_shards.items()):
        shard_path = shards_dir / f"{emp_key}.json"
        shard_payload = {
            "shard": emp_key,
            "count": len(titles_dict),
            "titles": titles_dict,
        }
        shard_path.write_text(json.dumps(shard_payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        total_shard_bytes += shard_path.stat().st_size

    idx_path = shards_dir / "_index.json"
    idx_path.write_text(json.dumps(barony_shard_index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(
        f"  Built {len(barony_shards)} barony shards in docs/data/symbols_baronies/ "
        f"({total_shard_bytes / 1024 / 1024:.2f} MB total, _index.json {idx_path.stat().st_size / 1024:.1f} KB)"
    )


def main() -> None:
    print(f"Packaging web app to: {DOCS_DIR}")
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Copy web assets (HTML, CSS, JS)
    shutil.copy2(WEB_DIR / "index.html", DOCS_DIR / "index.html")
    if (WEB_DIR / "404.html").exists():
        shutil.copy2(WEB_DIR / "404.html", DOCS_DIR / "404.html")

    (DOCS_DIR / "css").mkdir(parents=True, exist_ok=True)
    shutil.copy2(WEB_DIR / "css" / "styles.css", DOCS_DIR / "css" / "styles.css")

    (DOCS_DIR / "js").mkdir(parents=True, exist_ok=True)
    for js_file in (WEB_DIR / "js").glob("*.js"):
        shutil.copy2(js_file, DOCS_DIR / "js" / js_file.name)

    if (WEB_DIR / "vendor").exists():
        if (DOCS_DIR / "vendor").exists():
            shutil.rmtree(DOCS_DIR / "vendor")
        shutil.copytree(WEB_DIR / "vendor", DOCS_DIR / "vendor")

    # 2. Copy production datasets
    docs_data = DOCS_DIR / "data"
    docs_data.mkdir(parents=True, exist_ok=True)

    required_datasets = [
        "ck3_counties.geojson",
        "ck3_baronies.geojson",
        "barony_resolutions.json",
        "barony_toponymic_profiles.json",
        "barony_coinage_rulers.json",
        "barony_physical_and_event_context.json",
        "barony_geography.json",
        "ck3_title_tree.json",
        "ck3_adjacencies.json",
        "sinosphere_hanzi_calques.json",
        "sinosphere_kanji_tarraconian.json",
        "sinosphere_title_calques.json",
        "saint_holding_imagery.json",
    ]
    for dset in required_datasets:
        src = DATA_DIR / dset
        if src.exists():
            print(f"  Copying {dset} ({src.stat().st_size / 1024 / 1024:.2f} MB)...")
            shutil.copy2(src, docs_data / dset)
        else:
            print(f"  Warning: {dset} not found in {DATA_DIR}")

    # 3. Build performance-split v2 title symbol bundles
    build_v2_symbol_bundles(docs_data)

    # 4. Add .nojekyll for GitHub Pages
    (DOCS_DIR / ".nojekyll").touch()

    print("Successfully built web app in docs/ for GitHub Pages!")


if __name__ == "__main__":
    main()

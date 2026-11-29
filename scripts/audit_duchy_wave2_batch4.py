#!/usr/bin/env python3
"""
scripts/audit_duchy_wave2_batch4.py

Audits all 113 Wave D2 Batch 4 independent duchy slugs across the Sinosphere
(e_zhongyuan: 22, e_liangyi: 14, e_jingyang: 17, e_yongliang: 16, e_lingnan: 8,
e_goryeo: 4, e_japan: 14, e_andong: 18) and builds the consolidated 47-empire
master duchy audit index.

Outputs:
  - 8 empire shards in data/duchy_anachronicity_audit/duchy_audit_<empire>.json
  - data/duchy_wave2_batch4_audit.json (combined Batch 4 bundle)
  - data/duchy_anachronicity_audit_master.json (merged Wave D0 + D1 + D2 = 970 duchies)
"""

import glob
import json
import os
import re
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
OUT_SHARD_DIR = os.path.join(DATA_DIR, "duchy_anachronicity_audit")

BATCH4_EMPIRES = (
    "e_zhongyuan",
    "e_liangyi",
    "e_jingyang",
    "e_yongliang",
    "e_lingnan",
    "e_goryeo",
    "e_japan",
    "e_andong",
)

CAPITAL_ALIASES = {
    "d_SW_puyudao": "Circuit variant of pre-867 capital county c_SW_puyuzhou (Fuyu).",
}

POST867_ANACHRONISMS = {
    # Song / Yuan China circuit renamings
    "d_jianning": "Southern Song 1162 CE Jianningfu; promote pre-867 capital county Stichtfrit.",
    "d_pinghai": "Northern Song 978 CE military circuit Pinghaijun; promote capital county Quangouwe.",
    "d_zhaoxin": "Northern Song 975 CE military circuit Zhaoxinjun; promote capital county Tschiangouwe.",
    "d_gansu": "Yuan 1281 CE province Gansu (compound of Ganzhou+Suzhou); promote capital county Gangouwe.",
    "d_jingjiang": "Southern Song 1133 CE Jingjiangfu; promote capital county Dschaogouwe.",
    "d_yongxing": "Northern Song 1041 CE Yongxingjun; promote Tang imperial capital county Jingdschao.",
    # Goryeo (10th c.) & Liao (10th-11th c.) post-867 circuits
    "d_bukgye": "10th-c. Goryeo Northern Border circuit (Bukgye); promote capital county Pjongjang.",
    "d_donggye": "10th-c. Goryeo Eastern Border circuit (Donggye); promote capital county Dunkelmêrgouwe.",
    "d_yukju": "10th-c. Goryeo Six Garrison Prefectures (Gangdong Yukju); inherit capital county v2.",
    "d_LIAO_dongjing": "10th-c. Liao Eastern Capital circuit (Dongjing); inherit capital county v2.",
    "d_LIAO_shangjing": "10th-c. Liao Supreme Capital circuit (Shangjing); inherit capital county v2.",
    "d_LIAO_zhongjing": "11th-c. Liao Central Capital circuit (Zhongjing, 1007 CE); inherit capital county v2.",
    "d_BAL_yeojintang": "Later Jurchen-era Manchurian label; promote pre-867 capital county Solbin.",
    "d_SW_qingxingan": "Modern Greater Khingan label; inherit capital county v2.",
    "d_yanyun_yuyi": "Post-938 CE Sixteen Prefectures (Yanyun) label; inherit capital county v2.",
}

STEM_OVERRIDES = {
    "d_BAL_southern_balhae": ("South Balhae", "Pre-867 Balhae southern maritime provinces (Namhae-bu)."),
    "d_BAL_amnok_jangryeong": ("Amnok", "Pre-867 Balhae Western Capital circuit Amnok-Jangryeong."),
    "d_BAL_anwon": ("Anwon", "Pre-867 Balhae Anwon-bu commandery."),
    "d_BAL_buyeo": ("Buyeo", "Pre-867 Balhae Buyeo-bu / Fuyu commandery."),
    "d_BAL_cheolli": ("Cheolli", "Pre-867 Balhae Cheolli-bu northern frontier commandery."),
    "d_BAL_dongpyeong": ("Dongpyeong", "Pre-867 Balhae Dongpyeong-bu commandery."),
    "d_BAL_hoewon": ("Hoewon", "Pre-867 Balhae Hoewon-bu commandery."),
    "d_BAL_moe_su": ("Makhil", "Pre-867 Balhae Mohe/Sumo river commandery."),
    "d_BAL_parhae": ("Balhae", "Pre-867 Balhae Supreme Capital heartland (Sanggyeong)."),
    "d_SW_ruzheguo": ("Ruzhe", "Tang-era Mohe/Jurchen precursor territory."),
    "d_SW_sushenguo": ("Sushen", "Classical/Tang Sushen / Mohe ancestral territory."),
    "d_liaoxi": ("Liaoxi", "Han/Tang Liaoxi frontier corridor."),
    "d_east_bando": ("East Bando", "Pre-867 eastern Bandō / Kantō circuit."),
    "d_west_bando": ("West Bando", "Pre-867 western Bandō / Kantō circuit."),
    "d_east_sanindo": ("East Sanindo", "Pre-867 Ritsuryo eastern San'indō circuit."),
    "d_west_sanindo": ("West Sanindo", "Pre-867 Ritsuryo western San'indō circuit."),
    "d_east_sanyodo": ("East Sanyodo", "Pre-867 Ritsuryo eastern San'yōdō circuit."),
    "d_west_sanyodo": ("West Sanyodo", "Pre-867 Ritsuryo western San'yōdō circuit."),
    "d_north_saikaido": ("North Saikaido", "Pre-867 Ritsuryo northern Saikaidō (Kyushu) circuit."),
    "d_south_saikaido": ("South Saikaido", "Pre-867 Ritsuryo southern Saikaidō (Kyushu) circuit."),
}


def clean_sino_duchy_stem(dk):
    s = dk[2:]
    s = re.sub(r"^(?:BAL|LIAO|SW)_", "", s)
    return " ".join(w.capitalize() for w in s.replace("_", " ").split())


def main():
    os.makedirs(OUT_SHARD_DIR, exist_ok=True)
    dp = json.load(open(os.path.join(DATA_DIR, "duchy_toponymic_profiles.json"), encoding="utf-8"))["duchies"]
    dpools = json.load(open(os.path.join(DATA_DIR, "duchy_areal_candidate_pools.json"), encoding="utf-8"))["duchies"]

    b4_keys = sorted(
        dk for dk, r in dp.items()
        if r["slug_match_class"] == "independent_duchy" and r["hierarchy"]["empire"] in BATCH4_EMPIRES
    )
    for k in set(CAPITAL_ALIASES) | set(POST867_ANACHRONISMS) | set(STEM_OVERRIDES):
        assert k in b4_keys, f"Curated key {k} not in Batch 4!"

    combined = {}
    by_empire = {e: {} for e in BATCH4_EMPIRES}
    cls_counts = Counter()
    track_counts = Counter()

    for dk in b4_keys:
        r = dp[dk]
        ek = r["hierarchy"]["empire"]
        cap = r["capital_county_profile"]

        if dk in CAPITAL_ALIASES:
            cls = "capital_alias"
            is867 = True
            basis = "capital_seat"
            track = "Track_D_Cap"
            stem = cap["v2_name"]
            rationale = CAPITAL_ALIASES[dk]
        elif dk in POST867_ANACHRONISMS:
            cls = "post867_anachronism"
            is867 = False
            basis = "anachronistic_post867"
            track = "Track_D_Cap"
            stem = cap["v2_name"]
            rationale = POST867_ANACHRONISMS[dk]
        elif dk in STEM_OVERRIDES:
            stem, rationale = STEM_OVERRIDES[dk]
            cls = "pre867_sinosphere_circuit"
            is867 = True
            basis = "sinosphere_prefecture"
            track = "Track_D_Sino"
        else:
            stem = clean_sino_duchy_stem(dk)
            cls = "pre867_sinosphere_circuit"
            is867 = True
            basis = "sinosphere_prefecture"
            track = "Track_D_Sino"
            rationale = f"Pre-867 Tang/Ritsuryo circuit/jiedushi ({stem}) across {ek}."

        cls_counts[cls] += 1
        track_counts[track] += 1

        rec = {
            "duchy": dk,
            "kingdom": r["hierarchy"]["kingdom"],
            "empire": ek,
            "capital_county": cap["county_key"],
            "capital_county_v2_name": cap["v2_name"],
            "classification": cls,
            "is_historical_at_867": is867,
            "duchy_basis": basis,
            "recommended_track": track,
            "canonical_pre867_stem": stem,
            "rationale": rationale,
            "top_areal_candidates": [
                {"stem": c["localisation_stem"], "category": c["category"], "score": c["duchy_areal_score"]}
                for c in dpools[dk]["candidates"][:3]
            ],
        }
        combined[dk] = rec
        by_empire[ek][dk] = rec

    for ek in BATCH4_EMPIRES:
        shard_cls = Counter(v["classification"] for v in by_empire[ek].values())
        shard_trk = Counter(v["recommended_track"] for v in by_empire[ek].values())
        shard_out = {
            "metadata": {
                "schema_version": "1.0.0",
                "empire": ek,
                "batch": "Wave D2 Batch 4 (Sinosphere)",
                "total_independent_duchies": len(by_empire[ek]),
                "classification_counts": dict(sorted(shard_cls.items())),
                "recommended_track_counts": dict(sorted(shard_trk.items())),
            },
            "duchies": by_empire[ek],
        }
        with open(os.path.join(OUT_SHARD_DIR, f"duchy_audit_{ek}.json"), "w", encoding="utf-8") as f:
            json.dump(shard_out, f, ensure_ascii=False, indent=2)

    combined_out = {
        "metadata": {
            "schema_version": "1.0.0",
            "batch": "Wave D2 Batch 4 (Sinosphere)",
            "empires": list(BATCH4_EMPIRES),
            "total_independent_duchies": len(combined),
            "classification_counts": dict(sorted(cls_counts.items())),
            "recommended_track_counts": dict(sorted(track_counts.items())),
        },
        "duchies": combined,
    }
    comb_path = os.path.join(DATA_DIR, "duchy_wave2_batch4_audit.json")
    with open(comb_path, "w", encoding="utf-8") as f:
        json.dump(combined_out, f, ensure_ascii=False, indent=2)

    # =========================================================================
    # Build Master Consolidated Duchy Audit (47 empires, all 970 duchies)
    # =========================================================================
    wave1 = json.load(open(os.path.join(DATA_DIR, "duchy_wave1_constituent_audit.json"), encoding="utf-8"))["duchies"]
    shard_files = sorted(glob.glob(os.path.join(OUT_SHARD_DIR, "duchy_audit_e_*.json")))
    all_wave2 = {}
    for sf in shard_files:
        all_wave2.update(json.load(open(sf, encoding="utf-8"))["duchies"])

    expected_indep = {dk for dk, r in dp.items() if r["slug_match_class"] == "independent_duchy"}
    assert set(all_wave2.keys()) == expected_indep, (
        f"Global Duchy Wave 2 parity error! missing={len(expected_indep - set(all_wave2))}, "
        f"extra={len(set(all_wave2) - expected_indep)}"
    )
    assert len(shard_files) == 47, f"Expected 47 empire shards, found {len(shard_files)}"

    dyn_count = sum(1 for r in dp.values() if r["slug_match_class"] == "dynamic_x_script")
    cap_count = sum(1 for r in dp.values() if r["slug_match_class"] in ("exact_capital_county", "prefixed_capital_county"))

    global_tracks = Counter()
    global_tracks["Track_D_Dynamic"] += dyn_count
    global_tracks["Track_D_Cap"] += cap_count
    for r in wave1.values():
        global_tracks[r["recommended_track"]] += 1
    for r in all_wave2.values():
        global_tracks[r["recommended_track"]] += 1

    master_out = {
        "metadata": {
            "schema_version": "1.0.0",
            "description": "Master consolidated duchy anachronicity & routing audit covering all 47 empires (970 duchies).",
            "total_empires_sharded": len(shard_files),
            "total_duchies_covered": dyn_count + cap_count + len(wave1) + len(all_wave2),
            "dynamic_x_script_duchies": dyn_count,
            "wave_d0_capital_matches": cap_count,
            "wave_d1_constituent_matches": len(wave1),
            "wave_d2_independent_slugs": len(all_wave2),
            "wave_d2_classification_counts": dict(sorted(Counter(v["classification"] for v in all_wave2.values()).items())),
            "global_recommended_track_counts": dict(sorted(global_tracks.items())),
        },
        "wave_d1_constituent_duchies": wave1,
        "wave_d2_independent_duchies": all_wave2,
    }
    master_path = os.path.join(DATA_DIR, "duchy_anachronicity_audit_master.json")
    with open(master_path, "w", encoding="utf-8") as f:
        json.dump(master_out, f, ensure_ascii=False, indent=2)

    print(f"Wrote {comb_path} ({os.path.getsize(comb_path)/1024:.1f} KB) + {len(BATCH4_EMPIRES)} empire shards.")
    print(f"Wrote {master_path} ({os.path.getsize(master_path)/1024:.1f} KB) — 47/47 empire shards verified!")
    print(json.dumps(master_out["metadata"], indent=2))


if __name__ == "__main__":
    main()

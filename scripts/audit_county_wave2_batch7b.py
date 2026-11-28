#!/usr/bin/env python3
"""
scripts/audit_county_wave2_batch7b.py

Audits all 117 Wave 2 Batch 7B independent county slugs across Korea, Japan &
Manchuria (e_goryeo: 13, e_japan: 55, e_andong: 49), and verifies complete
47-empire parity across all 1,340 Wave 2 independent county slugs.

Outputs:
  - 3 empire shards in data/county_anachronicity_audit/county_audit_<empire>.json
  - data/county_wave2_batch7b_audit.json (combined Batch 7B bundle)
  - data/county_anachronicity_audit_master.json (merged Wave 1 + all 7 Wave 2 batches)
"""

import glob
import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
OUT_SHARD_DIR = os.path.join(DATA_DIR, "county_anachronicity_audit")

BATCH7B_EMPIRES = ("e_goryeo", "e_japan", "e_andong")

# Curated classifications for e_goryeo (13) and e_andong (49); all 55 e_japan
# independent slugs are pre-867 Ritsuryo kuni (701 CE Taiho Code).
CURATED_GORYEO_ANDONG = {
    # =========================================================================
    # e_goryeo (13)
    # =========================================================================
    "c_BAL_fengzhou": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix/number variant of post-867 capital b_Liao_Fengzhou4."),
    "c_andong": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_Goryeo_Gyeongsang_Andong (restored Widschinveste)."),
    "c_guemju": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_Goryeo_Gyeongsang_Guemju (Garakguch)."),
    "c_gyeongju": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_Goryeo_Gyeongsang_Gyeongju (Saro-Guch)."),
    "c_hamyang": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_Goryeo_Gyeongsang_Hamyang (Socham-Gun)."),
    "c_ilseon": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of pre-867 capital b_Goryeo_Gyeongsang_Ilseon (Eêngûte)."),
    "c_jinju": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_Goryeo_Gyeongsang_Jinju (Tschôngdschu)."),
    "c_sangju": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of pre-867 capital b_Goryeo_Gyeongsang_Sangju (Sangdschu)."),
    "c_ulju": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_Goryeo_Gyeongsang_Ulju (Gulhwa-Hjôn)."),
    "c_ulleong": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Orthographic variant of capital b_Goryeo_Donggye_Ulleung (Usan-Guch)."),
    "c_BAL_namhae": ("pre867_sinosphere_prefecture", True, "sinosphere_prefecture", "Track_C_Sino", "Namhae", "Pre-867 Balhae Southern Capital superior prefecture Namhae-bu (南海府)."),
    "c_BAL_northyongwon": ("pre867_sinosphere_prefecture", True, "sinosphere_prefecture", "Track_C_Sino", "Yongwon", "Pre-867 Balhae Eastern Capital superior prefecture Yongwon-bu (龍原府)."),
    "c_BAL_southyongwon": ("pre867_sinosphere_prefecture", True, "sinosphere_prefecture", "Track_C_Cap", None, "Directional split of Yongwon; promote pre-867 Balhae capital b_Liao_Dongjing (Ôsthôfstat)."),

    # =========================================================================
    # e_andong (49)
    # =========================================================================
    # --- Capital aliases ---
    "c_BAL_anbyeon": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Balhae Anbyeon-bu matching pre-867 capital b_EMan_Anzhou (Fridgouwe)."),
    "c_BAL_changchun": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Number-stripped alias of capital b_Liao_Changchun2."),
    "c_BAL_dongju": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Korean reading of pre-867 capital b_Liao_Tongzhou2 (Kopergouwe)."),
    "c_BAL_dongpyeong_yizhou": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Compound alias of pre-867 capital b_EMan_Yizhou (Jidschou)."),
    "c_BAL_fuzhou": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Number-stripped alias of pre-867 capital b_Liao_Fuzhou2 (Stüttegouwe)."),
    "c_BAL_jeongni": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Balhae Jeongni-bu matching pre-867 capital b_EMan_Dingzhou (Festgouwe)."),
    "c_BAL_makhil": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Balhae Makhil-bu matching pre-867 capital b_Liao_Mozhou (Mâkgouwe)."),
    "c_BAL_sokju": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Korean reading of pre-867 capital b_Liao_Suzhou2 (Sûkflôzgouwe)."),
    "c_BAL_yeongju": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Korean reading of pre-867 capital b_Liao_Yingzhou (Jînggouwe)."),
    "c_LIAO_dalian": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_FIC_Liao_Dalinuor."),
    "c_LIAO_horqinan": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Suffix variant of capital b_FIC_Liao_Horqin."),
    "c_LIAO_ulagaian": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Variant of capital b_FIC_Liao_Ulanulagai."),
    "c_LIAO_wuzhou": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Number-stripped alias of capital b_Liao_Wuzhou2."),
    "c_SW_huangtouguo": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Mod-prefixed alias of capital b_FIC_Amur_Jiahuangtou."),
    "c_SW_luotuoguo": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Mod-prefixed alias of capital b_FIC_Amur_Jialuotuo."),
    "c_SW_shanbeiguo": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Mod-prefixed alias of capital b_FIC_Amur_Jiashanbei."),
    "c_eman_vanda": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_fic_eman_vandarin."),
    "c_lxj_huanzhou": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_cirlxj_huanzhou."),
    "c_lxj_yangchengzhou": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Suffix variant of capital b_cirlxj_yangcheng."),
    # --- Pre-867 Balhae, Tang, Buyeo & Liaoxi prefectures ---
    "c_BAL_east_amnok": ("pre867_sinosphere_prefecture", True, "sinosphere_prefecture", "Track_C_Sino", "Amnok", "Pre-867 Balhae Western Capital superior prefecture Amnok-bu (鴨淥府)."),
    "c_BAL_east_jangryeong": ("pre867_sinosphere_prefecture", True, "sinosphere_prefecture", "Track_C_Sino", "Jangryeong", "Pre-867 Balhae superior prefecture Jangryeong-bu (長嶺府)."),
    "c_BAL_heuksu_anwon": ("pre867_sinosphere_prefecture", True, "sinosphere_prefecture", "Track_C_Sino", "Anwon", "Pre-867 Balhae Heishui/Anwon superior prefecture (安遠府)."),
    "c_BAL_solbin": ("pre867_sinosphere_prefecture", True, "sinosphere_prefecture", "Track_C_Sino", "Solbin", "Pre-867 Balhae superior prefecture Solbin-bu (率賓府)."),
    "c_BAL_west_amnok": ("pre867_sinosphere_prefecture", True, "sinosphere_prefecture", "Track_C_Cap", None, "Western Amnok split; promote pre-867 capital b_Liao_Zhengzhou (Rechtgouwe)."),
    "c_BAL_west_hyeondeok": ("pre867_sinosphere_prefecture", True, "sinosphere_prefecture", "Track_C_Sino", "Hyeondeok", "Pre-867 Balhae Central Capital superior prefecture Hyeondeok-bu (顯德府)."),
    "c_BAL_west_jangryeong": ("pre867_sinosphere_prefecture", True, "sinosphere_prefecture", "Track_C_Cap", None, "Western Jangryeong split; promote pre-867 capital b_Liao_Hezhou (Flôzgouwe)."),
    "c_BAL_yongcheon": ("pre867_sinosphere_prefecture", True, "sinosphere_prefecture", "Track_C_Sino", "Yongcheon", "Pre-867 Balhae Supreme Capital superior prefecture Yongcheon-bu (龍泉府)."),
    "c_SW_damoguo": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Damolou", "Tang-era Damolou / Buyeo-descended Manchurian polity."),
    "c_SW_puyuzhou": ("pre867_sinosphere_prefecture", True, "sinosphere_prefecture", "Track_C_Sino", "Fuyu", "Pre-867 Balhae superior prefecture Buyeo-bu / Fuyu (扶餘府)."),
    "c_lnj_liaoxi": ("pre867_sinosphere_prefecture", True, "sinosphere_prefecture", "Track_C_Sino", "Liaoxi", "Han/Tang commandery & corridor Liaoxi (遼西)."),
    "c_woye": ("pre867_sinosphere_prefecture", True, "sinosphere_prefecture", "Track_C_Sino", "Wozhou", "Ancient/Tang Woye / Wozhou prefecture (沃州)."),
    # --- Post-867 / Qing / mod directional Manchurian slugs ---
    "c_BAL_central_hoewon": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod directional split of Hoewon; inherit regenerated capital v2."),
    "c_BAL_east_hoewon": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod directional split of Hoewon; inherit regenerated capital v2."),
    "c_BAL_east_hyeondeok": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod directional split of Hyeondeok; inherit regenerated capital v2."),
    "c_BAL_north_anbyeon": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod directional split of Anbyeon; inherit regenerated capital v2."),
    "c_BAL_north_anwon": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod directional split of Anwon; inherit regenerated capital v2."),
    "c_BAL_south_hoewon": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod directional split of Hoewon; inherit regenerated capital v2."),
    "c_BAL_west_cheolli": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod directional split of Cheolli; inherit regenerated capital v2."),
    "c_BAL_west_makhil": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod directional split of Makhil; inherit regenerated capital v2 (Sumoschui)."),
    "c_LIAO_heicaoan": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined Liao county slug; inherit regenerated capital v2."),
    "c_SW_dongruzhe": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined Manchurian county slug; inherit regenerated capital v2."),
    "c_SW_heilonghean": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined Amur county slug; inherit regenerated capital v2."),
    "c_SW_nabeiguo": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined Nenjiang county slug; inherit regenerated capital v2."),
    "c_SW_xinghuangtou": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined Shiwei county slug; inherit regenerated capital v2."),
    "c_SW_xingnabei": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined Xianbei county slug; inherit regenerated capital v2."),
    "c_lnj_liaoxibei": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod directional split of Liaoxi; inherit regenerated capital v2."),
    "c_lxj_yuyidong": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined frontier county slug; inherit regenerated capital v2."),
    "c_lzj_chengde": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Qing 1703 CE Chengde (Rehe) imperial summer resort; inherit capital v2."),
    "c_lzj_chengdexi": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Qing 1703 CE Chengde directional split; inherit capital v2 (Jûndûschânklûse)."),
}


def main():
    os.makedirs(OUT_SHARD_DIR, exist_ok=True)
    prof = json.load(open(os.path.join(DATA_DIR, "county_toponymic_profiles.json"), encoding="utf-8"))["counties"]
    pools = json.load(open(os.path.join(DATA_DIR, "county_areal_candidate_pools.json"), encoding="utf-8"))["counties"]

    b7b_keys = sorted(
        ck for ck, r in prof.items()
        if r["slug_match_class"] == "independent_county" and r["hierarchy"]["empire"] in BATCH7B_EMPIRES
    )
    non_jp = [ck for ck in b7b_keys if prof[ck]["hierarchy"]["empire"] != "e_japan"]
    missing = set(non_jp) - set(CURATED_GORYEO_ANDONG.keys())
    extra = set(CURATED_GORYEO_ANDONG.keys()) - set(non_jp)
    assert not missing and not extra, f"Batch 7B parity error! missing={missing}, extra={extra}"

    combined = {}
    by_empire = {e: {} for e in BATCH7B_EMPIRES}
    cls_counts = Counter()
    track_counts = Counter()

    for ck in b7b_keys:
        r = prof[ck]
        ek = r["hierarchy"]["empire"]
        cap = r["capital_profile"]

        if ek == "e_japan":
            stem = ck[2:].capitalize()
            cls = "pre867_sinosphere_prefecture"
            is867 = True
            basis = "sinosphere_prefecture"
            track = "Track_C_Sino"
            rationale = (
                f"Pre-867 Ritsuryo kuni province ({stem}, codified 701 CE Taiho Code) "
                f"distinct from seat gun {r['capital_barony']} ({cap['v2_name']})."
            )
        else:
            cls, is867, basis, track, override_stem, rationale = CURATED_GORYEO_ANDONG[ck]
            stem = override_stem if override_stem is not None else cap["v2_name"]

        cls_counts[cls] += 1
        track_counts[track] += 1

        rec = {
            "county": ck,
            "empire": ek,
            "duchy": r["hierarchy"]["duchy"],
            "capital_barony": r["capital_barony"],
            "capital_v2_name": cap["v2_name"],
            "capital_hanzi": cap["b_hanzi"],
            "capital_is_historical_867": cap["is_historical_867"],
            "classification": cls,
            "is_historical_at_867": is867,
            "county_basis": basis,
            "recommended_track": track,
            "canonical_pre867_stem": stem,
            "rationale": rationale,
            "top_areal_candidates": [
                {"stem": c["localisation_stem"], "category": c["category"], "score": c["areal_score"]}
                for c in pools[ck]["candidates"][:3]
            ],
        }
        combined[ck] = rec
        by_empire[ek][ck] = rec

    for ek in BATCH7B_EMPIRES:
        shard_cls = Counter(v["classification"] for v in by_empire[ek].values())
        shard_trk = Counter(v["recommended_track"] for v in by_empire[ek].values())
        shard_out = {
            "metadata": {
                "schema_version": "1.0.0",
                "empire": ek,
                "batch": "Wave 2 Batch 7B (Korea, Japan & Manchuria)",
                "total_independent_counties": len(by_empire[ek]),
                "classification_counts": dict(sorted(shard_cls.items())),
                "recommended_track_counts": dict(sorted(shard_trk.items())),
            },
            "counties": by_empire[ek],
        }
        with open(os.path.join(OUT_SHARD_DIR, f"county_audit_{ek}.json"), "w", encoding="utf-8") as f:
            json.dump(shard_out, f, ensure_ascii=False, indent=2)

    combined_out = {
        "metadata": {
            "schema_version": "1.0.0",
            "batch": "Wave 2 Batch 7B (Korea, Japan & Manchuria)",
            "empires": list(BATCH7B_EMPIRES),
            "total_independent_counties": len(combined),
            "classification_counts": dict(sorted(cls_counts.items())),
            "recommended_track_counts": dict(sorted(track_counts.items())),
        },
        "counties": combined,
    }
    comb_path = os.path.join(DATA_DIR, "county_wave2_batch7b_audit.json")
    with open(comb_path, "w", encoding="utf-8") as f:
        json.dump(combined_out, f, ensure_ascii=False, indent=2)

    # =========================================================================
    # Build Master Consolidated County Audit (Wave 1 + All 47 Empire Shards)
    # =========================================================================
    wave1 = json.load(open(os.path.join(DATA_DIR, "county_wave1_subbarony_audit.json"), encoding="utf-8"))["counties"]
    shard_files = sorted(glob.glob(os.path.join(OUT_SHARD_DIR, "county_audit_e_*.json")))
    all_wave2 = {}
    for sf in shard_files:
        all_wave2.update(json.load(open(sf, encoding="utf-8"))["counties"])

    expected_indep = {ck for ck, r in prof.items() if r["slug_match_class"] == "independent_county"}
    assert set(all_wave2.keys()) == expected_indep, (
        f"Global Wave 2 parity error! missing={len(expected_indep - set(all_wave2))}, "
        f"extra={len(set(all_wave2) - expected_indep)}"
    )
    assert len(shard_files) == 47, f"Expected 47 empire shards, found {len(shard_files)}"

    global_track_counts = Counter()
    # Wave 0 (1,993 exact/prefixed capital matches) -> Track_C_Cap
    wave0_count = sum(1 for r in prof.values() if r["slug_match_class"] in ("exact_capital", "prefixed_capital"))
    global_track_counts["Track_C_Cap"] += wave0_count
    for r in wave1.values():
        global_track_counts[r["recommended_track"]] += 1
    for r in all_wave2.values():
        global_track_counts[r["recommended_track"]] += 1

    master_out = {
        "metadata": {
            "schema_version": "1.0.0",
            "description": "Master consolidated county anachronicity & routing audit covering all 47 empires (Wave 0 + Wave 1 + Wave 2 Batches 1-7B = 3,476 counties).",
            "total_empires_sharded": len(shard_files),
            "total_counties_covered": wave0_count + len(wave1) + len(all_wave2),
            "wave0_capital_matches": wave0_count,
            "wave1_subbarony_matches": len(wave1),
            "wave2_independent_slugs": len(all_wave2),
            "wave2_classification_counts": dict(sorted(Counter(v["classification"] for v in all_wave2.values()).items())),
            "global_recommended_track_counts": dict(sorted(global_track_counts.items())),
        },
        "wave1_subbarony_counties": wave1,
        "wave2_independent_counties": all_wave2,
    }
    master_path = os.path.join(DATA_DIR, "county_anachronicity_audit_master.json")
    with open(master_path, "w", encoding="utf-8") as f:
        json.dump(master_out, f, ensure_ascii=False, indent=2)

    print(f"Wrote {comb_path} ({os.path.getsize(comb_path)/1024:.1f} KB) + 3 empire shards.")
    print(f"Wrote {master_path} ({os.path.getsize(master_path)/1024:.1f} KB) — 47/47 empire shards verified!")
    print(json.dumps(master_out["metadata"], indent=2))


if __name__ == "__main__":
    main()
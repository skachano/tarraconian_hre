#!/usr/bin/env python3
"""
scripts/audit_county_wave2_batch7a.py

Audits all 316 Wave 2 Batch 7A independent county slugs across China Proper
(e_zhongyuan: 79, e_liangyi: 77, e_jingyang: 72, e_yongliang: 47, e_lingnan: 41).

Outputs:
  - 5 empire shards in data/county_anachronicity_audit/county_audit_<empire>.json
  - data/county_wave2_batch7a_audit.json (combined Batch 7A bundle)
"""

import json
import os
import re
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
OUT_SHARD_DIR = os.path.join(DATA_DIR, "county_anachronicity_audit")

BATCH7A_EMPIRES = (
    "e_zhongyuan",
    "e_liangyi",
    "e_jingyang",
    "e_yongliang",
    "e_lingnan",
)

# Exact capital aliases (numbered suffix _1/_2, underscore, or CK3 typo)
CAPITAL_ALIASES = {
    "c_buri": "Numbered suffix variant of pre-867 capital b_buri_2.",
    "c_chengji": "Numbered suffix variant of pre-867 capital b_chengji_1.",
    "c_dali": "Numbered suffix variant of post-867 capital b_dali_1 (Nanzhao capital Yangjumie).",
    "c_huichuan": "Numbered suffix variant of pre-867 capital b_huichuan_1.",
    "c_shangxi": "Orthographic variant of capital b_shanxi (Xizhou).",
    "c_shicheng": "Numbered suffix variant of pre-867 capital b_shicheng_1.",
    "c_weiyuan": "Numbered suffix variant of pre-867 capital b_weiyuan_1.",
    "c_wulong": "Numbered suffix variant of pre-867 capital b_wulong_1.",
    "c_yanchuan": "Numbered suffix variant of pre-867 capital b_yanchuan_1.",
    "c_yinzhou_1": "Numbered suffix variant of pre-867 capital b_yinzhou.",
    "c_jian_an": "Underscore variant of pre-867 capital b_jianan.",
    "c_liyang": "Numbered suffix variant of pre-867 capital b_liyang_1.",
    "c_liyang_2": "Numbered suffix variant of pre-867 capital b_liyang.",
    "c_xin_an": "Underscore variant of pre-867 capital b_xinan.",
    "c_xiaoguan": "Typo variant of pre-867 frontier pass capital b_xioaguan.",
    "c_zhenwu_1": "Numbered suffix variant of capital b_zhenwu.",
    "c_lidong": "Typo variant of capital b_liodong.",
    "c_shukunzhou": "Prefectural suffix variant of capital b_shukun.",
    "c_wanan": "Numbered suffix variant of pre-867 capital b_wanan_1.",
}

# Verified post-867 Song / Liao / Jin / Western Xia / Yuan / Ming / modern renamings
# Format: county_key -> (rationale, override_track_or_None, override_stem_or_None)
POST867_ANACHRONISMS = {
    # e_zhongyuan
    "c_datong_2": ("Liao renamed Yunzhou to Datong in 1044 CE; capital b_yunzhong already restored to Wolchengouwe (Yunzhou).", "Track_C_Cap", None),
    "c_fuzhou": ("Post-867 Ordos frontier prefecture; inherit regenerated capital v2.", "Track_C_Cap", None),
    "c_hongzhou_2": ("Liao 10th-c. prefecture Hongzhou; inherit regenerated capital v2.", "Track_C_Cap", None),
    "c_huaining": ("Song 1119 CE renaming of Tang Chenzhou (陳州) to Huainingfu; promote pre-867 capital b_wanqiu.", "Track_C_Cap", None),
    "c_longde": ("Song 1104 CE renaming of Tang Luzhou (潞州) to Longdefu; promote pre-867 capital b_shangdang.", "Track_C_Cap", None),
    "c_lxj_yunneizhou": ("Liao 10th-c. frontier prefecture Yunneizhou; promote pre-867 Tang capital b_cirlxj_zhenwu.", "Track_C_Cap", None),
    "c_qingshan": ("Post-867 frontier garrison county; inherit regenerated capital v2.", "Track_C_Cap", None),
    # e_liangyi
    "c_guzhou": ("Post-867 Miao frontier prefecture; inherit regenerated capital v2.", "Track_C_Cap", None),
    "c_shaoqing": ("Southern Song 1228 CE renaming of Tang Qianzhou to Shaoqingfu; promote pre-867 capital b_xizhou.", "Track_C_Cap", None),
    "c_suining": ("Northern Song 1115 CE renaming of Tang Suizhou (遂州) to Suiningfu; promote pre-867 capital b_fangyi.", "Track_C_Cap", None),
    "c_tongchuan": ("Northern Song 1118 CE renaming of Tang Zizhou (梓州) to Tongchuanfu; promote pre-867 capital b_qi_1.", "Track_C_Cap", None),
    "c_zuining": ("Post-867 Yunnan prefecture name; inherit regenerated capital v2 (Luôdschiâhû).", "Track_C_Cap", None),
    # e_jingyang
    "c_funing": ("Yuan 1286 CE prefecture Funingzhou; promote pre-867 capital b_changxi.", "Track_C_Cap", None),
    "c_jianchang": ("Northern Song 979 CE military prefecture Jianchangjun; promote pre-867 capital b_nancheng.", "Track_C_Cap", None),
    "c_linjiang": ("Northern Song 992 CE military prefecture Linjiangjun; inherit regenerated capital v2.", "Track_C_Cap", None),
    "c_nanan": ("Northern Song 990 CE military prefecture Nan'anjun; promote pre-867 capital b_dayu.", "Track_C_Cap", None),
    "c_nanjian": ("Southern Tang 946 CE prefecture Nanjianzhou; inherit regenerated capital v2.", "Track_C_Cap", None),
    "c_nankang": ("Northern Song 982 CE military prefecture Nankangjun; promote pre-867 capital b_duchang.", "Track_C_Cap", None),
    "c_ningduzhou": ("Yuan 1297 CE prefecture Ningduzhou; promote pre-867 capital b_yudu.", "Track_C_Cap", None),
    "c_xiuzhou": ("Wuyue 940 CE prefecture Xiuzhou (Jiaxing); promote pre-867 capital b_jiaxing.", "Track_C_Cap", None),
    "c_yunyang": ("Ming 1476 CE prefecture Yunyangfu; promote pre-867 capital b_xunyang.", "Track_C_Cap", None),
    # e_yongliang
    "c_keyimen": ("Post-867 frontier county slug; inherit regenerated capital v2.", "Track_C_Cap", None),
    "c_langshan": ("Post-867 frontier mountain garrison; inherit regenerated capital v2.", "Track_C_Cap", None),
    "c_qingyang": ("Northern Song 1117 CE renaming of Tang Qingzhou to Qingyangfu; promote pre-867 capital b_anhua.", "Track_C_Cap", None),
    "c_tengger": ("Later Mongolic desert name (Tengger); inherit regenerated capital v2 (Dalwazzer).", "Track_C_Cap", None),
    "c_tongcheng": ("Post-867 frontier county slug; inherit regenerated capital v2.", "Track_C_Cap", None),
    "c_xingqing": ("Western Xia 1038 CE imperial capital name Xingqingfu; promote pre-867 capital b_shunzheng.", "Track_C_Cap", None),
    "c_xiningzhou": ("Northern Song 1104 CE renaming of Tang Shanzhou (鄯州) to Xiningzhou; promote pre-867 capital b_huangshui.", "Track_C_Cap", None),
    "c_yan_an": ("Northern Song 1089 CE renaming of Tang Yanzhou (延州) to Yan'anfu; promote pre-867 capital b_fushi.", "Track_C_Cap", None),
    "c_yaozhou": ("Later Tang 906 CE prefecture Yaozhou; promote pre-867 capital b_huayuan.", "Track_C_Cap", None),
    # e_lingnan
    "c_huizhou_1": ("Northern Song 1020 CE renaming of Tang Xunzhou/Zhenzhou to Huizhou; promote pre-867 capital b_guishan.", "Track_C_Cap", None),
    "c_meizhou_1": ("Northern Song 971 CE renaming of Jingzhou to Meizhou; promote pre-867 capital b_chengxiang.", "Track_C_Cap", None),
    "c_qingyuan": ("Southern Song 1165 CE renaming of Tang Yizhou to Qingyuanfu; promote pre-867 capital b_longshui.", "Track_C_Cap", None),
    "c_xiangshan": ("Southern Song 1152 CE county Xiangshan; promote pre-867 capital b_yangshou.", "Track_C_Cap", None),
    "c_yingde": ("Southern Song 1195 CE renaming of Yingzhou to Yingdefu; promote pre-867 capital b_zhenyang.", "Track_C_Cap", None),
}


def clean_sino_stem(ck):
    """Strip c_, regional prefix (lxj_), and trailing disambiguator (_1, _2, etc.)."""
    s = ck[2:]
    s = re.sub(r"^lxj_", "", s)
    s = re.sub(r"_\d+$", "", s)
    # Fix known CK3 typo c_xinhzou -> Xinzhou
    if s == "xinhzou":
        s = "xinzhou"
    return " ".join(w.capitalize() for w in s.replace("_", " ").split())


def main():
    os.makedirs(OUT_SHARD_DIR, exist_ok=True)
    prof = json.load(open(os.path.join(DATA_DIR, "county_toponymic_profiles.json"), encoding="utf-8"))["counties"]
    pools = json.load(open(os.path.join(DATA_DIR, "county_areal_candidate_pools.json"), encoding="utf-8"))["counties"]

    b7a_keys = sorted(
        ck for ck, r in prof.items()
        if r["slug_match_class"] == "independent_county" and r["hierarchy"]["empire"] in BATCH7A_EMPIRES
    )
    # Sanity check that all curated keys exist in b7a_keys
    for k in set(CAPITAL_ALIASES) | set(POST867_ANACHRONISMS):
        assert k in b7a_keys, f"Curated key {k} not found in Batch 7A!"

    combined = {}
    by_empire = {e: {} for e in BATCH7A_EMPIRES}
    cls_counts = Counter()
    track_counts = Counter()

    for ck in b7a_keys:
        r = prof[ck]
        ek = r["hierarchy"]["empire"]
        cap = r["capital_profile"]

        if ck in CAPITAL_ALIASES:
            cls = "capital_alias"
            is867 = bool(cap["is_historical_867"])
            basis = "capital_seat"
            track = "Track_C_Cap"
            stem = cap["v2_name"]
            rationale = CAPITAL_ALIASES[ck]
        elif ck in POST867_ANACHRONISMS:
            rationale, track, override_stem = POST867_ANACHRONISMS[ck]
            cls = "post867_anachronism"
            is867 = False
            basis = "anachronistic_post867"
            stem = override_stem if override_stem is not None else cap["v2_name"]
        else:
            cls = "pre867_sinosphere_prefecture"
            is867 = True
            basis = "sinosphere_prefecture"
            track = "Track_C_Sino"
            stem = clean_sino_stem(ck)
            rationale = (
                f"Pre-867 Tang/Nanzhao administrative prefecture ({stem}) distinct from seat xian "
                f"{r['capital_barony']} ({cap['v2_name']}); route to Track_C_Sino Procedure 1 calquing."
            )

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

    for ek in BATCH7A_EMPIRES:
        shard_cls = Counter(v["classification"] for v in by_empire[ek].values())
        shard_trk = Counter(v["recommended_track"] for v in by_empire[ek].values())
        shard_out = {
            "metadata": {
                "schema_version": "1.0.0",
                "empire": ek,
                "batch": "Wave 2 Batch 7A (China Proper)",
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
            "batch": "Wave 2 Batch 7A (China Proper)",
            "empires": list(BATCH7A_EMPIRES),
            "total_independent_counties": len(combined),
            "classification_counts": dict(sorted(cls_counts.items())),
            "recommended_track_counts": dict(sorted(track_counts.items())),
        },
        "counties": combined,
    }
    comb_path = os.path.join(DATA_DIR, "county_wave2_batch7a_audit.json")
    with open(comb_path, "w", encoding="utf-8") as f:
        json.dump(combined_out, f, ensure_ascii=False, indent=2)

    print(f"Wrote {comb_path} ({os.path.getsize(comb_path)/1024:.1f} KB) + {len(BATCH7A_EMPIRES)} empire shards.")
    print(json.dumps(combined_out["metadata"], indent=2))


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
scripts/audit_duchy_wave2_batch3.py

Audits all 194 Wave D2 Batch 3 independent duchy slugs across Greater Iran,
Central Asia, Steppe, Tibet, South Asia & Southeast Asia (17 empires).

Outputs:
  - 17 empire shards in data/duchy_anachronicity_audit/duchy_audit_<empire>.json
  - data/duchy_wave2_batch3_audit.json (combined Batch 3 bundle)
"""

import json
import os
import re
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
OUT_SHARD_DIR = os.path.join(DATA_DIR, "duchy_anachronicity_audit")

BATCH3_EMPIRES = (
    "e_tartaria",
    "e_mongolia",
    "e_turan",
    "e_caspian-pontic_steppe",
    "e_persia",
    "e_volga-ural",
    "e_siberia",
    "e_kirghiz_khanate",
    "e_amur",
    "e_tibet",
    "e_rajastan",
    "e_srivijaya",
    "e_deccan",
    "e_bengal",
    "e_nusantara",
    "e_suvarnabhumi",
    "e_kambuja",
)

# Explicit capital aliases -> Track_D_Cap
CAPITAL_ALIASES = {
    "d_osrushana": "Spelling variant of pre-867 capital county c_oshrusana (Osruschana).",
    "d_gobi_ongi": "Short stem of capital county c_gobi_ongi_gol (Ongi).",
    "d_tannu_ola": "Range name matching capital county c_central_tannu (Tannu).",
    "d_kurmanchal": "Sanskrit name of pre-867 capital county c_kumaon (Kumaon).",
    "d_lahore": "Modern spelling of capital county c_lahur.",
    "d_BOR_barune": "Old Malay form of capital county c_BOR_brunei.",
    "d_MAL_langkasuka": "Matches capital county c_MAL_patani (resolved Langkasuka).",
    "d_handumans": "Medieval spelling of pre-867 capital county c_andamans (Andaman).",
    "d_ruhunu": "Sinhalese form of pre-867 capital county c_rohana (Rohana).",
    "d_vengi": "Short stem of pre-867 capital county c_vengipura (Vengipure).",
    "d_warangal": "Matches capital county c_orangallu (post-867 Kakatiya).",
    "d_PHI_cagayan": "Short stem of pre-867 capital county c_PHI_cagayan_valley (Cagayan).",
    "d_yongchang": "Short stem of pre-867 capital county c_yongchang_yongchang (Yongtschang).",
}

# Explicit post-867 anachronisms -> Track_D_Cap
POST867_ANACHRONISMS = {
    # Steppe / Mongolia / Siberia / Kirghiz
    "d_kentarlau": "Modern Kazakh highland name; inherit capital county v2.",
    "d_kokturgay": "Mod-coined steppe compound; inherit capital county v2.",
    "d_naiman_gobi": "Post-11th-c. Naiman confederation; inherit capital county v2.",
    "d_qyzylsaryarka": "Mod directional compound; inherit capital county v2.",
    "d_EM_wajiezi": "Later Ming/Jurchen tribal term; inherit capital county v2.",
    "d_blue_khakassia": "Modern 20th-c. ethnonym Khakassia; inherit capital county v2.",
    "d_em_wuguguo": "Liao-era 10th-c. Wugu confederation; inherit capital county v2.",
    "d_gobi_dadaels": "Mod-coined steppe compound; inherit capital county v2.",
    "d_gobi_shatuoguo": "Post-867 Shatuo kingdom label; inherit capital county v2.",
    "d_khakass_hollow": "Modern 20th-c. Khakassia label; inherit capital county v2.",
    "d_ogrash": "Mod-coined steppe duchy; inherit capital county v2.",
    "d_togina": "Mod-coined Tuvan duchy; inherit capital county v2.",
    "d_tsagaanbaigal": "Mod-coined Baikal compound; inherit capital county v2.",
    "d_chuvashia": "Post-15th-c. Chuvash ethnonym; inherit capital county v2.",
    "d_kizilyedisan": "18th-c. Nogai Yedisan horde; inherit capital county v2.",
    "d_red_levedia": "Mod color-split of Levedia; inherit capital county v2.",
    "d_yedisan": "18th-c. Nogai Yedisan horde; inherit capital county v2.",
    "d_kazakh": "15th-c. Kazakh Khanate (1465); inherit capital county v2.",
    "d_lanikaz": "Post-867 Siberian duchy; inherit capital county v2.",
    "d_arkhangai": "Modern 20th-c. Mongolian aimag (Arkhangai); inherit capital county v2.",
    "d_gobi_altai": "Modern 20th-c. Mongolian aimag (Govi-Altai); inherit capital county v2.",
    "d_kargassia": "17th-c. Russian exonym for Tofalaria; inherit capital county v2.",
    "d_ovorkhangai": "Modern 20th-c. Mongolian aimag (Övörkhangai); inherit capital county v2.",
    # Tibet
    "d_aksai_chin": "Modern 19th/20th-c. geographic name; inherit capital county v2.",
    "d_conyi": "Modern PRC county/prefecture name; inherit capital county v2.",
    "d_gainlho": "Modern PRC Tibetan autonomous prefecture (Gannan); inherit capital county v2.",
    "d_malho": "Modern PRC Tibetan autonomous prefecture (Huangnan); inherit capital county v2.",
    "d_ngamring": "Later Tsang district name; inherit capital county v2.",
    # South Asia
    "d_ajmer": "Founded 1113 CE by Ajayadeva; inherit capital county v2 (Âdâvale).",
    "d_nadia": "12th-c. Sena capital Nabadwip/Nadia; inherit capital county v2.",
    "d_sutiya": "12th-c. Chutia kingdom (1187 CE); inherit capital county v2.",
    # Southeast Asia
    "d_BOR_nan_sarunai": "Late medieval Ma'anyan polity; inherit capital county v2.",
    "d_SUM_aceh": "15th/16th-c. Aceh Sultanate; inherit capital county v2.",
    "d_SUM_riau": "17th/18th-c. Johor-Riau Sultanate; inherit capital county v2.",
    "d_IDO_lesser_sunda": "Modern Dutch/English geographic group; inherit pre-867 capital Humba.",
    "d_PHI_sandao": "Song/Yuan-era 'Three Islands' label; inherit capital county v2.",
    "d_SuMa_tompotika": "Later Banggai peninsula name; inherit capital county v2.",
    "d_sipsongpanna": "12th-c. Tai Lue kingdom (1180 CE); inherit capital county v2.",
    "d_tengchong": "Ming-era garrison name (Tengchong); inherit capital county v2.",
    "d_phonsavan": "20th-c. Lao town name (Phonsavan); inherit capital county v2.",
}

# Custom clean pre-867 stems for Tibetan -yul calques & special regional names
STEM_OVERRIDES = {
    "d_baltiyul": ("Baltiland", "ethnonym_land", "Pre-867 Tibetan Baltiyul (calqued -yul -> -lant)."),
    "d_boyul": ("Poland_Tibet", "pagus_district", "Pre-867 Tibetan Powo/Boyul valley (calqued -yul -> -lant)."),
    "d_dzayul": ("Dzaland", "pagus_district", "Pre-867 Tibetan Dzayul valley (calqued -yul -> -lant)."),
    "d_lhoyul": ("Southland", "pagus_district", "Pre-867 Tibetan Lhoyul 'Southland' (calqued -yul -> -lant)."),
    "d_monyul": ("Monland", "ethnonym_land", "Pre-867 Tibetan Monyul 'Monpa-land' (calqued -yul -> -lant)."),
    "d_EM_onon": ("Onon", "island_or_physiographic", "Pre-867 Onon River valley."),
    "d_SW_dashiweiguo": ("Shiwei", "ethnonym_land", "Tang-era Great Shiwei confederation (Da Shiwei)."),
    "d_SW_heicheziguo": ("Heichezi", "ethnonym_land", "Tang-era Heichezi Shiwei confederation."),
    "d_em_tataria": ("Tatarland", "ethnonym_land", "Pre-867 Otuz-Tatar / Shiwei steppe."),
    "d_eman_amar": ("Amur", "island_or_physiographic", "Pre-867 Amur / Heishui River basin."),
    "d_eman_bureya": ("Bureya", "island_or_physiographic", "Bureya River & range (Amur basin)."),
    "d_eman_nivkhia": ("Nivkhland", "ethnonym_land", "Indigenous Nivkh lower-Amur & Sakhalin homeland."),
    "d_eman_samagero": ("Samagir", "ethnonym_land", "Indigenous Tungusic Samagir Amur territory."),
    "d_eman_sikhotebei": ("Sikhote", "island_or_physiographic", "Sikhote-Alin coastal mountain range."),
    "d_sahaliyan": ("Sahaliyan", "island_or_physiographic", "Tungusic name of Sakhalin / Amur mouth (Sahaliyan)."),
    "d_BOR_kutai": ("Kutai", "pagus_district", "Pre-867 Kutai Martadipura kingdom (4th c. Yupa inscriptions)."),
    "d_BOR_tanjungpura": ("Tanjungpura", "pagus_district", "Early medieval West Borneo kingdom Tanjungpura."),
    "d_JAV_taruma": ("Taruma", "pagus_district", "Pre-867 West Javanese kingdom Tarumanagara (4th–7th c.)."),
    "d_IDO_timor": ("Timor", "island_or_physiographic", "Pre-colonial sandalwood island Timor."),
    "d_PHI_ilocana": ("Ilocos", "ethnonym_land", "Indigenous Ilocano coastland."),
    "d_PHI_visayas": ("Visayas", "island_or_physiographic", "Pre-colonial Visayan archipelago."),
    "d_SuMa_halmahera": ("Halmahera", "island_or_physiographic", "Pre-colonial North Maluku island Halmahera (Jailolo)."),
    "d_SuMa_luwu": ("Luwu", "pagus_district", "Oldest Bugis kingdom Luwu (South Sulawesi)."),
    "d_SuMa_maluku": ("Maluku", "island_or_physiographic", "Pre-colonial Spice Islands Maluku (Tang Mi-li-ju)."),
    "d_SuMa_minahasa": ("Minahasa", "ethnonym_land", "Indigenous Minahasa North Sulawesi highland territory."),
    "d_crimea": ("Taurica", "island_or_physiographic", "Classical/Byzantine Taurica / Crimea peninsula."),
    "d_ciscaucasia": ("Ciscaucasia", "pagus_district", "Northern Caucasus steppe corridor."),
    "d_don_valley": ("Don", "island_or_physiographic", "Classical Tanais / Don River steppe."),
    "d_volga_bulgaria": ("Volga Bulgaria", "ethnonym_land", "Pre-867 Volga Bulgar state (7th–9th c.)."),
    "d_daksina_kosala": ("Daksina Kosala", "pagus_district", "Classical/pre-867 South Kosala kingdom."),
    "d_para_lauhitya": ("Lauhitya", "island_or_physiographic", "Classical Brahmaputra (Lauhitya) valley."),
    "d_raichur_doab": ("Raichur", "pagus_district", "Pre-867 Krishna-Tungabhadra interfluve."),
    "d_akara_dasarna": ("Dasarna", "pagus_district", "Classical Malwa kingdom Akara-Dasarna."),
    "d_gurjara_mandala": ("Gurjaraland", "ethnonym_land", "Pre-867 Gurjara-Pratihara heartland."),
    "d_chera_nadu": ("Chera", "ethnonym_land", "Classical Sangam Chera kingdom."),
    "d_chola_nadu": ("Chola", "ethnonym_land", "Classical Sangam Chola kingdom."),
    "d_pandya_nadu": ("Pandya", "ethnonym_land", "Classical Sangam Pandya kingdom."),
    "d_tondai_nadu": ("Tondaimandalam", "pagus_district", "Pre-867 Pallava heartland Tondaimandalam."),
}


def clean_stem(dk):
    s = dk[2:]
    s = re.sub(r"^(?:BOR|JAV|MAL|SUM|IDO|PHI|SuMa|EM|SW|eman)_", "", s)
    return " ".join(w.capitalize() for w in s.replace("_", " ").replace("-", " ").split())


def main():
    os.makedirs(OUT_SHARD_DIR, exist_ok=True)
    dp = json.load(open(os.path.join(DATA_DIR, "duchy_toponymic_profiles.json"), encoding="utf-8"))["duchies"]
    dpools = json.load(open(os.path.join(DATA_DIR, "duchy_areal_candidate_pools.json"), encoding="utf-8"))["duchies"]

    b3_keys = sorted(
        dk for dk, r in dp.items()
        if r["slug_match_class"] == "independent_duchy" and r["hierarchy"]["empire"] in BATCH3_EMPIRES
    )
    for k in set(CAPITAL_ALIASES) | set(POST867_ANACHRONISMS) | set(STEM_OVERRIDES):
        assert k in b3_keys, f"Curated key {k} not in Batch 3!"

    combined = {}
    by_empire = {e: {} for e in BATCH3_EMPIRES}
    cls_counts = Counter()
    track_counts = Counter()

    for dk in b3_keys:
        r = dp[dk]
        ek = r["hierarchy"]["empire"]
        cap = r["capital_county_profile"]

        if dk in CAPITAL_ALIASES:
            cls = "capital_alias"
            is867 = bool(cap["capital_is_historical_867"])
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
            stem, basis, rationale = STEM_OVERRIDES[dk]
            if stem == "Poland_Tibet":
                stem = "Powoland"
            cls = "pre867_choronym_or_ethnonym"
            is867 = True
            track = "Track_D_Choronym"
        else:
            stem = clean_stem(dk)
            cls = "pre867_choronym_or_ethnonym"
            is867 = True
            basis = "pagus_district"
            track = "Track_D_Choronym"
            rationale = f"Pre-867 historical province/region {stem} across {ek}."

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

    for ek in BATCH3_EMPIRES:
        shard_cls = Counter(v["classification"] for v in by_empire[ek].values())
        shard_trk = Counter(v["recommended_track"] for v in by_empire[ek].values())
        shard_out = {
            "metadata": {
                "schema_version": "1.0.0",
                "empire": ek,
                "batch": "Wave D2 Batch 3 (Iran, Steppe, South & Southeast Asia)",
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
            "batch": "Wave D2 Batch 3 (Iran, Steppe, South & Southeast Asia)",
            "empires": list(BATCH3_EMPIRES),
            "total_independent_duchies": len(combined),
            "classification_counts": dict(sorted(cls_counts.items())),
            "recommended_track_counts": dict(sorted(track_counts.items())),
        },
        "duchies": combined,
    }
    comb_path = os.path.join(DATA_DIR, "duchy_wave2_batch3_audit.json")
    with open(comb_path, "w", encoding="utf-8") as f:
        json.dump(combined_out, f, ensure_ascii=False, indent=2)

    print(f"Wrote {comb_path} ({os.path.getsize(comb_path)/1024:.1f} KB) + {len(BATCH3_EMPIRES)} empire shards.")
    print(json.dumps(combined_out["metadata"], indent=2))


if __name__ == "__main__":
    main()

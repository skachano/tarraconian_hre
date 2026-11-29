#!/usr/bin/env python3
"""
scripts/audit_duchy_wave2_batch2.py

Audits all 75 Wave D2 Batch 2 independent duchy slugs across MENA & Africa
(10 empires: e_arabia, e_abyssinia, e_maghreb, e_africa, e_aegyptus, e_azania,
e_oriens, e_guinea, e_mali, e_kanem_bornu).

Outputs:
  - 10 empire shards in data/duchy_anachronicity_audit/duchy_audit_<empire>.json
  - data/duchy_wave2_batch2_audit.json (combined Batch 2 bundle)
"""

import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
OUT_SHARD_DIR = os.path.join(DATA_DIR, "duchy_anachronicity_audit")

BATCH2_EMPIRES = (
    "e_arabia",
    "e_abyssinia",
    "e_maghreb",
    "e_africa",
    "e_aegyptus",
    "e_azania",
    "e_oriens",
    "e_guinea",
    "e_mali",
    "e_kanem_bornu",
)

# Format: duchy_key -> (classification, is_867, duchy_basis, recommended_track, stem_or_None, rationale)
CURATED_D_BATCH2 = {
    # =========================================================================
    # e_arabia (17)
    # =========================================================================
    "d_amman": ("capital_alias", True, "capital_seat", "Track_D_Cap", None, "Seat name of pre-867 capital county c_balqa (Balka)."),
    "d_jawf": ("capital_alias", False, "capital_seat", "Track_D_Cap", None, "Article-stripped alias of capital county c_al_jawf (Adummatu)."),
    "d_bahrain": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Bahrayn", "Pre-867 Eastern Arabian province al-Bahrayn."),
    "d_diyarbakr": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Diyarbakr", "Pre-867 Upper Mesopotamian tribal province Diyar Bakr (7th c.)."),
    "d_diyarmudar": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Diyarmudar", "Pre-867 Upper Mesopotamian tribal province Diyar Mudar (7th c.)."),
    "d_diyarrabia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Diyarrabia", "Pre-867 Upper Mesopotamian tribal province Diyar Rabi'a (7th c.)."),
    "d_euphrates": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Euphrates", "Classical/Abbasid middle Euphrates river province."),
    "d_fars": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Fars", "Classical Persis / Sasanian-Abbasid province Fars."),
    "d_greater_armenia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Armenia", "Classical/pre-867 Armenia Major / Greater Armenia."),
    "d_khuzestan": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Khuzestan", "Sasanian/Abbasid province Khuzestan (Susiana)."),
    "d_kohestan": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Quhistan", "Pre-867 Sasanian/Abbasid highland province Quhistan."),
    "d_najd": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Najd", "Pre-867 Central Arabian highland plateau Najd."),
    "d_oman": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Oman", "Classical/pre-867 Ibadi Imamate & province Oman."),
    "d_palestine": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Palastina", "Classical Roman & Umayyad/Abbasid Jund Filastin."),
    "d_urdunn": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Urdunn", "Pre-867 Umayyad/Abbasid military province Jund al-Urdunn."),
    "d_oultrejourdain": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "12th-c. Crusader lordship (Oultrejordain); inherit pre-867 capital county Negeuwe."),
    "d_shammar": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "Late medieval Shammar confederation; promote pre-867 capital county Tabuch."),

    # =========================================================================
    # e_abyssinia (10)
    # =========================================================================
    "d_alwa": ("capital_alias", True, "pagus_district", "Track_D_Cap", None, "Arabic form of pre-867 capital county c_alodia (Alodia)."),
    "d_dahlaks": ("capital_alias", True, "island_or_physiographic", "Track_D_Cap", None, "Plural form of pre-867 capital county c_dahlak."),
    "d_aksum": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Aksum", "Classical/pre-867 Kingdom of Aksum."),
    "d_makuria": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Makuria", "Pre-867 Christian Nubian kingdom of Makuria (6th c.)."),
    "d_nobatia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Nobatia", "Pre-867 Christian Nubian kingdom of Nobatia (4th–7th c.)."),
    "d_sanaag": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Sanaag", "Northern Somali highland/coastal region Sanaag."),
    "d_adal": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "14th/15th-c. Adal Sultanate; inherit capital county v2 (Ererstein)."),
    "d_gondar": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "Founded 1636 CE by Emperor Fasilides; inherit capital county v2."),
    "d_mora": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "Late medieval sultanate Mora; inherit capital county v2."),
    "d_sharka": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "13th-c. Muslim Ethiopian principality Sharka; inherit capital county v2."),

    # =========================================================================
    # e_maghreb (8)
    # =========================================================================
    "d_kairouan": ("capital_alias", True, "capital_seat", "Track_D_Cap", None, "Spelling variant of pre-867 capital county c_kairwan."),
    "d_adrar": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Adrar", "Pre-867 Saharan Lamtuna plateau Adrar."),
    "d_fezzan": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Fezzan", "Classical Phazania / pre-867 Saharan province Fezzan."),
    "d_jerid": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Jerid", "Pre-867 southern Tunisian oasis province Bilad al-Jarid."),
    "d_kawar": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Kawar", "Pre-867 trans-Saharan salt-oasis corridor Kawar (666 CE)."),
    "d_tripolitania": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Tripolitania", "Classical Roman & Islamic province Tripolitania."),
    "d_gabes": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "Promote pre-867 capital county Sfax."),
    "d_kroumerie": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "19th-c. French colonial tribal name (Kroumirie); promote Roman capital Constantine."),

    # =========================================================================
    # e_africa (5)
    # =========================================================================
    "d_alger": ("capital_alias", False, "capital_seat", "Track_D_Cap", None, "French spelling of capital county c_algier (Ikôsjen)."),
    "d_mzab": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Mzab", "Pre-867 Saharan valley region M'zab."),
    "d_rif": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Rif", "Pre-867 northern Moroccan mountain range Rif (Nekor)."),
    "d_tafilalt": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Tafilalt", "Pre-867 trans-Saharan oasis region Tafilalt (Sijilmasa, 757 CE)."),
    "d_zab": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Zab", "Pre-867 Byzantine/Aghlabid frontier province al-Zab."),

    # =========================================================================
    # e_aegyptus (5)
    # =========================================================================
    "d_al-said": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Upper Egypt", "Classical Thebaid / pre-867 Upper Egypt (al-Sa'id)."),
    "d_al-wahat": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Wahat", "Pre-867 Egyptian Western Desert oases (al-Wahat)."),
    "d_cyrenaica": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Cyrenaica", "Classical Roman & Byzantine province Cyrenaica."),
    "d_delta": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Nildelta", "Classical/pre-867 Lower Egypt / Nile Delta."),
    "d_eastern_desert": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Blemmyerland", "Classical Eastern Desert / Blemmyes territory."),

    # =========================================================================
    # e_azania (5)
    # =========================================================================
    "d_hafun": ("capital_alias", False, "capital_seat", "Track_D_Cap", None, "Short stem of capital county c_ras_hafun (Oponeburch)."),
    "d_bonde_la_ufa": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Ufa", "Swahili Rift Valley region (Bonde la Ufa)."),
    "d_samalo": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Samalo", "Proto-Somali/Samaale highland-pastoral region."),
    "d_shabelle": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Shabelle", "Pre-867 Shabelle River basin."),
    "d_west_ajuraan": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "13th-c. Ajuran Sultanate; promote pre-867 capital county Jubba."),

    # =========================================================================
    # e_oriens (2)
    # =========================================================================
    "d_antioch": ("capital_alias", True, "capital_seat", "Track_D_Cap", None, "English form of pre-867 capital county c_antiocheia."),
    "d_lebanon": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Libanon", "Classical Phoenicia / Mount Lebanon province."),

    # =========================================================================
    # e_guinea (8)
    # =========================================================================
    "d_adiukru": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Adiukru", "Indigenous coastal Akan/Lagoon people Adjukru."),
    "d_borgu": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Borgu", "Traditional Bariba/Borgu middle-Niger region."),
    "d_eweland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Eweland", "Indigenous Ewe coastal-inland territory."),
    "d_igboland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Igboland", "Pre-867 Igbo-Ukwu / Igbo ethnonymic region."),
    "d_sapi": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Sapi", "Indigenous Upper Guinea coastal peoples Sapi."),
    "d_ashanti": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "17th-c. Ashanti Empire (1670); inherit capital county v2."),
    "d_brong": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "15th-c. Bono/Brong state; inherit capital county v2."),
    "d_gyaman": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "15th-c. Abron kingdom Gyaman; inherit capital county v2."),

    # =========================================================================
    # e_mali (12)
    # =========================================================================
    "d_bobo": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Bobo", "Indigenous Bobo savanna ethnonymic territory."),
    "d_diafunu": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Diafunu", "Pre-867 Soninke province Diafunu (Ghana Empire)."),
    "d_futa_jalon": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Futa Jalon", "Pre-867 West African highland massif Fouta Djallon."),
    "d_kawkaw": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Kawkaw", "Pre-867 Songhai kingdom of Gao / Kawkaw (al-Ya'qubi, 872 CE)."),
    "d_loma": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Loma", "Indigenous Loma forest-highland territory."),
    "d_lower_gurma": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Lower Gurma", "Indigenous southern Gurma savanna territory."),
    "d_manding": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Manding", "Pre-867 Mandinka heartland Manding / Kangaba."),
    "d_wagadu": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Wagadu", "Pre-867 Ghana Empire heartland Wagadu."),
    "d_wuli": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Wuli", "Traditional upper Gambia River region Wuli."),
    "d_djolof": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "14th-c. Wolof Jolof Empire; inherit capital county v2."),
    "d_kaabu": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "13th-c. Mali Empire western province Kaabu; inherit capital county v2."),
    "d_timbuktu": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "Founded c. 1100 CE as Tuareg seasonal camp; inherit capital county v2."),

    # =========================================================================
    # e_kanem_bornu (3)
    # =========================================================================
    "d_darfur": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Darfur", "Indigenous Fur / Jebel Marra highland territory."),
    "d_salamat": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Salamat", "Bahr Salamat river basin (Chad)."),
    "d_west_darfur": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "West Darfur", "Western Jebel Marra / Darfur highland region."),
}


def main():
    os.makedirs(OUT_SHARD_DIR, exist_ok=True)
    dp = json.load(open(os.path.join(DATA_DIR, "duchy_toponymic_profiles.json"), encoding="utf-8"))["duchies"]
    dpools = json.load(open(os.path.join(DATA_DIR, "duchy_areal_candidate_pools.json"), encoding="utf-8"))["duchies"]

    b2_keys = sorted(
        dk for dk, r in dp.items()
        if r["slug_match_class"] == "independent_duchy" and r["hierarchy"]["empire"] in BATCH2_EMPIRES
    )
    missing = set(b2_keys) - set(CURATED_D_BATCH2.keys())
    extra = set(CURATED_D_BATCH2.keys()) - set(b2_keys)
    assert not missing and not extra, f"Duchy Batch 2 parity error! missing={missing}, extra={extra}"

    combined = {}
    by_empire = {e: {} for e in BATCH2_EMPIRES}
    cls_counts = Counter()
    track_counts = Counter()

    for dk in b2_keys:
        r = dp[dk]
        ek = r["hierarchy"]["empire"]
        cap = r["capital_county_profile"]
        cls, is867, basis, track, stem, rationale = CURATED_D_BATCH2[dk]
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
            "canonical_pre867_stem": stem if stem is not None else cap["v2_name"],
            "rationale": rationale,
            "top_areal_candidates": [
                {"stem": c["localisation_stem"], "category": c["category"], "score": c["duchy_areal_score"]}
                for c in dpools[dk]["candidates"][:3]
            ],
        }
        combined[dk] = rec
        by_empire[ek][dk] = rec

    for ek in BATCH2_EMPIRES:
        shard_cls = Counter(v["classification"] for v in by_empire[ek].values())
        shard_trk = Counter(v["recommended_track"] for v in by_empire[ek].values())
        shard_out = {
            "metadata": {
                "schema_version": "1.0.0",
                "empire": ek,
                "batch": "Wave D2 Batch 2 (MENA & Africa)",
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
            "batch": "Wave D2 Batch 2 (MENA & Africa)",
            "empires": list(BATCH2_EMPIRES),
            "total_independent_duchies": len(combined),
            "classification_counts": dict(sorted(cls_counts.items())),
            "recommended_track_counts": dict(sorted(track_counts.items())),
        },
        "duchies": combined,
    }
    comb_path = os.path.join(DATA_DIR, "duchy_wave2_batch2_audit.json")
    with open(comb_path, "w", encoding="utf-8") as f:
        json.dump(combined_out, f, ensure_ascii=False, indent=2)

    print(f"Wrote {comb_path} ({os.path.getsize(comb_path)/1024:.1f} KB) + {len(BATCH2_EMPIRES)} empire shards.")
    print(json.dumps(combined_out["metadata"], indent=2))


if __name__ == "__main__":
    main()

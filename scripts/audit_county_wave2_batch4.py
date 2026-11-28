#!/usr/bin/env python3
"""
scripts/audit_county_wave2_batch4.py

Audits all 82 Wave 2 Batch 4 independent county slugs across West & Central
Africa (e_guinea: 32, e_mali: 36, e_kanem_bornu: 14).

Outputs:
  - 3 empire shards in data/county_anachronicity_audit/county_audit_<empire>.json
  - data/county_wave2_batch4_audit.json (combined Batch 4 bundle)
"""

import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
OUT_SHARD_DIR = os.path.join(DATA_DIR, "county_anachronicity_audit")

BATCH4_EMPIRES = ("e_guinea", "e_mali", "e_kanem_bornu")

# Format: county_key -> (classification, is_867, county_basis, recommended_track, stem_or_None, rationale)
CURATED_BATCH4 = {
    # =========================================================================
    # e_guinea (32)
    # =========================================================================
    "c_adanse": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of post-867 capital b_adanse_manso."),
    "c_bono": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of post-867 capital b_bono_manso."),
    "c_bussa": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Orthographic variant of capital b_busa."),
    "c_dyulaso": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of post-867 capital b_bobo_dyulasso."),
    "c_ife": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_ile-ife."),
    "c_igbo": ("capital_alias", False, "ethnonym_land", "Track_C_Choronym", "Igbo", "Pre-867 Igbo-Ukwu / Igbo ethnonymic heartland (9th c. bronzes)."),
    "c_konyan": ("capital_alias", False, "pagus_district", "Track_C_Choronym", "Konyan", "Traditional Mandinka highland region Konyan (capital b_fwala-konyan)."),
    "c_kru": ("capital_alias", False, "ethnonym_land", "Track_C_Choronym", "Kru", "Indigenous Kru coastal ethnonymic territory (capital b_east_kru)."),
    "c_kwahu-akyem": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Regional compound of post-867 capital b_kwahu-south."),
    "c_ewe": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Ewe", "Indigenous Ewe ethnonymic territory (capital Eveawôveste)."),
    "c_gola": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Gola", "Indigenous Gola forest-belt people."),
    "c_ibibo": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Ibibio", "Indigenous Ibibio Cross River ethnonymic territory."),
    "c_igbomina": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Igbomina", "Indigenous Yoruba sub-ethnic territory Igbomina."),
    "c_ijaw": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Ijaw", "Indigenous Niger Delta Ijaw ethnonymic territory."),
    "c_kabarasana": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Kabarasana", "Traditional upper Bafing/Odienné savanna district."),
    "c_lobo": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Lobo", "Indigenous Lobo River basin (Bandama tributary)."),
    "c_nupe": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Nupe", "Indigenous Nupe middle-Niger ethnonymic territory."),
    "c_nyene": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Nyene", "Traditional Senufo savanna district Nyene."),
    "c_nzi": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Nzi", "Indigenous N'Zi River basin."),
    "c_pendjari": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Pendjari", "Indigenous Pendjari River & Atakora basin."),
    "c_sanda": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Sanda", "Indigenous Temne/Sanda Little Scarcies territory."),
    "c_sherbro": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Sherbro", "Indigenous Bullom/Sherbro Atlantic coastland."),
    "c_temne": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Temne", "Indigenous Temne coastal ethnonymic territory."),
    "c_toma": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Toma", "Indigenous Loma/Toma highland forest people."),
    "c_toro": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Toro", "Traditional upper Milo / Toron savanna region."),
    "c_tyendugu": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Tyendugu", "Traditional Mandé/Senufo district Tyendugu."),
    "c_bonoso": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Late medieval Bono state expansion term; inherit capital v2 (Tanoveste)."),
    "c_dagomba": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "15th-c. Mole-Dagbani kingdom; inherit regenerated capital v2."),
    "c_fante": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Late medieval/early modern Akan coastal confederation; inherit capital v2."),
    "c_gonja": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "16th-c. Mandé-founded Gonja kingdom; inherit regenerated capital v2."),
    "c_mamprusi": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "14th/15th-c. Mole-Dagbani kingdom; inherit regenerated capital v2."),
    "c_upper_bono": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Late medieval Bono directional split; inherit regenerated capital v2."),

    # =========================================================================
    # e_mali (36)
    # =========================================================================
    "c_hodh": ("capital_alias", False, "island_or_physiographic", "Track_C_Choronym", "Hodh", "Pre-867 Saharan depression al-Hawd / Aoukar (capital b_hodh_south)."),
    "c_jara": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_niamina_jara."),
    "c_jenne": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of ancient capital b_jenne-jeno."),
    "c_kaabu": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Orthographic variant of post-867 capital b_gabou (13th-c. Mali province)."),
    "c_kuranko": ("capital_alias", False, "ethnonym_land", "Track_C_Choronym", "Kuranko", "Indigenous Kuranko people (capital b_kuranka)."),
    "c_namandiru": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Orthographic variant of capital b_namandirou."),
    "c_niomi": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Orthographic variant of capital b_niumi."),
    "c_timbi": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_timbi_tunni."),
    "c_zarma": ("capital_alias", False, "ethnonym_land", "Track_C_Choronym", "Zarma", "Indigenous Zarma-Songhai ethnonymic territory (capital b_zarmaganda)."),
    "c_awkar": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Awkar", "Pre-867 core region of the Ghana/Wagadu Empire (Aoukar)."),
    "c_bambuk": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Bambuk", "Pre-867 West African goldfields of Bambouk (Falémé-Senegal)."),
    "c_bindugu": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Bindugu", "Traditional Bani-basin Mandé district Bindugu."),
    "c_bure": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Bure", "Pre-867 upper Niger/Sankarani goldfields of Buré."),
    "c_dendi": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Dendi", "Early medieval Songhai downriver province Dendi."),
    "c_dodugu": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Dodugu", "Traditional Mandé/Bambara middle-Niger land Do / Dodugu."),
    "c_dyamare": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Dyamare", "Traditional Sahelian Niger-bend district Dyamare."),
    "c_futa_jalon": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Futa Jalon", "Pre-867 West African highland massif Fouta Djallon."),
    "c_gangaran": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Gangaran", "Early medieval Bafing-basin gold-producing region Gangaran."),
    "c_geba": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Geba", "Pre-867 Geba River basin."),
    "c_gondo": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Gondo", "Pre-867 Dogon/Bandiagara plain of Gondo."),
    "c_gurma": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Gurma", "Indigenous Gurma ethnonymic territory."),
    "c_jame": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Jame", "Traditional Casamance/Gambia coastal district Jame."),
    "c_kaarta": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Kaarta", "Traditional Soninke Sahel region Kaarta."),
    "c_kokoli": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Kokoli", "Indigenous Landuma/Kokoli coastal-highland district."),
    "c_kurmina": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Kurmina", "Traditional Inner Niger Delta / Lake Débo region Kurmina."),
    "c_kurumba": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Kurumba", "Indigenous Kurumba / Fulse ethnonymic territory."),
    "c_massina": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Massina", "Pre-867 Inner Niger Delta floodplain region Macina."),
    "c_mema": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Mema", "Pre-867 Soninke kingdom/province of Méma (West of Lake Débo)."),
    "c_seno": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Seno", "Pre-867 Seno sandy plain below Bandiagara."),
    "c_soso": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Soso", "Early medieval Soninke/Sosso territory."),
    "c_upper_gurma": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Upper Gurma", "Northern Gurma / Niger-bend savanna territory."),
    "c_baol": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "14th–16th c. Wolof vassal kingdom of Jolof; inherit capital v2."),
    "c_jolof": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "14th-c. Wolof Jolof Empire (c. 1350); inherit regenerated capital v2."),
    "c_kayor": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "16th-c. Wolof kingdom of Cayor; inherit regenerated capital v2."),
    "c_oudalan": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "19th-c. Tuareg emirate of Oudalan; inherit regenerated capital v2."),
    "c_yatenga": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "16th-c. Mossi kingdom of Yatenga (1540); inherit regenerated capital v2."),

    # =========================================================================
    # e_kanem_bornu (14)
    # =========================================================================
    "c_ayn_farah": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Orthographic variant of capital b_ain_farah."),
    "c_barma": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Number-stripped alias of capital b_barma2."),
    "c_fitri": ("capital_alias", False, "island_or_physiographic", "Track_C_Choronym", "Fitri", "Pre-867 Lake Fitri basin (capital b_yao_fitri)."),
    "c_zaria": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Later Hausa name of capital b_zazzau; inherit regenerated capital v2."),
    "c_bornu": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Bornu", "Early medieval western Lake Chad basin Bornu."),
    "c_diamare": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Diamare", "Pre-867 Mandara-piedmont plain Diamaré."),
    "c_kagha": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Kagha", "Early medieval Kanem-Bornu province Kagha."),
    "c_kordofan": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Kordofan", "Traditional central Sudanese savanna region Kordofan."),
    "c_kotoko": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Kotoko", "Pre-867 Sao/Kotoko Logone-Chari riverland."),
    "c_kuku": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Kuku", "Early medieval Chari-basin region Kuku."),
    "c_south_kordofan": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "South Kordofan", "Nuba Mountains / southern Kordofan highland region."),
    "c_wandala": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Wandala", "Indigenous Wandala/Mandara highland territory."),
    "c_dar-al-rih": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Later Darfur sultanate province ('House of the Wind'); inherit capital v2."),
    "c_dar_al-said": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Later Darfur sultanate province; inherit regenerated capital v2."),
}


def main():
    os.makedirs(OUT_SHARD_DIR, exist_ok=True)
    prof = json.load(open(os.path.join(DATA_DIR, "county_toponymic_profiles.json"), encoding="utf-8"))["counties"]
    pools = json.load(open(os.path.join(DATA_DIR, "county_areal_candidate_pools.json"), encoding="utf-8"))["counties"]

    b4_keys = sorted(
        ck for ck, r in prof.items()
        if r["slug_match_class"] == "independent_county" and r["hierarchy"]["empire"] in BATCH4_EMPIRES
    )
    missing = set(b4_keys) - set(CURATED_BATCH4.keys())
    extra = set(CURATED_BATCH4.keys()) - set(b4_keys)
    assert not missing and not extra, f"Batch 4 parity error! missing={missing}, extra={extra}"

    combined = {}
    by_empire = {e: {} for e in BATCH4_EMPIRES}
    cls_counts = Counter()
    track_counts = Counter()

    for ck in b4_keys:
        r = prof[ck]
        ek = r["hierarchy"]["empire"]
        cap = r["capital_profile"]
        cls, is867, basis, track, stem, rationale = CURATED_BATCH4[ck]
        cls_counts[cls] += 1
        track_counts[track] += 1

        rec = {
            "county": ck,
            "empire": ek,
            "duchy": r["hierarchy"]["duchy"],
            "capital_barony": r["capital_barony"],
            "capital_v2_name": cap["v2_name"],
            "capital_is_historical_867": cap["is_historical_867"],
            "classification": cls,
            "is_historical_at_867": is867,
            "county_basis": basis,
            "recommended_track": track,
            "canonical_pre867_stem": stem if stem is not None else cap["v2_name"],
            "rationale": rationale,
            "top_areal_candidates": [
                {"stem": c["localisation_stem"], "category": c["category"], "score": c["areal_score"]}
                for c in pools[ck]["candidates"][:3]
            ],
        }
        combined[ck] = rec
        by_empire[ek][ck] = rec

    for ek in BATCH4_EMPIRES:
        shard_cls = Counter(v["classification"] for v in by_empire[ek].values())
        shard_trk = Counter(v["recommended_track"] for v in by_empire[ek].values())
        shard_out = {
            "metadata": {
                "schema_version": "1.0.0",
                "empire": ek,
                "batch": "Wave 2 Batch 4 (West & Central Africa)",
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
            "batch": "Wave 2 Batch 4 (West & Central Africa)",
            "empires": list(BATCH4_EMPIRES),
            "total_independent_counties": len(combined),
            "classification_counts": dict(sorted(cls_counts.items())),
            "recommended_track_counts": dict(sorted(track_counts.items())),
        },
        "counties": combined,
    }
    comb_path = os.path.join(DATA_DIR, "county_wave2_batch4_audit.json")
    with open(comb_path, "w", encoding="utf-8") as f:
        json.dump(combined_out, f, ensure_ascii=False, indent=2)

    print(f"Wrote {comb_path} ({os.path.getsize(comb_path)/1024:.1f} KB) + {len(BATCH4_EMPIRES)} empire shards.")
    print(json.dumps(combined_out["metadata"], indent=2))


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
scripts/audit_empires.py (Stage E1)

Clean-room audit of all 47 de jure empires against their actual constituent
kingdom footprints, pre-867 historicity, and Tarraconian Chancellery imperial
orthography. Outputs data/empire_anachronicity_audit_master.json.
"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# All 47 empires: empire_key -> (final_name, short_stem, track, frame, rationale)
EMPIRE_AUDIT = {
    "e_abyssinia": ("Dat Aksûmische Imperi", "Aksûm", "Track_E_Choronym", "Dat <Adj> Imperi", "Pre-867 Aksumite empire (removes th in Ethjôpische and aligns with k_abyssinia Aksûm)"),
    "e_aegyptus": ("Dat Egiptische Imperi", "Egipten", "Track_E_Anchor", "Dat <Adj> Imperi", "Classical Egypt (aligns orthography with k_egypt Egipten)"),
    "e_africa": ("Dat Mouritânische Imperi", "Mouritânjen", "Track_E_Choronym", "Dat <Adj> Imperi", "Classical Mauretania matching actual western Maghreb footprint (k_maghreb + k_tahert)"),
    "e_amur": ("Dat Imperi van dem Swartzwâter", "Swartzwâter", "Track_E_Sino", "Dat Imperi van <Land>", "Calque of pre-867 Tang Heishui (黑水, Black Water / Heishui Mohe), replacing 17th-c. Russian Amur and misplaced Bohâi"),
    "e_anatolia": ("Dat Anatôlische Imperi", "Anatôljen", "Track_E_Choronym", "Dat <Adj> Imperi", "Anatolia and Caucasian Iberia"),
    "e_andong": ("Dat Chitaische Imperi", "Kitan", "Track_E_Sino", "Dat <Adj> Imperi", "Manchurian-Liao sphere (Balhae, Khitan, Luzhen, Raole)"),
    "e_arabia": ("Dat Kalîfische Imperi", "Kalîfat", "Track_E_Anchor", "Dat <Adj> Imperi", "Abbasid/Caliphal Arabian empire"),
    "e_azania": ("Dat Santschische Imperi", "Santsch", "Track_E_Choronym", "Dat <Adj> Imperi", "Swahili/Zanj-Benadir coast (aligns with k_zanj Santsch and Auslautverhärtung)"),
    "e_bengal": ("Dat Wangische Imperi", "Wanga", "Track_E_Choronym", "Dat <Adj> Imperi", "Eastern Indian Vanga/Magadha/Kalinga sphere (pre-867, aligning with k_bengal Wanga)"),
    "e_britannia": ("Dat Imperi van dem Wâllant", "Wâllant", "Track_E_Anchor", "Dat Imperi van <Land>", "Canonical Tarraconian Celtic Isles (Ireland & Scotland; England drifted to e_germany)"),
    "e_byzantium": ("Dat Grîkische Imperi", "Grîkenlant", "Track_E_Anchor", "Dat <Adj> Imperi", "Canonical Eastern Roman / Greek Empire"),
    "e_carpathia": ("Dat Arpâdische Imperi", "Arpâden", "Track_E_Anchor", "Dat <Adj> Imperi", "CK3 save-progression dynastic empire created in 885 AD by Árpád (House Árpád) and held continuously until 958 AD"),
    "e_caspian-pontic_steppe": ("Dat Chasârische Imperi", "Chasârjen", "Track_E_Choronym", "Dat <Adj> Imperi", "Pre-867 Khazar Khaganate across Caspian-Pontic steppe"),
    "e_deccan": ("Dat Karnâtische Imperi", "Karnâta", "Track_E_Choronym", "Dat <Adj> Imperi", "Deccan / Karnata empire"),
    "e_france": ("Dat Imperi van Vrankrîch", "Vrankrîch", "Track_E_Anchor", "Dat Imperi van <Land>", "Canonical West Francia / France (aligns hard k with k_france Vrankrîch)"),
    "e_germany": ("Dat Vrankische Imperi", "Vranken", "Track_E_Anchor", "Dat <Adj> Imperi", "Canonical hegemonic Carolingian/Tarraconian Empire"),
    "e_goryeo": ("Dat Hôchprachtige Imperi", "Samhan", "Track_E_Sino", "Dat <Adj> Imperi", "Korean Samhan / Three Kingdoms imperial calque"),
    "e_guinea": ("Dat Imperi van dem Swartzenlant", "Swartzenlant", "Track_E_Choronym", "Dat Imperi van <Land>", "Calque of early Arabic Bilad al-Sudan (avoiding post-867 Guinea)"),
    "e_illyria": ("Dat Illîrische Imperi", "Illîrjen", "Track_E_Choronym", "Dat <Adj> Imperi", "Classical Illyria / Adriatic empire"),
    "e_japan": ("Dat Imperi van dem Sunnenufganch", "Sunnenufganch", "Track_E_Sino", "Dat Imperi van <Land>", "Canonical calque of Nihon (Land of the Rising Sun)"),
    "e_jingyang": ("Dat Imperi van Dôrnflôz", "Dôrnflôz", "Track_E_Sino", "Dat Imperi van <Land>", "Canonical Sinosphere calque for Jingyang"),
    "e_kambuja": ("Dat Kambudschische Imperi", "Kambudscha", "Track_E_Choronym", "Dat <Adj> Imperi", "867 Khmer Kambuja empire (aligns with k_funan Kambudscha)"),
    "e_kanem_bornu": ("Dat Kanêmische Imperi", "Kanem", "Track_E_Choronym", "Dat <Adj> Imperi", "Pre-867 Kanem / Lake Chad empire"),
    "e_kirghiz_khanate": ("Dat Kirgîsische Imperi", "Kirgîsen", "Track_E_Choronym", "Dat <Adj> Imperi", "Pre-867 Yenisei Kirghiz Khaganate (840 CE)"),
    "e_liangyi": ("Dat Imperi van den Vîr-Strômen", "Vîr-Strômen", "Track_E_Sino", "Dat Imperi van <Land>", "Canonical Sinosphere calque for Liangyi / Sichuan"),
    "e_lingnan": ("Dat Imperi van dem Sûtrücke", "Sûtrücke", "Track_E_Sino", "Dat Imperi van <Land>", "Canonical Sinosphere calque for Lingnan"),
    "e_macedonia": ("Dat Imperi van Bizantjen", "Bizantjen", "Track_E_Anchor", "Dat Imperi van <Land>", "Canonical Byzantion/Hellas metropolitan empire"),
    "e_maghreb": ("Dat Âfrikânsche Imperi", "Îfrîkîja", "Track_E_Choronym", "Dat <Adj> Imperi", "Classical Africa/Ifriqiya & Sahara footprint (k_africa + k_anbiya + k_sahara)"),
    "e_mali": ("Dat Imperi van Wagadu", "Wagadu", "Track_E_Choronym", "Dat Imperi van <Land>", "Pre-867 Soninke Wagadu / Ghana empire (aligns with k_ghana Wagadu)"),
    "e_mongolia": ("Dat Imperi van Ötüken", "Ötüken", "Track_E_Choronym", "Dat Imperi van <Land>", "Pre-867 Orkhon/Ötüken heartland (Mongol Empire is 1206)"),
    "e_nusantara": ("Dat Malûkische Imperi", "Maluku", "Track_E_Choronym", "Dat <Adj> Imperi", "Maritime Nusantara / Spice Islands empire"),
    "e_oriens": ("Dat Imperi van dem Môrgenlant", "Môrgenlant", "Track_E_Anchor", "Dat Imperi van <Land>", "Calque of Oriens / Levant (removes non-Tarraconian gh)"),
    "e_persia": ("Dat Imperi van Êrânschahr", "Êrânschahr", "Track_E_Anchor", "Dat Imperi van <Land>", "Canonical Eranshahr (Greater Khorasan, Daylam, Kabulistan, Makran)"),
    "e_rajastan": ("Dat Ârjavartische Imperi", "Ârjavarta", "Track_E_Choronym", "Dat <Adj> Imperi", "Classical Aryavarta (Northern India)"),
    "e_russia": ("Dat Kîewsche Imperi", "Rûssen", "Track_E_Anchor", "Dat <Adj> Imperi", "Canonical Kievan/Rus' empire"),
    "e_scandinavia": ("Dat Imperi van dem Norderlant", "Norderlant", "Track_E_Anchor", "Dat Imperi van <Land>", "Canonical Nordic empire"),
    "e_siberia": ("Dat Jûgrische Imperi", "Jugra", "Track_E_Choronym", "Dat <Adj> Imperi", "Ob-Irtysh / Yugra empire"),
    "e_srivijaya": ("Dat Imperi van Glantz-Zêch", "Glantz-Zêch", "Track_E_Choronym", "Dat Imperi van <Land>", "Canonical calque of Srivijaya (Shining Victory)"),
    "e_suvarnabhumi": ("Dat Imperi van Goltlant", "Goltlant", "Track_E_Choronym", "Dat Imperi van <Land>", "Calque of Suvarnabhumi / Land of Gold (Pagan dynasty is post-867)"),
    "e_tartaria": ("Dat Kimâkische Imperi", "Kimâken", "Track_E_Choronym", "Dat <Adj> Imperi", "Pre-867 Kimak confederacy (Kipchak is post-867)"),
    "e_tibet": ("Dat Imperi van Bôtlant", "Bôtlant", "Track_E_Anchor", "Dat Imperi van <Land>", "Canonical Tibetan Empire (Bod)"),
    "e_turan": ("Dat Sogdische Imperi", "Sogdjen", "Track_E_Choronym", "Dat <Adj> Imperi", "Classical Sogdiana / Transoxiana empire"),
    "e_volga-ural": ("Dat Bulgârische Imperi", "Wolgabûlgarîe", "Track_E_Choronym", "Dat <Adj> Imperi", "Volga-Ural Bulgar empire"),
    "e_wendish_empire": ("Dat Imperi van Bêlingen", "Bêlingen", "Track_E_Anchor", "Dat Imperi van <Land>", "CK3 save-progression realm held in 952 AD by Béla of House Árpád upon partition of Árpád II's empire (replacing Paradox misnomer e_wendish_empire and post-1075 Baltic)"),
    "e_west_slavia": ("Dat Mêrische Imperi", "Mêren", "Track_E_Choronym", "Dat <Adj> Imperi", "Pre-867 Great Moravia sovereign realm spanning Moravia, Bohemia, and southern Poland (replacing 19th-c. West-Slavia)"),
    "e_yongliang": ("Dat Imperi van dem Kôlvredelant", "Kôlvredelant", "Track_E_Sino", "Dat Imperi van <Land>", "Canonical Sinosphere calque for Yongliang"),
    "e_zhongyuan": ("Dat Imperi van dem Middenvelt", "Middenvelt", "Track_E_Sino", "Dat Imperi van <Land>", "Canonical Sinosphere calque for Zhongyuan (Central Plain)"),
}


def main():
    egeo = json.load(open(os.path.join(ROOT, "data/empire_geography.json"), encoding="utf-8"))["empires"]
    missing = [ek for ek in sorted(egeo.keys()) if ek not in EMPIRE_AUDIT]
    assert not missing, f"Missing empires in audit: {missing}"

    records = {}
    for ek in sorted(egeo.keys()):
        name, stem, track, frame, note = EMPIRE_AUDIT[ek]
        records[ek] = {
            "empire_key": ek,
            "kingdom_count": egeo[ek]["kingdom_count"],
            "capital_kingdom": egeo[ek]["capital_kingdom"],
            "proposed_name": name,
            "short_stem": stem,
            "proposed_track": track,
            "imperial_frame": frame,
            "rationale": note,
        }

    out = {
        "schema_version": "1.0.0",
        "total_audited": len(records),
        "empires": records,
    }
    out_path = os.path.join(ROOT, "data/empire_anachronicity_audit_master.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"Wrote {out_path} ({len(records)} empires audited)")


if __name__ == "__main__":
    main()

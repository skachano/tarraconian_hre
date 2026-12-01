#!/usr/bin/env python3
"""
scripts/audit_kingdom_wave2.py

Wave K2 Clean-Room Audit & Master Consolidation:
Audits all 138 independent_kingdom kingdoms and merges with Wave K1 (75 kingdoms)
to produce data/kingdom_anachronicity_audit_master.json covering all 213 kingdoms.
"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SINO_EMPIRES = {
    "e_japan", "e_goryeo", "e_zhongyuan", "e_jingyang",
    "e_liangyi", "e_lingnan", "e_yongliang", "e_amur", "e_andong",
}

# Curated Wave K2 resolutions: key -> (stem, track, rationale)
WAVE2_CURATED = {
    # Europe & Mediterranean
    "k_andalusia": ("Bêtika", "Track_K_Choronym", "Classical Hispania Baetica (covers Cordoba, Seville, Granada, Toledo)"),
    "k_burgundy": ("Burgunt", "Track_K_Anchor", "Canonical Tarraconian Burgundy"),
    "k_castille": ("Kastîljen", "Track_K_Anchor", "Canonical Tarraconian Castile"),
    "k_dacia": ("Dâzjen", "Track_K_Choronym", "Classical Dacia"),
    "k_denmark": ("Dênemarc", "Track_K_Anchor", "Canonical Tarraconian Denmark"),
    "k_east_francia": ("Tûtschlant", "Track_K_Anchor", "Canonical Germany (drifted core of e_germany)"),
    "k_england": ("Engellant", "Track_K_Anchor", "Canonical Tarraconian England"),
    "k_france": ("Vrankrîch", "Track_K_Anchor", "Canonical Tarraconian West Francia / France"),
    "k_galicia-volhynia": ("Wolînjen", "Track_K_Choronym", "Pre-867 Volhynia (Galicia-Volhynia is post-1199)"),
    "k_hellas": ("Hellas", "Track_K_Choronym", "Classical Hellas"),
    "k_hungary": ("Ungern", "Track_K_Anchor", "Canonical Tarraconian Hungary"),
    "k_ireland": ("Îrlant", "Track_K_Anchor", "Canonical Tarraconian Ireland"),
    "k_italy": ("Italîe", "Track_K_Anchor", "Canonical Tarraconian Italy"),
    "k_lithuania": ("Litouwen", "Track_K_Anchor", "Canonical Tarraconian Lithuania"),
    "k_lotharingia": ("Lôtringen", "Track_K_Anchor", "Canonical Tarraconian Lotharingia"),
    "k_moldavia": ("Tiwerzjen", "Track_K_Choronym", "Pre-867 Tivertsi / Dniester-Prut realm (Moldavia founded ~1346)"),
    "k_norway": ("Norwêgen", "Track_K_Anchor", "Canonical Tarraconian Norway"),
    "k_permia": ("Udmurtjen", "Track_K_Choronym", "Contains only d_udmurtia (Udmurtia/Votyak)"),
    "k_poland": ("Polen", "Track_K_Anchor", "Canonical Tarraconian Poland"),
    "k_pomerania": ("Pommern", "Track_K_Anchor", "Canonical Tarraconian Pomerania"),
    "k_pontus": ("Kleinarmênjen", "Track_K_Choronym", "Contains only d_sebasteia (Armenia Minor, not coastal Pontus)"),
    "k_ruthenia": ("Rûssen", "Track_K_Anchor", "Canonical Rus'/Ruthenia"),
    "k_sapmi": ("Finnmarch", "Track_K_Anchor", "Pre-modern Tarraconian Finnmark (avoiding modern Sápmi)"),
    "k_scotland": ("Schotlant", "Track_K_Anchor", "Canonical Tarraconian Scotland"),
    "k_serbia": ("Serbîe", "Track_K_Anchor", "Canonical Tarraconian Serbia"),
    "k_sicily": ("Sûtitalîe", "Track_K_Choronym", "Mainland southern Italy (island Sicily is x_script_4328)"),
    "k_sorbia": ("Sorbenlant", "Track_K_Choronym", "Pre-867 Sorbian march"),
    "k_spanish_galicia": ("Galîzjen", "Track_K_Anchor", "Canonical Tarraconian Galicia"),
    "k_sweden": ("Swêden", "Track_K_Anchor", "Canonical Tarraconian Sweden"),
    "k_thessalonika": ("Bizantjen", "Track_K_Anchor", "Canonical Tarraconian Byzantion/Thrace metropolitan kingdom (actual Thessalonika is in x_script_7238)"),
    "k_white_rus": ("Polôtjen", "Track_K_Choronym", "Pre-867 Polotsk/Krivich region (avoiding anachronistic White Rus' & d_polotsk collision)"),
    "k_bjarmaland": ("Bjarmalant", "Track_K_Choronym", "Norse/Tarraconian Bjarmaland"),

    # Steppe, Near East & Africa
    "k_abyssinia": ("Aksûm", "Track_K_Choronym", "Pre-867 Aksumite realm"),
    "k_africa": ("Îfrîkîja", "Track_K_Choronym", "Early medieval Ifriqiya / Africa Proconsularis"),
    "k_ajuraan": ("Benâdir", "Track_K_Choronym", "Pre-867 Benadir coast (Ajuraan is post-1200)"),
    "k_akan": ("Akan", "Track_K_Choronym", "Akan forest region"),
    "k_anbiya": ("Anbîja", "Track_K_Choronym", "Saharan Anbiya"),
    "k_arabia": ("Arâbjen", "Track_K_Anchor", "Canonical Tarraconian Arabia"),
    "k_armenia": ("Armênjen", "Track_K_Anchor", "Canonical Tarraconian Armenia"),
    "k_bale": ("Bâle", "Track_K_Choronym", "Ethiopian Bale highlands"),
    "k_blemmyia": ("Blemmîa", "Track_K_Choronym", "Classical Blemmyes desert"),
    "k_buryatia": ("Kurîkan", "Track_K_Choronym", "Pre-867 Kurykan Baikal confederacy"),
    "k_caspian_steppe": ("Saksîn", "Track_K_Choronym", "Lower Volga/Ural-Caspian steppe"),
    "k_caucasus": ("Ziskaukâsjen", "Track_K_Choronym", "Contains only d_ciscaucasia (North Caucasus)"),
    "k_cuman": ("Sakasteppe", "Track_K_Choronym", "Pre-867 Saka steppe (avoiding post-1050 Cuman and modern Kazakh Uly Dala)"),
    "k_damot": ("Damot", "Track_K_Choronym", "Ethiopian Damot"),
    "k_dzungaria": ("Bêting", "Track_K_Choronym", "Pre-867 Tang Beiting / Beshbalik (Dzungaria is 17th-c. Dzungar Khanate)"),
    "k_egypt": ("Egipten", "Track_K_Anchor", "Canonical Tarraconian Egypt"),
    "k_ghana": ("Wagadu", "Track_K_Choronym", "Pre-867 Soninke Wagadu"),
    "k_gobi": ("Gobi", "Track_K_Choronym", "Gobi steppe"),
    "k_guinea": ("Krûlant", "Track_K_Choronym", "Pre-867 Kru forest coast (Guinea is 14th-15th c. exonym)"),
    "k_gur": ("Gurlant", "Track_K_Choronym", "Gur / Voltaic region"),
    "k_hausaland": ("Hausalant", "Track_K_Choronym", "Hausa region"),
    "k_igbo-benue": ("Igbobenue", "Track_K_Choronym", "Igbo-Benue basin"),
    "k_jazira": ("Dschasîra", "Track_K_Choronym", "Upper Mesopotamia / al-Jazira"),
    "k_kabulistan": ("Kabulistân", "Track_K_Choronym", "Kabulistan / Zabulistan"),
    "k_khorasan": ("Chorâsân", "Track_K_Choronym", "Greater Khorasan"),
    "k_kipchak": ("Kimâken", "Track_K_Choronym", "Pre-867 Kimak/Irtysh steppe (avoiding post-867 Kipchak)"),
    "k_maghreb": ("Magrep", "Track_K_Choronym", "Western Maghreb"),
    "k_mali": ("Manding", "Track_K_Choronym", "Pre-867 Manding heartland (Mali Empire is 13th c.)"),
    "k_mesopotamia": ("Mesopotâmjen", "Track_K_Anchor", "Classical Lower Mesopotamia"),
    "k_naimania": ("Kargassîa", "Track_K_Choronym", "Altai-Sayan steppe (Naiman is post-11th c.)"),
    "k_nubia": ("Nûbjen", "Track_K_Choronym", "Classical Nubia"),
    "k_ob": ("Oblant", "Track_K_Choronym", "Ob river basin"),
    "k_oghuz_il": ("Ogusil", "Track_K_Choronym", "Oghuz steppe / Aral-Caspian"),
    "k_otuken": ("Ötüken", "Track_K_Choronym", "Orkhon/Ötüken Turkic heartland"),
    "k_persia": ("Persîe", "Track_K_Anchor", "Canonical Tarraconian Persia"),
    "k_pontic_steppe": ("Sarmâtjen", "Track_K_Choronym", "Classical Sarmatia (avoiding post-1050 Cumania)"),
    "k_qara_dala": ("Torgai", "Track_K_Choronym", "Pre-867 Torgay steppe (Qara Dala is modern Kazakh)"),
    "k_sahara": ("Sahâra", "Track_K_Choronym", "Central Sahara (Fezzan-Tuareg)"),
    "k_sao": ("Sao", "Track_K_Choronym", "Pre-867 Sao/Chari civilization"),
    "k_shiwei": ("Schiwei", "Track_K_Choronym", "Pre-867 Shiwei confederacy"),
    "k_songhay": ("Kawkaw", "Track_K_Choronym", "Pre-867 Gao/Kawkaw"),
    "k_syria": ("Sîrjen", "Track_K_Anchor", "Classical Syria"),
    "k_transoxiana": ("Sogdjen", "Track_K_Choronym", "Classical Sogdiana / Transoxiana"),
    "k_yemen": ("Jemen", "Track_K_Choronym", "Tarraconian Yemen"),
    "k_yorubaland": ("Îfe", "Track_K_Choronym", "Pre-867 Ile-Ife heartland (pan-ethnic Yoruba is 17th-19th c.)"),
    "k_yugra": ("Jugra", "Track_K_Choronym", "Ugric Ob-Irtysh Yugra"),
    "k_zanj": ("Santsch", "Track_K_Choronym", "East African Swahili/Zanj coast"),

    # South & Southeast Asia + Tibet
    "k_andhra": ("Andra", "Track_K_Choronym", "Classical Andhra"),
    "k_bengal": ("Wanga", "Track_K_Choronym", "Pre-867 classical Vanga (Bengal standardized 13th-14th c.)"),
    "k_bihar": ("Magada", "Track_K_Choronym", "Pre-867 classical Magadha (Bihar is 12th-13th c.)"),
    "k_champa": ("Tschampa", "Track_K_Choronym", "Pre-867 Champa"),
    "k_chenla": ("Tschenla", "Track_K_Choronym", "Pre-867 Chenla"),
    "k_dvaravati": ("Dwârawatî", "Track_K_Choronym", "Pre-867 Mon Dvaravati"),
    "k_funan": ("Kambudscha", "Track_K_Choronym", "867 Khmer Kambuja realm (Funan ended in 6th-7th c.)"),
    "k_gondwana": ("Gondwâna", "Track_K_Choronym", "Gondwana"),
    "k_guge": ("Schangschung", "Track_K_Choronym", "Pre-867 Zhangzhung (Kingdom of Guge founded 10th c.)"),
    "k_gujarat": ("Gudschârât", "Track_K_Choronym", "Gujarat"),
    "k_himalaya": ("Himâlaja", "Track_K_Choronym", "Himalayan kingdoms"),
    "k_hujung_medini": ("Hudschungmedîni", "Track_K_Choronym", "Malay Peninsula (Hujung Medini)"),
    "k_kabisay-an": ("Kabisajan", "Track_K_Choronym", "Visayas / Kabisayan"),
    "k_kamarupa": ("Kâmarûpa", "Track_K_Choronym", "Pre-867 Kamarupa / Assam"),
    "k_karnata": ("Karnâta", "Track_K_Choronym", "Karnataka / Deccan"),
    "k_kashmir": ("Kaschmîr", "Track_K_Choronym", "Kashmir & Pamir"),
    "k_kham": ("Kam", "Track_K_Choronym", "Eastern Tibetan Kham"),
    "k_kosala": ("Kosala", "Track_K_Choronym", "Classical Kosala"),
    "k_lanka": ("Lanka", "Track_K_Choronym", "Sri Lanka"),
    "k_lhomon": ("Lhomon", "Track_K_Choronym", "Bhutan / Lhomon"),
    "k_lusung": ("Lusung", "Track_K_Choronym", "Luzon / Lusung"),
    "k_maharastra": ("Mahârâschtra", "Track_K_Choronym", "Maharashtra"),
    "k_malayadvipa": ("Malâjadwîpa", "Track_K_Choronym", "Sumatra / Malayadvipa"),
    "k_malwa": ("Malwa", "Track_K_Choronym", "Classical Malwa"),
    "k_maryul": ("Marjül", "Track_K_Choronym", "Ladakh / Maryul"),
    "k_orissa": ("Kalinga", "Track_K_Choronym", "Pre-867 classical Kalinga (Orissa is later form)"),
    "k_punjab": ("Takkadesa", "Track_K_Choronym", "Pre-867 Takkadesa (Persian Panj-ab entered use in 11th c.)"),
    "k_rajputana": ("Mâru", "Track_K_Choronym", "Pre-867 classical Maru-desa (Rajputana is late-medieval/Mughal)"),
    "k_sindh": ("Sint", "Track_K_Choronym", "Sindh"),
    "k_sulawesi": ("Luwu", "Track_K_Choronym", "Pre-867 Luwu polity (Sulawesi is 16th-c. era name)"),
    "k_tamilakam": ("Tamilakam", "Track_K_Choronym", "Classical Tamilakam"),
    "k_tanjungnagara": ("Kutai", "Track_K_Choronym", "Pre-867 Kutai / Borneo (Tanjungnagara is 14th-c. Majapahit)"),
    "k_telingana": ("Telingâna", "Track_K_Choronym", "Telangana"),
    "k_tsang": ("Zang", "Track_K_Choronym", "Central-west Tibetan Tsang"),
    "k_u": ("Ü", "Track_K_Choronym", "Central Tibetan Ü"),
    "k_yavakadvipa": ("Jawakadwîpa", "Track_K_Choronym", "Java / Yavakadvipa"),

    # Sinosphere / East Asia
    "k_amur": ("Amur", "Track_K_Sino", "Amur / Heilongjiang basin"),
    "k_aynumosir": ("Ajnumoschir", "Track_K_Sino", "Ainu Mosir (Hokkaido-Sakhalin)"),
    "k_azuma": ("Asuma", "Track_K_Sino", "Eastern Japan (Azuma)"),
    "k_baekje": ("Bêkdsche", "Track_K_Sino", "Korean Three Kingdoms Baekje"),
    "k_balhae": ("Balhê", "Track_K_Sino", "Parhae / Balhae"),
    "k_daibei": ("Daibei", "Track_K_Sino", "Daibei"),
    "k_fujian": ("Fudschian", "Track_K_Sino", "Fujian"),
    "k_goguryeo": ("Gogurjô", "Track_K_Sino", "Goguryeo"),
    "k_guannei": ("Guannei", "Track_K_Sino", "Guannei"),
    "k_hebei": ("Hebei", "Track_K_Sino", "Hebei"),
    "k_khitan": ("Kitan", "Track_K_Sino", "Khitan / Liao"),
    "k_liangzhe": ("Liangdsche", "Track_K_Sino", "Liangzhe"),
    "k_lingxi": ("Lingschi", "Track_K_Sino", "Lingxi / Guangxi"),
    "k_luzhen": ("Luschen", "Track_K_Sino", "Luzhen / Dongping"),
    "k_qianzhong": ("Tschiandschong", "Track_K_Sino", "Qianzhong"),
    "k_qingxu": ("Tschingschü", "Track_K_Sino", "Qingxu / Shandong"),
    "k_raole": ("Raole", "Track_K_Sino", "Raole / Yan"),
    "k_shannan": ("Schannan", "Track_K_Sino", "Shannan / Jinghu"),
    "k_silla": ("Schilla", "Track_K_Sino", "Silla"),
    "k_tsukushi": ("Zukuschi", "Track_K_Sino", "Kyushu / Tsukushi"),
    "k_viet": ("Namwiet", "Track_K_Sino", "Pre-867 Nam Viet / Annam (replacing $dai_viet$ placeholder)"),
    "k_xia": ("Schia", "Track_K_Sino", "Xia / Ordos"),
    "k_youji": ("Joudschi", "Track_K_Sino", "Youji / Yan"),
}


def main():
    w1 = json.load(open(os.path.join(ROOT, "data/kingdom_wave1_constituent_audit.json"), encoding="utf-8"))["kingdoms"]
    kprof = json.load(open(os.path.join(ROOT, "data/kingdom_toponymic_profiles.json"), encoding="utf-8"))["kingdoms"]
    kgeo = json.load(open(os.path.join(ROOT, "data/kingdom_geography.json"), encoding="utf-8"))["kingdoms"]

    w2_records = {}
    missing = []
    for kk, p in sorted(kprof.items()):
        if p["slug_match_class"] != "independent_kingdom":
            continue
        if kk not in WAVE2_CURATED:
            missing.append(kk)
            continue
        stem, track, note = WAVE2_CURATED[kk]
        w2_records[kk] = {
            "kingdom_key": kk,
            "empire": p["hierarchy"]["empire"],
            "slug_match_class": p["slug_match_class"],
            "duchy_count": kgeo[kk]["duchy_count"],
            "capital_duchy": p["capital_duchy"],
            "capital_duchy_v2_name": p["capital_duchy_v2_name"],
            "verdict": "curated_macro_choronym",
            "proposed_stem": stem,
            "proposed_track": track,
            "rationale": note,
        }

    assert not missing, f"Unresolved Wave K2 kingdoms: {missing}"

    master = {}
    master.update(w1)
    master.update(w2_records)
    assert len(master) == 213, f"Expected 213 total kingdoms, got {len(master)}"

    w2_path = os.path.join(ROOT, "data/kingdom_wave2_audit.json")
    with open(w2_path, "w", encoding="utf-8") as f:
        json.dump({"schema_version": "1.0.0", "wave": "K2", "total_audited": len(w2_records), "kingdoms": w2_records}, f, ensure_ascii=False, indent=2)

    master_path = os.path.join(ROOT, "data/kingdom_anachronicity_audit_master.json")
    with open(master_path, "w", encoding="utf-8") as f:
        json.dump({"schema_version": "1.0.0", "total_audited": len(master), "kingdoms": dict(sorted(master.items()))}, f, ensure_ascii=False, indent=2)

    print(f"Wrote {w2_path} ({len(w2_records)} kingdoms)")
    print(f"Wrote {master_path} ({len(master)} kingdoms)")


if __name__ == "__main__":
    main()

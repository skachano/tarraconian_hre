#!/usr/bin/env python3
"""
scripts/audit_county_wave2_batch5.py

Audits all 147 Wave 2 Batch 5 independent county slugs across Greater Iran,
Central Asia & Eurasian Steppe (e_tartaria: 15, e_mongolia: 43, e_turan: 20,
e_caspian-pontic_steppe: 5, e_persia: 23, e_volga-ural: 4, e_siberia: 5,
e_kirghiz_khanate: 9, e_amur: 23).

Outputs:
  - 9 empire shards in data/county_anachronicity_audit/county_audit_<empire>.json
  - data/county_wave2_batch5_audit.json (combined Batch 5 bundle)
"""

import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
OUT_SHARD_DIR = os.path.join(DATA_DIR, "county_anachronicity_audit")

BATCH5_EMPIRES = (
    "e_tartaria",
    "e_mongolia",
    "e_turan",
    "e_caspian-pontic_steppe",
    "e_persia",
    "e_volga-ural",
    "e_siberia",
    "e_kirghiz_khanate",
    "e_amur",
)

# Format: county_key -> (classification, is_867, county_basis, recommended_track, stem_or_None, rationale)
CURATED_BATCH5 = {
    # =========================================================================
    # e_tartaria (15)
    # =========================================================================
    "c_balashagun": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Spelling variant of capital b_balasaghun (restored Suyabstein)."),
    "c_chamil": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Medieval Uyghur/Mongol name of capital b_hami (restored Jiwutôr)."),
    "c_eghiz_kara": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Spelling variant of capital b_eghiz_kala."),
    "c_kara_asirgan": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Underscore variant of capital b_kara-asirgan."),
    "c_koi-bagar": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Orthographic variant of capital b_koy-bagar."),
    "c_yangjibaliq": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Orthographic variant of capital b_yangjibalik."),
    "c_aral_karakum": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Aral Karakum", "Pre-867 Aral Karakum desert steppe."),
    "c_harhiraa": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Harhiraa", "Pre-867 Altai massif Kharkhiraa."),
    "c_tavan_bogd": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Tavan Bogd", "Altai mountain massif Tavan Bogd."),
    "c_teniz": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Teniz", "Pre-867 Tengiz lake basin (Saryarka)."),
    "c_aigun": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Misplaced/post-867 Kazakh steppe county; inherit capital v2."),
    "c_koksemey": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern Kazakh compound (Semey 1718); inherit capital v2 (Karlukburch)."),
    "c_kulan_uynak": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Later Kazakh steppe place name; inherit regenerated capital v2."),
    "c_qyzylteniz": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern Kazakh compound; inherit regenerated capital v2."),
    "c_togotai": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-867 steppe county; inherit regenerated capital v2."),

    # =========================================================================
    # e_mongolia (43)
    # =========================================================================
    "c_SW_hailar": ("capital_alias", False, "island_or_physiographic", "Track_C_Choronym", "Hailar", "Pre-867 Hailar River basin matching capital b_FIC_Mong_Hailargol."),
    "c_SW_hulunbuir": ("capital_alias", False, "island_or_physiographic", "Track_C_Choronym", "Hulunbuir", "Pre-867 Hulun-Buir lake steppe matching capital b_FIC_Mong_Oyuhulun."),
    "c_SW_lingxiguo": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Mod-prefixed alias of capital b_FIC_Amur_Jialingxi."),
    "c_SW_powoguo": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Mod-prefixed alias of capital b_FIC_Amur_Jiapowo."),
    "c_SW_talbai": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_FIC_Mong_Mongotalbai."),
    "c_anja": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Suffix-trimmed alias of capital b_anja_TUV."),
    "c_em_dutulun": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_fic_mong_dutulunels."),
    "c_em_hepung": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_mong_hepung."),
    "c_em_zhen": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_mong_zhen."),
    "c_gobi_ongi_gol": ("capital_alias", False, "island_or_physiographic", "Track_C_Choronym", "Ongi", "Pre-867 Ongi River basin matching capital b_gobi_deed_ongi."),
    "c_kada": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Suffix-trimmed alias of capital b_kada_MON."),
    "c_kyzylkul": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_bolsho_kyzylkul."),
    "c_mana": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Suffix-trimmed alias of capital b_mana_MON."),
    "c_EM_shilka": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Shilka", "Pre-867 Shilka River valley (Shiwei homeland)."),
    "c_EM_yujuelu": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Yujuelu", "Tang-era Shiwei tribal division Yujuelu."),
    "c_SW_dongcheziguo": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Chezi", "Tang-era Heichezi Shiwei tribal territory."),
    "c_SW_ergunia": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Ergun", "Pre-867 Argun / Ergun River basin (Ergunekon)."),
    "c_SW_heiergun": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Lower Ergun", "Pre-867 lower Argun/Amur confluence."),
    "c_SW_heiheguo": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Heihe", "Pre-867 Amur/Black River (Heishui) upper basin."),
    "c_SW_mengwuo": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Mengwu", "Tang-era Mengwu Shiwei (proto-Mongols, Old Book of Tang)."),
    "c_SW_zhongcheziguo": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Middle Chezi", "Tang-era central Heichezi Shiwei territory."),
    "c_baigaluuls": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Baikal", "Pre-867 Lake Baikal region (Tengis / Baigal)."),
    "c_tunka": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Tunka", "Pre-867 Tunka Valley west of Lake Baikal."),
    "c_uul_chors": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Shors", "Indigenous Turkic Shor highland territory (Shoria)."),
    "c_EM_kizilkhentii": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined steppe compound; inherit regenerated capital v2."),
    "c_EM_tsetsen": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "17th-c. Qing Khalkha Setsen Khan aimag; inherit capital v2."),
    "c_SW_hongxingan": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern Chinese Greater Khingan label; inherit capital v2."),
    "c_em_akhulun": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined steppe county; inherit regenerated capital v2."),
    "c_em_dadaels": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined steppe compound; inherit regenerated capital v2."),
    "c_em_gobidada": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined steppe compound; inherit regenerated capital v2."),
    "c_em_karakopi": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined steppe county; inherit regenerated capital v2."),
    "c_em_khartereg": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined steppe county; inherit regenerated capital v2 (Buirsê)."),
    "c_em_kherulendada": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined steppe compound; inherit regenerated capital v2."),
    "c_gobi_abakhai": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-16th-c. Abaga/Abaganar Mongol banner; inherit capital v2."),
    "c_gobi_abga": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-16th-c. Abaga Mongol banner; inherit regenerated capital v2."),
    "c_gobi_dorngovi": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern 20th-c. Mongolian province (Dornogovi); inherit capital v2."),
    "c_gobi_maominggan": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "17th-c. Qing Maoming'an Mongol banner; inherit capital v2."),
    "c_gobi_sonkhot": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-867 Mongol banner; inherit regenerated capital v2."),
    "c_gobi_ulaan_govi": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern Mongol Gobi label; inherit regenerated capital v2."),
    "c_gobi_ulaantatar": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined steppe compound; inherit regenerated capital v2."),
    "c_karabaigal": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined Baikal compound; inherit regenerated capital v2 (Vitimveste)."),
    "c_kuzbas": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "20th-c. Soviet coal-basin acronym (Kuzbass); inherit capital v2."),
    "c_uulynkhol": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined steppe county; inherit regenerated capital v2."),

    # =========================================================================
    # e_turan (20)
    # =========================================================================
    "c_aksu": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Suffix-trimmed alias of capital b_aksu_mongolia (restored Gumo)."),
    "c_cabardinia": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Late medieval Kabardia (15th c.) matching capital b_cabarda; inherit capital v2."),
    "c_karran": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_upper_karran."),
    "c_terek_pass": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Pass-qualified alias of capital b_terek."),
    "c_aralkizil": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Aral", "Pre-867 Aral Sea / Kyzylkum border steppe."),
    "c_buzachi": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Buzachi", "Caspian peninsula Buzachi."),
    "c_dunhuang": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Dunhuang", "Han/Tang pre-867 Silk Road commandery Dunhuang (111 BCE)."),
    "c_ferghana": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Ferghana", "Classical/pre-867 Sogdian/Iranian valley kingdom Ferghana (Dayuan)."),
    "c_garabogazkol": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Garabogaz", "Caspian lagoon Garabogazköl."),
    "c_khuttal": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Khuttal", "Pre-867 Hephthalite/Sogdian principality Khuttal (7th–9th c.)."),
    "c_luobupo": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Lop Nur", "Classical/pre-867 Lop Nur basin (capital b_dunhuang also resolved Lop Nur)."),
    "c_mangyshlak": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Mangyshlak", "Medieval Oghuz/Caspian peninsula Mangyshlak (Siyāh-kūh)."),
    "c_nasaiya": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Nasaiya", "Early Islamic Ferghana sub-district Nasaiya."),
    "c_oshrusana": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Osrushana", "Pre-867 Sogdian principality Ustrushana / Osrushana (Afshins)."),
    "c_qaraustyurt": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "West Ustyurt", "Western Ustyurt Plateau."),
    "c_qyzylustyurt": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "East Ustyurt", "Eastern Ustyurt Plateau."),
    "c_uzboy": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Uzboy", "Ancient Oxus paleochannel Uzboy."),
    "c_wakhsh": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Wakhsh", "Pre-867 Vakhsh River & Bactrian district Wakhsh."),
    "c_zarafshan": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Zarafshan", "Pre-867 Sogdian river valley Polytimetus / Zarafshan."),
    "c_zichia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Zichia", "Classical/Byzantine Circassian coastland Zichia (Zygii)."),

    # =========================================================================
    # e_caspian-pontic_steppe (5)
    # =========================================================================
    "c_lower_dniepr": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Lower Dniepr", "Classical/pre-867 lower Borysthenes / Dnieper steppe."),
    "c_mugodzhar_hills": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Mugodzhar", "Southern Ural extension hills Mugodzhar."),
    "c_anket": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Unattested/late Ciscaucasian county slug; inherit capital v2."),
    "c_khumar": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Misplaced Azov county slug; inherit regenerated capital v2."),
    "c_qyzylyaitsk": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Anachronistic modern Yaitsk/Ural compound; inherit capital v2."),

    # =========================================================================
    # e_persia (23)
    # =========================================================================
    "c_amol": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Short stem of pre-867 Oxus crossing capital b_amol-e-shatt."),
    "c_marvarrud": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Hyphen-stripped variant of pre-867 capital b_marv-ar-rud."),
    "c_panjgur": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Makran name of pre-867 capital b_bannajbur (resolved Pandschgur)."),
    "c_qazwin": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Spelling variant of pre-867 capital b_qazvin (Kazwinburch)."),
    "c_sabzevar": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Later Persian name of pre-867 capital b_asfuzar (Sabzawar-i Herat)."),
    "c_aran": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Arran", "Classical/pre-867 Caucasian Albania / Arran."),
    "c_badghis": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Badghis", "Pre-867 Hephthalite/Khorasan highland district Badghis."),
    "c_baduspan": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Paduspan", "Pre-867 Tabaristan dynasty/region Paduspan (founded 665 CE)."),
    "c_baihaq": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Baihaq", "Pre-867 Sasanian/Abbasid Khorasan district Bayhaq."),
    "c_bakharz": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Bakharz", "Pre-867 Sasanian/Abbasid Khorasan district Bakharz."),
    "c_east-tokharestan": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "East Tokharistan", "Pre-867 eastern Bactria / Tokharistan."),
    "c_guzgan": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Guzgan", "Pre-867 Khorasan/Bactrian principality Guzgan (Farighunids)."),
    "c_jabal_kufs": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Kufs", "Pre-867 Kerman mountain region Jabal al-Qufs (Kofich)."),
    "c_juwain": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Juwain", "Pre-867 Khorasan district Juvayn."),
    "c_mazandaran": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mazandaran replaced Tabaristan post-11th c.; promote pre-867 capital Amul."),
    "c_mugan": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Mugan", "Pre-867 Caspian steppe plain Mughan."),
    "c_rivsharan": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Rivsharan", "Early medieval Gharjistan/Murghab district Rivsharan."),
    "c_shaki": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Shaki", "Pre-867 Caucasian Albanian/Armenian principality Shaki."),
    "c_turan": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Turan", "Pre-867 medieval Baluchistan/Qusdar district Turan (al-Tabari)."),
    "c_upper_ghur": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Upper Ghur", "Pre-867 eastern highland Ghur (Hari Rud headwaters)."),
    "c_west-tokharestan": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "West Tokharistan", "Pre-867 western Bactria / Tokharistan."),
    "c_zabulistan": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Zabulistan", "Pre-867 Zunbil kingdom of Zabulistan (7th–9th c.)."),
    "c_zirkuh": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Later Quhistan sub-district ('Under the Mountain'); inherit capital v2."),

    # =========================================================================
    # e_volga-ural (4)
    # =========================================================================
    "c_yar-calli": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Hyphen variant of post-867 capital b_yar_calli."),
    "c_ilek": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Ilek", "Pre-867 Ilek River basin (Ural tributary)."),
    "c_uraltau": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Uraltau", "Southern Ural watershed ridge Uraltau."),
    "c_martyuba": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Unattested/late Volga-Ural county slug; inherit capital v2."),

    # =========================================================================
    # e_siberia (5)
    # =========================================================================
    "c_chulym": ("capital_alias", False, "island_or_physiographic", "Track_C_Choronym", "Chulym", "Pre-867 Chulym River basin matching capital b_chulym_bis."),
    "c_kazym": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Kazym", "Indigenous Khanty Kazym River principality/basin."),
    "c_koda": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Koda", "Indigenous Ob-Ugric/Khanty principality Koda."),
    "c_sosva": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Sosva", "Indigenous Mansi/Khanty Sosva River basin."),
    "c_belogorje": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "17th-c. Russian colonial Siberian name (Belogorye); inherit capital v2."),

    # =========================================================================
    # e_kirghiz_khanate (9)
    # =========================================================================
    "c_darkhad_valley": ("capital_alias", False, "island_or_physiographic", "Track_C_Choronym", "Darkhad", "Pre-867 Khövsgöl Darkhad basin matching capital b_darkhad."),
    "c_kara_khol": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Suffix-trimmed alias of capital b_kara_khol_TUV."),
    "c_central_tannu": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Tannu", "Central Tannu-Ola range (Tangnu)."),
    "c_eastern_tannu": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "East Tannu", "Eastern Tannu-Ola range."),
    "c_western_tannu": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "West Tannu", "Western Tannu-Ola range."),
    "c_ulantaiga": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Ulaan Taiga", "Sayan/Khövsgöl mountain range Ulaan Taiga."),
    "c_burugu_aallar": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern Tuvan administrative phrase ('front settlements'); inherit capital v2."),
    "c_chagdy_aallar": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern Tuvan administrative phrase; inherit regenerated capital v2."),
    "c_songuu_aallar": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern Tuvan administrative phrase ('rear settlements'); inherit capital v2."),

    # =========================================================================
    # e_amur (23)
    # =========================================================================
    "c_eman_amgun": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_amgun."),
    "c_eman_beihean": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_beihean."),
    "c_eman_birija": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_birija."),
    "c_eman_choripi": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_choripi."),
    "c_eman_heishuiyang": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_heishuiyang."),
    "c_eman_kerin": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_kerin."),
    "c_eman_khadul": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_khadul."),
    "c_eman_mohean": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_mohean."),
    "c_eman_nimen": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_nimen."),
    "c_eman_tudali": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_tudali."),
    "c_eman_tugur": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_tugur."),
    "c_eman_turma": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_turma."),
    "c_eman_urmi": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_urmi."),
    "c_eman_wuguihai": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_wuguihai."),
    "c_eman_yam_alin": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_yam_alin."),
    "c_eman_yerenhe": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix-stripped alias of capital b_fic_eman_yerenhe."),
    "c_iskar": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_iskar_hokkaido (Ishikari)."),
    "c_eman_murkonno": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined Amur county slug; inherit regenerated capital v2."),
    "c_eman_urehokto": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod-coined Amur county slug; inherit regenerated capital v2."),
    "c_chupka": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Chupka", "Indigenous Ainu directional region Chupka (East / Kurils)."),
    "c_menas": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Menas", "Indigenous Ainu directional region Menas (Eastern Hokkaido)."),
    "c_simenas": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Simenas", "Indigenous Ainu directional region Simenas (Southeastern Hokkaido)."),
    "c_sum": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Sum", "Indigenous Ainu directional region Sum (Western Hokkaido)."),
}


def main():
    os.makedirs(OUT_SHARD_DIR, exist_ok=True)
    prof = json.load(open(os.path.join(DATA_DIR, "county_toponymic_profiles.json"), encoding="utf-8"))["counties"]
    pools = json.load(open(os.path.join(DATA_DIR, "county_areal_candidate_pools.json"), encoding="utf-8"))["counties"]

    b5_keys = sorted(
        ck for ck, r in prof.items()
        if r["slug_match_class"] == "independent_county" and r["hierarchy"]["empire"] in BATCH5_EMPIRES
    )
    missing = set(b5_keys) - set(CURATED_BATCH5.keys())
    extra = set(CURATED_BATCH5.keys()) - set(b5_keys)
    assert not missing and not extra, f"Batch 5 parity error! missing={missing}, extra={extra}"

    combined = {}
    by_empire = {e: {} for e in BATCH5_EMPIRES}
    cls_counts = Counter()
    track_counts = Counter()

    for ck in b5_keys:
        r = prof[ck]
        ek = r["hierarchy"]["empire"]
        cap = r["capital_profile"]
        cls, is867, basis, track, stem, rationale = CURATED_BATCH5[ck]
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

    for ek in BATCH5_EMPIRES:
        shard_cls = Counter(v["classification"] for v in by_empire[ek].values())
        shard_trk = Counter(v["recommended_track"] for v in by_empire[ek].values())
        shard_out = {
            "metadata": {
                "schema_version": "1.0.0",
                "empire": ek,
                "batch": "Wave 2 Batch 5 (Greater Iran, Central Asia & Steppe)",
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
            "batch": "Wave 2 Batch 5 (Greater Iran, Central Asia & Steppe)",
            "empires": list(BATCH5_EMPIRES),
            "total_independent_counties": len(combined),
            "classification_counts": dict(sorted(cls_counts.items())),
            "recommended_track_counts": dict(sorted(track_counts.items())),
        },
        "counties": combined,
    }
    comb_path = os.path.join(DATA_DIR, "county_wave2_batch5_audit.json")
    with open(comb_path, "w", encoding="utf-8") as f:
        json.dump(combined_out, f, ensure_ascii=False, indent=2)

    print(f"Wrote {comb_path} ({os.path.getsize(comb_path)/1024:.1f} KB) + {len(BATCH5_EMPIRES)} empire shards.")
    print(json.dumps(combined_out["metadata"], indent=2))


if __name__ == "__main__":
    main()
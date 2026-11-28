#!/usr/bin/env python3
"""
scripts/audit_county_wave2_batch2.py

Audits all 127 Wave 2 Batch 2 independent county slugs across Central, Eastern &
Byzantine Europe (e_russia: 4, e_byzantium: 26, e_west_slavia: 25, e_illyria: 22,
e_carpathia: 4, e_wendish_empire: 12, e_anatolia: 23, e_macedonia: 11).

Outputs:
  - 8 empire shards in data/county_anachronicity_audit/county_audit_<empire>.json
  - data/county_wave2_batch2_audit.json (combined Batch 2 bundle)
"""

import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
OUT_SHARD_DIR = os.path.join(DATA_DIR, "county_anachronicity_audit")

BATCH2_EMPIRES = (
    "e_russia",
    "e_byzantium",
    "e_west_slavia",
    "e_illyria",
    "e_carpathia",
    "e_wendish_empire",
    "e_anatolia",
    "e_macedonia",
)

# Format: county_key -> (classification, is_867, county_basis, recommended_track, stem_or_None, rationale)
CURATED_BATCH2 = {
    # =========================================================================
    # e_russia (4)
    # =========================================================================
    "c_onega_BJA": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Regional-suffix alias of capital b_onega."),
    "c_ustyug": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of post-867 capital b_veliky_ustyug."),
    "c_valdai": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Valdai", "Pre-867 Finnic/East Slavic upland & lake region Valdai."),
    "c_vodi": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Vod", "Pre-867 Finnic tribe Vod / Votians (Vodskaya pyatina)."),

    # =========================================================================
    # e_byzantium (26)
    # =========================================================================
    "c_chandax": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Arab/Byzantine name of pre-867 capital b_iraklio (Heraklion / Chandax)."),
    "c_naissus": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Latin spelling variant of pre-867 capital b_naissos."),
    "c_thessalonika": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Spelling variant of pre-867 capital b_thessaloniki (Sâlonîch)."),
    "c_apulia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Apulia", "Classical Roman & Byzantine province Apulia."),
    "c_azysia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Azysia", "Classical/Byzantine Cappadocian district Azysia."),
    "c_bithynia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Bithynia", "Classical Roman & Byzantine province Bithynia."),
    "c_chalkidike": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Chalkidike", "Classical/Byzantine peninsula Chalkidike."),
    "c_duklja": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Duklja", "Classical Doclea / early medieval Slavic principality Duklja."),
    "c_galatia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Galatia", "Classical Roman & Byzantine province Galatia."),
    "c_helenopontus": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Helenopontus", "Late Roman & Byzantine province Helenopontus (4th c.)."),
    "c_honorias": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Honorias", "Late Roman & Byzantine province Honorias (4th c.)."),
    "c_lydia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Lydia", "Classical Roman & Byzantine province Lydia."),
    "c_mysia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Mysia", "Classical Roman & Byzantine province Mysia."),
    "c_phrygia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Phrygia", "Classical Roman & Byzantine province Phrygia."),
    "c_pirin": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Pirin", "Pre-867 Slavic oronym Pirin (Perun mountain massif)."),
    "c_podrinje": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Podrinje", "Early medieval Slavic Drina river-basin region Podrinje."),
    "c_pomoravlje": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Pomoravlje", "Early medieval Slavic Morava river-basin region Pomoravlje."),
    "c_pomorje": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Pomorje", "Early medieval Adriatic coastland Pomorje (Maritima)."),
    "c_rashka": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Raska", "Early medieval Serbian core župa Raška (Arsa / Ras)."),
    "c_rhodopes": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Rhodope", "Classical Roman province & mountain range Rhodope."),
    "c_thessalia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Thessalia", "Classical & Byzantine province Thessalia."),
    "c_thessaliotis": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Thessaliotis", "Classical Thessalian tetrad Thessaliotis."),
    "c_travunia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Travunia", "Early medieval Slavic principality Travunia (DAI)."),
    "c_hvosno": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "11th-c. Byzantine/Serbian župa name (1018); inherit regenerated capital v2."),
    "c_sumadija": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Early modern 18th-c. regional name (Šumadija); inherit capital v2 (Tribali)."),
    "c_zlatibor": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Early modern 18th-c. oronym (Zlatibor); inherit regenerated capital v2."),

    # =========================================================================
    # e_west_slavia (25)
    # =========================================================================
    "c_cherven": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Suffix-trimmed alias of capital b_cherven_VOL."),
    "c_czerska": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of post-867 capital b_czersk."),
    "c_dobrzynska": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of post-867 capital b_dobrzyn."),
    "c_gnieznienska": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of capital b_gniezno."),
    "c_gostyninska": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of post-867 capital b_gostynin."),
    "c_kaliska": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of pre-867 capital b_kalisz (Kalisch)."),
    "c_krakowska": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of capital b_krakow."),
    "c_leczycka": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of post-867 capital b_leczyca."),
    "c_lipto": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Hungarian county stem matching capital b_liptoujvar."),
    "c_lomzynska": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of post-867 capital b_lomza."),
    "c_lubelska": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of post-867 capital b_lublin."),
    "c_lubusz": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish spelling variant of capital b_lebus."),
    "c_orava": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Slovak spelling variant of capital b_arva (resolved Orawa)."),
    "c_plocka": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of post-867 capital b_plock."),
    "c_poznanska": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of capital b_poznan."),
    "c_radomska": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of post-867 capital b_radom."),
    "c_sandomierska": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of post-867 capital b_sandomierz."),
    "c_sieradzka": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of post-867 capital b_sieradz."),
    "c_stezycka": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of post-867 capital b_stezyca."),
    "c_tarnowska": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of post-867 capital b_tarnow."),
    "c_wielunska": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of post-867 capital b_wielun."),
    "c_wschowska": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Polish ziemia adjective of post-867 capital b_wschowa."),
    "c_zakroczymska": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "11th-c. Polish ziemia (1065); inherit regenerated capital v2."),
    "c_krajna": ("pre867_choronym_or_ethnonym", True, "frontier_march", "Track_C_Choronym", "Krajna", "Early medieval Pomeranian-Polan borderland Krajna."),
    "c_kujawy": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Kujawy", "Early medieval West Slavic region Kuyavia (Goplans)."),

    # =========================================================================
    # e_illyria (22)
    # =========================================================================
    "c_cherso": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Italian exonym of pre-867 Adriatic island capital b_cres."),
    "c_dyrrachion": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Spelling variant of pre-867 capital b_dyracchion (Dirrachi)."),
    "c_vodica": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Stem variant of post-867 capital b_vodicevo."),
    "c_vukovar": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Variant of post-867 capital b_vakovo."),
    "c_aetolia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Aetolia", "Classical & Byzantine region Aetolia."),
    "c_arbanon": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Arbanon", "Classical Albani / medieval Arbanon (capital also Albanopel)."),
    "c_cetina": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Cetina", "Early medieval Croatian župa Cetina (DAI)."),
    "c_epeiros": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Epeiros", "Classical Roman & Byzantine province Epirus."),
    "c_gacka": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Gacka", "Early medieval Croatian župa Gacka (attested 819 CE, Guduscani)."),
    "c_lika": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Lika", "Early medieval Croatian župa Lika (DAI; capital also resolved Lika)."),
    "c_nicopolis": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Nicopolis", "Roman city & Byzantine theme of Nikopolis (founded 29 BCE)."),
    "c_pagania": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Pagania", "Early medieval Narentine principality Pagania (DAI)."),
    "c_polesine": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Polesine", "Early medieval Po-Adige delta district Polesine."),
    "c_rama": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Rama", "Early medieval Bosnian river-basin župa Rama."),
    "c_veneto": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Venetia", "Classical Roman & Byzantine province Venetia."),
    "c_vrbas": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Vrbas", "Classical Urpanus / Slavic Vrbas river basin."),
    "c_zachlumia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Zachlumia", "Early medieval Slavic principality Zahumlje / Zachlumia (DAI)."),
    "c_zagorje": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Zagorje", "Early medieval Croatian highland region Zagorje."),
    "c_zelengora": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Zelengora", "Slavic mountain massif Zelengora (capital b_gacko also resolved Zelengora)."),
    "c_donjikraji": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "13th-c. Bosnian land name (Donji Kraji, 1244); inherit capital v2 (Pliwa)."),
    "c_foggia": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "11th-c. Norman town Foggia; promote pre-867 Roman capital b_lucera (Lutschere)."),
    "c_zavrsje": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Anchor", "Duwno", "Late medieval Bosnian region (14th c.); promote pre-867 sub-barony b_duvno."),

    # =========================================================================
    # e_carpathia (4)
    # =========================================================================
    "c_hunyad": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of post-867 capital b_vajdahunyad."),
    "c_neamnt": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of post-867 capital b_piatra_neamnt."),
    "c_barcasag": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "13th-c. Burzenland/Barcaság (Teutonic 1211); inherit capital v2."),
    "c_szekelyfold": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "12th/13th-c. Székely settlement term; inherit regenerated capital v2."),

    # =========================================================================
    # e_wendish_empire (12)
    # =========================================================================
    "c_dorpat": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "German exonym of capital b_tartu."),
    "c_malbork": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "1274 Teutonic Marienburg/Malbork; inherit capital v2 (Trusopilis)."),
    "c_livs": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Livland", "Pre-867 Finnic tribe Livonians / Livs."),
    "c_natangia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Natangia", "Pre-867 Old Prussian tribal land Natangia."),
    "c_osel": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Osel", "Pre-867 Baltic island Saaremaa / Ösel (Eysysla)."),
    "c_scalovia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Scalovia", "Pre-867 Baltic tribal land Scalovia (Skalvians)."),
    "c_talava": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Talava", "Pre-867 Latgalian tribal land Tālava."),
    "c_vanemane": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Vanemane", "Pre-867 Curonian tribal land Vanema."),
    "c_vidzeme": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Vidzeme", "Traditional Latvian/Livonian central land Vidzeme."),
    "c_wiek": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Wiek", "Pre-867 Estonian coastal county Läänemaa / Wiek."),
    "c_yatvyagi": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Yatvyagi", "Pre-867 West Baltic tribe Yotvingians / Sudovians."),
    "c_zemigalians": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Semigallia", "Pre-867 Baltic tribal land Semigallia (Zemgale)."),

    # =========================================================================
    # e_anatolia (23)
    # =========================================================================
    "c_lycandus": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Latin spelling variant of post-867 capital b_lykandos (908 CE theme)."),
    "c_seleucia": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Latin spelling variant of pre-867 capital b_seleukia (Selefkia)."),
    "c_abkhazia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Abkhazia", "Pre-867 Kingdom of Abkhazia (Abasgia, 8th c.)."),
    "c_acampse": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Acampsis", "Classical/Byzantine river & coastal district Acampsis (Çoruh)."),
    "c_cappadocia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Cappadocia", "Classical Roman & Byzantine province/theme Cappadocia."),
    "c_caria": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Caria", "Classical Roman & Byzantine province Caria."),
    "c_cilicia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Cilicia", "Classical Roman & Byzantine province Cilicia."),
    "c_galatia_salutaris": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Galatia Salutaris", "Late Roman & Byzantine province Galatia Salutaris (4th c.)."),
    "c_guria": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Guria", "Pre-867 Georgian province Guria (attested c. 800 CE)."),
    "c_hereti": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Hereti", "Pre-867 Caucasian Albanian / Georgian kingdom of Hereti (8th c.)."),
    "c_isauria": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Isauria", "Classical Roman & Byzantine province Isauria."),
    "c_kakheti": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Kakheti", "Pre-867 Georgian principality of Kakheti (8th c.)."),
    "c_kartli": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Kartli", "Classical/pre-867 Iberian/Georgian core kingdom Kartli."),
    "c_klarjeti": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Klarjeti", "Pre-867 Georgian Bagratid province Klarjeti (8th–9th c.)."),
    "c_lower_galatia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Lower Galatia", "Classical/Byzantine eastern Galatian district."),
    "c_lycaonia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Lycaonia", "Classical Roman & Byzantine province Lycaonia."),
    "c_lycia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Lycia", "Classical Roman & Byzantine province Lycia."),
    "c_odishi": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Odishi", "Pre-867 Western Georgian / Mingrelian province Odishi."),
    "c_pacatiana": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Pacatiana", "Late Roman & Byzantine province Phrygia Pacatiana (4th c.)."),
    "c_pamphylia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Pamphylia", "Classical Roman & Byzantine province Pamphylia."),
    "c_pisidia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Pisidia", "Classical Roman & Byzantine province Pisidia."),
    "c_svaneti": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Svaneti", "Classical Suania / pre-867 highland Georgian province Svaneti."),
    "c_tao": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Tao", "Classical Taochi / pre-867 Georgian-Armenian province Tao/Tayk."),

    # =========================================================================
    # e_macedonia (11)
    # =========================================================================
    "c_byzantion": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Classical name of pre-867 imperial capital b_constantinople."),
    "c_korinthos": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Greek spelling of pre-867 capital b_corinth (Corint)."),
    "c_achaia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Achaia", "Classical Roman & Byzantine province Achaia."),
    "c_aeolis": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Aeolis", "Classical Greek & Byzantine coastal region Aeolis."),
    "c_attica": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Attica", "Classical & Byzantine region Attica."),
    "c_boeotia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Boeotia", "Classical & Byzantine region Boeotia."),
    "c_euboea": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Euboea", "Classical & Byzantine island Euboea (Negroponte is post-1204)."),
    "c_ionia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Ionia", "Classical & Byzantine Anatolian coastal region Ionia."),
    "c_laconia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Laconia", "Classical & Byzantine Peloponnesian region Laconia."),
    "c_lesbos": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Lesbos", "Classical & Byzantine Aegean island Lesbos."),
    "c_messenia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Messenia", "Classical & Byzantine Peloponnesian region Messenia."),
}


def main():
    os.makedirs(OUT_SHARD_DIR, exist_ok=True)
    prof = json.load(open(os.path.join(DATA_DIR, "county_toponymic_profiles.json"), encoding="utf-8"))["counties"]
    pools = json.load(open(os.path.join(DATA_DIR, "county_areal_candidate_pools.json"), encoding="utf-8"))["counties"]

    b2_keys = sorted(
        ck for ck, r in prof.items()
        if r["slug_match_class"] == "independent_county" and r["hierarchy"]["empire"] in BATCH2_EMPIRES
    )
    missing = set(b2_keys) - set(CURATED_BATCH2.keys())
    extra = set(CURATED_BATCH2.keys()) - set(b2_keys)
    assert not missing and not extra, f"Batch 2 parity error! missing={missing}, extra={extra}"

    combined = {}
    by_empire = {e: {} for e in BATCH2_EMPIRES}
    cls_counts = Counter()
    track_counts = Counter()

    for ck in b2_keys:
        r = prof[ck]
        ek = r["hierarchy"]["empire"]
        cap = r["capital_profile"]
        cls, is867, basis, track, stem, rationale = CURATED_BATCH2[ck]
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

    for ek in BATCH2_EMPIRES:
        shard_cls = Counter(v["classification"] for v in by_empire[ek].values())
        shard_trk = Counter(v["recommended_track"] for v in by_empire[ek].values())
        shard_out = {
            "metadata": {
                "schema_version": "1.0.0",
                "empire": ek,
                "batch": "Wave 2 Batch 2 (Central, Eastern & Byzantine Europe)",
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
            "batch": "Wave 2 Batch 2 (Central, Eastern & Byzantine Europe)",
            "empires": list(BATCH2_EMPIRES),
            "total_independent_counties": len(combined),
            "classification_counts": dict(sorted(cls_counts.items())),
            "recommended_track_counts": dict(sorted(track_counts.items())),
        },
        "counties": combined,
    }
    comb_path = os.path.join(DATA_DIR, "county_wave2_batch2_audit.json")
    with open(comb_path, "w", encoding="utf-8") as f:
        json.dump(combined_out, f, ensure_ascii=False, indent=2)

    print(f"Wrote {comb_path} ({os.path.getsize(comb_path)/1024:.1f} KB) + {len(BATCH2_EMPIRES)} empire shards.")
    print(json.dumps(combined_out["metadata"], indent=2))


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
scripts/audit_duchy_wave2_batch1.py

Audits all 152 Wave D2 Batch 1 independent duchy slugs across Europe (12 empires:
e_germany, e_france, e_britannia, e_scandinavia, e_russia, e_byzantium,
e_west_slavia, e_illyria, e_carpathia, e_wendish_empire, e_anatolia, e_macedonia).

Outputs:
  - 12 empire shards in data/duchy_anachronicity_audit/duchy_audit_<empire>.json
  - data/duchy_wave2_batch1_audit.json (combined Batch 1 bundle)
"""

import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
OUT_SHARD_DIR = os.path.join(DATA_DIR, "duchy_anachronicity_audit")

BATCH1_EMPIRES = (
    "e_germany",
    "e_france",
    "e_britannia",
    "e_scandinavia",
    "e_russia",
    "e_byzantium",
    "e_west_slavia",
    "e_illyria",
    "e_carpathia",
    "e_wendish_empire",
    "e_anatolia",
    "e_macedonia",
)

# Format: duchy_key -> (classification, is_867, duchy_basis, recommended_track, stem_or_None, rationale)
CURATED_D_BATCH1 = {
    # =========================================================================
    # e_germany (55)
    # =========================================================================
    "d_canterbury": ("capital_alias", True, "capital_seat", "Track_D_Cap", None, "Archdiocese of Canterbury; inherit pre-867 capital county Kent."),
    "d_gelre": ("capital_alias", False, "capital_seat", "Track_D_Cap", None, "Dutch form of capital county c_guelders; inherit capital county v2."),
    "d_gloucester": ("capital_alias", True, "capital_seat", "Track_D_Cap", None, "Short stem of capital county c_gloucestershire (Liechtburch)."),
    "d_lancaster": ("capital_alias", True, "capital_seat", "Track_D_Cap", None, "Post-867 Lancaster; promote pre-867 capital county c_cheshire (Tschester)."),
    "d_utrecht": ("capital_alias", True, "capital_seat", "Track_D_Cap", None, "Seat name of pre-867 capital county c_nedersticht (Ûzenflôz)."),
    "d_york": ("capital_alias", True, "capital_seat", "Track_D_Cap", None, "Seat name of pre-867 capital county c_north_riding (Wilhalmcastel)."),
    "d_carinthia": ("capital_alias", True, "ethnonym_land", "Track_D_Cap", None, "Latin/English form of pre-867 capital county c_karnten (Kärnten)."),
    "d_algarve": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Algarve", "Pre-867 Umayyad western province al-Gharb al-Andalus (8th c.)."),
    "d_alsace": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Elsass", "Merovingian/Carolingian Duchy of Alsace (Alisatia, 7th c.)."),
    "d_angria": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Engern", "Pre-867 Saxon stem-province Engern (Angrivarii)."),
    "d_aragon": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Aragon", "Pre-867 Carolingian Pyrenean county of Aragón (802 CE)."),
    "d_asturias": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Asturia", "Pre-867 Kingdom of Asturias (718 CE)."),
    "d_bavaria": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Beiern", "Pre-867 Agilolfing/Carolingian stem-duchy Bavaria."),
    "d_cantabria": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Cantabria", "Classical/Visigothic Duchy of Cantabria."),
    "d_castilla": ("pre867_choronym_or_ethnonym", True, "frontier_march", "Track_D_Choronym", "Kastilien", "Pre-867 Asturian frontier march Castella (attested 800 CE)."),
    "d_corsica": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Korsika", "Classical Roman & Carolingian island Corsica."),
    "d_currezia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Raetia", "Classical/Carolingian Raetia Curiensis (Churrätien)."),
    "d_deheubarth": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Deheubarth", "Early medieval southern Welsh realm Deheubarth."),
    "d_east_franconia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Ostfranken", "Pre-867 Carolingian stem-duchy East Franconia."),
    "d_emilia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Emilia", "Classical Roman Regio VIII Aemilia."),
    "d_galicia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Galicia", "Classical Roman & Suebic province Gallaecia."),
    "d_gwynedd": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Gwynedd", "Pre-867 Welsh kingdom of Gwynedd (5th c.)."),
    "d_hesse": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Hessen", "Pre-867 Frankish/Chatti province Hassia (attested 738 CE)."),
    "d_holstein": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Holtsaten", "Pre-867 Nordalbingian Saxon tribe Holtsaten (Holstein)."),
    "d_istria": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Istria", "Classical Roman & Carolingian March of Istria."),
    "d_krain": ("pre867_choronym_or_ethnonym", True, "frontier_march", "Track_D_Choronym", "Krain", "Pre-867 Slavic/Carolingian Carniola / Krain (Carniola 8th c.)."),
    "d_latium": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Latium", "Classical Roman heartland Latium."),
    "d_lausitz": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Lausitz", "Pre-867 West Slavic Lusizi / Lusatia (Bavarian Geographer, 845 CE)."),
    "d_lower_lorraine": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Lower Lorraine", "Carolingian northern Lotharingia (855 CE)."),
    "d_nordgau": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Nordgau", "Carolingian Bavarian Nordgau (attested 806 CE)."),
    "d_osterreich": ("pre867_choronym_or_ethnonym", True, "frontier_march", "Track_D_Choronym", "Osterreich", "Carolingian Avar/Eastern March (Marcha orientalis, 796 CE)."),
    "d_ostfalen": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Ostfalen", "Pre-867 Saxon stem-province Ostfalen (attested 775 CE)."),
    "d_ostmark": ("pre867_choronym_or_ethnonym", True, "frontier_march", "Track_D_Choronym", "Ostmark", "Carolingian/Ottonian Saxon Eastern March."),
    "d_piedmonte": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Piemont", "Subalpine Lombard/Frankish march Piedmont."),
    "d_pomerelia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Pomerelia", "Early medieval eastern Pomeranian coastland (Pomorze)."),
    "d_pommerania": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Pommern", "Early medieval West Slavic Baltic coastland Pomerania."),
    "d_powys": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Powys", "Pre-867 Welsh kingdom of Powys (5th c.)."),
    "d_romagna": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Romagna", "Pre-867 Byzantine Exarchate of Ravenna / Romania."),
    "d_sardinia": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Sardinia", "Classical Roman & Byzantine island province Sardinia."),
    "d_sicily": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Sicily", "Classical Roman & Byzantine theme Sicily."),
    "d_swabia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Swaben", "Pre-867 Alamannic/Suebic stem-duchy Swabia."),
    "d_thuringia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Thuringia", "Pre-867 Germanic kingdom & Carolingian march Thuringia."),
    "d_toscana": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Toscana", "Classical Tuscia / Lombard-Carolingian March of Tuscany."),
    "d_transjurania": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Transjurania", "Carolingian Duchy of Transjurane Burgundy (859 CE)."),
    "d_upper_burgundy": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Upper Burgundy", "Carolingian Upper Burgundy (Franche-Comté / Besançon)."),
    "d_upper_lorraine": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Upper Lorraine", "Carolingian southern Lotharingia (Metz, 855 CE)."),
    "d_west_franconia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Westfranken", "Pre-867 Rhenish Franconia (Frankfurt)."),
    "d_westfalen": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Westfalen", "Pre-867 Saxon stem-province Westfalen (attested 775 CE)."),
    "d_anhalt": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "11th-c. Ascanian castle Anhalt (1123); inherit capital county v2 (Hart)."),
    "d_dauphine": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "12th-c. Dauphin title (1142); promote pre-867 capital county Lyôn."),
    "d_julich": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "Post-867 county of Jülich; promote imperial capital county Âchen."),
    "d_nordmark": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "965 CE Ottonian Northern March; inherit capital county v2."),
    "d_steyermark": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "10th/11th-c. Steyr march (Styria); inherit capital county v2 (Schöckel)."),
    "d_transcarpathia": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "Modern 20th-c. geographic term; inherit capital county v2 (Batâr)."),
    "d_tyrol": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "12th-c. Castle Tyrol (1140); promote Roman capital county Veldidene."),

    # =========================================================================
    # e_france (9)
    # =========================================================================
    "d_aquitaine": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Aquitaine", "Classical Roman & Carolingian Aquitania."),
    "d_brittany": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Brittany", "Pre-867 Brittonic kingdom/duchy Brittany."),
    "d_burgundy": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Burgundy", "Pre-867 Burgundian/Carolingian Duchy of Burgundy."),
    "d_champagne": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Champagne", "Merovingian/Carolingian Campania Remensis (6th c.)."),
    "d_flanders": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Flanders", "Pre-867 Carolingian Pagus Flandrensis (attested 7th c.)."),
    "d_gascogne": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Gascogne", "Pre-867 Vasconia / Duchy of Gascony (602 CE)."),
    "d_poitou": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Poitou", "Classical Pictones / Carolingian Pagus Pictavensis."),
    "d_languedoc": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Choronym", "Septimania", "13th-c. French royal term (Languedoc); restore pre-867 Carolingian Septimania."),
    "d_normandy": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Choronym", "Neustria", "911 CE Viking Duchy of Normandy; restore pre-867 Carolingian Neustria."),

    # =========================================================================
    # e_britannia (5)
    # =========================================================================
    "d_albany": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Alba", "Pre-867 Gaelic/Pictish heartland Alba / Albany."),
    "d_meath": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Meath", "Pre-867 Irish central kingdom Mide / Meath."),
    "d_munster": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Munster", "Pre-867 Irish provincial kingdom Mumu / Munster."),
    "d_the_isles": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Sudreyjar", "Viking-age Hebrides & Man realm Suðreyjar."),
    "d_western_isles": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "Modern geographic label; promote pre-867 capital island county Islay."),

    # =========================================================================
    # e_scandinavia (23)
    # =========================================================================
    "d_gotland": ("capital_alias", True, "island_or_physiographic", "Track_D_Cap", None, "Standard spelling of pre-867 capital county c_gutland (Gotlant)."),
    "d_jamtland": ("capital_alias", True, "ethnonym_land", "Track_D_Cap", None, "Standard spelling of pre-867 capital county c_jamtfir (Jämtlant)."),
    "d_trandalog": ("capital_alias", True, "ethnonym_land", "Track_D_Cap", None, "Norse legal district of pre-867 capital county c_trandheim (Trondheim)."),
    "d_aarjetje": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Aarjetje", "Indigenous Pite/Ume Sámi highland region."),
    "d_agder": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Agder", "Pre-867 Norwegian petty kingdom Agðir."),
    "d_dalir": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Dalir", "Pre-867 Norwegian inland valley province Upplönd/Dalir."),
    "d_duortnoseatnu": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Duortnos", "Indigenous Sámi Torne River region."),
    "d_giemajohka": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Giemajohka", "Indigenous Sámi Kemi/Inari river region."),
    "d_guoldat": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Guoldat", "Indigenous Sámi Kola Peninsula (Guoládat)."),
    "d_halogaland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Halogaland", "Pre-867 northern Norwegian realm Hálogaland (Ohthere)."),
    "d_jylland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Jylland", "Pre-867 Jutland Peninsula (Jutes / Jótar)."),
    "d_karelia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Karelia", "Pre-867 Finnic Karelian homeland (Kirjalaland)."),
    "d_norrland": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Norrland", "Northern Swedish coastal lands Norrland."),
    "d_northern_isles": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Nordreyjar", "Pre-867 Norse Northern Isles (Orkney/Shetland/Faroes, Norðreyjar)."),
    "d_pohjanmaa": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Kvenland", "Pre-867 Ostrobothnia / Kvenland (Ohthere's Cwenas)."),
    "d_savo": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Savo", "Traditional Finnic inland lake province Savonia / Savo."),
    "d_smaland": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Smaland", "Pre-867 southern Swedish petty lands Småland."),
    "d_svealand": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Svealand", "Pre-867 core Swedish realm Svíþjóð / Svealand."),
    "d_vestlandi": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Vestland", "Pre-867 Western Norway coastal fjords Vestlandet."),
    "d_viken": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Viken", "Pre-867 Oslofjord maritime realm Vík / Viken."),
    "d_vuovdisamieana": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Sameland", "Indigenous Forest Sámi Lapland region."),
    "d_bergslagen": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "14th-c. Swedish mining district; inherit capital county v2."),
    "d_iceland": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "Iceland settled c. 874 CE (post-867); inherit capital county v2."),

    # =========================================================================
    # e_russia (5)
    # =========================================================================
    "d_biarmia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Biarmia", "Pre-867 White Sea/Dvina Finnic realm Bjarmaland (Ohthere)."),
    "d_chudia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Chudia", "Pre-867 Finnic Zavolochye Chud territory."),
    "d_opolye": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Opolye", "Early medieval Vladimir-Suzdal open agricultural plain Opolye."),
    "d_vepsia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Vepsia", "Pre-867 Finnic tribe Ves' / Vepsians (Primary Chronicle)."),
    "d_chernigov": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "First attested 907 CE (post-867); inherit capital county v2 (Desinazelle)."),

    # =========================================================================
    # e_byzantium (12)
    # =========================================================================
    "d_syrmia": ("capital_alias", True, "pagus_district", "Track_D_Cap", None, "Classical Sirmium / Syrmia matching capital county c_szerem (Serem)."),
    "d_thessaly": ("capital_alias", True, "pagus_district", "Track_D_Cap", None, "English form of pre-867 capital county c_thessalia (Thessalia)."),
    "d_armeniac": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Armeniakon", "Pre-867 Byzantine Theme Armeniakon (7th c.)."),
    "d_bucellaria": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Bucellaria", "Pre-867 Byzantine Theme Boukellarion (8th c.)."),
    "d_bulgaria": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Bulgaria", "Pre-867 First Bulgarian Empire (681 CE)."),
    "d_chaldia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Chaldia", "Pre-867 Byzantine Theme Chaldia (840 CE)."),
    "d_cyprus": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Cyprus", "Classical Roman & Byzantine island Cyprus."),
    "d_krete": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Krete", "Classical Roman & Byzantine island Crete."),
    "d_opsikion": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Opsikion", "Pre-867 Byzantine Theme Opsikion (7th c.)."),
    "d_optimatoi": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Optimatoi", "Pre-867 Byzantine Theme Optimatoi (8th c.)."),
    "d_strymon": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Strymon", "Pre-867 Byzantine kleisoura/theme Strymon (9th c.)."),
    "d_thracesia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Thracesia", "Pre-867 Byzantine Theme Thrakesion (7th c.)."),

    # =========================================================================
    # e_west_slavia (10)
    # =========================================================================
    "d_kuyavia": ("capital_alias", True, "pagus_district", "Track_D_Cap", None, "Latinized form of pre-867 capital county c_kujawy (Kujawy)."),
    "d_bohemia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Bohemia", "Classical/pre-867 Boiohaemum / Duchy of Bohemia."),
    "d_lesser_poland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Wislanen", "Pre-867 Vistulan tribal heartland (Little Poland)."),
    "d_lower_silesia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Lower Silesia", "Pre-867 Silesian tribal basin (Sleenzane, Bavarian Geographer 845)."),
    "d_mazovia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Mazovia", "Early medieval West Slavic province Masovia."),
    "d_moravia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Moravia", "Pre-867 Great Moravia (attested 822 CE)."),
    "d_upper_silesia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Upper Silesia", "Pre-867 Opolini / upper Silesian basin (845 CE)."),
    "d_volhynia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Volhynia", "Pre-867 East Slavic tribe Volhynians (Bavarian Geographer Velunzani)."),
    "d_wielkopolska": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Polen", "Pre-867 Polan tribal heartland Greater Poland."),
    "d_cherven_cities": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "981 CE Primary Chronicle term; inherit capital county v2 (Wîltrûtstein)."),

    # =========================================================================
    # e_illyria (9)
    # =========================================================================
    "d_venice": ("capital_alias", True, "capital_seat", "Track_D_Cap", None, "English form of pre-867 capital county c_venezia (Venezie)."),
    "d_bosna": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Bosna", "Early medieval Bosna River land (DAI Bosona)."),
    "d_calabria": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Calabria", "Classical & Byzantine Duchy of Calabria."),
    "d_croatia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Croatia", "Pre-867 Duchy of Croatia (Trpimir, 852 CE)."),
    "d_dalmatia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Dalmatia", "Classical Roman & Byzantine Theme Dalmatia."),
    "d_epirus": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Epirus", "Classical Roman & Byzantine province Epirus."),
    "d_lower_bosna": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Lower Bosna", "Early medieval northern Bosnian / Soli basin."),
    "d_slavonia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Slavonia", "Pre-867 Lower Pannonian Slavic duchy (Ljudevit Posavski, 819 CE)."),
    "d_usora": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Usora", "Early medieval northern Bosnian-Herzegovinian region Usora."),

    # =========================================================================
    # e_carpathia (8)
    # =========================================================================
    "d_bugeac": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "16th-c. Ottoman Turkic name (Bucak); inherit capital county v2 (Tigetschi)."),
    "d_bukovina": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "14th/18th-c. beech-forest name (Bukovina); inherit capital county v2."),
    "d_dobrudja": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Choronym", "Scythia Minor", "14th-c. eponym of Despot Dobrotitsa; restore pre-867 Roman Scythia Minor."),
    "d_moldova": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "14th-c. Principality of Moldavia (1359); inherit capital county v2."),
    "d_muntenia": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "14th-c. Wallachian regional name; inherit capital county v2 (Dafne)."),
    "d_oltenia": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "18th-c. Habsburg term (Oltenia); inherit capital county v2."),
    "d_transylvania": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Choronym", "Dacia", "11th-c. Hungarian Latin term (Ultrasilvana, 1075); restore classical Dacia."),
    "d_transylvanian_alps": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "Modern geographic label; inherit capital county v2 (Ialomitze)."),

    # =========================================================================
    # e_wendish_empire (8)
    # =========================================================================
    "d_courland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Kurland", "Pre-867 Curonian tribal land (Rimbert's Vita Anskarii, c. 854 CE)."),
    "d_esthonia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Estland", "Pre-867 Aesti / Estland (Wulfstan c. 880)."),
    "d_latgalians": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Latgalia", "Pre-867 Baltic tribe Latgalians (Letigola)."),
    "d_lithuanians": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Litauen", "Early medieval Baltic Lithuania (Lietuva)."),
    "d_livonia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Livland", "Pre-867 Finnic Livonian coastland."),
    "d_prussia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Prussia", "Pre-867 Old Prussian tribal land (Bavarian Geographer Bruzi, 845 CE)."),
    "d_samogitia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Samogitia", "Early medieval Western Lithuanian lowland Žemaitija / Samogitia."),
    "d_masuria": ("post867_anachronism", False, "anachronistic_post867", "Track_D_Cap", None, "Post-15th-c. Polish Masurian settlement name; inherit capital county v2."),

    # =========================================================================
    # e_anatolia (4)
    # =========================================================================
    "d_anatolia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Anatolikon", "Pre-867 Byzantine Theme Anatolikon (7th c.)."),
    "d_cibyrrhaeot": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Kibyrrhaioton", "Pre-867 Byzantine naval Theme Kibyrrhaioton (7th c.)."),
    "d_georgia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_D_Choronym", "Iberia", "Classical/pre-867 Caucasian Iberia / Georgia."),
    "d_tao-klarjeti": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Tao-Klarjeti", "Pre-867 Bagratid Georgian principality Tao-Klarjeti (813 CE)."),

    # =========================================================================
    # e_macedonia (4)
    # =========================================================================
    "d_aegean_islands": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_D_Choronym", "Aigaion", "Pre-867 Byzantine Theme Aigaion Pelagos (843 CE)."),
    "d_athens": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Athen", "Classical/Byzantine metropolis Athens (Attica)."),
    "d_ephese": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Ephesos", "Classical/Byzantine metropolis Ephesos."),
    "d_thrace": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_D_Choronym", "Thrace", "Classical Roman & Byzantine Theme Thrake (680 CE)."),
}


def main():
    os.makedirs(OUT_SHARD_DIR, exist_ok=True)
    dp = json.load(open(os.path.join(DATA_DIR, "duchy_toponymic_profiles.json"), encoding="utf-8"))["duchies"]
    dpools = json.load(open(os.path.join(DATA_DIR, "duchy_areal_candidate_pools.json"), encoding="utf-8"))["duchies"]

    b1_keys = sorted(
        dk for dk, r in dp.items()
        if r["slug_match_class"] == "independent_duchy" and r["hierarchy"]["empire"] in BATCH1_EMPIRES
    )
    missing = set(b1_keys) - set(CURATED_D_BATCH1.keys())
    extra = set(CURATED_D_BATCH1.keys()) - set(b1_keys)
    assert not missing and not extra, f"Duchy Batch 1 parity error! missing={missing}, extra={extra}"

    combined = {}
    by_empire = {e: {} for e in BATCH1_EMPIRES}
    cls_counts = Counter()
    track_counts = Counter()

    for dk in b1_keys:
        r = dp[dk]
        ek = r["hierarchy"]["empire"]
        cap = r["capital_county_profile"]
        cls, is867, basis, track, stem, rationale = CURATED_D_BATCH1[dk]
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

    for ek in BATCH1_EMPIRES:
        shard_cls = Counter(v["classification"] for v in by_empire[ek].values())
        shard_trk = Counter(v["recommended_track"] for v in by_empire[ek].values())
        shard_out = {
            "metadata": {
                "schema_version": "1.0.0",
                "empire": ek,
                "batch": "Wave D2 Batch 1 (Europe)",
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
            "batch": "Wave D2 Batch 1 (Europe)",
            "empires": list(BATCH1_EMPIRES),
            "total_independent_duchies": len(combined),
            "classification_counts": dict(sorted(cls_counts.items())),
            "recommended_track_counts": dict(sorted(track_counts.items())),
        },
        "duchies": combined,
    }
    comb_path = os.path.join(DATA_DIR, "duchy_wave2_batch1_audit.json")
    with open(comb_path, "w", encoding="utf-8") as f:
        json.dump(combined_out, f, ensure_ascii=False, indent=2)

    print(f"Wrote {comb_path} ({os.path.getsize(comb_path)/1024:.1f} KB) + {len(BATCH1_EMPIRES)} empire shards.")
    print(json.dumps(combined_out["metadata"], indent=2))


if __name__ == "__main__":
    main()

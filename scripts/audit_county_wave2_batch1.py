#!/usr/bin/env python3
"""
scripts/audit_county_wave2_batch1.py

Audits all 246 Wave 2 Batch 1 independent county slugs across Western & Northern
Europe (e_germany: 112, e_france: 28, e_britannia: 35, e_scandinavia: 71)
strictly from clean upstream companion datasets.

Outputs:
  - data/county_anachronicity_audit/county_audit_e_germany.json
  - data/county_anachronicity_audit/county_audit_e_france.json
  - data/county_anachronicity_audit/county_audit_e_britannia.json
  - data/county_anachronicity_audit/county_audit_e_scandinavia.json
  - data/county_wave2_batch1_audit.json (combined Batch 1 bundle)
"""

import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
OUT_SHARD_DIR = os.path.join(DATA_DIR, "county_anachronicity_audit")

BATCH1_EMPIRES = ("e_germany", "e_france", "e_britannia", "e_scandinavia")

# Explicit, historically verified classifications for all 246 Batch 1 independent counties:
# Format: county_key -> (classification, is_867, county_basis, recommended_track, stem_or_note, rationale)
# If stem_or_note is None, Track_C_Cap uses capital_v2_name and Track_C_Anchor uses earliest_pre867_barony.
CURATED_BATCH1 = {
    # =========================================================================
    # e_germany (112)
    # =========================================================================
    # --- Capital orthographic/language/shire aliases -> Track_C_Cap ---
    "c_alcacer_do_sal": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Spacing variant of capital b_alcacerdosal."),
    "c_cambray": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Orthographic variant of pre-867 capital b_cambrai."),
    "c_cleves": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Exonymic variant of capital b_kleve (post-867)."),
    "c_coruna": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Orthographic variant of capital b_corunna (restored to Brigantz)."),
    "c_danzig": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "German exonym of capital b_gdansk (post-867)."),
    "c_eichstadt": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Orthographic variant of pre-867 capital b_eichtstad."),
    "c_gorz": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "German exonym of capital b_gorizia (post-867)."),
    "c_guelders": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "English exonym of capital b_geldern (post-867)."),
    "c_siracusa": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Orthographic variant of pre-867 capital b_syracusa."),
    "c_stettin": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "German exonym of capital b_szczecin (post-867)."),
    "c_trent": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "English/German exonym of pre-867 capital b_trento."),
    "c_visegrad": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Suffix-trimmed alias of capital b_visegrad_hun."),
    "c_baranya": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "County stem matching capital castle b_baranyavar (post-867 Magyar county)."),
    "c_bereg": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "County stem matching capital b_beregszasz (post-867 Magyar county)."),
    "c_keve": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "County stem matching capital b_kevevar (post-867 Magyar county)."),
    "c_marmaros": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "County stem matching capital b_maramarossziget (post-867)."),
    "c_somogy": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "County stem matching capital b_somogyvar (post-867)."),
    "c_temes": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "County stem matching capital b_temesvar (post-867)."),
    "c_vas": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "County stem matching capital b_vasvar (post-867)."),
    "c_asturias_de_oviedo": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Seat-qualified Asturias anchored to pre-867 royal capital b_oviedo."),
    "c_asturias_de_santillana": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Seat-qualified Asturias matching post-867 capital b_santiallana."),
    # English/Welsh -shire seat aliases -> Track_C_Cap
    "c_cheshire": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Shire of pre-867 capital b_chester (Tschester)."),
    "c_gloucestershire": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Shire of pre-867 capital b_gloucester (Liechtburch)."),
    "c_leicestershire": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Shire of pre-867 capital b_leicester (Flôzburch)."),
    "c_lincolnshire": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Shire of pre-867 capital b_lincoln (Lincoln)."),
    "c_worcestershire": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Shire of pre-867 capital b_worcester (Wortschester)."),
    "c_carmarthenshire": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Tudor shire of pre-867 capital b_carmarthen (Caervyrdin); drop anachronistic -shire."),
    "c_hampton": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Hampshire; capital is pre-867 royal seat b_winchester (Wintschester)."),
    "c_buckinghamshire": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Post-867 shire of b_buckingham; inherit regenerated capital v2."),
    "c_cambridgeshire": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Post-867 shire of b_cambridge; inherit regenerated capital v2 (Durolipônte)."),
    "c_lancashire": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Post-867 shire of b_lancaster; inherit regenerated capital v2 (Moricambe)."),
    "c_northamptonshire": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Post-867 shire of b_northampton; inherit regenerated capital v2."),
    "c_nottinghamshire": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Post-867 shire of b_nottingham; inherit regenerated capital v2."),
    "c_oxfordshire": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Post-867 shire of b_oxford; inherit regenerated capital v2."),
    "c_shropshire": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Post-867 shire of b_shrewsbury; inherit regenerated capital v2."),
    "c_staffordshire": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Post-867 shire of b_stafford; inherit regenerated capital v2."),
    "c_warwickshire": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Post-867 shire of b_warwick; inherit regenerated capital v2."),
    "c_brecknockshire": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "1536 Tudor Welsh shire of b_brecon; inherit regenerated capital v2."),
    "c_caernarfonshire": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "1284/1536 Welsh shire of b_caernarfon; inherit regenerated capital v2 (Segontz)."),
    "c_cardiganshire": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Choronym", "Ceredigion", "1284/1536 Tudor shire; restore pre-867 Welsh kingdom/cantref Ceredigion."),
    "c_denbighshire": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "1536 Tudor Welsh shire of b_denbigh; inherit regenerated capital v2."),
    "c_monmouthshire": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "1536 Tudor shire; inherit regenerated capital v2 (Iske-Augûste)."),
    "c_pembrokeshire": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-Norman/Tudor shire; inherit regenerated capital v2 (Aberdaugledau)."),
    "c_sir_faesyfed": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "1536 Tudor Radnorshire (Sir Faesyfed); inherit regenerated capital v2 (Maesyvet)."),
    "c_hertfordshire": ("subbarony_alias", True, "capital_seat", "Track_C_Anchor", "Hirschflôz", "Shire of pre-867 attested sub-barony b_hertford (673 CE, Hirschflôz)."),
    "c_agrigento": ("subbarony_alias", True, "capital_seat", "Track_C_Anchor", "Girgenti", "Orthographic variant of pre-867 sub-barony b_agricento (Girgenti)."),
    # --- Pre-867 attested choronyms, pagi, ethnonyms, islands -> Track_C_Choronym ---
    "c_aargau": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Aargau", "Carolingian pagus Aragaugensis (attested 763 CE)."),
    "c_abruzzi": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Aprutium", "Early medieval Aprutium (6th c., Gregory the Great)."),
    "c_anglesey": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Môn", "Classical/pre-867 island name Mona / Ynys Môn (Anglesey is Norse-English)."),
    "c_arborea": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Arborea", "Early medieval Sardinian giudicato/region of Arborea."),
    "c_berkshire": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Bearroc", "Pre-867 Anglo-Saxon Bearrocscīr (attested 860 CE, from Bearroc wood)."),
    "c_brabant": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Brabant", "Merovingian/Carolingian Pagus Bracbatensis (7th c.)."),
    "c_breisgau": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Breisgau", "Late antique/Carolingian Brisigavi / Breisgau (4th–8th c.)."),
    "c_bresse": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Bresse", "Early medieval Burgundian pagus Brixia / Bresse."),
    "c_cornwall": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Cornwall", "Pre-867 Cornubia / Cornwealas / Kernow."),
    "c_cumberland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Cumberland", "Pre-867 Cumbria / Cumbraland (land of the Cumbrians)."),
    "c_devon": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Devon", "Pre-867 Dumnonia / Defnas (Anglo-Saxon Chronicle 823)."),
    "c_dorset": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Dorset", "Pre-867 Dorsæte (Anglo-Saxon Chronicle 840)."),
    "c_essex": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "East Seaxe", "Pre-867 kingdom/county of the East Saxons (6th c.)."),
    "c_forez": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Forez", "Carolingian Pagus Forensis (named from pre-867 Feurs)."),
    "c_frisia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Frisia", "Classical/pre-867 Frisii / Frisia."),
    "c_friuli": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Friuli", "Roman/Lombard Forum Iulii / Duchy of Friuli (568 CE)."),
    "c_gallura": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Gallura", "Early medieval Sardinian region of Gallura."),
    "c_glamorgan": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Morgannwg", "Pre-867 Welsh kingdom of Glywysing / Morgannwg (Gwlad Morgan)."),
    "c_hainaut": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Hainaut", "Merovingian/Carolingian Pagus Hainoensis (7th c.)."),
    "c_isle_of_wight": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Wiht", "Classical/pre-867 Vectis / Wiht (Bede)."),
    "c_karnten": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Karnten", "Pre-867 Carantania / Kärnten (7th c.)."),
    "c_kent": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Kent", "Classical/pre-867 Cantium / Cent."),
    "c_lombardia": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Lombardia", "Early medieval Langobardia (568 CE)."),
    "c_mallorca": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Mallorca", "Classical Roman Maiorica / Balearic main island."),
    "c_merioneth": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Meirionnydd", "Pre-867 Welsh cantref/kingdom Meirionnydd (5th–8th c.)."),
    "c_middlesex": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Middle Seaxe", "Pre-867 Anglo-Saxon Middelseaxe (attested 704 CE)."),
    "c_navarra": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Navarra", "Pre-867 Basque/Carolingian Navarra (Royal Frankish Annals 806)."),
    "c_norfolk": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Norfolk", "Pre-867 northern half of East Anglia (Norþfolc)."),
    "c_northumberland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Northumberland", "Pre-867 Northumbria (Norþanhymbre, Bede)."),
    "c_ostfriesland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Ostfriesland", "Pre-867 eastern Frisian coastal pagus (Frisia orientalis)."),
    "c_provence": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Provence", "Classical Roman Provincia / Merovingian Provence."),
    "c_savoie": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Savoie", "Late antique Sapaudia (Ammianus Marcellinus 4th c.)."),
    "c_sobrarbe": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Sobrarbe", "Pre-867 Pyrenean county of Sobrarbe (capital b_ainsa also resolved Sobrarbe)."),
    "c_somerset": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Somerset", "Pre-867 Sumorsæte (Anglo-Saxon Chronicle 845)."),
    "c_suffolk": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Suffolk", "Pre-867 southern half of East Anglia (Sūþfolc)."),
    "c_sundgau": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Sundgau", "Carolingian Suntgowe (8th c. southern Alsatian pagus)."),
    "c_surrey": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Surrey", "Pre-867 Sūþrige (Bede 722 CE)."),
    "c_sussex": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "South Seaxe", "Pre-867 kingdom of the South Saxons (5th c.)."),
    "c_valentinois": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Valentinois", "Carolingian Pagus Valentinensis (around pre-867 Valence)."),
    "c_venaissin": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Venaissin", "Early medieval Pagus Vindascinus (Venasque, 6th c.)."),
    "c_viennois": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Viennois", "Carolingian Pagus Viennensis (around Roman Vienna/Vienne)."),
    "c_viscaya": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Viscaya", "Pre-867 Basque Vizcaya (Chronicle of Alfonso III, 9th c.)."),
    "c_westfriesland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Westfriesland", "Pre-867 western Frisian pagus (Frisia occidentalis)."),
    "c_wiltshire": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Wilsaete", "Pre-867 Anglo-Saxon Wilsæte (Anglo-Saxon Chronicle 802)."),
    "c_zeeland": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Zeeland", "Early medieval Frisian/Scheldt coastal islands (Seeland)."),
    # --- Post-867 anachronisms in e_germany -> Track_C_Cap (or pre-867 sub-barony) ---
    "c_alpsee": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern tourist lake name (Alpsee); inherit regenerated capital v2 (Lêch)."),
    "c_bihar": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-867 Magyar comitatus (11th c.); inherit regenerated capital v2."),
    "c_east_riding": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-867 Danelaw administrative riding (þriðjungr); inherit capital v2."),
    "c_grisons": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "14th-c. Grey League (Graubünden/Grisons); promote pre-867 Roman capital Chur."),
    "c_hohenlohe": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "12th-c. noble dynasty name (1153); inherit regenerated capital v2 (Tubara)."),
    "c_holland": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "10th/11th-c. Holtland name (post-867); inherit regenerated capital v2."),
    "c_huntingdonshire": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-867 10th-c. shire; inherit regenerated capital v2 (Ûseburch)."),
    "c_ipuskoa": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "First attested 1025 CE (post-867); inherit regenerated capital v2 (Oias)."),
    "c_logudoro": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Anchor", "Hâventorn", "11th-c. giudicato name; promote pre-867 Roman sub-barony b_porto_torres."),
    "c_maldwyn": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "1536 Tudor Montgomeryshire (Sir Drefaldwyn); inherit capital v2."),
    "c_mecklenburg": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "First attested 995 CE (Mikelenburg); inherit regenerated capital v2 (Obodritiburch)."),
    "c_monferrato": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "10th-c. Aleramici march (967); promote pre-867 Roman capital Asti."),
    "c_nassau": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "First attested 915 CE (Nasonga); inherit regenerated capital v2 (Siegen)."),
    "c_nedersticht": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Late medieval episcopal term; promote pre-867 capital b_utrecth (Ûzenflôz)."),
    "c_north_riding": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-867 Danelaw riding; promote pre-867 capital b_york (Wilhalmcastel)."),
    "c_osterland": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "13th-c. Wettin territorial name; inherit regenerated capital v2 (Sorbengrot)."),
    "c_oversticht": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Late medieval episcopal term; inherit regenerated capital v2 (Ijssel)."),
    "c_plasencia": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Anchor", "Coria", "Founded 1186 by Alfonso VIII; promote pre-867 Roman sub-barony b_coira (Coria)."),
    "c_vogtland": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "13th-c. Imperial Bailiffs (Vögte); inherit regenerated capital v2."),
    "c_west_riding": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-867 Danelaw riding; promote pre-867 capital b_leeds (Lêdsburch)."),
    "c_westmorland": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "First attested 966 CE (post-867); inherit regenerated capital v2 (Alone)."),

    # =========================================================================
    # e_france (28)
    # =========================================================================
    "c_brugge": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Dutch orthographic variant of pre-867 capital b_bruges."),
    "c_clermont_sur_allier": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Typo variant of pre-867 capital b_clermont_sur_ailler."),
    "c_yperen": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Dutch orthographic variant of post-867 capital b_ypres."),
    "c_pallas": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Variant of capital b_pallars_jussa (resolved Pallars)."),
    "c_cornouaille": ("subbarony_alias", True, "capital_seat", "Track_C_Anchor", "Cornualje", "Singular variant of pre-867 sub-barony b_cornouailles (Cornualje)."),
    "c_anjou": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Anjou", "Classical/Carolingian Andecavi / Pagus Andegavensis."),
    "c_aunis": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Aunis", "Carolingian Pagus Alnensis (attested 785 CE)."),
    "c_auvergne": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Auvergne", "Classical/Carolingian Arvernia (Arverni)."),
    "c_avalois": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Avalois", "Carolingian Pagus Avalensis (Avallon)."),
    "c_bearn": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Bearn", "Classical/early medieval Beneharnum / Venarni."),
    "c_berry": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Berry", "Classical/Carolingian Bituriges / Pagus Bituricus."),
    "c_bigorre": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Bigorre", "Classical/early medieval Bigerriones / Pagus Bigorritanus."),
    "c_brie_francaise": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Brie", "Merovingian/Carolingian Briegium / Pagus Briegensis (7th c.)."),
    "c_comminges": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Comminges", "Classical/early medieval Convenae / Pagus Convenicus."),
    "c_french_leon": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Leon", "Early medieval Breton Pagus Leonensis (6th–9th c.)."),
    "c_labourd": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Labourd", "Late antique/early medieval Lapurdum / Labourd."),
    "c_limousin": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Limousin", "Classical/Carolingian Lemovices / Pagus Lemovicinus."),
    "c_maine": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Maine", "Classical/Carolingian Cenomani / Pagus Cenomannicus."),
    "c_perigord": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Perigord", "Classical/Carolingian Petrocorii / Pagus Petrocoricus."),
    "c_rossello": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Rossello", "Classical/Carolingian Ruscino / Comtat de Rosselló."),
    "c_rouergue": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Rouergue", "Classical/Carolingian Ruteni / Pagus Rutenicus."),
    "c_tonnerrois": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Tonnerrois", "Carolingian Pagus Tornodorensis (attested 6th–9th c.)."),
    "c_valois": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Valois", "Carolingian Pagus Vadensis (8th–9th c.)."),
    "c_vermandois": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Vermandois", "Classical/Carolingian Viromandui / Pagus Viromandensis."),
    "c_guines": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "10th-c. county of Guînes (post-867); inherit regenerated capital v2."),
    "c_ile_de_france": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "14th-c. territorial term (1387); promote pre-867 capital Paris."),
    "c_la_marche": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Anchor", "Gêret", "10th-c. March of Limousin (post-867); promote pre-867 sub-barony b_gueret."),
    "c_penthievre": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "11th-c. Breton county (1035); inherit regenerated capital v2 (Gouet)."),

    # =========================================================================
    # e_britannia (35)
    # =========================================================================
    "c_annandale": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "River-dale of capital b_annan; inherit regenerated capital v2 (Annan)."),
    "c_ayrshire": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-1205 sheriffdom; promote pre-867 capital b_kyle (Kylewal)."),
    "c_lanarkshire": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "12th-c. sheriffdom of b_lanark; inherit regenerated capital v2 (Lanark)."),
    "c_linlithgowshire": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "12th-c. sheriffdom of b_linlithgow; inherit regenerated capital v2."),
    "c_carrick": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Carved out of Galloway in 1186; inherit regenerated capital v2 (Dûin)."),
    "c_desmond": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Anchor", "Corkport", "1118 partition of Munster (Deas-Mhumhain); promote pre-867 sub-barony b_cork."),
    "c_ormond": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Anchor", "Marchboum", "12th-c. partition of Munster (Urmhumhain); promote pre-867 sub-barony b_emly."),
    "c_ailech": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Ailech", "Pre-867 Northern Uí Néill royal kingdom of Ailech."),
    "c_angus": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Angus", "Pre-867 Pictish province Circinn / Óengus."),
    "c_argyll": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Argyll", "Pre-867 Dál Riata / Airer Goídel (Coastland of the Gaels)."),
    "c_atholl": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Atholl", "Pre-867 Pictish/Gaelic kingdom Ath-Fhotla (attested 739 CE)."),
    "c_breifne": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Breifne", "Pre-867 Irish kingdom of Bréifne (Uí Briúin Bréifne)."),
    "c_buchan": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Buchan", "Pre-867 Pictish/Gaelic mormaerdom of Buchan."),
    "c_caithness": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Caithness", "Pre-867 Pictish Cat / Katanes (headland of the Cat tribe)."),
    "c_connacht": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Connacht", "Pre-867 Irish provincial kingdom Connachta."),
    "c_fife": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Fife", "Pre-867 Pictish province Fib / Fife."),
    "c_galloway": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Galloway", "Early medieval Gall-Ghàidheil territory (capital also Gallgêlburch)."),
    "c_gowrie": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Gowrie", "Pre-867 Pictish/Gaelic province of Gowrie (Scone)."),
    "c_inner_hebrides": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Cap", None, "Modern geographic label; promote pre-867 capital island b_islay (Islay)."),
    "c_isle_of_man": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Man", "Classical/pre-867 island name Mona / Mannin / Man."),
    "c_leinster": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Leinster", "Pre-867 Irish provincial kingdom Laigin."),
    "c_lennox": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Lennox", "Pre-867 Levenax / Lemain (River Leven district)."),
    "c_lothian": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Lothian", "Pre-867 Brythonic/Northumbrian Lleuddiniawn / Lothian."),
    "c_mayo": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Mayo", "Pre-867 Maigh Eo (monastery founded 668 CE by St. Colmán)."),
    "c_mearns": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Mearns", "Pre-867 Pictish/Gaelic Mag Gerginn / Mearns."),
    "c_moray": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Moray", "Pre-867 Pictish/Gaelic Muireb / Moray."),
    "c_oriel": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Oriel", "Pre-867 Irish confederation kingdom Airgíalla."),
    "c_ossory": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Ossory", "Pre-867 Irish kingdom Osraige."),
    "c_outer_hebrides": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern geographic label; promote pre-867 capital island b_skye (Skye)."),
    "c_ross": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Ross", "Pre-867 Pictish/Gaelic province of Ross."),
    "c_strathearn": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Strathearn", "Pre-867 Pictish/Gaelic province Srath Èireann (Fortriu)."),
    "c_sutherland": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Sutherland", "Early Viking-age Norse Suðrland (south of Orkney/Caithness)."),
    "c_teviotdale": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Teviotdale", "Pre-867 River Teviot valley district."),
    "c_thomond": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Thomond", "Pre-867 Tuadhmhumhain (North Munster, Dál gCais)."),
    "c_ulster": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Ulster", "Pre-867 Irish provincial kingdom Ulaid."),

    # =========================================================================
    # e_scandinavia (71)
    # =========================================================================
    # --- Capital/sub-barony orthographic/suffix aliases ---
    "c_dal": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_dalaborg (Dalsland)."),
    "c_eystridalir": ("capital_alias", False, "pagus_district", "Track_C_Choronym", "Eystridalir", "Pre-867 Norwegian valley district Østerdalen (capital b_northri_eystridali)."),
    "c_gudbrandsdalir": ("capital_alias", False, "pagus_district", "Track_C_Choronym", "Gudbrandsdalir", "Early Norse valley district Gudbrandsdalen (capital b_suthri_gudbrandsdali)."),
    "c_julevadno": ("capital_alias", False, "island_or_physiographic", "Track_C_Choronym", "Julevadno", "Sámi river name (Lule River) matching capital b_julevu."),
    "c_kittila": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Orthographic variant of capital b_kittal."),
    "c_namdalfylki": ("capital_alias", False, "pagus_district", "Track_C_Choronym", "Namdal", "Pre-867 Norwegian fylki Naumdælafylki (capital b_utan_namdal)."),
    "c_onega": ("capital_alias", False, "island_or_physiographic", "Track_C_Choronym", "Onega", "Pre-867 Finnic/East Slavic river & lake hydronym matching b_onegaborg."),
    "c_raniriki": ("subbarony_alias", True, "pagus_district", "Track_C_Anchor", "Rânarikiwîe", "Orthographic variant of pre-867 sub-barony b_ranariki (Jordanes Ranii)."),
    "c_sogn": ("capital_alias", False, "pagus_district", "Track_C_Choronym", "Sogn", "Pre-867 Norwegian fjord/fylki Sygnafylki (capital b_sognfylki)."),
    "c_vastvag": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Prefix stem of capital b_vastvagborg (Lofoten)."),
    # --- Pre-867 Norse fylki, folklands, islands, Finnic/Sámi territories ---
    "c_agdeside": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Agder", "Pre-867 Norwegian petty kingdom Agðir (Egder)."),
    "c_aland": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Aland", "Pre-867 Baltic archipelago Åland (Ahvenanmaa)."),
    "c_angermanland": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Angermanland", "Early Norse coastal province Ångermanland."),
    "c_blekinge": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Blekinge", "Pre-867 Wulfstan's Blecingaeg (c. 880)."),
    "c_bornholm": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Bornholm", "Pre-867 Burgundaholmr (Wulfstan c. 880)."),
    "c_dalarna": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Dalarna", "Traditional Swedish valley province Dalarna (Dalir)."),
    "c_east_kiilt": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Kiilt", "Indigenous Kildin Sámi Kola territory."),
    "c_faereyar": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Faereyar", "Pre-867 Norse Færeyjar (settled c. 825 CE)."),
    "c_finland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Finland", "Pre-867 Finland Proper (Varsinais-Suomi / Suomi)."),
    "c_finnveden": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Finnveden", "Pre-867 Småland petty land Finnheiðr (Jordanes Finnaithae)."),
    "c_fyn": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Fyn", "Pre-867 major Danish island Fjón / Fyn."),
    "c_gastrikland": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Gastrikland", "Traditional Swedish folkland Gästrikland."),
    "c_gutland": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Gotland", "Pre-867 island of the Gutes (Wulfstan's Gotland)."),
    "c_halland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Halland", "Pre-867 Jordanes Hallin / Halland."),
    "c_halsingland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Halsingland", "Pre-867 Widsith Hælsingas / Hälsingland."),
    "c_harjadalen": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Harjadalen", "Early Norse mountain valley Herjadalr."),
    "c_hordalandi": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Hordaland", "Pre-867 Norwegian fylki Hörðaland (Harudes)."),
    "c_inari": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Inari", "Indigenous Sámi lake region Aanaar / Inari."),
    "c_jamtfir": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Jamtland", "Pre-867 Jämtland (Jamtaland / Jämtar)."),
    "c_jovvkuj": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Jovvkuj", "Indigenous Ter Sámi Kola river/tundra district."),
    "c_kainuu": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Kainuu", "Pre-867 Finnic/Kvenland (Kainuu / Cwenas in Ohthere)."),
    "c_kinda": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Kinda", "Traditional Småland/Östergötland petty land Kind."),
    "c_lolland_falster": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Lolland", "Pre-867 Danish islands Lolland & Falster (Wulfstan's Laland)."),
    "c_medelpad": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Medelpad", "Early medieval Swedish river-interfluve Medelpad."),
    "c_more": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "More", "Pre-867 Småland coastal land Möre (Wulfstan's Meore)."),
    "c_narke": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Narke", "Pre-867 Swedish province Närke (Næriki)."),
    "c_njudung": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Njudung", "Traditional Småland petty land Njudung."),
    "c_norwegian_more": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "More", "Pre-867 Norwegian coastal fylki Mœri (Møre)."),
    "c_oland": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Oland", "Pre-867 Baltic island Öland (Wulfstan's Eowland)."),
    "c_orkney": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Orkney", "Classical/pre-867 Orcades / Orkneyjar."),
    "c_ostergotland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Ostergotland", "Pre-867 East Geatland (Eystra Gautland / Jordanes Ostrogothae)."),
    "c_peaccam": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Peaccam", "Indigenous Skolt Sámi Petsamo river/fjord region."),
    "c_pite": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Pite", "Indigenous Pite River (Bihtán) region."),
    "c_rogalandi": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Rogaland", "Pre-867 Norwegian fylki Rygjafylki / Rogaland (Rugii)."),
    "c_satakunta": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Satakunta", "Historical Finnic province Satakunta."),
    "c_sevede": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Sevede", "Traditional Småland petty land Sevede."),
    "c_shetland": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Shetland", "Pre-867 Norse Hjaltland / Shetland."),
    "c_sjaelland": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Sjaelland", "Pre-867 main Danish island Sjælland (Selund)."),
    "c_skane": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Skane", "Classical/pre-867 Scandia / Skåne (Wulfstan's Sconeg)."),
    "c_slesvig": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Slesvig", "Pre-867 Sliesthorp / Schleswig (Royal Frankish Annals 804)."),
    "c_sodermannaland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Sodermannaland", "Pre-867 Swedish folkland Södermanland (Suðrmannaland)."),
    "c_tavasts": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Tavastland", "Pre-867 Finnic tribe Häme / Tavastians."),
    "c_ter": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Ter", "Pre-867 Ter Sámi coast (Ohthere's Terfinnas, c. 890)."),
    "c_torne": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Torne", "Pre-867 Torne River (Tornio) basin."),
    "c_trandheim": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Trandheim", "Pre-867 Norwegian core region Þrándheimr (Trønder)."),
    "c_ubmejeiednuo": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Ubmeje", "Indigenous Ume Sámi river basin (Ume River)."),
    "c_upland": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Uppland", "Pre-867 Swedish core province Uppland (Uppsala)."),
    "c_varend": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Varend", "Pre-867 Småland petty land Värend."),
    "c_varmland": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Varmland", "Pre-867 Swedish/Norwegian borderland Värmland (Vermaland)."),
    "c_vastergotland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Vastergotland", "Pre-867 West Geatland (Vestra Gautland)."),
    "c_vastmanland": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Vastmanland", "Pre-867 Swedish folkland Västmanland (Vestmannaland)."),
    "c_vestfold": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Vestfold", "Pre-867 Norwegian petty kingdom Vestfold (Royal Frankish Annals 813)."),
    "c_viena": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Viena", "Pre-867 White Sea Karelia / Bjarmaland (Viena)."),
    "c_vingulmork": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Vingulmork", "Pre-867 Norwegian petty kingdom Vingulmörk."),
    # --- Post-867 anachronisms in e_scandinavia ---
    "c_austisland": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Iceland settled c. 874 CE (post-867); inherit regenerated capital v2."),
    "c_nordrland": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Iceland settled c. 874 CE (post-867); inherit regenerated capital v2."),
    "c_sudurland": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Iceland settled c. 874 CE (post-867); inherit regenerated capital v2."),
    "c_vestisland": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Iceland settled c. 874 CE (post-867); inherit regenerated capital v2."),
    "c_dalabergslagen": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "14th-c. Swedish mining district (Bergslagen); inherit capital v2."),
    "c_nedenes": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Late medieval fief name (Nedenes len); inherit capital v2."),
    "c_nyland": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "13th-c. Swedish colonial name (Nyland/Uusimaa); inherit capital v2."),
}


def main():
    os.makedirs(OUT_SHARD_DIR, exist_ok=True)
    prof = json.load(open(os.path.join(DATA_DIR, "county_toponymic_profiles.json"), encoding="utf-8"))["counties"]
    pools = json.load(open(os.path.join(DATA_DIR, "county_areal_candidate_pools.json"), encoding="utf-8"))["counties"]

    b1_keys = sorted(
        ck for ck, r in prof.items()
        if r["slug_match_class"] == "independent_county" and r["hierarchy"]["empire"] in BATCH1_EMPIRES
    )
    missing = set(b1_keys) - set(CURATED_BATCH1.keys())
    extra = set(CURATED_BATCH1.keys()) - set(b1_keys)
    assert not missing and not extra, f"Batch 1 parity error! missing={missing}, extra={extra}"

    combined = {}
    by_empire = {e: {} for e in BATCH1_EMPIRES}
    cls_counts = Counter()
    track_counts = Counter()

    for ck in b1_keys:
        r = prof[ck]
        ek = r["hierarchy"]["empire"]
        cap = r["capital_profile"]
        cls, is867, basis, track, stem, rationale = CURATED_BATCH1[ck]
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

    for ek in BATCH1_EMPIRES:
        shard_cls = Counter(v["classification"] for v in by_empire[ek].values())
        shard_trk = Counter(v["recommended_track"] for v in by_empire[ek].values())
        shard_out = {
            "metadata": {
                "schema_version": "1.0.0",
                "empire": ek,
                "batch": "Wave 2 Batch 1 (Western & Northern Europe)",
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
            "batch": "Wave 2 Batch 1 (Western & Northern Europe)",
            "empires": list(BATCH1_EMPIRES),
            "total_independent_counties": len(combined),
            "classification_counts": dict(sorted(cls_counts.items())),
            "recommended_track_counts": dict(sorted(track_counts.items())),
        },
        "counties": combined,
    }
    comb_path = os.path.join(DATA_DIR, "county_wave2_batch1_audit.json")
    with open(comb_path, "w", encoding="utf-8") as f:
        json.dump(combined_out, f, ensure_ascii=False, indent=2)

    print(f"Wrote {comb_path} ({os.path.getsize(comb_path)/1024:.1f} KB) + 4 empire shards.")
    print(json.dumps(combined_out["metadata"], indent=2))


if __name__ == "__main__":
    main()
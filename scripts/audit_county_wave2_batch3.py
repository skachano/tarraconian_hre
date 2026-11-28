#!/usr/bin/env python3
"""
scripts/audit_county_wave2_batch3.py

Audits all 145 Wave 2 Batch 3 independent county slugs across MENA, Levant &
East Africa (e_arabia: 70, e_abyssinia: 17, e_maghreb: 11, e_africa: 14,
e_aegyptus: 16, e_azania: 8, e_oriens: 9).

Outputs:
  - 7 empire shards in data/county_anachronicity_audit/county_audit_<empire>.json
  - data/county_wave2_batch3_audit.json (combined Batch 3 bundle)
"""

import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
OUT_SHARD_DIR = os.path.join(DATA_DIR, "county_anachronicity_audit")

BATCH3_EMPIRES = (
    "e_arabia",
    "e_abyssinia",
    "e_maghreb",
    "e_africa",
    "e_aegyptus",
    "e_azania",
    "e_oriens",
)

# Format: county_key -> (classification, is_867, county_basis, recommended_track, stem_or_None, rationale)
CURATED_BATCH3 = {
    # =========================================================================
    # e_arabia (70)
    # =========================================================================
    # --- Capital aliases (Arabic al-/ar-/as-/at-/az- or orthographic/exonym variants) ---
    "c_ahqaf": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of pre-867 capital b_al-qhqaf (Al-Ahkaf)."),
    "c_al-haditha": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Short stem of pre-867 capital b_al-haditha-furat."),
    "c_al_aqabah": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Article variant of capital b_aqaba (restored Elatcastel)."),
    "c_amida": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Classical Latin spelling of pre-867 capital b_amid (Amit)."),
    "c_anbar": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of pre-867 capital b_al-anbar."),
    "c_aqiq": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Short stem of pre-867 capital b_aqiq_tamra."),
    "c_bam": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Orthographic variant of pre-867 capital b_bamm."),
    "c_dhafra": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of capital b_az-dhafra (Adh-Dafre)."),
    "c_jaffa": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Western exonym of pre-867 capital b_yaffa."),
    "c_jilat": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of capital b_al-jilat."),
    "c_mandab": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of capital b_al-mandab."),
    "c_mecca": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Western exonym of pre-867 capital b_makka (Mecca)."),
    "c_medina": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Western exonym of pre-867 capital b_al-madina (Al-Madina)."),
    "c_ninive": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Classical spelling of pre-867 capital b_ninawa."),
    "c_qadisiya": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of pre-867 capital b_al-qadisiya."),
    "c_qatif": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of capital b_al-qatif (restored Târût)."),
    "c_rahba": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of pre-867 capital b_al-rahba."),
    "c_rusafa": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_ar-rusafa-iraq."),
    "c_shahre-babak": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Hyphenation variant of capital b_shahr-e-babak."),
    "c_shiraz": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Short stem of pre-867 capital b_shiraz-farsi."),
    "c_surrah": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_nufud-as-surrah."),
    "c_taif": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of pre-867 capital b_at-taif."),
    "c_thalabiya": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of pre-867 capital b_ath-thalabiya."),
    "c_tib": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of pre-867 capital b_at-tib."),
    "c_ubulla": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of pre-867 capital b_al-ubulla."),
    "c_uqayr": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of capital b_al-uqayr."),
    "c_wajh": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of pre-867 capital b_al-wajh."),
    # --- Sub-barony aliases -> Track_C_Anchor ---
    "c_akhadid": ("subbarony_alias", True, "capital_seat", "Track_C_Anchor", "Al-Achadit", "Article-stripped variant of pre-867 sub-barony b_al-akhadid."),
    "c_ardestan": ("subbarony_alias", True, "capital_seat", "Track_C_Anchor", "Steinstat", "Orthographic variant of pre-867 sub-barony b_ardistan (Steinstat)."),
    "c_kufa": ("subbarony_alias", True, "capital_seat", "Track_C_Anchor", "Al-Kufa", "Article-stripped variant of pre-867 garrison city b_al-kufa (638 CE)."),
    "c_samman": ("subbarony_alias", True, "capital_seat", "Track_C_Anchor", "As-Sammanveste", "Article-stripped variant of pre-867 sub-barony b_as-samman."),
    # --- Pre-867 Armenian, Arabian, Mesopotamian, Levantine & Iranian choronyms ---
    "c_apahunik": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Apahunik", "Pre-867 Armenian canton Apahunik (Turuberan)."),
    "c_asir": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Asir", "Pre-867 southwestern Arabian highland region Asir."),
    "c_az-dhahira": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Adh-Dhahira", "Early Islamic Omani interior district al-Zahira."),
    "c_bagrewand": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Bagrewand", "Pre-867 Armenian canton Bagrewand (Ayrarat)."),
    "c_balqa": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Balqa", "Pre-867 Umayyad/Abbasid Transjordan district al-Balqa."),
    "c_batiha": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Batiha", "Pre-867 Lower Mesopotamian marshlands al-Batiha."),
    "c_batina": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Batina", "Pre-867 Omani coastal plain al-Batina (Sohar)."),
    "c_dathina": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Dathina", "Pre-867 South Arabian valley district Dathina."),
    "c_dhofar": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Dhofar", "Pre-867 South Arabian frankincense region Zafar / Dhofar."),
    "c_hadramawt": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Hadramawt", "Classical/pre-867 South Arabian kingdom & valley Hadhramaut."),
    "c_harrat_rahat": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Harrat Rahat", "Pre-867 Hejazi volcanic lava field Harrat Rahat."),
    "c_hayk": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Hayk", "Classical/pre-867 Armenian endonymic heartland Hayk / Shirak."),
    "c_jawf-al-yamani": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Jawf", "Pre-867 Yemeni Minaean basin al-Jawf."),
    "c_khabur": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Khabur", "Classical/pre-867 Khabur River district (Jazira)."),
    "c_khachen": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Khachen", "Pre-867 Armenian Artsakh principality of Khachen."),
    "c_kinda_sakun": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Kinda", "Pre-867 Arabian tribal confederation Kinda/Sakun (capital also Kindah)."),
    "c_mahra": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Mahra", "Pre-867 South Arabian tribal land Mahra."),
    "c_masabadhan": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Masabadhan", "Pre-867 Sasanian/Abbasid Zagros district Masabadhan."),
    "c_mesopotamia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Mesopotamia", "Classical Roman & Byzantine province/theme Mesopotamia."),
    "c_negev": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Negev", "Classical/pre-867 southern Levantine desert Negev."),
    "c_qasim": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Qasim", "Pre-867 Najdi oasis region al-Qasim."),
    "c_saimara": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Saimara", "Pre-867 Sasanian/Abbasid district Saymara (Mihrijanqadhaq)."),
    "c_socotra": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Socotra", "Classical/pre-867 Indian Ocean island Dioscorida / Socotra."),
    "c_suenik": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Syunik", "Pre-867 Armenian province Syunik / Siwnik."),
    "c_tihama": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Tihama", "Pre-867 Red Sea coastal plain Tihamah."),
    "c_tihamat-al-yamani": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Yemeni Tihama", "Pre-867 southern Red Sea coastal plain of Yemen."),
    "c_turuberan": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Turuberan", "Classical/pre-867 Armenian province Turuberan."),
    "c_upper_khabur": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Upper Khabur", "Classical/pre-867 upper Khabur basin (Nisibis / Ras al-Ayn)."),
    "c_vanand": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Vanand", "Pre-867 Armenian canton Vanand (Ayrarat)."),
    "c_vaspurakan": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Vaspurakan", "Pre-867 Armenian province & Artsruni kingdom Vaspurakan."),
    # --- Post-867 / minor regional slugs in e_arabia ---
    "c_bakriya": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Anchor", "Schimschat", "Post-867 sub-district; promote pre-867 Roman/Abbasid sub-barony b_shimshat."),
    "c_irahistan": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Anchor", "Karijanmeschit", "Late medieval Fars district; promote pre-867 sub-barony b_kariyan."),
    "c_kurdistan": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "12th-c. Seljuk province name (Sultan Sanjar, c. 1150); inherit capital v2."),
    "c_luristan": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "12th-c. Hazaraspid regional name (post-867); inherit capital v2."),
    "c_mafaza": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Generic Arabic word 'desert' (al-Mafaza); inherit capital v2 (Asagartija)."),
    "c_sardan": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-867 Bakhtiari district; inherit regenerated capital v2."),
    "c_shaqiq": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Minor station name; promote pre-867 capital b_an-nibaj (An-Nibatsch)."),
    "c_sharaf": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Minor upland name; promote pre-867 capital b_dariya (Dariya)."),
    "c_sif-i-umara": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-867 coastal estate name; inherit regenerated capital v2 (Hurmuz)."),

    # =========================================================================
    # e_abyssinia (17)
    # =========================================================================
    "c_abwab": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of capital b_al-abwab."),
    "c_begemder": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Orthographic variant of post-867 capital b_begemdir."),
    "c_dahlak": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Short stem of pre-867 island capital b_dahlak_kebir."),
    "c_dara": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of post-867 capital b_dara-sharka."),
    "c_eleila": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of capital b_el-eleila."),
    "c_fetegar": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Orthographic variant of post-867 capital b_fatagar."),
    "c_gumuz": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_gumuz_north."),
    "c_serae": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Orthographic variant of capital b_seraye (or pre-867 sub-barony Hamasên)."),
    "c_alodia": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Alodia", "Pre-867 Christian Nubian kingdom of Alodia / Alwa (6th c.)."),
    "c_batn_al-hajar": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Batn al-Hajar", "Pre-867 Nubian Nile cataract region (Belly of Stones)."),
    "c_danakil": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Danakil", "Pre-867 Afar/Danakil Red Sea lowland desert."),
    "c_gezira": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Gezira", "Pre-867 Blue–White Nile interfluve al-Jazira."),
    "c_meroe": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Meroe", "Classical Kushite core region Meroe (capital also resolved Meroe)."),
    "c_showa": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Showa", "Early medieval Ethiopian highland sultanate/region Shewa (attested 896 CE)."),
    "c_damot": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-867 12th/13th-c. Ethiopian kingdom Damot; inherit capital v2 (Âbây)."),
    "c_shamir": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-867 Nubian district; inherit regenerated capital v2."),
    "c_wellega": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-16th-c. Oromo regional name (Welega); inherit capital v2 (Didesastein)."),

    # =========================================================================
    # e_maghreb (11)
    # =========================================================================
    "c_djerba": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "French spelling of pre-867 island capital b_jerba."),
    "c_kairwan": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Orthographic variant of pre-867 capital b_kairouan."),
    "c_tibesti": ("capital_alias", False, "island_or_physiographic", "Track_C_Choronym", "Tibesti", "Pre-867 Saharan massif Tibesti (capital b_tibesti-south)."),
    "c_bodele": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Bodele", "Pre-867 Saharan depression Bodélé."),
    "c_jafara": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Jafara", "Pre-867 Tripolitanian coastal plain al-Jifara."),
    "c_medjerda": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Medjerda", "Classical Bagradas / Arabic Medjerda river valley."),
    "c_qashtiliya": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Qashtiliya", "Early Islamic Tunisian oasis district Qastiliya (Jerid)."),
    "c_satfura": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Satfura", "Early Islamic Tunisian district Satfura (Bizerte)."),
    "c_touat": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Touat", "Pre-867 Saharan oasis region Tuwat."),
    "c_tripolitana": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Tripolitania", "Classical Roman & Islamic province Tripolitania."),
    "c_west_qamuda": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Anchor", "Tala", "Artificial directional split; promote pre-867 Roman sub-barony b_tala."),

    # =========================================================================
    # e_africa (14)
    # =========================================================================
    "c_algier": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Spelling variant of capital b_algiers (restored Ikôsjen)."),
    "c_ashir": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of post-867 capital b_ashir_yashir (founded 936)."),
    "c_ceuta": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Spanish exonym of pre-867 capital b_sabta (Septem)."),
    "c_laghwat": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of post-867 capital b_al-aghwat."),
    "c_tahert": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Spelling variant of pre-867 Rustamid capital b_tahart."),
    "c_canarias": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Canarias", "Classical Roman Insulae Canariae (Pliny)."),
    "c_draa": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Draa", "Pre-867 Moroccan river oasis valley Wadi Draa."),
    "c_fazaz": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Fazaz", "Early medieval Middle Atlas Berber region Fazaz."),
    "c_gharb": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Gharb", "Early Islamic Atlantic Moroccan plain al-Gharb."),
    "c_hodna": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Hodna", "Pre-867 Algerian basin & salt lake al-Hodna."),
    "c_muluya": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Muluya", "Classical Mulucha / Arabic Moulouya river valley."),
    "c_sous": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Sous", "Early Islamic southern Moroccan province al-Sus (7th–8th c.)."),
    "c_tamasna": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Tamasna", "Pre-867 Barghawata Berber Atlantic plain Tamesna (8th c.)."),
    "c_orania": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Derived from Oran (founded 903 CE, post-867); inherit capital v2 (Einkolôn)."),

    # =========================================================================
    # e_aegyptus (16)
    # =========================================================================
    "c_bahnasa": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of pre-867 capital b_al-bahnasa (Oxyrhynchus)."),
    "c_bahriya": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of capital b_al-bahriya."),
    "c_barqa": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Short stem of pre-867 capital b_barqa-al-marj."),
    "c_damietta": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Western exonym of pre-867 capital b_dumiyat."),
    "c_farafra": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of capital b_al-farafra."),
    "c_fayyum": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of pre-867 capital b_al-fayyum."),
    "c_giza": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Spelling variant of pre-867 capital b_gizeh."),
    "c_jabal_quzlum": ("capital_alias", False, "island_or_physiographic", "Track_C_Cap", None, "Mountain stem matching capital b_north_jbl_quzlum (Qulzumberch)."),
    "c_ushmun": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Short stem of pre-867 capital b_al-ushmunain (Hermopolis)."),
    "c_al-buhaira": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Buhaira", "Early Islamic western Nile Delta province al-Buhayra."),
    "c_al-gharbiya": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Gharbiya", "Early Islamic central Nile Delta province al-Gharbiya."),
    "c_dakhla": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Dakhla", "Classical/pre-867 Egyptian Western Desert oasis Dakhla."),
    "c_sharkiya": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Sharkiya", "Early Islamic eastern Nile Delta province al-Sharqiya."),
    "c_sinai": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Sinai", "Classical/pre-867 Sinai Peninsula."),
    "c_baqlin": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Late 9th/10th-c. Beja kingdom (al-Ya'qubi); inherit capital v2."),
    "c_naqis": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Late 9th/10th-c. Beja kingdom; inherit regenerated capital v2."),

    # =========================================================================
    # e_azania (8)
    # =========================================================================
    "c_mudug": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_mudug-south."),
    "c_pate": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Short stem of capital b_pate_island."),
    "c_pemba": ("capital_alias", False, "island_or_physiographic", "Track_C_Choronym", "Pemba", "Pre-867 Swahili island Pemba (al-Jazira al-Khadra; capital Pembaburch)."),
    "c_sidamo": ("capital_alias", False, "ethnonym_land", "Track_C_Choronym", "Sidamo", "Indigenous Cushitic Sidama highland territory (capital b_west_sidamo)."),
    "c_jubba": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Jubba", "Pre-867 Jubba River valley (capital also Ketema Dschûbâ)."),
    "c_nugaal": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Nugaal", "Pre-867 northern Somali Nugaal valley."),
    "c_zanzibar": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Zanzibar", "Pre-867 Zanj coast & island Zanzibar (Unguja Ukuu, 6th–9th c.)."),
    "c_mrima": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Later Swahili coastal trade term (Mrima); inherit capital v2 (Panganiveste)."),

    # =========================================================================
    # e_oriens (9)
    # =========================================================================
    "c_aleppo": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Western exonym of pre-867 capital b_halab (Halap)."),
    "c_baalbek": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Spelling variant of pre-867 capital b_baalbak (Bâlbach)."),
    "c_homs": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Western spelling of pre-867 capital b_hims (Hims)."),
    "c_palmyra": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Classical exonym of pre-867 capital b_tadmur (Tadmur)."),
    "c_qaryatan": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of pre-867 capital b_al-qaryatan."),
    "c_sukhna": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Article-stripped variant of pre-867 capital b_as-sukhna."),
    "c_syrrusafa": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Prefixed variant of pre-867 capital b_ar-rusafa (Sergiopolis)."),
    "c_tripoli": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Short stem of pre-867 capital b_syrtripolis (Drîstat)."),
    "c_hauran": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Hauran", "Classical Auranitis / pre-867 Syrian volcanic plateau Hauran."),
}


def main():
    os.makedirs(OUT_SHARD_DIR, exist_ok=True)
    prof = json.load(open(os.path.join(DATA_DIR, "county_toponymic_profiles.json"), encoding="utf-8"))["counties"]
    pools = json.load(open(os.path.join(DATA_DIR, "county_areal_candidate_pools.json"), encoding="utf-8"))["counties"]

    b3_keys = sorted(
        ck for ck, r in prof.items()
        if r["slug_match_class"] == "independent_county" and r["hierarchy"]["empire"] in BATCH3_EMPIRES
    )
    missing = set(b3_keys) - set(CURATED_BATCH3.keys())
    extra = set(CURATED_BATCH3.keys()) - set(b3_keys)
    assert not missing and not extra, f"Batch 3 parity error! missing={missing}, extra={extra}"

    combined = {}
    by_empire = {e: {} for e in BATCH3_EMPIRES}
    cls_counts = Counter()
    track_counts = Counter()

    for ck in b3_keys:
        r = prof[ck]
        ek = r["hierarchy"]["empire"]
        cap = r["capital_profile"]
        cls, is867, basis, track, stem, rationale = CURATED_BATCH3[ck]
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

    for ek in BATCH3_EMPIRES:
        shard_cls = Counter(v["classification"] for v in by_empire[ek].values())
        shard_trk = Counter(v["recommended_track"] for v in by_empire[ek].values())
        shard_out = {
            "metadata": {
                "schema_version": "1.0.0",
                "empire": ek,
                "batch": "Wave 2 Batch 3 (MENA, Levant & East Africa)",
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
            "batch": "Wave 2 Batch 3 (MENA, Levant & East Africa)",
            "empires": list(BATCH3_EMPIRES),
            "total_independent_counties": len(combined),
            "classification_counts": dict(sorted(cls_counts.items())),
            "recommended_track_counts": dict(sorted(track_counts.items())),
        },
        "counties": combined,
    }
    comb_path = os.path.join(DATA_DIR, "county_wave2_batch3_audit.json")
    with open(comb_path, "w", encoding="utf-8") as f:
        json.dump(combined_out, f, ensure_ascii=False, indent=2)

    print(f"Wrote {comb_path} ({os.path.getsize(comb_path)/1024:.1f} KB) + {len(BATCH3_EMPIRES)} empire shards.")
    print(json.dumps(combined_out["metadata"], indent=2))


if __name__ == "__main__":
    main()
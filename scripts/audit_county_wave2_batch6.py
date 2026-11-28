#!/usr/bin/env python3
"""
scripts/audit_county_wave2_batch6.py

Audits all 160 Wave 2 Batch 6 independent county slugs across South Asia, Tibet &
Southeast Asia (e_tibet: 18, e_rajastan: 14, e_srivijaya: 30, e_deccan: 28,
e_bengal: 17, e_nusantara: 48, e_suvarnabhumi: 3, e_kambuja: 2).

Outputs:
  - 8 empire shards in data/county_anachronicity_audit/county_audit_<empire>.json
  - data/county_wave2_batch6_audit.json (combined Batch 6 bundle)
"""

import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
OUT_SHARD_DIR = os.path.join(DATA_DIR, "county_anachronicity_audit")

BATCH6_EMPIRES = (
    "e_tibet",
    "e_rajastan",
    "e_srivijaya",
    "e_deccan",
    "e_bengal",
    "e_nusantara",
    "e_suvarnabhumi",
    "e_kambuja",
)

# Format: county_key -> (classification, is_867, county_basis, recommended_track, stem_or_None, rationale)
CURATED_BATCH6 = {
    # =========================================================================
    # e_tibet (18)
    # =========================================================================
    "c_xaitongmoin": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Modern Tibetan-pinyin county matching capital b_tongmoin."),
    "c_chakla": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Chakla", "Traditional Gyalrong/Kham highland polity Chakla."),
    "c_damxung": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Damxung", "Pre-867 Tibetan pastoral valley Damxung north of Lhasa."),
    "c_gonjo": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Gonjo", "Traditional Kham highland district Gonjo."),
    "c_kumkol": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Kumkol", "Pre-867 Kunlun/Ayakkum basin Kumkol."),
    "c_nyalam": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Nyalam", "Traditional Himalayan pass district Nyalam (Tibet-Nepal route)."),
    "c_pemako": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Pemako", "Traditional Yarlung Tsangpo gorge hidden-land Pemakö."),
    "c_purang": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Purang", "Pre-867 Zhangzhung/Western Tibetan kingdom Purang."),
    "c_aksay": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "1954 PRC Kazakh autonomous county; inherit regenerated capital v2."),
    "c_baima": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern PRC county name (Banma, 1955); inherit capital v2."),
    "c_baingoin": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern PRC county name (Baingoin); inherit regenerated capital v2."),
    "c_chindu": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern PRC county name (Chindu); inherit regenerated capital v2."),
    "c_gerqen": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern PRC county name; inherit regenerated capital v2 (Dafeitschuan)."),
    "c_haltang": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern PRC/Mongol county name matching b_dahaleteng; inherit capital v2."),
    "c_zadoi": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern PRC county name (Zadoi, 1953); inherit regenerated capital v2."),
    "c_zhagyab": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern PRC county name (Zhag'yab); inherit regenerated capital v2."),
    "c_zhidoi": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern PRC county name (Zhidoi, 1953); inherit regenerated capital v2."),
    "c_zhongba": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern PRC county name (Zhongba); inherit regenerated capital v2."),

    # =========================================================================
    # e_rajastan (14)
    # =========================================================================
    "c_kalanjara": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Sanskrit spelling of pre-867 fortress capital b_kalinjar (Kalindschar)."),
    "c_kasmira": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Kasmira", "Classical/pre-867 Kashmir Valley (Karkota/Utpala kingdom)."),
    "c_kumaon": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Kumaon", "Pre-867 Katyuri Himalayan kingdom Kurmanchal / Kumaon."),
    "c_kutch": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Kutch", "Classical/pre-867 Kaccha coastal peninsula (Xuanzang)."),
    "c_medapata": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Medapata", "Pre-867 Guhila kingdom Medapata / Mewar (7th c.)."),
    "c_sarasvata_mandala": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Sarasvata", "Pre-867 Gujarati Chavda province Sarasvata Mandala."),
    "c_trigarta": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Trigarta", "Classical/pre-867 Kangra-Jalandhar kingdom Trigarta."),
    "c_delhi": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Delhi/Dhillika rose post-867; promote pre-867 capital Indraprasthe."),
    "c_garwhal": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "14th-c. Garhwal kingdom name; inherit regenerated capital v2 (Alakanandâ)."),
    "c_godwad": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Anchor", "Billamale", "Late medieval Rajput region; promote pre-867 sub-barony b_bhillamala."),
    "c_hisar": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Founded 1354 by Firuz Shah Tughlaq; inherit capital v2 (Toschâm)."),
    "c_kalat": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Late medieval/early modern Brahui khanate; inherit capital v2."),
    "c_kali_kumaon": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Late medieval Chand sub-division; inherit regenerated capital v2."),
    "c_katehar": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Anchor", "Gangadvare", "13th-c. Sultanate region name; promote pre-867 sub-barony b_gangadvara."),

    # =========================================================================
    # e_srivijaya (30)
    # =========================================================================
    "c_SUM_lambri": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Arabic/Western spelling of pre-867 Sumatran capital b_SUM_Lamuri."),
    "c_BOR_iban": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Iban", "Indigenous Bornean Iban/Dayak territory."),
    "c_BOR_rajang": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Rajang", "Pre-867 Rajang River basin (Sarawak)."),
    "c_IDO_bali": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Bali", "Pre-867 island & Hindu-Buddhist kingdom Bali."),
    "c_IDO_lombok_and_sumbawa": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Lombok", "Pre-867 Lesser Sunda islands Lombok & Sumbawa."),
    "c_JAV_galuh": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Galuh", "Pre-867 Sundanese kingdom of Galuh (founded c. 669 CE)."),
    "c_JAV_kalingga": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Kalingga", "Pre-867 Javanese kingdom of Kalingga (6th–7th c., Tang annals)."),
    "c_JAV_madura": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Madura", "Pre-867 island of Madura off East Java."),
    "c_JAV_sunda": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Sunda", "Pre-867 Sunda Kingdom (founded 669 CE)."),
    "c_MAL_gangganegara": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Gangga Negara", "Pre-867 Perak Malay kingdom Gangga Negara."),
    "c_MAL_pahang": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Pahang", "Pre-867 Malay polity Pahang (Tang/Song Pengfeng)."),
    "c_SUM_bangka-belitung": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Bangka", "Pre-867 Bangka Island (686 CE Kota Kapur Srivijaya inscription)."),
    "c_SUM_lampung": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Lampung", "Pre-867 southern Sumatran Lampung / Tulangbawang territory."),
    "c_SUM_minangkabau": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Minangkabau", "Indigenous West Sumatran highland Minangkabau territory."),
    "c_SUM_pasemah": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Pasemah", "Pre-867 South Sumatran highland megalithic region Pasemah."),
    "c_THAI_tambralinga": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Tambralinga", "Pre-867 Malay-Thai kingdom Tambralinga (capital also Tambralinga)."),
    "c_andamans": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Andaman", "Pre-867 Andaman Islands (Tang/Arab accounts, Angaman)."),
    "c_mentawai": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Mentawai", "Pre-867 Mentawai Archipelago off West Sumatra."),
    "c_BOR_berau": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "14th-c. Berau Sultanate; inherit regenerated capital v2."),
    "c_BOR_kutai_jauh": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod directional split of Kutai; inherit regenerated capital v2."),
    "c_BOR_kutai_utara": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Mod directional split of Kutai; inherit regenerated capital v2."),
    "c_BOR_martapura": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "17th-c. Banjar capital Martapura; inherit capital v2 (Vaprakesvaratempel)."),
    "c_BOR_menjelutung": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Later North Borneo district; inherit regenerated capital v2."),
    "c_BOR_nabawan": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern Sabah district Nabawan; inherit regenerated capital v2."),
    "c_BOR_tabalung": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Later South Kalimantan regency; inherit regenerated capital v2."),
    "c_JAV_janggala": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Created in 1045 CE by Airlangga's partition; inherit capital v2."),
    "c_JAV_lumajang": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "13th-c. Singhasari/Majapahit principality; inherit capital v2."),
    "c_SUM_east_sumatra": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern geographic label; inherit regenerated capital v2 (Mesudschi)."),
    "c_SUM_meranti": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern Indonesian regency (2009); inherit regenerated capital v2 (Suir)."),
    "c_SUM_riak_nan_berbedur": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Later Minangkabau chronicle phrase; inherit capital v2 (Kerinci)."),

    # =========================================================================
    # e_deccan (28)
    # =========================================================================
    "c_orangallu": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Telugu form of post-867 Kakatiya capital b_warangal; inherit capital v2."),
    "c_alupa": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Alupa", "Pre-867 Tuluva dynasty/kingdom Alupa (Alvakheda, 5th–9th c.)."),
    "c_ashmaka": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Ashmaka", "Classical Mahajanapada Asmaka / Assaka (Godavari)."),
    "c_banavasi": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Banavasi", "Classical/pre-867 Kadamba province Banavasi-12000."),
    "c_cholamandalam": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Cholamandalam", "Classical/pre-867 Chola heartland Cholamandalam (Kaveri delta)."),
    "c_dakhina_desa": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Dakkhinadesa", "Pre-867 Sri Lankan province Dakkhinadesa (Mahavamsa)."),
    "c_eranad": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Eranad", "Pre-867 Chera nadu division Eranad (Malabar)."),
    "c_idatarainadu": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Idatarainadu", "Early medieval Raichur Doab province Ededore-2000 / Idatarainadu."),
    "c_kanara": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Kanara", "Pre-867 coastal Kannada/Karavali region Kanara."),
    "c_kerala": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Kerala", "Classical/pre-867 Keralaputra / Chera country (Ashokan edicts)."),
    "c_kongu": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Kongu", "Classical/pre-867 Sangam region Kongu Nadu."),
    "c_mahishaka": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Mahishaka", "Classical/pre-867 Mysore/Gangavadi region Mahishaka."),
    "c_maldives": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Maldives", "Classical/pre-867 Indian Ocean archipelago Maladwipa / Divi."),
    "c_mosala": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Mosala", "Classical/pre-867 coastal Andhra / Maisolia region."),
    "c_mulaka": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Mulaka", "Classical Satavahana/Deccan region Mulaka (Pratishthana)."),
    "c_nallamala": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Nallamala", "Eastern Ghats mountain range Nallamala."),
    "c_palakka": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Palakka", "Pre-867 Pallava/Samudragupta inscription kingdom Palakka (4th c.)."),
    "c_phiti": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Pihiti", "Pre-867 northern Sri Lankan province Pihiti Rata (Rajarata)."),
    "c_renandu": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Renandu", "Pre-867 Telugu Choda kingdom Renadu-7000 (6th–9th c.)."),
    "c_rohana": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Rohana", "Classical/pre-867 southern Sri Lankan kingdom Ruhuna / Rohana."),
    "c_surparaka": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Surparaka", "Classical Konkan port-region Sopara / Surparaka (Ashokan edicts)."),
    "c_trikuta": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Trikuta", "Classical Traikutaka/Nasikya highland region Trikuta (5th c.)."),
    "c_venadu": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Venadu", "Pre-867 Chera southern province Venad (Quilon/Kollam, 849 CE)."),
    "c_candragiri": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "11th-c. Yadava/Vijayanagara fort Chandragiri; inherit capital v2."),
    "c_cumbum": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Anchor", "Schriparvate", "Late medieval tank/town Cumbum; promote pre-867 sub-barony b_sriparvata."),
    "c_kandy": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "14th/15th-c. Kingdom of Kandy; promote pre-867 capital b_malaya_rata."),
    "c_katukuru": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Post-867 Telugu sub-district; inherit regenerated capital v2 (Godavari)."),
    "c_kotte": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Anchor", "Grôzhâven", "14th-c. Kingdom of Kotte; promote pre-867 sub-barony b_kurunagala."),

    # =========================================================================
    # e_bengal (17)
    # =========================================================================
    "c_cona": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Suffix-trimmed alias of capital b_cona_tibet."),
    "c_kataka": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Sanskrit spelling of post-867 capital b_katak (founded 989 CE)."),
    "c_khijjingakota": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Compound form of capital b_khijjinga."),
    "c_khinjali_mandala": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Mandala of pre-867 capital b_khinjali (Chindschali)."),
    "c_kodalaka_mandala": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Mandala of pre-867 capital b_kodalaka (Kodalake)."),
    "c_rothas": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Typo variant of post-867 capital b_rohtas."),
    "c_swetaka_mandala": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Mandala of pre-867 capital b_swetakapura (Wîzstat)."),
    "c_kalinganagar": ("subbarony_alias", True, "capital_seat", "Track_C_Anchor", "Kalinganagare", "Spelling variant of pre-867 Eastern Ganga capital b_kalinganagara."),
    "c_gauda": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Gauda", "Pre-867 Bengali kingdom of Gauda (Shashanka, 7th c.)."),
    "c_harikela": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Harikela", "Pre-867 eastern Bengal kingdom Harikela (7th c., Yijing)."),
    "c_magadha": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Magadha", "Classical Mahajanapada & Pala heartland Magadha."),
    "c_munda": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Munda", "Indigenous Austroasiatic Munda Chota Nagpur territory."),
    "c_radha": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Radha", "Classical/pre-867 West Bengal region Rarh / Radha."),
    "c_samatata": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Samatata", "Classical/pre-867 southeastern Bengal kingdom Samatata (Samudragupta)."),
    "c_damin_i_koh": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Anchor", "Schikardschi", "1832 British colonial district; promote pre-867 sub-barony b_shikarji."),
    "c_jharkand": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "13th-c. forest-belt name (Jharkhand); inherit capital v2 (Hasadêve)."),
    "c_mallabhum": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Late medieval Malla kingdom of Bishnupur; inherit capital v2."),

    # =========================================================================
    # e_nusantara (48)
    # =========================================================================
    "c_PHI_bool_and_cebu": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Compound alias of capital b_PHI_Bool."),
    "c_PHI_cagayan_valley": ("capital_alias", False, "island_or_physiographic", "Track_C_Choronym", "Cagayan", "Pre-867 Cagayan River valley (capital b_PHI_Cagayan)."),
    "c_SuMa_buru-sula": ("capital_alias", False, "island_or_physiographic", "Track_C_Choronym", "Buru", "Pre-867 Maluku island Buru (capital b_MAL_Buru)."),
    "c_IDO_humba": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Humba", "Indigenous name of Sumba Island (Humba)."),
    "c_IDO_nusa_nipa": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Nusa Nipa", "Indigenous name of Flores Island ('Serpent Island')."),
    "c_PHI_buglas": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Buglas", "Pre-colonial indigenous name of Negros Island (Buglas)."),
    "c_PHI_calagan": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Calagan", "Pre-colonial northeastern Mindanao (Caraga / Calagan)."),
    "c_PHI_ibalong": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Ibalong", "Pre-colonial Bicol Peninsula region Ibalong."),
    "c_PHI_igorot": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Igorot", "Indigenous Cordillera highland peoples Igorot."),
    "c_PHI_ivatan": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Ivatan", "Indigenous Batanes/Babuyan islanders Ivatan."),
    "c_PHI_lanao": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Lanao", "Indigenous Lake Lanao / Maranao homeland."),
    "c_PHI_ma-i": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Ma-i", "Early medieval Philippine polity Ma-i (Mindoro, Song annals)."),
    "c_PHI_maguindanao": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Maguindanao", "Indigenous Maguindanao floodplain homeland."),
    "c_PHI_mandaya": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Mandaya", "Indigenous eastern Mindanao Mandaya territory."),
    "c_PHI_panay": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Panay", "Pre-colonial Visayan island Panay."),
    "c_PHI_pangasinan": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Pangasinan", "Pre-colonial Lingayen salt-making coast Pangasinan."),
    "c_PHI_samar": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Samar", "Pre-colonial Visayan island Samar."),
    "c_PHI_samtoy": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Samtoy", "Pre-colonial Ilocano coastland Samtoy."),
    "c_PHI_sulu": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Sulu", "Pre-colonial Sulu Archipelago."),
    "c_PHI_tandaya": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Tandaya", "Pre-colonial indigenous name for Leyte/Samar (Tandaya)."),
    "c_SuMa_butun": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Butun", "Pre-colonial Buton Island polity (Butun)."),
    "c_SuMa_konawe": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Konawe", "Indigenous Tolaki/Konawe Southeast Sulawesi territory."),
    "c_SuMa_luwu": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Luwu", "Oldest Bugis highland-coastal kingdom Luwu (La Galigo)."),
    "c_SuMa_mori": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Mori", "Indigenous Mori Central Sulawesi territory."),
    "c_SuMa_moronene": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Moronene", "Indigenous Moronene Southeast Sulawesi territory."),
    "c_SuMa_seram": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Seram", "Pre-colonial Maluku island Seram (Nusa Ina)."),
    "c_amis": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Amis", "Indigenous eastern Taiwanese Austronesian people Amis."),
    "c_aru": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Aru", "Pre-colonial Aru Islands (Arafura Sea)."),
    "c_hoanya": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Hoanya", "Indigenous central Taiwanese plains people Hoanya."),
    "c_siraya": ("pre867_choronym_or_ethnonym", True, "ethnonym_land", "Track_C_Choronym", "Siraya", "Indigenous southwestern Taiwanese plains people Siraya."),
    "c_ucinaa": ("pre867_choronym_or_ethnonym", True, "island_or_physiographic", "Track_C_Choronym", "Ucinaa", "Indigenous Ryukyuan name for Okinawa Island (Uchinaa)."),
    "c_IDO_sonba_i": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "17th-c. Timorese kingdom Sonba'i; inherit regenerated capital v2."),
    "c_IDO_wehale": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Late medieval/early modern Timorese kingdom Wehali; inherit capital v2."),
    "c_PHI_cotabato": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Later Maguindanao stone-fort name (Kuta Wato); inherit capital v2."),
    "c_PHI_kalilayan": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "16th-c. Tagalog province (Tayabas/Quezon); inherit capital v2."),
    "c_PHI_kasiguranin": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Minor colonial-era coastal ethnonym; inherit regenerated capital v2."),
    "c_PHI_south_palawan": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern directional label; inherit regenerated capital v2."),
    "c_PHI_zamboanga": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Later Spanish-era peninsula name; inherit regenerated capital v2."),
    "c_SuMa_ajatappareng": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "16th-c. Bugis confederation Ajatappareng; inherit capital v2."),
    "c_SuMa_banawa": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "16th-c. Kaili kingdom Banawa; inherit regenerated capital v2."),
    "c_SuMa_banggai_utara": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern directional split; inherit regenerated capital v2."),
    "c_SuMa_raja_ampat": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "16th-c. Tidore-era 'Four Kings' archipelago name; inherit capital v2."),
    "c_SuMa_sampaga": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Later West Sulawesi district; inherit regenerated capital v2."),
    "c_SuMa_siang": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "15th/16th-c. Makassar kingdom Siang; inherit regenerated capital v2."),
    "c_SuMa_tamboeko": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "16th-c. Bungku/Tombuku polity; inherit regenerated capital v2."),
    "c_kepala_burung": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Modern Indonesian/Dutch 'Bird's Head' geographic name; inherit capital v2."),
    "c_papua_selatan": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "2022 Indonesian province name (South Papua); inherit capital v2."),
    "c_sran": ("post867_anachronism", False, "anachronistic_post867", "Track_C_Cap", None, "Later Bomberai trading polity Sran; inherit regenerated capital v2."),

    # =========================================================================
    # e_suvarnabhumi (3)
    # =========================================================================
    "c_nan_asia": ("capital_alias", False, "capital_seat", "Track_C_Cap", None, "Suffix-qualified alias of capital b_nan."),
    "c_ngoenyang": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Ngoenyang", "Early Tai Chiang Saen kingdom Ngoenyang (founded c. 638 CE)."),
    "c_yongchang_jingmadian": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Yongchang", "Han/Tang/Nanzhao frontier commandery Yongchang (69 CE)."),

    # =========================================================================
    # e_kambuja (2)
    # =========================================================================
    "c_canasha": ("capital_alias", True, "capital_seat", "Track_C_Cap", None, "Short stem of pre-867 capital b_canasapura (Canasapura)."),
    "c_indrapura": ("pre867_choronym_or_ethnonym", True, "pagus_district", "Track_C_Choronym", "Indrapura", "Pre-867 Champa northern province & capital Indrapura (875 CE)."),
}


def main():
    os.makedirs(OUT_SHARD_DIR, exist_ok=True)
    prof = json.load(open(os.path.join(DATA_DIR, "county_toponymic_profiles.json"), encoding="utf-8"))["counties"]
    pools = json.load(open(os.path.join(DATA_DIR, "county_areal_candidate_pools.json"), encoding="utf-8"))["counties"]

    b6_keys = sorted(
        ck for ck, r in prof.items()
        if r["slug_match_class"] == "independent_county" and r["hierarchy"]["empire"] in BATCH6_EMPIRES
    )
    missing = set(b6_keys) - set(CURATED_BATCH6.keys())
    extra = set(CURATED_BATCH6.keys()) - set(b6_keys)
    assert not missing and not extra, f"Batch 6 parity error! missing={missing}, extra={extra}"

    combined = {}
    by_empire = {e: {} for e in BATCH6_EMPIRES}
    cls_counts = Counter()
    track_counts = Counter()

    for ck in b6_keys:
        r = prof[ck]
        ek = r["hierarchy"]["empire"]
        cap = r["capital_profile"]
        cls, is867, basis, track, stem, rationale = CURATED_BATCH6[ck]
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

    for ek in BATCH6_EMPIRES:
        shard_cls = Counter(v["classification"] for v in by_empire[ek].values())
        shard_trk = Counter(v["recommended_track"] for v in by_empire[ek].values())
        shard_out = {
            "metadata": {
                "schema_version": "1.0.0",
                "empire": ek,
                "batch": "Wave 2 Batch 6 (South Asia, Tibet & Southeast Asia)",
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
            "batch": "Wave 2 Batch 6 (South Asia, Tibet & Southeast Asia)",
            "empires": list(BATCH6_EMPIRES),
            "total_independent_counties": len(combined),
            "classification_counts": dict(sorted(cls_counts.items())),
            "recommended_track_counts": dict(sorted(track_counts.items())),
        },
        "counties": combined,
    }
    comb_path = os.path.join(DATA_DIR, "county_wave2_batch6_audit.json")
    with open(comb_path, "w", encoding="utf-8") as f:
        json.dump(combined_out, f, ensure_ascii=False, indent=2)

    print(f"Wrote {comb_path} ({os.path.getsize(comb_path)/1024:.1f} KB) + {len(BATCH6_EMPIRES)} empire shards.")
    print(json.dumps(combined_out["metadata"], indent=2))


if __name__ == "__main__":
    main()
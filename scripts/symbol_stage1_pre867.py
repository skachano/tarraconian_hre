#!/usr/bin/env python3
"""
symbol_stage1_pre867.py
-----------------------
Stage 1 (Wave 0) of the Tarraconian Title Symbol Generation Pipeline (v2).

Builds the strictly vetted pre-867 antiquity registry (data/pre867_vetted_symbols.json)
seeded at t < 867 before the Stage 2 chronological simulation begins.

Enforces three hard purity doctrines:
  1. Strict Regional Split on Pre-867 Local Seals:
     - Active pre-867 local seals (is_active_pre867_seal=True): Byzantine imperial &
       thematic lead seals, uninterrupted pre-867 Tang/Silla/Nara-Heian Sinosphere
       bronze relief office chops, and Papal/Adriatic early episcopal lead bullae.
     - Non-seal pre-867 visual anchors (is_active_pre867_seal=False, NEVER tagged
       commune_seal): Apostolic/cathedral patronage, Carolingian mint marks & royal
       regalia, and pre-867 war standards / Notitia Dignitatum shield patterns.
  2. Zero Post-867 Vanilla CoA / Anachronism Leakage:
     - Explicitly purges late-medieval & post-867 foundations (c_paris, c_kent,
       c_kyiv, k_danelaw, c_york, c_barcelona, c_tarragona, c_metz, d_upper_lorraine,
       c_trier, c_mainz, k_leon, c_szekesfehervar, c_lviv, e_hre, h_roman_empire)
       and forbids double-headed eagles (Palaiologan / late HRE) in Wave 0.
  3. All Wave 0 entries satisfy attestation_year < 867 and exist in symbol_stage0_index.json.

Output: data/pre867_vetted_symbols.json
"""

from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"

# Explicitly purged legacy anachronisms (MUST NOT appear in Wave 0; deferred to Stage 2)
PURGED_LEGACY_ANACHRONISMS = {
    "c_paris",
    "c_kent",
    "d_canterbury",
    "c_kyiv",
    "k_danelaw",
    "c_york",
    "c_barcelona",
    "d_barcelona",
    "c_tarragona",
    "c_metz",
    "d_upper_lorraine",
    "k_lotharingia",
    "c_trier",
    "c_mainz",
    "k_leon",
    "c_leon",
    "c_szekesfehervar",
    "c_lviv",
    "e_hre",
    "h_roman_empire",
}

# Pre-867 barony tracks eligible for Tang/Silla/Nara-Heian Wave 0 office chops
PRE867_SINO_BARONY_TRACKS = {
    "Track_S_pre867_attested",
    "Track_S_pre867_overruled",
    "Track_A_retained",
    "Track_D1_pre867_chartered",
    "Track_C1_pre867_feudalized",
    "Track_B_historical_names",
    "Track_B_existing_natural",
}


def log(msg: str) -> None:
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def _w0(
    title_key: str,
    attestation_year: int,
    source_class: str,
    artifact_type: str,
    medium: str,
    is_active_pre867_seal: bool,
    motif: dict[str, Any],
    attested_colors: dict[str, str] | None,
    historical_basis: str,
    is_immutable_anchor: bool = True,
) -> tuple[str, dict[str, Any]]:
    return title_key, {
        "title_key": title_key,
        "attestation_year": attestation_year,
        "source_class": source_class,
        "artifact_type": artifact_type,
        "medium": medium,
        "is_active_pre867_seal": is_active_pre867_seal,
        "is_immutable_anchor": is_immutable_anchor,
        "motif": motif,
        "attested_colors": attested_colors,
        "historical_basis": historical_basis,
    }


def build_curated_wave0() -> dict[str, dict[str, Any]]:
    entries: list[tuple[str, dict[str, Any]]] = [
        # =====================================================================
        # CATEGORY 1: Active Pre-867 Byzantine Imperial & Thematic Seals (6th-9th c.)
        # Strictly NO Palaiologan tetragrammatic cross or double-headed eagle!
        # =====================================================================
        _w0(
            "e_byzantium", 532, "byzantine_imperial_seal", "byzantine_imperial_bulla",
            "vexillum", True,
            {"charge": "cross_patriarchal", "secondary_motif": "alerion", "patron_saint": "Saint Constantine & Saint Andrew", "monogram_letters": "ΚΩΝΣΤ"},
            {"field": "purpure", "charge_tincture": "or"},
            "Constantinian / Justinianic Eastern Roman imperial chrysobull and porphyry vexillum (patriarchal cross and single-headed Roman eagle; excludes 13th-c. Palaiologan double-headed eagle).",
        ),
        _w0(
            "h_eastern_roman_empire", 532, "byzantine_imperial_seal", "byzantine_imperial_bulla",
            "vexillum", True,
            {"charge": "cross_patriarchal", "secondary_motif": "alerion", "patron_saint": "Saint Constantine & Theotokos", "monogram_letters": "ΒΑΣΙΛΕΥΣ"},
            {"field": "purpure", "charge_tincture": "or"},
            "Late Antique & Middle Byzantine Basileia Rhomaion imperial porphyry standard and chrysobull.",
        ),
        _w0(
            "c_byzantion", 532, "byzantine_imperial_seal", "byzantine_imperial_bulla",
            "byzantine_molybdobulla", True,
            {"charge": "cross_patriarchal", "patron_saint": "Theotokos & Saint Andrew", "monogram_letters": "ΚΩΝΣΤ"},
            {"field": "purpure", "charge_tincture": "or"},
            "Imperial Eparch of Constantinople lead and gold bullae bearing the Constantinian/Patriarchal Cross.",
        ),
        _w0(
            "b_constantinople", 537, "byzantine_imperial_seal", "byzantine_imperial_bulla",
            "byzantine_molybdobulla", True,
            {"charge": "cross_patriarchal", "patron_saint": "Hagia Sophia (Holy Wisdom)", "monogram_letters": "ΣΟΦΙΑ"},
            {"field": "purpure", "charge_tincture": "or"},
            "Hagia Sophia (537 AD) and Great Palace precinct of New Rome.",
        ),
        _w0(
            "k_orthodox", 588, "byzantine_ecclesiastical_seal", "episcopal_molybdobulla",
            "byzantine_molybdobulla", True,
            {"charge": "cross_patriarchal", "patron_saint": "Saint Andrew the First-Called", "monogram_letters": "ΠΑΤΡ"},
            {"field": "purpure", "charge_tincture": "or"},
            "Ecumenical Patriarchate of Constantinople lead molybdobulla (attested from 6th c.).",
        ),
        _w0(
            "d_et_constantinople", 588, "byzantine_ecclesiastical_seal", "episcopal_molybdobulla",
            "byzantine_molybdobulla", True,
            {"charge": "cross_patriarchal", "patron_saint": "Saint Andrew & Theotokos", "monogram_letters": "ΚΩΝΣΤ"},
            {"field": "purpure", "charge_tincture": "or"},
            "Metropolitan See of Constantinople patriarchal lead molybdobulla (6th-9th c.).",
        ),
        # Attested 867 Byzantine Themes
        _w0(
            "d_thessalonika", 824, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "spear", "patron_saint": "Saint Demetrius of Thessalonica", "monogram_letters": "ΔΗΜΗΤΡ"},
            {"field": "gules", "charge_tincture": "or"},
            "Strategos of the Theme of Thessalonica (est. c. 824 AD) lead molybdobulla invoking military martyr Saint Demetrius.",
        ),
        _w0(
            "c_thessalonika", 618, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "spear", "patron_saint": "Saint Demetrius of Thessalonica", "monogram_letters": "ΘΕΣΣΑΛ"},
            {"field": "gules", "charge_tincture": "or"},
            "Pre-867 civic/eparchal cult and lead bullae of Thessalonica under Saint Demetrius.",
        ),
        _w0(
            "d_athens", 695, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "cross", "patron_saint": "Theotokos Atheniotissa & Saint Dionysius", "monogram_letters": "ΕΛΛΑΣ"},
            {"field": "azure", "charge_tincture": "or"},
            "Theme of Hellas (est. c. 695 AD) strategos lead seals bearing cruciform invocation monogram.",
        ),
        _w0(
            "c_attica", 695, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "column_roman", "patron_saint": "Theotokos Atheniotissa", "monogram_letters": "ΑΘΗΝ"},
            {"field": "azure", "charge_tincture": "or"},
            "Byzantine Athens (Parthenon-Church of the Theotokos) administrative lead seal.",
        ),
        _w0(
            "d_thrace", 680, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "cross_patriarchal", "patron_saint": "Theotokos", "monogram_letters": "ΘΡΑΚΗ"},
            {"field": "purpure", "charge_tincture": "argent"},
            "Theme of Thrace (est. c. 680 AD) strategos lead molybdobulla.",
        ),
        _w0(
            "d_anatolia", 669, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "cross", "patron_saint": "Archangel Michael", "monogram_letters": "ΑΝΑΤΟΛ"},
            {"field": "gules", "charge_tincture": "or"},
            "Anatolic Theme (est. mid-7th c.) senior strategos lead molybdobulla.",
        ),
        _w0(
            "d_armeniac", 667, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "cross", "patron_saint": "Saint Theodore Stratelates", "monogram_letters": "ΑΡΜΕΝ"},
            {"field": "gules", "charge_tincture": "argent"},
            "Armeniac Theme (est. mid-7th c.) strategos lead molybdobulla.",
        ),
        _w0(
            "d_opsikion", 680, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "alerion", "patron_saint": "Theotokos", "monogram_letters": "ΟΨΙΚ"},
            {"field": "purpure", "charge_tincture": "or"},
            "Imperial Opsikion Theme (Comes Obsequii, 7th c.) imperial retinue lead seal.",
        ),
        _w0(
            "d_thracesia", 711, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "cross", "patron_saint": "Saint John the Evangelist (Ephesus)", "monogram_letters": "ΘΡΑΚΗΣ"},
            {"field": "azure", "charge_tincture": "or"},
            "Thracesian Theme (est. early 8th c.) strategos lead seal.",
        ),
        _w0(
            "d_sicily", 695, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "cross", "patron_saint": "Saint Agatha & Saint Lucy", "monogram_letters": "ΣΙΚΕΛ"},
            {"field": "azure", "charge_tincture": "argent"},
            "Byzantine Theme of Sicily (est. c. 695 AD, Syracuse) strategos lead molybdobulla.",
        ),
        _w0(
            "d_chaldia", 840, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "cross", "patron_saint": "Saint Eugenios of Trebizond", "monogram_letters": "ΧΑΛΔΙΑ"},
            {"field": "gules", "charge_tincture": "or"},
            "Theme of Chaldia (est. c. 840 AD) strategos lead molybdobulla.",
        ),
        _w0(
            "d_cibyrrhaeot", 732, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "anchor", "patron_saint": "Saint Nicholas of Myra", "monogram_letters": "ΚΙΒΥΡ"},
            {"field": "azure", "charge_tincture": "or"},
            "Cibyrrhaeot Naval Theme (est. c. 732 AD) admiralty lead molybdobulla.",
        ),
        _w0(
            "d_achaia", 805, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "cross", "patron_saint": "Saint Andrew of Patras", "monogram_letters": "ΠΕΛΟΠ"},
            {"field": "azure", "charge_tincture": "argent"},
            "Theme of the Peloponnesos (est. c. 805 AD) strategos lead molybdobulla invoking St. Andrew of Patras.",
        ),
        _w0(
            "d_aegean_islands", 843, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "ship", "patron_saint": "Saint Nicholas", "monogram_letters": "ΑΙΓΑΙ"},
            {"field": "azure", "charge_tincture": "argent"},
            "Theme of the Aegean Sea (est. c. 843 AD) naval drungarios/strategos lead seal.",
        ),
        _w0(
            "d_bucellaria", 767, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "cross", "patron_saint": "Saint Plato of Ancyra", "monogram_letters": "ΒΟΥΚΕΛ"},
            {"field": "gules", "charge_tincture": "argent"},
            "Bucellarian Theme (est. c. 767 AD) strategos lead molybdobulla.",
        ),
        _w0(
            "d_optimatoi", 775, "byzantine_theme_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "cross", "patron_saint": "Saint Panteleimon of Nicomedia", "monogram_letters": "ΟΠΤΙΜ"},
            {"field": "purpure", "charge_tincture": "argent"},
            "Theme of the Optimatoi (est. mid-8th c.) domestikos lead molybdobulla.",
        ),

        # =====================================================================
        # CATEGORY 2: Papal Rome & Early Byzantine-Rite Adriatic/Italian Sees (6th-9th c.)
        # =====================================================================
        _w0(
            "k_papal_state", 590, "papal_bulla", "papal_bulla",
            "vesica_seal", True,
            {"charge": "keys_st_peter", "patron_saint": "Saint Peter & Saint Paul"},
            {"field": "gules", "charge_tincture": "or"},
            "Papal lead bullae (attested continuously from Pope Gregory I, 590 AD) and Apostolic Keys of Saint Peter.",
        ),
        _w0(
            "c_roma", 590, "papal_bulla", "papal_bulla",
            "bulla_seal", True,
            {"charge": "keys_st_peter", "patron_saint": "Saint Peter & Saint Paul"},
            {"field": "gules", "charge_tincture": "or"},
            "Apostolic See and City of Rome papal lead bulla tradition (6th-9th c.).",
        ),
        _w0(
            "b_vaticano", 590, "papal_bulla", "papal_bulla",
            "civic_badge", True,
            {"charge": "keys_st_peter", "patron_saint": "Saint Peter the Apostle"},
            {"field": "gules", "charge_tincture": "or"},
            "Old Saint Peter's Basilica and Vatican Apostolic shrine (4th-9th c.).",
        ),
        _w0(
            "d_latium", 756, "papal_bulla", "papal_bulla",
            "notitia_scutum", True,
            {"charge": "keys_st_peter", "patron_saint": "Saint Peter & Saint Paul"},
            {"field": "gules", "charge_tincture": "or"},
            "Patrimonium Sancti Petri / Ducatus Romanus (Donation of Pepin, 756 AD).",
        ),
        _w0(
            "d_et_roma", 590, "papal_bulla", "papal_bulla",
            "vesica_seal", True,
            {"charge": "keys_st_peter", "patron_saint": "Saint Peter & Saint Paul"},
            {"field": "gules", "charge_tincture": "or"},
            "Apostolic Metropolitan See of Rome.",
        ),
        _w0(
            "c_ravenna", 584, "adriatic_byzantine_seal", "episcopal_molybdobulla",
            "byzantine_molybdobulla", True,
            {"charge": "cross_patriarchal", "patron_saint": "Saint Apollinaris of Ravenna", "monogram_letters": "ΡΑΒΕΝ"},
            {"field": "azure", "charge_tincture": "or"},
            "Byzantine Exarchate and Archepiscopal lead bullae of Ravenna (6th-8th c.; strictly excludes anachronistic double-headed eagle).",
        ),
        _w0(
            "d_et_ravenna", 584, "adriatic_byzantine_seal", "episcopal_molybdobulla",
            "vesica_seal", True,
            {"charge": "cross_patriarchal", "patron_saint": "Saint Apollinaris of Ravenna"},
            {"field": "azure", "charge_tincture": "or"},
            "Archiepiscopal See of Ravenna (early medieval lead seals of St. Apollinaris).",
        ),
        _w0(
            "c_aquileia", 568, "adriatic_byzantine_seal", "episcopal_molybdobulla",
            "bulla_seal", True,
            {"charge": "alerion", "patron_saint": "Saint Hermagoras & Saint Mark"},
            {"field": "azure", "charge_tincture": "or"},
            "Patriarchate of Aquileia (est. 568 AD) Roman-Adriatic eagle and patriarchal seal tradition.",
        ),
        _w0(
            "d_et_aquileia", 568, "adriatic_byzantine_seal", "episcopal_molybdobulla",
            "vesica_seal", True,
            {"charge": "alerion", "patron_saint": "Saint Hermagoras"},
            {"field": "azure", "charge_tincture": "or"},
            "Patriarchal Metropolitan See of Aquileia (6th-9th c.).",
        ),
        _w0(
            "c_napoli", 661, "adriatic_byzantine_seal", "byzantine_theme_seal",
            "byzantine_molybdobulla", True,
            {"charge": "cross", "patron_saint": "Saint Januarius (San Gennaro)", "monogram_letters": "ΝΕΑΠ"},
            {"field": "gules", "charge_tincture": "or"},
            "Byzantine Duchy of Naples (est. 661 AD) ducal and episcopal lead seals invoking St. Januarius.",
        ),
        _w0(
            "d_et_napoli", 661, "adriatic_byzantine_seal", "episcopal_molybdobulla",
            "vesica_seal", True,
            {"charge": "cross", "patron_saint": "Saint Januarius"},
            {"field": "gules", "charge_tincture": "or"},
            "Early medieval Byzantine-rite See of Naples.",
        ),

        # =====================================================================
        # CATEGORY 3: Pre-867 Non-Seal Anchors — Apostolic & Cathedral Patronage
        # (NEVER tagged commune_seal!)
        # =====================================================================
        _w0(
            "c_venezia", 828, "apostolic_patronage", "apostolic_patronage",
            "bulla_seal", False,
            {"charge": "lion_rampant", "patron_saint": "Saint Mark the Evangelist"},
            {"field": "azure", "charge_tincture": "or"},
            "Translation of Saint Mark's relics to Venice (828 AD); pre-commune apostolic patronage anchor.",
        ),
        _w0(
            "d_venice", 828, "apostolic_patronage", "apostolic_patronage",
            "notitia_scutum", False,
            {"charge": "lion_rampant", "patron_saint": "Saint Mark the Evangelist"},
            {"field": "azure", "charge_tincture": "or"},
            "Doge of Venice patronage of Saint Mark following the 828 AD relic translation.",
        ),
        _w0(
            "c_middlesex", 604, "apostolic_patronage", "apostolic_patronage",
            "bulla_seal", False,
            {"charge": "sword_crossed", "patron_saint": "Saint Paul the Apostle"},
            {"field": "argent", "charge_tincture": "gules"},
            "Foundation of Saint Paul's Cathedral See in London (604 AD); apostolic sword of St. Paul.",
        ),
        _w0(
            "b_london", 604, "apostolic_patronage", "apostolic_patronage",
            "civic_badge", False,
            {"charge": "sword_crossed", "patron_saint": "Saint Paul the Apostle"},
            {"field": "argent", "charge_tincture": "gules"},
            "Saint Paul's episcopal foundation of London (604 AD).",
        ),
        _w0(
            "c_antiocheia", 451, "apostolic_patronage", "apostolic_patronage",
            "bulla_seal", False,
            {"charge": "cross_patriarchal", "patron_saint": "Saint Peter & Saint Ignatius of Antioch"},
            {"field": "azure", "charge_tincture": "or"},
            "Apostolic Patriarchate of Antioch (Pentarchy see, 451 AD).",
        ),
        _w0(
            "d_antioch", 451, "apostolic_patronage", "apostolic_patronage",
            "notitia_scutum", False,
            {"charge": "cross_patriarchal", "patron_saint": "Saint Peter & Saint Ignatius of Antioch"},
            {"field": "azure", "charge_tincture": "or"},
            "Patriarchal metropolitan jurisdiction of Antioch (pre-867 Pentarchy anchor).",
        ),
        _w0(
            "d_et_antioch", 451, "apostolic_patronage", "apostolic_patronage",
            "vesica_seal", False,
            {"charge": "cross_patriarchal", "patron_saint": "Saint Peter & Saint Ignatius of Antioch"},
            {"field": "azure", "charge_tincture": "or"},
            "Apostolic See of Antioch.",
        ),
        _w0(
            "c_alexandria", 451, "apostolic_patronage", "apostolic_patronage",
            "bulla_seal", False,
            {"charge": "lion_rampant", "patron_saint": "Saint Mark the Evangelist"},
            {"field": "azure", "charge_tincture": "or"},
            "Apostolic Patriarchate of Alexandria (founded by Saint Mark; Pentarchy see 451 AD).",
        ),
        _w0(
            "d_alexandria", 451, "apostolic_patronage", "apostolic_patronage",
            "notitia_scutum", False,
            {"charge": "lion_rampant", "patron_saint": "Saint Mark the Evangelist"},
            {"field": "azure", "charge_tincture": "or"},
            "Alexandrian ecclesiastical patronage of Saint Mark.",
        ),
        _w0(
            "d_et_alexandria", 451, "apostolic_patronage", "apostolic_patronage",
            "vesica_seal", False,
            {"charge": "lion_rampant", "patron_saint": "Saint Mark the Evangelist"},
            {"field": "azure", "charge_tincture": "or"},
            "Patriarchal See of Alexandria.",
        ),
        _w0(
            "d_coptic_papacy", 451, "apostolic_patronage", "apostolic_patronage",
            "vesica_seal", False,
            {"charge": "cross_patriarchal", "patron_saint": "Saint Mark the Evangelist"},
            {"field": "gules", "charge_tincture": "or"},
            "Coptic Orthodox Patriarchate of Alexandria (See of Saint Mark, 5th c.).",
        ),
        _w0(
            "c_jerusalem", 451, "apostolic_patronage", "apostolic_patronage",
            "bulla_seal", False,
            {"charge": "cross_patriarchal", "patron_saint": "Holy Sepulchre & Saint James"},
            {"field": "gules", "charge_tincture": "or"},
            "Patriarchate of Jerusalem and Basilica of the Holy Sepulchre (Pentarchy see, 451 AD).",
        ),
        _w0(
            "b_jerusalem", 335, "apostolic_patronage", "apostolic_patronage",
            "civic_badge", False,
            {"charge": "cross_patriarchal", "patron_saint": "Holy Sepulchre"},
            {"field": "gules", "charge_tincture": "or"},
            "Consecration of the Church of the Holy Sepulchre (335 AD).",
        ),
        _w0(
            "d_et_jerusalem", 451, "apostolic_patronage", "apostolic_patronage",
            "vesica_seal", False,
            {"charge": "cross_patriarchal", "patron_saint": "Holy Sepulchre & Saint James"},
            {"field": "gules", "charge_tincture": "or"},
            "Apostolic Patriarchal See of Jerusalem.",
        ),
        _w0(
            "d_apostolic_church", 301, "apostolic_patronage", "apostolic_patronage",
            "vesica_seal", False,
            {"charge": "cross_patriarchal", "patron_saint": "Saint Gregory the Illuminator"},
            {"field": "gules", "charge_tincture": "or"},
            "Armenian Apostolic Catholicosate (301 AD).",
        ),
        _w0(
            "d_patriarchate_in_the_east", 410, "apostolic_patronage", "apostolic_patronage",
            "vesica_seal", False,
            {"charge": "cross_patriarchal", "patron_saint": "Saint Thomas & Saint Addai"},
            {"field": "azure", "charge_tincture": "or"},
            "Church of the East Patriarchate of Seleucia-Ctesiphon (Synod of 410 AD).",
        ),
        _w0(
            "d_asturias", 808, "apostolic_patronage", "apostolic_patronage",
            "notitia_scutum", False,
            {"charge": "cross", "patron_saint": "Cross of the Angels (Cruz de los Ángeles)"},
            {"field": "azure", "charge_tincture": "or"},
            "Cross of the Angels gifted by King Alfonso II of Asturias to Oviedo Cathedral (808 AD).",
        ),
        _w0(
            "c_asturias_de_oviedo", 808, "apostolic_patronage", "apostolic_patronage",
            "bulla_seal", False,
            {"charge": "cross", "patron_saint": "Cross of the Angels"},
            {"field": "azure", "charge_tincture": "or"},
            "Oviedo Cathedral Cross of the Angels (808 AD).",
        ),
        _w0(
            "k_moravia", 863, "apostolic_patronage", "apostolic_patronage",
            "gonfanon", False,
            {"charge": "cross_patriarchal", "patron_saint": "Saints Cyril and Methodius"},
            {"field": "gules", "charge_tincture": "argent"},
            "Byzantine mission of Saints Cyril and Methodius to Great Moravia (863 AD; patriarchal double cross).",
        ),
        _w0(
            "d_moravia", 863, "apostolic_patronage", "apostolic_patronage",
            "notitia_scutum", False,
            {"charge": "cross_patriarchal", "patron_saint": "Saints Cyril and Methodius"},
            {"field": "gules", "charge_tincture": "argent"},
            "Cyrillo-Methodian Great Moravian ecclesiastical heartland (863 AD).",
        ),
        _w0(
            "b_santiago", 820, "apostolic_patronage", "apostolic_patronage",
            "civic_badge", False,
            {"charge": "star_six_pointed", "patron_saint": "Saint James the Great (Campus Stellae)"},
            {"field": "azure", "charge_tincture": "or"},
            "Discovery of the shrine of Saint James at Compostela (c. 820 AD).",
        ),

        # =====================================================================
        # CATEGORY 4: Carolingian Mint Marks & Royal Regalia (Non-Seal Anchors)
        # =====================================================================
        _w0(
            "c_cologne", 840, "carolingian_mint_mark", "mint_die",
            "bulla_seal", False,
            {"charge": "castrum", "patron_saint": "Saint Peter (Sancta Colonia)"},
            {"field": "argent", "charge_tincture": "gules"},
            "Carolingian 'Sancta Colonia' mint monogram and temple-facade denier dies (9th c.; predates 12th-c. municipal seal).",
        ),
        _w0(
            "b_cologne", 840, "carolingian_mint_mark", "mint_die",
            "civic_badge", False,
            {"charge": "castrum", "patron_saint": "Saint Peter (Sancta Colonia)"},
            {"field": "argent", "charge_tincture": "gules"},
            "Carolingian mint and cathedral precinct of Cologne (9th c.).",
        ),
        _w0(
            "c_aachen", 800, "pre867_royal_regalia", "pre867_royal_regalia",
            "bulla_seal", False,
            {"charge": "alerion", "patron_saint": "Saint Mary of the Palatine Chapel"},
            {"field": "or", "charge_tincture": "sable"},
            "Charlemagne's Palatine single-headed bronze eagle atop the Aula Regia at Aachen (800 AD).",
        ),
        _w0(
            "b_aachen", 800, "pre867_royal_regalia", "pre867_royal_regalia",
            "civic_badge", False,
            {"charge": "alerion", "patron_saint": "Saint Mary of Aachen"},
            {"field": "or", "charge_tincture": "sable"},
            "Imperial Palatine Chapel and Palace of Aachen (800 AD).",
        ),
        _w0(
            "c_lombardia", 603, "pre867_royal_regalia", "pre867_royal_regalia",
            "bulla_seal", False,
            {"charge": "crown", "patron_saint": "Saint Ambrose of Milan"},
            {"field": "gules", "charge_tincture": "or"},
            "Iron Crown of Lombardy (Corona Ferrea, 6th-9th c.) and Ambrosian See of Milan.",
        ),
        _w0(
            "d_lombardia", 603, "pre867_royal_regalia", "pre867_royal_regalia",
            "notitia_scutum", False,
            {"charge": "crown", "patron_saint": "Saint Ambrose of Milan"},
            {"field": "gules", "charge_tincture": "or"},
            "Iron Crown of Lombardy regalia anchor (6th-9th c.).",
        ),
        _w0(
            "d_et_milano", 397, "apostolic_patronage", "apostolic_patronage",
            "vesica_seal", False,
            {"charge": "crown", "patron_saint": "Saint Ambrose of Milan"},
            {"field": "gules", "charge_tincture": "or"},
            "Ambrosian Metropolitan See of Milan (4th-9th c.).",
        ),
        _w0(
            "k_italy", 774, "pre867_royal_regalia", "pre867_royal_regalia",
            "gonfanon", False,
            {"charge": "crown", "patron_saint": "Corona Ferrea"},
            {"field": "gules", "charge_tincture": "or"},
            "Regnum Italiae coronation with the Iron Crown of Lombardy (Charlemagne 774 AD).",
        ),

        # =====================================================================
        # CATEGORY 5: Pre-867 War Standards & Notitia Dignitatum Shields
        # =====================================================================
        _w0(
            "d_somerset", 752, "pre867_war_banner", "pre867_war_banner",
            "notitia_scutum", False,
            {"charge": "dragon", "patron_saint": "Golden Dragon of Wessex"},
            {"field": "gules", "charge_tincture": "or"},
            "Golden Dragon standard of Wessex attested at the Battle of Burford (752 AD).",
        ),
        _w0(
            "c_wiltshire", 752, "pre867_war_banner", "pre867_war_banner",
            "bulla_seal", False,
            {"charge": "dragon", "patron_saint": "Golden Dragon of Wessex"},
            {"field": "gules", "charge_tincture": "or"},
            "Wessex royal heartland Golden Dragon war standard (752 AD).",
        ),
        _w0(
            "d_currezia", 400, "notitia_shield", "notitia_shield",
            "notitia_scutum", False,
            {"charge": "sun_radiant", "notitia_unit": "Dux Raetiae (Notitia Dignitatum Occ. XXXV)"},
            {"field": "azure", "charge_tincture": "or"},
            "Late-Roman Dux Raetiae shield pattern from the Notitia Dignitatum (c. 400 AD).",
        ),
        _w0(
            "d_friuli", 400, "notitia_shield", "notitia_shield",
            "notitia_scutum", False,
            {"charge": "castrum", "notitia_unit": "Claustra Alpium Iuliarum (Notitia Dignitatum Occ. XXIV)"},
            {"field": "gules", "charge_tincture": "argent"},
            "Late-Roman Alpine barrier command (Claustra Alpium Iuliarum, Notitia Dignitatum c. 400 AD).",
        ),
        _w0(
            "d_palestine", 400, "notitia_shield", "notitia_shield",
            "notitia_scutum", False,
            {"charge": "star_six_pointed", "notitia_unit": "Dux Palaestinae (Notitia Dignitatum Or. XXXIV)"},
            {"field": "gules", "charge_tincture": "or"},
            "Late-Roman Dux Palaestinae limes command shield pattern (Notitia Dignitatum c. 400 AD).",
        ),
    ]
    return dict(entries)


def sino_seal_rank(tier: str) -> str:
    if tier in ("hegemony", "empire"):
        return "bao_imperial"
    if tier in ("kingdom", "duchy"):
        return "yin_kingdom_duchy"
    if tier == "county":
        return "yin_county"
    return "zhuji_barony"


def main() -> None:
    t0 = time.time()
    log("Stage 1: Building vetted Wave 0 pre-867 symbol registry ...")

    stage0 = json.loads((DATA_DIR / "symbol_stage0_index.json").read_text(encoding="utf-8"))["titles"]
    b_res = json.loads((DATA_DIR / "barony_resolutions_v2.json").read_text(encoding="utf-8"))["baronies"]

    wave0 = build_curated_wave0()

    # Validate curated keys exist in stage0
    for k in list(wave0.keys()):
        if k not in stage0:
            raise KeyError(f"Curated Wave 0 title {k} not found in symbol_stage0_index.json!")

    # Add Tang / Silla / Balhae / Nara-Heian Pre-867 Sinosphere Bronze Office Chops (7th-9th c.)
    sino_added = 0
    for tkey, trec in sorted(stage0.items()):
        if tkey in wave0:
            continue
        if not trec.get("is_procedure1_sinosphere"):
            continue
        if trec.get("historical_sphere_867") not in ("sinosphere", "japanese"):
            continue

        tier = trec["tier"]
        if tier == "barony":
            # Exclude unoccupied reserves and post-867 Sinosphere foundations from Wave 0
            if trec.get("is_provisional_reserve"):
                continue
            b_track = (b_res.get(tkey) or {}).get("pipeline_track", "")
            if b_track not in PRE867_SINO_BARONY_TRACKS:
                continue

        is_jp = (trec.get("civilizational_sphere") == "japanese" or trec.get("historical_sphere_867") == "japanese")
        att_year = 701 if is_jp else 618
        basis = (
            "Taihō Code (701 AD) / Nara–early Heian provincial bronze office seal (Kokushi-in / Gun-in) in relief vermilion script."
            if is_jp
            else "Tang–Silla–Balhae (7th–9th c.) bronze relief (zhūwén) bureaucratic office chop."
        )
        rank_code = sino_seal_rank(tier)
        hanzi = trec.get("hanzi") or trec.get("name_origin") or tkey

        wave0[tkey] = {
            "title_key": tkey,
            "attestation_year": att_year,
            "source_class": "sinosphere_pre867_office_chop",
            "artifact_type": "office_chop",
            "medium": "sinosphere_chop",
            "is_active_pre867_seal": True,
            "is_immutable_anchor": True,
            "motif": {
                "charge": "none",
                "seal_rank": rank_code,
                "hanzi": hanzi,
            },
            "attested_colors": {"field": "argent", "charge_tincture": "vermilion"},
            "historical_basis": basis,
        }
        sino_added += 1

    # Hard purity invariants
    for k, rec in wave0.items():
        assert k not in PURGED_LEGACY_ANACHRONISMS, f"Purged legacy anachronism leaked into Wave 0: {k}"
        assert rec["attestation_year"] < 867, f"Post-867 attestation year in Wave 0: {k} ({rec['attestation_year']})"
        assert rec["artifact_type"] != "commune_seal", f"Illegal pre-867 commune_seal in Wave 0: {k}"
        assert rec["motif"].get("charge") != "eagle_double", f"Anachronistic double-headed eagle in Wave 0: {k}"

    src_counts = Counter(v["source_class"] for v in wave0.values())
    active_seal_count = sum(1 for v in wave0.values() if v["is_active_pre867_seal"])
    non_seal_count = len(wave0) - active_seal_count

    payload = {
        "metadata": {
            "schema_version": "2.0.0",
            "max_attestation_year": 866,
            "total_wave0_anchors": len(wave0),
            "active_pre867_local_seals": active_seal_count,
            "non_seal_pre867_anchors": non_seal_count,
            "sinosphere_pre867_chops": sino_added,
            "source_class_counts": dict(sorted(src_counts.items())),
            "purged_legacy_anachronisms_verified_absent": sorted(PURGED_LEGACY_ANACHRONISMS),
        },
        "symbols": dict(sorted(wave0.items())),
    }

    out_path = DATA_DIR / "pre867_vetted_symbols.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    mb = out_path.stat().st_size / (1024 * 1024)
    log(f"Wrote {out_path} ({mb:.2f} MB) in {time.time() - t0:.2f}s.")
    log(f"  Total Wave 0 anchors: {len(wave0)} (active seals: {active_seal_count}, non-seal anchors: {non_seal_count})")
    log(f"  By source class: {dict(sorted(src_counts.items()))}")


if __name__ == "__main__":
    main()

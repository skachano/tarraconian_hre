#!/usr/bin/env python3
"""
scripts/supra_barony_orthography.py

Shared Tarraconian Chancellery orthographic & choronym adaptation helper for
Track_C_Choronym / Track_C_Sino (counties) and Track_D_Choronym / Track_D_Sino
(duchies). Prevents unadapted English/Latin/Pinyin spellings (-ia, Y-initial,
ph/th/gh, hard c, Pinyin c/ch/sh/zh/q/x/j) from leaking into v2 outputs.
"""

import re

ROMANCE_FAMILIES = {
    "occitano_catalan",
    "gallo_romance",
    "ibero_romance",
    "italo_romance",
    "eastern_romance",
    "latin_classical",
}

CANONICAL_SUPRA_CHORONYMS = {
    # Baltic / Slavic / Finnic
    "Jotwingen": "Jotwingen",
    "Yatvyagi": "Jotwingen",
    "Natangia": "Natangen",
    "Scalovia": "Schalowen",
    "Semigallia": "Semgallen",
    "Talava": "Talawa",
    "Vanemane": "Wanema",
    "Vidzeme": "Widseme",
    "Vod": "Wôden",
    # Greek / Byzantine / Anatolian / Caucasian
    "Apulia": "Apûljen",
    "Aetolia": "Etôljen",
    "Achaia": "Achâja",
    "Attica": "Attika",
    "Boeotia": "Böôzjen",
    "Euboea": "Euböa",
    "Ionia": "Iônjen",
    "Laconia": "Lakônjen",
    "Messenia": "Messênjen",
    "Thessalia": "Tessâljen",
    "Thessaliotis": "Tessaliôtis",
    "Chalkidike": "Chalkidîke",
    "Bithynia": "Bitînjen",
    "Cappadocia": "Kappadôzjen",
    "Caria": "Kârjen",
    "Cilicia": "Zilîzjen",
    "Galatia": "Galâtjen",
    "Isauria": "Isaurjen",
    "Lycaonia": "Likaônjen",
    "Lycia": "Lîzjen",
    "Lydia": "Lîdjen",
    "Mysia": "Mîsjen",
    "Pamphylia": "Pamfîljen",
    "Phrygia": "Frîgjen",
    "Pisidia": "Pisîdjen",
    "Azysia": "Asîsjen",
    "Honorias": "Honôrjas",
    "Pacatiana": "Pakatiâna",
    "Helenopontus": "Hêlenopont",
    "Abkhazia": "Abchâsjen",
    "Alania": "Alânjen",
    "Bucellaria": "Bukellârjen",
    "Chaldia": "Chaldêa",
    "Ciscaucasia": "Ziskaukâsjen",
    "Taurica": "Taurika",
    "Euphrates": "Eufrât",
    "Mesopotamia": "Mesopotâmjen",
    "Kleinskythjen": "Kleinskîtjen",
    # Steppe / Volga / Siberia / Iran / India / Africa
    "Khazaria": "Chasârjen",
    "Levedia": "Lewêdjen",
    "Mordvinia": "Mordwînjen",
    "Bashkiria": "Baschkîrjen",
    "Udmurtia": "Udmurtjen",
    "Vogulia": "Wogûljen",
    "Dauria": "Daûrjen",
    "Ferghana": "Fergâna",
    "Kasmira": "Kaschmîr",
    "Badghis": "Badgîs",
    "Khorezm": "Chwâresem",
    "Khuzestan": "Chûsestân",
    "Makuria": "Makûrjen",
    "Nobatia": "Nobâtjen",
    "Alodia": "Alôdjen",
    "Tripolitania": "Tripolitânjen",
    "Canarias": "Kanârjen",
    "Atholl": "Atôl",
    "Caithness": "Kêtnes",
    "Buchan": "Buchan",
    "Deheubarth": "Deheubart",
    "Chuna Valley": "Tschunadal",
    "Selenga Valley": "Selengadal",
    "Uda Valley": "Udadâl",
    "Baraba Steppe": "Barabasteppe",
    "Kulyndy Steppe": "Kulundasteppe",
    "Vasyugan Mire": "Wasjuganmôr",
    "Ubsunur Hollow": "Ubsunûrbecken",
    "Tobol Ishim": "Tôbolischîm",
    "Chera": "Tschêra",
    "Chola": "Tschôla",
    "Khasa": "Kasa",
    "Khovd": "Chowt",
    "Khovsgol": "Chöwsgöl",
    "Sikhote": "Sichôte",
    "Acampsis": "Akampsis",
    "Cagayan": "Kagajân",
    "Calagan": "Kalagân",
    "Ilocos": "Ilôkos",
    "Chakla": "Tschakla",
    "Diyarrabia": "Dijarrabîa",
    "Diyarbakr": "Dijarbakr",
    "Diyarmudar": "Dijarmudar",
}


def adapt_supra_barony_orthography(text: str, *, is_sino: bool = False, trans_family: str = "") -> str:
    """Apply Tarraconian Chancellery choronym/Sinosphere orthographic rules before Stage 5."""
    s = (text or "").strip()
    if not s:
        return s

    if s in CANONICAL_SUPRA_CHORONYMS:
        return CANONICAL_SUPRA_CHORONYMS[s]

    if is_sino:
        # Sinosphere Pinyin / Hepburn / RR -> Tarraconian orthography
        # Run ch -> tsch first with negative lookbehind so it never touches sch/dsch/tsch
        s = re.sub(r"Ch", "Tsch", s)
        s = re.sub(r"(?<![sStTdD])ch", "tsch", s)
        s = re.sub(r"Zh", "Dsch", s)
        s = re.sub(r"zh", "dsch", s)
        s = re.sub(r"Sh", "Sch", s)
        s = re.sub(r"(?<![sStTdD])sh", "sch", s)
        s = re.sub(r"Qu", "Tschü", s)
        s = re.sub(r"qu", "tschü", s)
        s = re.sub(r"Q([aeiou])", r"Tsch\1", s)
        s = re.sub(r"q([aeiou])", r"tsch\1", s)
        s = re.sub(r"X([aeiou])", r"Sch\1", s)
        s = re.sub(r"x([aeiou])", r"sch\1", s)
        s = re.sub(r"(?<![dD])J([aeiou])", r"Dsch\1", s)
        s = re.sub(r"(?<![dD])j([aeiou])", r"dsch\1", s)
        # Pinyin c- before vowel -> z- (avoiding tsch/sch)
        s = re.sub(r"^C([aeiou])", r"Z\1", s)
        s = re.sub(r"(?<![tsTS])c([aeiou])", r"z\1", s)
        # Initial Y- before vowel -> J-
        s = re.sub(r"^Y([aeiouâêîôûöü])", r"J\1", s)
        return s

    # Non-Sinosphere choronym adaptation
    # 1. English geographic nouns inside multi-word stems
    s = re.sub(r"\s+Valley$", "dal", s)
    s = re.sub(r"\s+Steppe$", "steppe", s)
    s = re.sub(r"\s+Mire$", "môr", s)
    s = re.sub(r"\s+Hollow$", "becken", s)

    # 2. Latin/Greek/Slavic -ia -> -jen (for stems >= 5 chars, excluding short/Romance exceptions)
    if re.search(r"[bcdfghklmnpqrstvwxz]ia$", s, re.I) and len(s) >= 5:
        s = re.sub(r"ia$", "jen", s)

    # 3. Classical ph -> f, th -> t, gh -> g (outside Germanic)
    s = re.sub(r"Ph", "F", s)
    s = re.sub(r"ph", "f", s)
    s = re.sub(r"Th", "T", s)
    s = re.sub(r"th", "t", s)
    s = re.sub(r"Gh", "G", s)
    s = re.sub(r"gh", "g", s)

    # 4. Initial Y- before vowel -> J-
    s = re.sub(r"^Y([aeiouâêîôûöü])", r"J\1", s)

    # 5. English sh -> sch, hard c before a/o/u -> k (outside Romance)
    s = re.sub(r"Sh", "Sch", s)
    s = re.sub(r"(?<![sS])sh", "sch", s)
    if trans_family not in ROMANCE_FAMILIES:
        s = re.sub(r"^C([aouâôû])", r"K\1", s)
        s = re.sub(r"(?<![sStT])c([aouâôû])", r"k\1", s)
        # English/Indic ch- before vowel -> tsch- (avoiding sch-/ch- in Germanic/Greek)
        if trans_family not in ("high_german", "low_german_dutch", "tarraconian_imperial", "hellenic", "iranian"):
            s = re.sub(r"^Ch([aeiou])", r"Tsch\1", s)

    return s

#!/usr/bin/env python3
"""
symbol_blazon_utils.py
----------------------
Shared heraldic blazon, era-grammar, tincture-contrast, and legend formatting
helpers used by Stage 3 (tinctures/media) and Stage 4 (disambiguation).
"""

from __future__ import annotations

from typing import Any

METALS = {"or", "argent"}
COLORS = {"gules", "sable", "azure", "vert", "purpure"}

# Animate charges forbidden under tenet_aniconism / iconoclasm / Islamic medallions
ANIMATE_CHARGES = {
    "eagle_double", "alerion", "lion_rampant", "dragon", "stag_attired",
    "bear_rampant", "horse_courant", "wolf_statant", "fish_twin",
    "falcon_perched", "escallop", "stag_attire",
    # v2.1 regional & liturgical fauna
    "agnus_dei", "boar_passant", "bull_passant", "ram_statant",
    "swan_naiant", "raven_close", "lions_affronted",
}

# Explicitly Christian confessional charges barred from non-Christian titles (outside Wave 0)
CHRISTIAN_CONFESSIONAL_CHARGES = {
    "cross", "cross_patriarchal", "cross_jerusalem", "cross_byzantine",
    "keys_st_peter", "crozier", "chalice", "pilgrim_scrip", "escallop",
    "mitre_episcopal", "agnus_dei",
}

# Patterns strictly legal in pre-heraldic (867-1052 / pre-High Medieval) eras
PRE_HERALDIC_PATTERNS = {"solid", "per_pale", "per_fess"}

# Late / High Medieval heraldic ordinaries prohibited before culture_era_high_medieval
LATE_HERALDIC_PATTERNS = {
    "bordure", "chief", "bend", "bend_sinister", "fess", "pale", "chevron",
    "quarterly", "per_saltire", "per_bend", "per_bend_sinister", "chequy",
    "barry", "pales", "pales_undy", "cross", "saltire",
}

TINCTURES: dict[str, dict[str, str]] = {
    "or": {"tarr": "Golt", "tarrAdj": "gülden", "en": "Or"},
    "argent": {"tarr": "Silber", "tarrAdj": "silbern", "en": "Argent"},
    "gules": {"tarr": "Keiser-Rôt", "tarrAdj": "rôt", "en": "Gules"},
    "sable": {"tarr": "Swartz", "tarrAdj": "swartz", "en": "Sable"},
    "azure": {"tarr": "Lâsûr", "tarrAdj": "blou", "en": "Azure"},
    "vert": {"tarr": "Grûne", "tarrAdj": "grûne", "en": "Vert"},
    "purpure": {"tarr": "Purper", "tarrAdj": "purpern", "en": "Purpure"},
    "vermilion": {"tarr": "Zinôber-Rôt", "tarrAdj": "zinôber-rôt", "en": "Vermilion"},
}

ORDINARY_BLAZONS: dict[str, dict[str, str]] = {
    "solid": {"tarr": "Einfach", "en": "Solid"},
    "per_pale": {"tarr": "Gespalten", "en": "Party per pale"},
    "per_fess": {"tarr": "Geteilt", "en": "Party per fess"},
    "per_bend": {"tarr": "Schräggeteilt", "en": "Party per bend"},
    "per_bend_sinister": {"tarr": "Links-schräggeteilt", "en": "Party per bend sinister"},
    "quarterly": {"tarr": "Geviert", "en": "Quarterly"},
    "per_saltire": {"tarr": "Schräggeviert", "en": "Party per saltire"},
    "fess": {"tarr": "Balken", "en": "a fess"},
    "pale": {"tarr": "Pfahl", "en": "a pale"},
    "bend": {"tarr": "Schrägbalken", "en": "a bend"},
    "bend_sinister": {"tarr": "Schräglinksbalken", "en": "a bend sinister"},
    "chevron": {"tarr": "Sparren", "en": "a chevron"},
    "cross": {"tarr": "Krütz", "en": "a cross"},
    "saltire": {"tarr": "Andreaskrütz", "en": "a saltire"},
    "chief": {"tarr": "Schildhaupt", "en": "a chief"},
    "bordure": {"tarr": "Bordüre", "en": "a bordure"},
    "barry": {"tarr": "Gestreift", "en": "Barry"},
    "chequy": {"tarr": "Geschacht", "en": "Chequy"},
    "pales": {"tarr": "Gepfählt", "en": "Paly"},
    "pales_undy": {"tarr": "Wellengepfählt", "en": "Paly undy"},
}

DIVISION_PATTERNS = {
    "per_pale", "per_fess", "per_bend", "per_bend_sinister",
    "quarterly", "per_saltire", "barry", "chequy", "pales", "pales_undy",
}

CHARGE_BLAZONS: dict[str, dict[str, str]] = {
    "none": {"tarrNoun": "", "tarrPlural": "", "enNoun": "plain", "enPlural": "plain", "enArticle": ""},
    "eagle_double": {"tarrNoun": "doppelter Adler", "tarrPlural": "doppelte Adlere", "enNoun": "double-headed eagle", "enPlural": "double-headed eagles", "enArticle": "a"},
    "alerion": {"tarrNoun": "Alerion", "tarrPlural": "Alerione", "enNoun": "alerion", "enPlural": "alerions", "enArticle": "an"},
    "castrum": {"tarrNoun": "Burch mit drîn Türmen", "tarrPlural": "Bürge mit drîn Türmen", "enNoun": "triple-towered castrum", "enPlural": "triple-towered castra", "enArticle": "a"},
    "roman_gate": {"tarrNoun": "römisches Stat-Tôr", "tarrPlural": "römische Stat-Tôre", "enNoun": "Roman city gate", "enPlural": "Roman city gates", "enArticle": "a"},
    "mount_triple": {"tarrNoun": "Dreiberch", "tarrPlural": "Dreiberge", "enNoun": "triple mount", "enPlural": "triple mounts", "enArticle": "a"},
    "bridge": {"tarrNoun": "steinene Brücke", "tarrPlural": "steinene Brücken", "enNoun": "stone bridge", "enPlural": "stone bridges", "enArticle": "a"},
    "waves": {"tarrNoun": "Meereswâgen", "tarrPlural": "Meereswâgen", "enNoun": "waves in base", "enPlural": "waves in base", "enArticle": ""},
    "bell": {"tarrNoun": "Glocke", "tarrPlural": "Glocken", "enNoun": "bell", "enPlural": "bells", "enArticle": "a"},
    "keys_st_peter": {"tarrNoun": "Slüttele van Zant Peter", "tarrPlural": "Slüttele van Zant Peter", "enNoun": "keys of St. Peter in saltire", "enPlural": "keys of St. Peter in saltire", "enArticle": "the"},
    "crozier": {"tarrNoun": "Bischofsstap", "tarrPlural": "Bischofsstäbe", "enNoun": "crozier", "enPlural": "croziers", "enArticle": "a"},
    "cross_patriarchal": {"tarrNoun": "Patriarchenkrütz", "tarrPlural": "Patriarchenkrütze", "enNoun": "patriarchal cross", "enPlural": "patriarchal crosses", "enArticle": "a"},
    "cross_byzantine": {"tarrNoun": "bîsantinisch Krütz belegt mit vîr Füristeinen", "tarrPlural": "bîsantinische Krütze", "enNoun": "cross between four firesteels", "enPlural": "crosses between four firesteels", "enArticle": "a"},
    "tree_chestnut": {"tarrNoun": "Kestenboum", "tarrPlural": "Kestenböume", "enNoun": "chestnut tree", "enPlural": "chestnut trees", "enArticle": "a"},
    "lion_rampant": {"tarrNoun": "klimmender Lôwe", "tarrPlural": "klimmende Lôwen", "enNoun": "lion rampant", "enPlural": "lions rampant", "enArticle": "a"},
    "ship": {"tarrNoun": "Kogge", "tarrPlural": "Koggen", "enNoun": "lymphad under sail", "enPlural": "lymphads under sail", "enArticle": "a"},
    "crown": {"tarrNoun": "Keiserkrône", "tarrPlural": "Keiserkrônen", "enNoun": "imperial crown", "enPlural": "imperial crowns", "enArticle": "an"},
    "dragon": {"tarrNoun": "Drache", "tarrPlural": "Drachen", "enNoun": "dragon", "enPlural": "dragons", "enArticle": "a"},
    "sword_crossed": {"tarrNoun": "gekrütztes Swert", "tarrPlural": "gekrützte Swerter", "enNoun": "swords in saltire", "enPlural": "swords in saltire", "enArticle": ""},
    "battleaxe": {"tarrNoun": "Strîtbîle", "tarrPlural": "Strîtbîlen", "enNoun": "battleaxe", "enPlural": "battleaxes", "enArticle": "a"},
    "spear": {"tarrNoun": "Spêr", "tarrPlural": "Spêre", "enNoun": "spear with pennon", "enPlural": "spears with pennons", "enArticle": "a"},
    "bow_and_arrow": {"tarrNoun": "Boge mit Pfiil", "tarrPlural": "Bogen mit Pfiilen", "enNoun": "bow and arrow", "enPlural": "bows and arrows", "enArticle": "a"},
    "shield_escutcheon": {"tarrNoun": "Schiltelîn", "tarrPlural": "Schiltelîne", "enNoun": "inescutcheon", "enPlural": "inescutcheons", "enArticle": "an"},
    "stag_attired": {"tarrNoun": "stehender Hirz", "tarrPlural": "stehende Hirze", "enNoun": "stag attired", "enPlural": "stags attired", "enArticle": "a"},
    "bear_rampant": {"tarrNoun": "klimmender Bêr", "tarrPlural": "klimmende Bêren", "enNoun": "bear rampant", "enPlural": "bears rampant", "enArticle": "a"},
    "horse_courant": {"tarrNoun": "lopendes Ros", "tarrPlural": "lopende Rosse", "enNoun": "horse courant", "enPlural": "horses courant", "enArticle": "a"},
    "wolf_statant": {"tarrNoun": "stehender Wolf", "tarrPlural": "stehende Wolfe", "enNoun": "wolf statant", "enPlural": "wolves statant", "enArticle": "a"},
    "fish_twin": {"tarrNoun": "zwên aufsteigende Vische", "tarrPlural": "Vische", "enNoun": "two fish haurient", "enPlural": "fish haurient", "enArticle": ""},
    "falcon_perched": {"tarrNoun": "sitzender Valke", "tarrPlural": "sitzende Valken", "enNoun": "falcon perched", "enPlural": "falcons perched", "enArticle": "a"},
    "rose_seeded": {"tarrNoun": "gekernde Rôse", "tarrPlural": "gekernde Rôsen", "enNoun": "heraldic rose", "enPlural": "heraldic roses", "enArticle": "a"},
    "fleur_de_lis": {"tarrNoun": "Lilje", "tarrPlural": "Liljen", "enNoun": "fleur-de-lis", "enPlural": "fleurs-de-lis", "enArticle": "a"},
    "wheatsheaf_garb": {"tarrNoun": "Kornbouche", "tarrPlural": "Kornbouchen", "enNoun": "wheat garb", "enPlural": "wheat garbs", "enArticle": "a"},
    "oak_branch": {"tarrNoun": "Eikentwîch mit Eicheln", "tarrPlural": "Eikentwîge", "enNoun": "oak branch with acorns", "enPlural": "oak branches", "enArticle": "an"},
    "grape_cluster": {"tarrNoun": "Wîntrûbe mit Blat", "tarrPlural": "Wîntrûben", "enNoun": "cluster of grapes", "enPlural": "clusters of grapes", "enArticle": "a"},
    "sun_radiant": {"tarrNoun": "strâlende Sunne", "tarrPlural": "strâlende Sunnen", "enNoun": "sun radiant", "enPlural": "suns radiant", "enArticle": "a"},
    "star_six_pointed": {"tarrNoun": "sechsspitziger Stern", "tarrPlural": "sechsspitzige Sterne", "enNoun": "six-pointed mullet", "enPlural": "six-pointed mullets", "enArticle": "a"},
    "crescent_moon": {"tarrNoun": "Mânschîn", "tarrPlural": "Mânschîne", "enNoun": "crescent moon", "enPlural": "crescent moons", "enArticle": "a"},
    "wheel_spoked": {"tarrNoun": "speichertes Rad", "tarrPlural": "speicherte Reder", "enNoun": "spoked wheel", "enPlural": "spoked wheels", "enArticle": "a"},
    "anchor": {"tarrNoun": "Anker", "tarrPlural": "Ankere", "enNoun": "anchor", "enPlural": "anchors", "enArticle": "an"},
    "column_roman": {"tarrNoun": "rômische Sûle", "tarrPlural": "rômische Sûlen", "enNoun": "Roman column", "enPlural": "Roman columns", "enArticle": "a"},
    "cross": {"tarrNoun": "Krütz", "tarrPlural": "Krütze", "enNoun": "cross couped", "enPlural": "crosses couped", "enArticle": "a"},
    "fess": {"tarrNoun": "Balke", "tarrPlural": "Balken", "enNoun": "fess couped", "enPlural": "fesses couped", "enArticle": "a"},
    "pale": {"tarrNoun": "Pfâl", "tarrPlural": "Pfâle", "enNoun": "pale couped", "enPlural": "pales couped", "enArticle": "a"},
    "bend": {"tarrNoun": "Schrägbalke", "tarrPlural": "Schrägbalken", "enNoun": "bend couped", "enPlural": "bends couped", "enArticle": "a"},
    "chevron": {"tarrNoun": "Sparre", "tarrPlural": "Sparren", "enNoun": "chevron couped", "enPlural": "chevrons couped", "enArticle": "a"},
    "bordure": {"tarrNoun": "Schiltbort", "tarrPlural": "Schiltborde", "enNoun": "escutcheon orle", "enPlural": "escutcheon orles", "enArticle": "an"},
    "escallop": {"tarrNoun": "Pilger-Musschel van Zant Jâcop", "tarrPlural": "Pilger-Musscheln", "enNoun": "escallop shell", "enPlural": "escallops", "enArticle": "an"},
    "cross_jerusalem": {"tarrNoun": "Jerusalemskrütz belegt mit vîr Krützelînen", "tarrPlural": "Jerusalemskrütze", "enNoun": "Jerusalem cross potent cantoned with four crosslets", "enPlural": "Jerusalem crosses", "enArticle": "a"},
    "catherine_wheel": {"tarrNoun": "Katherînen-Rad mit Klingen", "tarrPlural": "Katherînen-Reder", "enNoun": "Catherine wheel", "enPlural": "Catherine wheels", "enArticle": "a"},
    "pilgrim_scrip": {"tarrNoun": "Pilgertasche mit Quasten", "tarrPlural": "Pilgertaschen", "enNoun": "pilgrim scrip", "enPlural": "pilgrim scrips", "enArticle": "a"},
    "holy_lance": {"tarrNoun": "Heilige Lanze mit Krütz-Bande", "tarrPlural": "Heilige Lanzen", "enNoun": "Holy Lance of Longinus", "enPlural": "Holy Lances", "enArticle": "the"},
    "crown_imperial": {"tarrNoun": "rômische Keiserkrône mit Bügel und Krütz", "tarrPlural": "Keiserkrônen", "enNoun": "Imperial Crown of Rome", "enPlural": "Imperial Crowns", "enArticle": "the"},
    "crown_kamelaukion": {"tarrNoun": "bîsantinische Kamelaukion-Krône mit Perlensnüren", "tarrPlural": "Kamelaukion-Krônen", "enNoun": "kamelaukion dome crown with pendilia", "enPlural": "kamelaukion crowns", "enArticle": "a"},
    "seal_chop": {"tarrNoun": "keiserliches Insigel-Guóxī", "tarrPlural": "Insigel-Guóxī", "enNoun": "imperial seal chop", "enPlural": "imperial seal chops", "enArticle": "an"},
    "paiza_tablet": {"tarrNoun": "Gerege-Kommando-Tavel", "tarrPlural": "Gerege-Kommando-Taveln", "enNoun": "paiza tablet of command", "enPlural": "paiza tablets", "enArticle": "a"},
    "war_hammer": {"tarrNoun": "Strîthamer van Châtenois", "tarrPlural": "Strîthameren", "enNoun": "chivalric war hammer", "enPlural": "war hammers", "enArticle": "a"},
    "flanged_mace": {"tarrNoun": "Flügelflegel-Masse", "tarrPlural": "Flügelflegel-Massen", "enNoun": "flanged war mace", "enPlural": "flanged war maces", "enArticle": "a"},
    "chalice": {"tarrNoun": "deckelter Kelch", "tarrPlural": "deckelte Kelche", "enNoun": "covered chalice", "enPlural": "covered chalices", "enArticle": "a"},
    "stag_attire": {"tarrNoun": "Hirzstange", "tarrPlural": "Hirzstangen", "enNoun": "stag's attire", "enPlural": "stags' attires", "enArticle": "a"},
    # v2.1 Civic, Judicial & Ecclesiastical Charges
    "scales_justice": {"tarrNoun": "Richt-Wâge", "tarrPlural": "Richt-Wâgen", "enNoun": "pair of scales", "enPlural": "pairs of scales", "enArticle": "a"},
    "keys_crossed": {"tarrNoun": "gekrützte Slüttele", "tarrPlural": "gekrützte Slüttele", "enNoun": "two keys in saltire", "enPlural": "keys in saltire", "enArticle": ""},
    "key_single": {"tarrNoun": "Slüttel", "tarrPlural": "Slüttele", "enNoun": "key", "enPlural": "keys", "enArticle": "a"},
    "codex_open": {"tarrNoun": "offenes Recht-Buoch", "tarrPlural": "offene Recht-Büecher", "enNoun": "open codex", "enPlural": "open codices", "enArticle": "an"},
    "mitre_episcopal": {"tarrNoun": "Bischofs-Mîtzel", "tarrPlural": "Bischofs-Mîtzeln", "enNoun": "bishop's mitre", "enPlural": "bishop's mitres", "enArticle": "a"},
    "agnus_dei": {"tarrNoun": "Gotz-Lam mit Fâne", "tarrPlural": "Gotz-Lämber", "enNoun": "Paschal Lamb", "enPlural": "Paschal Lambs", "enArticle": "a"},
    # v2.1 Infrastructure, Maritime & Economic Charges
    "aqueduct_roman": {"tarrNoun": "rômische Wasserleite", "tarrPlural": "rômische Wasserleiten", "enNoun": "Roman aqueduct", "enPlural": "Roman aqueducts", "enArticle": "a"},
    "bridge_towered": {"tarrNoun": "betürmte Brücke", "tarrPlural": "betürmte Brücken", "enNoun": "towered bridge", "enPlural": "towered bridges", "enArticle": "a"},
    "galley_oared": {"tarrNoun": "rômische Rûder-Galeide", "tarrPlural": "Rûder-Galeiden", "enNoun": "oared galley", "enPlural": "oared galleys", "enArticle": "an"},
    "pick_and_hammer": {"tarrNoun": "Berch-Hammer und Spitzhake", "tarrPlural": "Berch-Hameren", "enNoun": "miner's pick and hammer in saltire", "enPlural": "picks and hammers", "enArticle": "a"},
    "salt_pan": {"tarrNoun": "Saltz-Pfanne mit Kristallen", "tarrPlural": "Saltz-Pfannen", "enNoun": "salt-pan with crystals", "enPlural": "salt-pans", "enArticle": "a"},
    "olive_branch": {"tarrNoun": "Öl-Twîch", "tarrPlural": "Öl-Twîge", "enNoun": "olive branch", "enPlural": "olive branches", "enArticle": "an"},
    "pomegranate": {"tarrNoun": "Granât-Apfel", "tarrPlural": "Granât-Äpfele", "enNoun": "pomegranate slipped", "enPlural": "pomegranates", "enArticle": "a"},
    "amphora": {"tarrNoun": "Wîn-Amphôre", "tarrPlural": "Wîn-Amphôren", "enNoun": "Roman amphora", "enPlural": "Roman amphorae", "enArticle": "a"},
    # v2.1 Regional Fauna Charges
    "boar_passant": {"tarrNoun": "schreitender Eber", "tarrPlural": "schreitende Ebere", "enNoun": "boar passant", "enPlural": "boars passant", "enArticle": "a"},
    "bull_passant": {"tarrNoun": "schreitender Stîr", "tarrPlural": "schreitende Stîre", "enNoun": "bull passant", "enPlural": "bulls passant", "enArticle": "a"},
    "ram_statant": {"tarrNoun": "stehender Widder", "tarrPlural": "stehende Widdere", "enNoun": "ram statant", "enPlural": "rams statant", "enArticle": "a"},
    "swan_naiant": {"tarrNoun": "swimmender Swân", "tarrPlural": "swimmende Swâne", "enNoun": "swan naiant", "enPlural": "swans naiant", "enArticle": "a"},
    "raven_close": {"tarrNoun": "stehender Rabe", "tarrPlural": "stehende Raben", "enNoun": "raven close", "enPlural": "ravens close", "enArticle": "a"},
    "lions_affronted": {"tarrNoun": "zwên gegenstehende Lôwen", "tarrPlural": "Lôwenpaare", "enNoun": "two lions combatant", "enPlural": "lions combatant", "enArticle": ""},
}

COUNT_TARR = {1: "", 2: "zwên ", 3: "drî "}
COUNT_EN = {1: "", 2: "two ", 3: "three "}


def contrasting_tincture(base: str, preferred: str | None = None, avoid: str | None = None) -> str:
    """Return a tincture satisfying strict Rule of Tincture contrast against `base` (and != `avoid` if possible)."""
    base_is_metal = base in METALS
    if preferred and preferred in TINCTURES and preferred != "vermilion" and preferred != avoid:
        if (preferred in METALS) != base_is_metal:
            return preferred
    pool = ["sable", "gules", "azure", "vert", "purpure"] if base_is_metal else ["or", "argent"]
    for c in pool:
        if c != avoid:
            return c
    return pool[0]


def pick_secondary_charge_tincture(
    field: str,
    charge_tincture: str | None,
    secondary_tincture: str | None,
    seed_val: int = 0,
) -> str:
    """Pick a Rule-of-Tincture-valid tincture for a composite secondary charge, distinct from secondary & primary charge where possible."""
    pool = ["azure", "gules", "sable", "vert", "purpure"] if field in METALS else ["or", "argent"]
    candidates = [c for c in pool if c not in (secondary_tincture, charge_tincture)]
    if candidates:
        return candidates[seed_val % len(candidates)]
    return contrasting_tincture(field, charge_tincture, avoid=secondary_tincture)


def is_rule_of_tincture_valid(field: str, other: str | None) -> bool:
    if not other or field == "vermilion" or other == "vermilion":
        return True
    if field in METALS and other in COLORS:
        return True
    if field in COLORS and other in METALS:
        return True
    return False


def format_blazons(
    blazon: dict[str, Any],
    sphere: str,
    medium: str,
    sphere_payload: dict[str, Any] | None,
) -> tuple[str, str]:
    """Deterministically generate (blazon_tarr, blazon_en) for any title symbol."""
    # 1. Sinosphere rank-differentiated chop
    if medium.startswith("sinosphere_"):
        sp = sphere_payload or {}
        hanzi = sp.get("hanzi") or "印"
        rank_map = {
            "sinosphere_bao": ("Keiserliches Bǎo-Insigel (寶)", "Imperial Square Bǎo Seal (寶)"),
            "sinosphere_yin_high": ("Fürstliches Yìn-Insigel (印)", "Provincial Square Yìn Seal (印)"),
            "sinosphere_yin_county": ("Magistrats-Yìn-Insigel (印)", "Prefectural Square Yìn Seal (印)"),
            "sinosphere_zhuji": ("Amts-Zhūjì-Stempel (朱記)", "Rectangular Zhūjì Office Stamp (朱記)"),
        }
        t_lbl, e_lbl = rank_map.get(medium, ("Amts-Insigel (印)", "Official Seal Chop (印)"))
        return (
            f"{t_lbl} in Zinôber-Rôt auf Silber-Pergament, Legende 「{hanzi}」",
            f"{e_lbl} in cinnabar vermilion on ivory parchment, inscribed 「{hanzi}」",
        )

    # 2. Byzantine lead molybdobulla
    if medium == "byzantine_molybdobulla":
        sp = sphere_payload or {}
        mono = sp.get("monogram_letters") or "ΘΚΕ"
        chg = blazon.get("charge", "cross_patriarchal")
        cinfo = CHARGE_BLAZONS.get(chg, CHARGE_BLAZONS["cross"])
        if chg == "none":
            return (
                f"Bîsantinische Bleibulle (Molybdobulla) mit Krütz-Monogramm «{mono}»",
                f"Byzantine antique lead molybdobulla bearing cruciform monogram «{mono}»",
            )
        return (
            f"Bîsantinische Bleibulle (Molybdobulla), {cinfo['tarrNoun']} und Monogramm «{mono}»",
            f"Byzantine antique lead molybdobulla bearing {cinfo['enArticle'] + ' ' if cinfo['enArticle'] else ''}{cinfo['enNoun']} and monogram «{mono}»",
        )

    # 3. Islamic aniconic calligraphic medallion
    if medium == "islamic_medallion":
        f_t = TINCTURES.get(blazon["field"], TINCTURES["vert"])
        ct = TINCTURES.get(blazon.get("charge_tincture") or "or", TINCTURES["or"])
        sp = sphere_payload or {}
        g_ord = sp.get("geometric_order", 8)
        chg = blazon.get("charge", "star_six_pointed")
        cinfo = CHARGE_BLAZONS.get(chg, CHARGE_BLAZONS["star_six_pointed"])
        return (
            f"Anikonisches Khatam-Medaillon in {f_t['tarr']}, {g_ord}-strahliger Sternrahmen mit {ct['tarrAdj']}em {cinfo['tarrNoun']}",
            f"Aniconic calligraphic khatam medallion in {f_t['en']}, {g_ord}-fold geometric rosette charged with {cinfo['enArticle'] + ' ' if cinfo['enArticle'] else ''}{cinfo['enNoun']} {ct['en']}",
        )

    # 4. Steppe / Rus' tamga / znak
    if medium == "steppe_tamga":
        f_t = TINCTURES.get(blazon["field"], TINCTURES["gules"])
        ct = TINCTURES.get(blazon.get("charge_tincture") or "or", TINCTURES["or"])
        sp = sphere_payload or {}
        t_base = (sp.get("tamga_base") or "trident_rurik").replace("_", " ").title()
        b_str = (sp.get("branch_stroke") or "none").replace("_", " ")
        br_t = "" if b_str == "none" else f" mit Zweigstrich ({b_str})"
        br_e = "" if b_str == "none" else f" differenced with {b_str}"
        return (
            f"In {f_t['tarr']} ein {ct['tarrAdj']}es Tamga-Znak ({t_base}){br_t}",
            f"{f_t['en']}, a dynastic tamga-znak ({t_base}){br_e} {ct['en']}",
        )

    # 5. Indic copperplate lanchana
    if medium == "indic_lanchana":
        f_t = TINCTURES.get(blazon["field"], TINCTURES["gules"])
        ct = TINCTURES.get(blazon.get("charge_tincture") or "or", TINCTURES["or"])
        chg = blazon.get("charge", "wheel_spoked")
        cinfo = CHARGE_BLAZONS.get(chg, CHARGE_BLAZONS["wheel_spoked"])
        art_en = (cinfo["enArticle"] + " ") if cinfo["enArticle"] else ""
        return (
            f"Königliches Lāñchana-Kupfersigel in {f_t['tarr']}, {ct['tarrAdj']}er {cinfo['tarrNoun']}",
            f"Royal copperplate lāñchana seal in {f_t['en']}, {art_en}{cinfo['enNoun']} {ct['en']}",
        )

    # 6. Japanese Kamon
    if medium == "japanese_kamon":
        f_t = TINCTURES.get(blazon["field"], TINCTURES["sable"])
        ct = TINCTURES.get(blazon.get("charge_tincture") or "argent", TINCTURES["argent"])
        chg = blazon.get("charge", "rose_seeded")
        cinfo = CHARGE_BLAZONS.get(chg, CHARGE_BLAZONS["rose_seeded"])
        art_en = (cinfo["enArticle"] + " ") if cinfo["enArticle"] else ""
        return (
            f"Rundes Kamon-Medaillon in {f_t['tarr']}, {ct['tarrAdj']}es {cinfo['tarrNoun']}",
            f"Circular kamon medallion in {f_t['en']}, {art_en}{cinfo['enNoun']} {ct['en']}",
        )

    # 7. Standard Western / Tarraconian Administrative / Byzantine Chrysobull Heraldic Blazon
    field = blazon["field"]
    pattern = blazon.get("pattern") or "solid"
    sec = blazon.get("secondary_tincture")
    chg = blazon.get("charge") or "none"
    chg_t = blazon.get("charge_tincture")
    sec_chg = blazon.get("secondary_charge")
    sec_chg_t = blazon.get("secondary_charge_tincture")
    cnt = int(blazon.get("charge_count") or (0 if chg == "none" else 1))

    ft = TINCTURES.get(field, TINCTURES["gules"])
    st = TINCTURES.get(sec, TINCTURES["or"]) if sec else None
    ct = TINCTURES.get(chg_t, TINCTURES["or"]) if chg_t else None
    ord_info = ORDINARY_BLAZONS.get(pattern, ORDINARY_BLAZONS["solid"])

    if pattern == "solid" or not st:
        base_tarr = f"In {ft['tarr']}"
        base_en = f"{ft['en']}"
    elif pattern in DIVISION_PATTERNS:
        base_tarr = f"{ord_info['tarr']} van {ft['tarr']} und {st['tarr']}"
        base_en = f"{ord_info['en']} {ft['en']} and {st['en']}"
    else:
        base_tarr = f"In {ft['tarr']} ein {st['tarrAdj']}er {ord_info['tarr']}"
        base_en = f"{ft['en']}, {ord_info['en']} {st['en']}"

    if chg == "none" or cnt <= 0 or not ct:
        if pattern == "solid":
            return (f"{base_tarr}, lediges Velt", f"{base_en} plain")
        return (base_tarr, base_en)

    cinfo = CHARGE_BLAZONS.get(chg, CHARGE_BLAZONS["cross"])
    if cnt == 1:
        t_noun = cinfo["tarrNoun"]
        e_noun = f"{cinfo['enArticle']} {cinfo['enNoun']}".strip()
        t_phrase = f"ein {ct['tarrAdj']}er {t_noun}"
        e_phrase = f"{e_noun} {ct['en']}"
    else:
        t_num = COUNT_TARR.get(cnt, f"{cnt} ")
        e_num = COUNT_EN.get(cnt, f"{cnt} ")
        t_noun = cinfo.get("tarrPlural") or cinfo["tarrNoun"]
        e_noun = cinfo.get("enPlural") or cinfo["enNoun"]
        t_phrase = f"{t_num}{ct['tarrAdj']}e {t_noun}"
        e_phrase = f"{e_num}{e_noun} {ct['en']}"

    # Composite two-motif addition if secondary_charge is set
    if sec_chg and sec_chg != "none" and sec_chg in CHARGE_BLAZONS and sec_chg_t in TINCTURES:
        sc_info = CHARGE_BLAZONS[sec_chg]
        sct = TINCTURES[sec_chg_t]
        se_noun = f"{sc_info['enArticle']} {sc_info['enNoun']}".strip()
        t_phrase = f"{t_phrase}, begleitet van ein {sct['tarrAdj']}er {sc_info['tarrNoun']}"
        e_phrase = f"{e_phrase} accompanied by {se_noun} {sct['en']}"

    if pattern == "solid":
        return (f"{base_tarr} {t_phrase}", f"{base_en}, {e_phrase}")
    return (f"{base_tarr}, belegt mit {t_phrase}", f"{base_en}, overall {e_phrase}")

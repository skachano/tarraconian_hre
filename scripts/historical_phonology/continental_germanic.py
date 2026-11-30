"""9th-12th century Wave 5 Historical Phonology Decoder:
  - Continental West Germanic (Modern High German, Swiss/Alemannic, Bavarian,
    Modern Dutch & Low German: deu, gsw, bar, nld, nds) -> 12th-century Middle
    High German / Middle Dutch / Middle Low German -> Tarraconian Chancellery.
"""

from __future__ import annotations

import re
import unicodedata

from .common import (
    SHARED_NON_NATIVE_TOKENS,
    cap_match,
    dispatch_phrase,
    split_glued_tarr_suffix,
)

CONTINENTAL_GERMANIC_ISOS: set[str] = {"deu", "gsw", "bar", "nld", "nds"}

# Already-curated, attested, or non-Germanic stems that should not be altered
_CONT_GERM_EXEMPT: set[str] = SHARED_NON_NATIVE_TOKENS | {
    "aachen", "augsburg", "augsburch", "eichstadt", "eichenstat",
    "wien", "kiel", "kieler", "utrecht", "utrechtse", "valenciennes",
    "vindia", "niersch", "niers", "alster", "necker", "neckar",
    "schelde", "veluwe", "betuwe", "watzmann", "tschechen",
    "masowien", "dievenow", "diewenow", "elster", "mulde",
    "zwickauer", "seckauer", "glatzer", "kleine", "vils",
    "bucht", "masse", "viertel", "gebirge",
}

# Curated 12th-century MHG / Middle Dutch roots where NHG diphthongization
# (MHG î->ei, û->au, iu->eu/äu) or modern Dutch/regional spelling is lexically
# ambiguous and cannot be safely inverted by blind regex alone.
_CONT_GERM_CURATED: dict[str, str] = {
    # MHG î (NHG ei)
    "weichsel": "Wîchsel",
    "weinviertel": "Wînviertel",
    "weiße": "Wîze",
    "weisse": "Wîze",
    "weißer": "Wîzer",
    "weisser": "Wîzer",
    "neiße": "Nîze",
    "neisse": "Nîze",
    "pleiße": "Plîze",
    "pleisse": "Plîze",
    "theiß": "Tîse",
    "theiss": "Tîse",
    "dreisam": "Drîsam",
    "schweiz": "Swîz",
    "meißen": "Mîzen",
    "meissen": "Mîzen",
    "leipzig": "Lîpzik",
    "freiburg": "Vrîburch",
    "freising": "Vrîsing",
    "rhein": "Rîn",
    "rheinland": "Rînlant",
    "eisenach": "Îsenach",
    "speicher": "Spîcher",
    "teich": "Tîch",
    "weißwasser": "Wîzwazzer",
    "weisswasser": "Wîzwazzer",
    "breisgau": "Brîsgouwe",
    # MHG û / iu / ou (NHG au / eu / äu)
    "lausitz": "Lûsitz",
    "lausitzer": "Lûsitzer",
    "tauern": "Tûren",
    "eulengebirge": "Ûlengebirge",
    "donau": "Dônouwe",
    "drau": "Drâwe",
    "daubrawa": "Dûbrawa",
    "sauerland": "Sûrlant",
    "taunus": "Tûnus",
    "kreuz": "Krûze",
    "neuen": "Nîen",
    "neue": "Nîe",
    # Middle Dutch (nld -> 12c dum/odt)
    "ij": "Îe",
    "ijssel": "Îsel",
    "overijssel": "Overîsel",
    "overijsselse": "Overîselsche",
    "aa": "Â",
    "geeste": "Gêste",
    "eest": "Êst",
    "heuvelrug": "Hövelruch",
    "rijn": "Rîn",
    "maas": "Mâse",
    "waal": "Wâl",
    "friesland": "Vrîeslant",
    "zeeland": "Sêelant",
    "holland": "Hollant",
    "voorne": "Vôrne",
    "drentsche": "Drentsche",
    # MHG regional compounds & consonantism
    "böhmerwald": "Bêmerwalt",
    "böhmische": "Bêmische",
    "großache": "Grôzache",
    "grossache": "Grôzache",
    "schwarzwald": "Swartzwalt",
    "schwarzwasser": "Swartzwazzer",
    "schmücke": "Smücke",
    "apfelstädt": "Apfelstet",
    "uckermark": "Ukermarch",
    "rothaargebirge": "Rôthârgebirge",
    "schöckl": "Schöckel",
}

_LONG_VOWEL_FOR_DEHNUNGS_H: dict[str, str] = {
    "a": "â", "A": "Â",
    "e": "ê", "E": "Ê",
    "i": "î", "I": "Î",
    "o": "ô", "O": "Ô",
    "u": "û", "U": "Û",
}

_DOUBLE_VOWEL_MAP: dict[str, str] = {
    "aa": "â", "Aa": "Â", "AA": "Â",
    "ee": "ê", "Ee": "Ê", "EE": "Ê",
    "oo": "ô", "Oo": "Ô", "OO": "Ô",
    "uu": "û", "Uu": "Û", "UU": "Û",
}


def adapt_continental_germanic_word(token: str) -> str | None:
    """
    Decode a modern High German / Alemannic / Bavarian / Dutch / Low German
    toponym token into 12th-century Middle High German / Middle Dutch
    phonology adapted to Tarraconian Chancellery orthography.
    """
    if not token or len(token) < 2:
        return None
    base, suf = split_glued_tarr_suffix(token)
    low = base.lower()
    if low in _CONT_GERM_EXEMPT:
        return None

    # 1. Curated 12th-century MHG / Middle Dutch roots
    if low in _CONT_GERM_CURATED:
        return cap_match(base, _CONT_GERM_CURATED[low]) + suf

    s = base

    # 2. Compound-prefix curated replacements (e.g. Weinviertel, Weiß-, Schwarz-, Groß-, Lausitz-)
    for pref, repl in (
        ("schwarz", "Swartz"),
        ("weiß", "Wîz"),
        ("weiss", "Wîz"),
        ("groß", "Grôz"),
        ("gross", "Grôz"),
        ("weichsel", "Wîchsel"),
        ("lausitz", "Lûsitz"),
        ("overijssel", "Overîsel"),
        ("ijssel", "Îsel"),
    ):
        if low.startswith(pref) and len(base) > len(pref):
            s = cap_match(base[:len(pref)], repl) + base[len(pref):]
            break

    # 3. NHG ß -> ss (after curated MHG -z- roots have already matched)
    s = s.replace("ß", "ss")

    # 4. NHG silent Dehnungs-h before l/m/n/r (e.g. Dahme->Dâme, Ruhr->Rûr, Drawehn->Drawên,
    #    Vehringen->Vêringen, Ihna->Îna); never touches ch/sch/th/ph or initial h-.
    def _strip_dehnungs_h(m: re.Match[str]) -> str:
        v, cons = m.group(1), m.group(2)
        return _LONG_VOWEL_FOR_DEHNUNGS_H.get(v, v) + cons

    s = re.sub(r"(?<![cCsStTpP])([aeouAEOU])h([lmnrLMNR](?:[aeiouäöüâêîôû]|$))", _strip_dehnungs_h, s)
    s = re.sub(r"\b([iI])h([lmnrLMNR])", _strip_dehnungs_h, s)

    # 5. Modern Dutch / Low German double-vowel length markers (aa/ee/oo/uu -> â/ê/ô/û)
    #    Exclude word-final -ee (e.g. -sêe / See) handled separately.
    def _collapse_double_vowel(m: re.Match[str]) -> str:
        return _DOUBLE_VOWEL_MAP.get(m.group(0), m.group(0))

    s = re.sub(r"(?:aa|oo|uu|Aa|Oo|Uu)", _collapse_double_vowel, s)
    s = re.sub(r"(?:ee|Ee)(?=[bcdfghjklmnpqrstvwxz])", _collapse_double_vowel, s)

    # 6. 12th-century MHG s-cluster preservation: schm-/schw-/schn-/schl- -> sm-/sw-/sn-/sl-
    s = re.sub(r"\b([Ss])ch([mwnl])", r"\1\2", s)

    # 7. MHG / Tarraconian final & compound devoicing + orthographic alignment
    s = re.sub(r"wald\b", "walt", s, flags=re.I)
    s = re.sub(r"berg\b", "berch", s, flags=re.I)
    s = re.sub(r"burg\b", "burch", s, flags=re.I)
    s = re.sub(r"land\b", "lant", s, flags=re.I)
    s = re.sub(r"feld\b", "felt", s, flags=re.I)
    s = re.sub(r"stadt\b", "stat", s, flags=re.I)
    s = re.sub(r"städt\b", "stet", s, flags=re.I)
    s = re.sub(r"mark\b", "march", s, flags=re.I)
    s = re.sub(r"wasser\b", "wazzer", s, flags=re.I)
    s = re.sub(r"dt\b", "t", s, flags=re.I)

    if s == base:
        return None
    return s + suf


def adapt_continental_germanic_to_tarraconian(stem: str) -> tuple[str, bool]:
    return dispatch_phrase(stem, adapt_continental_germanic_word)

#!/usr/bin/env python3
"""
scripts/run_duchy_naming_pipeline.py

End-to-end Duchy-Tier Tarraconian Naming Pipeline (v2 Architecture: Stages D0-D4).
Strictly clean-room: reads ONLY county v2 outputs, duchy companion datasets,
duchy master audit, and tier-independent linguistic/phonotactic modules.

Outputs:
  - data/duchy_resolutions_v2.json (all 970 duchies with full provenance,
    d_tarr_direct, d_tarr_hist, d_ipa, d_adj, chancellery_rank_frame,
    daughter_dialect_variant, and collision/phonotactic audit metrics)
"""

import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
DATA_DIR = os.path.join(ROOT, "data")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from compound_stem_utils import reduce_stem_for_suffixing
from generate_county_areal_morphology import derive_tarraconian_adjective
from historical_phonology import resolve_historical_decoder
from pipeline_stage5_sound_laws import (
    apply_full_stage5_sound_laws,
    build_daughter_dialect_variant,
)
from resolve_barony_titles import generate_tarraconian_ipa
from tarraconian_phonotactics import check_title_phonotactics
from supra_barony_orthography import adapt_supra_barony_orthography

DAUGHTER_DIALECT_CULTURES = {
    "alpine_tarraconian": "Alpine-Tarraconian",
    "Alpine-Tarraconian": "Alpine-Tarraconian",
    "croato_tarraconian": "Croato-Tarraconian",
    "Croato-Tarraconian": "Croato-Tarraconian",
    "ungwarer": "Ungwârer",
    "Ungwârer": "Ungwârer",
}

SINO_FAMILIES = {"sinosphere_chinese", "korean", "japonic", "viet", "khitan"}

DIRECTION_PREFIX_MAP = {
    "east ": "Ôst",
    "west ": "West",
    "north ": "Nort",
    "south ": "Sût",
    "upper ": "Ober",
    "lower ": "Nider",
    "middle ": "Middel",
}

BEARING_TO_PREFIX = {
    "N": "Nort", "NE": "Nort", "NW": "Nort",
    "S": "Sût", "SE": "Sût", "SW": "Sût",
    "E": "Ôst", "W": "West", "C": "Middel",
}

OPPOSITE_PREFIX = {
    "Nort": "Sût", "Sût": "Nort", "Ôst": "West", "West": "Ôst", "Middel": "Ober",
}

# Canonical Tarraconian provincial & stem-duchy forms grounded in
# tarraconian_linguistics_guide.md & tarraconian_descriptive_title_calques.md
CANONICAL_DUCHY_MAP = {
    # Europe
    "Elsass": "Elsass",
    "Engern": "Engern",
    "Aragon": "Aragôn",
    "Asturia": "Astûrjen",
    "Beiern": "Beiern",
    "Cantabria": "Kantâbrjen",
    "Kastilien": "Kastîljen",
    "Korsika": "Korsika",
    "Raetia": "Rêtjen",
    "Ostfranken": "Ôstvranken",
    "Westfranken": "Westvranken",
    "Emilia": "Emîljen",
    "Galicia": "Galîzjen",
    "Hessen": "Hessen",
    "Holtsaten": "Holtsâten",
    "Istria": "Îstrjen",
    "Krain": "Krain",
    "Latium": "Lâtjen",
    "Lausitz": "Lûsitz",
    "Lower Lorraine": "Niderlôtringen",
    "Upper Lorraine": "Oberlôtringen",
    "Nordgau": "Nortgouwe",
    "Osterreich": "Ôsterrîch",
    "Ostfalen": "Ôstfâlen",
    "Westfalen": "Westfâlen",
    "Ostmark": "Ôstmarch",
    "Piemont": "Piemont",
    "Pomerelia": "Pommerellen",
    "Pommern": "Pommern",
    "Romagna": "Rômanja",
    "Sardinia": "Sardînjen",
    "Sicily": "Sizîljen",
    "Swaben": "Swâben",
    "Thuringia": "Düringen",
    "Toscana": "Tuskânjen",
    "Transjurania": "Hôchburgunt",
    "Upper Burgundy": "Oberburgunt",
    "Aquitaine": "Akwitânjen",
    "Brittany": "Bretagne",
    "Burgundy": "Burgunt",
    "Champagne": "Schampanje",
    "Flanders": "Vlandern",
    "Gascogne": "Gaskônjen",
    "Poitou": "Poitou",
    "Septimania": "Septimânjen",
    "Neustria": "Neustrjen",
    "Alba": "Alba",
    "Meath": "Mîde",
    "Munster": "Mumu",
    "Sudreyjar": "Sûdinseln",
    "Nordreyjar": "Nortinseln",
    "Halogaland": "Hâlogalant",
    "Jylland": "Jütlant",
    "Karelia": "Karêljen",
    "Norrland": "Nortlant",
    "Kvenland": "Kvenlant",
    "Smaland": "Smâlant",
    "Svealand": "Swêalant",
    "Vestland": "Westlant",
    "Sameland": "Sâmelant",
    "Biarmia": "Bjarmalant",
    "Chudia": "Tschûdlant",
    "Vepsia": "Wepslant",
    "Bulgaria": "Bûlgarîe",
    "Cyprus": "Zîpern",
    "Krete": "Krêta",
    "Bohemia": "Bêhem",
    "Wislanen": "Wislânen",
    "Lower Silesia": "Niderslêsjen",
    "Upper Silesia": "Oberslêsjen",
    "Mazovia": "Masôwjen",
    "Moravia": "Mêren",
    "Volhynia": "Wolînjen",
    "Polen": "Pôlen",
    "Calabria": "Kalâbrjen",
    "Croatia": "Kroâtjen",
    "Dalmatia": "Dalmâtjen",
    "Epirus": "Epîrus",
    "Lower Bosna": "Niderbosna",
    "Slavonia": "Slawônjen",
    "Scythia Minor": "Kleinskîtjen",
    "Borgu": "Barîba",
    "Darfur": "Dâdschû",
    "Westdarfûr": "Westdâdschû",
    "West Darfur": "Westdâdschû",
    "Gyalrong": "Sumpa",
    "Saryarka": "Irtîsch",
    "Zhetysu": "Karluklant",
    "Dacia": "Dâzjen",
    "Kurland": "Kurlant",
    "Estland": "Estlant",
    "Latgalia": "Latgâljen",
    "Litauen": "Litouwen",
    "Livland": "Lîvlant",
    "Prussia": "Prûssen",
    "Samogitia": "Samogîtjen",
    "Iberia": "Ibêrjen",
    "Athen": "Atên",
    "Ephesos": "Efesos",
    "Thrace": "Trâzjen",
    # MENA & Africa
    "Armenia": "Armênjen",
    "Palastina": "Palästîna",
    "Upper Egypt": "Oberegipten",
    "Cyrenaica": "Zyrênaika",
    "Nildelta": "Nîldelta",
    "Blemmyerland": "Blemmyerlant",
    "Libanon": "Libanôn",
    "Eweland": "Ewelant",
    "Igboland": "Igbolant",
    "Futa Jalon": "Futadschalôn",
    "Lower Gurma": "Nidergurma",
    "West Darfur": "Westdarfûr",
    # Asia & Steppe
    "Baltiland": "Baltilant",
    "Powoland": "Pôwolant",
    "Dzaland": "Dzalant",
    "Southland": "Sûtlant",
    "Monland": "Monlant",
    "Tatarland": "Tatarlant",
    "Nivkhland": "Nivchlant",
    "Volga Bulgaria": "Wolgabûlgarîe",
    "Gurjaraland": "Gurdscharalant",
    "Daksina Kosala": "Sûtkosala",
    "South Balhae": "Sûtbalhê",
    "East Bando": "Ôstbando",
    "West Bando": "Westbando",
    "East Sanindo": "Ôstsanindo",
    "West Sanindo": "Westsanindo",
    "East Sanyodo": "Ôstsanyodo",
    "West Sanyodo": "Westsanyodo",
    "North Saikaido": "Nortsaikaido",
    "South Saikaido": "Sûtsaikaido",
}


def load_json(rel_path):
    with open(os.path.join(ROOT, rel_path), "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_phonetic_stem(name):
    if not name:
        return ""
    s = unicodedata.normalize("NFD", name)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-zA-Z0-9]+", "", s).lower()


def validate_clean(name, dk):
    return check_title_phonotactics(name, key=dk, include_warnings=False)


def repair_if_needed(name, dk, is_sino=False, macro_family=""):
    if not name:
        return name
    if not validate_clean(name, dk):
        return name
    fixed = apply_full_stage5_sound_laws(name, is_sinosphere=is_sino, macro_family=macro_family)
    if not validate_clean(fixed, dk):
        return fixed
    fixed2 = apply_full_stage5_sound_laws(re.sub(r"\s+", "", fixed), is_sinosphere=is_sino, macro_family=macro_family)
    if not validate_clean(fixed2, dk):
        return fixed2
    return fixed


def mediate_duchy_stem(raw_stem, *, trans_family="", is_sino=False, empire="", is_frontier=False):
    stem = (raw_stem or "").strip()
    if not stem:
        return "", "", "empty"

    if stem in CANONICAL_DUCHY_MAP:
        cand = CANONICAL_DUCHY_MAP[stem]
        tarr = apply_full_stage5_sound_laws(cand, is_sinosphere=False, macro_family=trans_family)
        return tarr, tarr, "canonical_duchy_choronym"

    if is_sino or trans_family in SINO_FAMILIES:
        if empire == "e_japan" or trans_family == "japonic":
            fam = "japonic"
        elif empire == "e_goryeo" or trans_family == "korean":
            fam = "korean"
        else:
            fam = "sinosphere_chinese"

        dec_rec = {
            "source_language_code": "jpn" if fam == "japonic" else ("kor" if fam == "korean" else "lzh"),
            "coinage_culture": fam,
            "transmission_culture": fam,
        }
        res = resolve_historical_decoder(dec_rec, fam)
        fn, dec_tag = res if res else (None, "")
        s_clean = re.sub(r"\s+", "", stem)
        decoded = adapt_supra_barony_orthography(fn(s_clean) if fn else s_clean, is_sino=True, trans_family=fam)
        tarr = apply_full_stage5_sound_laws(decoded, is_sinosphere=True, macro_family=fam)
        return tarr, tarr, dec_tag or fam

    s = stem
    s_low = s.lower()
    for eng_pref, tarr_pref in DIRECTION_PREFIX_MAP.items():
        if s_low.startswith(eng_pref):
            rest = s[len(eng_pref):].strip()
            s = f"{tarr_pref}{rest.lower()}"
            break

    if re.search(r"land$", s, re.I) and len(s) > 4:
        s = re.sub(r"land$", "lant", s, flags=re.I)
    elif re.search(r"gau$", s, re.I) and len(s) > 3:
        s = re.sub(r"gau$", "gouwe", s, flags=re.I)
    elif re.search(r"mark$", s, re.I) and len(s) > 4:
        s = re.sub(r"mark$", "march", s, flags=re.I)

    if " " in s:
        s = re.sub(r"\s+", "", s)

    dec_rec = {"coinage_culture": trans_family, "transmission_culture": trans_family}
    res = resolve_historical_decoder(dec_rec, trans_family)
    fn, dec_tag = res if res else (None, "")
    decoded = adapt_supra_barony_orthography(fn(s) if fn else s, is_sino=False, trans_family=trans_family)
    tarr = apply_full_stage5_sound_laws(decoded, is_sinosphere=False, macro_family=trans_family)
    return tarr, tarr, dec_tag or "stage5_direct"


def main():
    print("Loading clean-room duchy companion datasets...")
    dg = load_json("data/duchy_geography.json")["duchies"]
    dp = load_json("data/duchy_toponymic_profiles.json")["duchies"]
    dpools = load_json("data/duchy_areal_candidate_pools.json")["duchies"]
    master = load_json("data/duchy_anachronicity_audit_master.json")
    cv2 = load_json("data/county_resolutions_v2.json")["counties"]
    cb = load_json("data/ck3_culture_to_iso_and_generics.json")["cultures"]
    adj_d = load_json("data/ck3_adjacencies.json")["duchies"]

    wave1 = master["wave_d1_constituent_duchies"]
    wave2 = master["wave_d2_independent_duchies"]

    all_duchies = sorted(dp.keys())
    assert len(all_duchies) == 970

    def culture_to_family(cult):
        if not cult:
            return ""
        info = cb.get(cult)
        return info.get("morphology_family", "") if info else ""

    # =========================================================================
    # Stages D0-D3: Routing, Provincial Morphology, Sound Laws, IPA & Adjectives
    # =========================================================================
    print("Executing Stages D0-D3 across all 970 duchies...")
    records = {}
    track_counts = Counter()

    for dk in all_duchies:
        p = dp[dk]
        g = dg[dk]
        h = p["hierarchy"]
        slug_cls = p["slug_match_class"]
        cap_c = p["capital_county"]
        cap_v2 = cv2[cap_c]
        trans_cult = p["county_consensus"]["dominant_transmission_culture"] or cap_v2.get("transmission_culture") or ""
        trans_fam = culture_to_family(trans_cult)

        if slug_cls == "dynamic_x_script":
            track = "Track_D_Dynamic"
            basis = "capital_seat"
            source_ref = f"county_v2_capital:{cap_c}"
            tarr_direct = cap_v2["c_tarr_direct"] or cap_v2["name"]
            tarr_hist = cap_v2["name"]
            d_ipa = cap_v2["c_ipa"]
            d_hanzi = cap_v2.get("c_hanzi", "")
            decoder_tag = "inherited_county_v2_dynamic"
            rationale = f"Dynamic campaign duchy inheriting capital county {cap_c} ({cap_v2['name']})."
        elif slug_cls in ("exact_capital_county", "prefixed_capital_county"):
            track = "Track_D_Cap"
            basis = "capital_seat"
            source_ref = f"county_v2_capital:{cap_c}"
            tarr_direct = cap_v2["c_tarr_direct"] or cap_v2["name"]
            tarr_hist = cap_v2["name"]
            d_ipa = cap_v2["c_ipa"]
            d_hanzi = cap_v2.get("c_hanzi", "")
            decoder_tag = "inherited_county_v2"
            rationale = f"Metropolis/seat duchy ({slug_cls}) inheriting capital county {cap_c}."
        elif slug_cls == "noncapital_county":
            w1 = wave1[dk]
            track = w1["recommended_track"]
            anc_c = w1["recommended_county_key"]
            anc_v2 = cv2[anc_c]
            basis = "capital_seat"
            source_ref = f"county_v2_{'anchor' if track == 'Track_D_Anchor' else 'capital'}:{anc_c}"
            tarr_direct = anc_v2["c_tarr_direct"] or anc_v2["name"]
            tarr_hist = anc_v2["name"]
            d_ipa = anc_v2["c_ipa"]
            d_hanzi = anc_v2.get("c_hanzi", "")
            decoder_tag = "inherited_county_v2_anchor" if track == "Track_D_Anchor" else "inherited_county_v2"
            rationale = w1["rationale"]
        else:
            w2 = wave2[dk]
            track = w2["recommended_track"]
            basis = w2["duchy_basis"]
            rationale = w2["rationale"]
            if track == "Track_D_Cap":
                source_ref = f"county_v2_capital:{cap_c}"
                tarr_direct = cap_v2["c_tarr_direct"] or cap_v2["name"]
                tarr_hist = cap_v2["name"]
                d_ipa = cap_v2["c_ipa"]
                d_hanzi = cap_v2.get("c_hanzi", "")
                decoder_tag = "inherited_county_v2"
            elif track == "Track_D_Sino":
                raw_stem = w2["canonical_pre867_stem"]
                source_ref = f"wave_d2_sino_circuit:{raw_stem}"
                tarr_direct, tarr_hist, decoder_tag = mediate_duchy_stem(
                    raw_stem, trans_family=trans_fam, is_sino=True, empire=h["empire"],
                    is_frontier=g["is_imperial_frontier_duchy"],
                )
                d_ipa = ""
                d_hanzi = ""
            else:
                raw_stem = w2["canonical_pre867_stem"]
                source_ref = f"wave_d2_choronym:{raw_stem}"
                tarr_direct, tarr_hist, decoder_tag = mediate_duchy_stem(
                    raw_stem, trans_family=trans_fam, is_sino=False, empire=h["empire"],
                    is_frontier=g["is_imperial_frontier_duchy"],
                )
                d_ipa = ""
                d_hanzi = ""

        tarr_hist = repair_if_needed(tarr_hist, dk, is_sino=(track == "Track_D_Sino"), macro_family=trans_fam)
        tarr_direct = repair_if_needed(tarr_direct, dk, is_sino=(track == "Track_D_Sino"), macro_family=trans_fam)
        if not d_ipa or track in ("Track_D_Choronym", "Track_D_Sino"):
            d_ipa = generate_tarraconian_ipa(tarr_hist)

        adj_basis = "seat" if basis == "capital_seat" else "areal"
        d_adj = derive_tarraconian_adjective(tarr_hist, basis=adj_basis)

        dd_variant = None
        for cult_cand in (p["county_consensus"]["dominant_coinage_culture"], cap_v2.get("coinage_culture")):
            if cult_cand in DAUGHTER_DIALECT_CULTURES:
                dd_variant = build_daughter_dialect_variant(tarr_hist, d_ipa, DAUGHTER_DIALECT_CULTURES[cult_cand])
                break

        track_counts[track] += 1
        records[dk] = {
            "duchy_key": dk,
            "name": tarr_hist,
            "d_tarr_direct": tarr_direct,
            "d_tarr_hist": tarr_hist,
            "d_ipa": d_ipa,
            "d_adj": d_adj,
            "d_hanzi": d_hanzi,
            "chancellery_rank_frame": p["chancellery_rank_frame"],
            "hierarchy": h,
            "capital_county": cap_c,
            "slug_match_class": slug_cls,
            "duchy_track": track,
            "duchy_basis": basis,
            "source_ref": source_ref,
            "decoder_tag": decoder_tag,
            "dominant_coinage_culture": p["county_consensus"]["dominant_coinage_culture"],
            "dominant_substrate_culture": p["county_consensus"]["dominant_substrate_culture"],
            "dominant_transmission_culture": p["county_consensus"]["dominant_transmission_culture"],
            "is_imperial_frontier_duchy": g["is_imperial_frontier_duchy"],
            "county_count": g["county_count"],
            "daughter_dialect_variant": dd_variant,
            "disambiguation_applied": None,
            "rationale": rationale,
        }

    # =========================================================================
    # Stage D4: Adjacent-Duchy & Intra-Kingdom Collision Disambiguation
    # =========================================================================
    print("Executing Stage D4 (Adjacent-Duchy & Intra-Kingdom Collision Disambiguation)...")
    adj_map = defaultdict(set)
    for d1, d2 in adj_d:
        if d1 in records and d2 in records:
            adj_map[d1].add(d2)
            adj_map[d2].add(d1)

    kg_map = defaultdict(list)
    for dk, rec in records.items():
        kg_map[rec["hierarchy"]["kingdom"]].append(dk)

    def peer_set(dk):
        kk = records[dk]["hierarchy"]["kingdom"]
        return (adj_map[dk] | set(kg_map[kk])) - {dk}

    def priority_score(dk):
        rec = records[dk]
        g = dg[dk]
        sc = 0
        if rec["duchy_track"] in ("Track_D_Choronym", "Track_D_Sino", "Track_D_Anchor"):
            sc += 120
        if g["has_duchy_capital_building"]:
            sc += 50
        sc += min(g["county_count"] * 10, 60)
        return (sc, dk)

    def is_free_for(dk, cand_name):
        st = normalize_phonetic_stem(cand_name)
        if not st:
            return False
        for peer in peer_set(dk):
            if normalize_phonetic_stem(records[peer]["name"]) == st:
                return False
        return len(validate_clean(cand_name, dk)) == 0

    def try_disambiguate(loser_dk, winner_dk):
        rec = records[loser_dk]
        g = dg[loser_dk]
        trans_fam = culture_to_family(rec["dominant_transmission_culture"] or rec["dominant_coinage_culture"] or "")
        is_sino = (rec["duchy_track"] == "Track_D_Sino") or (trans_fam in SINO_FAMILIES)
        base_name = rec["name"]

        # Step 1: Secondary constituent county inside the duchy
        for ck in g["counties"]:
            if ck == rec["capital_county"]:
                continue
            cand = cv2[ck]["name"]
            if cand and is_free_for(loser_dk, cand):
                return cand, f"step1_constituent_county:{ck}", cv2[ck]["c_ipa"]

        # Step 2: Cross-county areal candidate pool
        for ac in dpools[loser_dk]["candidates"]:
            _, cand, _ = mediate_duchy_stem(
                ac["localisation_stem"], trans_family=trans_fam, is_sino=False,
                empire=rec["hierarchy"]["empire"], is_frontier=g["is_imperial_frontier_duchy"],
            )
            cand = repair_if_needed(cand, loser_dk, is_sino=False, macro_family=trans_fam)
            if cand and is_free_for(loser_dk, cand):
                return cand, f"step2_areal_pool:{ac['category']}:{ac['localisation_stem']}", generate_tarraconian_ipa(cand)

        # Step 3: Provincial formant shift (-march if frontier, else -lant / -gouwe)
        red = reduce_stem_for_suffixing(base_name, morphology_family=trans_fam)
        red = red[0] if isinstance(red, tuple) else red
        formants = (["march", "lant", "gouwe"] if g["is_imperial_frontier_duchy"] else ["lant", "gouwe", "march"])
        for fmt in formants:
            if red.lower().endswith(fmt):
                continue
            cand = apply_full_stage5_sound_laws(f"{red}{fmt}", is_sinosphere=is_sino, macro_family=trans_fam)
            cand = repair_if_needed(cand, loser_dk, is_sino=is_sino, macro_family=trans_fam)
            if is_free_for(loser_dk, cand):
                return cand, f"step3_provincial_formant:-{fmt}", generate_tarraconian_ipa(cand)

        # Step 4: True geometric directional prefix
        b_info = g["adjacent_bearings"].get(winner_dk)
        if b_info:
            win_pref = BEARING_TO_PREFIX.get(b_info["direction"], "Nort")
            pref = OPPOSITE_PREFIX.get(win_pref, "Sût")
        else:
            pref = BEARING_TO_PREFIX.get(g.get("kingdom_direction", "N"), "Nort")
        for pfx in [pref, "Nort", "Sût", "Ôst", "West", "Ober", "Nider"]:
            if base_name.lower().startswith(pfx.lower()):
                continue
            cand = apply_full_stage5_sound_laws(f"{pfx}{base_name.lower()}", is_sinosphere=is_sino, macro_family=trans_fam)
            cand = repair_if_needed(cand, loser_dk, is_sino=is_sino, macro_family=trans_fam)
            if is_free_for(loser_dk, cand):
                return cand, f"step4_directional_prefix:{pfx}-", generate_tarraconian_ipa(cand)

        return None, None, None

    disambig_stats = Counter()
    for _pass in range(6):
        collisions = []
        seen = set()
        for dk in all_duchies:
            s1 = normalize_phonetic_stem(records[dk]["name"])
            for peer in sorted(peer_set(dk)):
                pair = tuple(sorted((dk, peer)))
                if pair in seen:
                    continue
                seen.add(pair)
                if s1 and s1 == normalize_phonetic_stem(records[peer]["name"]):
                    collisions.append(pair)
        if not collisions:
            break
        changed = False
        for d1, d2 in collisions:
            if normalize_phonetic_stem(records[d1]["name"]) != normalize_phonetic_stem(records[d2]["name"]):
                continue
            winner, loser = (d1, d2) if priority_score(d1) >= priority_score(d2) else (d2, d1)
            new_name, method, new_ipa = try_disambiguate(loser, winner)
            if new_name:
                old_name = records[loser]["name"]
                records[loser]["name"] = new_name
                records[loser]["d_tarr_hist"] = new_name
                records[loser]["d_ipa"] = new_ipa
                adj_basis = "seat" if records[loser]["duchy_basis"] == "capital_seat" else "areal"
                records[loser]["d_adj"] = derive_tarraconian_adjective(new_name, basis=adj_basis)
                records[loser]["disambiguation_applied"] = {
                    "original_name": old_name,
                    "collided_with": winner,
                    "method": method,
                }
                disambig_stats[method.split(":")[0]] += 1
                changed = True
        if not changed:
            break

    # Final Verification Audit
    rem_adj = sum(
        1 for d1, d2 in adj_d
        if d1 in records and d2 in records
        and normalize_phonetic_stem(records[d1]["name"]) == normalize_phonetic_stem(records[d2]["name"])
    )
    rem_kg = 0
    for kk, dks in kg_map.items():
        stems = Counter(normalize_phonetic_stem(records[d]["name"]) for d in dks)
        rem_kg += sum(1 for v in stems.values() if v > 1)

    phono_errors = [
        (dk, rec["name"], [str(e) for e in validate_clean(rec["name"], dk)])
        for dk, rec in records.items() if validate_clean(rec["name"], dk)
    ]

    out = {
        "metadata": {
            "schema_version": "2.0.0",
            "pipeline": "Tarraconian Duchy Naming Pipeline v2 (Stages D0-D4)",
            "total_duchies": len(records),
            "track_counts": dict(sorted(track_counts.items())),
            "disambiguation_applied_total": sum(disambig_stats.values()),
            "disambiguation_methods": dict(sorted(disambig_stats.items())),
            "adjacent_duchy_collisions_remaining": rem_adj,
            "intra_kingdom_collision_groups_remaining": rem_kg,
            "phonotactic_failures_remaining": len(phono_errors),
            "ipa_coverage": f"{sum(1 for r in records.values() if r['d_ipa'])}/{len(records)}",
            "adj_coverage": f"{sum(1 for r in records.values() if r['d_adj'])}/{len(records)}",
        },
        "duchies": records,
    }

    out_path = os.path.join(DATA_DIR, "duchy_resolutions_v2.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"\nWrote {out_path} ({os.path.getsize(out_path)/1024:.1f} KB)")
    print(json.dumps(out["metadata"], indent=2))
    if phono_errors:
        print(f"Phonotactic errors ({len(phono_errors)}):", phono_errors[:10])

    print("\n=== SPOT CHECKS ===")
    for dk in [
        "d_alsace", "d_bavaria", "d_upper_lorraine", "d_normandy", "d_languedoc",
        "d_bedford", "d_SUM_palembang", "d_barcelona", "d_dobrudja", "d_transylvania",
        "d_baltiyul", "d_lhoyul", "d_kinai", "d_BAL_parhae", "d_fars", "d_wagadu",
    ]:
        if dk in records:
            r = records[dk]
            print(f"  {dk:<20} [{r['duchy_track']:<16}|{r['chancellery_rank_frame']:<9}] -> {r['name']:<18} | adj={r['d_adj']:<18} | ipa={r['d_ipa']}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
scripts/generate_county_areal_morphology.py

Generates data/county_areal_morphology_table.json with 1:1 coverage across all
52 morphology_families in data/ck3_culture_to_iso_and_generics.json, encoding:
  1. Canonical Tarraconian areal formants (county -> duchy -> kingdom -> empire)
  2. Point-holding generic stripping vs. preservation rules
  3. Directional & positional disambiguation prefixes (with 8-wind bearing map)
  4. Chancellery rank & prepositional formulae (synced with tarraconian_phonotactics.yaml)
  5. Per-family native territorial/areal generics & Tarraconian calque targets (52 families)
  6. Deterministic Tarraconian adjectival derivation rules (-er / -isch / -sch)
"""

import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_json(rel_path):
    with open(os.path.join(ROOT, rel_path), "r", encoding="utf-8") as f:
        return json.load(f)


def gen(form, pos, gloss, tarr_calque, gate=None):
    return {
        "form": form,
        "affix_position": pos,
        "gloss": gloss,
        "tarr_calque": tarr_calque,
        "gate": gate,
    }


def build_family_areal_specs():
    """Return areal generic specs for all 52 morphology families."""
    return {
        "tarraconian_imperial": {
            "county_basis_preference": ["capital_seat", "pagus_district", "frontier_march", "ethnonym_land"],
            "areal_generics": {
                "district_pagus": [gen("-gouwe", "suffix", "district / Gau / pagus", "-gouwe"), gen("-vegaria", "suffix", "vegueria (Catalan courtly)", "-gouwe")],
                "ethnonym_land": [gen("-lant", "suffix", "land / territory", "-lant"), gen("-en", "suffix", "dative-plural ethnonym", "-en")],
                "frontier_march": [gen("-march", "suffix", "border march", "-march", "frontier"), gen("-wart", "suffix", "frontier ward", "-wart", "frontier")],
                "valley_basin": [gen("-tal", "suffix", "valley", "-tal"), gen("-ouwe", "suffix", "river-meadow / basin", "-ouwe"), gen("-velt", "suffix", "plain / field", "-velt"), gen("-walt", "suffix", "forest district", "-walt")],
            },
        },
        "high_german": {
            "county_basis_preference": ["capital_seat", "pagus_district", "frontier_march", "ethnonym_land"],
            "areal_generics": {
                "district_pagus": [gen("-gau", "suffix", "Gau / pagus", "-gouwe"), gen("-grafeschaft", "suffix", "county", "-gouwe")],
                "ethnonym_land": [gen("-lant", "suffix", "land", "-lant"), gen("-en", "suffix", "dative-plural ethnonym", "-en")],
                "frontier_march": [gen("-mark", "suffix", "border march", "-march", "frontier")],
                "valley_basin": [gen("-tal", "suffix", "valley", "-tal"), gen("-au", "suffix", "river-meadow", "-ouwe"), gen("-feld", "suffix", "plain", "-velt"), gen("-wald", "suffix", "forest", "-walt")],
            },
        },
        "low_german_dutch": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-go", "suffix", "Gau / district", "-gouwe"), gen("-ambacht", "suffix", "district / jurisdiction", "-gouwe")],
                "ethnonym_land": [gen("-land", "suffix", "land", "-lant"), gen("-en", "suffix", "plural ethnonym", "-en")],
                "frontier_march": [gen("-mark", "suffix", "march", "-march", "frontier")],
                "valley_basin": [gen("-broek", "suffix", "marshland", "-ouwe"), gen("-veld", "suffix", "plain", "-velt"), gen("-woud", "suffix", "forest", "-walt")],
            },
        },
        "anglo_saxon": {
            "county_basis_preference": ["pagus_district", "ethnonym_land", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-scir", "suffix", "shire / county", "-gouwe"), gen("-sæte", "suffix", "settlers / district", "-en")],
                "ethnonym_land": [gen("-land", "suffix", "land", "-lant"), gen("-seaxe", "suffix", "Saxons", "-sachsen"), gen("-ingas", "suffix", "people of", "-ingen")],
                "frontier_march": [gen("-mearc", "suffix", "march / border", "-march", "frontier")],
                "valley_basin": [gen("-dæl", "suffix", "dale / valley", "-tal"), gen("-feld", "suffix", "field / plain", "-velt"), gen("-weald", "suffix", "forest", "-walt")],
            },
        },
        "north_germanic": {
            "county_basis_preference": ["ethnonym_land", "pagus_district", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-fylki", "suffix", "folk-district / county", "-gouwe"), gen("-herað", "suffix", "hundred / district", "-gouwe"), gen("-syssel", "suffix", "shire", "-gouwe")],
                "ethnonym_land": [gen("-land", "suffix", "land", "-lant"), gen("-ríki", "suffix", "realm / district", "-rîch")],
                "frontier_march": [gen("-mörk", "suffix", "borderland / forest march", "-march", "frontier")],
                "valley_basin": [gen("-dalr", "suffix", "valley", "-tal"), gen("-fjörðr", "suffix", "fjord", "-vôrt", "sea_coast"), gen("-vík", "suffix", "bay", "-wîk", "sea_coast")],
            },
        },
        "occitano_catalan": {
            "county_basis_preference": ["capital_seat", "pagus_district", "frontier_march", "ethnonym_land"],
            "areal_generics": {
                "district_pagus": [gen("-ès", "suffix", "Latin -ensis district (Barcelonès, Penedès)", "-ês"), gen("-à", "suffix", "Latin -anus district (Empordà)", "-gouwe"), gen("Vegueria de ", "prefix", "vegueria", "-gouwe")],
                "ethnonym_land": [gen("Terra de ", "prefix", "land of", "-lant"), gen("-ia", "suffix", "regional territory", "-îe")],
                "frontier_march": [gen("Marca de ", "prefix", "border march", "-march", "frontier")],
                "valley_basin": [gen("Vall de ", "prefix", "valley of", "-tal"), gen("Pla de ", "prefix", "plain of", "-velt")],
            },
        },
        "gallo_romance": {
            "county_basis_preference": ["capital_seat", "pagus_district", "frontier_march", "ethnonym_land"],
            "areal_generics": {
                "district_pagus": [gen("-ois", "suffix", "Latin -ensis pagus (Valois, Artois)", "-eis"), gen("-ais", "suffix", "Latin -ensis pagus (Orléanais)", "-eis"), gen("Pays de ", "prefix", "pagus / country of", "-gouwe")],
                "ethnonym_land": [gen("-ie", "suffix", "regional territory", "-îe"), gen("Terre de ", "prefix", "land of", "-lant")],
                "frontier_march": [gen("Marche de ", "prefix", "border march", "-march", "frontier")],
                "valley_basin": [gen("Val de ", "prefix", "valley of", "-tal"), gen("Champagne", "standalone", "open plain", "-velt")],
            },
        },
        "ibero_romance": {
            "county_basis_preference": ["capital_seat", "pagus_district", "frontier_march", "ethnonym_land"],
            "areal_generics": {
                "district_pagus": [gen("Tierra de ", "prefix", "district / land of", "-gouwe"), gen("Alfoz de ", "prefix", "jurisdiction of", "-gouwe")],
                "ethnonym_land": [gen("-ia", "suffix", "region", "-îe"), gen("-es", "suffix", "plural regional", "-en")],
                "frontier_march": [gen("Marca de ", "prefix", "march", "-march", "frontier"), gen("Extremadura", "standalone", "frontier land", "-march", "frontier")],
                "valley_basin": [gen("Valle de ", "prefix", "valley", "-tal"), gen("Campo de ", "prefix", "plain / field", "-velt")],
            },
        },
        "italo_romance": {
            "county_basis_preference": ["capital_seat", "pagus_district", "frontier_march", "ethnonym_land"],
            "areal_generics": {
                "district_pagus": [gen("-ese", "suffix", "Latin -ensis territory", "-ês"), gen("Contado di ", "prefix", "county of", "-gouwe")],
                "ethnonym_land": [gen("-ia", "suffix", "province / land (Lombardia)", "-îe"), gen("Terra di ", "prefix", "land of", "-lant")],
                "frontier_march": [gen("Marca di ", "prefix", "march", "-march", "frontier")],
                "valley_basin": [gen("Val di ", "prefix", "valley", "-tal"), gen("Piana di ", "prefix", "plain", "-velt")],
            },
        },
        "eastern_romance": {
            "county_basis_preference": ["pagus_district", "ethnonym_land", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Țara ", "prefix", "land / district (terra)", "-lant"), gen("Ținutul ", "prefix", "district", "-gouwe")],
                "ethnonym_land": [gen("Țara ", "prefix", "land of", "-lant")],
                "frontier_march": [gen("Marginea ", "prefix", "borderland", "-march", "frontier")],
                "valley_basin": [gen("Valea ", "prefix", "valley", "-tal"), gen("Câmpia ", "prefix", "plain", "-velt")],
            },
        },
        "latin_classical": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-ensis", "suffix", "pagus / territory of", "-gouwe"), gen("Pagus ", "prefix", "rural district", "-gouwe")],
                "ethnonym_land": [gen("-ia", "suffix", "country / province", "-jen"), gen("Terra ", "prefix", "land", "-lant")],
                "frontier_march": [gen("Limes ", "prefix", "frontier", "-march", "frontier"), gen("Marca ", "prefix", "march", "-march", "frontier")],
                "valley_basin": [gen("Vallis ", "prefix", "valley", "-tal"), gen("Campus ", "prefix", "plain", "-velt")],
            },
        },
        "goidelic": {
            "county_basis_preference": ["ethnonym_land", "pagus_district", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Tír ", "prefix", "land / territory", "-lant"), gen("Túath ", "prefix", "tribal territory", "-gouwe")],
                "ethnonym_land": [gen("Uí ", "prefix", "descendants / clan land", "-en"), gen("Dal ", "prefix", "portion / tribe", "-lant")],
                "frontier_march": [gen("Mairc ", "prefix", "borderland", "-march", "frontier")],
                "valley_basin": [gen("Gleann ", "prefix", "glen / valley", "-tal"), gen("Magh ", "prefix", "plain", "-velt")],
            },
        },
        "brythonic": {
            "county_basis_preference": ["ethnonym_land", "pagus_district", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Bro ", "prefix", "country / district", "-gouwe"), gen("Cantref ", "prefix", "hundred / county", "-gouwe")],
                "ethnonym_land": [gen("Gwlad ", "prefix", "land / country", "-lant"), gen("Pou ", "prefix", "pagus / land", "-gouwe")],
                "frontier_march": [gen("Goror ", "prefix", "border march", "-march", "frontier")],
                "valley_basin": [gen("Dyffryn ", "prefix", "valley", "-tal"), gen("Glyn ", "prefix", "glen", "-tal")],
            },
        },
        "hellenic": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-ia", "suffix", "region / eparchy", "-îe"), gen("-itis", "suffix", "district of", "-gouwe")],
                "ethnonym_land": [gen("-ia", "suffix", "country / province", "-jen")],
                "frontier_march": [gen("Kleisoura ", "prefix", "frontier pass / march", "-march", "frontier"), gen("Akra ", "prefix", "borderland", "-wart", "frontier")],
                "valley_basin": [gen("Koilas ", "prefix", "valley", "-tal"), gen("Pedias ", "prefix", "plain", "-velt")],
            },
        },
        "west_slavic_lechitic": {
            "county_basis_preference": ["capital_seat", "ethnonym_land", "pagus_district", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Ziemia ", "prefix", "land / county", "-lant"), gen("-sko", "suffix", "district of", "-gouwe")],
                "ethnonym_land": [gen("-anie", "suffix", "people / tribe", "-en"), gen("-ia", "suffix", "regional land", "-en")],
                "frontier_march": [gen("Krajna", "standalone", "borderland / march", "-march", "frontier")],
                "valley_basin": [gen("Dolina ", "prefix", "valley", "-tal"), gen("Pole ", "prefix", "plain / field", "-velt")],
            },
        },
        "west_slavic_czech_slovak": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Kraj ", "prefix", "region / county", "-gouwe"), gen("-sko", "suffix", "territory of", "-gouwe")],
                "ethnonym_land": [gen("Země ", "prefix", "land of", "-lant"), gen("-any", "suffix", "people / dwellers", "-en")],
                "frontier_march": [gen("Stráž ", "prefix", "frontier watch", "-wart", "frontier")],
                "valley_basin": [gen("Údolí ", "prefix", "valley", "-tal"), gen("Pole ", "prefix", "plain", "-velt")],
            },
        },
        "south_slavic": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Župa ", "prefix", "county / župa", "-gouwe"), gen("-ina", "suffix", "territory / land", "-lant")],
                "ethnonym_land": [gen("Zemlja ", "prefix", "land of", "-lant"), gen("-ska", "suffix", "land of", "-en")],
                "frontier_march": [gen("Krajina", "standalone", "frontier march", "-march", "frontier")],
                "valley_basin": [gen("Polje", "suffix", "field / karst plain", "-velt"), gen("Dolina ", "prefix", "valley", "-tal")],
            },
        },
        "east_slavic": {
            "county_basis_preference": ["capital_seat", "ethnonym_land", "pagus_district", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Volost ", "prefix", "district / volost", "-gouwe"), gen("Zemlya ", "prefix", "land / principality", "-lant")],
                "ethnonym_land": [gen("-shchina", "suffix", "territory of", "-lant"), gen("-yane", "suffix", "tribe / people", "-en")],
                "frontier_march": [gen("Okraina", "standalone", "borderland / march", "-march", "frontier")],
                "valley_basin": [gen("Pole", "suffix", "plain / steppe", "-velt"), gen("Polesye", "standalone", "woodland basin", "-walt")],
            },
        },
        "baltic": {
            "county_basis_preference": ["ethnonym_land", "pagus_district", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-uva", "suffix", "regional territory", "-gouwe"), gen("Žemė ", "prefix", "land / district", "-lant")],
                "ethnonym_land": [gen("-ija", "suffix", "tribal land", "-lant"), gen("-ai", "suffix", "plural tribal", "-en")],
                "frontier_march": [gen("Krašts ", "prefix", "borderland", "-march", "frontier")],
                "valley_basin": [gen("-laukas", "suffix", "field / clearing", "-velt"), gen("-giria", "suffix", "forest", "-walt")],
            },
        },
        "magyar": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-megye", "suffix", "county / comitatus", "-gouwe"), gen("-vidék", "suffix", "region / district", "-gouwe")],
                "ethnonym_land": [gen("-föld", "suffix", "land / territory", "-lant"), gen("-ország", "suffix", "country / realm", "-lant")],
                "frontier_march": [gen("Őr-", "prefix", "frontier guard", "-wart", "frontier"), gen("-gyepű", "suffix", "border march", "-march", "frontier")],
                "valley_basin": [gen("-völgy", "suffix", "valley", "-tal"), gen("-mező", "suffix", "plain / field", "-velt"), gen("-erdő", "suffix", "forest", "-walt")],
            },
        },
        "finnic": {
            "county_basis_preference": ["ethnonym_land", "pagus_district", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-maa", "suffix", "land / province", "-lant"), gen("-kunta", "suffix", "district / county", "-gouwe")],
                "ethnonym_land": [gen("-maa", "suffix", "tribal land", "-lant")],
                "frontier_march": [gen("-raja", "suffix", "border", "-march", "frontier")],
                "valley_basin": [gen("-järvi", "suffix", "lake district", "-sê"), gen("-joki", "suffix", "river basin", "-ouwe")],
            },
        },
        "volga_permian": {
            "county_basis_preference": ["ethnonym_land", "pagus_district", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-mu", "suffix", "land / territory", "-lant"), gen("-el", "suffix", "country / district", "-gouwe")],
                "ethnonym_land": [gen("-mu", "suffix", "tribal land", "-lant")],
                "frontier_march": [gen("-dor", "suffix", "edge / border", "-march", "frontier")],
                "valley_basin": [gen("-va", "suffix", "water / river basin", "-ouwe"), gen("-yur", "suffix", "forest highland", "-walt")],
            },
        },
        "sami": {
            "county_basis_preference": ["ethnonym_land", "pagus_district", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-eatnam", "suffix", "land / district", "-lant"), gen("-siida", "suffix", "community territory", "-gouwe")],
                "ethnonym_land": [gen("-eatnam", "suffix", "tribal land", "-lant")],
                "frontier_march": [gen("-rádji", "suffix", "borderland", "-march", "frontier")],
                "valley_basin": [gen("-vuopmi", "suffix", "valley / woodland", "-tal"), gen("-duottar", "suffix", "fells / tundra", "-velt")],
            },
        },
        "arabic": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Kura ", "prefix", "district / county", "-gouwe"), gen("Iqlim ", "prefix", "province / district", "-gouwe")],
                "ethnonym_land": [gen("Bilad ", "prefix", "land / country of", "-lant"), gen("Ard ", "prefix", "land of", "-lant"), gen("Diyar ", "prefix", "tribal abode of", "-lant")],
                "frontier_march": [gen("Thaghr ", "prefix", "frontier march", "-march", "frontier"), gen("Ribat ", "prefix", "frontier garrison", "-wart", "frontier")],
                "valley_basin": [gen("Wadi ", "prefix", "valley / wadi", "-tal"), gen("Sahl ", "prefix", "plain", "-velt"), gen("Jabal ", "prefix", "mountain district", "-berch")],
            },
        },
        "berber": {
            "county_basis_preference": ["ethnonym_land", "capital_seat", "pagus_district", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Tamazirt ", "prefix", "country / district", "-lant")],
                "ethnonym_land": [gen("Ait ", "prefix", "clan / people of", "-en"), gen("Ida ", "prefix", "sons / tribe of", "-en")],
                "frontier_march": [gen("Tizi ", "prefix", "mountain pass / march", "-march", "frontier")],
                "valley_basin": [gen("Asif ", "prefix", "river valley", "-tal"), gen("Adrar ", "prefix", "mountain range", "-berch")],
            },
        },
        "egyptian_coptic": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Tosh ", "prefix", "nome / district", "-gouwe"), gen("Kah ", "prefix", "land / district", "-lant")],
                "ethnonym_land": [gen("Kah ", "prefix", "land", "-lant")],
                "frontier_march": [gen("Tosh ", "prefix", "frontier nome", "-march", "frontier")],
                "valley_basin": [gen("Iaro ", "prefix", "river / canal basin", "-ouwe"), gen("Shai ", "prefix", "oasis / basin", "-ouwe")],
            },
        },
        "aramaic_hebrew": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Beth ", "prefix", "house / district of", "-gouwe"), gen("Galil ", "prefix", "circuit / district", "-gouwe")],
                "ethnonym_land": [gen("Eretz ", "prefix", "land of", "-lant"), gen("Ar'a ", "prefix", "land of", "-lant")],
                "frontier_march": [gen("Gevul ", "prefix", "borderland", "-march", "frontier")],
                "valley_basin": [gen("Emek ", "prefix", "valley", "-tal"), gen("Sharon ", "prefix", "coastal plain", "-velt")],
            },
        },
        "ethiopic_cushitic": {
            "county_basis_preference": ["pagus_district", "ethnonym_land", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Medr ", "prefix", "land / province", "-lant"), gen("Awraja ", "prefix", "district", "-gouwe")],
                "ethnonym_land": [gen("Bete ", "prefix", "house / tribal land", "-lant")],
                "frontier_march": [gen("Dar ", "prefix", "borderland", "-march", "frontier")],
                "valley_basin": [gen("Amba ", "prefix", "highland plateau", "-berch"), gen("Qolla ", "prefix", "lowland valley", "-tal")],
            },
        },
        "east_bantu_swahili": {
            "county_basis_preference": ["capital_seat", "ethnonym_land", "pagus_district", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("U-", "prefix", "land / territory of", "-lant"), gen("Mji ", "prefix", "city-state territory", "-gouwe")],
                "ethnonym_land": [gen("U-", "prefix", "tribal territory", "-lant")],
                "frontier_march": [gen("Mpaka ", "prefix", "borderland", "-march", "frontier")],
                "valley_basin": [gen("Pwani ", "prefix", "coastland", "-lant", "sea_coast"), gen("Bonde ", "prefix", "valley", "-tal")],
            },
        },
        "west_central_african": {
            "county_basis_preference": ["ethnonym_land", "capital_seat", "pagus_district", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-dugu", "suffix", "land / territory", "-lant"), gen("-kafu", "suffix", "district / chiefdom", "-gouwe"), gen("Kasar ", "prefix", "land of (Hausa)", "-lant")],
                "ethnonym_land": [gen("-dugu", "suffix", "clan land", "-lant"), gen("-koro", "suffix", "old homeland", "-lant")],
                "frontier_march": [gen("-danka", "suffix", "frontier", "-march", "frontier")],
                "valley_basin": [gen("-ba", "suffix", "great river basin", "-ouwe"), gen("-kuru", "suffix", "hill country", "-berch")],
            },
        },
        "iranian": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-rustaq", "suffix", "rural district", "-gouwe"), gen("-shahr", "suffix", "province / seat", "-gouwe")],
                "ethnonym_land": [gen("-stan", "suffix", "land / country of", "-lant"), gen("-an", "suffix", "plural territorial", "-en")],
                "frontier_march": [gen("-marz", "suffix", "frontier march", "-march", "frontier")],
                "valley_basin": [gen("-dasht", "suffix", "plain / steppe", "-velt"), gen("-darreh", "suffix", "valley", "-tal"), gen("-rud", "suffix", "river basin", "-ouwe")],
            },
        },
        "turkic": {
            "county_basis_preference": ["ethnonym_land", "capital_seat", "pagus_district", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-el", "suffix", "realm / district", "-lant"), gen("-yurt", "suffix", "homeland / appanage", "-gouwe")],
                "ethnonym_land": [gen("-eli", "suffix", "land of (people)", "-lant"), gen("-lar", "suffix", "tribal plural", "-en")],
                "frontier_march": [gen("-uç", "suffix", "frontier march", "-march", "frontier")],
                "valley_basin": [gen("-yazı", "suffix", "plain / steppe", "-velt"), gen("-dere", "suffix", "valley", "-tal"), gen("-su", "suffix", "river basin", "-ouwe")],
            },
        },
        "oghur": {
            "county_basis_preference": ["ethnonym_land", "capital_seat", "pagus_district", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-el", "suffix", "district / land", "-lant")],
                "ethnonym_land": [gen("-el", "suffix", "tribal land", "-lant")],
                "frontier_march": [gen("-čik", "suffix", "border", "-march", "frontier")],
                "valley_basin": [gen("-şyv", "suffix", "river basin", "-ouwe"), gen("-uj", "suffix", "plain / steppe", "-velt")],
            },
        },
        "mongolic": {
            "county_basis_preference": ["ethnonym_land", "pagus_district", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-aimag", "suffix", "tribal district", "-gouwe"), gen("-nutug", "suffix", "pastureland / homeland", "-lant")],
                "ethnonym_land": [gen("-ulus", "suffix", "people / domain", "-lant"), gen("-ud", "suffix", "tribal plural", "-en")],
                "frontier_march": [gen("-khyazgaar", "suffix", "frontier", "-march", "frontier")],
                "valley_basin": [gen("-tala", "suffix", "steppe / plain", "-velt"), gen("-gol", "suffix", "river basin", "-ouwe"), gen("-uul", "suffix", "mountain district", "-berch")],
            },
        },
        "tungusic": {
            "county_basis_preference": ["ethnonym_land", "pagus_district", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-golo", "suffix", "circuit / province", "-gouwe"), gen("-ba", "suffix", "territory / place", "-lant")],
                "ethnonym_land": [gen("-aimak", "suffix", "tribe / clan land", "-lant")],
                "frontier_march": [gen("-jase", "suffix", "frontier border", "-march", "frontier")],
                "valley_basin": [gen("-bira", "suffix", "river basin", "-ouwe"), gen("-alin", "suffix", "mountain range", "-berch")],
            },
        },
        "khitan": {
            "county_basis_preference": ["pagus_district", "capital_seat", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-zhou", "suffix", "prefecture (Liao 州)", "-gouwe"), gen("-ordo", "suffix", "camp-district", "-gouwe")],
                "ethnonym_land": [gen("-bu", "suffix", "tribal division", "-lant")],
                "frontier_march": [gen("-bian", "suffix", "frontier", "-march", "frontier")],
                "valley_basin": [gen("-muren", "suffix", "river basin", "-ouwe"), gen("-tala", "suffix", "steppe plain", "-velt")],
            },
        },
        "armenian": {
            "county_basis_preference": ["pagus_district", "capital_seat", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-gavar", "suffix", "canton / county", "-gouwe"), gen("-ashkharh", "suffix", "province / land", "-lant")],
                "ethnonym_land": [gen("-ik", "suffix", "regional/tribal district", "-en"), gen("-k'", "suffix", "plural territorial", "-en")],
                "frontier_march": [gen("-bdeshkhut'yun", "suffix", "march / borderland", "-march", "frontier")],
                "valley_basin": [gen("-dzor", "suffix", "gorge / valley", "-tal"), gen("-dasht", "suffix", "plain", "-velt")],
            },
        },
        "kartvelian": {
            "county_basis_preference": ["pagus_district", "ethnonym_land", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-eti", "suffix", "land / province of", "-lant"), gen("-khevi", "suffix", "valley district", "-tal")],
                "ethnonym_land": [gen("-eti", "suffix", "tribal land (Kakheti, Imereti)", "-lant")],
                "frontier_march": [gen("-saeristavo", "suffix", "border duchy/march", "-march", "frontier")],
                "valley_basin": [gen("-khevi", "suffix", "gorge / valley", "-tal"), gen("-veli", "suffix", "plain", "-velt")],
            },
        },
        "albanian": {
            "county_basis_preference": ["pagus_district", "ethnonym_land", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-i", "suffix", "regional territory", "-îe"), gen("Krahina ", "prefix", "region / district", "-gouwe")],
                "ethnonym_land": [gen("-ia", "suffix", "land of", "-îe")],
                "frontier_march": [gen("Kufiri ", "prefix", "borderland", "-march", "frontier")],
                "valley_basin": [gen("Fusha ", "prefix", "plain", "-velt"), gen("Lugina ", "prefix", "valley", "-tal")],
            },
        },
        "basque": {
            "county_basis_preference": ["pagus_district", "ethnonym_land", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-herri", "suffix", "country / district", "-lant"), gen("-aldea", "suffix", "region / side", "-gouwe")],
                "ethnonym_land": [gen("-herri", "suffix", "people's land", "-lant")],
                "frontier_march": [gen("-muga", "suffix", "border / march", "-march", "frontier")],
                "valley_basin": [gen("-ibar", "suffix", "valley", "-tal"), gen("-mendi", "suffix", "mountain district", "-berch")],
            },
        },
        "indo_aryan": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-desha", "suffix", "country / district", "-lant"), gen("-mandala", "suffix", "circle / province", "-gouwe"), gen("-vishaya", "suffix", "district", "-gouwe")],
                "ethnonym_land": [gen("-rashtra", "suffix", "realm / country", "-lant"), gen("-sthana", "suffix", "land of", "-lant")],
                "frontier_march": [gen("-anta", "suffix", "borderland", "-march", "frontier")],
                "valley_basin": [gen("-doab", "suffix", "interfluve / riverland", "-ouwe"), gen("-ghat", "suffix", "pass / hills", "-tal")],
            },
        },
        "dravidian": {
            "county_basis_preference": ["pagus_district", "capital_seat", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-nadu", "suffix", "country / county (nāḍu)", "-gouwe"), gen("-mandalam", "suffix", "province", "-lant")],
                "ethnonym_land": [gen("-nadu", "suffix", "land of", "-lant")],
                "frontier_march": [gen("-ellai", "suffix", "borderland", "-march", "frontier")],
                "valley_basin": [gen("-malai", "suffix", "hill country", "-berch"), gen("-karai", "suffix", "coast / riverbank", "-ouwe")],
            },
        },
        "tibetic": {
            "county_basis_preference": ["pagus_district", "ethnonym_land", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-yul", "suffix", "land / district (ཡུལ)", "-lant"), gen("-ru", "suffix", "horn / wing district", "-gouwe")],
                "ethnonym_land": [gen("-yul", "suffix", "homeland of", "-lant")],
                "frontier_march": [gen("-mtha'", "suffix", "frontier / borderland", "-march", "frontier")],
                "valley_basin": [gen("-lung", "suffix", "valley", "-tal"), gen("-thang", "suffix", "plain / plateau", "-velt"), gen("-chu", "suffix", "river basin", "-ouwe")],
            },
        },
        "burmese_qiangic": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-pyi", "suffix", "country / district", "-lant"), gen("-myo", "suffix", "township / district", "-gouwe")],
                "ethnonym_land": [gen("-pyi", "suffix", "land of", "-lant")],
                "frontier_march": [gen("-ne", "suffix", "border territory", "-march", "frontier")],
                "valley_basin": [gen("-myit", "suffix", "river basin", "-ouwe"), gen("-taung", "suffix", "hill district", "-berch")],
            },
        },
        "sinosphere_chinese": {
            "county_basis_preference": ["sinosphere_prefecture", "capital_seat", "pagus_district", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("州 (-zhou)", "suffix", "prefecture / zhou", "-gouwe"), gen("郡 (-jun)", "suffix", "commandery / jun", "-gouwe"), gen("府 (-fu)", "suffix", "superior prefecture / fu", "-hôfstat")],
                "ethnonym_land": [gen("國 (-guo)", "suffix", "state / land", "-lant")],
                "frontier_march": [gen("關 (-guan)", "suffix", "frontier pass", "-march", "frontier"), gen("鎮 (-zhen)", "suffix", "garrison command", "-wart", "frontier")],
                "valley_basin": [gen("川 (-chuan)", "suffix", "river-plain / basin", "-ouwe"), gen("原 (-yuan)", "suffix", "plain / plateau", "-velt")],
            },
        },
        "korean": {
            "county_basis_preference": ["sinosphere_prefecture", "capital_seat", "pagus_district", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("州 (-ju)", "suffix", "prefecture / ju", "-gouwe"), gen("郡 (-gun)", "suffix", "county / gun", "-gouwe"), gen("府 (-bu)", "suffix", "prefecture / bu", "-hôfstat")],
                "ethnonym_land": [gen("道 (-do)", "suffix", "circuit / province", "-lant")],
                "frontier_march": [gen("鎮 (-jin)", "suffix", "frontier garrison", "-wart", "frontier")],
                "valley_basin": [gen("川 (-cheon)", "suffix", "stream basin", "-ouwe"), gen("野 (-ya)", "suffix", "plain", "-velt")],
            },
        },
        "japonic": {
            "county_basis_preference": ["sinosphere_prefecture", "pagus_district", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("國 (-kuni)", "suffix", "province / kuni", "-lant"), gen("郡 (-gun / -kōri)", "suffix", "district / county", "-gouwe")],
                "ethnonym_land": [gen("國 (-kuni)", "suffix", "country / province", "-lant")],
                "frontier_march": [gen("關 (-seki)", "suffix", "barrier / march", "-march", "frontier")],
                "valley_basin": [gen("原 (-hara)", "suffix", "plain / moor", "-velt"), gen("谷 (-tani)", "suffix", "valley", "-tal")],
            },
        },
        "viet": {
            "county_basis_preference": ["sinosphere_prefecture", "capital_seat", "pagus_district", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Châu ", "prefix", "prefecture (州)", "-gouwe"), gen("Phủ ", "prefix", "superior prefecture (府)", "-hôfstat")],
                "ethnonym_land": [gen("Đất ", "prefix", "land of", "-lant")],
                "frontier_march": [gen("Trấn ", "prefix", "frontier command (鎮)", "-march", "frontier")],
                "valley_basin": [gen("Đồng ", "prefix", "plain / delta", "-velt"), gen("Sông ", "prefix", "river basin", "-ouwe")],
            },
        },
        "tai_hmong": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Mueang ", "prefix", "polity / valley principality", "-gouwe")],
                "ethnonym_land": [gen("Mueang ", "prefix", "land / polity of", "-lant")],
                "frontier_march": [gen("Dan ", "prefix", "border post", "-wart", "frontier")],
                "valley_basin": [gen("Thung ", "prefix", "plain / basin", "-velt"), gen("Nam ", "prefix", "river basin", "-ouwe")],
            },
        },
        "mon_khmer": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Srok ", "prefix", "district / country", "-gouwe"), gen("Pramana ", "prefix", "province", "-gouwe")],
                "ethnonym_land": [gen("Dey ", "prefix", "land / territory", "-lant")],
                "frontier_march": [gen("Preah ", "prefix", "frontier march", "-march", "frontier")],
                "valley_basin": [gen("Tonle ", "prefix", "great river/lake basin", "-ouwe"), gen("Veal ", "prefix", "plain", "-velt")],
            },
        },
        "austronesian": {
            "county_basis_preference": ["capital_seat", "pagus_district", "ethnonym_land", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("Tanah ", "prefix", "land / territory", "-lant"), gen("Negeri ", "prefix", "polity / district", "-gouwe"), gen("Bumi ", "prefix", "land / realm", "-lant")],
                "ethnonym_land": [gen("Tanah ", "prefix", "homeland of", "-lant")],
                "frontier_march": [gen("Rantau ", "prefix", "frontier / outer river-reach", "-march", "frontier")],
                "valley_basin": [gen("Lembah ", "prefix", "valley", "-tal"), gen("Pulau ", "prefix", "island district", "-insel", "sea_coast")],
            },
        },
        "ainu": {
            "county_basis_preference": ["ethnonym_land", "pagus_district", "capital_seat", "frontier_march"],
            "areal_generics": {
                "district_pagus": [gen("-mosir", "suffix", "land / island / country", "-lant"), gen("-kotan", "suffix", "settlement territory", "-gouwe")],
                "ethnonym_land": [gen("-mosir", "suffix", "homeland", "-lant")],
                "frontier_march": [gen("-esir", "suffix", "headland / border", "-march", "frontier")],
                "valley_basin": [gen("-pet", "suffix", "river basin", "-ouwe"), gen("-nai", "suffix", "stream valley", "-tal")],
            },
        },
    }


def derive_tarraconian_adjective(name, basis="areal"):
    """
    Deterministic Tarraconian Chancellery adjective generator (-er / -isch / -sch)
    aligned with tarraconian_titles_1059.md and tarraconian_linguistics_guide.md.
    """
    n = name.strip()
    if not n:
        return ""
    # Curated canonical irregulars
    irregulars = {
        "Rôm": "Rômisch",
        "Trîr": "Trîrer",
        "Köln": "Kölner",
        "Ungern": "Ungerner",
        "Engellant": "Englisch",
        "Vrancrîch": "Vrankisch",
        "Ôsterrîch": "Ôsterrîchisch",
        "Bôtlant": "Bôtisch",
        "Lombardîe": "Lombardisch",
        "Normandîe": "Normannisch",
    }
    if n in irregulars:
        return irregulars[n]

    low = n.lower()

    # Rule 1: Seat/city metonyms ending in consonant or -e -> indeclinable -er
    if basis == "seat":
        if low.endswith("er"):
            return n
        if low.endswith("e"):
            return n[:-1] + "er"
        return n + "er"

    # Rule 2: Territorial compounds ending in -lant / -velt / -walt -> -sch
    if low.endswith(("lant", "velt", "walt")):
        return n + "sch"

    # Rule 3: Romance/Latinate -jen / -îe -> drop suffix + -isch
    if low.endswith("jen") and len(n) > 4:
        return n[:-3] + "isch"
    if low.endswith("îe") and len(n) > 3:
        return n[:-2] + "isch"

    # Rule 4: Vowel-final -a / -â / -ô / -û / -i -> -sch
    if low.endswith(("a", "â", "o", "ô", "u", "û", "i", "î")):
        return n + "sch"

    # Rule 5: Long vowel + -n / -w (Pagân, Âfrikân, Kîew) -> -sch
    if re.search(r"[âêîôû][nw]$", low) or low.endswith("ew"):
        return n + "sch"

    # Rule 6: Plural/ethnonymic -en / -ern / -e -> strip -en / -n / -e + -isch
    if low.endswith("ern") and len(n) > 4:
        return n[:-1] + "isch"
    if low.endswith("en") and len(n) > 4:
        return n[:-2] + "isch"
    if low.endswith("e") and len(n) > 3:
        return n[:-1] + "isch"

    # Rule 7: Default consonant-final areal stem -> -isch
    return n + "isch"


def main():
    cb = load_json("data/ck3_culture_to_iso_and_generics.json")
    cb_families = cb["morphology_families"]
    areal_specs = build_family_areal_specs()

    # Verify strict 1:1 parity across all 52 morphology families
    missing = set(cb_families.keys()) - set(areal_specs.keys())
    extra = set(areal_specs.keys()) - set(cb_families.keys())
    assert not missing and not extra, f"Family parity mismatch! missing={missing}, extra={extra}"

    merged_families = {}
    for fam_key in sorted(cb_families.keys()):
        merged_families[fam_key] = {
            "compound_order": cb_families[fam_key]["compound_order"],
            "county_basis_preference": areal_specs[fam_key]["county_basis_preference"],
            "areal_generics": areal_specs[fam_key]["areal_generics"],
        }

    # Test canonical adjective derivations
    fixtures = [
        ("Norderlant", "areal", "Norderlantsch"),
        ("Middenvelt", "areal", "Middenveltsch"),
        ("Gâna", "areal", "Gânasch"),
        ("Pagân", "areal", "Pagânsch"),
        ("Kîew", "areal", "Kîewsch"),
        ("Vranken", "areal", "Vrankisch"),
        ("Beiern", "areal", "Beierisch"),
        ("Pôlen", "areal", "Pôlisch"),
        ("Illîrjen", "areal", "Illîrisch"),
        ("Lombardîe", "areal", "Lombardisch"),
        ("Trîr", "seat", "Trîrer"),
        ("Barzelône", "seat", "Barzelôner"),
        ("Sogdjên", "areal", "Sogdjênsch"),
    ]
    for stem, basis, expected in fixtures:
        got = derive_tarraconian_adjective(stem, basis)
        assert got == expected, f"Adjective fixture failed: ({stem}, {basis}) -> {got} != {expected}"

    output = {
        "metadata": {
            "schema_version": "1.0.0",
            "description": "Declarative supra-barony areal morphology, point-generic stripping, directional prefix, and Tarraconian adjective derivation table across all 52 CK3 morphology families.",
            "sources": [
                "data/ck3_culture_to_iso_and_generics.json",
                "data/tarraconian_phonotactics.yaml",
                "tarraconian_linguistics_guide.md",
                "tarraconian_descriptive_title_calques.md",
                "tarraconian_titles_1059.md",
            ],
            "total_morphology_families": len(merged_families),
            "parity_verified_with_culture_bridge": True,
        },
        "tarraconian_areal_formants": {
            "-gouwe": {
                "ipa": "ˈɡɔʊ.wə",
                "role": "pagus / Gau / prefecture / administrative district",
                "allowed_tiers": ["county", "duchy"],
                "gates": ["pagus_district", "sinosphere_prefecture", "collision_disambiguation"],
                "single_stem_compounding": True,
            },
            "-lant": {
                "ipa": "lant",
                "role": "ethnonymic territory / country / homeland (-yul, -stan, -föld, Tír, Bro, Ard)",
                "allowed_tiers": ["county", "duchy", "kingdom"],
                "gates": ["ethnonym_land", "regional_choronym"],
                "single_stem_compounding": True,
            },
            "-march": {
                "ipa": "marx",
                "role": "frontier military district / border march",
                "allowed_tiers": ["county", "duchy"],
                "gates": ["frontier"],
                "single_stem_compounding": True,
            },
            "-wart": {
                "ipa": "wart",
                "role": "frontier watch / border ward",
                "allowed_tiers": ["county"],
                "gates": ["frontier"],
                "single_stem_compounding": True,
            },
            "-tal": {
                "ipa": "taːl",
                "role": "river or mountain valley district",
                "allowed_tiers": ["county"],
                "gates": ["valley_basin", "oronym"],
                "single_stem_compounding": True,
            },
            "-ouwe": {
                "ipa": "ˈɔʊ.wə",
                "role": "river-meadow / waterland / basin",
                "allowed_tiers": ["county"],
                "gates": ["hydronym", "valley_basin"],
                "single_stem_compounding": True,
            },
            "-velt": {
                "ipa": "fɛlt",
                "role": "open plain / steppe / field district",
                "allowed_tiers": ["county", "duchy"],
                "gates": ["valley_basin", "topographic_feature"],
                "single_stem_compounding": True,
            },
            "-walt": {
                "ipa": "walt",
                "role": "forested upland / woodland district",
                "allowed_tiers": ["county"],
                "gates": ["topographic_feature"],
                "single_stem_compounding": True,
            },
            "-en": {
                "ipa": "ən",
                "role": "dative-plural ethnonymic territory (Sachsen, Vranken, Pôlen)",
                "allowed_tiers": ["county", "duchy", "kingdom"],
                "gates": ["ethnonym_land"],
                "single_stem_compounding": True,
            },
            "-ês": {
                "ipa": "eːs",
                "role": "Catalan/Occitan -ēnsis territorial derivative (Barcelonès, Penedès)",
                "allowed_tiers": ["county"],
                "gates": ["romance_substrate"],
                "single_stem_compounding": True,
            },
            "-eis": {
                "ipa": "ɛɪs",
                "role": "Old French -ois/-ais territorial derivative (Valois, Artois)",
                "allowed_tiers": ["county"],
                "gates": ["romance_substrate"],
                "single_stem_compounding": True,
            },
            "-îe": {
                "ipa": "ˈiː.ə",
                "role": "Romance/Greek -ia regional choronym (Lombardîe, Normandîe)",
                "allowed_tiers": ["county", "duchy", "kingdom"],
                "gates": ["romance_substrate", "hellenic_substrate"],
                "single_stem_compounding": True,
            },
            "-jen": {
                "ipa": "jən",
                "role": "Latinate -ia provincial choronym (Katalônjen, Persjen, Germânjen)",
                "allowed_tiers": ["duchy", "kingdom"],
                "gates": ["classical_province"],
                "single_stem_compounding": True,
            },
            "-rîch": {
                "ipa": "riːç",
                "role": "macro-realm / kingdom formant (Vrancrîch, Ôsterrîch)",
                "allowed_tiers": ["kingdom", "empire"],
                "gates": ["macro_realm"],
                "single_stem_compounding": True,
            },
        },
        "point_generic_stripping_rules": {
            "preserved_on_capital_seat_metonyms": [
                "burch", "stat", "munster", "veste", "stein", "hâven", "port",
                "marct", "clôster", "stifft", "castel", "hôfstat", "palz",
            ],
            "forbidden_on_independent_areal_counties": [
                "dorf", "hûs", "hûsen", "hof", "hôf", "kirchen", "zelle",
                "vurt", "furt", "brunn", "bache", "brücke", "meschit", "tempel",
            ],
            "strip_before_areal_rederivation": [
                "burch", "stat", "dorf", "hûs", "hûsen", "kirchen", "munster",
                "veste", "stein", "marct", "hâven", "port", "zelle", "vurt",
                "furt", "brunn", "clôster", "meschit", "tempel", "castel",
            ],
        },
        "directional_and_positional_prefixes": {
            "bearing_to_prefix": {
                "N": "Nort-",
                "NE": "Nort-",
                "NW": "Nort-",
                "S": "Sût-",
                "SE": "Sût-",
                "SW": "Sût-",
                "E": "Ôst-",
                "W": "West-",
            },
            "prefixes": {
                "Nort-": {"ipa": "nɔrt", "gloss": "north", "hyphenated_before_proper": False},
                "Sût-": {"ipa": "zuːt", "gloss": "south", "hyphenated_before_proper": False},
                "Ôst-": {"ipa": "oːst", "gloss": "east", "hyphenated_before_proper": False},
                "West-": {"ipa": "wɛst", "gloss": "west", "hyphenated_before_proper": False},
                "Ober-": {"ipa": "ˈoː.bər", "gloss": "upper (elevation / upriver)", "hyphenated_before_proper": False},
                "Nider-": {"ipa": "ˈniː.dər", "gloss": "lower (elevation / downriver)", "hyphenated_before_proper": False},
                "Middel-": {"ipa": "ˈmɪ.dəl", "gloss": "middle / central", "hyphenated_before_proper": False},
                "Alt-": {"ipa": "alt", "gloss": "old", "hyphenated_before_proper": False},
                "Nîe-": {"ipa": "niː.ə", "gloss": "new", "hyphenated_before_proper": False},
            },
        },
        "rank_and_chancellery_formulae": {
            "county": {
                "primary": "Magistrat",
                "romance_variant": "Veguerîe",
                "ecclesiastical": "Fürstbisdom",
                "prepositional_frame": "Magistrat van {name}",
                "no_double_marking_on_seat_metonym": True,
            },
            "duchy": {
                "primary": "Gubernat",
                "germanic_variant": "Herzogamt",
                "frontier_variant": "March",
                "ecclesiastical": "Erzbisdom",
                "prepositional_frame": "Gubernat van {name}",
            },
            "kingdom": {
                "primary": "Kûnincrich",
                "romance_variant": "Regenat",
                "prepositional_frame": "Kûnincrich van {name}",
            },
            "empire": {
                "primary": "Dat Imperi",
                "adjectival_frame": "Dat {adj} Imperi",
                "prepositional_frame": "Dat Imperi van {name}",
            },
        },
        "adjectival_derivation_rules": {
            "ordered_cascade": [
                {"priority": 1, "condition": "in canonical_irregulars", "action": "use irregular lookup"},
                {"priority": 2, "condition": "basis == 'seat' (capital city/castle metonym)", "action": "append -er (drop final -e; keep existing -er)"},
                {"priority": 3, "condition": "ends with -lant / -velt / -walt", "action": "append -sch (Norderlant -> Norderlantsch)"},
                {"priority": 4, "condition": "ends with -jen / -îe", "action": "strip -jen/-îe and append -isch (Illîrjen -> Illîrisch)"},
                {"priority": 5, "condition": "ends with vowel (a/â/o/ô/u/û/i/î)", "action": "append -sch (Gâna -> Gânasch)"},
                {"priority": 6, "condition": "ends with circumflex + n/w or -ew", "action": "append -sch (Pagân -> Pagânsch, Kîew -> Kîewsch)"},
                {"priority": 7, "condition": "ends with -ern / -en / -e", "action": "strip -n/-en/-e and append -isch (Beiern -> Beierisch, Pôlen -> Pôlisch)"},
                {"priority": 8, "condition": "default consonant-final areal stem", "action": "append -isch"},
            ],
            "canonical_irregulars": {
                "Rôm": "Rômisch",
                "Trîr": "Trîrer",
                "Köln": "Kölner",
                "Ungern": "Ungerner",
                "Engellant": "Englisch",
                "Vrancrîch": "Vrankisch",
                "Ôsterrîch": "Ôsterrîchisch",
                "Bôtlant": "Bôtisch",
                "Lombardîe": "Lombardisch",
                "Normandîe": "Normannisch",
            },
        },
        "morphology_families": merged_families,
    }

    out_path = os.path.join(ROOT, "data", "county_areal_morphology_table.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    sz_kb = os.path.getsize(out_path) / 1024.0
    print(f"Generated {out_path} ({sz_kb:.1f} KB) with {len(merged_families)} morphology families.")
    print("All 13 canonical adjective derivation fixtures PASSED.")


if __name__ == "__main__":
    main()
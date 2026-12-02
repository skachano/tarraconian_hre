#!/usr/bin/env python3
"""
extract_symbol_save_context.py
------------------------------
Phase 1 of the Tarraconian Title Symbol Generation Pipeline (v2).

Extracts seven save-grounded datasets from melted_save.ck3 without duplicating
existing province building/shrine data in data/barony_physical_and_event_context.json:

  1. data/save_ecclesiastical_context.json
  2. data/save_cultures_metadata.json
  3. data/save_dynasties_and_houses.json
  4. data/save_characters_867_1194.json
  5. data/title_sovereign_histories.json
  6. data/province_institutions_867_1194.json
  7. data/save_artifacts_867_1194.json (historically vetted relics, investiture seals,
     unique historical standards/regalia, legend chronicles, pilgrimage badges,
     and illustrious/famed heraldic-beast hunt trophies)

All outputs are deterministic (sorted keys, explicit tie-breakers) so repeated runs
produce byte-identical JSON files.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
DEFAULT_SAVE_PATH = Path("/var/tmp/ck3_audit/melted_save.ck3")

sys.path.insert(0, str(REPO_ROOT / "scripts"))
from ck3_name_decoder import clean_ck3_name, decode_ck3_personal_name  # noqa: E402

SENTINEL_NONE_U32 = 4294967295
TIER_PREFIXES = {
    "h_": "hegemony",
    "e_": "empire",
    "k_": "kingdom",
    "d_": "duchy",
    "c_": "county",
    "b_": "barony",
    "x_": "dynamic",
}
TIER_RANK = {"hegemony": 5, "empire": 4, "kingdom": 3, "duchy": 2, "county": 1, "barony": 0}

# Strict historical vetting tables for CK3 in-game artifacts
RELIC_TEMPLATES = {
    "pam_saint_relic_template",
    "christian_relic_template",
    "christian_artifact_template",
    "saintly_bones_template",
    "cross_template",
    "pam_holy_myron_template",
    "buddhism_relic_template",
    "buddhism_artifact_template",
    "islam_relic_template",
    "islam_artifact_template",
    "branch_hinduism_template",
    "branch_germanic_template",
    "branch_general_template",
    "religious_statue_template",
    "small_religious_carving_template",
}
HERALDIC_HUNT_BEASTS = {
    "stag", "hart", "deer", "boar", "bear", "wolf", "lion",
    "aurochs", "bison", "elk", "falcon", "eagle", "tiger", "leopard",
}
HISTORICAL_STANDARD_NAMES = {"derafsh kaviani"}
# Artifact types that have 0% historical chance of seeding a seal or title symbol
ZERO_ELIGIBILITY_ARTIFACT_TYPES = {
    "armor_mail", "armor_lamellar", "armor_laminar", "armor_scale", "armor_brigandine",
    "pas_darmes_spurs", "chest", "box", "cabinet", "urn", "bowl", "tun_barrel",
    "goblet", "tapestry", "miscellaneous_when_not_court", "tournament_favor",
    "ring", "necklace", "brooch", "brooch_pedestal", "elixir", "panacea",
    "bird_feather", "journal", "dagger", "spear", "bow", "composite", "mace",
    "axe", "hammer", "crossbow", "sword", "wall_shield",
}

_CK3_ONCLICK_TITLE_RE = re.compile(r"ONCLICK:TITLE,(\d+)")
_CK3_ONCLICK_PROV_RE = re.compile(r"ONCLICK:PROVINCE,(\d+)")
_CK3_MARKUP_RE = re.compile(
    r"\x15(?:ONCLICK|TOOLTIP):[^\s\x15]+\s*|\x15[A-Za-z0-9_]+;?\s*|\x15!"
)


def _clean_ck3_markup(text: str | None) -> str:
    if not text:
        return ""
    s = _CK3_MARKUP_RE.sub("", text)
    # Also strip bare fallback markup tokens if control byte was dropped
    s = re.sub(r"\b(?:ONCLICK|TOOLTIP):[A-Z_]+,\d+\s*", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _infer_template_religion(template: str | None) -> str | None:
    if not template:
        return None
    tl = template.lower()
    if any(k in tl for k in ("christian", "saint", "cross", "myron")):
        return "christianity_religion"
    if "islam" in tl:
        return "islam_religion"
    if "buddhis" in tl:
        return "buddhism_religion"
    if "hindu" in tl:
        return "hinduism_religion"
    if "germanic" in tl:
        return "germanic_religion"
    return None


def log(msg: str) -> None:
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def parse_date_tuple(d_str: str | None) -> tuple[int, int, int]:
    if not d_str:
        return (0, 0, 0)
    parts = d_str.split(".")
    try:
        y = int(parts[0]) if len(parts) > 0 else 0
        m = int(parts[1]) if len(parts) > 1 else 1
        d = int(parts[2]) if len(parts) > 2 else 1
        return (y, m, d)
    except ValueError:
        return (0, 0, 0)


def date_to_years(d_str: str | None) -> float:
    y, m, d = parse_date_tuple(d_str)
    if y == 0:
        return 0.0
    return y + (m - 1) / 12.0 + (d - 1) / 365.25


def infer_title_tier(key: str | None) -> str:
    if not key:
        return "unknown"
    if key.startswith("d_et_"):
        return "archdiocese"
    if key.startswith("d_nf_") or key.startswith("c_nf_"):
        return "noble_family"
    for pfx, tier in TIER_PREFIXES.items():
        if key.startswith(pfx):
            return tier
    return "unknown"


def _tab_depth(line: str) -> int:
    n = 0
    while n < len(line) and line[n] == "\t":
        n += 1
    return n


def _strip_quotes(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
        return val[1:-1]
    return val


def _maybe_int(val: str) -> int | None:
    try:
        iv = int(val)
        return None if iv == SENTINEL_NONE_U32 else iv
    except ValueError:
        return None


def _parse_int_list(text: str) -> list[int]:
    return [int(tok) for tok in text.replace("{", " ").replace("}", " ").split() if tok.isdigit()]


def _parse_str_list(text: str) -> list[str]:
    out: list[str] = []
    cleaned = text.replace("{", " ").replace("}", " ").strip()
    if not cleaned:
        return out
    for tok in cleaned.split():
        out.append(_strip_quotes(tok))
    return out


def pass1_extract_world_structures(save_path: Path) -> dict[str, Any]:
    """
    Single streaming pass over melted_save.ck3 collecting:
      - meta_date, traits_lookup
      - landed_titles
      - dynasties & dynasty_house
      - religion & religion.holy_sites
      - faiths, rites
      - county_manager
      - culture_manager
      - domiciles
      - clerical_region_manager
    """
    t0 = time.time()
    log(f"Pass 1: Streaming structural blocks from {save_path} ...")

    meta_date = "1194.7.28"
    traits_lookup: list[str] = []
    titles_by_id: dict[int, dict[str, Any]] = {}
    dynasty_houses: dict[int, dict[str, Any]] = {}
    dynasties: dict[int, dict[str, Any]] = {}
    religions: dict[int, dict[str, Any]] = {}
    holy_sites: dict[int, dict[str, Any]] = {}
    faiths: dict[int, dict[str, Any]] = {}
    rites: dict[int, dict[str, Any]] = {}
    county_mgr: dict[str, dict[str, Any]] = {}
    cultures: dict[int, dict[str, Any]] = {}
    artifacts_raw: dict[int, dict[str, Any]] = {}
    domiciles: dict[int, dict[str, Any]] = {}
    clerical_regions: dict[int, dict[str, Any]] = {}
    referenced_char_ids: set[int] = set()

    sec: str | None = None
    sub: str | None = None
    skip_until_depth: int | None = None

    # landed_titles state
    cur_tid: int | None = None
    cur_title: dict[str, Any] | None = None
    lt_sub: str | None = None
    cur_hist_entry: dict[str, Any] | None = None
    cur_hist_name_entry: dict[str, str] | None = None

    # dynasties state
    cur_hid: int | None = None
    cur_house: dict[str, Any] | None = None
    house_sub: str | None = None
    cur_did: int | None = None
    cur_dyn: dict[str, Any] | None = None
    dyn_sub: str | None = None

    # religion state
    cur_rel_id: int | None = None
    cur_rel: dict[str, Any] | None = None
    rel_sub: str | None = None
    cur_hs_id: int | None = None
    cur_hs: dict[str, Any] | None = None
    hs_sub: str | None = None

    # faiths state
    cur_fid: int | None = None
    cur_faith: dict[str, Any] | None = None
    faith_sub: str | None = None

    # rites state
    cur_rid: int | None = None
    cur_rite: dict[str, Any] | None = None
    rite_sub: str | None = None
    rite_in_data = False
    rite_tenet_item: dict[str, str] | None = None

    # county_manager state
    cur_cm_key: str | None = None
    cur_cm: dict[str, Any] | None = None

    # culture_manager state
    cur_cult_id: int | None = None
    cur_cult: dict[str, Any] | None = None
    cult_sub: str | None = None
    cult_era_entry: dict[str, Any] | None = None
    cult_innov_entry: dict[str, Any] | None = None

    # domiciles state
    cur_dom_id: int | None = None
    cur_dom: dict[str, Any] | None = None
    dom_sub: str | None = None

    # artifacts state
    cur_art_id: int | None = None
    cur_art: dict[str, Any] | None = None
    art_sub: str | None = None
    art_in_desc = False
    art_hist_entry: dict[str, Any] | None = None
    art_var_flag: str | None = None
    art_var_in_data = False

    # clerical_region_manager state
    cur_crm_id: int | None = None
    cur_crm: dict[str, Any] | None = None
    crm_sub: str | None = None

    with open(save_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if art_in_desc and cur_art is not None:
                raw_chunk = line.rstrip("\r\n")
                if raw_chunk.endswith('"') and not raw_chunk.endswith('\\"'):
                    cur_art["description"] += "\n" + raw_chunk[:-1]
                    art_in_desc = False
                else:
                    cur_art["description"] += "\n" + raw_chunk
                continue

            depth = _tab_depth(line)

            if skip_until_depth is not None:
                if depth <= skip_until_depth and line.lstrip().startswith("}"):
                    skip_until_depth = None
                continue

            if sec is None:
                if line.startswith("meta_data={"):
                    sec = "meta"
                elif line.startswith("traits_lookup={"):
                    sec = "traits"
                elif line.startswith("landed_titles={"):
                    sec = "landed_titles"
                elif line.startswith("dynasties={"):
                    sec = "dynasties"
                elif line.startswith("religion={"):
                    sec = "religion"
                elif line.startswith("faiths={"):
                    sec = "faiths"
                elif line.startswith("rites={"):
                    sec = "rites"
                elif line.startswith("county_manager={"):
                    sec = "county_manager"
                elif line.startswith("culture_manager={"):
                    sec = "culture_manager"
                elif line.startswith("artifacts={"):
                    sec = "artifacts"
                elif line.startswith("domiciles={"):
                    sec = "domiciles"
                elif line.startswith("clerical_region_manager={"):
                    sec = "clerical_region_manager"
                continue

            # Close top-level section
            if depth == 0 and line.startswith("}"):
                sec = None
                sub = None
                cur_tid = cur_hid = cur_did = cur_rel_id = cur_hs_id = cur_fid = cur_rid = cur_cult_id = cur_art_id = cur_dom_id = cur_crm_id = None
                cur_cm_key = None
                continue

            s = line.strip()
            if not s:
                continue

            # -----------------------------------------------------------------
            # META & TRAITS
            # -----------------------------------------------------------------
            if sec == "meta":
                if s.startswith("meta_date="):
                    meta_date = _strip_quotes(s.split("=", 1)[1])

            elif sec == "traits":
                traits_lookup.extend(s.split())

            # -----------------------------------------------------------------
            # LANDED TITLES
            # -----------------------------------------------------------------
            elif sec == "landed_titles":
                if depth == 1:
                    if s == "dynamic_templates={":
                        skip_until_depth = 1
                    elif s == "landed_titles={":
                        sub = "titles"
                    elif s == "}":
                        sub = None
                    continue

                if sub != "titles":
                    continue

                if depth == 2:
                    if s == "}":
                        cur_tid = None
                        cur_title = None
                        lt_sub = None
                    elif s.endswith("={"):
                        tid_str = s.split("=", 1)[0]
                        if tid_str.isdigit():
                            cur_tid = int(tid_str)
                            cur_title = {
                                "title_id": cur_tid,
                                "key": None,
                                "capital_id": None,
                                "de_jure_liege_id": None,
                                "de_facto_liege_id": None,
                                "de_jure_vassal_ids": [],
                                "holder": None,
                                "date": None,
                                "lessee": None,
                                "capital_barony": False,
                                "domicile_id": None,
                                "history_government": None,
                                "succession_result_type": None,
                                "history": [],
                                "title_history_names": [],
                            }
                            titles_by_id[cur_tid] = cur_title
                            lt_sub = None
                            cur_hist_entry = None
                            cur_hist_name_entry = None
                    continue

                if cur_title is None:
                    continue

                if lt_sub == "history":
                    if depth == 3 and s == "}":
                        lt_sub = None
                        cur_hist_entry = None
                    elif depth == 4 and "=" in s:
                        d_str, val = s.split("=", 1)
                        seq = len(cur_title["history"])
                        if val == "{":
                            cur_hist_entry = {"date": d_str, "type": "holder", "holder": None, "seq": seq}
                            cur_title["history"].append(cur_hist_entry)
                        else:
                            hid = _maybe_int(val)
                            cur_hist_entry = {"date": d_str, "type": "holder", "holder": hid, "seq": seq}
                            cur_title["history"].append(cur_hist_entry)
                            if hid is not None:
                                referenced_char_ids.add(hid)
                    elif depth == 5 and cur_hist_entry is not None:
                        if s.startswith("type="):
                            cur_hist_entry["type"] = _strip_quotes(s.split("=", 1)[1])
                        elif s.startswith("holder="):
                            hid = _maybe_int(s.split("=", 1)[1])
                            cur_hist_entry["holder"] = hid
                            if hid is not None:
                                referenced_char_ids.add(hid)
                    continue

                if lt_sub == "de_jure_vassals":
                    if depth == 3 and s == "}":
                        lt_sub = None
                    else:
                        cur_title["de_jure_vassal_ids"].extend(_parse_int_list(s))
                    continue

                if lt_sub == "title_name_data":
                    if depth == 3 and s == "}":
                        lt_sub = None
                    elif depth == 4 and s == "title_history_names={":
                        lt_sub = "title_history_names"
                    continue

                if lt_sub == "title_history_names":
                    if depth == 4 and s == "}":
                        lt_sub = "title_name_data"
                        cur_hist_name_entry = None
                    elif depth == 5 and s == "{":
                        cur_hist_name_entry = {}
                    elif depth == 5 and s == "}":
                        if cur_hist_name_entry and "date" in cur_hist_name_entry and "name" in cur_hist_name_entry:
                            cur_title["title_history_names"].append(cur_hist_name_entry)
                        cur_hist_name_entry = None
                    elif depth == 6 and cur_hist_name_entry is not None and "=" in s:
                        k, v = s.split("=", 1)
                        if k in ("date", "name"):
                            cur_hist_name_entry[k] = _strip_quotes(v)
                    continue

                if depth == 3:
                    if s in ("variables={", "heir={", "claim={", "coats_of_arms={", "active_laws={"):
                        if not s.endswith("}"):
                            skip_until_depth = 3
                    elif s == "history={":
                        lt_sub = "history"
                    elif s.startswith("de_jure_vassals={"):
                        cur_title["de_jure_vassal_ids"].extend(_parse_int_list(s.split("=", 1)[1]))
                        if not s.endswith("}"):
                            lt_sub = "de_jure_vassals"
                    elif s == "title_name_data={":
                        lt_sub = "title_name_data"
                    elif "=" in s:
                        k, v = s.split("=", 1)
                        v_clean = _strip_quotes(v)
                        if k == "key":
                            cur_title["key"] = v_clean
                        elif k == "capital":
                            cur_title["capital_id"] = _maybe_int(v_clean)
                        elif k == "de_jure_liege":
                            cur_title["de_jure_liege_id"] = _maybe_int(v_clean)
                        elif k == "de_facto_liege":
                            cur_title["de_facto_liege_id"] = _maybe_int(v_clean)
                        elif k == "holder":
                            hid = _maybe_int(v_clean)
                            cur_title["holder"] = hid
                            if hid is not None:
                                referenced_char_ids.add(hid)
                        elif k == "date":
                            cur_title["date"] = v_clean
                        elif k == "lessee":
                            lid = _maybe_int(v_clean)
                            cur_title["lessee"] = lid
                            if lid is not None:
                                referenced_char_ids.add(lid)
                        elif k == "capital_barony":
                            cur_title["capital_barony"] = (v_clean == "yes")
                        elif k == "domicile":
                            cur_title["domicile_id"] = _maybe_int(v_clean)
                        elif k == "history_government":
                            cur_title["history_government"] = v_clean
                        elif k == "succession_result_type":
                            cur_title["succession_result_type"] = v_clean

            # -----------------------------------------------------------------
            # DYNASTIES & HOUSES
            # -----------------------------------------------------------------
            elif sec == "dynasties":
                if depth == 1:
                    if s == "dynasty_house={":
                        sub = "houses"
                    elif s == "dynasties={":
                        sub = "dynasties"
                    elif s == "great_holy_wars={":
                        skip_until_depth = 1
                    elif s == "}":
                        sub = None
                    continue

                if sub == "houses":
                    if depth == 2:
                        if s == "}":
                            cur_hid = None
                            cur_house = None
                            house_sub = None
                        elif s.endswith("={"):
                            hid_str = s.split("=", 1)[0]
                            if hid_str.isdigit():
                                cur_hid = int(hid_str)
                                cur_house = {
                                    "house_id": cur_hid,
                                    "dynasty_id": None,
                                    "name": None,
                                    "localized_name": None,
                                    "prefix": None,
                                    "found_date": None,
                                    "is_historical_house": False,
                                    "parent_house": None,
                                    "founder_id": None,
                                    "head_of_house": None,
                                    "house_title_id": None,
                                    "historical_heads": [],
                                    "prestige": 0.0,
                                }
                                dynasty_houses[cur_hid] = cur_house
                                house_sub = None
                        continue

                    if cur_house is None:
                        continue

                    if house_sub == "historical":
                        if depth == 3 and s == "}":
                            house_sub = None
                        else:
                            ids = _parse_int_list(s)
                            cur_house["historical_heads"].extend(ids)
                            referenced_char_ids.update(ids)
                    elif house_sub == "prestige":
                        if depth == 3 and s == "}":
                            house_sub = None
                        elif s.startswith("accumulated="):
                            try:
                                cur_house["prestige"] = round(float(s.split("=", 1)[1]), 2)
                            except ValueError:
                                pass
                    elif depth == 3:
                        if s in ("variables={", "motto={", "timed_modifier={", "artifact_claims={", "house_relations={"):
                            if not s.endswith("}"):
                                skip_until_depth = 3
                        elif s.startswith("historical={"):
                            ids = _parse_int_list(s.split("=", 1)[1])
                            cur_house["historical_heads"].extend(ids)
                            referenced_char_ids.update(ids)
                            if not s.endswith("}"):
                                house_sub = "historical"
                        elif s == "prestige={":
                            house_sub = "prestige"
                        elif "=" in s:
                            k, v = s.split("=", 1)
                            v_clean = _strip_quotes(v)
                            if k == "name":
                                cur_house["name"] = v_clean
                            elif k == "localized_name":
                                cur_house["localized_name"] = v_clean
                            elif k == "prefix":
                                cur_house["prefix"] = v_clean
                            elif k == "found_date":
                                if v_clean == "9999.1.1":
                                    cur_house["is_historical_house"] = True
                                    cur_house["found_date"] = None
                                else:
                                    cur_house["found_date"] = v_clean
                            elif k == "dynasty":
                                cur_house["dynasty_id"] = _maybe_int(v_clean)
                            elif k == "parent_dynasty_house":
                                cur_house["parent_house"] = _maybe_int(v_clean)
                            elif k == "founder":
                                fid = _maybe_int(v_clean)
                                cur_house["founder_id"] = fid
                                if fid is not None:
                                    referenced_char_ids.add(fid)
                            elif k == "head_of_house":
                                hoid = _maybe_int(v_clean)
                                cur_house["head_of_house"] = hoid
                                if hoid is not None:
                                    referenced_char_ids.add(hoid)
                            elif k == "house_title":
                                cur_house["house_title_id"] = _maybe_int(v_clean)

                elif sub == "dynasties":
                    if depth == 2:
                        if s == "}":
                            cur_did = None
                            cur_dyn = None
                            dyn_sub = None
                        elif s.endswith("={"):
                            did_str = s.split("=", 1)[0]
                            if did_str.isdigit():
                                cur_did = int(did_str)
                                cur_dyn = {
                                    "dynasty_id": cur_did,
                                    "key": None,
                                    "dynasty_head": None,
                                    "prestige": 0.0,
                                    "coat_of_arms_id": None,
                                }
                                dynasties[cur_did] = cur_dyn
                                dyn_sub = None
                        continue

                    if cur_dyn is None:
                        continue

                    if dyn_sub == "prestige":
                        if depth == 3 and s == "}":
                            dyn_sub = None
                        elif s.startswith("accumulated="):
                            try:
                                cur_dyn["prestige"] = round(float(s.split("=", 1)[1]), 2)
                            except ValueError:
                                pass
                    elif depth == 3:
                        if s in ("variables={", "perk={"):
                            if not s.endswith("}"):
                                skip_until_depth = 3
                        elif s == "prestige={":
                            dyn_sub = "prestige"
                        elif "=" in s:
                            k, v = s.split("=", 1)
                            v_clean = _strip_quotes(v)
                            if k == "key":
                                cur_dyn["key"] = v_clean
                            elif k == "dynasty_head":
                                dhid = _maybe_int(v_clean)
                                cur_dyn["dynasty_head"] = dhid
                                if dhid is not None:
                                    referenced_char_ids.add(dhid)
                            elif k == "coat_of_arms_id":
                                cur_dyn["coat_of_arms_id"] = _maybe_int(v_clean)

            # -----------------------------------------------------------------
            # RELIGION & HOLY SITES
            # -----------------------------------------------------------------
            elif sec == "religion":
                if depth == 1:
                    if s == "religions={":
                        sub = "religions"
                    elif s == "holy_sites={":
                        sub = "holy_sites"
                    elif s == "great_holy_wars={":
                        skip_until_depth = 1
                    elif s == "}":
                        sub = None
                    continue

                if sub == "religions":
                    if depth == 2:
                        if s == "}":
                            cur_rel_id = None
                            cur_rel = None
                            rel_sub = None
                        elif s.endswith("={"):
                            rid_str = s.split("=", 1)[0]
                            if rid_str.isdigit():
                                cur_rel_id = int(rid_str)
                                cur_rel = {
                                    "religion_id": cur_rel_id,
                                    "religion_type": None,
                                    "family": None,
                                    "faiths": [],
                                }
                                religions[cur_rel_id] = cur_rel
                                rel_sub = None
                    elif cur_rel is not None:
                        if rel_sub == "faiths":
                            if depth == 3 and s == "}":
                                rel_sub = None
                            else:
                                cur_rel["faiths"].extend(_parse_int_list(s))
                        elif depth == 3:
                            if s.startswith("faiths={"):
                                cur_rel["faiths"].extend(_parse_int_list(s.split("=", 1)[1]))
                                if not s.endswith("}"):
                                    rel_sub = "faiths"
                            elif s.startswith("religion_type="):
                                cur_rel["religion_type"] = _strip_quotes(s.split("=", 1)[1])
                            elif s.startswith("family="):
                                cur_rel["family"] = _strip_quotes(s.split("=", 1)[1])

                elif sub == "holy_sites":
                    if depth == 2:
                        if s == "}":
                            cur_hs_id = None
                            cur_hs = None
                            hs_sub = None
                        elif s.endswith("={"):
                            hsid_str = s.split("=", 1)[0]
                            if hsid_str.isdigit():
                                cur_hs_id = int(hsid_str)
                                cur_hs = {
                                    "holy_site_id": cur_hs_id,
                                    "holy_site_type": None,
                                    "barony_title_id": None,
                                    "is_active": False,
                                    "faiths": [],
                                    "artifact_ids": [],
                                }
                                holy_sites[cur_hs_id] = cur_hs
                                hs_sub = None
                    elif cur_hs is not None:
                        if hs_sub == "faiths":
                            if depth == 3 and s == "}":
                                hs_sub = None
                            else:
                                cur_hs["faiths"].extend(_parse_int_list(s))
                        elif hs_sub == "inventory":
                            if depth == 3 and s == "}":
                                hs_sub = None
                            elif depth == 4 and s.startswith("artifacts={"):
                                cur_hs["artifact_ids"].extend(_parse_int_list(s.split("=", 1)[1]))
                                if not s.endswith("}"):
                                    hs_sub = "inventory_artifacts"
                        elif hs_sub == "inventory_artifacts":
                            if depth == 4 and s == "}":
                                hs_sub = "inventory"
                            else:
                                cur_hs["artifact_ids"].extend(_parse_int_list(s))
                        elif depth == 3:
                            if s == "inventory={":
                                hs_sub = "inventory"
                            elif s.startswith("faiths={"):
                                cur_hs["faiths"].extend(_parse_int_list(s.split("=", 1)[1]))
                                if not s.endswith("}"):
                                    hs_sub = "faiths"
                            elif s.startswith("holy_site_type="):
                                cur_hs["holy_site_type"] = _strip_quotes(s.split("=", 1)[1])
                            elif s.startswith("barony="):
                                cur_hs["barony_title_id"] = _maybe_int(s.split("=", 1)[1])
                            elif s.startswith("is_active="):
                                cur_hs["is_active"] = (_strip_quotes(s.split("=", 1)[1]) == "yes")

            # -----------------------------------------------------------------
            # FAITHS
            # -----------------------------------------------------------------
            elif sec == "faiths":
                if depth == 1:
                    if s == "database={":
                        sub = "db"
                    elif s == "}":
                        sub = None
                    continue
                if sub != "db":
                    continue

                if depth == 2:
                    if s == "}":
                        cur_fid = None
                        cur_faith = None
                        faith_sub = None
                    elif s.endswith("={"):
                        fid_str = s.split("=", 1)[0]
                        if fid_str.isdigit():
                            cur_fid = int(fid_str)
                            cur_faith = {
                                "faith_id": cur_fid,
                                "faith_type": None,
                                "tag": None,
                                "name": None,
                                "religion_id": None,
                                "main_rite": None,
                                "religious_head_title_id": None,
                                "holy_site_ids": [],
                                "saints": [],
                                "tenets": [],
                                "doctrines": [],
                            }
                            faiths[cur_fid] = cur_faith
                            faith_sub = None
                    continue

                if cur_faith is None:
                    continue

                if faith_sub == "holy_sites":
                    if depth == 3 and s == "}":
                        faith_sub = None
                    else:
                        cur_faith["holy_site_ids"].extend(_parse_int_list(s))
                elif faith_sub == "saints":
                    if depth == 3 and s == "}":
                        faith_sub = None
                    else:
                        s_ids = _parse_int_list(s)
                        cur_faith["saints"].extend(s_ids)
                        referenced_char_ids.update(s_ids)
                elif depth == 3:
                    if s in ("tenets={", "scores={", "variables={", "color=rgb {", "eminent_holy_sites={", "changes={"):
                        if not s.endswith("}"):
                            skip_until_depth = 3
                    elif s.startswith("holy_sites={"):
                        cur_faith["holy_site_ids"].extend(_parse_int_list(s.split("=", 1)[1]))
                        if not s.endswith("}"):
                            faith_sub = "holy_sites"
                    elif s.startswith("saints={"):
                        s_ids = _parse_int_list(s.split("=", 1)[1])
                        cur_faith["saints"].extend(s_ids)
                        referenced_char_ids.update(s_ids)
                        if not s.endswith("}"):
                            faith_sub = "saints"
                    elif "=" in s:
                        k, v = s.split("=", 1)
                        v_clean = _strip_quotes(v)
                        if k == "faith_type":
                            cur_faith["faith_type"] = v_clean
                        elif k == "tag":
                            cur_faith["tag"] = v_clean
                        elif k == "name":
                            cur_faith["name"] = v_clean
                        elif k == "religion":
                            cur_faith["religion_id"] = _maybe_int(v_clean)
                        elif k == "main_rite":
                            cur_faith["main_rite"] = _maybe_int(v_clean)
                        elif k == "religious_head":
                            cur_faith["religious_head_title_id"] = _maybe_int(v_clean)
                        elif k == "tenet":
                            if v_clean not in cur_faith["tenets"]:
                                cur_faith["tenets"].append(v_clean)
                        elif k == "doctrine":
                            if v_clean not in cur_faith["doctrines"]:
                                cur_faith["doctrines"].append(v_clean)

            # -----------------------------------------------------------------
            # RITES
            # -----------------------------------------------------------------
            elif sec == "rites":
                if depth == 1:
                    if s == "database={":
                        sub = "db"
                    elif s == "}":
                        sub = None
                    continue
                if sub != "db":
                    continue

                if depth == 2:
                    if s == "}":
                        cur_rid = None
                        cur_rite = None
                        rite_sub = None
                        rite_in_data = False
                    elif s.endswith("={"):
                        rid_str = s.split("=", 1)[0]
                        if rid_str.isdigit():
                            cur_rid = int(rid_str)
                            cur_rite = {
                                "rite_id": cur_rid,
                                "rite_type": None,
                                "name": None,
                                "faith_id": None,
                                "founder_id": None,
                                "head_of_rite_id": None,
                                "tenets": [],
                                "doctrines": [],
                            }
                            rites[cur_rid] = cur_rite
                            rite_sub = None
                            rite_in_data = False
                            rite_tenet_item = None
                    continue

                if cur_rite is None:
                    continue

                if depth == 3:
                    if s == "data={":
                        rite_in_data = True
                    elif s in ("variables={", "cultures={", "counties={"):
                        if not s.endswith("}"):
                            skip_until_depth = 3
                    elif s == "}":
                        rite_in_data = False
                    elif "=" in s:
                        k, v = s.split("=", 1)
                        v_clean = _strip_quotes(v)
                        if k == "rite_type":
                            cur_rite["rite_type"] = v_clean
                        elif k == "faith":
                            cur_rite["faith_id"] = _maybe_int(v_clean)
                        elif k == "founder":
                            fid = _maybe_int(v_clean)
                            cur_rite["founder_id"] = fid
                            if fid is not None:
                                referenced_char_ids.add(fid)
                        elif k == "head_of_rite":
                            hrid = _maybe_int(v_clean)
                            cur_rite["head_of_rite_id"] = hrid
                            if hrid is not None:
                                referenced_char_ids.add(hrid)
                elif rite_in_data:
                    if rite_sub == "tenets":
                        if depth == 4 and s == "}":
                            rite_sub = None
                            rite_tenet_item = None
                        elif depth == 5 and s == "{":
                            rite_tenet_item = {}
                        elif depth == 5 and s == "}":
                            if rite_tenet_item and rite_tenet_item.get("status") == "core":
                                tn = rite_tenet_item.get("tenet")
                                if tn and tn not in cur_rite["tenets"]:
                                    cur_rite["tenets"].append(tn)
                            rite_tenet_item = None
                        elif depth == 6 and rite_tenet_item is not None and "=" in s:
                            k, v = s.split("=", 1)
                            rite_tenet_item[k] = _strip_quotes(v)
                    elif depth == 4:
                        if s == "tenets={":
                            rite_sub = "tenets"
                        elif s in ("color=rgb {", "scores={", "variables={"):
                            if not s.endswith("}"):
                                skip_until_depth = 4
                        elif s.startswith("name="):
                            cur_rite["name"] = _strip_quotes(s.split("=", 1)[1])
                        elif s.startswith("tenet="):
                            tn = _strip_quotes(s.split("=", 1)[1])
                            if tn and tn not in cur_rite["tenets"]:
                                cur_rite["tenets"].append(tn)
                        elif s.startswith("doctrine="):
                            dc = _strip_quotes(s.split("=", 1)[1])
                            if dc and dc not in cur_rite["doctrines"]:
                                cur_rite["doctrines"].append(dc)

            # -----------------------------------------------------------------
            # COUNTY MANAGER
            # -----------------------------------------------------------------
            elif sec == "county_manager":
                if depth == 1:
                    if s == "counties={":
                        sub = "counties"
                    elif s == "}":
                        sub = None
                    continue
                if sub != "counties":
                    continue

                if depth == 2:
                    if s == "}":
                        cur_cm_key = None
                        cur_cm = None
                    elif s.endswith("={"):
                        c_cand = s.split("=", 1)[0]
                        if c_cand.startswith("c_"):
                            cur_cm_key = c_cand
                            cur_cm = {
                                "development": 0,
                                "county_control": 100.0,
                                "culture_id": None,
                                "rite_id": None,
                                "shattered_by_plague": False,
                            }
                            county_mgr[cur_cm_key] = cur_cm
                        else:
                            cur_cm_key = None
                            cur_cm = None
                elif cur_cm is not None:
                    if depth == 3 and "=" in s:
                        k, v = s.split("=", 1)
                        if k == "development":
                            cur_cm["development"] = int(float(v))
                        elif k == "county_control":
                            cur_cm["county_control"] = round(float(v), 2)
                        elif k == "culture":
                            cur_cm["culture_id"] = _maybe_int(v)
                        elif k == "rite":
                            cur_cm["rite_id"] = _maybe_int(v)
                    elif 'modifier="shattered_by_plague"' in s:
                        cur_cm["shattered_by_plague"] = True

            # -----------------------------------------------------------------
            # CULTURE MANAGER
            # -----------------------------------------------------------------
            elif sec == "culture_manager":
                if depth == 1:
                    if s == "cultures={":
                        sub = "cultures"
                    elif s == "}":
                        sub = None
                    continue
                if sub != "cultures":
                    continue

                if depth == 2:
                    if s == "}":
                        cur_cult_id = None
                        cur_cult = None
                        cult_sub = None
                    elif s.endswith("={"):
                        cid_str = s.split("=", 1)[0]
                        if cid_str.isdigit():
                            cur_cult_id = int(cid_str)
                            cur_cult = {
                                "culture_id": cur_cult_id,
                                "culture_template": None,
                                "name": None,
                                "collective_noun": None,
                                "prefix": None,
                                "created": None,
                                "head_char_id": None,
                                "heritage": None,
                                "language": None,
                                "ethos": None,
                                "traditions": [],
                                "parents": [],
                                "culture_era_data": [],
                                "unlocked_innovations": [],
                                "in_progress_innovations": {},
                            }
                            cultures[cur_cult_id] = cur_cult
                            cult_sub = None
                            cult_era_entry = None
                            cult_innov_entry = None
                    continue

                if cur_cult is None:
                    continue

                if cult_sub == "culture_era_data":
                    if depth == 3 and s == "}":
                        cult_sub = None
                        cult_era_entry = None
                    elif depth == 4 and s == "{":
                        cult_era_entry = {}
                    elif depth == 4 and s == "}":
                        if cult_era_entry and "type" in cult_era_entry:
                            cur_cult["culture_era_data"].append(cult_era_entry)
                        cult_era_entry = None
                    elif depth == 5 and cult_era_entry is not None and "=" in s:
                        k, v = s.split("=", 1)
                        v_clean = _strip_quotes(v)
                        if k == "type":
                            cult_era_entry["type"] = v_clean
                        elif k == "progress":
                            try:
                                cult_era_entry["progress"] = float(v_clean)
                            except ValueError:
                                pass
                        elif k in ("join", "left"):
                            try:
                                cult_era_entry[k] = int(v_clean)
                            except ValueError:
                                pass
                elif cult_sub == "culture_innovation":
                    if depth == 3 and s == "}":
                        cult_sub = None
                        cult_innov_entry = None
                    elif depth == 4 and s == "{":
                        cult_innov_entry = {}
                    elif depth == 4 and s == "}":
                        if cult_innov_entry and "type" in cult_innov_entry:
                            itype = cult_innov_entry["type"]
                            prog = cult_innov_entry.get("progress")
                            if prog is not None:
                                if prog >= 100.0:
                                    cur_cult["unlocked_innovations"].append(itype)
                                else:
                                    cur_cult["in_progress_innovations"][itype] = prog
                        cult_innov_entry = None
                    elif depth == 5 and cult_innov_entry is not None and "=" in s:
                        k, v = s.split("=", 1)
                        if k == "type":
                            cult_innov_entry["type"] = _strip_quotes(v)
                        elif k == "progress":
                            try:
                                cult_innov_entry["progress"] = float(v)
                            except ValueError:
                                pass
                elif cult_sub == "traditions":
                    if depth == 3 and s == "}":
                        cult_sub = None
                    else:
                        cur_cult["traditions"].extend(_parse_str_list(s))
                elif cult_sub == "parents":
                    if depth == 3 and s == "}":
                        cult_sub = None
                    else:
                        cur_cult["parents"].extend(_parse_int_list(s))
                elif depth == 3:
                    if s in (
                        "variables={", "culture_reformation={", "acceptance={", "acceptance_changes={",
                        "color=rgb {", "house_coa_mask_offset={", "house_coa_mask_scale={", "ethnicities={",
                        "building_gfx={", "clothing_gfx={", "unit_gfx={", "coa_gfx={",
                    ):
                        if not s.endswith("}"):
                            skip_until_depth = 3
                    elif s == "culture_era_data={":
                        cult_sub = "culture_era_data"
                    elif s == "culture_innovation={":
                        cult_sub = "culture_innovation"
                    elif s.startswith("traditions={"):
                        cur_cult["traditions"].extend(_parse_str_list(s.split("=", 1)[1]))
                        if not s.endswith("}"):
                            cult_sub = "traditions"
                    elif s.startswith("parents={"):
                        cur_cult["parents"].extend(_parse_int_list(s.split("=", 1)[1]))
                        if not s.endswith("}"):
                            cult_sub = "parents"
                    elif "=" in s:
                        k, v = s.split("=", 1)
                        v_clean = _strip_quotes(v)
                        if k in ("culture_template", "name", "collective_noun", "prefix", "created", "heritage", "language", "ethos"):
                            cur_cult[k] = v_clean
                        elif k == "head":
                            hid = _maybe_int(v_clean)
                            cur_cult["head_char_id"] = hid
                            if hid is not None:
                                referenced_char_ids.add(hid)

            # -----------------------------------------------------------------
            # ARTIFACTS
            # -----------------------------------------------------------------
            elif sec == "artifacts":
                if depth == 1:
                    if s == "artifacts={":
                        sub = "artifacts"
                    elif s == "}":
                        sub = None
                    else:
                        if s.endswith("={"):
                            skip_until_depth = 1
                    continue
                if sub != "artifacts":
                    continue

                if depth == 2:
                    if s == "}":
                        cur_art_id = None
                        cur_art = None
                        art_sub = None
                        art_hist_entry = None
                        art_var_flag = None
                        art_var_in_data = False
                    elif s.endswith("={"):
                        aid_str = s.split("=", 1)[0]
                        if aid_str.isdigit():
                            cur_art_id = int(aid_str)
                            cur_art = {
                                "artifact_id": cur_art_id,
                                "name": "",
                                "description": "",
                                "type": None,
                                "template": None,
                                "rarity": None,
                                "owner_id": None,
                                "bound_title_id": None,
                                "holy_site_id": None,
                                "is_historical_unique": False,
                                "is_stolen": False,
                                "relic_religion_id": None,
                                "has_relic_religion_var": False,
                                "animal_type": None,
                                "pilgrim_badge_province_id": None,
                                "history": [],
                            }
                            artifacts_raw[cur_art_id] = cur_art
                            art_sub = None
                            art_hist_entry = None
                            art_var_flag = None
                            art_var_in_data = False
                    continue

                if cur_art is None:
                    continue

                if art_sub == "history":
                    if depth == 3 and s == "}":
                        art_sub = None
                        art_hist_entry = None
                    elif depth == 5 and s == "{":
                        art_hist_entry = {}
                    elif depth == 5 and s == "}":
                        if art_hist_entry and "date" in art_hist_entry:
                            cur_art["history"].append(art_hist_entry)
                        art_hist_entry = None
                    elif depth == 6 and art_hist_entry is not None and "=" in s:
                        k, v = s.split("=", 1)
                        v_clean = _strip_quotes(v)
                        if k in ("type", "date"):
                            art_hist_entry[k] = v_clean
                        elif k in ("actor", "recipient", "location"):
                            art_hist_entry[k] = _maybe_int(v_clean)
                elif art_sub == "variables":
                    if depth == 3 and s == "}":
                        art_sub = None
                        art_var_flag = None
                        art_var_in_data = False
                    elif depth == 5 and s == "{":
                        art_var_flag = None
                        art_var_in_data = False
                    elif depth == 5 and s == "}":
                        art_var_flag = None
                        art_var_in_data = False
                    elif depth == 6:
                        if s.startswith("flag="):
                            art_var_flag = _strip_quotes(s.split("=", 1)[1])
                            if art_var_flag == "historical_unique_artifact":
                                cur_art["is_historical_unique"] = True
                            elif art_var_flag == "stolen_artifact":
                                cur_art["is_stolen"] = True
                            elif art_var_flag == "relic_religion":
                                cur_art["has_relic_religion_var"] = True
                        elif s == "data={":
                            art_var_in_data = True
                        elif s == "}":
                            art_var_in_data = False
                    elif depth == 7 and art_var_in_data and art_var_flag and "=" in s:
                        k, v = s.split("=", 1)
                        v_clean = _strip_quotes(v)
                        if art_var_flag == "animal_type" and k == "flag":
                            cur_art["animal_type"] = v_clean
                        elif art_var_flag == "pilgrim_badge_location" and k == "identity":
                            cur_art["pilgrim_badge_province_id"] = _maybe_int(v_clean)
                        elif art_var_flag == "relic_religion" and k == "identity":
                            cur_art["relic_religion_id"] = _maybe_int(v_clean)
                elif depth == 3:
                    if s in ("modifiers={", "visuals={", "characters={", "features={", "claims={"):
                        if not s.endswith("}"):
                            skip_until_depth = 3
                    elif s == "history={":
                        art_sub = "history"
                    elif s == "variables={":
                        art_sub = "variables"
                    elif s.startswith('description="'):
                        val_part = s[len('description="'):]
                        if val_part.endswith('"') and not val_part.endswith('\\"'):
                            cur_art["description"] = val_part[:-1]
                        else:
                            cur_art["description"] = val_part
                            art_in_desc = True
                    elif "=" in s:
                        k, v = s.split("=", 1)
                        v_clean = _strip_quotes(v)
                        if k == "name":
                            cur_art["name"] = v_clean
                        elif k == "type":
                            cur_art["type"] = v_clean
                        elif k == "template":
                            cur_art["template"] = v_clean
                        elif k == "rarity":
                            cur_art["rarity"] = v_clean
                        elif k == "owner":
                            cur_art["owner_id"] = _maybe_int(v_clean)
                        elif k == "title":
                            cur_art["bound_title_id"] = _maybe_int(v_clean)
                        elif k == "holy_site_owner":
                            cur_art["holy_site_id"] = _maybe_int(v_clean)

            # -----------------------------------------------------------------
            # DOMICILES
            # -----------------------------------------------------------------
            elif sec == "domiciles":
                if depth == 1:
                    if s == "database={":
                        sub = "db"
                    elif s == "}":
                        sub = None
                    continue
                if sub != "db":
                    continue

                if depth == 2:
                    if s == "}":
                        cur_dom_id = None
                        cur_dom = None
                        dom_sub = None
                    elif s.endswith("={"):
                        did_str = s.split("=", 1)[0]
                        if did_str.isdigit():
                            cur_dom_id = int(did_str)
                            cur_dom = {
                                "domicile_id": cur_dom_id,
                                "domicile_type": None,
                                "owner_title_id": None,
                                "province_id": None,
                                "buildings": [],
                            }
                            domiciles[cur_dom_id] = cur_dom
                            dom_sub = None
                elif cur_dom is not None:
                    if dom_sub == "buildings":
                        if depth == 3 and s == "}":
                            dom_sub = None
                        else:
                            cur_dom["buildings"].extend(_parse_str_list(s))
                    elif depth == 3:
                        if s in ("domicile_building_slots={", "constructions={", "variables={"):
                            if not s.endswith("}"):
                                skip_until_depth = 3
                        elif s.startswith("buildings={"):
                            cur_dom["buildings"].extend(_parse_str_list(s.split("=", 1)[1]))
                            if not s.endswith("}"):
                                dom_sub = "buildings"
                        elif "=" in s:
                            k, v = s.split("=", 1)
                            v_clean = _strip_quotes(v)
                            if k == "domicile_type":
                                cur_dom["domicile_type"] = v_clean
                            elif k == "owner_title":
                                cur_dom["owner_title_id"] = _maybe_int(v_clean)
                            elif k == "province":
                                cur_dom["province_id"] = _maybe_int(v_clean)

            # -----------------------------------------------------------------
            # CLERICAL REGION MANAGER
            # -----------------------------------------------------------------
            elif sec == "clerical_region_manager":
                if depth == 1:
                    if s == "database={":
                        sub = "db"
                    elif s == "}":
                        sub = None
                    continue
                if sub != "db":
                    continue

                if depth == 2:
                    if s == "}":
                        cur_crm_id = None
                        cur_crm = None
                        crm_sub = None
                    elif s.endswith("={"):
                        crm_str = s.split("=", 1)[0]
                        if crm_str.isdigit():
                            cur_crm_id = int(crm_str)
                            cur_crm = {
                                "region_id": cur_crm_id,
                                "title_id": None,
                                "rite_id": None,
                                "county_title_ids": [],
                            }
                            clerical_regions[cur_crm_id] = cur_crm
                            crm_sub = None
                elif cur_crm is not None:
                    if crm_sub == "counties":
                        if depth == 3 and s == "}":
                            crm_sub = None
                        else:
                            cur_crm["county_title_ids"].extend(_parse_int_list(s))
                    elif depth == 3:
                        if s.startswith("counties={"):
                            cur_crm["county_title_ids"].extend(_parse_int_list(s.split("=", 1)[1]))
                            if not s.endswith("}"):
                                crm_sub = "counties"
                        elif s.startswith("title="):
                            cur_crm["title_id"] = _maybe_int(s.split("=", 1)[1])
                        elif s.startswith("rite="):
                            cur_crm["rite_id"] = _maybe_int(s.split("=", 1)[1])

    log(
        f"  Pass 1 finished in {time.time() - t0:.2f}s: "
        f"{len(titles_by_id)} titles, {len(dynasty_houses)} houses, {len(dynasties)} dynasties, "
        f"{len(religions)} religions, {len(faiths)} faiths, {len(rites)} rites, "
        f"{len(cultures)} cultures, {len(artifacts_raw)} raw artifacts, {len(domiciles)} domiciles, "
        f"{len(clerical_regions)} clerical regions, {len(referenced_char_ids)} seed char IDs."
    )

    return {
        "meta_date": meta_date,
        "traits_lookup": traits_lookup,
        "titles_by_id": titles_by_id,
        "dynasty_houses": dynasty_houses,
        "dynasties": dynasties,
        "religions": religions,
        "holy_sites": holy_sites,
        "faiths": faiths,
        "rites": rites,
        "county_mgr": county_mgr,
        "cultures": cultures,
        "artifacts_raw": artifacts_raw,
        "domiciles": domiciles,
        "clerical_regions": clerical_regions,
        "referenced_char_ids": referenced_char_ids,
    }


def pass2_extract_characters(
    save_path: Path,
    seed_char_ids: set[int],
    traits_lookup: list[str],
) -> tuple[dict[int, dict[str, Any]], dict[int, dict[str, int | None]]]:
    """
    Streams living=, dead_unprunable=, and characters={ dead_prunable={ ... } }.
    Builds parent links for ALL characters by inverting family_data.child (using female=yes),
    plus real_father, and retains full records for all seed_char_ids + was_playable characters.
    If any parent of a retained character appears earlier in the file and was not in seed_char_ids,
    collects them in a tiny targeted follow-up pass only if needed.
    """
    t0 = time.time()
    log("Pass 2: Streaming living, dead_unprunable, and characters.dead_prunable ...")

    chars: dict[int, dict[str, Any]] = {}
    parent_map: dict[int, dict[str, int | None]] = {}  # child_id -> {father_id, mother_id, real_father_id}

    def _scan_char_sections(target_ids: set[int], include_playable: bool, build_parents: bool) -> None:
        sec: str | None = None
        sub: str | None = None
        cur_cid: int | None = None
        cur_c: dict[str, Any] | None = None
        cur_is_female = False
        cur_children: list[int] = []
        in_traits = False
        in_fam = False
        in_child = False
        in_dead = False
        in_dead_domain = False
        in_landed = False
        in_landed_domain = False
        in_landed_laws = False
        skip_depth: int | None = None

        # Level offset: living/dead_unprunable chars start at depth=1; dead_prunable chars start at depth=2.
        base_d = 1

        def _flush_char() -> None:
            nonlocal cur_cid, cur_c
            if cur_cid is not None and cur_c is not None:
                if cur_c["keep"]:
                    cur_c.pop("keep", None)
                    chars[cur_cid] = cur_c
            if build_parents and cur_cid is not None and cur_children:
                key = "mother_id" if cur_is_female else "father_id"
                for ch_id in cur_children:
                    pm = parent_map.setdefault(ch_id, {"father_id": None, "mother_id": None, "real_father_id": None})
                    if pm[key] is None:
                        pm[key] = cur_cid
            cur_cid = None
            cur_c = None

        with open(save_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                depth = _tab_depth(line)

                if skip_depth is not None:
                    if depth <= skip_depth and line.lstrip().startswith("}"):
                        skip_depth = None
                    continue

                if sec is None:
                    if line.startswith("living={"):
                        sec = "living"
                        base_d = 1
                    elif line.startswith("dead_unprunable={"):
                        sec = "dead_unprunable"
                        base_d = 1
                    elif line.startswith("characters={"):
                        sec = "characters"
                        sub = None
                        base_d = 2
                    elif line.startswith("units={"):
                        break
                    continue

                if depth == 0 and line.startswith("}"):
                    _flush_char()
                    sec = None
                    sub = None
                    if line.startswith("}") and sec == "characters":
                        break
                    continue

                s = line.strip()
                if not s:
                    continue

                if sec == "characters" and depth == 1:
                    if s == "dead_prunable={":
                        sub = "dead_prunable"
                    elif s == "}":
                        _flush_char()
                        sub = None
                    continue

                if sec == "characters" and sub != "dead_prunable":
                    continue

                if depth == base_d:
                    if s == "}":
                        _flush_char()
                    elif s.endswith("={"):
                        _flush_char()
                        cid_str = s.split("=", 1)[0]
                        if cid_str.isdigit():
                            cur_cid = int(cid_str)
                            cur_is_female = False
                            cur_children = []
                            in_traits = in_fam = in_child = in_dead = in_dead_domain = in_landed = in_landed_domain = in_landed_laws = False
                            cur_c = {
                                "char_id": cur_cid,
                                "source_bucket": sec if sec != "characters" else "dead_prunable",
                                "alive": (sec == "living"),
                                "was_playable": False,
                                "first_name_raw": "",
                                "nickname_raw": "",
                                "birth": None,
                                "death": None,
                                "culture_id": None,
                                "rite_id": None,
                                "dynasty_house_id": None,
                                "is_female": False,
                                "real_father_id": None,
                                "trait_ids": [],
                                "government": None,
                                "dead_liege_id": None,
                                "dead_liege_title_id": None,
                                "domain_title_ids": [],
                                "laws": [],
                                "keep": (cur_cid in target_ids),
                            }
                    continue

                if cur_cid is None or cur_c is None:
                    continue

                rel_d = depth - base_d  # 1 = character's direct fields

                if rel_d == 1:
                    # Handle closing sub-blocks cleanly
                    if s == "}":
                        in_traits = in_fam = in_child = in_dead = in_dead_domain = in_landed = in_landed_domain = in_landed_laws = False
                        continue
                    if s.startswith("dna=") or s in (
                        "skill={", "trait_xp_amounts={", "recessive_traits={", "alive_data={",
                        "court_data={", "playable_data={", "memories={",
                    ):
                        if not s.endswith("}") and "{" in s:
                            skip_depth = depth
                        continue
                    if s == "family_data={":
                        in_fam = True
                        continue
                    if s == "dead_data={":
                        in_dead = True
                        continue
                    if s == "landed_data={":
                        in_landed = True
                        continue
                    if s.startswith("traits={"):
                        if cur_c["keep"]:
                            cur_c["trait_ids"].extend(_parse_int_list(s.split("=", 1)[1]))
                        if not s.endswith("}"):
                            in_traits = True
                        continue

                    if "=" in s:
                        k, v = s.split("=", 1)
                        v_clean = _strip_quotes(v)
                        if k == "female":
                            cur_is_female = (v_clean == "yes")
                            cur_c["is_female"] = cur_is_female
                        elif k == "was_playable":
                            is_wp = (v_clean == "yes")
                            cur_c["was_playable"] = is_wp
                            if is_wp and include_playable:
                                cur_c["keep"] = True
                        elif k == "first_name":
                            cur_c["first_name_raw"] = v_clean
                        elif k == "nickname_text":
                            cur_c["nickname_raw"] = v_clean
                        elif k == "birth":
                            cur_c["birth"] = v_clean
                        elif k == "culture":
                            cur_c["culture_id"] = _maybe_int(v_clean)
                        elif k == "rite":
                            cur_c["rite_id"] = _maybe_int(v_clean)
                        elif k == "dynasty_house":
                            cur_c["dynasty_house_id"] = _maybe_int(v_clean)
                    continue

                # rel_d >= 2
                if in_traits:
                    if rel_d == 1 and s == "}":
                        in_traits = False
                    elif cur_c["keep"]:
                        cur_c["trait_ids"].extend(_parse_int_list(s))
                elif in_fam:
                    if in_child:
                        if rel_d == 2 and s == "}":
                            in_child = False
                        else:
                            c_ids = _parse_int_list(s)
                            cur_children.extend(c_ids)
                    elif rel_d == 2:
                        if s.startswith("child={"):
                            cur_children.extend(_parse_int_list(s.split("=", 1)[1]))
                            if not s.endswith("}"):
                                in_child = True
                        elif s.startswith("real_father="):
                            rf = _maybe_int(s.split("=", 1)[1])
                            cur_c["real_father_id"] = rf
                            if build_parents and rf is not None:
                                pm = parent_map.setdefault(cur_cid, {"father_id": None, "mother_id": None, "real_father_id": None})
                                pm["real_father_id"] = rf
                        elif s.endswith("={"):
                            skip_depth = depth
                elif in_dead:
                    if in_dead_domain:
                        if rel_d == 2 and s == "}":
                            in_dead_domain = False
                        elif cur_c["keep"]:
                            cur_c["domain_title_ids"].extend(_parse_int_list(s))
                    elif rel_d == 2:
                        if s.startswith("domain={"):
                            if cur_c["keep"]:
                                cur_c["domain_title_ids"].extend(_parse_int_list(s.split("=", 1)[1]))
                            if not s.endswith("}"):
                                in_dead_domain = True
                        elif s.endswith("={"):
                            skip_depth = depth
                        elif "=" in s:
                            k, v = s.split("=", 1)
                            v_clean = _strip_quotes(v)
                            if k == "date":
                                cur_c["death"] = v_clean
                            elif k == "government":
                                cur_c["government"] = v_clean
                            elif k == "liege":
                                cur_c["dead_liege_id"] = _maybe_int(v_clean)
                            elif k == "liege_title":
                                cur_c["dead_liege_title_id"] = _maybe_int(v_clean)
                elif in_landed:
                    if in_landed_domain:
                        if rel_d == 2 and s == "}":
                            in_landed_domain = False
                        elif cur_c["keep"]:
                            cur_c["domain_title_ids"].extend(_parse_int_list(s))
                    elif in_landed_laws:
                        if rel_d == 2 and s == "}":
                            in_landed_laws = False
                        elif cur_c["keep"]:
                            cur_c["laws"].extend(_parse_str_list(s))
                    elif rel_d == 2:
                        if s.startswith("domain={"):
                            if cur_c["keep"]:
                                cur_c["domain_title_ids"].extend(_parse_int_list(s.split("=", 1)[1]))
                            if not s.endswith("}"):
                                in_landed_domain = True
                        elif s.startswith("laws={"):
                            if cur_c["keep"]:
                                cur_c["laws"].extend(_parse_str_list(s.split("=", 1)[1]))
                            if not s.endswith("}"):
                                in_landed_laws = True
                        elif s.endswith("={"):
                            skip_depth = depth
                        elif s.startswith("government="):
                            cur_c["government"] = _strip_quotes(s.split("=", 1)[1])

        _flush_char()

    _scan_char_sections(seed_char_ids, include_playable=True, build_parents=True)

    # Pull any missing immediate parents of retained characters so lineage/culture chains stay intact
    missing_parents: set[int] = set()
    for cid in list(chars.keys()):
        pm = parent_map.get(cid)
        if not pm:
            continue
        for pk in ("father_id", "mother_id", "real_father_id"):
            pid = pm.get(pk)
            if pid is not None and pid not in chars:
                missing_parents.add(pid)

    if missing_parents:
        log(f"  Fetching {len(missing_parents)} missing parent records in targeted follow-up scan ...")
        _scan_char_sections(missing_parents, include_playable=False, build_parents=False)

    # Attach parents and decode traits
    for cid, cdata in chars.items():
        pm = parent_map.get(cid, {})
        cdata["father_id"] = pm.get("father_id")
        cdata["mother_id"] = pm.get("mother_id")
        if cdata["real_father_id"] is None:
            cdata["real_father_id"] = pm.get("real_father_id")
        tids = cdata.pop("trait_ids", [])
        cdata["traits"] = [
            traits_lookup[tid] if 0 <= tid < len(traits_lookup) else f"trait_{tid}"
            for tid in tids
        ]

    log(f"  Pass 2 finished in {time.time() - t0:.2f}s: extracted {len(chars)} characters.")
    return chars, parent_map


def build_datasets(
    p1: dict[str, Any],
    chars: dict[int, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    meta_date: str = p1["meta_date"]
    titles_by_id: dict[int, dict[str, Any]] = p1["titles_by_id"]
    dynasty_houses: dict[int, dict[str, Any]] = p1["dynasty_houses"]
    dynasties: dict[int, dict[str, Any]] = p1["dynasties"]
    religions: dict[int, dict[str, Any]] = p1["religions"]
    holy_sites: dict[int, dict[str, Any]] = p1["holy_sites"]
    faiths: dict[int, dict[str, Any]] = p1["faiths"]
    rites: dict[int, dict[str, Any]] = p1["rites"]
    county_mgr: dict[str, dict[str, Any]] = p1["county_mgr"]
    cultures: dict[int, dict[str, Any]] = p1["cultures"]
    artifacts_raw: dict[int, dict[str, Any]] = p1["artifacts_raw"]
    domiciles: dict[int, dict[str, Any]] = p1["domiciles"]
    clerical_regions: dict[int, dict[str, Any]] = p1["clerical_regions"]

    tid_to_key: dict[int, str] = {
        tid: t["key"] for tid, t in titles_by_id.items() if t.get("key")
    }
    key_to_tid: dict[str, int] = {k: tid for tid, k in tid_to_key.items()}

    # Load existing repository datasets to avoid duplicating extraction work
    with open(DATA_DIR / "barony_physical_and_event_context.json", "r", encoding="utf-8") as f:
        barony_phys_raw = json.load(f)
    barony_phys = barony_phys_raw.get("baronies", {})

    with open(DATA_DIR / "barony_coinage_rulers.json", "r", encoding="utf-8") as f:
        coinage_raw = json.load(f)
    coinage_baronies = coinage_raw.get("baronies", {})

    with open(DATA_DIR / "ck3_culture_to_iso_and_generics.json", "r", encoding="utf-8") as f:
        c2iso_raw = json.load(f)
    c2iso_by_id = {c["id"]: c for c in c2iso_raw.get("cultures", {}).values() if "id" in c}

    with open(DATA_DIR / "ck3_title_tree.json", "r", encoding="utf-8") as f:
        title_tree = json.load(f)

    # Collect canonical de jure title keys and their structural tier from ck3_title_tree.json
    canonical_de_jure_tiers: dict[str, str] = {}
    for ek, ev in title_tree.items():
        canonical_de_jure_tiers[ek] = "empire"
        for kk, kv in ev.get("kingdoms", {}).items():
            canonical_de_jure_tiers[kk] = "kingdom"
            for dk, dv in kv.get("duchies", {}).items():
                canonical_de_jure_tiers[dk] = "duchy"
                for ck, cv in dv.get("counties", {}).items():
                    canonical_de_jure_tiers[ck] = "county"
                    for bk in cv.get("baronies", []):
                        canonical_de_jure_tiers[bk] = "barony"

    # Map province_id -> barony_key / county_key from barony_physical_and_event_context.json
    prov_to_barony: dict[int, str] = {}
    prov_to_county: dict[int, str] = {}
    county_to_baronies: dict[str, list[str]] = defaultdict(list)
    for bk, binfo in barony_phys.items():
        pid = binfo.get("province_id")
        ck = binfo.get("county_key")
        if pid is not None:
            prov_to_barony[int(pid)] = bk
            if ck:
                prov_to_county[int(pid)] = ck
        if ck:
            county_to_baronies[ck].append(bk)

    # -------------------------------------------------------------------------
    # 1. save_cultures_metadata.json
    # -------------------------------------------------------------------------
    cultures_out: dict[str, Any] = {}
    for cid in sorted(cultures.keys()):
        c = cultures[cid]
        iso_rec = c2iso_by_id.get(cid, {})
        tmpl = c.get("culture_template")
        disp_name = c.get("name") or iso_rec.get("name") or (tmpl.replace("_", " ").title() if tmpl else f"culture_{cid}")
        era_join: dict[str, int] = {}
        era_left: dict[str, int] = {}
        current_era: str | None = None
        for ed in c["culture_era_data"]:
            et = ed["type"]
            if "join" in ed:
                era_join[et] = ed["join"]
            if "left" in ed:
                era_left[et] = ed["left"]
            if ed.get("progress", 0) > 0 or ("join" in ed and "left" not in ed):
                current_era = et
        # Base cultures start in tribal (or early_medieval at 867) without join field on their starting era
        if not current_era and c["culture_era_data"]:
            for ed in c["culture_era_data"]:
                if "left" not in ed and (ed.get("progress") is not None or ed["type"] == "culture_era_tribal"):
                    current_era = ed["type"]
                    break

        cultures_out[str(cid)] = {
            "culture_id": cid,
            "culture_template": tmpl,
            "name": disp_name,
            "collective_noun": c.get("collective_noun"),
            "prefix": c.get("prefix"),
            "created": c.get("created"),
            "head_char_id": c.get("head_char_id"),
            "heritage": c.get("heritage"),
            "language": c.get("language"),
            "ethos": c.get("ethos"),
            "traditions": c["traditions"],
            "parents": c["parents"],
            "culture_era_data": c["culture_era_data"],
            "era_join_years": era_join,
            "era_left_years": era_left,
            "current_era": current_era,
            "unlocked_innovations": sorted(c["unlocked_innovations"]),
            "in_progress_innovations": dict(sorted(c["in_progress_innovations"].items())),
            "morphology_family": iso_rec.get("morphology_family"),
            "transmission_profile": iso_rec.get("transmission_profile"),
            "is_tarraconian_core": bool(iso_rec.get("is_tarraconian_core", False)),
            "is_sinosphere_heritage": bool(iso_rec.get("is_sinosphere_heritage", False)),
        }

    # -------------------------------------------------------------------------
    # 2. save_ecclesiastical_context.json
    # -------------------------------------------------------------------------
    holy_sites_out: dict[str, Any] = {}
    for hsid in sorted(holy_sites.keys()):
        hs = holy_sites[hsid]
        btid = hs["barony_title_id"]
        bkey = tid_to_key.get(btid) if btid is not None else None
        holy_sites_out[str(hsid)] = {
            "holy_site_id": hsid,
            "holy_site_type": hs["holy_site_type"],
            "barony_title_id": btid,
            "barony_key": bkey,
            "is_active": hs["is_active"],
            "faiths": hs["faiths"],
            "artifact_ids": hs.get("artifact_ids", []),
        }

    religions_out = {str(rid): religions[rid] for rid in sorted(religions.keys())}

    faiths_out: dict[str, Any] = {}
    for fid in sorted(faiths.keys()):
        fobj = faiths[fid]
        rid = fobj["religion_id"]
        robj = religions.get(rid, {}) if rid is not None else {}
        rh_tid = fobj["religious_head_title_id"]
        rh_key = tid_to_key.get(rh_tid) if rh_tid is not None else None
        hs_baronies = [
            holy_sites_out[str(hsid)]["barony_key"]
            for hsid in fobj["holy_site_ids"]
            if str(hsid) in holy_sites_out and holy_sites_out[str(hsid)]["barony_key"]
        ]
        is_aniconic = (
            "tenet_aniconism" in fobj["tenets"]
            or fobj["faith_type"] == "iconoclast"
            or robj.get("religion_type") == "islam_religion"
        )
        faiths_out[str(fid)] = {
            "faith_id": fid,
            "faith_type": fobj["faith_type"],
            "tag": fobj["tag"],
            "name": fobj["name"],
            "religion_id": rid,
            "religion_type": robj.get("religion_type"),
            "religion_family": robj.get("family"),
            "main_rite": fobj["main_rite"],
            "religious_head_title_id": rh_tid,
            "religious_head_key": rh_key,
            "holy_site_ids": fobj["holy_site_ids"],
            "holy_site_baronies": hs_baronies,
            "saints": fobj["saints"],
            "tenets": fobj["tenets"],
            "doctrines": fobj["doctrines"],
            "is_aniconic": is_aniconic,
        }

    rites_out: dict[str, Any] = {}
    for rid in sorted(rites.keys()):
        r_obj = rites[rid]
        fid = r_obj["faith_id"]
        f_out = faiths_out.get(str(fid), {}) if fid is not None else {}
        is_aniconic = (
            "tenet_aniconism" in r_obj["tenets"]
            or bool(f_out.get("is_aniconic", False))
        )
        rites_out[str(rid)] = {
            "rite_id": rid,
            "rite_type": r_obj["rite_type"],
            "name": r_obj["name"],
            "faith_id": fid,
            "religion_id": f_out.get("religion_id"),
            "religion_type": f_out.get("religion_type"),
            "founder_id": r_obj["founder_id"],
            "head_of_rite_id": r_obj["head_of_rite_id"],
            "tenets": r_obj["tenets"],
            "doctrines": r_obj["doctrines"],
            "is_aniconic": is_aniconic,
        }

    # Build domiciles lookup first so clerical_regions and houses can link directly
    domiciles_out: dict[str, Any] = {}
    dom_by_owner_tid: dict[int, dict[str, Any]] = {}
    eccl_dom_count = 0
    for dom_id in sorted(domiciles.keys()):
        d_obj = domiciles[dom_id]
        otid = d_obj["owner_title_id"]
        okey = tid_to_key.get(otid) if otid is not None else None
        ot_rec = titles_by_id.get(otid, {}) if otid is not None else {}
        pid = d_obj["province_id"]
        bkey = prov_to_barony.get(pid) if pid is not None else None
        ckey = prov_to_county.get(pid) if pid is not None else None
        rec = {
            "domicile_id": dom_id,
            "domicile_type": d_obj["domicile_type"],
            "owner_title_id": otid,
            "owner_title_key": okey,
            "owner_holder_id": ot_rec.get("holder"),
            "province_id": pid,
            "barony_key": bkey,
            "county_key": ckey,
            "buildings": d_obj["buildings"],
        }
        domiciles_out[str(dom_id)] = rec
        if otid is not None:
            dom_by_owner_tid[otid] = rec
        if d_obj["domicile_type"] == "ecclesiastical_domicile":
            eccl_dom_count += 1

    clerical_regions_out: dict[str, Any] = {}
    for crm_id in sorted(clerical_regions.keys()):
        cr = clerical_regions[crm_id]
        tid = cr["title_id"]
        tkey = tid_to_key.get(tid) if tid is not None else None
        if not tkey:
            continue
        c_keys = [tid_to_key[cid] for cid in cr["county_title_ids"] if cid in tid_to_key]
        rid = cr["rite_id"]
        r_out = rites_out.get(str(rid), {}) if rid is not None else {}
        eccl_dom = dom_by_owner_tid.get(tid) if tid is not None else None
        clerical_regions_out[tkey] = {
            "region_id": crm_id,
            "title_id": tid,
            "title_key": tkey,
            "rite_id": rid,
            "faith_id": r_out.get("faith_id"),
            "county_keys": c_keys,
            "ecclesiastical_domicile": eccl_dom,
        }

    # Include any d_et_* archdioceses present in landed_titles even if dormant/inactive in clerical_region_manager
    dormant_arch_count = 0
    for tid, tobj in sorted(titles_by_id.items()):
        tkey = tobj.get("key") or ""
        if tkey.startswith("d_et_") and tkey not in clerical_regions_out:
            dormant_arch_count += 1
            clerical_regions_out[tkey] = {
                "region_id": None,
                "title_id": tid,
                "title_key": tkey,
                "rite_id": None,
                "faith_id": None,
                "county_keys": [],
                "ecclesiastical_domicile": dom_by_owner_tid.get(tid),
                "is_dormant_in_save": True,
            }

    # -------------------------------------------------------------------------
    # 3. save_dynasties_and_houses.json
    # -------------------------------------------------------------------------
    dynasties_out: dict[str, Any] = {}
    for did in sorted(dynasties.keys()):
        d = dynasties[did]
        dynasties_out[str(did)] = d

    houses_out: dict[str, Any] = {}
    for hid in sorted(dynasty_houses.keys()):
        h = dynasty_houses[hid]
        htid = h["house_title_id"]
        htkey = tid_to_key.get(htid) if htid is not None else None
        dom_rec = dom_by_owner_tid.get(htid) if htid is not None else None
        if dom_rec is None and htid is not None:
            ht_dom_id = titles_by_id.get(htid, {}).get("domicile_id")
            if ht_dom_id is not None:
                dom_rec = domiciles_out.get(str(ht_dom_id))

        raw_hname = h["localized_name"] or h["name"] or ""
        if raw_hname.startswith("dynn_"):
            raw_hname = raw_hname[len("dynn_"):]
        clean_hname = clean_ck3_name(raw_hname)

        houses_out[str(hid)] = {
            "house_id": hid,
            "dynasty_id": h["dynasty_id"],
            "name": h["name"],
            "localized_name": h["localized_name"],
            "clean_name": clean_hname,
            "prefix": h["prefix"],
            "found_date": h["found_date"],
            "is_historical_house": h["is_historical_house"],
            "parent_house": h["parent_house"],
            "founder_id": h["founder_id"],
            "head_of_house": h["head_of_house"],
            "house_title_id": htid,
            "house_title_key": htkey,
            "historical_heads": h["historical_heads"],
            "prestige": h["prestige"],
            "domicile": dom_rec,
        }

    # -------------------------------------------------------------------------
    # 4. save_characters_867_1194.json (with resolved culture & faith/rite)
    # -------------------------------------------------------------------------
    def _resolve_char_culture(cid: int, seen: set[int] | None = None) -> tuple[int | None, str]:
        if seen is None:
            seen = set()
        if cid in seen:
            return None, "unresolved"
        seen.add(cid)
        ch = chars.get(cid)
        if not ch:
            return None, "unresolved"
        if ch["culture_id"] is not None:
            return ch["culture_id"], "explicit"
        fid = ch.get("father_id")
        if fid is not None and fid in chars:
            fc, _ = _resolve_char_culture(fid, seen)
            if fc is not None:
                return fc, "father_fallback"
        mid = ch.get("mother_id")
        if mid is not None and mid in chars:
            mc, _ = _resolve_char_culture(mid, seen)
            if mc is not None:
                return mc, "mother_fallback"
        hid = ch.get("dynasty_house_id")
        if hid is not None and str(hid) in houses_out:
            hhead = houses_out[str(hid)].get("head_of_house")
            if hhead is not None and hhead != cid and hhead in chars:
                hc, _ = _resolve_char_culture(hhead, seen)
                if hc is not None:
                    return hc, "house_head_fallback"
            if houses_out[str(hid)].get("dynasty_id") == 1582:
                return 316, "chatenois_imperial_fallback"
        return None, "unresolved"

    chars_out: dict[str, Any] = {}
    for cid in sorted(chars.keys()):
        ch = chars[cid]
        res_cid, res_mode = _resolve_char_culture(cid)
        c_name = cultures_out[str(res_cid)]["name"] if res_cid is not None and str(res_cid) in cultures_out else None
        decoded_fn = decode_ck3_personal_name(ch["first_name_raw"], culture=c_name)
        decoded_nn = clean_ck3_name(ch["nickname_raw"], culture=c_name) if ch["nickname_raw"] else ""

        hid = ch["dynasty_house_id"]
        h_rec = houses_out.get(str(hid)) if hid is not None else None
        did = h_rec["dynasty_id"] if h_rec else None

        rid = ch["rite_id"]
        r_rec = rites_out.get(str(rid)) if rid is not None else None
        faith_id = r_rec["faith_id"] if r_rec else None
        f_rec = faiths_out.get(str(faith_id)) if faith_id is not None else None

        rec: dict[str, Any] = {
            "char_id": cid,
            "source_bucket": ch["source_bucket"],
            "first_name": decoded_fn["clean_name"],
        }
        if decoded_fn["clean_name"] != ch["first_name_raw"] and ch["first_name_raw"]:
            rec["raw_first_name"] = ch["first_name_raw"]
        if decoded_fn["hanzi_chars"]:
            rec["hanzi_chars"] = decoded_fn["hanzi_chars"]
        if decoded_nn:
            rec["nickname"] = decoded_nn
        if ch["alive"]:
            rec["alive"] = True
        if ch["was_playable"]:
            rec["was_playable"] = True
        if ch["birth"]:
            rec["birth"] = ch["birth"]
        if ch["death"]:
            rec["death"] = ch["death"]
        if ch["culture_id"] is not None:
            rec["culture_id"] = ch["culture_id"]
        if res_cid is not None:
            rec["resolved_culture_id"] = res_cid
        if res_mode != "explicit":
            rec["culture_resolution_mode"] = res_mode
        if rid is not None:
            rec["rite_id"] = rid
        if faith_id is not None:
            rec["faith_id"] = faith_id
        if r_rec and r_rec.get("is_aniconic"):
            rec["is_aniconic_faith"] = True
        if hid is not None:
            rec["dynasty_house_id"] = hid
        if did is not None:
            rec["dynasty_id"] = did
        if ch["is_female"]:
            rec["is_female"] = True
        if ch["father_id"] is not None:
            rec["father_id"] = ch["father_id"]
        if ch["mother_id"] is not None:
            rec["mother_id"] = ch["mother_id"]
        if ch["real_father_id"] is not None:
            rec["real_father_id"] = ch["real_father_id"]
        if ch["traits"]:
            rec["traits"] = ch["traits"]
        if ch["government"]:
            rec["government"] = ch["government"]
        if ch["dead_liege_id"] is not None:
            rec["dead_liege_id"] = ch["dead_liege_id"]
        if ch["dead_liege_title_id"] is not None:
            rec["dead_liege_title_id"] = ch["dead_liege_title_id"]
        if ch["laws"]:
            rec["laws"] = ch["laws"]
        chars_out[str(cid)] = rec

    # -------------------------------------------------------------------------
    # 5. title_sovereign_histories.json (with tenure intervals & independence)
    # -------------------------------------------------------------------------
    # First pass over titles: build tenure intervals for each title so we can query
    # whether a higher-tier de jure liege title was actively held by another ruler at date t.
    title_intervals_by_key: dict[str, list[dict[str, Any]]] = {}
    active_title_intervals: dict[str, list[tuple[float, float, int | None]]] = {}

    for tid, tobj in sorted(titles_by_id.items()):
        tkey = tobj.get("key")
        if not tkey:
            continue
        hist = tobj["history"]
        ivs: list[dict[str, Any]] = []
        if hist:
            # Synthesize tenure intervals preserving exact chronological sequence
            cur_holder: int | None = hist[0].get("holder")
            cur_start: str = hist[0]["date"]
            cur_type: str = hist[0]["type"]
            for h in hist[1:]:
                if h["type"] == "destroyed":
                    ivs.append({
                        "start": cur_start,
                        "end": h["date"],
                        "holder_id": cur_holder,
                        "start_event": cur_type,
                        "end_event": "destroyed",
                    })
                    cur_holder = None
                    cur_start = h["date"]
                    cur_type = "destroyed"
                else:
                    if cur_holder is not None and cur_type != "destroyed":
                        ivs.append({
                            "start": cur_start,
                            "end": h["date"],
                            "holder_id": cur_holder,
                            "start_event": cur_type,
                            "end_event": h["type"],
                        })
                    cur_holder = h.get("holder")
                    cur_start = h["date"]
                    cur_type = h["type"]
            # Final interval up to 1194.7.28 if currently held
            final_holder = tobj.get("holder") if tobj.get("holder") is not None else cur_holder
            if cur_type != "destroyed" and final_holder is not None:
                ivs.append({
                    "start": cur_start,
                    "end": meta_date,
                    "holder_id": final_holder,
                    "start_event": cur_type,
                    "end_event": "incumbent_1194",
                })
        elif tobj.get("holder") is not None:
            ivs.append({
                "start": tobj.get("date") or "867.1.1",
                "end": meta_date,
                "holder_id": tobj["holder"],
                "start_event": "incumbent_snapshot",
                "end_event": "incumbent_1194",
            })

        title_intervals_by_key[tkey] = ivs
        active_title_intervals[tkey] = [
            (date_to_years(iv["start"]), date_to_years(iv["end"]), iv["holder_id"])
            for iv in ivs
            if iv["holder_id"] is not None
        ]

    # Build character -> max active tier at any year y
    char_active_titles: dict[int, list[tuple[float, float, int, str]]] = defaultdict(list)
    for tkey, ivs in title_intervals_by_key.items():
        tier = infer_title_tier(tkey)
        trank = TIER_RANK.get(tier, -1)
        if trank < 0:
            continue
        for iv in ivs:
            hid = iv["holder_id"]
            if hid is not None:
                char_active_titles[hid].append((date_to_years(iv["start"]), date_to_years(iv["end"]), trank, tkey))

    def _holder_at(tkey: str | None, yr: float) -> int | None:
        if not tkey or tkey not in active_title_intervals:
            return None
        for s_y, e_y, hid in active_title_intervals[tkey]:
            if s_y <= yr <= e_y:
                return hid
        return None

    def _get_top_de_facto_liege(tid: int) -> tuple[int, int | None]:
        visited: set[int] = set()
        cur = tid
        while cur not in visited:
            visited.add(cur)
            tobj = titles_by_id.get(cur)
            if not tobj:
                break
            dfl = tobj.get("de_facto_liege_id")
            if dfl is None or dfl == cur or dfl not in titles_by_id:
                return cur, tobj.get("holder")
            cur = dfl
        return cur, titles_by_id.get(cur, {}).get("holder")

    def _infer_independence(tkey: str, tier: str, tobj: dict[str, Any], iv: dict[str, Any]) -> tuple[bool, str]:
        hid = iv["holder_id"]
        if hid is None:
            return False, "unheld"
        if tier == "hegemony":
            return True, "hegemony_tier"
        if iv["start_event"] == "independency":
            return True, "history_independency_event"
        if iv["start_event"] == "swear_fealty":
            return False, "history_swear_fealty_event"

        # Incumbent 1194 interval: walk full de_facto_liege chain to top liege
        if iv["end_event"] == "incumbent_1194" and tobj.get("holder") == hid:
            top_tid, top_holder = _get_top_de_facto_liege(tobj["title_id"])
            if top_tid == tobj["title_id"]:
                return True, "1194_no_de_facto_liege"
            if top_holder is not None and top_holder != hid:
                return False, "1194_top_de_facto_liege_other"
            return True, "1194_top_de_facto_liege_self"

        # Dead character snapshot from dead_data (authoritative when interval ends near/at death)
        ch = chars_out.get(str(hid), {})
        dl_id = ch.get("dead_liege_id")
        death_str = ch.get("death")
        near_death = bool(death_str and abs(date_to_years(iv["end"]) - date_to_years(death_str)) <= 0.25)
        if dl_id is not None and near_death:
            if dl_id == hid:
                return True, "dead_data_self_liege"
            return False, "dead_data_liege_other"

        # Check whether any de jure parent title is held by a higher-tier ruler at interval start
        probe_y = date_to_years(iv["start"]) + 0.05
        dj_id = tobj.get("de_jure_liege_id")
        seen_dj = set()
        while dj_id is not None and dj_id not in seen_dj:
            seen_dj.add(dj_id)
            dj_obj = titles_by_id.get(dj_id)
            if not dj_obj:
                break
            dj_key = dj_obj.get("key")
            dj_holder = _holder_at(dj_key, probe_y)
            if dj_holder is not None and dj_holder != hid:
                return False, "inferred_active_de_jure_liege"
            dj_id = dj_obj.get("de_jure_liege_id")

        if dl_id is not None and dl_id != hid:
            return False, "dead_data_liege_other_prior"

        return True, "inferred_no_active_liege"

    def _compact_title_history_names(tkey: str, raw_names: list[dict[str, str]]) -> list[dict[str, str]]:
        """Deduplicates the mod's cn_tarr_* <-> raw_key pulse toggles while preserving real renames."""
        if not raw_names:
            return []
        compacted: list[dict[str, str]] = []
        seen_cn_tarr = False
        for entry in raw_names:
            nm = entry.get("name", "")
            # Once cn_tarr_* has been applied, ignore transient resets back to raw title key / cn_tarr_*
            if seen_cn_tarr and (nm == tkey or nm.startswith("cn_tarr_")):
                continue
            if nm.startswith("cn_tarr_"):
                seen_cn_tarr = True
            if not compacted or compacted[-1]["name"] != nm:
                compacted.append(entry)
        return compacted

    titles_out: dict[str, Any] = {}
    for tid in sorted(titles_by_id.keys()):
        tobj = titles_by_id[tid]
        tkey = tobj.get("key")
        if not tkey:
            continue
        tier = canonical_de_jure_tiers.get(tkey) or infer_title_tier(tkey)
        is_canonical_scope = (
            tkey in canonical_de_jure_tiers
            or tier in ("hegemony", "archdiocese")
            or tkey in ("k_papal_state", "k_orthodox")
        )
        ivs_out: list[dict[str, Any]] = []
        for iv in title_intervals_by_key.get(tkey, []):
            is_indep, indep_basis = _infer_independence(tkey, tier, tobj, iv)
            ivs_out.append({
                "start": iv["start"],
                "end": iv["end"],
                "holder_id": iv["holder_id"],
                "start_event": iv["start_event"],
                "end_event": iv["end_event"],
                "is_independent": is_indep,
                "independence_basis": indep_basis,
            })

        dj_liege_key = tid_to_key.get(tobj["de_jure_liege_id"]) if tobj["de_jure_liege_id"] is not None else None
        df_liege_key = tid_to_key.get(tobj["de_facto_liege_id"]) if tobj["de_facto_liege_id"] is not None else None
        cap_key = tid_to_key.get(tobj["capital_id"]) if tobj["capital_id"] is not None else None
        comp_names = _compact_title_history_names(tkey, tobj["title_history_names"])

        trec: dict[str, Any] = {
            "title_id": tid,
            "key": tkey,
            "tier": tier,
            "in_canonical_scope": is_canonical_scope,
        }
        if cap_key:
            trec["capital_key"] = cap_key
        if dj_liege_key:
            trec["de_jure_liege"] = dj_liege_key
        if df_liege_key:
            trec["de_facto_liege"] = df_liege_key
        if tobj["holder"] is not None:
            trec["holder_id"] = tobj["holder"]
        if tobj["date"]:
            trec["holder_date"] = tobj["date"]
        if tobj["lessee"] is not None:
            trec["lessee_id"] = tobj["lessee"]
        if tobj["capital_barony"]:
            trec["capital_barony"] = True
        if tobj["history_government"]:
            trec["history_government"] = tobj["history_government"]
        if tobj["succession_result_type"]:
            trec["succession_result_type"] = tobj["succession_result_type"]
        if tobj["history"]:
            trec["history"] = tobj["history"]
        if ivs_out:
            trec["tenure_intervals"] = ivs_out
        if comp_names:
            trec["title_history_names"] = comp_names

        titles_out[tkey] = trec

    # -------------------------------------------------------------------------
    # 6. province_institutions_867_1194.json (reusing barony_physical_and_event_context)
    # -------------------------------------------------------------------------
    counties_inst: dict[str, Any] = {}
    for ckey in sorted(county_mgr.keys()):
        cm = county_mgr[ckey]
        cid = cm["culture_id"]
        rid = cm["rite_id"]
        r_rec = rites_out.get(str(rid), {}) if rid is not None else {}
        fid = r_rec.get("faith_id")
        f_rec = faiths_out.get(str(fid), {}) if fid is not None else {}

        # Aggregate barony institutions inside this county from barony_physical_and_event_context.json
        b_keys = sorted(county_to_baronies.get(ckey, []))
        special_buildings: list[str] = []
        great_buildings: list[str] = []
        duchy_buildings: list[str] = []
        has_tradeport = False
        has_mine = False
        has_university = False
        has_cathedral = False
        has_saint_shrine = False
        has_holy_order = False
        max_holding_tier = 0
        holding_types: dict[str, str] = {}

        for bk in b_keys:
            bp = barony_phys.get(bk, {})
            ht = bp.get("holding_type")
            if ht:
                holding_types[bk] = ht
            max_holding_tier = max(max_holding_tier, bp.get("holding_tier", 0))
            if bp.get("has_tradeport"):
                has_tradeport = True
            if bp.get("saint_shrine"):
                has_saint_shrine = True
            if bp.get("holy_order_lease"):
                has_holy_order = True
            spb = bp.get("special_building_type")
            if spb:
                special_buildings.append(spb)
                sp_l = spb.lower()
                if "mine" in sp_l:
                    has_mine = True
                if "university" in sp_l or "academy" in sp_l or "house_of_wisdom" in sp_l:
                    has_university = True
                if any(tok in sp_l for tok in ("cathedral", "notre_dame", "hagia_sophia", "st_peter", "mosque", "temple")):
                    has_cathedral = True
            grb = bp.get("great_building_type")
            if grb:
                great_buildings.append(grb)
            dcb = bp.get("duchy_capital_building")
            if dcb:
                duchy_buildings.append(dcb)

        # Check guilds/markets/cathedral families in building_families
        has_guilds_or_market = any(
            any(tok in fam for tok in ("guild", "market", "tradeport", "port"))
            for bk in b_keys
            for fam in barony_phys.get(bk, {}).get("building_families", [])
        )

        counties_inst[ckey] = {
            "county_key": ckey,
            "snapshot_date": meta_date,
            "is_1194_endstate_snapshot": True,
            "development_1194": cm["development"],
            "county_control_1194": cm["county_control"],
            "culture_id_1194": cid,
            "culture_name_1194": cultures_out[str(cid)]["name"] if cid is not None and str(cid) in cultures_out else None,
            "rite_id_1194": rid,
            "faith_id_1194": fid,
            "faith_type_1194": f_rec.get("faith_type"),
            "religion_type_1194": f_rec.get("religion_type"),
            "shattered_by_plague": cm["shattered_by_plague"],
            "barony_keys": b_keys,
            "holding_types": holding_types,
            "max_holding_tier": max_holding_tier,
            "special_buildings": sorted(set(special_buildings)),
            "great_buildings": sorted(set(great_buildings)),
            "duchy_capital_buildings": sorted(set(duchy_buildings)),
            "has_tradeport": has_tradeport,
            "has_guilds_or_market": has_guilds_or_market,
            "has_mine": has_mine,
            "has_university": has_university,
            "has_cathedral": has_cathedral,
            "has_saint_shrine": has_saint_shrine,
            "has_holy_order": has_holy_order,
        }

    # -------------------------------------------------------------------------
    # 7. save_artifacts_867_1194.json (strictly historically vetted artifacts)
    # -------------------------------------------------------------------------
    # Map artifact_id -> holy_site_id from religion.holy_sites[].inventory.artifacts
    art_to_holy_site: dict[int, int] = {}
    for hsid, hs in holy_sites.items():
        for aid in hs.get("artifact_ids", []):
            art_to_holy_site[aid] = hsid

    artifacts_out: dict[str, Any] = {}
    art_class_counts: Counter[str] = Counter()
    art_excluded_reasons: Counter[str] = Counter()

    for aid in sorted(artifacts_raw.keys()):
        a = artifacts_raw[aid]
        tp = (a.get("type") or "").lower()
        tmpl = (a.get("template") or "").lower()
        rarity = (a.get("rarity") or "").lower()
        clean_name = _clean_ck3_markup(a.get("name"))
        clean_desc = _clean_ck3_markup(a.get("description"))
        name_l = clean_name.lower()
        is_hist_unique = bool(a.get("is_historical_unique"))
        is_stolen = bool(a.get("is_stolen"))
        hs_id = a.get("holy_site_id")
        if hs_id is None and aid in art_to_holy_site:
            hs_id = art_to_holy_site[aid]
        is_in_holy_site = hs_id is not None

        # Classify against strict historical vetting rules
        art_class: str | None = None
        personal_seal_eligible = False
        title_symbol_eligible = False
        tincture_eligible = False
        hunt_site_fallback_eligible = False

        if tp == "chronicle":
            art_class = "campaign_legend_chronicle"
            personal_seal_eligible = True
            title_symbol_eligible = True  # local shrine motif for named site only

        elif tp == "seal_of_investiture_court" or tmpl == "paiza_artifact_template":
            art_class = "imperial_seal_of_investiture"
            personal_seal_eligible = False
            title_symbol_eligible = not is_stolen

        elif is_in_holy_site or tmpl in RELIC_TEMPLATES or a.get("has_relic_religion_var"):
            # Skip boilerplate generic "Holy Banner" unless physically enshrined in a holy site
            if name_l == "holy banner" and not is_in_holy_site:
                art_excluded_reasons["generic_holy_banner_not_enshrined"] += 1
                continue
            # Skip generic Buddhist/Confucian books unless historical_unique or enshrined in a holy site
            if tp == "book" and not is_in_holy_site and not is_hist_unique:
                art_excluded_reasons["ordinary_book"] += 1
                continue
            art_class = "enshrined_holy_relic"
            personal_seal_eligible = True
            # Only eligible for title symbols when in-situ enshrined OR non-stolen faith-aligned relic
            title_symbol_eligible = bool(is_in_holy_site or (not is_stolen and (is_hist_unique or tmpl in ("pam_saint_relic_template", "christian_relic_template", "saintly_bones_template"))))

        elif is_hist_unique or name_l in HISTORICAL_STANDARD_NAMES:
            art_class = "historical_unique_standard_or_regalia"
            personal_seal_eligible = True
            title_symbol_eligible = not is_stolen
            tincture_eligible = (name_l in HISTORICAL_STANDARD_NAMES and not is_stolen)

        elif tmpl == "pilgrim_badge_template":
            art_class = "personal_pilgrimage_badge"
            personal_seal_eligible = True
            title_symbol_eligible = False  # personal souvenir never overwrites unrelated county arms

        elif (
            tp in ("animal_hide", "animal_hide_big", "animal_trinket", "animal_skull")
            or a.get("animal_type")
        ):
            atype = (a.get("animal_type") or "").lower()
            if not atype:
                for b in HERALDIC_HUNT_BEASTS:
                    if b in name_l:
                        atype = b
                        break
            if rarity in ("illustrious", "famed") and atype in HERALDIC_HUNT_BEASTS and "pelt" not in name_l:
                art_class = "legendary_hunt_trophy"
                personal_seal_eligible = True
                title_symbol_eligible = False
                hunt_site_fallback_eligible = True
            else:
                art_excluded_reasons["common_or_non_heraldic_hunt_trophy"] += 1
                continue

        elif (
            (tmpl in ("crown_wearable_template", "regalia_template") or tp in ("regalia_simple", "throne", "scepter_pedestal") or "crozier" in name_l)
            and rarity in ("illustrious", "famed")
            and "prize " not in name_l
        ):
            art_class = "historical_unique_standard_or_regalia"
            personal_seal_eligible = True
            title_symbol_eligible = bool((not is_stolen) and ("crozier" in name_l or tp in ("regalia_simple", "throne") or a.get("bound_title_id") is not None))

        else:
            if tp in ZERO_ELIGIBILITY_ARTIFACT_TYPES:
                art_excluded_reasons[f"zero_eligibility_{tp}"] += 1
            elif tp == "wall_big":
                art_excluded_reasons["warbanner_or_house_banner"] += 1
            elif tp in ("book", "miscellaneous"):
                art_excluded_reasons[f"ordinary_{tp}"] += 1
            else:
                art_excluded_reasons[f"low_signal_{tp or 'unknown'}"] += 1
            continue

        # Normalize history into chronological order (CK3 stores newest-first)
        hist_chron = list(reversed(a.get("history", [])))
        created_entry = next(
            (e for e in hist_chron if e.get("type") in ("created", "created_before_history", "discovered")),
            hist_chron[0] if hist_chron else None,
        )
        enshrined_entry = next(
            (e for e in reversed(hist_chron) if e.get("type") == "enshrined"),
            None,
        )
        created_date = created_entry.get("date") if created_entry else None
        created_year = parse_date_tuple(created_date)[0] if created_date else None
        if created_year == 0:
            created_year = None
        created_prov = created_entry.get("location") if created_entry else None
        enshrined_prov = enshrined_entry.get("location") if enshrined_entry else None

        # Resolve religion
        rel_id = a.get("relic_religion_id")
        rel_type = religions.get(rel_id, {}).get("religion_type") if rel_id is not None else None
        if not rel_type:
            rel_type = _infer_template_religion(a.get("template"))
        if not rel_type and hs_id is not None and str(hs_id) in holy_sites_out:
            hs_faiths = holy_sites_out[str(hs_id)].get("faiths", [])
            if hs_faiths and str(hs_faiths[0]) in faiths_out:
                rel_type = faiths_out[str(hs_faiths[0])].get("religion_type")

        # Extract any ONCLICK:TITLE IDs mentioned in raw description
        ref_tids = [int(m) for m in _CK3_ONCLICK_TITLE_RE.findall(a.get("description") or "") if m.isdigit()]
        ref_tkeys = sorted({tid_to_key[t] for t in ref_tids if t in tid_to_key})

        btid = a.get("bound_title_id")
        btkey = tid_to_key.get(btid) if btid is not None else None
        hs_bkey = holy_sites_out[str(hs_id)]["barony_key"] if hs_id is not None and str(hs_id) in holy_sites_out else None
        pb_prov = a.get("pilgrim_badge_province_id")

        rec_art: dict[str, Any] = {
            "artifact_id": aid,
            "artifact_class": art_class,
            "name": clean_name,
            "type": a.get("type"),
            "rarity": a.get("rarity"),
            "personal_seal_eligible": personal_seal_eligible,
            "title_symbol_eligible": title_symbol_eligible,
            "tincture_eligible": tincture_eligible,
        }
        if a.get("template"):
            rec_art["template"] = a["template"]
        if clean_desc:
            rec_art["description"] = clean_desc[:400]
        if is_hist_unique:
            rec_art["is_historical_unique"] = True
        if is_stolen:
            rec_art["is_stolen"] = True
        if hunt_site_fallback_eligible:
            rec_art["hunt_site_fallback_eligible"] = True
        if a.get("owner_id") is not None:
            rec_art["owner_id"] = a["owner_id"]
        if btkey:
            rec_art["bound_title_key"] = btkey
        if hs_id is not None:
            rec_art["holy_site_id"] = hs_id
        if hs_bkey:
            rec_art["holy_site_barony_key"] = hs_bkey
        if rel_id is not None:
            rec_art["relic_religion_id"] = rel_id
        if rel_type:
            rec_art["relic_religion_type"] = rel_type
        if a.get("animal_type"):
            rec_art["animal_type"] = a["animal_type"]
        if pb_prov is not None:
            rec_art["pilgrim_shrine_province_id"] = pb_prov
            if pb_prov in prov_to_barony:
                rec_art["pilgrim_shrine_barony_key"] = prov_to_barony[pb_prov]
            if pb_prov in prov_to_county:
                rec_art["pilgrim_shrine_county_key"] = prov_to_county[pb_prov]
        if created_date:
            rec_art["created_date"] = created_date
        if created_year is not None:
            rec_art["created_year"] = created_year
        if created_entry and created_entry.get("actor") is not None:
            rec_art["creator_id"] = created_entry["actor"]
        if created_entry and created_entry.get("recipient") is not None:
            rec_art["first_recipient_id"] = created_entry["recipient"]
        if created_prov is not None:
            rec_art["created_location_province_id"] = created_prov
            if created_prov in prov_to_barony:
                rec_art["created_location_barony_key"] = prov_to_barony[created_prov]
            if created_prov in prov_to_county:
                rec_art["created_location_county_key"] = prov_to_county[created_prov]
        if enshrined_entry:
            rec_art["enshrined_date"] = enshrined_entry.get("date")
            if enshrined_prov is not None and enshrined_prov in prov_to_barony:
                rec_art["enshrined_location_barony_key"] = prov_to_barony[enshrined_prov]
        if ref_tkeys:
            rec_art["referenced_title_keys"] = ref_tkeys
        if hist_chron:
            rec_art["history"] = hist_chron

        artifacts_out[str(aid)] = rec_art
        art_class_counts[art_class] += 1

    # Add extra seed chars from barony_coinage_rulers if any weren't in titles
    # (already covered if they came from county histories, logged for transparency)
    coinage_missing = sum(
        1 for b in coinage_baronies.values()
        if b.get("holder_id") is not None and str(b["holder_id"]) not in chars_out
    )

    return {
        "save_ecclesiastical_context.json": {
            "metadata": {
                "schema_version": "2.0.0",
                "save_date": meta_date,
                "total_religions": len(religions_out),
                "total_faiths": len(faiths_out),
                "total_rites": len(rites_out),
                "total_holy_sites": len(holy_sites_out),
                "total_clerical_regions": len(clerical_regions_out),
                "dormant_archdioceses_added": dormant_arch_count,
                "ecclesiastical_domiciles": eccl_dom_count,
            },
            "religions": religions_out,
            "holy_sites": holy_sites_out,
            "faiths": faiths_out,
            "rites": rites_out,
            "clerical_regions": dict(sorted(clerical_regions_out.items())),
        },
        "save_cultures_metadata.json": {
            "metadata": {
                "schema_version": "2.0.0",
                "save_date": meta_date,
                "total_cultures": len(cultures_out),
            },
            "cultures": cultures_out,
        },
        "save_dynasties_and_houses.json": {
            "metadata": {
                "schema_version": "2.0.0",
                "save_date": meta_date,
                "total_dynasties": len(dynasties_out),
                "total_houses": len(houses_out),
                "total_domiciles": len(domiciles_out),
                "ecclesiastical_domiciles": eccl_dom_count,
            },
            "dynasties": dynasties_out,
            "houses": houses_out,
            "domiciles": domiciles_out,
        },
        "save_characters_867_1194.json": {
            "metadata": {
                "schema_version": "2.0.0",
                "save_date": meta_date,
                "total_characters": len(chars_out),
                "coinage_holders_missing": coinage_missing,
            },
            "characters": chars_out,
        },
        "title_sovereign_histories.json": {
            "metadata": {
                "schema_version": "2.0.0",
                "save_date": meta_date,
                "total_titles": len(titles_out),
                "canonical_scope_titles": sum(1 for t in titles_out.values() if t["in_canonical_scope"]),
            },
            "titles": dict(sorted(titles_out.items())),
        },
        "province_institutions_867_1194.json": {
            "metadata": {
                "schema_version": "2.0.0",
                "save_date": meta_date,
                "snapshot_warning": "1194.07.28 end-state snapshot; Stage 2 must apply era/development interpolation gates before pre-1194 deposition.",
                "reused_province_source": "data/barony_physical_and_event_context.json",
                "total_counties": len(counties_inst),
            },
            "counties": counties_inst,
        },
        "save_artifacts_867_1194.json": {
            "metadata": {
                "schema_version": "2.0.0",
                "save_date": meta_date,
                "total_raw_artifacts_scanned": len(artifacts_raw),
                "total_vetted_artifacts": len(artifacts_out),
                "vetted_by_class": dict(sorted(art_class_counts.items())),
                "excluded_by_reason": dict(sorted(art_excluded_reasons.items())),
            },
            "artifacts": artifacts_out,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 1 extraction from melted_save.ck3 for Signa Imperii v2.")
    parser.add_argument("--save", type=Path, default=DEFAULT_SAVE_PATH, help="Path to melted_save.ck3")
    parser.add_argument("--out-dir", type=Path, default=DATA_DIR, help="Output directory (defaults to data/)")
    args = parser.parse_args()

    if not args.save.is_file():
        raise FileNotFoundError(f"Melted save not found: {args.save}")

    t_start = time.time()
    p1 = pass1_extract_world_structures(args.save)

    # Also seed all holder IDs from barony_coinage_rulers.json and owners of high-signal artifacts
    seed_ids = set(p1["referenced_char_ids"])
    for a in p1["artifacts_raw"].values():
        tp = (a.get("type") or "").lower()
        tmpl = (a.get("template") or "").lower()
        if (
            tp in ("chronicle", "seal_of_investiture_court", "regalia_simple", "throne")
            or tmpl in RELIC_TEMPLATES
            or tmpl in ("pilgrim_badge_template", "paiza_artifact_template", "crown_wearable_template", "regalia_template")
            or a.get("is_historical_unique")
            or a.get("holy_site_id") is not None
            or a.get("animal_type")
        ):
            if a.get("owner_id") is not None:
                seed_ids.add(a["owner_id"])
            for h in a.get("history", []):
                if h.get("actor") is not None:
                    seed_ids.add(h["actor"])
                if h.get("recipient") is not None:
                    seed_ids.add(h["recipient"])
    coinage_path = DATA_DIR / "barony_coinage_rulers.json"
    if coinage_path.is_file():
        with open(coinage_path, "r", encoding="utf-8") as f:
            coinage = json.load(f).get("baronies", {})
        for b in coinage.values():
            hid = b.get("holder_id")
            if isinstance(hid, int):
                seed_ids.add(hid)
            elif isinstance(hid, str) and hid.isdigit():
                seed_ids.add(int(hid))

    chars, _ = pass2_extract_characters(args.save, seed_ids, p1["traits_lookup"])
    outputs = build_datasets(p1, chars)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for fname, payload in outputs.items():
        out_path = args.out_dir / fname
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
        mb = out_path.stat().st_size / (1024 * 1024)
        log(f"Wrote {out_path} ({mb:.2f} MB)")

    log(f"Phase 1 extraction complete in {time.time() - t_start:.2f}s.")


if __name__ == "__main__":
    main()

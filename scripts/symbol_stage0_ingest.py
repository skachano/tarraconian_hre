#!/usr/bin/env python3
"""
symbol_stage0_ingest.py
-----------------------
Stage 0 of the Tarraconian Title Symbol Generation Pipeline (v2).

Reconciles the seven Phase 1 save-extraction datasets with the v2 naming
outputs, geography, saint shrine imagery, Sinosphere Hanzi calques,
Procedure 2 continuity audit, and Archdiocese register into a single
canonical index covering all 16,098 in-scope titles:
  - 6 Hegemonies (h_*)
  - 47 Empires (e_*)
  - 213 De Jure Kingdoms (k_* / x_script_*)
  - 970 De Jure Duchies (d_* / x_script_*)
  - 3,476 De Jure Counties (c_*)
  - 11,297 Baronies (b_*; 10,239 occupied + 1,058 provisional unoccupied reserves)
  - 78 Metropolitan Archdioceses (d_et_*)
  - 11 Active Heads of Faith (k_papal_state, k_orthodox, d_coptic_papacy, etc.)

Output: data/symbol_stage0_index.json
"""

from __future__ import annotations

import json
import re
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"

IMPERIAL_CULTURE_NAMES = {
    "Tarraconian",
    "Lothringian",
    "Croato-Tarraconian",
    "Alpine-Tarraconian",
    "Ungwârer",
    "Alpine-Lothringian",
}

# Exact heritage -> civilizational seal sphere mapping covering all 59 save heritages
HERITAGE_TO_SPHERE = {
    # Western European / Latin / Germanic / Celtic / Baltic / Finnic / West-South Slavic
    "heritage_central_germanic": "western_european",
    "heritage_west_germanic": "western_european",
    "heritage_north_germanic": "western_european",
    "heritage_frankish": "western_european",
    "heritage_iberian": "western_european",
    "heritage_latin": "western_european",
    "heritage_brythonic": "western_european",
    "heritage_goidelic": "western_european",
    "heritage_baltic": "western_european",
    "heritage_balto_finnic": "western_european",
    "heritage_west_slavic": "western_european",
    "heritage_magyar": "western_european",
    "heritage_gothic": "western_european",
    "heritage_south_slavic": "western_european",
    "heritage_vlach": "byzantine",
    "heritage_albanian": "byzantine",
    # Byzantine / Eastern Mediterranean / Caucasian
    "heritage_byzantine": "byzantine",
    "heritage_ancient_greek": "byzantine",
    "heritage_caucasian": "byzantine",
    "heritage_syriac": "byzantine",
    # Sinosphere (Procedure 1 Han-character sphere)
    "heritage_chinese": "sinosphere",
    "heritage_korean": "sinosphere",
    "heritage_viet": "sinosphere",
    "heritage_buyeo": "sinosphere",
    # Japanese
    "heritage_japonic": "japanese",
    "heritage_ainuic": "japanese",
    # Islamic / MENA / Iranian
    "heritage_arabic": "islamic",
    "heritage_berber": "islamic",
    "heritage_iranian": "islamic",
    "heritage_egyptian": "islamic",
    "heritage_israelite": "western_european",
    "heritage_phoenician": "islamic",
    # Indic & Southeast Asian Brahmic / Himalayan
    "heritage_indo_aryan": "indic",
    "heritage_dravidian": "indic",
    "heritage_burman": "indic",
    "heritage_mon_khmer": "indic",
    "heritage_tai": "indic",
    "heritage_tibetan": "indic",
    "heritage_qiangic": "indic",
    "heritage_hmongic": "indic",
    "heritage_austronesian": "indic",
    "heritage_tocharian": "indic",
    # Steppe & Early Rus' / Boreal
    "heritage_east_slavic": "steppe_rus",
    "heritage_turkic": "steppe_rus",
    "heritage_mongolic": "steppe_rus",
    "heritage_hunnic": "steppe_rus",
    "heritage_tungusic": "steppe_rus",
    "heritage_nivkh": "steppe_rus",
    "heritage_ugro_permian": "steppe_rus",
    "heritage_volga_finnic": "steppe_rus",
    # African
    "heritage_akan": "african_other",
    "heritage_bantu": "african_other",
    "heritage_central_african": "african_other",
    "heritage_east_african": "african_other",
    "heritage_sahelian": "african_other",
    "heritage_senegambian": "african_other",
    "heritage_somalian": "african_other",
    "heritage_west_african": "african_other",
    "heritage_yoruba": "african_other",
}


def log(msg: str) -> None:
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def parse_year(date_str: str | None) -> int | None:
    if not date_str:
        return None
    try:
        y = int(date_str.split(".", 1)[0])
        return y if y > 0 else None
    except ValueError:
        return None


def classify_sphere(
    culture_obj: dict[str, Any] | None,
    religion_type: str | None,
    is_in_roman_empire: bool,
    is_procedure1_sino: bool,
    government: str | None = None,
) -> str:
    if is_procedure1_sino:
        if culture_obj and culture_obj.get("heritage") == "heritage_japonic":
            return "japanese"
        return "sinosphere"

    cname = (culture_obj or {}).get("name") or ""
    if cname in IMPERIAL_CULTURE_NAMES:
        return "tarraconian_administrative"

    heritage = (culture_obj or {}).get("heritage")
    base = HERITAGE_TO_SPHERE.get(heritage, "african_other") if heritage else "african_other"

    # Faith overrides for Islamicized regions or Christianized Byzantine/Orthodox regions
    if religion_type == "islam_religion" and base not in ("sinosphere", "japanese"):
        return "islamic"
    if base == "western_european" and is_in_roman_empire and government == "administrative_government":
        return "tarraconian_administrative"
    if base == "islamic" and religion_type == "christianity_religion" and heritage in ("heritage_egyptian", "heritage_syriac"):
        return "byzantine"
    return base


def parse_procedure2_audit_md(path: Path) -> dict[str, int]:
    """Extracts explicit Procedure 2 continuity tiers (1, 2, or 3) from tarraconian_procedure2_title_audit.md."""
    out: dict[str, int] = {}
    if not path.is_file():
        return out
    text = path.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        if "|" not in line or "`" not in line:
            continue
        m_key = re.search(r"`([ekdcb]_[a-zA-Z0-9_\-]+)`", line)
        if not m_key:
            continue
        tkey = m_key.group(1)
        low = line.lower()
        if "tier 3" in low or "semantic rupture" in low or "strict phonetic" in low:
            out[tkey] = 3
        elif "tier 2" in low or "transitional" in low or "hybrid" in low:
            out[tkey] = 2
        elif "tier 1" in low or "living continuity" in low or "preferred semantic" in low or "direct transparency" in low:
            out[tkey] = 1
    return out


def parse_archdiocese_seats_md(path: Path) -> dict[str, dict[str, str]]:
    """Extracts metropolitan seat counties and names for all 78 d_et_* archdioceses from hre_de_jure_and_archdioceses_1059.md."""
    out: dict[str, dict[str, str]] = {}
    if not path.is_file():
        return out
    text = path.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        if "`d_et_" not in line or "|" not in line:
            continue
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cols) < 3:
            continue
        m_arch = re.search(r"`(d_et_[a-zA-Z0-9_]+)`", cols[1])
        if not m_arch:
            continue
        arch_key = m_arch.group(1)
        arch_name = cols[0].replace("**", "").strip()
        m_seat = re.search(r"`(c_[a-zA-Z0-9_\-]+)`", cols[2])
        seat_county = m_seat.group(1) if m_seat else None
        out[arch_key] = {
            "name": arch_name,
            "metropolitan_county_key": seat_county,
            "seat_label": cols[2].strip(),
        }
    return out


def continuity_str_to_tier(status: str | None) -> int | None:
    if not status:
        return None
    s = status.lower()
    if "rupture" in s or "tier 3" in s:
        return 3
    if "transitional" in s or "tier 2" in s:
        return 2
    if "direct" in s or "living" in s or "tier 1" in s:
        return 1
    return None


CRADLE_CATALONIA_ARAGON_DUCHIES = {"d_barcelona", "d_aragon", "d_mallorca", "d_valencia"}
CRADLE_SEPTIMANIA_DUCHIES = {"d_languedoc", "d_toulouse", "d_provence"}
CRADLE_LOTHRINGIA_DUCHIES = {
    "d_upper_lorraine", "d_lower_lorraine", "d_bar", "d_luxembourg",
    "d_julich", "d_brabant", "d_alsace",
}
IMPERIAL_PFALZ_COUNTIES = {
    "c_roma", "c_lleida", "c_tarragona", "c_barcelona",
    "c_metz", "c_aachen", "c_frankfurt", "c_cologne",
}


def resolve_cradle_region(kingdom: str | None, duchy: str | None, title_key: str) -> str:
    if duchy in CRADLE_CATALONIA_ARAGON_DUCHIES or title_key in ("k_valencia", "k_aragon"):
        return "tarraconian_catalonia_aragon"
    if duchy in CRADLE_SEPTIMANIA_DUCHIES:
        return "septimania"
    if duchy in CRADLE_LOTHRINGIA_DUCHIES or title_key == "k_lotharingia":
        return "upper_lower_lothringia"
    return "none"


def derive_biome_economic_tags(
    b_fams: set[str],
    pois: set[str],
    spec_b: str,
    empire_key: str | None,
    kingdom_key: str | None,
    duchy_key: str | None,
    is_sea_coast: bool,
) -> list[str]:
    tags: set[str] = set()
    if "hunting_grounds" in b_fams:
        tags.add("hunting_grounds")
    if b_fams & {"pastures", "hill_farms"}:
        tags.add("pastures_livestock")
    if b_fams & {"orchards", "breweries", "farm_estates", "plantations"}:
        tags.add("orchards_viticulture")
    if "quarries" in b_fams or "mine" in spec_b:
        tags.add("mining_quarry")
    if "logging_camps" in b_fams:
        tags.add("timber_forestry")
    if b_fams & {"watermills", "windmills"}:
        tags.add("watermill_hydraulics")
    if b_fams & {"cereal_fields", "paddy_fields"}:
        tags.add("arable_grain")
    if b_fams & {"scriptorium", "monastic_schools"} or "university" in spec_b or "poi_special_buildings_learning" in pois:
        tags.add("learning_juridical")
    if b_fams & {"guild_halls", "workshops", "hospices", "markets"}:
        tags.add("civic_guild")
    if "common_tradeport" in b_fams or is_sea_coast:
        tags.add("maritime_port")
    if "watchtowers" in b_fams or "outposts" in b_fams or "hill_forts" in b_fams:
        tags.add("frontier_fortification")
    if "poi_natural_feature" in pois or b_fams & {"hill_forts", "hill_farms"}:
        tags.add("highland_topography")
    if (
        empire_key in ("e_spain", "e_italy", "e_byzantium", "e_maghreb")
        or kingdom_key in ("k_valencia", "k_aragon", "k_sicily", "k_italy", "k_aquitaine", "k_burgundy")
        or duchy_key in (CRADLE_CATALONIA_ARAGON_DUCHIES | CRADLE_SEPTIMANIA_DUCHIES)
    ):
        tags.add("mediterranean_zone")
    return sorted(tags)


def main() -> None:
    t0 = time.time()
    log("Stage 0: Loading Phase 1 save context and v2 repository datasets ...")

    # Phase 1 outputs
    eccl = json.loads((DATA_DIR / "save_ecclesiastical_context.json").read_text(encoding="utf-8"))
    cult_data = json.loads((DATA_DIR / "save_cultures_metadata.json").read_text(encoding="utf-8"))["cultures"]
    chars_data = json.loads((DATA_DIR / "save_characters_867_1194.json").read_text(encoding="utf-8"))["characters"]
    titles_hist = json.loads((DATA_DIR / "title_sovereign_histories.json").read_text(encoding="utf-8"))["titles"]
    prov_inst = json.loads((DATA_DIR / "province_institutions_867_1194.json").read_text(encoding="utf-8"))["counties"]
    artifacts_data = json.loads((DATA_DIR / "save_artifacts_867_1194.json").read_text(encoding="utf-8"))["artifacts"]

    # v2 naming resolutions
    e_res = json.loads((DATA_DIR / "empire_resolutions_v2.json").read_text(encoding="utf-8"))["empires"]
    k_res = json.loads((DATA_DIR / "kingdom_resolutions_v2.json").read_text(encoding="utf-8"))["kingdoms"]
    d_res = json.loads((DATA_DIR / "duchy_resolutions_v2.json").read_text(encoding="utf-8"))["duchies"]
    c_res = json.loads((DATA_DIR / "county_resolutions_v2.json").read_text(encoding="utf-8"))["counties"]
    b_res = json.loads((DATA_DIR / "barony_resolutions_v2.json").read_text(encoding="utf-8"))["baronies"]

    # Geography, physical context, saint shrines, Sinosphere Hanzi
    b_geo = json.loads((DATA_DIR / "barony_geography.json").read_text(encoding="utf-8"))["baronies"]
    c_geo = json.loads((DATA_DIR / "county_geography.json").read_text(encoding="utf-8"))["counties"]
    d_geo = json.loads((DATA_DIR / "duchy_geography.json").read_text(encoding="utf-8"))["duchies"]
    b_phys = json.loads((DATA_DIR / "barony_physical_and_event_context.json").read_text(encoding="utf-8"))["baronies"]
    b_coin = json.loads((DATA_DIR / "barony_coinage_rulers.json").read_text(encoding="utf-8"))["baronies"]
    saint_img = json.loads((DATA_DIR / "saint_holding_imagery.json").read_text(encoding="utf-8"))
    sino_calques = json.loads((DATA_DIR / "sinosphere_hanzi_calques.json").read_text(encoding="utf-8"))
    title_tree = json.loads((DATA_DIR / "ck3_title_tree.json").read_text(encoding="utf-8"))

    p2_audit = parse_procedure2_audit_md(REPO_ROOT / "tarraconian_procedure2_title_audit.md")
    arch_seats_md = parse_archdiocese_seats_md(REPO_ROOT / "hre_de_jure_and_archdioceses_1059.md")

    faiths = eccl["faiths"]
    rites = eccl["rites"]
    holy_sites = eccl["holy_sites"]
    clerical_regions = eccl["clerical_regions"]

    # Index holy sites by barony_key and county_key
    holy_site_by_barony: dict[str, list[dict[str, Any]]] = defaultdict(list)
    holy_site_by_county: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for hs in holy_sites.values():
        bk = hs.get("barony_key")
        if bk:
            holy_site_by_barony[bk].append(hs)
            ck = b_geo.get(bk, {}).get("county")
            if ck:
                holy_site_by_county[ck].append(hs)

    # Index vetted CK3 artifacts by title_key (holy_site_barony, bound_title, enshrined_barony, chronicle/hunt location)
    artifacts_by_title: dict[str, list[int]] = defaultdict(list)
    for aid_str, a in artifacts_data.items():
        aid = int(aid_str)
        cls = a["artifact_class"]
        if cls == "personal_pilgrimage_badge":
            # Linked to character, not directly to territorial titles
            continue
        targets: set[str] = set()
        if a.get("holy_site_barony_key"):
            targets.add(a["holy_site_barony_key"])
            ck = b_geo.get(a["holy_site_barony_key"], {}).get("county")
            if ck:
                targets.add(ck)
        if a.get("enshrined_location_barony_key"):
            targets.add(a["enshrined_location_barony_key"])
        if a.get("bound_title_key") and a.get("title_symbol_eligible"):
            targets.add(a["bound_title_key"])
        if cls == "campaign_legend_chronicle":
            desc_l = (a.get("description") or "").lower()
            if "grünningen" in desc_l:
                targets.add("b_grunningen")
                ck = b_geo.get("b_grunningen", {}).get("county")
                if ck:
                    targets.add(ck)
            if "chezier" in desc_l:
                # Match Chezier barony/county if present in v2 names
                for bk_cand, bv in b_res.items():
                    if "chezier" in (bv.get("name") or "").lower() or "chezier" in bk_cand.lower():
                        targets.add(bk_cand)
            if a.get("created_location_barony_key"):
                targets.add(a["created_location_barony_key"])
        if a.get("hunt_site_fallback_eligible"):
            if a.get("created_location_barony_key"):
                targets.add(a["created_location_barony_key"])
            if a.get("created_location_county_key"):
                targets.add(a["created_location_county_key"])
        for t in targets:
            artifacts_by_title[t].append(aid)

    for t in artifacts_by_title:
        artifacts_by_title[t].sort()

    # Helper: top de_facto_liege in 1194
    def top_liege_1194(tkey: str) -> str | None:
        cur = tkey
        seen: set[str] = set()
        while cur and cur not in seen:
            seen.add(cur)
            trec = titles_hist.get(cur)
            if not trec:
                break
            dfl = trec.get("de_facto_liege")
            if not dfl or dfl == cur:
                return cur
            cur = dfl
        return cur

    # Helper: infer first Roman/Tarraconian entry year from tenure intervals & title_history_names
    def infer_roman_entry_year(tkey: str) -> int | None:
        trec = titles_hist.get(tkey)
        if not trec:
            return None
        # Check tenure intervals for imperial culture or Chatenois dynasty (1582) after 867
        best_y: int | None = None
        for iv in trec.get("tenure_intervals", []):
            hid = iv.get("holder_id")
            y = parse_year(iv.get("start"))
            if y is None or y < 867:
                continue
            ch = chars_data.get(str(hid), {}) if hid is not None else {}
            cid = ch.get("resolved_culture_id")
            cname = cult_data.get(str(cid), {}).get("name") if cid is not None else None
            if cname in IMPERIAL_CULTURE_NAMES or ch.get("dynasty_id") == 1582:
                best_y = y if best_y is None else min(best_y, y)
                break
        # Check title_history_names for cn_tarr_* trigger date
        for thn in trec.get("title_history_names", []):
            if (thn.get("name") or "").startswith("cn_tarr_"):
                y = parse_year(thn.get("date"))
                if y is not None:
                    best_y = y if best_y is None else min(best_y, y)
                break
        return best_y

    # Helper: get 867 starting holder culture/religion for historical_sphere_867
    def get_867_culture_religion(tkey: str) -> tuple[dict[str, Any] | None, str | None]:
        trec = titles_hist.get(tkey)
        if not trec:
            return None, None
        ivs = trec.get("tenure_intervals", [])
        if not ivs:
            return None, None
        chosen = ivs[0]
        for iv in ivs:
            sy = parse_year(iv.get("start")) or 0
            if sy <= 867:
                chosen = iv
            else:
                break
        hid = chosen.get("holder_id")
        ch = chars_data.get(str(hid), {}) if hid is not None else {}
        cid = ch.get("resolved_culture_id")
        cobj = cult_data.get(str(cid)) if cid is not None else None
        fid = ch.get("faith_id")
        rel_t = faiths.get(str(fid), {}).get("religion_type") if fid is not None else None
        return cobj, rel_t

    # Build canonical title hierarchy lookup from ck3_title_tree.json
    e_meta: dict[str, dict[str, Any]] = {}
    k_meta: dict[str, dict[str, Any]] = {}
    d_meta: dict[str, dict[str, Any]] = {}
    c_meta: dict[str, dict[str, Any]] = {}
    b_meta: dict[str, dict[str, Any]] = {}

    for ek, ev in title_tree.items():
        e_meta[ek] = ev
        for kk, kv in ev.get("kingdoms", {}).items():
            k_meta[kk] = {"empire": ek, **kv}
            for dk, dv in kv.get("duchies", {}).items():
                d_meta[dk] = {"empire": ek, "kingdom": kk, **dv}
                for ck, cv in dv.get("counties", {}).items():
                    c_meta[ck] = {"empire": ek, "kingdom": kk, "duchy": dk, **cv}
                    for bk in cv.get("baronies", []):
                        b_meta[bk] = {"empire": ek, "kingdom": kk, "duchy": dk, "county": ck}

    # Build county continuity & Procedure 1 status first (needed by upper tiers & unoccupied baronies)
    county_p2_tier: dict[str, int] = {}
    county_is_p1_sino: dict[str, bool] = {}
    county_roman_year: dict[str, int | None] = {}

    for ck in sorted(c_meta.keys()):
        cr = c_res.get(ck, {})
        track = cr.get("county_track") or ""
        p1_sino = (track == "Track_C_Sino") or (ck in sino_calques and sino_calques[ck].get("status", "").lower() != "broken")
        county_is_p1_sino[ck] = p1_sino

        t_p2 = p2_audit.get(ck)
        if t_p2 is None:
            t_p2 = continuity_str_to_tier(cr.get("continuity_status"))
        if t_p2 is None:
            t_p2 = 1
        county_p2_tier[ck] = t_p2
        county_roman_year[ck] = infer_roman_entry_year(ck)

    index: dict[str, dict[str, Any]] = {}
    tier_counts: Counter[str] = Counter()
    sphere_counts: Counter[str] = Counter()

    # Precompute county-level aggregated building families, POIs, and special buildings from constituent baronies
    county_b_fams: dict[str, set[str]] = defaultdict(set)
    county_pois: dict[str, set[str]] = defaultdict(set)
    county_spec_b: dict[str, str] = {}
    for ck, cv in c_meta.items():
        specs: list[str] = []
        for bk in cv.get("baronies", []):
            bp = b_phys.get(bk, {})
            county_b_fams[ck].update(bp.get("building_families") or [])
            county_pois[ck].update(bp.get("points_of_interest") or [])
            if bp.get("special_building_type"):
                specs.append(str(bp["special_building_type"]).lower())
        county_spec_b[ck] = " ".join(specs)

    # -------------------------------------------------------------------------
    # A. 6 Hegemonies (h_*)
    # -------------------------------------------------------------------------
    HEGEMONY_DEFAULTS = {
        "h_roman_empire": ("Dat Rômische Keiserrîch", "Roman Empire", "tarraconian_administrative", False, None),
        "h_eastern_roman_empire": ("Dat Ôstrômische Keiserrîch", "Eastern Roman Empire", "byzantine", False, None),
        "h_china": ("Dat Middenrîch", "China", "sinosphere", True, "中華"),
        "h_india": ("Dat Indische Keiserrîch", "India", "indic", False, None),
        "h_dar_al_islam": ("Dat Kalîfât", "Dar al-Islam", "islamic", False, None),
        "h_kingdom_of_heaven": ("Dat Himmelrîch", "Kingdom of Heaven", "western_european", False, None),
    }
    for hk in sorted(k for k in titles_hist if k.startswith("h_")):
        trec = titles_hist[hk]
        tarr_nm, orig_nm, def_sphere, is_p1, hanzi = HEGEMONY_DEFAULTS.get(
            hk, (hk, hk, "western_european", False, None)
        )
        hid = trec.get("holder_id")
        ch = chars_data.get(str(hid), {}) if hid is not None else {}
        cid = ch.get("resolved_culture_id")
        cobj = cult_data.get(str(cid)) if cid is not None else None
        fid = ch.get("faith_id")
        rel_t = faiths.get(str(fid), {}).get("religion_type") if fid is not None else None
        is_in_rom = (hk == "h_roman_empire")
        sphere = def_sphere if cobj is None else classify_sphere(cobj, rel_t, is_in_rom, is_p1, trec.get("history_government"))
        origin_sphere = def_sphere if cobj is None else classify_sphere(cobj, rel_t, False, is_p1, None)
        if hk == "h_roman_empire":
            sphere = "tarraconian_administrative"
            origin_sphere = "tarraconian_administrative"
        elif hk == "h_china":
            sphere = "sinosphere"
            origin_sphere = "sinosphere"
        index[hk] = {
            "title_key": hk,
            "tier": "hegemony",
            "name_tarr": tarr_nm,
            "name_tarr_direct": tarr_nm,
            "name_origin": orig_nm,
            "hanzi": hanzi,
            "hierarchy": {"capital_county": trec.get("capital_key")},
            "is_in_roman_empire_1194": is_in_rom,
            "roman_entry_year": 1053 if is_in_rom else None,
            "civilizational_sphere": sphere,
            "origin_sphere": origin_sphere,
            "historical_sphere_867": def_sphere,
            "cradle_region": "tarraconian_catalonia_aragon" if hk == "h_roman_empire" else "none",
            "biome_economic_tags": ["civic_guild", "learning_juridical"] if is_in_rom else [],
            "is_procedure1_sinosphere": is_p1,
            "procedure2_tier": 1,
            "canting_permitted": False,
            "holding_type": None,
            "is_occupied": True,
            "is_provisional_reserve": False,
            "flags": {
                "has_cathedral": False,
                "has_ecclesiastical_domicile": False,
                "has_mint_profile": True,
                "is_commune": False,
                "is_holy_site": False,
                "is_capital_barony": False,
                "is_frontier_limes": False,
                "is_metropolis": is_in_rom,
                "is_imperial_pfalz_or_capital": is_in_rom,
                "is_naval_prefecture": False,
                "is_university_or_juridical_seat": is_in_rom,
                "is_mining_seat": False,
                "has_quarry": False,
            },
            "linked_artifact_ids": artifacts_by_title.get(hk, []),
        }
        tier_counts["hegemony"] += 1
        sphere_counts[sphere] += 1

    # -------------------------------------------------------------------------
    # B. 47 Empires (e_*)
    # -------------------------------------------------------------------------
    for ek in sorted(e_meta.keys()):
        er = e_res.get(ek, {})
        trec = titles_hist.get(ek, {})
        cap_c = er.get("capital_county") or trec.get("capital_key")
        is_p1 = (er.get("empire_track") == "Track_E_Sino") or (ek in sino_calques)
        if ek == "e_japan":
            is_p1 = True
        p2_t = p2_audit.get(ek) or (county_p2_tier.get(cap_c) if cap_c else None) or 1

        tl = top_liege_1194(ek)
        # Check if majority of constituent counties are in Roman Empire if empire title itself is uncreated
        e_counties = [ck for ck, cv in c_meta.items() if cv["empire"] == ek]
        rom_c_cnt = sum(1 for ck in e_counties if c_geo.get(ck, {}).get("is_in_roman_empire"))
        is_in_rom = (tl in ("h_roman_empire", "e_hre")) or (len(e_counties) > 0 and rom_c_cnt / len(e_counties) >= 0.5)

        cap_pi = prov_inst.get(cap_c, {}) if cap_c else {}
        c_cid = cap_pi.get("culture_id_1194")
        cobj = cult_data.get(str(c_cid)) if c_cid is not None else None
        rel_t = cap_pi.get("religion_type_1194")
        sphere = classify_sphere(cobj, rel_t, is_in_rom, is_p1, trec.get("history_government"))
        origin_sphere = classify_sphere(cobj, rel_t, False, is_p1, None)
        if ek == "e_byzantium" and not is_p1:
            sphere = "byzantine" if not is_in_rom else "tarraconian_administrative"
            origin_sphere = "byzantine"
        elif ek == "e_japan":
            sphere = "japanese"
            origin_sphere = "japanese"

        c867, r867 = get_867_culture_religion(ek)
        if c867 is None and cap_c:
            c867, r867 = get_867_culture_religion(cap_c)
        sphere_867 = classify_sphere(c867 or cobj, r867 or rel_t, False, is_p1)
        if ek == "e_byzantium":
            sphere_867 = "byzantine"
        elif ek == "e_japan":
            sphere_867 = "japanese"

        rom_years = [county_roman_year[ck] for ck in e_counties if county_roman_year.get(ck) is not None]
        rom_y = infer_roman_entry_year(ek) or (min(rom_years) if rom_years else None)
        cap_dev = cap_pi.get("development_1194", 0)
        cap_fams = county_b_fams.get(cap_c, set()) if cap_c else set()
        cap_pois = county_pois.get(cap_c, set()) if cap_c else set()
        cap_spec = county_spec_b.get(cap_c, "") if cap_c else ""
        cap_k = er.get("capital_kingdom")
        cap_d = er.get("capital_duchy")
        cap_sea = bool(cap_c and c_geo.get(cap_c, {}).get("is_sea_coast"))

        hanzi = (sino_calques.get(ek) or {}).get("hanzi")
        index[ek] = {
            "title_key": ek,
            "tier": "empire",
            "name_tarr": er.get("e_tarr_hist") or e_meta[ek].get("tarr") or ek,
            "name_tarr_direct": er.get("e_tarr_direct") or e_meta[ek].get("tarr_direct") or ek,
            "name_origin": er.get("name") or e_meta[ek].get("origin") or ek,
            "hanzi": hanzi,
            "hierarchy": {
                "empire": ek,
                "capital_kingdom": cap_k,
                "capital_duchy": cap_d,
                "capital_county": cap_c,
            },
            "is_in_roman_empire_1194": is_in_rom,
            "roman_entry_year": rom_y,
            "civilizational_sphere": sphere,
            "origin_sphere": origin_sphere,
            "historical_sphere_867": sphere_867,
            "cradle_region": resolve_cradle_region(cap_k, cap_d, ek),
            "biome_economic_tags": derive_biome_economic_tags(cap_fams, cap_pois, cap_spec, ek, cap_k, cap_d, cap_sea),
            "is_procedure1_sinosphere": is_p1,
            "procedure2_tier": p2_t,
            "canting_permitted": (p2_t in (1, 2) and not is_p1),
            "holding_type": None,
            "is_occupied": True,
            "is_provisional_reserve": False,
            "flags": {
                "has_cathedral": bool(cap_pi.get("has_cathedral")),
                "has_ecclesiastical_domicile": False,
                "has_mint_profile": True,
                "is_commune": False,
                "is_holy_site": bool(cap_c and cap_c in holy_site_by_county),
                "is_capital_barony": False,
                "is_frontier_limes": False,
                "is_metropolis": cap_dev >= 35,
                "is_imperial_pfalz_or_capital": bool(is_in_rom and cap_c in IMPERIAL_PFALZ_COUNTIES),
                "is_naval_prefecture": bool(cap_sea and (cap_pi.get("has_tradeport") or cap_dev >= 20)),
                "is_university_or_juridical_seat": bool(cap_pi.get("has_university") or ("poi_special_buildings_learning" in cap_pois)),
                "is_mining_seat": bool(cap_pi.get("has_mine") or ("quarries" in cap_fams)),
                "has_quarry": "quarries" in cap_fams,
            },
            "linked_artifact_ids": artifacts_by_title.get(ek, []),
        }
        tier_counts["empire"] += 1
        sphere_counts[sphere] += 1

    # -------------------------------------------------------------------------
    # C. 213 De Jure Kingdoms (k_* / x_script_*)
    # -------------------------------------------------------------------------
    for kk in sorted(k_meta.keys()):
        kr = k_res.get(kk, {})
        trec = titles_hist.get(kk, {})
        ek = k_meta[kk]["empire"]
        cap_c = kr.get("capital_county") or trec.get("capital_key")
        is_p1 = (kr.get("kingdom_track") == "Track_K_Sino") or (kk in sino_calques)
        if ek == "e_japan":
            is_p1 = True
        p2_t = p2_audit.get(kk) or (county_p2_tier.get(cap_c) if cap_c else None) or 1

        k_counties = [ck for ck, cv in c_meta.items() if cv["kingdom"] == kk]
        rom_c_cnt = sum(1 for ck in k_counties if c_geo.get(ck, {}).get("is_in_roman_empire"))
        tl = top_liege_1194(kk)
        is_in_rom = (tl in ("h_roman_empire", "e_hre")) or (len(k_counties) > 0 and rom_c_cnt / len(k_counties) >= 0.5)

        cap_pi = prov_inst.get(cap_c, {}) if cap_c else {}
        c_cid = cap_pi.get("culture_id_1194")
        cobj = cult_data.get(str(c_cid)) if c_cid is not None else None
        rel_t = cap_pi.get("religion_type_1194")
        sphere = classify_sphere(cobj, rel_t, is_in_rom, is_p1, trec.get("history_government"))
        origin_sphere = classify_sphere(cobj, rel_t, False, is_p1, None)
        if ek == "e_japan":
            sphere = "japanese"
            origin_sphere = "japanese"

        c867, r867 = get_867_culture_religion(kk)
        if c867 is None and cap_c:
            c867, r867 = get_867_culture_religion(cap_c)
        sphere_867 = classify_sphere(c867 or cobj, r867 or rel_t, False, is_p1)
        if ek == "e_japan":
            sphere_867 = "japanese"

        rom_years = [county_roman_year[ck] for ck in k_counties if county_roman_year.get(ck) is not None]
        rom_y = infer_roman_entry_year(kk) or (min(rom_years) if rom_years else None)
        hanzi = kr.get("k_hanzi") or (sino_calques.get(kk) or {}).get("hanzi")

        cap_dev = cap_pi.get("development_1194", 0)
        cap_fams = county_b_fams.get(cap_c, set()) if cap_c else set()
        cap_pois = county_pois.get(cap_c, set()) if cap_c else set()
        cap_spec = county_spec_b.get(cap_c, "") if cap_c else ""
        cap_d = kr.get("capital_duchy")
        cap_sea = bool(cap_c and c_geo.get(cap_c, {}).get("is_sea_coast"))

        index[kk] = {
            "title_key": kk,
            "tier": "kingdom",
            "name_tarr": kr.get("k_tarr_hist") or k_meta[kk].get("tarr") or kk,
            "name_tarr_direct": kr.get("k_tarr_direct") or k_meta[kk].get("tarr_direct") or kk,
            "name_origin": kr.get("name") or k_meta[kk].get("origin") or kk,
            "hanzi": hanzi,
            "hierarchy": {
                "empire": ek,
                "kingdom": kk,
                "capital_duchy": cap_d,
                "capital_county": cap_c,
            },
            "is_in_roman_empire_1194": is_in_rom,
            "roman_entry_year": rom_y,
            "civilizational_sphere": sphere,
            "origin_sphere": origin_sphere,
            "historical_sphere_867": sphere_867,
            "cradle_region": resolve_cradle_region(kk, cap_d, kk),
            "biome_economic_tags": derive_biome_economic_tags(cap_fams, cap_pois, cap_spec, ek, kk, cap_d, cap_sea),
            "is_procedure1_sinosphere": is_p1,
            "procedure2_tier": p2_t,
            "canting_permitted": (p2_t in (1, 2) and not is_p1),
            "holding_type": None,
            "is_occupied": True,
            "is_provisional_reserve": False,
            "flags": {
                "has_cathedral": bool(cap_pi.get("has_cathedral")),
                "has_ecclesiastical_domicile": False,
                "has_mint_profile": True,
                "is_commune": False,
                "is_holy_site": bool(cap_c and cap_c in holy_site_by_county),
                "is_capital_barony": False,
                "is_frontier_limes": False,
                "is_metropolis": cap_dev >= 35,
                "is_imperial_pfalz_or_capital": bool(is_in_rom and cap_c in IMPERIAL_PFALZ_COUNTIES),
                "is_naval_prefecture": bool(cap_sea and (cap_pi.get("has_tradeport") or cap_dev >= 20)),
                "is_university_or_juridical_seat": bool(cap_pi.get("has_university") or ("poi_special_buildings_learning" in cap_pois)),
                "is_mining_seat": bool(cap_pi.get("has_mine") or ("quarries" in cap_fams)),
                "has_quarry": "quarries" in cap_fams,
            },
            "linked_artifact_ids": artifacts_by_title.get(kk, []),
        }
        tier_counts["kingdom"] += 1
        sphere_counts[sphere] += 1

    # -------------------------------------------------------------------------
    # D. 970 De Jure Duchies (d_* / x_script_*)
    # -------------------------------------------------------------------------
    for dk in sorted(d_meta.keys()):
        dr = d_res.get(dk, {})
        dg = d_geo.get(dk, {})
        trec = titles_hist.get(dk, {})
        ek = d_meta[dk]["empire"]
        kk = d_meta[dk]["kingdom"]
        cap_c = dr.get("capital_county") or dg.get("capital_county") or trec.get("capital_key")
        is_p1 = (dr.get("duchy_track") == "Track_D_Sino") or (dk in sino_calques)
        if ek == "e_japan":
            is_p1 = True
        p2_t = p2_audit.get(dk) or (county_p2_tier.get(cap_c) if cap_c else None) or 1

        d_counties = [ck for ck, cv in c_meta.items() if cv["duchy"] == dk]
        rom_c_cnt = sum(1 for ck in d_counties if c_geo.get(ck, {}).get("is_in_roman_empire"))
        tl = top_liege_1194(dk)
        is_in_rom = (tl in ("h_roman_empire", "e_hre")) or (len(d_counties) > 0 and rom_c_cnt / len(d_counties) >= 0.5)

        cap_pi = prov_inst.get(cap_c, {}) if cap_c else {}
        c_cid = cap_pi.get("culture_id_1194")
        cobj = cult_data.get(str(c_cid)) if c_cid is not None else None
        rel_t = cap_pi.get("religion_type_1194")
        sphere = classify_sphere(cobj, rel_t, is_in_rom, is_p1, trec.get("history_government"))
        origin_sphere = classify_sphere(cobj, rel_t, False, is_p1, None)
        if ek == "e_japan":
            sphere = "japanese"
            origin_sphere = "japanese"

        c867, r867 = get_867_culture_religion(dk)
        if c867 is None and cap_c:
            c867, r867 = get_867_culture_religion(cap_c)
        sphere_867 = classify_sphere(c867 or cobj, r867 or rel_t, False, is_p1)
        if ek == "e_japan":
            sphere_867 = "japanese"

        rom_years = [county_roman_year[ck] for ck in d_counties if county_roman_year.get(ck) is not None]
        rom_y = infer_roman_entry_year(dk) or (min(rom_years) if rom_years else None)
        hanzi = dr.get("d_hanzi") or (sino_calques.get(dk) or {}).get("hanzi")

        cap_dev = cap_pi.get("development_1194", 0)
        cap_fams = county_b_fams.get(cap_c, set()) if cap_c else set()
        cap_pois = county_pois.get(cap_c, set()) if cap_c else set()
        cap_spec = county_spec_b.get(cap_c, "") if cap_c else ""
        is_commune_d = bool(cap_pi.get("has_guilds_or_market") and cap_dev >= 15)
        is_coast_d = bool(dg.get("is_sea_coast"))

        index[dk] = {
            "title_key": dk,
            "tier": "duchy",
            "name_tarr": dr.get("d_tarr_hist") or d_meta[dk].get("tarr") or dk,
            "name_tarr_direct": dr.get("d_tarr_direct") or d_meta[dk].get("tarr_direct") or dk,
            "name_origin": dr.get("name") or d_meta[dk].get("origin") or dk,
            "hanzi": hanzi,
            "hierarchy": {
                "empire": ek,
                "kingdom": kk,
                "duchy": dk,
                "capital_county": cap_c,
            },
            "is_in_roman_empire_1194": is_in_rom,
            "roman_entry_year": rom_y,
            "civilizational_sphere": sphere,
            "origin_sphere": origin_sphere,
            "historical_sphere_867": sphere_867,
            "cradle_region": resolve_cradle_region(kk, dk, dk),
            "biome_economic_tags": derive_biome_economic_tags(cap_fams, cap_pois, cap_spec, ek, kk, dk, is_coast_d),
            "is_procedure1_sinosphere": is_p1,
            "procedure2_tier": p2_t,
            "canting_permitted": (p2_t in (1, 2) and not is_p1),
            "holding_type": None,
            "is_occupied": True,
            "is_provisional_reserve": False,
            "flags": {
                "has_cathedral": bool(cap_pi.get("has_cathedral")),
                "has_ecclesiastical_domicile": False,
                "has_mint_profile": bool(cap_dev >= 12 or cap_pi.get("has_tradeport") or cap_pi.get("has_mine")),
                "is_commune": is_commune_d,
                "is_holy_site": bool(cap_c and cap_c in holy_site_by_county),
                "is_capital_barony": False,
                "is_frontier_limes": bool(dr.get("is_imperial_frontier_duchy")),
                "is_sea_coast": is_coast_d,
                "is_metropolis": cap_dev >= 35,
                "is_imperial_pfalz_or_capital": bool(is_in_rom and (cap_c in IMPERIAL_PFALZ_COUNTIES or "legendary_palace" in cap_spec)),
                "is_naval_prefecture": bool(is_coast_d and (cap_pi.get("has_tradeport") or "common_tradeport" in cap_fams or cap_dev >= 20)),
                "is_university_or_juridical_seat": bool(cap_pi.get("has_university") or ("poi_special_buildings_learning" in cap_pois) or (is_in_rom and is_commune_d and cap_dev >= 30)),
                "is_mining_seat": bool(cap_pi.get("has_mine") or ("quarries" in cap_fams)),
                "has_quarry": "quarries" in cap_fams,
            },
            "linked_artifact_ids": artifacts_by_title.get(dk, []),
        }
        tier_counts["duchy"] += 1
        sphere_counts[sphere] += 1

    # -------------------------------------------------------------------------
    # E. 3,476 De Jure Counties (c_*)
    # -------------------------------------------------------------------------
    for ck in sorted(c_meta.keys()):
        cr = c_res.get(ck, {})
        cg = c_geo.get(ck, {})
        pi = prov_inst.get(ck, {})
        trec = titles_hist.get(ck, {})
        ek = c_meta[ck]["empire"]
        kk = c_meta[ck]["kingdom"]
        dk = c_meta[ck]["duchy"]
        cap_b = cr.get("capital_barony") or cg.get("capital_barony") or trec.get("capital_key")
        is_p1 = county_is_p1_sino[ck]
        if ek == "e_japan":
            is_p1 = True
        p2_t = county_p2_tier[ck]

        is_in_rom = bool(cg.get("is_in_roman_empire")) or (top_liege_1194(ck) in ("h_roman_empire", "e_hre"))
        c_cid = pi.get("culture_id_1194")
        cobj = cult_data.get(str(c_cid)) if c_cid is not None else None
        rel_t = pi.get("religion_type_1194")
        hid_1194 = trec.get("holder_id")
        h_gov = chars_data.get(str(hid_1194), {}).get("government") if hid_1194 is not None else trec.get("history_government")
        sphere = classify_sphere(cobj, rel_t, is_in_rom, is_p1, h_gov)
        origin_sphere = classify_sphere(cobj, rel_t, False, is_p1, None)
        if ek == "e_japan":
            sphere = "japanese"
            origin_sphere = "japanese"

        c867, r867 = get_867_culture_religion(ck)
        sphere_867 = classify_sphere(c867 or cobj, r867 or rel_t, False, is_p1)
        if ek == "e_japan":
            sphere_867 = "japanese"

        hs_list = holy_site_by_county.get(ck, [])
        shrine_b = next((bk for bk in pi.get("barony_keys", []) if bk in saint_img), None)
        cap_ht = pi.get("holding_types", {}).get(cap_b) if cap_b else None
        dev_1194 = pi.get("development_1194", 0)
        c_fams = county_b_fams.get(ck, set())
        c_pois = county_pois.get(ck, set())
        c_spec = county_spec_b.get(ck, "")
        is_coast_c = bool(cg.get("is_sea_coast"))

        has_mint = bool(
            dev_1194 >= 12
            or pi.get("has_tradeport")
            or pi.get("has_mine")
            or cr.get("is_duchy_capital_county")
        )
        is_commune = bool(
            cap_ht == "city"
            or (pi.get("has_guilds_or_market") and dev_1194 >= 15)
        )
        hanzi = cr.get("c_hanzi") or (sino_calques.get(ck) or {}).get("hanzi")

        index[ck] = {
            "title_key": ck,
            "tier": "county",
            "name_tarr": cr.get("c_tarr_hist") or c_meta[ck].get("tarr") or ck,
            "name_tarr_direct": cr.get("c_tarr_direct") or c_meta[ck].get("tarr_direct") or ck,
            "name_origin": cr.get("name") or c_meta[ck].get("origin") or ck,
            "hanzi": hanzi,
            "hierarchy": {
                "empire": ek,
                "kingdom": kk,
                "duchy": dk,
                "county": ck,
                "capital_barony": cap_b,
            },
            "is_in_roman_empire_1194": is_in_rom,
            "roman_entry_year": county_roman_year[ck],
            "civilizational_sphere": sphere,
            "origin_sphere": origin_sphere,
            "historical_sphere_867": sphere_867,
            "cradle_region": resolve_cradle_region(kk, dk, ck),
            "biome_economic_tags": derive_biome_economic_tags(c_fams, c_pois, c_spec, ek, kk, dk, is_coast_c),
            "is_procedure1_sinosphere": is_p1,
            "procedure2_tier": p2_t,
            "canting_permitted": (p2_t in (1, 2) and not is_p1),
            "holding_type": cap_ht,
            "is_occupied": True,
            "is_provisional_reserve": False,
            "development_1194": dev_1194,
            "culture_id_1194": c_cid,
            "faith_id_1194": pi.get("faith_id_1194"),
            "religion_type_1194": rel_t,
            "flags": {
                "has_cathedral": bool(pi.get("has_cathedral") or cr.get("is_ecclesiastical_center")),
                "has_ecclesiastical_domicile": False,
                "has_mint_profile": has_mint,
                "is_commune": is_commune,
                "is_holy_site": bool(hs_list),
                "is_capital_barony": False,
                "is_duchy_capital_county": bool(cr.get("is_duchy_capital_county")),
                "is_frontier_limes": bool(cr.get("is_imperial_frontier_county")),
                "has_saint_shrine": bool(shrine_b),
                "saint_name": saint_img[shrine_b].get("saint_name") if shrine_b else None,
                "has_mine": bool(pi.get("has_mine")),
                "has_tradeport": bool(pi.get("has_tradeport")),
                "has_university": bool(pi.get("has_university")),
                "is_sea_coast": is_coast_c,
                "is_metropolis": dev_1194 >= 35,
                "is_imperial_pfalz_or_capital": bool(is_in_rom and (ck in IMPERIAL_PFALZ_COUNTIES or "legendary_palace" in c_spec or "poi_capitals" in c_pois)),
                "is_naval_prefecture": bool(is_coast_c and (pi.get("has_tradeport") or "common_tradeport" in c_fams or dev_1194 >= 20)),
                "is_university_or_juridical_seat": bool(pi.get("has_university") or ("poi_special_buildings_learning" in c_pois) or (is_in_rom and is_commune and dev_1194 >= 30)),
                "is_mining_seat": bool(pi.get("has_mine") or ("quarries" in c_fams)),
                "has_quarry": "quarries" in c_fams,
            },
            "linked_artifact_ids": artifacts_by_title.get(ck, []),
        }
        tier_counts["county"] += 1
        sphere_counts[sphere] += 1

    # -------------------------------------------------------------------------
    # F. 11,297 Baronies (b_*; 10,239 occupied + 1,058 provisional reserves)
    # -------------------------------------------------------------------------
    for bk in sorted(b_meta.keys()):
        br = b_res.get(bk, {})
        bg = b_geo.get(bk, {})
        bp = b_phys.get(bk, {})
        bc = b_coin.get(bk, {})
        ek = b_meta[bk]["empire"]
        kk = b_meta[bk]["kingdom"]
        dk = b_meta[bk]["duchy"]
        ck = b_meta[bk]["county"]
        parent_c = index[ck]

        is_occ = bool(br.get("is_occupied", bg.get("is_occupied", False)))
        ht = br.get("holding_type") or bg.get("holding_type") or ("unoccupied" if not is_occ else "castle")
        is_reserve = not is_occ

        cmode = br.get("calque_mode") or ""
        is_p1 = (
            cmode in ("sinosphere_procedure1_calque", "sinosphere_hybrid_generic_calque")
            or (is_reserve and parent_c["is_procedure1_sinosphere"])
            or (ek == "e_japan")
        )
        # Strictly exclude broken Sinosphere phonetic holdings (Procedure 1 check)
        if cmode == "sinosphere_12c_phonetic" and ek != "e_japan":
            is_p1 = False

        p2_t = continuity_str_to_tier(br.get("continuity_status"))
        if p2_t is None:
            p2_t = parent_c["procedure2_tier"]

        sphere = parent_c["civilizational_sphere"]
        origin_sphere = parent_c["origin_sphere"]
        if is_p1:
            sphere = "japanese" if ek == "e_japan" else "sinosphere"
            origin_sphere = sphere
        sphere_867 = parent_c["historical_sphere_867"]

        sp_b = (bp.get("special_building_type") or "").lower()
        b_pois = set(bp.get("points_of_interest") or [])
        has_cathedral = bool(
            ht == "church"
            and any(tok in sp_b for tok in ("cathedral", "notre_dame", "hagia_sophia", "st_peter", "temple", "mosque"))
        )
        has_mine = "mine" in sp_b
        has_uni = any(tok in sp_b for tok in ("university", "academy", "house_of_wisdom"))
        b_fams = set(bp.get("building_families") or [])
        has_tradeport = bool(bp.get("has_tradeport"))
        is_cap_b = bool(bp.get("is_capital_barony")) or (parent_c["hierarchy"].get("capital_barony") == bk)
        has_mint = bool(is_occ and (has_mine or has_tradeport or (is_cap_b and parent_c["flags"]["has_mint_profile"])))
        is_commune = bool(ht == "city" and is_occ)
        s_img = saint_img.get(bk)
        is_sea_b = bool(bg.get("is_sea_coast"))

        coinage_year = parse_year(bc.get("tenure_start")) if bc else None

        index[bk] = {
            "title_key": bk,
            "tier": "barony",
            "name_tarr": br.get("b_tarr_hist") or br.get("name") or bk,
            "name_tarr_direct": br.get("b_tarr_direct") or br.get("name") or bk,
            "name_origin": br.get("b_origin") or br.get("name") or bk,
            "hanzi": br.get("b_hanzi"),
            "hierarchy": {
                "empire": ek,
                "kingdom": kk,
                "duchy": dk,
                "county": ck,
                "barony": bk,
            },
            "is_in_roman_empire_1194": parent_c["is_in_roman_empire_1194"],
            "roman_entry_year": parent_c["roman_entry_year"],
            "coinage_year": coinage_year,
            "coinage_ruler_id": bc.get("holder_id") if bc else None,
            "coinage_archetype": bc.get("archetype") if bc else None,
            "civilizational_sphere": sphere,
            "origin_sphere": origin_sphere,
            "historical_sphere_867": sphere_867,
            "cradle_region": parent_c["cradle_region"],
            "biome_economic_tags": derive_biome_economic_tags(b_fams, b_pois, sp_b, ek, kk, dk, is_sea_b),
            "is_procedure1_sinosphere": is_p1,
            "procedure2_tier": p2_t,
            "canting_permitted": (p2_t in (1, 2) and not is_p1 and not is_reserve),
            "holding_type": ht,
            "is_occupied": is_occ,
            "is_provisional_reserve": is_reserve,
            "flags": {
                "has_cathedral": has_cathedral,
                "has_ecclesiastical_domicile": False,
                "has_mint_profile": has_mint,
                "is_commune": is_commune,
                "is_holy_site": bk in holy_site_by_barony,
                "is_capital_barony": is_cap_b,
                "is_frontier_limes": parent_c["flags"]["is_frontier_limes"] or bool(bg.get("is_imperial_frontier_barony")),
                "has_saint_shrine": bool(s_img),
                "saint_name": s_img.get("saint_name") if s_img else None,
                "has_mine": has_mine,
                "has_tradeport": has_tradeport,
                "has_university": has_uni,
                "has_guilds_or_market": bool(b_fams & {"guild_halls", "common_tradeport", "markets", "hospices"}),
                "has_holy_order": bool(bp.get("holy_order_lease")),
                "is_sea_coast": is_sea_b,
                "is_metropolis": bool(is_cap_b and parent_c["flags"]["is_metropolis"]),
                "is_imperial_pfalz_or_capital": bool(parent_c["is_in_roman_empire_1194"] and (("legendary_palace" in sp_b) or ("poi_capitals" in b_pois) or (is_cap_b and parent_c["flags"]["is_imperial_pfalz_or_capital"]))),
                "is_naval_prefecture": bool(is_sea_b and (has_tradeport or "common_tradeport" in b_fams)),
                "is_university_or_juridical_seat": bool(has_uni or ("poi_special_buildings_learning" in b_pois) or (parent_c["is_in_roman_empire_1194"] and is_commune and parent_c.get("development_1194", 0) >= 30)),
                "is_mining_seat": bool(has_mine or ("quarries" in b_fams)),
                "has_quarry": "quarries" in b_fams,
            },
            "linked_artifact_ids": artifacts_by_title.get(bk, []),
        }
        tier_counts["barony"] += 1
        sphere_counts[sphere] += 1

    # -------------------------------------------------------------------------
    # G. 78 Metropolitan Archdioceses (d_et_*)
    # -------------------------------------------------------------------------
    det_keys = sorted(k for k in titles_hist if k.startswith("d_et_"))
    for ak in det_keys:
        trec = titles_hist[ak]
        crm = clerical_regions.get(ak, {})
        md_info = arch_seats_md.get(ak, {})
        eccl_dom = crm.get("ecclesiastical_domicile")
        seat_c = md_info.get("metropolitan_county_key") or (eccl_dom.get("county_key") if eccl_dom else None)
        if not seat_c and crm.get("county_keys"):
            seat_c = crm["county_keys"][0]
        seat_idx = index.get(seat_c) if seat_c else None

        is_in_rom = (top_liege_1194(ak) in ("h_roman_empire", "e_hre")) or bool(seat_idx and seat_idx["is_in_roman_empire_1194"])
        sphere = seat_idx["civilizational_sphere"] if seat_idx else "western_european"
        if ak in ("d_et_constantinople", "d_et_antioch", "d_et_alexandria", "d_et_jerusalem", "d_et_thessalonica", "d_et_athens", "d_et_armenia"):
            sphere_867 = "byzantine"
            origin_sphere = "byzantine"
        else:
            sphere_867 = seat_idx["historical_sphere_867"] if seat_idx else "western_european"
            origin_sphere = seat_idx["origin_sphere"] if seat_idx else "western_european"

        # Mark ecclesiastical_domicile flag on seat county too
        if seat_idx and eccl_dom:
            seat_idx["flags"]["has_ecclesiastical_domicile"] = True

        arch_name = md_info.get("name") or f"Archdiocese of {ak.replace('d_et_', '').replace('_', ' ').title()}"
        index[ak] = {
            "title_key": ak,
            "tier": "archdiocese",
            "name_tarr": arch_name,
            "name_tarr_direct": arch_name,
            "name_origin": arch_name,
            "hanzi": None,
            "hierarchy": {
                "metropolitan_county": seat_c,
                "empire": seat_idx["hierarchy"]["empire"] if seat_idx else None,
                "kingdom": seat_idx["hierarchy"]["kingdom"] if seat_idx else None,
                "duchy": seat_idx["hierarchy"]["duchy"] if seat_idx else None,
            },
            "suffragan_county_count": len(crm.get("county_keys", [])),
            "is_in_roman_empire_1194": is_in_rom,
            "roman_entry_year": infer_roman_entry_year(ak) or (seat_idx["roman_entry_year"] if seat_idx else None),
            "civilizational_sphere": sphere,
            "origin_sphere": origin_sphere,
            "historical_sphere_867": sphere_867,
            "cradle_region": seat_idx["cradle_region"] if seat_idx else "none",
            "biome_economic_tags": seat_idx["biome_economic_tags"] if seat_idx else [],
            "is_procedure1_sinosphere": False,
            "procedure2_tier": seat_idx["procedure2_tier"] if seat_idx else 1,
            "canting_permitted": False,
            "holding_type": "church",
            "is_occupied": trec.get("holder_id") is not None,
            "is_provisional_reserve": False,
            "flags": {
                "has_cathedral": True,
                "has_ecclesiastical_domicile": bool(eccl_dom),
                "has_mint_profile": False,
                "is_commune": False,
                "is_holy_site": bool(seat_idx and seat_idx["flags"]["is_holy_site"]),
                "is_capital_barony": False,
                "is_frontier_limes": False,
                "has_saint_shrine": bool(seat_idx and seat_idx["flags"].get("has_saint_shrine")),
                "saint_name": seat_idx["flags"].get("saint_name") if seat_idx else None,
                "is_metropolis": bool(seat_idx and seat_idx["flags"].get("is_metropolis")),
                "is_imperial_pfalz_or_capital": False,
                "is_naval_prefecture": False,
                "is_university_or_juridical_seat": bool(seat_idx and seat_idx["flags"].get("is_university_or_juridical_seat")),
                "is_mining_seat": False,
                "has_quarry": False,
            },
            "ecclesiastical_domicile_buildings": eccl_dom.get("buildings", []) if eccl_dom else [],
            "linked_artifact_ids": sorted(
                set(artifacts_by_title.get(ak, []) + (artifacts_by_title.get(seat_c, []) if seat_c else []))
            ),
        }
        tier_counts["archdiocese"] += 1
        sphere_counts[sphere] += 1

    # -------------------------------------------------------------------------
    # H. Active Heads of Faith (all religious heads held in 1194 + k_papal_state, k_orthodox)
    # -------------------------------------------------------------------------
    hof_faith_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for fobj in faiths.values():
        rhk = fobj.get("religious_head_key")
        if rhk:
            hof_faith_map[rhk].append(fobj)

    active_hof_keys = sorted(
        k for k in hof_faith_map
        if k not in index and k in titles_hist and (titles_hist[k].get("holder_id") is not None or k in ("k_papal_state", "k_orthodox"))
    )
    HOF_LABELS = {
        "k_papal_state": ("Patrimonium Petri", "Papacy", "c_roma", "western_european"),
        "k_orthodox": ("Ökumenisches Patriarchât", "Ecumenical Patriarchate", "c_byzantion", "byzantine"),
        "d_coptic_papacy": ("Koptisches Patriarchât", "Coptic Papacy", "c_alexandria", "byzantine"),
        "d_apostolic_church": ("Armenisches Katholikosât", "Armenian Apostolic Church", "c_dwin", "byzantine"),
        "d_patriarchate_in_the_east": ("Patriarchât van dem Ôsten", "Church of the East", "c_baghdad", "byzantine"),
    }
    for hk in active_hof_keys:
        trec = titles_hist[hk]
        f_list = hof_faith_map[hk]
        f0 = f_list[0]
        rel_t = f0.get("religion_type")
        tarr_nm, orig_nm, seat_c, def_sphere = HOF_LABELS.get(
            hk,
            (f"{f0.get('name') or hk} (Head of Faith)", f"{f0.get('name') or hk} Head of Faith", trec.get("capital_key"), "western_european"),
        )
        if hk not in HOF_LABELS:
            if rel_t == "islam_religion":
                def_sphere = "islamic"
            elif rel_t in ("buddhism_religion", "hinduism_religion", "jainism_religion", "bon_religion"):
                def_sphere = "indic"
            elif rel_t in ("zoroastrianism_religion", "dualism_religion"):
                def_sphere = "islamic"
        seat_idx = index.get(seat_c) if seat_c else None
        is_in_rom = (top_liege_1194(hk) in ("h_roman_empire", "e_hre"))

        index[hk] = {
            "title_key": hk,
            "tier": "head_of_faith",
            "name_tarr": tarr_nm,
            "name_tarr_direct": tarr_nm,
            "name_origin": orig_nm,
            "hanzi": None,
            "hierarchy": {"metropolitan_county": seat_c},
            "faith_types": sorted({f["faith_type"] for f in f_list if f.get("faith_type")}),
            "religion_type": rel_t,
            "is_aniconic": any(f.get("is_aniconic") for f in f_list),
            "is_in_roman_empire_1194": is_in_rom,
            "roman_entry_year": infer_roman_entry_year(hk),
            "civilizational_sphere": def_sphere,
            "origin_sphere": def_sphere,
            "historical_sphere_867": def_sphere,
            "cradle_region": seat_idx["cradle_region"] if seat_idx else "none",
            "biome_economic_tags": seat_idx["biome_economic_tags"] if seat_idx else [],
            "is_procedure1_sinosphere": False,
            "procedure2_tier": 1,
            "canting_permitted": False,
            "holding_type": "church",
            "is_occupied": trec.get("holder_id") is not None,
            "is_provisional_reserve": False,
            "flags": {
                "has_cathedral": True,
                "has_ecclesiastical_domicile": False,
                "has_mint_profile": hk == "k_papal_state",
                "is_commune": False,
                "is_holy_site": bool(seat_idx and seat_idx["flags"]["is_holy_site"]),
                "is_capital_barony": False,
                "is_frontier_limes": False,
                "is_metropolis": bool(seat_idx and seat_idx["flags"].get("is_metropolis")),
                "is_imperial_pfalz_or_capital": False,
                "is_naval_prefecture": False,
                "is_university_or_juridical_seat": False,
                "is_mining_seat": False,
                "has_quarry": False,
            },
            "linked_artifact_ids": sorted(
                set(artifacts_by_title.get(hk, []) + (artifacts_by_title.get(seat_c, []) if seat_c else []))
            ),
        }
        tier_counts["head_of_faith"] += 1
        sphere_counts[def_sphere] += 1

    # Sanity checks
    assert tier_counts["hegemony"] == 6, tier_counts
    assert tier_counts["empire"] == 47, tier_counts
    assert tier_counts["kingdom"] == 213, tier_counts
    assert tier_counts["duchy"] == 970, tier_counts
    assert tier_counts["county"] == 3476, tier_counts
    assert tier_counts["barony"] == 11297, tier_counts
    assert tier_counts["archdiocese"] == 78, tier_counts
    assert tier_counts["head_of_faith"] >= 2, tier_counts

    payload = {
        "metadata": {
            "schema_version": "2.0.0",
            "save_date": "1194.7.28",
            "total_titles": len(index),
            "tier_counts": dict(sorted(tier_counts.items())),
            "sphere_counts": dict(sorted(sphere_counts.items())),
            "procedure1_sinosphere_count": sum(1 for v in index.values() if v["is_procedure1_sinosphere"]),
            "procedure2_tier_counts": dict(sorted(Counter(v["procedure2_tier"] for v in index.values()).items())),
            "provisional_reserve_baronies": sum(1 for v in index.values() if v["is_provisional_reserve"]),
            "titles_with_linked_artifacts": sum(1 for v in index.values() if v["linked_artifact_ids"]),
        },
        "titles": dict(sorted(index.items())),
    }

    out_path = DATA_DIR / "symbol_stage0_index.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    mb = out_path.stat().st_size / (1024 * 1024)
    log(f"Wrote {out_path} ({mb:.2f} MB) in {time.time() - t0:.2f}s.")
    log(f"  Tier counts: {dict(sorted(tier_counts.items()))}")
    log(f"  Sphere counts: {dict(sorted(sphere_counts.items()))}")
    log(f"  Procedure 1 Sinosphere: {payload['metadata']['procedure1_sinosphere_count']}")
    log(f"  Procedure 2 tiers: {payload['metadata']['procedure2_tier_counts']}")
    log(f"  Titles with vetted CK3 artifacts: {payload['metadata']['titles_with_linked_artifacts']}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
scripts/audit_kingdom_wave1.py

Wave K1 Clean-Room Audit:
Audits all 75 kingdoms whose slug matches a constituent duchy/county (66) or
uses an opaque dynamic x_script_* key (9). Outputs data/kingdom_wave1_constituent_audit.json.
"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Curated Wave K1 overrides where capital-duchy inheritance is too narrow,
# carries a barony/city suffix (-burch, -char, -stein, -tôr), or reflects
# a post-867 dynastic/urban anachronism.
WAVE1_OVERRIDES = {
    "k_borgu": ("Barîba", "Track_K_Choronym", "Pre-867 Bariba/Batonu middle-Niger realm (Borgu Kisra tradition is post-867)"),
    "k_gyalrong": ("Sumpa", "Track_K_Choronym", "Pre-867 Sumpa / eastern Tibetan realm (rGyal-rong is post-imperial)"),
    "k_leon": ("Astûrjen", "Track_K_Choronym", "Pre-867 Kingdom of Asturias (Kingdom of Leon formed in 910)"),
    "k_valencia": ("Aragôn", "Track_K_Anchor", "Pre-867 Aragon/eastern Iberia macro-kingdom (County of Aragon from 802)"),
    "k_adal": ("Seîle", "Track_K_Choronym", "Pre-867 Zeila / Avalites coast (Adal Sultanate is 14th-15th c.)"),
    "k_badajoz": ("Lusitânjen", "Track_K_Choronym", "Classical Lusitania covering southern Portugal & Extremadura (avoiding river Yâna / post-867 Badajoz)"),
    "k_dali": ("Nandschao", "Track_K_Sino", "Pre-867 Nanzhao kingdom (Dali is post-937)"),
    "k_darfur": ("Dâdschû", "Track_K_Choronym", "Pre-867 Daju polity (Keira Darfur Sultanate is ~1603)"),
    "k_saryarka": ("Irtîsch", "Track_K_Choronym", "Pre-867 Irtysh steppe (Saryarka is modern Kazakh)"),
    "k_zhetysu": ("Karluklant", "Track_K_Choronym", "Pre-867 Karluk / Ili realm (Zhetysu is post-15th c. Kazakh)"),
    "k_daylam": ("Dêlam", "Track_K_Choronym", "Tarraconian adaptation of Daylam/Dailam"),
    "k_delhi": ("Kuru", "Track_K_Choronym", "Classical Kuru/Indraprastha realm (Delhi is post-867)"),
    "k_finland": ("Vinlant", "Track_K_Anchor", "Canonical Tarraconian Finland/Suomi macro-name"),
    "k_frisia": ("Frîslant", "Track_K_Anchor", "Canonical macro-Frisia (wider than duchy Werîslant)"),
    "k_gurma": ("Gurma", "Track_K_Choronym", "Pre-867 Gurma ethnonym/macro-region"),
    "k_henan": ("Henan", "Track_K_Sino", "Classical Chinese Central Plains province"),
    "k_jenne": ("Mâsina", "Track_K_Choronym", "Pre-867 Inland Niger Delta region (avoiding barony-seat Igrem Rigau)"),
    "k_jerusalem": ("Palästîna", "Track_K_Choronym", "Pre-867 classical Palestine (Jerusalem kingdom is Crusader-era)"),
    "k_kaabu": ("Bainuklant", "Track_K_Choronym", "Pre-867 Bainuk / Casamance realm (Kaabu is post-13th c., Senegambia is colonial)"),
    "k_kanem": ("Kanem", "Track_K_Choronym", "Pre-867 Kanem-Bornu macro-choronym (avoiding seat Fathwart)"),
    "k_khotan": ("Chotan", "Track_K_Choronym", "Classical oasis kingdom of Khotan (avoiding city suffix -char)"),
    "k_kong": ("Senûfolant", "Track_K_Choronym", "Pre-867 Senufo ethnonym land (avoiding barony-seat Niniseburch)"),
    "k_kuizhou": ("Kuidschou", "Track_K_Sino", "Sinosphere Kuizhou macro-region"),
    "k_nikaea": ("Bitînjen", "Track_K_Choronym", "Classical Bithynia/Opsikion (Empire of Nikaea is 1204)"),
    "k_opolye": ("Opôlje", "Track_K_Choronym", "Tarraconian accented form of Opolye/Zalesye"),
    "k_romagna": ("Romanje", "Track_K_Anchor", "Canonical Tarraconian Romagna / Central Italy"),
    "k_pagan": ("Pyûlant", "Track_K_Choronym", "Pre-867 Pyu city-states / Irrawaddy basin (Pagan dynasty is post-867)"),
    "k_sibir": ("Sawîrjen", "Track_K_Choronym", "Pre-867 Sabir/Sibir steppe realm (avoiding barony suffix -burch)"),
    "k_syr_darya": ("Sîrdarja", "Track_K_Choronym", "Tarraconian orthography for Syr Darya / Jaxartes"),
    "k_tahert": ("Tâhart", "Track_K_Choronym", "Tarraconian accented form of Tahert"),
    "k_takrur": ("Takrûr", "Track_K_Choronym", "Early Sahelian kingdom of Takrur (avoiding barony suffix -burch)"),
    "k_yamato": ("Jamato", "Track_K_Sino", "Canonical Tarraconian orthography for Yamato"),
    # Dynamic x_script_* kingdoms
    "x_script_2942": ("Alôdjen", "Track_K_Choronym", "Pre-867 Nubian kingdom of Alodia (d_alwa + d_sennar)"),
    "x_script_3965": ("Brâbant", "Track_K_Cap", "Single-duchy kingdom inheriting d_brabant"),
    "x_script_4328": ("Sizîljen", "Track_K_Cap", "Single-duchy island kingdom inheriting d_sicily"),
    "x_script_4359": ("Tessalîe", "Track_K_Cap", "Single-duchy kingdom inheriting d_thessaly"),
    "x_script_4774": ("Armeniakon", "Track_K_Cap", "Byzantine theme kingdom inheriting d_armeniac (+ d_paphlagonia)"),
    "x_script_5503": ("Chasârjen", "Track_K_Cap", "Single-duchy kingdom inheriting d_khazaria"),
    "x_script_6373": ("Chaldêa", "Track_K_Cap", "Single-duchy kingdom inheriting d_chaldia"),
    "x_script_6717": ("Apulîe", "Track_K_Cap", "Single-duchy kingdom inheriting d_apulia"),
    "x_script_7238": ("Strîmon", "Track_K_Choronym", "Macedonian/Strymonian kingdom (d_strymon + d_thessalonika)"),
}

SINO_EMPIRES = {
    "e_japan", "e_goryeo", "e_zhongyuan", "e_jingyang",
    "e_liangyi", "e_lingnan", "e_yongliang", "e_amur", "e_andong",
}


def main():
    kprof = json.load(open(os.path.join(ROOT, "data/kingdom_toponymic_profiles.json"), encoding="utf-8"))["kingdoms"]
    kgeo = json.load(open(os.path.join(ROOT, "data/kingdom_geography.json"), encoding="utf-8"))["kingdoms"]

    records = {}
    for kk, p in sorted(kprof.items()):
        if p["slug_match_class"] == "independent_kingdom":
            continue
        g = kgeo[kk]
        ek = p["hierarchy"]["empire"]
        if kk in WAVE1_OVERRIDES:
            stem, track, note = WAVE1_OVERRIDES[kk]
            verdict = "override_macro_choronym"
        else:
            stem = p["capital_duchy_v2_name"]
            track = "Track_K_Sino" if ek in SINO_EMPIRES else "Track_K_Cap"
            note = f"Inherits capital duchy {p['capital_duchy']} ({stem})"
            verdict = "inherit_capital_duchy"

        records[kk] = {
            "kingdom_key": kk,
            "empire": ek,
            "slug_match_class": p["slug_match_class"],
            "duchy_count": g["duchy_count"],
            "capital_duchy": p["capital_duchy"],
            "capital_duchy_v2_name": p["capital_duchy_v2_name"],
            "verdict": verdict,
            "proposed_stem": stem,
            "proposed_track": track,
            "rationale": note,
        }

    out = {
        "schema_version": "1.0.0",
        "wave": "K1",
        "total_audited": len(records),
        "verdict_counts": {
            "inherit_capital_duchy": sum(1 for r in records.values() if r["verdict"] == "inherit_capital_duchy"),
            "override_macro_choronym": sum(1 for r in records.values() if r["verdict"] == "override_macro_choronym"),
        },
        "kingdoms": records,
    }
    out_path = os.path.join(ROOT, "data/kingdom_wave1_constituent_audit.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"Wrote {out_path} ({len(records)} kingdoms audited)")
    print("Verdict counts:", out["verdict_counts"])


if __name__ == "__main__":
    main()

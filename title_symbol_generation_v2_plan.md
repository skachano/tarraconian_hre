# Tarraconian Title Symbol Generation Pipeline (v2 Architecture Plan)

* **Project:** Tarraconian Chancellery (*Signa Imperii* v2)

* **Scope:** All 47 Empires, 213 Kingdoms, 970 Duchies, 3,476 Counties, 11,297 Baronies, and Archdioceses across the 867–1194 AD campaign horizon

* **Supersedes:** Legacy `scripts/generate_canonical_heraldry.py`, `scripts/generate_title_symbol_adoption.py`, `scripts/update_pre_867_heraldry.py`, and ad-hoc procedural fallbacks in `web/js/symbol_generator.js`

## 1. Core Doctrines & Design Principles

The v2 symbol architecture applies the same historical rigor to visual insignia that the v2 naming pipeline (`barony_tarraconian_naming_pipeline.md`) applies to toponyms:

1. **Strict Roman-Administrative Separation (No House Tinctures):** Inside the Administrative Roman Empire (*Dat Rômische Keiserrîch*), noble houses (*Hûser*) authenticate private and estate acts with **colorless lead or wax personal seals**. Colored *Signa Imperii* (vexilla, gonfanons, *Notitia* command shields, municipal bullae/chops, and civic badges) belong strictly to **offices and territories**, never to rotating governors' families.

2. **Colorless Personal Seals Seed Motifs, Not Tinctures:** Eligible 867–1194 characters still shape future title symbols—by transmitting **charges, patron saints, monograms, antique intaglio motifs, office tools, or *tamgas*** through institutional channels (mints, corporate seals, charters, and multi-generational kin-patronage drift). Tinctures are assigned independently on purely territorial and institutional grounds.

3. **Strict Pre-867 Vetting (No Blind Vanilla CoA Leakage):** Static vanilla CK3 coats of arms (which mix 13th–15th century heraldry into an 867 start) are never copied blindly as canonical baselines. Only rigorously attested pre-867 civic, coinage, apostolic, *Notitia*, and royal/tribal emblems enter the pre-867 baseline (**Wave 0**).

4. **Event-Driven Chronological Simulation (867–1194):** Rather than static lookups, the pipeline simulates the save's timeline forward from `867.01.01` to `1194.07.28`. Personal seals, mint dies, corporate seals, and regime banners accumulate, immobilize, or get invalidated over time, so every **Local Visual Inquest (*Inquisitio Sigillorum*)** inspects only the actual physical artifacts present on the ground at exact adoption date $t$ ($Y_{\text{source}} \le Y_{\text{target}}$).

5. **Linguistic Transparency Coupling (Procedures 1 & 2):** Follows the administrative continuity rules in `README.md` §3 (**Procedure 1**: unbroken Sinospheric Han-character administration; **Procedure 2**: sovereign cultural lineage and etymological transparency Tiers 1–3). Canting arms (*redende Wappen*) are permitted only when a title's etymology is alive to Tarraconian scribes (native Tarraconian names and Procedure 2 Tier 1/2 calques); Tier 3 Semantic Rupture titles are opaque phonetic tokens and cannot trigger "armchair etymology" canting. Procedure 1 Sinosphere titles use rank-differentiated Tang–Song–Liao–Jin vermilion seals.

6. **CK3-Grounded Reuse & Adaptation Only:** Higher-tier reuse follows verifiable CK3 save transitions—direct upward reuse when a *Magistrator* is elevated to a newly created *Gubernat* (distinguished purely by medium/shield silhouette), metropolitan anchors, ecclesiastical elevation, capital barony inheritance, territorial cadency, *Notitia* command cohorts, and pre-conquest institutional confirmation. Factional allegiance augmentations (e.g., *capo dell'Impero*) and arbitrary "co-equal seat" marshaling are excluded.

## 2. Additional Data to Extract from `melted_save.ck3`

The repository already holds `barony_coinage_rulers.json` (4,120 coinage characters), `barony_geography.json`, `county_geography.json`, `barony_physical_and_event_context.json`, `saint_holding_imagery.json`, `ck3_title_tree.json`, `ck3_adjacencies.json`, `dynastic_realignment_register.md`, and v2 naming resolutions across all five tiers.

To drive the chronological simulation with full historical fidelity, a new extraction script (`scripts/extract_symbol_save_context.py`) should extract **six additional datasets** from `melted_save.ck3`:

| \# | Target Output File | `melted_save.ck3` Blocks | Exact Fields to Extract | Why v2 Needs It | 
| ----- | ----- | ----- | ----- | ----- | 
| 1 | `data/save_characters_867_1194.json` | `living=`, `dead_unpruned=`, `traits_lookup` | `char_id`, `first_name`, `nickname`, `birth`, `death`, `culture`, `faith`, `dynasty_house`, `dynasty`, `traits` (decoded), `is_female`, `father`/`mother` IDs | `barony_coinage_rulers.json` covers only barony-coinage rulers (4,120 chars). The simulation needs **all** 867–1194 emperors, kings, dukes, bishops, popes, patriarchs, and intermediate counts/predecessors who sealed charters, minted coins, or established *tamga*/kin continuity. | 
| 2 | `data/title_sovereign_histories.json` | `landed_titles={ landed_titles={ ... } }` | For every `h_`/`e_`/`k_`/`d_`/`c_`/`b_`: `key`, `capital`, `de_jure_liege`, `de_facto_liege`, `holder`, full `history={ <date>={ type, holder } }` (created, conquest, granted, inherited, usurped, election), and derived `is_independent` flag per tenure interval | Builds the chronological event queue, determines exact **creation/elevation dates**, detects when a *Magistrator* is elevated to a newly created *Gubernat* (upward reuse), tracks pre-Tarraconian regime spans, and detects multi-generational kin streaks. | 
| 3 | `data/province_institutions_867_1194.json` | `provinces={ ... }`, `county_manager={ counties={ ... } }` | Per province: `holding_type`, `buildings` list, `special_building_type` (cathedrals, mines, universities, grand temples, wonders); per county: `development`, `culture`, `faith`, `control` | Drives **Mint Immobilization**, **Corporate Cathedral/Abbey**, **Urban Commune**, and **Economic/Resource** artifact deposition without guessing which provinces had mints, ports, mines, or shrines. | 
| 4 | `data/save_dynasties_and_houses.json` | `dynasties={ dynasties={ ... } dynasty_houses={ ... } }`, `domiciles={ ... }` | `dynasty_id`, `house_id`, `parent_house`, `founder_id`, `founding_date`, `name`, `prestige`, and Administrative `domicile` (Family Estate province) | Anchors Steppe/Rus' *tamga*/*znak* lineage trees, Byzantine/Tarraconian *oikos* kin-patronage tracking, and Administrative Family Estates—reconciled against `dynastic_realignment_register.md`. | 
| 5 | `data/save_ecclesiastical_context.json` | `religion={ faiths={ ... } }` | Per faith: `religion`, `religious_head` title, `holy_sites` barony keys, `doctrines` (especially aniconism / iconoclasm / clerical traditions) | Identifies active Patriarchates, Archdioceses, Holy Sites, and strict aniconism guardrails (Islamic/Iconoclast seals). | 
| 6 | `data/save_cultures_metadata.json` | `culture_manager={ cultures={ ... } }` | Per culture ID: `name`, `heritage`, `language`, `ethos`, `traditions`, `parents`, `creation_date`, `culture_era`, and `innovations` (`hereditary_rule`, `chronicle_writing`, `royal_prerogative`, `coinage`, `burghs`, `guilds`, `bailiffs`, `heraldry`) | Maps every base, divergent, and hybrid culture cleanly to its **Civilizational Seal Sphere** and provides CK3-native institutional era triggers. | 

*Note on Government Type per Tenure:* Because CK3 saves store current `government` on living characters and in `realm_laws` / `title_laws`, `extract_symbol_save_context.py` should also capture each title's current government/succession law and infer historical regime transitions (e.g., pre-1053 Feudal Lothringian/Tarraconian → Restored Administrative Roman Empire; Byzantine Administrative; Celestial/Sinosphere; Clan; Tribal/Nomadic) from realm liege history and in-save transition dates.

## 3. End-to-End 5-Stage Simulation & Generation Pipeline

### Stage 0: Save Reconciliation & Institutional Index (`scripts/symbol_stage0_ingest.py`)

* Joins the six newly extracted save datasets with existing v2 naming outputs (`barony_resolutions_v2.json`, `county_resolutions_v2.json`, `duchy_resolutions_v2.json`, `kingdom_resolutions_v2.json`, `empire_resolutions_v2.json`), geography (`barony_geography.json`, `county_geography.json`), `saint_holding_imagery.json`, and `sinosphere_hanzi_calques.json`.

* Tags every title with its **Civilizational Sphere** (Western/Tarraconian, Byzantine, Sinosphere, Islamic, Indic, Steppe/Rus', Japanese, African/Other), **Procedure 1/2 Continuity Tier**, **Holding Type**, and **Institutional Flags** (`has_cathedral`, `has_mint_profile`, `is_commune`, `is_holy_site`, `is_capital_barony`, `is_frontier_limes`).

* Output: `data/symbol_stage0_index.json`.

### Stage 1: Vetted Pre-867 Antiquity Registry — Wave 0 (`scripts/symbol_stage1_pre867.py`)

* Produces the **Wave 0** baseline dataset (`data/pre867_vetted_symbols.json`) seeded at $t < 867$ before the chronological simulation begins, replacing the legacy `HISTORICAL_CANON` / `PRE_867_UPDATES` lists.

* **Strict Regional Split on Pre-867 Local Seals:** True municipal/commune seals did not appear in Western Europe until the early 12th century (e.g., Cologne, Trier), and pre-Islamic Sasanian clay *bullae* were un-iconic epigraphic office seals superseded centuries before 867. Accordingly, Wave 0 separates **active pre-867 local seals** from **non-seal visual anchors**:

  * **Active Pre-867 Local Seals (Eligible as `byzantine_imperial_bulla`, `byzantine_theme_seal`, `office_chop`, or `papal_bulla`):**

    1. **Byzantine Imperial & Thematic Seals (6th–9th c.):** Constantinople (`c_byzantion`, `e_byzantium` — Constantinian/Patriarchal Cross and single-headed imperial eagle; no Palaiologan tetragrammatic cross or double-headed eagle) plus attested 867 Byzantine Themes (`d_thessalonika`, `d_athens`/Hellas, `d_thrace`, `d_anatolia`, `d_armeniac`, `d_opsikion`, `d_thracesia`, `d_sicily`, `d_chaldia`, `d_cibyrrhaeot`, `d_peloponnesos`, `d_aegean_islands` — lead *molybdobulla* bearing cruciform monograms, crosses, Theotokos, or local patron saints such as St. Demetrius).

    2. **Tang-Era Sinosphere Prefectures & Counties (7th–9th c.):** Uninterrupted Tang, Silla, and Nara/early Heian bronze relief (*zhūwén*) office seals (*Zhōuyìn* 州印, *Xiànyìn* 縣印).

    3. **Papal Rome & Early Byzantine-Rite Adriatic/Italian Sees (6th–9th c.):** Papal lead *bullae* (`c_roma`, `k_papal_state`) and attested early Adriatic episcopal lead seals.

  * **Pre-867 Non-Seal Anchors (Western Europe & Beyond — Never Tagged `commune_seal`):**

    4. **Apostolic & Cathedral Patronage (`apostolic_patronage`):** Pre-867 relic/patron dedications — Rome (Saints Peter & Paul), Venice (`c_venezia` / `d_venice` — St. Mark relic translation 828 AD), London (`c_middlesex` — St. Paul's See 604 AD), Antioch/Alexandria/Jerusalem (ecclesiastical Patriarchates only), Asturias (`k_asturias` — Cross of the Angels 808 AD), and Great Moravia (`k_moravia` — 863 AD Byzantine mission patriarchal cross).

    5. **Carolingian Mint Marks & Royal Regalia (`mint_die` / `classical_civic_emblem` / `pre867_royal_regalia`):** Cologne (`c_cologne` — Carolingian *Sancta Colonia* mint monogram/facade), Aachen (`c_aachen` — Charlemagne's 800 AD Palatine single-headed bronze eagle), and Milan/Lombardy (`c_milano`, `d_lombardy`, `k_italy` — *Corona Ferrea*, 6th–9th c.).

    6. **Pre-867 War Standards & *Notitia* Shields (`pre867_war_banner` / `notitia_shield`):** Wessex (`d_wessex` — Golden Dragon standard, Battle of Burford 752 AD) and documented *Notitia Dignitatum* shield patterns.

* **Explicitly Purged Legacy Anachronisms (Deferred to Stage 2):** Post-867 foundations and late-medieval/early-modern heraldic attributions—including `c_paris` (c. 1200 *nef*), `c_kent` (16th–17th c. White Horse), `c_kyiv` (late-10th c. Rurikid *znak*), `k_danelaw`/`c_york` (878 Norse personal Raven Banner), `c_ravenna` (double-headed eagle), `c_barcelona`/`c_tarragona` (c. 1150 *Senyera*), `c_metz`/`d_upper_lorraine`, `c_trier`/`c_mainz`, `k_leon`, `c_szekesfehervar`, and `c_lviv`—are excluded from Wave 0 and resolve organically during Stage 2.

* Every Wave 0 entry records `attestation_year`, `source_class`, `artifact_type`, `medium`, `motif`, and `is_immutable_anchor`. All post-867 vanilla CK3 CoAs are **discarded**, and Western `commune_seal` artifacts only emerge organically during Stage 2 once a region reaches High Medieval urban/guild institutions (or post-989 Tarraconian *Veguerîe* chartering) and sufficient county development.

### Stage 2: Chronological Event-Driven Simulation & Local Visual Inquest (`scripts/symbol_stage2_simulate_history.py`)

Replaces static lookup tables with a deterministic state-machine simulation running chronologically from `867.01.01` to `1194.07.28`. Every physical artifact tracked by the simulation belongs to one of two durability classes:

* **Class I (Durable Institutional & Civic):** Territorial, ecclesiastical, or bureaucratic artifacts (`wave0_anchor`, `mint_die`, `cathedral_seal`, `abbey_seal`, `commune_seal`, `magistrat_bulla`, `byzantine_theme_seal`, `episcopal_molybdobulla`, `office_chop`, `charter_counterseal`). These persist across ruler changes and are eligible for confirmation (`confirmable_by_inquisitio: true`).

* **Class II (Regime-Bound Dynastic & Clan):** Ruler- or house-tied artifacts (`dynastic_banner`, `steppe_tamga`, `lanchana_mudra`) tagged `owner_class: dynastic` (`confirmable_by_inquisitio: false`). These are invalidated if the dynasty is deposed.

#### 2.1 Live World State

At any simulated date $t$, the engine maintains four mutable registries:

* **`active_personal_seals[char_id]`**: Every colorless personal seal, *molybdobulla*, *tamga*, *khātam*, *mudrā*, or *kamon* commissioned up to date $t$.

* **`local_visual_artifacts[title_key]`**: A live list of physical evidence present on the ground in `title_key` at date $t$. Each artifact records `artifact_id`, `artifact_type`, `durability_class` (`class_1_institutional` vs. `class_2_regime`), `motif`, `owner_class` (`territorial`, `ecclesiastical`, `bureaucratic`, `dynastic`), `source_char_id`, `created_year`, `immobilized` (`bool`), and `status` (`active` vs. `invalidated_deposed`).

* **`kin_tenure_log[title_key]`**: Tracks consecutive reigns by the same dynasty/house to detect 2–3 generation kin-patronage drift.

* **`adopted_title_symbols[title_key]`**: Official codified symbols (both non-Tarraconian and Tarraconian) already in force at date $t$.

#### 2.2 Time-Sorted Event Queue

Events from `title_sovereign_histories.json`, `save_characters_867_1194.json`, and `province_institutions_867_1194.json` are merged into a single ascending timeline with clear separation of responsibilities:

1. **`SEED_WAVE_0 (t < 867)`**: Seeds `local_visual_artifacts` with strictly vetted Wave 0 anchors (`class_1_institutional`, `immobilized: true`).

2. **`TENURE_START (t, char_id, title_key, event_type)`**: Handles **personal seal commissioning** and **ruler-driven artifact deposition**:

   * **Personal Seal Eligibility Gate (Sphere × CK3 Triggers × Rank):**

     * *Byzantine & Administrative Tarraconia:* Emperors, kings, *Gubernators*, *Magistrators*, bishops/patriarchs, and officeholding house heads (867–1194).

     * *Western European Feudal / Ecclesiastical:* Base tier (867+): emperors, kings, archbishops/bishops, imperial abbots. **Vassal Dukes & Counts Palatine** unlock once the realm's culture reaches Early Medieval Era (`innovation_hereditary_rule` / `innovation_chronicle_writing` / `innovation_royal_prerogative`) **or** the vassal duchy has been held hereditarily by the same dynasty for $\ge 2$ generations (`inherited` in `title_sovereign_histories.json`). **Vassal Counts, Viscounts, & Chartering Barons** unlock once the realm reaches High Medieval Era (`innovation_heraldry` / `innovation_bailiffs` / `innovation_guilds`) **or** post-989 Tarraconian *Veguerîe / Magistrat* governance. *(Because `culture_manager` stores 1194 innovations rather than exact unlock years, intermediate dates combine hereditary tenure streaks, feudal/administrative government status, and regional era progression.)*

     * *Sovereign Independence Override (867–1194):* Any **independent ruler** (`is_independent: true` at tenure date $t$) of Duke or Count tier (including autonomous Italian/Mediterranean duchies, republics, and independent frontier counts) in a seal-bearing or Western/Mediterranean sphere qualifies for a personal seal across the entire 867–1194 span, bypassing the vassal tier-era floor. Independent tribal chiefs in non-seal spheres still follow their local tradition (war-banner or *tamga*).

     * *Steppe / Early Rus':* Khans, begs, clan heads, and Rus' princes (*knyazya*) → personal *tamga*/*znak* (inheriting `dynasty_id`'s base glyph + deterministic branch stroke in birth/tenure order).

     * *Islamic / Indic / Sinosphere:* Caliphs/emirs/*qādīs* → aniconic *khātam*/*rank*; Indic kings/*samantas* → dynastic *lāñchana*; Sinosphere regular magistrates use **office seals** (only sovereigns/princes and Heian Japanese *kamon* houses receive personal/house devices).

   * **Personal Seal Motif Priority Stack:** (1) Kin/predecessor continuity (*tamga* branch stroke or Byzantine/Tarraconian family patron saint / antique gem), (2) Christian baptismal name-saint and concrete `nickname` canting, (3) `archetype` & `traits` (`pious_devotional`, `martial_frontier`, `mercantile_civic`, `vain_dynastic`, `topographic_default`), (4) Faith aniconism/iconography guardrails.

   * **Ruler-Driven Artifact Deposition:** Deposits an active `mint_die` (if `has_mint_profile`—driven by `innovation_coinage`, high development, tradeport, or mine—and no immobilized die exists), a `charter_counterseal` (on newly founded holdings lacking a corporate seal), or Class II regime-bound devices (`dynastic_banner`, `lanchana_mudra`, `steppe_tamga`).

3. **`PRE_TARRACONIAN_SEAL_GRANT (t, title_key, realm_culture, trigger_type)`**: Handles **Class I institutional/territorial seal creation** (detailed in §2.3) whenever a title without a Wave 0 seal is erected, elevated, chartered, or crosses an urban/institutional threshold under any culture with an active seal tradition.

4. **`IMMOBILIZATION_CHECK (t)`**: Whenever a `mint_die`, `cathedral_seal`, or `commune_seal` persists uninterrupted for $\ge 40$ years, `immobilized` flips to `true`, making it resistant to subsequent regime changes.

5. **`CONQUEST_OR_DEPOSITION (t, title_key, old_holder, new_holder)`**: Marks `class_2_regime` (`owner_class == 'dynastic'`) artifacts of the deposed house as `status: invalidated_deposed`, while leaving all `class_1_institutional` and `immobilized` artifacts `active`.

6. **`TARRACONIAN_ADOPTION_TRIGGER (t, title_key, petitioner_id, trigger_type)`**: Fires upon Roman annexation, *Gubernat*/*Regenat* creation, holding chartering, or imperial recodification—invoking the **Local Visual Inquest (§2.4)**.

#### 2.3 Pre-Tarraconian Institutional Seal Generation (867–1194)

Even for titles that lacked a Wave 0 seal in 867, `PRE_TARRACONIAN_SEAL_GRANT` creates durable Class I seals organically during 867–1194 whenever a seal-bearing culture organizes or charters a title prior to Tarraconian annexation (or outside the Empire in 1194):

* **Byzantine / Eastern Roman Sphere (867–1194):** Newly erected Themes, *katepanates*, recaptured cities, and new bishoprics immediately receive a `byzantine_theme_seal` or `episcopal_molybdobulla` (cruciform monogram, cross, Theotokos, or local/founder patron saint + Greek jurisdictional inscription), marked `class_1_institutional`.

* **Lothringian / Early Tarraconian & Western European Seal Traditions (CK3 Era-Gated):**

  * *Early Medieval / Pre-Restoration Phase:* Newly erected bishoprics, imperial abbeys, and early Tarraconian *Veguerîes* / princely seats generate `cathedral_seal`, `abbey_seal`, or `magistrat_bulla` artifacts (derived from the founding ruler/bishop's colorless personal seal, patron saint, or local geography).

  * *High Medieval / Developed Urban Phase (`innovation_burghs`/`guilds` or `development >= 15–20` with urban buildings):* Newly chartered cities, counties, and urban communes generate durable `commune_seal` or `magistrat_bulla` artifacts even outside or prior to imperial annexation.

* **Procedure 1 Sinosphere (Tang, Song, Liao, Jin, Goryeo, Đại Việt, Heian Japan, 867–1194):** Newly organized circuits (*Lù*), prefectures (*Zhōu*/*Fǔ*), counties (*Xiàn*), and frontier garrisons receive rank-differentiated bronze vermilion `office_chop` seals (*Bǎo*, scaled *Yìn*, or rectangular *Zhūjì*), marked `class_1_institutional`.

* **Byzantine-Influenced Orthodox Realms (Kievan Rus', Bulgaria, Serbia — Upon Christianization & Feudalization):** Princely seats and metropolises generate hanging lead seals (*vislye pechati*) pairing a patron saint with a princely *znak* or title legend (episcopal seals are Class I durable; princely *znak* seals remain Class II regime-bound unless immobilized).

When Tarraconia later annexes a province that acquired a Class I pre-Tarraconian seal during 867–1194, that seal is already present in `local_visual_artifacts[title_key]` with its authentic `created_year < annexation_year` for the *Inquisitio* to confirm and recast.

#### 2.4 Simulated Local Visual Inquest (*Inquisitio Sigillorum*)

When triggered at exact date $t$ for `title_key`, the Inquest evaluates the live state of `local_visual_artifacts[title_key]`:

1. **Evidence Audit & Purge**: Inspects all artifacts on the ground at date $t$, explicitly logs and rejects any `invalidated_deposed` Class II dynastic badges, and ranks surviving active evidence by institutional authority (confirmation threshold: **`score >= 55`**):

   * *Tier 1 (Score 100):* Wave 0 pre-867 attested anchor.

   * *Tier 2 (Score 85–90):* Immobilized `mint_die`, corporate `cathedral_seal`, `abbey_seal`, or `commune_seal`.

   * *Tier 3 (Score 80):* Durable bureaucratic office seal (`byzantine_theme_seal`, `episcopal_molybdobulla`, or Procedure 1 `office_chop`).

   * *Tier 4 (Score 75):* **Upward Reuse** (when `title_key` is a newly created *Gubernat*/*Regenat* whose founder already holds its capital `c_*` with an adopted symbol, or a dominant metropolis / elevated Archdiocese) or **Downward *Caput Comitatus* Reuse** (capital barony inheriting its county's device).

   * *Tier 5 (Score 55–65):* Multi-generational `kin_patronage_drift` streak ($\ge 2$ consecutive tenures sharing a family patron saint/gem motif), `charter_counterseal`, or `office_regalia` tool.

2. **Petitioner Proposal (If No Artifact Scores** $\ge 55$**)**: `petitioner_id` proposes a motif drawn from:

   * **Canting Toponym (Procedures 1 & 2):** Transparent native Tarraconian or Procedure 2 Tier 1/2 calque morphemes (strictly skipped for Tier 3 Semantic Rupture titles).

   * **Ecclesiastical Shrine / Geography / Economy:** `saint_holding_imagery.json`, `barony_geography.json`, `county_geography.json`, and `province_institutions_867_1194.json`, weighted by the petitioner's `archetype`.

3. **Inquest Dossier Logging**: Writes the winning motif, `adoption_year = t`, and a structured `inquest_dossier` (`artifacts_examined`, `artifacts_rejected`, `winning_evidence`, `petitioner_id`, `trigger_type`). Exterior 1194+ titles bypass the Tarraconian Inquest and resolve from their latest Stage 2 non-Tarraconian state (marked provisional).

* Outputs: `data/character_personal_seals.json`, `data/local_visual_artifacts_log.json`, and `data/symbol_stage2_simulated.json`.

### Stage 3: Institutional Tincture, Era Grammar, & Rank-Medium Assignment (`scripts/symbol_stage3_tinctures_and_media.py`)

Assigns **tinctures** (never from house colors), **field divisions**, and **physical media**:

1. **Territorial & Institutional Tincture Sources (Priority Order):**

   * Attested Wave 0 or confirmed pre-conquest color (e.g., Venetian azure/gold, Byzantine porphyry/gold).

   * Explicit canting color morpheme from a transparent v2 name (`Wîtz-` → *argent*, `Rôt-` → *gules*, `Golt-` → *or*, `Swartz-` → *sable*, `Grûn-` → *vert*, `Blâ-` → *azure*).

   * Ecclesiastical liturgical palette for church holdings and archdioceses (*argent/azure*, *gules/or*, *purpure/or*).

   * *Notitia* Command-Cohort inheritance: counties organized under an administrative *Gubernat* inherit a harmonized regional field/tincture family while keeping their own distinct charges.

   * Geographic/biome palette fallback (maritime *azure/argent*, alpine *argent/vert*, steppe/desert *or/gules*, forest *vert/or*).

   * Strict **Rule of Tincture** contrast enforcement (metal on color or color on metal).

2. **Era Visual Grammar (867–1194):**

   * *Carolingian & Lothringian Cradle (867–988):* Solid or simple bipartite fields, crosses, monograms, saintly attributes, and raw beasts (pre-heraldic; no complex quarterings or late-medieval ordinaries).

   * *Tarraconian Ethnogenesis & Pre-Restoration (989–1052):* Remains pre-/proto-heraldic. Hybridizing Lothringian-Franconian and Mediterranean Hispano-Roman/Catalan administration institutionalizes county-level civic/notarial *bullae* (*Veguerîe / Magistrat*), introduces Roman architectural and Mediterranean maritime motifs (gates, arches, columns, galleys, anchors), and shifts seal legends and canting to Tarraconian.

   * *Imperial Restoration & High Medieval Hegemony (1053–1194):* Revives late-Roman *Notitia* rimmed command shields upon the 1053 Restoration; unlocks full heraldic ordinaries (fess, bend, chevron, bordure, chief) once a culture reaches CK3's High Medieval Era (`innovation_heraldry`); integrates Byzantine porphyry/gold after the 1103 Eastern Reunion; and codifies the Sinosphere seal-script hierarchy after the 1154 Hegemony.

3. **Rank-Differentiated Physical Media:**

   * **Western / Imperial Sphere:** Hegemony/Empire → Imperial *Vexillum*; Kingdom → Three-Tailed *Gonfanon* (*Amtsvanen*); Duchy → *Notitia* Command Shield (*Gubernats-Heerschilt*); County → Circular Chancellery *Bulla* / Municipal Seal; Archdiocese/Patriarchate → Pointed *Vesica Piscis*; Barony → Civic Holding Badge (*Herren-Wâpen*).

   * **Procedure 1 Sinosphere (Tang–Song–Liao–Jin Rank Hierarchy):**

     * Empire (*Keiserrîch*): Large monumental square ***Bǎo*** **(`寶`)**, heavy/double imperial border, dense *Jiǔdié zhuàn* (nine-fold seal script).

     * Kingdom (*Regenat*) & Duchy (*Gubernat*): Large-to-medium square ***Yìn*** **(`印`)**, scaled border weight and fold density.

     * County (*Magistrat*): Standard square prefectural/county ***Yìn*** **(`印`)**, clean single border, simpler seal script.

     * Barony / Frontier Garrison / Unoccupied Reserve: **Tall rectangular *Zhūjì* (`朱記`)**, thinner border, looser seal script.

### Stage 4: Spatial & Hierarchical Disambiguation + Provenance Export (`scripts/symbol_stage4_disambiguation.py`)

* Uses `data/ck3_adjacencies.json` and `data/ck3_title_tree.json` to detect identical `(field, pattern, charge, charge_tincture)` tuples among adjacent counties, neighboring duchies, or sibling baronies inside the same county (excluding intentional medium-differentiated upward/downward pairs).

* Resolves collisions using **territorial cadency** (never breaking Wave 0 anchors): (1) tincture inversion (counterchanging), (2) adding a differencing ordinary (`bordure`, `chief`, `bend`, `fess`, `per_pale`), or (3) adjusting charge count (1 → 2 or 3) or swapping to a secondary local geographic/economic charge.

* Exports the canonical master artifact `data/title_symbols_v2.json` (plus backward-compatible `data/title_symbol_adoption.json`), leaving `scripts/build_webapp.py` as the sole writer to `docs/data/`.

## 4. Target Data Schemas

### `data/character_personal_seals.json` (Stage 2 Output)

```
{
  "char_id": 62400,
  "name": "Adémar",
  "nickname": "the Great",
  "dynasty_id": 1582,
  "house_id": 1582,
  "seal_adopted_year": 1031,
  "sphere": "tarraconian_administrative",
  "format": "sigillum_wax_lead",
  "is_colorless": true,
  "motif": {
    "type": "monogram_cruciform",
    "secondary_charge": "eagle_imperial",
    "patron_saint": "Saint Stephen",
    "source_signal": "vain_dynastic + kin_patronage_drift"
  },
  "transmission_channels": ["mint_immobilization", "charter_counterseal"]
}

```

### `data/title_symbols_v2.json` (Stage 4 Master Output)

```
{
  "d_upper_lorraine": {
    "tier": "duchy",
    "sphere": "tarraconian_administrative",
    "medium": "notitia_scutum",
    "adoption_year": 1059,
    "era": "Imperial Restoration & High Medieval Hegemony (1053–1194)",
    "inquest_dossier": {
      "inquest_year": 1059,
      "trigger_type": "gubernat_creation_officer_elevation",
      "petitioner_id": 62400,
      "artifacts_examined": [
        {"artifact_type": "mint_die", "durability_class": "class_1_institutional", "source_title": "c_metz", "created_year": 882, "immobilized": true, "status": "active"}
      ],
      "artifacts_rejected": [],
      "winning_evidence": "upward_reuse_officer_elevation (c_metz)"
    },
    "provenance": {
      "resolution_path": "upward_reuse_officer_elevation",
      "source_title": "c_metz",
      "source_character_id": 62400,
      "transmission_channel": "officer_elevation_medium_shift",
      "procedure2_tier": 1,
      "canting_used": false,
      "disambiguated": false
    },
    "blazon": {
      "field": "argent",
      "pattern": "per_pale",
      "secondary_tincture": "sable",
      "charge": "none",
      "charge_tincture": null,
      "charge_count": 0
    },
    "rationale": "Codified in 1059 AD upon elevation of the Magistrator of Metz to Gubernator; reuses the immobilized Metz mint/civic device distinguished by the Notitia command shield."
  }
}

```

## 5. Renderer Upgrades (`web/js/symbol_generator.js`)

To render v2 symbols faithfully in the web atlas, `symbol_generator.js` should be refactored from a heuristic runtime generator into a **thin deterministic renderer** reading `title_symbols_v2.json`:

1. **Sinosphere Rank-Differentiated Chops:** Replace the single square chop renderer with a rank-aware builder supporting monumental square *Bǎo* (`寶`) with double border, scaled square *Yìn* (`印`) with fold-density levels, and **tall rectangular *Zhūjì* (`朱記`)** for baronies and frontier garrisons.

2. **Non-Tarraconian & Pre-Heraldic Vector Builders:** Add dedicated SVG builders for Steppe/Rus' *tamgas*/*znaki* (base glyph + branch stroke primitives), Byzantine cruciform monograms, Islamic geometric/calligraphic medallions, and Indic *lāñchana* seals.

3. **Inquest Dossier Sidebar Card:** Render the simulated `inquest_dossier` in the atlas inspector—showing the exact year of the *Inquisitio*, which physical artifacts were found on the ground, which deposed dynastic badges were rejected, and what won confirmation.

## 6. Verification & Integrity Test Suite (`tests/test_symbols_v2.py`)

Before deploying `title_symbols_v2.json` via `scripts/build_webapp.py`, automated tests should enforce seven hard invariants:

* **100% Title Coverage:** Every Empire (47), Kingdom (213), Duchy (970), County (3,476), and Barony (11,297) resolves to a valid symbol record with zero missing fields.

* **Zero House-Tincture Leakage:** No administrative title record cites a house tincture source; every personal seal in `character_personal_seals.json` has `is_colorless: true`.

* **Causal Monotonicity:** For every artifact confirmation, upward reuse, downward inheritance, or personal-seal transmission, `source_year <= inquest_year <= adoption_year`.

* **Inquest Purge Integrity:** Zero artifacts flagged `invalidated_deposed` are ever selected as `winning_evidence`, and every `immobilized: true` mint or corporate seal satisfies the uninterrupted duration threshold.

* **Strict Pre-867 Purity:** Zero post-867 vanilla CK3 CoAs appear in `pre867_vetted_symbols.json`.

* **Procedure 1 & 2 Compliance:** Zero Tier 3 Semantic Rupture titles use canting derivation; 100% of Procedure 1 Sinosphere titles use rank-appropriate *Bǎo*/*Yìn*/*Zhūjì* media.

* **Zero Collisions & Strict Contrast:** Zero identical blazons among adjacent counties or sibling baronies (outside medium-differentiated upward/downward pairs), and 100% Rule of Tincture compliance on colored Western/Imperial shields and banners.
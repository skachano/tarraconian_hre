# Tarraconian Title Symbol Generation Pipeline (v2 & v2.1 Architecture Plan)

* **Status:** **v2.0 Implemented & Verified** (Phases 1–5 + Global Uniqueness/Confessional Audit complete; `140 passed` in `pytest`) — **v2.1 Appointment Recognizability & Candidate Legibility Upgrades Planned (Phases 6–9)**

* **Project:** Tarraconian Chancellery (*Signa Imperii* v2 / v2.1)

* **Scope:** All **6 Hegemonies (`h_*`)**, **47 Empires (`e_*`)**, **213 Kingdoms (`k_*`)**, **970 Duchies (`d_*`)**, **3,476 Counties (`c_*`)**, **11,297 Baronies (`b_*`; 10,239 occupied + 1,058 provisional unoccupied reserves)**, **78 Metropolitan Archdioceses (`d_et_*`)**, and **active Heads of Faith** (`k_papal_state`, `k_orthodox`, etc.) across the 867–1194 AD campaign horizon

* **Target Surface:** Web Atlas (`web/` → `docs/`) and master gazetteers. *(Optional future export of Paradox `common/coat_of_arms/` scripts into `tarraconian_chancellery/` is explicitly out of scope for v2.)*

* **Supersedes:** Legacy `scripts/generate_canonical_heraldry.py`, `scripts/generate_title_symbol_adoption.py`, `scripts/update_pre_867_heraldry.py`, inline `CANONICAL_HERALDRY` tables, and ad-hoc procedural fallbacks in `web/js/symbol_generator.js`

## 1. Core Doctrines & Design Principles

The v2 symbol architecture applies the same historical rigor to visual insignia that the v2 naming pipeline (`barony_tarraconian_naming_pipeline.md`) applies to toponyms:

1. **Strict Roman-Administrative Separation (No House Tinctures):** Inside the Administrative Roman Empire (*Dat Rômische Keiserrîch*), noble houses (*Hûser*) authenticate private and estate acts with **colorless lead or wax personal seals**. Colored *Signa Imperii* (vexilla, gonfanons, *Notitia* command shields, municipal bullae/chops, and civic badges) belong strictly to **offices and territories**, never to rotating governors' families.

2. **Colorless Personal Seals Seed Motifs, Not Tinctures:** Eligible 867–1194 characters still shape future title symbols—by transmitting **charges, patron saints, monograms, antique intaglio motifs, office tools, or *tamgas*** through institutional channels (mints, corporate seals, charters, and multi-generational kin-patronage drift). Tinctures are assigned independently on purely territorial and institutional grounds.

3. **Strict Pre-867 Vetting (No Blind Vanilla CoA Leakage):** Static vanilla CK3 coats of arms (which mix 13th–15th century heraldry into an 867 start) are never copied blindly as canonical baselines. Only rigorously attested pre-867 civic, coinage, apostolic, *Notitia*, and royal/tribal emblems enter the pre-867 baseline (**Wave 0**).

4. **Event-Driven Chronological Simulation (867–1194):** Rather than static lookups, the pipeline simulates the save's timeline forward from `867.01.01` to `1194.07.28`. Personal seals, mint dies, corporate seals, and regime banners accumulate, immobilize, or get invalidated over time, so every **Local Visual Inquest (*Inquisitio Sigillorum*)** inspects only the actual physical artifacts present on the ground at exact adoption date $t$ ($Y_{\text{source}} \le Y_{\text{target}}$).

5. **Linguistic Transparency Coupling (Procedures 1 & 2):** Follows the administrative continuity rules in `README.md` §3 (**Procedure 1**: unbroken Sinospheric Han-character administration; **Procedure 2**: sovereign cultural lineage and etymological transparency Tiers 1–3). Canting arms (*redende Wappen*) are permitted only when a title's etymology is alive to Tarraconian scribes (native Tarraconian names and Procedure 2 Tier 1/2 calques); Tier 3 Semantic Rupture titles are opaque phonetic tokens and cannot trigger "armchair etymology" canting. Procedure 1 Sinosphere titles use rank-differentiated Tang–Song–Liao–Jin vermilion seals.

6. **CK3-Grounded Reuse & Adaptation Only:** Higher-tier reuse follows verifiable CK3 save transitions—direct upward reuse when a *Magistrator* is elevated to a newly created *Gubernat* (distinguished purely by medium/shield silhouette), metropolitan anchors, ecclesiastical elevation, capital barony inheritance, territorial cadency, *Notitia* command cohorts, and pre-conquest institutional confirmation. Factional allegiance augmentations (e.g., *capo dell'Impero*) and arbitrary "co-equal seat" marshaling are excluded.

7. **Full Determinism:** Every stage uses explicit, repeatable tie-breakers (same-day history order, equal-score Inquest resolution, *tamga* sibling ordering, and seeded hashing) so repeated pipeline runs produce byte-identical artifacts.

8. **Candidate Legibility & Imperial Appointment Recognizability (v2.1):** Because Tarraconian officials (*Amtsbewerber*) actively petition and compete for `appointment_succession` offices across the entire Empire, every Roman administrative symbol must communicate **four layers of visual meaning at a glance**:
   * **Standardized Imperial Rank Silhouette:** Annexed non-Sinosphere provinces inside `is_in_roman_empire_1194` recodify their outer physical medium onto canonical Imperial Chancellery frames (*Vexillum* → *Gonfanon* → *Notitia Scutum* → *Magistrat Bulla* → *Herren-Wâpen* badge) while preserving confirmed local motifs (*tamga*, *chakra*/lotus, aniconic geometric star, Greek monogram) inside the Roman frame.
   * **Provincial Family Resemblance (*Notitia* Cohort Grammar):** Subordinate offices carry structural rim patterns, *umbo* bosses, or protected inner cohort collars linking each *Magistrat* (`c_*`) to its *Gubernat* (`d_*`) and *Regenat* (`k_*`).
   * **Jurisdictional & Prestige Signifiers:** Seal material (gold *chrysobull* vs. red chancellery wax vs. frontier lead), external signifiers (mural crowns for metropolises, crossed lances for *Limes* marches, fouled anchors for naval prefectures), and holding-class badge silhouettes (castle, church, city, reserve) immediately distinguish the character of the appointment.
   * **Compositional Richness:** Two-motif composite emblems (geography + civic/institutional motif), multi-charge layouts, homeland charter traditions (*Senyera* `pales`, Metz `per_pale`, Lothringian `bend`), and a broad domain-specific charge lexicon prevent stock-charge monotony.

## 2. Additional Data to Extract from `melted_save.ck3`

The repository already holds `barony_coinage_rulers.json` (4,120 coinage characters), `barony_geography.json`, `county_geography.json`, `barony_physical_and_event_context.json` (which already extracts per-province `buildings`, `special_building_type`, `great_building_type`, `duchy_capital_building`, `points_of_interest`, `holy_order_lease`, and `saint_shrine`), `saint_holding_imagery.json`, `ck3_title_tree.json`, `ck3_adjacencies.json`, `dynastic_realignment_register.md`, and v2 naming resolutions across all five tiers.

To drive the chronological simulation with full fidelity to the actual modded save schema (`melted_save.ck3`), a new extraction script (`scripts/extract_symbol_save_context.py`) extracts **seven additional datasets** (reusing/extending existing province context rather than duplicating it):

| \# | Target Output File | Exact `melted_save.ck3` Blocks | Exact Fields & Parsing Rules | Why v2 Needs It |
| ----- | ----- | ----- | ----- | ----- |
| 1 | `data/save_characters_867_1194.json` | `living=`, `dead_unprunable=`, `characters={ dead_prunable={ ... } }`, `traits_lookup=` | `char_id`, `first_name` & `nickname_text` (decoded via `scripts/ck3_name_decoder.py`), `birth`, `death` (`dead_data.date`), `culture`, **`rite`** (joined to `faith`/`religion` via dataset #5), `dynasty_house`, `dynasty`, `traits` (decoded), `female` (`is_female`), parent links reconstructed by **inverting `family_data={ child={ ... } }`** using `female=yes` (plus `real_father` where present), and **`dead_data={ government, liege, liege_title, domain }`** | `barony_coinage_rulers.json` covers only barony-coinage rulers (4,120 chars). The simulation needs **all** 867–1194 emperors, kings, dukes, bishops, popes, patriarchs, and intermediate counts/predecessors—including pruned dead holders and dead-ruler government/liege snapshots. |
| 2 | `data/title_sovereign_histories.json` | `landed_titles={ landed_titles={ ... } }` | For every `h_`/`e_`/`k_`/`d_`/`c_`/`b_`/`d_et_`/titular title (retaining full graph for liege chains while flagging canonical in-scope titles): `title_id`, `key`, `capital`, `de_jure_liege`, `de_facto_liege`, `holder`, `date`, `lessee`, `succession_result_type`, `title_history_names`, and ordered **`history` event list** handling **both** bare `date=char_id`/`date=no` and block `date={ type, holder }` entries while preserving **same-day duplicate keys** (e.g., `1065.6.8` `revoked` followed by `appointment`). Also derive historical `is_independent` intervals. | Builds the chronological event queue, determines exact creation/elevation/recodification dates, detects upward reuse on *Gubernat* creation, tracks pre-Tarraconian regime spans, and detects multi-generational kin streaks. |
| 3 | `data/province_institutions_867_1194.json` | `county_manager={ counties={ ... } }` joined with existing `data/barony_physical_and_event_context.json` (`provinces=`) | Per province (reused from `barony_physical_and_event_context.json`): `holding_type`, `buildings`, `special_building_type`, `great_building_type`, `duchy_capital_building`, `points_of_interest`, `holy_order_lease`, `saint_shrine`; per county (`county_manager`): `development`, `culture`, **`rite`** (resolved to `faith`), `county_control` | Drives **Mint Immobilization**, **Corporate Cathedral/Abbey**, **Urban Commune**, and **Economic/Resource** deposition—strictly tagged as an **1194.07.28 end-state snapshot** and time/era-gated in Stage 2 (see §2.2) to prevent retroactive anachronism. |
| 4 | `data/save_dynasties_and_houses.json` | `dynasties={ dynasties={ ... } dynasty_house={ ... } }`, `domiciles={ database={ ... } }` | `dynasty_id`, `house_id`, `parent_house`, `founder_id`, `found_date` (filtering `9999.1.1` historical sentinel), decoded `name`/`localized_name`, `prestige`, Administrative Family Estate `domiciles`, **and `ecclesiastical_domicile`** records (`owner_title`, cathedral/scriptorium/reliquary buildings) | Anchors Steppe/Rus' *tamga*/*znak* lineage trees, Byzantine/Tarraconian *oikos* kin-patronage tracking, Administrative Family Estates (reconciled against `dynastic_realignment_register.md`), and cathedral/archdiocese institutional complexes. |
| 5 | `data/save_ecclesiastical_context.json` | **Four top-level blocks:** `religion={ religions={ ... } holy_sites={ ... } }`, `faiths={ database={ ... } }`, `rites={ database={ ... } }`, `clerical_region_manager={ database={ ... } }` | `rite_id → faith_id → religion_id` lookup; per faith: `faith_type`, `religion`, `religious_head` (numeric title ID joined via `landed_titles`, filtering `4294967295` sentinel), `holy_sites` (numeric IDs resolved to barony keys via `religion.holy_sites`, plus `inventory.artifacts`), `tenet` list (active depth-3 / `status=core`, specifically `tenet_aniconism`), `doctrine` list; per clerical region: `d_et_*` archdiocese title key, suffragan county keys, and `rite` | Resolves every character/county `rite` to its faith/religion, identifies all **78 Metropolitan Archdioceses (`d_et_*`)**, Patriarchates, Heads of Faith, Holy Sites + enshrined relic IDs, and strict aniconism/iconoclasm guardrails (`tenet_aniconism`, `faith_type="iconoclast"`). |
| 6 | `data/save_cultures_metadata.json` | `culture_manager={ cultures={ ... } }` | Per culture ID: `name`/`culture_template`, `heritage`, `language`, `ethos`, `traditions`, `parents`, `creation_date`, **`culture_era_data` (exact `join=<year>` and `left=<year>` per era)**, and `culture_innovation` (`hereditary_rule`, `chronicle_writing`, `royal_prerogative`, `coinage`, `burhs`, `guilds`, `baliffs`, `heraldry`) | Maps every base, divergent, and hybrid culture to its **Civilizational Seal Sphere** and provides **exact per-culture era transition years** (`join`/`left`) directly from the save—no era guesswork needed. |
| 7 | `data/save_artifacts_867_1194.json` | `artifacts={ artifacts={ ... } }` joined with `religion.holy_sites[].inventory.artifacts` | Strictly vetted high-signal artifacts classified into 6 classes: `enshrined_holy_relic` (in-situ holy-site & faith-aligned saint relics), `imperial_seal_of_investiture` (`seal_of_investiture_court` & `paiza_artifact_template`), `historical_unique_standard_or_regalia` (`historical_unique_artifact` / non-prize crowns, croziers, thrones, *Derafsh Kaviani*), `campaign_legend_chronicle` (`chronicle`), `personal_pilgrimage_badge` (`pilgrim_badge_template`, personal seal only), and `legendary_hunt_trophy` (`illustrious`/`famed` heraldic beasts only). Captures exact chronological `history` (`created`, `enshrined`, `location`), `relic_religion`, `is_stolen`, and explicit `personal_seal_eligible` / `title_symbol_eligible` / `tincture_eligible` flags. | Injects save-grounded relics, imperial investiture seals, legend-shrine miracles (e.g., Grünningen & Chezier healing waters), pilgrimage tokens, and legendary hunt beasts at exact causal dates—while strictly excluding 0%-eligibility loot (armor, generic weapons, furniture, tournament trinkets, elixirs, feathers, ordinary books/covers, common pelts, captured warbanners, house banners, and plundered foreign relics). |

*Notes on Historical Reconstruction from Save Data:*
* **Government Type & Regime Transitions:** Historical government types are read directly from **`dead_data.government`** on `dead_unprunable` holders, **`history` event types** (`appointment_succession` / `appointment` explicitly mark Administrative governance—e.g., `d_upper_lorraine` enters `appointment_succession` on `1009.7.4`, prior to the 1053 Imperial Restoration), and living holders' current government/laws, falling back to realm liege history only when a tenure holder was pruned.
* **Historical Independence (`is_independent`):** Because `landed_titles.de_facto_liege` stores only the 1194 state, historical independence for a tenure interval $[t_0, t_1]$ is reconstructed by checking (1) `dead_data.liege == char_id` (self-liege at death), (2) whether any higher-tier de jure or realm liege title was actively held by a different character during $[t_0, t_1]$ without matching `dead_data.liege_title`, and (3) flagging ambiguous mid-life fealty transitions conservatively (treating a ruler who held no superior title at tenure start and whose `liege == char_id` or whose higher liege title was uncreated at $t_0$ as independent).
* **Sparse Barony Histories:** In `melted_save.ck3`, only **943 of 11,297** `b_*` titles carry a `history={}` block. For the remaining ~10,354 baronies, Stage 2 combines `barony_coinage_rulers.json`, parent-county tenure timelines, and the barony's current `holder`/`lessee`/`date` fields.
* **Scope Filtering:** `landed_titles` contains 3,839 `c_*` and 1,316 `d_*` entries (including dynamic, titular, wasteland, and archdiocese titles). Extraction retains all titles needed for liege-chain traversal while tagging the canonical output set (`6 h_*`, `47 e_*`, `213 k_*`, `970 d_*`, `3,476 c_*`, `11,297 b_*`, `78 d_et_*`, plus active Heads of Faith).

## 3. End-to-End 5-Stage Simulation & Generation Pipeline

### Stage 0: Save Reconciliation & Institutional Index (`scripts/symbol_stage0_ingest.py`)

* Joins the seven extracted save datasets (including vetted CK3 artifacts from `data/save_artifacts_867_1194.json`) with existing v2 naming outputs (`barony_resolutions_v2.json`, `county_resolutions_v2.json`, `duchy_resolutions_v2.json`, `kingdom_resolutions_v2.json`, `empire_resolutions_v2.json`), geography (`barony_geography.json`, `county_geography.json`), `saint_holding_imagery.json`, `sinosphere_hanzi_calques.json`, `tarraconian_procedure2_title_audit.md`, and `hre_de_jure_and_archdioceses_1059.md`.

* **Complete Tier & Ecclesiastical Ingestion:** Indexes not only the 5 landed tiers from `ck3_title_tree.json`, but also the **6 `h_*` Hegemonies**, **78 `d_et_*` Metropolitan Archdioceses** (linked via `clerical_region_manager` to their metropolitan capital county and `ecclesiastical_domicile`), and active **Heads of Faith** (`k_papal_state`, `k_orthodox`, etc.).

* **Procedure 2 `continuity_status` Propagation:** Because `continuity_status` (`Direct Transparency`, `Transitional Mediation (< 50y)`, `Semantic Rupture (>= 50y)`) is populated on `county_resolutions_v2.json` and occupied `barony_resolutions_v2.json`—but absent from `duchy_resolutions_v2.json`, `kingdom_resolutions_v2.json`, `empire_resolutions_v2.json`, and blank (`""`) on the 1,058 unoccupied baronies—Stage 0 resolves continuity deterministically:
  * `d_*`/`k_*`/`e_*`: read explicit audit status from `tarraconian_procedure2_title_audit.md` where present, else inherit from `capital_county`'s `continuity_status` (with `Track_*_Sino` routed through Procedure 1 verification).
  * Unoccupied `b_*` reserves (1,058 titles): inherit parent county's `continuity_status` and tag `is_provisional_reserve: true`.

* Tags every title with its **Origin Civilizational Sphere** (`origin_sphere`: Western/Tarraconian, Byzantine, Sinosphere, Islamic, Indic, Steppe/Rus', Japanese, African/Other) alongside its **Active Chancellery Status** (`is_in_roman_empire_1194`), **Procedure 1/2 Continuity Tier**, **Holding Type**, **Imperial Cradle Region** (`tarraconian_catalonia_aragon`, `septimania`, `upper_lower_lothringia`, or `none`), and **Institutional & Office-Character Flags** (`has_cathedral`, `has_ecclesiastical_domicile`, `has_mint_profile`, `is_commune`, `is_holy_site`, `is_capital_barony`, `is_frontier_limes`, `is_metropolis` [`development_1194 >= 35`], `is_imperial_pfalz_or_capital`, `is_naval_prefecture`, `is_university_or_juridical_seat`, `is_mining_seat`, `is_provisional_reserve`).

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

* Every Wave 0 entry records `attestation_year`, `source_class`, `artifact_type`, `medium`, `motif`, and `is_immutable_anchor`. All post-867 vanilla CK3 CoAs are **discarded**, and Western `commune_seal` artifacts only emerge organically during Stage 2 once a region reaches High Medieval urban/guild institutions (or post-989 Tarraconian *Veguerîe* chartering) and era-gated county development.

### Stage 2: Chronological Event-Driven Simulation & Local Visual Inquest (`scripts/symbol_stage2_simulate_history.py`)

Replaces static lookup tables with a deterministic state-machine simulation running chronologically from `867.01.01` to `1194.07.28`. Every physical artifact tracked by the simulation belongs to one of two durability classes:

* **Class I (Durable Institutional & Civic):** Territorial, ecclesiastical, or bureaucratic artifacts (`wave0_anchor`, `mint_die`, `cathedral_seal`, `abbey_seal`, `commune_seal`, `magistrat_bulla`, `byzantine_theme_seal`, `episcopal_molybdobulla`, `office_chop`, `charter_counterseal`). These persist across ruler changes and are eligible for confirmation (`confirmable_by_inquisitio: true`).

* **Class II (Regime-Bound Dynastic & Clan):** Ruler- or house-tied artifacts (`dynastic_banner`, `steppe_tamga`, `lanchana_mudra`) tagged `owner_class: dynastic` (`confirmable_by_inquisitio: false`). These are invalidated if the dynasty is deposed.

#### 2.1 Live World State

At any simulated date $t$, the engine maintains four mutable registries:

* **`active_personal_seals[char_id]`**: Every colorless personal seal, *molybdobulla*, *tamga*, *khātam*, *mudrā*, or *kamon* commissioned up to date $t$.

* **`local_visual_artifacts[title_key]`**: A live list of physical evidence present on the ground in `title_key` at date $t$. Each artifact records `artifact_id`, `artifact_type`, `durability_class` (`class_1_institutional` vs. `class_2_regime`), `motif`, `owner_class` (`territorial`, `ecclesiastical`, `bureaucratic`, `dynastic`), `source_char_id`, `created_year`, `immobilized` (`bool`), and `status` (`active` vs. `invalidated_deposed`).

* **`kin_tenure_log[title_key]`**: Tracks consecutive dynastic reigns by the same dynasty/house to detect 2–3 generation kin-patronage drift. Transient non-dynastic/lowborn tenures (< 2 years, e.g., brief populist revolts) do not create dynastic streaks; genuine dynastic replacement resets the log.

* **`adopted_title_symbols[title_key]`**: Official codified symbols (both non-Tarraconian and Tarraconian) already in force at date $t$, plus any subsequent `recodification_events`.

#### 2.2 Time-Sorted Event Queue & Guards

Events from `title_sovereign_histories.json`, `barony_coinage_rulers.json`, `save_characters_867_1194.json`, and `province_institutions_867_1194.json` are merged into a single ascending timeline sorted deterministically by `(date, event_priority, title_key, history_sequence_index)`:

1. **`SEED_WAVE_0 (t < 867)`**: Seeds `local_visual_artifacts` with strictly vetted Wave 0 anchors (`class_1_institutional`, `immobilized: true`).

2. **`TENURE_START (t, char_id, title_key, event_type)`**: Handles **personal seal commissioning** and **ruler-driven artifact deposition**:

   * **Personal Seal Eligibility Gate (Sphere × Exact `culture_era_data` × Rank × Holder Guards):**

     * *Holder Sanity Guards:* Requires `age_at_t >= 14` (or an active regency chartering act for a child monarch of King+ tier), `tenure_duration >= 1 year` (prevents 1-month usurpers or same-day revocations from minting seals), and handles lowborn/non-dynastic holders (`dynasty_house=None`, e.g., mayors, bishops) cleanly as office-only sealers without dynasty/house propagation.

     * *Byzantine & Administrative Tarraconia:* Emperors, kings, *Gubernators*, *Magistrators*, bishops/patriarchs, and officeholding house heads (867–1194), detected directly via `dead_data.government == "administrative_government"`, `appointment`/`appointment_succession` history events, or imperial administrative liege.

     * *Western European Feudal / Ecclesiastical:* Base tier (867+): emperors, kings, archbishops/bishops, imperial abbots. **Vassal Dukes & Counts Palatine** unlock once the ruler's culture has reached `culture_era_early_medieval` (using the **exact `join` year** in `culture_manager.culture_era_data`) **or** the vassal duchy has been held hereditarily by the same dynasty for $\ge 2$ generations. **Vassal Counts, Viscounts, & Chartering Barons** unlock once the culture reaches `culture_era_high_medieval` (exact `join` year in `culture_era_data`) **or** post-989 Tarraconian *Veguerîe / Magistrat* governance.

     * *Sovereign Independence Override (867–1194):* Any **independent ruler** (`is_independent: true` at tenure date $t$) of Duke or Count tier (including autonomous Italian/Mediterranean duchies, republics, and independent frontier counts) in a seal-bearing or Western/Mediterranean sphere qualifies for a personal seal across the entire 867–1194 span, bypassing the vassal tier-era floor. Independent tribal chiefs in non-seal spheres still follow their local tradition (war-banner or *tamga*).

     * *Steppe / Early Rus':* Khans, begs, clan heads, and Rus' princes (*knyazya*) → personal *tamga*/*znak* (inheriting `dynasty_id`'s base glyph + deterministic branch stroke ordered by `(birth_date, char_id)` so twin/missing-date siblings never collide).

     * *Islamic / Indic / Sinosphere:* Caliphs/emirs/*qādīs* → aniconic *khātam*/*rank*; Indic kings/*samantas* → dynastic *lāñchana*; Sinosphere regular magistrates use **office seals** (only sovereigns/princes and Heian Japanese *kamon* houses receive personal/house devices).

   * **Personal Seal Motif Priority Stack:** (1) Kin/predecessor continuity (*tamga* branch stroke or Byzantine/Tarraconian family patron saint / antique gem — broken intentionally by `bastard_founder`), (2) Christian baptismal name-saint, concrete `nickname` canting, and vetted personal-seal CK3 artifacts owned at date $t$ (`personal_pilgrimage_badge` → `escallop`/`cross_jerusalem`/`pilgrim_scrip`, `illustrious`/`famed` `legendary_hunt_trophy` → heraldic beast), (3) Finalized **Personal Seal Trait Matrix** (below), (4) Faith aniconism/iconoclasm guardrails (`tenet_aniconism`, `faith_type="iconoclast"`).

   * **Finalized Personal Seal Trait Matrix (281 save traits vetted):**
     * *Populist & Peasant Leaders* (`populist_leader`, `peasant_leader`): non-aristocratic civic/agrarian emblems (`wheatsheaf_garb`, `oak_branch`, `cross`); never noble crowns/lions/eagles; non-dynastic (does not advance `kin_tenure_log`).
     * *Imperial, Juridical & Administrative Office* (`augustus`, `born_in_the_purple`, `governor`, `administrator`, `architect`, `overseer`, `just`, `administrative_court_1/2`, `education_stewardship_4/5`, `lifestyle_surveyor`): `architect` → `castrum`/`roman_gate`/`column_roman`; `governor`/`administrator`/`just`/`surveyor` → bureaucratic cruciform monogram, `column_roman`, `wheel_spoked`, `wheatsheaf_garb`, `sword_crossed`; `augustus`/`born_in_the_purple` → imperial monogram / `alerion` / `crown_imperial`.
     * *Diplomacy & Courtly* (`diplomat`, `august`, `family_first`, `herald`, `diplomatic_court_1/2`, `education_diplomacy_4/5`, `generous`, `paragon`, `extolled`, `legend`): `fleur_de_lis`, `rose_seeded`, `oak_branch`, `sun_radiant`, `star_six_pointed`, or formal monogram.
     * *Ecclesiastical & Sacred* (`saint`, `consecrated_blood`, `faith_warrior`, `order_member`, `theologian`, `cleric`, `devoted`, `celibate`, `lifestyle_seasoned_pastor`, `pilgrim`, `hajjaj`, `sayyid`, `zealous`, `humble`): `cross`, `cross_patriarchal`, `crozier`, `chalice`, `escallop`, `pilgrim_scrip` (or aniconic calligraphic honorific for Islamic/`sayyid`/`hajjaj`).
     * *Martial, Hunting, Equestrian & Special* (`conqueror`, `brave`, `gallant`, `strategist`, `holy_warrior`, `unyielding_defender`, `aggressive_attacker`, `military_engineer`, `reaver`, `organizer`, `berserker`, `warlike_court_1/2`, `education_martial_4/5`, `lifestyle_blademaster`, `tourney_participant`, `lifestyle_hunter`, `viking`, `varangian`, `charioteer_*`): `lifestyle_hunter` → `stag_attired`/`stag_attire`/`falcon_perched`; `viking`/`varangian` → `ship`/`battleaxe`; Byzantine `charioteer_*` → `horse_courant`/hippodrome monogram; martial/conqueror → `sword_crossed`, `spear`, `battleaxe`, `lion_rampant`, `alerion`, `dragon`, `castrum`.
     * *Learning, Scholarly & Botanical* (`confucian_education`, `lifestyle_scholar`, `erudite`, `scholarly_court_1/2`, `education_learning_4/5`, `lifestyle_gardener`, `lifestyle_herbalist`, `lifestyle_poet`, `lifestyle_physician`): `confucian_education` → Sinosphere scholarly seal script; `scholar`/`erudite` → `star_six_pointed`/`sun_radiant`/scholarly monogram; `gardener`/`herbalist`/`poet` → `rose_seeded`, `oak_branch`, `grape_cluster`, `fleur_de_lis`.
     * *Intrigue & Secretive* (`schemer`, `intrigue_court_1/2`, `education_intrigue_4/5`): **understated *secretum* counterseals** (`crescent_moon`, `wolf_statant`, `falcon_perched`, antique gem/cryptic monogram). Stigmatized/criminal traits (`torturer`, `murderer`, `deceitful`, `witch`, `adulterer`, `cannibal`) are **0% literal** and excluded.
     * *Lineage Break* (`bastard_founder`): explicitly breaks from parent-house seal continuity to commission a fresh personal motif or new *tamga* branch stroke.
     * *Always Excluded (0%):* medical/physical ailments (`infirm`, `fragile_bones`, `leper`, `smallpox`, `cancer`, `maimed`, `scarred`, etc.) and negative sins/weaknesses (`craven`, `lazy`, `gluttonous`, `drunkard`, `fickle`, `profligate`, `arbitrary`, `callous`, `sadistic`, `greedy`, `paranoid`).

   * **Anti-Retroactive-Leakage Guard (1194 Snapshot Gating):** Because `province_institutions_867_1194.json` captures 1194 buildings and development rather than construction dates, Stage 2 **never** applies raw 1194 development or High Medieval buildings at early dates $t$:
     * Estimate historical county development at year $t$ via a monotonic regional interpolation curve $\hat{D}(c, t) = D_{\text{base}}(\text{region}, 867) + \left(D_{1194}(c) - D_{\text{base}}\right) \cdot \left(\frac{t - 867}{1194 - 867}\right)^{1.35}$ (clamped to $[1, D_{1194}(c)]$).
     * Gate tradeport/guild/commune/mine/cathedral triggers by **both** $\hat{D}(c, t)$ thresholds **and** the local culture's exact `culture_era_data` `join` year (and, for barony holdings, require $t \ge Y_{\text{founding}}$ from `barony_coinage_rulers.json`).
     * Only Wave 0 anchors and historically pre-867 special buildings (e.g., Hagia Sophia, Aachen Palatine Chapel, Cologne Cathedral, Dome of the Rock) are active at $t = 867$.

   * **Ruler-Driven & Save-Artifact Deposition:** Deposits an active `mint_die` (if era-gated `has_mint_profile` holds and no immobilized die exists), a `charter_counterseal` (on newly founded holdings lacking a corporate seal), vetted CK3 save artifacts at their exact `created_year` / `enshrined_date` (Class I `enshrined_holy_relic` strictly in-situ & faith-aligned, `imperial_seal_of_investiture`, `campaign_legend_chronicle` miracle shrine motifs such as Grünningen/Chezier healing waters, native-realm `historical_unique_standard_or_regalia` such as *Derafsh Kaviani*, and Tier 5 `hunt_site_fallback_eligible` trophies for unanchored forest/castle holdings), or Class II regime-bound devices (`dynastic_banner`, `lanchana_mudra`, `steppe_tamga`). Plundered foreign relics (`is_stolen: true` or mismatched `relic_religion_type`) are never deposited on a conqueror's title.

3. **`PRE_TARRACONIAN_SEAL_GRANT (t, title_key, realm_culture, trigger_type)`**: Handles **Class I institutional/territorial seal creation** (detailed in §2.3) whenever a title without a Wave 0 seal is erected, elevated, chartered, or crosses an era-gated urban/institutional threshold under any culture with an active seal tradition.

4. **`IMMOBILIZATION_CHECK (t)`**: Whenever a `mint_die`, `cathedral_seal`, or `commune_seal` persists uninterrupted for $\ge 40$ years, `immobilized` flips to `true`, making it resistant to subsequent regime changes.

5. **`CONQUEST_OR_DEPOSITION (t, title_key, old_holder, new_holder)`**: Marks `class_2_regime` (`owner_class == 'dynastic'`) artifacts of the deposed house as `status: invalidated_deposed`, while leaving all `class_1_institutional` and `immobilized` artifacts `active`.

6. **`TARRACONIAN_ADOPTION_TRIGGER (t, title_key, petitioner_id, trigger_type)`**: Fires upon Roman annexation, *Gubernat*/*Regenat* creation, holding chartering, or imperial recodification—invoking the **Local Visual Inquest (§2.4)**.

   * **Multi-Trigger & Re-Codification Policy:** The **first** Tarraconian/Roman adoption trigger runs the full *Inquisitio* and fixes the title's canonical **motif** and initial `adoption_year`. Subsequent institutional milestones (e.g., 1053 Imperial Restoration, 1059 chancellery recodification, or reconquest after a brief populist revolt as occurred to `d_upper_lorraine` in 1172–1175) **do not erase** an already-confirmed Class I motif; instead, they append a **`recodification_event`** that upgrades the physical **medium / rim / era grammar** (e.g., Early Feudal banner → *Notitia* command shield) while preserving visual continuity.

* **Barony & Unoccupied Reserve Timeline Handling:**
  * Occupied baronies lacking a `history={}` block (~92% of `b_*`) project tenure and chartering triggers from `barony_coinage_rulers.json` (`coinage_year`, `coinage_ruler_id`), parent-county Roman entry dates, and current `holder`/`lessee`/`date`.
  * The **1,058 unoccupied barony reserves** (`is_provisional_reserve: true`) do not generate fake historical holders or forged personal seals; they receive a clearly tagged **`provisional_reserve`** civic/frontier reserve emblem (or Procedure 1 Sinosphere tall rectangular *Zhūjì* `朱記`) derived strictly from local geography, parent county tincture cohort, and frontier status, with `inquest_dossier.trigger_type = "provisional_unoccupied_reserve"`.

#### 2.3 Pre-Tarraconian Institutional Seal Generation (867–1194)

Even for titles that lacked a Wave 0 seal in 867, `PRE_TARRACONIAN_SEAL_GRANT` creates durable Class I seals organically during 867–1194 whenever a seal-bearing culture organizes or charters a title prior to Tarraconian annexation (or outside the Empire in 1194):

* **Byzantine / Eastern Roman Sphere (867–1194):** Newly erected Themes, *katepanates*, recaptured cities, and new bishoprics immediately receive a `byzantine_theme_seal` or `episcopal_molybdobulla` (cruciform monogram, cross, Theotokos, or local/founder patron saint + Greek jurisdictional inscription), marked `class_1_institutional`.

* **Lothringian / Early Tarraconian & Western European Seal & Cradle Charter Traditions (Exact `culture_era_data` Gated):**

  * *Early Medieval / Pre-Restoration Phase:* Newly erected bishoprics, imperial abbeys, and early Tarraconian *Veguerîes* / princely seats generate `cathedral_seal`, `abbey_seal`, or `magistrat_bulla` artifacts (derived from the founding ruler/bishop's colorless personal seal, patron saint, or local geography).

  * *Imperial Cradle Charter Traditions (989–1059 — v2.1):* Because post-867 vanilla CoAs were rightly purged in Stage 1, Stage 2 models the organic emergence of constitutional homeland patterns tied to verifiable 989–1059 consolidation in Tarraconian Catalonia/Aragon, Septimania, and Upper/Lower Lothringia—depositing Class I territorial charter traditions (`pales` *Senyera* institutional pales and maritime `pales_undy` across the Tarraconian littoral, Metz civic `per_pale Argent and Sable`, and Lothringian `bend` administrative cohorts) strictly from territorial/civic acts without leaking personal house tinctures.

  * *High Medieval / Developed Urban Phase (`culture_era_high_medieval` joined and era-gated $\hat{D}(c, t) \ge 15$ with urban/guild buildings):* Newly chartered cities, counties, and urban communes generate durable `commune_seal` or `magistrat_bulla` artifacts even outside or prior to imperial annexation.

* **Procedure 1 Sinosphere (Tang, Song, Liao, Jin, Goryeo, Đại Việt, Heian Japan, 867–1194):** Newly organized circuits (*Lù*), prefectures (*Zhōu*/*Fǔ*), counties (*Xiàn*), and frontier garrisons receive rank-differentiated bronze vermilion `office_chop` seals (*Bǎo*, scaled *Yìn*, or rectangular *Zhūjì*), marked `class_1_institutional`.

* **Byzantine-Influenced Orthodox Realms (Kievan Rus', Bulgaria, Serbia — Upon Christianization & Feudalization):** Princely seats and metropolises generate hanging lead seals (*vislye pechati*) pairing a patron saint with a princely *znak* or title legend (episcopal seals are Class I durable; princely *znak* seals remain Class II regime-bound unless immobilized).

When Tarraconia later annexes a province that acquired a Class I pre-Tarraconian seal during 867–1194, that seal is already present in `local_visual_artifacts[title_key]` with its authentic `created_year < annexation_year` for the *Inquisitio* to confirm and recast.

#### 2.4 Simulated Local Visual Inquest (*Inquisitio Sigillorum*)

When triggered at exact date $t$ for `title_key`, the Inquest evaluates the live state of `local_visual_artifacts[title_key]`:

1. **Evidence Audit & Purge**: Inspects all artifacts on the ground at date $t$, explicitly logs and rejects any `invalidated_deposed` Class II dynastic badges (and `invalidated_confessional_rupture` opposing-faith dies), and ranks surviving active evidence by institutional authority (confirmation threshold: **`score >= 55`**; deterministic tie-breaker: `(score DESC, created_year ASC, artifact_id ASC)`):

   * *Tier 1 (Score 100):* Wave 0 pre-867 attested anchor.

   * *Tier 2 (Score 85–90):* Immobilized `mint_die`, corporate `cathedral_seal`, `abbey_seal`, `commune_seal`, or 989–1059 homeland `cradle_charter`.

   * *Tier 3 (Score 80):* Durable bureaucratic office seal (`byzantine_theme_seal`, `episcopal_molybdobulla`, or Procedure 1 `office_chop`).

   * *Tier 4 (Score 75):* **Upward Reuse** (when `title_key` is a newly created *Gubernat*/*Regenat* whose founder already holds its capital `c_*` with an adopted symbol, or a dominant metropolis / elevated Archdiocese) or **Downward *Caput Comitatus* Reuse** (capital barony inheriting its county's device).

   * *Tier 5 (Score 55–65):* Multi-generational `kin_patronage_drift` streak ($\ge 2$ consecutive dynastic tenures sharing a family patron saint/gem motif), `charter_counterseal`, or `office_regalia` tool.

2. **Archdioceses (`d_et_*`) & Heads of Faith:** Resolve via ecclesiastical precedence—checking (1) Wave 0 apostolic patronage (`c_roma`/`k_papal_state`, Antioch, Alexandria, Jerusalem, `k_orthodox`), (2) `ecclesiastical_domicile` cathedral/reliquary buildings and `saint_holding_imagery.json` at the metropolitan seat county (`c_*`), and (3) the metropolitan seat's episcopal/cathedral seal—rendered strictly as a `vesica_seal` (or `byzantine_molybdobulla` for Eastern Orthodox sees).

3. **Petitioner Proposal, Expanded Lexicon & Composite Two-Motif Emblems (If No Artifact Scores $\ge 55$)**: `petitioner_id` proposes a motif drawn from:

   * **Canting Toponym (Procedures 1 & 2):** Transparent native Tarraconian or Procedure 2 Tier 1/2 calque morphemes (strictly skipped for Tier 3 Semantic Rupture titles).

   * **Expanded Domain-Specific Charge Lexicon (v2.1):** Dilutes stock-charge concentration (`castrum`, `cross`, `column_roman`, `bell`, `roman_gate`) with ~20 high-contrast civic, juridical, infrastructure, and regional fauna glyphs:
     * *Civic, Legal & Ecclesiastical:* `scales_justice` (*Waage*), `keys_crossed` vs. `key_single`, `codex_open` (university/juridical seats), `mitre_episcopal`, `agnus_dei`.
     * *Infrastructure & Economy:* `aqueduct_roman`, `bridge_towered`, `galley_oared` (Mediterranean, distinct from northern `ship`/cog), `pick_and_hammer` (mining), `salt_pan`, `olive_branch`, `pomegranate`, `amphora`.
     * *Regional Fauna:* `boar_passant`, `bull_passant`, `ram_statant`, `swan_naiant`, `raven_close`, `lions_affronted`.

   * **Two-Motif Composite Emblems (`charge` + `secondary_charge` — v2.1):** Combines a local topographic/infrastructure base or ordinary motif (`waves`, `mount_trimount`, `bridge_towered`, `aqueduct_roman`) with a distinctive institutional, patron-saint, or civic chief/central charge (`galley_oared`, `roman_gate`, `keys_crossed`, `star_six_pointed`, `cross_patriarchal`, `scales_justice`) so candidates can read both the setting and the seat's civic identity simultaneously.

   * **Ecclesiastical Shrine / Geography / Economy:** `saint_holding_imagery.json`, `barony_geography.json`, `county_geography.json`, and `province_institutions_867_1194.json`, weighted deterministically by the petitioner's `archetype` and seeded by `sha256(title_key)`.

4. **Inquest Dossier Logging**: Writes the winning motif (and optional `secondary_charge`), `adoption_year = t`, any later `recodification_events`, and a structured `inquest_dossier` (`artifacts_examined`, `artifacts_rejected`, `winning_evidence`, `petitioner_id`, `trigger_type`). Exterior 1194+ titles bypass the Tarraconian Inquest and resolve from their latest Stage 2 non-Tarraconian state (marked provisional).

* Outputs: `data/character_personal_seals.json`, `data/local_visual_artifacts_log.json`, and `data/symbol_stage2_simulated.json`.

### Stage 3: Institutional Tincture, Era Grammar, Blazoning & Rank-Medium Assignment (`scripts/symbol_stage3_tinctures_and_media.py`)

Assigns **tinctures** (never from house colors), **field divisions**, **physical media**, **provincial cohort grammar**, **office prestige & holding signifiers**, **circumferential legends**, **Tarraconian & English blazons**, and **sphere-specific SVG payloads**:

1. **Territorial & Institutional Tincture Sources (Western / Imperial Colored Media — Priority Order):**

   * Attested Wave 0, 989–1059 homeland cradle charter, or confirmed pre-conquest color (e.g., Venetian azure/gold, Catalan/Tarraconian *Or*/*Gules*, Metz *Argent*/*Sable*, Byzantine porphyry/gold).

   * Explicit canting color morpheme from a transparent v2 name (`Wîtz-` → *argent*, `Rôt-` → *gules*, `Golt-` → *or*, `Swartz-` → *sable*, `Grûn-` → *vert*, `Blâ-` → *azure*).

   * Ecclesiastical liturgical palette for church holdings and archdioceses (*argent/azure*, *gules/or*, *purpure/or*).

   * **True *Notitia Dignitatum* Provincial Hierarchy & Cohort Grammar (v2.1):** Rather than fragile field-only copying that gets overwritten during global disambiguation, administrative provinces encode **structural family resemblance**:
     * *Gubernat* (`notitia_scutum`): Inherits a *Notitia*-authentic **rim pattern** (`palatine_radiant`, `crenellated_limes`, `wavy_maritime`, `pearl_ecclesiastical`, `double_imperial_fillet`) and **central boss (*umbo*) tincture** keyed to its parent *Regenat* (`k_*`) or *Imperi* (`e_*`).
     * *Magistrat* (`magistrat_bulla`): Carries a protected **inner cohort collar / chief fillet** (`cohort_grammar.collar_tinctures`) derived from its parent *Gubernat* (`d_*`), preserved across Stage 4 disambiguation while keeping the central field and charge(s) 100% unique to the county.

   * Geographic/biome palette fallback (maritime *azure/argent*, alpine *argent/vert*, steppe/desert *or/gules*, forest *vert/or*).

   * Strict **Rule of Tincture** contrast enforcement (metal on color or color on metal, including `secondary_tincture != charge_tincture` and `secondary_charge_tincture` contrast) on all colored Western/Imperial shields and banners.

2. **Imperial Chancellery Media Recodification vs. Exterior Non-Western Palettes:**

   * **Annexed Non-Sinosphere Roman Imperial Offices (`is_in_roman_empire_1194 == true` — v2.1):** All **2,512 annexed Indic, Islamic, Steppe/Rus', and Byzantine Secular offices** inside the Administrative Roman Empire recodify their **outer physical medium** onto canonical Roman rank silhouettes (*Gonfanon*, *Notitia Scutum*, *Magistrat Bulla*, *Civic Badge*) so any Tarraconian candidate immediately recognizes the rank of the appointment—while preserving the confirmed local motif (*tamga*/*znak* glyph, Indic *chakra*/lotus/conch, aniconic geometric star/knot, or Greek cruciform monogram; strictly preserving `tenet_aniconism` and non-Christian confessional guards) **inside** the Roman frame alongside a `provincial_sub_rim` (`lotus_fillet`, `kufic_fillet`, `steppe_fillet`, `byzantine_pearl_rim`) recording its civilizational heritage.
   * **Procedure 1 Sinosphere Chops (Both Imperial & Exterior):** Cinnabar vermilion ink (`vermilion`) on ivory parchment (`argent`) for *Bǎo*, *Yìn*, and *Zhūjì* impressions—codified directly as an official Imperial Chancellery script protocol after the 1154 Hegemony.
   * **Eastern Orthodox Ecclesiastical Sees & Exterior Non-Roman Spheres (`is_in_roman_empire_1194 == false`):** Retain native civilizational silhouettes and monochrome/traditional palettes: antique lead (`lead`/`lead_dark`) *molybdobulla* for Eastern sees and unannexed Byzantine themes; burnished brass/emerald/lapis aniconic *khātam* medallions for exterior Islamic realms; felt/horsehair *tamga* standards for exterior Steppe realms; copperplate/gold *lāñchana* seals for exterior Indic realms; and sumi-ink/gold circular *kamon* for Heian Japan.

3. **Era Visual Grammar, Ordinaries & Multi-Charge Layouts (867–1194):**

   * *Carolingian & Lothringian Cradle (867–988):* Solid or simple bipartite fields (`solid`, `per_pale`, `per_fess`), crosses, monograms, saintly attributes, and raw beasts (**pre-heraldic**; `bordure`, `chief`, `bend`, `fess`, `chevron`, `quarterly`, and `chequy` are **prohibited**).

   * *Tarraconian Ethnogenesis & Pre-Restoration (989–1052):* Proto-heraldic transition. Institutionalizes county-level civic/notarial *bullae* (*Veguerîe / Magistrat*), unlocks homeland `pales` and maritime `pales_undy` charter patterns in the Tarraconian cradle, introduces Roman architectural and Mediterranean maritime motifs (gates, aqueducts, columns, oared galleys, anchors), and shifts seal legends and canting to Tarraconian.

   * *Imperial Restoration & High Medieval Hegemony (1053–1194):* Revives late-Roman *Notitia* rimmed command shields upon the 1053 Restoration; unlocks the **full High Medieval ordinary & partition repertoire** (`fess`, `bend`, `per_bend`, `chevron`, `bordure`, `chief`, `quarterly`, `barry`, `chequy`, `saltire`, `per_saltire`, `cross`) once a culture reaches `culture_era_high_medieval` / `innovation_heraldry`; activates diverse **multi-charge & composite layouts** (`flanked`, `two_and_one`, `above_below`, `in_chief` over an ordinary, `in_base` + chief charge) to break single-centered-charge monotony; integrates Byzantine porphyry/gold after the 1103 Eastern Reunion; and codifies the Sinosphere seal-script hierarchy after the 1154 Hegemony.

4. **Rank-Differentiated Physical Media & Office-Character Signifiers (v2.1):**

   * **Western / Imperial Rank Frames:** Hegemony/Empire → Imperial *Vexillum*; Kingdom → Three-Tailed *Gonfanon* (*Amtsvanen*); Duchy → *Notitia* Command Shield (*Gubernats-Heerschilt*); County → Circular Chancellery *Bulla* / Municipal Seal; Archdiocese/Patriarchate (`d_et_*`, `k_papal_state`, `k_orthodox`) → Pointed *Vesica Piscis* (or Byzantine lead *molybdobulla* for Eastern sees); Barony → Civic Holding Badge (*Herren-Wâpen*).

   * **Office Prestige, Special Jurisdiction & Holding-Class Signifiers (`office_signifiers` — v2.1):**
     * *Seal Wax / Bullion Grade (Counties & Capitals):* Gold *chrysobull* (`gold_bulla`) for Imperial Capitals, Apostolic Capitals, and Metropolises (`development_1194 >= 35`); vermilion chancellery wax (`red_wax_bulla`) for regular *Magistrate*; antique lead (`lead_bulla`) for military frontier/maritime prefectures.
     * *External & Rim Signifiers:* Turreted **mural crown** (`mural_crown`) atop metropolises and free chartered communes; **crossed lances/spurs** (`limes_lances`) behind *Mark-Gubernate* and frontier march shields (`is_frontier_limes`); **fouled anchor / crossed oars** (`naval_anchors`) behind coastal naval prefectures (`is_naval_prefecture`); explicit Tarraconian office rank titles in `legend` (`MAGISTRAT`, `MARK-GVBERNAT`, `SEE-MAGISTRAT`, `ERTZ-STÛL`, `KEISER-PFALTZ`).
     * *Barony Holding-Class Badge Silhouettes:* Differentiate `civic_badge` silhouettes across the 11,297 baronies by holding type—**crenellated shield** (`castle_crenellated`) for castles, **pointed arch / ogival targe** (`church_pointed`) for church baronies, **stepped civic escutcheon** (`city_stepped`) for cities, and **unsealed parchment cartouche** (`reserve_parchment`) for the 1,058 unoccupied provisional reserves.

   * **Procedure 1 Sinosphere (Tang–Song–Liao–Jin Rank Hierarchy):**

     * Hegemony/Empire (*Keiserrîch*): Large monumental square ***Bǎo*** **(`寶`)**, heavy/double imperial border, dense *Jiǔdié zhuàn* (nine-fold seal script).

     * Kingdom (*Regenat*) & Duchy (*Gubernat*): Large-to-medium square ***Yìn*** **(`印`)**, scaled border weight and fold density.

     * County (*Magistrat*): Standard square prefectural/county ***Yìn*** **(`印`)**, clean single border, simpler seal script.

     * Barony / Frontier Garrison / Unoccupied Reserve: **Tall rectangular *Zhūjì* (`朱記`)**, thinner border, looser seal script.

5. **Canonical Text & Layout Generation:** Deterministically emits `blazon_tarr`, `blazon_en`, `legend` (Latin/Greek/Tarraconian circumferential seal text or Sinosphere Hanzi characters), `medium_label`, `adoption_year_display`, `cohort_grammar`, `office_signifiers`, `blazon.charge_layout` (`center`, `in_chief`, `in_base`, `above_below`, `two_and_one`, `flanked`, `composite_chief_base`), and `sphere_payload` so the browser renderer requires zero runtime heuristics.

### Stage 4: Global Within-Tier Uniqueness, Spatial Disambiguation & Provenance Export (`scripts/symbol_stage4_disambiguation.py`)

* **100% Global Within-Tier Uniqueness + 5-Tier Adjacency Coverage:** Enforces **100% global uniqueness within each of the 7 upper tiers** (`hegemony`, `head_of_faith`, `empire`, `kingdom`, `archdiocese`, `duchy`, `county`) and across all `sinosphere_zhuji` baronies, plus zero collisions across **all five adjacency graphs** in `data/ck3_adjacencies.json` (`empires`, `kingdoms`, `duchies`, `counties`, `baronies`) and sibling baronies inside the same county from `data/ck3_title_tree.json` (excluding intentional medium-differentiated upward/downward pairs).

* **Sphere-Specific Collision Keys:**
  * *Western / Imperial colored media:* `(field, pattern, secondary_tincture, charge, charge_tincture, secondary_charge, secondary_charge_tincture, charge_count, charge_layout)` (plus `holding_silhouette` at barony tier).
  * *Procedure 1 Sinosphere chops:* `(seal_rank, hanzi_text)` (every chop carries a globally unique county/barony-prefixed Hanzi legend; zero generic `鎮朱記` fallbacks).
  * *Exterior Steppe/Rus', Byzantine, Islamic, Indic, Japanese:* sphere-specific motif + glyph/monogram/legend tuple (e.g., `(tamga_base, branch_strokes, field)`).

* **Cohort-Preserving, Era-Grammar-Safe Iterative Disambiguation:** Wave 0 immutable anchors are pinned first, and **provincial `cohort_grammar` attributes** (*Gubernat* `rim_pattern`/`umbo_tincture` and *Magistrat* inner `cohort_mark` collars) are **locked against overwrite** so global disambiguation never destroys provincial family resemblance. Collisions are resolved iteratively using **era-legal territorial cadency**:
  1. Tincture inversion / counterchanging on the central field/charge (all eras);
  2. Era-legal field division (`per_pale`, `per_fess`, and cradle `pales`/`pales_undy` for pre-heraldic titles; `bordure`, `chief`, `bend`, `per_bend`, `fess`, `chevron`, `barry`, `chequy`, `saltire`, `per_saltire`, `quarterly` **only** once the title's culture/adoption date has unlocked `culture_era_high_medieval` / `innovation_heraldry`);
  3. Adding a deterministic local `secondary_charge` (two-motif composite emblem), adjusting `charge_count` (1 → 2 or 3 with valid `charge_layout`), or swapping to a secondary domain-specific local charge (guaranteed finite convergence).

* **Canonical Export & Web Bundle Split:**
  * Stage 4 writes the canonical master artifact `data/title_symbols_v2.json`.
  * `scripts/build_webapp.py` remains the sole writer to `docs/data/`, packaging a **performance-split web bundle** so GitHub Pages startup stays fast (avoiding a 40 MB upfront JSON fetch alongside the 32 MB GeoJSON layers):
    * `docs/data/title_symbols_v2_upper.json`: compact upfront bundle for all `h_*`, `e_*`, `k_*`, `d_*`, `c_*`, `d_et_*`, and Heads of Faith (`4,801` titles).
    * `docs/data/symbols_baronies/<empire_key>.json` + `_index.json`: `47` lazy-loaded per-empire barony symbol shards fetched on demand when zooming to barony tier or opening a barony drawer.

## 4. Target Data Schemas

### `data/character_personal_seals.json` (Stage 2 Output)

```json
{
  "char_id": 83947316,
  "name": "Amalrich",
  "nickname": "the Lucky",
  "birth_year": 997,
  "death_year": 1063,
  "dynasty_id": 1582,
  "house_id": 33566549,
  "house_name": "Kestenholz-Zant-Arnolt",
  "seal_adopted_year": 1026,
  "sphere": "tarraconian_administrative",
  "format": "sigillum_wax_lead",
  "is_colorless": true,
  "motif": {
    "type": "monogram_cruciform",
    "secondary_charge": "alerion",
    "patron_saint": "Saint Stephen & Saint Arnual",
    "source_signal": "kin_patronage_drift + administrative_office"
  },
  "transmission_channels": ["mint_immobilization", "charter_counterseal"]
}
```

### `data/title_symbols_v2.json` (Stage 4 Master Output — with v2.1 Cohort & Office-Signifier Extensions)

```json
{
  "d_upper_lorraine": {
    "tier": "duchy",
    "sphere": "tarraconian_administrative",
    "origin_sphere": "western_tarraconian",
    "medium": "notitia_scutum",
    "medium_label": "Gubernats-Heerschilt (Notitia Shield)",
    "adoption_year": 872,
    "adoption_year_display": "872 AD (Recodified 1059 AD)",
    "era": "Carolingian & Lothringian Cradle (867–988)",
    "recodification_events": [
      {"year": 1009, "trigger": "administrative_appointment_transition", "medium_after": "magistrat_bulla"},
      {"year": 1059, "trigger": "imperial_restoration_recodification", "petitioner_id": 83947316, "medium_after": "notitia_scutum"}
    ],
    "is_provisional_reserve": false,
    "cohort_grammar": {
      "parent_regenat": "k_lotharingia",
      "rim_pattern": "palatine_radiant",
      "umbo_tincture": "or",
      "collar_tinctures": null,
      "provincial_sub_rim": null
    },
    "office_signifiers": {
      "seal_material": null,
      "external_ornaments": [],
      "rank_prefix": "GVBERNAT",
      "holding_silhouette": null
    },
    "inquest_dossier": {
      "inquest_year": 1059,
      "trigger_type": "imperial_restoration_recodification",
      "petitioner_id": 83947316,
      "artifacts_examined": [
        {"artifact_id": "art_c_metz_mint_864", "artifact_type": "mint_die", "durability_class": "class_1_institutional", "source_title": "c_metz", "created_year": 864, "immobilized": true, "status": "active"}
      ],
      "artifacts_rejected": [],
      "winning_evidence": "upward_reuse_capital_mint (c_metz)"
    },
    "provenance": {
      "resolution_path": "upward_reuse_officer_elevation",
      "source_title": "c_metz",
      "source_character_id": 11646,
      "recodification_character_id": 83947316,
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
      "secondary_charge": null,
      "secondary_charge_tincture": null,
      "charge_count": 0,
      "charge_layout": "center"
    },
    "blazon_tarr": "Gespalt van Silber und Swartz",
    "blazon_en": "Per pale Argent and Sable",
    "legend": "+ S. GVBERNATVS • OBER-LÔTHRINGEN •",
    "sphere_payload": null,
    "rationale": {
      "adoption": "Originated in 872 AD when Count Adalhard of Metz (ID 11646) erected the Duchy of Upper Lorraine from Metz; entered administrative appointment in 1009 AD and was recodified in 1059 AD under Gubernator Amalrich 'the Lucky' (ID 83947316) onto the Notitia command shield.",
      "imagery": "Retains the immobilized civic bipartition of Metz without dynastic house tinctures.",
      "colours": "Argent and Sable from the immobilized Metz civic seal, framed by the Palatine radiant Notitia rim of Lothringia.",
      "splits": "Simple pre-heraldic per pale division preserved through recodification."
    }
  }
}
```

*(Procedure 1 Sinosphere and exterior non-Western titles populate `sphere_payload` with media-specific parameters, e.g., `{"seal_rank": "yin_county", "hanzi": "金州之印", "border_style": "single", "fold_density": "medium"}` for Sinosphere chops, `{"tamga_base": "trident_rurik", "branch_strokes": ["left_barb"]}` for Steppe/Rus', `{"monogram_letters": "ΘΕΟΤΟΚΕ"}` for Byzantine lead seals, or `{"calligraphy_style": "kufic_medallion", "geometric_order": 8}` for exterior Islamic seals. Annexed non-Sinosphere Roman Imperial offices render on canonical Roman rank `medium` frames while retaining `origin_sphere`, `cohort_grammar.provincial_sub_rim`, and any `sphere_payload` inner glyph parameters.)*

## 5. Renderer & Web Atlas Upgrades (`web/js/symbol_generator.js`, `web/js/app.js`, `web/css/styles.css`, `scripts/build_webapp.py`)

To render v2 and v2.1 symbols faithfully in the web atlas without bloating startup payload, `symbol_generator.js` operates as a **thin deterministic renderer** consuming the sharded v2 bundles:

1. **Lazy Sharded Loading (`web/js/app.js` & `scripts/build_webapp.py`):**
   * `scripts/build_webapp.py` packages `docs/data/title_symbols_v2_upper.json` (`4,801` upper/ecclesiastical titles) and `47` per-empire shards in `docs/data/symbols_baronies/<empire_key>.json` + `_index.json`.
   * `web/js/app.js` fetches `title_symbols_v2_upper.json` at startup and lazy-fetches the relevant empire's barony shard on demand when inspecting a barony, keeping initial page load well within the 20s E2E budget.
   * Renders `provisional_reserve` baronies with an unsealed parchment cartouche and explicit "Provisional Territorial Reserve" dossier context, and supports inspecting `h_*` Hegemonies, `d_et_*` Metropolitan Archdioceses (`vesica_seal`), and Heads of Faith cleanly from the Insignia Gallery and drawer links.

2. **Sinosphere Rank-Differentiated Chops:** Rank-aware builder reading `sphere_payload`—supporting monumental square *Bǎo* (`寶`) with double border, scaled square *Yìn* (`印`) with fold-density levels, and **tall rectangular *Zhūjì* (`朱記`)** for baronies and frontier garrisons.

3. **Non-Tarraconian & Annexed-Motif Vector Builders:** Dedicated SVG builders for Steppe/Rus' *tamgas*/*znaki* (base glyph + branch stroke primitives), Byzantine cruciform monograms & lead *molybdobulla*, Islamic geometric/calligraphic emblems, Indic *lāñchana* motifs, and Heian Japanese *kamon*—renderable both on exterior native silhouettes and **inside canonical Roman rank frames** (with `provincial_sub_rim`) for annexed Imperial provinces (v2.1).

4. **Expanded Vector Charge Lexicon & Composite Layout Renderer (v2.1):**
   * Adds ~20 high-contrast SVG vector primitives (`scales_justice`, `keys_crossed`, `key_single`, `codex_open`, `mitre_episcopal`, `agnus_dei`, `aqueduct_roman`, `bridge_towered`, `galley_oared`, `pick_and_hammer`, `salt_pan`, `olive_branch`, `pomegranate`, `amphora`, `boar_passant`, `bull_passant`, `ram_statant`, `swan_naiant`, `raven_close`, `lions_affronted`).
   * Renders **two-motif composite emblems** (`[charge, secondary_charge]` in `composite_chief_base`, `in_chief` over ordinary, and flanked layouts) plus all High Medieval ordinaries (`pales`, `pales_undy`, `barry`, `chequy`, `saltire`, `per_bend`, `per_saltire`).

5. ***Notitia* Cohort Frames, Office-Character Signifiers & Holding Silhouettes (v2.1):**
   * Renders *Notitia*-authentic `rim_pattern` ornaments (`palatine_radiant`, `crenellated_limes`, `wavy_maritime`, `pearl_ecclesiastical`, `double_imperial_fillet`) and `umbo_tincture` bosses on *Gubernat* command shields, plus protected `collar_tinctures` inner cohort rings on *Magistrat* bullae.
   * Renders seal material grades (`gold_bulla`, `red_wax_bulla`, `lead_bulla`), external office ornaments (`mural_crown`, `limes_lances`, `naval_anchors`), and holding-class silhouettes (`castle_crenellated`, `church_pointed`, `city_stepped`, `reserve_parchment`) on barony badges.

6. **Inquest Dossier Card & Candidate-Facing "Chancellery Roll of Appointments" (*Amts-Matrikel*) Panel:**
   * Renders the collapsible `inquest_dossier` (and `recodification_events`) in the sidebar inspector, showing the exact year of the *Inquisitio*, examined vs. rejected artifacts, and winning institutional evidence.
   * **Provincial Roll / Armorial Cohort Grid (v2.1):** When inspecting any Hegemony, Empire, *Regenat* (`k_*`), or *Gubernat* (`d_*`), renders a side-by-side **Chancellery Roll of Subordinate Offices** displaying every immediate child office's SVG symbol, Tarraconian title name, office signifiers, and blazon (filterable by appointment status or holding class) so candidates can visually compare an entire provincial cohort in one view.

## 6. Verification, Integrity Suite & CI Migration (`tests/test_symbols_v2.py`)

Before deploying `title_symbols_v2.json` via `scripts/build_webapp.py`, automated tests enforce **twelve hard invariants** (9 baseline v2.0 invariants + 3 audit/v2.1 candidate-legibility invariants):

* **100% Title Coverage:** Every **Hegemony (6)**, **Empire (47)**, **Kingdom (213)**, **Duchy (970)**, **County (3,476)**, **Barony (11,297)**, **Metropolitan Archdiocese (`d_et_*`, 78)**, and **active Head of Faith (11)** resolves to a valid symbol record with zero missing renderer fields (`blazon_tarr`, `blazon_en`, `legend`, `medium`, `medium_label`, `inquest_dossier`).

* **Zero House-Tincture Leakage:** No administrative title record cites a house tincture source; every personal seal in `character_personal_seals.json` has `is_colorless: true`.

* **Causal Monotonicity & No Retroactive 1194 Leakage:** For every artifact confirmation, upward reuse, downward inheritance, or personal-seal transmission, `source_year <= inquest_year <= adoption_year` (and `birth_year <= seal_adopted_year <= death_year` for character seals); no High Medieval building/commune artifact is deposited prior to the local culture's exact `culture_era_data` `join` year.

* **Inquest Purge Integrity:** Zero artifacts flagged `invalidated_deposed` or `invalidated_confessional_rupture` are ever selected as `winning_evidence`, and every `immobilized: true` mint or corporate seal satisfies the uninterrupted 40-year duration threshold.

* **Strict Pre-867 Purity:** Zero post-867 vanilla CK3 CoAs appear in `pre867_vetted_symbols.json`.

* **Procedure 1, Procedure 2 & Confessional Compliance:** Zero Tier 3 Semantic Rupture titles use canting derivation; 100% of Procedure 1 Sinosphere titles use rank-appropriate *Bǎo*/*Yìn*/*Zhūjì* media with zero generic `鎮朱記` fallbacks; 100% of `tenet_aniconism` titles contain zero animate charges; zero non-Christian faith titles carry Christian cross motifs; zero non-Sinosphere colored shields lack both a division pattern and a charge (unless attested Wave 0/cradle division).

* **Era-Grammar Compliance:** Zero pre-heraldic (867–1052 or pre-`culture_era_high_medieval`) titles—even after Stage 4 disambiguation—use late High Medieval ordinaries (`bordure`, `chief`, `bend`, `per_bend`, `fess`, `chevron`, `barry`, `chequy`, `saltire`, `per_saltire`, `quarterly`).

* **100% Global Upper-Tier Uniqueness, Zero Spatial Collisions & Strict Contrast:** **100% global uniqueness within each of the 7 upper tiers** (`hegemony`, `head_of_faith`, `empire`, `kingdom`, `archdiocese`, `duchy`, `county`) and across all `sinosphere_zhuji` baronies; zero identical collision keys across **all 5 adjacency tiers** in `data/ck3_adjacencies.json` or sibling baronies inside a county (outside intentional medium-differentiated upward/downward pairs); and 100% Rule of Tincture compliance (including `secondary_tincture != charge_tincture` and `secondary_charge_tincture` contrast) on colored Western/Imperial shields and banners.

* **Imperial Chancellery Rank-Frame Standardization (v2.1):** 100% of secular offices with `is_in_roman_empire_1194 == true` outside Procedure 1 Sinosphere render on canonical Roman administrative rank media (`imperial_vexillum`, `gonfanon`, `notitia_scutum`, `magistrat_bulla`, `civic_badge`) rather than pre-conquest foreign silhouettes (`indic_lanchana`, `islamic_medallion`, `steppe_tamga`, `byzantine_molybdobulla`).

* **Provincial Cohort Preservation & Holding-Silhouette Alignment (v2.1):** 100% of administrative *Magistrate* (`c_*`) inside a Roman *Gubernat* (`d_*`) retain their parent *Gubernat*'s `cohort_grammar.collar_tinctures` intact after Stage 4 disambiguation, and 100% of `civic_badge` baronies match their exact `holding_type` silhouette (`castle_crenellated`, `church_pointed`, `city_stepped`, `reserve_parchment`).

* **Compositional Diversity & Stock-Charge Ceiling (v2.1):** No single stock charge exceeds `6%` of non-Sinosphere Roman Imperial offices, solid single-centered-charge compositions drop substantially via composite emblems and era-legal ordinaries, and homeland cradle charters (`pales`, `pales_undy`, Metz `per_pale`, Lothringian `bend`) are present on their historical core titles.

* **Byte-Identical Determinism:** Re-running Stages 0–4 on identical inputs yields byte-identical JSON outputs.

### Coordinated CI & Test Suite Coverage

Because `.github/workflows/deploy-pages.yml` runs `pytest` before GitHub Pages deployment, all pipeline and renderer updates keep three test suites synchronized:

1. **`tests/test_symbols_v2.py`:** Enforces all hard invariants across Stages 0–4 outputs and skips gitignored intermediate save extracts gracefully in CI.
2. **`tests/test_data_integrity.py`:** Verifies `docs/data/title_symbols_v2_upper.json`, `docs/data/symbols_baronies/*.json`, `web/js/symbol_generator.js` syntax/brace balance, and synchronized `web/` ↔ `docs/` assets.
3. **`tests/test_webapp_e2e.cjs`:** Verifies `<20s` startup load, on-demand barony shard loading, the Inquest Dossier card, the v2.1 **Chancellery Roll of Appointments** grid, and zero console/page errors across all SVG media builders.

## 7. Implementation Roadmap (v2.0 Baseline & v2.1 Candidate Legibility Complete)

### Completed (v2.0 Baseline & Audit)
* **Phases 1–5 + Audit Fixes (Complete):** Save extraction (`scripts/extract_symbol_save_context.py`), Stages 0–4 deterministic simulation pipeline, 9-invariant + global-uniqueness/confessional test suite (`140 passed`), sharded `docs/data/` Web Atlas packaging, thin deterministic `web/js/symbol_generator.js`, and full v1 legacy cleanup.

### Completed (v2.1 Appointment Recognizability & Candidate Legibility)
* **Phase 6 — Stage 0 & Stage 2 Enrichment (Complete):**
  * Added `origin_sphere`, `cradle_region`, aggregated `biome_economic_tags`, and office-prestige/jurisdiction flags (`is_metropolis`, `is_imperial_pfalz_or_capital`, `is_naval_prefecture`, `is_university_or_juridical_seat`, `is_mining_seat`, `has_quarry`) in `scripts/symbol_stage0_ingest.py`.
  * Implemented 989–1059 Tarraconian/Lothringian `cradle_charter` deposition, the 20 new civic/juridical/infrastructure/fauna charges, and two-motif `[charge, secondary_charge]` composite proposals in `scripts/symbol_stage2_simulate_history.py`.
* **Phase 7 — Stage 3 & Stage 4 Chancellery Recodification, *Notitia* Cohort Grammar & Signifiers (Complete):**
  * Recodified annexed non-Sinosphere Roman Imperial offices onto canonical Roman rank frames with preserved inner local motifs + `provincial_sub_rim` in `scripts/symbol_stage3_tinctures_and_media.py`.
  * Generated *Notitia* `cohort_grammar` (*Gubernat* `rim_pattern`/`umbo_tincture` + *Magistrat* `collar_tinctures`), `office_signifiers` (gold/red-wax/lead seal grades, mural crowns, *Limes* lances, naval anchors, codex scrolls, Tarraconian rank legends, barony holding silhouettes), and underused High Medieval ordinaries/multi-charge layouts in `scripts/symbol_stage3_tinctures_and_media.py` and `scripts/symbol_blazon_utils.py`.
  * Enforced 100% global upper-tier uniqueness, holding-aware barony disambiguation, and post-disambiguation *Gubernat* `collar_tinctures` synchronization in `scripts/symbol_stage4_disambiguation.py`.
* **Phase 8 — SVG Vector Primitives & "Chancellery Roll of Appointments" Web Atlas View (Complete):**
  * Added all 20 new vector charge glyphs, composite `[charge, secondary_charge]` dual-tincture layouts, `in_chief`/`in_base` layout support across all Roman media, *Notitia* rim/boss/collar ornaments, office prestige/jurisdiction signifiers, annexed heritage overlays/sub-rims, and castle/church/city/reserve barony silhouettes to `web/js/symbol_generator.js`.
  * Built the side-by-side **Chancellery Roll of Appointments (*Amts-Matrikel*)** cohort comparison grid with signifier filters and lazy barony shard loading in `web/js/app.js`, `web/index.html`, and `web/css/styles.css`, and rebuilt `docs/` via `scripts/build_webapp.py`.
* **Phase 9 — v2.1 Verification & Regression Audit (Complete):**
  * Expanded `tests/test_symbols_v2.py`, `tests/test_data_integrity.py`, and `tests/test_webapp_e2e.cjs` to enforce all 12 hard invariants (including Roman rank-frame standardization, post-Stage-4 cohort collar alignment, holding silhouette alignment, and the `<= 6%` stock-charge ceiling — `144 passed`).

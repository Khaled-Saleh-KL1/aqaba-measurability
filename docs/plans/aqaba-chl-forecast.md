# PLAN — Gulf of Aqaba chlorophyll-a forecasting service

> Status: **superseded in target, retained in infrastructure** — see the banner below
> Created: 2026-08-02 · Last updated: 2026-08-02
> Owns: the technical build — ingest, masking, validation, baselines, probabilistic model, product surface.
> Does not own: the market/decision question (→ [docs/follow-up/](../research/follow-up/)), the source research (→ [ChatGPT](../research/ChatGPT-deep-research.md), [Claude](../research/Claude-deep-research.md)).
> Done when: a scheduled job produces a 1–4 week chlorophyll **anomaly** forecast for the northern Gulf of Aqaba with calibrated prediction intervals, scored by CRPS against climatology and persistence, with every forecast archived for later skill scoring — **or** gate G1/G2 fails and the recorded fallback is taken instead.
>
> ⚠ **PREMISE CHALLENGED — read before starting any task.** The round-two research came back
> after this plan was written and returns **NO-GO on the chlorophyll forecast**
> ([Claude-followup.md](../research/follow-up/Claude-followup.md)). Its case: Gulf of Aqaba chlorophyll is
> "small" in interannual variation with "summer and winter patterns constant" (Stambler 2006), so
> climatology already captures most of the variance — gate **G2 is effectively pre-answered FAIL**;
> standard algorithms systematically overestimate Red Sea chlorophyll (Brewin 2015) by more than the
> anomaly we would forecast; and no actor holds a lever a chlorophyll-anomaly forecast would trigger.
> It names the pivot: a **winter mixing-depth / bloom-onset outlook** driven by cumulative air–sea
> heat loss, plus a **coral heat-stress (DHW) outlook**, wrapped in brine-monitoring MRV.
>
> **What survives:** the entire data spine, masking, registry, run loop, and — more important than
> before — `D1`, which is how the NO-GO gets demonstrated with our own numbers rather than cited.
> **What changes:** the target variable and `D2`/`D3`. This plan is retained unrewritten as the
> record of what was decided before the evidence arrived; a successor plan is owed.

**Never:** ship a point prediction and call it a forecast. Carey et al. define a forecast as a prediction *with quantified uncertainty* ([paper:441-442](../research/phytoplankton-forecasting-system.md#L441-L442)); a bare number is a prediction and must not be presented as this system's output.

**Never:** report a correlation or R² without the climatology skill score beside it. The Gulf's chlorophyll signal is dominated by its annual cycle, so a high correlation against the raw series is meaningless — this is the exact trap in [ChatGPT:176](../research/ChatGPT-deep-research.md#L176).

## Problem / findings

The repo is documentation-only. Three source documents exist and disagree in ways that matter:

- Two deep-research reports reach opposite conclusions on whether satellite chlorophyll is usable in a 5–25 km basin ([D1](../research/follow-up/README.md#d1--is-satellite-chlorophyll-viable-in-this-basin)) and on what should be built at all ([D3](../research/follow-up/README.md#d3--what-should-we-actually-build)).
- Neither report contains a null-model benchmark, any treatment of forecast uncertainty, or any operational architecture — Carey's challenges 1, 2 and 3 ([gap map](../research/follow-up/README.md#gap-map)).
- Round-two research briefs exist at [docs/follow-up/](../research/follow-up/) but have not been run.

**The consequence of waiting:** the two questions that decide whether this project is viable — *are there enough valid satellite pixels?* and *does anything beat climatology?* — are **empirical**, and measuring them costs less than researching them. Waiting on the briefs to answer them trades a day of code for a week of reading and still yields a literature answer about other basins rather than a measured answer about ours.

So the build starts with the two measurements, structured as gates. Everything upstream of a gate is reused whichever way the gate falls.

## Approach

Five parallel workstreams over one shared data contract. The contract (`A1`) is the only true blocker: it defines the zarr schema and ships a committed fixture, so B, C, D and E write code against a real shape from hour one instead of waiting for real downloads.

Two gates decide whether the product survives:

| Gate | Question | Owner | Fails when |
| --- | --- | --- | --- |
| **G1** | How many valid ocean-colour pixels/day survive over the northern Gulf, per sensor? | `B2` | No sensor clears one usable day per ~5 days |
| **G2** | How much variance does climatology alone explain? What is persistence's skill? | `D1` | Climatology + persistence leave no headroom a model could occupy |

### Topology

```text
 ┌─ A · data spine ─────────────────────────────────────────────┐
 │  earthaccess ─────▶ L3/L4 gridded Chl + SST ──┐              │
 │  copernicusmarine ▶ CMEMS drivers ────────────┤              │
 │  CDSE ────────────▶ Sentinel-3 OLCI L2 ───────┼──▶  zarr     │
 │  earthaccess ─────▶ MODIS/VIIRS/PACE L2 ──────┘   store      │
 │                                          (schema contract: A1)│
 └───────────────────────────┬───────────────────────────────────┘
                             │
       ┌─────────────────────┼──────────────────────┐
       ▼                     ▼                      ▼
 ┌─ B ──────────┐    ┌─ C ──────────────┐   ┌─ D ───────────────┐
 │ masks        │    │ Israel NMP       │   │ baselines   (G2)  │
 │ pixel census │    │ matchup engine   │   │ features          │
 │        (G1)  │    │ validation report│   │ quantile forecast │
 └──────┬───────┘    └────────┬─────────┘   └─────────┬─────────┘
        │                     │                       │
   which sensor          is the satellite         does anything
   survives?             telling the truth?       beat climatology?
        └─────────────────────┴───────────┬───────────┘
                                          ▼
                            ┌─ E ─────────────────────┐
                            │ forecast registry       │
                            │ dashboard + intervals   │
                            │ scheduled run loop      │
                            └─────────────────────────┘
```

```mermaid
%%{init: {'themeVariables': {'fontFamily': 'ui-monospace, SFMono-Regular, Menlo, monospace', 'lineColor': '#8b949e'}}}%%
flowchart TB
  subgraph A["A · data spine"]
    OC(["earthaccess<br/>L3/L4 + L2"])
    CM(["copernicusmarine<br/>CMEMS drivers"])
    CD(["CDSE<br/>Sentinel-3 OLCI"])
    Z[("zarr store<br/>schema contract = A1")]
    OC --> Z
    CM --> Z
    CD --> Z
  end
  B["B · masks + pixel census<br/>GATE G1"]
  C["C · NMP in-situ + matchup<br/>validation report"]
  D["D · baselines GATE G2<br/>features + quantile model"]
  E["E · registry + dashboard<br/>+ scheduled run loop"]

  Z --> B
  Z --> C
  Z --> D
  B -->|"which sensor survives"| E
  C -->|"is the satellite true"| E
  D -->|"does it beat climatology"| E

  classDef spine fill:#e8f0fe,stroke:#3367d6,color:#111
  classDef gate fill:#fdf1e3,stroke:#d67d33,color:#111
  class OC,CM,CD,Z spine
  class B,D gate
```

Read it as: **no arrow runs from `A` directly to `E`.** Nothing reaches the product surface without passing through a gate or a validation. Note also that B, C and D all read the same store and never each other — they can be built in any order once `A1` lands, and a stall in one does not stall the others.

> Required: `A1` before anything else compiles against real shapes. Optional: `A3` (L2 swath) — only `B` needs it; D and E run on L3/L4 throughout. Prohibited: E consuming raw satellite data directly — it reads model output and registry entries only, so the product surface never carries retrieval logic.

## Non-goals

Deliberate exclusions, not backlog items:

- **Individual-based models (IBMs).** The paper states plainly they have never been used for real-time forecasting and are too slow without surrogates ([paper:388-389](../research/phytoplankton-forecasting-system.md#L388-L389)).
- **Data assimilation into a coupled biogeochemical model** (NEMO-PISCES, ROMS, BFM). Out of proportion to the team and the horizon.
- **HAB / toxic bloom prediction.** No labels exist for this basin, and the documented risk here is the inverse of bloom excess.
- **Blue carbon MRV, aquaculture siting, policy tooling.** Real opportunities ([Claude:116-128](../research/Claude-deep-research.md#L116-L128)); different product.
- **Forecaster/manager training** — already recorded as a round-two non-goal ([follow-up README](../research/follow-up/README.md#gap-map)).
- **The bleaching/DHW product** — held as the named fallback if G1 or G2 fails, not built alongside.

## Segmentation

Five workstreams, one per dev. Task IDs are stable handles: `A1`, `A2`, … and each has a file in `docs/tasks/`.

### A — Data spine · *the only hard blocker*

Scope: repo scaffold, config, region definition, the zarr schema contract, and every ingest path.
Depends on: none. Done when: `B`, `C`, `D`, `E` can all read real data (or the fixture) through one documented interface.

| Task | Deliverable | Est. |
| --- | --- | --- |
| `A1` | Repo scaffold, `config.py` region/paths, **zarr schema contract + committed fixture** | 2–3 h |
| `A2` | L3/L4 gridded chlorophyll + SST ingest — the fast path that unblocks D and E | 3–4 h |
| `A3` | L2 swath ingest (MODIS, VIIRS, S3 OLCI, PACE) — feeds B's census only | 4–5 h |

⚠ `A1` is on everyone's critical path. Ship it in the first two hours even if incomplete; a fixture with the right *shape* and wrong *values* unblocks four people, and correcting values later is a one-line change.

### B — Masking and the pixel census · *gate G1*

Scope: quality flags, land-adjacency buffer, bottom-reflectance masking, and the measurement that settles [D1](../research/follow-up/README.md#d1--is-satellite-chlorophyll-viable-in-this-basin).
Depends on: `A1` (shape), `A3` (real L2). Done when: the usable-pixel table exists and a sensor is recommended.

| Task | Deliverable | Est. |
| --- | --- | --- |
| `B1` | Mask library: L2 flags, dilated land buffer, GEBCO depth mask | 3–4 h |
| `B2` | **G1** — usable pixels/day and usable days/month, per sensor, 12 months | 3–4 h |
| `B3` | Retrieval comparison on surviving pixels: OC3/OC4 vs Color Index | 3–4 h |

### C — Ground truth and validation

Scope: the Israel NMP in-situ record, the matchup protocol, and the answer to whether satellite chlorophyll here is true.
Depends on: `A1`. Done when: a per-sensor validation report with R², RMSE and bias exists, or the honest finding that too few matchups exist to compute them.

| Task | Deliverable | Est. |
| --- | --- | --- |
| `C1` | NMP acquisition + parser → tidy in-situ table | 3–4 h |
| `C2` | Matchup engine (time window, spatial box, depth handling, min valid pixels) | 3–4 h |
| `C3` | Validation report per sensor × algorithm | 2–3 h |

### D — Baselines and the forecast · *gate G2*

Scope: the null models that define the bar, the feature set, and the probabilistic model.
Depends on: `A1`, `A2`. Done when: CRPS of the model is reported beside CRPS of climatology and persistence, at every lead time.

| Task | Deliverable | Est. |
| --- | --- | --- |
| `D1` | **G2** — climatology, persistence, damped persistence; variance explained | 3–4 h |
| `D2` | Feature builder: lagged Chl anomaly, SST anomaly, MLD, wind, DHW | 3–4 h |
| `D3` | Quantile-regression forecast + CRPS/PIT scoring vs baselines | 4–5 h |

### E — Product surface and the operational loop

Scope: everything Carey's Challenge 2 covers — the loop that runs unattended, plus the surface a human reads.
Depends on: `A1` (shape) only, to start. Done when: a scheduled run produces, archives and displays a forecast without human intervention.

| Task | Deliverable | Est. |
| --- | --- | --- |
| `E1` | Forecast registry — every forecast archived at issue time, so skill is scorable later | 2–3 h |
| `E2` | Dashboard: observed vs forecast with intervals, skill panel, data-availability panel | 4–5 h |
| `E3` | Scheduled run loop, missing-data handling, alerting | 3–4 h |

## Risks / open questions

- **R1 — G1 fails.** Too few valid pixels for a weekly cadence. *Mitigation:* Sentinel-3 OLCI at 300 m before the 4 km sensors; if all fail, fall back to the bleaching/DHW product, which needs only SST.
- **R2 — G2 leaves no headroom.** Climatology explains nearly everything. *Mitigation:* this is why the target is the **anomaly**, not the level — see decisions below. If the anomaly is also unforecastable, that is a publishable negative result and the honest end of this product.
- **R3 — The satellite cannot see the summer biomass.** The DCM sits at ~80 m at ~1.1 µg/L while the surface reads ~0.1 µg/L ([ChatGPT:3](../research/ChatGPT-deep-research.md#L3)); the first optical depth in water this clear is on the order of tens of metres. **A summer surface-chlorophyll forecast is forecasting the depleted skin above the thing that matters.** *Mitigation:* scope the product to the mixing/bloom season, or state the limitation on the product surface itself. `C3` must report validation split by season.
- **R4 — NMP access is worse than reported.** Its public downloadability is a claim from [Claude:95](../research/Claude-deep-research.md#L95), unverified. *Mitigation:* `C1` is written to fail fast and report, not to grind.
- **R5 — No decision lever exists.** Nobody acts differently on a chlorophyll anomaly. Not a technical risk and not resolvable in code — it is what [docs/research/follow-up/claude.md](../research/follow-up/claude.md) Q22 exists to answer. Run the briefs in parallel.
- **R6 — Driver forecasts don't resolve the basin.** GFS/ECMWF grid spacing versus a 5–25 km channel. *Mitigation:* `D2` treats drivers as optional features and reports skill with and without them.
- **Q1** — Which sensor wins on the usable-pixel/resolution trade? Answered by `B2`.
- **Q2** — Is bloom *onset date* more forecastable than biomass? Not scoped here; if `D3` disappoints, this is the first pivot to try ([follow-up/claude.md](../research/follow-up/claude.md) Q4).

## Decisions & rejected alternatives <!-- append-only -->

- 2026-08-02 — **Target the chlorophyll anomaly, not the absolute level.** Removing the annual cycle from the target makes the skill score honest by construction; a model on raw Chl-a can score well while learning only the seasons. Reopen if downstream users need absolute µg/L, in which case reconstruct as climatology + forecast anomaly and report intervals on the sum.
- 2026-08-02 — **Chose gates over research.** G1 and G2 are measured in code before the round-two research briefs return, because both are empirical questions about *our* basin and the literature can only answer about other basins. Reopen if the briefs return first with quantified answers.
- 2026-08-02 — **Chose a committed fixture as the parallelism unlock.** `A1` ships schema + fake data so four devs are not idle behind downloads. Rejected: everyone writing their own loaders — guarantees four incompatible shapes by the second day.
- 2026-08-02 — **Chose quantile regression / conformal prediction over an ensemble of process models** for uncertainty. Ensembles are what Carey recommends ([paper:335-349](../research/phytoplankton-forecasting-system.md#L335-L349)), but they presuppose a process model we are not building. Quantile methods give calibrated intervals from the data we have. Reopen if a coupled model is ever adopted.
- 2026-08-02 — **Rejected forecasting bloom/no-bloom as a categorical target.** The basin's documented risk is not bloom excess, so the class is near-empty and the metric would be meaningless — the incoherence flagged at [ChatGPT:108](../research/ChatGPT-deep-research.md#L108).

## Progress log <!-- append-only, newest at the bottom -->

- 2026-08-02 — Plan created. 15 tasks cut to `docs/tasks/` (`A1`–`E3`). No code yet; `A1` is the only unblocked starting point on the critical path, though `C1` and `E1` can also begin immediately.
- 2026-08-02 — **`A1` done and archived** to [archive/2026-08-02](../archive/2026-08-02/), delivered by the team lead rather than Dev A so the team could clone-and-go. Package skeleton, `schema.validate()`, synthetic fixture (1096 days, 72.3% null, 662 fully empty days), `make install/test/lint/fixture`, and CI on push/PR. 8 tests pass, ruff clean. **`A2`, `C1` and `E1` are now unblocked; Dev A starts at `A2`.**
- 2026-08-02 — Three defects found by running the skeleton rather than by review, all fixed: redundant `int(round(...))` cast; `Makefile` invoking bare `python`, absent on this machine; and `.gitignore` silently dropping all four `data/` placeholders because `!data/**/.gitkeep` cannot re-include a file under an excluded parent. The last one would have cost every dev a manual folder rebuild on clone — see [decisions.md](../record/decisions.md).
- 2026-08-02 — **Round-two research returned NO-GO on the chlorophyll target** ([Claude-followup.md](../research/follow-up/Claude-followup.md), committed in `be061a6` before this plan was written — I did not see it until commit time). Banner added at the top of this plan; the plan is retained unrewritten as the record of what was decided before the evidence arrived. Two of its own open items were answered in the affirmative by that research: `Q2` (bloom onset more forecastable than biomass — **yes**, mixing depth is set by cumulative winter heat loss, partially predictable at 1–4 weeks from S2S) and `R5` (no decision lever for a chlorophyll anomaly — **confirmed, the lever test fails**). Gate `G1` would likely have **passed** for Sentinel-3 OLCI (~300–500 usable pixels/day; cloud is minimal at Aqaba) — the binding constraint is not pixels but that a basin-mean index is the regime where climatology is hardest to beat. **A successor plan is owed.**
- 2026-08-03 — `docs/tasks/` given split visibility: the folder stays gitignored **except** five per-person subfolders (`Khaled`, `Yaman`, `Ezz`, `Mahmoud`, `Hamzeh`), which are tracked. A task becomes visible to the team exactly when it becomes someone's. Recorded in [decisions.md](../record/decisions.md). **Person → workstream mapping is still unassigned** — each folder's README has an empty slot.
- 2026-08-03 — **`A2` code complete, pull blocked on credentials.** `aqaba_chl/ingest/gridded.py` + 16 tests (network-free) are in; the historical pull needs NASA Earthdata and Copernicus Marine accounts. Product ids were discovered rather than assumed and the assumption would have been wrong: ocean-colour chlorophyll is under CMR provider **`OB_CLOUD`**, not `OB_DAAC`, and PACE chlorophyll lives in `PACE_OCI_L3M_BGC` with no `_CHL` collection. Sentinel-3 OLCI L3 chlorophyll **does** exist as `OLCIS3A/B_L3m_ERR_CHL` — relevant because OLCI is the sensor the round-two research expects to survive. The CMEMS dataset id is still a guess and is marked as such in code.
- 2026-08-03 — **`C1` access question ANSWERED; the `Claude:95` claim is confirmed and `R4` is retired.** The Israel NMP is live, active through 2024, and publishes free comma-separated text (`.asc`/`.cmv`) under a citation-only licence — richer than the research report described: CTD (T/S/pressure/fluorescence), DO, pH, alkalinity, NO₂/NO₃/SiO₂/PO₄, chlorophyll-a, and flow-cytometry counts of *Synechococcus*, eukaryotes and bacteria, monthly, with the deep station bottoming out below 700 m. Chlorophyll is **fluorometric** (Turner TD-700), not HPLC. Ten station coordinates recovered from the portal's own table and committed to `config.NMP_STATIONS`. **Acquisition is blocked on one manual step**: the files are served not by the institute but by a contractor, `meteo-tech.co.il`, behind a Cloudflare bot rule that 403s curl and headless Chromium alike — a human browser is the access path, and there is no API, so the in-situ table is a static snapshot rather than a refreshable feed. Three findings land on other workstreams: (1) all ten stations fit in 6.4 × 6.6 km, so a 4 km sensor spans the whole network in **four pixels** and the closest pair is 0.62 km apart — only OLCI resolves it, independent corroboration of the round-two expectation; (2) **nine of the ten stations are coastal** and are exactly what `B1`'s land-adjacency buffer exists to delete, so `C3` should be planned on one open-sea station, not ten; (3) `GOA_NORTH.lat_max = 29.55` clears the northernmost station by **110 m**, and those bounds are marked unverified. Separately: because the archive is monthly CTD casts to >700 m spanning 2003–2024 plus a pier meteorological array, **it is the only observational source of mixed-layer depth in this basin — `C1` is worth more after the pivot than before it.** Report: [reports/c1_nmp_access.md](../../reports/c1_nmp_access.md).
- 2026-08-03 — **`E1` assigned to Hamzeh**, who takes workstream `E`. Chosen as the second start-now task because it depends only on the schema `A1` already shipped, and because the archive has to exist *before* the first real forecast is issued or that day's skill evidence is unrecoverable. Two of `E1`'s seven steps (`score()`'s CRPS, backtest replay) are blocked on `D3` and are scoped out of the first pass rather than waiting — noted in [Hamzeh's README](../archive/tasks/Hamzeh/README.md). Person → workstream mapping so far: Ezz `A`, Khaled `C`, Hamzeh `E`; `B` and `D` still unassigned.
- 2026-08-10 — **`E1` done: the forecast registry exists, and `E2`/`E3` are unblocked.** `aqaba_chl/registry.py` + `tests/test_registry.py` (38 tests, ruff clean), exercised end-to-end against real `verification.backfill` output — which needed **no adaptation**, because `score()` emits a table whose columns are a superset of `verification.COLUMNS` and therefore feeds `score_by_lead`/`calibration` directly rather than growing a second set of skill functions. The one rule holds and is not left to discipline: **append-only is a property of the storage layout**, one immutable parquet file per (issue date, run), published with `os.link` — which fails on an existing destination where `os.replace` would silently clobber it — so a re-run is `run_seq=002` beside an untouched `001`, and no update or delete API exists (a test scans the module's own public names to keep it that way). There is **deliberately no `actual_value` column**: a column that cannot be filled at write time is one somebody fills in later, which is an update, so scoring is a derived join that writes nothing. Steps 4 and 6 are scoped exactly as the task README directed — `score()` builds the join, the interval→quantile matrix and the per-lead shape, while **CRPS is a marked import site** (`_resolve_crps` → `aqaba_chl.model`, `D3`) reporting NaN with the reason on every row rather than a zero that reads as a perfect score; `replay_backtest()` is an entry point that raises, with the two constraints already fixed (`backtest-` prefix so a replay can never surface from `latest()`, and a historical `issue_date`). **Two defects found by building rather than by review**, both recorded in [decisions.md](../record/decisions.md): `pyarrow` was declared in the `insitu`/`app` extras only while CI installs `.[dev,geo]` — the same shape as the `pyproj` bug fixed in `04bdc94` the previous day, and it also made the task README's "no extras" promise false, so it is now a core dependency; and ⚠ **parquet does not round-trip `datetime64[ns]`**, silently returning `[us]`, which would have made the registry's date join dtype-fragile — an archive that scores nothing while reporting no error. ⚠ **`E2` is next and must read through `registry.latest()`/`history()`**, never by globbing the store, or the backtest exclusion and the `run_seq` supersede rule get reimplemented per panel.

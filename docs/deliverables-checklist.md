# Deliverables Checklist — From Data to Artefact

**Purpose:** turn fifteen capabilities into fifteen things a person can open, read, and act on.
**Scope:** Gulf of Aqaba, Jordanian coast, Aqaba Marine Reserve.
**Status of every item below:** unchecked until its Definition of Done is met by a command.
**Last audited:** 2026-08-09, against the filesystem and `NUMBERS.md` rather than against memory.

> ## Audit 2026-08-09 — the capability is built; the deliverables are not
> **`deliverables/` does not exist.** Of the 22 artefact files named below, **one is on disk** —
> `overpass_tide.csv`, and it sits at `data/processed/`, not `deliverables/tides/`.
>
> **This is not a work gap, it is a packaging gap.** Of the 31 headline numbers quoted below,
> **29 are command-backed with a scope in `NUMBERS.md`**. §0's rule — *a capability is not a
> deliverable* — is doing exactly the job it was written for: it is the only reason this page reads
> as mostly-unchecked rather than mostly-done.
>
> **Two things a person could open today:** [`docs/qc/`](qc/README.md) (A-4, 15 stream pages +
> index) and [`source-inventory.md`](source-inventory.md) (BUN-3, 14 rows). Nothing else.
>
> **Tier 0: five of six clear.** B-1 done · **B-6 built** · **B-3 retired** (the project is going
> forward as EU/UN-funded science, so commercial licensing gates nothing and the field is gone from
> §0) · **B-4 and B-5 credentials held and verified 2026-08-09**. Only **B-2** remains: **67
> unrecovered read failures** (`NUMBERS.md` §"1,909 / ETM+ 583 / TIRS 532").
>
> ✅ **Both queries are now written and both rows are measured (2026-08-10)** — GFW at 4,373,198
> AIS presence hours over 2012–2026, and CORA at 0 of 32 analysed cells with two controls proving
> the read. ⚠ **Neither product yields a per-value series**, so both remain `NO SERIES` on their
> reliability pages for a reason that is now about product SHAPE rather than about a missing login.
> That distinction is the one §0 bans collapsing, and it is why the pages were rewritten rather
> than merely re-run.
>
> ⚠ **A-7 is the weakest item here and the box count hides it.** It has no discharge-specific code,
> no brine or plume work, and no row in `NUMBERS.md`; its one number (0.112 K) is borrowed whole
> from A-1. Every other Tier A item has real analysis behind it. This one is a proposal.
>
> ⚠ **Three errors in this document were found and fixed in the same pass** — C-14's bracket ends
> were attributed to the wrong routes (it credited the **banned 566's** mask with 1,061), C-11
> quoted a raw count as a sample size, and the `NUMBERS.md` rows behind C-14 were found to be an
> unreproducible 2026-08-08 snapshot. The last is now [trap 11](findings-log.md) — the first
> stale-snapshot instance in a list that had only ever recorded ingest traps.

---

## 0. House rules — every deliverable, no exceptions

A capability is not a deliverable. A deliverable is an artefact with a name, a format, an audience, and a command that regenerates it.

**Every artefact carries these four, on the artefact itself, not in a side note:**

| Field | Why |
|---|---|
| **The command that produces it** | A number is real only if a command prints it. One headline in this project lived in four markdown files and no code |
| **Scope** | Gazetted Reserve · stretch box · gulf · basin. These are different claims and have been blurred once already |
| **Provenance tier** | `ORIGINATE` (we measured it) · `INGEST+ADD` (someone measured, we QC'd and fused) · `SERVE-AS-CONTEXT` (someone else's number, attributed) |
| **Fitness verdict, separate from the flag verdict** | A clean flag table is a statement about values, not about fitness for a purpose. ERA5 flags CLEAN and every cell over this water is part land |

**Two banned patterns:**
- No number without its scope. "249 pixels in the Reserve" was computed over a box thirty times too large.
- No absence without its kind. "No token", "no time axis", "not ingested by decision" and "genuinely zero" imply four different next actions.

---

## 1. TIER 0 — Blockers. Nothing ships until these clear

- [x] **B-1 · Gazetted boundary correction** — ✅ **DONE.** `NUMBERS.md` §0 carries the scope vocabulary (`RESERVE` 2.713 km² gazetted vs `BOX` 84.9 km²) and both superseded figures are corrected on the record, in opposite directions
  Re-derive every Reserve-scoped number against the gazetted polygon (2.713 km² marine), not the 84.9 km² stretch box. Affects B1, B2, D1 and every "the Reserve is 350 m wide" claim.
  *Done when:* every Reserve-scoped figure in `NUMBERS.md` carries `scope: gazetted` and the old figures are marked superseded.

- [ ] **B-2 · Archive read-failure recovery**
  102 failures at 6 workers, 27 at 4. Lower `--workers` and re-run `thermal.archive --append`.
  *Done when:* the read-failure count is zero or explained, and the count is printed by `main()`.
  *Cost:* ~1 h engineering.

- [x] **B-3 · RETIRED 2026-08-09 — no longer a blocker**
  This project is being taken forward as **scientific work under EU/UN funding**, so "can this
  enter a *paid* deliverable" is no longer a question any artefact has to answer, and the three
  UNVERIFIED rows stop gating anything. ⚠ **Attribution is a separate duty and it survives** —
  CC-BY and citation requirements are conditions of *use*, not of sale, and they stay recorded in
  [`source-inventory.md`](source-inventory.md), which is unchanged. Retired, not deleted: the
  audit that produced the verdicts still runs (`python -m aqaba_chl.sources.licences`).

- [x] **B-4 · Global Fishing Watch token** — ✅ **HELD 2026-08-09, and verified against the live API.**
  Stored in the gitignored `.env` as `GFW_API_TOKEN`. Proven authenticating, not just present:
  the same endpoint returns **HTTP 401 without it and 422 with it**, and a real vessel query
  returns **HTTP 200** — Jordanian-flagged tug `AQABA`, 1,873,212 AIS messages, 2012 → 2026.
  ✅ **The query is written and coverage is MEASURED (2026-08-10).** `python -m aqaba_chl.sources.gfw`
  now runs an authenticated 4wings report over `GOA_FULL`, one request per calendar year, cached:
  **4,373,198 AIS presence hours, 2012–2026, 100 flag states, 108 cells at 0.1°.** Variable K is
  unblocked. ⚠ **Fishing effort over the same box and years is 1,455 hours** — a factor of ~3,000 —
  so quoting fishing effort as vessel traffic would understate a commercial port by orders of
  magnitude, and the probe states both. ⚠ **No vessel count is reported**: `vesselIDs` is per
  cell-and-flag, so a ship crossing four cells appears four times and summing it counts one ship as
  four. **Hours are the measurement**; `n_records` is deliberately empty, as with ERA5.

- [x] **B-5 · Copernicus Marine account** — ✅ **HELD 2026-08-09.**
  `copernicusmarine login` written to `$HOME/.copernicusmarine/`. ✅ **CORA's row is now measured
  (2026-08-10), and the answer is a finding.** Its objective analysis carries an analysed value in
  **0 of 32 grid cells over `GOA_FULL` across 786 months** — the gulf is narrower than the
  product's longitude spacing, which resolves the box with **2 longitude cells**. ⚠ **Two controls
  prove the read rather than the absence**: 648 of 4,500 cells in the Red Sea proper and **2,100 of
  2,100 in the open Indian Ocean**. Where CORA does analyse nearby, `TEMP_PCTVAR` sits at **100%**
  of background variance — no observation constrains it — against 90% in open ocean.
  ⚠ **CORA's discrete observations were NOT counted, and the row says so:** that product is
  **1,080,117 files / 177.39 GB**, `original-files` only, with no subsettable service and no
  spatial index. Counting in-box observations from it is an ingest, not a Gate 1 probe.

- [x] **B-6 · Known-answer regression suite** — ✅ **BUILT 2026-08-09.**
  [`aqaba_chl/qc/known_answers.py`](../aqaba_chl/qc/known_answers.py) holds the catalogue as **21
  importable cases**; [`tests/test_known_answers.py`](../tests/test_known_answers.py) runs them.
  **Green: 432 passed, 5 skipped.** The catalogue is importable rather than buried in the test file
  so [`docs/qc/README.md`](qc/README.md) can **cite** it — the artefact now states whether its own
  instrument has been tested, which is the one thing a reliability report has no standing to omit.
  - **Both halves are asserted per case:** the planted defect is caught **and** clean values are
    not. ⚠ The flat-line bug flagged **1,435 of 1,435** and the rate-of-change bug flagged
    **none** — a one-sided assertion would have missed one of them.
  - **The negative control is per-case and specific.** Each case reintroduces the *particular*
    historical defect, not a generic break, and asserts the case then fails. Verified end to end
    by editing `checks.py` in place: `K12` went red naming the incident, and was restored.
  - **17 of 21 reach repo code; 4 encode an invariant** whose enforcement point did not survive as
    a callable. ⚠ Published in `summary()` and on the artefact, because a green suite must never be
    read as 21 guarded call sites.
  - **Of the six failures named in this row, five are cases** — fluorometer (`K04`), OISST NaN
    (`K10`), OPeNDAP zeros (`K05`), the 29.18 mg m⁻³ land pixel (`K08`), 30 m/100 m resampling
    (`K12`). The **Sentinel-2 −1000 offset** is not duplicated here: it was already guarded by
    `tests/test_three_variables.py::test_the_sentinel2_baseline_offset_is_applied_from_baseline_04`.
  - ⚠ **`K21` guards a failure with no upstream at all** — the stale snapshot behind C-14, which
    can only be caught by a second count of the same quantity contradicting it.
  *This was the single highest-value engineering item in the list, and it is now the precondition
  A-4 was waiting on.*

---

## 2. TIER A — The core seven. Validated, and defensible to a reviewer

### A-1 · Sea temperature, reef scale

**Status 2026-08-09:** ✅ capability · ❌ artefact — `thermal.archive` + `gate_b34` + `pixel_noise` print every number; nothing writes `deliverables/sst/`
- [ ] **Artefact:** `deliverables/sst/` — GeoTIFF stack (100 m, one per usable scene) + `sst_series.csv` + `sst_report.md`
- [ ] **Contents:** per-scene temperature field over the gazetted Reserve; monthly and annual climatology; validation section
- [ ] **Numbers it must carry:** 1.386 K absolute (n = 18, 12 independent casts) · **0.112 K per-pixel spatial** · ETM+ harmonised **+0.811 K** onto TIRS · coverage per month · 1984–2026
- [ ] **The distinction that must be explicit:** absolute accuracy is for comparing to a thermometer; spatial noise is for comparing pixel to pixel. Mapping rests on the second
- [ ] **Audience:** ASEZA, desalination lenders, reef managers
- [ ] **Preconditions:** B-1, B-2
- [ ] **Done when:** one command regenerates the stack, the series and the report, and the report states scope, tier and fitness

### A-2 · Degree Heating Weeks

**Status 2026-08-09:** ✅ capability · ❌ artefact — the validation number is command-backed; no `dhw_series.csv` exists
- [ ] **Artefact:** `deliverables/dhw/dhw_series.csv` + `dhw_validation.md`
- [ ] **Contents:** DHW time series; the validation against NOAA's published product; the MMM baseline used and why
- [ ] **Numbers:** agreement **−0.049 °C-weeks [−0.052, −0.047], n = 15,096** · the earlier −0.489 on the wrong base, kept as the worked example
- [ ] **The story on the artefact:** the module predicted its own residual was the MMM baseline; the backfill made that testable and it was right
- [ ] **Audience:** anyone who currently trusts a DHW number
- [ ] **Done when:** the validation number is printed by a command, and the MMM baseline it rests on is stated at the top, not the bottom

### A-3 · Cross-sensor harmonisation ← **the generalisable one**

**Status 2026-08-09:** ✅ capability · ❌ artefact — `qc.cross_sensor` prints the offsets and `heatwaves.chain()` enforces the refusal; no note written
- [ ] **Artefact:** `deliverables/harmonisation/` — `offsets.csv` + `harmonisation_note.md` + one figure
- [ ] **Contents:** per-instrument offsets with confidence intervals; the overlap periods used; the exceedance comparison; the method
- [ ] **Numbers:** ETM+ **+0.811 K** onto TIRS · L8 − L9 **+0.276 K [+0.102, +0.449]**, 19/22 blocks · exceedance **21.1% → 37.8%, a 16.7 pp gap** · more than half the archive is TM and ETM+
- [ ] **The headline sentence:** *anyone computing a thermal statistic from Landsat across the 2013 boundary without cross-sensor correction publishes a number wrong by roughly a factor of two, and it looks entirely reasonable*
- [ ] **Two method points that must appear:** an overlap is an operating period, not shared calendar years — year granularity put a trend inside one era and flipped a verdict. And `chain()` refuses at runtime to accumulate across an open boundary rather than caveating one
- [ ] **Audience:** every Landsat thermal user on earth. **This is the only deliverable with an audience outside Jordan**
- [ ] **Preconditions:** B-2
- [ ] **Done when:** it reads as a standalone note someone outside the project can act on without knowing anything about Aqaba

### A-4 · Quality control & measurement reliability

**Status 2026-08-09:** ✅ capability · 🟡 **artefact PART-BUILT — the furthest-along item here, and its precondition is now clear.** [`docs/qc/`](qc/README.md) holds 15 stream pages + an index, generated by `python -m aqaba_chl.qc.report --write`. **B-6 is DONE**, so the index now carries a *"Has the instrument itself been tested?"* section naming all four own-code defects and the 17-of-21 guarded count. **Still missing:** `reliability_summary.md`, and the per-stream **fitness verdict as its own field** — §3 of each page carries the distinction in prose, which is not the same as a verdict a reader can scan

> **Update 2026-08-10 — the code is done and the artefact is one command behind it.** The fitness verdict is now a **required, validated field on `Stream`** ([`aqaba_chl/qc/streams.py`](../aqaba_chl/qc/streams.py)), declared once and rendered three times: beside the flag headline on every page, as an index column, and counted by the new `report.render_summary` into `reliability_summary.md`. All 15 carry one — **2 FIT · 8 NOT FIT · 5 UNKNOWN**, the absences splitting **0 no credential / 2 no time axis / 2 never ingested by decision / 1 genuinely empty** (GFW left *no credential* when its token landed — see `decisions.md` 2026-08-10). A blank or purpose-less verdict now raises on import rather than rendering as a pass, and `tests/test_qc_fitness.py` (9 cases, needing no data and no extras) pins all of it.
>
> ⚠ **`docs/qc/` is NOT regenerated, and the boxes below stay unticked because of it.** The machine this landed on holds no source caches — **1 of 15 streams loads, against the committed run's 9** — so `--write` would have replaced ERA5's 236,616 screened values and eight other pages with `⬛ NO SERIES`. The renderer was proved into a scratch `--out` instead. **These close with one `python -m aqaba_chl.qc.report --write` on a full-cache machine**, and nothing else. See [`decisions.md`](decisions.md) 2026-08-10.

- [ ] **Artefact:** `docs/qc/` — 15 stream pages + `README.md` + `reliability_summary.md` — ⏳ renderer done, awaiting a full-cache run
- [ ] **Contents per stream:** flag table · **fitness verdict, separate** ✅ *field and renderer done* · span and value count · absence kind if no series · tier · the command
- [ ] **Numbers:** 15 streams, 9 with a series · 14 sources · **21 documented catches, 4 of them in this project's own QC layer**
- [ ] **The four own-code defects, stated plainly:** `flat_line` in observations where seconds were wanted · `rate_of_change` per hour passed as per second (180 K/h, unfireable) · an RLR datum range applied to metric files · `era_step` on means returning "no step" across a 77× break this project documented itself
- [ ] **The line that sells it:** *a null indicts the implementation as well as the hypothesis — and it turned out to apply to the instrument that enforces the standing rules*
- [ ] **Audience:** the sensor team, ASEZA, any lender's independent monitor
- [ ] **Preconditions:** B-6
- [ ] **Done when:** every stream page carries both verdicts, and the regression suite passes

### A-5 · Coastal change chronology

**Status 2026-08-09:** ✅ capability · ❌ artefact — `coastal.gate_d1`/`gate_d2` print the chronology and the 33.00 km feasibility bound; nothing assembles them
- [ ] **Artefact:** `deliverables/coastal/` — annual change rasters + `coastal_chronology.csv` + `coastal_report.md`
- [ ] **Contents:** converted area per year 1984–2026; the flip-flop noise floor; the inland control; the before-after site results
- [ ] **Numbers:** **1.051 km² converted against a 0.134 km² floor = 7.9×** · coastal surface change 23.3% vs a 2.9% inland control · monotone since 1988 · before-after **1.96×, 2.32×, 4.64×**
- [ ] **The feasibility finding, as its own section:** a spatial-control design needs **33.0 km** of coast; Jordan has **29.21 km**. The design cannot exist here by construction — and that generalises to every small-coastline state
- [ ] **⚠ Must state:** why 42 years is load-bearing — the signal clears its noise 7.9× over 43 years and only 1.4× over 12 years of Sentinel-2, which fails the registered bar
- [ ] **Audience:** ASEZA planning, World Heritage state-of-conservation reporting
- [ ] **Preconditions:** B-1
- [ ] **Done when:** the chronology and the feasibility finding are separable sections a reader can use independently

### A-6 · Chlorophyll nowcast, 7 days

**Status 2026-08-09:** ✅ capability · ❌ artefact — skill and calibration are command-backed; **there is no operational daily output** and no `nowcast_today.json`
- [ ] **Artefact:** `deliverables/nowcast/` — `nowcast_today.json` (operational) + `nowcast_validation.md` + the verification log schema
- [ ] **Contents:** value · percentile for the season · calibrated interval · **basis label on every single day**
- [ ] **Numbers:** skill **+0.270 → +0.085** by lead · year-blocked CIs [+0.175, +0.352] and [+0.031, +0.125] · 21/24 and 19/24 years positive · blind days **3.3%** · intervals empirically calibrated 80%→~78%, 95%→~95%
- [ ] **The comparison table that must appear:** raw persistence +0.053, −0.110, −0.252, −0.398 … against shrunk +0.270 … +0.085 on identical days. *Same information, opposite outcome*
- [ ] **The honest framing:** climatology plus shrunk persistence is a standard baseline. The achievement is the scoring, not the method
- [ ] **Must state:** MSE skill against day-of-year climatology, leave-one-year-out, **on log-chlorophyll**
- [ ] **Open item:** confirm the lead-1 pool excludes days where the satellite also observed the target date
- [ ] **Audience:** port, dive operators, desalination intake, aquaculture
- [ ] **Done when:** the operational output runs daily and the validation doc carries the persistence comparison

### A-7 · Desalination discharge — thermal baseline

**Status 2026-08-09:** ❌ capability · ❌ artefact — ⚠ **the only item with no analysis behind it.** No discharge, brine or plume code exists and `NUMBERS.md` has no row for it; the 0.112 K is A-1's number reused. Treat this as a proposal, not a deliverable in progress
- [ ] **Artefact:** `deliverables/discharge/` — pre-discharge baseline rasters + `discharge_baseline.md` + a monitoring protocol
- [ ] **Contents:** thermal field over the discharge zone before the plant operates; detection limit; monitoring cadence; what a plume would look like
- [ ] **Numbers:** **0.112 K** per-pixel precision against a plume typically 1–3 °C above ambient · coverage per month · summer 100% observable
- [ ] **⚠ The physics that must be stated:** brine is denser than seawater and **sinks**. The surface thermal signature is real but partial; **salinity at depth is in-water only and no satellite will ever provide it**
- [ ] **The commercial line:** once the plant discharges, the "before" is gone forever. This artefact cannot be produced retroactively
- [ ] **Audience:** the project company, IFC/EBRD/AIIB/EIB independent monitors
- [ ] **Preconditions:** B-1
- [ ] **Done when:** the baseline is frozen, versioned, timestamped and signed off as pre-discharge

---

## 3. TIER B — The pair. Neither half works alone

### B-8/9 · Marine heatwaves — where and when

**Status 2026-08-09:** ✅ capability · ❌ artefact — `thermal.heatwaves` and `mhw_analysis` produce both halves; nothing writes the pair
- [ ] **Artefact:** `deliverables/mhw/` — `mhw_events.csv` (temporal, ingested) + spatial anomaly rasters (originated) + `mhw_report.md`
- [ ] **Contents:** the event catalogue with dates and intensities; the spatial field at 100 m; an explicit statement of which half came from where
- [ ] **Numbers — temporal, from CRW:** 104 events · 2,296 MHW days · longest **203 d from 2020-08-24** · most intense **3.70 K on 2024-08-28** · Moderate 65 / Strong 32 / Severe 6 / **Extreme 1**
- [ ] **Numbers — spatial, ours:** 100 m, the only source at reef scale
- [ ] **⚠ Why it splits, stated on the artefact:** Hobday's metrics are integrals over consecutive days; our record observes **7.34%** of calendar days. The definition is the obstacle, not the data
- [ ] **The framing:** *neither product does both, and the honest deliverable is the pair*
- [ ] **Preconditions:** A-3 (harmonisation) — the exceedance number depends on it
- [ ] **Done when:** a reader can tell at a glance which number is ours and which is NOAA's

---

## 4. TIER C — Already in hand. Cheap, and two were misfiled as failures

### C-10 · Salinity, historical

**Status 2026-08-09:** ✅ capability · ❌ artefact — the 509 casts are held and loadable via `sources.nmp`; no series extracted to `deliverables/`
- [ ] **Artefact:** `deliverables/salinity/salinity_series.csv` + a one-page note
- [ ] **Contents:** salinity from your own 509 CTD casts, 2004–2018, by station and depth
- [ ] **⚠ The correction to state:** this was filed under "satellite cannot do this" without anyone asking whether we already held it. We do
- [ ] **What it does not do:** real time. That needs an in-water sensor
- [ ] **Why it matters:** brine sinks, so **depth-resolved salinity is the primary discharge signature** and it is in-water only
- [ ] **Done when:** the series is extracted, QC'd through the layer, and the era check applied

### C-11 · Water clarity, historical

**Status 2026-08-09:** ✅ capability · ❌ artefact — `light.gate_a1` prints all of it (over **1,194**, not 1,223 — see the corrected row below)
- [ ] **Artefact:** `deliverables/clarity/secchi_series.csv` + `clarity_trend.md`
- [ ] **Numbers:** **1,194 readings** analysed, 8 stations, 15 years · median 24.0 m · IQR 6.0 m = 25% of median · ⛔ **no clearing trend is demonstrated** — the retired +0.25 m/yr was never computed by any command; the pooled fit is **+0.066 m/yr** and the record **resets −1.97 m** at the 2011 observer boundary, against within-era slopes of +0.287 and +0.239 — `python -m aqaba_chl.light.gate_a1`
- [ ] **⚠ Quote the analysed count, not the raw one.** The NMP record holds **1,223** `Sechi_depth(m)` values; **29 are exactly 0.0 m sentinels and are excluded**, so every statistic above is over **1,194**. 1,223 − 29 = 1,194. Stating 1,223 beside a median computed on 1,194 is a record count doing duty as a sample size — the same class of error as quoting an occurrence count as a species count
- [ ] **⚠ Two further caveats that must both appear:** the trend rests on a hand-read disk with **no independent corroboration** — satellite Kd cannot see it (error bar equals the whole signal) · consistent within-era slopes rule out a step artefact but **not a gradual observer drift**
- [ ] **The useful sentence for ASEZA:** *a satellite cannot measure clarity in this water; your Secchi programme can, and it is showing improvement*

### C-12 · Tide stage at overpass

**Status 2026-08-09:** ✅ capability · 🟡 **artefact exists at the wrong address** — `data/processed/overpass_tide.csv`, 3,372 rows, produced by `sources.tides --write`. Move or copy it under `deliverables/tides/` and write the one-page note; this is the cheapest remaining item on the list
- [ ] **Artefact:** `deliverables/tides/overpass_tide.csv`
- [ ] **Contents:** predicted tide height and phase at every Landsat and Sentinel-2 overpass timestamp
- [ ] **Numbers:** 3,372 overpasses stamped · EOT20 · **11.1 km extrapolation reach, justified by measurement** — M2 spreads 0.78 cm and 1.0 min across the gulf head
- [ ] **What it is for:** a covariate. It tells the coastal and benthic work whether composites are comparable across tide state
- [ ] **⚠ Must state:** EOT20 has no wet cell at the Reserve; the extrapolation is justified empirically, not assumed
- [ ] **Not to be confused with:** the sea-level trend, which fails on coverage — 3 gauges, 0 Jordanian, longest 10 yr with a 38-yr hole

### C-13 · Air–sea flux climatology

**Status 2026-08-09:** ✅ capability · ❌ artefact — ERA5 is ingested and the fitness caveat is documented; no climatology assembled
- [ ] **Artefact:** `deliverables/flux/flux_climatology.csv` + monthly summary
- [ ] **Contents:** net surface heat flux and components, wind, radiation, evaporation
- [ ] **⚠ Fitness caveat, not a flag caveat:** ERA5 flags CLEAN and **every cell over this water is part land**. Well-behaved and wrong for fine coastal work — state both
- [ ] **What it feeds:** thermal interpretation, discharge dispersion context, the flood catalogue

### C-14 · Biodiversity inventory

**Status 2026-08-10:** ✅ capability **UNBLOCKED** · ❌ artefact — `python -m aqaba_chl.sources.water --experiment` prints the whole comparison and **F4 renders**. ⚠⚠ The block was never the missing field: `mask_resolution_experiment` ignored `classify`'s `inside_fine_footprint` and **edge-clamped** the ~5% of records outside the 20 m composite, which is why a rerun looked irreproducible. Fixed; the published `566` returns **exactly**. The artefact itself is still unwritten
- [ ] **Artefact:** `deliverables/biodiversity/species_inventory.csv` + `inventory_note.md`
- [ ] **Numbers:** **1,057–1,629 species over the north stretch — a bracket whose two ends come from two different ROUTES, not two masks, and now from the same box.** ⚠ **Upper, taxonomic: 1,629** of 1,641 species-rank taxa carry OBIS's own `is_marine` flag (99.3%). **Lower, geometric: 1,057** species in water under the **20 m** Sentinel-2 NDWI mask. Both from `python -m aqaba_chl.sources.water --experiment`, over the identical 39,930 records. ⚠ The gulf-wide taxonomic count (**2,225 of 2,237 = 99.5%**, scope `GULF`) is a *different* claim and is no longer a bracket end. The 1.8 km ETOPO mask is **not** an end either; it returns the banned 566 and sits outside
- [ ] **⛔ The 566 figure must never be quoted anywhere.** It is what the **1.8 km ETOPO** clip returns, and the coarse clip deletes 22,145 reef-fish records — the ecosystem it was meant to isolate. ⚠ Do not let it re-enter as a bracket end: an earlier draft of this row credited 1,061 to the 1.8 km mask and 2,225 to the 20 m one, which would have built the artefact on the banned number under a different name
- [ ] **⚠ Occurrence is not abundance.** No trend may be derived. Sampling effort dominates. State this on the artefact, not in a footnote
- [ ] **⚠ The geometry finding as its own line:** a lon/lat box around a narrow gulf is mostly desert — 62.7% of GBIF records in the rectangle are birds. Generalises to every narrow water body

---

## 5. TIER D — The diagnostic. What nobody else sells

### D-15 · Detection limits and the "no" answers

**Status 2026-08-09:** ✅ capability · ❌ artefact — all five closed variables and both impossibilities are command-backed in `NUMBERS.md`; the report itself is unwritten
- [ ] **Artefact:** `deliverables/diagnostic/measurability_report.md` — one page per variable, plus a summary table
- [ ] **Structure per variable:** the question · what was tested · the number · the mechanism · **the instrument that would work instead, with an approximate cost**
- [ ] **The five closed variables and their numbers:**
  - **Oil and surface films** — the 2022 spill that oiled reef was **700 m², 143× below the SAR floor**. No satellite reaches it. → drone survey, shore watch, vessel reporting
  - **Turbidity** — signal **1.16–1.60× the noise floor**; glint removes 67.3% of scenes and **August has zero clear scenes in 9.6 years**. → turbidity meter, a few hundred dollars
  - **Underwater light** — Kd spans 0.023–0.050 m⁻¹ against ±30–40% retrieval error. **The error bar is the entire signal.** Not fixable by implementation → PAR sensors, or the existing Secchi programme
  - **Benthic change** — detection limit **11.2% of the visible area per winter step**; 29.7% of the Reserve is optically visible. → higher-resolution imagery, or in-water survey
  - **Thermal refugia** — land adjacency at **−0.578 K per 100 m** (ρ = −0.705, p = 1.2e-22) over a 350 m reserve. → an instrument whose footprint fits inside 350 m. **In-water loggers do**
- [ ] **The two physical impossibilities, stated as such:** underwater sediment travels as **hyperpycnal flows** — denser than seawater, it sinks and has no surface expression. Brine does the same
- [ ] **The methodological section — this is what makes it credible:** how each null was tested for implementation failure before being recorded. Include the H case: a 0.620 K pattern reproducing at **r = 0.999** would have survived every check except the one written down before the run
- [ ] **Audience:** anyone about to procure marine monitoring. **This is the artefact that saves someone a budget**
- [ ] **Done when:** a reader who has never met you can use it to write a procurement spec

---

## 6. Bundle artefacts — things that combine the above

- [ ] **BUN-1 · The nine-priority scorecard**
  One page. Jordan's nine, current verdict, the number, and the instrument if not from space. Three delivered, one chronology, five closed with a mechanism.
  *Audience: ASEZA, the 2027–2030 management plan.*

- [ ] **BUN-2 · The silent-failure record**
  Twenty-one catches across five external products and this project's own code, four times. Each with what it looked like, how it was caught, and the general rule extracted.
  *This is the credibility artefact. Nothing else you own does this job.*

- [x] **BUN-3 · The source inventory** — ✅ **DONE** as [`docs/source-inventory.md`](source-inventory.md): 14 rows — URL, access method, span, in-box record count, tier, and what each unlocks. Not under `deliverables/`, but it is a thing a person can open

- [ ] **BUN-4 · The pre-registration archive**
  Every registration, timestamped, with its outcome. Four hypotheses killed, one kill reversed, two nulls that a post-hoc reading would have published as findings.
  *This is what makes every other number believable.*

---

## 7. Definition of done — the whole set

- [ ] Every Tier 0 blocker cleared or explicitly deferred with a reason
- [ ] Every artefact regenerable by one command
- [ ] Every artefact carries the five house fields (§0)
- [ ] `NUMBERS.md` lists every quotable figure with its command **and its scope**
- [ ] No figure appears anywhere without its scope
- [ ] The known-answer regression suite runs green
- [ ] `rebuild-log.md` records every component a new variable needed that nothing before it anticipated
- [ ] The three banned figures do not appear: **566 species** · **any Reserve pixel count on the old box** · **"42-year thermal record"** without the processed/archive distinction

---

## 8. Suggested order

```
FIRST     B-6 regression suite · B-1 boundary · B-2 read failures
          then A-4 (QC) and A-3 (harmonisation) — the two that
          need nothing from anyone and travel furthest

SECOND    A-1 · A-2 · A-7   the thermal family, one pipeline
          A-5 · A-6         coastal and nowcast, both already built

THIRD     C-10 · C-12 · C-13   cheap, already held, hours each
          B-8/9                needs A-3 first

FOURTH    D-15  the diagnostic — it summarises everything above
          BUN-1..4  the bundles

OWNER     B-4 GFW token · B-5 Copernicus account
          in parallel throughout
```

**A-3 and A-4 first if anything has to be dropped.** They need nothing from anyone, and one of them is the only thing here with an audience outside Jordan.

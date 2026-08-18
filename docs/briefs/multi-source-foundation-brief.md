# Foundation Brief — Multi-Source Ingestion and the Beyond-the-Nine Variables

**For:** Claude Code, starting from zero context.
**Scope:** Gulf of Aqaba, Jordanian coast, Aqaba Marine Reserve as priority area.
**Purpose:** stop being a satellite project. Become a multi-source measurement layer where satellite is one input among a dozen.

> **Status:** Days 1–3 executed. **§8's definition of done is 6 of 7 complete**; what remains is
> owner action and one deliberate deferral — see §B
> **Last verified:** 2026-08-09, against `python -m aqaba_chl.sources.inventory` and
> `python -m aqaba_chl.qc.report`
> **Owns:** the work order, and — in §A/§B below — what is done and what remains
> **Does not own:** the Gate 1 verdicts ([gate1-new-variables.md](../record/gate1-new-variables.md)) ·
> what each source is ([source-inventory.md](../method/source-inventory.md)) · the demo
> ([mvp-demo-brief.md](mvp-demo-brief.md)) · results ([../RESULTS.md](../../RESULTS.md))
> **Read when:** picking this up in a new session — start at §A, not at §1

---

## §A · STATUS AT HANDOFF — what a new session inherits

**Everything below §0 is the original work order and is preserved unedited**, including two
premises it got wrong (§5 G's "42-year daily thermal record", annotated in place). §A and §B are
the only current-state sections. Where they disagree with the body, §A wins.

### What exists now, with the command that prints it

```text
  aqaba_chl/sources/    14 probes + inventory + licence audit   python -m aqaba_chl.sources.inventory
  aqaba_chl/qc/          6 project checks + 7 QARTOD tests      python -m aqaba_chl.qc.report --write
                         + a 15-stream registry + the report
  aqaba_chl/thermal/     the 42-year archive ingest             python -m aqaba_chl.thermal.archive
                         Variable G, marine heatwaves          python -m aqaba_chl.thermal.heatwaves
                         Variable H, thermal refugia           python -m aqaba_chl.thermal.refugia
  docs/qc/              GENERATED — one reliability page per stream, 15 of them
  docs/method/source-inventory.md    GENERATED — never hand-edit
  docs/record/gate1-new-variables.md Gate 1 verdicts, G–N — now 7 of 7 answered
  docs/record/rebuild-log.md         what each variable needed that nothing before it anticipated
  docs/preregistrations/marine-heatwave-preregistration.md   · docs/preregistrations/thermal-refugia-preregistration.md
```

### The numbers a new session must not re-derive

| Fact | Value | Command |
| --- | --- | --- |
| Sources probed | **14** — 11 ok, 1 empty, 2 blocked | `sources.inventory` |
| Streams quality-controlled | **15** — 9 with a series, 6 with a stated kind of absence | `qc.report` |
| **Argo profiles in the gulf** | **0** of 3,370,703 globally; 1,844 in the wider Red Sea | `sources.argo` |
| **G — Hobday on CRW's daily cell** | **104 events**, 2,296 MHW days, longest 203 d | `thermal.heatwaves` |
| **G — the correction's footprint** | exceedance **37.8% corrected vs 21.1% not — 16.7 pp** | `thermal.heatwaves` |
| **H — the refugia pattern** | 0.620 K sd, r = 0.999 stable, and **CONFOUNDED** at −0.578 K/100 m | `thermal.refugia` |
| OBIS in-box | 57,117 records, 2,166 species | `sources.obis` |
| **Marine species — a BRACKET** | **1,057 – 2,225** | `sources.water` |
| GBIF in-box | 222,136, **62.7% birds** | `sources.gbif` |
| PSMSL | 3 gauges, **0 Jordanian**, longest 10 yr, 38-yr hole | `sources.psmsl` |
| WOD in gulf | 153 casts, **0 CTD, 0 Argo** | `sources.wod` |
| CRW vs our record, anomalies | **−0.043 K** [−0.130, +0.044], n = 283, r = 0.721 | `sources.crw` |
| Tide stage at overpass | **3,372** acquisitions, −0.48 … +0.55 m | `sources.tides --write` |
| ERA5 held | 55 files, 2002–2018, **no gaps** | `sources.era5` |
| Thermal archive | **1,435** scenes (registered rule) / **1,909** (land rule), 1984–2026 | `thermal.archive` |
| **L8 − L9** | **+0.276 K** [+0.102, +0.449] | `qc.cross_sensor` |
| **ETM+ − TIRS** | **−0.811 K** [−1.081, −0.556] | `qc.cross_sensor` |
| TM − ETM+ | −0.078 K [−0.701, +0.309] — spans zero | `qc.cross_sensor` |

### The traps found while doing it — do not re-trip them

1. **A named "regional virtual station" is not a guarantee of location.** NOAA's "Gulf of Aqaba"
   station is ~92 km from the Reserve. Verify a named product's coordinates against your AOI.
2. **A water mask must be finer than the coastal length-scale of the records it clips.** A 1.8 km
   mask deleted 61% of in-water reef-fish records. A "terrestrial fraction" measures the mask.
3. **The 1 km land buffer measures distance from *any non-water pixel*, so SLC-off nodata acts
   like shoreline** and excluded whole Landsat 7 images. `DistanceFrom.LAND` is the alternative;
   `NON_WATER` remains the default because the change is not a no-op.
4. **Silent read-failure handling produced a believable false finding, twice.** Always separate
   *usable* / *rejected on criteria* / *never read*. Measured again on Variable H: **102 read
   failures at 6 workers, 27 at 4.** The band area moved 2.506 → 2.290 km² with them.
5. **A library's units are not your config's units.** `ioos_qc` takes flat-line thresholds in
   *seconds* and rate-of-change in *units per second*; ours were written in observations and per
   hour. The flat-line test flagged **100% of every stream** and nobody noticed until a page
   printed the counts. See ⚠⚠ below.
6. **A bootstrap on a difference of MEANS cannot see a step under a heavy tail.** `era_step`
   reported *"no detectable step"* across the **77×** fluorometer discontinuity this project
   documented itself. The median-based test finds it. Both now run, at every boundary.
7. **A gross range is a property of a DATUM, not of the sea.** PSMSL's RLR band applied to metric
   files failed **275 of 275** values. The band has to come from the station.
8. **Fit both climatologies on the same window, or the baselines are what you are comparing.**
   Landsat-vs-CoralTemp anomalies gave **+0.861 K** with separate fitting windows and **−0.070 K**
   with a shared one. The first looked exactly like a finding.
9. **A partial year at a record's edge is a 404, not a clipped response.** CoralTemp starts
   1985-04-01; a whole-calendar-year request for 1985 returns *404 Not Found* rather than the nine
   months that exist, and the failure looks identical to a variable the server does not carry. It
   cost **eight variable-years** before the window was clamped to the dataset's declared coverage.
10. **A strong, stable spatial pattern can be a gradient in measurement quality.** Variable H's
   refugia map reproduces at r = 0.999 and is monotone in distance from a hot shore. Only the
   pre-registered confound test separates it from a publishable result.

⚠⚠ **Traps 5–7 are all in OUR OWN QC layer**, found on the first run that pointed it at data. The
layer had been "working" since it was written. A tool that has only ever been pointed outward is a
tool nobody has tested — and that sentence was already in `qc/__init__.py` before it came true.

---

## §B · WHAT REMAINS — in the order to do it

⚠ **The §8 definition of done is 6 of 7 complete.** B1–B5 are closed; B6 is partly owner action
and B7 is a deliberate deferral with a stated reason. **The items below are the whole of what is
left**, and none of them is engineering work that a new session is blocked on.

### ✅ B1 · `aqaba_chl/qc/report.py` — CLOSED 2026-08-09

`python -m aqaba_chl.qc.report --write` → **[qc/](../qc/)**, one page per stream, 15 of them.
Each page carries four blocks: what the stream is (role, licence verdict, span), the QARTOD flag
counts **plus the tests deliberately not configured with reasons**, the six project checks each
scored or marked NOT APPLICABLE **with its reason**, and the sentences the stream does not support.

⚠ **Six streams have no series and each says which kind of absent it is** — no token (GFW), no
time axis (Atlas), never ingested by decision (FAO), genuinely zero (Argo), held in the wrong
shape (GLORYS). Four different next actions; never one "no data" row.

### ✅ B2 · QARTOD on every stream — CLOSED 2026-08-09

Thirteen per-stream configurations, six `ioos_qc` tests plus **multi-variate (manual test 12),
which `ioos_qc` does not ship and is therefore ours and labelled as ours everywhere**. The
climatological test is wired with a self-fitted day-of-year envelope whose limits are printed
beside the counts. ⚠ `checks.drift()` remains `[untested]` until in-water data exists — unchanged
and correct.

⚠⚠ **Pointing it at data found four faults in the layer itself.** See §A traps 5–7 and
`RESULTS.md` §2.30a. That is the single most valuable output of this item.

### ✅ B3 · Variable H — RUN 2026-08-09, and it FAILS as CONFOUNDED

Registered in [thermal-refugia-preregistration.md](../preregistrations/thermal-refugia-preregistration.md) before any
scene was read. The pattern is 0.620 K, reproduces at **r = 0.999**, and is **monotone in distance
from a hot desert shore** (−0.578 K per 100 m, p = 1.2e-22). Measurement quality, not water.

⚠⚠ **Do not "fix" this by picking a distance threshold.** The registration reports the census at
four distances precisely so that nobody chooses one after seeing the map. What would make H
answerable is an instrument whose footprint fits inside a 350 m band — no free satellite has one.

### ✅ B4 · The five missing rows — CLOSED 2026-08-09

| Source | Verdict |
| --- | --- |
| **CORA / Argo** | **0 profiles in the gulf**, measured against the GDAC index, with the Red Sea's 1,844 as the control. The WOD PFL figure agreed and *was never evidence* |
| **GLORYS** | 8.1 km measured **from the held file** — 3.1 cells across the gulf. No stream to QC |
| **NMP / IUI Eilat** | 509 casts held; the break re-measured from our own copy (medians 9.68 → 0.32 → 0.13). Era-split check now runs on its QC page |
| **Allen Coral Atlas** | 763 polygons, no time axis, licence still **UNVERIFIED** |
| **FAO FishStatJ** | **not ingested, by decision** — and the row records the decision |

### ✅ B5 · Variable G — RUN 2026-08-09. The definition fails before the data does

The −0.811 K correction is applied and `chain()` **refuses at runtime** to accumulate across an
open boundary rather than caveating one. Then Hobday's own definition is the obstacle: its metrics
are integrals over consecutive days and our record observes **7.34%** of them.

**The product is the pair** — CRW says *when* (104 events, 2,296 MHW days, longest 203 d), ours
says *where* at reef scale, and neither does both. ⚠ The correction's footprint is **16.7 pp** of
exceedance; that is the concrete form of this section's original warning.

### ⚠ B6 · What is left, and who it belongs to

| Item | State | Owner |
| --- | --- | --- |
| Read failures in the archive | **⚠ STILL OPEN.** `thermal.archive --append` has not been re-run; H's rerun showed the failures are **throttling** (102 → 27 at 4 workers), so lower `--workers` before re-running | engineering, ~1 h |
| NUMBERS / RESULTS rows | ✅ **DONE** — NUMBERS §5b(ix), §5c, §5d; RESULTS §2.30–§2.32 | — |
| **ERA5 1940–present** + 2 m temp, dewpoint, downwelling solar, evaporation | not pulled. Precipitation stays superseded by CHIRPS | CDS queue |
| **Variable K** | 🔒 blocked on a free GFW token | **owner action** |
| **Variable M** | PASS-as-context, still never ingested or served | engineering, small |
| **CORA itself** | unchecked — needs a Copernicus account. It ingests Argo so it cannot contradict the zero, but its own row is unevidenced | **owner action** |
| **Licences: PSMSL, Atlas, NMP** | three UNVERIFIED rows. None blocks research; **all three block a paid deliverable** | **owner action** |

### ⏸ B7 · Gates 2–4 — deferred, and the reason is not "no time"

The survivors were to be J as a bracket, I's tide covariate, and G. After B5 and B3:

- **G does not reach Gate 2 from our record.** Gate 2 asks *can we see it* — the G1b cadence gate
  already answered no for the event metrics, and CRW's side needs no Gate 2 because it is
  somebody else's calibrated product served as context.
- **H does not reach Gate 2 either**, and for a stronger reason: its Gate 1 pattern is confounded.
- **J and I's covariate are both already at their honest ceiling.** J is an inventory with a
  stated bracket and is forbidden from becoming a trend; I's tide stage is a covariate, not a
  product, and Gate 4 has nothing to score it against.

⚠ **So Gates 2–4 are not "pending" — they are mostly inapplicable, and saying "pending" would
imply work that would produce something.** The one place they genuinely apply is **Variable M**
(serve CRW's larval connectivity) and any variable the sensor team's data unlocks.

---

## 0. Read first

1. **`RESULTS.md` is canonical.** Nothing here overrides a number a command prints.
2. **`decisions.md` rules apply unchanged.** In full:
   - Score every predictive claim against day-of-year climatology, never raw R²
   - Cross-validate **blocked by year**, never random
   - Register any search over thresholds, lags or hyperparameters **before** running, and price it into a permutation test
   - **Split by year or era** before believing any pooled statistic
   - **A null indicts the implementation as well as the hypothesis**
   - A step is not itself evidence of an artefact; an unexplained step with no within-era slope is
   - **A matchup count estimated from a different product is not a matchup count**
   - **Check temporal ordering** before believing an event-response result
   - **Before believing a spatially clustered result, test whether the clusters coincide with where measurement quality is lowest**
   - **When two routes to the same quantity exist, compute both and compare**
   - Never accept a declared CRS without an independent geometric check
   - **A number is real only if a command prints it**
   - Report failed tests in the same document as successful ones

**Fifteen silent data failures have been found so far, three of them in our own code. Assume the sixteenth exists in whatever you open next.**

---

## 1. Why this brief exists

Eight variables have been tested. Two originate as calibrated products (chlorophyll, sea temperature), one as a chronology (coastal change), five returned quantified negatives with named mechanisms.

That is a satellite portfolio. It is also a dependency: another team is building autonomous in-situ sensors covering depth, temperature, turbidity, PAR, imagery, hydrophone, sediment traps, currents, salinity, dissolved oxygen and pH. If our only inputs are satellites and their sensors, we are downstream of them.

**The fix is not to compete with sensors. It is to have many sources.** There is a large body of free, open, immediately downloadable data for this basin that we have never touched. This brief ingests it.

### The three roles — keep them distinct in every output

```
ORIGINATE      we produce the measurement ourselves
               thermal · chlorophyll · coastal change · marine heatwaves · QC

INGEST + ADD   someone else measures; we quality-control it, fuse it with our
               layers, and produce something neither source has alone
               ERA5 · CRW · OBIS · PSMSL · AIS · robot-team streams

SERVE AS       we present somebody else's number, attributed, as context
CONTEXT        Allen Coral Atlas · NMP Eilat coral & fish series
```

**Tier 2 is the business model.** It is exactly what we would do with the robot team's data — which is precisely why they do not own us.

---

## 2. The variable-agnostic gate rule — applies to everything below

Every new variable passes the same gates before any claim is made. This has now caught six variables and cost nothing when it did.

```
GATE 1  DOES IT EXIST HERE?        cheap · hours · run first, always
        Does the quantity vary? Is the record long enough?
        Is there anything to detect?
        → Turbidity died here. Secchi passed here.

GATE 2  CAN WE SEE IT?              coverage, resolution, geometry
        Usable observations per year, per month. Gap distribution.
        Pixels or stations across the area of interest.
        → Report PER MONTH. An annual number hid the summer glint hole.

GATE 3  IS THERE GROUND TRUTH?      validation route, or Layer 1 only
        Count matchups against the REAL product, not a proxy product.
        → The Kd projection of 54 was actually 12. New rule came from this.

GATE 4  DOES IT BEAT THE BASELINE?  skill against climatology, blocked by year
        → Kd died here: correlation real, skill −1.43.
```

**Nothing is built before its Gate 1 reports.** Two variables cost time by building first. Do not make it three.

**And log the rebuild.** Gate D taught us that what must be rebuilt per variable is *not predictable from the previous variable* — glint detection and 10 m shoreline masking decided the turbidity outcome and were on neither list. Keep a running `rebuild-log.md` of components each new variable required that nothing before it anticipated. That log is a commercial asset: it is the evidence that Layer 1 can be fixed-price and Layer 2 cannot.

---

## 3. Sources to ingest — Tier 1, do these first

All free. All downloadable. No permission requests, no institutional access, no waiting.

### 3.1 ERA5 — atmospheric reanalysis *(Copernicus CDS, free account)*

Hourly, 0.25°, **1940 to present**. Already partly configured in `aqaba_chl.ingest.era5_aux`.

Pull for the Aqaba box: 10 m u/v wind, the four surface heat-flux components, 2 m temperature, dewpoint, surface solar radiation, evaporation, and **total precipitation** (the flood catalogue needs it).

**Unlocks:** air–sea heat flux climatology · the wind-window analysis for SAR · wind-dependent skin/bulk correction for the thermal validation · dispersion context for discharge · the flood-event catalogue.

⚠ CDS has been unreliable — jobs queue for hours. Submit and use a waiter; do not poll.

### 3.2 NOAA Coral Reef Watch — *no account at all*

There is a **dedicated Gulf of Aqaba regional virtual station**. Free, daily, 5 km, v3.1. Products: SST (CoralTemp), SST anomaly, Coral Bleaching HotSpot, **Degree Heating Weeks**, single-day and 7-day Bleaching Alert Area, a marine heatwave product, **Thermal History**, **Larval Connectivity**, and a 4-month bleaching outlook.

**Unlocks:** an independent thermal cross-check on our own 42-year Landsat record — two routes to the same quantity, per the standing rule · DHW and bleaching-alert reporting without building it · larval connectivity we cannot compute ourselves.

⚠ 5 km cannot resolve a 350 m reserve. **This is context and cross-validation, not a reserve-scale product.** Our 100 m record is the reserve-scale one. Say which is which every time.

### 3.3 OBIS and GBIF — biodiversity occurrence *(free, open APIs)*

Query the Aqaba/Gulf of Eilat bounding box. Known holdings include a Red Sea fish checklist recording **797 species from the Gulf of Aqaba** out of 1,207 Red Sea species, and an Eilat marine-invasive-species dataset. OBIS also publishes a full-dataset GeoParquet mirror for programmatic access.

**Unlocks:** species inventory · invasive-species tracking · a biodiversity baseline for World Heritage reporting.

⚠ **Occurrence is not abundance.** These records say a species was observed somewhere, sometime. They do not give biomass, density or cover. Never present an occurrence count as an abundance trend — sampling effort dominates.

### 3.4 PSMSL / GLOSS — sea level *(free)*

Check for an Aqaba/Eilat tide-gauge station. Report record length, gaps, and whether it still reports.

**Unlocks:** sea-level trend · tidal harmonics · extreme water levels · a tide-stage covariate for the benthic and coastal work, where composites may not be comparable across tide states.

### 3.5 Global Fishing Watch / AIS — vessel activity *(free, API key on registration)*

Aqaba is Jordan's only port and handles fuel.

**Unlocks:** vessel traffic density · anchoring pressure near the reserve · a pollution-risk proxy where direct detection failed (real local spills are ~143× below the SAR detection floor) · ballast-water and biofouling introduction risk, which links to the invasive-species records above.

### 3.6 World Ocean Database — historical profiles *(NOAA NCEI, free, no account)*

Roughly 16 million casts globally, 1772 to present. Query the Aqaba box with WODselect.

**Unlocks:** possible extension of the CTD record beyond our own 509 casts · independent historical salinity and temperature · additional thermal matchups (n = 18 is currently what leaves the cool-skin offset unresolved).

⚠ Coverage for this gulf may be thin. **Report the actual count; do not assume.**

### 3.7 Copernicus Marine in-situ (CORA) and Argo *(free account)*

**Unlocks:** regional Red Sea context.

⚠ **Argo floats do not operate inside the Gulf of Aqaba** — it is at most 25 km wide and drifting profilers are not retained. Red Sea context only. Verify rather than assume, and report the actual float count inside the box, which may well be zero.

### 3.8 GLORYS / Mercator reanalysis *(Copernicus Marine, already held)*

⚠ At 1/12° (~8 km) this is **too coarse for the gulf interior**. Boundary and context only. Do not present it as a local product.

---

## 4. Sources to ingest — Tier 2, after Tier 1 reports

### 4.1 Israel NMP / IUI Eilat and IOLR/ISRAMAR

Open, downloadable meteorological, oceanographic and ecological time series for the **same enclosed basin**, beginning 2004: SST, coral cover and density, fish community, sea-urchin populations, nutrients.

**Unlocks:** the longest continuous ecological record for this water · independent SST cross-check · coral and fish context we cannot originate.

⚠ **Two constraints, both binding.**
- We already documented an undisclosed fluorometer discontinuity in this record — at least two breaks, one rolling out station by station over eleven months, with exact zeros recorded as measurements. **Any variable drawn from it gets the era-split check before use.**
- The record is Israeli. Downloading an open published dataset is not outward contact and does not conflict with the project's standing decision. But in any Jordanian-facing output, cite it as **open regional scientific data** and imply no relationship. Coral and fish series from it are **context**, explicitly labelled, never presented as Jordanian measurements.

### 4.2 Allen Coral Atlas *(free; Earth Engine account for full access)*

Global shallow-reef benthic and geomorphic habitat at 5 m, plus global seagrass layers for 2019–2020 and 2023–2024.

**Unlocks:** habitat baseline · the seagrass finding.

⚠ Already established: the Atlas's seagrass class over the **entire Jordanian coast is 2 polygons totalling 800 m²** — against the one ecosystem UNESCO rated *Fair*. That is a documented gap in the world's reference product sitting exactly on Jordan's flagged weakness. **It is a finding about the Atlas, not a measurement of Jordan's seagrass.** Say it that way or be corrected.

### 4.3 FAO FishStatJ, Saudi GASTAT

Regional fisheries and aquaculture statistics. Jordan's own marine fishery is negligible — roughly 27 km of coast dominated by a port. **Regional context only.**

---

## 5. New variables — gate each one

Ordered by expected value. Each gets Gates 1–4. Report pass or fail with the mechanism named either way.

### G — Marine heatwave metrics ← **highest value, fully ours**

~~We hold a 42-year daily thermal record at 100 m. Nobody else does.~~ **Superseded premise — do
not quote.**

> ⚠⚠ **CORRECTED 2026-08-08 — this premise was wrong, and the brief is kept as written rather
> than edited.** The 42 years are an **archive census** (Gate B2's count of scenes in the STAC
> catalogue), not a processed series. What existed as temperatures on disk when this brief was
> written was **2013-04-08 to 2026-07-24, Landsat 8 and 9 only**. The archive is real and nobody
> else holds it at this resolution — but it had to be *processed* before G could start, and that
> is bulk ingest, not a gate. See ``aqaba_chl/thermal/archive.py`` and RESULTS.md §2.29d.
>
> **The honest external sentence:** *the coastal chronology is 42 years; the thermal series is
> 13 years processed with 42 years available in archive.* The coastal 42-year claim is unaffected
> and stands.

Implement the **Hobday et al. (2016)** hierarchical definition: events against a seasonally varying 90th-percentile climatology, characterised by duration, mean/max/cumulative intensity, onset and decline rate, frequency, and total MHW days. Open implementations exist (`marineHeatWaves` in Python, `heatwaveR` in R) — **use them rather than reimplementing**, and cross-check our output against theirs on the same input.

Also compute Degree Heating Weeks from our own record and **cross-check against NOAA CRW's 5 km DHW** for the same dates. Two routes to the same quantity. Where they disagree, the reason is a finding.

⚠ **Cross-sensor consistency first.** The 42 years span TM (120 m), ETM+ (60 m) and TIRS (100 m). Overlapping operational periods exist — Landsat 5 with 7 from 1999, 7 with 8 from 2013, 8 with 9 from 2021 — so each step can be cross-calibrated on shared observations. Do this **before** computing any long-term trend, and apply the era-split check at each instrument boundary. Unlike the fluorometer, this one is fixable, because the overlap exists.

**Context for framing:** the Gulf is characterised in the literature as a globally significant coral thermal refuge, but that narrative is under pressure — recent years have produced record heat accumulation and the gulf's first recorded bleaching. A rigorous 42-year MHW climatology at reef resolution is therefore both novel and timely. **Verify current published figures before quoting any of them.**

### H — Thermal refugia mapping ← **fully ours**

Which parts of the reserve run consistently cooler, and how stable is that pattern? Uses the same record plus the 0.112 K per-pixel spatial noise floor already measured.

⚠ **Re-derive against the gazetted reserve polygon.** Every earlier gate used an 84.9 km² stretch box while the gazetted marine area is 2.713 km². The pixel counts in B1/B2/D1 are all scoped wrongly and must be corrected before any reserve-specific claim.

### I — Sea level and tides ← **fully ours, cheap**

Gate 1: does a usable Aqaba record exist, how long, how complete? Then trend, harmonics, extremes.

**Also produces a covariate the other variables need** — tide stage at acquisition time, for checking whether coastal and benthic composites are comparable.

### J — Biodiversity baseline ← **fully ours, cheap**

OBIS/GBIF occurrence for the box. Species inventory, temporal coverage, taxonomic breadth, invasive records.

⚠ **Occurrence, not abundance.** Effort-corrected at best. Any apparent trend is far more likely to be sampling effort than ecology. State this on the output itself, not just in the notes.

### K — Vessel traffic and anchoring pressure ← **fully ours**

Traffic density, spatial distribution relative to the reserve, temporal trend. Frame as **pressure and risk**, never as impact — we are not measuring damage.

### L — Air–sea flux climatology ← **fully ours**

From ERA5. Feeds the thermal work, the discharge dispersion context, and the flood catalogue.

### M — Larval connectivity ← **ingest and serve**

NOAA CRW publishes it. We cannot compute it. Serve it attributed, with its resolution stated.

### N — Coral cover and reef fish ← **context only, be strict**

The NMP series is **Eilat, not Jordan**. The Atlas is a snapshot, not a series. DeepReefMap is open-source but needs imagery we do not have.

**What may be claimed:** regional context, clearly attributed.
**What may not:** any statement about Jordanian coral cover or fish abundance.

This is the row where overclaiming is most tempting and most damaging. If the robot team's imagery arrives, this becomes originate-able — and that is a genuine, honest reason to work with them.

---

## 6. The quality-control layer ← **build this regardless of everything above**

This is the single most defensible thing in the project, and an experienced operational forecaster independently identified it as the field's real gap.

Implement **QARTOD** (NOAA IOOS) tests using the community `ioos_qc` library rather than writing our own: gross range, spike, rate of change, flat line, climatological, and multi-variate checks. Apply them to **every ingested stream** — ERA5, CRW, OBIS, PSMSL, AIS, the NMP record, our own products, and any robot-team feed that arrives.

Add on top, from what this project has already learned the hard way:
- **Era/step detection** with the within-era slope test — a step alone is not an artefact; a step with no within-era slope is
- **Two-routes cross-check** as a first-class function — where two independent sources give the same quantity, compute both and report the disagreement
- **Sentinel-value detection** — the 29 Secchi zeros, the OPeNDAP all-zero arrays, the exact zeros in the fluorometer record
- **Grid-versus-instrument resolution check** — products are routinely delivered on a finer grid than the instrument resolves and nothing in the file says so
- **Declared-CRS verification** against an independent geometric reference
- **Sensor drift and biofouling detection** — the failure mode any in-water deployment will have, and the reason the sensor team needs us

**Output: a one-page measurement-reliability report per stream.** That artefact is the product.

---

## 7. Build order

```
DAY 1 — ingestion, no analysis
  [ ] ERA5 full variable set submitted (waiter, do not poll)
  [ ] NOAA CRW Gulf of Aqaba station — pull and cache
  [ ] OBIS + GBIF box query — report record count and span
  [ ] PSMSL — does an Aqaba gauge exist? report or state not found
  [ ] World Ocean Database — WODselect the box, report cast count
  [ ] AIS/GFW — register, confirm coverage
  For each: a source-inventory row with licence, span, and record count.
  NO analysis until the inventory is written.

DAY 2 — Gate 1 on the new variables
  [ ] G  marine heatwaves — cross-sensor calibration FIRST
  [ ] I  sea level — record exists and is usable?
  [ ] J  biodiversity — how many records, what span?
  [ ] K  vessel traffic — coverage adequate?
  Report each pass/fail before building anything.

DAY 3 — the QC layer
  [ ] ioos_qc wired to every ingested stream
  [ ] the five project-specific checks from §6 added
  [ ] one measurement-reliability report generated per stream

THEN — Gates 2–4 for whatever survived
  [ ] plus the outstanding boundary correction (B1/B2/D1 vs gazetted polygon)
```

---

## 8. Definition of done

- [ ] `source-inventory.md` — one row per source: URL, licence, access method, span, record count for the Aqaba box, and what it unlocks
- [ ] Gate 1 reported for every variable in §5, pass or fail, with the mechanism named
- [ ] Cross-sensor calibration completed and documented before any 42-year trend
- [ ] QC layer running on every stream, with a reliability report per stream
- [ ] `rebuild-log.md` — components each new variable needed that nothing before it anticipated
- [ ] Boundary correction applied to B1/B2/D1
- [ ] `RESULTS.md` and `NUMBERS.md` updated with a source command per figure

---

## 9. What may NOT be claimed

- **Not** any variable before its Gate 1 reports
- **Not** Jordanian coral cover or reef fish abundance — the ecological series is Eilat, and occurrence is not abundance
- **Not** a reserve-scale claim from NOAA CRW — 5 km cannot resolve 350 m
- **Not** a local product from GLORYS — 8 km cannot resolve a 25 km gulf
- **Not** any reserve-specific number until the gazetted-boundary correction is applied
- **Not** a 42-year thermal trend before cross-sensor calibration
- **Not** an abundance trend from occurrence records
- **Not** vessel traffic as impact — it is pressure and risk
- **Not** the Atlas seagrass figure as a measurement of Jordan's seagrass — it is a gap in the Atlas
- **Not** a relationship with the NMP's operators. Open data, cited as open data

---

## 10. Framing note

The goal is not to collect more variables for their own sake. It is that **the robot team becomes one source among a dozen rather than a bottleneck** — and that every source, theirs included, passes through our quality-control layer before it means anything.

They provide real time and depth. Nobody else can.
We provide history, space, and the check that says whether any of it can be trusted. Nobody else does.

Both statements should be true when this brief is finished.

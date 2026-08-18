# Gate 1 register — the beyond-the-nine variables

> **Status:** **7 of 7 answered as of 2026-08-09** — G and H both ran, and both returned a
> negative with a named mechanism. I and J were CORRECTED 2026-08-08 after the first pass used
> the wrong product and the wrong geometry  
> **Last verified:** 2026-08-09, against `python -m aqaba_chl.sources.inventory`  
> **Owns:** the Gate 1 verdict for variables G–N, and the mechanism behind each  
> **Does not own:** what each source *is* ([source-inventory.md](../method/source-inventory.md)) · Gates 2–4 ·
> the plan ([multi-source-foundation-brief.md](../briefs/multi-source-foundation-brief.md) §5)  
> **Read when:** before building anything on G–N, and before quoting any of them

**Nothing below Gate 1 may be built until its Gate 1 reports.** Two variables in this project
cost days by building first. A verdict of NOT RUN is not permission.

## The verdicts

| Var | Variable | Gate 1 | Mechanism |
| --- | --- | --- | --- |
| **G** | Marine heatwave metrics | ❌ **FAIL from our record**, ✅ **PASS from CRW's** | Hobday's metrics are integrals over **consecutive days**; Landsat observes **7.3%** of them. CRW's daily grid carries the definition and cannot resolve the reef |
| **H** | Thermal refugia mapping | ❌ **FAIL — CONFOUNDED** | a strong (0.620 K) and near-perfectly stable (r = 0.999) pattern that is **monotone in distance from a hot desert shore**, −0.578 K per 100 m. Measurement quality, not water |
| **I** | Sea level — **trend** | ❌ **FAIL** | no record long enough: 3 gauges, longest 10 yr, a 38-yr hole, no Jordanian gauge |
| **I** | Sea level — **tide stage** | ✅ **PASS via EOT20**, corrected | PSMSL was the wrong *product*; a global tide model needs no gauge. 3,372 overpasses stamped |
| **J** | Biodiversity baseline | ✅ **PASS as a bounded inventory**, ❌ FAIL as a trend | corrected: the count is a *bracket*, 1,057–1,629 marine species over the north stretch, not a point estimate |
| **K** | Vessel traffic | 🔒 **BLOCKED** | free GFW token not held — coverage unknown, nobody has looked |
| **L** | Air–sea flux climatology | ✅ **PASS for 2002–2018** | 2014 recovered — it was a failed request, not a gap. 55 files, no holes. The brief's 1940– span is a separate pull |
| **M** | Larval connectivity | ✅ **PASS as context only** | NOAA publishes it; we cannot compute it and must not imply we did |
| **N** | Coral cover and reef fish | ❌ **FAIL for Jordan** | the only series is Eilat; the Atlas is a snapshot, not a series |

## I — sea level and tides: FAIL, and the two halves fail for different reasons

Both verdicts come from `python -m aqaba_chl.sources.psmsl`.

### Half one — the trend. No record long enough exists, and there is no Jordanian gauge at all.

```text
  PSMSL gauges inside GOA_FULL ................ 3      all Israeli
  PSMSL gauges on the Jordanian coast ......... 0      ← the finding
  1022  EILAT ........... 1962–1971   10 yr   ⚠ METRIC ONLY — no RLR datum
  2148  EILAT NORTH ..... 2010–2013    4 yr     RLR
  2149  EILAT SOUTH ..... 2011–2019    9 yr     RLR
                          └─ 1971–2010: a 38-year hole ─┘
```

Longest single record: **10 years**, against a conservative 30-year floor for a local sea-level
trend. The verdict does not depend on the exact floor — 20, 30 and 60 all give the same answer.

⚠ **The fragments cannot be spliced.** Station 1022 is in PSMSL's metric list and *not* in its
RLR list, meaning no established datum continuity. Joining it to 2148/2149 to manufacture a
57-year record is the obvious move, it would produce a plausible trend, and it would be
meaningless. This is the temptation the probe's `⚠ METRIC ONLY` label exists to interrupt.

### Half two — the tide-stage covariate. ✅ SOLVED, and PSMSL was never the right source.

**Corrected 2026-08-08.** The original entry stopped at "PSMSL cannot supply this", which was
true and incomplete: a monthly mean has had the tidal signal averaged out of it by construction,
but the requirement never needed a local gauge at all. A global barotropic tide model predicts
height at any coordinate and any instant. `python -m aqaba_chl.sources.tides --write`

```text
  model          EOT20 (Hart-Davis et al.), CC-BY, open, NO registration — 2.3 GB
                 FES2014 / FES2022 / TPXO9 all sit behind an AVISO or OSU account
  resolution     0.125 deg = 13.9 km   ⚠ NO WET CELL AT THE RESERVE
  nearest wet    29.375 N, 34.875 E — 11.1 km away
  covariate      3,372 acquisitions stamped: Landsat 491 · Sentinel-2 1,502 · Sentinel-1 1,379
  tide range     −0.48 to +0.55 m, sd 0.21 m
```

⚠⚠ **The number only exists because we asked the model to extrapolate.** With
`extrapolate=False`, pyTMD returns a masked value for **every single timestep** at the Reserve.
Every output row carries an `extrapolated` column that is `True`.

**What licenses the 11 km reach is a measurement, not a hope.** The tide at the head of this gulf
is a co-oscillation with the Red Sea, so it is spatially near-uniform — across the model's wet
cells over 28.5–29.5 N, M2 amplitude spreads **0.78 cm** and M2 phase has a circular sd of
**0.47° = 1.0 minute**. ⚠ That holds for the constituents that carry the signal (M2, S2, N2, K1,
K2) and **not** for the minor ones: 2N2, J1, M4 and S1 spread 30–150 minutes of phase, though at
0.2–4 cm amplitude they contribute little. Never quote the uniformity claim for a minor
constituent.

⚠ **A covariate, not a correction.** Nothing adjusts a composite; this supplies the column that
lets "are these composites comparable" be answered with a number.

⚠ Landsat coverage is **2013– only**, because the acquisition table is the thermal scene census
(L8/L9). The 1984–2012 acquisitions are not in a processed table, so the covariate does not yet
reach the early coastal composites.

## J — biodiversity: a BRACKET, not a point estimate

**Corrected 2026-08-08.** The first pass reported 2,166 species over a lon/lat box and flagged
GBIF's bird contamination. Two routes were then run properly — a taxonomic filter and a
water-mask clip — and they disagree so much that the honest output is an interval.

### Route A — taxonomic. OBIS is already marine, and the suspicion was wrong.

OBIS `/checklist` carries per-taxon `is_marine` / `is_terrestrial` flags, so this is exact:

```text
  taxa returned                3,618        records 57,117
    is_marine                  3,433        records 56,012   = 98.1% of all records
    is_terrestrial-flagged       277        records  8,188   (flags overlap: mostly bacteria)
  species, accepted rank       2,237
  species marine-or-brackish   2,227
  species marine only          2,225        = 99.5% of all species
```

**So the marine filter changes OBIS by 0.5% on species.** The hypothesis that the 2,166 figure was
"almost certainly inflated by terrestrial records" is **not supported** — OBIS's curation already
did that work. What terrestrial records it does carry are overwhelmingly bacteria flagged as both.

### Route B — geometry. And here the answer depends entirely on the mask's resolution.

`python -m aqaba_chl.sources.water`

```text
  clipped to an ETOPO ~1.8 km water polygon
    OBIS   57,117 -> 24,344 records (−57%)   2,166 -> 1,351 species (−38%)
    GBIF  222,136 -> 34,327 records (−85%)
```

⚠⚠ **That clip is badly over-strict, and the decisive test says so.** The identical 39,930 OBIS
records inside the fine mask's footprint, run through two masks that differ only in resolution:

```text
  ETOPO   ~1.8 km   32.6% of records in water     566 species
  S2 NDWI    20 m   93.1% of the SAME records     1,057 species
  -------------------------------------------------------------------
  24,390 records (61.1%) are water at 20 m and land at 1.8 km
  491 species lost to mask coarseness alone
  what it deletes: Teleostei 22,124 · Gastropoda 286 · Malacostraca 256 · Hexacorallia 152
```

**Reef fish. The mask deletes the ecosystem it was meant to isolate**, because marine biodiversity
here lives in the first hundred metres of water and a 1.8 km cell puts all of that on land.

### The verdict

```text
  marine species in the gulf:  1,061  ──────────────  2,225
                               fine-geometry          taxonomically marine,
                               (north stretch only)   geometry unfiltered
  DO NOT QUOTE:  566 (coarse geometry) — outside the bracket, an artefact of mask resolution
```

**A "terrestrial fraction" is a property of the mask until the mask is fine enough.** With an
adequate 20 m mask the terrestrial fraction over the northern stretch is **7.0%**, not 67%.

### What still passes, and what still fails

**What fails, and it is not close.** Any time series. Occurrence records say *a taxon was seen
here once*; they carry no biomass, density or cover, and the dominant signal in the count is when
a taxonomist visited. The foundation brief forbids the abundance trend by name and this gate
confirms there is no way around it with these data.

⚠ **The GBIF number is a worked example of why the box is not the ecosystem.** 63% of records in
a rectangle drawn around this gulf are birds — the northern end is one of the world's great
migration bottlenecks, and a lon/lat box around a 5–25 km-wide gulf is mostly desert. Quoting
222,136 as a marine biodiversity figure would be wrong by roughly a factor of four before any
ecology is discussed. **This is the spatial-clustering rule in a new costume: check what the
region contains before believing a count over it.**

⚠ **No row here is a Jordanian figure.** `GOA_FULL` spans four countries' waters and `GOA_NORTH`
still spans two.

## The CRW cross-check — corrected, and the correction found a licence problem

**The first pass used the wrong product.** It measured the *virtual station* — a fixed-point
convenience product centred at 28.60 N, ~92 km from the Reserve, publishing polygon min/max with
no mean — and concluded the cross-check could not be done like-for-like. Both facts about the
station are true and still stand. The conclusion was an artefact of product choice: **NOAA also
publishes the gridded 5 km CoralTemp/DHW/HotSpot/BAA suite**, which can be sampled at the
Reserve's own coordinates. `python -m aqaba_chl.sources.crw`

### What statistic the gridded product actually provides

Read off the dataset's own `summary`, before differencing anything:

```text
  CoralTemp v1.0 — a single daily value per cell.  NOT a min/max.  ✅ that problem is fixed.
  BUT it is a NIGHT-ONLY analysis, blended from three sources with two seams:
     1985–2002   UK Met Office OSTIA night-only REANALYSIS
     2002–2016   NOAA/NESDIS reprocessed geo-polar blended night-only
     2016–       NOAA/NESDIS operational NRT geo-polar blended night-only
```

⚠ **So a second, larger estimand mismatch replaces the first.** Our Landsat record is a ~08:11 UTC
*daytime* overpass. This project has already measured a **+2.161 K time-of-day artefact** against
the pier (NUMBERS.md §5). Differencing a daytime skin temperature against a night-only analysis
measures the diurnal cycle, not a bias — so `qc.checks.two_routes` is given both estimand labels
and **refuses the absolute comparison outright**.

### The comparison that is honest, and it agrees

Both products converted to anomalies against their **own** day-of-year climatology, then compared:

```text
  n = 283 same-day pairs, 2013-04-08 → 2025-12-20
  Landsat anomaly − CoralTemp anomaly = −0.043 K   95% CI [−0.130, +0.044]   SPANS ZERO
  anomaly correlation r = 0.721
  (raw absolute difference +0.138 K — reported, deliberately NOT interpreted)
  ⚠ 2013-2025 cached in full; the 2026 chunk 404s for all four variables. ERDDAP returns
    "Not Found" rather than clipping when the requested end date (2026-12-31) runs past the
    dataset's coverage (2026-08-06) — so an over-long range fails outright instead of returning
    what exists. Clamp the request to time_coverage_end.
```

**Two independent routes to sea-surface temperature at the Reserve agree on departures to within
0.05 K with a CI spanning zero.** That is a genuine positive cross-validation and it is the first
one this project has for the thermal record.

⚠⚠ **AND THE LICENCE IS NOT WHAT THE INVENTORY SAID.** The 1985–2002 portion is Met Office OSTIA
under **"pure academic research only, with no commercial or other application"**, a five-year use
limit and a reproduction-licence form. Post-2002 is open GHRSST/NOAA. "US Government work — public
domain" is right for the recent record and **wrong for the first seventeen years**. Any commercial
deliverable using CRW must start at 2002.

⚠ The Reserve's CRW cell spans 34.95–35.00 E, so its eastern half is inland Jordan. CoralTemp
still publishes a value there — a blended analysis over a part-land cell.

## K — vessel traffic: BLOCKED, which is not the same as empty

`python -m aqaba_chl.sources.gfw` reports HTTP 401 against a reachable gateway with no token in
`$GFW_API_TOKEN`. **Coverage of this box is unknown — nobody has looked.** The registration is a
free form.

⚠ Two things to settle *before* building, not after. The licence on most GFW API products is
**CC BY-NC**, which a commercial deliverable cannot use as-is. And when it is unblocked the
framing is **pressure and risk, never impact** — AIS records where vessels were, not what they
damaged.

## L — air–sea flux: the hole was a failed request, and it is closed

**Corrected 2026-08-08.** The inventory reported "2002–2018 with 2014 missing" and treated it as
a gap in the held data. Resubmitting the same six variables for 2014 through
`aqaba_chl.ingest.era5.fetch_year` returned **6 of 6 files, zero failures, zero retries**.

```text
  before   49 files, 2002-2018, gaps inside the held span: 2014
  after    55 files, 2002-2018, gaps inside the held span: NONE
```

⚠ **The shape of the gap was diagnostic and should have prompted the retry before the row was
written.** One year, mid-span, all six variables absent together is what a failed job looks like;
a real gap in a reanalysis does not select a single year and every variable in it.

⚠ Still outstanding: the brief asks for **1940–present** plus 2 m temperature, dewpoint,
downwelling solar and evaporation. That is a separate queued pull, not a gate.

⚠ 0.25° is ~28 km over a gulf 5–25 km wide, so every marine cell is part land. Basin scale only.

## G — the archive is ingested, and the chain does not close

**The ingest ran** (`python -m aqaba_chl.thermal.archive`): **1,435 usable scenes, 1984-04-15 →
2026-07-24**, every year present except 2012. TM 770, ETM+ 96, TIRS 569.

⚠⚠ **A bug in that ingest nearly produced a false finding, and it is recorded because the false
version was very believable.** The first run returned 542 scenes with a ten-year hole in
1989–1998, which reads exactly like an archive property. It was not: read failures were logged at
DEBUG and returned as if they were rejections, and transient throttling of the Planetary Computer
signing endpoint silently deleted ~1,700 scenes. A direct census found 465 scenes in 1989–1998,
all present and processable. The module now separates *usable*, *rejected on criteria* and
**never read**, retries, and prints the read-failure count.

### The calibration, and where it stops

```text
  TM   ↔ ETM+   1999-08-07 → 2011-10-03   n = 272 vs 94
                +0.149 K  95% CI [-0.577, +0.610]  SPANS ZERO  (18 of 21 blocks positive)
  ETM+ ↔ TIRS   ✗  only 2 ETM+ scenes survive after 2003
  TM   ↔ TIRS   ✗  TM ends 2011-10-03, TIRS starts 2013-03-21 — they never co-operate
```

**So TIRS is not linked to anything, and a record spanning 2011→2013 cannot be cross-calibrated
from these data.** The within-era slope test finds no detectable step between TM and ETM+.

⚠ **18 of 21 blocks positive against a CI that spans zero** is a tension worth stating: the sign
test is suggestive, the block bootstrap is not, and the honest reading is *no offset established*
rather than *no offset exists*.

### Why the chain breaks, and it is a criterion, not the archive

`python -m aqaba_chl.thermal.archive --distance-from land` isolates it. The registered 1 km
land-distance buffer measures distance from **any pixel that is not clean water**, and Landsat 7's
post-2003 SLC-off wedges are nodata — so **the wedges act like shoreline**. Measured on
`LE07_L2SP_174040_20121216`:

```text
  distance from any non-clean-water pixel   max   771 m  →      0 usable pixels
  distance from LAND only                   max 4,294 m  → 26,445 usable pixels (1,406 cells)
```

The buffer excludes the entire image. That is why post-2003 Landsat 7 is absent, why **2012 —
the one year when only Landsat 7 was flying — has no usable scene at all**, and therefore why the
TM and TIRS eras never meet. Re-running 2012 under the land rule alone recovers **25 scenes**.

⚠ **This is a criterion change, not a bug fix, and it is not a no-op.** It is identical on any
scene with zero nodata, but scenes whose footprint only clips the patch (path 174 row 039) carry
edge nodata too, so it also moves figures in the existing 2013–2026 series. Both variants are
therefore produced and neither is silently adopted; the published `pixel_noise` figures stand as
computed under the registered rule.

### Under the land rule the chain closes — and reveals a 0.8 K step

`--distance-from land` recovers **1,909 scenes** against 1,435, and Landsat 7 goes from 96 to
**583**, now spanning 1999–2023 and bridging the two eras:

```text
  TM   ↔ ETM+   1999-08-07 → 2011-10-03   n = 281 vs 262
                -0.078 K  95% CI [-0.701, +0.309]   SPANS ZERO — no offset established
  ETM+ ↔ TIRS   2013-03-21 → 2023-11-17   n = 287 vs 381
                -0.811 K  95% CI [-1.081, -0.556]   EXCLUDES ZERO, 3 of 24 blocks positive
```

**−0.811 K is roughly 7× the 0.112 K per-pixel noise floor.** Degree Heating Weeks is an
accumulation, so a step that size does not average out of an MHW climatology spanning the
boundary — it integrates.

⚠ **The obvious confound was tested and does not explain it.** Every ETM+ scene overlapping TIRS
is SLC-off, so its usable pixels are inter-wedge strips rather than full coverage. Splitting ETM+
on SLC status — *the same instrument*, so any difference is the gaps — gives **+0.110 K,
95% CI [−0.065, +0.302], month-blocked, spanning zero**. The sampling artefact is bounded well
below the offset it would have to explain.

⚠⚠ **What this does NOT establish.** The −0.811 K is measured, not explained. It is consistent
with a real ETM+/TIRS calibration difference — different band passes, different atmospheric
paths — but this project has not verified that against an independent reference, and the
within-era slope test declines to call it an artefact. **Treat it as a measured step requiring a
correction before any cross-era product, not as a published sensor bias.**

### G's real verdict — RUN 2026-08-09, and the definition is what fails

Registered in [marine-heatwave-preregistration.md](../preregistrations/marine-heatwave-preregistration.md) before any
event was detected. `python -m aqaba_chl.thermal.heatwaves --series data/processed/thermal_archive_land.csv`

The 2013 boundary was the prerequisite and it is now handled: under the land rule the chain closes
and ETM+ is corrected **+0.811 K onto the TIRS scale**. Then the *second* gate fails, and it fails
on the definition rather than on the data:

```text
  Hobday et al. (2016) defines an event as >= 5 CONSECUTIVE days above a seasonally varying
  90th percentile. Duration, onset rate, decline rate and cumulative intensity are all
  integrals over a DAILY axis.

  our record          1,133 observed days over 42.3 years  =  7.34% of calendar days
                      median gap 8 d, mean 13.6 d, longest 80 d
                      -> it cannot state that an event lasted twelve days. It saw two of them.
```

⚠ **Interpolating to daily would manufacture the very quantity being measured**, and the
registration forbids it in advance. So the variable splits, and the split is the product:

| Question | Record that can answer it | Why the other cannot |
| --- | --- | --- |
| **When** did events happen, and how long | CRW CoralTemp, daily, 1985– | ours is 7.3% of days |
| **Where**, at reef scale, was it warmer | ours, 100 m | one CRW cell is ~10× the Reserve |

**Hobday on the record that can carry it** — CRW's 5 km cell at the Reserve, **15,103 consecutive
days, base 1985–2014** (the 30-year standard, reachable only after the 1985–2012 backfill):

```text
  events ................. 104        total MHW days ......... 2,296
  longest ................ 203 d, from 2020-08-24
  most intense ........... 3.70 K on 2024-08-28
  by category ............ Moderate 65 · Strong 32 · Severe 6 · Extreme 1
```

**What our own record CAN say** is exceedance at the times it observed — and the number that
matters here is not the exceedance itself:

```text
  harmonised (ETM+ and TM warmed +0.811 K onto TIRS) .... 423 of 1,119 scenes = 37.8%
  uncorrected .......................................... 236 of 1,119 scenes = 21.1%
                                                          ------------------------
  the 16.7 pp gap IS the cross-sensor correction
```

⚠ **That 16.7 pp is the whole argument for §B5's warning, made concrete.** More than half the
archive is TM and ETM+, so a 0.811 K correction to those eras nearly doubles the exceedance count.
Anyone computing an MHW statistic across 2013 without it would publish a number that is wrong by
that margin and looks entirely reasonable.

⚠ **The exceedance fraction is NOT a heatwave frequency.** Landsat's cloud-free mid-morning
overpasses are not a random sample of days, and no duration is measurable from them.

⚠ **The DHW two-routes check tests our arithmetic, not our temperature** — both routes start from
CRW's own SST. ⚠⚠ **But the baseline term is now measured.** On a 2013+ MMM base the residual was
**−0.489 °C-weeks**; on CRW's own **1985–1993** base, reachable only after the backfill, it is
**−0.049** [−0.052, −0.047] over n = 15,096. A tenfold collapse, exactly where the caveat said the
residual lived. Our DHW arithmetic agrees with CRW's to within 0.05 °C-weeks.

⚠ **`marineHeatWaves` 0.28 does not run on NumPy 2.** Three textual fixes are applied at runtime
in `heatwaves._detect()` — two one-element-array index expressions and `np.NaN` → `np.nan` — and
none touches the algorithm. `tests/test_heatwaves_refugia.py` pins that with a synthetic
single-excursion series.

## H — thermal refugia: the pattern is real, stable, and confounded

Registered in [thermal-refugia-preregistration.md](../preregistrations/thermal-refugia-preregistration.md) **before
any scene was read over the Reserve**, including §6, which named land adjacency as the confound
that would most likely kill it. `python -m aqaba_chl.thermal.refugia --write`

Its denominator was corrected on 2026-08-08 — B1/B2/D1 were scoped against an 84.9 km² stretch box
against a 2.713 km² gazetted marine band — so this gate is the first thermal work written against
the right region from its first line.

### H1 — is there anything to map? Yes, barely

```text
  scenes 664 found, 637 usable, 27 read failures      at 120 m aggregation
  gazetted polygon 2.577 km²   constructed band 2.290 km²

  distance from the Jordanian shore    cells in band   mapped (>=30 scenes)   km²
  >=   0 m ..........................        159               142           2.290
  >= 240 m ..........................         78                78           1.123
  median scenes per band cell .......        523
```

⚠ **Read failures are throttling, not archive gaps, and the difference is 75 scenes.** The first
run used 6 workers and lost **102** of 664 scenes to the Planetary Computer's signing endpoint;
re-run at 4 workers it lost **27**. The band area moved with it — 2.506 → 2.290 km² — because the
water mask is built from the scenes themselves, so a thinner scene set produces a noisier mask
(9 disconnected water bodies against 1). **Quote the 4-worker run.** The verdict is identical
under both, which is the only reason the first run's numbers were ever safe to look at.

⚠ **Distance is quantised to 120 m**, so the 0 m and 60 m rows are the same cells. A 350 m band
admits at most three cells across. ⚠ **The registered 1 km land buffer used by
`thermal.pixel_noise` cannot be applied here — it would delete the Reserve entirely.** That is why
the census reports several distances rather than picking one after seeing the map.

### H2 and H3 — a pattern that passes both, comfortably

```text
  scenes used ....................... 550 of 637  (87 rejected: <20 cells in band)
  spatial sd of the mean anomaly .... 0.620 K   95% CI [0.581, 0.659]
  range across mapped cells ......... -0.863 … +2.067 K
  noise floor 0.112 / sqrt(550) ..... 0.0048 K      -> PASSES by two orders of magnitude
  odd-year vs even-year map ......... r = 0.999 over 142 cells   -> reproduces
```

### ⚠⚠ And then the confound registered in §6 kills it

```text
  mean anomaly vs distance-from-land
      Spearman rho = -0.705   p = 1.2e-22   -0.578 K per 100 m
```

**Cool far from shore, warm near it.** A 100 m TIRS footprint a hundred metres from a desert coast
carries land radiance in its point-spread function, and Jordanian coastal land in summer is far
hotter than the sea. This is a gradient in **measurement quality**, and the standing rule is
explicit: *before believing a spatially clustered result, test whether the clusters coincide with
where measurement quality is lowest.*

⚠⚠ **This is the finding.** A 0.620 K pattern reproducing at r = 0.999 is exactly what a refugia
map is supposed to look like, and it would have survived every check this project runs *except*
the one that was written down before the run. Without the registration, the honest reading and the
publishable reading are indistinguishable.

**What would make H answerable:** a thermal instrument whose footprint fits inside a 350 m band —
which Landsat does not have and no free satellite does. In-water temperature loggers would, which
is a specific, honest thing to want from a sensor team.

## M and N — the two that are somebody else's

**M (larval connectivity): PASS, as context.** NOAA CRW publishes it, we cannot compute it, and
serving it attributed at its stated resolution is the honest use.

**N (coral cover and reef fish): FAIL for any Jordanian claim.** The long ecological series is
**Eilat, not Jordan**; the Allen Coral Atlas is a snapshot rather than a series. What may be said
is regional context, clearly attributed. What may not be said is anything about Jordanian coral
cover or reef-fish abundance.

⚠ This is the row where overclaiming is most tempting and most damaging. It becomes originate-able
only if reef imagery over time arrives — which is a real and honest reason to work with a sensor
team, and not a reason to soften the prohibition in the meantime.

## Reproduce

```bash
python -m aqaba_chl.sources.inventory          # every probe, printed
python -m aqaba_chl.sources.psmsl              # variable I
python -m aqaba_chl.sources.obis               # variable J, the marine cut
python -m aqaba_chl.sources.gbif               # variable J, the contamination check
python -m aqaba_chl.sources.gfw                # variable K, the blocked row
python -m aqaba_chl.sources.era5               # variable L
python -m aqaba_chl.sources.tides --write      # variable I, half two — the covariate
python -m aqaba_chl.sources.water              # variable J, the geometry correction
python -m aqaba_chl.qc.cross_sensor            # variable G's prerequisite
```

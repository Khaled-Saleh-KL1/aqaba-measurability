# Gate 1 register — the beyond-the-nine variables

> **Status:** partial — 3 of 7 answered; **I and J both CORRECTED 2026-08-08** after the first
> pass used the wrong product and the wrong geometry  
> **Last verified:** 2026-08-08, against `python -m aqaba_chl.sources.inventory`  
> **Owns:** the Gate 1 verdict for variables G–N, and the mechanism behind each  
> **Does not own:** what each source *is* ([source-inventory.md](source-inventory.md)) · Gates 2–4 ·
> the plan ([multi-source-foundation-brief.md](multi-source-foundation-brief.md) §5)  
> **Read when:** before building anything on G–N, and before quoting any of them

**Nothing below Gate 1 may be built until its Gate 1 reports.** Two variables in this project
cost days by building first. A verdict of NOT RUN is not permission.

## The verdicts

| Var | Variable | Gate 1 | Mechanism |
| --- | --- | --- | --- |
| **G** | Marine heatwave metrics | **NOT RUN** | blocked on cross-sensor calibration, which is a prerequisite, not a step |
| **H** | Thermal refugia mapping | **NOT RUN** | boundary correction landed 2026-08-08; the gate itself is unstarted |
| **I** | Sea level — **trend** | ❌ **FAIL** | no record long enough: 3 gauges, longest 10 yr, a 38-yr hole, no Jordanian gauge |
| **I** | Sea level — **tide stage** | ✅ **PASS via EOT20**, corrected | PSMSL was the wrong *product*; a global tide model needs no gauge. 3,372 overpasses stamped |
| **J** | Biodiversity baseline | ✅ **PASS as a bounded inventory**, ❌ FAIL as a trend | corrected: the count is a *bracket*, 1,061–2,225 marine species, not a point estimate |
| **K** | Vessel traffic | 🔒 **BLOCKED** | free GFW token not held — coverage unknown, nobody has looked |
| **L** | Air–sea flux climatology | ⚠ **PARTIAL** | ERA5 held for 2002–2018 with 2014 missing; the brief wants 1940– |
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

⚠⚠ **That clip is badly over-strict, and the decisive test says so.** The identical 40,003 OBIS
records inside the fine mask's footprint, run through two masks that differ only in resolution:

```text
  ETOPO   ~1.8 km   32.6% of records in water     566 species
  S2 NDWI    20 m   93.0% of the SAME records     1,061 species
  -------------------------------------------------------------------
  24,443 records (61%) are water at 20 m and land at 1.8 km
  495 species lost to mask coarseness alone
  what it deletes: Teleostei 22,145 · Gastropoda 286 · Malacostraca 256 · Hexacorallia 152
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

## L — air–sea flux: PARTIAL, with a hole in the middle

`python -m aqaba_chl.sources.era5`: 49 files, six variables, **2002–2018 with 2014 missing**. The
brief asks for 1940–present plus 2 m temperature, dewpoint, downwelling solar and evaporation.

⚠ A year missing from the middle of a span is invisible in a "2002–2018" label. It is reported as
its own row because that is the shape of failure an inventory exists to surface.

⚠ 0.25° is ~28 km over a gulf 5–25 km wide, so every marine cell is part land. Basin scale only.

## G and H — NOT RUN, and G has a hard prerequisite

**G (marine heatwaves) cannot start with a Gate 1 in the usual sense**, because the thing that
would be gated — a 42-year MHW climatology — is invalid until the record it runs on is
cross-calibrated. The 42 years span TM (120 m), ETM+ (60 m) and TIRS (100 m), and the overlaps
that make calibration possible are known: L5/L7 from 1999, L7/L8 from 2013, L8/L9 from 2021.

**Do the calibration first. It is not a step inside G; it is the condition for G existing.**

**H (thermal refugia)** is unstarted. Its denominator was corrected on 2026-08-08 — B1/B2/D1 were
scoped against an 84.9 km² stretch box against a 2.713 km² gazetted marine band — so the gate can
now be written against the right region, which it could not before.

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

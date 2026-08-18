# Build Brief — Aqaba Phytoplankton Forecasting System

**Scope decision:** Jordan / northern Gulf of Aqaba only. No universal baseline in this phase.
**Status:** green-lit by the hackathon organizers.
**Audience for this document:** Claude Code, starting from zero context.

---

## 0. Read this first

> ⚠ **[RESULTS.md](../../RESULTS.md) now exists and outranks this file on every number.** Created
> 2026-08-06. This document is the *plan*; RESULTS.md is the *record*. Where they disagree,
> RESULTS.md is right — several §2 figures below were regenerated and did not survive. Each is
> marked `[superseded]` in place. Read RESULTS.md first, every session.

You have lost context on this project twice. Before doing anything else:

1. Read `RESULTS.md` if it exists. If it does not, **create it** — every validated number, the script that produced it, and the date. Update it after every experiment. Start every future session by reading it.
2. Do not re-derive numbers listed in §2 of this document from memory. Regenerate them from code, or take them from `RESULTS.md`.

### The one rule that governs everything here

**Every predictive claim is scored against day-of-year climatology as the reference forecast. Never against zero. Never as raw R².**

This project has had four findings destroyed by unchecked baselines. The most recent: a nowcast reported R² = 0.684 that turned out to have skill of **+0.062** over simply quoting the seasonal average. Assume any impressive number is climatology until proven otherwise.

```
skill = 1 - (MSE_model / MSE_climatology)

skill >  0  →  better than quoting the seasonal average
skill =  0  →  you have built a calendar
skill <  0  →  worse than doing nothing
```

---

## 1. Scope and framing

We are building **one system for one basin**. This is not a retreat — it is the finding.

Across 23 basins on five continents with identical code, the sign of the temperature–chlorophyll relationship is not predictable from geography above 50°N. Labrador and the Gulf of Alaska sit at the same latitude with opposite signs (−0.618 and +0.613). **Every region needs its own calibrated system.** Aqaba is the worked example.

The Gulf of Aqaba is ultra-oligotrophic with deep winter convection. The risk here is scarcity, not bloom excess. Do not import assumptions from eutrophic shelf systems.

---

## 2. Established facts — do not re-derive, do verify

Provenance: all of these came from prior runs in this repo. Regenerate and log them in `RESULTS.md` before relying on them.

### Chlorophyll signal structure (MODIS, Aqaba) — `[superseded]`

> **Regenerated on 24 years 2026-08-06 — see [RESULTS.md §1.2](../../RESULTS.md).** The table below
> was fitted to a 10-year record and **understates the memory**, which matters: it is the evidence
> the "dead zone" rested on. Current: climatology **0.628** (log, LOYO), autocorrelation
> **+0.755 / +0.490 / +0.301 / +0.241 / +0.086** at 1 / 3 / 7 / 14 / 45 days, zero by 90.
> **Effective memory ~5 days, not 2–3.** A trend and pixel contamination were both tested as
> explanations and both rejected.

| Quantity | Value |
|---|---|
| Day-of-year climatology explains | 69.9% of log-chl variance |
| Anomaly autocorrelation @ 1 day | +0.69 |
| @ 3 days | +0.55 |
| @ 7 days | +0.22 |
| @ 45 days | ~0 |
| Effective memory | **2–3 days** |

### Observation coverage (MODIS)

| Quantity | Value |
|---|---|
| Usable days | 31.2% |
| Median gap | 2 days |
| Mean gap | 3.2 days |
| Gaps ≥ 4 days | 29.5% |

**The core mechanism finding:** the satellite revisits on the same timescale the signal forgets itself. Nearly a third of the time an event can start, peak and decay before the next look. Forecasting was not failing because the ocean is unpredictable — the instrument samples slower than the process.

### Existing nowcast performance (leave-one-year-out, 10 years) — `[superseded]`

> **RESOLVED 2026-08-06 — see [RESULTS.md §1.5–1.7, §2.1, §2.3](../../RESULTS.md).** The table below
> was correct only for a 1-day persistence cap on a 10-year record, and both were wrong. On 24
> years with the anomaly *shrunk* rather than copied: overall skill **+0.270** at lead 1 (21/24
> years positive, CI [+0.175, +0.352]), census **31.0 / 65.7 / 3.3**. The basis-split disagreement
> flagged below is settled — **neither** circulating triple is reproducible from the code — and the
> 45.6% "blind" figure quoted throughout this document is now **3.3%**.

| Basis | Share of days | Skill vs climatology |
|---|---|---|
| Observation | 30.8% | n/a — it's a measurement, scoring it is circular |
| Persistence | 23.0% | **+0.326** (R² 0.869 vs 0.806) |
| Climatology only | 46.2% | 0.000 by construction |
| **Overall** | | **+0.062** |

Calibration is good: 80% interval → 78.1% empirical coverage; 96% → 95.5%; 50% → 48.2%.

⚠ Two prior reports disagree slightly on the basis split (34.2/20.2/45.6 vs 30.8/23.0/46.2), probably different denominators. **Resolve this and use one set everywhere.**

### Physical structure (from 510 CTD casts, 4 open-water stations, to 860 m)

| Quantity | Value |
|---|---|
| Winter mixed-layer depth | 280–320 m |
| Summer mixed-layer depth | < 20 m |
| Complete overturn events | **4 in two decades** |
| Measured maximum (1992) | ~860 m |

### Sensor comparison

| | MODIS 4 km | OLCI 300 m |
|---|---|---|
| Usable days | 31.2% | 69.7% |
| Blind days | 45.6% | 11.8% |
| Anomaly autocorr @1d | +0.69 | +0.07 |
| Climatology explains | 69.9% | 21.2% |
| Seasonal log-amplitude | 0.376 | 0.213 |
| In-situ truth | ~0.35 | ~0.35 |

**Verdict: OLCI as delivered is not usable for the signal, but is valuable for coverage.** It damps the true seasonal cycle by 40% (a bias, not noise — it does not average out) while adding high-frequency scene-level noise from atmospheric correction and land adjacency in a narrow desert gulf. Requiring 2,000 pixels instead of 50 drops its autocorrelation to +0.008; coarsening to 4 km gives −0.03. The noise is scene-level, not pixel-level.

**Hybrid design (do this):** build the climatology from MODIS, whose amplitude matches in-situ. Bias-correct OLCI onto the MODIS scale using the 2016–2025 overlap, then use corrected OLCI for current-state observation only. This buys ~123 extra measured days per year without corrupting the percentile yardstick.

> **DONE 2026-08-06 — see [RESULTS.md §2.4](../../RESULTS.md).** `aqaba_chl/olci.py`. Days served by
> nothing but a seasonal average fall **24.2% → 0.6%**, which is a count and is solid.
>
> ⚠⚠ **The accuracy half of the claim did not survive.** Pooled skill reads +0.088 → +0.142, but
> blocked by year it is **6 of 9 years (p = 0.254)** with a bootstrap CI of **[−0.077, +0.176]**
> crossing zero. **OLCI buys coverage, not demonstrated accuracy.** That is still the brief's own
> stated binding constraint — but do not let "+0.142" into any external material.
>
> ⚠ **One instruction above needs sharpening before anyone reimplements it.** "Bias-correct OLCI
> onto the MODIS scale" reads as *make its distribution match MODIS's*. Do not. Quantile mapping
> preserves variance, and OLCI's anomaly variance is mostly noise, so it faithfully transplants
> that noise. The correction is a **regression onto the MODIS anomaly**, which *shrinks*: measured
> slope **+0.297** on 769 matched days (correlation +0.461). An OLCI anomaly of +0.5 means a MODIS
> anomaly of about +0.15.
>
> ⚠ Our measured amplitudes differ from the table above (MODIS 0.542, OLCI 0.372, ratio 0.69 vs
> the table's 0.376 / 0.213 / 0.57). The *direction and conclusion* hold — OLCI damps the cycle —
> but the absolute values depend on how amplitude is defined and neither definition is recorded.
> Do not quote the table's amplitudes.

---

## 3. What is dead — do not retest

| Question | Evidence | Status |
|---|---|---|
| SST → chlorophyll, daily | \|r\| ≤ 0.09 at +1d, +7d, +14d, +30d | **Closed** |
| SST → chlorophyll, weekly | ~~OOS skill −11.4% across 23 basins~~ → **shrunk-estimator skill ≈ 0.00** (Aqaba −0.008; 0 of 12 basins negative). Conclusion unchanged, phrasing corrected — see [RESULTS.md §2.8](../../RESULTS.md) | **Closed** |
| SST → chlorophyll, between-year at Aqaba | permutation p 0.0035 → **0.115** | **Closed** |
| Degree Heating Weeks → chlorophyll | no information, structurally | **Closed** |
| Predicting basin sign from latitude/nutrients | latitude 18/23 beats scarcity rule 14/22; magnitude test Spearman +0.073, p = 0.773 | **Closed** |

Three independent scales agree that temperature does not predict chlorophyll here. **Do not run a fourth variant.** That is how the previous findings died.

### Critical distinction to preserve in all writing

There are three different things people call "seasonal". Keep them separate:

1. **"What does a normal March look like?"** — works, 69.9% of variance. This is a **calendar**, not a forecast.
2. **"Will this March be unusual, based on temperature?"** — tested, **failed** (p 0.115).
3. **"Will this March be unusual, based on how deep the sea mixed last winter?"** — **never tested.** This is Component B.

If a pitch says "seasonal forecasting" and a reader finds (2) in our own notes, we lose credibility. Always specify which one.

---

## 4. Architecture

```
                    AQABA FORECAST SYSTEM
                            │
            ┌───────────────┴───────────────┐
            │                               │
     COMPONENT A                      COMPONENT B
   short-range (days)             seasonal (months)
            │                               │
   ┌────────┴────────┐             ┌────────┴────────┐
   │                 │             │                 │
 A1: 1–3 d        A2: 4–7 d     B1: physics      B2: monthly
 FIRM             PROBABILISTIC  chain           resolution
 persistence      + explicit     heat loss →     attempt
 + climatology    uncertainty    MLD → bloom     (may fail)
   │                 │             │                 │
   └────────┬────────┘             └────────┬────────┘
            │                               │
      A3: VERIFICATION LOG ◄────────────────┘
      every prediction + what actually happened
      + the conditions on that day
```

### The forecast horizon map — state this openly

```
 DAY:  0    1    2    3    4    5    6    7 ...  14 ... 30 ... 90
       │────FIRM────│──PROBABILISTIC──│    DEAD ZONE      │ SEASONAL
       │            │                 │                   │
   observed    persistence      decaying          nothing    physics
   or gap-     beats            persistence       carries    route
   filled      climatology      + widening        info       (untested)
                                intervals

 ⚠ SUPERSEDED 2026-08-06 — measured skill with the anomaly SHRUNK, not copied:
       +0.270  +0.210  +0.152  +0.104  +0.088  +0.086  +0.085   (leads 1..7)
   There is no dead zone at 4-7 days. Skill decays smoothly and stays positive
   to day 14; what dies is the ESTIMATOR, if you copy instead of shrink.
```

**The dead zone is a feature of the pitch, not an embarrassment.** It is physically explained: the chlorophyll anomaly's memory is 2–3 days, so nothing carries information across weeks 1–4. A team that can point at its own dead zone and explain it mechanistically is more credible than one claiming smooth coverage.

---

## 5. Component A — short-range

### A1. Days 1–3 (firm)

Already demonstrated: persistence scores +0.326 over climatology on the 23% of days where a recent observation exists. This is **gap-filling, not foresight** — "today resembles yesterday" is interpolation. Describe it accurately.

Its value is that we are blind ~46% of the time and something has to fill those days honestly. That has direct commercial relevance: a parametric insurance trigger has to settle on days with no observation.

> ⚠ **The two share figures in the paragraphs above are `[superseded]`** — they described the
> 1-day cap. Persistence now serves **44.7%** of days (+0.326 still holds at gap 1 specifically),
> and days with no recent observation are **24.1%** on MODIS alone, **0.6%** with corrected OLCI.
> The *characterisation* is untouched and is the part that matters: at lead 1 this is still
> gap-filling, not foresight. [RESULTS.md §1.6](../../RESULTS.md).

Improvements to attempt, in order:

1. ~~Bias-corrected OLCI ingestion → blind days 45.6% → ~12%.~~ **DONE 2026-08-06**, wired into `nowcast.nowcast(secondary=…)` — and on coverage it beat the target: climatology-only days **24.2% → 0.6%**. ⚠ The *skill* gain does not survive year-blocking (6/9 years, CI crosses zero). [RESULTS.md §2.4](../../RESULTS.md).
2. ~~Optimal weighting of persistence vs climatology as a function of gap length, rather than a hard switch.~~ **PARTLY DONE 2026-08-06** — the hard switch was moved from 1 day to 3 by nested leave-one-year-out (+0.062 → +0.084, permutation p = 0.0005). Still a hard switch; a smooth gap-dependent weight is untried and is the remaining half. [RESULTS.md §2.1](../../RESULTS.md).
3. Lagged environmental predictors (see §7).

### A2. Days 4–7 (probabilistic) — `[killed, then UNKILLED, 2026-08-06]`

> ⚠ **This was killed and then revived the same day. The kill was a measurement error of
> reasoning, not of arithmetic.** Scored with persistence *copied forward*, leads 2–7 run −0.11 to
> −0.43 and §12's criterion read as met. But copying an anomaly with correlation r gives skill
> 2r−1, which is negative for any r < 0.5 — the estimator was discarding the information, not
> discovering its absence. **Shrunk** by the measured slope, the same days give **+0.210, +0.152,
> +0.104, +0.088, +0.086, +0.085** at leads 2–7, with 19/24 years positive and a bootstrap CI of
> [+0.031, +0.125] at day 7. **Build it.** Method and blocking: [RESULTS.md §2.3](../../RESULTS.md).
>
> ⚠ +0.085 is an 8% error reduction. **The instruction below not to promise 7 days still stands.**

**Rationale (from Ezzo):** weather apps show a firm few days and a probabilistic tail. Same pattern here — but the tail must be explicitly labelled as an expectation with widening uncertainty, never as a forecast.

Honest expectation: autocorrelation at 7 days is +0.22, roughly 5% of variance. Marginal at best from satellite alone. Note that published systems achieving 1–7 day warning did so using **continuous in-situ sondes**, not ocean colour — so this horizon may require instrumentation we do not have.

**Do not promise 7 days in any external material.** Build it, score it, report what it actually delivers.

Deliverable per day 4–7: a central expectation, a calibrated interval, and an explicit statement of skill vs climatology at that lead. If skill ≤ 0 at a given lead, say so on the output rather than hiding it.

### A3. The verification log ← build this early, it compounds

**This is the highest-leverage piece of infrastructure in the project.** Every prediction gets written to disk with everything known at the time. When the actual value arrives, it gets joined back.

```
verification_log schema
─────────────────────────────────────────────────────────────
issue_date            date the forecast was made
target_date           date being forecast
lead_days             target_date - issue_date
predicted_value       central estimate (log-chl)
predicted_lo_80       lower bound, 80% interval
predicted_hi_80       upper bound, 80% interval
predicted_lo_95       lower bound, 95% interval
predicted_hi_95       upper bound, 95% interval
basis                 observation | persistence | climatology | model
days_since_last_obs   gap length at issue time
climatology_value     what the seasonal average said (the baseline)
predictors_snapshot   JSON of every input value at issue time
─────────────────────────────────────────────────────────────
actual_value          filled in later, when observed
actual_obs_date       when the truth arrived
error                 actual - predicted
in_80_interval        bool — for calibration tracking
in_95_interval        bool
skill_vs_clim         per-forecast skill contribution
```

Why this matters: after one season you have a labelled dataset of *forecast conditions → forecast error*. That lets you learn **when** the system is trustworthy, not just how accurate it is on average. It is also the only honest way to claim improvement over time, and it is what an operational forecaster will expect to see.

Backfill it retrospectively over the historical record so it is populated from day one rather than starting empty.

---

## 6. Component B — seasonal

### B1. The physics chain (primary route)

```
cumulative winter        winter mixed        nutrient          spring bloom
air–sea heat loss  ───►  layer depth   ───►  injection   ───►  magnitude
(ERA5, weeks)            (CTD, 280–320 m)    (nitrate)         + onset date
        │                      │                                    │
        └── slow-varying,      └── measured directly,               └── the
            partially              not satellite-limited                deliverable
            predictable
```

**Why this can work when temperature failed:** mixing depth is set by heat loss *integrated over weeks*. A quantity built from an integral does not forget itself in three days. This is why the weeks 1–4 dead zone applies to chlorophyll but not necessarily to mixing depth.

**Order of operations — this is not negotiable:**

**Step 1. Test the link before building any model.** — ✅ **DONE 2026-08-06, NULL.** [RESULTS.md §2.6](../../RESULTS.md). Step 2 is therefore **not** authorised: do not build the 1-D mixed-layer model.

Correlate previous winter's maximum MLD against the following spring's bloom magnitude and onset date, from the 510 CTD casts. One point per year, ~20 points. Register the expected sign as **positive** before running. Score against climatology.

If this link is weak, a perfect MLD forecast forecasts nothing anyone cares about. A 1-D mixed-layer model is weeks of work — do not build it for an unverified response.

**Step 2. Only if Step 1 holds:** build a 1-D bulk mixed-layer model (Price-Weller-Pinkel or Kraus-Turner), forced by ERA5 for training and by sub-seasonal forecasts for operation.

**Step 3. Verify the S2S assumption separately.** "Partially predictable at 1–4 weeks from atmospheric forecasts" is plausible but unverified. Check actual sub-seasonal skill for surface heat flux over the northern Red Sea at 2 and 4 weeks before designing around it. If it is near zero, lead time collapses to whatever the ocean's own thermal memory provides — still substantial for a 300 m mixed layer, but a different product.

### B2. Monthly resolution inside the seasonal outlook

**Ezzo's instruction: exhaust this possibility before falling back.**

Attempt: can we say anything about individual months within a 3-month outlook — e.g. "March is expected to run above normal, April near normal"? Branded as an *expectation* or *insight*, never as a forecast.

Test it honestly: does a month-resolved outlook beat month-resolved climatology? Score each month separately. Report per-month skill.

**Prior expectation: this will not work.** If seasonal skill exists it will be for integrated quantities, not monthly values. But it is cheap to test and the possibility should be closed properly rather than assumed away.

### B3. Fallback deliverable (if B2 returns nothing)

Three numbers, which are what a fish farm or a desalination intake actually needs:

1. **When the bloom will start** — onset date, with an uncertainty window
2. **How big it will be** — magnitude, relative to climatology
3. **How this season compares to normal** — seasonal anomaly with calibrated uncertainty

This is a genuinely sellable product. Do not treat it as a consolation prize.

### B4. The tail question — merge it here

For Aqaba the high-chlorophyll tail **is** the spring bloom. So "can we predict chlorophyll exceeding the 90th percentile" and "can we predict bloom onset" are close to the same question. Treat them as one experiment, not two.

---

## 7. The methodological gap — lagged predictors

**Nothing in this project has ever used lagged predictors.** Every test so far has been contemporaneous: today's temperature against today's chlorophyll, this year's mean against this year's mean.

Operational systems do not work that way. A published cyanobacterial early-warning system used time lags of **10–39 days across eight environmental predictors**, and the authors specifically note that it was *antecedent* conditions rather than current conditions that provided useful lead time.

⚠ **Caveat on that paper:** it reports ~98% explained variance, from a freshwater lake with continuous in-situ sensors and a strong likelihood of overfitting. **Take the principle, not the number.** Do not expect anything like that here.

### How to run the lag search without repeating past mistakes

Searching 30 lags × 8 predictors is 240 tests. Unpriced multiple comparisons is precisely how two earlier findings in this project died.

```python
# Register the search space BEFORE running anything.
# Write it to a timestamped file.

SEARCH_SPACE = {
    "predictors": [...],        # list them explicitly
    "lags_days": range(0, 40),  # state the range
    "target": "log_chl_anomaly",
    "n_tests": None,            # compute and record it
}

# Then:
#  1. Hold out the final 20% of years entirely. Do not look at them.
#  2. Run the lag search on the remaining years.
#  3. Pick the best combination ONCE.
#  4. Score it on the held-out years.
#  5. Report BOTH the in-search score and the held-out score.
#  6. Permutation-test the winner, shuffling the target, with the
#     full search repeated inside each permutation so the search
#     cost is priced in.
```

Step 6 is the one that killed the Aqaba headline last time. It is also what makes any surviving result credible.

Cross-validation must be **blocked by year**, never random. Random splits leak — adjacent days are correlated at r = 0.69.

---

## 8. The rare-event problem — plain terms

Complete overturn happened **4 times in 20 years.**

In ML terms this is class imbalance, same shape as fraud detection: a model that always predicts "no overturn" is 80% accurate and completely useless. Standard accuracy metrics will look excellent while the model has learned nothing.

Consequences:

- **You cannot validate a rare-event forecast on 4 events.** Do not promise "will there be a complete overturn this winter."
- **Do forecast winter maximum MLD as a continuous variable.** It varies 280–320 m most winters, giving ~20–25 usable years. Feasible and scoreable.
- Write this distinction into the scope before any code. Discovering it in month two is expensive.

The HAB literature has named approaches for exactly this — SMOTE and related resampling for the minority class, Boruta for feature selection. Use existing methods rather than inventing something. But note: **resampling helps a classifier learn; it does not create statistical power you do not have.** With n = 4, no technique rescues you.

---

## 9. Data sources — verified free and accessible

Every source below is free. The **Account** column states exactly what is needed. Nothing here is pay-walled or request-gated.

| Source | What | Resolution / period | Account | Notes |
|---|---|---|---|---|
| **ERA5** (Copernicus CDS) | Net surface heat flux + components, wind speed/direction, 2 m air temp, dewpoint, surface solar radiation, evaporation | 0.25°, hourly, 1940–present | Free CDS account + accept dataset licence | `cdsapi` client, token in `~/.cdsapirc`. **Primary driver for Component B.** ~5 day latency — fine for training, check before designing operational use |
| **MODIS Aqua** (NASA OB.DAAC) | Ocean colour chl-a, PAR | 4 km, daily, 2002–present | Earthdata login (have it) | The accuracy-trustworthy sensor. Amplitude matches in-situ |
| **Sentinel-3 OLCI** (Copernicus Marine) | Ocean colour chl-a | 300 m, daily, ~2016–present | Copernicus Marine account (have it) | `cmems_obs-oc_glo_bgc-plankton_my_l3-olci-300m_P1D`. Coverage only — bias-correct to MODIS first |
| **Sentinel-2 MSI** (Copernicus Data Space) | Turbidity, suspended sediment, plumes | 10–60 m, 5-day revisit, 2015–present | Free CDSE account | **Untested for Aqaba.** 30 pixels across the reef band vs a fraction of one for MODIS. Worth a coverage check |
| **MERRA-2** `M2TMNXADG` (GES DISC) | Dust dry + wet deposition | 0.625°×0.5°, monthly, 1980–present | Earthdata + GES DISC app authorisation (done) | Real nutrient input to this gulf. Currently blocked on a `.netrc` password fix |
| **GLORYS12V1** (Copernicus Marine) | Mixed layer depth (`mlotst`), physics | 1/12°, daily/monthly, 1993–present | Copernicus Marine account | `GLOBAL_MULTIYEAR_PHY_001_030`. ⚠ Full dataset ~15.7 TB — **subset server-side** |
| **World Ocean Atlas 2023** (NCEI) | Nitrate, phosphate, silicate climatology | 1°, seasonal | None | ⚠ Cannot resolve Aqaba (0 valid cells). Context only |
| **de Boyer Montégut MLD** (SEANOE) | MLD climatology | 1°, monthly | None | DOI 10.17882/91774 |
| **GEBCO / ETOPO** | Bathymetry | ~450 m | None | |
| **NOAA PSL** | Climate indices | Monthly | None | Low priority for a single basin |
| **NMP in-situ** | CTD casts, pier and cruise chl, nutrients | 510 casts, 4 stations, to 860 m | Already held | **The asset nobody else has** |

### Known blockers, in priority order

1. **Earthdata `.netrc` password.** Blocks MERRA-2 *and* the MODIS backfill. Everything else waits on this.
2. **MODIS backfill to 2004.** In-situ runs 2004–2014/2018; gridded satellite starts 2016 → **currently zero overlap**, so the satellite has never been validated against water. Backfilling turns zero into ~14 years. This is the critical path for validation.
3. **NCEI OPeNDAP is unreliable** — returns silently corrupt all-zero arrays on multi-level depth requests, non-deterministically, indistinguishable from valid ocean. Use direct HTTP behind a validation gate (check file opens, max value, NaN fraction, range).

### Explicitly NOT on the critical path

**Jordanian ASEZA / Marine Science Station nutrient records** are request-based, not downloadable. They exist and are valuable — 12 years of monthly sampling, weekly coastal stations, published climatology — but do not block on them. Pursue in parallel via the organizers.

### ERA5 download skeleton

```python
import cdsapi

# ~/.cdsapirc must contain:
#   url: https://cds.climate.copernicus.eu/api
#   key: YOUR_PERSONAL_ACCESS_TOKEN

AQABA_BBOX = [29.6, 34.15, 27.85, 35.25]   # N, W, S, E

c = cdsapi.Client()
c.retrieve(
    "reanalysis-era5-single-levels",
    {
        "product_type": "reanalysis",
        "variable": [
            "surface_net_solar_radiation",
            "surface_net_thermal_radiation",
            "surface_sensible_heat_flux",
            "surface_latent_heat_flux",
            "10m_u_component_of_wind",
            "10m_v_component_of_wind",
            "2m_temperature",
            "2m_dewpoint_temperature",
            "evaporation",
        ],
        "year": ["2004"],          # one year per request — CDS penalises large ones
        "month": [f"{m:02d}" for m in range(1, 13)],
        "day":   [f"{d:02d}" for d in range(1, 32)],
        "time":  [f"{h:02d}:00" for h in range(24)],
        "area":  AQABA_BBOX,
        "format": "netcdf",
    },
    "era5_aqaba_2004.nc",
)
```

Net surface heat flux is the sum of the four flux components (sign conventions matter — check them, do not assume). Cumulative winter heat loss is its negative integral over the cooling season, and that is the primary predictor for Component B.

---

## 10. Build order

```
WEEK 1 ─────────────────────────────────────────────────────
  [ ] Fix Earthdata credential            ← blocks everything
  [ ] Create RESULTS.md, regenerate §2 numbers
  [ ] Start MODIS backfill to 2004        ← unattended, long
  [ ] Build verification log + backfill it historically
  [ ] STEP 1 TEST: winter MLD → spring bloom, 510 casts
        register sign = positive BEFORE running

WEEK 2 ─────────────────────────────────────────────────────
  [ ] Satellite × in-situ matchup (needs backfill done)
  [ ] OLCI bias-correction onto MODIS scale
  [ ] Ingest corrected OLCI → blind days 45.6% → ~12%
  [ ] ERA5 pull + cumulative heat loss series
  [ ] Sentinel-2 coverage check over the reef band

WEEK 3 ─────────────────────────────────────────────────────
  [ ] Registered lag search (held-out years, permutation)
  [ ] Days 4–7 probabilistic layer + calibration
  [ ] If Step 1 held: 1-D mixed-layer model
  [ ] If Step 1 failed: document and ship Component A alone

WEEK 4 ─────────────────────────────────────────────────────
  [ ] B2 monthly-resolution attempt (exhaust, then fall back)
  [ ] Full validation report
  [ ] Operational packaging
```

---

## 11. Scoring rules — non-negotiable

1. Every claim scored against **day-of-year climatology**, reported as a skill score.
2. Cross-validation **blocked by year**. Never random splits.
3. Any search over hyperparameters, lags, or thresholds is **registered before running** and **priced into a permutation test**.
4. Rare-event claims report the **base rate** alongside accuracy.
5. Report the tests that failed, in the same document as the ones that worked.
6. Uncertainty intervals are validated empirically — nominal 80% must contain ~80% of actuals.
7. When a prediction rests on climatology because nothing was observed, **the output says so.**

---

## 12. Kill criteria — decide now, not later

Write these down and honour them:

- **Component B dies if** winter MLD → spring bloom shows no skill over climatology in the 510-cast record. Then ship Component A alone and say why.
  > **CRITERION MET 2026-08-06 — see [RESULTS.md §2.6](../../RESULTS.md).** Run on the full 509-cast
  > record, unmodified from its pre-registration: Spearman **+0.014** (p = 0.96) for integrated
  > spring chlorophyll, **+0.179** (p = 0.52) for peak, and LOYO skill **−0.211 / −0.083** — worse
  > than the seasonal average. **Ship Component A.**
  >
  > ⚠ Say it precisely: **unproven at n = 15, not disproven.** Only |r| ≥ 0.52 can reach
  > significance here, and that limit was registered in advance so it is not a retrofit.
  >
  > ⚠⚠ The same test on **fluorescence** gives +0.718 (p = 0.003) — a clean confirmation of this
  > hypothesis that is **entirely a 2009 instrument recalibration**. A pre-registered sign does not
  > protect against a confounded response variable.
- **B2 (monthly resolution) dies if** per-month skill ≤ 0. Fall back to onset + magnitude + seasonal anomaly.
- **The 4–7 day layer dies if** skill ≤ 0 at those leads with the best available predictors. Ship 1–3 days and state the limit.
- **Nothing dies from an inconvenient result.** Report it and move on.

The falsification record is the most credible asset this project has. Two hypotheses have already been killed with our own tooling and pre-registered criteria. That is the story, and it only holds if we keep doing it.

---

## 13. What NOT to do

- Do not test SST → chlorophyll again in any form. Closed at three independent scales.
- Do not report raw R² without the climatology skill score beside it.
- Do not use OLCI values directly without bias correction — it damps the real seasonal cycle by 40%.
- Do not promise 7-day forecasts, complete-overturn prediction, or monthly values, until each is scored.
- Do not build the 1-D model before the MLD → bloom link is verified.
- Do not use random cross-validation splits.
- Do not block on request-based data.
- Do not let an impressive number into a pitch without checking what it beats.

# RESULTS — every validated number, what produced it, and when

> **Status:** current · **Opened:** 2026-08-06 · **Class:** append-only workspace
> **Owns:** the canonical value of every number this project quotes, and the command that regenerates it.
> **Does not own:** the plan ([docs/aqaba-forecast-system-brief.md](docs/aqaba-forecast-system-brief.md)), the narrative arc ([docs/findings-log.md](docs/findings-log.md)), rejected approaches ([docs/decisions.md](docs/decisions.md)).

**Read this first, every session.** Context on this project has been lost three times. A number
is only real here if this file names the command that prints it. If you cannot regenerate it,
you may not quote it.

## The one rule

Every predictive claim is scored against **day-of-year climatology** as the reference forecast.
Never against zero, never as raw R².

```text
skill = 1 - (MSE_model / MSE_climatology)

skill >  0   better than quoting the seasonal average
skill =  0   you have built a calendar
skill <  0   worse than doing nothing
```

Four findings in this project have died to an unchecked baseline. Assume any impressive number
is climatology until a script proves otherwise.

---

## Regenerate everything

```bash
python -m aqaba_chl.verification --report     # every §1 number below
pytest tests/test_verification.py tests/test_olci.py   # 27 guards on the scoring itself
```

`aqaba_chl/verification.py` is the scoring substrate. Nothing in §1 is copied from a previous
run or a docstring — it is grouped out of `data/processed/verification_log.parquet`, which is
rebuilt from the zarr store each time.

### How a scored row is made honest

Three leakage guards, all of which hold at once. Each is enforced by a named test, so removing
one fails the suite rather than quietly inflating the table.

```text
   observed record                          for the year being scored
  ┌──────────────────┐                     ┌──────────────────────────┐
  │ all OTHER years  │──── fit ───────────►│  harmonic climatology    │  guard 1: LOYO
  │                  │──── fit ───────────►│  anomaly + gap spreads   │  (test_climatology_
  └──────────────────┘                     └────────────┬─────────────┘   never_sees_the_year)
                                                        │
  ┌──────────────────┐                                  ▼
  │ this year, days  │──── issue-time state ──►┌──────────────────┐
  │ BEFORE target    │                         │    forecast      │  guard 3: only the past
  └──────────────────┘                         │  + 80% / 95% int │  (test_forecast_uses_no_
                                               └────────┬─────────┘   observation_after_issue)
  ┌──────────────────┐                                  │
  │ the target day   │──── withheld ────► then ─────────┴──► scored
  │  (an observation)│      at issue          as truth          │      guard 2: leave-today-out
  └──────────────────┘                                          ▼      (test_target_day_is_
                                              skill vs the climatology   never_visible)
                                              stored on the SAME row
```

```mermaid
flowchart LR
    OY["all OTHER years"] -->|fit| CLIM["harmonic climatology<br/>+ anomaly / gap spreads"]
    TY["this year, days<br/>BEFORE target"] -->|issue-time state| FC["forecast<br/>+ 80% / 95% interval"]
    CLIM --> FC
    TD["the target day<br/>(an observation)"] -.->|withheld at issue| FC
    TD -->|used as truth| SC["scored: skill vs the<br/>climatology on the same row"]
    FC --> SC

    classDef guard fill:#fff3cd,stroke:#856404,color:#000
    class CLIM,FC,SC guard
```

**What the diagram rules out:** there is no arrow from the target day into the forecast, and none
from the scored year into the climatology. Those two missing arrows are the whole difference
between a skill score and a self-portrait.

---

## §1 · Verified numbers

**Source:** `data/processed/goa_gridded.zarr`, MODIS-Aqua 4 km, GOA_NORTH box, 2016-01-01 →
2025-12-31, 3,653 days, `MIN_PIXELS = 5`.
**Regenerated:** 2026-08-06 · `python -m aqaba_chl.verification --report`

### 1.1 Coverage and revisit — the instrument side

| Quantity | Value | Prior claim | |
|---|---|---|---|
| Days on the axis | 3,653 | — | |
| Days observed | 1,141 | — | |
| Usable-day share | **31.2%** | 31.2% | ✅ confirmed |
| Median gap | **2 d** | 2 d | ✅ confirmed |
| Mean gap | **3.20 d** | 3.2 d | ✅ confirmed |
| Gaps ≥ 4 d | **29.5%** | 29.5% | ✅ confirmed |
| Longest gap | 41 d | — | new |

### 1.2 Anomaly memory — the ocean side

Log-chlorophyll anomaly autocorrelation, observed pairs only, climatology fitted on all years
(a description of the signal, not a forecast — do not quote as skill).

| Lag | Autocorr | n pairs | Prior claim | |
|---|---|---|---|---|
| 1 d | **+0.686** | 294 | +0.69 | ✅ |
| 2 d | +0.518 | 515 | — | |
| 3 d | **+0.549** | 276 | +0.55 | ✅ |
| 5 d | +0.315 | 449 | — | |
| 7 d | **+0.220** | 626 | +0.22 | ✅ |
| 14 d | +0.122 | 485 | — | |
| 30 d | +0.168 | 465 | — | ⚠ see below |
| 45 d | **−0.035** | 260 | ~0 | ✅ |

⚠ **Lag 30 (+0.168) is higher than lag 14 (+0.122), and lag 2 is lower than lag 3.** Each lag is
computed on a *different* set of pairs, so these are sampling noise, not structure. Do not build
anything on a non-monotonicity in this table. The e-folding claim of **2–3 days** rests on lags
1, 3 and 7, which have the largest n and are monotone.

### 1.3 The central mechanism finding — confirmed

The satellite revisits (median 2 d, mean 3.2 d) on the same timescale the signal forgets itself
(e-folding 2–3 d), and **29.5% of gaps exceed the decorrelation time outright**. Nearly a third
of the time an event can start, peak and decay between two looks.

**Forecasting is not failing because the ocean is unpredictable — the instrument samples slower
than the process.** A better model cannot fix this; a faster sensor can.

### 1.4 How much is just the calendar

⚠ **Four different numbers are all correct and they are not interchangeable.** Quote the space
and the validation, always.

| Space | Validation | R² | Use it for |
|---|---|---|---|
| log chl | in-sample, all years | **0.699** | describing the signal — this is the brief's "69.9%" |
| log chl | leave-one-year-out | **0.684** | **the baseline every skill score divides by** |
| raw mg m⁻³ | in-sample, all years | 0.340 | nothing — reported only to close the gap below |
| raw mg m⁻³ | leave-one-year-out | 0.327 | comparison with `cross_region` |

⚠ **Unreconciled with [findings-log §2.2](docs/findings-log.md), which reports 0.125 for Aqaba.**
That value is not reproducible from this store at any pixel threshold (1/3/5/10 all give 0.327
linear, 0.684 log). **Leading hypothesis, untested:** `cross_region.py` uses the *whole gulf*
box (27.85–29.60 °N — 195 km, including the Strait of Tiran), whereas everything here uses
GOA_NORTH (29.00–29.55 °N, the head only). Two different water bodies with different seasonal
regimes would explain a diluted seasonal cycle. `cross_region._loyo_r2`'s own docstring says
"chl 28%", which sits closer to our 0.327 than to 0.125 — so **there are three values in
circulation, not two.** Settling it needs a full-gulf pull; until then quote neither as
"Aqaba's climatology".

### 1.5 Nowcast skill — scored, lead 1

One row per scored day. A scored day is one whose observation was withheld at issue time and
then used as truth, so **no row can be `observation`** — grading a measurement against itself
is circular.

| basis | n | skill vs clim | R² forecast | R² climatology |
|---|---|---|---|---|
| climatology | 337 | +0.000 (by construction) | 0.665 | 0.665 |
| persistence | 804 | **+0.175** | 0.745 | 0.691 |
| **all scored days** | **1,141** | **+0.123** | 0.723 | 0.684 |

**The honest headline is +0.084, not +0.123.** See §2.1 — the cap was searched, and +0.123 is
what you get when the search sees every year.

### 1.6 Day census — what the product says on a calendar day

⚠ **A different question from §1.5 and the two must never be mixed.** The census denominator is
every calendar day including days nobody ever observed; the scoring denominator is days with a
withheld answer. Both are correct; quoting one as the other is how two incompatible basis splits
got into this project's notes.

| basis | days | share |
|---|---|---|
| observation | 1,141 | **31.2%** |
| persistence | 1,632 | **44.7%** |
| climatology only | 880 | **24.1%** |
| *(memo)* not observed at all | 2,512 | 68.8% |

⚠ **The two splits in circulation are both wrong.** The brief §2 flags a disagreement between
34.2/20.2/45.6 and 30.8/23.0/46.2 and asks for it to be resolved. **Neither is reproducible.**
The correct census under the shipped configuration is **31.2 / 44.7 / 24.1**; under the old
1-day cap it was **31.2 / 23.2 / 45.6**. The "45.6% blind" figure quoted throughout the brief and
the old nowcast docstring was correct *for the 1-day cap* and is now **24.1%**. Use the numbers
in this table and delete the others on sight.

### 1.7 Interval calibration — brief rule 6

Nominal vs empirical coverage, lead 1.

| basis | n | nominal 80% | got | nominal 95% | got |
|---|---|---|---|---|---|
| climatology | 337 | 0.80 | 0.745 | 0.95 | 0.958 |
| persistence | 804 | 0.80 | **0.790** | 0.95 | **0.940** |
| all | 1,141 | 0.80 | **0.777** | 0.95 | **0.946** |

Both intervals are calibrated within ~2.5 points. The persistence intervals are sized from the
distribution of the *anomaly increment over the gap*, not from the anomaly's own spread — sizing
them the second way reports a nominal 80% that contains ~97% of actuals, which is
calibrated-looking arithmetic and useless in a contract.

---

## §2 · What changed on 2026-08-06

### 2.1 REVERSAL — the persistence cap was 1 day and 1 was wrong

**Retired claim** (carried in `nowcast.py`): *"Never extend the persistence term past 1 day. It
is measured as harmful at 3 days (skill −0.374)."*

**Regenerated, lead 1, one row per scored day:**

| gap | n | skill vs climatology |
|---|---|---|
| 1 d | 294 | **+0.326** |
| 2 d | 398 | **+0.117** |
| 3 d | 112 | **+0.124** |
| 4 d | 57 | −0.255 |
| 5 d | 122 | −0.011 |
| 6 d | 31 | +0.279 *(n too small)* |
| 7 d | 74 | −0.097 |

Gap-3 persistence scores **+0.124 on 112 days**, not −0.374. The −0.374 figure is not reproducible
by any definition in this codebase and is **retired**. Do not restore it without a script that
prints it.

**What replaced it.** `PERSISTENCE_MAX_AGE_D` = **3**, selected over the registered set
{1,2,3,4,5,7} by nested leave-one-year-out — the cap is chosen on the other years, then scored on
the held-out one. 8 of 10 years pick 3; the other two pick 2.

| Measure | Value |
|---|---|
| Skill, cap = 1 (the old default) | +0.062 |
| Skill, cap tuned on all years | +0.123 ← **inflated, do not quote** |
| **Skill, nested selection** | **+0.084** ← the real number |
| Selection bias thereby measured | **0.039** |
| Days served by climatology alone | 45.6% → **24.1%** |

**Permutation test**, search rebuilt inside all 2,000 shuffles (brief §7 / §11 rule 3):
observed **+0.0838** against a null of **−0.214 ± 0.050**, null max −0.086 → **p = 0.0005**.

⚠ **What that p-value does and does not say.** The null is "the last observation's anomaly says
nothing about today's", and its distribution is centred well below zero because a random
anomaly *adds* variance. So the test cleanly establishes that persistence carries information —
it does **not** independently validate the choice of 3 over 2. That claim rests on the nested
score alone, and 8-of-10 years agreeing is a small majority on 10 points.

### 2.2 KILL — the 4–7 day layer, per brief §12

Two measurements, both leave-one-year-out, one row per scored day:

| lead | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| cap in force (as shipped) | +0.123 | +0.019 | −0.061 | 0.000 | 0.000 | 0.000 | 0.000 |
| persistence forced at every lead | +0.084 | −0.038 | −0.154 | −0.222 | −0.269 | −0.349 | −0.426 |

The first row's zeros are **climatology by construction and are not evidence** — past the cap the
system simply returns the seasonal average. The second row is the evidence: given the best
predictor available, every horizon beyond the first is measurably worse than quoting the
seasonal average, degrading monotonically to −0.426 at day 7.

> **Kill criterion met.** Brief §12: *"The 4–7 day layer dies if skill ≤ 0 at those leads with
> the best available predictors."* It is ≤ 0 at every lead from 2 onward. **Ship days 0–1 and
> state the limit.** Do not promise 7 days in any external material.

This is a mechanistic death, not a modelling failure: §1.2 gives the anomaly 2–3 days of memory,
so by lead 4 there is nothing left to carry. **The dead zone is a feature of the pitch.**

### 2.3 WORKS — bias-corrected OLCI, the brief's largest available improvement

Brief §5 A1 improvement 1. **It delivers coverage; the skill gain does not survive blocking —
see the warning below before quoting anything from this section.**
**Window: 2016-04-26 → 2024-12-31 (3,172 days)** —
shorter at both ends than the MODIS store, so every number here is on that window and the
MODIS-only column is recomputed on it for a like-for-like comparison.

**The correction is a shrinkage, not a distribution match — and this is the part that is easy to
get wrong.** Measured on 769 days both sensors saw:

| Quantity | MODIS | OLCI |
|---|---|---|
| Days seen (this window) | 31.6% | **69.7%** |
| Median chl, mg m⁻³ | 0.191 | 0.358 *(1.9×)* |
| Seasonal log-amplitude | 0.542 | 0.372 *(damped 31%)* |
| Anomaly autocorr @ 1 d | +0.686 | **+0.066** |
| corr(MODIS anomaly, OLCI anomaly) | — | **+0.461** |
| regression slope, MODIS anom ~ OLCI anom | — | **+0.297** |

The last two lines are the finding. OLCI's departures **do** carry information (r = +0.46) but are
**three times too large** for it. So:

```text
log_chl_corrected(t) = climatology_MODIS(t) + β · anomaly_OLCI(t),   β ≈ 0.30
```

⚠ **Do not quantile-map.** The obvious reading of "bias-correct onto the MODIS scale" is to force
OLCI's distribution onto MODIS's — which preserves variance by construction, and OLCI's anomaly
variance is mostly scene-level noise. That would transplant the noise onto the MODIS scale and
make the product worse while looking better calibrated. Regression shrinks; quantile mapping does
not. `aqaba_chl/olci.py` implements the former, and
`tests/test_olci.py::test_corrected_series_has_smaller_anomaly_variance_than_raw_olci` is the
guard against a future change quietly switching to the latter.

**β is stable leave-one-year-out** — 0.266 to 0.324 across 9 years, r = 0.43–0.49, ≥657 matched
training days each. Not a fitted artefact.

**Scored against MODIS truth, lead 0, same 1,002 scored days:**

| Configuration | basis | n | skill vs climatology |
|---|---|---|---|
| **A · MODIS only** | climatology | 296 | 0.000 |
| | persistence | 706 | +0.129 |
| | **all** | **1,002** | **+0.088** |
| **B · MODIS + corrected OLCI** | climatology | **3** | 0.000 |
| | olci | 718 | +0.104 |
| | persistence | 281 | +0.260 |
| | **all** | **1,002** | **+0.142** |

Calibration holds: 79.4% empirical against nominal 80%, 94.2% against 95%.

⚠⚠ **THE SKILL GAIN DOES NOT SURVIVE BLOCKING. Do not quote +0.142 as an improvement.**

The pooled +0.088 → +0.142 is one number computed over nine years, and this project's own rules
(§11 rule 2) require blocking by year. Blocked:

| Test | Result |
|---|---|
| Years where OLCI helps | **6 of 9** — sign test p = **0.254** |
| Worst years | 2018 **−0.339**, 2016 **−0.291** |
| Best years | 2020 **+0.360**, 2019 **+0.293** |
| Year-blocked bootstrap of the pooled delta, 5,000 draws | **+0.054, 95% CI [−0.077, +0.176]** |
| P(delta > 0) | **0.798** |

**The confidence interval crosses zero.** At n = 9 years the skill gain is not distinguishable
from no gain. This is the same shape as the failure that killed the latitude headline
([findings-log §2.5](docs/findings-log.md)) — an impressive pooled statistic that a year-blocked
resample does not support — and it was caught here before it reached a pitch.

**What OLCI does buy, and this part is not a statistical claim at all:**

| | Claim type | Status |
|---|---|---|
| Climatology-only days 24.2% → **0.6%** | a **count**, not an estimate | ✅ solid |
| Shrinkage β = 0.266–0.324 across 9 LOYO folds | ≥657 matched days per fold | ✅ stable |
| corr(MODIS anom, OLCI anom) = +0.461, n = 769 | large sample | ✅ solid |
| Intervals stay calibrated with OLCI in the mix | 79.4% / 94.2% | ✅ holds |
| **Skill improves** | 9 annual blocks | ❌ **not established** |

**So state it this way:** OLCI converts days on which the product could say nothing into days on
which it can say something, with calibrated uncertainty and honest provenance. That was the
brief's own stated binding constraint — *"the binding constraint is blind days, not model skill"*.
Whether it also improves accuracy is **unresolved at n = 9 years and should be re-tested once the
backfill extends the record**, which is the single cheapest way to settle it.

**Calendar-day census, same window:**

| | observation | persistence | **climatology only** |
|---|---|---|---|
| MODIS only | 31.6% | 44.2% | **24.2%** |
| **+ corrected OLCI** | 77.1% | 22.3% | **0.6%** |

⚠ **Two honesty constraints on how this is stated.**

1. **A corrected-OLCI day is not a MODIS day.** Its anomaly is shrunk by β ≈ 0.30, so it carries
   roughly a third of an anomaly. "77.1% observation" is true only in the sense of *some
   current-state information*; those days score +0.104 against a MODIS day's +0.260. Report
   coverage and information content together or not at all.
2. **OLCI availability is correlated with MODIS availability, and the skill numbers are measured
   on the favourable subset.** OLCI is available on **76.7%** of days MODIS saw but only **66.5%**
   of days MODIS was blind — both sensors like a clear sky. Scored days are MODIS days by
   necessity, so +0.142 is measured where OLCI is 10 points more available than it will be
   operationally. **The true operational figure is somewhat below +0.142** and cannot be measured
   without an independent truth source on MODIS-blind days — which is what the in-situ record is
   for, and it is [blocked](#3--still-blocked-and-what-it-blocks).

### 2.3b Built — the verification log (brief §5 A3)

`aqaba_chl/verification.py`, backfilled over the whole historical record → 9,128 rows,
1,141 scored target days, leads 0–7, at `data/processed/verification_log.parquet`. Schema is the
brief's A3 spec plus `sq_error` / `sq_error_clim` stored per row.

⚠ **Deviation from the A3 spec, deliberate:** the spec's per-forecast `skill_vs_clim` column is
not stored. `1 − e²/e²_clim` on a single row explodes whenever an actual happens to land on the
climatology, and averaging such rows lets one day dominate a table. The two squared errors are
stored instead and skill is computed as `1 − Σe²/Σe²_clim` at aggregation time, which is the
same quantity when pooled and finite when not.

### 2.4 Unblocked — Earthdata credentials

`~/.netrc` authenticates; CMR returns 366 daily 4 km granules for 2004. Blocker #1 in brief §9 is
closed. MERRA-2 dust via GES DISC is **not** re-verified — that needs its own check.

---

## §3 · Still blocked, and what it blocks

| Blocker | Blocks | Nature |
|---|---|---|
| `data/raw/nmp/` **absent from this machine** | **Component B Step 1 entirely** — winter MLD → spring bloom, the test that decides whether the seasonal route exists | Manual. The portal 403s every scripted client; a human with a browser must fetch the 322 MB. See [docs/scarcity/winter-mixing-bloom-preregistration.md](docs/scarcity/winter-mixing-bloom-preregistration.md) §5 |
| CDS **licence not accepted** (credential itself works) | ERA5 pull → cumulative winter heat loss → the whole B1 physics chain | **One click, by a human, ~30 s** — see below |
| MERRA-2 GES DISC authorisation unverified | Dust deposition, the real nutrient input to this gulf | Unknown until tried |

### ERA5 — credential installed 2026-08-06, one manual step remains

`~/.cdsapirc` is written (outside the repo — it is a credential and must never be committed) and
`cdsapi>=0.7` is declared in `pyproject.toml [ingest]`. A live retrieve reaches the server and
authenticates, then stops at:

```text
403 Forbidden — required licences not accepted
https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels?tab=download#manage-licences
```

**A human must open that URL once and accept the licence**, per brief §9's "Free CDS account +
accept dataset licence". Nothing else is blocking ERA5. Re-probe with:

```bash
python -c "
import cdsapi; cdsapi.Client().retrieve('reanalysis-era5-single-levels',
 {'product_type':'reanalysis','variable':['surface_latent_heat_flux'],'year':'2020',
  'month':'01','day':'15','time':'12:00','area':[29.6,34.15,27.85,35.25],'format':'netcdf'},
 '/tmp/era5_probe.nc')"
```

⚠ **The pre-registration for Component B Step 1 is written and unrun** — sign registered
**POSITIVE**, n ≈ 14, and it is registered in advance that a null result at n = 14 means
*underpowered*, not *no relationship* (a true r = 0.6 is detected 63% of the time). Do not run it
and then decide what it meant.

---

## §4 · Run log

Append a dated block per experiment. Never rewrite an existing one — if a number is superseded,
add a new block and mark the old one.

### 2026-08-06 · MODIS backfill to mission start — `[in progress]`

`bash scripts/backfill_modis.sh 2002 2015` → one zarr per year under `data/interim/backfill/`,
chlorophyll only, ~5 min/year. Per-year outputs so a failed year costs a year, not a run
(findings-log §4 trap 9 cost an hour twice).

**Why chlorophyll only:** SST is not a predictor here (brief §3 closes SST → chl at three
independent scales) and its granules cannot be streamed, so including it means downloading ~12 MB
global files for 5,000 days to keep 143 pixels from each.

**Why it matters:** in-situ runs 2004–2018, gridded satellite currently starts 2016 → the overlap
is **2 years**. Backfilling turns that into ~14 and is the critical path for ever validating the
satellite against water.

Days with ≥1 valid pixel, as years land: 2002 → 61 (partial year, mission starts July), 2003 → 128,
2004 → 124, 2005 → 115, 2006 → 118.

**Independent validation of the backfilled years** — the pipeline was told nothing about the
seasonal cycle, so its reappearance in years never previously processed is a real check:

| | p5 | median | p95 | peak month | trough month |
|---|---|---|---|---|---|
| 2016–2025 (known good) | 0.092 | 0.191 | 0.327 | 3 | 8 |
| 2002–2007 (backfilled) | 0.105 | 0.184 | 0.319 | 4 | 8 |

Correlation of the two monthly-median cycles: **+0.956**. Distributions agree to ~0.01 mg m⁻³ at
every quantile. The one-month peak offset is within what 5.5 years of ~120 days each supports.

Merge is gated by `scripts/merge_backfill.py` (dry run by default, refuses to write while whole
years are missing — see [decisions.md](docs/decisions.md) for why that gate is deliberately
strict).

### 2026-08-06 · Verification log built and §2 numbers regenerated — `[complete]`

Everything in §1 and §2 above. Every prior claim in brief §2 either confirmed or corrected;
corrections are §2.1 (persistence cap), §2.2 (4–7 day kill), §1.6 (basis split) and §1.4 (the
climatology R² that turns out to be four numbers).

Code: `aqaba_chl/verification.py` (new), `aqaba_chl/nowcast.py` (cap 1 → 3, docstring numbers
replaced with regenerated ones), `tests/test_verification.py` (16 guards).

### 2026-08-06 · OLCI bias correction and dual-source nowcast — `[complete]`

§2.3 above. Code: `aqaba_chl/olci.py` (new), `aqaba_chl/verification.py` `backfill(secondary=…)`,
`aqaba_chl/nowcast.py` `nowcast(secondary=…)`, `tests/test_olci.py` (14 guards).

Wired through to the product surface — `nowcast()` now returns `basis="olci"` on days MODIS
missed and OLCI saw. Passing no `secondary` reproduces the previous behaviour exactly
(`test_nowcast_without_secondary_is_unchanged` asserts object equality, not approximate).

```python
from aqaba_chl.nowcast import basin_series, nowcast
from aqaba_chl.olci import olci_series, correct_to_modis

m = basin_series()
corrected, diag = correct_to_modis(m, olci_series())   # ~90 s, LOYO
print(nowcast(m, secondary=corrected))                 # basis: observation | olci | persistence | climatology
```

### 2026-08-06 · Things deliberately NOT done

- **SST was not pulled in the backfill.** Brief §3 closes SST → chlorophyll at three independent
  scales and §13 forbids a fourth variant. Including it would have meant downloading ~12 MB global
  granules for 5,000 days to keep 143 pixels from each, for a variable no model here may use.
- **The 4–7 day probabilistic layer was not built.** It was scored first, as brief §5 A2 requires,
  and it failed its own kill criterion (§2.2). Building it would have been work spent on a product
  we have measured to be worse than a seasonal average.
- **`cross_region`'s 0.125 was not chased to ground.** The hypothesis in §1.4 is testable with a
  full-gulf pull and is not on the critical path; the risk is only that a stale number gets
  quoted, and §1.4 now says which numbers may be quoted.

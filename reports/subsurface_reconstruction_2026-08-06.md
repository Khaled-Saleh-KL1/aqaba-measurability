# Can surface data locate the deep chlorophyll maximum?

> 2026-08-06 · Aqaba only — the only basin with CTD profiles.
> Code: `aqaba_chl/gulf/subsurface.py` · targets from `aqaba_chl/insitu/derived.py`

## Why

An ocean-colour sensor sees ~1 optical depth. Aqaba's population sits at 50–150 m. Measured
DCM depth predicts satellite chlorophyll at r = −0.295 (deseasonalised), so a satellite
"decline" is ambiguous between **biomass lost** and **biomass moved deeper**. This tests
whether surface-observable variables can tell them apart.

## A target bug found first

An unbounded fluorescence argmax returned DCM depths to **694 m**, and 10.1% of casts placed
the peak below 150 m — in water whose euphotic depth (Secchi → Kd) has a median of **65 m**.
Those are the fluorometer's noise floor, not chlorophyll maxima. Bounding the search at
150 m (≈2× the 90th-percentile euphotic depth, set from the light field, not tuned against
model skill) cut the target's spread from **σ = 79 m to σ = 30 m**. Before the fix the task
looked impossible; the impossibility was in the label, not the ocean.

## Result

Leave-one-year-out over 15 years. Predictors are **surface-only** — nothing measured by the
cast itself, or the model would leak its own answer and be useless without a ship.

| Target | Predictors | R² (held out) | R² climatology | Skill vs clim |
|---|---|---|---|---|
| DCM depth | SST + calendar | +0.117 | +0.122 | −0.005 |
| **DCM depth** | **+ satellite chl** | **+0.195** | +0.109 | **+0.097** |
| DCM depth | + wind | +0.160 | +0.109 | +0.058 |
| **DCM prominence** | **+ satellite chl** | **+0.646** | +0.601 | **+0.111** |
| MLD | SST + calendar | +0.673 | +0.658 | +0.044 |

**Satellite chlorophyll is the informative predictor.** SST and the calendar alone add
nothing (skill −0.005). Wind *reduces* skill — overfitting at n = 173.

Permutation test, shuffling only satellite chlorophyll within year so every other structure
is preserved (400 shuffles):

```
DCM depth       observed +0.097   null median -0.023   null p95 -0.003   p = 0.0025
DCM prominence  observed +0.111   null median -0.040   null p95 -0.008   p = 0.0025
```

## What this is and is not

**Is:** the first thing in this project that beats a day-of-year climatology on held-out
years. Surface chlorophyll genuinely carries information about where the subsurface maximum
sits, beyond the seasonal cycle. Physically coherent — a shallower DCM is more visible from
space.

**Is not a product.** R² = 0.195 and RMSE = 27 m against a target spanning 50–150 m. That
cannot adjudicate "died vs sank" on any individual date. It supports a seasonal or
climatological statement, not an event-level one.

**Scope:** Aqaba only. No other basin has CTD profiles, so this cannot be validated
elsewhere with existing data.

## Next, in order of expected value

1. Calibrate CTD fluorescence against the 8,487 bottle chlorophyll measurements to recover
   *integrated column* chlorophyll — currently impossible, per-cast gain varies 166×. That
   would turn "where is the DCM" into "how much biomass is there", which is the question.
2. Retrain on OC-CCI rather than VIIRS: 29 years, land-masked, and the mask is what rescued
   the headline result.
3. Widen the ±4-day satellite match, which currently halves n from 346 to 173.

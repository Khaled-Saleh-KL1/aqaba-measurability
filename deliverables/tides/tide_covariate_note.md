# Tide stage at satellite overpass — a covariate, modelled

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.tides --write`  
> **Scope:** GULF  
> **Provenance tier:** INGEST+ADD — someone measured, we QC'd and fused  
> **Fitness:** FIT for stratifying composites by tide state; NOT FIT for any claim about measured water level, and NOT the sea-level trend  
> **Audience:** the coastal and benthic workstreams; anyone comparing two composites  
> **Generated:** 2026-08-10

**3,372 satellite acquisitions carry a modelled tide height**, spanning
2013-04-08 → 2026-08-06, range
**-0.48 to +0.55 m**.

## What this is for

A **covariate**. It tells the coastal and benthic work whether two composites are comparable
across tide state — a shoreline measured at +0.5 m and one measured at −0.5 m are not the same
shoreline, and at this range the difference is comparable to the change being looked for.

## ⚠ What it is not

**It is not a measurement.** 100% of these values are extrapolated, and the model is
evaluated **11.1 km** from the Reserve because EOT20 has no wet cell there. With
extrapolation off it returns a masked value at every timestep — there is no unextrapolated
version of this table.

**It is not the sea-level trend.** That verdict is a separate FAIL on coverage: 3 gauges, 0 of them
Jordanian, the longest 10 years with a 38-year hole. Nothing in this file speaks to sea level.

## Per sensor

| sensor | acquisitions | min (m) | max (m) | mean (m) | sd (m) |
|---|---|---|---|---|---|
| landsat | 491 | -0.476 | +0.453 | -0.035 | 0.220 |
| sentinel1 | 1,379 | -0.370 | +0.553 | +0.080 | 0.219 |
| sentinel2 | 1,502 | -0.479 | +0.454 | -0.024 | 0.213 |

## Why reaching 11.1 km is defensible, and where it stops being so

The tide at the head of this gulf co-oscillates with the Red Sea and is spatially near-uniform:
**M2 amplitude spreads 0.78 cm** across the gulf head and **M2 phase has a circular sd of
0.47° = 1.0 min**. Extrapolating a signal that flat over 11 km moves it by far less than the
sampling interval of anything it is used to stratify.

⚠ **That argument covers M2, S2, N2, K1 and K2 only.** The minor constituents (2N2, J1, M4, S1)
spread **30–150 minutes** of phase at 0.2–4 cm amplitude, so this table must not be used for any
question that turns on their timing.

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.tides --write`. Every figure above comes from that command; none is typed in here.

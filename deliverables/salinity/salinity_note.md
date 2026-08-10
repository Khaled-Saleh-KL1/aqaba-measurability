# Salinity, depth-resolved — held all along, and in-water only

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.salinity --write`  
> **Scope:** Eilat / northern gulf stations, lat 29.4–29.6  
> **Provenance tier:** ORIGINATE — we measured it  
> **Fitness:** FIT for a depth-resolved pre-discharge baseline and for stratification context; NOT FIT for real-time monitoring or for any trend claim  
> **Audience:** the desalination project company and its independent monitors; ASEZA  
> **Generated:** 2026-08-10

**195 casts** at **4 stations**, 2004–
2018, **211,358 depth-binned salinity samples** after screening to a physically
possible band (30–45). Depth reaches **863 m**.

## ⚠ The correction this artefact carries

Salinity was recorded as a **satellite limitation** — true, and beside the point. It was never
asked whether the project already held it in situ. It did. A capability can be absent from the
remote-sensing record and sitting in a filing cabinet, and only an inventory of what is *held*
finds that; no amount of further satellite work would have.

## Why depth, and why this is permanently in-water

**Brine is denser than seawater and sinks.** The discharge signature that matters is at depth, and
**no satellite will ever retrieve it.** The surface thermal plume is real and partial; a monitoring
design that stops at the surface is measuring the half that is easy rather than the half that
carries the impact.

## Salinity by depth bin — the top 12 bins

| depth (m) | n | mean | sd | min | max |
|---|---|---|---|---|---|
| 0 | 441 | 40.611 | 0.510 | 31.86 | 41.33 |
| 1 | 489 | 40.631 | 0.637 | 31.07 | 41.34 |
| 2 | 506 | 40.670 | 0.166 | 39.25 | 41.26 |
| 3 | 507 | 40.658 | 0.180 | 38.68 | 41.17 |
| 4 | 508 | 40.651 | 0.190 | 38.37 | 41.30 |
| 5 | 508 | 40.657 | 0.135 | 39.71 | 41.20 |
| 6 | 508 | 40.658 | 0.130 | 39.68 | 41.04 |
| 7 | 508 | 40.657 | 0.126 | 39.89 | 41.09 |
| 8 | 508 | 40.657 | 0.124 | 40.06 | 40.91 |
| 9 | 508 | 40.656 | 0.123 | 40.06 | 40.97 |
| 10 | 508 | 40.656 | 0.121 | 40.07 | 40.92 |
| 11 | 508 | 40.653 | 0.122 | 39.88 | 40.89 |

## Era check

The fluorometer in this same record carries **two undisclosed recalibration breaks**, so every
NMP-derived series is reported across the same era boundaries rather than pooled — not because a
salinity break is known, but so a reader can see the check ran.

| era | n | mean | median |
|---|---|---|---|
| ≤2009 | 81,117 | 40.686 | 40.711 |
| 2010–2012 | 41,735 | 40.660 | 40.702 |
| >2012 | 88,506 | 40.666 | 40.683 |

## What it does not do

**Not real time** — the newest cast is 2018. An operational discharge programme
needs an in-water sensor; that is a procurement, not an analysis.

**Not a trend.** Station occupancy is uneven across years and these are opportunistic cruise casts,
so a change in the mean between eras is a change in where and when the ship went at least as much
as a change in the water.

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.salinity --write`. Every figure above comes from that command; none is typed in here.

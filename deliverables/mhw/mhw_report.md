# Marine heatwaves — NOAA says when, we say where, neither does both

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.mhw --write`  
> **Scope:** GULF  
> **Provenance tier:** INGEST+ADD — someone measured, we QC'd and fused  
> **Fitness:** FIT for a basin event catalogue (NOAA's half) and for reef-scale spatial context (ours); NOT FIT for a 100 m event count, which the definition forbids  
> **Audience:** reef managers; anyone quoting a heatwave count for this gulf  
> **Generated:** 2026-08-10

## The pair, and which half is whose

| half | source | resolution | what it answers |
| --- | --- | --- | --- |
| **WHEN** | **NOAA CRW** — theirs, attributed | 5 km, daily | the event catalogue below |
| **WHERE** | **ours** | 100 m, ~7% of days | the only source at reef scale |

**Neither product does both, and the honest deliverable is the pair.**

## WHEN — NOAA CRW's catalogue (every figure in this section is NOAA's)

- **104 events**, **2,296 MHW days**
- longest: **203 d** from **2020-08-24**
- most intense: **3.70 K** on **2024-08-28**
- mean intensity **1.09 K**, mean duration **22.1 d**

| category | events |
|---|---|
| Moderate | 65 |
| Strong | 32 |
| Severe | 6 |
| Extreme | 1 |

## WHERE — ours, at 100 m

Our record is the **only** source that resolves this Reserve: CRW's 5 km cell is **26.8 km²**,
which is **9.6×** the 2.8 km² gazetted Reserve, and the Reserve spans three of those cells. A
CRW-derived event is a basin statement; where within the Reserve it was warm is ours alone.

⚠ **Preconditioned on harmonisation.** The exceedance figure that makes our half quantitative —
**21.1% uncorrected against 37.8% harmonised** — depends on the cross-sensor correction. Crossing
2013 without it publishes a number wrong by roughly a factor of two.

## ⚠ What this pair cannot become

**Not a 100 m event catalogue.** Hobday's metrics are integrals over consecutive days and we
observe 7.34% of them. **Interpolating to daily was rejected before the run**: it manufactures the
quantity being measured.

**Not a Reserve-scale event count.** The events above are NOAA's, on a 5 km grid, and belong to the
basin.

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.mhw --write`. Every figure above comes from that command; none is typed in here.

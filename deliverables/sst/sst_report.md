# Sea temperature at 100 m — and the accuracy that mapping actually uses

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.sst --write`  
> **Scope:** GULF  
> **Provenance tier:** ORIGINATE — we measured it  
> **Fitness:** FIT for pixel-to-pixel spatial comparison at 0.112 K; NOT FIT for absolute thermometry, and NOT FIT across the 2013 boundary without harmonisation  
> **Audience:** ASEZA; desalination lenders and their monitors; reef managers  
> **Generated:** 2026-08-10

**1,452 usable scenes**, 1984-04-15 → 2026-07-24, scene means over
the registered open-water patch.

> ⚠ **DISCREPANCY — UNRESOLVED.** usable scene count: documented **1,435**, this command prints **1,452**. Not investigated; flagged rather than chased under a delivery deadline. Do not quote either figure until it is resolved. The archive was re-run on 2026-08-10 to recover read failures; the census rows may not have moved with it.

## The two accuracies, and which one mapping uses

| quantity | value | what it is for |
| --- | --- | --- |
| absolute accuracy vs in-situ | **1.386 K** (n = 18 pairs, **12 independent casts**) | comparing a pixel to a thermometer |
| **per-pixel spatial noise** | **0.112 K** | **comparing one pixel to its neighbour** |

⚠ **Every spatial product this project makes rests on the second number.** A plume, a refugium, a
cross-shore gradient — all are pixel-to-pixel comparisons, and the 1.386 K figure is the wrong
yardstick for them. ⚠ The 18 pairs come from only 12 independent casts; the cast-clustered
interval is **[−0.957, +0.430]** against a naive **[−0.846, +0.462]**.

## By instrument — and they are NOT joined

| instrument | scenes | first | last | mean °C | mean sd K |
|---|---|---|---|---|---|
| etm+ | 97 | 1999-08 | 2023-08 | 23.64 | 0.242 |
| tirs | 572 | 2013-03 | 2026-07 | 24.89 | 0.158 |
| tm | 783 | 1984-04 | 2011-10 | 23.22 | 0.237 |

⚠⚠ **ETM+ sits −0.811 K from TIRS.** This series is delivered **uncorrected**. Any statistic that
crosses the 2013 boundary — a trend, a heatwave count, a degree-heating accumulation — must apply
the harmonisation first; see `deliverables/harmonisation/`. Exceedance over the same record is
**21.1% uncorrected against 37.8% harmonised**, a 16.7 pp gap that looks entirely reasonable either
way.

## Coverage by month

| month | scenes | mean °C |
|---|---|---|
| 01 | 111.0 | 21.41 |
| 02 | 103.0 | 20.89 |
| 03 | 99.0 | 21.61 |
| 04 | 107.0 | 21.60 |
| 05 | 107.0 | 23.18 |
| 06 | 117.0 | 24.32 |
| 07 | 156.0 | 26.22 |
| 08 | 150.0 | 26.96 |
| 09 | 137.0 | 25.83 |
| 10 | 131.0 | 25.13 |
| 11 | 123.0 | 24.00 |
| 12 | 111.0 | 22.48 |

## What this is not

**Not a daily record.** Landsat revisits every 8–16 days and the archive observes ~7% of calendar
days. Anything defined on consecutive days — Hobday marine-heatwave metrics above all — cannot be
computed from it, and interpolating to daily manufactures the quantity being measured.

**Not gap-free.** 2012 has no usable scene and is left empty rather than filled.

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.sst --write`. Every figure above comes from that command; none is typed in here.

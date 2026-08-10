# Water clarity — a hand-read disk, and the only instrument that sees this

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.clarity --write`  
> **Scope:** Eilat / northern gulf stations, lat 29.4–29.6  
> **Provenance tier:** INGEST+ADD — someone measured, we QC'd and fused  
> **Fitness:** FIT for a clarity baseline and a directional trend; NOT FIT as a chlorophyll or turbidity proxy, and NOT independently corroborated  
> **Audience:** ASEZA; anyone deciding whether to keep funding the Secchi programme  
> **Generated:** 2026-08-10

**1,194 Secchi readings analysed** at **8 stations**,
2004–2018. Median **24.0 m**, IQR
**6.0 m** (25% of the median) — exceptionally clear
water, and variable enough to carry a signal.

## ⚠ The count, stated exactly

The record holds **1,223** `Sechi_depth(m)` values. **29 are exactly 0.0 m** and are
sentinels, not readings — a disk is never seen at the surface. Every figure on this page is over
the remaining **1,194**. 1,223 − 29 = 1,194.

## ⛔ THE CLEARING TREND DOES NOT SURVIVE THE RECORD. THE RECORD IS A SAWTOOTH.

**`+0.25 m/yr` must not be quoted.** It appears in `NUMBERS.md` citing `light.gate_a1`, and **that
command does not compute it** — it prints two within-era slopes and no pooled trend. The only
`0.250` in its output is `iqr_over_median`, the IQR as a share of the median: not a rate, matching
by coincidence.

Worse than uncomputed, the claim is **contradicted by the record**. Measured:

| | |
| --- | --- |
| early-era fit | **+0.287 m/yr**, reaching **25.32 m** at the boundary |
| late-era fit | **+0.239 m/yr**, restarting at **23.36 m** |
| **reset at 2011** | **-1.97 m** |
| pooled fit, whole record | **+0.066 m/yr** |
| era means | 24.22 m vs 24.21 m — **0.01 m apart in 15 years** |

The series climbs about **2.0 m** across the first era, drops **2.0 m** at
the 2011 boundary, then climbs **1.4 m** again. The rise and the reset very
nearly cancel: over fifteen years the two era means differ by
**0.01 m**.

⚠⚠ **`checks.era_step` reports NO DETECTABLE STEP here, on both `mean` and `median`, and that null
is not evidence.** It compares era *levels*, and a sawtooth has equal levels by construction —
24.22 against 24.21. The standing rule applies to the test as
much as to the hypothesis: **a null indicts the implementation.** `era_step` is the wrong
instrument for this shape, and its clean answer is what let the trend stand.

**What a monotone rise that resets when the observer changes looks like is observer drift**, not
water. This page previously warned that consistent within-era slopes rule out a step artefact but
**not** a gradual observer drift. That is no longer a caveat — it is the measurement.

### The honest statement

**No clearing trend is demonstrated.** Over the full record the pooled fit is
**+0.066 m/yr** and the two era means are **0.01 m**
apart. The within-era slopes below are real and must be reported **with the reset beside them** or
they are the claim this page exists to retract.

Split at the 2011 boundary the record's documented observer change defines:

- ≤2011: **+0.287 m/yr** (635 readings)
- >2011: **+0.239 m/yr** (559 readings)

⚠ **Both are steep, both are real, and neither is a clearing rate.** Each era rises by about the
amount the record then loses at the boundary. Quoting either slope without the reset beside it
converts an instrument artefact into an environmental finding.

## ⚠⚠ No independent corroboration exists, and none is coming from space

Satellite Kd over this water spans **0.023–0.050 m⁻¹** against a **±30–40%** retrieval error. The
error bar is the whole signal, so Kd cannot confirm or refute this trend at any processing effort —
it is not an implementation problem. **The Secchi programme is the only instrument that sees this,
which is precisely why it is worth funding.**

## Per year

| year | n | median (m) | mean (m) |
|---|---|---|---|
| 2004 | 56 | 23.0 | 22.64 |
| 2005 | 84 | 24.0 | 24.02 |
| 2006 | 84 | 26.0 | 24.88 |
| 2007 | 84 | 23.0 | 22.94 |
| 2008 | 84 | 23.0 | 23.52 |
| 2009 | 77 | 24.0 | 24.04 |
| 2010 | 82 | 25.5 | 26.20 |
| 2011 | 84 | 24.0 | 24.99 |
| 2012 | 84 | 23.0 | 22.67 |
| 2013 | 84 | 25.5 | 25.71 |
| 2014 | 57 | 24.0 | 22.65 |
| 2015 | 84 | 24.0 | 23.94 |
| 2016 | 84 | 25.0 | 24.21 |
| 2017 | 83 | 25.0 | 24.35 |
| 2018 | 83 | 26.0 | 25.43 |

## What to do next, and what it is worth

**The programme is worth keeping** — it is the only instrument that sees clarity in this water, and
that is unchanged by this result. What it cannot yet do is report a trend.

**The next step is not more analysis, it is metadata:** who read the disk, and when did that
change. A recorded observer roster would separate drift from water in an afternoon, and without one
no amount of reprocessing will. ⚠ If the roster shows a change at or near 2011, this record's
"clearing" is an artefact and the honest headline is the one above.

**The useful sentence for ASEZA:** *a satellite cannot measure clarity in this water, your Secchi
programme can, and before it can report a trend its observer protocol has to be pinned down.*

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.clarity --write`. Every figure above comes from that command; none is typed in here.

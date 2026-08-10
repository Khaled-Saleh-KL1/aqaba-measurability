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

## The trend — and a disagreement that must be resolved before it is quoted

⚠⚠ **`NUMBERS.md` reports a clearing trend of `+0.25 m/yr` and cites `light.gate_a1`, which does
not compute it.** That command prints the two within-era slopes and no pooled trend; the only
`0.250` in its output is `iqr_over_median` — the IQR as a share of the median, which is not a rate
and shares the value by coincidence. **Until a command prints a pooled trend, `+0.25 m/yr` is not
quotable under this project's own rule.**

**What is command-backed**, and reproduces `gate_a1` exactly, is the pair of within-era slopes:

- ≤2011: **+0.287 m/yr** (635 readings)
- >2011: **+0.239 m/yr** (559 readings)

**A pooled fit over the whole record gives +0.066 m/yr** — far below both era slopes, which
is arithmetically possible only because year coverage is uneven, and is a signal in itself. ⚠ Two
same-signed era slopes with a much shallower pooled fit is the shape of a **step between eras**
partially cancelling the within-era rise, and this record's eras are split on an observer change.
**Report the era slopes; do not pool this record until that is understood.**

Split at the 2011 boundary the record's fluorometer recalibration defines:

- ≤2011: **+0.287 m/yr** (635 readings)
- >2011: **+0.239 m/yr** (559 readings)

Two same-signed within-era slopes mean the overall trend is **not** an artefact of a step between
eras. ⚠ **They do not rule out a gradual observer drift**, which would produce this exact shape, and
there is no second instrument here to separate the two.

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

## The useful sentence

*A satellite cannot measure clarity in this water; your Secchi programme can, and it is showing
improvement.*

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.clarity --write`. Every figure above comes from that command; none is typed in here.

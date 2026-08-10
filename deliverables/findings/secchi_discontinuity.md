# A −1.97 m reset in the Secchi record at the 2011 observer change

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.secchi_discontinuity --write`  
> **Scope:** Eilat / northern gulf stations, lat 29.4–29.6  
> **Provenance tier:** INGEST+ADD — someone measured, we QC'd and fused  
> **Fitness:** FIT for telling the programme what its own series does; NOT FIT for publication without their reply — it is a finding about a partner's instrument  
> **Audience:** ⚠ INTERNAL — the NMP / IUI programme, as a conversation, not a correction  
> **Generated:** 2026-08-10

## What we found in your series

Your Secchi record **climbs about 2.3 m across 2004–
2011, drops about 2.0 m at the 2011 boundary, then climbs
about 1.7 m again.** The rise and the drop very nearly cancel:

| | |
| --- | --- |
| fitted value at the end of era A | **25.32 m** |
| fitted value at the start of era B | **23.36 m** |
| **reset at the boundary** | **-1.97 m**, 95% CI [-3.13, -0.78] |
| era means, fifteen years apart | 24.22 m and 24.21 m — **0.01 m apart** |
| pooled trend over the whole record | **+0.066 m/yr** |

**A series that rises steadily and then returns to where it began, at the moment the observer
changes, is describing the observer.** We cannot tell you it is describing the water.

## Why an ordinary step test says your record is fine

| test | what it compares | verdict | result |
|---|---|---|---|
| level test, mean | compares era averages | GOOD | no level shift |
| level test, median | compares era medians | GOOD | no level shift |
| **boundary test** | **fitted end of A vs fitted start of B** | **FAIL** | **reset -1.97 m** |

⚠ The two level tests are **not wrong** — they are answering a different question. They compare the
*average* of each era, and a series that climbs and resets has **equal averages by construction**.
Your record's two eras differ in mean by **0.01 m**.
Any standard step check will therefore pass it, cleanly, forever.

## What this means for a trend claim

**The record cannot currently support one.** A clearing trend of `+0.25 m/yr` was in circulation on
our side and has been retired; the pooled fit is
**+0.066 m/yr** and the
within-era slopes (+0.287 and +0.239 m/yr) are only quotable **with the reset stated beside them**.

## What would resolve it, and it is not more analysis

**An observer roster.** Who read the disk, and when did that change. If the roster shows a change
at or near 2011, this is an instrument artefact and the record is a level-corrected series
rather than a trend series. If it shows no change, the reset needs another explanation and the
finding gets more interesting, not less.

⚠ **This is the second undocumented discontinuity we have found in this programme's data.** The
first was the fluorometer's two recalibration breaks, one rolling out station by station over
eleven months. Neither was recorded in the files. **A programme this long-running is worth more
with a change log than without one**, and that is the entire recommendation.

## What we are not saying

**Not that the programme is unreliable.** It is the only instrument that sees clarity in this
water; satellite Kd cannot adjudicate at any processing effort, because over this water it spans
0.023–0.050 m⁻¹ against a ±30–40% retrieval error and the error bar is the whole signal.

**Not that the water is not clearing.** We cannot tell from this record either way, which is a
different statement and the honest one.

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.secchi_discontinuity --write`. Every figure above comes from that command; none is typed in here.

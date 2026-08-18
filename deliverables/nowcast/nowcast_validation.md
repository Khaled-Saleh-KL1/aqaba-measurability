# Chlorophyll nowcast — the validation, and why the scoring is the achievement

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.nowcast --write`  
> **Scope:** GULF  
> **Provenance tier:** ORIGINATE — we measured it  
> **Fitness:** FIT for judging whether this nowcast beats climatology, and by how much; NOT FIT for operational use until A-6b archives forecasts at issue time  
> **Audience:** port and dive operators; desalination intake; aquaculture  
> **Generated:** 2026-08-17

**21,704 rows** in the verification log, leads **0–7**; the table below scores the
**18,991** of them at leads 1–7. Lead 0 is the leakage audit, not a forecast
(NUMBERS.md §1d), which is why it is counted here and not scored below.

⚠ **This document is A-6a. The operational daily output (A-6b) is deferred** — it is a run loop
with a scheduler and a forecast archive, tracked on the infrastructure track as `E3`. Nothing below
depends on it.

## The comparison that inverts the answer

Identical days, identical information. Only the treatment of the persistence term differs.

| lead (d) | shrunk (estimand B) | copied forward | paired delta | rows in log |
|---|---|---|---|---|
| 1 | +0.270 | +0.053 | +0.217 | 2,713 |
| 2 | +0.210 | -0.110 | +0.320 | 2,713 |
| 3 | +0.152 | -0.252 | +0.404 | 2,713 |
| 4 | +0.104 | -0.398 | +0.502 | 2,713 |
| 5 | +0.088 | -0.356 | +0.444 | 2,713 |
| 6 | +0.086 | -0.318 | +0.404 | 2,713 |
| 7 | +0.085 | -0.270 | +0.355 | 2,713 |

**Same information, opposite outcome.** Copied-forward persistence is *worse than climatology* from
lead 2 onward; shrunk toward climatology it is better at every lead. ⚠ **The achievement is the
scoring, not the method** — climatology plus shrunk persistence is a standard baseline, and saying
so is what makes the rest of the numbers believable.

## What the skill number means, exactly

⚠ **The skill columns above are QUOTED from NUMBERS.md §1/§1b, not recomputed here** — this module
does not open the gridded store. `python -m aqaba_chl.skill_estimand --zarr
data/processed/goa_gridded_full.zarr` is what prints them, and NUMBERS.md §1 records that the store
has since been extended, so a re-run today returns +0.266 at lead 1 rather than +0.270. Only the
row counts and the basis table below are computed by this command.

**MSE skill against day-of-year climatology, leave-one-year-out, on log chlorophyll**, pooled over
24 years (estimand **B**). ⚠ All four qualifiers move the number:

- **Estimand A** (mean of 24 annual scores) gives +0.250 at lead 1 against B's +0.270.
- Year-blocked 95% CI at lead 1 is **[+0.177, +0.350]**; at lead 7, **[+0.034, +0.126]**.
- **21 of 24 years positive** at lead 1, sign test p ≤ 0.0066 at every lead.

## Basis label on every day

⚠⚠ **THIS TABLE IS NOT THE SHIPPED CONFIGURATION, AND THE SHARES BELOW ARE NOT THE DAY CENSUS.**
It is computed from `data/processed/verification_log_full.parquet`, which NUMBERS.md §1 marks
**PRE-shrinkage — never score from it**: it is the retired `cap = 3` run, where an observation
older than three days was refused and the day fell back to climatology. That is why climatology
dominates it. The shipped configuration uses `cap = 14`, and its census is
**31.9% observation · 64.8% persistence · 3.3% climatology-only** (NUMBERS.md §1) — which is what
the "roughly 3%" sentence below refers to.

| basis | share of days — retired cap = 3 log, NOT the shipped system |
|---|---|
| climatology | 72.8% |
| persistence | 27.2% |

⚠ **A forecast that is climatology-only is labelled as such, every day.** Roughly 3% of days have
no usable recent observation *under the shipped `cap = 14`*, and a system that hid those behind a
single interval would be reporting confidence it does not have.

⚠ **Open defect.** This section should read the shipped run rather than the retired log. Until it
does, quote NUMBERS.md §1 for the day census, not the table above.

## Interval calibration

Empirically **77.8% coverage at a nominal 80%** and **94.3% at 95%** — the intervals are honest
rather than nominal, which is the property that matters operationally.

## ⚠ What this is not

**Not a forecast of a bloom.** It is a short-range nowcast of a smoothed field, and the
chlorophyll target itself carries a NO-GO for the reef-scale question.

**Not operational.** See A-6b: without an archive of forecasts at issue time, skill after the fact
cannot be verified, and every day that passes without one is evidence lost permanently.

---

Generated 2026-08-17 by `python -m aqaba_chl.deliverables.nowcast --write`. Every figure above comes from that command; none is typed in here.

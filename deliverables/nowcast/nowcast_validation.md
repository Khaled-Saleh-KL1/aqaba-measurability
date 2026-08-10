# Chlorophyll nowcast — the validation, and why the scoring is the achievement

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.nowcast --write`  
> **Scope:** GULF  
> **Provenance tier:** ORIGINATE — we measured it  
> **Fitness:** FIT for judging whether this nowcast beats climatology, and by how much; NOT FIT for operational use until A-6b archives forecasts at issue time  
> **Audience:** port and dive operators; desalination intake; aquaculture  
> **Generated:** 2026-08-10

**21,704 scored forecasts** in the verification log, leads 1–7.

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

**MSE skill against day-of-year climatology, leave-one-year-out, on log chlorophyll**, pooled over
24 years (estimand **B**). ⚠ All four qualifiers move the number:

- **Estimand A** (mean of 24 annual scores) gives +0.250 at lead 1 against B's +0.270.
- Year-blocked 95% CI at lead 1 is **[+0.177, +0.350]**; at lead 7, **[+0.034, +0.126]**.
- **21 of 24 years positive** at lead 1, sign test p ≤ 0.0066 at every lead.

## Basis label on every day

| basis | share of days |
|---|---|
| climatology | 72.8% |
| persistence | 27.2% |

⚠ **A forecast that is climatology-only is labelled as such, every day.** Roughly 3% of days have
no usable recent observation, and a system that hid those behind a single interval would be
reporting confidence it does not have.

## Interval calibration

Empirically **77.8% coverage at a nominal 80%** and **94.3% at 95%** — the intervals are honest
rather than nominal, which is the property that matters operationally.

## ⚠ What this is not

**Not a forecast of a bloom.** It is a short-range nowcast of a smoothed field, and the
chlorophyll target itself carries a NO-GO for the reef-scale question.

**Not operational.** See A-6b: without an archive of forecasts at issue time, skill after the fact
cannot be verified, and every day that passes without one is evidence lost permanently.

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.nowcast --write`. Every figure above comes from that command; none is typed in here.

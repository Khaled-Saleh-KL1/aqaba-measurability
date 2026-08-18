# RESULTS — every validated number, what produced it, and when

> **Status:** current · **Opened:** 2026-08-06 · **Class:** append-only workspace
> **Owns:** the derivation behind every number this project quotes — the method, the sample, the caveats, and the dated run that produced it.
> **Does not own:** ⚠ **the canonical value of a figure, or the command that prints it — that is [NUMBERS.md](NUMBERS.md)'s, and NUMBERS wins on any disagreement.** Also not: the plan ([docs/briefs/aqaba-forecast-system-brief.md](docs/briefs/aqaba-forecast-system-brief.md)), the narrative arc ([docs/record/findings-log.md](docs/record/findings-log.md)), rejected approaches ([docs/record/decisions.md](docs/record/decisions.md)).

**Read this first, every session.** Context on this project has been lost three times. A number is
only real if a command prints it; if you cannot regenerate it, you may not quote it. This file
records *how* each number was obtained and on what run. The value you quote comes from
[NUMBERS.md](NUMBERS.md).

**Where to go instead.** This file is the long form — a dated laboratory notebook, appended to and
never rewritten. If that is not what you came for:

- [FINDINGS.md](FINDINGS.md) — what the project established, in prose, including what it retracted.
- [NUMBERS.md](NUMBERS.md) — one canonical value per figure with the command that prints it, when
  you want the number and not the story behind it.
- [README.md](README.md) — what the repository is, and how to run any of it.

## Contents

§1 and §2 hold the numbers. §3 and §4 are one operator's working notes from the build — queue
states, credentials, a backfill left running — kept because they record what was blocked and why,
not because they are results.

- [The one rule](#the-one-rule) · [Regenerate everything](#regenerate-everything) · [How a scored row is made honest](#how-a-scored-row-is-made-honest)
- [§0 · Why claims are scored against climatology, not reported as correlations](#0--why-claims-are-scored-against-climatology-not-reported-as-correlations)
- [§1 · Verified numbers](#1--verified-numbers)
  - [1.1 Coverage and revisit — the instrument side](#11-coverage-and-revisit--the-instrument-side)
  - [1.2 Anomaly memory — the ocean side](#12-anomaly-memory--the-ocean-side)
  - [1.3 The central mechanism finding — still holds, with a softer edge](#13-the-central-mechanism-finding--still-holds-with-a-softer-edge)
  - [1.4 How much is just the calendar — and the 0.125 mystery is SOLVED](#14-how-much-is-just-the-calendar--and-the-0125-mystery-is-solved)
  - [1.5 Nowcast skill — scored, lead 1](#15-nowcast-skill--scored-lead-1)
  - [1.6 Day census — what the product says on a calendar day](#16-day-census--what-the-product-says-on-a-calendar-day)
  - [1.7 Interval calibration — brief rule 6](#17-interval-calibration--brief-rule-6)
  - [1.8 ⚠ Land-adjacent pixel contamination — present in BOTH stores](#18--land-adjacent-pixel-contamination--present-in-both-stores)
- [§2 · What changed on 2026-08-06](#2--what-changed-on-2026-08-06) — the dated experiments, 2.1 through 2.32 plus 2.22b. This is the bulk of the file; jump by variable.
  - [2.1 REVERSAL — the persistence cap was 1 day and 1 was wrong](#21-reversal--the-persistence-cap-was-1-day-and-1-was-wrong)
  - [2.2 KILL, THEN UNKILL — the 4–7 day layer](#22-kill-then-unkill--the-47-day-layer)
  - [2.3 REVERSAL — the medium range was never dead, the estimator was throwing it away](#23-reversal--the-medium-range-was-never-dead-the-estimator-was-throwing-it-away)
  - [2.4 WORKS — bias-corrected OLCI, the brief's largest available improvement](#24-works--bias-corrected-olci-the-briefs-largest-available-improvement)
  - [2.5 Built — the verification log (brief §5 A3)](#25-built--the-verification-log-brief-5-a3)
  - [2.6 COMPONENT B STEP 1 — RUN, and it is NULL (plus a false positive we caught)](#26-component-b-step-1--run-and-it-is-null-plus-a-false-positive-we-caught)
  - [2.7 Unblocked — Earthdata credentials](#27-unblocked--earthdata-credentials)
  - [2.8 P0 — the most-quoted number in the project, retired and replaced](#28-p0--the-most-quoted-number-in-the-project-retired-and-replaced)
  - [2.9 P3 — bloom onset date: registered, and now measured to be unmeasurable](#29-p3--bloom-onset-date-registered-and-now-measured-to-be-unmeasurable)
  - [2.10 P1 — the nutrient link HOLDS, and it relocates the Component B null](#210-p1--the-nutrient-link-holds-and-it-relocates-the-component-b-null)
  - [2.11 P2 — the fluorometer audit: contained here, and a contribution outside](#211-p2--the-fluorometer-audit-contained-here-and-a-contribution-outside)
  - [2.12 Gate A — Sentinel-2 over the reef band: fails the bar, and the bar is the finding](#212-gate-a--sentinel-2-over-the-reef-band-fails-the-bar-and-the-bar-is-the-finding)
  - [2.13 Gate B — the second variable, and the instrument returning a clean "no"](#213-gate-b--the-second-variable-and-the-instrument-returning-a-clean-no)
  - [2.14 Day-1 gates of the light/temperature brief — both PASS](#214-day-1-gates-of-the-lighttemperature-brief--both-pass)
  - [2.15 Day 2–3 gates — A2 passes narrowly, B2 passes decisively](#215-day-23-gates--a2-passes-narrowly-b2-passes-decisively)
  - [2.16 Gates B3/B4 — thermal validated at 1.4 K, and skin/bulk left unresolved on purpose](#216-gates-b3b4--thermal-validated-at-14-k-and-skinbulk-left-unresolved-on-purpose)
  - [2.17 Gates B3/B4 follow-up — the mapping verdict was wrong, and is overturned](#217-gates-b3b4-follow-up--the-mapping-verdict-was-wrong-and-is-overturned)
  - [2.18 Gate A3 — Kd fails; Variable A is Layer 1 only](#218-gate-a3--kd-fails-variable-a-is-layer-1-only)
  - [2.19 Kd trend test — null, underpowered, and the trend stays uncorroborated](#219-kd-trend-test--null-underpowered-and-the-trend-stays-uncorroborated)
  - [2.20 B3b split-window — blocked on data access, not on method](#220-b3b-split-window--blocked-on-data-access-not-on-method)
  - [2.21 Variable D — the coast IS changing, and the pipeline still cannot say *which* project did it](#221-variable-d--the-coast-is-changing-and-the-pipeline-still-cannot-say-which-project-did-it)
  - [2.22 Variable C, Gate C3 — two confirmed dated spills exist, on opposite sides of the detection floor](#222-variable-c-gate-c3--two-confirmed-dated-spills-exist-on-opposite-sides-of-the-detection-floor)
  - [2.22b Variable C is CLOSED, and Gates C1/C2 are left unrun by decision](#222b-variable-c-is-closed-and-gates-c1c2-are-left-unrun-by-decision)
  - [2.23 Variable E — the flood catalogue, and floods happen in the optical record's *good* season](#223-variable-e--the-flood-catalogue-and-floods-happen-in-the-optical-records-good-season)
  - [2.24 The rebuild log — what these three variables needed that no previous one anticipated](#224-the-rebuild-log--what-these-three-variables-needed-that-no-previous-one-anticipated)
  - [2.25 Variable F — the bottom IS visible, and its year-to-year signal is indistinguishable from bare rock](#225-variable-f--the-bottom-is-visible-and-its-year-to-year-signal-is-indistinguishable-from-bare-rock)
  - [2.26 CORRECTION — every Reserve-scoped claim re-derived against the gazetted polygon](#226-correction--every-reserve-scoped-claim-re-derived-against-the-gazetted-polygon)
  - [2.27 The skill score, defined — estimand, bootstrap, and the third shrinkage's protocol](#227-the-skill-score-defined--estimand-bootstrap-and-the-third-shrinkages-protocol)
  - [2.28 The multi-source layer — Day 1 of the foundation brief, seven sources probed](#228-the-multi-source-layer--day-1-of-the-foundation-brief-seven-sources-probed)
  - [2.29 Five corrections — three of Day 1's failures used the wrong product, not a thin one](#229-five-corrections--three-of-day-1s-failures-used-the-wrong-product-not-a-thin-one)
  - [2.30 The QC layer ships its product — and the first run found three faults in the layer itself](#230-the-qc-layer-ships-its-product--and-the-first-run-found-three-faults-in-the-layer-itself)
  - [2.31 Five Tier-2 sources — and one inferred number replaced by a measured one](#231-five-tier-2-sources--and-one-inferred-number-replaced-by-a-measured-one)
  - [2.32 Variables G and H — both registered, both run, both negative, and H is the interesting one](#232-variables-g-and-h--both-registered-both-run-both-negative-and-h-is-the-interesting-one)
- [§3 · Still blocked, and what it blocks](#3--still-blocked-and-what-it-blocks) — operator's notes
- [§4 · Run log](#4--run-log) — operator's notes

## The one rule

Every predictive claim is scored against **day-of-year climatology** as the reference forecast.
Never against zero, never as raw R².

```text
skill = 1 - (MSE_model / MSE_climatology)

skill >  0   better than quoting the seasonal average
skill =  0   you have built a calendar
skill <  0   worse than doing nothing
```

⚠ **The estimand, over multiple years, is the POOLED ratio** — squared errors summed across all
years, then divided once. Not the mean of the annual scores. The two differ because skill is a
nonlinear ratio, and the pooled form is variance-weighted, so the loud years carry more of it.
Both are reported at every lead in §2.27a; a skill number quoted without its estimand is a bug.

Four findings in this project have died to an unchecked baseline. Assume any impressive number
is climatology until a script proves otherwise.

---

## Regenerate everything

```bash
python -m aqaba_chl.verification --report     # every §1 number below
python -m aqaba_chl.skill_estimand            # §2.27: the estimand, the CIs, the β protocol
pytest tests/test_verification.py tests/test_olci.py tests/test_skill_estimand.py   # 45 guards
```

`aqaba_chl/verification.py` is the scoring substrate. Nothing in §1 is copied from a previous
run or a docstring — it is grouped out of `data/processed/verification_log.parquet`, which is
rebuilt from the zarr store each time.

### How a scored row is made honest

Three leakage guards, all of which hold at once. Each is enforced by a named test, so removing
one fails the suite rather than quietly inflating the table.

```text
   observed record                          for the year being scored
  ┌──────────────────┐                     ┌──────────────────────────┐
  │ all OTHER years  │──── fit ───────────►│  harmonic climatology    │  guard 1: LOYO
  │                  │──── fit ───────────►│  anomaly + gap spreads   │  (test_climatology_
  └──────────────────┘                     └────────────┬─────────────┘   never_sees_the_year)
                                                        │
  ┌──────────────────┐                                  ▼
  │ this year, days  │──── issue-time state ──►┌──────────────────┐
  │ BEFORE target    │                         │    forecast      │  guard 3: only the past
  └──────────────────┘                         │  + 80% / 95% int │  (test_forecast_uses_no_
                                               └────────┬─────────┘   observation_after_issue)
  ┌──────────────────┐                                  │
  │ the target day   │──── withheld ────► then ─────────┴──► scored
  │  (an observation)│      at issue          as truth          │      guard 2: leave-today-out
  └──────────────────┘                                          ▼      (test_target_day_is_
                                              skill vs the climatology   never_visible)
                                              stored on the SAME row
```

```mermaid
flowchart LR
    OY["all OTHER years"] -->|fit| CLIM["harmonic climatology<br/>+ anomaly / gap spreads"]
    TY["this year, days<br/>BEFORE target"] -->|issue-time state| FC["forecast<br/>+ 80% / 95% interval"]
    CLIM --> FC
    TD["the target day<br/>(an observation)"] -.->|withheld at issue| FC
    TD -->|used as truth| SC["scored: skill vs the<br/>climatology on the same row"]
    FC --> SC

    classDef guard fill:#fff3cd,stroke:#856404,color:#000
    class CLIM,FC,SC guard
```

**What the diagram rules out:** there is no arrow from the target day into the forecast, and none
from the scored year into the climatology. Those two missing arrows are the whole difference
between a skill score and a self-portrait.

---

## §0 · Why claims are scored against climatology, not reported as correlations

**The clearest demonstration this project has produced**, and it is worth stating on its own
rather than leaving buried in a gate result.

Gate A3 tested satellite Kd(490) against in-situ Secchi two ways — a sparse clean pixel, and a
denser box that mixes in land-adjacent pixels:

| sampling | n | correlation | **skill vs climatology** |
|---|---|---|---|
| clean pixel | 12 | −0.420 (**p = 0.17**) | **−1.43** |
| 3×3 box | 35 | −0.469 (**p = 0.004**) | **−2.98** |

**The correlation gets better and more significant. The skill gets worse.**

A correlation asks *"do these two move together?"* A skill score asks *"is this more useful than
the seasonal average?"* Those are different questions and they can point in opposite directions —
here, moving from p = 0.17 to p = 0.004 came with the product becoming **twice as bad** as saying
nothing.

Reported as a correlation, this looks like a finding. Reported as skill, it is a failure. **Only
the second is what anyone would use the product for**, which is why this project's first standing
rule is that every predictive claim is scored against day-of-year climatology, never against zero
and never as a raw correlation or R².

⚠ The same shape has now appeared four times here: a plausible statistic that a proper baseline,
a year-block, or an era split does not support. See [decisions.md](docs/record/decisions.md) for the
others.

---

## §1 · Verified numbers

**Source:** `data/processed/goa_gridded_full.zarr` — MODIS-Aqua 4 km, GOA_NORTH box,
**2002-01-01 → 2025-12-31**, 8,766 days, `MIN_PIXELS = 5`.
**Regenerated:** 2026-08-06 · `python -m aqaba_chl.verification --zarr data/processed/goa_gridded_full.zarr --report`

⚠ **These replace a 10-year (2016–2025) set generated earlier the same day.** Where a number
moved, both are shown — the record more than doubled, and several quantities are genuinely
different rather than better-estimated. The 10-year store `goa_gridded.zarr` is untouched on disk.

### 1.1 Coverage and revisit — the instrument side

| Quantity | 24-yr | 10-yr | |
|---|---|---|---|
| Days on the axis | 8,766 | 3,653 | |
| Days observed | 2,713 | 1,141 | |
| Usable-day share | **31.0%** | 31.2% | ✅ stable |
| Median gap | **2 d** | 2 d | ✅ stable |
| Mean gap | **3.16 d** | 3.20 d | ✅ stable |
| Gaps ≥ 4 d | **30.7%** | 29.5% | ✅ stable |
| Longest gap | 41 d | 41 d | |

Coverage is flat across 24 years. The 2.7× over-prediction against the research literature
([findings-log §3](docs/record/findings-log.md)) holds on the longer record.

### 1.2 Anomaly memory — the ocean side

Log-chlorophyll anomaly autocorrelation, observed pairs only.

| Lag | 24-yr | n pairs | 10-yr | |
|---|---|---|---|---|
| 1 d | **+0.755** | 755 | +0.686 | |
| 2 d | +0.500 | 1,230 | +0.518 | |
| 3 d | **+0.490** | 590 | +0.549 | |
| 5 d | +0.273 | 924 | +0.315 | |
| 7 d | **+0.301** | 1,510 | +0.220 | ⚠ higher |
| 14 d | **+0.241** | 1,154 | +0.122 | ⚠ **2× higher** |
| 30 d | +0.139 | 1,118 | +0.168 | |
| 45 d | +0.086 | 595 | −0.035 | ⚠ higher |
| 90 d | +0.002 | 657 | — | zero at last |

⚠ **The memory is longer than the 10-year record showed, and this matters.** At 14 days the
anomaly still correlates +0.24 — twice the earlier estimate. Two candidate explanations were
tested and both rejected:

- **A trend inflating every lag?** No. The log-anomaly trend over 24 years is **−0.0024/yr**
  (−5.6% total, r = −0.057). Detrending moves every autocorrelation by **< 0.005**.
- **Contaminated pixels (§1.8) manufacturing it?** No — censoring them *raises* the long lags
  (7 d: +0.301 → +0.372; 14 d: +0.241 → +0.327).

**The e-folding time is ~5 days, not 2–3.** Everything downstream that said "2–3 days" was
fitted to the short record. This is what made §2.5 possible.

### 1.3 The central mechanism finding — still holds, with a softer edge

The satellite revisits (median 2 d, mean 3.16 d) on roughly the timescale the signal forgets
itself (e-folding ~5 d), and **30.7% of gaps exceed 4 days**. The mechanism claim — *the
instrument samples on the same scale as the process* — survives. What does **not** survive is the
stronger version, that nothing carries information past a few days: §2.5 shows usable skill out
to 7 days once the estimator stops discarding it.

### 1.4 How much is just the calendar — and the 0.125 mystery is SOLVED

| Space | Validation | 24-yr | 10-yr |
|---|---|---|---|
| log chl | in-sample | **0.638** | 0.699 |
| log chl | leave-one-year-out | **0.628** | 0.684 |
| raw mg m⁻³ | in-sample | 0.116 | 0.340 |
| raw mg m⁻³ | **leave-one-year-out** | **0.111** | 0.327 |

✅ **[findings-log §2.2](docs/record/findings-log.md)'s figure of 0.125 for Aqaba is reproduced** —
LOYO, raw units, long record: **0.111**. The earlier hypothesis in this file (that the whole-gulf
vs northern-head box explained it) was **wrong**; the cause is **record length**. A day-of-year
climatology explains a smaller share of variance the more years it must span, because interannual
variability enters the denominator while the fitted seasonal cycle stays fixed.

**Which number to quote:** `0.628` (log, LOYO) is the baseline every skill score in §1.5 divides
by. `0.111` is the one comparable to `cross_region` and the findings log. Never quote the
in-sample values as a baseline.

### 1.5 Nowcast skill — scored, lead 1

One row per scored day. A scored day is one whose observation was withheld at issue time and
then used as truth, so **no row can be `observation`** — grading a measurement against itself
is circular.

| basis | n | skill vs clim | R² forecast | R² climatology |
|---|---|---|---|---|
| climatology | 337 | +0.000 (by construction) | 0.665 | 0.665 |
| persistence | 804 | **+0.175** | 0.745 | 0.691 |
| **all scored days** | **1,141** | **+0.123** | 0.723 | 0.684 |

**The honest headline is +0.084, not +0.123.** See §2.1 — the cap was searched, and +0.123 is
what you get when the search sees every year.

### 1.6 Day census — what the product says on a calendar day

⚠ **A different question from §1.5 and the two must never be mixed.** The census denominator is
every calendar day including days nobody ever observed; the scoring denominator is days with a
withheld answer. Both are correct; quoting one as the other is how two incompatible basis splits
got into this project's notes.

| basis | days | share |
|---|---|---|
| observation | 1,141 | **31.2%** |
| persistence | 1,632 | **44.7%** |
| climatology only | 880 | **24.1%** |
| *(memo)* not observed at all | 2,512 | 68.8% |

⚠ **The two splits in circulation are both wrong.** The brief §2 flags a disagreement between
34.2/20.2/45.6 and 30.8/23.0/46.2 and asks for it to be resolved. **Neither is reproducible.**
The correct census under the shipped configuration is **31.2 / 44.7 / 24.1**; under the old
1-day cap it was **31.2 / 23.2 / 45.6**. The "45.6% blind" figure quoted throughout the brief and
the old nowcast docstring was correct *for the 1-day cap* and is now **24.1%**. Use the numbers
in this table and delete the others on sight.

### 1.7 Interval calibration — brief rule 6

Nominal vs empirical coverage, lead 1.

| basis | n | nominal 80% | got | nominal 95% | got |
|---|---|---|---|---|---|
| climatology | 337 | 0.80 | 0.745 | 0.95 | 0.958 |
| persistence | 804 | 0.80 | **0.790** | 0.95 | **0.940** |
| all | 1,141 | 0.80 | **0.777** | 0.95 | **0.946** |

Both intervals are calibrated within ~2.5 points. The persistence intervals are sized from the
distribution of the *anomaly increment over the gap*, not from the anomaly's own spread — sizing
them the second way reports a nominal 80% that contains ~97% of actuals, which is
calibrated-looking arithmetic and useless in a contract.

### 1.8 ⚠ Land-adjacent pixel contamination — present in BOTH stores

Surfaced by `scripts/merge_backfill.py`'s validation gate, and it turned out **not** to be a
backfill defect: it is in the production store too and always was.

| store | pixels > 1.0 mg m⁻³ | max |
|---|---|---|
| `goa_gridded.zarr` (2016–2025) | 222 | **29.18** |
| backfill 2002–2015 (7 of 14 years) | 393 | 19.68 |

The basin p95 is 0.322 mg m⁻³ and the literature range is 0.1–0.6, so 29 mg m⁻³ is not a bloom.
**Cause: no land mask.** The GOA_NORTH box is 0.45° × 0.55° around a gulf 5–25 km wide, so much
of it is land, and the ingest applies no land-adjacency buffer. That buffer is task B1's job.

**Measured effect — conclusions unaffected, numbers not exact:**

| | as-is | pixels > 1.0 censored |
|---|---|---|
| observed days carrying one | 15 / 1,141 (**1.3%**) | — |
| days shifted > 20% | 7 | — |
| skill, lead 1 | +0.123 | +0.125 |
| persistence skill | +0.175 | +0.179 |
| anomaly autocorr @ 1 d | +0.686 | +0.623 |
| climatology R² (log) | 0.699 | 0.734 |

⚠ **Nothing here is censored in the pipeline, deliberately.** A 1.0 mg m⁻³ cut is an
unregistered threshold, and brief §11 rule 3 forbids exactly that. The fix is a land mask chosen
on geometry, not a cut chosen on values. Until B1 lands, treat the skill numbers as robust and
the autocorrelation as good to ~±0.06.

---

---

## §2 · What changed on 2026-08-06

### 2.1 REVERSAL — the persistence cap was 1 day and 1 was wrong

**Retired claim** (carried in `nowcast.py`): *"Never extend the persistence term past 1 day. It
is measured as harmful at 3 days (skill −0.374)."*

**Regenerated, lead 1, one row per scored day:**

| gap | n | skill vs climatology |
|---|---|---|
| 1 d | 294 | **+0.326** |
| 2 d | 398 | **+0.117** |
| 3 d | 112 | **+0.124** |
| 4 d | 57 | −0.255 |
| 5 d | 122 | −0.011 |
| 6 d | 31 | +0.279 *(n too small)* |
| 7 d | 74 | −0.097 |

Gap-3 persistence scores **+0.124 on 112 days**, not −0.374. The −0.374 figure is not reproducible
by any definition in this codebase and is **retired**. Do not restore it without a script that
prints it.

**What replaced it.** `PERSISTENCE_MAX_AGE_D` = **3**, selected over the registered set
{1,2,3,4,5,7} by nested leave-one-year-out — the cap is chosen on the other years, then scored on
the held-out one. 8 of 10 years pick 3; the other two pick 2.

| Measure | Value |
|---|---|
| Skill, cap = 1 (the old default) | +0.062 |
| Skill, cap tuned on all years | +0.123 ← **inflated, do not quote** |
| **Skill, nested selection** | **+0.084** ← the real number |
| Selection bias thereby measured | **0.039** |
| Days served by climatology alone | 45.6% → **24.1%** |

**Permutation test**, search rebuilt inside all 2,000 shuffles (brief §7 / §11 rule 3):
observed **+0.0838** against a null of **−0.214 ± 0.050**, null max −0.086 → **p = 0.0005**.

⚠ **What that p-value does and does not say.** The null is "the last observation's anomaly says
nothing about today's", and its distribution is centred well below zero because a random
anomaly *adds* variance. So the test cleanly establishes that persistence carries information —
it does **not** independently validate the choice of 3 over 2. That claim rests on the nested
score alone, and 8-of-10 years agreeing is a small majority on 10 points.

### 2.2 KILL, THEN UNKILL — the 4–7 day layer

> ⚠ **This section reversed itself within one session. Read both halves.** The kill was correct
> about what it measured and wrong about what it concluded, and the reversal is in §2.3.

**The kill (morning).** Persistence allowed at every lead, leave-one-year-out, 10-year store:
+0.084 at lead 1, then −0.038, −0.154, −0.222, −0.269, −0.349, −0.426 at leads 2–7. Every horizon
past the first measurably worse than the seasonal average, degrading monotonically. Brief §12's
criterion — *"dies if skill ≤ 0 at those leads with the best available predictors"* — read as met.

**The unkill (evening).** *"The best available predictors"* was doing unexamined work in that
sentence. The predictor was fine; the **estimator** was wrong. See §2.3 — with the stale anomaly
shrunk rather than copied, every lead 1–7 is positive and year-blocked:

| lead | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| copied forward (the kill) | +0.053 | −0.110 | −0.252 | −0.398 | −0.356 | −0.318 | −0.270 |
| **shrunk** (24-yr store) | **+0.270** | **+0.210** | **+0.152** | **+0.104** | **+0.088** | **+0.086** | **+0.085** |

**Status: alive at +0.085 out to day 7**, 19 of 24 years positive, bootstrap CI [+0.031, +0.125].

⚠ **What this does not license.** +0.085 is real, blocked, and *small* — an 8% error reduction
against the seasonal average. It is not a weather forecast. Brief §5 A2's instruction stands:
**do not promise 7 days in external material**; report the number.

⚠ **The methodological lesson is larger than the result.** A kill criterion tests a *hypothesis
plus an implementation*, and a null can indict either. Ours indicted the implementation and we
recorded it against the hypothesis. Before honouring any future kill, ask what estimator produced
the null and whether a better one exists.

### 2.3 REVERSAL — the medium range was never dead, the estimator was throwing it away

**This is the most important thing learned today, and it un-kills §2.2.**

Persistence copies an old anomaly forward unchanged. That is only a sound estimator while the
correlation is high. For a source correlated `r` with the truth:

```text
copy it forward unchanged     skill = 2r − 1     NEGATIVE whenever r < 0.5
shrink it by r                skill = r²         non-negative for EVERY r
```

At a 7-day gap in this basin `r` = +0.30. Copying scores **−0.41**; shrinking scores **+0.10** on
the identical days. **Copying is not the conservative option — it is actively harmful, and the
harm grows with the age of the reading.** That is why the morning's measurement found leads 2–7
were worse than climatology and concluded there was no information at those horizons. The
information was there the whole time.

**Measured both ways**, leave-one-year-out, one row per scored day, 24-year store:

| lead | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| copied forward | +0.053 | −0.110 | −0.252 | −0.398 | −0.356 | −0.318 | −0.270 |
| **shrunk** | **+0.270** | **+0.210** | **+0.152** | **+0.104** | **+0.088** | **+0.086** | **+0.085** |

**Shrinkage slopes by gap** (β, fitted on training years only — the amount of an old anomaly
worth believing). ⚠ **Fitted per held-out year, on the other 23 — the row below is the mean of 24
folds, and its across-fold spread is in §2.27c.** β is indexed by *gap*, not by lead:

| gap | 1 d | 2 d | 3 d | 5 d | 7 d | 10 d | 14 d |
|---|---|---|---|---|---|---|---|
| β | 0.631 | 0.508 | 0.482 | 0.275 | 0.289 | 0.285 | 0.239 |

**Year-blocked before being believed** — this time first, not after writing it up. ⚠ **The
estimand is the pooled MSE ratio over all 24 years, and the bootstrap resamples years and
re-divides inside each draw — confirmed in §2.27b, which also adds the missing leads 2, 4 and 6:**

| lead | pooled skill | years > 0 | bootstrap 95% CI | P(>0) |
|---|---|---|---|---|
| 1 | +0.270 | **21/24** | **[+0.175, +0.352]** | 1.000 |
| 3 | +0.152 | 19/24 | [+0.052, +0.238] | 0.999 |
| 5 | +0.088 | 20/24 | [+0.028, +0.135] | 0.996 |
| 7 | +0.085 | **19/24** | **[+0.031, +0.125]** | 0.999 |

**No interval includes zero.** Contrast §2.4, where the OLCI gain looked comparable and its CI
crossed zero — the difference between a result and a hopeful number is this table, not the
headline.

⚠ **This table had no source command until 2026-08-08** — it came from an uncommitted run, and
`verification --report` prints no bootstrap. It reproduces to ±0.002 under
`python -m aqaba_chl.skill_estimand`; **quote §2.27b's values**, which are the regenerated ones.

**Consequences.**

| | before | after |
|---|---|---|
| `PERSISTENCE_MAX_AGE_D` | 3 | **14** |
| skill at lead 1 | +0.119 | **+0.270** |
| skill at lead 7 | 0.000 (climatology by construction) | **+0.085** |
| climatology-only days | 25.3% | **3.3%** |

The cap could be raised because shrinkage changes what a cap is *for*. It was a safety device
against a destructive estimator; with shrinkage a stale source decays gracefully toward
climatology, so the cap is now just a coverage choice. Skill plateaus at 14 d.

⚠ **What this does not license.** +0.085 at day 7 is an 8% error reduction against the seasonal
average. It is real, blocked and **small**. Brief §5 A2 stands: **do not promise 7 days in
external material.** And lead 1 on a day the satellite looked yesterday is still gap-filling, not
foresight.

⚠ **The methodological lesson is bigger than the result.** A kill criterion tests a *hypothesis
plus an implementation*, and a null indicts either. Ours indicted the implementation and we
recorded it against the hypothesis — in the brief, in a docstring, and in `decisions.md`, all
within a few hours. Before honouring any future kill: **what estimator produced this null, and is
there a better one?**

The same idea, in the same direction, is what makes OLCI usable (§2.4) — shrink a noisy predictor
by its measured slope; never rescale it to look like the target. Two independent places in one
system where the naive operation is variance-preserving and the correct one is variance-reducing.

### 2.4 WORKS — bias-corrected OLCI, the brief's largest available improvement

Brief §5 A1 improvement 1. **It delivers coverage; the skill gain does not survive blocking —
see the warning below before quoting anything from this section.**
**Window: 2016-04-26 → 2024-12-31 (3,172 days)** —
shorter at both ends than the MODIS store, so every number here is on that window and the
MODIS-only column is recomputed on it for a like-for-like comparison.

**The correction is a shrinkage, not a distribution match — and this is the part that is easy to
get wrong.** Measured on 769 days both sensors saw:

| Quantity | MODIS | OLCI |
|---|---|---|
| Days seen (this window) | 31.6% | **69.7%** |
| Median chl, mg m⁻³ | 0.191 | 0.358 *(1.9×)* |
| Seasonal log-amplitude | 0.542 | 0.372 *(damped 31%)* |
| Anomaly autocorr @ 1 d | +0.686 | **+0.066** |
| corr(MODIS anomaly, OLCI anomaly) | — | **+0.461** |
| regression slope, MODIS anom ~ OLCI anom | — | **+0.297** |

The last two lines are the finding. OLCI's departures **do** carry information (r = +0.46) but are
**three times too large** for it. So:

```text
log_chl_corrected(t) = climatology_MODIS(t) + β · anomaly_OLCI(t),   β ≈ 0.30
```

⚠ **Do not quantile-map.** The obvious reading of "bias-correct onto the MODIS scale" is to force
OLCI's distribution onto MODIS's — which preserves variance by construction, and OLCI's anomaly
variance is mostly scene-level noise. That would transplant the noise onto the MODIS scale and
make the product worse while looking better calibrated. Regression shrinks; quantile mapping does
not. `aqaba_chl/olci.py` implements the former, and
`tests/test_olci.py::test_corrected_series_has_smaller_anomaly_variance_than_raw_olci` is the
guard against a future change quietly switching to the latter.

**β is stable leave-one-year-out** — 0.266 to 0.324 across 9 years, r = 0.43–0.49, ≥657 matched
training days each. Not a fitted artefact.

**Scored against MODIS truth, lead 0, same 1,002 scored days:**

| Configuration | basis | n | skill vs climatology |
|---|---|---|---|
| **A · MODIS only** | climatology | 296 | 0.000 |
| | persistence | 706 | +0.129 |
| | **all** | **1,002** | **+0.088** |
| **B · MODIS + corrected OLCI** | climatology | **3** | 0.000 |
| | olci | 718 | +0.104 |
| | persistence | 281 | +0.260 |
| | **all** | **1,002** | **+0.142** |

Calibration holds: 79.4% empirical against nominal 80%, 94.2% against 95%.

⚠⚠ **THE SKILL GAIN DOES NOT SURVIVE BLOCKING. Do not quote +0.142 as an improvement.**

The pooled +0.088 → +0.142 is one number computed over nine years, and this project's own rules
(§11 rule 2) require blocking by year. Blocked:

| Test | Result |
|---|---|
| Years where OLCI helps | **6 of 9** — sign test p = **0.254** |
| Worst years | 2018 **−0.339**, 2016 **−0.291** |
| Best years | 2020 **+0.360**, 2019 **+0.293** |
| Year-blocked bootstrap of the pooled delta, 5,000 draws | **+0.054, 95% CI [−0.077, +0.176]** |
| P(delta > 0) | **0.798** |

**The confidence interval crosses zero.** At n = 9 years the skill gain is not distinguishable
from no gain. This is the same shape as the failure that killed the latitude headline
([findings-log §2.5](docs/record/findings-log.md)) — an impressive pooled statistic that a year-blocked
resample does not support — and it was caught here before it reached a pitch.

**What OLCI does buy, and this part is not a statistical claim at all:**

| | Claim type | Status |
|---|---|---|
| Climatology-only days 24.2% → **0.6%** | a **count**, not an estimate | ✅ solid |
| Shrinkage β = 0.266–0.324 across 9 LOYO folds | ≥657 matched days per fold | ✅ stable |
| corr(MODIS anom, OLCI anom) = +0.461, n = 769 | large sample | ✅ solid |
| Intervals stay calibrated with OLCI in the mix | 79.4% / 94.2% | ✅ holds |
| **Skill improves** | 9 annual blocks | ❌ **not established** |

**So state it this way:** OLCI converts days on which the product could say nothing into days on
which it can say something, with calibrated uncertainty and honest provenance. That was the
brief's own stated binding constraint — *"the binding constraint is blind days, not model skill"*.
Whether it also improves accuracy is **unresolved at n = 9 years and should be re-tested once the
backfill extends the record**, which is the single cheapest way to settle it.

**Calendar-day census, same window:**

| | observation | persistence | **climatology only** |
|---|---|---|---|
| MODIS only | 31.6% | 44.2% | **24.2%** |
| **+ corrected OLCI** | 77.1% | 22.3% | **0.6%** |

⚠ **Two honesty constraints on how this is stated.**

1. **A corrected-OLCI day is not a MODIS day.** Its anomaly is shrunk by β ≈ 0.30, so it carries
   roughly a third of an anomaly. "77.1% observation" is true only in the sense of *some
   current-state information*; those days score +0.104 against a MODIS day's +0.260. Report
   coverage and information content together or not at all.
2. **OLCI availability is correlated with MODIS availability, and the skill numbers are measured
   on the favourable subset.** OLCI is available on **76.7%** of days MODIS saw but only **66.5%**
   of days MODIS was blind — both sensors like a clear sky. Scored days are MODIS days by
   necessity, so +0.142 is measured where OLCI is 10 points more available than it will be
   operationally. **The true operational figure is somewhat below +0.142** and cannot be measured
   without an independent truth source on MODIS-blind days — which is what the in-situ record is
   for, and it is [blocked](#3--still-blocked-and-what-it-blocks).

### 2.5 Built — the verification log (brief §5 A3)

`aqaba_chl/verification.py`, backfilled over the whole historical record → 9,128 rows,
1,141 scored target days, leads 0–7, at `data/processed/verification_log.parquet`. Schema is the
brief's A3 spec plus `sq_error` / `sq_error_clim` stored per row.

⚠ **Deviation from the A3 spec, deliberate:** the spec's per-forecast `skill_vs_clim` column is
not stored. `1 − e²/e²_clim` on a single row explodes whenever an actual happens to land on the
climatology, and averaging such rows lets one day dominate a table. The two squared errors are
stored instead and skill is computed as `1 − Σe²/Σe²_clim` at aggregation time, which is the
same quantity when pooled and finite when not.

### 2.6 COMPONENT B STEP 1 — RUN, and it is NULL (plus a false positive we caught)

**The 509-cast CTD record arrived** in a teammate's handed-over working copy
(`data/Ocean_Hackathon/data/raw/Aqaba/nmp`, 58 `Station_*.xls`, 2004–2018, stations A/B/FF/OS
matching the pre-registration's inventory exactly). Installed at `data/raw/Aqaba/nmp`. The
pre-registered test ran **unmodified**: same 0.03 kg m⁻³ threshold, 10 m reference, Jan–Mar
winter, Mar–May spring, registered sign POSITIVE.

**Result, on calibrated bottle chlorophyll:**

| Response | n | Spearman | p | 95% CI | LOYO skill vs climatology |
|---|---|---|---|---|---|
| integrated Chl_a 0–150 m | 15 | **+0.014** | 0.96 | [−0.50, +0.52] | **−0.211** |
| peak Chl_a | 15 | +0.179 | 0.52 | [−0.37, +0.63] | −0.083 |

Sign is as registered; magnitude is indistinguishable from zero; **leave-one-year-out skill is
negative**, so an MLD-based seasonal forecast would be worse than quoting the seasonal average.

> ⚠ **"Underpowered", not "absent" — and that was registered in advance.** At n = 15 only
> |r| ≥ ~0.52 reaches p < 0.05. **A strong link is ruled out. A moderate one is not.**

#### ⚠⚠ The part worth more than the result: a textbook false positive

Run against **fluorescence** — the pre-registration's own primary response — the identical test
gives **Spearman +0.718, p = 0.0026**. A clean confirmation of the registered hypothesis, in the
registered direction, at p < 0.01. **It is an instrument artefact.**

| | 2004–2008 | 2009–2018 | ratio |
|---|---|---|---|
| median integrated spring fluorescence | 1,753 | 23 | **75×** |
| median bottle Chl_a (same years, µg/L) | ~0.18 | ~0.18 | **1×** |

The Seapoint fluorometer was recalibrated between 2008 and 2009. Winter mixing also ran deeper in
those early years, so **two unrelated step changes aligned** and manufactured significance.

Three independent tells, any one sufficient:

1. The five largest "blooms" on record are **exactly the five pre-2009 years**.
2. **Nothing survives within either era** — +0.20 (p = 0.75) and −0.19 (p = 0.60) integrated;
   +0.60 (p = 0.29) and +0.47 (p = 0.17) peak.
3. Bottle Chl_a across the identical years has **no step**, because each sample is measured
   against a standard rather than the instrument's own history.

**A pre-registered sign does not protect against a confounded response variable.** Pre-registration
fixes *what you will test*; it cannot notice that your instrument changed. Now a guard:
`tests/test_mld.py::test_an_instrument_step_change_is_detectable_by_era_split`.

**This is the third time in one day** that a plausible number failed a blocking or splitting check
(OLCI §2.4, the persistence cap §2.1, this). The pattern is now explicit: **before believing any
pooled statistic, split it by year or by era and see if it survives.**

#### Predictor sanity — checked before accepting the null

Median per-year deepest winter MLD **396 m** over 15 winters, against a documented typical
280–320 m; a maximum over ~6 casts sitting above a typical value is consistent. Four years are
**censored** (mixed past the bottom of the cast): 2007 ≥861 m, 2012 ≥860 m, 2008 ≥725 m,
2016 ≥406 m. 2010's shallow 88 m was checked specifically and is real — three casts reaching
721–726 m all read 24–88 m, both deep stations agreeing.

#### Verdict

**Brief §12's kill criterion is met** — ship Component A, say why. Stated precisely: **the link is
unproven at n = 15, not disproven.**

⚠ **One untested half of the chain, and it is cheap.** The hypothesis is MLD → *nutrient
injection* → bloom. Only the endpoints were tested. `NO3(micromol/l)` sits in the same bottle
files as the chlorophyll, so MLD → winter nitrate is one join away. If mixing does not deliver
nutrients either, the null is **mechanistic** rather than statistical — a much stronger statement
than an underpowered correlation. **Not run, not registered.** Register it before running it.

### 2.7 Unblocked — Earthdata credentials

`~/.netrc` authenticates; CMR returns 366 daily 4 km granules for 2004. Blocker #1 in brief §9 is
closed. MERRA-2 dust via GES DISC is **not** re-verified — that needs its own check.

### 2.8 P0 — the most-quoted number in the project, retired and replaced

Closing-brief P0: *"re-score the −11.4% weekly forecast using a shrunk estimator."* Done.
Regenerate: `python -m aqaba_chl.p0_weekly_rescore` · guards `tests/test_p0_rescore.py`

#### Two problems found before any re-scoring

⚠ **The number has no source.** `-11.4` appears in four markdown files and in **no Python file,
no JSON output, and no commit in the history of any script.** Under this file's own opening rule —
*a number is only real if it names the command that prints it* — it was never quotable.

⚠ **Its attribution is wrong.** The brief recorded it as *"OOS skill −11.4% across 23 basins"*.
The 23-basin artefact is `cross_region.json`, which contains **no skill field of any kind** — only
correlations. **The 23-basin run never computed a skill score.** `reports/aqaba_analysis.md` and
findings-log §2.1 both attribute the figure to Aqaba alone, which is the likelier provenance.

#### The re-score

Weekly, deseasonalised, leave-one-year-out, scored against a zero-anomaly climatology.
Aqaba: 648 weeks over 15 years, r = −0.053 (p = 0.18).

| estimator | Aqaba skill | analytic form |
|---|---|---|
| unshrunk — copy the anomaly across | **−1.161** | 2r − 1 |
| **shrunk — slope fitted out-of-sample** | **−0.008** | r² |

Across all 12 basins with a recorded within-year correlation:

| | basins scoring below zero |
|---|---|
| unshrunk | **12 of 12** (−1.67 to −0.88) |
| shrunk | **0 of 12** (0.000 to +0.113) |

#### Verdict — closing-brief outcome 3, "near zero"

**The conclusion survives; the sentence must change.** A weekly SST→chlorophyll product is still
not supported — shrunk skill is −0.008, indistinguishable from zero. But *"worse than nothing"*
was an artefact of the estimator, not a property of the ocean. **Say "no useful weekly skill".**

The small remaining negative is honest and expected: β is fitted out-of-sample, and paying for
that costs slightly more than it returns when there is nothing to find.

⚠ **This is the same failure mode as §2.3, found in the project's headline claim.** There, an
unshrunk estimator made a live 7-day signal look dead. Here it made an absent signal look
actively harmful. Both directions of the same error, in the same codebase, on the same day.

**Downstream corrections applied:** findings-log §2.1 (row retired + block), the brief §3 row,
`reports/aqaba_analysis.md` consequence 1. No pitch document quoted the figure.

---

### 2.9 P3 — bloom onset date: registered, and now measured to be unmeasurable

Closing-brief P3 asked which case applies, to be resolved by reading the registration rather than
by preference.

**It was registered.** `bloom_onset_date` sits in §2 of
[the pre-registration](docs/scarcity/winter-mixing-bloom-preregistration.md), defined as *"first
date chlorophyll exceeds the record's 70th percentile"*. So by the brief's own rule, run it — it
is a different question from magnitude and timing is often the more predictable one.

**But the registration also recorded why it could not be run, and left one escape hatch.** It
showed onset was unmeasurable from the *bottle* record because the cruise calendar is monthly: a
timing spread of 11 days is **shorter than the sampling interval**, so the "peak" lands on
whichever day the March cruise sailed. It then said onset *"may be measurable from the 510 CTD
casts; that is untested"*.

**Now tested. It is not.** The CTD record has the same calendar:

| | |
|---|---|
| Sampling interval, station A | **median 29 d**, mean 30.9 d |
| Intervals shorter than 14 d | **2 of 176** |
| Casts in the entire Feb–Apr bloom window | **2–3 per year**, every year |

An onset date computed from this can only take one of three values per spring, and its
year-to-year spread would measure the cruise schedule. **The escape hatch is closed by
measurement, not by preference** — which is what P3 asked for.

⚠ This does not say bloom onset is unpredictable. It says **this record cannot measure the
response variable**, so the question is not answerable with the data in hand at any level of
statistical effort. Answering it needs a higher-cadence observation of the bloom — which is what
the satellite record is, at 31% of days, and is a different experiment.

---

### 2.10 P1 — the nutrient link HOLDS, and it relocates the Component B null

Registered as `23d9dc1` at 23:43:57, **committed alone before the analysis existed**; results
below. [Registration](docs/scarcity/mld-nitrate-preregistration.md) · `aqaba_chl.insitu.mld.run_p1`

| Response | n | Spearman | p | 95% CI | LOYO skill |
|---|---|---|---|---|---|
| **NO₃ 0–100 m, Jan–Mar** | 15 | **+0.882** | **1.4 × 10⁻⁵** | **[+0.675, +0.960]** | **+0.610** |
| NO₃ 0–50 m | 15 | +0.879 | 1.6 × 10⁻⁵ | [+0.666, +0.959] | +0.618 |

**Registered sign POSITIVE — confirmed**, far above the 0.514 the power table required.

#### Check 1 fired, then cleared — and the contrast is the point

Winter nitrate is **5.6× higher** in 2004–2008 than 2009–2018. Identical shape to the fluorometer
artefact of §2.6. It is **not** one:

| | fluorescence (artefact) | nitrate (real) |
|---|---|---|
| within-era Spearman, early | +0.20 (p = 0.75) | **+0.600** |
| within-era Spearman, late | −0.19 (p = 0.60) | **+0.782** |
| early years vs late-era curve | offset | **on it — median ratio 1.17×** |

Fit the late era alone, predict the early era: per-year ratios 1.07, 2.64, 0.56, 1.17, 2.22 —
scattered about 1, not systematically above. **The predictor moved too**: median MLD 519 m early
vs 286 m late (1.81×). A 1.8× change in mixing depth giving a 5.6× change in entrained nitrate is
a nonlinear response across a sharp nutricline — expected physics, not a calibration break.

**This is what a step change looks like when it is real**, and it is worth keeping beside §2.6 as
the contrastive pair: same signature at the same boundary, opposite verdict, separated by two
checks that cost minutes.

#### Check 3 — the honest limit

| | with censored winters | without (n = 11) |
|---|---|---|
| Spearman | +0.882 (p = 1.4e-5) | **+0.782** (p = 0.0045) |
| Pearson | +0.820 (p = 0.0002) | +0.487 (**p = 0.128**) |
| LOYO skill | **+0.610** | **+0.072** |

**The rank relationship is robust; the predictive skill leans on the four deep winters.** Report
both. Those winters' MLDs are *lower bounds* — the column mixed past the bottom of the cast — so
including them understates rather than inflates the link.

#### What it does to Component B

```text
   winter mixing ──(A)──► nutrient injection ──(B)──► spring bloom
                  HOLDS                        ???     Step 1: NULL
                  +0.88                                +0.014
```

**The null is located, not mechanistic.** The nutrient engine runs — mixing does deliver nitrate
to the photic zone. Something *downstream* limits the spring bloom: light, grazing, or flushing
through the Strait of Tiran. That is a research question with a direction, not a dead end, and it
is a far stronger statement than "we found no correlation".

⚠ **Precision.** We measured A (holds) and MLD→bloom (null). We did **not** directly measure B,
nitrate→bloom. That B is weak *follows* from those two, but by inference. **Register B before
running it** — the data is already parsed, which is exactly why it must be registered first.

⚠ Component B's kill for *forecasting* stands unchanged: §2.6's criterion was about predicting
the bloom, and nothing here predicts a bloom. What changed is the explanation, not the verdict.

---

### 2.11 P2 — the fluorometer audit: contained here, and a contribution outside

Full write-up: **[docs/findings/nmp-fluorometer-discontinuity.md](docs/findings/nmp-fluorometer-discontinuity.md)**

**The break is worse than §2.6 recorded.** It is not one 75× step in 2009. It is:

| | |
|---|---|
| **Break 1** | ~77× level change, rolled out **station by station over 11 months** — A in Apr–Jun 2008, OS not until Feb–Mar **2009** |
| **Stray casts** | Old-scale casts *after* the switch — FF 12.86 and OS 8.67 in Feb 2009 |
| **Break 2** | A further **drift then step** through late 2011 into 2012 (~3×), plus **exact zeros** in Nov 2011 and 36× excursions at FF/OS in Sep 2012 |

⚠ **A date-based correction cannot fix this** — no single cutoff classifies every cast correctly.
Detection must be per cast, which is easy because the two populations differ by >10×.

**The control that settles it** — same casts, same water:

| Span | fluorescence | bottle Chl_a 0–150 m |
|---|---|---|
| 2004–2007 | 5.925 | 0.219 |
| 2012–2018 | 0.077 | 0.294 |
| ratio | **76.9× down** | **0.75× — slightly UP** |

**They move in opposite directions.** The water did not change; the instrument did.

#### Audit of our own code — impact is contained

| Quantity | ratio 2004-07 ÷ 2012-18 | verdict |
|---|---|---|
| raw fluorescence | 76.9× | ⚠ unusable across the breaks |
| DCM **depth** (`derived.profile_metrics`) | 1.04× | ✅ invariant |
| DCM **prominence** (within-cast ratio) | 1.17× | ✅ invariant |

**Nothing published from this project used raw fluorescence magnitude across the break** except
the result caught in §2.6 before it shipped. `derived.py` was already written scale-free — its
DCM metrics are a feature *position* and a within-cast *ratio*, both invariant to a gain change.
findings-log §2.3's surface-vs-column result normalises each cast to its own maximum, which is
the same protection.

⚠ **Two quantities shift across the same boundary and are NOT artefacts.** MLD (1.51×) and
stratification (0.62×) come from **temperature**, and the 2004–2008 winters genuinely mixed
deeper (median 519 m vs 286 m) — independently corroborated by bottle nitrate at Spearman +0.88
(§2.10). **Do not "correct" a real signal because it sits near a known break.** That error would
have deleted the strongest result in Component B.

#### The contribution outside this project

The record is a public download used by others. The discontinuity is undocumented in the
distributed files, easy to mistake for an ecological signal, and demonstrably capable of producing
a significant result in a pre-registered direction. §9 of the write-up holds a **drafted, unsent**
notification to the IUI — sending it is the owner's call, not an automated one.

⚠ Stated with limits (§8 of the write-up): we are downstream users of a public download, we have
not seen NMP calibration logs, and we do not know the cause. We report what the distributed files
contain.

---

### 2.12 Gate A — Sentinel-2 over the reef band: fails the bar, and the bar is the finding

Task: [variable-agnostic-scoping.md](docs/briefs/variable-agnostic-scoping.md) §3 Gate A.
`python -m aqaba_chl.turbidity.gate_a` · 1,502 products, tile 36RXT, 2016-01-01 → 2026-08-04,
CDSE catalogue queried **unauthenticated** — search needs no account, only download does.

| | usable days | share | median gap |
|---|---|---|---|
| any scene | 587 | 15.2% | **5 d** |
| cloud ≤ 40% | 510 | **13.2%** | 5 d |
| cloud ≤ 10% | 425 | **11.0%** | 5 d |
| **MODIS (the named bar)** | — | **31.0%** | 2 d |

**FAIL as literally specified.** Per §9 of the scoping brief, that stops the exploration.

#### The failure is orbital, not local

| | |
|---|---|
| 2022+ day share (all satellites flying) | **19.6%** |
| Ceiling at 5-day revisit | **20.0%** |
| Sentinel-2 is delivering | **98% of its physical maximum here** |
| Median scene cloud | **0.61%** — among the clearest skies anywhere |

⚠⚠ **Sentinel-2 cannot exceed ~20% of days at this latitude, and the bar is 31%. No Sentinel-2
product could pass this gate anywhere on Earth.** A gate every candidate fails by construction is
not measuring the candidate — standing rule 5 applied to a gate rather than a model.

**Left open deliberately.** Accepting the kill and re-specifying the bar are both legitimate;
§4 of the scoping brief already argues plumes persist and this is measurement not forecasting.
But **re-specifying a bar after seeing the number that failed it is precisely what the rules
forbid doing quietly.** Needs a recorded human decision before Gate B.

#### Two side findings

**The archive holes are a catalogue artefact.** The four largest gaps — 275 d, 185 d, 100 d, 95 d
— begin on 2017-06-30, 2020-03-31, 2019-06-30, 2021-03-31. **Every one starts on a quarter
boundary**: an indexing pattern, not weather or orbit. So 15.2% understates availability and
**19.6% (2022+) is the honest current rate**.

**Gate C's first bullet passes** — checked out of sequence because it costs seconds and informs
the decision above. NMP coastal cruises carry **`Sechi_depth(m)`: 1,223 measurements, 15 years,
8 stations**, median 24 m. A validation route for water clarity exists and is substantial. No
turbidity, beam-attenuation or TSS column exists anywhere in the record — Secchi is all of it.

⚠ Sun-glint fraction is **not** reported: not in catalogue metadata, not assessable without
imagery. Deferred to Gate B rather than estimated.

---

### 2.13 Gate B — the second variable, and the instrument returning a clean "no"

[variable-agnostic-scoping.md](docs/briefs/variable-agnostic-scoping.md) §3, gates re-ordered by the
2026-08-07 decision so B runs first (it produces the number A's re-specified bar needs).
712 of 743 Sentinel-2 scenes read from AWS open data, unauthenticated.

| bullet | verdict |
|---|---|
| ≥10 px across the reef band at 10 m | ✅ **34 px** — exactly the ~30 §4 predicted |
| sun-glint fraction | ✅ measured: **67.3%** |
| signal above sensor noise | ❌ **1.16–1.60× the noise floor** |
| known event detectable | ❌ **no response to the largest flood in the record** |

**Glint is the binding constraint and no cloud metric sees it:** usable days 15.2% → 13.2% after
cloud → **4.8% after glint**. It removes 2.75× more scenes than cloud. Clean scenes sit at sun
elevation 40.2° / NIR 0.012; glinted at 67.7° / 0.058 — glint is spectrally flat because it is a
mirror reflection, while clear water falls steeply blue→NIR.

**The summer is blind:** Oct–Mar 22.4 clear looks/yr, **Apr–Sep 1.9/yr, August zero in 9.6 years.**

#### It took two estimators, and the second is what settled it

The median-based index showed a 6.9× variance ratio — but a median over a 9 km band is the wrong
estimator for a point-source plume, the same class of error as unshrunk persistence. Re-run with
the within-scene spatial excess (p95 − median of the same pixels, which cancels every scene-wide
term):

| | reef | deep reference | ratio |
|---|---|---|---|
| spatial excess | 0.0653 | 0.0034 | **19.2×** |
| **its temporal anomaly** | **0.0200** | **0.0125** | **1.60×** |

**That gap is the finding.** Huge *spatial* structure, almost none of it *temporal* — static
bathymetry, not plumes. The brightest 5% of the band is the same sand in every scene.

#### ⚠ Gate A is unreachable, not failed

Both indices report an "e-folding" of 2.8–3.6 d, but the autocorrelation is not a decay curve
(red: −0.11, +0.03, +0.28, −0.36, +0.37 at 5/10/15/20/30 d). That number is interpolation between
r=1 at lag 0 and r≈0 at the shortest lag a 5-day orbit can measure. It means **"no detectable
autocorrelation at any measurable lag"**, not "the memory is 3 days".

**With no signal there is no decorrelation time, so the re-specified bar has nothing to compare
against.** Reporting Gate A as FAIL would blame the sensor for a limitation belonging to the
phenomenon. **Unreachable is the honest word.**

#### Gate D answered as a side effect — and §2's estimate was wrong in kind

Every Layer 1 statistic transferred unmodified: anomaly construction, the decorrelation
estimator, gap statistics, the era-split rule, the register-before-looking rule. **But the two
components that decided the outcome — glint detection and nearshore masking — were on neither
§2 list.** The statistical machinery is variable-agnostic; the retrieval layer is not, and its
per-variable cost is not predictable from the previous variable. Budget for unknown-unknowns
there, not just for known new work.

---

### 2.14 Day-1 gates of the light/temperature brief — both PASS

[light-and-temperature-brief.md](docs/briefs/light-and-temperature-brief.md) §5 Day 1. Both gates are
the cheap kill-checks that decide whether either variable is worth building, and **both survived**
— the first time in this project that a Day-1 gate has passed for a new variable.

#### Gate A1 — does Secchi vary? `python -m aqaba_chl.light.gate_a1`

1,194 readings, 8 stations, 2004–2018.

| | value | kill threshold |
|---|---|---|
| median | 24.0 m | |
| **IQR** | **6.0 m = 25.0% of median** | < 15% → stop |
| range | **4 – 42 m** | |
| seasonal amplitude | **4.2 m**, clearest Oct, murkiest Mar | needs coherence |

**PASS on both limbs.** Variance split: seasonal 10.9%, interannual 6.1%, **within-month residual
32.5%** — most of it short-timescale, consistent with a hand-read disk. Expect noisy per-cast
matchups even if the seasonal signal is real.

- ⚠ **29 readings of exactly 0.0 m treated as missing.** A sentinel, not a measurement; counting
  them would have inflated the spread and could have flipped the verdict.
- ✅ **No era step, and reassuringly so:** medians 24.0 vs 25.0 m across 2011, with within-era
  slopes **+0.287 and +0.239 m/yr**. Consistent slopes across a boundary are a real trend, not an
  observer change (standing rule 6, satisfied in the positive direction). **The water is getting
  clearer at ~0.25 m/yr.** ⛔ **RETIRED 2026-08-10 — the record is a sawtooth; see NUMBERS.md §Secchi.**
- ⚠ **Clarity is NOT a chlorophyll proxy here** — the two monthly climatologies correlate at
  **−0.125 (p = 0.70)**. In water this oligotrophic, phytoplankton contributes little to
  attenuation. Good: Secchi carries independent information. Bad: **chlorophyll cannot validate
  it**, and the clear-water-floor risk in §A6 is sharpened.

#### Gate B1 — pure-water TIRS pixels in the Reserve? `python -m aqaba_chl.thermal.gate_b1`

⚠⚠ **SUPERSEDED 2026-08-08 — see §2.26. The counts below were against a boundary approximation
that was larger than the gazetted Reserve. Corrected: 233 cells, not 249.**

| | count | *corrected (`RESERVE`)* |
|---|---|---|
| ~~Reserve water area~~ | ~~3.017 km²~~ | **2.806 km²** |
| **~~100 m cells entirely water~~** | ~~**249**~~ | **233** |
| cells with any land | 54 | 51 |

**PASS either way.** The brief's "3–4 pixels wide" was right about width and understated the
budget: the Reserve is ~3.5 pixels across but ~70 long.

⚠⚠ **The trap this gate caught.** Landsat Collection 2 delivers TIRS **resampled onto the 30 m
OLI grid**; the instrument resolves **100 m**. Same water, two grids:

| grid | "pure water pixels" | *corrected (`RESERVE`)* |
|---|---|---|
| instrument, 100 m | ~~249~~ | **233** |
| delivered, 30 m | ~~**3,223**~~ — a **12.9× overcount** | **2,992** — a **12.8× overcount** |

**The trap's magnitude is unchanged by the boundary correction** — 12.9× against 12.8× — because
a resampling ratio is a property of the two grids, not of the region they are counted over. Two
independent errors, and correcting one did not disturb the other.

Any uncertainty built on the delivered grid would be wrong by √12.9 ≈ 3.6×. **Report thermal
statistics at 100 m; the 30 m grid is a resampling, not a measurement.** This is the ninth silent
data trap in this project and the brief predicted there would be one.

⚠ The Reserve boundary is a geometric approximation, not the gazetted polygon. Counts must not be
quoted as the Reserve's own.

**Blocker recorded:** Landsat C2 on AWS is Requester-Pays and refuses anonymous access.
**Planetary Computer serves the same collection with anonymous SAS signing (verified)** — that is
the route for Gates B2–B4, and no USGS account is needed.

---

### 2.15 Day 2–3 gates — A2 passes narrowly, B2 passes decisively

#### Gate A2 — Kd/Secchi matchup feasibility: **PASS, at ONE location**

`python -m aqaba_chl.light.gate_a2`

**Dates: clean.** All 1,194 Secchi readings fall inside the MODIS era — no repeat of the CTD
zero-overlap failure.

**Coordinates: 7 of 8.** ⚠ **"Navy" excluded rather than guessed** (171 readings, 14.3%) — no
defensible match in the methods table, and config warns a 2 km error picks a different pixel.

**Pixel validity is what decides it.** Water fraction of the pixel at each station, geometric,
from a 10 m mask:

| station | MODIS 4 km | OLCI 300 m |
|---|---|---|
| OpenSea | **0.964** ✅ | 1.000 ✅ |
| WaterControlStation | 0.839 | 1.000 ✅ |
| PhosphateTerminal | 0.778 | 1.000 ✅ |
| Taba / JapGardens / NorthBeach / FishFarms | 0.63 / 0.56 / 0.42 / **0.15** | 0.80 / 0.94 / 0.17 / **0.00** |

**At MODIS 4 km exactly one station sits in a marine pixel.** Six of seven are 15–84% land — the
constraint `config.NMP_STATIONS` already flagged: the network fits in 6.4 × 6.6 km.

| matchup count | |
|---|---|
| all 7 stations, same day | **316** ← pseudo-replication, do not use |
| **defensible (usable pixel only)** | **54, at ONE location** |

⚠ **The OLCI fallback was tested and does not rescue it.** OLCI resolves the stations far better
(3 of 7 pixels ≥95% water, all 7 in distinct pixels) but launched 2016 while Secchi ends 2018 —
**9 unique matchup days.** The two sensors fail in opposite directions: MODIS has 15 years and one
pixel; OLCI has three pixels and 2.7 years. **Gate A3 must be scored as n = 54 at a single
station, blocked by year, with no spatial claim.**

#### Gate B2 — thermal coverage: **PASS, and summer is its best season**

`python -m aqaba_chl.thermal.gate_b2` · Planetary Computer, anonymous

| | |
|---|---|
| scenes with thermal | **1,980 of 1,980** |
| usable days (cloud ≤ 20%) | **959**, 9.5% of axis |
| **median gap** | **8 d** — the L8/L9 phasing |
| recent yield | **44–58 days/yr** (2023–25) |
| median cloud | 0.25% — verified, not assumed |

⚠ **No seasonal hole — and the inverse of optical:**

| month | J | F | M | A | M | **J** | **J** | **A** | S | O | N | D |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| thermal usable share | .84 | .78 | .80 | .87 | .91 | **1.00** | **1.00** | **1.00** | .98 | .96 | .92 | .89 |
| optical clear scenes (9.6 yr) | 42 | 28 | 21 | 4 | 2 | **4** | **6** | **0** | 2 | 24 | 49 | 51 |

**June–August: thermal 100% usable, optical effectively blind.** Neither the brief nor this
analysis predicted the complementarity. For a site whose thermal-stress risk is a summer
phenomenon, the sensor that survives summer is the one that matters.

**The archive is 42 years, not 27.** Landsat 4/5 push the thermal record to **1984-04-15** — 698
pre-1999 scenes, all with thermal, 596 usable on 337 days, steady at 16–27 usable days/yr.

⚠ **But it is a three-instrument baseline and must not be quoted as one resolution:** TM **120 m**,
ETM+ **60 m**, TIRS **100 m**. Cross-sensor consistency is unverified — the same class of risk the
fluorometer taught us to check before trusting a long record.

---

### 2.16 Gates B3/B4 — thermal validated at 1.4 K, and skin/bulk left unresolved on purpose

`python -m aqaba_chl.thermal.gate_b34` · matchups at `data/processed/thermal_matchups_qa.csv`

#### B3 — the two retrievals are one retrieval

Built as specified: delivered C2 L2 Surface Temperature, and a recomputed single-channel
radiative transfer from the product's own intermediates (`trad`, `urad`, `drad`, `atran`) with
seawater emissivity substituted.

| | bias | RMSE |
|---|---|---|
| as delivered | −0.187 K | 1.386 K |
| recomputed, ε = 0.99 | −0.192 K | 1.389 K |

**They differ by 0.003 K.** The product's own emissivity over this water is **0.9880 on every
matchup** against the 0.99 substituted. The literature attribution of nearshore error to
*emissivity assumptions over water* **does not transfer here** — C2 already uses a near-correct
seawater value. A real second method would have to change the **atmospheric** correction.

#### ⚠⚠ B4 — a 3.4× error in our own implementation, caught before reporting

First pass: **RMSE 4.66 K**. The outliers decided it — on 2014-01-12, stations A, OS and FF read
**−12.8, −12.6 and −10.1 K** simultaneously. Water does not cool 13 K at three locations in one
day. That is a cold cloud top inside a scene whose *overall* cover was under the 20% filter.

**Scene-level cloud cover is not a cloud mask.** Per-pixel `qa_pixel` was missing. The outliers
were **not** dropped — the mask was fixed and everything re-run:

| | n | bias | median | RMSE |
|---|---|---|---|---|
| scene cloud only | 23 | −1.732 K | −0.271 | **4.660 K** |
| **per-pixel QA** | 18 | **−0.187 K** | +0.073 | **1.386 K** |

**One date caused a 3.4× RMSE inflation.** The mask also rejects Landsat 7 SLC-off gap pixels the
first pass was averaging across.

| | value | 95% CI (bootstrap, n = 18) |
|---|---|---|
| RMSE | **1.386 K** | [0.777, 1.882] |
| bias | −0.187 K | **[−0.863, +0.403]** |

#### ⚠⚠ Skin versus bulk — reported as UNRESOLVED, never fitted away

**No intercept is fitted anywhere in the module**, and a test asserts the absence of `polyfit`,
`linregress`, `LinearRegression` and `curve_fit` in its source. An intercept would have absorbed
the skin/bulk offset into a calibration constant and produced a better RMSE that had hidden a
physical bias.

| | |
|---|---|
| expected cool-skin offset | 0.1–0.5 K, satellite cooler |
| measured bias | −0.187 K, **CI spans zero** |
| scatter (sd) | 1.373 K |
| **offset ÷ scatter** | **0.22×** |

**The offset is roughly a fifth of the noise. It cannot be measured at n = 18.** Sign is right,
magnitude plausible, and that is all that may be said. Resolving it needs more matchups *and* a
wind record spanning them — wind here starts 2011, the CTD casts start 2004.

#### The detection limit, and the kill condition is genuinely marginal

| | value | vs limit |
|---|---|---|
| **detection limit (RMSE, 1σ)** | **1.386 K** | — |
| typical within-Reserve spatial sd | 1.283 K | **0.93× — below** |
| within-Reserve p5–p95 range | 2.837 K | **2.05× — above** |

**Neither pass nor fail, and either number alone misrepresents it:**

- **Typical reef-scale structure cannot be mapped** — the everyday spatial sd is at or under the
  uncertainty, so a routine thermal map would show mostly noise.
- **The strongest gradients are detectable** — above ~**1.4 K**, and the Reserve routinely spans
  ~2.8 K between its coolest and warmest 5%.

⚠⚠ **SUPERSEDED 2026-08-07 by §2.17 — this comparison was wrong.** The validation RMSE is not
the noise floor for spatial structure. Measured per-pixel noise is **0.112 K**, so the ratio is
**11.5×, not 0.93×, and mapping IS supported.** 1.386 K remains correct for *absolute accuracy
against in-situ*, which is a different claim.

⚠ n = 18, 2013–2018 only: the RT intermediates ship with Landsat 8/9. Pre-2013 can be validated
against the delivered ST band but not with the two-method comparison.

---

### 2.17 Gates B3/B4 follow-up — the mapping verdict was wrong, and is overturned

Four registered tasks. **Task 1 reverses §2.16's central conclusion.**

#### Task 1 — per-pixel noise is 0.112 K, not 1.386 K

Registered as `bcd5c32` at 19:03:37, **before** any patch variance was computed.
`python -m aqaba_chl.thermal.pixel_noise` · 491 L8/L9 scenes, median 3,668 clean 100 m cells each.

| comparison | noise floor | vs 1.283 K structure | verdict |
|---|---|---|---|
| ~~validation RMSE~~ | 1.386 K | 0.93 | ~~cannot map~~ **wrong quantity** |
| **per-pixel noise** | **0.112 K** (IQR 0.079–0.167) | **11.5** | **CAN map** |

**The validation RMSE was never the right noise floor for spatial structure.** It carries
atmospheric-correction residual, skin/bulk offset, overpass-vs-cast time mismatch and geolocation
error — all **common-mode within a scene**, all cancelling when one pixel is compared to its
neighbour. Only per-pixel radiometric noise survives, and it is **12× smaller**.

**Reef-scale thermal mapping is supported.** Brief §B6 items 1 and 2 are back in scope, not just
item 3. **1.386 K remains correct for absolute accuracy against in-situ** — a different claim.

⚠ **The noise floor is seasonal:** 0.076 K (DJF) vs 0.147 K (JJA), tracking sun elevation at
Spearman **+0.531** (p < 0.0001). L8 and L9 agree to 0.016 K. Quote median + IQR, never one number.

⚠ Registered in advance and still binding: 0.112 K is an **upper bound** — real sub-km structure
sits inside it — so 11.5× is a **lower bound** on true signal-to-noise. Safe direction.

#### Task 2 — a near-daily in-situ SST record exists

**4,239 valid daily pier water temperatures, 2004–2018**, sampled 07:00–09:00 (15 zero sentinels
and 1 sub-15 °C reading excluded). Two orders of magnitude more coincidences than the 18 CTD casts.

#### Task 3 — the ladder

| source | window | n | bias K | RMSE K | bias 95% CI | spans zero |
|---|---|---|---|---|---|---|
| CTD | ±0 | 18 | −0.187 | 1.385 | [−0.865, +0.388] | **yes** |
| CTD | ±1 | 18 | −0.187 | 1.385 | [−0.872, +0.398] | yes |
| CTD | ±2 | 18 | −0.187 | 1.385 | [−0.858, +0.399] | yes |
| **PIER** | **±0** | **134** | **+2.161** | 2.669 | [+1.910, +2.429] | **no** |
| PIER | ±1 | 163 | +2.181 | 2.759 | [+1.912, +2.435] | no |
| PIER | ±2 | 167 | +2.239 | 2.811 | [+1.970, +2.501] | no |

**±0 remains the headline, as registered** — widening degrades the pier bias and RMSE monotonically,
so the degradation is *not* negligible. The CTD ladder is flat because those casts are monthly:
±1 and ±2 add no pairs.

⚠⚠ **The pier CI stops spanning zero — and that is NOT a resolution of the cool-skin question.**
Registered in advance that this call had to be made explicitly. The pier bias is **+2.16 K, the
satellite WARMER**, while cool-skin physics predicts the satellite **cooler by 0.1–0.5 K**. The
sign is inverted, so it is a different phenomenon. Its seasonal cycle names it:

| month | J | F | M | A | M | J | J | A | S | O | N | D |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pier bias (K) | −0.09 | 0.81 | 1.55 | 2.35 | 3.25 | **3.46** | 3.21 | 3.31 | 2.45 | 1.58 | 0.27 | 0.61 |

Near zero in midwinter, peaking in June — the signature of **1–3 hours of morning solar heating
between the 07:00–09:00 pier reading and the ~10:00 overpass, amplified by shallow nearshore
water.** Not a skin effect, and not an artefact of correlated observations either: a real bias, of
a different thing.

#### Task 4 — wind, and the cool skin stays unresolved

| sample | n | Spearman(wind, sat−in-situ) | slope | registered expectation |
|---|---|---|---|---|
| CTD | 18 | +0.087 (p = 0.73) | +0.411 K per m/s | **positive** ✓ sign, ✗ significance |
| PIER | 134 | −0.060 (p = 0.49) | −0.006 K per m/s | ✗ both |

**The offset remains UNRESOLVED**, exactly as before. The CTD sample has the right sign and no
power; the pier sample has power but its bias is dominated by the diurnal effect above, so a wind
signal cannot be separated from it. **No intercept was fitted anywhere** — the guard test holds.

#### Task 5 — B3 relabelled, B3b left open

What was run is now **B3a (emissivity)**: both arms shared the USGS single-channel algorithm and
its atmospheric correction, so it tested an emissivity substitution, not two methods. **B3b
(split-window)** — which corrects the atmosphere internally via differential water-vapour
absorption between Bands 10 and 11 — remains **open and unrun**. Band 11's greater stray-light
sensitivity means it may perform worse; that is a result either way.

---

### 2.18 Gate A3 — Kd fails; Variable A is Layer 1 only

`python -m aqaba_chl.light.gate_a3` · Kd(490) 2004–2018 via `scripts/fetch_kd.py`

**The matchup count was 12, not the 54 Gate A2 projected.** A2 counted days the *basin* had ≥5
valid **chlorophyll** pixels; Kd at the single clean OpenSea pixel is far sparser — **306 valid
days in 5,479** against 2,713 for basin chlorophyll. ⚠ **A matchup count estimated from a
different product is not a matchup count.**

| sampling | n | Kd range (m⁻¹) | Pearson | **skill vs climatology** |
|---|---|---|---|---|
| **single clean pixel** (headline) | **12** | 0.0232–0.0502 | −0.420 (p = 0.17) | **−1.43** |
| 3×3 box (land-adjacent) | 35 | 0.0183–0.0872 | **−0.469 (p = 0.004)** | **−2.98** |

**Both reported.** The box triples n and makes the correlation *significant* — and its skill is
*worse*. **Detecting a relationship and building a calibrated product are different things.**

The secondary route scores **−8.1** with a −12.4 m bias, as the registration warned: it requires
Kd_min across visible wavelengths and we substituted Kd(490), so its failure is not evidence
against the published model.

#### §A6's clear-water floor, quantified — the mechanism

Kd(490) spans **0.023–0.050 m⁻¹**; pure seawater is ~0.016–0.018. The entire observed range sits
within ~3× the physical floor, against a conventional ±30–40% MODIS Kd uncertainty in clear water.
**The retrieval uncertainty is comparable to the whole dynamic range.** Not an implementation
detail — the registered §A6 risk arriving as written.

#### Verdict

**Variable A is Layer 1 only.** ⚠ But note what that does *not* say: Gate A1 showed clarity here
genuinely varies (IQR 25% of median, coherent season; ⛔ the +0.25 m/yr trend is RETIRED, a sawtooth artefact). **The variation is real;
the satellite cannot see it.** The Layer 1 statement for ASEZA is specific and useful — *underwater
light varies meaningfully in this water, MODIS-class ocean colour cannot measure it here, and the
in-situ Secchi programme is the instrument that can.*

---

### 2.19 Kd trend test — null, underpowered, and the trend stays uncorroborated

Registered as `f0bdefb` at 19:55:18, **before any slope existed**.
`python -m aqaba_chl.light.kd_trend` · [registration](docs/preregistrations/kd-trend-preregistration.md)

⚠⚠ **NOT a re-run of Gate A3.** A3 asked whether Kd converts to a Secchi *depth* (absolute
accuracy) and failed. This asked whether Kd is *changing*, which needs only that retrieval error
be random rather than systematic. **Both statements hold simultaneously.**

| sampling | n days | slope (m⁻¹/yr) | 95% CI (year-block) | P(<0) |
|---|---|---|---|---|
| **basin (primary)** | 1,751 | +1.07e−05 | [−3.44e−04, +3.32e−04] | 0.452 |
| clean pixel | 306 | +1.74e−04 | [−2.90e−04, +4.73e−04] | 0.169 |

**NULL — UNDERPOWERED**, and the registration's own §5 warning is why:

| | registered | **measured** |
|---|---|---|
| residual sd of annual means | 0.00082 | **0.00401 — 4.9× larger** |
| expected ÷ detectable | 2.09 (adequate) | **0.43 (underpowered)** |

**Interannual variability is 5× the sampling-noise estimate.** The test that looked adequately
powered on paper is not, and §5 registered in advance that this had to be recomputed from measured
scatter before any null was interpreted.

⚠ **Era check: both within-era slopes are negative (the registered direction) while the
full-record slope is positive** — the signature of a step. But the step is **not significant
(p = 0.43)**, and two outlier years (2007: 0.0388, 2012: 0.0411) sit ~25% above a 0.029–0.033
baseline. **Described, not re-analysed** — dropping them after seeing them is the move the rules
forbid.

**Consequences:** Gate A3 unchanged (still failed, Variable A still Layer 1 only). The Secchi
clearing trend is **not** undermined — a null from an underpowered test is not evidence of absence.
**⛔ The +0.25 m/yr trend is RETIRED as a sawtooth artefact (2026-08-10)**, which is the gap this
test was run to close and it stays open. More MODIS years will not close it: the limit is
interannual variability, not record length.

### 2.20 B3b split-window — blocked on data access, not on method

Band 11 TOA brightness temperature is a **Level-1** product. Neither free anonymous route serves
it: Planetary Computer's `landsat-c2-l1` **ends 2013-01-07 with Landsat 1–5 only** (no TIRS), and
AWS `usgs-landsat` is **Requester-Pays**. Collection 2 Level-2 ships no Band 11 asset — `lwir11`
is the band-10 surface temperature.

**A blocker, not a result.** It says nothing about whether split-window would beat single-channel
here. Reopening needs a USGS or Earth Engine account — a registration, not a technical obstacle.
**B3a's emissivity finding is unaffected.**

### 2.21 Variable D — the coast IS changing, and the pipeline still cannot say *which* project did it

Registered as `069c863`, amended `2860b4d` / `bf40181` / `b8aefa8`, all before the statistic each
one governs was computed. [registration](docs/preregistrations/three-variables-preregistration.md) §2
`python -m aqaba_chl.coastal.gate_d1` · `python -m aqaba_chl.coastal.gate_d2`

**The first variable in this project to clear its cheap kill-check on a *water-adjacent* target —
because the target is land.** Every previous failure was dark, low-contrast and glint-prone; land
is bright and high-contrast and the signal-to-noise is an order of magnitude better, exactly as
brief §D1 predicted. What §D1 did *not* predict is that passing D1 would not buy D2.

#### Gate D1 — PASS on both sensors

| | Landsat 30 m, 1984–2026 | Sentinel-2 20 m, 2015–2026 |
|---|---|---|
| annual composites | **43** | **12** |
| baseline water / coastal strip / control strip | 145.94 / 49.43 / 66.83 km² | 146.02 / **49.34** / 67.07 km² |
| **land → water converted** (dredged basins) | **0.473 km²** | 0.170 km² |
| **water → land converted** (reclamation) | **0.579 km²** | 0.360 km² |
| total converted | **1.051 km²** | 0.530 km² |
| flip-flop floor (median) | **0.134 km²** | 0.379 km² |
| **converted ÷ floor** | **7.9×** | 1.4× |
| coastal surface changed, final year | **23.3%** | 8.4% |
| inland control, same year | **2.9%** | 2.3% |
| **coastal excess over control** | **+0.204** | +0.061 |
| ~~inside the Reserve buffer~~ ⚠ that is the **`BOX`** — see §2.26 | ~~0.229 km²~~ | ~~0.181 km²~~ |
| **inside the gazetted Reserve (`CORRIDOR`)** | **0.036 km²** | **0.065 km²** |

⚠ **The two sensors disagree on metric 1 and the disagreement is the expected one.** Shoreline
conversion accumulates; the flip-flop floor does not. Over 43 years the signal clears its own noise
by 7.9×; over 12 years it reaches only 1.4× and **does not** clear the registered 2× bar. **The
long record is doing the work, and a Sentinel-2-only version of this product would have failed
metric 1.** Landsat's 42-year archive is not a bonus here, it is the reason the gate passes.

**Metric 2 rises monotonically from 1988 and never reverses** — 3.4% (1989) → 8.5% (2000) →
14.3% (2009) → 21.6% (2024) → 23.3% (2026) against an inland control that stays at 2–3% throughout.
A control that flat across four platform generations (TM → ETM+ → OLI) is the strongest available
evidence that the trend is development and not sensor succession.

#### Gate D2, Part 1 — a Layer 1 finding: **spatial controls do not exist on a coastline this short**

Registered §2.3c (`9570da6`). `python -m aqaba_chl.coastal.gate_d2`

Three specifications of Gate D2 failed before this was understood, and the reason was never the
basin, the sensor or the works. **A spatial null was geometrically unavailable from the start.**

A null box of radius *r* avoids a works site of radius *R<sub>i</sub>* only if its centre lies more
than *r + R<sub>i</sub>* away, so each site removes **2(r + R<sub>i</sub>)** of usable coastline and
a single disjoint draw requires:

```text
    L_coast  >  2·k·r + 2·Σ R_i
```

| | Landsat 30 m | Sentinel-2 20 m |
|---|---|---|
| eastern shoreline path length, **measured** | **29.21 km** | 32.82 km |
| required for **one** disjoint draw (*k* = 3, Σ*R* = 7.5 km, *r* = 3.0 km) | **33.00 km** | 33.00 km |
| shortfall | **−3.79 km** | −0.18 km |
| coast removed by the §2.3a centre rule | 33.4% | 48.7% |
| coast removed by the §2.3b overlap rule | 54.3–59.7% | 75.4–78.5% |
| **feasible?** | **NO** | **NO** |

> ### The transferable result
> **Spatial controls are unavailable for coastal change detection in a country whose coastline is
> not long relative to its developments.** The inequality above is a test any such state can apply
> to itself in a spreadsheet, before spending anything on imagery. Jordan (27 km), Bosnia-
> Herzegovina (~20 km), Slovenia (~47 km), Togo, Benin, DR Congo and Monaco are all in this class.
> **It is not a fact about Aqaba**, and it is the most portable thing Variable D produced.

#### Gate D2, Part 2 — before-after at the site: **2 of 3 detected on Landsat, Marsa Zayed on Sentinel-2**

The control becomes **the same pixels at an earlier time**, so contamination cannot arise: there is
no neighbouring stretch to borrow from and nothing to exclude. Each site's treatment change is
scored against **the maximum change its own footprint showed across any equal-length quiet-period
window pair** in the 42-year record.

| site | works | *L* | pre | post | placebo pairs | metric-1 treatment | its placebo max | **ratio** | verdict |
|---|---|---|---|---|---|---|---|---|---|
| **Aqaba New Port** | 2013–14 | 3 | 2010–12 | 2015–17 | 24 | 0.0098 | 0.0050 | **1.96×** | ✅ **DETECTED** |
| **Container Terminal** | 2011–13 | 3 | 2008–10 | 2014–16 | 22 | 0.0113 | 0.0049 | **2.32×** | ✅ **DETECTED** |
| Marsa Zayed *(Landsat)* | 2025– | 2 | 2023–24 | 2025–26 | 38 | 0.0075 | 0.0205 | 0.37× | ❌ not detected |
| **Marsa Zayed *(Sentinel-2, 20 m)*** | 2025– | 2 | 2023–24 | 2025–26 | 7 | **0.1579** | 0.0340 | **4.64×** | ✅ **DETECTED** |

**The two completed port projects are detected in Landsat against decades of their own quiet
history.** That is the claim §2.3b could not support and this design can: the change at those
footprints is larger than anything those same pixels did in any comparable window since 1984.

⚠ **Marsa Zayed splits by resolution, and the split is the finding.** Sentinel-2 at 20 m sees
**15.8%** of the site's shore-zone pixels change class; Landsat at 30 m sees **0.75%** and does not
clear its own placebo. A two-year-old marina excavation is at the edge of what a 30 m record can
resolve — **the 42-year archive earns Variable D's chronology, and the 20 m record is what catches
what is happening now.**

⚠ **Registered start-date sensitivity, and it matters.** Marsa Zayed's cornerstone was laid in
**2025**; Al Maabar describes implementation from 2024. On the registered 2025 date the Sentinel-2
detection is **4.64×**; on the 2024 alternative it falls to **1.26× on only 4 placebo pairs**. The
primary result stands, but the margin is not robust to a one-year error in the works date, and that
is stated rather than buried. *(Consistent with 2025 being the right date — the signal weakens when
a quiet year is moved into the "after" — but that is an observation, not evidence.)*

⚠ **Metric 2 (NDBI surface change) detects nothing anywhere** — every ratio is below 1. The
land/water metric carries the entire result. For port works that is physically sensible: dredging
and reclamation move the waterline, while the surrounding desert surface changes less than it
routinely does year to year.

#### Why moving this bar three times was legitimate

| move | the defect in the old bar | kind |
|---|---|---|
| §2.3 → §2.3a | "any converted pixel in the box" dated **Marsa Zayed, a 2025 project, to 1987** | **validity failure** |
| §2.3a → §2.3b | the null excluded by *centre*, so it **contained the treatment** in 60–81% of draws | **validity failure** |
| §2.3b → §2.3c | a disjoint null **cannot exist** on 29 km of coast — provable without opening a scene | **validity failure** |

**A bar that is demonstrably broken can be moved. A bar that merely gave a result we disliked
cannot.** Each move above names the specific defect that condemned it, and each defect is
demonstrable independently of the answer the bar produced — the same reasoning that justified
re-specifying Gate A's kill condition (`decisions.md` 2026-08-07). A future move that cannot name a
defect of that kind is not permitted.

#### What Variable D may and may not be claimed as

| | |
|---|---|
| ✅ | A **coast-wide development and disturbance chronology**, annual, 1984–2026, with change quantified inside and outside the Reserve |
| ✅ | 1.051 km² of shoreline conversion and a 23.3%-vs-2.9% surface-change contrast, both against measured floors |
| ✅ | **Per-project detection against the site's own history** for the two completed port projects (1.96×, 2.32×) and for Marsa Zayed at 20 m (4.64×) |
| ✅ | The **feasibility inequality** as a Layer 1 result for small-coastline states |
| ❌ | Per-project attribution **against a neighbouring stretch** — that test is unavailable here and the arithmetic says why |
| ❌ | Marsa Zayed from Landsat alone — 30 m does not resolve it yet |
| ❌ | "This surface is now built" — NDBI in a desert says *changed*, never *built* |

### 2.22 Variable C, Gate C3 — two confirmed dated spills exist, on opposite sides of the detection floor

`python -m aqaba_chl.sar.gate_c3 --no-pixels` · [registration](docs/preregistrations/three-variables-preregistration.md) §1.3

Registered §1.3 forbids validating the detector against a dark feature that merely looks like oil.
Both dates below came from **outside the imagery**.

| date | event | published size | vs the registered 0.1 km² minimum feature |
|---|---|---|---|
| **2016-08-23** | burst pipe at Aqaba port, **~200 t crude** | not published | plausibly above |
| **2022-08-14** | fuel-tank fault, cargo ship *Flower of Sea*, at the container terminal berth | **700 m² = 0.0007 km²** | **0.007× — 143× BELOW** |

Sources: Haaretz and Times of Israel (2016); ASEZA / Jordan Maritime Commission / Prince Hamzah
Centre, Jordan Times, The National, Egyptian Streets (2022).

**Sentinel-1 looked at both.** Five acquisitions fall within ±10 days of the 2016 event, including
one at **+2 days** (2016-08-25, ascending, relative orbit 87); one falls at −3 days of the 2022 one.

⚠⚠ **The most useful single number here is the one that says the sensor cannot help.** The 2022
spill closed dive centres and oiled reef at **700 m²** — seven Sentinel-1 pixels, two orders of
magnitude below the smallest feature the registered detector is allowed to call a feature. **That is
a statement about the size distribution of real spills on this coast, not about Sentinel-1.** No
resolution, threshold or processing choice recovers it; a 700 m² slick is not a radar target.

**Verdict: CASE STUDY, NOT VALIDATION.** Two events, one look each at useful lag, is not a detection
rate. Registered §1.5 stands: **no operational oil-spill alert may be claimed.**

#### 2.22a The detection gap — what *would* see a 700 m² spill, and roughly what it costs

`python -m aqaba_chl.sar.detection_gap`

A manager told the satellite cannot see it needs the next sentence. **700 m² is 26.5 m across.**
The criterion below is **Johnson's (1958)** — detection at ~2 line pairs, i.e. **4 pixels** across
the critical dimension — chosen because it is published and long predates this project, so it
cannot have been tuned to the answer.

| option | GSD | px across the spill | smallest it *could* detect | vs the 700 m² event | access |
|---|---|---|---|---|---|
| Landsat 8/9 OLI | 30 m | 0.88 | 14,400 m² | **20.6× too big** | free |
| Sentinel-1 IW GRDH | **20 m** (resolution, *not* the 10 m spacing) | 1.32 | 6,400 m² | **9.1× too big** | free |
| **Sentinel-2 MSI** | 10 m | **2.65** | **1,600 m²** | **2.3× too big** | free |
| PlanetScope | 3 m | 8.8 | 144 m² | ✅ detects | commercial |
| ICEYE / Capella spotlight | 0.5 m | 52.9 | 4 m² | ✅ identifies | commercial, tasked |
| Pléiades Neo / WorldView | 0.3 m | 88.2 | 1.4 m² | ✅ identifies | commercial, tasked |
| UAV at 100 m AGL | 0.05 m | 529 | 0.04 m² | ✅ identifies | own asset |

**VERDICT: not reachable from orbit for free.** Sentinel-2 is the closest and is still short —
2.65 pixels against Johnson's 4.

⚠ **The binding constraint is a different one for each sensor, and conflating them misleads.**

| | what actually stops it |
|---|---|
| **Sentinel-1** | the **false-positive floor**, not resolution. It resolves a 6,400 m² dark patch and cannot separate it from the look-alikes Gate C2 exists to count — hence the registered 0.1 km² minimum feature, which is 15× stricter than its resolution limit |
| **Sentinel-2** | **resolution**, then glint, then revisit |
| commercial / airborne | neither — **price and tasking latency** |

⚠ **And it would rarely be looking.** Chance of at least one usable look during a 3-day slick:
**Sentinel-1 68%** (day share 31.9%, mean gap 3.1 d) but it cannot resolve the spill at any revisit
rate; **Sentinel-2 14%** (4.8% of days usable after the 67.3% glint loss). *Even the sensor that
could almost resolve it is looking one day in seven.*

##### The procurement specification

Costs are labelled by confidence. `[listed]` = a public list price exists; `[quote]` = the vendor
prices per contract and publishes no rate card; `[regulatory]` = a rule, not a purchase.

| # | option | cost | what it buys |
|---|---|---|---|
| **1** | **Quay and headland cameras** | `[listed]` low thousands USD per station | **The 2022 spill was *at a berth*** — a fixed, known, small location. A camera on the quay sees a 700 m² sheen continuously, which no orbital asset does. **The best value on this list is not a satellite.** |
| 2 | UAV / drone response flight | `[listed]` ~3–16 k USD airframe + crew | 5 cm GSD → ~530 px across: identification, not just detection. ~1 km² per sortie. Right for **response and extent mapping**, wrong for continuous watch over 27 km |
| 3 | PlanetScope tasking | `[quote]` | 8.8 px — clears detection, below recognition. **Daily revisit is the real attraction**, since a 3-day slick and a 5-day orbit rarely meet |
| 4 | VHR optical / SAR spotlight | `[quote]` | Resolves it many times over. ⚠ **Tasking latency, not resolution, is the risk** — a slick cleaned up in days may be gone before the pass is scheduled |
| 5 | Vessel reporting + port-state control | `[regulatory]` ~zero marginal capex | MARPOL Annex I already obliges masters to report discharges. **The 2022 event was identified by the port, not by a sensor.** Enforcement is the cheapest detector there is and it is already mandated |

⚠ **No price is invented.** ICEYE's own API returns a tasking price only against a contract ID, so
options 3 and 4 are reported as *obtain a quotation* rather than as a figure this project cannot
source. Planning against a guessed number is the failure mode `NUMBERS.md` exists to prevent.

> **The one-paragraph version for a decision-maker.** The spills that actually happen in this gulf
> are two orders of magnitude below anything a free satellite can see, and they happen at berths.
> Buy cameras for the berths and a drone for response; use free satellite imagery for the *coastal
> change* record, where it demonstrably works (§2.21), and not for oil.

### 2.22b Variable C is CLOSED, and Gates C1/C2 are left unrun by decision

**The verdict does not depend on the two gates that were never run, and the record should not have
implied otherwise.** §3 listed the ERA5 wind download as a *blocker*, which reads as "Variable C is
unresolved pending data". It is not.

**What C3 settled, and why nothing downstream can move it.** The confirmed 2022 spill — the one
that closed dive centres and oiled reef — was **700 m², 143× below the registered detection floor
and 2.3× below what even Sentinel-2 could resolve** (§2.22a). Gate C1 measures the *wind window*,
i.e. how often Sentinel-1 could look. Gate C2 measures the *false-positive floor*, i.e. how often
it would cry wolf. **Neither is a statement about size.**

> **Even a perfect result on both leaves the verdict where it is.** A 100% wind window and a
> zero false-positive floor would mean Sentinel-1 could look at Aqaba every 3.1 days and never
> report a slick that was not there — and it would still be unable to see the spills that actually
> happen here, because they are two orders of magnitude too small. **Cadence and specificity cannot
> substitute for resolution.**

**What is therefore lost, stated precisely so nobody thinks it is nothing.** Registered §C5's
first deliverable — *"detection capability and its cadence, with the false-positive floor stated"* —
**cannot be claimed**, because the floor was never measured. That is a real gap in the Layer 1
record. What it would have bounded is Sentinel-1's capability against **large** spills, of the
2016-08-23 class (~200 t), which are the events this basin has had *twice in a decade* and which
the port already knows about within hours.

| | Variable C, final |
|---|---|
| ❌ | An operational oil-spill product for the Gulf of Aqaba — **the events that matter are 143× below the floor** |
| ❌ | "Detection capability with its false-positive floor stated" — §C5's first deliverable, **not claimable**, floor unmeasured |
| ✅ | The **detection gap** and its procurement answer (§2.22a) — which is what a manager actually needed |
| ✅ | Two confirmed dated events, with sources outside the imagery (§2.22) |
| 🔓 | Gates C1/C2 remain runnable at any time — two commands, `u` already on disk. **Completeness, not decision** |

⚠ **Why this is recorded rather than quietly dropped.** An unrun gate and a *deliberately* unrun
gate look identical in a repository six months later. This one was left because the answer it
produces cannot change the verdict — and that reasoning has to be written down, or the next person
reads a stalled download as an open question.

### 2.23 Variable E — the flood catalogue, and floods happen in the optical record's *good* season

Registered `069c863`, source amended to CHIRPS in `6da3f82`, both before any total was ranked.
`python -m aqaba_chl.flood.catalogue --events-only` · [registration](docs/preregistrations/three-variables-preregistration.md) §3

⚠⚠ **Not a product, and no outcome makes it one.** Rainfall forecasting for Aqaba is the Jordan
Meteorological Department's job. This closes a question the Gate B clarity null left open.

**The rainfall series.** CHIRPS v2.0 p05 (0.05°, ~5.5 km), catchment mean over Wadi Yutum,
**15,522 days, 1984-01-01 → 2026-06-30, all 43 years present**. Mean 0.258 mm/d; 1,881 days above
0.1 mm; **54 days above 10 mm**.

**The catalogue — top 20 by rank, declustered at 7 days:**

| | |
|---|---|
| range | **14.83 – 47.08 mm/day** catchment mean |
| **clearing the descriptive 10 mm bar** | **20 of 20** |
| span | 1984-12-26 → 2025-12-06 |
| in the Sentinel-2 era (2015+) | 6 of 20 |
| largest two | **2025-12-06 (47.08 mm)** and **1985-12-17 (47.05 mm)** |

**The base rate corroborates the published one, and that was not guaranteed.** §3.2 registered
n = 20 because Aqaba's flash floods are reported as roughly biennial. Twenty events over 42 years is
**one per 2.1 years** — and every one of them clears an independently registered 10 mm bar. A rank
criterion returns 20 events whether or not any is a flood; the mm column is what shows they are.

#### The finding that makes a null informative rather than ambiguous

| month | Dec | Jan | Mar | Feb | Nov | **Apr–Oct** |
|---|---|---|---|---|---|---|
| events | **11** | 3 | 3 | 2 | 1 | **0** |

**Every event in the catalogue falls between November and March.** Now put that beside the glint
result (`decisions.md` 2026-08-07): the optical record over this basin delivers **22.4 clear looks a
year in Oct–Mar and 1.9 in Apr–Sep**, with **zero in August across 9.6 years**.

⚠ **Floods here occur entirely inside the optical record's good season.** That closes the most
obvious escape route from a null: if no surface signature is found at these events, it cannot be
because the satellite was blind when they happened. **The hyperpycnal test is being run in the best
observing conditions this basin offers**, which is the strongest position from which to report
either outcome — and it is a coincidence of climate, not a design choice.

⚠ **The catalogue is not a flood climatology and may not be quoted as one.** A rank criterion
fixes n in advance; it says nothing about how many floods there were.

#### The optical-signature test — registered verdict PARTIAL, and two physical checks that overturn it

`python -m aqaba_chl.flood.catalogue` · **310 scenes scored** (Landsat 156, Sentinel-2 154), on
tiles measured to deliver both polygons.

| | events | control |
|---|---|---|
| dates with a scorable look | **16 of 20** | 15 of 20 |
| sensor-looks | 21 | 18 |
| **date hit rate** | **31.2%** | **6.7%** |

**Registered verdict: PARTIAL** — "a magnitude threshold may exist; read the per-event table."
So read it.

| the five signatures | lag | rainfall |
|---|---|---|
| 2019-02-06 (S2) | +9 d | 20.00 mm |
| 2015-12-29 (Landsat) | +4 d | 18.29 mm |
| **2016-12-24 (Landsat)** | **−5 d** | 15.68 mm |
| 1984-12-26 (Landsat) | +1 d | 15.33 mm |
| **2020-03-12 (S2)** | **−6 d** | 14.83 mm |

**Check 1 — a plume cannot precede its flood.** **Two of the five signatures appear *before* the
event they are attributed to**, at −5 and −6 days. Those are false positives by physics, not by
threshold.

**Check 2 — a plume should scale with the flood that made it.** It does the opposite:

| | |
|---|---|
| median rainfall of events **with** a signature | **15.68 mm** |
| median rainfall of events **without** one | **20.93 mm** |
| Mann-Whitney, signatures at *larger* events (§3.4's registered direction) | **p = 0.993** |

**Every one of the six largest events is blank** — including both 47 mm floods, the largest in the
42-year record. The signatures sit at the *bottom* of the catalogue. §3.4 registered "signature at
large events only" as the magnitude-threshold outcome; what the data show is not a weak version of
that, it is **its inverse**.

> ### The reading, stated as a reading and not as a registered verdict
>
> **The 31% is not flood signal.** Half its lags are physically impossible and its magnitude
> ordering is inverted. The most likely mechanism is the obvious one: event windows are, by
> construction, the days around heavy rain, and residual cloud edge and shadow in a storm-adjacent
> scene produce exactly what a p95 − median spatial excess is built to find.
>
> **So the hyperpycnal explanation is not contradicted.** No optical surface signature attaches to
> any of the six largest floods in 42 years, in the season when this basin is at its clearest.
>
> ⚠ **This is not the registered CONFIRMED outcome and must not be quoted as one.** §3.4's
> confirmation row required *no signature at any event*; five appeared, and they were argued away
> on physical grounds after the fact. The honest statement is: **the registered test returned
> PARTIAL, and the partial result does not survive two checks any reader would apply.**

⚠ **Registered power warning, unchanged.** 16 events with a look, 12 with a *post-event* look. This
can speak to a mechanism; it cannot support a predictive claim, and **§E3's prohibition on flood
forecasting stands regardless of outcome.**

### 2.24 The rebuild log — what these three variables needed that no previous one anticipated

Brief §7 asks for this, and `decisions.md` (2026-08-07) already recorded *why* the question is hard:
the "70% transfers / 30% rebuild" estimate was **wrong in kind**, because the two components that
decided the clarity outcome — sun-glint detection and 10 m nearshore masking — appeared on neither
list. Here is the same accounting done honestly for Variables C, D and E.

**Transferred unmodified, again.** Anomaly construction, the register-before-looking discipline,
year-blocking, the era-split habit, "count the product you are claiming", and the within-scene
spatial-excess estimator Gate B had to discover twice. Every one of these is variable-agnostic and
every one earned its place here.

**Rebuilt, and not predictable from any previous variable:**

| Component | Why nothing before it needed one |
|---|---|
| **Radar ingest and calibrated γ⁰ reading** | Three variables of optics; the first non-optical sensor in the project |
| **Speckle filtering, in linear power before the log** | Multiplicative noise. Optical noise is additive, so no previous module had to care whether a filter ran before or after a transform |
| **Spatial morphology** — connected components, minimum feature area, distance transforms, binary erosion | Everything before was per-pixel or basin-mean. Nothing had ever needed the *shape* of a region |
| **A land/water classifier and shoreline geometry** | Every previous variable masked land as a **nuisance**. Variable D measures it |
| **Multi-tile mosaicking onto a fixed analysis grid** | Chlorophyll came as gridded L3; thermal fitted one Landsat scene. The Jordanian coast straddles two MGRS tiles |
| **A processing-baseline correction** (§2.21's tenth trap) | MODIS L3 arrives harmonised; Sentinel-2 L2A does not |
| **A *spatial* null** — random box resampling along the coast | Every previous null in this project was temporal: year-blocked bootstrap, permutation, leave-one-year-out |
| **HTTP range reads of a remote 1.26 GB netCDF** | Previous ingests downloaded whole files or streamed granules |
| **A ground-truth table sourced from press and authority records** | Gate C3's dates cannot come from an instrument, because the instrument is the thing on trial |

**Added after the Gate D2 redesign and the C3 follow-through — three more, and one of them
contradicts the "diagnostic layer transfers" claim above:**

| Component | Why nothing before it needed one |
|---|---|
| **A feasibility test for a *control*** — does a valid null even exist, before any statistic (§2.21 Part 1) | Every previous gate assumed a control was available and argued about its construction. None had to ask whether the geometry permitted one at all |
| **A temporal placebo** — the same pixels across matched earlier window *pairs* | Previous nulls were year-blocked bootstraps, permutations, or random spatial boxes. A *within-site, across-time, matched-length window-pair* null is a fourth kind, and it is the only one immune to a short coastline |
| **A published detection criterion applied to sensor selection** (Johnson 1958) | No previous variable produced a **procurement** answer. Scoring a *question* against instruments, rather than a model against data, needed a criterion from outside the project so it could not be tuned |

⚠ **The correction to the pattern.** §2.24 said the diagnostic layer transfers and the retrieval
layer must be rebuilt. The first of the three above is a **diagnostic** component that did *not*
transfer, because no earlier variable ever needed it. The honest statement is narrower: **what
transfers is the diagnostic layer's *rules*; its *instruments* are still variable-specific.**
Year-blocking transferred; the null that year-blocking is applied to did not.

**The pattern, now visible three times.** What transfers is the **diagnostic layer's rules** — how
you decide whether a number means anything. What must be rebuilt is the **retrieval layer** and,
it turns out, the **specific null**, and neither cost is estimable from outside: nothing about
chlorophyll, temperature, light or clarity would have told anyone that a coastal-change gate needs
a connected-component labeller, a largest-water-body test, and a proof that a spatial control is
geometrically impossible.

---

### 2.25 Variable F — the bottom IS visible, and its year-to-year signal is indistinguishable from bare rock

The eighth and last variable. Scoped in `docs/briefs/benthic-change-brief.md`, registered in
`docs/preregistrations/benthic-preregistration.md` (committed alone, `4d1a3ae`, before any F2/F3/F4 number
existed). **F1 PASS · F2 PASS · F3 FAIL · F4 reported as the registered null.**

Run it: `python -m aqaba_chl.benthic.gate_f1` · `gate_f2 --sensitivity` · `gate_f3` · `gate_f4`

#### 2.25a The Reserve had to be built before any fraction of it could be quoted

Every earlier gate used `coastal.composites.RESERVE`, the box `(34.95, 29.38, 35.03, 29.48)`,
described as "the Aqaba Marine Reserve stretch". **That box is 84.9 km². The gazetted reserve is
2.8 km².** It was the right object for Gates B1/B2/D1, which report over a *stretch of coast* —
and it is the wrong denominator for a gate whose kill condition is a *fraction of the Reserve*.
Scoring "what share is visible" against it would have failed Gate F2 by arithmetic whatever the
imagery showed, which is precisely the defect that got Gate A's original bar withdrawn.

The real boundary is **12 vertices in Figure 3 of the Aqaba Marine Reserve Management Plan
2022–2026** (UNDP / ASEZA / Ministry of Environment; the figure is credited ASEZA 2020). Declared
8 December 2020, IUCN Category VI, 7 km of coast from the Passenger Terminal to the Royal Diving
Club, terrestrial boundary 50 m east of the Mean High-Water Mark and marine boundary 350 m west
of it.

⚠ **The plan calls them "UTM coordinates" and they are not UTM.** A UTM 36N northing here is
~3,264,000; these read ~255,000–261,000. They are **Jordan Transverse Mercator, EPSG:3066** —
identified by transformation, not assumed: EPSG:28191, EPSG:28193 and EPSG:2039 were each tested
and each put the reserve in a different country.

| Quantity | Route 1 | Route 2 | Published |
|---|---|---|---|
| Reserve area | gazetted polygon, shoelace in JTM **2.577 km²** | — | **2.8 km²** (92%) |
| Alongshore length | landward chain **7.596 km** | — | **7 km** |
| Marine area | constructed 350 m band from our own waterline **2.669 km²** (20 m) / **2.713 km²** (10 m) | 7.596 km × 350 m = **2.659 km²** | 7 km × 350 m = 2.45 km² |

**Route 1 against route 2 is 100.4%.** The 9% gap against the published 2.45 is entirely the
rounding of *its* input — the plan quotes a coastline of 7 km, we measure 7.596 off the plan's own
vertices.

The boundary was checked against our measured waterline **before anything was built on it**: on
the 2015–17 Sentinel-2 composite, **5 of 6 landward vertices fall on land and 5 of 6 seaward
vertices fall in water**. Both exceptions are named rather than waved away — the southern terminus
(vertices 11/12, 5 m apart) sits on the beach, and the landward vertex at (303791, 255807) reads
water because it falls inside the **Tala Bay marina basin**, one of the 239 detached inland water
bodies that produced the eleventh silent trap. `benthic.reserve.marine_band` measures distance
from the largest connected water component for exactly that reason.

⚠ Vertex 2's northing is illegible in the scan (`2614.6`). Across every reading consistent with
the digits the polygon spans **2.571–2.610 km², a 1.5% range**, and the marine band does not
depend on it at all.

#### 2.25b Gate F1 — Aqaba IS mapped, and Earth Engine was never needed

The brief specifies `ACA/reef_habitat/v2_0` on Earth Engine, which needs a Google Cloud project
and an interactive OAuth consent. **The Allen Coral Atlas also runs an anonymous GeoServer** at
`https://allencoralatlas.org/geoserver/ows` serving the same polygons over WFS. No account, no
token. Recorded so nobody logs this variable as blocked on a registration it does not require.

⚠ **The endpoint 403s the default `python-requests` User-Agent** — 403 with a 134-byte body, and
200 with 4,873 bytes for the identical request under `curl/8.7.1`. **A User-Agent filter and an
authentication wall are indistinguishable from the status code**, and reading it as the latter
would have closed a route that is wide open.

Over the Jordanian coast AOI, every area computed **two ways** — the Atlas's own `area_sqkm`
attribute against our rasterisation onto a 10 m UTM grid:

| | polygons | in box, km² | ACA attribute, km² | ratio |
|---|---|---|---|---|
| **Benthic** | **533** | **2.225** | 2.244 | 0.99 |
| Coral/Algae | 189 | 1.792 | 1.805 | 0.99 |
| Rock | 295 | 0.402 | 0.408 | 0.99 |
| Sand | 25 | 0.028 | 0.028 | 1.01 |
| Rubble | 22 | 0.002 | 0.002 | 0.89 |
| **Seagrass** | **2** | **0.0008** | 0.0007 | 1.19 |
| **Geomorphic** | **230** | **2.152** | 2.171 | 0.99 |
| Outer Reef Flat | 83 | 1.383 | 1.401 | 0.99 |
| Reef Slope | 59 | 0.639 | 0.638 | 1.00 |
| Reef Crest | 50 | 0.078 | 0.080 | 0.98 |

**Inside the gazetted marine band (2.713 km²): 0.538 km² mapped = 19.8%.** Four fifths of the
property is not in the global product — that is the gap, defined as a number.

⚠ **The Atlas's seagrass class over the entire Jordanian coast is 2 polygons totalling 800 m².**
UNESCO rated seagrasses *Fair*, the only ecosystem below Good in the property. This is a measured
confirmation of the brief's §2 point 3 — the Atlas carries seagrass only where it is part of a
coral reef, so standalone beds are under-represented — and it is the single most useful thing F1
found for ASEZA.

📄 **Written up separately as [docs/findings/seagrass-mapping-gap.md](docs/findings/seagrass-mapping-gap.md)**,
because it is a statement about what ASEZA currently has rather than about anything we built, and
it should not have to be excavated from a gate report to be read. It carries the class table, the
three independent reasons to read 800 m² as under-representation rather than absence, and four
recommendations — the first being *do not use the Atlas reef-habitat product as a seagrass
baseline*.

⚠ **The product carries no date and no version field.** `DescribeFeatureType` returns exactly
three elements: `class_name`, `geom`, `area_sqkm`. The epoch must be quoted from the Atlas's
documentation (Planet Dove mosaic, 5 m, global maps completed 2021-09-08, accuracy update late
2022, benthic to ~10 m and geomorphic to ~15 m). **Third instance of the silent-metadata trap**
after the Sentinel-2 baseline offset and the Landsat TIRS resampling.

⚠ **The endpoint serves benthic and geomorphic only** — no bathymetry, no seagrass layers. So the
brief's F4 bullet 3, the 2019–20 vs 2023–24 Atlas seagrass comparison, **cannot be run through the
free route**. A data-access limit, not a method limit, and registered as unavailable *before* it
was attempted.

#### 2.25c Depth in metres is not measurable here, and the search is recorded rather than asserted

**ICESat-2 ATL24** — refraction-corrected coastal bathymetry, the obvious free source in water
this clear. CMR reports **53 granules intersecting the Aqaba box**. Every one is a false positive
of the granule polygon: checked on **8 granules covering all 4 distinct ground tracks, the
smallest AND the largest of each** so the absence cannot be an artefact of picking cheap files,
every beam returns **zero photons of any class at our latitudes**, nearest retained photon
**133 km away**. ATL24 keeps only coastal photons and these tracks cross this latitude band over
desert.

⚠⚠ **Twelfth silent data trap, and it is the eighth one again in a different archive.** *A granule
that intersects your search box is not a granule with data in your box.* The 2026-08-07 entry said
this about a STAC bbox and a fill margin; here it is a CMR orbit polygon and **133 km**. Probe the
pixels, never the polygon.

GEBCO is deliberately **not** used: at 15 arc-sec one cell spans the entire 350 m cross-shore
width of the Reserve, so it would put a number on the page the grid cannot support. UHSLC has no
Eilat or Aqaba station. **F2 therefore reports its limit as an area and a cross-shore distance,
both measured, and never in metres.**

#### 2.25d Gate F2 — PASS. 29.7% of the Reserve has an optically detectable bottom

267 winter Sentinel-2 scenes (Oct–Mar, cloud < 20%, one tile 36RXT), 2015–2026. **102 glinted
(38.2%)**, 7 rejected for a clamped atmospheric correction, **158 used**. Deep-water reflectance
on the used scenes is blue 0.0257 / green 0.0176 / NIR 0.0129 — decreasing with wavelength, the
correct spectral shape for clear water and the opposite of glint's flat spectrum.

Registered criterion: `R_pixel − median(R_deep) > 3 × (1.4826 × MAD of R_deep)` in the same scene,
**one-sided** because a bottom can only add to the water-leaving signal, and a pixel counts as
visible only if it clears that in **≥ 50% of usable scenes over ≥ 5 scenes**.

| band | visible km² | % of the 2.713 km² marine band |
|---|---|---|
| **B02, primary** | **0.806** | **29.7%** |
| B03, registered cross-check | 0.837 | 30.8% |

**Registered kill condition was 25%. Measured 29.7% → PASS.**

The optical limit as a distance — visible share of gulf water by distance from the waterline:

| 0–50 m | 50–100 | 100–150 | 150–200 | 200–250 | 250–300 | 300–350 | 350–500 | 500–1000 |
|---|---|---|---|---|---|---|---|---|
| **82.5%** | 51.7% | 26.2% | 11.5% | 4.7% | 2.8% | 1.1% | **0.0%** | 0.0% |

⚠ **The property ends almost exactly where the sensor does.** The Reserve's seaward boundary is at
350 m and visibility reaches zero at 350 m. That coincidence is worth stating to ASEZA: a
satellite-visible product and the gazetted marine area cover nearly the same ground, and nothing
offshore of the boundary is recoverable optically anyway.

Two products over one piece of ground, inside the band:

| | km² |
|---|---|
| Allen Coral Atlas maps | 0.538 |
| we measure as optically visible | 0.806 |
| **both agree** | **0.477** |
| visible to us, unmapped by the Atlas | 0.328 |
| mapped by the Atlas, not visible to us | 0.061 |

**We see 89% of what the Atlas maps.** The two are not the same quantity — a 5 m classified
habitat map with a ~10 m depth cut against a 10 m detectability mask with none — and they agree
on the part where they should.

**`ki/kj` = 0.826, IQR 0.757–0.899**, below 1 on every scene, which is the physically correct sign
for blue attenuating less than green in oligotrophic water. ⚠ It was fitted on the **registered
fallback** region, not the Atlas `Sand` class, which yields only **50 pixels** here against a
registered minimum of 200. The fallback mixes substrates and biases `ki/kj`; declared, not quietly
substituted.

⚠ **One threshold on this gate was not pre-registered, and it is flagged on the page it appears
on.** Seven glint-free scenes returned deep-water blue of 0.0001–0.0040 against a median of
0.0256, one with a robust sigma of exactly zero — Sen2Cor clamping dark winter water to its floor.
Per scene that is fatal, because a collapsed sigma makes the whole gulf read as seafloor. The gate
is recomputed with the filter off and both answers printed: **164 scenes and 29.6% against 158 and
29.7%, PASS either way.** The registered "≥ 50% of scenes" rule had already absorbed it — 7 bad
scenes in 165 cannot carry a majority vote. **The majority-vote construction was doing more work
than it was registered to do.**

#### 2.25e Gate F3 — FAIL at 0.94×. The reef varies no more than bare rock

Eleven annual winter composites, 2016–2026, none below the registered 3-scene minimum, so **no GAP
years**. The statistic is the per-pixel year-to-year standard deviation of the depth-invariant
index, over pixels with ≥ 5 winter-years.

| | median | p25 | p75 | pixels |
|---|---|---|---|---|
| static reference — Atlas Sand/Rock, > 100 m from a Gate D1 conversion | **0.1548** | 0.1211 | 0.2114 | 613 |
| reef band — Atlas Coral/Algae inside the marine band | **0.1449** | 0.1149 | 0.1806 | 3,740 |

**Ratio 0.94× against a registered 2.0× bar → FAIL.** The signal is fractionally *smaller* than
the noise.

⚠ **The margin is 2.0, and it is registered rather than borrowed.** The brief points at Gate D1's
7.9×, but 7.9 was D1's *achieved* ratio; its *registered* bar was 2×, and 2× is the bar
Sentinel-2 then failed at 1.4×.

**A null indicts the implementation as well as the hypothesis, so the obvious confound was tested
before the verdict was recorded.** Noise falls steeply with distance from shore, and the static set
sits shoreward of the reef set (median 40 m against 51 m), which on its own would inflate the floor:

| bin | 0–25 m | 25–50 | 50–75 | 75–100 |
|---|---|---|---|---|
| floor | 0.2041 | 0.1578 | 0.1297 | 0.1320 |
| signal | 0.1626 | 0.1540 | 0.1462 | 0.1257 |
| **ratio** | **0.80** | **0.98** | **1.13** | **0.95** |

**Depth-matched, the ratio never approaches 2×. The null is not a depth confound**, and this table
is now part of the gate rather than a footnote — it is the same class of error Gate B4 made when
it compared a spatial sd against a validation RMSE.

**Second check, and it closes the obvious escape route: more data would not help.** Flip rate
against composite depth gives **Spearman −0.135, p = 0.711**. Thin composites do not flip more
than deep ones, so the floor is **not a sampling limit** — it lives in the scene-to-scene
radiometry and water column, not in the number of looks.

**Tide** is reported as **M2 phase, never height** — no free tide model covers these dates (UHSLC
has no local station; FES and TPXO need registration), and phase needs no model because it is
astronomy. Nine of eleven composites spread across the cycle (resultant length R < 0.5); 2016
(R = 0.509) and 2017 (R = 0.652) cluster and are flagged. This can show composites sample the
cycle comparably; it cannot say how much water was over the reef.

#### 2.25f Gate F4 — the registered null, and the change field is a noise map with structure

F3 failed, so **F4 does not run as a change product and no benthic change is claimed for the
Aqaba Marine Reserve, in any direction, over 2016–2026.** The change field is computed only to
show what it contains. **None of the three checks below was pre-registered**, and none of them
can promote a null to a result.

| check | result | reading |
|---|---|---|
| **Direction** | 1,579 px = 0.158 km² exceed 2σ; **46.9% up, 53.1% down** | a real change has a direction; a coin flip is what symmetric noise gives — the same tell that overturned the flood signature |
| **Spatial structure** | largest patch **67 px** against a reshuffled p95 of **14**; 523 patches against 1,018 | **CLUSTERED — and clustered is not real.** Residual glint, surf and atmospheric gradients all vary smoothly, so noise makes patches. The largest is 0.25% of the Reserve |
| **Where the patches are** | change rate vs **local noise** Spearman **+0.714**; vs distance **−0.086** | the patches sit where the measurement is worst |
| **Atlas agreement** | inside the mapped benthic extent **16.6%**, outside **24.0%**, ratio **0.69** | a real benthic signal concentrates where benthos is. This one avoids it |
| **Temporal ordering** | the only works overlapping the Reserve, Aqaba New Port, completed **June 2014** — two winters before the series starts | clean by construction; a change field that *did* cluster there would indict the method |

⚠ The spatial-structure check came back CLUSTERED, which is the exact shape of a post-hoc
reversal. It is answered by asking *where* rather than by being reported as a finding, and the
warning is printed beside the verdict rather than left in a docstring — the printed page is what
gets quoted.

**THE DELIVERABLE — the detection limit for a World Heritage property**

> Of the Aqaba Marine Reserve's 2.713 km² of gazetted marine area, **29.7% (0.806 km²) has an
> optically detectable bottom** in Sentinel-2. Over that area we can detect a benthic change of
> more than **11.2% of the visible area between consecutive winters — 0.090 km²/yr**.
> **Over eleven years, nothing exceeded it.**

⚠ **That is a statement about this instrument in this water, not about the reef.** It does not say
the Reserve is stable. It says a 10 m multispectral satellite cannot tell whether it is. The Atlas
maps this coast at 5 m from PlanetScope and is the better instrument for *extent*; field survey
remains the instrument for *condition*, and the UNDP/ASEZA seagrass assessment under the Global
Fund for Coral Reefs is exactly that instrument already operating.

#### 2.25g What Variable F needed that no previous variable anticipated — the rebuild log

**Transferred unmodified, again, and the list is now boringly stable.** Register-before-looking;
"a null indicts the implementation"; split before believing; two routes to every quantity; the
glint detector at deep-water NIR > 0.02; the Sentinel-2 baseline 04.00 correction; the 10 m water
mask and the largest-connected-component rule; windowed COG reads.

**Rebuilt, and not predictable from any previous variable:**

| Component | Why nothing before it needed one |
|---|---|
| **A gazetted boundary read out of a scanned figure in a management plan** | Every previous gate took its region from a box in `config.py`. None had a *legal* denominator, and none had to identify the CRS of a table that was mislabelled in its own source |
| **A national grid (EPSG:3066) and a transform check against three wrong candidates** | Everything before was WGS84 → UTM 36N. A country's own cadastral projection had never appeared |
| **A depth-invariant index** — Lyzenga log-ratio with a per-scene `ki/kj` fit | Every previous optical index was a fixed normalised difference. This one has a **fitted parameter**, which means it needs a training region, a minimum sample size, and a declared fallback |
| **A per-scene atmospheric-correction quality gate** | Four variables of L2A and L2 surface reflectance, and none had met a product that clamps to its floor and reports it as data |
| **A "was this granule's metadata lying?" probe at both size extremes** | The STAC-bbox lesson transferred; the *habit of checking the check* did not exist as code until ATL24 |
| **Circular statistics** — resultant length over tidal phase | Every previous spread statistic was on a linear axis. Phase wraps, and an ordinary standard deviation over it is meaningless |
| **A patch-size permutation null** | The project has temporal nulls, a spatial-box null and a temporal placebo. **A shuffle-within-mask null on the *morphology* of a change field is a fifth kind** |

⚠ **The correction to the pattern, and it is the sharpest instance yet.** §2.24 concluded that the
diagnostic layer's *rules* transfer while its *instruments* do not. Variable F is the cleanest
confirmation: every rule transferred and **not one instrument did** — the boundary, the index, the
quality gate, the metadata probe, the circular statistic and the morphology null are all new. The
retrieval layer's cost still cannot be estimated from outside, and after eight variables that
should now be treated as a property of the work rather than a failure of estimation.

---

### 2.26 CORRECTION — every Reserve-scoped claim re-derived against the gazetted polygon

Gate F1 produced a boundary the project had never had. Every claim that said *"the Reserve"* and
was computed before it existed was therefore computed against something else. This section
re-derives all of them.

**Three regions have been called "the Reserve" in this project.** They are now named, and
`NUMBERS.md` carries a `scope` column on every spatial figure.

| tag | region | area | use for |
|---|---|---|---|
| **`RESERVE`** | gazetted marine band | **2.713 km²** | seafloor questions |
| **`CORRIDOR`** | gazetted band + 50 m of land | **3.03 km²** | **shoreline** questions |
| **`BOX`** | `composites.RESERVE` stretch box | **84.9 km²** | scene censuses, strip statistics |

⚠ **Shoreline questions take the corridor, not the band.** A land/water conversion happens *at*
the waterline and straddles it, so a seaward-only band loses every reclamation the moment it
becomes land.

#### 2.26a Gate B1 — recounted, 249 → 233

The gate reported **3.017 km² of "Reserve water"**. The gazetted marine area is **2.713 km²**, so
the region being counted was *larger than the entire property*. At 100 m the arithmetic ceiling
over the gazetted area is ~271 cells before any land-fraction exclusion at all — **249 sat
implausibly close to a bound it should have been well below**, and that is the tell that should
have been noticed at the time.

| | superseded | corrected (`RESERVE`) |
|---|---|---|
| Reserve water area | 3.017 km² | **2.806 km²** |
| **pure-water 100 m cells** | **249** | **233** |
| pure "cells" on the delivered 30 m grid | 3,223 | 2,992 |
| overcount ratio, 30 m ÷ 100 m | 12.9× | **12.8×** |

**Three causes, largest first:**

1. **It buffered from any land, not from the gulf.** Sentinel-2 resolves 239 detached inland water
   bodies over this AOI; a marina basin within 350 m of land and inside the latitude band counted
   as Reserve water. **This is the eleventh silent trap reaching a second gate** — it was fixed in
   `coastal/composites.py` in August and Gate B1 was never revisited.
2. **The latitude band overran the southern boundary** by about 420 m of coast — 29.395 against a
   gazetted 29.3988.
3. **A latitude band is not an alongshore band.** This coast bears 10–15° off north.

⚠ **The 12.9× → 12.8× resampling ratio barely moved, and that is meaningful.** A grid-to-grid
overcount is a property of the two grids, not of the region counted over. **Two independent
errors sat in one table, and correcting the boundary left the trap's magnitude intact.**

⚠ **Two waterlines, 3.4% apart, both correct.** Gate B1 builds its shoreline from a *single*
Sentinel-2 SCL scene and measures the gazetted band at **2.806 km²**; `benthic.reserve` uses a
*three-year NDWI median* and gets **2.713 km²**. A single scene resolves the instantaneous
waterline, a median the persistent one. **2.713 km² is canonical for the Reserve's area**, but
B1's pixel budget is computed on its own mask end to end — quoting one gate's area beside another
gate's pixel count is exactly the mixing this correction exists to stop.

#### 2.26b Gate D1 — recounted, and the two metrics move in OPPOSITE directions

| | superseded (`BOX`) | corrected (`CORRIDOR`) | |
|---|---|---|---|
| conversion inside the Reserve, Landsat | 0.229 km² | **0.036 km²** | **6.4× overstated** |
| conversion inside the Reserve, Sentinel-2 | 0.181 km² | **0.065 km²** | 2.8× overstated |
| surface change 2026, inside the Reserve | 12.9% | **20.4%** | ⚠ **understated** |

⚠⚠ **This is the finding, not the arithmetic.** Metric 1 was **overstated** because the box adds
21.9 km² of coastline outside the property, and conversion is an *area* — more region, more area.
Metric 2 was **understated** because it is a *fraction*, and a large quiet region dilutes a small
intense one. **A blurred scope biases different statistics in different directions, so no single
correction factor exists and none can be inferred.** That is what makes an unstated scope worse
than a wrong one: a wrong number can be rescaled, a blurred one cannot.

⚠ The headline Gate D1 verdict is **unaffected**: 1.051 km² of conversion against a 0.134 km²
flip-flop floor (7.9×) is coast-wide, never Reserve-scoped.

**Geometry cross-check.** The gazetted corridor measures **3.030 km² on the Landsat 30 m grid and
3.031 km² on the Sentinel-2 20 m grid** — two sensors, two resolutions, one polygon, agreeing to
**0.03%**. Pure geometry must agree across sensors, so agreement is the test; this is the same
check that confirmed the gulf-only distance fix (49.34 vs 49.43 km²).

#### 2.26c Gate B2 — relabelled, and deliberately NOT recounted

B2 counts **scenes**, downloads no pixels, and contains no area-scoped quantity. A Landsat scene
is ~180 km across, so whether the target is 84.9 km², 2.713 km² or one pixel makes no difference
to how many scenes contain it — **the census is boundary-invariant by three orders of magnitude.**

**Every B2 number stands unchanged; only the label was wrong.** A recount would have been theatre,
and saying so is part of the correction: *Gate B1 was overcounting area, B2 was mislabelling
scope, and the two need opposite fixes.* Conflating "this claim is wrong" with "this claim is
imprecisely worded" would have cost a day and changed nothing.

#### 2.26d The general rule this bought

⚠⚠ **Thirteenth silent data trap: a declared CRS is metadata, and metadata lies.** The AMR
Management Plan's Figure 3 presents its boundary table as **"UTM coordinates"**. It is **Jordan
Transverse Mercator, EPSG:3066**. Read as UTM 36N the reserve lands ~3,000 km from Aqaba — which
at least fails loudly; the case to fear is two *plausible* projections differing by a few hundred
metres, which fails silently.

**The rule, in two parts, and the second is the one usually skipped:**

1. **Transform against candidates and check where they land.** EPSG:28191 put the reserve in
   northern Jordan, EPSG:28193 in Sudan, EPSG:2039 in the Saudi desert, EPSG:3066 on the Aqaba
   coast — matching the plan's own data sheet. Identified by transformation, never by label.
2. **Then check the geometry against an independent measurement.** 5 of 6 landward vertices fall
   on land and 5 of 6 seaward vertices in water on our own composite, with both exceptions
   physically named. **A CRS that transforms into the right country can still be the wrong CRS;
   only geometry against an independent measurement tests it.**

Same family as the tenth and eleventh traps: the file does not tell you, every value stays finite
and plausible, and the number you compute is entirely believable.

---

### 2.27 The skill score, defined — estimand, bootstrap, and the third shrinkage's protocol

Two definitional questions from an external review on 2026-08-08, plus four items left open on
2026-08-07. **Every answer below is regenerated, and the command is new:**

```bash
python -m aqaba_chl.skill_estimand      # every table in this section, ~10 s
pytest tests/test_skill_estimand.py     # 11 guards on the definitions themselves
```

⚠ **The finding that came before any of the answers: the §2.3 intervals had no source.** The
bootstrap CIs, the 21/24 year counts and the leads-1/3/5/7 table were produced by an uncommitted
ad-hoc run on 2026-08-06 and were **not reproducible from anything in this repository** —
`verification --report` prints no bootstrap. They are correct, and they reproduce below, but by
this file's own rule they were never eligible to be quoted. They are now.

⚠ **`data/processed/verification_log_full.parquet` on disk is PRE-shrinkage — do not score from
it.** Written 20:33 on 2026-08-06, thirty minutes before the shrinkage fix (`119489e`, 21:03). It
gives **+0.119** at lead 1 and exactly **0.000** at leads 4–7, which is the retired `cap = 3`
configuration. Regenerate from the zarr; nothing in the codebase reads this file.

#### 2.27a Which estimand — **B, the pooled ratio**, and it is now stated rather than implied

The two definitions are not the same number, because skill is a nonlinear ratio:

```text
A   mean over years of ( 1 - SSE_y / SSE_clim_y )      every year weighted equally
B   1 - ( Σ_y SSE_y ) / ( Σ_y SSE_clim_y )             variance-weighted; loud years dominate
```

**This project reports B.** `verification._skill` sums `sq_error` and `sq_error_clim` over the
group it is handed ([verification.py:372](aqaba_chl/verification.py#L372)) and `score_by_lead`
groups by lead alone, so all 24 years enter one ratio. Guarded by
`tests/test_skill_estimand.py::test_the_reported_estimand_is_the_pooled_ratio`.

| lead | **B pooled (reported)** | A mean-of-24 | B − A | worst year | best year | years > 0 | sign p |
|---|---|---|---|---|---|---|---|
| 1 | **+0.270** | +0.250 | +0.020 | −0.083 | +0.497 | 21/24 | 0.0003 |
| 2 | **+0.210** | +0.187 | +0.024 | −0.178 | +0.404 | 21/24 | 0.0003 |
| 3 | **+0.152** | +0.122 | +0.030 | −0.251 | +0.389 | 19/24 | 0.0066 |
| 4 | **+0.104** | +0.100 | +0.004 | −0.232 | +0.362 | 21/24 | 0.0003 |
| 5 | **+0.088** | +0.091 | −0.003 | −0.248 | +0.383 | 20/24 | 0.0015 |
| 6 | **+0.086** | +0.085 | +0.001 | −0.213 | +0.382 | 19/24 | 0.0066 |
| 7 | **+0.085** | +0.083 | +0.002 | −0.191 | +0.346 | 19/24 | 0.0066 |

*(Lead 0 is bit-identical to lead 1 — see 2.27d.)*

**They differ by 0.020–0.030 at leads 1–3 and by under 0.005 from lead 4 out.** The gap is small,
but its *sign* is consistent and worth knowing: **B > A means the high-variance years — the ones
with a large climatological error to beat — are where the forecast does relatively better.**

⚠ **So the headline is not the typical year's skill.** The typical year is A = **+0.250**, not
+0.270. Nothing needs restating, because the difference is inside the CI at every lead, but "+0.270"
should be read as *error reduction pooled over 24 years*, never as *what a given year looks like*.

#### 2.27b The bootstrap already resamples the right thing — checked, not assumed

The published [+0.175, +0.352] at lead 1 reproduces as **[+0.177, +0.350]** by resampling *years*
and recomputing the pooled ratio inside each draw. Resampling the 24 precomputed annual scores
gives **[+0.186, +0.311]** — 27% narrower, and the wrong interval for a pooled headline. The
published intervals do not make that mistake, so **nothing needed republishing for this reason**.
What did need publishing is the four leads that never had an interval.

| lead | skill (B) | **95% CI — pooled, resampled by year** | P(>0) | *(memo)* CI of estimand A |
|---|---|---|---|---|
| 1 | +0.270 | **[+0.177, +0.350]** | 1.000 | [+0.186, +0.311] |
| **2** | +0.210 | **[+0.116, +0.295]** ← new | 1.000 | [+0.121, +0.248] |
| 3 | +0.152 | **[+0.057, +0.238]** | 0.999 | [+0.058, +0.182] |
| **4** | +0.104 | **[+0.036, +0.158]** ← new | 0.999 | [+0.047, +0.150] |
| 5 | +0.088 | **[+0.028, +0.136]** | 0.997 | [+0.035, +0.145] |
| **6** | +0.086 | **[+0.031, +0.128]** ← new | 0.998 | [+0.034, +0.136] |
| 7 | +0.085 | **[+0.034, +0.126]** | 0.999 | [+0.034, +0.134] |

**No interval at any lead includes zero.** 5,000 draws, seed 20260808. Leads 0 and 1 are the same
2,713 rows drawn on two streams, so the distance between their intervals *is* the Monte-Carlo
error: **±0.002**, which is why three decimals is the honest precision.

#### 2.27c The shrinkage coefficient was fitted **per fold** — protocol (ii), no leakage to report

**β is refitted for every held-out year on the other 23.** The call sits inside `backfill`'s
`for yr in years` loop and *both* arguments exclude the scored year
([verification.py:256-258](aqaba_chl/verification.py#L256-L258)):

```python
_fit_by_gap(train_anom,                            # truth anomalies, other 23 years
            prim_anom[prim_anom.index.year != yr], # source anomalies, other 23 years
            range(1, max_gap + 1))
```

**There is therefore no leakage magnitude for this shrinkage** — the in-sample variant was never
run and no published lead number rests on one. That is the opposite of the persistence cap, and
the two must not be conflated:

```text
  the THREE shrinkages, and their three different protocols
  ─────────────────────────────────────────────────────────────────────────────────
  persistence cap        a DISCRETE choice over a registered set {1,2,3,4,5,7}
   §2.1                  nested LOYO      +0.084   ← real
                         tuned all years  +0.123   ← inflated
                         ─────────────────────────  0.039 measured selection bias
                         CAN leak, and did until it was nested

  OLCI β    §2.4         a SLOPE, refit per fold      0.266 – 0.324 across 9 folds
  gap β     §2.3 / here  a SLOPE, refit per fold      see the table below, 24 folds
                         cannot leak — nothing is chosen, only estimated
```

⚠ **β is indexed by GAP, not by lead — there is no per-lead coefficient in the codebase.** At lead
`L` the reading in hand is between `L` and 14 days old, and the slope for its *actual* age is
applied, so each lead consumes a mixture of gap-fits. Both cuts are reported.

**By gap — the parameter that exists.** Directly comparable to OLCI's 0.266–0.324 across 9 folds,
and tighter, on 23 training years per fold instead of 8:

| gap | 1 d | 2 d | 3 d | 5 d | 7 d | 10 d | 14 d |
|---|---|---|---|---|---|---|---|
| β, mean of 24 folds | 0.631 | 0.504 | 0.478 | 0.274 | 0.289 | 0.284 | 0.236 |
| **β, across-fold range** | **0.623–0.636** | **0.498–0.536** | **0.380–0.508** | **0.231–0.335** | **0.257–0.307** | **0.224–0.336** | **0.150–0.295** |
| fold sd | 0.004 | 0.007 | 0.023 | 0.017 | 0.009 | 0.020 | 0.023 |
| min matched pairs per fold | 708 | 1,161 | 553 | 849 | 1,421 | 610 | 1,082 |

⚠ *The §2.3 β row reproduces to **±0.004** at every gap, but which of two things it was cannot be
recovered — because they are the same to three decimals. Fitting β once on all 24 years gives
0.6311 / 0.5041 / 0.4796 / 0.2744 / 0.2896 / 0.2848 / 0.2361 against the fold means 0.6309 /
0.5039 / 0.4783 / 0.2743 / 0.2895 / 0.2843 / 0.2359 — **apart by under 0.002 everywhere.***

**That near-identity is the substantive point, not a caveat.** A *slope* estimated on 2,700
observations barely moves when one of 24 years is removed, which is why refitting it per fold costs
nothing and why there is no leakage to measure. The persistence cap behaved differently for a
structural reason: it is a **choice among candidates**, and a choice picks up the noise of whichever
candidate happened to win on the data it was scored against. **Slopes shrink toward the truth as n
grows; selections do not.** That is the general rule, and it is why the protocol has to be checked
per shrinkage rather than inferred from a sibling.

**By lead — the mixture each lead applies**, as a row-weighted mean within each fold, so the range
is genuinely across folds and not across gaps:

| lead | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| effective β | 0.469 | 0.406 | 0.323 | 0.279 | 0.282 | 0.288 | 0.291 |
| across-fold range | 0.441–0.498 | 0.386–0.435 | 0.274–0.348 | 0.239–0.300 | 0.235–0.308 | 0.236–0.306 | 0.243–0.307 |
| median gap in hand | 2 d | 3 d | 5 d | 5 d | 6 d | 7 d | 7 d |

⚠ **What makes this checkable rather than asserted.** An in-sample fit is invisible in any table of
skill scores — it produces output of identical shape. So the protocol is pinned by a test rather
than by this paragraph: `test_shrinkage_slope_is_refitted_for_every_held_out_year` fails if the
across-fold spread is ever zero, and `test_a_folds_training_set_excludes_the_year_that_fold_scores`
checks each fold's training count equals the record minus that year's own observations.

#### 2.27d The four items left open on 2026-08-07

**1 · Paired shrunk-minus-raw, differenced within year before resampling.** The unshrunk replay is
row-for-row paired with the shrunk one — same days, same chosen source, same gap, *asserted* by
`skill_estimand.pair`, which raises rather than silently comparing two different day pools. One
year-resample, both numerators recomputed on it; subtracting two independently-blocked CIs would
invent a covariance that is not there.

| lead | shrunk | copied forward | **delta** | **95% CI of the delta** | years shrunk won | sign p |
|---|---|---|---|---|---|---|
| 1 | +0.270 | +0.053 | **+0.217** | **[+0.076, +0.375]** | 22/24 | 3.6e−05 |
| 2 | +0.210 | −0.110 | **+0.320** | **[+0.136, +0.548]** | 22/24 | 3.6e−05 |
| 3 | +0.152 | −0.252 | **+0.404** | **[+0.158, +0.698]** | 20/24 | 1.5e−03 |
| 4 | +0.104 | −0.398 | **+0.502** | **[+0.252, +0.802]** | 22/24 | 3.6e−05 |
| 5 | +0.088 | −0.356 | **+0.444** | **[+0.232, +0.709]** | 22/24 | 3.6e−05 |
| 6 | +0.086 | −0.318 | **+0.404** | **[+0.202, +0.661]** | 19/24 | 6.6e−03 |
| 7 | +0.085 | −0.270 | **+0.355** | **[+0.182, +0.608]** | 19/24 | 6.6e−03 |

The delta **grows with lead** — +0.217 at lead 1 to +0.502 at lead 4 — which is the `2r−1` vs `r²`
identity showing up in data: copying loses more as `r` falls. Every CI excludes zero and every sign
test clears 0.01.

**2 · Sign test per lead** — reported twice above, and they answer different questions: *is this
year's skill positive* (19–21 of 24, p ≤ 0.0066, table 2.27a) and *did shrinking beat copying this
year* (19–22 of 24, p ≤ 0.0066, table above).

**3 · Intervals at leads 2, 4 and 6** — published in 2.27b, marked ← new.

**4 · Does the lead-1 pool exclude days the satellite also saw?** **Yes, on four independent
checks.** Every scored target date *is* a MODIS observation day — that is what makes it scorable —
so the question is whether the forecast was allowed to use it:

| check | result |
|---|---|
| lead-1 rows | 2,713 (2,687 persistence, 26 climatology) |
| persistence rows whose source is dated **on or after** the target day | **0** |
| persistence rows whose source is dated **after the issue date** | **0** |
| minimum gap between source and target | **1 day** (max 14) |
| **lead 0 scored bit-identically to lead 1** | **True** |

The last row is the sharp one. Lead 0 is the case where the target day's own reading *would* be in
hand if leave-today-out were leaking; it comes out identical to lead 1 on all 2,713 rows, so the
guard holds where it is hardest. Guarded by
`test_no_lead_one_forecast_rests_on_the_day_it_is_graded_against`.

⚠ **This concerns the MODIS-only configuration.** The §2.4 OLCI runs are the deliberate exception —
a *second* instrument may read the target date, because that is exactly what a coverage sensor
exists for, and those numbers are reported at lead 0 rather than lead 1
([verification.py:293](aqaba_chl/verification.py#L293)). Do not carry this audit across to §2.4.

---

### 2.28 The multi-source layer — Day 1 of the foundation brief, seven sources probed

`python -m aqaba_chl.sources.inventory --write` · full rows in
[docs/method/source-inventory.md](docs/method/source-inventory.md) · Gate 1 verdicts in
[docs/record/gate1-new-variables.md](docs/record/gate1-new-variables.md)

**What was built.** `aqaba_chl/sources/` — a probe per source that answers *one* question, cheaply:
does this cover our box, over what span, under what licence, and what is it allowed to support?
Seven ran: NOAA CRW, OBIS, GBIF, PSMSL, WOD, Global Fishing Watch, ERA5. **Six reachable, one
blocked, none errored.** Nothing was analysed — Day 2 is gated behind this by the brief, and this
section is the report that opens it.

**⚠ The layer is deliberately shallow, and that is the point.** Gate 1 has now killed or reshaped
three variables for the cost of a few HTTP calls. Two variables in this project cost days by
building first.

#### 2.28a The counts, and the two that were surprises

| Source | In-box (GOA_FULL) | The number that matters |
|---|---|---|
| NOAA CRW virtual station | 15,193 daily rows, 1985-01-01 → 2026-08-06 | **100.00% complete** — an unbroken 41.6-year daily record |
| OBIS | 57,117 records, 2,166 species | a real inventory; **no time axis** |
| GBIF | 222,136 records | **62.7% are birds** |
| PSMSL | 3 gauges, 264 monthly values | **0 Jordanian gauges**, longest record **10 yr** |
| World Ocean Database | 153 casts of 10,718 in the square | **0 CTD, 0 Argo** |
| ERA5 | 49 files | 2002–2018 **with 2014 missing** |
| Global Fishing Watch | — | HTTP 401 — **blocked, not empty** |

**Surprise one — WOD is empty of exactly what we wanted.** The brief hoped WOD would extend our
509-cast CTD record and rescue the thermal matchup count from n = 18. It holds **zero CTD casts**
in this gulf and **zero profiling floats** (the latter predicted by the brief, now measured), and
of the 153 casts it does hold only **60 are surface-trustworthy bottle casts, 1896–1990**. The
other 93 are XBT and MBT probe drops whose shallowest reading is their least reliable — so the
usable matchup pool is a fraction of the headline count. **Both of the brief's hopes for this
source are closed for one 30 MB download.**

**Surprise two — the box is not the ecosystem.** OBIS and GBIF were run as two routes to the same
quantity, expecting rough agreement. They disagree by **3.9×**, and the disagreement is a property
of the study box rather than of the sea: 63% of GBIF's records in a rectangle around this gulf are
**birds**, because the rectangle is mostly desert and its northern end is a world-class migration
bottleneck. **This is the spatial-clustering rule in a new costume** — *before believing a count
over a region, check what the region contains* — and it is the second time that rule has changed a
reading rather than merely confirming one.

#### 2.28b Variable I is dead twice over, and the second death is the instructive one

Gate 1 for sea level **FAILS on both halves, for unrelated reasons**:

```text
  the trend .......... no record long enough exists
                       3 gauges, all Israeli, 0 Jordanian (searched by COORDINATE, not by name)
                       1962-1971 (10 yr) │ 38-year hole │ 2010-2013 (4 yr) │ 2011-2019 (9 yr)
                       longest single record 10 yr against a 30 yr floor

  the tide-stage ..... WRONG PRODUCT, not thin coverage
  covariate          PSMSL publishes MONTHLY MEANS; the tidal signal is averaged out by
                       construction. No better gauge fixes this.
```

⚠ **The splice is forbidden and it is tempting.** Station 1022 is in PSMSL's metric list and *not*
its RLR list — no established datum continuity — so joining it to the 2010s gauges to manufacture
a 57-year series would yield a plausible trend that means nothing.

The covariate the benthic and coastal work actually wants still has a route: hourly water levels
(GESLA, UHSLC) or a barotropic tide model evaluated per acquisition. **That is a separate Gate 1
and it has not been run.**

#### 2.28c CRW is a second thermal route, but not the one it looks like

NOAA runs a **named "Gulf of Aqaba" virtual station**, and two facts read out of the file's own
header decide what it can support:

- its polygon centre is **34.625 E, 28.600 N** — mid-gulf, **~92 km south** of the Marine Reserve;
- its columns are **`SST_MIN` / `SST_MAX` / SST at the 90th-percentile hotspot**. There is **no
  mean SST column at all**.

⚠ **New standing rule, and it strengthens the two-routes rule rather than excusing it: when two
routes to "the same quantity" exist, check they are the same STATISTIC before differencing them.**
Differencing our Reserve mean against CRW's polygon `SST_MAX` returns a finite, plausible number
that is not a calibration bias. Every prior two-route check in this project happened to compare
like with like, which is why the rule was never needed until now.

And the resolution argument is now arithmetic rather than assertion: **one CRW cell is 26.8 km²,
9.6× the 2.8 km² published Reserve, and the Reserve spans 3 of them**
(`aqaba_chl.sources.crw.reserve_cell_census`, guarded by
`tests/test_sources.py::test_one_crw_cell_dwarfs_the_gazetted_reserve`).

#### 2.28d The sixteenth silent trap, and a new shape of API lie

⚠ **Sixteenth trap — one file, two date conventions.** The CRW virtual station writes header dates
`YYYY DD MM` and data rows `YYYY MM DD`. `1985 25 03` raises; `1985 08 04` in the same position
would not, and would be silently wrong. The parser keys on the **full column count**, which no
header line has.

⚠ **Two GBIF traps, both silent, neither predictable from any prior variable.** A geometry query
with `facet=` but no `facetMincount` returns an **empty facet list rather than an error** — a probe
that trusted it would report "no taxa" over 222k records. And GBIF reads a **clockwise** WKT ring
as *the globe minus the box*, answering with a count. Every prior spatial query in this project
used bbox tuples, which have no winding at all.

#### 2.28e What this changes about the dependency argument

The brief's framing was that the project should stop being downstream of any one data supplier.
After Day 1 that is measurable rather than aspirational: **six independent streams are reachable
with no credential beyond a free CDS token**, and the one blocked source is blocked on a
registration form rather than on a relationship.

⚠ **It also sharpened what we uniquely hold — stated correctly.** WOD's zero CTD casts and
PSMSL's absent Jordanian gauge are the reason our own 509-cast CTD record has no substitute. On
the thermal side the honest sentence is **"42 years available in archive, 13 processed at 100 m"**
— see §2.29d. Nobody else holds the archive at this resolution either, so the uniqueness claim
survives; the *tense* was wrong. **The in-situ sensor team remains the
only route to real-time and depth. Nothing found on Day 1 changes that, and nothing found on Day 1
makes us dependent on it.**

---

### 2.29 Five corrections — three of Day 1's failures used the wrong product, not a thin one

Day 1's report was re-examined. Three of its negative findings turned out to be artefacts of
**product choice or geometry choice**, not properties of the data; two stand. The corrections are
more valuable than the originals, because each one produced a rule.

| # | Day 1 said | Corrected | Why it was wrong |
|---|---|---|---|
| 1 | CRW cannot be cross-checked like-for-like | **it can, and it AGREES to 0.043 K** | measured the *virtual station*; NOAA also publishes a **grid** |
| 2 | 2,166 species, GBIF is 63% birds | **a bracket, 1,057–1,629** | a coarse water mask deletes reef fish |
| 3 | tide stage is unobtainable | **3,372 overpasses stamped** | a tide model needs no gauge |
| 4 | ERA5 2014 is missing | **a failed request; retried, downloading** | one year mid-span is diagnostic |
| 5 | — | **L8 runs +0.276 K warmer than L9** | the QC layer's first application |

#### 2.29a CRW — the wrong product, and the correction found a licence problem

The virtual station is a fixed-point convenience product centred **~92 km from the Reserve**,
publishing polygon min/max with no mean. Both facts stand. The *conclusion* did not: the gridded
5 km CoralTemp suite samples at the Reserve's own coordinates and gives **one daily value**.

⚠ **A second, larger estimand mismatch replaces the first.** CoralTemp is a **night-only**
analysis; our Landsat is a ~08:11 UTC daytime overpass, and the pier already showed a **+2.161 K**
time-of-day artefact. `qc.checks.two_routes` is handed both estimand labels and **refuses** the
absolute comparison. On anomalies against each product's own climatology:

```text
  Landsat − CoralTemp = −0.043 K   95% CI [−0.130, +0.044]   n = 283   r = 0.721   SPANS ZERO
```

**Two independent routes to Reserve sea temperature agree on departures.** First positive
cross-validation of the thermal record.

⚠⚠ **The licence is not uniform.** 1985–2002 is Met Office OSTIA — *academic research only, no
commercial application*, five-year limit, reproduction form. Post-2002 is open GHRSST/NOAA. Our
inventory row said "public domain", right for the recent record and **wrong for seventeen years**.

#### 2.29b Biodiversity — and the rule that generalises past this basin

Two routes, per the standing rule, and they disagree by a factor.

**Taxonomic:** OBIS's own `is_marine` flags say **99.5% of species (2,225 of 2,237) are already
marine.** The suspicion that the count was inflated by terrestrial records is **not supported**.

**Geometry:** clipping to a ~1.8 km ETOPO water polygon cuts OBIS to 1,351 species. ⚠ That clip is
wrong, and the decisive experiment — identical 39,930 records, two masks differing only in
resolution — says so:

```text
  ETOPO  ~1.8 km   32.6% in water     566 species
  S2       20 m    93.1% in water   1,057 species
  → 24,390 records (61.1%) are water at 20 m and land at 1.8 km; 491 species lost
  → what is deleted is Teleostei, 22,124 records: REEF FISH
```

⚠⚠ **A water mask must be finer than the coastal length-scale of the records it clips**, and a
"terrestrial fraction" measures the *mask* until it is. With a 20 m mask the terrestrial fraction
is **7.0%**, not 67%. **Variable J's output is a bracket, 1,057–1,629 over the north stretch; the coarse 566 must not be
quoted.** This applies to every narrow water body, and a single-mask clip cannot detect its own
error.

#### 2.29c Tide stage — satisfiable without any gauge

EOT20 (CC-BY, SEANOE, **no registration**; FES2014/FES2022/TPXO9 all need accounts) now stamps
**3,372 acquisitions** — Landsat 491, Sentinel-2 1,502, Sentinel-1 1,379 — range −0.48 to +0.55 m.

⚠⚠ **EOT20 is 13.9 km and has NO WET CELL AT THE RESERVE**: with `extrapolate=False`, pyTMD
returns a mask at **every timestep**. The reach to the nearest wet cell, 11.1 km, is licensed by
measurement — M2 amplitude spreads **0.78 cm** and phase **0.47° = 1.0 min** across the gulf head,
because the tide co-oscillates with the Red Sea. ⚠ That holds for M2/S2/N2/K1/K2 and not for the
minor constituents. **The sea-level TREND verdict is unchanged and still fails on coverage** — two
verdicts, two reasons.

#### 2.29d The QC layer, proved on our own data before anyone else's

`ioos_qc` for QARTOD plus six project checks (`aqaba_chl/qc/`). First application, per the
sequencing argument that the cross-sensor problem *is* a QC problem:

⚠ **L8 and L9 never image this site on the same day** — eight days out of phase by design, 68 of
76 L9 days exactly 8 d from the nearest L8. Same-day pairs do not exist, and naive ±8 d pairing
returns **+0.424 K, sd 0.989** — real sea-surface change, not a sensor bias. Comparing anomaly
*distributions* instead:

```text
  unblocked         +0.327 K  [+0.081, +0.572]
  month             +0.335 K  [+0.124, +0.556]
  path/row          +0.323 K  [+0.261, +0.384]
  month × path/row  +0.276 K  [+0.102, +0.449]   19/22 blocks positive   ← headline
```

**2.5× the 0.112 K noise floor**, and `checks.era_step` returns **the artefact signature** — a step
with no within-era slope in either era, the fluorometer's signature on our own record. ⚠ **DHW is
an accumulation, so 0.3 K integrates rather than averaging out.**

⚠⚠ **And the prerequisite is bigger than the brief assumed. The "42-year record" is an ARCHIVE
CENSUS, not a processed series** — on disk there is 2013–2026, L8/L9 only. L5/L7 and L7/L8 cannot
be tested until those scenes are processed. **That is ingest work, and it is what Variable G is
actually blocked on.**

#### 2.29e The matchup ladder — registered, run, and it found something else

Registered before running: report n/bias/RMSE/CI at ±0/±1/±2 d, keep ±0 unless degradation is
below 0.112 K, and if a wider window narrows the CI, **test it by resampling casts, not pairs**.

The ladder is **flat by construction** — every row in `thermal_matchups_qa.csv` is already
same-day, so the file cannot answer the question and widening belongs upstream in `gate_b34`,
where the matcher is a strict `merge(on="date")`. ⚠ **But at ±0 it found that the published n = 18
is 12 independent casts**, and the cast-clustered CI **[−0.957, +0.430]** is wider than the naive
**[−0.846, +0.462]**. Both span zero, so nothing reverses — the published interval is simply
optimistic by pseudo-replication, the `NMP_STATIONS` trap appearing in time rather than space.

---

### 2.30 The QC layer ships its product — and the first run found three faults in the layer itself

`python -m aqaba_chl.qc.report --write` → [docs/qc/](docs/qc/), one page per stream.

This is the foundation brief §6 deliverable, and until 2026-08-09 the module it names did not
exist while `qc/__init__.py` advertised its command twice. **Fifteen streams are registered; nine
have a series on this machine and six do not** — and the six each carry a page saying *which kind*
of absent they are, because "no token", "no time axis", "never ingested by decision" and
"genuinely zero" imply four different next actions.

| | streams |
|---|---|
| with a series, clean | 2 |
| with a series, carrying SUSPECT or FAIL values | **7** |
| ⬛ no series — and the page says which kind | **6** |

Each page carries four blocks and the flag table is only the first: what it is (role, licence
verdict, span), the QARTOD counts **plus the tests deliberately not configured, with reasons**, the
six project checks each either scored or marked NOT APPLICABLE with its reason, and the sentences
the stream does not support.

⚠ **A green page is not a good stream, and three of these prove it.** CRW's virtual station scores
well and sits 92 km from the Reserve. EOT20 scores well and is a *model*, which cannot drift.
Every value in the NMP fluorometer record is inside its gross range, and that record contains at
least two undisclosed discontinuities. Blocks 2 and 3 exist to catch exactly those.

#### 2.30a ⚠⚠ The layer had been "working" since it was written

Pointing it at data for the first time produced four defects, all in our own code, none visible
until there was a page printing counts onto a screen. This is the seventeenth through twentieth
silent failure this project has recorded, and the first set to be found *by* the QC layer *in* the
QC layer.

```text
  flat_line=(3, 5, 1e-6)  configured in OBSERVATIONS, ioos_qc wants SECONDS
      count = int(3 / 691181) = 0  ->  a one-value window  ->  range 0 < tolerance
      1,435 of 1,435 scenes FAIL, and the aggregate reads FAIL for the whole record
      converted correctly: 1,435 GOOD, 0 flagged

  rate_of_change=(0.05, 0.10) K/h  passed to ioos_qc as K/SECOND
      an effective threshold of 180 K/hour. It could not fire on any ocean anywhere,
      and the fail threshold was never forwarded at all

  SEA_LEVEL's 6000-8000 mm gross range applied to PSMSL *metric* files
      that band is a property of the RLR DATUM, not of the sea
      275 of 275 values FAIL — a whole source condemned by a unit-of-datum error

  era_step bootstrapping a difference of MEANS
      "no detectable step" across the 77x fluorometer discontinuity WE documented
```

**The last one is the one to keep.** Era 2009-2011 of the NMP surface fluorescence has a median of
0.32 and a standard deviation of **43.9** — a handful of values up to 482. A bootstrap on the
difference of means over that tail returns a CI three orders of magnitude wide, spans zero, and
reports the record as clean. `checks.era_step` now takes `statistic="mean"|"median"`, the report
runs **both at every boundary**, and a disagreement between them is itself printed as a finding: a
heavy tail that hides a step from the mean is a property of the record worth knowing about.

> *A null indicts the implementation as well as the hypothesis.* The standing rule turned out to
> apply to the instrument that enforces the standing rules.

All four are pinned by `tests/test_qc.py`.

#### 2.30b What the layer says about the streams, now that it runs

| Stream | Finding |
|---|---|
| Landsat thermal archive | 4.60% of scenes flagged; **two** instrument boundaries carry a step, not one — the single-pair check reported only TM→ETM+ and missed ETM+→TIRS, which is the **−0.85 K** one |
| Landsat − CoralTemp, two routes | **−0.070 K** [−0.152, +0.012], n = 313 — agrees, once **both** climatologies are fitted on the shared span |
| ⚠ …the same pair, baselines fitted separately | **+0.861 K** over 313 days — an 0.9 K "product disagreement" that is **entirely the fitting window** |
| CRW virtual station, `sst_at_90th_hs` | the reporting **pixel moves**, so a rate-of-change test on it flagged **1,417 of 15,193** values (9.3%) — that is the polygon's spatial spread read as temporal change |
| CRW, multi-variate | **REFUSED** — HotSpot is SST minus a climatology. Corroborating one against the other tests subtraction |
| ERA5 net solar | the shared flux config's 6 h flat-line run flagged **12,551 of 61,344** hourly values. That was **night** |
| WOD | **15 of 153** in-box casts fail the surface gross range — XBT/MBT probe drops, whose shallowest reading is their least reliable |
| NMP fluorescence | the documented break is recovered at **both** boundaries by the median-based test and at **neither** by the mean-based one |

⚠ **The 0.9 K row is the one worth carrying into any future two-routes check.** Fitting the
Landsat climatology on 1984–2026 and CoralTemp's on its cached 2013–2025 makes the two baselines
different objects; over a warming basin the recent Landsat scenes sit above a 42-year mean while
the CRW anomalies are centred on their own decade. The difference then measures **the gap between
the baselines**, not the gap between the products — and it looked exactly like a finding.

---

### 2.31 Five Tier-2 sources — and one inferred number replaced by a measured one

`python -m aqaba_chl.sources.inventory --write` — the inventory is now **14 rows**, 11 ok, 1 empty,
2 blocked, 0 errored.

#### 2.31a Argo — zero, measured against the archive that owns the answer

The foundation brief §3.7 predicted no floats in the gulf and said to *verify rather than assume*.
The project's evidence had been WOD's **PFL** cast count — a different product, of a different
vintage, assembled by a different programme. It agreed. **It was not evidence**, by this project's
own rule that a count estimated from a different product is not that count.

| | |
|---|---|
| profiles in the global GDAC index | **3,370,703** |
| **profiles inside GOA_FULL** | **0** |
| profiles in the wider Red Sea | **1,844**, from **19 floats** — the control that says the filter works |

⚠ **CORA itself is still unchecked** — it needs a Copernicus Marine account. It *ingests* Argo, so
it cannot contradict this count; its own row is unmeasured and is marked so.

#### 2.31b GLORYS, the Atlas, NMP and FAO

- **GLORYS** — the "1/12°, too coarse" verdict is now a printed measurement: **0.0833° = 8.1 km**,
  read out of the held file rather than off the catalogue page, giving **3.1 cells across a 25 km
  gulf** with both edge cells part land. What is held is a mixed-layer-depth extract for the
  basin comparison, not a surface field: **there is no GLORYS stream to quality-control.**
- **Allen Coral Atlas** — 763 polygons in the held tile, no time axis, licence **UNVERIFIED**.
  Seagrass is **2 polygons, 673 m²** in the tile. That remains *a finding about the Atlas*.
- **NMP / IUI Eilat** — 509 casts, 2004–2018, re-measured here rather than quoted: surface
  fluorescence medians **9.68 → 0.32 → 0.13** across the two documented breaks.
- **FAO FishStatJ** — **not ingested, by decision**, and the row records the decision. A national
  annual total has no position inside the box and no sub-annual time step, so there is no per-box
  count to report and no stream to quality-control. It is `🔒 blocked` for a completely different
  reason from GFW's missing token, and the shared mark must not be read as a shared next action.

---

### 2.32 Variables G and H — both registered, both run, both negative, and H is the interesting one

Gate 1 is now answered for **7 of 7** of the foundation brief's new variables. G and H were the
two the brief called "fully ours" and "highest value per hour". Both returned a negative with a
named mechanism, and in both cases the mechanism is more useful than a positive would have been.

#### 2.32a G — the definition fails before the data does

The prerequisite is done: under the land rule the instrument chain closes and ETM+ is corrected
**+0.811 K onto the TIRS scale**. Then Hobday itself is the obstacle.

> Duration is "≥ 5 **consecutive** days above the threshold". Onset rate, decline rate and
> cumulative intensity are all integrals over a daily axis. **Our record observes 7.34% of
> calendar days** — 1,133 of them across 42.3 years, median gap 8 days, longest gap 80.

It cannot state that an event lasted twelve days. It saw two of them. **Interpolating to daily
would manufacture the quantity being measured**, and the registration forbade that in advance.

So the variable splits, and the split is the product:

```text
  WHEN, and for how long        CRW CoralTemp daily 1985-     ours sees 7.3% of days
  WHERE, at reef scale          ours at 100 m                 one CRW cell is ~10x the Reserve
  ------------------------------------------------------------------------------------------
  neither product does both. The honest deliverable is the PAIR, and that is Tier 2 exactly.
```

**Hobday on the record that can carry it** — 104 events, 2,296 MHW days, longest **203 days** from
2020-08-24, most intense **3.70 K** on 2024-08-28, one **Extreme** event (2024-07-07 → 2024-10-02),
over 15,103 consecutive days on the **1985–2014** standard base.

**And the number that justifies §B5's warning**, from our own record's exceedance against CRW's
day-of-year 90th percentile:

| | scenes above the threshold |
|---|---|
| harmonised (ETM+ and TM warmed +0.811 K) | **423 of 1,119 = 37.8%** |
| uncorrected | **236 of 1,119 = 21.1%** |
| **difference** | **16.7 pp — this IS the cross-sensor correction** |

More than half the archive is TM and ETM+, so correcting those eras nearly doubles the exceedance
count. Anyone computing an MHW statistic across 2013 without it publishes a number wrong by that
margin that looks entirely reasonable. ⚠ The exceedance fraction is **not** a heatwave frequency —
Landsat's cloud-free mid-morning overpasses are not a random sample of days.

**And a caveat that turned into a measurement.** The DHW two-routes check reported a residual of
**−0.489 °C-weeks**, and the module said in its own output that the residual was probably the MMM
baseline — ours over the cached 2013+ span against CRW's 1985–1993 standard, which the cache could
not then reach. After the backfill it can. On CRW's own base the residual is **−0.049 °C-weeks**
[−0.052, −0.047] over n = 15,096 — **a tenfold collapse, exactly where the caveat pointed.** Our
DHW arithmetic agrees with CRW's to within 0.05 °C-weeks, and the earlier number was a baseline
difference wearing the shape of a disagreement.

⚠ **`marineHeatWaves` 0.28 does not run under NumPy 2** — two one-element-array index assignments
and `np.NaN`. Three textual fixes are applied at runtime in `heatwaves._detect()`, none touching
the algorithm, and a synthetic single-excursion series pins that they did not.

#### 2.32d The CRW backfill, and a 404 that looks exactly like a missing variable

Extending the cached grid from 13 years to the full **1985-04-01 → 2026-08-06** was what made the
30-year climatology base and CRW's own MMM base reachable. It also cost eight variable-years to a
trap worth recording:

> **CoralTemp starts 1985-04-01 and ends yesterday, so the first and last calendar years are
> partial — and ERDDAP answers a whole-year request that straddles either edge with a 404, not
> with the overlap.** A 42-year backfill loop therefore lost 1985 and 2026 for all four variables,
> and the failure is indistinguishable from a variable the server does not carry.

`crw.fetch_gridded_year` now clamps its window to the dataset's **own declared coverage**, read
from its metadata rather than typed into our source — a start date hard-coded here would be a
claim about somebody else's archive that nothing would ever recheck. All eight years recovered,
492 extra days per variable.

⚠ **The backfill also made the 2002 OSTIA → NESDIS blend seam testable for the first time**, and
it is the one that matters commercially, since everything before it is non-commercial Met Office
OSTIA. Both seams show a step of 0.3–0.4 K *with* a within-era slope, so both are SUSPECT rather
than artefact — consistent with a warming basin, and not established as a blend fault.

#### 2.32b H — a textbook-looking refugia map that the registration killed

`python -m aqaba_chl.thermal.refugia --write`, registered in full **before any scene was read over
the Reserve** — including §6, which named the confound in advance.

The pattern is everything a refugia map is supposed to be:

```text
  spatial sd of the mean anomaly ..... 0.620 K   95% CI [0.581, 0.659]   over 550 scenes
  vs the per-pixel noise floor ....... 0.112 / sqrt(550) = 0.0048 K  -> passes by 100x
  odd-year vs even-year map .......... r = 0.999 over 142 cells      -> reproduces
```

And then:

```text
  mean anomaly vs distance-from-land ... rho = -0.705, p = 1.2e-22, -0.578 K per 100 m
                                         COOL far from shore, WARM near it
```

**A 100 m TIRS footprint a hundred metres from a desert coast carries land radiance in its
point-spread function**, and Jordanian coastal land in summer is far hotter than the sea. This is
a gradient in *measurement quality*, not in the water — and the standing rule says to test exactly
that before believing a spatially clustered result.

⚠⚠ **This is the finding, and it is a finding about method.** A 0.620 K pattern reproducing at
r = 0.999 would survive every check this project runs **except** the one written down before the
run. Without the pre-registration, the honest reading and the publishable reading are
indistinguishable — and the publishable one is wrong.

⚠ **The registered 1 km land buffer could not be used here**: the Reserve is 350 m wide, so it
would delete the entire property. The census reports cell counts at four distances instead of
choosing one after seeing the map.

**What would make H answerable:** a thermal instrument whose footprint fits inside a 350 m band.
No free satellite has one. In-water temperature loggers do — a specific, honest thing to want from
a sensor team, and a much better argument than "we would like your data".

#### 2.32c A process finding: read failures are throttling, and they move the answer

The first H run used 6 workers and lost **102 of 664 scenes** to the Planetary Computer's signing
endpoint; re-run at 4 workers it lost **27**. The band area moved with it — 2.506 → 2.290 km² —
because the water mask is built from the scenes themselves, so a thinner scene set gives a noisier
mask (9 disconnected water bodies against 1). **The verdict is identical under both**, which is the
only reason the first run's numbers were ever safe to look at. This is the same lesson
`thermal.archive` recorded in a different place: *usable / rejected-on-criteria / never-read* are
three different outcomes and the third is not a property of the archive.

---

---

## §3 · Still blocked, and what it blocks

| Blocker | Blocks | Nature |
|---|---|---|
| ~~ERA5 10 m wind~~ | ~~Gate C1 → Gate C2~~ | ⚠ **NOT A BLOCKER, and listing it as one was misleading. Variable C's verdict does not depend on it** — see §2.22b. Left unrun by decision, not by obstacle. `u` for 2014–2026 is on disk, the requests were cancelled to release the CDS slot, and the resume path is two commands whenever someone wants the record completed |
| ERA5 **`v`** for 2014–2026 | Gates C1 / C2 — still **by decision**, not by obstacle | **Checked 2026-08-08 and NOT delivered.** `era5_s1wind_2014_2026_..._u_...nc` is on disk; the matching `v` is not, and wind *speed* needs both. ⚠ **A different request is currently live** — the 2004–2018 thermal wind pull, `status: running` — and CDS enforces **one concurrent request per user**, so opening a C1 request now would queue behind it and slow both. **Waiter left armed; not polled.** See §3a |
| ~~CHIRPS p05 download~~ | ~~Variable E~~ | ✅ **RESOLVED** — all 43 years cached, catalogue and optical test **run**: §2.23 |
| ~~`data/raw/nmp/` absent~~ | ~~Component B Step 1~~ | ✅ **RESOLVED 2026-08-06** — arrived in a teammate's working copy; 509 casts installed at `data/raw/Aqaba/nmp`. Test **run**, result null: §2.6 |
| CDS **licence not accepted** (credential itself works) | ERA5 pull → cumulative winter heat loss → the whole B1 physics chain | **One click, by a human, ~30 s** — see below |
| MERRA-2 GES DISC authorisation unverified | Dust deposition, the real nutrient input to this gulf | Unknown until tried |

### §3a · C1 / C2 — checked 2026-08-08, still not runnable, and left alone on purpose

**Checked once, not polled.** Per the CDS finding of 2026-08-08 — the service enforces **one
concurrent request per user**, and *"the only lever that shortens the wait is fewer and smaller
requests, never more of them."* Polling costs nothing but adds nothing; opening a competing
request actively slows the queue.

| | state on 2026-08-08 |
|---|---|
| `u` 2014–2026 (Variable C) | ✅ on disk, 1.3 MB |
| `v` 2014–2026 (Variable C) | ❌ **absent** — and wind *speed* needs both components |
| live CDS job | the **2004–2018 thermal** wind pull, `status: running` — a *different* request |
| per-year thermal wind on disk | `u` 11 years, `v` 10 years of 2004–2018 — **neither complete** |

**So C1/C2 remain unrun, and the reason is unchanged from 2026-08-08's entry: by decision, not by
obstacle.** Gate C3 already closed Variable C — the confirmed 2022 spill was **700 m², 143× below
the registered detection floor** — and C1 (wind window) and C2 (false-positive floor) are both
statements about *cadence and specificity*, neither of which is a statement about *size*. A
perfect result on both would still leave Sentinel-1 unable to see the spills this basin actually
has.

⚠ **What stays lost, stated precisely:** registered §C5's first deliverable — *"detection
capability and its cadence, with the false-positive floor stated"* — **cannot be claimed**,
because the floor was never measured. Everything else about Variable C stands.

**Resume path, whenever someone wants the record complete:** wait for the running job to finish,
then request `v` for 2014–2026 as a single per-variable call. Two commands, no new findings
expected.

### ERA5 — credential installed 2026-08-06, one manual step remains

`~/.cdsapirc` is written (outside the repo — it is a credential and must never be committed) and
`cdsapi>=0.7` is declared in `pyproject.toml [ingest]`. A live retrieve reaches the server and
authenticates, then stops at:

```text
403 Forbidden — required licences not accepted
https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels?tab=download#manage-licences
```

**A human must open that URL once and accept the licence**, per brief §9's "Free CDS account +
accept dataset licence". Nothing else is blocking ERA5. Re-probe with:

```bash
python -c "
import cdsapi; cdsapi.Client().retrieve('reanalysis-era5-single-levels',
 {'product_type':'reanalysis','variable':['surface_latent_heat_flux'],'year':'2020',
  'month':'01','day':'15','time':'12:00','area':[29.6,34.15,27.85,35.25],'format':'netcdf'},
 '/tmp/era5_probe.nc')"
```

⚠ **The pre-registration for Component B Step 1 is written and unrun** — sign registered
**POSITIVE**, n ≈ 14, and it is registered in advance that a null result at n = 14 means
*underpowered*, not *no relationship* (a true r = 0.6 is detected 63% of the time). Do not run it
and then decide what it meant.

---

## §4 · Run log

Append a dated block per experiment. Never rewrite an existing one — if a number is superseded,
add a new block and mark the old one.

### 2026-08-06 · MODIS backfill to mission start — `[in progress]`

`bash scripts/backfill_modis.sh 2002 2015` → one zarr per year under `data/interim/backfill/`,
chlorophyll only, ~5 min/year. Per-year outputs so a failed year costs a year, not a run
(findings-log §4 trap 9 cost an hour twice).

**Why chlorophyll only:** SST is not a predictor here (brief §3 closes SST → chl at three
independent scales) and its granules cannot be streamed, so including it means downloading ~12 MB
global files for 5,000 days to keep 143 pixels from each.

**Why it matters:** in-situ runs 2004–2018, gridded satellite currently starts 2016 → the overlap
is **2 years**. Backfilling turns that into ~14 and is the critical path for ever validating the
satellite against water.

Days with ≥1 valid pixel, as years land: 2002 → 61 (partial year, mission starts July), 2003 → 128,
2004 → 124, 2005 → 115, 2006 → 118.

**Independent validation of the backfilled years** — the pipeline was told nothing about the
seasonal cycle, so its reappearance in years never previously processed is a real check:

| | p5 | median | p95 | peak month | trough month |
|---|---|---|---|---|---|
| 2016–2025 (known good) | 0.092 | 0.191 | 0.327 | 3 | 8 |
| 2002–2007 (backfilled) | 0.105 | 0.184 | 0.319 | 4 | 8 |

Correlation of the two monthly-median cycles: **+0.956**. Distributions agree to ~0.01 mg m⁻³ at
every quantile. The one-month peak offset is within what 5.5 years of ~120 days each supports.

Merge is gated by `scripts/merge_backfill.py` (dry run by default, refuses to write while whole
years are missing — see [decisions.md](docs/record/decisions.md) for why that gate is deliberately
strict).

### 2026-08-06 · Verification log built and §2 numbers regenerated — `[complete]`

Everything in §1 and §2 above. Every prior claim in brief §2 either confirmed or corrected;
corrections are §2.1 (persistence cap), §2.2 (4–7 day kill), §1.6 (basis split) and §1.4 (the
climatology R² that turns out to be four numbers).

Code: `aqaba_chl/verification.py` (new), `aqaba_chl/nowcast.py` (cap 1 → 3, docstring numbers
replaced with regenerated ones), `tests/test_verification.py` (16 guards).

### 2026-08-06 · OLCI bias correction and dual-source nowcast — `[complete]`

§2.3 above. Code: `aqaba_chl/olci.py` (new), `aqaba_chl/verification.py` `backfill(secondary=…)`,
`aqaba_chl/nowcast.py` `nowcast(secondary=…)`, `tests/test_olci.py` (14 guards).

Wired through to the product surface — `nowcast()` now returns `basis="olci"` on days MODIS
missed and OLCI saw. Passing no `secondary` reproduces the previous behaviour exactly
(`test_nowcast_without_secondary_is_unchanged` asserts object equality, not approximate).

```python
from aqaba_chl.nowcast import basin_series, nowcast
from aqaba_chl.olci import olci_series, correct_to_modis

m = basin_series()
corrected, diag = correct_to_modis(m, olci_series())   # ~90 s, LOYO
print(nowcast(m, secondary=corrected))                 # basis: observation | olci | persistence | climatology
```

### 2026-08-06 · Things deliberately NOT done

- **SST was not pulled in the backfill.** Brief §3 closes SST → chlorophyll at three independent
  scales and §13 forbids a fourth variant. Including it would have meant downloading ~12 MB global
  granules for 5,000 days to keep 143 pixels from each, for a variable no model here may use.
- **The 4–7 day probabilistic layer was not built.** It was scored first, as brief §5 A2 requires,
  and it failed its own kill criterion (§2.2). Building it would have been work spent on a product
  we have measured to be worse than a seasonal average.
- **`cross_region`'s 0.125 was not chased to ground.** The hypothesis in §1.4 is testable with a
  full-gulf pull and is not on the critical path; the risk is only that a stale number gets
  quoted, and §1.4 now says which numbers may be quoted.

# Pre-registrations

A pre-registration is what makes every other number in this repository believable. It fixes the
hypothesis, the sign, the threshold, the power and the kill condition **before** the analysis
exists, so that a result cannot be manufactured by choosing a threshold in sight of the answer.
Each registration here was **committed alone, before the code that tests it was written** — the
commit hashes below are the evidence, and `git show --stat <hash>` is how you check it.

**There are eight**, not six: six in this folder and two in [`../scarcity/`](../scarcity/), which
were registered to the same standard on the same rules. The generated archive at
[`deliverables/preregistrations/preregistration_archive.md`](../../deliverables/preregistrations/preregistration_archive.md)
counts six because it indexes only this folder.

**Most of these hypotheses were killed.** That is the point. An archive in which everything held
would be evidence that the criteria were written loosely.

## The registrations

| Registration | Registered | Committed as | Outcome |
| --- | --- | --- | --- |
| [thermal-pixel-noise-preregistration.md](thermal-pixel-noise-preregistration.md) | 2026-08-07, before any patch variance was computed | `bcd5c32`, 19:03:37 +03, alone | ✅ **HELD — and it overturned this project's own earlier verdict.** Per-pixel spatial noise is **0.112 K** (`GULF` open-water patch), not the 1.386 K first used, against **1.283 K** of within-scene spatial structure → **11.5×**. ⚠ The registration calls that 1.283 K *within-Reserve*; it is a `BOX` figure measured over the 84.9 km² coastal stretch — thirty times the property — and is never a Reserve denominator ([`../../NUMBERS.md`](../../NUMBERS.md) §3). Reef-scale thermal mapping is supported after all |
| [kd-trend-preregistration.md](kd-trend-preregistration.md) | 2026-08-07, before any trend or slope was computed | `f0bdefb`, 19:55:18 +03, alone | ⛔ **NULL — and UNDERPOWERED.** Basin slope **+1.07e−05 m⁻¹/yr**, CI [−3.44e−04, +3.32e−04]; both CIs span zero. Measured interannual scatter came in ~5× the registered estimate, which §5 had warned in advance was optimistic |
| [three-variables-preregistration.md](three-variables-preregistration.md) | 2026-08-07, before any threshold-bearing statistic was computed | `069c863`, alone | Eight thresholds for **C** (oil/surface films), **D** (coastal construction) and **E** (floods). C ⛔ **killed**: the one confirmed dated modern spill was 700 m², **143× below** the Sentinel-1 detection floor. D — change is real (**1.051 km²** converted against a 0.134 km² flip-flop floor = **7.9×**) but its registered *spatial null was NOT FEASIBLE*: 29.21 km of eastern shoreline against the 33.00 km one disjoint draw needs. E 🟡 registered verdict **PARTIAL**, read as a negative — hit rate 31.2% against a 6.7% control, but 2 of 5 signatures appear *before* their event |
| [benthic-preregistration.md](benthic-preregistration.md) | 2026-08-08, before any index, noise floor or change field was computed | `4d1a3ae` — the registration and its scoping brief, no code | 🟡 **F2 PASS · F3 FAIL · F4 the registered null.** F2: **29.7%** (0.806 km²) of the gazetted 2.713 km² band has an optically detectable bottom, against a ≥25% bar. F3: reef-band variation ÷ noise floor **0.94×** against a registered 2.0× bar. Detection limit **0.090 km²/yr**; over eleven years nothing exceeded it |
| [marine-heatwave-preregistration.md](marine-heatwave-preregistration.md) | 2026-08-09, before any event was detected or exceedance counted | — | 🟡 **KILLED on our own record, then split.** All five Hobday (2016) knobs — percentile, base period, smoothing, minimum duration, gap-joining — were fixed in advance precisely because a search over them would have been invisible. Our Landsat record observes **7.34%** of days and Hobday's metrics are integrals over *consecutive* days. The variable survives only as a pair: NOAA's daily grid says when, we say where |
| [thermal-refugia-preregistration.md](thermal-refugia-preregistration.md) | 2026-08-09, before any scene was read over the Reserve | — | ⛔ **KILLED BY ITS OWN §6.** The map passed everything else: spatial sd **0.620 K** [0.581, 0.659] against a 0.0048 K floor, odd-year and even-year maps correlating at **r = 0.999** over 142 cells. Then the confound the registration required testing: mean anomaly against distance from land, **rho = −0.705, p = 1.2 × 10⁻²², −0.578 K per 100 m** |
| [../scarcity/winter-mixing-bloom-preregistration.md](../scarcity/winter-mixing-bloom-preregistration.md) | 2026-08-06, before any predictor or response was computed | — | ⛔ **NULL**, run unmodified on the 509-cast record: Spearman **+0.014** (p = 0.96), leave-one-year-out skill **−0.211**. That null is what relocated the search to nitrate |
| [../scarcity/mld-nitrate-preregistration.md](../scarcity/mld-nitrate-preregistration.md) | 2026-08-06, before the response variable was computed | `23d9dc1`, 23:43:57 +03, alone | ✅ **HELD.** Winter mixing depth → winter surface nitrate: Spearman **+0.882**, p = **1.4 × 10⁻⁵**, CI [+0.675, +0.960], LOYO skill **+0.610**, n = 15 winters, 2004–2018. Registered sign was positive; confirmed far above the required power |

Two held. Five returned a kill or a null under criteria written in advance. One was killed on our
own record and survives only as half of a pair.

## The rules this folder runs on

**A registered threshold is never changed after a number is seen.** The three-variables
registration states it for all of them: *"none may be changed after a number is seen — a changed
threshold is a new dated entry in this file, not an edit."* Outcomes are **appended** as an
OUTCOME section at the top of the file; the registered section below it stays exactly as it was
committed.

**A registration whose premise is later retired is marked SUPERSEDED, not rewritten.** The
kd-trend registration is the example: it was a check on a Secchi clearing trend that has since
been retired, so the archive marks it *killed — and now superseded* and leaves the document
standing. The general convention is the one in [`../../CONTRIBUTING.md`](../../CONTRIBUTING.md):
keep the superseded premise on the record instead of quietly rewriting it.

**What a registration buys, in one example.** From the refugia result: a 0.620 K pattern
reproducing at r = 0.999 would survive every other check this project runs. Only the line written
down before the run caught it. Without the registration, the honest reading and the publishable
reading are indistinguishable — and the publishable one is wrong.

**What a registration does not buy.** It does not protect against a confounded response variable.
A registered hypothesis in this project was confirmed at **p = 0.0026** and was an instrument
artefact — see [`../findings/nmp-fluorometer-discontinuity.md`](../findings/nmp-fluorometer-discontinuity.md).

---

Canonical values and the command that prints each one: [`../../NUMBERS.md`](../../NUMBERS.md).
Derivations: [`../../RESULTS.md`](../../RESULTS.md). Where a registration's outcome banner
disagrees with NUMBERS.md, NUMBERS.md wins — it is the one that names the command.

# Findings log — everything learned, and every time we changed our mind

> **Status:** current · **Written:** 2026-08-05 · **Covers:** the whole arc, from "build a phytoplankton forecast" to "sell basis-risk analytics"
> **Owns:** the record of what we found, how we found it, and why we changed direction.
> **Does not own:** the plan ([plans/aqaba-chl-forecast.md](../plans/aqaba-chl-forecast.md)), the source research ([ChatGPT](../research/ChatGPT-deep-research.md) · [Claude](../research/Claude-deep-research.md) · [follow-ups](../research/follow-up/)).

Read this when you need the *essence* rather than the artefacts. Every number here was measured or verified, not assumed. Where something is uncertain it says so.

---

## 1 · The arc — six times we changed our mind

The shifts matter more than any single result, because each one was forced by evidence rather than opinion.

| # | We believed | What changed it | We now believe |
| --- | --- | --- | --- |
| 1 | Two deep-research reports agreed on the plan | Cross-checking them found **three direct contradictions** — satellite viability, dust as a driver, and what to build | Independent reports are worth double, and disagreement is the signal |
| 2 | Chlorophyll forecasting was tractable | Round-two research returned **NO-GO**; then we measured it ourselves | Daily/weekly chlorophyll forecasting is impossible here |
| 3 | The product was a Gulf of Aqaba tool | Organizers asked us to globalise | 12 basins, one codebase, only the bounding box changes |
| 4 | We were pitching ocean science | It's a **blue-economy fintech** event | The negative results are the product: basis-risk analytics |
| 5 | Our latitude finding was solid | **Permutation testing killed our own headline** (Aqaba p 0.0035 → 0.115) | We claim a gradient tested once, not twelve basins |
| 6 | We understood the customer | A peer flagged the **sign problem** — live products trigger on *high* chlorophyll; we studied *low* | Reframe direction-neutrally; the tail is untested |

**The through-line:** every time we tested our own claim harder, the claim got smaller and the *method* got more valuable. That is the asset.

---

## 2 · What we established scientifically

### 2.1 The central result — the signal lives between years, not within them

| Measure | Value | n |
| --- | --- | --- |
| Between-year *r* (Apr–Jun, fixed window) | **−0.669**, p = 0.012 | 13 springs |
| Within-year *r* (year means removed) | **−0.088**, p = 0.096 | 361 days |
| Within-year out-of-sample skill | ~~−11.4%~~ **RETIRED — see below** | — |

> ⚠⚠ **RETIRED 2026-08-06 (P0). The −11.4% had no source and its sign was an estimator
> artefact.** `-11.4` appears in four markdown files and in **no script, no JSON, and no commit
> history** — it was never eligible to be quoted under this project's own rule. Re-computed from
> scratch, weekly, leave-one-year-out, 648 weeks over 15 years:
>
> | estimator | Aqaba skill | basins below zero |
> |---|---|---|
> | unshrunk (copy the anomaly across) | **−1.161** | **12 of 12** |
> | shrunk (slope fitted out-of-sample) | **−0.008** | **0 of 12** |
>
> A predictor with correlation *r* scores `2r − 1` if copied and `r²` if shrunk, so a large
> negative measures the estimator, not the ocean. **The correct sentence is "no useful weekly
> skill" (≈ 0.00), not "worse than nothing" (−11.4%).** The conclusion — a weekly SST→chlorophyll
> product is not supported — is unchanged and now rests on a number that a command prints:
> `python -m aqaba_chl.p0_weekly_rescore`. See [RESULTS.md §2.8](../../RESULTS.md).

Negative skill means a weekly forecast is *worse than quoting the seasonal average*. **What survives:** a seasonal outlook (*will this spring be weak?*) with months of lead time.

### 2.2 It generalises — 12 basins, four continents, identical code

- **No basin has a within-year correlation above 0.22.** Not one, including basins far more productive and better observed than Aqaba.
- **A day-of-year climatology explains 0.80–0.98 of SST variance but only −0.01 to 0.31 of chlorophyll** (Aqaba: 0.895 vs **0.125**).

⚠ **This corrected an inherited belief.** We had been repeating the research reports' claim that *"climatology dominates, so there's no headroom."* False. Climatology explains only ~12% of chlorophyll variance — **daily chlorophyll is not already-captured by the calendar, it is largely unpredictable.** Same NO-GO, better reason, and it's measured rather than cited.

### 2.3 Two findings that break products people are already building

**Degree Heating Weeks carries zero information about chlorophyll.** Not a weak correlation — a *structural* impossibility. DHW accumulates Jul–Oct, when chlorophyll is already at its annual floor. They are in seasonal antiphase by construction, so no lag from 0–60 days rescues it. Anyone building "heat kills plankton" into a dashboard or a contract is wrong.

**Surface chlorophyll is a biased proxy for column biomass.** 420 CTD casts, each normalised to its own maximum (immune to the instrument's known calibration drift):

| | Mixed → stratified change |
| --- | --- |
| Surface chlorophyll | **−62%** |
| 0–150 m column | **−41%** |
| **Gap** | **21 percentage points** |

The biomass sinks below what a satellite can see. ⚠ **Reframe this direction-neutrally** — we originally said *"half the summer collapse is optical,"* which is a decline story with no buyer. The useful statement: *vertical redistribution moves biomass in and out of the satellite's field of view*, which biases readings **both** ways.

### 2.4 Satellites have a hard latitude ceiling

Share of days with valid chlorophyll pixels:

| Basin | Coverage | Note |
| --- | --- | --- |
| Baltic Proper | 31.9% | best May 59%, worst Nov 0% |
| North Sea (Dogger) | 27.7% | |
| Great Barrier Reef | 23.4% | |
| Gulf of Aqaba | ~18% | ⚠ metric unreconciled — see §6 |
| Barents Sea | **6.5%** | dark for months |
| Southern Ocean | **2.6%** | **~9 usable days per year** |

Polar night is a **physical limit**, not a data-quality problem a better algorithm fixes. **Underwriting consequence: you cannot write a trigger on an index you cannot observe.** That map has commercial value on its own.

### 2.5 The latitude gradient — and how much of it survived

| Test | Result |
| --- | --- |
| Spearman(latitude, pooled *r*), **one test** | **+0.580, p = 0.048** |
| Sign sequence sorted by latitude | **9 negatives, then 3 positives, no interleaving** |
| P(that separation by chance) | **0.0091** |
| Mechanism | warm seas **nutrient-limited** (warm year → earlier stratification → starved); cold seas **light-limited** (warm year → longer growing season) |

**Confounds ruled out:**

| Objection | Test | Result |
| --- | --- | --- |
| Seasonal aliasing — high-latitude "annual mean" is really a growing-season mean | **Transplant:** force tropical basins onto Norway's 7-month calendar | **9 of 9 keep sign.** Aqaba −0.302 → −0.325; Egypt −0.475 → −0.717 |
| Sparse sampling manufactures positives | **Thinning:** cut every basin to Norway's exact sample size, 500 draws | Tropical basins stay negative in **92–100%** of draws |

**What did *not* survive:**

| Test | Result |
| --- | --- |
| Permutation (rebuild the month search inside 2,000 shuffles) | **Aqaba p 0.0035 → 0.115. Dead.** Only Peru and Egypt survive |
| Benjamini–Hochberg across 12 basins | **1 of 12** — about what screening twelve at p<0.05 manufactures by construction |
| Warmest-quarter-only control (strictest like-for-like) | +0.338, **p = 0.28** — underpowered (costs ¾ of data), not supportive |
| Bootstrap sign confidence | Ireland 90% · Scotland 80% · **Norway 60%** (CI −0.61 to +0.70) |

⚠ **The open crack.** The P = 0.0091 separation treats the twelve signs as *known*. The bootstrap says three aren't. Multiplying just the high-latitude three: **P(all three truly positive) ≈ 0.43.** The honest test is a **joint bootstrap of the sequence** — resample years in every basin, recompute all signs, sort by latitude, count how often perfect separation survives. **Not yet run. Expect it to come out materially weaker than 0.0091.**

### 2.6 Two results that show the method works

- **A hypothesis we proposed and the data refuted.** Tail ratio (p95÷median) was supposed to flag land-contaminated pixels in narrow basins. It doesn't — Peru (8.5) and California (8.0) exceed Aqaba (6.9) and are 4,000 m deep open ocean. A long tail means blooms, not contamination.
- **A falsification test that separated two mechanisms.** The Arabian Gulf is 92.8% shallower than 80 m, so a deep chlorophyll maximum is *physically impossible* there — yet its between-year signal (−0.886) is among the strongest measured. **So the temperature relationship does not depend on the depth mechanism.** The two findings are independent.

### 2.7 Aqaba background (context, not claims)

Warming **+0.272 °C/decade** (p = 6.3e-08, R² = 0.541), ~+1.05 °C since 1986 — 2–3× the global ocean rate. DHW: zero exceedances 1986–1997, near-annual since 2007, **2024 the worst on record (33.7)**. Mixed-layer depth 280–320 m in winter, under 20 m in summer (509 casts). **Permanently nitrogen-starved** — DIN:PO₄ never reaches Redfield 16:1 in any month (range 1.8–12.4). Satellite-vs-in-situ validation r = 0.545, p = 6.1e-05, n = 48 matchups.

---

## 3 · What our own pipeline produced

A decade of MODIS-Aqua over the northern Gulf, `data/processed/goa_gridded.zarr` (588 KB):

| | |
| --- | --- |
| Span | 2016-01-01 → 2025-12-31, 3,653 days, 13 × 11 grid |
| Chlorophyll days with data | **1,167 (31.9%)**, 48 of 143 pixels on those days |
| SST days with data | 2,175 (59.5%) |
| Days with **both** | **809** |
| Chlorophyll | p5 0.088 · median **0.191** · p95 0.322 mg m⁻³ |
| Usable days per year | 97–131, flat across the decade |

**Two independent confirmations the pipeline is correct:**
1. The measured range sits squarely inside the literature's 0.1–0.6 µg/L for this basin.
2. **The seasonal cycle fell out unprompted** — chlorophyll peaks month 3, troughs month 8; SST peaks month 8, troughs month 3. Perfectly anti-phased, matching the documented mixing/stratification mechanism. We told the pipeline none of that.

⚠ The research predicted **24–28 usable days/month** for MODIS; we measure **~9.7**. A **2.7× over-prediction** — and a globally relevant finding in its own right, since published estimates of satellite ocean-colour usability appear to over-promise badly for narrow basins.

---

## 4 · Engineering findings — every one cost real time

These are not incidental. Each is a trap any team doing satellite work will hit.

| # | Trap | Why it's vicious |
| --- | --- | --- |
| 1 | `str(granule)` is **not** the filename — earthaccess renders a summary block | Resolution filter matched nothing; symptom read as *"the archive has no data"* |
| 2 | CMR returns **every composite period mixed** — DAY, 8D, MO, MC, CU | A `.CU.` file spans **23 years in one granule**; concatenating it smears the record into one timestep *and still validates* |
| 3 | CMR **lists every granule twice from 2023 onward** | 5,239 granules for 3,653 days. Would have silently **double-weighted three years** of any climatology |
| 4 | `earthaccess.open()` **short-returns** under load | `zip()` truncated silently → **lost ~⅓ of a decade** with zero warnings, zero retries, zero errors |
| 5 | The SST host doesn't serve HTTP range requests | `Cannot seek streaming HTTP file` — 20/20 granules lost |
| 6 | Calling `open()` on a non-streamable product **hangs forever** | 120 sockets, 0% CPU, no timeout. Killed a run silently |
| 7 | macOS python.org ships **no CA bundle** | Every NASA fetch dies with `CERTIFICATE_VERIFY_FAILED`, surfacing 120 lines down as a misleading `FileNotFoundError` |
| 8 | Logger at INFO but **root handler at WARNING** | Records propagate up and get dropped — a multi-hour run went completely silent |
| 9 | Nothing written until the end | **Lost an hour twice.** Fixed with a checkpoint after chlorophyll, before SST |
| 10 | Product discovery, three surprises | Chlorophyll is under provider **`OB_CLOUD`**, not `OB_DAAC` · PACE chlorophyll is in **`PACE_OCI_L3M_BGC`**, there is no `_CHL` · **Sentinel-3 OLCI EFR (300 m) comes from NASA** — no separate Copernicus account needed |
| 11 | ~~**A headline computed from a record set nobody cached is unverifiable the moment the source grows**~~ ⚠⚠ **SUPERSEDED BY 12 — THIS DIAGNOSIS WAS WRONG.** The figures *were* re-derivable; the code was measuring a different population. Kept because being wrong in this direction — blaming the archive for a defect in our own function — is itself the lesson | `NUMBERS.md` §5b(ii) carried **40,003** records in the mask-resolution rows and **42,040** for the same box four rows above, and no filter on any record field closed the gap. The conclusion drawn was that the Aug-8 record set was never persisted. See 12 for what it actually was |
| 12 | **A rerun that silently changes its own population looks exactly like data that has rotted** — and the second explanation is far more flattering to the code, which is why it gets reached for first | `water.classify` returns three arrays and `mask_resolution_experiment` read two. The third, `inside_fine_footprint`, exists because the 20 m S2 composite covers lon 34.90–35.14 while the box reaches 34.60. ⚠ Out-of-footprint records **do not come back NaN — they come back wrong**: the selection uses `method="nearest"`, which clamps them to the nearest *edge* cell and returns its verdict, calling **62.9% of 2,110 records water on no evidence**. That moved the fine mask from 93.1% to 91.6% and its species count from **1,057 to 1,283**. Restricted to where both masks have an opinion, the published figures return — the coarse count **566 exactly**. Guarded by `tests/test_mask_resolution.py` and known-answer `K21` |

**The meta-lesson:** the dangerous failures were the *silent* ones. Bugs 3, 4 and 8 produced no error at all — the only symptom was a counter advancing more slowly than it should. **Always instrument the thing that would look normal if it broke.**
| 13 | **A test battery that cannot REPRESENT a class of artefact returns a confident null for every instance of it** — and the null is indistinguishable from a clean record | The NMP Secchi series climbs ~2.3 m inside its first era, **resets −1.97 m at the 2011 observer change**, then climbs ~1.7 m again. `checks.era_step` reported *no detectable step* on **both** `mean` and `median`, because it compares era AVERAGES and a sawtooth has **equal era means by construction** — 24.22 against 24.21, 0.01 m apart over fifteen years. ⚠ The retired `+0.25 m/yr` clearing trend rested on this null. Fixed by adding a second KIND of test, `checks.era_boundary`, which compares the fitted **end** of one era against the fitted **start** of the next: reset −1.965, CI [−3.086, −0.787]. Guarded by known-answer `K22`, whose fixture has era means equal by construction |

⚠⚠ **Traps 11 and 12 are one incident and the pair is worth more than either half.** 11 is the
diagnosis this project reached, wrote down, and acted on. 12 is what it turned out to be, found a
day later while executing the decision 11 justified.

**The failure mode is a preference, not an error.** Faced with a number that would not reproduce,
two explanations were available — *the archive moved under us* and *our function is measuring
something else* — and the first was reached for, written up with evidence, and used to justify
restating a headline. The evidence was real: no filter on any record **field** closed the gap. It
was the wrong axis. The filter was spatial, and the function had been ignoring the array that marks
it since the day it was written.

**The rule, and it is the project's own turned inward:** *a null indicts the implementation as well
as the hypothesis* — and so does an **irreproducibility**. Before concluding that a number cannot
be re-derived, prove the rerun is measuring the same population. ⚠ The tell was visible and was
read backwards: `classify` returns three arrays and the caller used two, which is a defect wearing
the costume of a data problem.

**What survives from 11:** caching the record set a headline was computed from is still right, and
is now done — but it would not have prevented this. The cache was never the problem.

---

## 5 · Methodological lessons

- **Month selection is a hidden multiple comparison.** Choosing "best of 12 months" per basin inflates every p-value. Visible in our own data: Aqaba **−0.669** (fixed Apr–Jun window) vs **−0.745** (month-selected).
- **A permutation test must rebuild the search inside the shuffle**, or it prices in nothing.
- **Test the hypothesis once, not once per basin.** Twelve basin tests → one latitude test. Fewer claims, better evidence, cleaner story.
- **Sign-based tests are robust** to noisy correlation estimates — but only if the signs themselves are certain. Ours aren't (Norway 60%).
- **Screening twelve things at p<0.05 manufactures ~one hit.** Always say what BH leaves.
- **The Peru hemisphere bug bit twice** (Northern months applied to a Southern basin, sampling Peru's winter). Needs a hemisphere-aware helper with a test, not vigilance.
- **Pre-register predictions before adding basins.** Twelve basins with signs predicted in advance beats nineteen tested opportunistically.

---

## 6 · Known gaps — say these before anyone finds them

- **No customer conversations.** A method and a measurement, not validated demand. We have never seen a real contract or an underwriter's basis-risk tolerance.
- **The gradient rests on three high-latitude basins, all North Atlantic.** Latitude is currently indistinguishable from that one ocean.
- **The joint bootstrap of the sign sequence has not been run.** Expect it to weaken P = 0.0091 materially.
- **The tail is untested.** Our (retired) −11.4% skill was on the *anomaly* — a regression on typical variation. Bloom insurance is a **classification problem on rare exceedances**, and extremes are sometimes more predictable than the mean. **Do not tell a bloom underwriter "weekly triggers don't work" — we haven't earned it for their tail.** Testable today in Gulf of Maine, Scotland, Baltic: *can you beat the base rate at predicting chl > p90 within 7 days?*
- **In-situ data exists only for Aqaba.** Every other basin is satellite-only.
- **Between-year tests rest on 9–13 annual means**, and a 16-month archive hole costs 2 of 13 Aqaba years.
- **The coverage metric is unreconciled** — Aqaba reads **65%** (usable-day basis), **~18%** (valid-pixel basis), **31.9%** (our MODIS L3 days). All defensible, all different. **Pick one before it goes in a contract.**
- **Two coverage values were lost in transfer** (Labrador, Bering).

---

## 7 · The business position

**The product is not a forecast. It is the instrument that says whether a forecast — or a contract — is possible in a given basin.**

Parametric insurance, sustainability-linked coupons and compliance thresholds all pay when a *measured index* crosses a line. They live or die on **basis risk**: the mismatch between index payout and actual loss, in two modes — **loss without payout** and **payout without loss**. It is the single most-cited constraint on parametric adoption and a major reason market share stays low. **We are pointing at the field's acknowledged sore spot**, which is a far easier conversation than teaching them a new problem.

### Every finding is a pricing input

| Finding | Failure mode exposed | Verdict |
| --- | --- | --- |
| Surface vs column, 21 pp gap | payout without loss **and** loss without payout | unsafe |
| DHW carries no chlorophyll information | structurally broken trigger | unsafe |
| No within-year signal, 12 basins | irreducible basis risk on weekly triggers | unsafe |
| Coverage 2.6–6.5% above 55° | contract cannot be settled at all | unsafe |
| Between-year signal | seasonal triggers viable — and we can say where | viable |
| Same code, one bounding box | onboarding is configuration, not a project | product |

### There are live counterparties

**Arbol** (sea-temperature cover for aquaculture yields) · **Ping An** (China, bespoke index on temperature, algal blooms, cyclones) · **Quintana Roo** (coral reef parametric — proof ecosystem policies get written). Reinsurance commentary already discusses chlorophyll-a bloom thresholds and dissolved-oxygen mortality thresholds as triggers.

⚠ **The sign problem.** Those products trigger on **HIGH** chlorophyll (blooms). We studied **LOW** chlorophyll (decline). Same variable, opposite tail, and the money is on the tail we didn't study. Reframe everything direction-neutrally, and close the tail gap (§6).

### Three routes to revenue

1. **Parametric marine insurance** — index design and basis-risk quantification.
2. **Sustainability-linked debt / blue bonds** — which ocean KPIs are verifiable. An unverifiable KPI is a greenwashing exposure, and that is a live regulatory concern.
3. **Compliance MRV** — e.g. the ~400 million m³/yr brine discharge the $6 bn Aqaba–Amman desalination project owes its lenders. Contracted revenue, not a hoped-for subscription.

### Track fit

**01 Marine & coastal monitoring** is primary; **04 AI for ocean science** is strong. ⚠ **None of the five tracks is financial** — so submit into Track 01 with the financial application as the business model *underneath* it, not as a separate pitch.

### The ask

**One introduction to somebody who prices or advises on marine risk** — a parametric underwriter, blue-bond structurer, or development-bank marine officer. One hour tells us whether this is a product or a paper, and no further analysis will. Ireland (aquaculture with insurable losses) and Australia (reef assets already parametrically insured) are worth more commercially than scientifically.

---

## 8 · What to do next, in order

1. **Joint bootstrap of the sign sequence.** Cheapest, highest-information, and it may undercut the headline. Better found by us.
2. **Tail predictability test.** Can you beat the base rate on chl > p90 within 7 days, in Gulf of Maine / Scotland / Baltic? Turns a warning into a sellable product — or closes the door honestly.
3. **Finish the polar set** with pre-registered predicted signs and an inclusion floor fixed *before* results. Gulf of Alaska (+57.0°) vs Scotland (+57.5°) vs Labrador (+57.0°) is the matched control that retires the Atlantic confound. Southern Ocean may not clear any honest floor — separate "is it the Atlantic?" (answerable) from "is it the hemisphere?" (maybe not).
4. **Reconcile the coverage metric.** One definition, applied to all basins.
5. **Hemisphere-aware month helper with a test**, so the Peru bug cannot recur.

---

## 9 · The sentence that holds it together

> We did not globalise a forecast. We globalised a **diagnostic** — and going global produced findings no single basin could have revealed. Our own headline died under our own test, which is why we trust what's left.

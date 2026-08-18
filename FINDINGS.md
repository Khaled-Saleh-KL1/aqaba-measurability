# FINDINGS — what this project established, what it refuted, and what it retracted

> **Status:** current · **Written:** 2026-08-17 · **Covers:** 180 commits, 2026-08-02 → 2026-08-10, five people, one basin
> **Owns:** the reader-facing summary of what was found, with a source beside every figure.
> **Does not own:** the derivations ([RESULTS.md](RESULTS.md)) · the canonical value of each figure and the command that prints it ([NUMBERS.md](NUMBERS.md)) · the chronological narrative of the six times the team changed its mind ([docs/record/findings-log.md](docs/record/findings-log.md)).

**This is not the findings log.** [docs/record/findings-log.md](docs/record/findings-log.md) is the diary — dated, in the order things happened. This file is the standing summary: what the project would defend today. RESULTS.md and NUMBERS.md are long reference documents — check a line count yourself with `wc -l RESULTS.md NUMBERS.md`. Neither is a first read. This is.

## The rule this repository runs on

> **The rule this file exists to enforce:** *a number is real only if a command prints it.* One
> headline in this project lived in four markdown files and no code. If a figure is not below with
> a command beside it, do not quote it.
>
> — [NUMBERS.md](NUMBERS.md), lines 7–9

Two riders, both added on 2026-08-08, both after their absence had already cost something.

**Every spatial figure carries a scope tag.** Three different regions had all been called "the Reserve": `RESERVE`, the gazetted marine band, **2.713 km²**; `CORRIDOR`, that band plus 50 m of land, **3.03 km²**, which is the right scope for a shoreline question because a conversion happens *at* the waterline; `BOX`, a coastal stretch box of **84.9 km²** — thirty times the property; `GULF`, the basin. **A figure without a scope tag is a bug.**

**Every skill figure states its estimand.** Every skill number below is estimand **B**, the pooled ratio `1 − ΣSSE / ΣSSE_clim` over all 24 years — not the mean of the 24 annual scores (estimand A). The two differ by 0.020–0.030 at leads 1–3. **A skill number without an estimand is a bug.**

---

## 1 · The one thing to read

### The product works

A 7-day chlorophyll forecast for the northern Gulf of Aqaba **beats the seasonal average at every lead from 1 to 7 days**: skill **+0.270** at lead 1 falling to **+0.085** at day 7, with year-blocked 95% intervals of **[+0.177, +0.350]** and **[+0.034, +0.126]** — neither touching zero — over 8,766 days and 24 leave-one-year-out (LOYO) folds. Print it yourself with `python -m aqaba_chl.skill_estimand --zarr data/processed/goa_gridded_full.zarr`; the full row, with the sign tests and the sample, is §2 below.

⚠ **The predictor is part of the claim, not only the horizon.** This product predicts chlorophyll from **chlorophyll** — the last observed anomaly, shrunk toward the day-of-year climatology — at 1 to 7 days. What returned no useful skill is chlorophyll from **SST**: weekly, shrunk the same way, that product scores **−0.008** at Aqaba (*RESULTS §2.8*), and daily it is |r| ≤ 0.09 at Aqaba with no basin above 0.22 (§3 below). So a daily-horizon kill does exist in this repository, and what it kills is SST as the predictor. Where [README.md](README.md) and [CONTRIBUTING.md](CONTRIBUTING.md) describe a chlorophyll forecast as a NO-GO, they mean the round-two research verdict on a **1–4 week** forecast. ⚠ The shipped estimator has never been scored past lead 7 — §2 stops at 7 days — so the −0.008 is a different predictor, not this product at a longer lead.

### Why that number is believable

Because of the test that killed four other findings in this repository — and the forecast passed it. **The clearest single result this project produced is a demonstration that a correlation and a usefulness score can point in opposite directions on the same data.**

Gate A3 — a gate being a pass/fail check this project runs before the next stage is built — tested satellite Kd(490), the underwater-light product, against in-situ Secchi depth (a white disk lowered into the water until it disappears, read off in metres), two ways: at a sparse clean pixel, and over a denser 3×3 box that mixes in land-adjacent pixels.

| sampling | n | correlation | **skill vs climatology** |
|---|---|---|---|
| clean pixel | 12 | −0.420 (**p = 0.17**) | **−1.43** |
| 3×3 box | 35 | −0.469 (**p = 0.004**) | **−2.98** |

**The correlation gets better and more significant. The skill gets worse.**

A correlation asks *"do these two move together?"* A skill score asks *"is this more useful than the seasonal average?"* Those are different questions and they can point opposite ways — here, moving from p = 0.17 to p = 0.004 came with the product becoming **twice as bad as saying nothing**.

Reported as a correlation, this looks like a finding. Reported as skill, it is a failure. **Only the second is what anyone would use the product for.** That is why this project's first standing rule is that every predictive claim is scored against day-of-year climatology — never against zero, and never as a raw correlation or R².

The same shape has now appeared four times in this repository: a plausible statistic that a proper baseline, a year-block, or an era split does not support — the four are listed in §3 and §4 below. The forecast at the top of this section is scored under exactly this rule, and survives it at every lead, in 19 of 24 years or better.

*Source: [RESULTS.md](RESULTS.md) §0; [NUMBERS.md](NUMBERS.md) §2 — `python -m aqaba_chl.light.gate_a3`. Forecast skill: NUMBERS §1, §1a.*

---

## 2 · Established

Every row below is present in [NUMBERS.md](NUMBERS.md) with a command that regenerates it.

### The shipped product — a 7-day chlorophyll forecast for the northern Gulf of Aqaba

| Claim | Numbers | Sample | Source |
|---|---|---|---|
| The forecast beats the seasonal average at every lead from 1 to 7 days, and no confidence interval touches zero. | Skill vs day-of-year climatology, estimand B: **+0.270 / +0.210 / +0.152 / +0.104 / +0.088 / +0.086 / +0.085**. Year-blocked 95% CI lead 1 **[+0.177, +0.350]**, lead 7 **[+0.034, +0.126]**. Positive in **21/24 down to 19/24** years; sign test **p ≤ 0.0066** at every lead | 2002-01-01 → 2025-12-31, 8,766 days, 24 leave-one-year-out folds; bootstrap 5,000 draws, seed 20260808 | NUMBERS §1, §1a — `python -m aqaba_chl.skill_estimand --zarr data/processed/goa_gridded_full.zarr` |
| The gain is *shrinkage*, not persistence. Copying a stale observation forward is not what works; shrinking it is. | Paired delta (shrunk − copied) **+0.217 → +0.355**; CI lead 1 **[+0.076, +0.375]**, lead 7 **[+0.182, +0.608]**; shrinking beats copying in **22/24 down to 19/24** years | same days, same source, same gap — pairing asserted in code | NUMBERS §1b |
| The satellite sees this water on about a third of days, and a third of the gaps are long. | **2,713 observed days = 31.0%** of 8,766; median gap **2 d**, mean 3.16 d; **30.7%** of gaps ≥ 4 d; longest **41 d** | MODIS-Aqua 4 km, GOA_NORTH box, MIN_PIXELS = 5 | NUMBERS §1; RESULTS §1.1 |
| A chlorophyll anomaly here is forgotten with an e-folding time — the lag at which autocorrelation decays to 1/e — of about five days. | **+0.755** at 1 d, **+0.301** at 7 d, **+0.241** at 14 d | 24-year record, observed pairs only | NUMBERS §1 |
| The baseline every skill score divides by. | Climatology R² **0.628** (log, leave-one-year-out — LOYO: each year scored by a climatology built without it) — *the* baseline; **0.111** raw, LOYO | 24 years | NUMBERS §1 |
| The uncertainty intervals are calibrated, not decorative. | **77.8%** of actuals inside a nominal 80% band; **94.3%** inside a nominal 95% band | lead 1 | NUMBERS §1 |
| On a calendar day the product almost always has something real to say. | Day census **31.9% observation / 64.8% persistence / 3.3% climatology-only** | 24-year store, persistence cap 14 d | NUMBERS §1 |

### Sea temperature

| Claim | Numbers | Sample | Source |
|---|---|---|---|
| Reef-scale thermal *mapping* from Landsat is supported — the resolvability floor is twelve times smaller than the accuracy figure first used for it. | Per-pixel spatial noise **0.112 K** (IQR 0.079–0.167, `GULF` open-water patch) against within-scene spatial structure of **1.283 K** measured over the 84.9 km² coastal stretch box (`BOX` — thirty times the property, so read it as *reef-scale*, never as a Reserve figure) → **11.5×** (`BOX` ÷ `GULF`), and that is a *lower bound* | 491 Landsat 8/9 scenes, median 3,668 clean 100 m cells each | NUMBERS §3 — `python -m aqaba_chl.thermal.pixel_noise` |
| Absolute accuracy against in-situ water is 1.4 K, and the bias is indistinguishable from zero. | RMSE **1.386 K**, CI [0.777, 1.882]; bias **−0.187 K**, CI [−0.863, +0.403] — spans zero | 18 pairs from 12 independent casts | NUMBERS §3, §5b(viii) |
| The archive is long, and thermal works in exactly the season optical fails. | **42 years available in archive, 13 processed at 100 m**; **1,452 usable scenes**, 1984-04-15 → 2026-07-24, across Landsat's three thermal instruments (TM 783, Landsat 4–5 · ETM+ 97, Landsat 7 · TIRS 572, Landsat 8–9); only **2012** has no usable scene; **Jun–Aug usable share 100%** against near-zero for optical | scene census, boundary-invariant | NUMBERS §3, §5b(vi) |
| Landsat sensors disagree with each other by more than the noise floor. Anyone crossing 2013 uncorrected is wrong by a visible margin. | ETM+ − TIRS **−0.811 K**, CI [−1.081, −0.556], 3/24 blocks positive — about **7×** the 0.112 K floor. It is **a 0.8 K step we can measure and must correct before crossing it**: measured, not explained. Landsat 8 − Landsat 9 **+0.276 K**, CI [+0.102, +0.449] | 491 processed scenes, block-paired | NUMBERS §5b(vii) — `python -m aqaba_chl.qc.cross_sensor` |
| Two independent routes to sea temperature **agree on anomalies**. The absolute comparison is refused by the code, because one is a night product and ours is a mid-morning overpass. | Landsat − CoralTemp anomalies **−0.043 K**, CI **[−0.130, +0.044]**, n = 283, r = 0.721 | `RESERVE` cell | NUMBERS §5b(i) — `python -m aqaba_chl.sources.crw` |
| Our Degree-Heating-Week arithmetic agrees with NOAA's, once compared on NOAA's own baseline. | **−0.049 °C-weeks**, CI [−0.052, −0.047], n = 15,096, on the 1985–1993 MMM base | 1985–2026 | NUMBERS §5d(i) |
| Marine heatwaves at Aqaba, on the only record that can carry the Hobday definition — the field standard: five or more *consecutive* days above a day-of-year 90th percentile — a daily 5 km product, which is basin-scale context and not our own measurement. | **104 events**, **2,296 MHW days**; longest **203 d** from 2020-08-24; most intense **3.70 K** on 2024-08-28; Moderate 65 · Strong 32 · Severe 6 · Extreme 1 | 15,103 consecutive days, base 1985–2014 | NUMBERS §5d(i) |

### Coast, seabed, water, and the rest

| Claim | Numbers | Sample | Source |
|---|---|---|---|
| The Aqaba coast has physically changed, and the change is eight times the measurement noise. | **1.051 km²** converted (0.579 reclaimed + 0.473 dredged) against a flip-flop noise floor of **0.134 km²** → **7.9×**. Inside the gazetted `CORRIDOR`: **0.036 km²** | 43 Landsat annual composites, 1984–2026, 30 m | NUMBERS §4b — `python -m aqaba_chl.coastal.gate_d1` |
| You can see the bottom of about 30% of the gazetted reserve from space, and only within ~300 m of shore. | Optically visible **0.806 km² = 29.7%** of the **2.713 km²** band, against a registered ≥25% PASS bar. Visible share at 0–50 / 100–150 / 300–350 / >350 m from shore: **82.5% / 26.2% / 1.1% / 0.0%** | 267 winter Sentinel-2 scenes, 158 used | NUMBERS §4e(iv) — `python -m aqaba_chl.benthic.gate_f2` |
| Four fifths of Jordan's gazetted marine reserve is unmapped by the reference global product, and that product's seagrass layer is essentially empty. | Allen Coral Atlas covers **0.538 km² = 19.8%** of the band. Its **seagrass layer over the entire Jordanian coast is 2 polygons totalling 800 m²** | held tile, both coasts | NUMBERS §4e(ii), §5b(ix) — [docs/findings/seagrass-mapping-gap.md](docs/findings/seagrass-mapping-gap.md) |
| Floods in this catchment are strictly a winter phenomenon, on a two-year clock. | **20 dated events**, 1984-12-26 → 2025-12-06, **14.83–47.08 mm/d**; one per **2.1 years**; **20 of 20 in Nov–Mar, 11 in December, zero Apr–Oct** | CHIRPS, 15,522 days, no gaps | NUMBERS §4d — `python -m aqaba_chl.flood.catalogue` |
| A bounded marine-species inventory for the northern gulf: **between 1,057 and 1,629 marine species over the north stretch** — a bracket, not a count. | Lower end geometric (20 m water mask), upper end taxonomic (OBIS `is_marine`, 1,629 of 1,641 = 99.3%); **both ends over the identical 39,930 records** | north stretch | NUMBERS §5b(ii) — `python -m aqaba_chl.sources.water --experiment` |
| Nobody has ever profiled this gulf — measured against the archives that own the answer, not assumed. | Argo: **0 profiles** of **3,370,703** in the global GDAC index, with a **Red Sea control of 1,844 profiles from 19 floats** proving the filter works. World Ocean Database: **0 CTD casts** in the gulf | whole record | NUMBERS §5b(iv), §5b(ix) |
| The project's own quality-control layer publishes that a clean flag table is not fitness. | **15 streams registered**; fitness **2 FIT · 8 NOT FIT · 5 UNKNOWN**; and **2 of the 15 score a CLEAN flag table and are still NOT FIT** | 2026-08-10 | NUMBERS §5c — [docs/qc/reliability_summary.md](docs/qc/reliability_summary.md) |
| A record of data that was finite, plausible and wrong. | **22 documented silent failures**; **19 of 22** reach live guarded repo code; **4 of the 22 were found inside this project's own QC layer** | 2026-08-10 | [deliverables/record/silent-failures.md](deliverables/record/silent-failures.md) — `python -m aqaba_chl.qc.record --write` |
| Against Jordan's nine stated monitoring priorities. | **3 delivered · 1 chronology · 5 closed with a measured mechanism** — two of the five closures physical rather than technical | for the 2027–2030 management plan of ASEZA, the Aqaba Special Economic Zone Authority | [deliverables/scorecard/nine_priorities.md](deliverables/scorecard/nine_priorities.md) |

---

## 3 · The negative results are the product

> *"The negative results are the product: basis-risk analytics."*
> — [docs/record/findings-log.md](docs/record/findings-log.md) §1, shift 4

> *"They are results, not gaps. Each names a measured reason a satellite cannot answer that question over this water, and the instrument that can."*
> — [deliverables/scorecard/nine_priorities.md](deliverables/scorecard/nine_priorities.md)

A parametric contract does not need a forecast. It needs a statement of **basis risk** — how far the index can drift from the loss it is meant to stand for. Every failure below is a pricing input, and every one of them is a measurement rather than an absence of effort.

| Hypothesis tested | The number that killed it | Source |
|---|---|---|
| **A weekly SST → chlorophyll forecast product.** | Aqaba shrunk weekly skill **−0.008** (648 weeks over 15 years, r = −0.053, p = 0.18) — the one empirical out-of-sample score. The 12-basin row beside it (**12 of 12** below zero copied, **0 of 12** shrunk) is *analytic*, `2r − 1` against `r²` on each basin's recorded within-year `r`, so it measures the estimator rather than twelve out-of-sample runs. ⚠ The verdict wording is fixed: **"no useful weekly skill"**, never "worse than nothing" | RESULTS §2.8 — `python -m aqaba_chl.p0_weekly_rescore` (`basins_analytic`) |
| **Daily / within-year SST → chlorophyll, anywhere.** | \|r\| ≤ 0.09 daily at Aqaba (−0.088, p = 0.096, n = 361); **no basin above 0.22**, including basins far more productive and better observed | findings-log §2.2; [docs/briefs/closing-brief.md](docs/briefs/closing-brief.md) §1 |
| **The project's own latitude-gradient headline.** | A permutation test with the month-search rebuilt inside 2,000 shuffles moved Aqaba from **p = 0.0035 to p = 0.115**. Benjamini–Hochberg across 12 basins leaves **1 of 12** — about what screening twelve things at p<0.05 manufactures | findings-log §2.5 |
| **Degree Heating Weeks → chlorophyll**, a trigger people are already building. | Zero information, and *structurally* so: DHW accumulates Jul–Oct, when chlorophyll is at its annual floor. They are in seasonal antiphase by construction, and **no lag from 0 to 60 days rescues it** | findings-log §2.3 |
| **A seasonal outlook: winter mixing depth → spring bloom.** Pre-registered, run unmodified. | Spearman **+0.014** (p = 0.96) and +0.179 (peak, p = 0.52); LOYO skill **−0.211** and −0.083 — worse than quoting the seasonal average. n = 15 winters. ⚠ Registered in advance that at n = 15 only \|r\| ≥ ~0.52 reaches p<0.05: a strong link is ruled out, a moderate one is not | RESULTS §2.6 |
| **That adding a second ocean-colour sensor improves forecast *accuracy*.** | The pooled gain does not survive year-blocking: **6 of 9 years**, sign test **p = 0.254**; bootstrapped delta **+0.054, CI [−0.077, +0.176]**. ⚠ **Do not quote +0.142 as an improvement.** OLCI delivers *coverage*, and that part holds | RESULTS §2.4 |
| **Satellite turbidity over the reef band.** | Sentinel-2 usable days **4.8%** after glint (15.2% raw); sun-glint — sunlight mirrored off the sea surface straight into the sensor — fraction **67.3%**; reef-band signal ÷ noise floor **1.16–1.60× — no signal**. And **August has zero clear scenes in 9.6 years** | NUMBERS §4 |
| **Year-to-year benthic change in the reserve from Sentinel-2.** | Reef-band variation ÷ noise floor = **0.94× against a registered 2.0× bar → FAIL**. Direction of the change field **46.9% up / 53.1% down — a coin flip**. More scenes would not help (Spearman −0.135, p = 0.711) | NUMBERS §4e(v)–(vi) |
| **Thermal refugia inside the reserve** — the sharpest negative in the repository. | The map passes everything: spatial sd **0.620 K** [0.581, 0.659] against a 0.0048 K noise floor, and odd-year against even-year maps correlate at **r = 0.999** over 142 cells. Then the confound named in §6 of the registration *before any scene was read*: mean anomaly against distance-from-land **rho = −0.705, p = 1.2 × 10⁻²², −0.578 K per 100 m**. A 100 m TIRS footprint a hundred metres from a hot desert shore carries land radiance in its point-spread function — the blur by which a pixel picks up its neighbours' signal. ⚠ **Verdict: confounded with land adjacency, not a refugia map** | RESULTS §2.32b; NUMBERS §5d(ii) |
| **Marine-heatwave metrics from our own Landsat archive.** Fails on the *definition*, not the data. | Hobday needs ≥5 **consecutive** days; our record observes **1,133 days of 42.3 years = 7.34%**, median gap 8 d. *"It cannot state that an event lasted twelve days. It saw two of them."* Interpolating to daily was rejected in the registration, before the run | RESULTS §2.32a |
| **A sea-level trend for Jordan.** | **No Jordanian gauge exists; the trend fails on coverage.** 0 gauges on the Jordanian coast, searched by coordinate rather than by name; 3 in the gulf, all Israeli; longest single record **10 yr** against a 30 yr floor; a **38-year gap** | NUMBERS §5b(iii) |
| **Free satellite bathymetry for the reserve.** | ICESat-2 ATL24: CMR reports **53 granules / 4 ground tracks**; bathymetry photons actually inside the area of interest: **0**, on the smallest *and* largest granule of every track. **Nearest retained photon: 133 km** | NUMBERS §4e(iii) |
| **A spatial null for the coastal-change test.** | The eastern shoreline is **29.21 km**; **33.00 km** is required for even one disjoint null draw → **3.79 km short → NOT FEASIBLE**. A null had been reported for this test before it was known to be unavailable; it is a before-after design now | NUMBERS §4b(i) |
| **Oil-spill detection from free SAR.** | Two confirmed dated spills exist; the only one with a published size, in 2022, was **700 m² = 26.5 m across = 143× below the Sentinel-1 detection floor**. Sentinel-2 at 10 m, the closest free option, still needs ≥ **1,600 m² — 2.3× too big** | NUMBERS §4c, §4c(i) |

**Two of the five closed monitoring priorities are physical, not technical.** Sinking brine and hyperpycnal flood sediment — denser than seawater, so it runs along the bottom — have no surface expression at all; no sensor improvement reaches them, ever ([deliverables/scorecard/nine_priorities.md](deliverables/scorecard/nine_priorities.md)).

---

## 4 · We retired our own numbers

[NUMBERS.md](NUMBERS.md) §6 is the formal retirement **table** — **fourteen figures this project has withdrawn from circulation**, each with one line on why. It is not the whole set: a retirement is also struck in place in the section that owns the figure, and two of the five below live only there. Of the five that carry the most instruction, three are §6 rows; the Secchi clearing trend is struck in **§2** and the species count in **§5b(ii)**. Each entry's closing parenthetical names where its retirement actually lives — follow that, not §6.

### 1 · The most-quoted number in the project had no source at all

**Retired: the −11.4% weekly skill figure.** It was the opening sentence of every version of the pitch.

**Why it was wrong, three separate ways.** The string appears in **four markdown files and in no Python file, no JSON output, and no commit in the history of any script** — never quotable under this project's own rule. Its attribution was wrong too: it was recorded as *"OOS skill −11.4% across 23 basins"*, and the 23-basin artefact `cross_region.json` contains **no skill field of any kind**, only correlations — **the 23-basin run never computed a skill score**. And its *sign* was an estimator artefact: copying an anomaly forward scores `2r − 1`, which is negative for any r < 0.5 whether or not information exists, while shrinking it by `r` scores `r²`, which never is.

**What replaced it: ≈ 0.00.** Re-scored with a shrunk estimator, Aqaba's weekly skill is **−0.008** — the one empirical out-of-sample score. The conclusion held; the sentence changed. Say **"no useful weekly skill"**, never "worse than nothing". *(NUMBERS §6; RESULTS §2.8)*

> ⚠ **And the companion "0 of 12 basins below zero" is arithmetic, not evidence.**
> `basins_analytic` computes `skill_shrunk_r2 = r ** 2` (`aqaba_chl/p0_weekly_rescore.py:162`),
> which cannot be negative for any `r` — so *no* basin could ever have fallen below zero, whatever
> the ocean did. It is the same lesson as the retraction above, one level up: `2r − 1` made twelve
> basins look catastrophic and `r²` makes them look fine, and **both numbers are properties of the
> estimator**. The row is kept because the contrast is the point; it is not twelve out-of-sample
> confirmations and must never be quoted as though it were.

### 2 · "45.6% blind"

The share of days the product could say nothing — correct only for the retired **1-day** persistence cap. On the 24-year store at cap 14 it is **3.3% climatology-only**. Under the 10-year, cap-3 configuration it is 24.1%. Neither figure is wrong; the one without its configuration is. *(NUMBERS §6; RESULTS §1.6)*

### 3 · "Thermal: anomaly detection, not mapping"

The verdict of Gates B3/B4, and it used the **wrong noise floor**. Validation RMSE against in-situ (1.386 K) carries atmospheric-correction residual, skin/bulk offset, time mismatch and geolocation error — all common-mode within a scene, and all cancelling between neighbouring pixels. The floor for *resolvability* is per-pixel spatial noise, **0.112 K**. **Mapping is supported**, at a structure-to-noise ratio of 11.5×. *(NUMBERS §6; RESULTS §2.17)*

### 4 · A water-clarity trend that never existed

⛔ **Retired 2026-08-10 and banned: the +0.25 m/yr Secchi clearing trend.** No command ever computed it, and the record contradicts it — the series is a **sawtooth** that climbs +2.3 m, resets **−1.97 m** at the 2011 observer change (95% CI **[−3.13, −0.78]**), climbs +1.7 m again, and ends with era means **24.22 m against 24.21 m — 0.01 m apart over fifteen years**. It had survived because the test guarding it compares era *averages*, and a test built that way is structurally unable to see a step the eras average out. Pooled fit: **+0.066 m/yr — no clearing is demonstrated**. Fixed by adding a *different kind* of test, not by tightening the old one. *(NUMBERS §2; findings-log §4 trap 13; the reset and its interval are printed by `python -m aqaba_chl.deliverables.secchi_discontinuity --write` into [deliverables/findings/secchi_discontinuity.md](deliverables/findings/secchi_discontinuity.md).)*

### 5 · A number that is banned even though it reproduces exactly

The coarse-mask species count reproduces to the digit — and it must never be quoted.

> *"It is not a stale number; it is the correct output of an inadequate mask, which is exactly why it must never be quoted."*

A 1.8 km water mask calls **61.1% of in-water records land**, costing **491 species** and deleting **Teleostei 22,124 — reef fish**. ⚠ Never write "566 species": the correct statement is **between 1,057 and 1,629 marine species over the north stretch, a bracket**, both ends measured over the identical 39,930 records. *(NUMBERS §5b(ii))*

### And a retraction that was itself retracted

A ledger of biodiversity numbers would not reproduce. The team diagnosed a data problem — the archive had grown, the input snapshot was never cached — wrote it up with evidence, and made a decision on that basis. Executing the decision found the truth: `water.classify` returns **three** arrays and the caller read **two**. The third exists because the fine composite covers a smaller longitude range than the study box, and `method="nearest"` does not return NaN for a point outside the footprint — **it clamps to the nearest edge cell and returns that cell's verdict**. Of 2,110 such records the clamp called **62.9% of them water on no evidence**, moving the species count from 1,057 to 1,283.

Restricted to where both masks have an opinion, every published figure returns exactly. The original retraction is kept on the record, struck through:

> *"because the shape of the mistake — preferring the explanation that indicts the data over the one that indicts the code — is worth more than a clean log."*

*(findings-log §4, traps 11–12; [docs/record/decisions.md](docs/record/decisions.md) 2026-08-10)*

---

## 5 · The six rules that make the above trustworthy

**M1 · Score every predictive claim against day-of-year climatology.** Never against zero, never as a raw correlation or R². Skill above 0 means better than quoting the seasonal average; skill at 0 means you have built a calendar; skill below 0 means worse than doing nothing. RESULTS.md line 91: *"Four findings in this project have died to an unchecked baseline. Assume any impressive number is climatology until a script proves otherwise."* Section 1 above is what this rule looks like when it bites.

**M2 · Block by year; split by year or era before believing any pooled statistic.** Cross-validation is blocked by year, never random. Three named leakage guards hold simultaneously, each enforced by a test so that removing one fails the suite rather than quietly inflating the table: `test_climatology_never_sees_the_year`, `test_target_day_is_never_visible`, `test_forecast_uses_no_observation_after_issue`. It is audited rather than assumed — **0 of 2,687 lead-1 persistence rows use a source dated on or after the target day**, and lead 0 scores bit-identically to lead 1, which is where a leak would show. This rule is what killed the OLCI skill gain and the latitude headline.

**M3 · Pre-register the hypothesis, the sign, the power and the kill criterion — then run it unmodified.** Any search over lags, thresholds or hyperparameters is registered in advance and priced into a permutation test that **rebuilds the search inside the shuffle**. Registrations are committed *alone*, before the analysis exists: `23d9dc1`, `bcd5c32`, `4d1a3ae`, `069c863`, `f0bdefb`, with eight registrations in the tree. The thermal-refugia result is the proof of value — a 0.620 K pattern reproducing at r = 0.999 would have survived every check this project runs **except** the one written down before the run. Without the pre-registration the honest reading and the publishable reading are indistinguishable, and the publishable one is wrong. The corresponding refusal is on the record too: *"Rejected: 'fix' H by picking a distance threshold that removes the gradient."*

**M4 · A null indicts the implementation as well as the hypothesis.** Before recording a kill, verify the estimator is not discarding information. Turned inward, the same rule reads: *and so does an irreproducibility* — before concluding a number cannot be re-derived, prove the rerun is measuring the same population. Extended once more: an implementation that cannot *represent* a class of artefact returns a null for every instance of it, which is incompleteness in the test battery rather than a bug, and it keeps producing confident negatives until the battery covers the shape. This rule resurrected a medium-range forecast that had already been killed, retired the project's most-quoted headline, retired a clarity trend, and produced four self-indictments inside the QC layer.

**M5 · A number is real only if a command prints it.** The rule at the top of this file, and it is partly *mechanical*. [tests/test_claims.py](tests/test_claims.py) walks every tracked markdown file via `git ls-files`, skips code fences and struck-through text so a ledger can explain a bad number without asserting it, and fails the build on **eleven forbidden claim shapes**, each carrying its replacement wording. `tests/test_site.py` asserts that every figure on the generated site traces back to NUMBERS.md or the panel JSON, checked two ways: an AST check that the templates hold no numeric literal, and a string scan for any run of two or more digits.

**M6 · No gap-filling and no unregistered cuts during ingest; when the output rests on climatology, the output says so.** 222 land-contaminated pixels reaching 29.18 mg m⁻³ sit in a basin whose 95th percentile is 0.322 — and **nothing is censored in the pipeline, deliberately**. A 1.0 mg m⁻³ cut would be an unregistered threshold; the fix is a land mask chosen on *geometry*, not a cut chosen on *values*. The contamination is measured and published instead: 1.3% of days, and skill moves 0.002. The same rule at the ingest edge rejected interpolating a sparse thermal record to daily — *"that manufactures the very quantity being measured"* — and makes a fetcher clamp to a dataset's own declared coverage rather than to a start date typed into our source, *"because a start date hard-coded here would be a claim about somebody else's archive that nothing would ever recheck."*

*Two further standing rules from [docs/briefs/closing-brief.md](docs/briefs/closing-brief.md) §5: rare-event claims report the base rate alongside accuracy, and failed tests are reported in the same document as successful ones — which is why RESULTS.md §2 contains its own reversals.*

---

## 6 · Where the documents still disagree

Publishing this is cheaper than being caught by it. Every row is live in the tree today.

| Figure | One document says | Another says | Which governs |
|---|---|---|---|
| Observed MODIS days, 24-year record | **2,795** — [docs/briefs/closing-brief.md](docs/briefs/closing-brief.md) line 18 and [docs/briefs/light-and-temperature-brief.md](docs/briefs/light-and-temperature-brief.md) line 63 | **2,713 (31.0%)** — NUMBERS §1 | **2,713.** NUMBERS names the command; the briefs name none. ⚠ The 2,795 has never been formally retired and is still live in two documents |
| Marine-heatwave count on the daily 5 km cell | **104 events / 2,296 MHW days** — NUMBERS §5d(i), RESULTS §2.32a | **102 events / 2,176 MHW days** — [docs/record/decisions.md](docs/record/decisions.md) 2026-08-09 | **NUMBERS**, which names the command. Both are live |
| Harmonised against uncorrected exceedance | **37.8% / 21.1%** — NUMBERS §5d(i) | **37.1% / 20.5%** — decisions.md 2026-08-09; and **37.1% / 21.2%** printed by [deliverables/harmonisation/harmonisation_note.md](deliverables/harmonisation/harmonisation_note.md) (`python -m aqaba_chl.thermal.harmonisation --write`) | **NUMBERS.** Three live values; the story — more than half the archive predates TIRS, so correcting nearly doubles the count — is identical under all three |
| The ETM+ − TIRS step | **−0.811 K**, CI [−1.081, −0.556] — NUMBERS §5b(vii) | **−0.799 K**, CI [−1.050, −0.558] — the harmonisation deliverable, generated 2026-08-09 | Both are printed by a command, over slightly different overlap windows. **Quote NUMBERS, and say which** |
| Silent data failures | **Five** — closing-brief §4 | **22** — [deliverables/record/silent-failures.md](deliverables/record/silent-failures.md) | **22.** The brief predates the generated record |
| Aqaba satellite coverage | **65%** (usable-day basis) · **~18%** (valid-pixel basis) · **31.9%** (our MODIS L3 days) | — | **The project declares this unreconciled itself** ([docs/record/findings-log.md](docs/record/findings-log.md) §6): *"All defensible, all different. Pick one before it goes in a contract."* |
| Whether a daily chlorophyll forecast is possible here | *"Daily/weekly chlorophyll forecasting is impossible here"* — [docs/record/findings-log.md](docs/record/findings-log.md) §1 row 2, dated 2026-08-05 | **A 7-day forecast that beats climatology at every lead** — §2 above | **§2.** The log's sentence is dated the day before the estimator was rebuilt with shrinkage — the rebuild is RESULTS §2.3, inside the section headed *"What changed on 2026-08-06"* — and it has never been struck. It is still live |

Two further traps, documented in place rather than resolved. The observation share reads **31.0%** in one row of NUMBERS §1 and **31.9%** in the day census lower in the same table, from the same command — which implies a shorter denominator for the census than for the record, and nothing in the tree states what it is. And lead-1 skill has five defensible values across configurations, of which exactly one is the headline: **+0.270**, estimand B, 24-year store, cap 14, from `python -m aqaba_chl.skill_estimand --zarr data/processed/goa_gridded_full.zarr`.

---

## 7 · What is not done

Said here before anyone else says it.

**No customer conversations have happened.** This is a method and a measurement, not validated demand. Nobody on this team has seen a real contract or an underwriter's basis-risk tolerance ([findings-log](docs/record/findings-log.md) §6).

**The joint bootstrap of the latitude sign sequence has never been run.** The P = 0.0091 separation treats twelve basin signs as known; a bootstrap says three of them are not, and multiplying just the high-latitude three gives **P(all three truly positive) ≈ 0.43**. The honest test is to resample years in every basin, recompute all signs, sort by latitude, and count how often perfect separation survives. **Expect it to come out materially weaker than 0.0091.**

**The commercially relevant question is still unrun.** Live parametric products trigger on *high* chlorophyll — blooms. This project studied *low* chlorophyll — decline. Same variable, opposite tail, and the money is on the tail nobody here has studied. *Can you beat the base rate on chlorophyll exceeding its 90th percentile within 7 days?* It was scoped from the beginning and it has never been run. ⚠ **Do not tell a bloom underwriter that weekly triggers do not work — this project has not earned that for their tail.**

### Known defects — the rule applied to itself

*A number is real only if a command prints it.* That rule is at the top of this file, and it is worth exactly what it catches. Turned on this repository today it catches six things, listed here rather than left scattered across the files that each admit one. **Publishing them is cheaper than being caught by them.**

**1 · The headline no longer reproduces.** Every figure in [NUMBERS.md](NUMBERS.md) §1 was scored on 2026-08-08 against a store spanning 2002-01-01 → 2025-12-31 — **8,766 days, 2,713 observed, 24 years**. Commit `a324393` then ran the gridded store forward to the record's edge, so `python -m aqaba_chl.skill_estimand --zarr data/processed/goa_gridded_full.zarr` now reads **8,988 days, 2,740 observed, 25 years** and prints **+0.266** at lead 1 (CI [+0.178, +0.347], 22/25 years) and **+0.083** at lead 7 (CI [+0.032, +0.123], 19/25) where the published record says **+0.270** and **+0.085**. The conclusion is unchanged — positive at every lead, no interval touching zero — and the digits drifted. NUMBERS §1 carries a dated box stating both columns, and the published one stays canonical because it is the dated, seeded record. **Re-scoring §1 on the extended store and restating it once with its new span is open work**, and until it is done the documented command does not print the documented digits.

**2 · The flagship deliverable types its own headline.** `aqaba_chl/deliverables/nowcast.py` holds the entire skill row as module constants — `SKILL_B = (0.270, 0.210, 0.152, 0.104, 0.088, 0.086, 0.085)` and `COPIED`, transcribed by hand from NUMBERS §1 — and interpolates them into the table, while the artefact's own footer still closes with *"Every figure above comes from that command; none is typed in here."* Only the row counts and the basis shares are computed. This is the precise shape of the failure the canonical-number rule exists to catch, a headline living in a file rather than in a computation, sitting inside the deliverable for the headline product. The module says so in its docstring and [the artefact](deliverables/nowcast/nowcast_validation.md) says so in its body; **neither is a fix.** Fixing it means having the deliverable call the estimand, which needs the gitignored gridded store it does not open.

**3 · The nowcast's basis table is the retired run.** The same module computes its basis shares from `data/processed/verification_log_full.parquet` — the file NUMBERS §1 bans in bold as **PRE-shrinkage, never score from it**, the retired `cap = 3` run where an observation older than three days was refused. So the artefact prints **72.8% climatology / 27.2% persistence** where the shipped `cap = 14` system's day census is **31.9% observation · 64.8% persistence · 3.3% climatology-only**. The artefact now states the ban, names the shipped census and tells the reader to quote NUMBERS §1 instead. It still prints the retired numbers.

**4 · The permutation test cannot be re-run.** The test that justified raising the persistence cap from 1 day to 3 — observed **+0.0838** against a null of **−0.214 ± 0.050** over 2,000 shuffles, null max −0.086, **p = 0.0005** ([RESULTS.md](RESULTS.md) §2.1) — was produced by an inline invocation in a scratchpad file that was never committed. There is no `aqaba_chl/permutation.py`, and it **cannot currently be re-run**. It changed the product's headline skill. It is written down at [docs/record/systemization-audit.md](docs/record/systemization-audit.md) §2 alongside the eight other figures no command regenerates, and it stays written down until somebody writes the script. Three tracked files fail the same test from the other end: `data/processed/trend_analysis.json`, `subsurface_analysis.json` and `rarefaction.json` have **no producing command anywhere in the tree** — a repo-wide grep returns zero hits for all three filenames — and are kept only because deleting them would delete results nobody could reconstruct ([data/README.md](data/README.md)). Treat any figure sourced from them as unreproduced.

**5 · A dependency bound went stale silently.** `ioos_qc` was pinned `>=2.3` with no upper bound. `ioos_qc` 3.0 removed the `bbox` argument from `qartod.location_test` — it takes `range_max`/`range_method` now and offers no bounding-box test at all — and `aqaba_chl/qc/qartod.py:589` passes `bbox`. So on 3.x every stream raised `TypeError` and `python -m aqaba_chl.qc.report --write`, the command stamped on all 17 generated QC pages as the way to rebuild them, exited without writing a file. The requirement became broken the day 3.0 shipped and nothing said so. It is now pinned `ioos_qc>=2.3,<3` in `pyproject.toml` and the command runs. Worth stating plainly because the QC layer is the part of this repository with the most general value, and its regeneration command was dead behind a version bound nobody was watching. Lifting the bound means implementing the box test here, which changes what the flag *means* — a decision, not a bump.

**6 · An artefact is named for a number it does not contain.** `deliverables/nowcast/nowcast_skill_by_lead.csv` has the header `lead_days,rows` and eight rows, leads 0–7, each carrying **2713** — the row count of the verification log, not skill. It is the only data file backing the headline product, and a reader who opens it to check +0.270 finds a census. Every other deliverable CSV carries real values.

---

## Reading further

| You want | Go to |
|---|---|
| The canonical value of a figure and the command that prints it | [NUMBERS.md](NUMBERS.md) |
| How a result was derived, including the ones that reversed | [RESULTS.md](RESULTS.md) |
| The order things happened in, and every time the team changed its mind | [docs/record/findings-log.md](docs/record/findings-log.md) |
| Approaches that were rejected, and why | [docs/record/decisions.md](docs/record/decisions.md) |
| What was registered before it was run | [docs/preregistrations/](docs/preregistrations/) |
| Data that was finite, plausible and wrong | [deliverables/record/silent-failures.md](deliverables/record/silent-failures.md) |
| Per-stream measurement-reliability pages, generated and never hand-written | [docs/qc/](docs/qc/) |
| The standard this work is reviewed against | [CONTRIBUTING.md](CONTRIBUTING.md) |

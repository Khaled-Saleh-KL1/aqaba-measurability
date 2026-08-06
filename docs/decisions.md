# Decisions

> Append-only. Newest at the bottom. Never edit or delete an entry — a reversal is a NEW
> dated entry that references the old one.
> This file exists because agents reset between sessions: an approach that was tried and
> abandoned will be re-proposed, sincerely and competently, until it is written down here.

## Non-goals

Things we decided not to do — distinct from "not yet".

- **Individual-based models (IBMs) of phytoplankton cells.** Carey et al. 2025 state they have never been used for real-time forecasting and are too slow without surrogate emulation.
- **Data assimilation into a coupled biogeochemical model** (NEMO-PISCES, ROMS, BFM). Out of proportion to the team and the horizon.
- **HAB / toxic-bloom prediction.** No labels exist for this basin, and the documented local risk is the inverse of bloom excess.
- **Blue-carbon MRV, aquaculture siting, policy tooling.** Real opportunities, different product.
- **Forecaster and manager training** (Carey's Challenge 5). A genuine bottleneck for a system meant to outlive its builders; correct to cut at prototype horizon. Revisit if this becomes a funded deployment.
- **The coral-bleaching / DHW product.** Held as the *named fallback* if gate G1 or G2 fails — deliberately not built in parallel, so a failed gate produces a pivot rather than two half-products.

## Log

Two shapes. Use the one-liner by default; it must stay cheap enough to write in 30 seconds.

```text
YYYY-MM-DD  Tried: <approach>.  Failed: <what broke>.
```

For a decision a future maintainer would reasonably undo:

```text
### YYYY-MM-DD — <decision>
**Chosen because:** …
**We did not choose:** … — because …
**Cost accepted:** …
**Reopen if:** …
```

---

### 2026-08-02 — Target the chlorophyll *anomaly*, not the absolute level

**Chosen because:** Gulf of Aqaba chlorophyll is dominated by its annual cycle (winter convective mixing → spring bloom → summer stratification). A model trained on the raw series scores well by learning the calendar, which climatology already provides for free. Removing the cycle from the target makes the skill score honest by construction.
**We did not choose:** forecasting absolute µg/L directly — because a ">0.7 correlation" success criterion on the raw series (as proposed in `docs/ChatGPT-deep-research.md`) is cleared by plain climatology and therefore measures nothing.
**Cost accepted:** absolute values must be reconstructed as `climatology + anomaly`, with intervals propagated onto the sum.
**Reopen if:** downstream users require absolute concentrations as the primary artifact.

### 2026-08-02 — Measure the two gating unknowns in code before the round-two research returns

**Chosen because:** "how many valid satellite pixels survive over a 5–25 km basin" and "does anything beat climatology" are *empirical* questions about our basin. Literature can only answer them about other basins. Measuring costs an afternoon each.
**We did not choose:** waiting on the follow-up briefs in `docs/follow-up/` — because they would return a literature answer to a measurement question.
**Cost accepted:** the briefs run in parallel and answer the *market/decision* question instead, which code cannot.
**Reopen if:** a brief returns first with quantified basin-specific answers.

### 2026-08-02 — Quantile regression / conformal prediction for uncertainty, not model ensembles

**Chosen because:** Carey et al. recommend ensembles, but ensembles presuppose a process model we are deliberately not building. Quantile methods give calibrated intervals from the data we actually have.
**We did not choose:** an ensemble of process-model runs — no process model exists in scope.
**Cost accepted:** no physically-interpretable decomposition of uncertainty sources.
**Reopen if:** a coupled hydrodynamic-biogeochemical model is ever adopted.

2026-08-02  Rejected: forecasting a categorical bloom / no-bloom target. The basin's documented risk is phytoplankton *decline*, not bloom excess, so the positive class is near-empty and the metric would be meaningless. (`docs/ChatGPT-deep-research.md:108` proposes it; `docs/phytoplankton-forecasting-system.md:51` records the inversion.)

2026-08-02  Rejected: a shared committed loader per dev. Chose one schema contract + synthetic fixture (`A1`) instead — four independently written loaders guarantee four incompatible shapes by day two.

2026-08-02  Gotcha kept documented in `.gitignore`: `data/**` followed by `!data/**/.gitkeep` silently does nothing — git cannot re-include a file whose parent directory is excluded. The `!data/**/` line between them is load-bearing. Without it all four `data/` placeholders vanish on clone and the folder structure has to be rebuilt by hand.

2026-08-02  Ugly on purpose: `aqaba_chl/config.py::NMP_STATIONS` ships empty. Estimated station coordinates would be worse than none — in a basin 5-25 km wide a 2 km error selects a different satellite pixel and silently corrupts every validation statistic. Task `C1` fills it from the portal's own metadata.

2026-08-02  Chosen: `schema.validate()` raises with the full list of violations and never returns a boolean. A bool return invites `if not valid: log.warning(...)` and the contract stops being a contract.

2026-08-03  Discovered while doing `A2`: NASA ocean-colour chlorophyll L3 lives under CMR provider **`OB_CLOUD`**, not `OB_DAAC`. Querying `OB_DAAC` returns 455 collections with SST L3m and **zero** chlorophyll, which reads as "the product was withdrawn" rather than "the product moved". Verified ids are pinned in `aqaba_chl/ingest/gridded.py::CHL_PRODUCTS` with a verification date. Related: PACE chlorophyll is inside `PACE_OCI_L3M_BGC` — there is no `PACE_OCI_L3M_CHL` collection.

2026-08-03  Chose a split visibility for `docs/tasks/`: the folder is gitignored except five per-person subfolders, which are tracked. Rejected both extremes — fully gitignored (planning-flow default) hides who holds what in a five-person hackathon; fully tracked commits an unassigned backlog nobody is working on. A task becomes visible exactly when it becomes someone's. Note the `docs/tasks/*` + `!docs/tasks/<Name>/` pattern is load-bearing for the same reason as the `data/` block: git will not descend into a directory its parent pattern excluded.

2026-08-03  The `# >>> planning-flow tasks handoff >>>` block in `.gitignore` is machine-managed by the planning-flow scaffold — it is deleted and rewritten on every run, so hand edits inside the markers get clobbered. To change which folders are tracked, re-run the scaffold with the new name list rather than editing the block. Everything outside the markers is hand-maintained and safe.

2026-08-03  Tried: scripted acquisition of the NMP record from meteo-tech.co.il (curl bare, curl with a desktop Chrome UA, http and https, headless Chromium via Playwright).  Failed: all return an identical Cloudflare 403 bot interstitial from the edge (CF-RAY ...-AMM), so the origin is never reached. Not a geoblock and not a dead host — a client-fingerprint rule. Acquisition is manual-browser-only and the in-situ table is a static snapshot, not a refreshable feed. Do not re-propose a nightly in-situ pull. See reports/c1_nmp_access.md.

2026-08-03  Tried: reading the NMP portal's year dropdowns as a statement of coverage.  Failed: every dataset offers 2004-2026 and every one returns zero rows past 2018-12. Confirmed on three datasets, each against a same-session control that did return data (deep-sea cruise 2014-2018 = 1363 rows; pier 2017-2018 = 577 rows; Station_A_2018.xls = 200/11.7MB vs 2019 = 404/0). The archive is frozen. In-situ validation cannot extend past 2018 no matter what the UI claims — do not re-check this, and do not promise the team a refreshable in-situ feed.

2026-08-03  Tried: harvesting the NMP query forms by reconstructing their GET query strings.  Failed: the submit control is an <input type=image>, so the server requires sub.x/sub.y and silently returns the empty form page without them — which looks exactly like "no data for that range" and would have been read as a dry archive. The form must be driven and the real button clicked. ADCP additionally leaves both its buttons unnamed and is selected by src=btn_download.gif; ADCP itself 504s at every window size from 1 month to 5 years and is not obtainable.

2026-08-03  Tried: fetching ERDDAP subsets with plain `curl`.  Failed: curl treats the [(start):1:(end)] subset syntax as URL globbing and never issues the request, yielding 0-byte files that look like server errors. Always pass -g. Cost 40 wasted requests before it was spotted.

2026-08-06  Rejected: **quantile mapping** to bias-correct OLCI onto the MODIS scale. Chose **regression onto the MODIS anomaly** (`aqaba_chl/olci.py::correct_to_modis`). Quantile mapping preserves variance by construction, and OLCI's anomaly variance here is mostly scene-level noise — its 1-day anomaly autocorrelation is +0.066 against MODIS's +0.686. Distribution-matching would have faithfully transplanted that noise onto the MODIS scale and made the product worse while looking *better* calibrated. The measured regression slope is +0.297 on 769 matched days (r = +0.461), i.e. an OLCI anomaly of +0.5 implies a MODIS anomaly of ~+0.15, so the correct operation is a **shrinkage**. The brief's phrase "bias-correct OLCI onto the MODIS scale" reads as the rejected option; it has been annotated in place. Guarded by `tests/test_olci.py::test_corrected_series_has_smaller_anomaly_variance_than_raw_olci`.

2026-08-06  Rejected: pulling MODIS **SST** during the 2002–2015 chlorophyll backfill. Brief §3 closes SST → chlorophyll at three independent scales and §13 forbids a fourth variant, so no model in this project may use it as a predictor. Its granules also cannot be streamed (`oceandata.sci.gsfc.nasa.gov` serves no HTTP range requests), so including it means downloading ~12 MB global files for ~5,000 days to keep 143 pixels from each — roughly a 60 GB transfer for a variable that is barred from use. Reopen only if SST becomes a *diagnostic* need (e.g. stratification timing for Component B), never as a chlorophyll predictor.

2026-08-06  Rejected: storing a per-forecast `skill_vs_clim` column, which `docs/aqaba-forecast-system-brief.md` §5 A3 specifies. `1 − e²/e²_clim` on a single row explodes whenever that day's actual happens to land on the climatology, and averaging such rows lets one day dominate a table. `aqaba_chl/verification.py` stores `sq_error` and `sq_error_clim` per row instead and computes `1 − Σe²/Σe²_clim` at aggregation time — identical when pooled, finite when not. Guarded by `tests/test_verification.py::test_skill_is_computed_from_sums_not_from_averaged_ratios`.

2026-08-06  Retired: the claim "persistence is measured as harmful at 3 days (skill −0.374)", carried in `aqaba_chl/nowcast.py` and used to justify `PERSISTENCE_MAX_AGE_D = 1`. Regenerated at lead 1 with one row per scored day, **gap-3 persistence scores +0.124 over climatology on 112 days**. The −0.374 figure is not reproducible by any definition in this codebase. The cap is now 3, chosen by nested leave-one-year-out over a registered set and permutation-tested with the search rebuilt inside all 2,000 shuffles (p = 0.0005). **Do not restore a retired number without a script that prints it** — this one survived two sessions purely because it was in a docstring.

2026-08-06  Killed: the **days 4–7 probabilistic layer** (brief §5 A2), under the pre-registered criterion in brief §12. Scored with persistence deliberately allowed at every lead, leave-one-year-out: +0.084 at lead 1, then −0.038, −0.154, −0.222, −0.269, −0.349, −0.426 at leads 2–7. Every horizon past the first is worse than quoting the seasonal average, degrading monotonically. This is mechanistic, not a modelling failure — the anomaly's memory is 2–3 days. Ship days 0–1 and state the limit. Do not rebuild this layer with a different regressor; the ceiling is the sensor's revisit rate, not the model.

2026-08-06  Ugly on purpose: `scripts/merge_backfill.py` refuses to write when any whole year on the merged axis has zero observed days, and requires `--allow-missing-years` to override. This looks like an over-strict gate on a script only we run. It exists because reindexing onto the schema's gap-free daily axis turns a year that was *never downloaded* into a year of all-NaN slices with `n_valid == 0` — byte-identical to a year the sensor genuinely never saw, and silently poisonous to any climatology fitted afterwards. Per `docs/findings-log.md` §4, every expensive failure in this project's ingest history was a silent one. Do not relax it into a warning.

2026-08-06  Caught before it shipped: the OLCI **skill** gain (+0.088 → +0.142 pooled) **does not survive blocking by year**. 6 of 9 years favour OLCI (sign test p = 0.254); a year-blocked bootstrap of the pooled delta gives +0.054 with a 95% CI of [−0.077, +0.176], crossing zero, and two years are substantially *worse* with OLCI (2018 −0.339, 2016 −0.291). Same shape as the failure that killed the latitude headline: an impressive pooled statistic that a year-blocked resample does not support. **The coverage gain is a separate and solid claim** — climatology-only days 24.2% → 0.6% is a count, not an estimate — and coverage is what brief §5 A1 says the binding constraint is. Sell coverage; do not sell accuracy. Re-test when the 2002–2015 backfill lengthens the record from 9 annual blocks to ~23.

2026-08-06  **REVERSED, same day, and the reversal matters more than either result.** We killed the 4-7 day horizon under the brief's §12 criterion on a measurement that persistence scores -0.22 to -0.43 at those leads. The arithmetic was right; the conclusion was wrong. Copying an old anomaly forward gives skill 2r-1, which is negative for any r < 0.5 — so an estimator that discards information produces exactly the signature of information not existing. **Shrunk** by the measured per-gap slope, the same days give +0.210 down to +0.085 at leads 2-7, year-blocked at 19/24 with a bootstrap CI of [+0.031, +0.125]. **A kill criterion tests a hypothesis AND an implementation, and a null indicts either. Before honouring a kill, ask what estimator produced the null.** The general rule this project now runs on: when a predictor is noisy, shrink it by its measured slope — never copy it, never rescale it to look like the target. Same operation rescues OLCI (see the quantile-mapping entry above); in both places the naive move is variance-preserving and the correct one is variance-reducing.

2026-08-06  Retired: "the anomaly's memory is 2-3 days", and with it the strong form of the dead-zone story. On 24 years the autocorrelation is +0.755 / +0.490 / +0.301 / +0.241 at 1 / 3 / 7 / 14 days — roughly a 5-day e-folding, and at 14 days it is twice what the 10-year record showed. Two candidate artefacts were tested and rejected: a trend (-0.0024/yr, detrending moves every lag by <0.005) and contaminated pixels (censoring them *raises* the long lags). The weak form survives — the satellite revisits on the same timescale the signal evolves — but "nothing carries information past a few days" is false and was load-bearing for the kill above.

2026-08-06  Ugly on purpose, kept: `goa_gridded.zarr` and `goa_gridded_full.zarr` both exist, and the 10-year one is still the default in `nowcast.ZARR`. Promoting the 24-year store is a one-line change and deliberately not made in the same pass that discovered the shrinkage reversal — every number in RESULTS.md §1 would move again mid-review. Promote it as its own change, re-run `python -m aqaba_chl.verification --report`, and update §1 in the same commit.

2026-08-06  Measured, so nobody re-probes it: the CDS cost limit for ERA5 single-levels over a small box sits between 19,440 and 39,096 fields (9 vars x 3 months ACCEPTED, x 6 months REJECTED). Downloads are split **per variable-year** (8,760 fields) rather than per quarter — not to reduce request count, which quarterly wins, but because a multi-variable request returns a **zip** (ERA5 splits instantaneous from accumulated streams) and a partial year would then be a hole inside a file rather than a missing filename.

2026-08-06  **Component B Step 1 RUN and NULL**, on the full 509-cast record that arrived in a teammate's handed-over working copy. Registered test, unmodified: winter max MLD vs spring bottle chlorophyll gives Spearman +0.014 (p = 0.96) integrated, +0.179 (p = 0.52) peak, with leave-one-year-out skill of −0.211 and −0.083 — worse than quoting the seasonal average. Brief §12's kill criterion is met: **ship Component A, do not build the 1-D mixed-layer model.** ⚠ State it as **unproven at n = 15, not disproven** — only |r| ≥ 0.52 can reach significance at this sample size, and that limit was registered in advance. Untested and cheap: the chain's first half, MLD → winter nitrate, using the `NO3` column that sits in the same bottle files. A null there would make this null mechanistic rather than statistical. Register it before running it.

2026-08-06  **Caught: a pre-registered hypothesis "confirmed" at p = 0.003 by an instrument artefact.** Winter MLD vs spring *fluorescence* gives Spearman +0.718 in the registered direction. The Seapoint fluorometer was recalibrated between 2008 and 2009 — median integrated spring fluorescence is 1,753 before and 23 after, a 75× step with no physical counterpart — and winter mixing happened to run deeper in those same early years, so two unrelated step changes aligned. Tells: the five largest "blooms" on record are exactly the five pre-2009 years; nothing survives within either era; bottle Chl_a over the same years has no step at all. **Pre-registration fixes what you will test; it cannot notice that your instrument changed.** Use the calibrated bottle Chl_a, never raw fluorescence, for anything interannual. Guard: `tests/test_mld.py::test_an_instrument_step_change_is_detectable_by_era_split`.

2026-08-06  Rule now explicit, after three instances in one day (OLCI's skill gain, the persistence cap, the MLD-fluorescence correlation): **before believing any pooled statistic, split it by year or by era and check it survives.** Two of the three did not. The cost of the check is minutes; the cost of skipping it has twice been a headline.

2026-08-06  **Retired: "−11.4% weekly out-of-sample skill", the project's most-quoted number.** Two independent problems. First, it has **no source** — the string appears in four markdown files and in no script, no JSON, and no commit history, so it never satisfied this project's own rule that a number is real only if a command prints it. Second, its sign was an estimator artefact: copying a predictor forward unshrunk scores `2r − 1`, negative for any `r < 0.5` whether or not information exists. Re-scored weekly, leave-one-year-out, with the slope fitted out-of-sample: **−0.008** at Aqaba (648 weeks, 15 years), and **0 of 12** basins below zero versus **12 of 12** unshrunk. Also retired: the brief's attribution "across 23 basins" — `cross_region.json` contains no skill field at all, so the 23-basin run never computed one. **The conclusion stands, the phrasing does not: say "no useful weekly skill", not "worse than nothing".** Regenerate with `python -m aqaba_chl.p0_weekly_rescore`.

2026-08-06  **P3 closed by measurement: bloom onset date was registered, and is not measurable from any record we hold.** The pre-registration listed it as a response variable, showed it was unmeasurable from the monthly bottle cruises, and left open that "the 510 CTD casts may be measurable". Tested: the CTD record carries the same calendar — median 29-day interval at station A, 2 of 176 intervals under 14 days, 2–3 casts in the whole Feb–Apr bloom window each year. An onset date from it can take one of three values per spring, and its year-to-year spread would measure the ship's schedule rather than the ocean. **Not a refusal to run it — a measurement that the response variable does not exist at this cadence.** Answering the timing question needs a higher-cadence observation; the satellite record at 31% of days is the candidate, and that is a different experiment.

2026-08-06  **P1 RUN and the nutrient link HOLDS**, registered alone as `23d9dc1` at 23:43:57 before the analysis was written. Winter maximum MLD vs winter surface nitrate (0-100 m, Jan-Mar, stations A/B/OS): Spearman **+0.882**, p = 1.4e-05, CI [+0.675, +0.960], LOYO skill **+0.610**. Registered sign was POSITIVE; confirmed. **This relocates the Component B null from statistical to located**: mixing does deliver nitrate to the photic zone, so something downstream limits the spring bloom — light, grazing, or flushing through Tiran. ⚠ Say it precisely: we measured A and MLD→bloom, not B (nitrate→bloom) directly; B's weakness is an inference from the other two. ⚠ Honest limit from registered check 3: excluding the four censored winters the rank relationship holds (+0.782, p = 0.0045) but predictive skill collapses (+0.072, Pearson p = 0.128) — the skill leans on the deep years, whose MLDs are lower bounds.

2026-08-06  **The contrastive pair worth keeping: nitrate and fluorescence show the SAME 2008/09 signature and get OPPOSITE verdicts.** Both jump at the boundary (nitrate 5.6×, fluorescence 75×). What separates them is two checks costing minutes: (1) within-era slope — nitrate keeps it (+0.600 early, +0.782 late), fluorescence loses it (+0.20, −0.19); (2) fit the late era and predict the early one — nitrate's early years land ON the curve (median ratio 1.17×), fluorescence's sit off it. A step change is not itself evidence of an artefact; **an unexplained step with no within-era slope is.** Nitrate's step is explained by a real 1.81× shift in the predictor across a nonlinear nutricline response.

2026-08-06  **P2 audit complete. The NMP fluorometer break is worse than first recorded, and our exposure to it is nil.** Not one 75× step in 2009 but at least two discontinuities: a ~77× level change rolled out station by station across eleven months (A in Apr–Jun 2008, OS not until Feb–Mar 2009), with stray old-scale casts appearing *after* the switch at FF and OS in Feb 2009; and a second gradual drift-then-step through late 2011 into 2012, including exact zeros recorded as measurements in Nov 2011. **A date-based correction therefore cannot work** — detection must be per cast. Control: bottle Chl_a over the same casts moves 0.219 → 0.294 µg/L while fluorescence moves 5.925 → 0.077, i.e. **opposite directions**. Audit of our own code: DCM depth (1.04×) and DCM prominence (1.17×) are invariant because they are a feature position and a within-cast ratio; `derived.py` was already written scale-free. **No published project result is affected.** Written up as `docs/nmp-fluorometer-discontinuity.md` with a drafted, UNSENT notification to the IUI in §9.

2026-08-06  ⚠ **Do not "correct" a real signal because it sits near a known instrument break.** MLD (1.51×) and stratification (0.62×) shift across the same 2008/09 boundary as the fluorometer, and both are temperature-derived, not fluorescence-derived. The 2004–2008 winters genuinely mixed deeper — median 519 m against 286 m — and that is independently corroborated by bottle nitrate tracking mixing depth at Spearman +0.88. Blanket-correcting everything that steps at a known break would have deleted the strongest result in Component B. The test is whether the quantity's *measurement chain* touches the broken instrument, not whether its time series has a step in the same place.

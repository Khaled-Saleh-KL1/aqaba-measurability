# Closing Brief — Settle What's Open, Ship What's Real

**Purpose:** this is not a build document. It is a *settlement* document. The exploratory phase is over. This lists every question still open, ranks them, says which are worth answering and which are not, and defines what ships.

**Read `RESULTS.md` first.** It is canonical. Nothing in this document overrides a number that a script can print.

---

## 1. The ledger — canonical as of now

### ALIVE and validated

| Thing | Evidence |
|---|---|
| Short-range chlorophyll forecast, leads 1–7 | Skill +0.270 → +0.085, year-blocked, 21/24 years positive at lead 1, 19/24 at lead 7, **no CI crosses zero** |
| Near-complete day coverage | Climatology-only days down to **3.3%** |
| Calibrated uncertainty | 80% nominal → ~78–79% empirical; 95% → ~94–95% |
| 24-year MODIS record | 2,795 observed days, backfill independently validated (monthly-cycle r = +0.956) |
| In-situ ground truth | 509 CTD casts, 4 stations, 2004–2018, plus bottle chemistry |
| Anomaly memory | e-folding ~5 days, +0.241 at 14 days |

### DEAD — do not revisit

| Question | How it died |
|---|---|
| SST → chlorophyll (daily, weekly, between-year) | Three independent scales; \|r\| ≤ 0.09 daily, permutation p 0.0035 → 0.115 between-year |
| Basin sign from latitude or nutrient regime | Latitude 18/23 beats scarcity 14/22; magnitude test Spearman +0.073, p = 0.773 |
| Seasonal outlook via winter mixing → bloom | Pre-registered, run unmodified, null: Spearman +0.014 (integrated), +0.179 (peak), n = 15 |
| Degree Heating Weeks → chlorophyll | Structural, no information |

### OPEN — this document ranks them

See §2.

---

## 2. Priority queue

### P0 — the headline number may be an artefact

**Re-score the −11.4% weekly forecast using a shrunk estimator.**

This is the most-quoted number in the project. It is the opening sentence of every version of the pitch. And it has exactly the shape of the artefact just found at Aqaba: an information-discarding estimator scores 2r − 1, which is negative for any r < 0.5, whether or not information exists.

Re-run the 23-basin weekly test with the shrunk estimator (`ŷ = r·x`, r estimated out-of-sample). Three outcomes, all actionable:

| Outcome | What we say |
|---|---|
| Still negative | Headline stands, and now it has survived the objection that overturned a different result. **Stronger than before.** |
| Turns positive | The central 23-basin claim was an implementation error. We need to know before anyone else finds it. |
| Near zero | Say "no useful weekly skill" rather than "worse than nothing." Weaker sentence, fully true. |

**Do this first. Nothing else is more urgent.** Report the result in `RESULTS.md` and correct every downstream document, including the pitch materials.

### P1 — convert the Component B null from statistical to mechanistic

**Register, then run: winter MLD → winter surface nitrate.**

NO₃ is in the same bottle files already parsed. Register the expected sign as **positive** and the power (n ≈ 15, same as before) before running. Do not look at the result before the registration file is written and timestamped.

Three outcomes, all publishable:

| Outcome | Meaning |
|---|---|
| MLD does not predict nitrate | The null becomes **mechanistic**: the nutrient engine does not run the way the literature assumes here. Far stronger than "we found no correlation" |
| MLD predicts nitrate, but nitrate does not predict bloom | Something else limits — light, grazing, flushing through Tiran. A real research question |
| Works only in some years/eras | Era structure. The splitting rule in `decisions.md` catches it |

### P2 — audit the fluorometer break everywhere

The 2008/09 recalibration produced a 75× step in fluorescence with no corresponding step in bottle Chl_a. It nearly produced a false confirmation at p = 0.0026.

**Systematically check every analysis in this project that touches NMP fluorescence across 2008/09.** Any pooled statistic spanning that boundary is suspect until split.

Then write it up separately. This is a documented, quantified, undisclosed discontinuity in a national long-term monitoring record. Anyone else using NMP fluorescence across that boundary has the same problem and does not know it. **Notify the IUI.** This is a genuine contribution independent of anything else in the project.

### P3 — check whether bloom onset date was in the registration

The build brief listed onset date as a secondary response. The Component B run reported integrated and peak Chl_a only.

- **If onset was registered** → run it. Timing is often more predictable than magnitude, and it is a different question.
- **If it was not registered** → leave it. Running it now, after seeing a null on magnitude, is fishing.

Check the registration file and report which case applies. Do not decide by preference.

### P4 — the land mask (task B1)

222 pixels above 1.0 mg m⁻³ against a basin p95 of 0.322, max 29.18. Effect measured and small (1.3% of days, skill moves 0.002), but it is contamination in the production store.

Fix it as a **geometric mask**, not a value cut. A 1.0 threshold is an unregistered parameter and §11 rule 3 forbids it. Re-run the headline numbers after the fix and record any movement.

### P5 — the tail test, never run

**Can we beat the base rate on chlorophyll exceeding its 90th percentile within 7 days?**

This has been scoped since the beginning and never executed. It is the commercially relevant question — parametric triggers fire on exceedance, not on a mean value. Now runnable on the 24-year record, which is the first time it has had enough events to be worth attempting.

Register the base rate, the definition of an event, and the evaluation metric (Brier score or ROC AUC against a climatological base rate) before running.

### P6 — deprioritised, do not spend on these now

| Item | Why parked |
|---|---|
| ERA5 completion (9 of 100 files) | Its purpose was forecasting MLD to forecast the bloom. Component B Step 1 is null, so that chain is broken. **Let the running downloads finish, start no new ones.** Revisit only if P1 reopens the mechanism |
| 1-D mixed-layer model (PWP / Kraus-Turner) | **Do not build.** Kill criterion met |
| Pixel-level within-basin test | Basin-level work is closed and the scope is now Aqaba-only |
| PAR partial correlation (criterion 3) | Belongs to the closed basin-level programme |
| More basins, more rule variants | Closed. Repeatedly |

---

## 3. Number hygiene — one canonical value each

Several figures still circulate in stale form across the pitch, the brief, and older notes. Produce a single **`NUMBERS.md`** listing the canonical value of every quotable figure, with the command that prints it, and mark everything else retired.

Known to be stale or ambiguous:

| Figure | Status |
|---|---|
| "45.6% blind" | **Retired.** Correct only for the old 1-day cap. Now 3.3% with corrected OLCI |
| Basis splits 34.2/20.2/45.6 and 30.8/23.0/46.2 | **Both retired.** Neither reproducible |
| "Memory 2–3 days" | **Retired.** 24-year record gives ~5 days |
| "Satellite revisits on the same timescale the signal forgets itself" | **Retired as phrased.** Median gap 2 d vs ~5 d memory. Re-cut around the gap *tail*: 29.5% exceed 4 days, longest 41 days |
| Persistence "harmful at 3 days, −0.374" | **Retired.** Not reproducible |
| "4–7 day layer is dead" | **Retired.** Reversed |
| Climatology R² | Four correct values. State space and validation every time. The baseline that skill divides by is **log / LOYO** |
| −11.4% weekly skill | **Pending P0** |

---

## 4. What ships

### The product

A **seven-day chlorophyll forecast for the northern Gulf of Aqaba**:

- Value, percentile context, and a calibrated uncertainty interval
- Honest provenance on every day: observed / recent observation / seasonal average
- Something real to say on ~97% of calendar days
- Validated leave-one-year-out over 24 years, year-blocked, intervals empirically calibrated

### The instrument

The **forecastability test**. Point it at any bounding box, get back: how often the water can be seen, the gap distribution, how fast the signal decorrelates, whether the revisit beats the memory, and how much is just calendar. It does not forecast — it says whether anyone can, and what sensor would be needed if not.

Already run on 23 basins. Package it as a single reproducible entry point.

### The record

Five documented silent data failures, each of which would have produced a clean-looking wrong answer:

1. **OISST ice concentration** — NaN means ice-free, not missing
2. **NCEI OPeNDAP** — silently returns all-zero arrays on multi-level requests, non-deterministically
3. **OLCI atmospheric correction** — damps the true seasonal cycle by 40% while adding scene-level noise
4. **Missing land mask** — 29.18 mg m⁻³ in a basin whose p95 is 0.322
5. **NMP fluorometer recalibration** — a 75× step in 2008/09 that nearly produced a false confirmation at p = 0.0026

Plus four hypotheses killed under pre-registered criteria, and one kill reversed when the implementation rather than the hypothesis turned out to be at fault.

**This is the strongest asset the project has.** Package it as a standalone document.

---

## 5. Standing rules — unchanged

1. Every predictive claim scored against day-of-year climatology, reported as a skill score.
2. Cross-validation blocked by year. Never random.
3. Any search over lags, thresholds or hyperparameters is registered before running and priced into a permutation test.
4. **Split by year or era before believing any pooled statistic.** Three checks in one day; two failed.
5. **A null indicts the implementation as well as the hypothesis.** Before recording a kill, verify the estimator is not discarding information.
6. Rare-event claims report the base rate alongside accuracy.
7. Report failed tests in the same document as successful ones.
8. When output rests on climatology because nothing was observed, the output says so.

---

## 6. Definition of done

- [ ] P0 re-score complete, result recorded, all downstream documents corrected
- [ ] P1 registered and run
- [ ] P2 audit complete; fluorometer discontinuity written up; IUI notified
- [ ] P3 resolved by checking the registration file
- [ ] P4 geometric mask applied, headline numbers re-run
- [ ] P5 registered and run
- [ ] `NUMBERS.md` exists and every stale figure is marked retired
- [ ] Product packaged with a single reproducible entry point
- [ ] Silent-failure record written as a standalone document

When these are done, stop analysing and start presenting. The exploratory phase has produced everything it is going to produce.

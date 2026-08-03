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

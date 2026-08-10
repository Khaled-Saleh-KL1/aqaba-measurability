# The silent-failure record — every catch, and the rule it leaves behind

> **Generated** 2026-08-10 · **Command** `python -m aqaba_chl.qc.record --write` — rendered from the known-answer catalogue, never hand-written  
> **What this is** — 22 documented silent failures: data that was finite, plausible, and wrong. Each carries what it looked like, how it was caught, and the transferable rule extracted. **The incident is the evidence; the rule is the deliverable.**

## What this record does and does not guard

**19 of 22 cases reach live repo code** — a checker that, reintroduced broken, turns the case red (`tests/test_known_answers.py`). The other **3 encode an invariant** whose enforcement point did not survive as a callable; they are documented and counted separately, so a green suite is never read as 22 guarded call sites.

⚠ **4 of the 22 were found in this project's OWN QC layer.** A record that only indicts other people's data is marketing; these four are what make it a credibility artefact — *a null indicts the implementation as well as the hypothesis*, and here it indicted the instrument that enforces the standing rules.

## The 4 found in our own QC layer

### K01 · flat-line thresholds in observations, ioos_qc wants seconds

- **What it looked like** — 1,435 of 1,435 scenes FAILED, so the aggregate failed for the whole record
- **How it was caught** — `qc.qartod.run`
- **The verdict owed** — the planted flat run is caught and nothing else is
- **The rule** — **Convert every threshold into the units of the series it screens; a window measured in observations is not one measured in seconds, and the mismatch disables the test without a word.**
- **Written down in** — decisions.md 2026-08-09

### K02 · rate-of-change per hour passed as per second

- **What it looked like** — an effective 180 K/h threshold that no ocean on earth could trip
- **How it was caught** — `qc.qartod.run`
- **The verdict owed** — a 6 K jump in one hour is flagged
- **The rule** — **A rate limit inherits the time unit of the data it screens; a per-hour threshold applied to per-second data becomes one no signal can ever trip.**
- **Written down in** — decisions.md 2026-08-09

### K03 · an RLR gross range applied to metric PSMSL files

- **What it looked like** — 275 of 275 values FAILED and a whole source was condemned by a datum error
- **How it was caught** — `qc.qartod.sea_level_metric`
- **The verdict owed** — a metric station is screened against its own median, not the RLR datum
- **The rule** — **A gross range is a property of a datum, not of the sea; screen each series against its own reference, never a range borrowed from a differently-referenced product.**
- **Written down in** — decisions.md 2026-08-09

### K04 · era_step on means missed a 30x break under a heavy tail

- **What it looked like** — 'no detectable step' across the discontinuity this project documented itself
- **How it was caught** — `qc.checks.era_step`
- **The verdict owed** — the median statistic finds the step the mean cannot
- **The rule** — **A difference of means hides a step behind a heavy tail; test a break with a statistic robust to the tail, not the mean alone.**
- **Written down in** — decisions.md 2026-08-09

## The rest — external products and upstream code

### K05 · NCEI OPeNDAP returns all-zero arrays, non-deterministically

- **What it looked like** — syntactically perfect data inside every plausible range
- **How it was caught** — `qc.checks.sentinel`
- **The verdict owed** — an all-zero array is SUSPECT and its run length is reported
- **The rule** — **Values that are syntactically perfect and inside the plausible range are not proof of a measurement; treat an all-zero or all-identical run as suspect and report its length.**
- **Written down in** — closing-brief.md

### K06 · PSMSL -99999 missing markers read as sea level

- **What it looked like** — a real number in the file that is not a measurement
- **How it was caught** — `qc.checks.sentinel`
- **The verdict owed** — the sentinel is counted and the stream FAILS
- **The rule** — **A missing-data sentinel is a real number in the file and not a measurement; enumerate the known sentinels and remove them before any statistic.**
- **Written down in** — NUMBERS.md; qc/streams.py

### K07 · 29 Secchi readings of exactly 0.0 m

- **What it looked like** — a hand-read disk at zero metres, inside the gross range
- **How it was caught** — `qc.checks.sentinel`
- **The verdict owed** — exact zeros are counted and flagged SUSPECT
- **The rule** — **Exact zero sits inside every plausible range, so a range test cannot catch it; flag exact zeros wherever zero is not a physically real reading.**
- **Written down in** — NUMBERS.md; closing-brief.md

### K08 · a land pixel at 29.18 mg m-3 in a basin whose p95 is 0.322

- **What it looked like** — no land mask; the value is a rooftop, and it is finite and plausible
- **How it was caught** — `qc.qartod.run`
- **The verdict owed** — the land value FAILS and open water does not
- **The rule** — **A value can be finite, plausible, and still the wrong thing measured; a gross range set from the water's own envelope catches a land pixel a textbook range would pass.**
- **Written down in** — closing-brief.md

### K09 · different estimands differenced — two incidents, one guard

- **What it looked like** — CRW's polygon MAXIMUM minus our regional MEAN; and 54 matchups projected from a proxy product against 12 on the product actually used
- **How it was caught** — `qc.checks.two_routes`
- **The verdict owed** — both are REFUSED on the estimand before any arithmetic, and like estimands are not
- **The rule** — **Before differencing two numbers, check they are the same statistic of the same quantity; a maximum minus a mean, or a proxy count against a real one, returns a plausible number that is not a bias.**
- **Written down in** — decisions.md 2026-08-08; multi-source-foundation-brief.md

### K10 · OISST NaN means ice-free, not missing

- **What it looked like** — averaging the finite cells alone made a basin ice-covered on 1 sample in 60
- **How it was caught** — `covariates.classify`
- **The verdict owed** — NaN counts as below the ice edge, and the AREA share decides, not the mean
- **The rule** — **A NaN's meaning is dataset-specific; decide whether it is missing or a real category before aggregating, and let the area share decide, not the mean of the finite cells.**
- **Written down in** — closing-brief.md; covariates.py::ICE_AREA_THRESHOLD

### K11 · two climatologies fitted on different windows

- **What it looked like** — +0.861 K that looked like a product disagreement and was the baseline
- **How it was caught** — `qc.checks.two_routes`
- **The verdict owed** — the shared-baseline route agrees and the split-baseline route does not
- **The rule** — **Fit both climatologies on the same window, or the difference of anomalies measures the gap between the baselines, not between the products.**
- **Written down in** — decisions.md 2026-08-09

### K12 · TIRS delivered on the 30 m grid from a ~100 m instrument

- **What it looked like** — 3,223 'pixels' where the instrument gives 249 independent samples
- **How it was caught** — `qc.checks.grid_vs_instrument`
- **The verdict owed** — the resampled grid FAILS and a grid at the true footprint does not
- **The rule** — **Count on the instrument's true footprint, not the delivered grid; a resampled product offers more cells than it holds independent samples.**
- **Written down in** — decisions.md 2026-08-07

### K13 · a boundary table labelled UTM that is Jordan Transverse Mercator

- **What it looked like** — three candidate CRSs each put the Reserve in a different country
- **How it was caught** — `qc.checks.declared_crs`
- **The verdict owed** — the declared CRS FAILS the geometric check
- **The rule** — **A declared CRS is metadata, and metadata lies; transform the coordinates and check they land where the source says they do, never trust the label.**
- **Written down in** — decisions.md 2026-08-08

### K14 · 239 detached inland water bodies inflated a coastal strip 2.3x

- **What it looked like** — a hotel pool 6 km inland contributed its neighbourhood to a coastal statistic
- **How it was caught** — `qc.checks.two_routes`
- **The verdict owed** — two sensors disagreeing on pure geometry is flagged
- **The rule** — **When two sensors must agree on a purely geometric quantity, check that they do; the disagreement is the cheapest available test of a mask.**
- **Written down in** — decisions.md 2026-08-07

### K15 · a 1.8 km water mask deleted 61% of in-water records

- **What it looked like** — 22,145 reef-fish records called land; the output sounds like a reef with no fish
- **How it was caught** — `sources.water.mask_resolution_experiment`
- **The verdict owed** — the loss is measured against a finer mask and the deleted class is named
- **The rule** — **A mask must be finer than the coastal length-scale of the records it clips; measure what a coarse one deletes against a finer one, and name the class lost.**
- **Written down in** — decisions.md 2026-08-08

### K16 · CMR lists every granule twice from 2023 onward

- **What it looked like** — 5,239 granules for 3,653 days; a climatology double-weighted for three years
- **How it was caught** — an **invariant** — no callable enforcement point survived, so it is documented, not guarded
- **The verdict owed** — de-duplicating by granule name recovers one per day
- **The rule** — **A catalogue's count is not a coverage check; de-duplicate by identity before believing it, because a double-listed record double-weights everything downstream.**
- **Written down in** — findings-log.md §4 trap 3

### K17 · earthaccess.open() short-returns and zip() truncates in silence

- **What it looked like** — lost about a third of a decade with zero warnings and zero errors
- **How it was caught** — an **invariant** — no callable enforcement point survived, so it is documented, not guarded
- **The verdict owed** — requested against returned is compared, so a short return is visible
- **The rule** — **Compare requested against returned on every fetch; a short return that zip() silently truncates loses data with no error to catch it.**
- **Written down in** — findings-log.md §4 trap 4

### K18 · read failures folded into the rejected-on-criteria count

- **What it looked like** — a scene nobody could read looked like a scene that failed the criteria
- **How it was caught** — an **invariant** — no callable enforcement point survived, so it is documented, not guarded
- **The verdict owed** — usable, rejected and never-read stay three separate outcomes
- **The rule** — **Usable, rejected-on-criteria, and never-read are three outcomes; a scene nobody could read is not a scene that failed the criteria, and merging them fabricates a finding.**
- **Written down in** — decisions.md 2026-08-09; NUMBERS.md

### K19 · one CRW file, two date conventions

- **What it looked like** — header YYYY DD MM, rows YYYY MM DD; any day below 13 parses to a wrong date
- **How it was caught** — `sources.crw.parse_virtual_station`
- **The verdict owed** — the header is not parsed as an observation
- **The rule** — **Do not apply one date convention to a file that carries two; parse the data block only, and never read a header field as an observation.**
- **Written down in** — decisions.md 2026-08-08

### K20 · a one-signed departure from a co-located reference

- **What it looked like** — biofouling: monotone and accelerating until a cleaning event resets it
- **How it was caught** — `qc.checks.drift`
- **The verdict owed** — the drifting sensor is SUSPECT and the clean one is not
- **The rule** — **A monotone, one-signed departure from a co-located reference is drift, not weather; a trend test alone misses the signature — compare against the reference.**
- **Written down in** — qc/checks.py::drift

### K21 · a comparison that silently changed its own population

- **What it looked like** — a rerun gave 1,283 species against a published 1,061 and no record-field filter closed the gap, because the gap was spatial: ~5% of records sit outside the fine mask and were edge-clamped to a verdict on no evidence
- **How it was caught** — `sources.water.mask_resolution_experiment`
- **The verdict owed** — the comparison runs only where both masks have an opinion, and says how many it excluded
- **The rule** — **A null indicts the implementation as well as the hypothesis — and so does an IRREPRODUCIBILITY. Before concluding a number cannot be re-derived, prove the rerun measures the same population; 'no filter on any field explains it' is not proof when the filter is spatial.**
- **Written down in** — findings-log.md §4 trap 12

### K22 · a boundary reset no level comparison can see

- **What it looked like** — the NMP Secchi record climbs ~2 m inside each era and resets -1.97 m between them; era means end 0.01 m apart over fifteen years and era_step returned 'no detectable step' on BOTH statistics
- **How it was caught** — `qc.checks.era_boundary`
- **The verdict owed** — the level test stays quiet and the boundary test FAILS — two shapes, two tests
- **The rule** — **A null indicts the implementation — and an implementation that cannot REPRESENT a class of artefact returns a null for every instance of it. That is incompleteness in the test battery, not a bug, and it keeps producing confident negatives until the battery covers the shape.**
- **Written down in** — findings-log.md §4 trap 13

---

Generated by `python -m aqaba_chl.qc.record --write` on 2026-08-10, from `aqaba_chl/qc/known_answers.py` (22 cases). Re-run to regenerate — this file is never edited by hand.

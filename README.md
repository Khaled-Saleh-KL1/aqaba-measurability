# Gulf of Aqaba — what a satellite can and cannot measure over this water

**Where this is.** The Gulf of Aqaba is the eastern arm at the northern tip of the Red Sea — a rift
basin between desert coasts, **5–25 km wide** ([RESULTS.md](RESULTS.md) §1.8), with Egypt, Israel,
Jordan and Saudi Arabia on its shores; this work covers the northern head of it, **34.60–35.05 °E
by 29.00–29.55 °N** (`aqaba_chl/config.py`, `GOA_NORTH`). It is worth measuring because coral reefs
fringe the shore here, inside Jordan's gazetted — written into law — **Aqaba Marine Reserve**, a
**2.713 km²** marine band over 7 km of coast ([NUMBERS.md](NUMBERS.md), the scope convention), next
to a working port, a shoreline dredged and reclaimed for forty years, and a coast where a
desalination plant will discharge before anyone has frozen a pre-discharge baseline
([deliverables/discharge/](deliverables/discharge/discharge_baseline.md)).

A multi-source measurement and quality-control layer for that water, written for the people who
have to decide what to monitor and what to pay for: ASEZA and Jordan's 2027–2030 management plan,
and anyone pricing a contract that settles on a measured index. Five people, nine days, 180 commits
(2026-08-02 → 2026-08-10). It set out to forecast chlorophyll. It shipped one — a **7-day** forecast
that beats the seasonal average at every lead — and then spent most of those nine days measuring
what **cannot** be measured from space over this water, proving each closure with a number and a
named alternative instrument.

What is in it: **14 data sources probed** for coverage, licence and fitness
(`python -m aqaba_chl.sources.inventory` — 11 ok, 1 empty, 2 blocked); a **24-year satellite
chlorophyll record**, 2002-01-01 → 2025-12-31, 8,766 days, of which **2,713 (31.0%) are observed**;
and a Landsat thermal archive — **42 years available in archive, 13 processed at 100 m**, 1,452
usable scenes, 1984-04-15 → 2026-07-24.

## Read this before the numbers

**The distinction is the predictor, not only the horizon — three documents here read as if they
disagree.** What works is **shrunk persistence**: take chlorophyll's own most recent observation,
subtract the seasonal average to leave an anomaly, multiply that anomaly by a slope below 1 fitted
on the *other* years — that multiplication is the shrinkage — and add it back, so a stale reading is
trusted less the older it is and a badly-fitted one collapses toward the climatology rather than
away from it. At **1–7 days** that scores **+0.270** at lead 1 falling to **+0.085** at lead 7, no
confidence interval touching zero ([NUMBERS.md](NUMBERS.md) §1, §1a).

What fails is predicting chlorophyll **from SST**, and it fails at all three timescales this project
tested it at: **daily**, |r| ≤ 0.09 at Aqaba (−0.088, p = 0.096, n = 361) with no basin above 0.22;
**weekly**, where the re-scored SST → chlorophyll product is **−0.008**, indistinguishable from
zero; and **between years**, where a permutation test that rebuilds the month search inside 2,000
shuffles moved Aqaba from p = 0.0035 to **p = 0.115** ([FINDINGS.md](FINDINGS.md) §3,
[RESULTS.md](RESULTS.md) §2.8; the three scales are named together in
[docs/briefs/closing-brief.md](docs/briefs/closing-brief.md) §1). So a daily-horizon kill does
exist in this repository — it kills SST as the predictor, not the shipped forecast, which predicts
chlorophyll from chlorophyll. The round-two **NO-GO** at the bottom of this page is a literature
verdict on a skillful **1–4 week** chlorophyll forecast, and
[docs/record/findings-log.md](docs/record/findings-log.md) §1 row 2 still carries the wider sentence
*"Daily/weekly chlorophyll forecasting is impossible here"* — dated 2026-08-05, before the estimator
was rebuilt with shrinkage ([RESULTS.md](RESULTS.md) §2.3).

⚠ **The shipped estimator has never been scored past lead 7.** NUMBERS §1 and §1a stop at 7 days,
so nothing here measures the shipped product at 1–4 weeks in either direction. The −0.008 is a
different predictor, and must not be read as the shipped forecast tested at a longer lead.

**What "skill" means here.** Skill is `1 − ΣSSE / ΣSSE_clim`, where **SSE** is the **sum of squared
errors** over every scored day, against a **day-of-year climatology**:
the average for that calendar day across the record, fitted without the year being scored. **0**
means you matched the seasonal average, **above 0** means you beat it, **below 0** means you would
have done better saying nothing. It is not a percentage and it is not a correlation — a correlation
can improve while skill gets worse, and in this project it did ([FINDINGS.md](FINDINGS.md) §1).
Every skill figure here is the pooled ratio over all 24 years (estimand **B**), never the mean of 24
annual scores. ⚠ The retired **−11.4%** headline was a percentage that was never on this scale and
that **no command ever printed** — see [the rule](#the-rule-and-why-it-exists).

## What was found

### What works

- **A 7-day chlorophyll forecast that beats the seasonal average at every lead.** Skill **+0.270**
  at day 1 falling to **+0.085** at day 7; year-blocked 95% intervals **[+0.177, +0.350]** at day 1
  and **[+0.034, +0.126]** at day 7, and **no interval at any lead touches zero**; positive in
  **21 of 24 years** at day 1 and **19 of 24** at day 7, never fewer than 19, sign test
  **p ≤ 0.0066** at every lead. ⚠ Those last two qualifiers are the ones that weaken when the
  command is re-run on the extended store — lead 6 drops to 18/25 years and p = 0.0433 — see the
  drift box in [NUMBERS.md](NUMBERS.md) §1 and *Known defects* below. Its uncertainty bands are calibrated rather than decorative — 77.8%
  of actuals inside a nominal 80% band, 94.3% inside 95% — and on a calendar day the product is
  **31.9% observation · 64.8% persistence · 3.3% climatology-only**. (NUMBERS §1, §1a —
  `python -m aqaba_chl.skill_estimand`; the artefact is
  [deliverables/nowcast/](deliverables/nowcast/nowcast_validation.md).) ⚠ **Those digits were
  computed on a store that has since moved.** Commit `a324393` ran the gridded store forward to
  2026-08-10, so the same command today reads 8,988 days over 25 years and prints **+0.266** at
  lead 1 and **+0.083** at lead 7 — still positive at every lead, still no interval touching zero.
  The published column stays canonical as the dated, seeded record; the drift is disclosed in the
  *store has moved* box at the top of [NUMBERS.md](NUMBERS.md) §1. ⚠ **+0.085 at day 7 is an
  8% error reduction against the seasonal average — real, blocked and small.** The project's own
  standing instruction is *do not promise 7 days in external material; report the number*
  (RESULTS §2.3), and lead 1 on a day the satellite looked yesterday is gap-filling, not foresight.
- **Reef-scale thermal mapping is supported.** Per-pixel spatial noise **0.112 K** (`GULF`
  open-water patch) against **1.283 K** of within-scene spatial structure over the 84.9 km²
  coastal stretch box (`BOX`, thirty times the gazetted Reserve and never a Reserve
  denominator): **11.5×**, a lower bound. (Absolute accuracy against
  in-situ casts is a separate 1.386 K, bias −0.187 K, spanning zero — the map resolves *differences*
  far better than it pins down an absolute temperature.)

### What was closed, and why a closure is the product

A parametric contract — one that pays out when a measured index crosses a line, rather than on an
assessed loss — does not need a forecast. It needs a statement of **basis risk**: *how far the index
can drift from the loss it is meant to stand for* ([FINDINGS.md](FINDINGS.md) §3). Each closure
below is a measured bound on that drift, and each names the instrument that would answer the
question instead.

> *The negative results are the product: basis-risk analytics.* —
> [docs/record/findings-log.md](docs/record/findings-log.md)
>
> *They are results, not gaps. Each names a measured reason a satellite cannot answer that question
> over this water, and the instrument that can.* —
> [deliverables/scorecard/nine_priorities.md](deliverables/scorecard/nine_priorities.md)

- **Oil is invisible here.** Two confirmed dated spills exist (NUMBERS §4c); the only one with a
  published size, in 2022, was **700 m²** — 26.5 m across, **143× below** the smallest feature
  Sentinel-1 can resolve.
- **Depth is unobtainable for free.** ICESat-2 ATL24 reports **53 granules** — the archive's file
  units — over Aqaba across 4 satellite ground tracks, and **0 bathymetry photons inside the
  area of interest**. Nearest retained photon: **133 km**.
- **A thermal-refugia map that passes every check and is still wrong.** Spatial variation
  **0.620 K** against a 0.0048 K floor; odd-year and even-year maps correlate at **r = 0.999** over
  142 cells. Then the confound written into the pre-registration — the hypothesis and its kill
  criteria, filed before any scene was opened: mean anomaly against distance from shore,
  **rho = −0.705, p = 1.2e-22, −0.578 K per 100 m**. A 100 m satellite pixel sitting 100 m from a
  hot desert coast.
- **A clean flag table is not fitness.** 15 streams are registered in the QC layer; **2 of 15 score
  a CLEAN flag table** — every automated quality flag passing — **and are still NOT FIT** for what
  they were brought into this project to do.
- **Landsat sensors disagree with each other by more than their own noise.** Between the two thermal
  instrument generations — ETM+ before 2013, TIRS after — ETM+ − TIRS = **−0.811 K**,
  CI [−1.081, −0.556], roughly 7× the 0.112 K per-pixel floor, and a 0.8 K step anyone crossing 2013
  must correct. Uncorrected, the share of scenes above the day-of-year 90th percentile — the
  marine-heatwave threshold — reads 21.1% instead of 37.8%.
- **Four fifths of Jordan's gazetted marine reserve is unmapped by the reference global product.**
  The Allen Coral Atlas covers **0.538 km² = 19.8%** of the 2.713 km² gazetted band, and its
  seagrass layer over the entire Jordanian coast is **2 polygons, 800 m²**.
- **A national monitoring record carries two undocumented instrument breaks.** Fluorescence falls
  **5.925 → 0.077** (76.9× down) while bottle chlorophyll over the *identical casts* goes
  0.219 → 0.294 — slightly up. Breaks like that manufacture significance.
- **22 documented silent failures** — data that was finite, plausible and wrong. 19 reach live
  guarded code in `tests/test_known_answers.py`, and **4 were found in this project's own QC layer**.

Against Jordan's nine stated monitoring priorities: **3 delivered · 1 chronology · 5 closed with a
measured mechanism**, two of those five physical rather than technical. The full ledger — positives,
negatives, retractions and the method rules — is [FINDINGS.md](FINDINGS.md).

## Run it

```bash
git clone https://github.com/Khaled-Saleh-KL1/aqaba-measurability.git
cd aqaba-measurability
make install                      # creates .venv (uv, pip fallback), installs core + dev
make test                         # 447 passed, 18 skipped, ~23 s
make fixture                      # prints the synthetic fixture
python -m aqaba_chl.demo --write  # writes docs/mvp-demo.html — every number read from NUMBERS.md
python -m aqaba_chl.site --build  # builds site/ (gitignored) — 44 pages from 36 markdown artefacts
```

No credentials are needed for any of that. Then open
[`docs/mvp-demo.html`](docs/mvp-demo.html) in a browser — **the measurement layer on one page, not
the forecast**: what this project originated, what an independent route said about it, what quality
control rejected, and what survived. 1.3 MB, four figures embedded as data URLs, no network and
nothing installed. The 7-day nowcast sits on top of that layer and is not on that page; it is in
[NUMBERS.md](NUMBERS.md) §1 and [FINDINGS.md](FINDINGS.md) §2, which is where the page's own lede
sends you. The 36 artefacts the site is built from are 18 markdown files under `deliverables/`, the
17 generated pages under `docs/qc/` — 15 streams, a summary and an index — and the source inventory;
`deliverables/` also carries 12 CSVs beside those markdown files, so `git ls-files deliverables/`
returns **30 tracked files — 29 artefacts and one index**.

`make fixture` prints `{'time': 1096, 'lat': 12, 'lon': 12}`, null fraction `0.723`, 662 days with
no data — and the 72% null fraction is the finding, not a defect in the fixture. It is what an
ocean-colour record — chlorophyll estimated from the colour of the sea surface — over a narrow
desert gulf actually looks like.

`make install` gives core + dev only, which is why 18 tests skip: they need the optional extras —
`qc` = ioos_qc and marineHeatWaves (7 skips), `geo` = pyproj (5), `insitu` = xlrd (3),
`app` = matplotlib (2), `ingest` = earthaccess (1). `pip install -e
".[dev,geo,qc,insitu,app,ingest]"` clears all 18, and `pytest -rs` prints each skip with the import
it wants ([tests/README.md](tests/README.md)). Re-ingesting raw satellite data needs `[ingest]`
**plus** NASA Earthdata, Copernicus Marine and CDS credentials, which are never in this repository —
and the 13 GB of source bytes those commands read are gitignored, so the analysis commands in
`NUMBERS.md` are documented rather than runnable on a bare clone.

## The rule, and why it exists

> *A number is real only if a command prints it. One headline in this project lived in four
> markdown files and no code. If a figure is not below with a command beside it, do not quote it.*
> — [NUMBERS.md](NUMBERS.md)

It is partly mechanically enforced: `tests/test_claims.py` walks every tracked `*.md` file and
fails the build on eleven forbidden claim shapes, each carrying its required replacement wording.

For most of this project the headline was that a weekly chlorophyll forecast scored **−11.4%** — a
figure that appears in four markdown files and in **no script, no JSON output and no commit in the
history of anything**. Its sign was an estimator artefact, and so was a same-afternoon kill of the
medium-range layer (leads 2 to 7 at **−0.038 down to −0.426**, monotonically worse, on the 10-year
store — [RESULTS.md](RESULTS.md) §2.2): both came from copying the last satellite reading forward
unchanged, which for a source correlated
`r` with the truth scores `2r − 1` — negative for *any* r below 0.5, whether or not information
exists — while shrinking it by `r` scores `r²`, which is never negative. Rebuilt with shrinkage the
medium range is alive at **+0.085 at day 7**, and the weekly headline re-scores to **−0.008**: the
verdict on a weekly product did not change, the sentence did — *no useful weekly skill*, not *worse
than nothing*.

The algebra, the three separate ways the −11.4 was wrong, and the retraction are in
[FINDINGS.md](FINDINGS.md) §4; the derivations are [RESULTS.md](RESULTS.md) §2.2, §2.3 and §2.8, and
the figure is formally retired in [NUMBERS.md](NUMBERS.md) §6. That is where the rule above came
from.

## The map

| Path | What is in it |
| --- | --- |
| [FINDINGS.md](FINDINGS.md) | Everything that was found — established, negative, retracted. Five minutes |
| [NUMBERS.md](NUMBERS.md) | One canonical value per figure, with the command that prints it. §6 lists the retired figures |
| [RESULTS.md](RESULTS.md) | The append-only lab notebook — 33 dated experiments, including the reversals |
| [CONTRIBUTING.md](CONTRIBUTING.md) | The engineering standard: the layering rule and the invariants that fail **silently** |
| [aqaba_chl/](aqaba_chl/README.md) | The package — 17 subpackages, one per variable or layer |
| [tests/](tests/README.md) | 32 test modules, including the claim guard and the known-answer catalogue |
| [deliverables/](deliverables/README.md) | 17 generated markdown artefacts plus 12 CSVs — 29 artefacts, 30 tracked files with the index; nothing is written without its command, scope, provenance tier and fitness verdict |
| [docs/](docs/README.md) | The paper trail: research, briefs, 8 pre-registrations, the decision log, 15 generated reliability pages plus a summary and an index |
| [reports/](reports/README.md) | Hand-written analysis from the chlorophyll era, kept for the record |
| [data/](data/README.md) | 21 tracked files, 9,098,693 bytes (8.7 MiB) of analysis output; 13 GB of source bytes ignored |
| [scripts/](scripts/README.md) | 4 acquisition helpers |
| [models/](models/README.md) · [logs/](logs/README.md) | Placeholders — run outputs, gitignored |
| `.github/` | One CI job: `pip install -e ".[dev,geo]"`, lint, pytest |

## Honest status

**Finished.** The 7-day chlorophyll forecast is scored, year-blocked and calibrated — **+0.270** at
lead 1 to **+0.085** at lead 7, no interval touching zero — and published with its per-lead table,
its paired comparison and its fitness verdict as
[deliverables/nowcast/nowcast_validation.md](deliverables/nowcast/nowcast_validation.md).
⚠ That verdict is **FIT for judging whether the nowcast beats climatology, NOT FIT for operational
use** until forecasts are archived at issue time; the daily run loop is deferred, so what is
finished is the validated method, not a service. So is the measurement layer: 14 sources probed, 15
streams registered with a generated reliability page each, 17 deliverables, and a static site built
only from artefacts that already exist. The generated pre-registration archive records
**6 registrations — 5 hypotheses killed under criteria written before the run, and 1 kill reversed
when the implementation turned out to be at fault**.

**Unfinished.** The Streamlit dashboard planned as workstream E was never built; the static site
generator (`aqaba_chl/site/`) took its place, and the two empty placeholder packages that promised
it were removed on 2026-08-18. No CRPS — the
continuous ranked probability score, the standard scoring rule for a probabilistic forecast — is
computed anywhere: every skill figure here is a pooled squared-error ratio against day-of-year
climatology.

**Known open defects.**

- The permutation test that justified raising the persistence cap — how many days an old observation
  may still be used — **from 1 day to 3** printed **p = 0.0005** (observed +0.0838 against a null of
  −0.214 ± 0.050 over 2,000 shuffles, [RESULTS.md](RESULTS.md) §2.1) from a scratchpad file that was
  lost. That test justified 1 → 3 and nothing beyond it; the cap the product ships with is **14**,
  set separately at the plateau of a lead-1 skill-against-cap sweep on the 24-year store
  (`aqaba_chl/nowcast.py`, `PERSISTENCE_MAX_AGE_D`). `aqaba_chl/permutation.py` does not exist, so
  the p-value cannot currently be re-run — this repository bans quoting numbers without commands,
  and quotes one. The self-audit is
  [docs/record/systemization-audit.md](docs/record/systemization-audit.md).
- **The coverage metric is unreconciled.** Aqaba reads 65% on a usable-day basis, ~18% on a
  valid-pixel basis, 31.9% on MODIS L3 days. All defensible, all different. Pick one before it goes
  in a contract ([docs/record/findings-log.md](docs/record/findings-log.md) §6).
- 18 of 465 tests skip without the optional extras.
- The commercially relevant question — can you beat the base rate on chlorophyll exceeding its 90th
  percentile within 7 days? — was scoped from the start and is still unrun. Live parametric products
  trigger on *high* chlorophyll, blooms; this project studied the *low* tail, decline. ⚠ Nothing
  here has earned a verdict on the other tail: **do not tell a bloom underwriter that weekly
  triggers do not work** ([FINDINGS.md](FINDINGS.md) §7).

## Known defects — the rule applied to itself

*A number is real only if a command prints it* is this repository's first rule. Turned on the
repository it catches the six below, all live in the tree today. Publishing them is cheaper than
being caught by them; [FINDINGS.md](FINDINGS.md) §7 numbers all six and gives the full account.

- **The §1 headline no longer reproduces.** **+0.270** / **+0.085** were scored on the 24-year
  store; commit `a324393` ran it forward, so the documented command now prints **+0.266** / **+0.083**
  over 25 years. Conclusion unchanged, digits drifted — disclosed in [NUMBERS.md](NUMBERS.md) §1,
  and re-scoring §1 on the extended store is open.
- **The flagship deliverable types its own headline.** `aqaba_chl/deliverables/nowcast.py` holds the
  skill row as the module constants `SKILL_B` and `COPIED` while the artefact footer says none of it
  is typed in — a headline living in a file rather than in a computation, inside the deliverable for
  the headline product.
- **Its basis table is the retired run.** Computed from `verification_log_full.parquet`, which
  NUMBERS §1 bans scoring from, so
  [the artefact](deliverables/nowcast/nowcast_validation.md) prints **72.8% climatology** against the
  shipped system's **3.3%**.
- **An artefact is named for a number it does not contain.**
  `deliverables/nowcast/nowcast_skill_by_lead.csv` is named *skill by lead* and holds `lead_days,rows`
  — 2,713 on every row, the log's row count, not skill.
- **Four results have no producing command.** The permutation test behind **p = 0.0005** has no script — there
  is no `aqaba_chl/permutation.py` — and three tracked JSONs under `data/processed/`
  (`trend_analysis`, `subsurface_analysis`, `rarefaction`) are written by no command in the tree
  ([data/README.md](data/README.md)).
- **A dependency bound went stale silently.** `ioos_qc` 3.0 dropped `location_test`'s `bbox`
  argument, so `python -m aqaba_chl.qc.report --write` — the command stamped on all 17 generated QC
  pages — failed with `TypeError` and wrote nothing. Now pinned `<3`. The QC layer is what this
  repository sells, and its regeneration command was dead behind a bound nobody was watching.

## How this project changed its mind

Round-two research returned NO-GO on a skillful **1–4 week** chlorophyll forecast — the verdict
named at the top of this page, not the 1–7 day product. The team then measured it rather than
citing it, and found the
*reason* everyone had been repeating was wrong: "the calendar already explains chlorophyll, so there
is no headroom." Measured out-of-sample, day-of-year climatology explains **0.111** of raw
chlorophyll variance — about 11% — and **0.628** on the log scale the skill scores divide by. Same
conclusion, opposite reason: daily chlorophyll is not already-known, it is largely unpredictable —
and the shipped 1–7 day product recovers a real but small part of what is left, from chlorophyll's
own persistence rather than from SST.
The chlorophyll-era pages are kept under banners in
[docs/archive/chlorophyll-era-pages/](docs/archive/chlorophyll-era-pages/README.md) and
[reports/archive/](reports/archive/README.md), because a superseded premise stays on the record.

## Licence and data

Code is MIT — see [LICENSE](LICENSE). The data are not ours, and their terms are not uniform even
within one record: the 1985–2002 span of the NOAA Coral Reef Watch series is UK Met Office OSTIA,
**academic research only**. Every source's terms are in [DATA-LICENSE.md](DATA-LICENSE.md). Read it
before anything here is used commercially.

⚠ **Work using the in-situ record must acknowledge the Israel National Monitoring Program in the
Gulf of Eilat** — תוכנית הניטור הלאומית של ישראל במפרץ אילת. The licence is recorded as *"free use;
acknowledgement required — confirmed, quoted"* in
[reports/c1_nmp_access.md](reports/c1_nmp_access.md), and the obligation is stated in
[reports/aqaba_analysis.md](reports/aqaba_analysis.md). It is not optional.

## Credit

Built in nine days by five people: Ezz, Hamzeh, Khaled, Mahmoud and Yaman. The task files each
person worked from are kept, unedited, in [docs/archive/tasks/](docs/archive/tasks/README.md).

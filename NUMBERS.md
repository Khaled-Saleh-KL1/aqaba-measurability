# NUMBERS — the canonical value of every quotable figure, and the command that prints it

> **Status:** current · **Opened:** 2026-08-07
> **Owns:** the **canonical** value of every quotable figure — one value per figure, its source command, and what is retired. **This file is the register; where it and any other document disagree on a value, this one is right and the other is a bug.**
> **Does not own:** the derivations, the samples and the dated run log ([RESULTS.md](RESULTS.md)), the reasoning ([docs/record/decisions.md](docs/record/decisions.md)).

**The rule this file exists to enforce:** *a number is real only if a command prints it.* One
headline in this project lived in four markdown files and no code. If a figure is not below with
a command beside it, do not quote it.

**Where to go instead.** This is a register, not a read-through: it answers *what is the value and
what prints it*, one row at a time.

- [FINDINGS.md](FINDINGS.md) — what the project established, in prose, including what it retracted.
  Start here if you have not read anything else.
- [RESULTS.md](RESULTS.md) — the derivation behind each row: how it was computed, on what date, and
  what was tried first. Rows below cite it by section number.
- [README.md](README.md) — what the repository is, and how to run any of these commands yourself.

## ⚠ The scope convention — added 2026-08-08, and it is load-bearing

Three different regions have all been called "the Reserve" in this project. **Every spatial figure
below now carries its scope in a `scope` column, and a figure without one is a bug.**

| tag | region | area | what it is |
|---|---|---|---|
| **`RESERVE`** | gazetted Aqaba Marine Reserve, **marine band** | **2.713 km²** | 350 m seaward of the waterline over the gazetted 7 km. The legal property. Use for seafloor questions |
| **`CORRIDOR`** | gazetted Reserve, **whole corridor** | **3.03 km²** | the band plus 50 m of land. Use for **shoreline** questions — a conversion happens *at* the waterline and straddles it |
| **`BOX`** | `coastal.composites.RESERVE` stretch box | **84.9 km²** | a bounding box over the coastal *stretch*. Correct for scene censuses and strip statistics; **30× the property** and never a Reserve denominator |
| **`GULF`** | open water / whole AOI | varies | anything measured over the basin rather than the property |

**Why this exists:** Gate B1 reported 249 pure-water TIRS pixels "inside the Reserve" against a
region larger than the entire gazetted marine area, and Gate D1 reported 0.229 km² of conversion
"inside the Reserve buffer" against the 84.9 km² box. Both are corrected below. ⚠ **The two
corrections go in opposite directions** — B1's overcounted, while D1's *metric 2* was diluted by
the box and reads *higher* on the gazetted corridor. There is no single correction factor, which
is why the scope must be stated rather than adjusted for.

---

## 1 · Chlorophyll — the short-range forecast

⚠ **The estimand, added 2026-08-08 and load-bearing.** Every skill figure below is the **pooled**
ratio `1 − ΣSSE / ΣSSE_clim` over all 24 years (estimand **B**), not the mean of 24 annual scores
(estimand **A**). B is variance-weighted, so the loud years carry more of it. The two differ by
0.020–0.030 at leads 1–3 and by under 0.005 beyond; **A is the typical year, B is the headline**.
[RESULTS.md §2.27a](RESULTS.md) reports both at every lead. A skill number here without an estimand
is a bug.

⚠ **All figures are on the 24-year store**, so every command below needs
`--zarr data/processed/goa_gridded_full.zarr`; `verification`'s default is the 10-year store.

⚠ **That store is gitignored** (`.gitignore:9` is `data/**`), so it does not arrive with a clone and
**the §1 commands do not run on a bare one** — they are documented rather than runnable until you
rebuild it, which needs the `[ingest]` extra and NASA Earthdata credentials. [README.md](README.md)
*Run it* and [data/README.md](data/README.md) give the rebuild. What does run on a bare clone with no
credentials is the *Run it* block itself: `make test`, `make fixture`, `python -m aqaba_chl.demo
--write` and `python -m aqaba_chl.site --build`.

⚠ **`data/processed/verification_log_full.parquet` is PRE-shrinkage — never score from it.** It
gives +0.119 at lead 1 and 0.000 at leads 4–7 (retired `cap = 3`). Regenerate from the zarr.

⚠⚠ **THE STORE HAS MOVED UNDER THESE FIGURES — added 2026-08-17, and read it before quoting §1.**
Every value in this section was computed on 2026-08-08 against a store spanning
**2002-01-01 → 2025-12-31, 8,766 days, 2,713 observed, 24 years**. Commit `a324393` then ran the
gridded store forward to the record's edge, so the same command today reads
**2002-01-01 → 2026-08-10, 8,988 days, 2,740 observed, 25 years** and prints:

| Figure | Published (24-year store) | Re-run 2026-08-17 (25-year store) |
|---|---|---|
| Skill, lead 1 (estimand B) | **+0.270**, CI [+0.177, +0.350], 21/24 | **+0.266**, CI [+0.178, +0.347], 22/25 |
| Skill, lead 7 (estimand B) | **+0.085**, CI [+0.034, +0.126], 19/24 | **+0.083**, CI [+0.032, +0.123], 19/25 |

**The conclusion is unchanged, but two published qualifiers are not.** On the extended store skill
is still positive at every lead and no interval touches zero. What does *not* survive is the
strength of the sign test: the published column reports **p ≤ 0.0066 at every lead** and *never
fewer than 19 of 24 years positive*, whereas the 25-year run prints **lead 6 at 18/25 years, sign
test p = 0.0433**, and lead 7 at p = 0.0146. Both still clear 0.05, but the margin at the long leads
is materially thinner than the published figures imply, and a reader who re-runs will see that.

The *values* have drifted, so a reader who runs the command will not see the published digits. Both
are correct against the store they were run on; the published column is the dated, seeded record and
is what this file quotes.

This is the canonical-number rule catching its own register: a figure is real only if a command
prints it, and this one now prints something slightly different. Re-scoring §1 on the extended
store, and restating it once with its new span, is open work — see
[FINDINGS.md](FINDINGS.md) §7.

| Figure | Value | Command |
|---|---|---|
| Record span | 2002-01-01 → 2025-12-31, 8,766 days | `python -m aqaba_chl.verification --report --zarr data/processed/goa_gridded_full.zarr` |
| Days observed | 2,713 (**31.0%**) | as above |
| Median revisit gap | **2 d** (mean 3.16) | as above |
| Anomaly memory, e-folding | **~5 d** (+0.755 @1d, +0.301 @7d, +0.241 @14d) | as above |
| Climatology R² (log, LOYO) — **the skill baseline** | **0.628** | as above |
| Skill vs climatology, lead 1 (**estimand B**) | **+0.270** | as above |
| Skill, lead 7 (**estimand B**) | **+0.085** | as above |
| Interval calibration | 77.8% @ nominal 80%, 94.3% @ 95% | as above |
| Day census | 31.9% observation / 64.8% persistence / **3.3% climatology-only** | as above |

### 1a · Skill, both estimands, with intervals — every lead

⚠ **The CIs below had no source command until 2026-08-08.** They were produced by an uncommitted
run on 2026-08-06; `verification --report` prints no bootstrap. The values were right and are
unchanged, but were never quotable under this file's rule. Every row now regenerates.

| Figure | Value | Command |
|---|---|---|
| **Estimand B (reported), leads 1–7** | +0.270 / +0.210 / +0.152 / +0.104 / +0.088 / +0.086 / +0.085 | `python -m aqaba_chl.skill_estimand` |
| **Estimand A (mean of 24 years), leads 1–7** | +0.250 / +0.187 / +0.122 / +0.100 / +0.091 / +0.085 / +0.083 | as above |
| Year-blocked 95% CI, lead 1 | **[+0.177, +0.350]** (was published as [+0.175, +0.352]) | as above |
| Year-blocked 95% CI, lead 2 | **[+0.116, +0.295]** — *new, no interval existed* | as above |
| Year-blocked 95% CI, lead 3 | **[+0.057, +0.238]** | as above |
| Year-blocked 95% CI, lead 4 | **[+0.036, +0.158]** — *new* | as above |
| Year-blocked 95% CI, lead 5 | **[+0.028, +0.136]** | as above |
| Year-blocked 95% CI, lead 6 | **[+0.031, +0.128]** — *new* | as above |
| Year-blocked 95% CI, lead 7 | **[+0.034, +0.126]** | as above |
| Years with positive skill, leads 1–7 | 21 / 21 / 19 / 21 / 20 / 19 / 19 of 24 — sign test **p ≤ 0.0066** at every lead | as above |
| Bootstrap settings | **5,000 draws, seed 20260808**, resampling *years* and re-dividing inside each draw | as above |
| Monte-Carlo error on any CI bound | **±0.002** (measured: leads 0 and 1 are the same rows on two streams) | as above |
| ⚠ CI from resampling *annual scores* — **do not quote for a pooled headline** | lead 1 [+0.186, +0.311] — a third too narrow | as above |

### 1b · Shrunk vs copied-forward, paired within year

| Figure | Value | Command |
|---|---|---|
| Copied-forward skill, leads 1–7 | +0.053 / −0.110 / −0.252 / −0.398 / −0.356 / −0.318 / −0.270 | `python -m aqaba_chl.skill_estimand` |
| **Paired delta (shrunk − copied), leads 1–7** | +0.217 / +0.320 / +0.404 / +0.502 / +0.444 / +0.404 / +0.355 | as above |
| Delta 95% CI, lead 1 / lead 7 | **[+0.076, +0.375]** / **[+0.182, +0.608]** — excludes zero at every lead | as above |
| Years shrinking beat copying | 22 / 22 / 20 / 22 / 22 / 19 / 19 of 24 — sign test **p ≤ 0.0066** | as above |
| Pairing guarantee | same days, same source, same gap — **asserted, raises otherwise** | `skill_estimand.pair` |

### 1c · The three shrinkages — three different fitting protocols, do not assume one from another

| Shrinkage | Protocol | Spread / leakage | Command |
|---|---|---|---|
| **Persistence cap** (a discrete choice) | **nested LOYO** — chosen on the other years | **+0.084 nested vs +0.123 tuned on all years → 0.039 measured selection bias** | [RESULTS.md §2.1](RESULTS.md) |
| **OLCI β** (a slope) | **per held-out year**, 9 folds | 0.266–0.324; ≥657 matched days/fold | `python -m aqaba_chl.olci` |
| **Gap β** (a slope) — *the lead curve's* | **per held-out year, 24 folds, on the other 23** — protocol (ii) | **no leakage to report; the in-sample variant was never run** | `python -m aqaba_chl.skill_estimand` |
| Gap β across folds, gap 1 d / 7 d / 14 d | per held-out year, 24 folds | **0.623–0.636** / **0.257–0.307** / **0.150–0.295** (means 0.631 / 0.289 / 0.236) | as above |
| Effective β per lead, 1 / 4 / 7 | the gap-fits a lead actually mixes | 0.469 / 0.279 / 0.291; across-fold 0.441–0.498 / 0.239–0.300 / 0.243–0.307 | as above |
| ⚠ β is indexed by **gap, not lead** | there is no per-lead coefficient in the codebase | a lead consumes a *mixture* of gap-fits, ages `L` to 14 d | — |

### 1d · Leave-today-out at lead 1 — audited, not assumed

| Figure | Value | Command |
|---|---|---|
| Lead-1 rows using a source dated **on or after** the target day | **0** of 2,687 persistence rows | `python -m aqaba_chl.skill_estimand` |
| Minimum source-to-target gap | **1 day** (max 14) | as above |
| **Lead 0 scored bit-identically to lead 1** | **True** — the sharp check, since lead 0 is where a leak would show | as above |
| ⚠ Applies to the **MODIS-only** configuration | §2.4's OLCI runs deliberately allow a *second* sensor to read the target date, and are reported at lead 0 | — |

## 2 · Underwater light (Kd) — Variable A

| Figure | Value | Command |
|---|---|---|
| Secchi readings | **1,194**, 8 stations, 2004–2018 | `python -m aqaba_chl.light.gate_a1` |
| Secchi median / IQR | **24.0 m / 6.0 m (25% of median)** | as above |
| Secchi range | 4 – 42 m | as above |
| Seasonal amplitude | 4.2 m (clearest Oct, murkiest Mar) | as above |
| ⛔ **RETIRED 2026-08-10 — never quote** | ~~+0.25 m/yr clearing trend~~ — no command computed it, and the record contradicts it | — |
| Clearing trend, pooled fit — **Eilat stations** | **+0.066 m/yr** — no clearing demonstrated | `python -m aqaba_chl.deliverables.clarity --write` |
| ⚠ Secchi reset at the 2011 observer boundary — **Eilat stations** | **−1.97 m**, against within-era rises of +2.3 m and +1.7 m | as above |
| ⚠ Secchi era means, 15 years apart — **Eilat stations** | **24.22 m vs 24.21 m** — 0.01 m apart | as above |
| Secchi ↔ chlorophyll correlation | **−0.125 (p = 0.70)** — *not* a chlorophyll proxy | as above |
| ⚠ Usable **Kd** matchups | **12** at one station (54 was a chlorophyll-based overestimate) | `python -m aqaba_chl.light.gate_a3` |
| Kd(490) observed range vs the seawater floor | **0.023–0.050 m⁻¹** against pure water ~0.017 — retrieval uncertainty (±30–40%) spans the range | `python -m aqaba_chl.light.gate_a3` |
| Kd trend, basin, 2004–2018 | **+1.07e−05 m⁻¹/yr**, CI [−3.44e−04, +3.32e−04] — **null, underpowered** | `python -m aqaba_chl.light.kd_trend` |
| Kd trend detectability | expected −2.87e−04 is **0.43×** the 80%-power threshold | as above |
| Kd → Secchi skill vs climatology | **−1.43** (box: −2.98) → **Layer 1 only** | as above |
| ⚠ Pseudo-replicated Secchi count — **do not quote** | ~~316~~ | — |
| ⚠ Projected Kd matchups — **do not quote** | ~~54~~ | — |

## 3 · Sea temperature — Variable B

| Figure | Value | scope | Command |
|---|---|---|---|
| **Pure-water TIRS cells in the Reserve** | **233** at 100 m | `RESERVE` | `python -m aqaba_chl.thermal.gate_b1` |
| ⚠ ~~249~~ — **superseded 2026-08-08**, boundary approximation | ~~249~~ (1.07× overcount) | ~~approx~~ | as above |
| Arithmetic ceiling at 100 m before land exclusion | **281** cells on this gate's own mask | `RESERVE` | as above |
| Reserve water area, this gate's single-scene mask | **2.806 km²** | `RESERVE` | as above |
| ⚠ …the same polygon on a 3-yr NDWI median mask | **2.713 km²** — canonical; 3.4% apart, both correct | `RESERVE` | `python -m aqaba_chl.benthic.reserve` |
| ⚠ On the delivered 30 m grid — **do not quote** | ~~3,223~~ / now 2,992 (12.8× overcount) | `RESERVE` | `python -m aqaba_chl.thermal.gate_b1` |
| Pure-water 100 m cells, reef band < 1 km | 1,187 | `GULF` | as above |
| Pure-water 100 m cells, all AOI water | 2,444 | `GULF` | as above |
| Landsat thermal archive | **1984-04-15 → present**, 42 yr | `BOX` (scene census) | `python -m aqaba_chl.thermal.gate_b2` |
| Usable thermal days | 959 (9.5%), median gap **8 d** | `BOX` (scene census) | as above |
| Thermal usable share, Jun–Aug | **100%** (optical: near zero) | `BOX` (scene census) | as above |
| **Per-pixel noise (spatial)** — the floor for *resolvability* | **0.112 K**, IQR 0.079–0.167 | `GULF` | `python -m aqaba_chl.thermal.pixel_noise` |
| Per-pixel noise, DJF / JJA | 0.076 K / 0.147 K | `GULF` | as above |
| **Absolute accuracy vs CTD (RMSE)** — *not* the spatial floor | **1.386 K**, CI [0.777, 1.882], n = 18 | `GULF` (CTD stations) | `python -m aqaba_chl.thermal.gate_b34` |
| Bias vs CTD | −0.187 K, CI [−0.863, +0.403] — **spans zero** | `GULF` | as above |
| **Within-scene spatial sd** of surface temperature — ⚠ the older records (RESULTS §2.16/§2.17, decisions.md 2026-08-07, the pixel-noise preregistration) all call this *"within-Reserve"*. It is a **`BOX`** figure, not a Reserve denominator; read it as *reef-scale* | 1.283 K | `BOX` | as above |
| **Structure ÷ pixel noise** | **11.5× — mapping supported** | `BOX` ÷ `GULF` | `python -m aqaba_chl.thermal.pixel_noise` |
| Pier bias (time-of-day artefact) | +2.161 K, n = 134 | pier station | `python -m aqaba_chl.thermal.gate_b4b` |

⚠ **Gate B2's figures are a SCENE census and are boundary-invariant.** A Landsat scene is ~180 km
across, so it makes no difference whether the target is the box, the gazetted Reserve or one
pixel. B2 was **relabelled, not recounted**; every number stands.

## 4 · Turbidity / clarity — closed

| Figure | Value | Command |
|---|---|---|
| Sentinel-2 usable days after glint | **4.8%** (15.2% raw) | `python -m aqaba_chl.turbidity.gate_a` |
| Sun-glint fraction | **67.3%** | `python -m aqaba_chl.turbidity.gate_b_report` |
| Reef-band signal ÷ noise floor | **1.16–1.60×** — no signal | as above |

## 4b · Coastal construction and dredging — Variable D

⚠ **Landsat and Sentinel-2 are never pooled.** Two grids, two records, two rows.

| Figure | Value | scope | Command |
|---|---|---|---|
| Landsat annual composites | **43**, 1984–2026, 30 m | `BOX` AOI | `python -m aqaba_chl.coastal.gate_d1 --sensor landsat` |
| Sentinel-2 annual composites | **12**, 2015–2026, 20 m | `BOX` AOI | `python -m aqaba_chl.coastal.gate_d1 --sensor s2` |
| Coastal strip (0–2 km) / control strip (5–8 km) | **49.4 / 66.8 km²** (Landsat); 49.3 / 67.1 (S2) | strip | as above |
| **Shoreline conversion, Landsat 1984–2026** | **1.051 km²** (0.579 reclaimed + 0.473 dredged) | whole coast | `python -m aqaba_chl.coastal.gate_d1 --sensor landsat` |
| Flip-flop noise floor (median) | **0.134 km²** → **7.9×** | whole coast | as above |
| Shoreline conversion, Sentinel-2 2015–2026 | 0.530 km², floor 0.379 → **1.4× — does NOT clear the 2× bar** | whole coast | `--sensor s2` |
| **Conversion inside the gazetted Reserve** | **0.036 km²** (Landsat) · **0.065 km²** (S2) | **`CORRIDOR`** | as above |
| ⚠ ~~0.229 km²~~ "inside the Reserve buffer" — **superseded 2026-08-08** | ~~0.229~~ (Landsat) / ~~0.181~~ (S2) — that is the **`BOX`**, 6.4× the property | `BOX` | as above |
| Gazetted Reserve corridor area | **3.030 km²** (Landsat 30 m) / **3.031** (S2 20 m) — geometry agrees to 0.03% | `CORRIDOR` | as above |
| **Coastal surface changed, 2026** | **23.3%** against a **2.9%** inland control | strip vs control | as above |
| Surface change 2026 inside the gazetted Reserve | **20.4%** — ⚠ **higher** than the `BOX`'s 12.9% | `CORRIDOR` | as above |
| ⚠ Gate D2 against a *spatial* null — **superseded, do not quote** | ~~0 of 3~~ (the test was unavailable; see below) | — | — |
| ⚠ Coastal strip from *any* water — **do not quote** | ~~119.5 km²~~ (2.8× overcount; 239 inland ponds) | — | — |

⚠ **The two Reserve corrections go in OPPOSITE directions and there is no single factor.** Metric 1
(conversion area) was **overstated** 6.4× by the box, because the box adds coastline outside the
property. Metric 2 (surface-change fraction) was **understated** — 12.9% on the box against 20.4%
on the corridor — because a fraction over a large quiet region dilutes a small intense one.
**A blurred scope biases different statistics in different directions.**

### 4b(i) · Gate D2 Part 1 — the spatial null was never available (Layer 1, and it generalises)

| Figure | Value | Command |
|---|---|---|
| Eastern shoreline path length, measured | **29.21 km** (Landsat 30 m) / 32.82 km (S2 20 m) | `python -m aqaba_chl.coastal.gate_d2` |
| Length required for **one** disjoint null draw | **33.00 km** (`2·k·r + 2·ΣR`, k=3, ΣR=7.5, r=3.0) | as above |
| Shortfall | **−3.79 km** (Landsat) / −0.18 km (S2) → **NOT FEASIBLE** | as above |
| Coast removed by the §2.3a centre rule | 33.4% (Landsat) / 48.7% (S2) | as above |
| Coast removed by the §2.3b overlap rule | 54.3–59.7% / 75.4–78.5% | as above |
| ⚠ Null boxes still overlapping the works after the centre rule | **59.9%** (Landsat) / **81.0%** (S2) | as above |

### 4b(ii) · Gate D2 Part 2 — before-after at the site (registered §2.3c, `9570da6`)

| Figure | Value | Command |
|---|---|---|
| Aqaba New Port (2013–14), Landsat | **1.96×** its own placebo max (24 pairs) → **DETECTED** | `python -m aqaba_chl.coastal.gate_d2` |
| Container Terminal (2011–13), Landsat | **2.32×** (22 pairs) → **DETECTED** | as above |
| Marsa Zayed (2025–), Landsat 30 m | 0.37× (38 pairs) → not detected | as above |
| **Marsa Zayed (2025–), Sentinel-2 20 m** | **4.64×** (7 pairs); 15.8% of site pixels flipped vs 0.75% on Landsat → **DETECTED** | as above |
| ⚠ Marsa Zayed, 2024 sensitivity start | **1.26×** on 4 placebo pairs — margin not robust to a one-year date error | `python -m aqaba_chl.coastal.gate_d2 --alt-start` |
| Metric 2 (NDBI surface change) | **detects nothing anywhere** — every ratio < 1 | `python -m aqaba_chl.coastal.gate_d2` |

## 4c · Oil and surface films — Variable C

| Figure | Value | Command |
|---|---|---|
| Sentinel-1 IW GRDH acquisitions, 2014-10 → 2026-08 | **1,379** distinct passes | `python -m aqaba_chl.sar.gate_c1` |
| Confirmed dated spills in the Gulf of Aqaba | **2** — 2016-08-23 (~200 t) and 2022-08-14 (700 m²) | `python -m aqaba_chl.sar.gate_c3 --no-pixels` |
| **2022 spill size ÷ registered minimum feature** | **0.007× — 143× below detection** | as above |
| Sentinel-1 looks within ±10 d of the 2016 event | **5**, closest at **+2 days** | as above |

### 4c(i) · The detection gap — what *would* see a 700 m² spill

Criterion: **Johnson (1958)** — detection at 4 pixels across the critical dimension.

| Figure | Value | Command |
|---|---|---|
| The 2022 spill as a linear dimension | **26.5 m** across (700 m² equivalent square) | `python -m aqaba_chl.sar.detection_gap` |
| Landsat 30 m | 0.88 px; detects ≥ **14,400 m²** = 20.6× too big | as above |
| Sentinel-1, at its **20 m resolution** (not 10 m spacing) | 1.32 px; detects ≥ **6,400 m²** = 9.1× too big | as above |
| **Sentinel-2 10 m — the closest free option** | **2.65 px**; detects ≥ **1,600 m²** = **2.3× too big** | as above |
| PlanetScope 3 m | 8.8 px — clears detection | as above |
| Pléiades Neo 0.3 m / UAV 5 cm | 88 / 529 px — clears identification | as above |
| Chance of ≥ 1 usable look during a 3-day slick | **Sentinel-1 68%** (cannot resolve it anyway); **Sentinel-2 14%** | as above |
| ⚠ Sentinel-1's binding constraint | the **false-positive floor**, not resolution — 0.1 km² registered vs 6,400 m² resolvable | as above |
| ⚠ Commercial tasking price | **not published** — ICEYE prices per contract; obtain a quotation | as above |

## 4d · Floods and the hyperpycnal test — Variable E

⚠ **Not a product and not a forecast.** No figure below may be quoted as a flood climatology — the
event criterion is a rank, so *n* was fixed at 20 in advance.

| Figure | Value | Command |
|---|---|---|
| CHIRPS catchment rainfall record | **15,522 days, 43 years, 1984–2026, no gaps** | `python -m aqaba_chl.ingest.chirps` |
| Catchment-mean daily rainfall | mean **0.258 mm/d**; 54 days ≥ 10 mm | as above |
| **Dated flood events** | **20**, 1984-12-26 → 2025-12-06, **14.83 – 47.08 mm/d** | `python -m aqaba_chl.flood.catalogue --events-only` |
| Events clearing the descriptive 10 mm bar | **20 of 20** | as above |
| Base rate | **one per 2.1 years** — matches the published biennial figure | as above |
| **Seasonality** | **20 of 20 in Nov–Mar; 11 in December; zero Apr–Oct** | as above |
| Scenes scored for the optical test | **310** (Landsat 156, Sentinel-2 154) | `python -m aqaba_chl.flood.catalogue` |
| Events with a scorable look | **16 of 20** (12 with a *post-event* look) | as above |
| **Event hit rate / control hit rate** | **31.2% / 6.7%** → registered verdict **PARTIAL** | as above |
| ⚠ Signatures appearing **before** their event | **2 of 5** — false positives by physics | as above |
| ⚠ Median rainfall with / without a signature | **15.68 / 20.93 mm**; signatures-at-larger-events **p = 0.993** | as above |
| Largest six events showing a signature | **0 of 6**, including both 47 mm floods | as above |

## 4e · Benthic change — Variable F

⚠ **Layer 1 change detection, never habitat mapping.** No field data exist for this coast, so no
pixel carries a class. ⚠ **We did not produce a benthic map** — the Allen Coral Atlas maps this
coast at 5 m and is cited, not replaced.

### 4e(i) · The Reserve itself — the denominator, and it is not the box earlier gates used

| Figure | Value | Command |
|---|---|---|
| **Gazetted AMR marine band** — the Gate F denominator | **2.713 km²** at 10 m | `python -m aqaba_chl.benthic.reserve` |
| Gazetted polygon, shoelace in **EPSG:3066** (Jordan TM, *not* UTM) | **2.577 km²** against a published **2.8** | as above |
| Alongshore length, landward chain | **7.596 km** against a published **7 km** | as above |
| Constructed band ÷ measured length × 350 m | **100.4%** — the two routes agree | as above |
| Vertex probe against our own waterline | **5/6 landward on land, 5/6 seaward in water** | as above |
| ⚠ `coastal.composites.RESERVE` — a **stretch box**, correct for Gates B1/B2/D1 | **84.9 km², 30× the reserve** — never a Gate F denominator | as above |

### 4e(ii) · Gate F1 — what already exists

| Figure | Value | Command |
|---|---|---|
| Allen Coral Atlas **benthic** polygons, Jordanian coast | **533**, **2.225 km²** | `python -m aqaba_chl.benthic.gate_f1` |
| Allen Coral Atlas **geomorphic** polygons | **230**, **2.152 km²** | as above |
| Two-route area check (our raster ÷ ACA `area_sqkm`) | **0.99** on both layers | as above |
| **Atlas coverage of the gazetted marine band** | **0.538 km² = 19.8%** — 4/5 unmapped | as above |
| ⚠ **Atlas seagrass, entire Jordanian coast** | **2 polygons, 800 m²** | as above |
| Access route | **anonymous GeoServer WFS — NOT Earth Engine** | as above |
| ⚠ Product date/version field | **none exists** — epoch quoted from documentation only | as above |
| ⚠ Bathymetry / seagrass layers on that endpoint | **not served** — F4's Atlas seagrass check is unavailable free | as above |

### 4e(iii) · Depth — measured to be unobtainable

| Figure | Value | Command |
|---|---|---|
| ICESat-2 **ATL24** granules CMR reports over Aqaba | **53** | `python -m aqaba_chl.benthic.atl24` |
| Distinct ground tracks | **4** | as above |
| **Bathymetry photons actually in the AOI** | **0**, on the smallest *and* largest granule of every track | `--download` |
| **Nearest retained photon** | **133 km** | as above |
| ⚠ Depth in metres | **not reported** — no free source supports it | — |

### 4e(iv) · Gate F2 — PASS

| Figure | Value | Command |
|---|---|---|
| Winter Sentinel-2 scenes (Oct–Mar, cloud < 20%, tile 36RXT) | **267**; **102 glinted (38.2%)**, 7 AC-clamped, **158 used** | `python -m aqaba_chl.benthic.gate_f2` |
| Deep-water reflectance, used scenes | blue **0.0257** / green 0.0176 / NIR 0.0129 | as above |
| Detection threshold, median 3σ (blue) | **0.0062** | as above |
| **Optically visible Reserve area — B02, primary** | **0.806 km² = 29.7%** | as above |
| B03, registered cross-check | 0.837 km² = 30.8% | as above |
| **Kill condition** | ≥ 25% → **PASS** | as above |
| Visible share at 0–50 / 100–150 / 300–350 / > 350 m from shore | **82.5% / 26.2% / 1.1% / 0.0%** | as above |
| Atlas ∩ ours inside the band | **0.477 km²** — we see **89%** of what the Atlas maps | as above |
| Lyzenga `ki/kj` | **0.826**, IQR 0.757–0.899 (< 1 on every scene — correct sign) | as above |
| ⚠ `ki/kj` training region | **registered fallback**, not Atlas `Sand` (50 px vs a 200 minimum) | as above |
| ⚠ Sensitivity to the **unregistered** AC gate | **29.6% / 164 scenes** with it off vs **29.7% / 158** on — **PASS either way** | `gate_f2 --sensitivity` |

### 4e(v) · Gate F3 — FAIL, and the null survives its own audit

| Figure | Value | Command |
|---|---|---|
| Winter composites, 2016–2026 | **11**, no GAP years | `python -m aqaba_chl.benthic.gate_f3` |
| **Noise floor** — year-to-year sd of DII, Atlas Sand/Rock | **0.1548** (613 px) | as above |
| **Reef-band variation** — Atlas Coral/Algae in the band | **0.1449** (3,740 px) | as above |
| **RATIO** | **0.94× against a registered 2.0× bar → FAIL** | as above |
| Depth-matched ratios, 0–25 / 25–50 / 50–75 / 75–100 m | **0.80 / 0.98 / 1.13 / 0.95** — not a depth confound | as above |
| Would more scenes help? flip rate vs composite depth | **Spearman −0.135, p = 0.711 — no** | as above |
| Tide, M2 phase (**never height**) | 9 of 11 composites spread, R < 0.5; 2016 and 2017 clustered | as above |

### 4e(vi) · Gate F4 — the registered null, and the detection limit

| Figure | Value | Command |
|---|---|---|
| **Detection limit** | **11.2% of the visible Reserve per winter step = 0.090 km²/yr** | `python -m aqaba_chl.benthic.gate_f4` |
| Per-pixel limit | **0.310 DII** (2× the floor) | as above |
| **Change exceeding it, 2016 → 2026** | **none — NULL** | as above |
| Direction of the change field | **46.9% up / 53.1% down** — a coin flip | as above |
| Spatial structure | **CLUSTERED** (largest patch 67 px vs a reshuffled p95 of 14) | as above |
| ⚠ …but change rate vs **local noise** / vs distance | **+0.714 / −0.086** — patches sit where measurement is worst | as above |
| Change inside vs outside the Atlas benthic extent | **16.6% vs 24.0%, ratio 0.69** — avoids the reef | as above |
| ⚠ **Benthic change claimed** | **none, in any direction** | — |

## 5 · Pier / skin-bulk

| Figure | Value | Command |
|---|---|---|
| Pier in-situ SST record | **4,239 daily values**, 2004–2018 | `python -m aqaba_chl.thermal.gate_b4b` |
| Satellite−pier bias (time-of-day artefact, **not** cool skin) | **+2.161 K**, n = 134, seasonal −0.09→+3.46 K | as above |
| Satellite−CTD bias | −0.187 K, CI **spans zero** — cool skin **unresolved** | `python -m aqaba_chl.thermal.gate_b34` |
| Wind dependence of the offset | CTD +0.087 (p = 0.73); pier −0.060 (p = 0.49) — unresolved | `python -m aqaba_chl.thermal.gate_b4b` |

---

## 5b · Ingested sources — what other people measured, and what it covers here

⚠ **Every figure in this section is `GULF` scope or coarser, and that is not a formatting detail.**
None of these products resolves the Reserve: the finest is NOAA CRW at 5 km, whose single cell is
**9.6× the whole gazetted property**. A row here can support a basin-scale statement and nothing
smaller. Two boxes are reported throughout — `GOA_FULL` (lon 34.20–35.20, lat 27.90–29.55, four
countries' waters) and `GOA_NORTH` (lon 34.60–35.05, lat 29.00–29.55, still two countries) — so
**no figure below is a Jordanian number**.

Full rows with licence, access route and caveats: [docs/method/source-inventory.md](docs/method/source-inventory.md).
Gate 1 verdicts: [docs/record/gate1-new-variables.md](docs/record/gate1-new-variables.md).

### 5b(i) · NOAA Coral Reef Watch — the second route to sea temperature

| Figure | Value | scope | Command |
|---|---|---|---|
| **Landsat − CoralTemp, ANOMALIES** — the cross-check | **−0.043 K**, CI **[−0.130, +0.044]**, n = 283, r = 0.721 — **agrees** | `RESERVE` cell | `python -m aqaba_chl.sources.crw` |
| ⚠ …the same pair in absolute temperature | **REFUSED** — day-vs-night, different estimands | — | as above |
| Gridded CoralTemp at the Reserve cell | one daily value, **1985-04-01 → 2026-08-06 cached in full**, night-only | `RESERVE` cell | as above |
| Virtual-station daily record | **15,193 days**, 1985-01-01 → 2026-08-06, **100.00% complete** | `GULF` | as above |
| ⚠ Virtual-station polygon centre | **34.625 E, 28.600 N** — mid-gulf, **~92 km south of the Reserve** | `GULF` | as above |
| ⚠ One CRW cell vs the Reserve | **26.8 km² = 9.6×** the published 2.8 km²; the Reserve spans **3 cells** | `RESERVE` | as above |

⚠ **Use the GRIDDED product, not the virtual station.** The station is a fixed-point convenience
product with a place name on a basin statistic, and it publishes polygon MIN/MAX with no mean. The
grid gives a single daily value at the Reserve's own coordinates.

⚠ **But the grid is NIGHT-ONLY and our Landsat is a ~08:11 UTC daytime overpass.** Compare
anomalies, never absolute temperatures — the pier already showed a **+2.161 K** time-of-day
artefact (§5). `qc.checks.two_routes` refuses the absolute comparison by design.

⚠⚠ **LICENCE IS NOT UNIFORM ACROSS THE RECORD.** 1985–2002 is Met Office OSTIA — **academic
research only, no commercial application**, 5-year limit, reproduction form. Post-2002 is open
GHRSST/NOAA. **A commercial deliverable using CRW starts at 2002.**

### 5b(ii) · Biodiversity occurrence — Variable J

| Figure | Value | scope | Command |
|---|---|---|---|
| OBIS records / species / taxa / datasets | **57,117 / 2,166 / 3,637 / 86**, 1758–2026 | `GULF` (GOA_FULL) | `python -m aqaba_chl.sources.obis` |
| OBIS, northern basin | **42,040 records, 1,654 species** — 73.6% of the gulf-wide total | `GULF` (GOA_NORTH) | as above |
| GBIF, same polygon | **222,136 records** | `GULF` (GOA_FULL) | `python -m aqaba_chl.sources.gbif` |
| ⚠ …of which **birds** | **139,273 = 62.7%** — the box is mostly desert and a migration bottleneck | `GULF` | as above |
| **Marine species — the BRACKET** | **1,057 – 1,629** | **north stretch** | `python -m aqaba_chl.sources.water --experiment` |
| …upper: taxonomically marine (OBIS `is_marine`), species rank | **2,225 of 2,237 = 99.5%** | `GULF` (GOA_FULL) | as above |
| …the same, over the north stretch | **1,629 of 1,641 = 99.3%** | north stretch | as above |
| …lower: in water on a **20 m** mask | **1,057 species** | north stretch | as above |
| ⚠ **DO NOT QUOTE** — coarse 1.8 km clip | ~~566 species~~ — outside the bracket, a mask artefact | north stretch | as above |
| Study box that is land | **76.4%** of 7,102 ETOPO cells | `GULF` | `python -m aqaba_chl.sources.water` |
| Records compared, both masks having an opinion | **39,930** of 42,040 in-box — 2,110 lie outside the 20 m footprint | north stretch | `python -m aqaba_chl.sources.water --experiment` |
| Records water at 20 m but land at 1.8 km | **24,390 of 39,930 = 61.1%**, costing **491 species** | north stretch | as above |
| …what the coarse mask deletes | **Teleostei 22,124** — reef fish | north stretch | as above |
| In water: fine 20 m **93.1%** vs coarse 1.8 km **32.6%** | the identical 39,930 records under both | north stretch | as above |
| Terrestrial fraction, adequate (20 m) mask | **7.0%** — not the 67% a coarse mask reports | north stretch | as above |

⚠⚠ **THESE ROWS WERE NEVER IRREPRODUCIBLE — THE FUNCTION WAS WRONG, AND IT SAID SO IN THE ONLY
WAY A SILENT BUG CAN: BY MOVING THE ANSWER.** On 2026-08-09 these figures were marked an
unreproducible Aug-8 snapshot on the evidence that a rerun gave **42,040 records → 1,283 / 680**
against the recorded **40,003 → 1,061 / 566**, and that no filter on any record field closed the
gap. **The filter was not on a field. It was spatial.**

`classify` returns three arrays and `mask_resolution_experiment` read two of them. The third,
`inside_fine_footprint`, exists because the 20 m S2 composite covers **lon 34.90–35.14** while
`GOA_NORTH` reaches to 34.60 — so ~5% of in-box records lie outside the fine mask entirely.
⚠ **Those points did not come back NaN, they came back WRONG:** the selection uses
`method="nearest"`, which clamps an outside point to the nearest *edge* cell and returns its
verdict. Of the 2,110 such records, the clamp calls **62.9%** of them water on no evidence, and
including them moved the fine mask from 93.1% to 91.6% and its species count from 1,057 to 1,283.

**Restricted to where both masks have an opinion, the published figures come back**: coarse water
fraction **32.6% exactly**, and the coarse-mask species count **566 exactly**. The remaining drift —
39,930 records against 40,003, 1,057 species against 1,061, Teleostei 22,124 against 22,145 — is
two days of OBIS growth, and the rows above are refreshed to today's run.

⚠ **The `566` therefore stands, and stays banned.** It is not a stale number; it is the correct
output of an inadequate mask, which is exactly why it must never be quoted.

⚠⚠ **THE BRACKET WAS NARROWED TO `1,057 – 1,629` ON 2026-08-10, AND IT IS NARROWER FOR A REASON
THAT IS NOT A DISCOVERY.** The retired `1,061 – 2,225` took its lower end from the **north stretch**
and its upper from the **whole gulf**, so it was never a bracket over one thing — its width was
partly the scope mismatch. Both ends are now measured over the identical 39,930 records.
**Do not read the narrowing as increased precision about the same object**; it is the same
uncertainty, finally about one object. The gulf-wide taxonomic count keeps its own row above,
scoped `GULF`, where it is a legitimate and different claim.

**The cure:** `sources.obis.OCC_FIELDS` now pulls `species` and `class`, both the occurrence
parquet and the checklist are cached under `data/raw/sources/obis/`, and one command prints the
whole comparison. See [decisions.md](docs/record/decisions.md) 2026-08-10 and
[findings-log](docs/record/findings-log.md) trap 12.

⚠ **Occurrence is not abundance, and no row here supports a trend.** A rising count is a rising
number of surveys. There is no time axis in these data.

⚠⚠ **A water mask must be finer than the coastal length-scale of the records it clips.** A
"terrestrial fraction" from a coarse mask measures the mask, not the data.

### 5b(iii) · Sea level — Variable I, which FAILED Gate 1

| Figure | Value | scope | Command |
|---|---|---|---|
| PSMSL gauges in the gulf | **3**, all Israeli | `GULF` | `python -m aqaba_chl.sources.psmsl` |
| **Gauges on the Jordanian coast** | **0** — searched by coordinate, not by name | `GULF` | as above |
| Longest single record | **10 yr** (1962–1971), against a 30 yr floor | `GULF` | as above |
| Gap between the fragments | **38 yr** (1971–2010) | `GULF` | as above |

⚠ Station 1022 is **metric-only, no RLR datum** — it must not be spliced to the 2010s gauges.
⚠ Monthly means carry **no tidal signal**, so this cannot supply the tide-stage covariate.

### 5b(iv) · World Ocean Database — historical casts

| Figure | Value | scope | Command |
|---|---|---|---|
| Casts in WMO square 1203 | **10,718** | square (20–30 N, 30–40 E) | `python -m aqaba_chl.sources.wod` |
| Casts inside the gulf | **153** (GOA_FULL) · **42** (GOA_NORTH), 1896–2017 | `GULF` | as above |
| **CTD casts in the gulf** | **0** — WOD cannot extend our 509-cast record | `GULF` | as above |
| **Profiling-float (Argo) casts** | **0** of 1,036 in the square — measured, not assumed | `GULF` | as above |
| Surface-trustworthy casts | **60** bottle (1896–1990); the other 93 are XBT/MBT probe drops | `GULF` | as above |

### 5b(v) · Tide stage — the covariate PSMSL cannot supply

| Figure | Value | scope | Command |
|---|---|---|---|
| Overpass tide heights stamped | **3,372** — Landsat 491 · S2 1,502 · S1 1,379 | `RESERVE` (extrapolated) | `python -m aqaba_chl.sources.tides --write` |
| Tide range across all acquisitions | **−0.48 to +0.55 m**, sd **0.21 m** | as above | as above |
| ⚠ EOT20 wet cells at the Reserve | **ZERO** — `extrapolate=False` returns a mask at every timestep | `RESERVE` | as above |
| Nearest wet cell | 29.375 N, 34.875 E — **11.1 km** away | `RESERVE` | as above |
| M2 amplitude spread over the gulf head | **0.78 cm** — the extrapolation error budget | `GULF` | as above |
| M2 phase circular sd | **0.47° = 1.0 min** | `GULF` | as above |

⚠ Holds for M2/S2/N2/K1/K2. Minor constituents (2N2, J1, M4, S1) spread 30–150 min of phase.
⚠ A **covariate, not a correction**. Landsat coverage is 2013– only (the thermal scene census).

### 5b(vi) · The thermal archive — 42 years available, 13 processed at 100 m

| Figure | Value | scope | Command |
|---|---|---|---|
| **Usable scenes, registered criteria** | **1,452**, 1984-04-15 → 2026-07-24 | `GULF` (patch) | `python -m aqaba_chl.thermal.archive --append --workers 4` |
| …by instrument | TM 783 · ETM+ 97 · TIRS 572 | as above | as above |
| ⚠ Years with no usable scene | **2012 only** | as above | as above |
| **Usable scenes, `--distance-from land`** | **1,972**; ETM+ 97 → **585**, spanning 1999–2023 | as above | `... --distance-from land --append` |
| ⚠ 2012 under the land rule | **0 → 25 scenes** | as above | as above |
| SLC-off scenes recovered | 488 of 585 ETM+ | as above | as above |
| Instrument gsd, from asset metadata | TM **120 m** · ETM+ **60 m** · TIRS **100 m** (grid is 30 m for all) | — | as above |

⚠ **The `_common` (120 m) columns are the only cross-sensor-comparable ones.** `_native` is each
sensor's own footprint. ⚠ `NON_WATER` is the registered default; the land rule is **not a no-op**
and moves figures on any scene with edge nodata.

⚠ **Recovered 2026-08-10 with `--append --workers 4`** — the 67 read failures dropped to **4** on the
land variant (**11** on the registered variant). The residual are `RasterioIOError`/`HTTPError` after
`MAX_ATTEMPTS` retries — persistent missing/404 assets, **not throttling**, so lowering workers no
longer recovers them. This is an explained count, not an unrecovered one.

### 5b(vii) · Cross-sensor calibration — the QC layer's first application

| Figure | Value | scope | Command |
|---|---|---|---|
| **Landsat 8 − Landsat 9** | **+0.276 K**, CI **[+0.102, +0.449]**, 19/22 blocks positive | `GULF` | `python -m aqaba_chl.qc.cross_sensor` |
| **ETM+ − TIRS** | **−0.811 K**, CI **[−1.081, −0.556]**, 3/24 blocks positive | `GULF` | `... --series data/processed/thermal_archive_land.csv` |
| TM − ETM+ | −0.078 K, CI [−0.701, +0.309] — **spans zero** | `GULF` | as above |
| ⚠ SLC-off sampling artefact — the bound | **+0.110 K**, CI [−0.065, +0.302] — spans zero | `GULF` | as above |

⚠⚠ **−0.811 K is ~7× the 0.112 K noise floor and DHW accumulates.** Correct it before any
cross-era product, or do not cross 2013. ⚠ It is **measured, not explained** — the within-era
slope test declines to call it an artefact. Do not quote it as a published sensor bias.
| …against the per-pixel noise floor | **2.5×** the 0.112 K floor — **resolvable, must be corrected** | `GULF` | as above |
| Within-era slope test | **the artefact signature** — a step with no within-era slope | `GULF` | as above |
| ⚠ Naive ±8 d pairing would say | ~~+0.424 K~~, sd 0.989 — dominated by real change over the gap | — | as above |
| L8/L9 same-day coincidences | **0** — 68 of 76 L9 days are exactly 8 d from the nearest L8 | — | as above |
| ⚠ Processed thermal series | **2013-04-08 → 2026-07-24, L8/L9 only**, 491 scenes | `GULF` | as above |

⚠⚠ **The "42-year record" is an ARCHIVE CENSUS, not a processed series.** Only the L8/L9 boundary
can be tested today; L5/L7 and L7/L8 need scenes nobody has downloaded. That is **ingest work**,
and it is Variable G's real prerequisite.

### 5b(viii) · Matchup ladder, ERA5 and the blocked row

| Figure | Value | scope | Command |
|---|---|---|---|
| **Thermal matchups: pairs vs independent casts** | **18 pairs from 12 casts** | `GULF` | `python -m aqaba_chl.thermal.matchup_ladder` |
| Bias CI, naive over pairs | [−0.846, +0.462] | `GULF` | as above |
| ⚠ Bias CI, **cast-clustered** — the honest one | **[−0.957, +0.430]** — wider; both span zero | `GULF` | as above |
| Ladder at ±1 d / ±2 d | **flat by construction** — the table is same-day only | — | as above |
| ERA5 held | **55 files**, 6 variables, **2002–2018 with NO gaps** — 2014 was a failed request, recovered 6/6 | `GULF` | `python -m aqaba_chl.sources.era5` |
| Global Fishing Watch | **BLOCKED** — HTTP 401, free token not held; coverage **unknown**, not zero | — | `python -m aqaba_chl.sources.gfw` |

### 5b(ix) · The Tier-2 sources — added 2026-08-09, five rows the inventory was missing

| Figure | Value | scope | Command |
|---|---|---|---|
| **Argo profiles inside the gulf** | **0**, of **3,370,703** in the global GDAC index | `GULF` (GOA_FULL) | `python -m aqaba_chl.sources.argo` |
| …the control that says the filter works | **1,844 profiles from 19 floats** in the wider Red Sea | Red Sea | as above |
| ⚠ the figure this **replaces** | WOD's PFL count. It agreed — and *a count from a different product is not that count* | — | `python -m aqaba_chl.sources.wod` |
| **GLORYS grid spacing, measured from the held file** | **0.0833° = 8.1 km**, so **3.1 cells across a 25 km gulf** | `GULF` | `python -m aqaba_chl.sources.glorys` |
| GLORYS held | 1993-01-01 → 2021-06-01, mixed-layer depth only, 24 basins | `GULF` | as above |
| **Allen Coral Atlas, held tile** | **763 polygons** — 533 benthic, 230 geomorphic; **no time axis** | tile, both coasts | `python -m aqaba_chl.sources.aca` |
| …Coral/Algae · Rock · Sand · Rubble | 1.805 · 0.408 · 0.028 · 0.002 km² | tile | as above |
| ⚠ …**Seagrass** | **2 polygons, 673 m²** in the tile (**800 m²** over the Jordanian coast) — **a finding about the Atlas** | tile | as above · [docs/findings/seagrass-mapping-gap.md](docs/findings/seagrass-mapping-gap.md) |
| **NMP / IUI Eilat CTD record held** | **509 casts**, 4 stations, 2004–2018, 212,076 depth-binned samples | Eilat | `python -m aqaba_chl.sources.nmp` |
| ⚠ …fluorescence level change, **re-measured** | **median 9.68 → 0.32 → 0.13** across the two documented breaks | Eilat | as above |
| FAO FishStatJ / GASTAT | **NOT INGESTED, by decision** — national annual tonnage has no in-box count | — | `python -m aqaba_chl.sources.fao` |
| **Sources in the inventory** | **14** — 11 ok, 1 empty, 2 blocked, 0 errored | — | `python -m aqaba_chl.sources.inventory` |

⚠ **`argo` reports EMPTY, and empty is a Gate 1 ANSWER.** The brief predicted zero floats and
asked for it to be *measured*; it is now measured against the archive that owns the answer, and
the Red Sea control rules out a broken filter. ⚠ **CORA itself remains unchecked** — it needs a
Copernicus account. It ingests Argo, so it cannot contradict this count, but its own row is not
evidenced.

⚠ **`fao` and `gfw` are both `🔒 blocked` for completely different reasons.** GFW needs a token
somebody has to register for; FAO needs nothing, and is absent because a national annual total has
no position inside the box. Do not read the shared status mark as a shared next action.

## 5c · The QC layer — one reliability page per stream

The foundation brief §6 product: *"a one-page measurement-reliability report per stream. That
artefact is the product."* Generated, never hand-written — [docs/qc/](docs/qc/).

| Figure | Value | scope | Command |
|---|---|---|---|
| **Streams registered** | **15** — 9 with a series on disk, 6 with none | — | `python -m aqaba_chl.qc.report` |
| …carrying SUSPECT or FAIL values | **7 of 9** | — | as above |
| QARTOD tests wired | **6 from `ioos_qc`** + **1 written here** (multi-variate, test 12) | — | `aqaba_chl/qc/qartod.py` |
| Per-stream configurations | **13**, each with its thresholds and its deliberate omissions stated | — | as above |
| Thermal archive, aggregate flags | **1,384 GOOD · 61 SUSPECT · 7 FAIL** of 1,452 scenes (4.68% flagged) — refreshed after the 2026-08-10 read-failure recovery | `GULF` | `python -m aqaba_chl.qc.report --stream thermal` |
| Landsat − CoralTemp, **archive** series | **−0.070 K** [−0.152, +0.012], n = 313 — **agrees** | `RESERVE` cell | as above |
| WOD surface temperatures failing gross range | **15 of 153** casts — XBT/MBT probe drops | `GULF` | `python -m aqaba_chl.qc.report --stream wod` |
| PSMSL `-99999` sentinels in the raw files | **11**, station 1022 — dropped by the probe, **kept** by the QC loader on purpose | `GULF` | `python -m aqaba_chl.qc.report --stream psmsl` |

### ⚠⚠ Three faults the layer found in ITSELF, on the first run that printed a flag count

**The layer had been "working" since it was written.** None of these was visible until there was a
page to print counts onto. All three are pinned by `tests/test_qc.py`.

| Fault | What it did | Where it lives now |
|---|---|---|
| **flat-line thresholds in observations, `ioos_qc` wants seconds** | `int(3 / 691181) = 0` → a one-value window → **1,435 of 1,435 scenes FAIL**, and therefore an aggregate of FAIL for the whole record | `qartod.run` converts against the series' own median interval |
| **rate-of-change configured per hour, passed as per second** | a threshold of **180 K/hour**. It could not fire on any ocean anywhere; the fail threshold was never passed through at all | `qartod.run` divides by 3600 and forwards both |
| **an RLR gross range applied to metric datum files** | **275 of 275** PSMSL values FAIL — a whole source condemned by a unit-of-datum error | `qartod.sea_level_metric()`, built per station |
| **`era_step` bootstrapping a difference of MEANS** | **"no detectable step"** across the **77×** fluorometer discontinuity this project documented itself — era 2009-2011 has a median of 0.32 and an sd of **43.9** | `checks.era_step(statistic=...)`; the report runs mean **and** median at every boundary |

⚠ **The fourth row is the one to keep.** A null indicts the implementation as well as the
hypothesis, and here the implementation was the QC layer denying a defect the project had already
published a document about.

## 5d · Variables G and H — both ran 2026-08-09, both returned a negative

Registered before either ran: [docs/preregistrations/marine-heatwave-preregistration.md](docs/preregistrations/marine-heatwave-preregistration.md),
[docs/preregistrations/thermal-refugia-preregistration.md](docs/preregistrations/thermal-refugia-preregistration.md).
Verdicts and mechanisms: [docs/record/gate1-new-variables.md](docs/record/gate1-new-variables.md).

### 5d(i) · G — marine heatwaves

⚠ **Every row needs `--series data/processed/thermal_archive_land.csv`.** Under the registered
`NON_WATER` buffer rule TIRS is unlinked and the module **exits 2 rather than accumulating**.

| Figure | Value | scope | Command |
|---|---|---|---|
| **Instrument chain, land rule** | **CLOSES** — ETM+ corrected **+0.811 K** onto the TIRS scale | `GULF` | `python -m aqaba_chl.thermal.heatwaves --series data/processed/thermal_archive_land.csv` |
| …TM's own term | **not applied** — TM−ETM+ spans zero; TM inherits ETM+'s correction and carries that width unquantified | `GULF` | as above |
| **Our record's daily coverage** | **1,133 observed days of 42.3 yr = 7.34%**; median gap 8 d, longest 80 d | `GULF` | as above |
| **Gate G1b** | ❌ **FAIL** — Hobday's metrics are integrals over consecutive days | — | as above |
| **Hobday on CRW's daily cell** | **104 events**, **2,296 MHW days**, base **1985–2014** (the 30-yr standard) over 15,103 days | `RESERVE` cell | as above |
| …longest event | **203 d**, from 2020-08-24 | `RESERVE` cell | as above |
| …most intense | **3.70 K** on 2024-08-28 | `RESERVE` cell | as above |
| …by category | Moderate 65 · Strong 32 · Severe 6 · **Extreme 1** | `RESERVE` cell | as above |
| **Exceedance, harmonised** | **423 of 1,119 scenes = 37.8%** above CRW's day-of-year 90th pct | `GULF` | as above |
| **Exceedance, uncorrected** | **236 of 1,119 = 21.1%** | `GULF` | as above |
| ⚠ **the gap between those two** | **16.7 pp — that IS the cross-sensor correction** | `GULF` | as above |
| Our DHW − CRW's published DHW, **CRW's 1985–1993 MMM base** | **−0.049 °C-weeks** [−0.052, −0.047], n = 15,096 | `RESERVE` cell | as above |
| ⚠ …the same check on a **2013+ MMM base** | ~~−0.489~~ — **10× larger, and it was the baseline**, exactly as the caveat predicted | — | as above |

⚠ **The exceedance fraction is NOT a heatwave frequency**, and no duration is derivable from it —
Landsat's cloud-free mid-morning overpasses are not a random sample of days.
⚠ **The DHW row tests our arithmetic, not our temperature.** Both routes start from CRW's own SST.
⚠⚠ **And the baseline term is now measured rather than asserted:** on a 2013+ MMM base the residual
was −0.489 °C-weeks; on CRW's own 1985–1993 base, reachable only after the backfill, it is
**−0.049** — a tenfold collapse that confirms the caveat's prediction that the residual *was* the
baseline. Our DHW arithmetic agrees with CRW's to within 0.05 °C-weeks.
⚠ **`marineHeatWaves` 0.28 does not run under NumPy 2.** Three textual fixes are applied at
runtime in `heatwaves._detect()`; none touches the algorithm, and a synthetic single-excursion
series pins that in `tests/test_heatwaves_refugia.py`.

### 5d(ii) · H — thermal refugia. ⚠⚠ THE PATTERN IS REAL AND THE VERDICT IS STILL NEGATIVE

| Figure | Value | scope | Command |
|---|---|---|---|
| Scenes over the Reserve | **664 found, 637 usable, 27 read failures** (4 workers) | `RESERVE` | `python -m aqaba_chl.thermal.refugia --write` |
| ⚠ …the same run at 6 workers | 562 usable, **102 read failures** — throttling, not archive gaps | — | as above |
| Constructed band at 120 m | **2.290 km²**, **159 cells**, 142 of them mapped (≥30 scenes) | `RESERVE` | as above |
| …median scenes per band cell | **523** | `RESERVE` | as above |
| …cells ≥ 240 m from land | **78** (1.123 km²) | `RESERVE` | as above |
| **Spatial sd of the mean anomaly** | **0.620 K**, 95% CI [0.581, 0.659], over 550 scenes | `RESERVE` | as above |
| …range across mapped cells | **−0.863 … +2.067 K** | `RESERVE` | as above |
| …against the noise floor | 0.112 K / √550 = **0.0048 K** — passes by two orders of magnitude | `RESERVE` | as above |
| **Odd-year vs even-year map** | **r = 0.999** over 142 cells — reproduces | `RESERVE` | as above |
| ⚠⚠ **Anomaly vs distance from land** | **rho = −0.705**, p = 1.2e-22, **−0.578 K per 100 m** | `RESERVE` | as above |
| **Gate H verdict** | ❌ **CONFOUNDED WITH LAND ADJACENCY — not a refugia map** | `RESERVE` | as above |

⚠⚠ **DO NOT QUOTE THE 0.620 K PATTERN AS THERMAL REFUGIA.** It is strong, it reproduces almost
perfectly, and it is monotone in distance from a hot desert shore — a 100 m TIRS footprint a
hundred metres from land carries land radiance in its point-spread function. The confound was
named in §6 of the registration **before any scene was read**, which is the only reason the
honest reading and the publishable reading are distinguishable at all.

⚠ **The band area depends on the scene set**, because the water mask is built from the scenes:
the 6-worker run gave 2.506 km² and 9 disconnected water bodies, the 4-worker run 2.290 km² and 1.
Quote the 4-worker run. The verdict is identical under both.

---

## 6 · RETIRED — do not quote any of these

| Figure | Why |
|---|---|
| **−11.4% weekly skill** | No source in any code; sign was an unshrunk-estimator artefact. Correct: **≈ 0.00** |
| "45.6% blind" | Correct only for the retired 1-day persistence cap. Now **3.3%** |
| Basis splits 34.2/20.2/45.6 and 30.8/23.0/46.2 | Neither reproducible |
| "Memory 2–3 days" | 24-yr record gives **~5 d** |
| Persistence "harmful at 3 days, −0.374" | Not reproducible |
| "4–7 day layer is dead" | Reversed — shrunk estimator gives **+0.085** at lead 7 |
| "Thermal: anomaly detection, not mapping" | Wrong noise floor. **Mapping is supported** (§2.17) |
| Thermal detection limit "1.4 K" *for spatial structure* | 1.386 K is **absolute accuracy**; spatial floor is **0.112 K** |
| MODIS Secchi matchups "316" | Pseudo-replication; **54** distinct days at one station |
| Kd matchups "54" | Chlorophyll-based overestimate; the real Kd count is **12** |
| TIRS "3,223 pixels" in the Reserve | Delivered-grid overcount; **233** independent at 100 m |
| **TIRS "249 pixels" in the Reserve** | Boundary approximation larger than the whole gazetted marine area. Correct: **233** (`RESERVE`) |
| **"3.017 km² of Reserve water"** | Same approximation; it exceeded the 2.713 km² property. Correct: **2.806 km²** on that gate's mask |
| **"0.229 km² converted inside the Reserve"** | That is the 84.9 km² **`BOX`**, not the property. Correct: **0.036 km²** (`CORRIDOR`, Landsat) |

⚠ **Climatology R² has four correct values** — 0.638 / 0.628 / 0.116 / 0.111 by space and
validation. State both every time. The skill baseline is **0.628** (log, LOYO).

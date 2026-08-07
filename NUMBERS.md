# NUMBERS — the canonical value of every quotable figure, and the command that prints it

> **Status:** current · **Opened:** 2026-08-07
> **Owns:** one canonical value per figure, its source command, and what is retired.
> **Does not own:** the derivations ([RESULTS.md](RESULTS.md)), the reasoning ([docs/decisions.md](docs/decisions.md)).

**The rule this file exists to enforce:** *a number is real only if a command prints it.* One
headline in this project lived in four markdown files and no code. If a figure is not below with
a command beside it, do not quote it.

---

## 1 · Chlorophyll — the short-range forecast

| Figure | Value | Command |
|---|---|---|
| Record span | 2002-01-01 → 2025-12-31, 8,766 days | `python -m aqaba_chl.verification --report` |
| Days observed | 2,713 (**31.0%**) | as above |
| Median revisit gap | **2 d** (mean 3.16) | as above |
| Anomaly memory, e-folding | **~5 d** (+0.755 @1d, +0.301 @7d, +0.241 @14d) | as above |
| Climatology R² (log, LOYO) — **the skill baseline** | **0.628** | as above |
| Skill vs climatology, lead 1 | **+0.270** (21/24 yr positive, CI [+0.175, +0.352]) | as above |
| Skill, lead 7 | **+0.085** (19/24 yr, CI [+0.031, +0.125]) | as above |
| Interval calibration | 77.8% @ nominal 80%, 94.3% @ 95% | as above |
| Day census | 31.9% observation / 64.8% persistence / **3.3% climatology-only** | as above |

## 2 · Underwater light (Kd) — Variable A

| Figure | Value | Command |
|---|---|---|
| Secchi readings | **1,194**, 8 stations, 2004–2018 | `python -m aqaba_chl.light.gate_a1` |
| Secchi median / IQR | **24.0 m / 6.0 m (25% of median)** | as above |
| Secchi range | 4 – 42 m | as above |
| Seasonal amplitude | 4.2 m (clearest Oct, murkiest Mar) | as above |
| Clearing trend | **+0.25 m/yr**, consistent across the 2011 split | as above |
| Secchi ↔ chlorophyll correlation | **−0.125 (p = 0.70)** — *not* a chlorophyll proxy | as above |
| ⚠ Usable **Kd** matchups | **12** at one station (54 was a chlorophyll-based overestimate) | `python -m aqaba_chl.light.gate_a3` |
| Kd(490) observed range vs the seawater floor | **0.023–0.050 m⁻¹** against pure water ~0.017 — retrieval uncertainty (±30–40%) spans the range | `python -m aqaba_chl.light.gate_a3` |
| Kd trend, basin, 2004–2018 | **+1.07e−05 m⁻¹/yr**, CI [−3.44e−04, +3.32e−04] — **null, underpowered** | `python -m aqaba_chl.light.kd_trend` |
| Kd trend detectability | expected −2.87e−04 is **0.43×** the 80%-power threshold | as above |
| Kd → Secchi skill vs climatology | **−1.43** (box: −2.98) → **Layer 1 only** | as above |
| ⚠ Pseudo-replicated Secchi count — **do not quote** | ~~316~~ | — |
| ⚠ Projected Kd matchups — **do not quote** | ~~54~~ | — |

## 3 · Sea temperature — Variable B

| Figure | Value | Command |
|---|---|---|
| Pure-water TIRS cells in the Reserve | **249** at 100 m | `python -m aqaba_chl.thermal.gate_b1` |
| ⚠ On the delivered 30 m grid — **do not quote** | ~~3,223~~ (12.9× overcount) | as above |
| Landsat thermal archive | **1984-04-15 → present**, 42 yr | `python -m aqaba_chl.thermal.gate_b2` |
| Usable thermal days | 959 (9.5%), median gap **8 d** | as above |
| Thermal usable share, Jun–Aug | **100%** (optical: near zero) | as above |
| **Per-pixel noise (spatial)** — the floor for *resolvability* | **0.112 K**, IQR 0.079–0.167 | `python -m aqaba_chl.thermal.pixel_noise` |
| Per-pixel noise, DJF / JJA | 0.076 K / 0.147 K | as above |
| **Absolute accuracy vs CTD (RMSE)** — *not* the spatial floor | **1.386 K**, CI [0.777, 1.882], n = 18 | `python -m aqaba_chl.thermal.gate_b34` |
| Bias vs CTD | −0.187 K, CI [−0.863, +0.403] — **spans zero** | as above |
| Within-Reserve spatial sd | 1.283 K | as above |
| **Structure ÷ pixel noise** | **11.5× — mapping supported** | §2.17 |
| Pier bias (time-of-day artefact) | +2.161 K, n = 134 | `python -m aqaba_chl.thermal.gate_b4b` |

## 4 · Turbidity / clarity — closed

| Figure | Value | Command |
|---|---|---|
| Sentinel-2 usable days after glint | **4.8%** (15.2% raw) | `python -m aqaba_chl.turbidity.gate_a` |
| Sun-glint fraction | **67.3%** | `python -m aqaba_chl.turbidity.gate_b_report` |
| Reef-band signal ÷ noise floor | **1.16–1.60×** — no signal | as above |

## 4b · Coastal construction and dredging — Variable D

⚠ **Landsat and Sentinel-2 are never pooled.** Two grids, two records, two rows.

| Figure | Value | Command |
|---|---|---|
| Landsat annual composites | **43**, 1984–2026, 30 m | `python -m aqaba_chl.coastal.gate_d1 --sensor landsat` |
| Sentinel-2 annual composites | **12**, 2015–2026, 20 m | `python -m aqaba_chl.coastal.gate_d1 --sensor s2` |
| Coastal strip (0–2 km) / control strip (5–8 km) | **49.4 / 66.8 km²** (Landsat); 49.3 / 67.1 (S2) | as above |
| **Shoreline conversion, Landsat 1984–2026** | **1.051 km²** (0.579 reclaimed + 0.473 dredged) | `python -m aqaba_chl.coastal.gate_d1 --sensor landsat` |
| Flip-flop noise floor (median) | **0.134 km²** → **7.9×** | as above |
| Shoreline conversion, Sentinel-2 2015–2026 | 0.530 km², floor 0.379 → **1.4× — does NOT clear the 2× bar** | `--sensor s2` |
| Conversion inside the Reserve buffer | **0.229 km²** (Landsat) | as above |
| **Coastal surface changed, 2026** | **23.3%** against a **2.9%** inland control | as above |
| ⚠ Gate D2 against a *spatial* null — **superseded, do not quote** | ~~0 of 3~~ (the test was unavailable; see below) | — |
| ⚠ Coastal strip from *any* water — **do not quote** | ~~119.5 km²~~ (2.8× overcount; 239 inland ponds) | — |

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

## 5 · Pier / skin-bulk

| Figure | Value | Command |
|---|---|---|
| Pier in-situ SST record | **4,239 daily values**, 2004–2018 | `python -m aqaba_chl.thermal.gate_b4b` |
| Satellite−pier bias (time-of-day artefact, **not** cool skin) | **+2.161 K**, n = 134, seasonal −0.09→+3.46 K | as above |
| Satellite−CTD bias | −0.187 K, CI **spans zero** — cool skin **unresolved** | `python -m aqaba_chl.thermal.gate_b34` |
| Wind dependence of the offset | CTD +0.087 (p = 0.73); pier −0.060 (p = 0.49) — unresolved | `python -m aqaba_chl.thermal.gate_b4b` |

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
| TIRS "3,223 pixels" in the Reserve | Delivered-grid overcount; **249** independent |

⚠ **Climatology R² has four correct values** — 0.638 / 0.628 / 0.116 / 0.111 by space and
validation. State both every time. The skill baseline is **0.628** (log, LOYO).

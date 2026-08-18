# Figure spec — every visual, the command that makes it, and the caveat that travels with it

> **Status:** **ALL SEVEN RENDER** as of 2026-08-10 — `python -m aqaba_chl.figures --all`, exit 0. F4 was the last blocked one and it was never blocked on a download; see Tier 2
> **Last verified:** 2026-08-10 — all seven rendered, `--all` exit 0
> **Owns:** one row per visual — its claim, its input, its scope, and the caveat it must carry
> **Does not own:** the narrative ([mvp-demo-brief.md](../briefs/mvp-demo-brief.md)) · the canonical values
> ([../NUMBERS.md](../../NUMBERS.md)) · what may not be claimed (mvp-demo-brief.md §3)
> **Read when:** before drawing anything, and before putting any figure in front of a person

---

## Before you start — two things that are NOT in the repo

⚠ **`matplotlib` is not installed by `make install`.** It is declared in the `app` extra, so the
first command is:

```bash
uv pip install -e ".[app]"        # matplotlib, pyarrow, streamlit
```

⚠⚠ **Every input below is gitignored.** `data/**` is excluded on purpose and that line is
load-bearing — but it means a fresh clone has **none** of the artefacts these figures read. The
figures are unblocked on a machine that has already run the ingests, and blocked anywhere else
until it does.

Rebuild order and honest cost, if starting from a clean checkout:

| Input | Rebuild with | Cost |
| --- | --- | --- |
| `thermal_archive_series.csv` | `python -m aqaba_chl.thermal.archive` | ~10 min, network |
| `thermal_archive_land.csv` | `... --distance-from land --out ...` | ~15 min, network |
| `data/raw/sources/crw/gridded/` | year-chunked ERDDAP pull | **~2 h** — ~2 min per variable-year |
| `overpass_tide.csv` | `python -m aqaba_chl.sources.tides --write` | needs the **2.3 GB** EOT20 download first |
| `etopo_Aqaba.nc`, `s2_annual.nc` | earlier workstreams' ingests | already held; not re-derived here |

**So the figure work is a same-machine task, or a multi-hour rebuild.** Plan accordingly — and
⚠ do not let a figure silently render from a partial input: F3 in particular will look plausible
with half the archive missing, which is exactly the failure that produced a false finding on
2026-08-08.

---

## The rule this file exists to enforce

**A number is real only if a command prints it.** That rule has governed every value in this
project and has never been applied to its pictures — `docs/archive/chlorophyll-era-pages/dashboard.html` and its siblings were
hand-made and cannot be regenerated from anything.

⚠ **Extended here: a figure with no generating command is not a deliverable.** A hand-drawn chart
is a claim with the provenance stripped off, and it outlives the number it was drawn from.

Three things every figure must carry, in the figure itself and not in surrounding prose:

```text
  1  the SCOPE TAG        RESERVE · CORRIDOR · BOX · GULF — the convention in NUMBERS.md §0
  2  the CAVEAT           the sentence without which the picture misleads
  3  the SOURCE COMMAND   in the caption, so a reader can regenerate it
```

⚠ **A caveat in the slide notes is not carried.** It has to be on the image, because the image is
what gets screenshotted out of context.

---

## Tier 1 — the demo spine. Build these three first, in this order

> ✅ **BUILT** 2026-08-09 — `aqaba_chl/figures/{_style,f1_cross_sensor,f2_two_routes,f3_archive}.py`,
> registry + CLI in `figures/__init__.py`, guarded by `tests/test_figures.py`. Every value is
> computed live and stamped with its command; three things differ from the rows below, because a
> number is real only if a command prints it and these are what the commands now print:
> - **F1** blocked offset is **+0.262 K, CI [+0.126, +0.406]** on the current archive (the +0.276 K
>   below was an earlier run); the naive read is +0.34 K.
> - **F2** is stamped `python -m aqaba_chl.figures --only f2_two_routes`, not `sources.crw`: that
>   command runs the coverage probe and never reaches `cross_check_against_landsat`. That function
>   was also fitting each climatology on its **own** span, which a CRW cache reaching to 1986 turned
>   into a spurious −0.46 K "disagreement" — fixed to a **shared baseline** (`docs/record/decisions.md`
>   2026-08-09), now **−0.045 K, CI [−0.132, +0.042], n = 283, r = 0.72 — agrees**.
> - **F3** scopes its y-view to the physical SST range and states the **4 gross-range-fail scenes**
>   left off-scale, rather than letting an ~80 °C bad scene compress the record.

### F1 · The QC layer catching a real bias — **the strongest figure the project has**

| | |
| --- | --- |
| **Claim** | Landsat 8 runs +0.276 K warmer than Landsat 9, and the naive method would have said +0.424 K of pure seasonal drift |
| **Shows** | Two panels. Left: naive nearest-neighbour pairing, ±8 d, showing the scatter (sd 0.989 K). Right: the month × path/row blocked anomaly estimate with its CI. |
| **Input** | `data/processed/thermal_archive_series.csv` |
| **Command** | `python -m aqaba_chl.qc.cross_sensor` |
| **Scope** | `GULF` |
| **Caveat on the image** | "L8 and L9 never image this site on the same day — 8 days out of phase by design" |

⚠ The left panel is the point. **Showing the wrong method beside the right one is what makes this
a demonstration of judgement rather than a chart of a number.**

### F2 · Two independent routes to sea temperature, agreeing

| | |
| --- | --- |
| **Claim** | Our 100 m record and NOAA's 5 km record agree on anomalies to −0.043 K, CI [−0.130, +0.044], n = 283, r = 0.721 |
| **Shows** | Scatter of Landsat anomaly vs CoralTemp anomaly with a 1:1 line, plus the residual histogram and CI |
| **Input** | `data/raw/sources/crw/gridded/` + `thermal_archive_series.csv` |
| **Command** | `python -m aqaba_chl.sources.crw` |
| **Scope** | `RESERVE` cell |
| **Caveat on the image** | "**ANOMALIES, not temperatures** — CoralTemp is night-only, our overpass is 08:11 UTC" |

⚠⚠ **Never plot the absolute temperatures against each other.** `qc.checks.two_routes` refuses
that comparison in code and the figure must refuse it too. Day versus night is not a bias.

### F3 · The 42-year thermal archive, honestly drawn

| | |
| --- | --- |
| **Claim** | 1,435 scenes, 1984-04-15 → 2026-07-24, every year but 2012 |
| **Shows** | Scene mean temperature vs time, **coloured by instrument** (TM / ETM+ / TIRS), with the 2012 gap left visibly empty and the instrument boundaries marked |
| **Input** | `data/processed/thermal_archive_series.csv` |
| **Command** | `python -m aqaba_chl.thermal.archive` |
| **Scope** | `GULF` (the registered open-water patch) |
| **Caveat on the image** | "13 years at 100 m processed from a 42-year archive; instruments differ by up to 0.8 K and are **not** joined here" |

⚠⚠ **Do not draw a trend line through this.** Crossing the 2013 boundary means crossing an
uncorrected −0.811 K step, and a fitted slope across it would be an artefact with a p-value.
⚠ Leave 2012 empty rather than interpolating; the gap is a finding.

---

## Tier 2 — supporting, build after the spine

> ✅ **BUILT** 2026-08-09 — `aqaba_chl/figures/{f4_mask_resolution,f5_reserve_resolution,`
> `f6_tide_covariate,f7_inventory_timeline}.py`, registered through the `FIGURE` discovery the
> engine exposes, guarded by `tests/test_figures_supporting.py`. ⚠ `figures/__init__.py` and
> `figures/_style.py` are **untouched** by this change — F4–F7 register by existing, which is what
> the discovery mechanism is for.
>
> **F5, F6 and F7 render. Only F4 reports `BLOCKED`.** F6 renders wherever the EOT20 download has
> landed — it had not on the authoring machine, which is why this row once said otherwise.
>
> ⚠ **F7 crashed `--all` outright until 2026-08-09.** `sources.tides` reports
> `span=("any instant", "any instant")` unconditionally — a harmonic model predicts, it does not
> record — and F7 parsed both endpoints as years, raising `ValueError`. The CLI only catches
> `InputMissing`, so one row's span took the whole run down and F7 never wrote a file. Fixed by
> drawing an unparseable span as an **unbounded dashed band** rather than a bar, plus two sibling
> faults of the same shape: `n_records=None` (ERA5 is gridded, not a record set) formatted as a
> number, and sources with a count but no time dimension (Allen Coral Atlas 763, water geometry
> 1,673) captioned *"no in-box record"* — a statement the figure knew to be false.
> Guarded by `test_f7_survives_a_span_that_is_not_a_date_and_draws_it_as_unbounded`.
>
> What F4 is waiting on:
> - **F4** needs `data/raw/bathymetry/etopo_Aqaba.nc` **and**
>   `data/processed/coastal_composites/s2_annual.nc` — and a **third thing that is not a file**.
>   `sources.obis.OCC_FIELDS` deliberately does not pull `species` or `class`, so the cached OBIS
>   parquet cannot feed `water.mask_resolution_experiment` — which **has no caller anywhere in the
>   repo**. `python -m aqaba_chl.sources.water`, the row's command, runs the coverage probe and
>   never reaches the experiment. **So the 1,061 / 566 / 495 / 24,443 figures in `NUMBERS.md` were
>   produced out of band and no command currently prints them.** Widening `OCC_FIELDS` is
>   `sources/obis.py`'s owner's call, not this figure's.
>
>   ✅ **UNBLOCKED 2026-08-10, and the block was our own bug.** `OCC_FIELDS` now pulls `species`
>   and `class`, so the cached parquet feeds the experiment — but widening it was only half. The
>   figures had been declared irreproducible on the evidence that a rerun gave **1,283 species**
>   against the published **1,061**; the cause was that `mask_resolution_experiment` ignored
>   `classify`'s `inside_fine_footprint` array and **edge-clamped** the ~5% of records outside the
>   20 m composite, calling 62.9% of them water on no evidence. Restricted correctly, the published
>   figures return and the coarse count is **566 exactly**. F4 now renders, scoped to `GOA_NORTH`
>   via `water.EXPERIMENT_BOX`. See `docs/record/decisions.md` 2026-08-10 and `findings-log` trap 12.

>
>   | quantity | `NUMBERS.md` | reproduced 2026-08-09 |
>   | --- | --- | --- |
>   | records in the experiment | 40,003 | **42,040** |
>   | species, 20 m fine mask | 1,061 | **1,283** |
>   | ⚠ species, 1.8 km coarse mask | ~~566~~ | **680** |
>   | species lost to coarseness | 495 | **603** |
>   | Teleostei deleted by the coarse mask | 22,145 | **22,465** |
>
>   The out-of-band run used a record set 2,037 smaller than the one OBIS returns now, and nothing
>   in the repo records which. **So F4 cannot be unblocked without restating the `566`** — and that
>   number is load-bearing far outside this figure: `mvp-demo-brief.md` §3 names it, `tests/
>   test_claims.py` enforces it, F4 strikes it through, and the `1,061–2,225` bracket built on it is
>   stamped on F7's image. Restating it is a lead's decision, not a figure's, so F4 stays `BLOCKED`
>   and honest rather than rendering numbers that contradict the ledger.
>
> Four deviations from the rows below, each because the row could not be followed as written:
> - **F4's scope is `GULF`, not "north stretch".** That string is not in the `NUMBERS.md` §0
>   vocabulary and `_style.finish` rejects a scope outside it — correctly, since `BOX` is a
>   *different* 84.9 km² object and claiming it would be a mis-scope. The exact footprint
>   (lon 34.90–35.14, lat 29.35–29.55) is carried in the caveat instead. ⚠ `NUMBERS.md` rows 393
>   and 396 also use "north stretch" as a scope value, so the §0 vocabulary has a real gap here.
> - **F5 stamps two commands** — `benthic.reserve` draws the polygon, `sources.crw` prints the
>   26.8 km² / 9.6× / 3-cell census, and neither prints the other's half. Same convention F7's row
>   already uses.
> - **F7 draws 14 rows, not 9.** "9 sources, 8 reachable, 1 blocked" is stale: `inventory` now
>   probes **14** (5 with an in-box record) and `licences` audits **10**. The counts span
>   **1,452× — 3.2 orders of magnitude**, not four (153 WOD → 222,136 GBIF).
> - **F7 adds `NOT AUDITED` as a fifth colour.** Four inventory rows have no licence finding at
>   all, and "we never looked" is not "we looked and found no terms" — collapsing them into
>   `UNVERIFIED` is the same error the PSMSL row exists to prevent.
>
> ⚠ **F7 states the species bracket on the image.** GBIF's in-box count is **222,136**, which
> `mvp-demo-brief.md` §3 lists on the never-say list. It is drawn as an **occurrence** count with
> "marine species is the bracket 1,057–1,629 — never a record count" on the figure, so a reader who
> screenshots the panel cannot carry the record count away as a species count. **If §3's owner
> reads that ban as absolute rather than as a ban on the biodiversity reading, F7's annotation has
> to change — flag it before this goes in front of anyone.**

### F4 · Why a lon/lat box is the wrong geometry

| | |
| --- | --- |
| **Claim** | 61% of in-water records are called land by a 1.8 km mask; 495 species lost; what it deletes is reef fish |
| **Shows** | Two maps side by side, same OBIS points, coloured water/land under the 1.8 km and 20 m masks |
| **Command** | `python -m aqaba_chl.sources.water` |
| **Scope** | north stretch (the fine mask's footprint only) |
| **Caveat** | "the fine mask covers the northern stretch only — **not** the whole gulf" |

⚠ Label the species counts **1,061 (20 m)** and **566 (1.8 km)** with the 566 struck through or
explicitly marked *do not quote*. See mvp-demo-brief.md §3.

### F5 · The Reserve, at the resolution of each product

| | |
| --- | --- |
| **Claim** | One CRW cell is 26.8 km², 9.6× the 2.8 km² gazetted Reserve, which spans 3 cells |
| **Shows** | The gazetted polygon with CRW 5 km, ERA5 0.25°, EOT20 0.125° and our 100 m grids overlaid |
| **Input** | `aqaba_chl/benthic/reserve.py` geometry |
| **Command** | `python -m aqaba_chl.benthic.reserve` |
| **Scope** | `RESERVE` |
| **Caveat** | "only the 100 m grid resolves the property" |

**This figure does more work than any paragraph** — it makes "basin scale, not reserve scale"
self-evident and pre-empts the question about why we don't just use NOAA's product.

### F6 · Tide stage at every overpass

| | |
| --- | --- |
| **Claim** | 3,372 acquisitions stamped, −0.48 to +0.55 m |
| **Shows** | Tide height distribution per sensor, and the covariate against acquisition time |
| **Command** | `python -m aqaba_chl.sources.tides --write` |
| **Scope** | `RESERVE` (extrapolated 11.1 km) |
| **Caveat** | "**modelled and extrapolated** — EOT20 has no wet cell at the Reserve" |

### F7 · The source inventory as a picture

| | |
| --- | --- |
| **Claim** | 9 sources, 8 reachable, 1 blocked; spans and in-box counts differing by four orders of magnitude |
| **Shows** | A timeline bar per source with its span, annotated with the in-box count and the licence verdict colour |
| **Command** | `python -m aqaba_chl.sources.inventory` + `python -m aqaba_chl.sources.licences` |
| **Caveat** | "counts are IN-BOX; GOA_FULL spans four countries' waters" |

⚠ Colour by **licence verdict**, not by status — it turns the commercial constraint into
something a viewer sees rather than reads.

### F8 · Cross-sensor harmonisation offsets — the A-3 deliverable's figure

| | |
| --- | --- |
| **Claim** | ETM+ sits **−0.799 K [−1.05, −0.56]** from TIRS and L8 **+0.239 K [+0.11, +0.38]** from L9 — each an additive correction onto the later instrument, resolvable where its CI excludes zero |
| **Shows** | A forest plot: every measurable instrument-pair offset with its 95% CI, its operating-period overlap, and the ±0.112 K noise floor; zero marked |
| **Input** | `data/processed/thermal_archive_land.csv` |
| **Command** | `python -m aqaba_chl.figures --only f8_harmonisation` |
| **Scope** | `GULF` |
| **Caveat on the image** | "offsets are onto the LATER instrument's scale; each overlap is an operating period, NOT shared calendar years" |

✅ **BUILT 2026-08-10** — `aqaba_chl/figures/f8_harmonisation.py`, registered by existing
(`__init__.py`/`_style.py` untouched), the visual half of `deliverables/harmonisation/`
(`aqaba_chl/thermal/harmonisation.py`). Numbers recomputed after the archive recovery.

---

## Tier 3 — blocked, and the block is the honest content

| Figure | Blocked on | Say this instead of drawing an empty panel |
| --- | --- | --- |
| Marine heatwave climatology | the −0.811 K correction, then Variable G | "the prerequisite is a 0.8 K step we measured and have not yet corrected" |
| Thermal refugia map | Variable H, unstarted but unblocked | — build it; this is the cheapest real visual left |
| Vessel traffic density | a free GFW token | "blocked on a registration, not on data" |
| Sea-level trend | **nothing — Gate 1 failed** | "no Jordanian gauge exists; longest record 10 years, 38-year hole" |
| Jordanian coral cover | **nothing — forbidden** | "the only series is Eilat, and it is context" |

⚠⚠ **A failed gate gets a sentence, never a chart.** An empty or near-empty panel reads as a
missing feature; a stated negative with a number reads as rigour — and this project's negatives
are among its best work.

---

## House style for every figure

- **Dual output**: `.png` for slides and `.svg` for anything that will be zoomed.
- **Colour-blind safe**, and never red/green for pass/fail — use shape or position too.
- **Instruments always get the same colour** across F1, F3 and any later figure: TM, ETM+, TIRS.
  A reader who learns the mapping once should not relearn it.
- **Intervals, never bare points**, wherever a CI exists — and **never a single forecast line.**
  Every forecast is a fan or an interval. A solid line reads as certainty the model does not have,
  and it is what a viewer remembers after everything upstream carefully measured its own limits.
  `aqaba_chl/site/panel.py` is the reference implementation: two nested interval polygons are
  drawn before the median.
- **Caption carries the command.** Always.

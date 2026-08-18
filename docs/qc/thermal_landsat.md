# Measurement reliability — Landsat thermal archive (ours)

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../method/source-inventory.md](../method/source-inventory.md)) · what may be claimed from it ([../record/gate1-new-variables.md](../record/gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ❌ FAILING VALUES PRESENT — do not consume this stream without excluding them

| | |
| --- | --- |
| **Fitness** | ✅ **FIT** for long-baseline thermal change over the registered open-water patch, 1984-2026 — the one stream we originate, so nobody else's QC has seen it. ⚠ Scene means at 120 m on an 8-16 day cadence with a year-wide 2012 gap — NOT a Reserve-polygon product and NOT a daily series |
| **Role** | `originate` — ours: we measured it, and we own the error bar |
| **What it is** | scene-mean sea surface temperature at 120 m over the registered open-water patch, 1984-2026, from TM / ETM+ / TIRS |
| **Licence** | OURS — the scenes are USGS public domain; the series is this project's |
| **Provenance** | `python -m aqaba_chl.thermal.archive` |
| **Span** | 1984-04-15 → 2026-07-24 |
| **Values screened** | 1,452 across 1 variable(s) |

## What is actually held

| Measured | Value |
| --- | --- |
| scenes | 1,452 |
| instruments | tm 783, tirs 572, etm+ 97 |
| aggregation | 120 m (the coarsest instrument in the archive), NOT the 30 m grid |
| buffer rule | NON_WATER (registered). The alternative LAND rule holds 1,972 scenes against this run's 1,452 — see aqaba_chl.thermal.archive.DistanceFrom |

## 1 · QARTOD — the community tests, per value

Implementation is `ioos_qc` 2.3 except where marked. **The thresholds are ours** and are
in [`aqaba_chl/qc/qartod.py`](../../aqaba_chl/qc/qartod.py); they are the part of this
page worth arguing with.

### `sea_surface_temperature` — scene mean over the registered open-water patch  (°C)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 1,439 | · | 11 | 2 | · |
| spike | 1,389 | 2 | 55 | 6 | · |
| flat_line | 1,452 | · | · | · | · |
| climatology | 1,435 | · | 13 | 4 | · |
| **aggregate** | 1,384 | · | 61 | 7 | · |

68 of 1,452 values (4.68%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <15 or >36, suspect <19 or >32` | CRW 1985-2026 envelope over this basin, widened 3 K |
| spike | `suspect >2, fail >4` |  |
| rate_of_change | — | OFF — irregular 8-16 day sampling makes a per-hour rate undefined |
| flat_line | `suspect 3 obs, fail 5 obs, tolerance 1e-06` | an exact repeat of a scene mean to 1e-6 K is a duplicate, not weather |
| climatology | `±15 d window, median ± 3.0/5.0 σ_robust, min n=20` | self-fitted on this record — finds outliers, CANNOT find an offset |
| location | — | not configured |

**How the climatological envelope was built**

- **source** — SELF-FITTED on this record — no independent climatology exists for it
- **window** — ±15 days, wrapped at the year boundary
- **band** — median ± 3.0·σ_robust suspect, ± 5.0·σ_robust fail (σ_robust = IQR/1.349)
- **days covered** — 366 of 366
- **days too thin to estimate** — 0 (fewer than 20 values in window)
- **⚠ what it cannot find** — a systematic offset, a drift or a step — a self-fitted envelope moves with all three. Those are checks.era_step and checks.drift.

### `multi_variate` — QARTOD test 12

⚠ **`ioos_qc` does not ship this test.** The implementation is ours, written to the
QARTOD manual's description, and it is labelled as ours everywhere it appears.

**219 excursions in sea_surface_temperature over 841 shared timestamps; 145 corroborated by CoralTemp 5 km SST, 74 unexplained — the unexplained ones are what a human should look at**

| Flag | Values |
| --- | ---: |
| GOOD | 766 |
| NOT_EVALUATED | 1 |
| SUSPECT | 74 |

## 2 · The project checks — the ones no library ships

Each carries the incident that put it in the layer. A check that cannot run says so and
says why; **`NOT APPLICABLE` is not a pass.**

| Check | Outcome | Verdict |
| --- | --- | --- |
| [`era_step`](#era-step) | ❌ FAIL | 2 boundary/ies × 2 statistics — tm → etm+: step (median) -0.975 between tm and etm+, but a within-era slope exists — consistent with a trend, NOT established as an artefact ‖ etm+ → tirs: step (median) -0.692 between etm+ and tirs, but a within-era slope exists — consistent with a trend, NOT established as an artefact |
| [`two_routes`](#two-routes) | ✅ GOOD | Landsat 120 m anomaly (1985-04-01→2026-07-24 baseline) − CoralTemp 5 km anomaly (same baseline window) = -0.0500 [-0.2040, +0.1040], n=841  — agrees |
| [`sentinel`](#sentinel) | ✅ GOOD | sea_surface_temperature: no sentinel values found |
| [`grid_vs_instrument`](#grid-vs-instrument) | ❌ FAIL | grid 30 m is finer than the 100 m instrument — a pixel count on this grid overstates by 11.1x |
| [`declared_crs`](#declared-crs) | n/a | verified elsewhere — the reserve polygon's CRS is checked in aqaba_chl.benthic.reserve, and the scenes carry a UTM CRS read from the file rather than declared in a document |
| [`drift`](#drift) | n/a | no in-water reference exists for this record. checks.drift against no reference reduces to a slope test, which the era-step check already runs |

#### era_step

*Why this check exists:* NMP fluorometer: two undisclosed breaks, one rolling out station by station over eleven months. A step alone is not an artefact; a step with no within-era slope is.

**❌ FAIL** — 2 boundary/ies × 2 statistics — tm → etm+: step (median) -0.975 between tm and etm+, but a within-era slope exists — consistent with a trend, NOT established as an artefact ‖ etm+ → tirs: step (median) -0.692 between etm+ and tirs, but a within-era slope exists — consistent with a trend, NOT established as an artefact

- **eras** — instrument (TM / ETM+ / TIRS) — the boundary Variable G accumulates across. ⚠ The DEFINITIVE treatment is `python -m aqaba_chl.qc.cross_sensor`, which also restricts each pair to its operating-period intersection and blocks by month and path/row; this page runs the plain adjacent-pair check
- **variable** — sea_surface_temperature
- **scored on** — anomalies
- **tm → etm+ [mean]** — ⚠️ step (mean) -0.887 between tm and etm+, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-1.083, -0.6557]
- **tm → etm+ [median]** — ⚠️ step (median) -0.975 between tm and etm+, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-1.194, -0.8315]
- **tm → etm+ [boundary]** — ❌ 1 of 1 boundaries show a RESET the era means cannot show
- **etm+ → tirs [mean]** — ⚠️ step (mean) -0.858 between etm+ and tirs, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-1.017, -0.6974]
- **etm+ → tirs [median]** — ⚠️ step (median) -0.692 between etm+ and tirs, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-0.8211, -0.4969]
- **etm+ → tirs [boundary]** — ✅ no boundary reset at any era transition

#### two_routes

*Why this check exists:* Kd matchups projected at 54 from a proxy product, actually 12 on the real one.

**✅ GOOD** — Landsat 120 m anomaly (1985-04-01→2026-07-24 baseline) − CoralTemp 5 km anomaly (same baseline window) = -0.0500 [-0.2040, +0.1040], n=841  — agrees

- **n** — 841
- **bias** — -0.04997957119457861
- **ci** — (-0.20399951637638203, 0.10404037398722482)
- **rmse** — 2.278059607906171

#### sentinel

*Why this check exists:* 29 Secchi zeros, all-zero OPeNDAP arrays, exact zeros in the fluorometer record, and PSMSL's -99999 — all syntactically perfect measurements.

**✅ GOOD** — sea_surface_temperature: no sentinel values found

- **sea_surface_temperature** — no sentinel values found; longest identical run 1

#### grid_vs_instrument

*Why this check exists:* Landsat surface temperature delivered on a 30 m grid from a 100 m instrument; a pixel count off by 12.8x.

**❌ FAIL** — grid 30 m is finer than the 100 m instrument — a pixel count on this grid overstates by 11.1x

- **delivered grid** — 30 m
- **instrument footprint** — 100 m
- **pixel-count inflation** — 11.1x

#### declared_crs

*Why this check exists:* The AMR Management Plan's boundary table, labelled UTM, is Jordan Transverse Mercator. Three candidate CRSs each put the reserve in a different country.

**NOT APPLICABLE** — verified elsewhere — the reserve polygon's CRS is checked in aqaba_chl.benthic.reserve, and the scenes carry a UTM CRS read from the file rather than declared in a document

#### drift

*Why this check exists:* The failure mode any in-water deployment will have, and the reason a sensor team needs this layer at all.

**NOT APPLICABLE** — no in-water reference exists for this record. checks.drift against no reference reduces to a slope test, which the era-step check already runs

## 3 · What this page does NOT say

⚠⚠ **A clean flag table is a statement about values, not about fitness for a purpose.**
Every sentence below survives a perfect QARTOD score.

The **verdict** is the `Fitness` row at the top of this page. This section is the
evidence behind it, and it does not carry the verdict — a reader choosing a stream has
to see the answer without reading this far.

- This is the ONE stream in this report that we originate, so nobody else's QC has seen it. That is the argument for running the layer on it first.
- Scene means over an open-water patch, NOT a Reserve-scale product and NOT a daily series — the cadence is 8-16 days and the 2012 gap is a whole year wide.

---

## Reproduce this page

```bash
python -m aqaba_chl.thermal.archive
python -m aqaba_chl.qc.report --stream thermal_landsat --write
```

⚠ `ioos_qc` is an optional extra. Install it first — `pip install -e ".[qc]"` — or the run stops part-way with `ModuleNotFoundError: No module named 'ioos_qc'`.


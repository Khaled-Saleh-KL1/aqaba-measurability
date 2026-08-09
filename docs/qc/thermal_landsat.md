# Measurement reliability — Landsat thermal archive (ours)

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-09, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../source-inventory.md](../source-inventory.md)) · what may be claimed from it ([../gate1-new-variables.md](../gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ❌ FAILING VALUES PRESENT — do not consume this stream without excluding them

| | |
| --- | --- |
| **Role** | `originate` — ours: we measured it, and we own the error bar |
| **What it is** | scene-mean sea surface temperature at 120 m over the registered open-water patch, 1984-2026, from TM / ETM+ / TIRS |
| **Licence** | OURS — the scenes are USGS public domain; the series is this project's |
| **Provenance** | `python -m aqaba_chl.thermal.archive` |
| **Span** | 1984-04-15 → 2026-07-24 |
| **Values screened** | 1,435 across 1 variable(s) |

## What is actually held

| Measured | Value |
| --- | --- |
| scenes | 1,435 |
| instruments | tm 770, tirs 569, etm+ 96 |
| aggregation | 120 m (the coarsest instrument in the archive), NOT the 30 m grid |
| buffer rule | NON_WATER (registered). The alternative LAND rule holds 1,909 scenes against this run's 1,435 — see aqaba_chl.thermal.archive.DistanceFrom |

## 1 · QARTOD — the community tests, per value

Implementation is `ioos_qc` 2.3 except where marked. **The thresholds are ours** and are
in [`aqaba_chl/qc/qartod.py`](../../aqaba_chl/qc/qartod.py); they are the part of this
page worth arguing with.

### `sea_surface_temperature` — scene mean over the registered open-water patch  (°C)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 1,422 | · | 11 | 2 | · |
| spike | 1,374 | 2 | 53 | 6 | · |
| flat_line | 1,435 | · | · | · | · |
| climatology | 1,418 | · | 13 | 4 | · |
| **aggregate** | 1,369 | · | 59 | 7 | · |

66 of 1,435 values (4.60%) carry a SUSPECT or worse aggregate flag.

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

**205 excursions in sea_surface_temperature over 801 shared timestamps; 136 corroborated by CoralTemp 5 km SST, 69 unexplained — the unexplained ones are what a human should look at**

| Flag | Values |
| --- | ---: |
| GOOD | 731 |
| NOT_EVALUATED | 1 |
| SUSPECT | 69 |

## 2 · The project checks — the ones no library ships

Each carries the incident that put it in the layer. A check that cannot run says so and
says why; **`NOT APPLICABLE` is not a pass.**

| Check | Outcome | Verdict |
| --- | --- | --- |
| [`era_step`](#era-step) | ⚠️ SUSPECT | 2 boundary/ies × 2 statistics — tm → etm+: step (median) -0.970 between tm and etm+, but a within-era slope exists — consistent with a trend, NOT established as an artefact ‖ etm+ → tirs: step (median) -0.684 between etm+ and tirs, but a within-era slope exists — consistent with a trend, NOT established as an artefact |
| [`two_routes`](#two-routes) | ✅ GOOD | Landsat 120 m anomaly (1986-01-01→2025-12-31 baseline) − CoralTemp 5 km anomaly (same baseline window) = -0.0534 [-0.2144, +0.1075], n=801  — agrees |
| [`sentinel`](#sentinel) | ✅ GOOD | sea_surface_temperature: no sentinel values found |
| [`grid_vs_instrument`](#grid-vs-instrument) | ❌ FAIL | grid 30 m is finer than the 100 m instrument — a pixel count on this grid overstates by 11.1x |
| [`declared_crs`](#declared-crs) | n/a | verified elsewhere — the reserve polygon's CRS is checked in aqaba_chl.benthic.reserve, and the scenes carry a UTM CRS read from the file rather than declared in a document |
| [`drift`](#drift) | n/a | no in-water reference exists for this record. checks.drift against no reference reduces to a slope test, which the era-step check already runs |

#### era_step

*Why this check exists:* NMP fluorometer: two undisclosed breaks, one rolling out station by station over eleven months. A step alone is not an artefact; a step with no within-era slope is.

**⚠️ SUSPECT** — 2 boundary/ies × 2 statistics — tm → etm+: step (median) -0.970 between tm and etm+, but a within-era slope exists — consistent with a trend, NOT established as an artefact ‖ etm+ → tirs: step (median) -0.684 between etm+ and tirs, but a within-era slope exists — consistent with a trend, NOT established as an artefact

- **eras** — instrument (TM / ETM+ / TIRS) — the boundary Variable G accumulates across. ⚠ The DEFINITIVE treatment is `python -m aqaba_chl.qc.cross_sensor`, which also restricts each pair to its operating-period intersection and blocks by month and path/row; this page runs the plain adjacent-pair check
- **variable** — sea_surface_temperature
- **scored on** — anomalies
- **tm → etm+ [mean]** — ⚠️ step (mean) -0.882 between tm and etm+, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-1.077, -0.6477]
- **tm → etm+ [median]** — ⚠️ step (median) -0.970 between tm and etm+, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-1.193, -0.8301]
- **etm+ → tirs [mean]** — ⚠️ step (mean) -0.851 between etm+ and tirs, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-1.014, -0.6905]
- **etm+ → tirs [median]** — ⚠️ step (median) -0.684 between etm+ and tirs, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-0.8146, -0.4924]

#### two_routes

*Why this check exists:* Kd matchups projected at 54 from a proxy product, actually 12 on the real one.

**✅ GOOD** — Landsat 120 m anomaly (1986-01-01→2025-12-31 baseline) − CoralTemp 5 km anomaly (same baseline window) = -0.0534 [-0.2144, +0.1075], n=801  — agrees

- **n** — 801
- **bias** — -0.053448846509416115
- **ci** — (-0.21440212519197008, 0.10750443217313785)
- **rmse** — 2.3232915230581863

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

- This is the ONE stream in this report that we originate, so nobody else's QC has seen it. That is the argument for running the layer on it first.
- Scene means over an open-water patch, NOT a Reserve-scale product and NOT a daily series — the cadence is 8-16 days and the 2012 gap is a whole year wide.

---

## Reproduce this page

```bash
python -m aqaba_chl.thermal.archive
python -m aqaba_chl.qc.report --stream thermal_landsat --write
```


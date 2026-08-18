# Measurement reliability — NMP / IUI Eilat CTD record

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../method/source-inventory.md](../method/source-inventory.md)) · what may be claimed from it ([../record/gate1-new-variables.md](../record/gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ❌ FAILING VALUES PRESENT — do not consume this stream without excluding them

| | |
| --- | --- |
| **Fitness** | ⚠️ **NOT FIT** for any Jordanian or Reserve-scoped claim, and any use of the fluorometer before its era-split check has run — EILAT, NOT JORDAN, and the record carries at least two undisclosed fluorometer breaks, one rolling out station by station over eleven months. Ten stations inside 6.4 x 6.6 km are not ten independent matchups. Fit as explicitly labelled regional context |
| **Role** | `serve-as-context` — theirs, attributed, at their resolution — never restated as our result |
| **What it is** | surface temperature, salinity and fluorescence from Eilat's National Monitoring Program, 2004- |
| **Licence** | ❓ UNVERIFIED — open published data, downloaded openly. Cite as open regional scientific data; imply no relationship with its operators |
| **Provenance** | `data/processed/nmp_ctd_binned.parquet  (ingest: aqaba_chl.insitu)` |
| **Span** | 2004-01-18 → 2018-12-10 |
| **Values screened** | 2,784 across 3 variable(s) |

## What is actually held

| Measured | Value |
| --- | --- |
| surface samples | 928 |
| stations | 4 — A, B, FF, OS |
| span | 2004-01-18 → 2018-12-10 |
| cast labels that would not parse | 14 (counted, not silently dropped) |
| exact zeros in fluorescence | 16 |

## 1 · QARTOD — the community tests, per value

Implementation is `ioos_qc` 2.3 except where marked. **The thresholds are ours** and are
in [`aqaba_chl/qc/qartod.py`](../../aqaba_chl/qc/qartod.py); they are the part of this
page worth arguing with.

### `temperature` — 0-1 m bin  (°C)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 928 | · | · | · | · |
| spike | 923 | 2 | 3 | · | · |
| location | 928 | · | · | · | · |
| **aggregate** | 925 | · | 3 | · | · |

3 of 928 values (0.32%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <15 or >36, suspect <19 or >32` | the Gulf of Aqaba is ~21 C at depth year-round; a 15 C floor is well under anything this basin produces at any depth |
| spike | `suspect >2, fail >4` |  |
| rate_of_change | — | not configured |
| flat_line | ⚠️ **CONFIGURED BUT COULD NOT RUN** — `suspect 5 obs, fail 10 obs, tolerance 1e-09` | the median interval between observations is not positive (0 s), so the observations-to-seconds conversion is undefined. A run of identical values is still caught by checks.sentinel's longest-identical-run figure |
| climatology | — | OFF — a profile's value depends on depth far more than on day of year, so a DOY envelope pooled over depth is meaningless |
| location | `bbox (34.2, 27.9, 35.2, 29.55)` | GOA_FULL. A cast outside the box in a file selected BY box is a coordinate error, ours or theirs |

### `salinity` — 0-1 m bin  (PSU)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 913 | · | 5 | 10 | · |
| spike | 878 | 2 | 13 | 35 | · |
| location | 928 | · | · | · | · |
| **aggregate** | 880 | · | 13 | 35 | · |

48 of 928 values (5.17%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <30 or >45, suspect <38 or >42` | 40.0-40.9 PSU is the normal range for this basin; a 35 PSU 'global ocean' suspect band would flag nothing and miss a freshening |
| spike | `suspect >0.5, fail >1` |  |
| rate_of_change | — | not configured |
| flat_line | ⚠️ **CONFIGURED BUT COULD NOT RUN** — `suspect 5 obs, fail 10 obs, tolerance 1e-09` | the median interval between observations is not positive (0 s), so the observations-to-seconds conversion is undefined. A run of identical values is still caught by checks.sentinel's longest-identical-run figure |
| climatology | — | not configured |
| location | `bbox (34.2, 27.9, 35.2, 29.55)` |  |

### `fluorescence` — 0-1 m bin — the record with the documented undisclosed discontinuity  (raw)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 918 | · | 2 | · | 8 |
| spike | 909 | 4 | 3 | 4 | 8 |
| **aggregate** | 913 | · | 3 | 4 | 8 |

15 of 928 values (1.62%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-0.5 or >500, suspect <0 or >100` |  |
| spike | `suspect >20, fail >50` |  |
| rate_of_change | — | not configured |
| flat_line | ⚠️ **CONFIGURED BUT COULD NOT RUN** — `suspect 5 obs, fail 10 obs, tolerance 1e-09` | the median interval between observations is not positive (0 s), so the observations-to-seconds conversion is undefined. A run of identical values is still caught by checks.sentinel's longest-identical-run figure |
| climatology | — | not configured |
| location | — | not configured |
| ⚠ why the ranges are wide | — | this record's documented defect is a station-by-station discontinuity and exact zeros, NOT out-of-range values. Every value passes the gross range. See checks.era_step and checks.sentinel, which are what catch it. |

### `multi_variate` — QARTOD test 12

⚠ **`ioos_qc` does not ship this test.** The implementation is ours, written to the
QARTOD manual's description, and it is labelled as ours everywhere it appears.

Not configured for this stream: no second, *independent* variable is available on a
shared time axis.

## 2 · The project checks — the ones no library ships

Each carries the incident that put it in the layer. A check that cannot run says so and
says why; **`NOT APPLICABLE` is not a pass.**

| Check | Outcome | Verdict |
| --- | --- | --- |
| [`era_step`](#era-step) | ❌ FAIL | 2 boundary/ies × 2 statistics — 2004-2007 → 2009-2011: step (median) +9.361 between 2004-2007 and 2009-2011, but a within-era slope exists — consistent with a trend, NOT established as an artefact ‖ 2009-2011 → 2012-: step (median) +0.183 between 2009-2011 and 2012-, but a within-era slope exists — consistent with a trend, NOT established as an artefact |
| [`two_routes`](#two-routes) | n/a | no second route to Eilat's fluorometer exists |
| [`sentinel`](#sentinel) | ⚠️ SUSPECT | temperature: no sentinel values found · salinity: no sentinel values found · fluorescence: sentinel values present: 16 exact zeros |
| [`grid_vs_instrument`](#grid-vs-instrument) | n/a | point casts have no grid |
| [`declared_crs`](#declared-crs) | n/a | station coordinates are degrees-decimal-minutes in the methods page and were converted once, with the lat/lon order checked against the Hebrew header — see config.NMP_STATIONS |
| [`drift`](#drift) | n/a | [untested] — checks.drift has no fouled deployment to run against and no in-water reference for this stream. It is the check the sensor team's data will need on arrival |

#### era_step

*Why this check exists:* NMP fluorometer: two undisclosed breaks, one rolling out station by station over eleven months. A step alone is not an artefact; a step with no within-era slope is.

**❌ FAIL** — 2 boundary/ies × 2 statistics — 2004-2007 → 2009-2011: step (median) +9.361 between 2004-2007 and 2009-2011, but a within-era slope exists — consistent with a trend, NOT established as an artefact ‖ 2009-2011 → 2012-: step (median) +0.183 between 2009-2011 and 2012-, but a within-era slope exists — consistent with a trend, NOT established as an artefact

- **eras** — the documented fluorometer discontinuity — see docs/findings/nmp-fluorometer-discontinuity.md
- **variable** — fluorescence
- **scored on** — raw values
- **2004-2007 → 2009-2011 [mean]** — ✅ no LEVEL SHIFT detected (mean) between 2004-2007 and 2009-2011 — this test compares era AVERAGES and cannot see a boundary reset; see checks.era_boundary  ·  95% CI [-3.522, +9.001]
- **2004-2007 → 2009-2011 [median]** — ⚠️ step (median) +9.361 between 2004-2007 and 2009-2011, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [+7.447, +10.76]
- **2004-2007 → 2009-2011 [boundary]** — ✅ no boundary reset at any era transition
- **2004-2007 → 2009-2011 ⚠ DISAGREEMENT** — the mean-based test finds no step and the median-based test does. That is a heavy tail in one era, not an absence of a step — read the median row.
- **2009-2011 → 2012- [mean]** — ✅ no LEVEL SHIFT detected (mean) between 2009-2011 and 2012- — this test compares era AVERAGES and cannot see a boundary reset; see checks.era_boundary  ·  95% CI [-0.0208, +11.99]
- **2009-2011 → 2012- [median]** — ⚠️ step (median) +0.183 between 2009-2011 and 2012-, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [+0.151, +0.2249]
- **2009-2011 → 2012- [boundary]** — ❌ 1 of 1 boundaries show a RESET the era means cannot show
- **2009-2011 → 2012- ⚠ DISAGREEMENT** — the mean-based test finds no step and the median-based test does. That is a heavy tail in one era, not an absence of a step — read the median row.

#### two_routes

*Why this check exists:* Kd matchups projected at 54 from a proxy product, actually 12 on the real one.

**NOT APPLICABLE** — no second route to Eilat's fluorometer exists

#### sentinel

*Why this check exists:* 29 Secchi zeros, all-zero OPeNDAP arrays, exact zeros in the fluorometer record, and PSMSL's -99999 — all syntactically perfect measurements.

**⚠️ SUSPECT** — temperature: no sentinel values found · salinity: no sentinel values found · fluorescence: sentinel values present: 16 exact zeros

- **temperature** — no sentinel values found; longest identical run 2
- **salinity** — no sentinel values found; longest identical run 1
- **fluorescence** — sentinel values present: 16 exact zeros; longest identical run 5

#### grid_vs_instrument

*Why this check exists:* Landsat surface temperature delivered on a 30 m grid from a 100 m instrument; a pixel count off by 12.8x.

**NOT APPLICABLE** — point casts have no grid

#### declared_crs

*Why this check exists:* The AMR Management Plan's boundary table, labelled UTM, is Jordan Transverse Mercator. Three candidate CRSs each put the reserve in a different country.

**NOT APPLICABLE** — station coordinates are degrees-decimal-minutes in the methods page and were converted once, with the lat/lon order checked against the Hebrew header — see config.NMP_STATIONS

#### drift

*Why this check exists:* The failure mode any in-water deployment will have, and the reason a sensor team needs this layer at all.

**NOT APPLICABLE** — [untested] — checks.drift has no fouled deployment to run against and no in-water reference for this stream. It is the check the sensor team's data will need on arrival

## 3 · What this page does NOT say

⚠⚠ **A clean flag table is a statement about values, not about fitness for a purpose.**
Every sentence below survives a perfect QARTOD score.

The **verdict** is the `Fitness` row at the top of this page. This section is the
evidence behind it, and it does not carry the verdict — a reader choosing a stream has
to see the answer without reading this far.

- EILAT, NOT JORDAN. Context only, explicitly labelled, and never presented as a Jordanian measurement. Cite it as open regional scientific data.
- THE ERA-SPLIT CHECK IS MANDATORY BEFORE ANY VARIABLE USES THIS RECORD. At least two undisclosed breaks, one rolling out station by station over eleven months.
- Ten stations inside 6.4 x 6.6 km. Treating them as ten independent matchups is pseudo-replication.

---

## Reproduce this page

```bash
data/processed/nmp_ctd_binned.parquet  (ingest: aqaba_chl.insitu)
python -m aqaba_chl.qc.report --stream nmp_ctd --write
```

⚠ `ioos_qc` is an optional extra. Install it first — `pip install -e ".[qc]"` — or the run stops part-way with `ModuleNotFoundError: No module named 'ioos_qc'`.


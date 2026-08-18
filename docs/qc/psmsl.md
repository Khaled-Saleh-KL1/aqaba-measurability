# Measurement reliability — PSMSL tide gauges

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../method/source-inventory.md](../method/source-inventory.md)) · what may be claimed from it ([../record/gate1-new-variables.md](../record/gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ❌ FAILING VALUES PRESENT — do not consume this stream without excluding them

| | |
| --- | --- |
| **Fitness** | ⚠️ **NOT FIT** for the tide-stage covariate it was brought into this project for — MONTHLY MEANS — the tidal signal has been averaged out by construction. Metric datum, so the gauges have no datum continuity and must not be spliced, and every PSMSL holding in this gulf is at the Israeli end |
| **Role** | `ingest+add` — ours to quality-control and fuse; the measurement is theirs |
| **What it is** | monthly mean sea level, metric datum, for every gauge in GOA_FULL |
| **Licence** | ❓ UNVERIFIED — no licence text was found anywhere on psmsl.org. Do not rely on it in a deliverable until someone reads the actual terms |
| **Provenance** | `python -m aqaba_chl.sources.psmsl` |
| **Span** | 1962-01-16 → 2019-12-17 |
| **Values screened** | 275 across 3 variable(s) |
| **Inventory row** | [`psmsl`](../method/source-inventory.md) |

## What is actually held

| Measured | Value |
| --- | --- |
| stations cached | 3 |
| -99999 sentinels present in the raw files | 11 |
| Jordanian gauges | 0 — every PSMSL holding in this gulf is at the Israeli end |

## 1 · QARTOD — the community tests, per value

Implementation is `ioos_qc` 2.3 except where marked. **The thresholds are ours** and are
in [`aqaba_chl/qc/qartod.py`](../../aqaba_chl/qc/qartod.py); they are the part of this
page worth arguing with.

### `sea_level_1022` — PSMSL station 1022, metric datum, monthly means  (mm)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 108 | · | · | 11 | · |
| spike | 92 | 2 | 2 | 23 | · |
| flat_line | 119 | · | · | · | · |
| climatology | 108 | · | · | 11 | · |
| **aggregate** | 92 | · | 2 | 25 | · |

27 of 119 values (22.69%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-4962 or >5038, suspect <-1962 or >2038` | THIS STATION'S OWN median (38 mm) ± 2 m suspect, ± 5 m fail. A metric datum is arbitrary, so an absolute band is not a statement about the sea |
| spike | `suspect >200, fail >500` |  |
| rate_of_change | — | not configured |
| flat_line | `suspect 4 obs, fail 8 obs, tolerance 1e-06` |  |
| climatology | `±45 d window, median ± 3.0/5.0 σ_robust, min n=10` |  |
| location | — | not configured |
| ⚠ what it cannot find | — | a datum offset or a datum change. That is what the RLR product removes, and these are metric files |
| ⚠ sentinel | — | -99999 is PSMSL's missing marker. It is caught here by the gross range AND by checks.sentinel, which is the intended redundancy |

**How the climatological envelope was built**

- **source** — SELF-FITTED on this record — no independent climatology exists for it
- **window** — ±45 days, wrapped at the year boundary
- **band** — median ± 3.0·σ_robust suspect, ± 5.0·σ_robust fail (σ_robust = IQR/1.349)
- **days covered** — 366 of 366
- **days too thin to estimate** — 0 (fewer than 10 values in window)
- **⚠ what it cannot find** — a systematic offset, a drift or a step — a self-fitted envelope moves with all three. Those are checks.era_step and checks.drift.

### `sea_level_2148` — PSMSL station 2148, metric datum, monthly means  (mm)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 48 | · | · | · | · |
| spike | 46 | 2 | · | · | · |
| flat_line | 48 | · | · | · | · |
| climatology | 47 | · | 1 | · | · |
| **aggregate** | 47 | · | 1 | · | · |

1 of 48 values (2.08%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-4685 or >5315, suspect <-1685 or >2315` | THIS STATION'S OWN median (315 mm) ± 2 m suspect, ± 5 m fail. A metric datum is arbitrary, so an absolute band is not a statement about the sea |
| spike | `suspect >200, fail >500` |  |
| rate_of_change | — | not configured |
| flat_line | `suspect 4 obs, fail 8 obs, tolerance 1e-06` |  |
| climatology | `±45 d window, median ± 3.0/5.0 σ_robust, min n=10` |  |
| location | — | not configured |
| ⚠ what it cannot find | — | a datum offset or a datum change. That is what the RLR product removes, and these are metric files |
| ⚠ sentinel | — | -99999 is PSMSL's missing marker. It is caught here by the gross range AND by checks.sentinel, which is the intended redundancy |

**How the climatological envelope was built**

- **source** — SELF-FITTED on this record — no independent climatology exists for it
- **window** — ±45 days, wrapped at the year boundary
- **band** — median ± 3.0·σ_robust suspect, ± 5.0·σ_robust fail (σ_robust = IQR/1.349)
- **days covered** — 360 of 366
- **days too thin to estimate** — 6 (fewer than 10 values in window)
- **⚠ what it cannot find** — a systematic offset, a drift or a step — a self-fitted envelope moves with all three. Those are checks.era_step and checks.drift.

### `sea_level_2149` — PSMSL station 2149, metric datum, monthly means  (mm)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 108 | · | · | · | · |
| spike | 106 | 2 | · | · | · |
| flat_line | 108 | · | · | · | · |
| climatology | 108 | · | · | · | · |
| **aggregate** | 108 | · | · | · | · |

0 of 108 values (0.00%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-4675.5 or >5324.5, suspect <-1675.5 or >2324.5` | THIS STATION'S OWN median (324 mm) ± 2 m suspect, ± 5 m fail. A metric datum is arbitrary, so an absolute band is not a statement about the sea |
| spike | `suspect >200, fail >500` |  |
| rate_of_change | — | not configured |
| flat_line | `suspect 4 obs, fail 8 obs, tolerance 1e-06` |  |
| climatology | `±45 d window, median ± 3.0/5.0 σ_robust, min n=10` |  |
| location | — | not configured |
| ⚠ what it cannot find | — | a datum offset or a datum change. That is what the RLR product removes, and these are metric files |
| ⚠ sentinel | — | -99999 is PSMSL's missing marker. It is caught here by the gross range AND by checks.sentinel, which is the intended redundancy |

**How the climatological envelope was built**

- **source** — SELF-FITTED on this record — no independent climatology exists for it
- **window** — ±45 days, wrapped at the year boundary
- **band** — median ± 3.0·σ_robust suspect, ± 5.0·σ_robust fail (σ_robust = IQR/1.349)
- **days covered** — 366 of 366
- **days too thin to estimate** — 0 (fewer than 10 values in window)
- **⚠ what it cannot find** — a systematic offset, a drift or a step — a self-fitted envelope moves with all three. Those are checks.era_step and checks.drift.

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
| [`era_step`](#era-step) | n/a | no era boundary is defined for this stream |
| [`two_routes`](#two-routes) | n/a | there is no second route. No Jordanian gauge exists and the altimetry alternative cannot resolve a 25 km gulf |
| [`sentinel`](#sentinel) | ❌ FAIL | sea_level_1022: sentinel values present: 11 x -99999, 1 exact zeros · sea_level_2148: no sentinel values found · sea_level_2149: no sentinel values found |
| [`grid_vs_instrument`](#grid-vs-instrument) | n/a | a point gauge has no grid |
| [`declared_crs`](#declared-crs) | n/a | station positions are lon/lat in the catalogue file |
| [`drift`](#drift) | n/a | gauge drift is real and is a datum question. It is exactly what the RLR product exists to handle, and these are METRIC files, so the check would be measuring the datum rather than the instrument |

#### era_step

*Why this check exists:* NMP fluorometer: two undisclosed breaks, one rolling out station by station over eleven months. A step alone is not an artefact; a step with no within-era slope is.

**NOT APPLICABLE** — no era boundary is defined for this stream

#### two_routes

*Why this check exists:* Kd matchups projected at 54 from a proxy product, actually 12 on the real one.

**NOT APPLICABLE** — there is no second route. No Jordanian gauge exists and the altimetry alternative cannot resolve a 25 km gulf

#### sentinel

*Why this check exists:* 29 Secchi zeros, all-zero OPeNDAP arrays, exact zeros in the fluorometer record, and PSMSL's -99999 — all syntactically perfect measurements.

**❌ FAIL** — sea_level_1022: sentinel values present: 11 x -99999, 1 exact zeros · sea_level_2148: no sentinel values found · sea_level_2149: no sentinel values found

- **sea_level_1022** — sentinel values present: 11 x -99999, 1 exact zeros; longest identical run 4
- **sea_level_2148** — no sentinel values found; longest identical run 1
- **sea_level_2149** — no sentinel values found; longest identical run 1

#### grid_vs_instrument

*Why this check exists:* Landsat surface temperature delivered on a 30 m grid from a 100 m instrument; a pixel count off by 12.8x.

**NOT APPLICABLE** — a point gauge has no grid

#### declared_crs

*Why this check exists:* The AMR Management Plan's boundary table, labelled UTM, is Jordan Transverse Mercator. Three candidate CRSs each put the reserve in a different country.

**NOT APPLICABLE** — station positions are lon/lat in the catalogue file

#### drift

*Why this check exists:* The failure mode any in-water deployment will have, and the reason a sensor team needs this layer at all.

**NOT APPLICABLE** — gauge drift is real and is a datum question. It is exactly what the RLR product exists to handle, and these are METRIC files, so the check would be measuring the datum rather than the instrument

## 3 · What this page does NOT say

⚠⚠ **A clean flag table is a statement about values, not about fitness for a purpose.**
Every sentence below survives a perfect QARTOD score.

The **verdict** is the `Fitness` row at the top of this page. This section is the
evidence behind it, and it does not carry the verdict — a reader choosing a stream has
to see the answer without reading this far.

- Monthly means. The tidal signal has been averaged out by construction, so this cannot supply the tide-stage covariate it was brought in for.
- Metric datum, not RLR. Metric-only stations have no datum continuity and MUST NOT be spliced together to manufacture a longer record.
- The licence is UNVERIFIED — no terms were found anywhere on psmsl.org.

---

## Reproduce this page

```bash
python -m aqaba_chl.sources.psmsl
python -m aqaba_chl.qc.report --stream psmsl --write
```

⚠ `ioos_qc` is an optional extra. Install it first — `pip install -e ".[qc]"` — or the run stops part-way with `ModuleNotFoundError: No module named 'ioos_qc'`.


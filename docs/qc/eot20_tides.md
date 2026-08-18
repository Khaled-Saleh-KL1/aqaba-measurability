# Measurement reliability — EOT20 tide stage at overpass

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../method/source-inventory.md](../method/source-inventory.md)) · what may be claimed from it ([../record/gate1-new-variables.md](../record/gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ⚠️ SUSPECT VALUES PRESENT — a human should look at the flagged rows

| | |
| --- | --- |
| **Fitness** | ✅ **FIT** for tide stage at each satellite acquisition instant, as a covariate — a MODEL OUTPUT and not a measurement, which is why it cannot drift, foul or lose a calibration; the 11.1 km extrapolation to the nearest wet cell is justified by a measured spatial-uniformity budget. ⚠ It carries no information about the real water |
| **Role** | `ingest+add` — ours to quality-control and fuse; the measurement is theirs |
| **What it is** | predicted tide height at every satellite acquisition instant, 2014-2026 |
| **Licence** | ✅ VERIFIED_OPEN — CC-BY 4.0 (SEANOE), commercial use permitted with attribution |
| **Provenance** | `python -m aqaba_chl.sources.tides --write` |
| **Span** | 2013-04-08 → 2026-08-06 |
| **Values screened** | 2,458 across 1 variable(s) |
| **Inventory row** | [`tides`](../method/source-inventory.md) |

## What is actually held

| Measured | Value |
| --- | --- |
| acquisitions | 2,458 unique instants of 3,372 rows |
| range | -0.48 … +0.55 m |
| extrapolated from the nearest wet cell | 2,458 |
| nearest wet cell | 29.375 N, 34.875 E — 11.1 km from the Reserve |

## 1 · QARTOD — the community tests, per value

Implementation is `ioos_qc` 2.3 except where marked. **The thresholds are ours** and are
in [`aqaba_chl/qc/qartod.py`](../../aqaba_chl/qc/qartod.py); they are the part of this
page worth arguing with.

### `tide_height` — EOT20 predicted height at each acquisition instant  (m)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 2,458 | · | · | · | · |
| spike | 2,358 | 2 | 98 | · | · |
| flat_line | 2,458 | · | · | · | · |
| **aggregate** | 2,360 | · | 98 | · | · |

98 of 2,458 values (3.99%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-1.5 or >1.5, suspect <-0.8 or >0.8` | the measured EOT20 range over this basin is -0.48..+0.55 m; the suspect span is that widened ~50%, the fail span nearly 3x |
| spike | `suspect >0.5, fail >1` |  |
| rate_of_change | — | not configured |
| flat_line | `suspect 3 obs, fail 6 obs, tolerance 1e-09` |  |
| climatology | — | OFF — the tide's cycle is lunar-solar, not annual; a day-of-year envelope is the wrong period and would flag spring tides |
| location | — | not configured |
| ⚠ what this can find | — | an extraction or interpolation bug in OUR pipeline. A model has no drift, no fouling and no calibration. |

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
| [`two_routes`](#two-routes) | n/a | the second route would be a local gauge. There is none — that is the whole reason this stream is a model |
| [`sentinel`](#sentinel) | ✅ GOOD | tide_height: no sentinel values found |
| [`grid_vs_instrument`](#grid-vs-instrument) | ✅ GOOD | grid is no finer than the instrument — counts are honest |
| [`declared_crs`](#declared-crs) | n/a | lon/lat throughout; the extraction point is a measured 11.1 km from the Reserve and that distance is the error budget, not a CRS question |
| [`drift`](#drift) | n/a | A MODEL CANNOT DRIFT. Reported as not-applicable rather than as clean, because a green cell here would be read as a statement about instruments |

#### era_step

*Why this check exists:* NMP fluorometer: two undisclosed breaks, one rolling out station by station over eleven months. A step alone is not an artefact; a step with no within-era slope is.

**NOT APPLICABLE** — no era boundary is defined for this stream

#### two_routes

*Why this check exists:* Kd matchups projected at 54 from a proxy product, actually 12 on the real one.

**NOT APPLICABLE** — the second route would be a local gauge. There is none — that is the whole reason this stream is a model

#### sentinel

*Why this check exists:* 29 Secchi zeros, all-zero OPeNDAP arrays, exact zeros in the fluorometer record, and PSMSL's -99999 — all syntactically perfect measurements.

**✅ GOOD** — tide_height: no sentinel values found

- **tide_height** — no sentinel values found; longest identical run 1

#### grid_vs_instrument

*Why this check exists:* Landsat surface temperature delivered on a 30 m grid from a 100 m instrument; a pixel count off by 12.8x.

**✅ GOOD** — grid is no finer than the instrument — counts are honest

- **delivered grid** — 13900 m
- **instrument footprint** — 13900 m
- **pixel-count inflation** — 1.0x

#### declared_crs

*Why this check exists:* The AMR Management Plan's boundary table, labelled UTM, is Jordan Transverse Mercator. Three candidate CRSs each put the reserve in a different country.

**NOT APPLICABLE** — lon/lat throughout; the extraction point is a measured 11.1 km from the Reserve and that distance is the error budget, not a CRS question

#### drift

*Why this check exists:* The failure mode any in-water deployment will have, and the reason a sensor team needs this layer at all.

**NOT APPLICABLE** — A MODEL CANNOT DRIFT. Reported as not-applicable rather than as clean, because a green cell here would be read as a statement about instruments

## 3 · What this page does NOT say

⚠⚠ **A clean flag table is a statement about values, not about fitness for a purpose.**
Every sentence below survives a perfect QARTOD score.

The **verdict** is the `Fitness` row at the top of this page. This section is the
evidence behind it, and it does not carry the verdict — a reader choosing a stream has
to see the answer without reading this far.

- A MODEL OUTPUT, not a measurement. These tests can find a bug in our extraction; a tide model has no drift, no fouling and no calibration to lose.
- EOT20 is 0.125° = 13.9 km and has no wet cell at the Reserve. The extrapolation is justified by a measured spatial-uniformity budget, not by hope.

---

## Reproduce this page

```bash
python -m aqaba_chl.sources.tides --write
python -m aqaba_chl.qc.report --stream eot20_tides --write
```

⚠ `ioos_qc` is an optional extra. Install it first — `pip install -e ".[qc]"` — or the run stops part-way with `ModuleNotFoundError: No module named 'ioos_qc'`.


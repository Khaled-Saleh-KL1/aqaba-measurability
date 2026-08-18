# Measurement reliability — World Ocean Database casts

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../method/source-inventory.md](../method/source-inventory.md)) · what may be claimed from it ([../record/gate1-new-variables.md](../record/gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ❌ FAILING VALUES PRESENT — do not consume this stream without excluding them

| | |
| --- | --- |
| **Fitness** | ⚠️ **NOT FIT** for extending our own CTD record, or supplying the missing thermal matchups — ZERO CTD and ZERO Argo casts in this gulf, and XBT and MBT are falling probes whose SHALLOWEST reading — precisely the value a satellite matchup would use — is their least reliable. Fit as a historical cast inventory |
| **Role** | `ingest+add` — ours to quality-control and fuse; the measurement is theirs |
| **What it is** | surface temperature and salinity of every in-box historical cast |
| **Licence** | ✅ VERIFIED_OPEN — US Government work, public domain |
| **Provenance** | `python -m aqaba_chl.sources.wod` |
| **Span** | 1896-04-02 → 2017-10-10 |
| **Values screened** | 306 across 2 variable(s) |
| **Inventory row** | [`wod`](../method/source-inventory.md) |

## What is actually held

| Measured | Value |
| --- | --- |
| in-box casts | 153 |
| by type | OSD 60, MBT 50, XBT 43 |
| span | 1896-04-02 → 2017-10-10 |
| casts with a surface temperature | 152 |
| casts with a surface salinity | 60 |

## 1 · QARTOD — the community tests, per value

Implementation is `ioos_qc` 2.3 except where marked. **The thresholds are ours** and are
in [`aqaba_chl/qc/qartod.py`](../../aqaba_chl/qc/qartod.py); they are the part of this
page worth arguing with.

### `surface_temperature` — shallowest value of each cast  (°C)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 144 | · | 2 | 6 | 1 |
| spike | 124 | 4 | 12 | 12 | 1 |
| location | 153 | · | · | · | · |
| **aggregate** | 124 | · | 13 | 15 | 1 |

29 of 153 values (18.95%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <15 or >36, suspect <19 or >32` | the Gulf of Aqaba is ~21 C at depth year-round; a 15 C floor is well under anything this basin produces at any depth |
| spike | `suspect >2, fail >4` |  |
| rate_of_change | — | not configured |
| flat_line | ⚠️ **CONFIGURED BUT COULD NOT RUN** — `suspect 5 obs, fail 10 obs, tolerance 1e-09` | the median interval between observations is not positive (0 s), so the observations-to-seconds conversion is undefined. A run of identical values is still caught by checks.sentinel's longest-identical-run figure |
| climatology | — | OFF — a profile's value depends on depth far more than on day of year, so a DOY envelope pooled over depth is meaningless |
| location | `bbox (34.2, 27.9, 35.2, 29.55)` | GOA_FULL. A cast outside the box in a file selected BY box is a coordinate error, ours or theirs |

### `surface_salinity` — shallowest value of each cast  (PSU)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 59 | · | · | 1 | 93 |
| spike | 40 | 17 | · | 3 | 93 |
| location | 153 | · | · | · | · |
| **aggregate** | 57 | · | · | 3 | 93 |

96 of 153 values (62.75%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <30 or >45, suspect <38 or >42` | 40.0-40.9 PSU is the normal range for this basin; a 35 PSU 'global ocean' suspect band would flag nothing and miss a freshening |
| spike | `suspect >0.5, fail >1` |  |
| rate_of_change | — | not configured |
| flat_line | ⚠️ **CONFIGURED BUT COULD NOT RUN** — `suspect 5 obs, fail 10 obs, tolerance 1e-09` | the median interval between observations is not positive (0 s), so the observations-to-seconds conversion is undefined. A run of identical values is still caught by checks.sentinel's longest-identical-run figure |
| climatology | — | not configured |
| location | `bbox (34.2, 27.9, 35.2, 29.55)` |  |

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
| [`two_routes`](#two-routes) | n/a | the second route would be our own CTD record. It is 500 km and several decades away from these casts — there is no overlap to compare |
| [`sentinel`](#sentinel) | ✅ GOOD | surface_temperature: no sentinel values found · surface_salinity: no sentinel values found |
| [`grid_vs_instrument`](#grid-vs-instrument) | n/a | point casts have no grid |
| [`declared_crs`](#declared-crs) | n/a | lon/lat in the WOD ASCII header |
| [`drift`](#drift) | n/a | each cast is an independent deployment; there is no instrument to follow through time |

#### era_step

*Why this check exists:* NMP fluorometer: two undisclosed breaks, one rolling out station by station over eleven months. A step alone is not an artefact; a step with no within-era slope is.

**NOT APPLICABLE** — no era boundary is defined for this stream

#### two_routes

*Why this check exists:* Kd matchups projected at 54 from a proxy product, actually 12 on the real one.

**NOT APPLICABLE** — the second route would be our own CTD record. It is 500 km and several decades away from these casts — there is no overlap to compare

#### sentinel

*Why this check exists:* 29 Secchi zeros, all-zero OPeNDAP arrays, exact zeros in the fluorometer record, and PSMSL's -99999 — all syntactically perfect measurements.

**✅ GOOD** — surface_temperature: no sentinel values found · surface_salinity: no sentinel values found

- **surface_temperature** — no sentinel values found; longest identical run 4
- **surface_salinity** — no sentinel values found; longest identical run 3

#### grid_vs_instrument

*Why this check exists:* Landsat surface temperature delivered on a 30 m grid from a 100 m instrument; a pixel count off by 12.8x.

**NOT APPLICABLE** — point casts have no grid

#### declared_crs

*Why this check exists:* The AMR Management Plan's boundary table, labelled UTM, is Jordan Transverse Mercator. Three candidate CRSs each put the reserve in a different country.

**NOT APPLICABLE** — lon/lat in the WOD ASCII header

#### drift

*Why this check exists:* The failure mode any in-water deployment will have, and the reason a sensor team needs this layer at all.

**NOT APPLICABLE** — each cast is an independent deployment; there is no instrument to follow through time

## 3 · What this page does NOT say

⚠⚠ **A clean flag table is a statement about values, not about fitness for a purpose.**
Every sentence below survives a perfect QARTOD score.

The **verdict** is the `Fitness` row at the top of this page. This section is the
evidence behind it, and it does not carry the verdict — a reader choosing a stream has
to see the answer without reading this far.

- ZERO CTD and ZERO Argo casts in this gulf. WOD cannot extend our own 509-cast record and cannot supply the missing thermal matchups.
- XBT and MBT are falling probes whose SHALLOWEST reading is their least reliable, which is precisely the value a satellite matchup would use.
- WOD18 GEOGRAPHIC vintage. Later casts live in the global yearly files.

---

## Reproduce this page

```bash
python -m aqaba_chl.sources.wod
python -m aqaba_chl.qc.report --stream wod --write
```

⚠ `ioos_qc` is an optional extra. Install it first — `pip install -e ".[qc]"` — or the run stops part-way with `ModuleNotFoundError: No module named 'ioos_qc'`.


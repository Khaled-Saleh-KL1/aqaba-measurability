# Measurement reliability — ERA5 surface fluxes

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../method/source-inventory.md](../method/source-inventory.md)) · what may be claimed from it ([../record/gate1-new-variables.md](../record/gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ✅ CLEAN — every configured test passed on every value

| | |
| --- | --- |
| **Fitness** | ⚠️ **NOT FIT** for anything describing the Reserve or fine coastal structure — EVERY ERA5 CELL OVER THIS WATER IS PART LAND — 0.25° = ~28 km over a gulf 5-25 km wide. Fit only for the basin-scale flux and wind work it is used for, and the values are hourly ACCUMULATIONS in J/m², a factor of 3600 from instantaneous W/m² |
| **Role** | `ingest+add` — ours to quality-control and fuse; the measurement is theirs |
| **What it is** | hourly box-mean latent, sensible, net solar and net thermal surface fluxes |
| **Licence** | ✅ VERIFIED_OPEN — Copernicus Licence, commercial use permitted with attribution |
| **Provenance** | `python -m aqaba_chl.sources.era5  (pulls: ingest.era5)` |
| **Span** | 2002-01-01 → 2014-12-31 |
| **Values screened** | 236,616 across 4 variable(s) |
| **Inventory row** | [`era5`](../method/source-inventory.md) |

## What is actually held

| Measured | Value |
| --- | --- |
| files | 55 |
| variables | slhf, ssr, str, sshf |
| span | 2002-01-01 → 2014-12-31 |
| grid | 0.25° = ~28 km, over a gulf 5-25 km wide |

## 1 · QARTOD — the community tests, per value

Implementation is `ioos_qc` 2.3 except where marked. **The thresholds are ours** and are
in [`aqaba_chl/qc/qartod.py`](../../aqaba_chl/qc/qartod.py); they are the part of this
page worth arguing with.

### `slhf` — surface latent heat flux, box mean over the 7x5 ERA5 grid  (J m⁻² h⁻¹)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 61,344 | · | · | · | · |
| spike | 61,342 | 2 | · | · | · |
| flat_line | 61,344 | · | · | · | · |
| **aggregate** | 61,344 | · | · | · | · |

0 of 61,344 values (0.00%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-4e+06 or >4e+06, suspect <-2e+06 or >3.5e+06` | hourly ACCUMULATIONS in J/m2, not W/m2. 3.5e6 J/m2/h ~ 970 W/m2, just under the clear-sky solar maximum at this latitude |
| spike | `suspect >2e+06, fail >4e+06` |  |
| rate_of_change | — | not configured |
| flat_line | `suspect 6 obs, fail 24 obs, tolerance 1e-06` | night-time solar flux is exactly zero for 10+ consecutive hours every day, so the suspect run has to sit above a winter night |
| climatology | — | not configured |
| location | — | not configured |

### `ssr` — surface net solar radiation — zero every night, box mean over the 7x5 ERA5 grid  (J m⁻² h⁻¹)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 61,344 | · | · | · | · |
| spike | 61,342 | 2 | · | · | · |
| flat_line | 61,344 | · | · | · | · |
| **aggregate** | 61,344 | · | · | · | · |

0 of 61,344 values (0.00%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-1 or >4e+06, suspect <-1 or >3.5e+06` | net solar cannot be negative; the -1 floor allows float noise at zero |
| spike | `suspect >2e+06, fail >4e+06` |  |
| rate_of_change | — | not configured |
| flat_line | `suspect 16 obs, fail 30 obs, tolerance 1e-06` | 16 h suspect, above the 13.9 h December night at 29.4 N. A 30 h run of identical values spans a whole daylight period and is a real fault |
| climatology | — | not configured |
| location | — | not configured |
| ⚠ why not HEAT_FLUX | — | the shared flux config's 6 h suspect run flagged 20.5% of the record. That was night, not a stuck value |

### `str` — surface net thermal radiation, box mean over the 7x5 ERA5 grid  (J m⁻² h⁻¹)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 61,344 | · | · | · | · |
| spike | 61,342 | 2 | · | · | · |
| flat_line | 61,344 | · | · | · | · |
| **aggregate** | 61,344 | · | · | · | · |

0 of 61,344 values (0.00%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-4e+06 or >4e+06, suspect <-2e+06 or >3.5e+06` | hourly ACCUMULATIONS in J/m2, not W/m2. 3.5e6 J/m2/h ~ 970 W/m2, just under the clear-sky solar maximum at this latitude |
| spike | `suspect >2e+06, fail >4e+06` |  |
| rate_of_change | — | not configured |
| flat_line | `suspect 6 obs, fail 24 obs, tolerance 1e-06` | night-time solar flux is exactly zero for 10+ consecutive hours every day, so the suspect run has to sit above a winter night |
| climatology | — | not configured |
| location | — | not configured |

### `sshf` — surface sensible heat flux, box mean over the 7x5 ERA5 grid  (J m⁻² h⁻¹)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 52,584 | · | · | · | · |
| spike | 52,582 | 2 | · | · | · |
| flat_line | 52,584 | · | · | · | · |
| **aggregate** | 52,584 | · | · | · | · |

0 of 52,584 values (0.00%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-4e+06 or >4e+06, suspect <-2e+06 or >3.5e+06` | hourly ACCUMULATIONS in J/m2, not W/m2. 3.5e6 J/m2/h ~ 970 W/m2, just under the clear-sky solar maximum at this latitude |
| spike | `suspect >2e+06, fail >4e+06` |  |
| rate_of_change | — | not configured |
| flat_line | `suspect 6 obs, fail 24 obs, tolerance 1e-06` | night-time solar flux is exactly zero for 10+ consecutive hours every day, so the suspect run has to sit above a winter night |
| climatology | — | not configured |
| location | — | not configured |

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
| [`two_routes`](#two-routes) | n/a | the second route is a local flux tower. There is none on this coast |
| [`sentinel`](#sentinel) | ✅ GOOD | slhf: no sentinel values found · ssr: no sentinel values found · str: no sentinel values found · sshf: no sentinel values found |
| [`grid_vs_instrument`](#grid-vs-instrument) | ✅ GOOD | grid is no finer than the instrument — counts are honest |
| [`declared_crs`](#declared-crs) | n/a | regular lon/lat grid in the NetCDF, verified on read |
| [`drift`](#drift) | n/a | a reanalysis is re-run, not deployed. Its analogue is a model-version change, which is an era question and needs a version field we do not hold |

#### era_step

*Why this check exists:* NMP fluorometer: two undisclosed breaks, one rolling out station by station over eleven months. A step alone is not an artefact; a step with no within-era slope is.

**NOT APPLICABLE** — no era boundary is defined for this stream

#### two_routes

*Why this check exists:* Kd matchups projected at 54 from a proxy product, actually 12 on the real one.

**NOT APPLICABLE** — the second route is a local flux tower. There is none on this coast

#### sentinel

*Why this check exists:* 29 Secchi zeros, all-zero OPeNDAP arrays, exact zeros in the fluorometer record, and PSMSL's -99999 — all syntactically perfect measurements.

**✅ GOOD** — slhf: no sentinel values found · ssr: no sentinel values found · str: no sentinel values found · sshf: no sentinel values found

- **slhf** — no sentinel values found; longest identical run 1
- **ssr** — no sentinel values found; longest identical run 13
- **str** — no sentinel values found; longest identical run 1
- **sshf** — no sentinel values found; longest identical run 1

#### grid_vs_instrument

*Why this check exists:* Landsat surface temperature delivered on a 30 m grid from a 100 m instrument; a pixel count off by 12.8x.

**✅ GOOD** — grid is no finer than the instrument — counts are honest

- **delivered grid** — 28000 m
- **instrument footprint** — 28000 m
- **pixel-count inflation** — 1.0x

#### declared_crs

*Why this check exists:* The AMR Management Plan's boundary table, labelled UTM, is Jordan Transverse Mercator. Three candidate CRSs each put the reserve in a different country.

**NOT APPLICABLE** — regular lon/lat grid in the NetCDF, verified on read

#### drift

*Why this check exists:* The failure mode any in-water deployment will have, and the reason a sensor team needs this layer at all.

**NOT APPLICABLE** — a reanalysis is re-run, not deployed. Its analogue is a model-version change, which is an era question and needs a version field we do not hold

## 3 · What this page does NOT say

⚠⚠ **A clean flag table is a statement about values, not about fitness for a purpose.**
Every sentence below survives a perfect QARTOD score.

The **verdict** is the `Fitness` row at the top of this page. This section is the
evidence behind it, and it does not carry the verdict — a reader choosing a stream has
to see the answer without reading this far.

- EVERY ERA5 CELL OVER THIS WATER IS PART LAND. Tolerable for the basin-scale flux and wind work it is used for; not tolerable for anything describing the Reserve.
- Hourly ACCUMULATIONS in J/m² over the preceding hour, not instantaneous W/m². The two are a factor of 3600 apart and the gross range below is in the former.
- The brief asks for 1940-present plus 2 m temperature, dewpoint, downwelling solar and evaporation. Held is 2002-2018 and four flux components.

---

## Reproduce this page

```bash
python -m aqaba_chl.sources.era5  (pulls: ingest.era5)
python -m aqaba_chl.qc.report --stream era5 --write
```

⚠ `ioos_qc` is an optional extra. Install it first — `pip install -e ".[qc]"` — or the run stops part-way with `ModuleNotFoundError: No module named 'ioos_qc'`.


# Measurement reliability — NOAA CRW — CoralTemp 5 km grid at the Reserve cell

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../method/source-inventory.md](../method/source-inventory.md)) · what may be claimed from it ([../record/gate1-new-variables.md](../record/gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ⚠️ SUSPECT VALUES PRESENT — a human should look at the flagged rows

| | |
| --- | --- |
| **Fitness** | ⚠️ **NOT FIT** for any Reserve-scale product — one 0.05° cell is ~27 km² against a 2.8 km² Reserve — 10x — and its EASTERN HALF IS INLAND JORDAN. Night-only, so its absolute difference from our daytime record measures the diurnal cycle. Fit for basin-scale context and cross-validation on anomalies, never on absolutes |
| **Role** | `ingest+add` — ours to quality-control and fuse; the measurement is theirs |
| **What it is** | daily SST, SST anomaly, HotSpot and DHW for the single 0.05° cell containing the Reserve |
| **Licence** | ⚠️ VERIFIED_MIXED — as the virtual station: OSTIA before 2002-06-01 |
| **Provenance** | `python -m aqaba_chl.sources.crw  (year-chunk ERDDAP pulls)` |
| **Span** | 1985-04-01 → 2026-08-06 |
| **Values screened** | 60,384 across 4 variable(s) |
| **Inventory row** | [`crw`](../method/source-inventory.md) |

## What is actually held

| Measured | Value |
| --- | --- |
| variables cached | CRW_SST, CRW_SSTANOMALY, CRW_DHW, CRW_HOTSPOT |
| span | 1985-04-01 → 2026-08-06 |
| cell | 34.95-35.00 E — its EASTERN HALF IS INLAND JORDAN, and CoralTemp still publishes a blended value there |
| ⚠ partial years, recovered | 1985 starts 1985-04-01 and 2026 ends at the product's last day. ERDDAP 404s a whole-year request that straddles either edge; the window is clamped to the dataset's declared coverage |

## 1 · QARTOD — the community tests, per value

Implementation is `ioos_qc` 2.3 except where marked. **The thresholds are ours** and are
in [`aqaba_chl/qc/qartod.py`](../../aqaba_chl/qc/qartod.py); they are the part of this
page worth arguing with.

### `CRW_SST` — the single 0.05° cell containing the Reserve (29.425 N, 34.975 E)  (°C)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 15,096 | · | · | · | · |
| spike | 15,093 | 2 | 1 | · | · |
| rate_of_change | 15,093 | · | 3 | · | · |
| flat_line | 15,096 | · | · | · | · |
| climatology | 15,026 | · | 70 | · | · |
| **aggregate** | 15,024 | · | 72 | · | · |

72 of 15,096 values (0.48%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <15 or >36, suspect <19 or >32` |  |
| spike | `suspect >1, fail >2` | tighter than the Landsat config — an ANALYSIS is smoothed, so a 2 K one-day excursion is an artefact of the blend, not weather |
| rate_of_change | `suspect >0.05/h, fail >0.1/h` | 0.05 K/h = 1.2 K/day suspect; the basin's fastest observed daily change over the cached record |
| flat_line | `suspect 5 obs, fail 10 obs, tolerance 1e-06` |  |
| climatology | `±11 d window, median ± 3.0/5.0 σ_robust, min n=100` | 11-day window: a daily product gives ~23 values per DOY per decade |
| location | — | not configured |

**How the climatological envelope was built**

- **source** — SELF-FITTED on this record — no independent climatology exists for it
- **window** — ±11 days, wrapped at the year boundary
- **band** — median ± 3.0·σ_robust suspect, ± 5.0·σ_robust fail (σ_robust = IQR/1.349)
- **days covered** — 366 of 366
- **days too thin to estimate** — 0 (fewer than 100 values in window)
- **⚠ what it cannot find** — a systematic offset, a drift or a step — a self-fitted envelope moves with all three. Those are checks.era_step and checks.drift.

### `CRW_SSTANOMALY` — the single 0.05° cell containing the Reserve (29.425 N, 34.975 E)  (K)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 15,095 | · | 1 | · | · |
| spike | 15,093 | 2 | 1 | · | · |
| flat_line | 15,096 | · | · | · | · |
| **aggregate** | 15,094 | · | 2 | · | · |

2 of 15,096 values (0.01%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-8 or >8, suspect <-4 or >4` |  |
| spike | `suspect >1, fail >2` |  |
| rate_of_change | — | not configured |
| flat_line | `suspect 5 obs, fail 10 obs, tolerance 1e-06` |  |
| climatology | — | OFF — an anomaly already has a climatology removed; re-screening it would test our fit against theirs and blame the data |
| location | — | not configured |

### `CRW_DHW` — the single 0.05° cell containing the Reserve (29.425 N, 34.975 E)  (°C-weeks)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 15,056 | · | 40 | · | · |
| rate_of_change | 15,094 | · | 2 | · | · |
| **aggregate** | 15,054 | · | 42 | · | · |

42 of 15,096 values (0.28%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-0.001 or >40, suspect <-0.001 or >20` | negative DHW is impossible by definition; the fail floor is -0.001 to allow float noise around zero and nothing more |
| spike | — | OFF — a 12-week accumulator shares ~99% of its window between neighbours |
| rate_of_change | `suspect >0.02/h, fail >0.05/h` |  |
| flat_line | — | OFF — long runs of exact zero are the healthy state, not a stuck value |
| climatology | — | OFF — a zero-inflated accumulator has no meaningful seasonal spread |
| location | — | not configured |

### `CRW_HOTSPOT` — the single 0.05° cell containing the Reserve (29.425 N, 34.975 E)  (K)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 13,822 | · | 1,274 | · | · |
| spike | 15,093 | 2 | 1 | · | · |
| **aggregate** | 13,822 | · | 1,274 | · | · |

1,274 of 15,096 values (8.44%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-10 or >15, suspect <-6 or >8` |  |
| spike | `suspect >1, fail >2` |  |
| rate_of_change | — | not configured |
| flat_line | — | OFF — HotSpot is clipped at 0 for most of the year in this basin |
| climatology | — | not configured |
| location | — | not configured |

### `multi_variate` — QARTOD test 12

⚠ **`ioos_qc` does not ship this test.** The implementation is ours, written to the
QARTOD manual's description, and it is labelled as ours everywhere it appears.

**REFUSED — CRW_HOTSPOT is derived from CRW_SST (HotSpot is SST minus the maximum monthly mean climatology). Corroboration against a function of the primary tests arithmetic, not the water.**

## 2 · The project checks — the ones no library ships

Each carries the incident that put it in the layer. A check that cannot run says so and
says why; **`NOT APPLICABLE` is not a pass.**

| Check | Outcome | Verdict |
| --- | --- | --- |
| [`era_step`](#era-step) | ❌ FAIL | 2 boundary/ies × 2 statistics — OSTIA reanalysis (Met Office) → NESDIS reprocessed: step (median) -0.410 between OSTIA reanalysis (Met Office) and NESDIS reprocessed, but a within-era slope exists — consistent with a trend, NOT established as an artefact ‖ NESDIS reprocessed → NESDIS operational NRT: step (median) -0.230 between NESDIS reprocessed and NESDIS operational NRT, but a within-era slope exists — consistent with a trend, NOT established as an artefact |
| [`two_routes`](#two-routes) | n/a | no independent second route to this quantity exists — see the stream's caveats |
| [`sentinel`](#sentinel) | ⚠️ SUSPECT | CRW_SST: no sentinel values found · CRW_SSTANOMALY: sentinel values present: 103 exact zeros · CRW_DHW: no sentinel values found · CRW_HOTSPOT: no sentinel values found |
| [`grid_vs_instrument`](#grid-vs-instrument) | ✅ GOOD | grid is no finer than the instrument — counts are honest |
| [`declared_crs`](#declared-crs) | n/a | ERDDAP serves plain lon/lat; no projection is declared or assumed |
| [`drift`](#drift) | n/a | as the virtual station — reprocessed, not deployed |

#### era_step

*Why this check exists:* NMP fluorometer: two undisclosed breaks, one rolling out station by station over eleven months. A step alone is not an artefact; a step with no within-era slope is.

**❌ FAIL** — 2 boundary/ies × 2 statistics — OSTIA reanalysis (Met Office) → NESDIS reprocessed: step (median) -0.410 between OSTIA reanalysis (Met Office) and NESDIS reprocessed, but a within-era slope exists — consistent with a trend, NOT established as an artefact ‖ NESDIS reprocessed → NESDIS operational NRT: step (median) -0.230 between NESDIS reprocessed and NESDIS operational NRT, but a within-era slope exists — consistent with a trend, NOT established as an artefact

- **eras** — the CoralTemp blend seams. ⚠ BOTH are now testable: the 1985-2012 backfill brought the 2002 OSTIA → NESDIS boundary inside the cached span, and it is the one that matters commercially — everything before it is non-commercial Met Office OSTIA
- **variable** — CRW_SST
- **scored on** — raw values
- **OSTIA reanalysis (Met Office) → NESDIS reprocessed [mean]** — ⚠️ step (mean) -0.377 between OSTIA reanalysis (Met Office) and NESDIS reprocessed, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-0.4584, -0.294]
- **OSTIA reanalysis (Met Office) → NESDIS reprocessed [median]** — ⚠️ step (median) -0.410 between OSTIA reanalysis (Met Office) and NESDIS reprocessed, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-0.57, -0.24]
- **OSTIA reanalysis (Met Office) → NESDIS reprocessed [boundary]** — ✅ no boundary reset at any era transition
- **NESDIS reprocessed → NESDIS operational NRT [mean]** — ⚠️ step (mean) -0.295 between NESDIS reprocessed and NESDIS operational NRT, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-0.3898, -0.1992]
- **NESDIS reprocessed → NESDIS operational NRT [median]** — ⚠️ step (median) -0.230 between NESDIS reprocessed and NESDIS operational NRT, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-0.41, -0.05]
- **NESDIS reprocessed → NESDIS operational NRT [boundary]** — ❌ 1 of 1 boundaries show a RESET the era means cannot show

#### two_routes

*Why this check exists:* Kd matchups projected at 54 from a proxy product, actually 12 on the real one.

**NOT APPLICABLE** — no independent second route to this quantity exists — see the stream's caveats

#### sentinel

*Why this check exists:* 29 Secchi zeros, all-zero OPeNDAP arrays, exact zeros in the fluorometer record, and PSMSL's -99999 — all syntactically perfect measurements.

**⚠️ SUSPECT** — CRW_SST: no sentinel values found · CRW_SSTANOMALY: sentinel values present: 103 exact zeros · CRW_DHW: no sentinel values found · CRW_HOTSPOT: no sentinel values found

- **CRW_SST** — no sentinel values found; longest identical run 4
- **CRW_SSTANOMALY** — sentinel values present: 103 exact zeros; longest identical run 4
- **CRW_DHW** — no sentinel values found; longest identical run 4876  (zero is a real reading here, so zeros are not counted)
- **CRW_HOTSPOT** — no sentinel values found; longest identical run 4  (zero is a real reading here, so zeros are not counted)

#### grid_vs_instrument

*Why this check exists:* Landsat surface temperature delivered on a 30 m grid from a 100 m instrument; a pixel count off by 12.8x.

**✅ GOOD** — grid is no finer than the instrument — counts are honest

- **delivered grid** — 5000 m
- **instrument footprint** — 5000 m
- **pixel-count inflation** — 1.0x

#### declared_crs

*Why this check exists:* The AMR Management Plan's boundary table, labelled UTM, is Jordan Transverse Mercator. Three candidate CRSs each put the reserve in a different country.

**NOT APPLICABLE** — ERDDAP serves plain lon/lat; no projection is declared or assumed

#### drift

*Why this check exists:* The failure mode any in-water deployment will have, and the reason a sensor team needs this layer at all.

**NOT APPLICABLE** — as the virtual station — reprocessed, not deployed

## 3 · What this page does NOT say

⚠⚠ **A clean flag table is a statement about values, not about fitness for a purpose.**
Every sentence below survives a perfect QARTOD score.

The **verdict** is the `Fitness` row at the top of this page. This section is the
evidence behind it, and it does not carry the verdict — a reader choosing a stream has
to see the answer without reading this far.

- CoralTemp is a NIGHT-ONLY analysis and our Landsat record is a ~08:11 UTC daytime overpass. Their absolute difference measures the diurnal cycle, not a bias.
- One 0.05° cell is ~27 km² against a 2.8 km² Reserve — 10x. Context and cross-validation at basin scale, never a reserve-scale product.
- 1985-2002 is Met Office OSTIA, academic research only. A paid deliverable starts at 2002-06-01.

---

## Reproduce this page

```bash
python -m aqaba_chl.sources.crw  (year-chunk ERDDAP pulls)
python -m aqaba_chl.qc.report --stream crw_gridded --write
```

⚠ `ioos_qc` is an optional extra. Install it first — `pip install -e ".[qc]"` — or the run stops part-way with `ModuleNotFoundError: No module named 'ioos_qc'`.


# Measurement reliability — NOAA CRW — Gulf of Aqaba virtual station

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../method/source-inventory.md](../method/source-inventory.md)) · what may be claimed from it ([../record/gate1-new-variables.md](../record/gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ⚠️ SUSPECT VALUES PRESENT — a human should look at the flagged rows

| | |
| --- | --- |
| **Fitness** | ⚠️ **NOT FIT** for any Reserve-scoped or Jordanian-coast claim — a basin statistic wearing a place name — the polygon centre is 92 km from the Reserve, and the series is a polygon MIN/MAX, not a mean. Fit for gulf-scale context only, and differencing it against our Reserve mean is refused by design |
| **Role** | `ingest+add` — ours to quality-control and fuse; the measurement is theirs |
| **What it is** | a daily gulf-wide polygon min/max plus 90th-percentile hotspot values, 1985- |
| **Licence** | ⚠️ VERIFIED_MIXED — 1985-2002 is Met Office OSTIA, academic research only. A paid deliverable starts at 2002-06-01 |
| **Provenance** | `python -m aqaba_chl.sources.crw` |
| **Span** | 1985-01-01 → 2026-08-06 |
| **Values screened** | 91,158 across 6 variable(s) |
| **Inventory row** | [`crw`](../method/source-inventory.md) |

## What is actually held

| Measured | Value |
| --- | --- |
| daily rows | 15,193 |
| span | 1985-01-01 → 2026-08-06 |
| polygon centre | 34.625 E, 28.600 N — MID-GULF, ~92 km from the Reserve |
| ⚠ there is no mean SST column | the series is a polygon min/max plus a 90th-percentile hotspot value |

## 1 · QARTOD — the community tests, per value

Implementation is `ioos_qc` 2.3 except where marked. **The thresholds are ours** and are
in [`aqaba_chl/qc/qartod.py`](../../aqaba_chl/qc/qartod.py); they are the part of this
page worth arguing with.

### `sst_min` — polygon MINIMUM, not a mean  (°C)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 15,193 | · | · | · | · |
| spike | 15,189 | 2 | 2 | · | · |
| rate_of_change | 15,189 | · | 4 | · | · |
| flat_line | 15,193 | · | · | · | · |
| climatology | 15,138 | · | 55 | · | · |
| **aggregate** | 15,134 | · | 59 | · | · |

59 of 15,193 values (0.39%) carry a SUSPECT or worse aggregate flag.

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

### `sst_max` — polygon MAXIMUM, not a mean  (°C)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 15,181 | · | 12 | · | · |
| spike | 15,174 | 2 | 17 | · | · |
| rate_of_change | 15,149 | · | 44 | · | · |
| flat_line | 15,193 | · | · | · | · |
| climatology | 15,174 | · | 19 | · | · |
| **aggregate** | 15,117 | · | 76 | · | · |

76 of 15,193 values (0.50%) carry a SUSPECT or worse aggregate flag.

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

### `sst_at_90th_hs` — SST at the 90th-percentile hotspot pixel — ⚠ that pixel MOVES  (°C)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 15,186 | · | 7 | · | · |
| spike | 15,000 | 2 | 191 | · | · |
| flat_line | 15,193 | · | · | · | · |
| climatology | 15,174 | · | 19 | · | · |
| **aggregate** | 14,977 | · | 216 | · | · |

216 of 15,193 values (1.42%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <15 or >36, suspect <19 or >32` |  |
| spike | `suspect >1.5, fail >3` | looser than SST_ANALYSIS for the same reason |
| rate_of_change | — | OFF — the reporting pixel MOVES. On this series the SST_ANALYSIS rate threshold flagged 1,417 of 15,193 values (9.3%), which is the polygon's spatial spread being read as temporal change |
| flat_line | `suspect 5 obs, fail 10 obs, tolerance 1e-06` |  |
| climatology | `±11 d window, median ± 3.0/5.0 σ_robust, min n=100` |  |
| location | — | not configured |

**How the climatological envelope was built**

- **source** — SELF-FITTED on this record — no independent climatology exists for it
- **window** — ±11 days, wrapped at the year boundary
- **band** — median ± 3.0·σ_robust suspect, ± 5.0·σ_robust fail (σ_robust = IQR/1.349)
- **days covered** — 366 of 366
- **days too thin to estimate** — 0 (fewer than 100 values in window)
- **⚠ what it cannot find** — a systematic offset, a drift or a step — a self-fitted envelope moves with all three. Those are checks.era_step and checks.drift.

### `ssta_at_90th_hs` — anomaly at that pixel  (K)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 15,188 | · | 5 | · | · |
| spike | 15,182 | 2 | 9 | · | · |
| flat_line | 15,193 | · | · | · | · |
| **aggregate** | 15,179 | · | 14 | · | · |

14 of 15,193 values (0.09%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-8 or >8, suspect <-4 or >4` |  |
| spike | `suspect >1, fail >2` |  |
| rate_of_change | — | not configured |
| flat_line | `suspect 5 obs, fail 10 obs, tolerance 1e-06` |  |
| climatology | — | OFF — an anomaly already has a climatology removed; re-screening it would test our fit against theirs and blame the data |
| location | — | not configured |

### `hs_90th` — Coral Bleaching HotSpot, 90th percentile  (K)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 15,193 | · | · | · | · |
| spike | 15,191 | 2 | · | · | · |
| **aggregate** | 15,193 | · | · | · | · |

0 of 15,193 values (0.00%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-10 or >15, suspect <-6 or >8` |  |
| spike | `suspect >1, fail >2` |  |
| rate_of_change | — | not configured |
| flat_line | — | OFF — HotSpot is clipped at 0 for most of the year in this basin |
| climatology | — | not configured |
| location | — | not configured |

### `dhw_from_90th_hs` — Degree Heating Weeks  (°C-weeks)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| gross_range | 15,128 | · | 65 | · | · |
| rate_of_change | 15,171 | · | 22 | · | · |
| **aggregate** | 15,106 | · | 87 | · | · |

87 of 15,193 values (0.57%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | `fail <-0.001 or >40, suspect <-0.001 or >20` | negative DHW is impossible by definition; the fail floor is -0.001 to allow float noise around zero and nothing more |
| spike | — | OFF — a 12-week accumulator shares ~99% of its window between neighbours |
| rate_of_change | `suspect >0.02/h, fail >0.05/h` |  |
| flat_line | — | OFF — long runs of exact zero are the healthy state, not a stuck value |
| climatology | — | OFF — a zero-inflated accumulator has no meaningful seasonal spread |
| location | — | not configured |

### `multi_variate` — QARTOD test 12

⚠ **`ioos_qc` does not ship this test.** The implementation is ours, written to the
QARTOD manual's description, and it is labelled as ours everywhere it appears.

**REFUSED — hs_90th (the HotSpot field) is derived from sst_at_90th_hs (HotSpot is SST minus the maximum monthly mean climatology). Corroboration against a function of the primary tests arithmetic, not the water.**

## 2 · The project checks — the ones no library ships

Each carries the incident that put it in the layer. A check that cannot run says so and
says why; **`NOT APPLICABLE` is not a pass.**

| Check | Outcome | Verdict |
| --- | --- | --- |
| [`era_step`](#era-step) | ❌ FAIL | 2 boundary/ies × 2 statistics — OSTIA reanalysis (Met Office) → NESDIS reprocessed: step (median) -0.555 between OSTIA reanalysis (Met Office) and NESDIS reprocessed, but a within-era slope exists — consistent with a trend, NOT established as an artefact ‖ NESDIS reprocessed → NESDIS operational NRT: no LEVEL SHIFT detected (median) between NESDIS reprocessed and NESDIS operational NRT — this test compares era AVERAGES and cannot see a boundary reset; see checks.era_boundary |
| [`two_routes`](#two-routes) | n/a | no independent second route to this quantity exists — see the stream's caveats |
| [`sentinel`](#sentinel) | ⚠️ SUSPECT | sst_min: no sentinel values found · sst_max: no sentinel values found · sst_at_90th_hs: no sentinel values found · ssta_at_90th_hs: sentinel values present: 5 exact zeros · hs_90th: no sentinel values found · dhw_from_90th_hs: no sentinel values found |
| [`grid_vs_instrument`](#grid-vs-instrument) | n/a | a polygon statistic has no grid — the question is the polygon, and the polygon is 92 km from the Reserve |
| [`declared_crs`](#declared-crs) | n/a | plain lon/lat in the file header; no projected coordinates are used |
| [`drift`](#drift) | n/a | an operational analysis is reprocessed, not deployed. Its failure mode is a blend seam, which is the era-step check above |

#### era_step

*Why this check exists:* NMP fluorometer: two undisclosed breaks, one rolling out station by station over eleven months. A step alone is not an artefact; a step with no within-era slope is.

**❌ FAIL** — 2 boundary/ies × 2 statistics — OSTIA reanalysis (Met Office) → NESDIS reprocessed: step (median) -0.555 between OSTIA reanalysis (Met Office) and NESDIS reprocessed, but a within-era slope exists — consistent with a trend, NOT established as an artefact ‖ NESDIS reprocessed → NESDIS operational NRT: no LEVEL SHIFT detected (median) between NESDIS reprocessed and NESDIS operational NRT — this test compares era AVERAGES and cannot see a boundary reset; see checks.era_boundary

- **eras** — the three-way blend behind CoralTemp: OSTIA reanalysis → NESDIS reprocessed → NESDIS operational NRT
- **variable** — sst_max
- **scored on** — raw values
- **OSTIA reanalysis (Met Office) → NESDIS reprocessed [mean]** — ⚠️ step (mean) -0.589 between OSTIA reanalysis (Met Office) and NESDIS reprocessed, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-0.6802, -0.4969]
- **OSTIA reanalysis (Met Office) → NESDIS reprocessed [median]** — ⚠️ step (median) -0.555 between OSTIA reanalysis (Met Office) and NESDIS reprocessed, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-0.735, -0.375]
- **OSTIA reanalysis (Met Office) → NESDIS reprocessed [boundary]** — ❌ 1 of 1 boundaries show a RESET the era means cannot show
- **NESDIS reprocessed → NESDIS operational NRT [mean]** — ⚠️ step (mean) -0.267 between NESDIS reprocessed and NESDIS operational NRT, but a within-era slope exists — consistent with a trend, NOT established as an artefact  ·  95% CI [-0.3796, -0.1564]
- **NESDIS reprocessed → NESDIS operational NRT [median]** — ✅ no LEVEL SHIFT detected (median) between NESDIS reprocessed and NESDIS operational NRT — this test compares era AVERAGES and cannot see a boundary reset; see checks.era_boundary  ·  95% CI [-0.5, +0.01]
- **NESDIS reprocessed → NESDIS operational NRT [boundary]** — ✅ no boundary reset at any era transition

#### two_routes

*Why this check exists:* Kd matchups projected at 54 from a proxy product, actually 12 on the real one.

**NOT APPLICABLE** — no independent second route to this quantity exists — see the stream's caveats

#### sentinel

*Why this check exists:* 29 Secchi zeros, all-zero OPeNDAP arrays, exact zeros in the fluorometer record, and PSMSL's -99999 — all syntactically perfect measurements.

**⚠️ SUSPECT** — sst_min: no sentinel values found · sst_max: no sentinel values found · sst_at_90th_hs: no sentinel values found · ssta_at_90th_hs: sentinel values present: 5 exact zeros · hs_90th: no sentinel values found · dhw_from_90th_hs: no sentinel values found

- **sst_min** — no sentinel values found; longest identical run 3
- **sst_max** — no sentinel values found; longest identical run 3
- **sst_at_90th_hs** — no sentinel values found; longest identical run 3
- **ssta_at_90th_hs** — sentinel values present: 5 exact zeros; longest identical run 2
- **hs_90th** — no sentinel values found; longest identical run 333  (zero is a real reading here, so zeros are not counted)
- **dhw_from_90th_hs** — no sentinel values found; longest identical run 638  (zero is a real reading here, so zeros are not counted)

#### grid_vs_instrument

*Why this check exists:* Landsat surface temperature delivered on a 30 m grid from a 100 m instrument; a pixel count off by 12.8x.

**NOT APPLICABLE** — a polygon statistic has no grid — the question is the polygon, and the polygon is 92 km from the Reserve

#### declared_crs

*Why this check exists:* The AMR Management Plan's boundary table, labelled UTM, is Jordan Transverse Mercator. Three candidate CRSs each put the reserve in a different country.

**NOT APPLICABLE** — plain lon/lat in the file header; no projected coordinates are used

#### drift

*Why this check exists:* The failure mode any in-water deployment will have, and the reason a sensor team needs this layer at all.

**NOT APPLICABLE** — an operational analysis is reprocessed, not deployed. Its failure mode is a blend seam, which is the era-step check above

## 3 · What this page does NOT say

⚠⚠ **A clean flag table is a statement about values, not about fitness for a purpose.**
Every sentence below survives a perfect QARTOD score.

The **verdict** is the `Fitness` row at the top of this page. This section is the
evidence behind it, and it does not carry the verdict — a reader choosing a stream has
to see the answer without reading this far.

- A basin statistic wearing a place name. It is not a record 'for Aqaba' and no reserve-scale claim may be sourced from it.
- MIN/MAX, not a mean. Differencing it against our Reserve mean returns a plausible number that is not a bias — checks.two_routes refuses the comparison by design.
- Header dates are YYYY DD MM while data rows are YYYY MM DD. Only the data block is parsed here.

---

## Reproduce this page

```bash
python -m aqaba_chl.sources.crw
python -m aqaba_chl.qc.report --stream crw_virtual_station --write
```

⚠ `ioos_qc` is an optional extra. Install it first — `pip install -e ".[qc]"` — or the run stops part-way with `ModuleNotFoundError: No module named 'ioos_qc'`.


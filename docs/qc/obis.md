# Measurement reliability — OBIS marine occurrence

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../method/source-inventory.md](../method/source-inventory.md)) · what may be claimed from it ([../record/gate1-new-variables.md](../record/gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ✅ CLEAN — every configured test passed on every value

| | |
| --- | --- |
| **Fitness** | ⚠️ **NOT FIT** for any abundance, share or trend claim, and any Jordanian inventory — OCCURRENCE, NOT ABUNDANCE — a count trend is a survey-effort trend, and no QARTOD flag can rescue that. The box spans four countries' waters with no per-record spatial cut. Fit for a presence list, carrying its licence filter |
| **Role** | `ingest+add` — ours to quality-control and fuse; the measurement is theirs |
| **What it is** | every marine occurrence record inside GOA_FULL — position, date, name |
| **Licence** | ⚠️ VERIFIED_MIXED — 42.8% of in-box records sit in non-commercial or unstated datasets. Filter on licence before any redistribution |
| **Provenance** | `python -m aqaba_chl.sources.obis  (records: sources.obis.occurrences)` |
| **Span** | 1758-01-01 → 2026-01-01 |
| **Values screened** | 57,117 across 1 variable(s) |
| **Inventory row** | [`obis`](../method/source-inventory.md) |

## What is actually held

| Measured | Value |
| --- | --- |
| records | 57,117 |
| missing coordinates | 0 |
| at exactly (0, 0) — 'null island' | 0 |
| missing year | 2,355 |
| dated in the future | 0 |
| dated before 1700 | 0 |
| year range | 1758 → 2026 |

## 1 · QARTOD — the community tests, per value

Implementation is `ioos_qc` 2.3 except where marked. **The thresholds are ours** and are
in [`aqaba_chl/qc/qartod.py`](../../aqaba_chl/qc/qartod.py); they are the part of this
page worth arguing with.

### `occurrence` — an occurrence record: a position and a date, with no measured quantity  (—)

| Test | ✅ GOOD | · NOT_EVALUATED | ⚠️ SUSPECT | ❌ FAIL | ␀ MISSING | 
| --- | ---: | ---: | ---: | ---: | ---: |
| location | 57,117 | · | · | · | · |
| **aggregate** | 57,117 | · | · | · | · |

0 of 57,117 values (0.00%) carry a SUSPECT or worse aggregate flag.

| Test | Configured | Reason |
| --- | --- | --- |
| gross_range | — | not configured |
| spike | — | not configured |
| rate_of_change | — | not configured |
| flat_line | — | not configured |
| climatology | — | not configured |
| location | `bbox (34.2, 27.9, 35.2, 29.55)` |  |
| ⚠ value tests | — | NOT APPLICABLE. An occurrence has no measured quantity to range-check. The position test and the date checks are the whole of what QARTOD can say about it, and the report says so rather than printing an empty flag table. |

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
| [`two_routes`](#two-routes) | n/a | GBIF is the second route and is a DIFFERENT population — it carries no marine flag, and 62.7% of its box records are birds |
| [`sentinel`](#sentinel) | ✅ GOOD | occurrence: no sentinel values found |
| [`grid_vs_instrument`](#grid-vs-instrument) | n/a | point occurrences have no grid. The analogous fault is coordinate precision, which most of these records omit |
| [`declared_crs`](#declared-crs) | n/a | WGS84 is asserted per record by the publisher and cannot be independently checked without a locality string to geocode |
| [`drift`](#drift) | n/a | no instrument. Effort drift is real and dominant, and it is not this check |

#### era_step

*Why this check exists:* NMP fluorometer: two undisclosed breaks, one rolling out station by station over eleven months. A step alone is not an artefact; a step with no within-era slope is.

**NOT APPLICABLE** — no era boundary is defined for this stream

#### two_routes

*Why this check exists:* Kd matchups projected at 54 from a proxy product, actually 12 on the real one.

**NOT APPLICABLE** — GBIF is the second route and is a DIFFERENT population — it carries no marine flag, and 62.7% of its box records are birds

#### sentinel

*Why this check exists:* 29 Secchi zeros, all-zero OPeNDAP arrays, exact zeros in the fluorometer record, and PSMSL's -99999 — all syntactically perfect measurements.

**✅ GOOD** — occurrence: no sentinel values found

- **occurrence** — no sentinel values found; longest identical run 57117  (zero is a real reading here, so zeros are not counted)

#### grid_vs_instrument

*Why this check exists:* Landsat surface temperature delivered on a 30 m grid from a 100 m instrument; a pixel count off by 12.8x.

**NOT APPLICABLE** — point occurrences have no grid. The analogous fault is coordinate precision, which most of these records omit

#### declared_crs

*Why this check exists:* The AMR Management Plan's boundary table, labelled UTM, is Jordan Transverse Mercator. Three candidate CRSs each put the reserve in a different country.

**NOT APPLICABLE** — WGS84 is asserted per record by the publisher and cannot be independently checked without a locality string to geocode

#### drift

*Why this check exists:* The failure mode any in-water deployment will have, and the reason a sensor team needs this layer at all.

**NOT APPLICABLE** — no instrument. Effort drift is real and dominant, and it is not this check

## 3 · What this page does NOT say

⚠⚠ **A clean flag table is a statement about values, not about fitness for a purpose.**
Every sentence below survives a perfect QARTOD score.

The **verdict** is the `Fitness` row at the top of this page. This section is the
evidence behind it, and it does not carry the verdict — a reader choosing a stream has
to see the answer without reading this far.

- OCCURRENCE, NOT ABUNDANCE. No biomass, density or cover. A count trend is a survey-effort trend, and no QARTOD flag can rescue that.
- The OBIS box spans four countries' waters. Not a Jordanian inventory without a per-record spatial cut that neither the probe nor this loader performs.
- The position test is the only QARTOD test that applies. A clean flag table here means the coordinates are inside the box, and nothing more.

---

## Reproduce this page

```bash
python -m aqaba_chl.sources.obis  (records: sources.obis.occurrences)
python -m aqaba_chl.qc.report --stream obis --write
```

⚠ `ioos_qc` is an optional extra. Install it first — `pip install -e ".[qc]"` — or the run stops part-way with `ModuleNotFoundError: No module named 'ioos_qc'`.


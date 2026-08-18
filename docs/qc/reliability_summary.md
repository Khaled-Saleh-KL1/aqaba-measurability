# Reliability summary — the layer's verdict across every stream

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** how many streams are fit for the purpose they are scoped to, and how many are clean and still unusable  
> **Does not own:** any single stream's evidence (its own page) · what each source *is* ([../method/source-inventory.md](../method/source-inventory.md))  
> **Read when:** deciding what this project can claim, or auditing whether its QC layer says anything a flag table does not

## The number this page exists to publish

**2 of 15 registered streams score a CLEAN flag table and are still NOT FIT**
**for the purpose they are scoped to.**

A clean flag table is a statement about *values*. It says every configured test passed;
it says nothing about whether the stream can answer the question a reader would reach for
it with. These are the streams where those two answers disagree.

| Stream | Flags | Fitness | Because |
| --- | --- | --- | --- |
| [ERA5 surface fluxes](era5.md) | ✅ CLEAN | ⚠️ **NOT FIT** for anything describing the Reserve or fine coastal structure | EVERY ERA5 CELL OVER THIS WATER IS PART LAND — 0.25° = ~28 km over a gulf 5-25 km wide. Fit only for the basin-scale flux and wind work it is used for, and the values are hourly ACCUMULATIONS in J/m², a factor of 3600 from instantaneous W/m² |
| [OBIS marine occurrence](obis.md) | ✅ CLEAN | ⚠️ **NOT FIT** for any abundance, share or trend claim, and any Jordanian inventory | OCCURRENCE, NOT ABUNDANCE — a count trend is a survey-effort trend, and no QARTOD flag can rescue that. The box spans four countries' waters with no per-record spatial cut. Fit for a presence list, carrying its licence filter |

## Fit for the purpose they are scoped to

**2 of 15.** Fitness is declared once, on the stream, and rendered on
its page, in the index and here — so a page and this summary cannot disagree about the
same stream.

| Fitness verdict | Streams | Which |
| --- | ---: | --- |
| ✅ **FIT** | 2 | [thermal_landsat](thermal_landsat.md), [eot20_tides](eot20_tides.md) |
| ⚠️ **NOT FIT** | 8 | [crw_virtual_station](crw_virtual_station.md), [crw_gridded](crw_gridded.md), [psmsl](psmsl.md), [era5](era5.md), [obis](obis.md), [gbif](gbif.md), [wod](wod.md), [nmp_ctd](nmp_ctd.md) |
| ❓ **UNKNOWN** | 5 | [gfw](gfw.md), [glorys](glorys.md), [allen_coral_atlas](allen_coral_atlas.md), [fao_fishstat](fao_fishstat.md), [cora_argo](cora_argo.md) |

## The flag verdicts, for contrast

| Flag verdict | Streams |
| --- | ---: |
| ✅ CLEAN | 2 |
| ⚠️ / ❌ carrying flagged values | 7 |
| · nothing ran — no test configured | 0 |
| ⬛ no series | 6 |

## No absence without its kind

⚠ **A stream with no fitness answer names which kind of unknown it is.** *No credential* and
*genuinely empty* are both "no data", and they imply opposite next actions — one is an
owner action, the other is a Gate 1 answer that is already finished.

| Kind of absence | Streams | Which | Next action |
| --- | ---: | --- | --- |
| **no credential** | 0 | — | an owner action — register for the token, then the stream gets a real page |
| **no time axis** | 2 | [gfw](gfw.md), [allen_coral_atlas](allen_coral_atlas.md) | there is nothing for QARTOD to screen. The product needs a coverage audit, not a flag table |
| **never ingested by decision** | 2 | [glorys](glorys.md), [fao_fishstat](fao_fishstat.md) | nothing to do — the decision is recorded and the reason is on the page |
| **genuinely empty** | 1 | [cora_argo](cora_argo.md) | nothing to do. ⚠ This is a measured ANSWER, not a gap; do not read it as 'not yet fetched' |

## Every stream, both verdicts

| Stream | Flags | Fitness | Fit for what |
| --- | --- | --- | --- |
| [Landsat thermal archive (ours)](thermal_landsat.md) | ❌ FAILING VALUES PRESENT | ✅ **FIT** | long-baseline thermal change over the registered open-water patch, 1984-2026 |
| [NOAA CRW — Gulf of Aqaba virtual station](crw_virtual_station.md) | ⚠️ SUSPECT VALUES PRESENT | ⚠️ **NOT FIT** | any Reserve-scoped or Jordanian-coast claim |
| [NOAA CRW — CoralTemp 5 km grid at the Reserve cell](crw_gridded.md) | ⚠️ SUSPECT VALUES PRESENT | ⚠️ **NOT FIT** | any Reserve-scale product |
| [PSMSL tide gauges](psmsl.md) | ❌ FAILING VALUES PRESENT | ⚠️ **NOT FIT** | the tide-stage covariate it was brought into this project for |
| [EOT20 tide stage at overpass](eot20_tides.md) | ⚠️ SUSPECT VALUES PRESENT | ✅ **FIT** | tide stage at each satellite acquisition instant, as a covariate |
| [ERA5 surface fluxes](era5.md) | ✅ CLEAN | ⚠️ **NOT FIT** | anything describing the Reserve or fine coastal structure |
| [OBIS marine occurrence](obis.md) | ✅ CLEAN | ⚠️ **NOT FIT** | any abundance, share or trend claim, and any Jordanian inventory |
| [GBIF all-taxa occurrence](gbif.md) | ⬛ no series | ⚠️ **NOT FIT** | any share or trend, and any use of the pull as a random sample |
| [World Ocean Database casts](wod.md) | ❌ FAILING VALUES PRESENT | ⚠️ **NOT FIT** | extending our own CTD record, or supplying the missing thermal matchups |
| [NMP / IUI Eilat CTD record](nmp_ctd.md) | ❌ FAILING VALUES PRESENT | ⚠️ **NOT FIT** | any Jordanian or Reserve-scoped claim, and any use of the fluorometer before its era-split check has run |
| [Global Fishing Watch / AIS](gfw.md) | ⬛ no series | ❓ **UNKNOWN** | Variable K's vessel-activity input |
| [GLORYS / Mercator reanalysis](glorys.md) | ⬛ no series | ❓ **UNKNOWN** | any reserve-scale surface series |
| [Allen Coral Atlas](allen_coral_atlas.md) | ⬛ no series | ❓ **UNKNOWN** | any change-through-time claim about habitat |
| [FAO FishStatJ / GASTAT](fao_fishstat.md) | ⬛ no series | ❓ **UNKNOWN** | any measured fisheries series for this coast |
| [Copernicus CORA / Argo](cora_argo.md) | ⬛ no series | ❓ **UNKNOWN** | in-situ profile coverage inside the gulf |

## Reproduce this page

```bash
python -m aqaba_chl.qc.report --write
```

⚠ `ioos_qc` is an optional extra. Install it first — `pip install -e ".[qc]"` — or the run stops part-way with `ModuleNotFoundError: No module named 'ioos_qc'`.


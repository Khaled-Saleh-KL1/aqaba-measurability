# Measurement-reliability reports — one page per stream

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** the index of every stream this project quality-controls, and its headline  
> **Does not own:** what each source *is* ([../method/source-inventory.md](../method/source-inventory.md)) · the QC layer's design ([`aqaba_chl/qc/__init__.py`](../../aqaba_chl/qc/__init__.py))  
> **Read when:** choosing a stream to build on, or asked whether one can be trusted

**9 of 15 registered streams have a series on this machine.** The other
6 each carry a page saying *which kind* of absent they are — no credential, no
time axis, never ingested by decision, or genuinely empty. None of them renders as a
clean table.

## Has the instrument itself been tested?

**Yes — 22 known-answer cases, run by `python -m pytest tests/test_known_answers.py`.**
Every documented failure this project has met is replayed against the live checkers, and **4 of the 22 are defects found in this QC layer itself** — the flat-line
units, the rate-of-change units, an RLR datum range on metric files, and `era_step` on means
across a heavy tail. Each case asserts **both** that the planted defect is caught and that
clean values are not, because a checker that flags everything and one that flags nothing
score identically on a one-sided test.

⚠ **19 of 22 cases reach repo code; 3 encode an invariant whose enforcement point did not**
**survive as a callable.** Those 3 are executable documentation and will not catch a regression
in code they cannot reach. A green suite is not 19 guarded call sites, and the count is published
here rather than left to be assumed.

⚠ The suite carries its own negative control: each case reintroduces the *specific* historical
defect and asserts the case then fails. A regression suite nobody has watched go red is a
regression suite nobody has tested — which is how four defects lived here in the first place.

## The streams

⚠ **Two verdicts, and they are allowed to disagree.** *Flags* is a statement about values;
*Fitness* is a statement about what the stream can be used for. Read [reliability_summary.md](reliability_summary.md)
for the counts across all of them.

| Stream | Role | Flags | Fitness — *fit for what* | Span | Values | Licence |
| --- | --- | --- | --- | --- | ---: | --- |
| [Landsat thermal archive (ours)](thermal_landsat.md) | `originate` | ❌ FAILING VALUES PRESENT | ✅ **FIT** for long-baseline thermal change over the registered open-water patch, 1984-2026 | 1984-04-15 → 2026-07-24 | 1,452 | OURS — the scenes are USGS public domain; the series is this |
| [NOAA CRW — Gulf of Aqaba virtual station](crw_virtual_station.md) | `ingest+add` | ⚠️ SUSPECT VALUES PRESENT | ⚠️ **NOT FIT** for any Reserve-scoped or Jordanian-coast claim | 1985-01-01 → 2026-08-06 | 91,158 | ⚠️ VERIFIED_MIXED — 1985-2002 is Met Office OSTIA, academic  |
| [NOAA CRW — CoralTemp 5 km grid at the Reserve cell](crw_gridded.md) | `ingest+add` | ⚠️ SUSPECT VALUES PRESENT | ⚠️ **NOT FIT** for any Reserve-scale product | 1985-04-01 → 2026-08-06 | 60,384 | ⚠️ VERIFIED_MIXED — as the virtual station: OSTIA before 200 |
| [PSMSL tide gauges](psmsl.md) | `ingest+add` | ❌ FAILING VALUES PRESENT | ⚠️ **NOT FIT** for the tide-stage covariate it was brought into this project for | 1962-01-16 → 2019-12-17 | 275 | ❓ UNVERIFIED — no licence text was found anywhere on psmsl.o |
| [EOT20 tide stage at overpass](eot20_tides.md) | `ingest+add` | ⚠️ SUSPECT VALUES PRESENT | ✅ **FIT** for tide stage at each satellite acquisition instant, as a covariate | 2013-04-08 → 2026-08-06 | 2,458 | ✅ VERIFIED_OPEN — CC-BY 4.0 (SEANOE), commercial use permitt |
| [ERA5 surface fluxes](era5.md) | `ingest+add` | ✅ CLEAN | ⚠️ **NOT FIT** for anything describing the Reserve or fine coastal structure | 2002-01-01 → 2014-12-31 | 236,616 | ✅ VERIFIED_OPEN — Copernicus Licence, commercial use permitt |
| [OBIS marine occurrence](obis.md) | `ingest+add` | ✅ CLEAN | ⚠️ **NOT FIT** for any abundance, share or trend claim, and any Jordanian inventory | 1758-01-01 → 2026-01-01 | 57,117 | ⚠️ VERIFIED_MIXED — 42.8% of in-box records sit in non-comme |
| [GBIF all-taxa occurrence](gbif.md) | `ingest+add` | ⬛ no series | ⚠️ **NOT FIT** for any share or trend, and any use of the pull as a random sample | — | 0 | ⚠️ VERIFIED_MIXED — CC-BY 74.8%, CC-BY-NC 18.7%, CC0 6.5%, m |
| [World Ocean Database casts](wod.md) | `ingest+add` | ❌ FAILING VALUES PRESENT | ⚠️ **NOT FIT** for extending our own CTD record, or supplying the missing thermal matchups | 1896-04-02 → 2017-10-10 | 306 | ✅ VERIFIED_OPEN — US Government work, public domain |
| [NMP / IUI Eilat CTD record](nmp_ctd.md) | `serve-as-context` | ❌ FAILING VALUES PRESENT | ⚠️ **NOT FIT** for any Jordanian or Reserve-scoped claim, and any use of the fluorometer before its era-split check has run | 2004-01-18 → 2018-12-10 | 2,784 | ❓ UNVERIFIED — open published data, downloaded openly. Cite  |
| [Global Fishing Watch / AIS](gfw.md) | `ingest+add` | ⬛ no series | ❓ **UNKNOWN** for Variable K's vessel-activity input | — | 0 | 🚫 VERIFIED_RESTRICTED — CC BY-NC 4.0 on most API products. S |
| [GLORYS / Mercator reanalysis](glorys.md) | `ingest+add` | ⬛ no series | ❓ **UNKNOWN** for any reserve-scale surface series | — | 0 | ✅ VERIFIED_OPEN — Copernicus Marine, free reuse with attribu |
| [Allen Coral Atlas](allen_coral_atlas.md) | `serve-as-context` | ⬛ no series | ❓ **UNKNOWN** for any change-through-time claim about habitat | — | 0 | ❓ UNVERIFIED — held from an earlier gate and never licence-c |
| [FAO FishStatJ / GASTAT](fao_fishstat.md) | `serve-as-context` | ⬛ no series | ❓ **UNKNOWN** for any measured fisheries series for this coast | — | 0 | ✅ VERIFIED_OPEN — FAO open data, attribution required |
| [Copernicus CORA / Argo](cora_argo.md) | `ingest+add` | ⬛ no series | ❓ **UNKNOWN** for in-situ profile coverage inside the gulf | — | 0 | ✅ VERIFIED_OPEN — Argo data are free and unrestricted (Argo  |

## Read this before reading a page

**A green page is not a good stream.** The flag table is one block of four. CRW's
virtual station scores well and sits 92 km from the Reserve; EOT20 scores well and is a
model that cannot drift; every value in the NMP fluorometer record is inside its gross
range and the record contains at least two undisclosed discontinuities. Blocks 2 and 3
of each page are where those are caught.

**Three outcomes, and they are never merged.**

| Outcome | Means | Next action |
| --- | --- | --- |
| ✅ clean | every configured test passed | consume it, carrying block 3's sentences |
| ⚠️ / ❌ flagged | some values are suspect or failing | exclude them **in the open**, in the gate that consumes the stream |
| ⬛ no series | there is nothing to flag | read the page: the *kind* of absence is the finding |
| n/a on a check | the check cannot apply here | **not a pass** — the reason is printed |

**A flag is not a deletion.** Nothing in this layer drops data. Every check returns
flags and a written verdict, and the decision to exclude is taken by the gate that
consumes the stream.

## Reproduce every page

```bash
python -m aqaba_chl.qc.report --write
```

⚠ `ioos_qc` is an optional extra. Install it first — `pip install -e ".[qc]"` — or the run stops part-way with `ModuleNotFoundError: No module named 'ioos_qc'`.


# `data/` — what is tracked, what is not, and what cannot be rebuilt

> **Status:** current · **Opened:** 2026-08-17
> **Owns:** the inventory of every tracked file under `data/`, the command that produced it, and the
> licence obligation that rides on two of them.
> **Does not own:** the numbers themselves ([../NUMBERS.md](../NUMBERS.md)), the derivations
> ([../RESULTS.md](../RESULTS.md)), the ignore policy
> ([../CONTRIBUTING.md](../CONTRIBUTING.md) § *Data, credentials and the `.gitignore`*).

The working tree's `data/` is **13 GB** (`du -sh data`). **21 files totalling 9,098,693 bytes
(8.7 MiB) are tracked**, so more than 99.9% of the folder is correctly ignored. Every one of those
21 files sits in `processed/`, and they are the ones tabulated below. The four directories that
arrive empty in a fresh clone — `raw/`, `interim/`, `processed/forecasts/`, `fixtures/` — exist so
the layout is reproducible; only `.gitkeep` files hold them open.

## What is tracked, and why it breaks the repo's own rule

[`.gitignore:10`](../.gitignore) is `data/**` — everything under here is ignored. There is exactly
**one declared exception**, [`.gitignore:25`](../.gitignore):

```
!data/processed/thermal_*.csv
```

justified in the file's own comment as *"860 KB total across seven files, each the output of a
command in this repo rather than someone else's download"*, and kept because
`aqaba_chl.thermal.archive` is ~10 minutes of network per variant and a teammate on another
machine otherwise cannot render the flagship stream at all.

⚠ **Every other tracked file below was added with `git add -f`, against that rule.** The three
parquets, the nine JSONs and the two parse reports — fourteen overrides, which with the seven
excepted `thermal_*.csv` make up the 21 — all still match `data/**`; they are overrides,
not exceptions. The rule the comment sets out is *everything under `data/` that is somebody
else's bytes stays ignored* — and the largest override, the 5.5 MB NMP CTD parquet, is the one
that most clearly bends it. The 35 MB WOD square and the 56 MB Argo cache are re-derivable
downloads and are **not** excepted; neither is anything credential-gated.

| File | Size | What it holds | Producer |
|---|---|---|---|
| `processed/nmp_ctd_profiles.parquet` | 5.5 MB | Depth-binned CTD casts from the Israel NMP archive | `python -m aqaba_chl.insitu.consolidate` (`aqaba_chl/insitu/nmp.py`) |
| `processed/daily_analysis.parquet` | 1.6 MB | One complete daily row per date, every source joined | `aqaba_chl/insitu/consolidate.py:260`, same command |
| `processed/mhw_analysis.json` | 474 KB | The 23-basin marine-heatwave analysis | `aqaba_chl/basins/heatwaves.py:627` |
| `processed/thermal_archive_land.csv` | 442 KB, 1,972 rows | Landsat thermal scene statistics, LAND variant — the one harmonisation runs on | `python -m aqaba_chl.thermal.archive --distance-from land --out …` |
| `processed/thermal_archive_series.csv` | 332 KB, 1,452 rows | The registered NON_WATER variant — the flagship SST record | `python -m aqaba_chl.thermal.archive` (`archive.py:118`) |
| `processed/nmp_insitu.parquet` | 386 KB | Pier / cruise / coastal in-situ table (Secchi, chlorophyll, SST) | `aqaba_chl/insitu/nmp.py`, via the same consolidate command |
| `processed/thermal_pixel_noise.csv` | 80 KB, 491 rows | Per-scene spatial noise — the source of the load-bearing **0.112 K** | `aqaba_chl/thermal/pixel_noise.py:123` |
| `processed/latitude_grid.json` | 58 KB | The latitude sign-flip test, gridded | `aqaba_chl/basins/latitude_signflip.py:386-388` |
| `processed/trend_analysis.json` | 54 KB | 23-basin long-term SST and chlorophyll trends, 1986–2025 | ⚠ **no producer found** — see below |
| `processed/thermal_refugia_scenes.csv` | 34 KB, 637 rows | The refugia scene census | `aqaba_chl/thermal/refugia.py:54-55` |
| `processed/latitude_test.json` | 20 KB | The same test, per-station | `aqaba_chl/basins/latitude_signflip.py:386-388` |
| `processed/cross_region.json` | 12 KB | The cross-basin comparison table | `aqaba_chl/basins/battery.py:254` |
| `processed/subsurface_analysis.json` | 12 KB | DCM-depth reconstruction results | ⚠ **no producer found** — see below |
| `processed/full_analysis.json` | 9.3 KB | The all-drivers screen | `aqaba_chl/gulf/drivers.py:430` |
| `processed/thermal_refugia_cells.csv` | 7.8 KB, 142 rows | The refugia cells, with `dist_from_land_m` | `aqaba_chl/thermal/refugia.py:54-55` |
| `processed/thermal_matchups.csv` | 4.0 KB, 23 rows | ⚠ the **pre-QA** run, superseded — nothing reads it, kept on the record | `gate_b34.py`'s default `--out` |
| `processed/thermal_matchups_qa.csv` | 3.2 KB, 18 rows | The matchups **with** the `n_good_px` QA column — this is what every downstream consumer opens (`matchup_ladder.py:43`, `gate_b4b.py:129`) | `python -m aqaba_chl.thermal.gate_b34 --out data/processed/thermal_matchups_qa.csv` |
| `processed/occci_headline.json` | 1.9 KB | The OC-CCI headline re-test | `aqaba_chl/gulf/headline.py:301` |
| `processed/nmp_insitu_parse_report.txt` | 1.8 KB | The in-situ parse audit: *files read 14, source rows 11,162, values emitted 78,286*, plus 279 quarantined pier-2010 values, 110 quarantined 2008 blanks and 17 `99:99` time sentinels | written beside `nmp_insitu.parquet` |
| `processed/rarefaction.json` | 1.4 KB | Per-region correlation with two bootstrap positivity shares | ⚠ **no producer found** — see below |
| `processed/nmp_ctd_profiles_parse_report.txt` | 708 B | The CTD parse audit: *files read 58, source rows 1,555,920, values emitted 212,076*, then every failure counted by class | written beside `nmp_ctd_profiles.parquet` |

Nothing is dropped silently anywhere in that chain: the two parse reports exist because
`aqaba_chl/insitu/nmp.py` counts every value that fails to parse, every sentinel and every row it
could not position, and retains a sample of each.

## ⚠ Three of these files cannot be rebuilt

`processed/trend_analysis.json`, `processed/subsurface_analysis.json` and
`processed/rarefaction.json` **have no producing command anywhere in this repository.** A
repo-wide grep across `*.py`, `*.md` and `*.sh` returns zero hits for all three filenames;
`aqaba_chl/gulf/subsurface.py` is a library only — no `main`, no `__main__`, and it writes nothing.

They are kept precisely because deleting them would delete results nobody could reconstruct. Say
plainly what that means: their presence is a live violation of this project's own first rule,
stated at [../NUMBERS.md](../NUMBERS.md) lines 7–9 — *a number is real only if a command prints
it*. Treat any figure sourced from these three as unreproduced until a command exists.

## Licence — the obligation that rides on two of these files

`processed/nmp_ctd_profiles.parquet` and `processed/nmp_insitu.parquet`, and the five raw files
under [../tests/fixtures/nmp](../tests/fixtures/nmp), are derived from the **Israel National
Monitoring Program in the Gulf of Eilat**. They are somebody else's data. The portal terms are
recorded at [../reports/c1_nmp_access.md](../reports/c1_nmp_access.md):51 as *"Free use;
acknowledgement required"*, status *confirmed, quoted*, and
[../reports/aqaba_analysis.md](../reports/aqaba_analysis.md) states the obligation directly:
*"work using this data must acknowledge the Israel National Monitoring Program in the Gulf of
Eilat."* If you use these files, carry the acknowledgement. The full terms, source by source, are
in [../DATA-LICENSE.md](../DATA-LICENSE.md).

## What is **not** here — read this before running anything from NUMBERS.md

The gridded store `data/processed/goa_gridded_full.zarr` is **not tracked**. It is the source of
everything in [../RESULTS.md](../RESULTS.md) §1 — 2002-01-01 → 2025-12-31, 8,766 days on the run
those figures were computed from — and most commands in [../NUMBERS.md](../NUMBERS.md) §1 take
`--zarr data/processed/goa_gridded_full.zarr` and will not run without it. This is the first thing
a stranger hits.

⚠ **A store built today is longer than the one §1 was scored on.** Commit `a324393` ran the ingest
forward to the record's edge, so the store now spans 2002-01-01 → 2026-08-10, 8,988 days, and the
§1 commands print slightly different values on it. Both columns, and what did and did not change,
are in [../NUMBERS.md](../NUMBERS.md) §1 under *THE STORE HAS MOVED UNDER THESE FIGURES*. Read that
box before comparing a rebuild against a published digit.

To rebuild it: install the ingest extra (`pip install -e ".[ingest]"`), run the per-year backfill
and merge it — see [../scripts/README.md](../scripts/README.md) for the two commands and
[../docs/briefs/multi-source-foundation-brief.md](../docs/briefs/multi-source-foundation-brief.md)
for what the ingest layer is doing. Downloads need NASA Earthdata credentials in `~/.netrc`, which
is gitignored and must never be committed.

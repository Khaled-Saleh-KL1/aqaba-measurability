# `aqaba_chl/` — the package map

149 tracked `.py` files, 33,657 lines, 17 subpackages and 21 top-level modules.
Counted with `git ls-files "aqaba_chl/*.py" | xargs wc -l`.

**There are no console scripts.** `pyproject.toml` has no `[project.scripts]` table and the
built `aqaba_chl.egg-info/` carries no `entry_points.txt`. Nothing installs a binary called
`aqaba` or `aqaba-chl`; every runnable thing in this package is `python -m <module>`. There are
92 `if __name__ == "__main__"` blocks and two `__main__.py` files.

⚠ **The package docstring in [`__init__.py`](__init__.py) is not the map.** It is the original
A–E task plan and lists modules that were never written — `census`, `retrieval`, `baselines`,
`features`, `model`, `run`. It says so itself in a trailing ⚠. This file is the current map.

---

## Subpackages

| Subpackage | What it does | Start here | Size |
|---|---|---|---|
| [`sources/`](sources/) | Shallow "Gate 1" probes for the 14 external providers the project ingests but did not measure — *does this source cover our box, and what is it licensed to support?* | `inventory.py` (runs every probe → [`docs/method/source-inventory.md`](../docs/method/source-inventory.md)); `_cli.py` gives all probes one identical `--refresh/--json/-v` interface | 20 files, 3,809 ln |
| [`qc/`](qc/) | The quality-control layer: QARTOD tests plus known-answer tests over every stream, producing one measurement-reliability page per stream in [`docs/qc/`](../docs/qc/README.md) | `report.py` (971 ln); `streams.py` (1,117 ln) registers the 15 streams | 8 files, 4,502 ln |
| [`thermal/`](thermal/) | Variable B — the Landsat 100 m sea-temperature line: archive build, cross-sensor harmonisation, heatwaves, refugia | `archive.py` and `harmonisation.py`; `heatwaves.py` wraps Oliver's `marineHeatWaves` | 11 files, 2,844 ln |
| [`benthic/`](benthic/) | Variable F — Layer-1 spectral change detection over the gazetted Aqaba Marine Reserve. Explicitly **not** habitat mapping: no field data exist to label a class against | `reserve.py` — the Reserve polygon and the 350 m marine band. This is the `pyproj`-dependent one | 8 files, 2,138 ln |
| [`ingest/`](ingest/) | Fetches satellite products into the gridded zarr store. Output must satisfy `aqaba_chl.schema.validate`, and the layer **never gap-fills** | `gridded.py` (704 ln) → `data/processed/goa_gridded.zarr` | 8 files, 2,283 ln |
| [`deliverables/`](deliverables/) | The artefact writer — nothing leaves without its four house fields (command · scope · tier · fitness) — plus 15 artefact generators | `__init__.py` (the `Artefact` dataclass and `write()`) | 16 files, 2,124 ln |
| [`figures/`](figures/) | Self-discovering figure registry. Every figure stamps its own generating command onto the image via `_style.finish()`, which *raises* rather than draw a stampless figure | `_style.py` (the stamp and the Okabe–Ito palette) | 11 files, 1,501 ln |
| [`site/`](site/) | Static site generator over artefacts that already exist → `site/` (gitignored) | `__init__.py` (469 ln); `templates.py` contains zero numeric literals, and a test asserts it | 8 files, 1,373 ln |
| [`scarcity/`](scarcity/) | The "scarcity sets the sign" test across 23 basins. The classification path is forbidden **by test** from importing `correlations.py`, so the rule stays blind to the answers it is graded on | `classify.py` and `correlations.py` — the enforced separation | 10 files, 1,266 ln |
| [`insitu/`](insitu/) | The project's only independent ground truth — NMP CTD casts and pier records, 2004–2018 | `nmp.py` (497 ln) | 4 files, 1,202 ln |
| [`sar/`](sar/) | Variable C — Sentinel-1 oil and surface-film detection. Not "pollution" broadly; a film is what the sensor can see | `gate_c1.py`, `gate_c2.py` | 6 files, 1,100 ln |
| [`coastal/`](coastal/) | Variable D — construction and dredging on the Jordanian coast: a marine variable measured on land | `gate_d2.py` (382 ln) | 4 files, 1,015 ln |
| [`light/`](light/) | Variable A — underwater light (Kd and Secchi), gated so nothing is built before its gate reports | `gate_a1.py` (does Secchi actually vary?) | 5 files, 840 ln |
| [`turbidity/`](turbidity/) | The variable-agnosticism test: does the pipeline transfer to a second variable? | `gate_b.py` (324 ln) | 4 files, 773 ln |
| [`flood/`](flood/) | Variable E — the flood-event catalogue and the hyperpycnal test. Explicitly "not a product" | `catalogue.py` (458 ln) | 2 files, 464 ln |
| [`basins/`](basins/) | Cross-basin work — the same measurement over 23 basins, answering *does the Aqaba result generalise?* Holds the two superseded classification rules, kept because the redundancy is the pre-registration record | `battery.py` (the shared anomaly/daily/stack helpers) | 6 files, 1,546 ln |
| [`gulf/`](gulf/) | Aqaba-only analysis that no other basin can support, because the in-situ record exists here and nowhere else | `subsurface.py` — infers the deep chlorophyll maximum from surface variables | 4 files, 943 ln |

## Top-level modules worth naming

| Module | What it holds |
|---|---|
| [`config.py`](config.py) | The regions `GOA_NORTH` and `GOA_FULL`, `SENSOR_PIXEL_KM`, the NMP station coordinates, every path, and `SCOPE_TAGS` |
| [`schema.py`](schema.py) | The gridded data contract. Four workstreams write against this shape |
| [`fixtures.py`](fixtures.py) | Synthetic data satisfying that contract — plausible, never reportable |
| [`registry.py`](registry.py) | The append-only parquet forecast archive (840 ln) |
| [`verification.py`](verification.py) | The forecast-vs-outcome log (604 ln), and the three leakage guards live over it |
| [`planetary.py`](planetary.py) | Planetary Computer scene access — STAC search, anonymous SAS signing, band names, per-pixel masks. Shared by four gate packages, which is why it sits at the root |
| [`regions.py`](regions.py) | The 23-basin register. ⚠ Its dotted path is published provenance inside a tracked CSV, so it does not move |
| [`nowcast.py`](nowcast.py) | Climatology plus shrunk persistence — the one product that shipped |
| [`skill_estimand.py`](skill_estimand.py) | What "skill" is defined to mean here, and the bootstrap that brackets it (401 ln) |
| [`demo.py`](demo.py) | The offline one-page measurement brief |

---

## Commands that show a stranger something real

Each of these was run from the repo root and produced the output shown. Steps 1–4 need core
dependencies only — no credentials, no geospatial stack.

```bash
# 1. The data contract is real, in one second.
make fixture
#   {'time': 1096, 'lat': 12, 'lon': 12}
#   null fraction: 0.723
#   days with no data: 662
#   That 72% null fraction IS the finding — it is what gate G1 measures.

# 2. The single best artefact in the repo: a self-contained HTML brief, ~1.28 MB,
#    every number read from NUMBERS.md, figures embedded as data URLs so it works
#    over file://.  Add --write to save it to docs/mvp-demo.html instead of stdout.
python3 -m aqaba_chl.demo > /tmp/aqaba-brief.html && open /tmp/aqaba-brief.html

# 3. Build the deliverables site. site/ is gitignored, so a fresh clone has none.
python3 -m aqaba_chl.site --build
#   built 44 pages from 36 artefacts -> ./site
#   then open site/index.html

# 4. The forecast calibration table — nominal versus empirical interval coverage,
#    by basis and lead.
python3 -m aqaba_chl.verification --report

# 5. One source probe: coverage for the gulf box, printed with its own caveats.
#    Needs the `sources` extra (requests).  Exits 0 even when the box is empty, by design.
python3 -m aqaba_chl.sources.obis
```

`python3 -m aqaba_chl.registry` prints the forecast archive; on a fresh clone it correctly
reports `empty: no forecast has been archived yet.` rather than inventing one.

⚠ `python3 -m aqaba_chl.figures --list` needs the `app` extra. Without `matplotlib` it fails at
`figures/_style.py` with `ModuleNotFoundError`, because a figure module cannot be listed without
importing the plotting stack.

⚠ **Two commands that appear in older documents and do not exist.** Verified against the tree:
`python -m aqaba_chl.flux --write` — there is no `aqaba_chl/flux.py`; the real module is
`aqaba_chl/deliverables/flux.py`, run as `python -m aqaba_chl.deliverables.flux`. And
`python -m aqaba_chl.pipeline run <target>` — there is no `aqaba_chl/pipeline.py`;
[`docs/record/systemization-audit.md`](../docs/record/systemization-audit.md) describes a
proposed DAG runner, not shipped code.

## Every entry point, by subpackage

Two `__main__.py` files:

```
python -m aqaba_chl.figures --list | --all | --only <name>
python -m aqaba_chl.site --build
```

The rest are module `__main__` blocks — 95 across `aqaba_chl/` and `scripts/`, of which 52 take
`argparse` flags and the remainder take none.

| Group | Modules runnable as `python -m aqaba_chl.<...>` |
|---|---|
| top level | `demo` · `registry` · `verification` · `skill_estimand` · `p0_weekly_rescore` · `cross_region` · `derived` · `full_analysis` · `latitude_test` · `mhw_analysis` · `occci_headline` |
| `sources` | `inventory` · `licences` · and the 14 probes `aca` `argo` `crw` `era5` `fao` `gbif` `gfw` `glorys` `nmp` `obis` `psmsl` `tides` `water` `wod`, all sharing `--refresh/--json/-v` |
| `qc` | `report` · `cross_sensor` · `record` |
| `deliverables` | `biodiversity` `clarity` `coastal` `dhw` `discharge` `flux` `measurability` `mhw` `nowcast` `preregistrations` `salinity` `scorecard` `secchi_discontinuity` `sst` `tides` |
| `thermal` | `archive` `gate_b1` `gate_b2` `gate_b34` `gate_b4b` `harmonisation` `heatwaves` `matchup_ladder` `pixel_noise` `refugia` |
| `benthic` | `atl24` `gate_f1` `gate_f2` `gate_f3` `gate_f4` `reserve` `scenes` |
| `ingest` | `chirps` `era5` `era5_aux` `gridded` `l2` `occci` `wind` |
| `light` | `gate_a1` `gate_a2` `gate_a3` `kd_trend` |
| `sar` | `detection_gap` `gate_c1` `gate_c2` `gate_c3` |
| `coastal` | `composites` `gate_d1` `gate_d2` |
| `scarcity` | `build` `dust` `fetch_glorys` |
| `turbidity` | `gate_a` `gate_b` `gate_b_report` |
| `insitu` | `consolidate` `mld` |
| `site` | `nowcast` |
| `flood` | `catalogue` |

---

## Dependency extras, and what each one unlocks

Core, always installed: `numpy`, `pandas`, `xarray`, `zarr`, `scipy`, `pyarrow`. `pyarrow` was
promoted from an extra to core because the parquet forecast registry is the one artefact that
cannot be regenerated.

| Extra | Packages | Unlocks |
|---|---|---|
| `ingest` | `earthaccess`, `copernicusmarine`, `netCDF4`, `h5netcdf`, `rioxarray`, `dask[array]`, `cdsapi` | The whole [`ingest/`](ingest/) layer: NASA Earthdata, Copernicus Marine, GEBCO reprojection, ERA5 heat flux. ⚠ `cdsapi` needs a `~/.cdsapirc` personal access token — that file is a credential and is never in this repo |
| `geo` | `pyproj` | Every CRS transform: `benthic/`, `coastal/`, `sar/`, `sources/water.py`, `qc/checks.py`. One self-contained wheel with no system PROJ, which is why CI installs it |
| `sources` | `requests`, `wodpy` | The [`sources/`](sources/) probes and the World Ocean Database native-ASCII reader. Deliberately tiny: a coverage question should cost one HTTP call |
| `qc` | `ioos_qc`, `scikit-learn`, `marineHeatWaves` | The [`qc/`](qc/) QARTOD tests and `thermal/heatwaves.py`. ⚠ `marineHeatWaves` installs **from git, not PyPI**, and 0.28 predates NumPy 2 — `thermal.heatwaves._detect()` applies three textual source fixes at runtime to make it import at all |
| `insitu` | `xlrd`, `pyarrow` | Reading the Sea-Bird CTD legacy `.xls` (BIFF) casts, which openpyxl cannot open |
| `model` | `lightgbm`, `scikit-learn`, `xskillscore`, `properscoring` | The quantile forecast model and CRPS scoring. Unbuilt |
| `app` | `streamlit`, `matplotlib`, `pyarrow` | The (unwritten) Streamlit dashboard **and all plotting** — this is where `matplotlib` lives |
| `dev` | `pytest`, `ruff` | The test suite and the linter. See [`tests/README.md`](../tests/README.md) |

Install core plus dev with `make install`; core plus everything heavy with `make install-all`.

---

## The rule that shapes all of this

From [`CONTRIBUTING.md`](../CONTRIBUTING.md): **artifacts are the interface, and imports point
downward.** `config.py`, `schema.py` and `fixtures.py` are the contract layer and import nothing
else in the project; everything imports them. Workstream packages talk to each other by writing
files to disk and reading each other's output back, never by importing a sibling's module to
reuse a helper. If a helper is genuinely shared, it moves *down* into the contract layer — which
is exactly why `SCOPE_TAGS` lives in [`config.py`](config.py) and is only re-exported by
`figures/_style.py`. Putting it in the plotting module once dragged `matplotlib` into the
deliverable writer's import graph and broke collection of the test suite.

Docs track code in the same change. If you move a number, move the document that quotes it —
[`NUMBERS.md`](../NUMBERS.md) and [`RESULTS.md`](../RESULTS.md) are the canonical tables, and
`tests/test_claims.py` will fail the build if a retired claim reappears anywhere in the prose.

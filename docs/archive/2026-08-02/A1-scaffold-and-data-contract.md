# TASK — A1 · Scaffold the repo and publish the data contract

> Cut from: [aqaba-chl-forecast](../../plans/aqaba-chl-forecast.md) §A (provenance — this file stands alone)
> Assignee: Dev A · Priority: **urgent — four people are blocked on this** · Created: 2026-08-02
> Done when: `pytest tests/test_schema.py` passes, and any teammate can run `python -c "from aqaba_chl.fixtures import load_fixture; print(load_fixture())"` and get a 3-year daily xarray Dataset with the documented shape.

**Never:** let the fixture and the real ingest drift apart. `aqaba_chl/schema.py` is the single definition both must satisfy — if a real product needs a schema change, change `schema.py` and the fixture in the same commit, because four teammates are writing code against this shape right now.

## Context — why this exists

The repo is documentation-only; there is no code. Four other workstreams (B masks, C in-situ, D modelling, E product) all read the same satellite data store, and all of them are blocked until that store's shape is defined. Real downloads take hours and need credentials; the *shape* takes minutes.

So this task ships two things: the package skeleton, and a **contract plus a synthetic fixture matching it**. Teammates code against the fixture from hour one. When real data lands in `A2`/`A3`, their code already works because it was written against the same schema.

⚠ Ship this within the first two hours even if rough. A fixture with the right shape and wrong values unblocks four people; correcting values later is a one-line change.

## Exactly what to do

1. **Create the package skeleton** at the repo root. Exactly these paths — teammates' tasks reference them literally:

```text
aqaba_chl/
  __init__.py      config.py      schema.py      fixtures.py
  ingest/__init__.py       masks/__init__.py      insitu/__init__.py
  app/__init__.py
tests/__init__.py
data/{raw,interim,processed,fixtures}/.gitkeep
```

2. **Set up the environment.** Create `pyproject.toml` with project name `aqaba-chl`, `requires-python = ">=3.11"`, and dependencies:
   `xarray`, `zarr`, `dask[array]`, `netCDF4`, `h5netcdf`, `numpy`, `pandas`, `scipy`, `matplotlib`, `earthaccess`, `copernicusmarine`, `rioxarray`, `pytest`.
   Install with `uv sync` (or `pip install -e .`). If `rioxarray`/`rasterio` fails to build, fall back to `mamba install -c conda-forge rioxarray` and keep the rest on pip — note whichever you did in the README.

3. **Write `aqaba_chl/config.py`** with the region boxes and the sensor registry:

```python
# ⚠ VERIFY these bounds against a map before anyone trusts a result.
# Gulf of Aqaba runs roughly NNE from the Strait of Tiran to Aqaba/Eilat at the head.
GOA_NORTH = dict(lon_min=34.60, lon_max=35.05, lat_min=29.00, lat_max=29.55)  # the study area
GOA_FULL  = dict(lon_min=34.20, lon_max=35.20, lat_min=27.90, lat_max=29.55)  # whole gulf, for context

SENSORS = ["modis_aqua", "viirs_snpp", "olci_s3a", "olci_s3b", "pace_oci"]

DATA_ROOT = Path(__file__).parent.parent / "data"
RAW, INTERIM, PROCESSED, FIXTURES = (DATA_ROOT / d for d in ("raw", "interim", "processed", "fixtures"))
```

4. **Write `aqaba_chl/schema.py`** — this is the contract. Define it as data, plus a validator:

```python
GRIDDED_SCHEMA = {
    "dims":   ("time", "lat", "lon"),
    "coords": {"time": "datetime64[ns]", "lat": "float32", "lon": "float32"},
    "vars": {
        "chlor_a": {"dims": ("time","lat","lon"), "dtype":"float32", "units":"mg m-3"},
        "sst":     {"dims": ("time","lat","lon"), "dtype":"float32", "units":"degree_Celsius"},
        "n_valid": {"dims": ("time",),            "dtype":"int32",   "units":"count"},
    },
    "attrs_required": ["sensor", "algorithm", "source_product", "region", "created_utc", "pipeline_version"],
}

def validate(ds) -> None:
    """Raise ValueError listing every violation. Never return False silently."""
```
   Conventions the validator must enforce: `lat` **descending**, `lon` **ascending**, `time` daily and monotonic, missing data as `NaN` (never `-999`), `chlor_a` in `mg m-3` (numerically identical to µg/L).

5. **Write `aqaba_chl/fixtures.py`** with `load_fixture()` returning a synthetic dataset that passes `validate()`: **3 years of daily steps** on a small grid (12 lat × 12 lon inside `GOA_NORTH`). Give `chlor_a` a real annual cycle so Dev D can build a climatology against it — a sinusoid peaking in late February/March, roughly 0.1 mg m⁻³ in summer to 0.6 in late winter, plus lognormal noise. Then **punch holes in it**: randomly drop 60% of days entirely (cloud/glint), and on kept days drop 30% of pixels. Seed the RNG so it is reproducible.

6. **Write `tests/test_schema.py`** asserting `validate(load_fixture())` passes, that a deliberately broken dataset (ascending lat) raises, and that the fixture contains NaN gaps.

7. **Write `README.md` at the repo root**: how to install, how to load the fixture, and the schema table. One screen.

8. Commit on branch `feat/A1-scaffold` and tell the team in chat that the fixture is live.

The trap on this task:

```text
CORRECT:  fixture has gaps, an annual cycle, and NaN fills   # D's climatology and B's mask code hit real edge cases
WRONG:    fixture is dense synthetic noise with no gaps      # four people write code that crashes on the first real download
```

## Definition of done

- [ ] `uv sync` (or `pip install -e .`) completes from a clean checkout
- [ ] `pytest tests/test_schema.py` passes
- [ ] `python -c "from aqaba_chl.fixtures import load_fixture; d=load_fixture(); print(d.dims, float(d.chlor_a.isnull().mean()))"` prints ~3 years of time steps and a null fraction above 0.5
- [ ] `README.md` documents the schema table and the install path actually used
- [ ] Posted to team chat that the fixture is available

## 🤖 Prompt for your AI

Paste this to your agent as-is:

```text
You are working in the repo Ocean_Hakathon_The_Core on a new branch feat/A1-scaffold.

GOAL: create the Python package skeleton, a data-schema contract, and a synthetic
fixture that four teammates will code against while real satellite downloads are
still being wired up.

CONTEXT: this repo is currently documentation-only — read docs/plans/aqaba-chl-forecast.md
for the wider plan. We are building a chlorophyll-a forecasting service for the northern
Gulf of Aqaba from satellite ocean-colour data. Four other workstreams (masking, in-situ
validation, forecast modelling, product surface) all read one shared gridded store, and
none of them can start until its shape is defined. Real downloads need credentials and
hours; the shape needs minutes. So the fixture is the unblock, and the schema module is
the single source of truth that both the fixture and the real ingest must satisfy.

DO:
1. Create package `aqaba_chl/` with submodules config.py, schema.py, fixtures.py and
   empty packages ingest/, masks/, insitu/, app/. Create tests/ and
   data/{raw,interim,processed,fixtures}/ with .gitkeep files.
2. Write pyproject.toml: name "aqaba-chl", requires-python ">=3.11", dependencies
   xarray, zarr, dask[array], netCDF4, h5netcdf, numpy, pandas, scipy, matplotlib,
   earthaccess, copernicusmarine, rioxarray, pytest. Install with `uv sync`, falling
   back to pip install -e . and mamba for rioxarray if the wheel fails to build.
3. In config.py define GOA_NORTH = dict(lon_min=34.60, lon_max=35.05, lat_min=29.00,
   lat_max=29.55) and GOA_FULL = dict(lon_min=34.20, lon_max=35.20, lat_min=27.90,
   lat_max=29.55), a SENSORS list ["modis_aqua","viirs_snpp","olci_s3a","olci_s3b",
   "pace_oci"], and Path constants RAW/INTERIM/PROCESSED/FIXTURES under data/.
   Add a comment marking the bounding boxes as UNVERIFIED and needing a map check.
4. In schema.py define GRIDDED_SCHEMA as a dict describing dims (time, lat, lon),
   coord dtypes, and variables chlor_a (float32, mg m-3), sst (float32, degree_Celsius),
   n_valid (int32, per-time count); plus required attrs sensor, algorithm,
   source_product, region, created_utc, pipeline_version. Write validate(ds) that raises
   ValueError listing EVERY violation found, not just the first. It must enforce:
   lat descending, lon ascending, time daily and monotonic increasing, NaN for missing
   (reject sentinel values like -999).
5. In fixtures.py write load_fixture() returning a synthetic xarray Dataset that passes
   validate(): 3 years of daily steps, 12x12 grid inside GOA_NORTH, chlor_a with a
   genuine annual cycle (sinusoid peaking late Feb/Mar, ~0.1 mg m-3 summer to ~0.6 late
   winter) plus lognormal noise, sst with an inverse annual cycle roughly 21-27 degC.
   Then introduce realistic gaps: drop ~60% of days entirely and ~30% of pixels on the
   remaining days. Use a fixed RNG seed for reproducibility. n_valid must equal the
   actual count of non-NaN chlor_a pixels per time step.
6. Write tests/test_schema.py covering: validate(load_fixture()) passes; a dataset with
   ascending lat raises ValueError; the fixture's null fraction exceeds 0.5.
7. Write README.md at the repo root: install steps actually used, how to load the
   fixture, and the schema as a markdown table.

CONSTRAINTS:
- Do not add ingest code in this task; A2 and A3 own that. Adding it here risks the
  schema being shaped around one product's quirks before the others are seen.
- Missing data is NaN, never a sentinel — downstream masking in workstream B tests for
  isnull() and a -999 would silently pass as a valid low chlorophyll reading.
- lat descending / lon ascending is not arbitrary: it matches NASA L3 mapped products,
  so real ingest needs no flip, and a mismatch surfaces as silently upside-down maps.
- Do not write real credentials or a .netrc into the repo.

VERIFY: run `pytest tests/test_schema.py -v` (all pass) and
`python -c "from aqaba_chl.fixtures import load_fixture; d=load_fixture(); print(d.dims); print(float(d.chlor_a.isnull().mean()))"`
which must print roughly 1096 time steps and a null fraction above 0.5. Report what
changed and paste the verification output.
```

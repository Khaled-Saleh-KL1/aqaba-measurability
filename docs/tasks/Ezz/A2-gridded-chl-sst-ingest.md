# TASK — A2 · Ingest gridded chlorophyll and SST (the fast path)

> Cut from: [aqaba-chl-forecast](../../plans/aqaba-chl-forecast.md) §A (provenance — this file stands alone)
> Assignee: Dev A · Priority: urgent · Created: 2026-08-02
> Done when: `python -m aqaba_chl.ingest.gridded --years 2003 2025` writes a zarr store at `data/processed/goa_gridded.zarr` that passes `aqaba_chl.schema.validate()` and covers ≥15 years of daily steps.
>
> ⚙ **Partly delivered 2026-08-03 — one command left, and it needs your accounts.**
> [`aqaba_chl/ingest/gridded.py`](../../../aqaba_chl/ingest/gridded.py) is written and tested (16 tests,
> no network needed). Steps 1–7 below are done **except** the actual pull: it needs NASA Earthdata
> and Copernicus Marine credentials, which the author did not have.
>
> **What is left for you:** register at <https://urs.earthdata.nasa.gov> and
> <https://marine.copernicus.eu>, run `earthaccess.login(persist=True)` and `copernicusmarine login`
> once, then `python -m aqaba_chl.ingest.gridded --years 2003 2025`. Paste the per-year availability
> table it prints into team chat — Dev B and Dev D both need it.
>
> **Also still yours:** the CMEMS dataset id in `CMEMS_DATASETS` is a **guess** and marked as such
> in the code. Verify it with `copernicusmarine describe --contains chlorophyll` before trusting
> `--source cmems`. The NASA ids *are* verified (see below).

**Never:** gap-fill, interpolate, or smooth during ingest. Gaps are the signal — workstream B is measuring exactly how many days are missing, and a silently interpolated store would make gate G1 report a number that is not true.

## Context — why this exists

Dev D cannot build a climatology and Dev E cannot draw anything until a real multi-year chlorophyll time series exists. Level-3/Level-4 **gridded** products are the fast path: already mapped, already quality-masked by the provider, one file per day. Level-2 swath data (task `A3`) is harder and is only needed for the pixel census.

This is deliberately the cheap version. It will be coarse — 4 km products over a basin 5–25 km wide means very few pixels, and that inadequacy is itself the finding gate G1 will quantify. Ship it anyway: a coarse series unblocks two people today.

## Exactly what to do

1. **Get credentials.** Register for NASA Earthdata (urs.earthdata.nasa.gov) and Copernicus Marine (marine.copernicus.eu). Store them via `earthaccess.login(persist=True)` and `copernicusmarine login` — both write to your home directory, **not** the repo.

2. ✅ **Product identifiers — done, and the answer was not what anyone assumed.** Recorded in
   `gridded.py::CHL_PRODUCTS` with `PRODUCTS_VERIFIED_ON = "2026-08-03"`. Two traps found:
   ocean-colour chlorophyll lives under CMR provider **`OB_CLOUD`**, not `OB_DAAC` (searching
   `OB_DAAC` returns SST only and zero chlorophyll, which reads as "withdrawn" rather than
   "moved"); and PACE chlorophyll is inside **`PACE_OCI_L3M_BGC`** — there is no
   `PACE_OCI_L3M_CHL`. The CMEMS id remains **unverified**. Re-check the NASA side with:

   ```bash
   python -c "import earthaccess as e; [print(d['umm']['ShortName']) for d in e.search_datasets(keyword='ocean color chlorophyll concentration level 3', count=120)]"
   copernicusmarine describe --contains chlorophyll --return-fields dataset_id
   ```

3. **Write `aqaba_chl/ingest/gridded.py`** with a CLI (`argparse`, flags `--years`, `--out`, `--source`). It must:
   - search + open granules with `earthaccess.open()` (streams; no full-disk download)
   - subset to `config.GOA_NORTH` **before** any compute
   - concatenate along `time`, reindex onto a complete daily axis so missing days appear as all-NaN slices rather than vanishing
   - compute `n_valid` per time step as the count of non-NaN `chlor_a`
   - set every attr in `GRIDDED_SCHEMA["attrs_required"]`
   - call `schema.validate(ds)` before writing, and write zarr with `mode="w"` and time-chunked encoding

4. **Add SST.** Either the SST band of the same ocean-colour product or NOAA OI-SST (0.25°, coarse but complete). Whichever you choose, record it in the `source_product` attr. SST completeness matters more than resolution here — it is a model feature, not the target.

5. **Add a CMEMS path** behind `--source cmems` using `copernicusmarine.subset(...)` with the same bounding box. Two independent sources of the same variable is worth the hour: it is the cheapest check that neither is systematically wrong.

6. **Handle the empty-basin case explicitly.** If a day's subset yields zero valid pixels, keep the day with all-NaN and `n_valid=0`. Do not skip it. Log a per-year summary line: `2019: 365 days, 71 with data (19.5%)`.

7. **Write `tests/test_ingest_gridded.py`** using a 30-day slice so it runs in under a minute in CI.

8. Run the full historical pull (expect 20–60 min), paste the per-year summary into team chat, and commit on `feat/A2-gridded-ingest`.

```text
CORRECT:  reindex to a full daily axis; missing days are all-NaN with n_valid=0
WRONG:    concat only the days that returned data                    # D's persistence baseline
                                                                     # then silently compares
                                                                     # non-adjacent days as "yesterday"
```

## Definition of done

- [ ] `data/processed/goa_gridded.zarr` exists and `schema.validate()` passes on it
- [ ] ≥15 years of daily steps, including all-NaN days
- [ ] `PRODUCTS` dict records the exact product IDs used and the date they were verified
- [ ] Per-year data-availability summary posted to team chat — Dev B and Dev D both need this number before their own tasks make sense
- [ ] `pytest tests/test_ingest_gridded.py` passes

## 🤖 Prompt for your AI

Paste this to your agent as-is:

```text
You are working in the repo Ocean_Hakathon_The_Core on branch feat/A2-gridded-ingest.
Task A1 has landed: aqaba_chl/config.py and aqaba_chl/schema.py exist. Read them first.

GOAL: build aqaba_chl/ingest/gridded.py, a CLI that downloads multi-year Level-3/Level-4
gridded chlorophyll-a and SST for the northern Gulf of Aqaba and writes one zarr store
conforming to aqaba_chl.schema.GRIDDED_SCHEMA.

CONTEXT: we are building a chlorophyll forecasting service for the Gulf of Aqaba (see
docs/plans/aqaba-chl-forecast.md). Two teammates are blocked on a real multi-year time
series: one is building climatology and persistence baselines, one is building the
dashboard. Gridded L3/L4 products are the fast path because they are pre-mapped and
one-file-per-day. The basin is only 5-25 km wide so a 4 km product yields very few
pixels — that inadequacy is expected and a separate task measures it precisely. Do not
try to solve it here.

DO:
1. Authenticate with earthaccess.login(persist=True) and copernicusmarine login. Never
   write credentials into the repo.
2. DISCOVER the real product short names rather than assuming them. Run
   earthaccess.search_datasets(keyword=...) and `copernicusmarine describe`, then record
   the exact IDs you found in a module-level PRODUCTS dict with a comment giving the
   date you verified them. Product short names change and a hardcoded guess fails weeks
   later in a way nobody can debug.
3. Implement the CLI with argparse: --years START END, --out PATH, --source {nasa,cmems}.
   Pipeline: search granules -> earthaccess.open() (stream, do not bulk download) ->
   subset to config.GOA_NORTH BEFORE any compute -> concat along time -> reindex onto a
   complete daily DatetimeIndex so missing days are present as all-NaN slices ->
   compute n_valid as the per-timestep count of non-NaN chlor_a -> set all attrs listed
   in schema.GRIDDED_SCHEMA["attrs_required"] -> call schema.validate(ds) -> write zarr.
4. Add SST from either the same product family or NOAA OI-SST. Record the choice in the
   source_product attribute. Prefer temporal completeness over spatial resolution: SST
   is a model input feature here, not the forecast target.
5. Add the --source cmems path via copernicusmarine.subset() over the same bbox.
6. Log a per-year availability summary line, e.g. "2019: 365 days, 71 with data (19.5%)".
7. Write tests/test_ingest_gridded.py against a 30-day slice so it runs in under a minute.

CONSTRAINTS:
- NEVER gap-fill, interpolate, temporally smooth, or drop empty days. A separate task is
  measuring exactly how many observation days exist; any filling here corrupts that
  measurement and it would not be detectable downstream.
- Missing = NaN, never a sentinel value, because downstream masking tests isnull() and a
  -999 would read as a valid very-low chlorophyll value in an oligotrophic basin where
  low values are plausible.
- Subset to the bounding box before computing anything — these are global products and
  loading a global day into memory will exhaust RAM.
- Do not modify aqaba_chl/schema.py. If a real product genuinely cannot satisfy it, stop
  and report rather than relaxing the contract four teammates are coding against.

VERIFY: run `python -m aqaba_chl.ingest.gridded --years 2003 2025` then
`python -c "import xarray as xr; from aqaba_chl import schema; d=xr.open_zarr('data/processed/goa_gridded.zarr'); schema.validate(d); print(d.dims); print(d.n_valid.to_pandas().resample('YE').apply(lambda s:(s>0).sum()))"`.
Report what changed, paste the per-year availability output, and state the exact product
IDs you used.
```

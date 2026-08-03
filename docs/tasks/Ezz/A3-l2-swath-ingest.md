# TASK — A3 · Ingest Level-2 swath data for four sensors

> Cut from: [aqaba-chl-forecast](../../plans/aqaba-chl-forecast.md) §A (provenance — this file stands alone)
> Assignee: Dev A · Priority: normal — starts after `A2` · Created: 2026-08-02
> Done when: `data/interim/l2/<sensor>/` holds ≥12 months of per-granule NetCDF subsets for MODIS-Aqua, VIIRS-SNPP, Sentinel-3 OLCI and PACE-OCI, each retaining its **per-pixel quality flags**, and `python -m aqaba_chl.ingest.l2 --inventory` prints a granule count per sensor per month.
>
> ⚙ **Partly delivered 2026-08-03 — one command left, and it needs your Earthdata account.**
> [`aqaba_chl/ingest/l2.py`](../../../aqaba_chl/ingest/l2.py) is written and tested (15 tests, no
> network). Steps 1–7 are done **except** the fetch itself.
>
> ✅ **Step 2 is obsolete — no Copernicus Data Space account needed.** The step below tells you to
> register separately at dataspace.copernicus.eu for Sentinel-3 OLCI. You don't: NASA OB_CLOUD
> distributes **`OLCIS3A/B_L2_EFR_OC`** — Earth-observation *Full* Resolution, 300 m — so the whole
> module runs on one Earthdata credential. Prefer `EFR` over `ERR` (reduced, ~1.2 km); in a basin
> 5–25 km wide that difference is what decides gate `G1`. Ids are pinned in `L2_PRODUCTS` with
> `PRODUCTS_VERIFIED_ON`.
>
> **What is left for you:**
>
> ```bash
> python -m aqaba_chl.ingest.l2 --sensor olci_s3a --start 2023-11-01 --end 2024-10-31
> python -m aqaba_chl.ingest.l2 --inventory
> ```
>
> The window above is chosen deliberately: it spans a full seasonal cycle including the
> Nov–Apr winter mixing period. Post the inventory table to the team channel — it is where `B2`
> starts.

**Never:** apply the flags during ingest. Dev B's entire task is deciding which flags to apply and measuring what survives — arriving with pre-masked data destroys the measurement. Store `l2_flags` intact alongside the geophysical variables.

## Context — why this exists

Gate G1 asks: *how many valid ocean-colour pixels per day actually survive over a 5–25 km basin?* That cannot be answered from Level-3 products, which are already gridded, already masked, and already binned at 4 km — most of the information about what was thrown away is gone by then.

Level-2 is the swath data as the sensor saw it: native resolution, per-pixel flags, one file per overpass. This task fetches it and subsets it to the basin; **task `B2` decides what to do with it.** The division matters — this task must not have an opinion about data quality.

Sentinel-3 OLCI at 300 m is the sensor most likely to survive gate G1, so **fetch OLCI first** and let the 4 km sensors follow. If time runs short, three sensors with OLCI beats four without.

## Exactly what to do

1. **Discover real product identifiers per sensor.** As in `A2`, do not trust names from memory. Expect NASA OB.DAAC L2 ocean-colour collections for MODIS-Aqua, VIIRS-SNPP and PACE-OCI (searchable through `earthaccess`), and Sentinel-3 OLCI **Level-2 WFR** (Water Full Resolution) through the Copernicus Data Space Ecosystem. Record every ID in a `L2_PRODUCTS` dict with its verification date.

2. **Sentinel-3 OLCI access.** CDSE is a different system from NASA Earthdata — register separately at dataspace.copernicus.eu. Use its OData/STAC search plus direct download, or the `sentinelhub` / `openeo` client, whichever authenticates fastest for you. OLCI L2 WFR carries two chlorophyll variables, `CHL_OA` (algal pigment, clear water) and `CHL_NN` (neural net, turbid water) — **keep both**; Dev B compares them.

3. **Write `aqaba_chl/ingest/l2.py`** with a CLI: `--sensor`, `--start`, `--end`, `--inventory`. Per granule it must:
   - spatially subset to `config.GOA_NORTH` using the granule's own geolocation arrays (L2 swath is **not** on a regular lat/lon grid — subset by boolean mask over the 2-D lat/lon arrays, not by `.sel()`)
   - **skip the granule entirely if zero pixels fall in the box** — most overpasses miss
   - retain `chlor_a`, the `Rrs_*` bands, `l2_flags`, and the 2-D `latitude`/`longitude` arrays
   - write one NetCDF per granule to `data/interim/l2/<sensor>/YYYY/<granule_id>.nc`

4. **Do not regrid.** Keep swath geometry. Regridding is a lossy decision and belongs to Dev B, who will pair it with the masking choices.

5. **Implement `--inventory`** to walk the interim tree and print a sensor × month table of granule counts and total in-box pixel counts. This is the handoff artifact Dev B starts from.

6. **Pick the 12-month window deliberately** and record why: it must span a full seasonal cycle including at least one winter mixing period (roughly November–April). Note the choice in the module docstring.

7. **Write `tests/test_ingest_l2.py`** covering the geolocation subsetting — construct a small fake swath with known 2-D lat/lon and assert the correct pixels are selected. This is the part most likely to be silently wrong.

8. Commit on `feat/A3-l2-ingest`, then hand the inventory table to Dev B in chat.

```text
CORRECT:  boolean mask over the 2-D latitude/longitude arrays        # L2 swath is curvilinear
WRONG:    ds.sel(lat=slice(...), lon=slice(...))                     # silently returns nothing,
                                                                     # or worse, the wrong pixels
```

## Definition of done

- [ ] ≥12 months of subset granules on disk for at least MODIS-Aqua, VIIRS-SNPP and Sentinel-3 OLCI (PACE if its record covers the window)
- [ ] `l2_flags` present and **unmodified** in every stored file
- [ ] `python -m aqaba_chl.ingest.l2 --inventory` prints the sensor × month table
- [ ] `L2_PRODUCTS` records exact IDs and verification dates
- [ ] `pytest tests/test_ingest_l2.py` passes, including the geolocation-subset test
- [ ] Inventory table handed to Dev B

## 🤖 Prompt for your AI

Paste this to your agent as-is:

```text
You are working in the repo Ocean_Hakathon_The_Core on branch feat/A3-l2-ingest.
Tasks A1 and A2 have landed: read aqaba_chl/config.py, aqaba_chl/schema.py and
aqaba_chl/ingest/gridded.py first — follow the same CLI and product-discovery style.

GOAL: build aqaba_chl/ingest/l2.py, which fetches Level-2 swath ocean-colour granules for
MODIS-Aqua, VIIRS-SNPP, Sentinel-3 OLCI and PACE-OCI, subsets each to the northern Gulf
of Aqaba, and stores them per-granule with their per-pixel quality flags intact.

CONTEXT: see docs/plans/aqaba-chl-forecast.md. The project turns on one measurement: how
many valid ocean-colour pixels per day actually survive over a basin only 5-25 km wide,
after land-adjacency, bottom-reflectance, cloud and glint masking. That cannot be
answered from Level-3 products because they are already gridded, binned to 4 km and
pre-masked — the information about what was discarded is gone. Level-2 is the swath as
the sensor saw it. This task fetches it. A DIFFERENT task (owned by another dev) decides
which flags to apply and does the counting, so this code must have no opinion about data
quality whatsoever. Sentinel-3 OLCI at 300 m is the sensor most likely to survive, so
fetch OLCI first; three sensors including OLCI beats four without it.

DO:
1. Discover the real Level-2 product identifiers rather than assuming them: use
   earthaccess.search_datasets() for the NASA OB.DAAC ocean-colour L2 collections, and
   the Copernicus Data Space Ecosystem (dataspace.copernicus.eu — a separate registration
   from NASA Earthdata) for Sentinel-3 OLCI Level-2 WFR. Record every ID in a module-level
   L2_PRODUCTS dict with the date you verified it.
2. Implement the CLI with argparse: --sensor, --start, --end, --inventory.
3. Per granule: subset spatially to config.GOA_NORTH using the granule's own 2-D
   latitude/longitude geolocation arrays via a boolean mask. L2 swath data is curvilinear
   and NOT on a regular grid, so xarray .sel() with lat/lon slices will either return
   nothing or the wrong pixels. Skip granules with zero in-box pixels — most overpasses
   miss the basin entirely.
4. Retain chlor_a, all Rrs_* bands, l2_flags, and the 2-D latitude/longitude arrays.
   For OLCI keep BOTH CHL_OA and CHL_NN. Write one NetCDF per granule to
   data/interim/l2/<sensor>/YYYY/<granule_id>.nc
5. Implement --inventory to walk data/interim/l2/ and print a sensor x month table of
   granule counts and total in-box pixel counts.
6. Choose a 12-month window spanning a full seasonal cycle including a winter mixing
   period (roughly November-April) and record the reasoning in the module docstring.
7. Write tests/test_ingest_l2.py with a synthetic curvilinear swath (known 2-D lat/lon)
   asserting the correct pixels are selected. This subsetting is the part most likely to
   be silently wrong, so test it directly rather than through an integration run.

CONSTRAINTS:
- NEVER apply or filter on l2_flags in this task. Deciding which flags to apply and
  measuring what survives is the entire content of another dev's task; pre-masked data
  would destroy that measurement and the corruption would be invisible downstream.
- Do NOT regrid or resample to a regular grid. Regridding is a lossy decision that must
  be made together with the masking choices, by the dev who owns them.
- Do not modify aqaba_chl/schema.py — it describes the gridded store, not L2 swath, and
  four teammates are coding against it.
- Do not write credentials into the repo.

VERIFY: run `python -m aqaba_chl.ingest.l2 --inventory` and confirm it prints a sensor x
month table with non-zero granule counts for at least three sensors. Then run
`python -c "import xarray as xr,glob; f=sorted(glob.glob('data/interim/l2/*/*/*.nc'))[0]; d=xr.open_dataset(f); print(f); print(list(d.data_vars))"`
and confirm l2_flags is present. Run pytest tests/test_ingest_l2.py -v. Report what
changed, paste the inventory table, and state the exact product IDs you used.
```

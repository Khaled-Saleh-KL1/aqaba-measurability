"""Level-2 swath ocean-colour ingest for the northern Gulf of Aqaba.

Task A3. Feeds gate G1 (the pixel census) and nothing else. L3 products are already gridded,
binned to 4 km and pre-masked, so the information about *what was discarded* is gone by then —
which is exactly the information G1 needs. L2 is the swath as the sensor saw it.

Run it::

    python -m aqaba_chl.ingest.l2 --sensor olci_s3a --start 2023-11-01 --end 2024-10-31
    python -m aqaba_chl.ingest.l2 --inventory

**This module has no opinion about data quality.** ``l2_flags`` is stored untouched and no mask is
applied — deciding which flags to apply and counting what survives is task B2's entire content, and
arriving with pre-masked data would destroy that measurement invisibly.

**Nothing is regridded.** Swath geometry is preserved. Regridding is a lossy decision that belongs
with the masking choices, i.e. to whoever owns B1/B2.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from .. import config
from .gridded import (
    CredentialsMissing,
    SetupProblem,
    explain_if_ssl,
    granule_date,
    granule_filename,
)

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------------------
# Product registry — verified 2026-08-03 against NASA CMR via earthaccess.search_datasets()
# ---------------------------------------------------------------------------------------
# ⚠ Sentinel-3 OLCI **EFR** (Earth-observation Full Resolution, 300 m) is distributed by NASA
# OB_CLOUD, so this whole module runs on one Earthdata credential. An earlier draft of task A3
# assumed OLCI L2 required a separate Copernicus Data Space account — it does not. Prefer EFR
# over ERR (Reduced Resolution, ~1.2 km): at 300 m OLCI is the sensor most likely to survive the
# pixel census in a basin 5-25 km wide.
#
# Chlorophyll variable names differ by product family: the OC products carry `chlor_a` directly;
# PACE splits it into BGC (chlor_a) and AOP (Rrs). Where `rrs_product` is set, Rrs bands come from
# a second collection and are matched to the primary granule by timestamp.
PRODUCTS_VERIFIED_ON = "2026-08-03"

L2_PRODUCTS = {
    "olci_s3a": {"short_name": "OLCIS3A_L2_EFR_OC", "version": "2022.0", "res_km": 0.3},
    "olci_s3b": {"short_name": "OLCIS3B_L2_EFR_OC", "version": "2022.0", "res_km": 0.3},
    "modis_aqua": {"short_name": "MODISA_L2_OC", "version": "2022.0", "res_km": 1.0},
    "viirs_snpp": {"short_name": "VIIRSN_L2_OC", "version": "2022.0", "res_km": 0.75},
    "pace_oci": {
        "short_name": "PACE_OCI_L2_BGC",
        "version": "3.2",
        "res_km": 1.2,
        "rrs_product": {"short_name": "PACE_OCI_L2_AOP", "version": "3.2"},
    },
}

#: Fetch order when ``--sensor all``. OLCI first: if time runs out, three sensors including OLCI
#: is a better dataset than four without it.
FETCH_ORDER = ["olci_s3a", "olci_s3b", "viirs_snpp", "modis_aqua", "pace_oci"]

#: Kept from every granule. Rrs_* is matched by prefix — band centres differ per sensor and task
#: B3 needs whichever ones exist.
KEEP_EXACT = ("chlor_a", "l2_flags")
KEEP_PREFIX = ("Rrs_",)

L2_ROOT = config.INTERIM / "l2"


# ---------------------------------------------------------------------------------------
# Pure helpers — unit-tested without network
# ---------------------------------------------------------------------------------------
def geolocate(ds: xr.Dataset) -> tuple[np.ndarray, np.ndarray]:
    """Return the 2-D latitude/longitude arrays, wherever this product family hides them.

    OB.DAAC L2 files put geolocation in a ``navigation_data`` group and geophysical variables in
    ``geophysical_data``; opened flat they surface as ``latitude``/``longitude``.
    """
    for lat_name, lon_name in (("latitude", "longitude"), ("lat", "lon")):
        if lat_name in ds and lon_name in ds:
            return np.asarray(ds[lat_name].values), np.asarray(ds[lon_name].values)
    raise KeyError(f"no geolocation arrays found; have {sorted(ds.variables)[:12]}")


def inbox_mask(lat: np.ndarray, lon: np.ndarray, box: dict[str, float]) -> np.ndarray:
    """Boolean mask of pixels inside the box.

    L2 swath data is **curvilinear** — latitude and longitude are 2-D arrays over
    (line, pixel), not coordinate axes. ``ds.sel(lat=slice(...))`` either raises or, worse,
    silently selects the wrong pixels by treating the scan-line index as a latitude. Hence a
    boolean mask over the geolocation arrays rather than a coordinate selection.
    """
    return (
        (lat >= box["lat_min"])
        & (lat <= box["lat_max"])
        & (lon >= box["lon_min"])
        & (lon <= box["lon_max"])
    )


def crop_to_mask(ds: xr.Dataset, mask: np.ndarray) -> xr.Dataset:
    """Crop to the bounding rectangle of ``mask`` in swath index space.

    A rectangular crop, not a flattened selection: B2 needs neighbouring pixels intact to dilate
    a land buffer, and flattening to a 1-D list of in-box pixels would destroy adjacency.
    """
    rows = np.flatnonzero(mask.any(axis=1))
    cols = np.flatnonzero(mask.any(axis=0))
    first = ds[next(iter(ds.data_vars))]
    if rows.size == 0 or cols.size == 0:
        return ds.isel({first.dims[0]: slice(0, 0)})
    ydim, xdim = first.dims[:2]
    return ds.isel(
        {ydim: slice(rows[0], rows[-1] + 1), xdim: slice(cols[0], cols[-1] + 1)}
    )


def select_variables(ds: xr.Dataset) -> list[str]:
    """Variables worth keeping: chlorophyll, the raw flags, and every Rrs band present."""
    keep = [v for v in ds.data_vars if v in KEEP_EXACT]
    keep += [v for v in ds.data_vars if any(v.startswith(p) for p in KEEP_PREFIX)]
    return sorted(set(keep))


def granule_path(sensor: str, stamp: pd.Timestamp, granule_id: str) -> Path:
    return L2_ROOT / sensor / f"{stamp:%Y}" / f"{granule_id}.nc"


def build_inventory(root: Path = L2_ROOT) -> pd.DataFrame:
    """Sensor x month table of granule counts and total in-box pixels. B2 starts from this."""
    rows: dict[tuple[str, str], dict[str, int]] = defaultdict(lambda: {"granules": 0, "pixels": 0})
    for path in sorted(root.glob("*/*/*.nc")):
        sensor = path.parent.parent.name
        stamp = granule_date(path.name)
        if stamp is None:
            continue
        key = (sensor, f"{stamp:%Y-%m}")
        rows[key]["granules"] += 1
        try:
            with xr.open_dataset(path) as ds:
                rows[key]["pixels"] += int(ds.attrs.get("inbox_pixels", 0))
        except OSError:
            log.warning("unreadable: %s", path)
    if not rows:
        return pd.DataFrame(columns=["sensor", "month", "granules", "pixels"])
    return (
        pd.DataFrame(
            [{"sensor": s, "month": m, **v} for (s, m), v in rows.items()]
        )
        .sort_values(["sensor", "month"])
        .reset_index(drop=True)
    )


# ---------------------------------------------------------------------------------------
# Fetch
# ---------------------------------------------------------------------------------------
def fetch_sensor(
    sensor: str, start: str, end: str, *, box: dict,
    overwrite: bool = False, limit: int | None = None,
) -> int:
    """Download, subset and store every granule intersecting the box. Returns granules kept."""
    from .gridded import _login_earthaccess

    ea = _login_earthaccess()
    spec = L2_PRODUCTS[sensor]

    results = ea.search_data(
        short_name=spec["short_name"],
        version=spec["version"],
        temporal=(start, end),
        bounding_box=(box["lon_min"], box["lat_min"], box["lon_max"], box["lat_max"]),
    )
    log.info("%s: %d candidate granules from CMR", spec["short_name"], len(results))
    if limit:
        results = results[:limit]
        log.info("  --limit %d applied", limit)

    kept = skipped_empty = 0
    try:
        handles = ea.open(results)
    except Exception as exc:
        if hint := explain_if_ssl(exc):
            raise hint from exc
        raise

    for handle, granule in zip(handles, results):
        # Must be the real filename — str(granule) is an earthaccess summary block, not a name.
        name = granule_filename(granule)
        stamp = granule_date(name)
        if stamp is None:
            log.warning("no parseable date in %s — skipping", name[:60])
            continue
        granule_id = Path(name).stem or f"{sensor}_{stamp:%Y%m%dT%H%M%S}"
        out = granule_path(sensor, stamp, granule_id)
        if out.exists() and not overwrite:
            kept += 1
            continue

        try:
            with xr.open_dataset(handle, engine="h5netcdf", group="geophysical_data") as geo, \
                 xr.open_dataset(handle, engine="h5netcdf", group="navigation_data") as nav:
                lat, lon = geolocate(nav)
                mask = inbox_mask(lat, lon, box)
                if not mask.any():
                    skipped_empty += 1
                    continue
                sub = crop_to_mask(geo[select_variables(geo)], mask).load()
                nav_sub = crop_to_mask(nav[["latitude", "longitude"]], mask).load()
        except Exception as exc:
            if hint := explain_if_ssl(exc):
                raise hint from exc
            log.warning("unreadable granule %s: %s", granule_id[:50], exc)
            continue

        sub["latitude"] = nav_sub["latitude"]
        sub["longitude"] = nav_sub["longitude"]
        sub.attrs.update(
            sensor=sensor,
            source_product=f"{spec['short_name']} v{spec['version']}",
            products_verified_on=PRODUCTS_VERIFIED_ON,
            granule_id=granule_id,
            inbox_pixels=int(mask.sum()),
            nominal_res_km=spec["res_km"],
            region="GOA_NORTH",
            note="l2_flags UNMODIFIED; no mask applied; swath geometry preserved (task A3)",
        )
        out.parent.mkdir(parents=True, exist_ok=True)
        sub.to_netcdf(out)
        kept += 1

    log.info("%s: kept %d granules, %d missed the basin entirely", sensor, kept, skipped_empty)
    return kept


# ---------------------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--sensor", default="olci_s3a", choices=[*sorted(L2_PRODUCTS), "all"])
    p.add_argument("--start", help="YYYY-MM-DD")
    p.add_argument("--end", help="YYYY-MM-DD")
    p.add_argument("--region", default="GOA_NORTH", choices=["GOA_NORTH", "GOA_FULL"])
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--limit", type=int, default=None,
                   help="stop after N granules — use for a fast smoke test")
    p.add_argument("--inventory", action="store_true", help="print the sensor x month table and exit")
    args = p.parse_args(argv)

    # Root handler at INFO so our progress actually prints, then silence the one library
    # that is genuinely noisy: fsspec logs "BlockCache fetching block" for every byte-range
    # read — two per granule, ~7,000 lines for a decade.
    #
    # Setting the *logger* to INFO while leaving the *handler* at WARNING does not work:
    # records propagate to the root handler and are dropped there. That mistake made a
    # decade-scale run completely silent.
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S")
    for noisy in ("fsspec", "fsspec.implementations.http", "urllib3", "botocore", "s3fs"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    if args.inventory:
        inv = build_inventory()
        if inv.empty:
            print(f"no granules under {L2_ROOT} yet — run a fetch first")
            return 0
        print(inv.to_string(index=False))
        print(
            "\nHand this to whoever owns B2 (pixel census). Note these are IN-BOX pixel counts "
            "before any masking — B2 applies the flags and measures what survives."
        )
        return 0

    if not (args.start and args.end):
        p.error("--start and --end are required unless --inventory is given")

    box = getattr(config, args.region)
    sensors = FETCH_ORDER if args.sensor == "all" else [args.sensor]

    try:
        for sensor in sensors:
            fetch_sensor(
                sensor, args.start, args.end, box=box,
                overwrite=args.overwrite, limit=args.limit,
            )
    except (CredentialsMissing, SetupProblem) as exc:
        log.error("%s", exc)
        return 2

    print()
    print(build_inventory().to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

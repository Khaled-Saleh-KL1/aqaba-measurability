"""Annual optical composites over the Jordanian coast, and the strips Gate D1 scores them on.

Shared by :mod:`aqaba_chl.coastal.gate_d1` and :mod:`aqaba_chl.coastal.gate_d2`, so the two gates
cannot disagree about what "the coastal strip" or "the 2019 composite" means.

    python -m aqaba_chl.coastal.composites --sensor s2     # build and cache
    python -m aqaba_chl.coastal.composites --sensor landsat

WHAT IS BUILT
-------------
One median composite per calendar year per sensor, on a fixed grid, carrying three layers::

    ndwi   (green - nir) / (green + nir)   water where > 0        McFeeters (1996)
    ndbi   (swir1 - nir) / (swir1 + nir)   surface-change proxy
    n_obs  scenes contributing to that pixel

Registered in ``docs/preregistrations/three-variables-preregistration.md`` §2.1 and §2.2a.

⚠ **Sentinel-2 and Landsat composites are never merged.** A 30 m pixel straddling the waterline
covers 9× the mixed-pixel area of a 10 m one, so splicing the two records would put a resolution
change in the middle of a shoreline trend and it would look like construction. The two records are
built here on two grids and reported separately everywhere downstream.

⚠ **Scene-level cloud cover is not a cloud mask.** Filtering on ``eo:cloud_cover`` alone inflated
the thermal RMSE by 3.4× (``decisions.md`` 2026-08-07). Both sensors are additionally masked
per-pixel: Sentinel-2 on the SCL scene classification, Landsat on ``qa_pixel``.
"""

from __future__ import annotations

import argparse
import logging
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from .. import config, planetary

log = logging.getLogger(__name__)

#: Registered §2.2a. lon_min, lat_min, lon_max, lat_max.
AOI = (34.90, 29.355, 35.14, 29.545)

#: Registered §2.1. The Aqaba Marine Reserve stretch, matching Gates B1/B2.
RESERVE = (34.95, 29.38, 35.03, 29.48)

#: Registered §2.2a. Grid resolution in metres, per sensor. 20 m for Sentinel-2 because its SWIR
#: is natively 20 m and anything finer would make NDBI an interpolation rather than a measurement.
GRID_M = {"s2": 20.0, "landsat": 30.0}

#: UTM zone 36N — the zone both Sentinel-2 tiles and the Landsat scenes are delivered in, so the
#: analysis grid needs no reprojection of the AOI itself.
EPSG = 32636

#: Registered §2.2a.
SCENES_PER_YEAR = 6
MIN_SCENES_PER_YEAR = 4

#: Registered §2.1. Scene-level pre-filter only; the per-pixel mask does the real work.
CLOUD_MAX = 20.0

#: Band names, per-pixel masks, reflectance scaling and SAS signing all live in
#: :mod:`aqaba_chl.planetary`, shared with :mod:`aqaba_chl.flood.catalogue` and :mod:`aqaba_chl.sar`.
BANDS = planetary.BANDS

START_YEAR = {"s2": 2015, "landsat": 1984}

CACHE = config.PROCESSED / "coastal_composites"


def search(sensor: str, start: str, end: str, cloud_max: float = CLOUD_MAX) -> pd.DataFrame:
    """Every qualifying scene over the AOI, with its cloud cover and tile."""
    return planetary.search(sensor, AOI, start, end, cloud_max)


def target_grid(sensor: str) -> tuple[np.ndarray, np.ndarray]:
    """The fixed analysis grid in EPSG:32636, identical for every year and every scene."""
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", EPSG, always_xy=True)
    xs, ys = zip(*[tr.transform(lon, lat) for lon in AOI[::2] for lat in AOI[1::2]])
    res = GRID_M[sensor]
    x0, x1 = np.floor(min(xs) / res) * res, np.ceil(max(xs) / res) * res
    y0, y1 = np.floor(min(ys) / res) * res, np.ceil(max(ys) / res) * res
    x = np.arange(x0 + res / 2, x1, res)
    y = np.arange(y1 - res / 2, y0, -res)
    return x, y


def _read_onto(href: str, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Read one asset and nearest-neighbour it onto the fixed grid. NaN outside the source.

    ⚠ A Sentinel-2 tile that only clips the corner of the AOI is normal, not an error — the AOI
    straddles the 36RXT/36RYT boundary. Such an asset returns all-NaN and the median composite
    simply ignores it, which is why the composite is a ``nanmedian`` and not a ``median``.
    """
    import rioxarray  # noqa: F401  — registers the .rio accessor
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        da = xr.open_dataarray(planetary.sign(href), engine="rasterio", mask_and_scale=False)
        da = da.squeeze(drop=True)
        pad = max(abs(x[1] - x[0]), 1.0) * 2
        da = da.sel(x=slice(x.min() - pad, x.max() + pad),
                    y=slice(y.max() + pad, y.min() - pad))
        if da.size == 0:
            return np.full((len(y), len(x)), np.nan, dtype="float32")
        out = da.interp(x=x, y=y, method="nearest").astype("float32")
    return out.values


def _scene_indices(sensor: str, assets: dict, x, y,
                   baseline: float | str | None = None) -> tuple[np.ndarray, np.ndarray] | None:
    b = BANDS[sensor]
    if not all(k in assets for k in b.values()):
        return None
    green = planetary.to_reflectance(sensor, _read_onto(assets[b["green"]], x, y), baseline)
    nir = planetary.to_reflectance(sensor, _read_onto(assets[b["nir"]], x, y), baseline)
    swir = planetary.to_reflectance(sensor, _read_onto(assets[b["swir1"]], x, y), baseline)
    ok = planetary.valid_mask(sensor, _read_onto(assets[b["mask"]], x, y))
    with np.errstate(divide="ignore", invalid="ignore"):
        ndwi = (green - nir) / (green + nir)
        ndbi = (swir - nir) / (swir + nir)
    bad = ~ok | ~np.isfinite(ndwi) | ~np.isfinite(ndbi) | (green <= 0) | (nir <= 0)
    ndwi[bad] = np.nan
    ndbi[bad] = np.nan
    return ndwi, ndbi


def build_year(sensor: str, year: int, scenes: pd.DataFrame, x, y) -> xr.Dataset | None:
    """Median composite for one year from the registered ``SCENES_PER_YEAR`` least-cloudy scenes.

    ⚠ **Per tile, then across tiles.** Sentinel-2 delivers the AOI as two MGRS tiles imaged in the
    same pass; the "6 least-cloudy scenes" is 6 *dates*, and both tiles of each date contribute.
    Taking the 6 least-cloudy *products* would silently spend the budget on one side of the AOI.
    """
    g = scenes[scenes["year"] == year]
    if g.empty:
        return None
    per_date = (g.assign(date=g["datetime"].dt.normalize())
                 .groupby("date")["cloud"].mean().sort_values())
    keep = list(per_date.index[:SCENES_PER_YEAR])
    if len(keep) < MIN_SCENES_PER_YEAR:
        log.info("  %d: only %d dates, below the registered minimum %d — GAP",
                 year, len(keep), MIN_SCENES_PER_YEAR)
        return None
    sel = g[g["datetime"].dt.normalize().isin(keep)]

    ndwis, ndbis = [], []
    for _, row in sel.iterrows():
        try:
            got = _scene_indices(sensor, row["assets"], x, y, row.get("baseline"))
        except Exception as exc:  # noqa: BLE001 — one unreadable scene must not lose the year
            log.warning("  %s unreadable: %s", row["id"], str(exc)[:90])
            continue
        if got is None:
            continue
        ndwis.append(got[0])
        ndbis.append(got[1])
    if not ndwis:
        return None

    a, b = np.stack(ndwis), np.stack(ndbis)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ds = xr.Dataset(
            {"ndwi": (("y", "x"), np.nanmedian(a, axis=0)),
             "ndbi": (("y", "x"), np.nanmedian(b, axis=0)),
             "n_obs": (("y", "x"), np.isfinite(a).sum(axis=0).astype("int16"))},
            coords={"y": y, "x": x},
        )
    ds.attrs.update(sensor=sensor, year=int(year), n_dates=len(keep),
                    n_products=len(ndwis), epsg=EPSG, res_m=GRID_M[sensor])
    return ds


def build(sensor: str, cache: Path = CACHE, *, refresh: bool = False) -> xr.Dataset:
    """Every annual composite for ``sensor``, stacked on a ``year`` axis. Cached to netCDF."""
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / f"{sensor}_annual.nc"
    if path.exists() and not refresh:
        log.info("composites from %s", path)
        return xr.open_dataset(path)

    x, y = target_grid(sensor)
    log.info("%s grid %d x %d at %.0f m", sensor, len(x), len(y), GRID_M[sensor])
    end_year = pd.Timestamp.now().year
    scenes = search(sensor, f"{START_YEAR[sensor]}-01-01T00:00:00Z", f"{end_year}-12-31T23:59:59Z")
    if scenes.empty:
        raise RuntimeError(f"no {sensor} scenes over the AOI")
    log.info("%d scenes, %d .. %d", len(scenes), scenes["year"].min(), scenes["year"].max())

    years, blocks = [], []
    for year in range(START_YEAR[sensor], end_year + 1):
        ds = build_year(sensor, year, scenes, x, y)
        if ds is None:
            continue
        log.info("  %d: %d dates, %d products, water share %.3f",
                 year, ds.attrs["n_dates"], ds.attrs["n_products"],
                 float(np.nanmean(ds["ndwi"].values > 0)))
        years.append(year)
        blocks.append(ds)
    if not blocks:
        raise RuntimeError(f"no {sensor} annual composite met the registered minimum")

    out = xr.concat(blocks, dim=pd.Index(years, name="year"))
    out.attrs.update(sensor=sensor, epsg=EPSG, res_m=GRID_M[sensor],
                     aoi=str(AOI), scenes_per_year=SCENES_PER_YEAR)
    out.to_netcdf(path)
    log.info("wrote %s", path)
    return out


# --------------------------------------------------------------------------------------
# The strips — registered §2.2a
# --------------------------------------------------------------------------------------

BASELINE_YEARS = 3
COASTAL_KM = (0.0, 2.0)
CONTROL_KM = (5.0, 8.0)


def baseline_water(ds: xr.Dataset, n: int = BASELINE_YEARS) -> np.ndarray:
    """Water mask from the first ``n`` annual composites — NDWI > 0 in the majority of them."""
    early = ds.isel(year=slice(0, n))["ndwi"].values > 0
    return early.sum(axis=0) > (early.shape[0] / 2)


def strips(ds: xr.Dataset) -> dict[str, np.ndarray]:
    """Coastal and control strips, and the eastern-shore conversion zone, as boolean masks.

    ⚠ **Everything here is restricted to the eastern shore, row by row.** The eastern shore of the
    northern Gulf of Aqaba is Jordan; the western shore is Sinai, and at the head it is Israel. A
    plain distance buffer would quietly put foreign coastline into a Jordanian statistic — the AOI
    contains all three countries and only one of them is in scope.

    Returned masks::

        water       baseline water, NDWI > 0 in the majority of the first BASELINE_YEARS
        coastal     land 0-2 km from the baseline shoreline, eastern shore only
        control     land 5-8 km from the baseline shoreline, eastern shore only
        shore_zone  EITHER side of the eastern shoreline, within COASTAL_KM[1] — the only place
                    a land/water conversion is physically possible
        dist_km     unsigned distance to the shoreline, from either side
    """
    from scipy import ndimage

    water = baseline_water(ds)
    res_km = float(ds.attrs.get("res_m", 20.0)) / 1000.0

    # ⚠⚠ **ELEVENTH SILENT TRAP: distance is measured from the GULF, not from any water pixel.**
    # Sentinel-2 at 20 m resolves 239 detached inland water bodies over this AOI (marina and port
    # basins, pools, tanks) totalling 0.63 km2; Landsat at 30 m resolves 4, totalling 0.011 km2.
    # Buffering 2 km around every one of them inflates the "coastal" strip from 43.4 to 119.5 km2
    # — a 2.8x overcount — so a hotel pool 6 km inland would contribute its neighbourhood to a
    # coastal statistic. Same class of error as counting TIRS pixels on the delivered 30 m grid:
    # a finer sensor resolves more of the ANCILLARY mask and silently changes the region the
    # statistic is computed over.
    lab, n = ndimage.label(water)
    gulf = water if n <= 1 else (lab == (np.bincount(lab.ravel())[1:].argmax() + 1))

    # Distance to the shoreline measured from both sides: on land, the distance to the nearest
    # gulf water; in the gulf, the distance to the nearest land.
    dist_km = np.where(gulf,
                       ndimage.distance_transform_edt(gulf),
                       ndimage.distance_transform_edt(~gulf)) * res_km

    # The eastern shoreline, per image row: the largest x-index that is water. Rows with no water
    # at all contribute nothing. Land east of it is Jordan; water west of it is the gulf.
    east_of_shore = np.zeros_like(water, dtype=bool)
    on_east_side = np.zeros_like(water, dtype=bool)
    half = round(COASTAL_KM[1] / res_km)
    for i in range(water.shape[0]):
        idx = np.flatnonzero(gulf[i])
        if not idx.size:
            continue
        e = idx.max()
        east_of_shore[i, e + 1:] = True
        on_east_side[i, max(0, e - half):e + half + 1] = True

    # Land, for strip purposes, is "not the gulf" — a marina basin is a change to be detected, not
    # a piece of coastline to buffer around. Metric 1 still scores it, through ``shore_zone``.
    land = ~gulf & east_of_shore
    return {
        "water": water,
        "gulf": gulf,
        "n_water_bodies": n,
        "coastal": land & (dist_km > COASTAL_KM[0]) & (dist_km <= COASTAL_KM[1]),
        "control": land & (dist_km >= CONTROL_KM[0]) & (dist_km <= CONTROL_KM[1]),
        "shore_zone": on_east_side & (dist_km <= COASTAL_KM[1]),
        "east_of_shore": east_of_shore,
        "dist_km": dist_km,
    }


def reserve_mask(ds: xr.Dataset) -> np.ndarray:
    """Pixels inside the Reserve box, reported separately per brief §D2 bullet 3."""
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", EPSG, always_xy=True)
    x0, y0 = tr.transform(RESERVE[0], RESERVE[1])
    x1, y1 = tr.transform(RESERVE[2], RESERVE[3])
    X, Y = np.meshgrid(ds["x"].values, ds["y"].values)
    return (X >= min(x0, x1)) & (X <= max(x0, x1)) & (Y >= min(y0, y1)) & (Y <= max(y0, y1))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--sensor", choices=("s2", "landsat"), required=True)
    p.add_argument("--refresh", action="store_true")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    ds = build(args.sensor, refresh=args.refresh)
    print(ds)
    s = strips(ds)
    px_km2 = (float(ds.attrs["res_m"]) / 1000.0) ** 2
    print(f"\nwater {s['water'].sum() * px_km2:.2f} km2   "
          f"coastal strip {s['coastal'].sum() * px_km2:.2f} km2   "
          f"control strip {s['control'].sum() * px_km2:.2f} km2")
    return 0


if __name__ == "__main__":
    sys.exit(main())

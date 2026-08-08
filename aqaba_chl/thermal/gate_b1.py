"""Gate B1 — are there TIRS pixels of pure water inside the Aqaba Marine Reserve?

    python -m aqaba_chl.thermal.gate_b1

The Reserve's marine boundary runs ~350 m seaward over ~7 km of coast. Landsat TIRS resolves
~100 m. That is 3-4 pixels across the whole property, and thermal adjacency from land is a known
nearshore problem — land and water have completely different diurnal cycles, so a mixed pixel is
not a slightly-wrong water temperature, it is a weighted average of two unrelated things.

⚠⚠ **THE TRAP THIS GATE EXISTS TO CATCH: the delivered pixel size is not the instrument
resolution.** Landsat Collection 2 ships TIRS resampled onto the **30 m** OLI grid, but the
thermal instrument's ground sample distance is **100 m**. Counting "pure water pixels" on the
delivered 30 m grid would report roughly **11x more independent samples than exist**, because
each 100 m footprint is spread across ~11 delivered cells that are not independent measurements.
This module therefore evaluates the geometry at **100 m**, and reports the 30 m count only to
show the size of the error that would have been made.

WHY THE MASK COMES FROM SENTINEL-2 AND NOT FROM LANDSAT
--------------------------------------------------------
The shoreline is the thing being measured against, so it should be resolved as sharply as
possible. Sentinel-2's scene classification is **10 m** — ten times finer than the TIRS footprint
being evaluated — so the land fraction of each 100 m cell is computed from ~100 subpixels rather
than estimated from a grid at the same scale as the question. Using Landsat's own mask would mean
measuring a 100 m footprint with a 30 m ruler derived from the same optics.

⚠ **The Reserve boundary used here is a geometric approximation, not the gazetted polygon**, which
is not in hand: a 350 m seaward buffer over the coastal stretch named in :data:`RESERVE_LAT`.
Every count below inherits that approximation. The *conclusion* is robust to it — a few hundred
metres of coastline either way does not change a pixel budget this small — but the exact numbers
are not, and must not be quoted as the Reserve's own.
"""

from __future__ import annotations

import argparse
import logging
import sys
import warnings

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

STAC = "https://earth-search.aws.element84.com/v1/search"

#: Latitude span of the Jordanian marine reserve stretch, ~7 km of coast. ⚠ Approximate — see
#: the module docstring. The gazetted boundary was not available.
RESERVE_LAT = (29.395, 29.460)

#: Seaward extent of the Reserve's marine boundary, metres from the mean high-water mark.
RESERVE_WIDTH_M = 350.0

#: Landsat TIRS ground sample distance. **This, not the 30 m delivery grid, is the resolution.**
TIRS_GSD_M = 100.0

#: The grid Collection 2 actually delivers TIRS on. Carried only to quantify the overcount.
TIRS_DELIVERED_M = 30.0

#: Wider comparison bands, metres from shore.
REEF_BAND_M = 1000.0

AOI = (34.95, 29.38, 35.03, 29.48)
SCL_WATER, SCL_LAND = 6, (4, 5, 7)
GDAL_ENV = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "AWS_NO_SIGN_REQUEST": "YES"}


def clean_scene(aoi=AOI):
    """A low-cloud Sentinel-2 scene for the water mask. Any clean scene will do — the shoreline
    does not move, and glint is irrelevant to a classification mask."""
    import requests

    r = requests.post(STAC, json={
        "collections": ["sentinel-2-l2a"], "bbox": list(aoi),
        "datetime": "2023-11-01T00:00:00Z/2024-03-01T00:00:00Z",
        "query": {"eo:cloud_cover": {"lt": 2}}, "limit": 1}, timeout=180)
    r.raise_for_status()
    feats = r.json()["features"]
    if not feats:
        raise RuntimeError("no clean Sentinel-2 scene found for the mask")
    return feats[0]


def water_mask(feat, aoi=AOI):
    """10 m water/land mask and metres-from-shore, from Sentinel-2 SCL."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds
    from scipy import ndimage

    warnings.filterwarnings("ignore")
    with rasterio.Env(**GDAL_ENV):
        with rasterio.open(feat["assets"]["red"]["href"]) as ds:
            win = from_bounds(*transform_bounds("EPSG:4326", ds.crs, *aoi),
                              transform=ds.transform)
            shape = ds.read(1, window=win).shape
            tf = ds.window_transform(win)
            crs = ds.crs
        with rasterio.open(feat["assets"]["scl"]["href"]) as ds:
            scl = ds.read(1, window=from_bounds(*transform_bounds("EPSG:4326", ds.crs, *aoi),
                                                transform=ds.transform),
                          out_shape=shape, resampling=Resampling.nearest)

    land = np.isin(scl, SCL_LAND)
    water = scl == SCL_WATER
    dist = ndimage.distance_transform_edt(~land) * 10.0
    return water, land, dist, tf, crs


def latitude_grid(shape, tf, crs):
    """Latitude of every 10 m cell, so the Reserve stretch can be selected in lat/lon."""
    from rasterio.warp import transform

    rows, cols = np.mgrid[0 : shape[0], 0 : shape[1]]
    xs, ys = tf * (cols.ravel() + 0.5, rows.ravel() + 0.5)
    _, lat = transform(crs, "EPSG:4326", list(xs), list(ys))
    return np.asarray(lat).reshape(shape)


def block_stats(mask_water, mask_land, in_zone, block_px: int) -> dict:
    """Aggregate 10 m cells into ``block_px``-sized cells and count how many are pure water.

    A cell counts as usable only if it is **entirely** water and lies wholly inside the zone —
    any land at all disqualifies it, because thermal adjacency mixes two surfaces with different
    diurnal behaviour rather than adding a small bias.
    """
    h, w = mask_water.shape
    nh, nw = h // block_px, w // block_px
    if nh == 0 or nw == 0:
        return {"cells_in_zone": 0, "pure_water_cells": 0}

    def blk(a):
        return a[: nh * block_px, : nw * block_px].reshape(
            nh, block_px, nw, block_px).mean(axis=(1, 3))

    frac_land = blk(mask_land.astype("float32"))
    frac_water = blk(mask_water.astype("float32"))
    frac_zone = blk(in_zone.astype("float32"))

    in_res = frac_zone > 0.5
    pure = in_res & (frac_land == 0.0) & (frac_water > 0.99)
    return {
        "cell_m": block_px * 10,
        "cells_in_zone": int(in_res.sum()),
        "pure_water_cells": int(pure.sum()),
        "cells_with_any_land": int((in_res & (frac_land > 0)).sum()),
        "median_land_fraction_in_zone": float(np.median(frac_land[in_res])) if in_res.any()
        else np.nan,
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    pd.set_option("display.width", 150, "display.float_format", lambda v: f"{v:.3f}")

    feat = clean_scene()
    log.info("mask from %s (cloud %.2f%%)", feat["id"], feat["properties"]["eo:cloud_cover"])
    water, land, dist, tf, crs = water_mask(feat)
    lat = latitude_grid(water.shape, tf, crs)

    in_stretch = (lat >= RESERVE_LAT[0]) & (lat <= RESERVE_LAT[1])
    reserve = water & in_stretch & (dist <= RESERVE_WIDTH_M)
    reef = water & (dist <= REEF_BAND_M)

    print("=" * 78)
    print("GATE B1 — pure-water TIRS pixels inside the Aqaba Marine Reserve")
    print("=" * 78)
    print(f"mask: Sentinel-2 SCL at 10 m, scene {feat['id']}")
    print(f"Reserve approximated as lat {RESERVE_LAT[0]}-{RESERVE_LAT[1]}, "
          f"<= {RESERVE_WIDTH_M:.0f} m from shore")
    print(f"\n  Reserve water area      : {reserve.sum() * 100 / 1e6:.3f} km2 "
          f"({int(reserve.sum()):,} cells at 10 m)")
    print(f"  Reef band (<1 km) water : {reef.sum() * 100 / 1e6:.2f} km2")

    print("\n--- pixel budget, evaluated at each grid ---")
    rows = []
    for label, m in (("TIRS instrument (100 m)", TIRS_GSD_M),
                     ("TIRS delivered grid (30 m)", TIRS_DELIVERED_M)):
        st = block_stats(water, land, reserve, int(m / 10))
        st["grid"] = label
        rows.append(st)
    tab = pd.DataFrame(rows).set_index("grid")
    print(tab.to_string())

    pure100 = int(tab.loc["TIRS instrument (100 m)", "pure_water_cells"])
    pure30 = int(tab.loc["TIRS delivered grid (30 m)", "pure_water_cells"])
    print(f"\n⚠ The 30 m grid reports {pure30} 'pixels' where the instrument provides "
          f"{pure100} independent samples")
    print(f"  ({pure30 / max(pure100, 1):.1f}x overcount — the delivered grid is a resampling, "
          "not a measurement)")

    print("\n--- for comparison, the wider water body ---")
    for label, zone in (("reef band <1 km", reef), ("all water in AOI", water)):
        st = block_stats(water, land, zone, int(TIRS_GSD_M / 10))
        print(f"  {label:20s} pure 100 m water cells: {st['pure_water_cells']:,}")

    tag = "PASS" if pure100 >= 10 else ("MARGINAL" if pure100 >= 3 else "FAIL")
    print(f"\n{'=' * 78}\nVERDICT: {tag} — {pure100} pure-water 100 m samples inside the Reserve")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())

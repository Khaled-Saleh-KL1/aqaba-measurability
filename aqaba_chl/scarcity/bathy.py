"""Bathymetry per basin: mean depth, max depth, and shelf fraction.

Section 2.5. ``mean_depth`` is a covariate in the section 5.2 regression and ``shelf_frac``
carries the iron argument — a basin with a large shallow fraction has a sediment iron source
that an abyssal one does not, which is one of the two ways the work order's hypothesis lets a
basin be supplied from somewhere other than below.

PRODUCT
-------
ETOPO1-derived ``etopo180`` served by the NOAA CoastWatch ERDDAP, 1 arc-minute (~1.85 km),
elevation in metres positive up. Requested one bounding box at a time as netCDF, so a basin
costs ~150 KB instead of the 7 GB a full GEBCO grid would. The work order names GEBCO or
ETOPO and this is the ETOPO branch.

⚠ **Land is included in the raw grid and must be excluded.** ``altitude >= 0`` is land; a box
mean taken without masking it reports the Gulf of Aqaba as a few hundred metres deep because
the Sinai and Arabian shores sit inside the box. ``land_frac`` is reported so a box that is
mostly desert is visible in the output rather than only in the depth.
"""

from __future__ import annotations

import os
import urllib.parse

import numpy as np
import requests
import xarray as xr

from . import basins as B

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "data", "raw", "bathymetry")

ERDDAP = "https://coastwatch.pfeg.noaa.gov/erddap/griddap/etopo180.nc"

#: Section 2.5: shelf fraction is the fraction of the box shallower than 200 m.
SHELF_DEPTH_M = 200.0


def fetch(basin: str, timeout: int = 120) -> str:
    """Download the ETOPO subset for one basin box. Cached on disk."""
    out = os.path.join(OUT_DIR, f"etopo_{basin}.nc")
    if os.path.exists(out) and os.path.getsize(out) > 0:
        return out
    bx = B.box(basin)
    q = (
        f"altitude[({bx['lat_min']}):({bx['lat_max']})]"
        f"[({bx['lon_min']}):({bx['lon_max']})]"
    )
    url = f"{ERDDAP}?{urllib.parse.quote(q, safe='[]():.,-')}"
    r = requests.get(url, timeout=timeout)
    r.raise_for_status()
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(out, "wb") as f:
        f.write(r.content)
    return out


def stats(basin: str) -> dict:
    """Depth statistics over the ocean cells of one basin box."""
    ds = xr.open_dataset(fetch(basin))
    z = ds["altitude"]
    lat_name = "latitude" if "latitude" in z.coords else "lat"

    ocean = z.where(z < 0)
    depth = -ocean                                   # positive metres down
    w = np.cos(np.deg2rad(z[lat_name])).broadcast_like(z)

    n_total = int(z.size)
    n_ocean = int(np.isfinite(ocean).sum())
    if n_ocean == 0:
        return {"basin": basin, "land_frac": 1.0, "n_cells_bathy": n_total,
                "mean_depth_m": float("nan"), "max_depth_m": float("nan"),
                "shelf_frac": float("nan")}

    wo = w.where(np.isfinite(ocean))
    mean_depth = float((depth * wo).sum() / wo.sum())
    shelf = (depth <= SHELF_DEPTH_M).where(np.isfinite(ocean))
    shelf_frac = float((shelf * wo).sum() / wo.sum())

    return {
        "basin": basin,
        "mean_depth_m": mean_depth,
        "max_depth_m": float(depth.max()),
        "median_depth_m": float(depth.median()),
        "shelf_frac": shelf_frac,
        "land_frac": 1.0 - n_ocean / n_total,
        "n_cells_bathy": n_total,
    }

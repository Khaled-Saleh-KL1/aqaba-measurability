"""Nutrient profiles and nutricline depth from World Ocean Atlas 2023.

Section 3.1, the highest-priority derived variable. The point of the nutricline is that a
mixed-layer depth on its own says nothing about whether mixing reaches anything worth mixing:
a 100 m mixed layer over a nutricline at 60 m resupplies the surface, and the same 100 m over
a nutricline at 300 m is a stirred desert.

PRODUCT
-------
WOA23 objectively analysed mean (``n_an``, ``p_an``, ``i_an``), 1-degree grid, all-decade
composite ``all``, 1965-2022, 43 standard depth levels to 800 m, 5 m spacing over the top
100 m. Units are **micromoles_per_kilogram** as read from the file attribute — the work order
warns not to assume micromoles per litre, and no conversion is applied because none is needed.
Longitudes run -179.5 to 179.5, matching the ``regions.py`` convention, and no basin box
crosses the dateline (asserted, not assumed).

THREE OUTCOMES, NOT TWO
-----------------------
The work order names one edge case — HNLC basins where surface nitrate never drops below the
threshold, which must be flagged ``nutricline_undefined`` rather than assigned 0, since they
are the positive-sign class by construction. There is a second, opposite edge case it does not
name: a basin so oligotrophic that nitrate does not reach the threshold anywhere in the top
800 m. Both are "no nutricline found" and collapsing them would put the Red Sea in the same
bucket as the Southern Ocean — an inversion worse than the one the work order warns about. So
this module returns a three-valued status:

    ``found``               depth interpolated between bracketing standard levels
    ``replete_surface``     surface already at or above threshold -> HNLC, no nutricline
    ``below_profile``       threshold never reached by 800 m -> nutricline deeper than the data

Only ``replete_surface`` triggers rule 1 in section 4. ``below_profile`` is a mixing gap that
is unambiguously negative and is treated as such.

AREA WEIGHTING
--------------
Box means are weighted by ``cos(lat)``, because a 1-degree cell at 74 N (Barents) has 27% of
the area of one at the equator, and Barents is 4 degrees of latitude tall. Land and
below-bottom cells are NaN in the product and are excluded from both the mean and the weight
sum; the surviving fraction is reported per basin as ``coverage_frac`` so that a box which is
mostly land is visible rather than merely quiet.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

import numpy as np
import xarray as xr

from . import basins as B

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WOA_DIR = os.path.join(ROOT, "data", "raw", "woa23")

#: WOA23 file-name and variable prefixes per nutrient.
NUTRIENTS = {"nitrate": "n", "phosphate": "p", "silicate": "i"}

#: Section 3.1 asks for the 1.0 threshold plus a sensitivity pass at 0.5 and 2.0. If the sign
#: sort flips between them that is a result to report, not a problem to hide.
THRESHOLDS = (0.5, 1.0, 2.0)

#: Deepest standard level in the WOA23 nutrient fields.
PROFILE_MAX_DEPTH_M = 800.0


@dataclass
class Profile:
    """One basin's area-weighted vertical profile of one nutrient in one season."""

    basin: str
    nutrient: str
    period: int
    depth: np.ndarray
    value: np.ndarray
    #: Fraction of in-box grid cells carrying data at the surface. Low means a box dominated
    #: by land or by a WOA gap, and every derived number inherits that weakness.
    coverage_frac: float
    n_cells: int
    #: Per-cell profiles, kept so the nutricline can also be computed cell-by-cell as a check
    #: on the average-then-threshold order of operations.
    cell_values: np.ndarray = field(repr=False, default=None)
    cell_weights: np.ndarray = field(repr=False, default=None)

    def surface(self) -> float:
        """Shallowest valid value — the 0 m level unless it is masked."""
        ok = np.isfinite(self.value)
        return float(self.value[ok][0]) if ok.any() else float("nan")


@dataclass
class Nutricline:
    """Where mixing has to reach before it delivers anything."""

    depth_m: float | None
    status: str          # found | replete_surface | below_profile | no_data
    threshold: float
    surface_value: float

    @property
    def undefined(self) -> bool:
        """True for the HNLC case only — the one section 4 rule 1 keys on."""
        return self.status == "replete_surface"


def _open(nutrient: str, period: int) -> xr.Dataset:
    code = NUTRIENTS[nutrient]
    path = os.path.join(WOA_DIR, f"woa23_all_{code}{period:02d}_01.nc")
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"{path} not downloaded. Fetch from "
            f"https://www.ncei.noaa.gov/data/oceans/woa/WOA23/DATA/{nutrient}/netcdf/all/1.00/"
        )
    # decode_times=False: the time axis is a climatology bound, not a date, and decoding it
    # emits a warning and buys nothing.
    return xr.open_dataset(path, decode_times=False)


def basin_profile(basin: str, nutrient: str, period: int) -> Profile:
    """Area-weighted mean vertical profile of ``nutrient`` over ``basin``'s box."""
    bx = B.box(basin)
    if bx["lon_min"] > bx["lon_max"]:
        raise ValueError(f"{basin} box crosses the dateline; slicing would silently invert it")

    ds = _open(nutrient, period)
    var = f"{NUTRIENTS[nutrient]}_an"
    da = ds[var].isel(time=0).sel(
        lat=slice(bx["lat_min"], bx["lat_max"]),
        lon=slice(bx["lon_min"], bx["lon_max"]),
    )
    if da.sizes["lat"] == 0 or da.sizes["lon"] == 0:
        raise ValueError(
            f"{basin} box selects no WOA cells — the box is smaller than one degree "
            f"({bx}). WOA nutrients are 1 degree and that is the resolution ceiling."
        )

    w = np.cos(np.deg2rad(da.lat)).broadcast_like(da)
    w = w.where(np.isfinite(da))
    mean = (da * w).sum(("lat", "lon"), skipna=True) / w.sum(("lat", "lon"))

    surf = da.isel(depth=0)
    n_cells = int(surf.size)
    coverage = float(np.isfinite(surf).sum()) / n_cells if n_cells else 0.0

    return Profile(
        basin=basin,
        nutrient=nutrient,
        period=period,
        depth=ds.depth.values.astype(float),
        value=mean.values.astype(float),
        coverage_frac=coverage,
        n_cells=n_cells,
        cell_values=da.values.astype(float).reshape(da.sizes["depth"], -1),
        cell_weights=np.cos(np.deg2rad(da.lat.values))[:, None]
        .repeat(da.sizes["lon"], axis=1)
        .reshape(-1),
    )


def nutricline(depth: np.ndarray, value: np.ndarray, threshold: float) -> Nutricline:
    """Shallowest depth at which the profile first exceeds ``threshold``, interpolated.

    Linear interpolation between the two bracketing standard levels. Over the top 100 m the
    levels are 5 m apart, so interpolation error there is small; below 500 m they are 100 m
    apart and the returned depth is correspondingly coarse.
    """
    ok = np.isfinite(value)
    d, v = depth[ok], value[ok]
    if d.size == 0:
        # An empty profile is NOT a deep nutricline. Aqaba's box selects two 1-degree cells
        # and WOA has nutrient data in neither, and the first version of this function
        # returned "below_profile" for it — which downstream became a measured-looking mixing
        # gap of -716 m for a basin with no measurements at all.
        return Nutricline(None, "no_data", threshold, float("nan"))

    surface_value = float(v[0])
    if surface_value >= threshold:
        return Nutricline(None, "replete_surface", threshold, surface_value)

    above = np.nonzero(v >= threshold)[0]
    if above.size == 0:
        return Nutricline(None, "below_profile", threshold, surface_value)

    i = int(above[0])
    v0, v1, d0, d1 = v[i - 1], v[i], d[i - 1], d[i]
    frac = 0.0 if v1 == v0 else (threshold - v0) / (v1 - v0)
    return Nutricline(float(d0 + frac * (d1 - d0)), "found", threshold, surface_value)


def basin_nutricline(basin: str, threshold: float = 1.0, period: int | None = None) -> Nutricline:
    """Nutricline for a basin, from the LOCAL winter nitrate field by default."""
    period = B.local_winter_period(basin) if period is None else period
    p = basin_profile(basin, "nitrate", period)
    return nutricline(p.depth, p.value, threshold)


def cellwise_nutricline(p: Profile, threshold: float = 1.0) -> dict:
    """Nutricline computed per grid cell, then area-weighted — the other order of operations.

    Averaging profiles and then thresholding is not the same as thresholding and then
    averaging, and in a box spanning a front the two can differ a lot. Reported alongside the
    primary figure so the choice is visible rather than buried.
    """
    depths, out, wts = p.depth, [], []
    for j in range(p.cell_values.shape[1]):
        col = p.cell_values[:, j]
        if not np.isfinite(col).any():
            continue
        nc = nutricline(depths, col, threshold)
        if nc.status == "found":
            out.append(nc.depth_m)
            wts.append(p.cell_weights[j])
    if not out:
        return {"depth_m": None, "n_cells_found": 0}
    out_a, wts_a = np.array(out), np.array(wts)
    return {
        "depth_m": float(np.sum(out_a * wts_a) / np.sum(wts_a)),
        "median_m": float(np.median(out_a)),
        "n_cells_found": len(out),
    }

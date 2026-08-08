"""Mixed-layer depth per basin, and the mixing gap that decides whether mixing reaches food.

Two products, as section 2.2 requires:

    CLIMATOLOGY   de Boyer Montegut monthly 1x1 degree, density threshold 0.03 kg/m3 from a
                  10 m reference (``mld_dr003_ref10m_v2023.nc``, DOI 10.17882/91774, ~7.3 M
                  casts 1970-2021 including marine-mammal and ice-tethered profiles, which is
                  what gives Barents and the Southern Ocean any coverage at all). The work
                  order offers a 5 m-reference variant and says pick one and use it
                  everywhere: **the 10 m version is used for every basin.**
    INTERANNUAL   GLORYS12V1 ``mlotst`` monthly, for the year-to-year lever in section 3.2.
                  See :mod:`aqaba_chl.scarcity.fetch_glorys`.

⚠ **Deep convection is where MLD products lie.** Many cap or underestimate depth exactly where
convection is deepest. Labrador reaches past 1000 m and the Gulf of Aqaba routinely reaches
~300 m, near 860 m in the cold winter of 1992. :func:`sanity_checks` asserts the shape of
those two and reports rather than silently accepting a shallow answer.

⚠ **A 1-degree product cannot see a 5-25 km basin.** The Gulf of Aqaba is narrower than one
grid cell of both this climatology and WOA23. Its box selects two cells and both are empty.
That is a resolution limit, not a bug to work around, and section 9 forbids filling it from a
neighbouring basin.
"""

from __future__ import annotations

import os

import numpy as np
import xarray as xr

from . import basins as B

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
#: ⚠ **Two vintages ship under one DOI with near-identical names**, and picking different ones
#: is how two implementations of this analysis silently disagreed by 18% on Ireland
#: (86.6 m vs 73.1 m) while agreeing to within 1% everywhere else. The 5 m/10 m variant the work
#: order warns about is not the trap; this is. Both are kept and both are reported per basin.
CLIM_PATHS = {
    "v2023": os.path.join(ROOT, "data", "raw", "mld_clim", "mld_dr003_ref10m_v2023.nc"),
    "v2022": os.path.join(ROOT, "data", "raw", "mld_clim", "mld_dr003_ref10m.nc"),
}
#: The primary vintage: newer, and the one every headline number in results.md uses.
CLIM_PRIMARY = "v2023"
CLIM_PATH = CLIM_PATHS[CLIM_PRIMARY]
GLORYS_DIR = os.path.join(ROOT, "data", "raw", "glorys_mld")

#: Below this the work order's deep-convection warning applies: if a basin known to convect
#: deeply returns less than this, suspect the product before believing the number.
DEEP_CONVECTION_FLAG_M = 150.0


def _clim(vintage: str = CLIM_PRIMARY) -> xr.Dataset:
    path = CLIM_PATHS[vintage]
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"{path} missing. Download 103667.tar (v2023) and 97836.tar (v2022) from "
            f"https://www.seanoe.org/data/00806/91774/ and extract both."
        )
    return xr.open_dataset(path, decode_times=False)


def _latlon_names(da: xr.DataArray) -> tuple[str, str]:
    """Coordinate names for latitude and longitude.

    The climatology calls them ``lat``/``lon`` and GLORYS calls them ``latitude``/
    ``longitude``. Guessing one and letting the other raise is fine; guessing one and letting
    the other be swallowed by a caller's ``except`` is how every basin quietly reported a
    lever of NaN over zero years in the first run of this module.
    """
    for a, b in (("lat", "lon"), ("latitude", "longitude")):
        if a in da.coords and b in da.coords:
            return a, b
    raise KeyError(f"no recognised lat/lon coordinates in {list(da.coords)}")


def _box_mean(da: xr.DataArray, basin: str) -> xr.DataArray:
    """Area-weighted mean over the basin box, NaN cells excluded from the weight sum."""
    bx = B.box(basin)
    la, lo = _latlon_names(da)
    sub = da.sel(
        **{la: slice(bx["lat_min"], bx["lat_max"]), lo: slice(bx["lon_min"], bx["lon_max"])}
    )
    if sub.sizes[la] == 0 or sub.sizes[lo] == 0:
        raise ValueError(f"{basin} box selects no cells from this product ({bx})")
    w = np.cos(np.deg2rad(sub[la])).broadcast_like(sub).where(np.isfinite(sub))
    return (sub * w).sum((la, lo), skipna=True) / w.sum((la, lo))


def clim_mld(basin: str, vintage: str = CLIM_PRIMARY) -> dict:
    """Climatological winter maximum and summer minimum MLD for one basin.

    ``mld_winter_max`` is the deepest local-winter month; ``mld_summer_min`` the shallowest
    local-summer month. Both use the hemisphere-corrected month sets, since the whole point of
    section 8's fourth sanity check is that a hemisphere bug shows up as a basin whose winter
    is shallower than its summer.
    """
    ds = _clim(vintage)
    da = ds["mld_dr003"]
    m = _box_mean(da, basin)                      # 12 monthly values
    bx = B.box(basin)
    la, lo = _latlon_names(da)
    sub = da.isel(time=0).sel(
        **{la: slice(bx["lat_min"], bx["lat_max"]), lo: slice(bx["lon_min"], bx["lon_max"])}
    )
    n_cells = int(sub.size)
    cov = float(np.isfinite(sub).sum()) / n_cells if n_cells else 0.0

    wi = [i - 1 for i in B.local_winter_months(basin)]
    su = [i - 1 for i in B.local_summer_months(basin)]
    vals = m.values.astype(float)
    w_max = float(np.nanmax(vals[wi])) if np.isfinite(vals[wi]).any() else float("nan")
    s_min = float(np.nanmin(vals[su])) if np.isfinite(vals[su]).any() else float("nan")

    return {
        "basin": basin,
        "mld_vintage": vintage,
        "mld_winter_max_clim": w_max,
        "mld_summer_min_clim": s_min,
        "mld_range_clim": w_max - s_min,
        "mld_coverage_frac": cov,
        "mld_n_cells": n_cells,
        "monthly": vals,
    }


def glorys_winter_max_by_year(basin: str) -> dict:
    """Per-year local-winter maximum ``mlotst`` and the lever it implies.

    ``mld_lever`` is the standard deviation of the annual winter maxima — a lever that does
    not move cannot drive anything, so section 3.2 predicts ``|r|`` scales with it.
    """
    path = os.path.join(GLORYS_DIR, f"glorys_mld_{basin}.nc")
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path} missing — run aqaba_chl.scarcity.fetch_glorys")

    ds = xr.open_dataset(path)
    m = _box_mean(ds["mlotst"], basin).to_series().dropna()
    months = set(B.local_winter_months(basin))
    sel = m[[t.month in months for t in m.index]]

    # Southern-hemisphere winter (Jul-Sep) sits inside one calendar year, so no year-straddling
    # correction is needed for either hemisphere with these month sets.
    by_year = sel.groupby(sel.index.year).max()
    by_year = by_year[sel.groupby(sel.index.year).count() == len(months)]

    return {
        "basin": basin,
        "by_year": by_year,
        "mld_lever": float(by_year.std(ddof=1)) if len(by_year) > 1 else float("nan"),
        "mld_winter_max_mean": float(by_year.mean()) if len(by_year) else float("nan"),
        "n_years": len(by_year),
    }


def mixing_gap(mld_winter_max: float, nutricline_depth: float | None, status: str) -> dict:
    """``mld_winter_max - nutricline_depth``: does winter mixing reach the nutricline?

    Positive means mixing reaches nutrients and the work order predicts a negative ``r``.
    The two no-nutricline statuses are NOT symmetric and must not both return NaN:

        ``replete_surface``  nutrients are already at the surface, so mixing cannot add any.
                             Gap is undefined and rule 1 handles the basin instead.
        ``below_profile``    the nutricline is deeper than 800 m, so a winter mixed layer of
                             any plausible depth falls short. The gap is unambiguously
                             negative and is reported as such.
    """
    if status == "no_data":
        return {"mixing_gap": None, "mixing_gap_status": "no_nutrient_data_in_box"}
    if status == "replete_surface":
        return {"mixing_gap": None, "mixing_gap_status": "undefined_replete_surface"}
    if status == "below_profile":
        return {
            "mixing_gap": mld_winter_max - PROFILE_FLOOR_M,
            "mixing_gap_status": "lower_bound_nutricline_below_800m",
        }
    return {"mixing_gap": mld_winter_max - nutricline_depth, "mixing_gap_status": "computed"}


#: Used as a conservative stand-in depth when the nutricline is deeper than the WOA profile.
#: The resulting gap is a LOWER bound on how negative it really is.
PROFILE_FLOOR_M = 800.0

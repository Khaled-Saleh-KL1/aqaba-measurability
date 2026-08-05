"""Daily wind forcing from CCMP, the replacement for the unusable ASCAT record.

WHY NOT ASCAT
-------------
``data/raw/<region>/chl/ascat_wind_*.nc`` downloads, parses and is empty where it matters:
5.5% of cells finite over the Gulf of Aqaba and ZERO in the northern box. ASCAT is a
scatterometer on a 1/3 deg (~37 km) grid that LAND-MASKS coastal cells; the gulf is 5-25 km
wide, so the single cell falling in the northern box sits over Sinai and is masked in every
file. The defect is the land mask, so a finer scatterometer would fail identically.

CCMP assimilates satellite winds into an ERA5 (v3.1) or GFS (v2.1 NRT) background. A
reanalysis has a value at every grid point, so no such mask exists: measured coverage over
the gulf is 100.0%.

TWO PRODUCTS
------------
    ccmp31    1993-01-02 .. 2024-01-31   ERA5 background   primary
    ccmpnrt   2015-01-16 .. present      GFS background    tail only, after v3.1 ends

Different background models, so the join is a real hazard -- a step change there would read
as a wind trend. They are compared over their 9-year overlap before splicing; see
``reports/wind_validation.md``. v3.1 wins wherever it exists and NRT is used only beyond it.

TWO ORDER-OF-OPERATIONS TRAPS, both of which silently produce plausible numbers
------------------------------------------------------------------------------
1. SCALAR speed, not the speed of the mean vector. ``mean(|U|) >= |mean(U)|``, with equality
   only for a spatially uniform field. Averaging u and v over the basin first and taking the
   magnitude last understates the mixing wind, badly when the field turns across the box.
   Speed is therefore computed per cell, per timestep, and averaged after.

2. Aggregate 6-hourly -> daily HERE, not in ``consolidate._basin_series``. That helper
   normalises the index to midnight and drops duplicates with ``keep="first"``, which for a
   6-hourly product keeps the 00:00 step and discards the other three -- a 75% data loss
   that looks like a complete daily series.
"""

from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd
import xarray as xr

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "data", "raw")

#: Air density (kg m-3) and neutral drag coefficient for wind stress tau = rho*Cd*|U|*U.
RHO_AIR, CD = 1.225, 1.3e-3

#: Basin long-axis bearing, degrees east of north, pointing UP-basin.
#:
#: Aqaba: the gulf runs from the Straits of Tiran (27.95N, 34.45E) to the northern head at
#: Aqaba/Eilat (29.55N, 34.98E) -- 178 km north, 52 km east -> atan2(52, 178) = 16.2 deg.
#: The along-axis component is the physically meaningful one for nutrient supply: the
#: prevailing "Aqaba jet" is northerly, blowing DOWN-gulf, which is negative in this sign
#: convention and drives both deep winter mixing and Ekman divergence at the head.
#:
#: Only defined where the basin has a real axis. Elsewhere u/v are kept and the along-axis
#: column is simply absent rather than invented from a bounding box's aspect ratio.
AXIS_DEG = {"Aqaba": 16.2}


def _six_hourly(pattern: str, box: dict | None) -> pd.DataFrame:
    """Basin-mean u, v and SCALAR speed at native 6-hourly resolution."""
    paths = sorted(glob.glob(pattern))
    if not paths:
        return pd.DataFrame()
    frames = []
    for p in paths:
        try:
            d = xr.open_dataset(p)
        except Exception as exc:                      # noqa: BLE001 - reported, not hidden
            print(f"    skip unreadable {os.path.basename(p)}: {str(exc)[:60]}")
            continue
        if "uwnd" not in d or "vwnd" not in d:
            d.close()
            continue
        u, v = d["uwnd"], d["vwnd"]
        if box:
            lat, lon = u["latitude"], u["longitude"]
            m = ((lat >= box["lat_min"]) & (lat <= box["lat_max"])
                 & (lon >= box["lon_min"]) & (lon <= box["lon_max"]))
            u, v = u.where(m, drop=True), v.where(m, drop=True)
        if u.size == 0:
            d.close()
            continue
        dims = [x for x in u.dims if x != "time"]
        # Trap 1: magnitude per cell FIRST, basin mean after.
        spd = np.sqrt(u ** 2 + v ** 2)
        frames.append(pd.DataFrame({
            "u": u.mean(dim=dims, skipna=True).to_series(),
            "v": v.mean(dim=dims, skipna=True).to_series(),
            "spd": spd.mean(dim=dims, skipna=True).to_series(),
            "spd3": (spd ** 3).mean(dim=dims, skipna=True).to_series(),
            "n_cell": spd.notnull().sum(dim=dims).to_series(),
        }))
        d.close()
    if not frames:
        return pd.DataFrame()
    out = pd.concat(frames).sort_index()
    return out[~out.index.duplicated(keep="first")]


def load_wind(region: str = "Aqaba", box: dict | None = None) -> pd.DataFrame:
    """Daily wind forcing for ``region``, spliced v3.1-then-NRT.

    ``box`` defaults to the whole region box. For Aqaba the gulf-wide box is the right
    choice even when the biology of interest is at the northern head: CCMP's 0.25 deg cell
    is wider than the gulf, so a head-only box would be a 1-2 cell average of the same
    large-scale field, noisier and no more local.
    """
    base = f"{RAW}/{region}/wind"
    v31 = _six_hourly(f"{base}/ccmp31_*.nc", box)
    nrt = _six_hourly(f"{base}/ccmpnrt_*.nc", box)
    if v31.empty and nrt.empty:
        return pd.DataFrame()

    if v31.empty:
        six, src = nrt, pd.Series("ccmpnrt", index=nrt.index)
    elif nrt.empty:
        six, src = v31, pd.Series("ccmp31", index=v31.index)
    else:
        # v3.1 wins throughout its span; NRT only extends beyond it.
        tail = nrt[nrt.index > v31.index.max()]
        six = pd.concat([v31, tail]).sort_index()
        src = pd.Series(["ccmp31"] * len(v31) + ["ccmpnrt"] * len(tail), index=six.index)

    six = six.assign(
        stress=RHO_AIR * CD * six.spd ** 2,
        src=src.values,
    )
    if region in AXIS_DEG:
        th = np.deg2rad(AXIS_DEG[region])
        six["along"] = six.u * np.sin(th) + six.v * np.cos(th)

    # Trap 2: the 6-hourly -> daily reduction happens here and nowhere else.
    day = six.index.normalize()
    g = six.groupby(day)
    out = pd.DataFrame({
        "wind_speed_mean": g.spd.mean(),
        "wind_speed_max": g.spd.max(),
        # Mixing energy input scales with the CUBE of wind speed, so a daily mean speed
        # understates the effect of a single stormy 6-hour window. Both are kept.
        "wind_power_mean": g.spd3.mean(),
        "wind_stress_mean": g.stress.mean(),
        "wind_u_mean": g.u.mean(),
        "wind_v_mean": g.v.mean(),
        "wind_n_steps": g.spd.size(),
        "wind_n_cells": g.n_cell.median(),
    })
    if "along" in six:
        out["wind_along_mean"] = g.along.mean()
        out["wind_along_min"] = g.along.min()
    out["wind_src"] = g.src.first()
    out.index.name = "date"
    return out


if __name__ == "__main__":
    import sys
    for reg in (sys.argv[1:] or ["Aqaba"]):
        w = load_wind(reg)
        if w.empty:
            print(f"{reg}: no wind data")
            continue
        print(f"\n=== {reg}: {len(w):,} days, {w.index.min().date()} -> {w.index.max().date()}")
        print(w.drop(columns=["wind_src"]).describe().T.round(3).to_string())
        print(w.wind_src.value_counts().to_string())

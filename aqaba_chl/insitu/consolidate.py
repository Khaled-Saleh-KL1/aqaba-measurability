"""Build one daily, analysis-ready table for the Gulf of Aqaba.

Merges every source acquired for task C1 onto a single complete daily axis:

    satellite chlorophyll   VIIRS science-quality and DINEOF gap-filled, basin means
    heat stress             Coral Reef Watch DHW, HotSpot, Bleaching Alert Area, SST anomaly
    long-baseline SST       OISST v2.1
    wind forcing            ASCAT stress, curl, Ekman upwelling
    in-situ                 bottle chlorophyll, nutrients, pier SST -- monthly to daily,
                            joined as-is with no interpolation

Two rules this module keeps, both inherited from the data contract:

  * The time axis is complete and daily. A day with no observation is an all-NaN row,
    never an absent row, so anyone counting coverage counts the truth.
  * Nothing is gap-filled here. The DINEOF product is carried as its own column,
    clearly named, so an interpolated value can never be mistaken for an observation.
"""

from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd
import xarray as xr

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "data", "raw")

#: Northern basin, where the in-situ stations sit. Basin means are taken over this box
#: so the satellite series is comparable to the ground truth rather than to the whole gulf.
NORTH = dict(lat_min=29.20, lat_max=29.60, lon_min=34.70, lon_max=35.10)


def _open_many(pattern: str) -> xr.Dataset | None:
    paths = sorted(glob.glob(pattern))
    if not paths:
        return None
    sets = []
    for p in paths:
        try:
            sets.append(xr.open_dataset(p))
        except Exception as exc:                      # noqa: BLE001 - reported, not hidden
            print(f"  skip unreadable {os.path.basename(p)}: {exc}")
    if not sets:
        return None
    try:
        return xr.concat(sets, dim="time").sortby("time")
    except Exception as exc:                          # noqa: BLE001
        print(f"  concat failed for {pattern}: {exc}")
        return None


def _basin_series(ds: xr.Dataset, var: str, prefix: str) -> pd.DataFrame:
    """Reduce a gridded variable to daily basin statistics over the northern box."""
    if ds is None or var not in ds:
        return pd.DataFrame()
    da = ds[var]
    for extra in ("altitude", "zlev", "level"):
        if extra in da.dims:
            da = da.isel({extra: 0}, drop=True)

    latname = "latitude" if "latitude" in da.coords else "lat"
    lonname = "longitude" if "longitude" in da.coords else "lon"
    lat, lon = da[latname], da[lonname]
    da = da.where(
        (lat >= NORTH["lat_min"]) & (lat <= NORTH["lat_max"])
        & (lon >= NORTH["lon_min"]) & (lon <= NORTH["lon_max"]), drop=True)
    if da.size == 0:
        return pd.DataFrame()

    dims = [d for d in da.dims if d != "time"]
    out = pd.DataFrame({
        f"{prefix}_mean": da.mean(dim=dims, skipna=True).to_series(),
        f"{prefix}_median": da.median(dim=dims, skipna=True).to_series(),
        f"{prefix}_max": da.max(dim=dims, skipna=True).to_series(),
        f"{prefix}_n_valid": da.notnull().sum(dim=dims).to_series(),
    })
    out.index = pd.to_datetime(out.index).normalize()
    return out[~out.index.duplicated(keep="first")]


def build(out_path: str | None = None) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []

    print("satellite chlorophyll ...")
    for tag, prefix in [("viirs_sq", "chl_sat"), ("viirs_gapfilled", "chl_gapfilled"),
                        ("noaa20", "chl_noaa20")]:
        ds = _open_many(f"{RAW}/chl/{tag}_*.nc")
        f = _basin_series(ds, "chlor_a", prefix)
        if not f.empty:
            print(f"  {prefix}: {len(f)} days, {f[prefix+'_mean'].notna().sum()} with data")
            frames.append(f)

    print("wind forcing ...")
    ds = _open_many(f"{RAW}/chl/ascat_wind_*.nc")
    if ds is not None:
        for v, pfx in [("wind_speed", "wind_speed"), ("curl", "wind_curl"),
                       ("ekman_upwelling", "ekman_upwelling")]:
            f = _basin_series(ds, v, pfx)
            if not f.empty:
                frames.append(f[[c for c in f.columns if c.endswith("_mean")]])

    print("coral reef watch heat stress ...")
    ds = _open_many(f"{RAW}/crw/crw5km_goa_*.nc")
    if ds is not None:
        for v, pfx in [("CRW_DHW", "dhw"), ("CRW_SST", "crw_sst"),
                       ("CRW_SSTANOMALY", "sst_anom"), ("CRW_HOTSPOT", "hotspot"),
                       ("CRW_BAA", "baa")]:
            f = _basin_series(ds, v, pfx)
            if not f.empty:
                keep = [c for c in f.columns if c.endswith(("_mean", "_max"))]
                print(f"  {pfx}: {len(f)} days")
                frames.append(f[keep])

    print("OISST long baseline ...")
    ds = _open_many(f"{RAW}/oisst/oisst_goa_*.nc")
    if ds is not None:
        for v, pfx in [("sst", "oisst"), ("anom", "oisst_anom")]:
            f = _basin_series(ds, v, pfx)
            if not f.empty:
                frames.append(f[[c for c in f.columns if c.endswith("_mean")]])

    if not frames:
        raise SystemExit("no gridded sources found — nothing to consolidate")

    daily = pd.concat(frames, axis=1).sort_index()

    print("in-situ ...")
    insitu_path = os.path.join(ROOT, "data", "processed", "nmp_insitu.parquet")
    if os.path.exists(insitu_path):
        d = pd.read_parquet(insitu_path)
        d["date"] = pd.to_datetime(d.datetime).dt.normalize()
        surface = d[(d.depth_m.isna()) | (d.depth_m <= 25)]
        wide = (surface.pivot_table(index="date", columns="variable", values="value",
                                    aggfunc="median")
                .add_prefix("insitu_"))
        daily = daily.join(wide, how="outer")

        deep = d[(d.depth_m >= 60) & (d.depth_m <= 120) & (d.variable == "chlor_a")]
        if not deep.empty:
            daily = daily.join(
                deep.groupby("date").value.median().rename("insitu_chlor_a_dcm"), how="outer")

    # Complete daily axis: a missing day must be an all-NaN row, never an absent one.
    full = pd.date_range(daily.index.min(), daily.index.max(), freq="D")
    daily = daily.reindex(full)
    daily.index.name = "date"

    daily["year"] = daily.index.year
    daily["month"] = daily.index.month
    daily["doy"] = daily.index.dayofyear
    daily["season"] = np.select(
        [daily.month.isin([12, 1, 2, 3]), daily.month.isin([4, 11])],
        ["mixed", "transition"], default="stratified")

    out_path = out_path or os.path.join(ROOT, "data", "processed", "daily_analysis.parquet")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    daily.to_parquet(out_path)
    print(f"\nwrote {out_path}")
    print(f"  {len(daily):,} days  {daily.index.min():%Y-%m-%d} -> {daily.index.max():%Y-%m-%d}")
    print(f"  {daily.shape[1]} columns")
    return daily


if __name__ == "__main__":
    build()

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

from aqaba_chl.derived import bottle_derived, profile_metrics
from aqaba_chl.ingest.wind import load_wind

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "data", "raw")

#: Each study region lives in its own folder under data/raw/, so the same pipeline runs
#: unchanged on any basin. See aqaba_chl/regions.py for the box definitions.
DEFAULT_REGION = "Aqaba"

#: Northern basin, where every in-situ station sits. Basin means are taken over this box so
#: the satellite series is comparable to the ground truth rather than to the whole gulf.
#:
#: ⚠ This is ~16 CRW pixels at the head of the gulf, NOT the whole basin. Columns built from
#: it (dhw_*, crw_sst_*, sst_anom_*, hotspot_*, baa_*) describe Aqaba/Eilat only. Gulf-wide
#: heat stress is emitted separately with a `gulf_` prefix — a warming or bleaching statistic
#: quoted for "the Gulf of Aqaba" must come from those, not from the northern box.
NORTH = {"lat_min": 29.20, "lat_max": 29.60, "lon_min": 34.70, "lon_max": 35.10}

#: The full basin, for gulf-wide statistics.
GULF = {"lat_min": 27.90, "lat_max": 29.60, "lon_min": 34.20, "lon_max": 35.25}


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


def _basin_series(ds: xr.Dataset, var: str, prefix: str, box: dict | None = None) -> pd.DataFrame:
    """Reduce a gridded variable to daily basin statistics over ``box`` (default NORTH)."""
    if ds is None or var not in ds:
        return pd.DataFrame()
    box = box or NORTH
    da = ds[var]
    for extra in ("altitude", "zlev", "level"):
        if extra in da.dims:
            da = da.isel({extra: 0}, drop=True)

    latname = "latitude" if "latitude" in da.coords else "lat"
    lonname = "longitude" if "longitude" in da.coords else "lon"
    lat, lon = da[latname], da[lonname]
    da = da.where(
        (lat >= box["lat_min"]) & (lat <= box["lat_max"])
        & (lon >= box["lon_min"]) & (lon <= box["lon_max"]), drop=True)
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


def build(out_path: str | None = None, region: str = DEFAULT_REGION) -> pd.DataFrame:
    """Consolidate one region. ``region`` names a folder under ``data/raw/``."""
    frames: list[pd.DataFrame] = []
    RAWR = os.path.join(RAW, region)

    print("satellite chlorophyll ...")
    for tag, prefix in [("viirs_sq", "chl_sat"), ("viirs_gapfilled", "chl_gapfilled"),
                        ("noaa20", "chl_noaa20")]:
        ds = _open_many(f"{RAWR}/chl/{tag}_*.nc")
        f = _basin_series(ds, "chlor_a", prefix)
        if not f.empty:
            print(f"  {prefix}: {len(f)} days, {f[prefix+'_mean'].notna().sum()} with data")
            frames.append(f)

    print("wind forcing ...")
    # ASCAT used to be read here and produced three columns that were 100% NaN. It is a
    # scatterometer that land-masks coastal cells on a ~37 km grid, and the gulf is 5-25 km
    # wide, so the one cell inside the northern box sits over Sinai and is masked in every
    # file (5.5% valid basin-wide, 0 usable at the head). CCMP is reanalysis-backed and
    # therefore has a value at every grid point: 100% valid over the same box. The empty
    # ASCAT columns are deliberately NOT carried forward -- three permanently-NaN columns
    # read as "wind is unavailable" when in fact it was never usable from that sensor.
    #
    # Gulf-wide box even though the biology of interest is at the head: CCMP's 0.25 deg cell
    # is wider than the gulf, so a head-only box would average 1-2 cells of the same
    # large-scale field -- noisier, and no more local.
    w = load_wind(region, GULF if region == DEFAULT_REGION else None)
    if w.empty:
        print("  wind: no CCMP files — run scratchpad/fetch_wind.py")
    else:
        got = int(w.wind_speed_mean.notna().sum())
        print(f"  wind: {len(w):,} days, {got:,} with data "
              f"({', '.join(f'{k}={v}' for k, v in w.wind_src.value_counts().items())})")
        frames.append(w)

    print("coral reef watch heat stress ...")
    ds = _open_many(f"{RAWR}/crw/crw5km_*.nc")
    if ds is not None:
        crw_vars = [("CRW_DHW", "dhw"), ("CRW_SST", "crw_sst"),
                    ("CRW_SSTANOMALY", "sst_anom"), ("CRW_HOTSPOT", "hotspot"),
                    ("CRW_BAA", "baa")]
        for v, pfx in crw_vars:
            f = _basin_series(ds, v, pfx, NORTH)
            if not f.empty:
                print(f"  {pfx}: {len(f)} days (northern head)")
                frames.append(f[[c for c in f.columns if c.endswith(("_mean", "_max"))]])
        # Gulf-wide, so a basin-scale warming or bleaching statistic is never quoted from a
        # 16-pixel box at the head. Kept as separate columns rather than replacing the
        # northern ones, which are the correct comparison for the in-situ stations.
        for v, pfx in crw_vars:
            f = _basin_series(ds, v, f"gulf_{pfx}", GULF)
            if not f.empty:
                frames.append(f[[c for c in f.columns if c.endswith(("_mean", "_max"))]])

    print("OISST long baseline ...")
    ds = _open_many(f"{RAWR}/oisst/oisst_*.nc")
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
    # In-situ exists only for Aqaba; other regions consolidate satellite-only.
    if region == "Aqaba" and os.path.exists(insitu_path):
        d = pd.read_parquet(insitu_path)
        d["date"] = pd.to_datetime(d.datetime).dt.normalize()
        surface = d[(d.depth_m.isna()) | (d.depth_m <= 25)]

        # ⚠ Pooling every station into one per-day median is what made a single shore pier the
        # project's ground truth: the pier reports ~285 days/yr while the open-water cruises are
        # monthly, so 99.8% of the pooled series was the pier. The groups are emitted separately
        # so a modeller chooses deliberately instead of inheriting that by accident.
        #
        #   openwater_*  stations A/B/FF/OS -- the deep cruise network, the correct basin target
        #   pier_*       the IUI shore pier -- near-daily but coastal and shallow
        #   coastal_*    the 8 named coastal-cruise stations, also near-shore
        #   insitu_*     all of the above pooled, kept only so existing code keeps running
        OPEN_WATER = {"A", "B", "FF", "OS"}
        groups = {
            "openwater_": surface[surface.station.isin(OPEN_WATER)],
            "pier_": surface[surface.station == "IUI_pier"],
            "coastal_": surface[~surface.station.isin(OPEN_WATER | {"IUI_pier"})],
            "insitu_": surface,
        }
        for prefix, sub in groups.items():
            if sub.empty:
                continue
            wide = (sub.pivot_table(index="date", columns="variable", values="value",
                                    aggfunc="median").add_prefix(prefix))
            daily = daily.join(wide, how="outer")
            print(f"  {prefix:11} {sub.station.nunique():2d} stations, {len(sub):6,} values")

        deep = d[(d.depth_m >= 60) & (d.depth_m <= 120) & (d.variable == "chlor_a")]
        if not deep.empty:
            daily = daily.join(
                deep.groupby("date").value.median().rename("insitu_chlor_a_dcm"), how="outer")

        # --- CTD structure: mixed layer, DCM, stratification
        # These are the physical state variables the bottle chemistry cannot supply. Surface
        # chlorophyll can fall while total biomass is unchanged simply because the DCM
        # deepened, so without DCM depth a satellite "decline" cannot be distinguished from
        # a redistribution. Cast dates are recovered from the Sea-Bird labels; see
        # derived.parse_cast_date.
        ctd_path = os.path.join(ROOT, "data", "processed", "nmp_ctd_profiles.parquet")
        if os.path.exists(ctd_path):
            pm = profile_metrics(pd.read_parquet(ctd_path))
            pm = pm[pm.date.notna()]
            if not pm.empty:
                agg = pm.groupby("date").agg(
                    ctd_mld_m=("mld_m", "median"),
                    ctd_dcm_depth_m=("dcm_depth_m", "median"),
                    ctd_dcm_prominence=("dcm_prominence", "median"),
                    ctd_strat_10_200=("strat_10_200", "median"),
                    ctd_sst=("sst_ctd", "median"),
                    ctd_sss=("sss_ctd", "median"),
                    ctd_n_casts=("cast", "size"))
                daily = daily.join(agg, how="outer")
                print(f"  ctd         {len(pm)} dated casts on {agg.index.nunique()} days")

        # --- biogeochemical indicators (N:P vs Redfield, chl:pheo health, AOU, light)
        # Computed for the open-water cohort AND the pooled series: the cohorts disagree,
        # and which one is used changes the answer, so both are available by name.
        for pfx in ("openwater_", "coastal_", "insitu_"):
            if any(c.startswith(pfx) for c in daily.columns):
                daily = daily.join(bottle_derived(daily, pfx), how="left")
        made = [c for c in daily.columns if c.endswith(
            ("_din", "_np_ratio", "_chl_health", "_aou", "_kd"))]
        print(f"  derived     {len(made)} biogeochemical indicators")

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

    # The VIIRS source archive has a 16-month hole: 517 missing granule-days, so observing days
    # fall to 96 in 2022 and 55 in 2023 against 191-263 in every other year. The gap is in the
    # archive, not the download. Flagged rather than filled, so any epoch comparison or
    # train/test split can exclude it deliberately instead of averaging over a quarter-sampled
    # period without noticing.
    daily["chl_archive_gap"] = (
        (daily.index >= pd.Timestamp("2022-06-01")) & (daily.index <= pd.Timestamp("2023-10-31")))

    default_name = "daily_analysis.parquet" if region == "Aqaba" else f"daily_{region}.parquet"
    out_path = out_path or os.path.join(ROOT, "data", "processed", default_name)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    daily.to_parquet(out_path)
    print(f"\nwrote {out_path}")
    print(f"  {len(daily):,} days  {daily.index.min():%Y-%m-%d} -> {daily.index.max():%Y-%m-%d}")
    print(f"  {daily.shape[1]} columns")
    return daily


if __name__ == "__main__":
    import sys
    build(region=sys.argv[1] if len(sys.argv) > 1 else DEFAULT_REGION)

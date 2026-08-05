"""Run the Aqaba test battery on any basin, so its findings can be falsified elsewhere.

``reports/aqaba_analysis.md`` established several things about the Gulf of Aqaba. Every one
of them was derived in a warm, ultra-narrow, ultra-oligotrophic sea, and none was tested
outside one. This module re-runs the same measurements on every region in
:mod:`aqaba_chl.regions` so each claim gets a verdict: generic, or Aqaba-specific.

The tests, and the Aqaba result each is being compared against:

    seasonality      how much variance a day-of-year climatology explains.
                     Aqaba: SST 91%, chlorophyll 28% — the predictor is far more
                     seasonal than the predictand, so seasonal co-variation is nearly
                     meaningless. Does that gap hold everywhere?

    decomposition    THE central test. Regress chlorophyll anomaly on SST anomaly and
                     split the covariance into between-year and within-year parts.
                     Aqaba: 86% between-year; within-year r = -0.07, not significant.
                     If that split is universal, no basin supports a daily model.

    tail_ratio       p95 / median chlorophyll. Aqaba's 8x against ~4x in wider seas is
                     consistent with land-adjacent pixel contamination in a narrow
                     basin. If the ratio tracks basin width across regions, it becomes a
                     screening rule computable from bathymetry alone.

    warming          SST trend. Aqaba: +0.27 degC/decade, 2-3x the global mean.

    coverage         share of days with any valid ocean-colour pixel — where a
                     satellite-only method is viable at all.

Hemisphere-agnostic by construction: the month-by-month decomposition is run for all
twelve months and the significant ones are reported, rather than assuming the northern
spring window that happened to matter in Aqaba. Peru is in the region set precisely to
catch a hemisphere assumption.
"""

from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd
import xarray as xr
from scipy import stats

from aqaba_chl.regions import REGIONS, width_km

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")

#: Degree Heating Weeks is built on a tropical coral climatology. Outside roughly +/-35 deg
#: it is not small but meaningless, and must never be compared across that boundary.
TROPICAL_LAT = 35.0


def _stack(paths: list[str], var: str) -> xr.DataArray | None:
    """Concatenate yearly/monthly files on time, tolerating a bad file."""
    sets = []
    for p in paths:
        try:
            d = xr.open_dataset(p)
            if var in d:
                sets.append(d[var])
        except Exception as exc:                      # noqa: BLE001 - reported, not hidden
            print(f"    skip {os.path.basename(p)}: {str(exc)[:60]}")
    if not sets:
        return None
    da = xr.concat(sets, dim="time").sortby("time")
    for extra in ("altitude", "zlev"):
        if extra in da.dims:
            da = da.isel({extra: 0}, drop=True)
    return da


def _daily(da: xr.DataArray, name: str) -> pd.DataFrame:
    """Daily basin mean plus the valid-pixel count that any honest census needs."""
    dims = [d for d in da.dims if d != "time"]
    out = pd.DataFrame({
        name: da.mean(dim=dims, skipna=True).to_series(),
        f"{name}_n": da.notnull().sum(dim=dims).to_series(),
    })
    out.index = pd.to_datetime(out.index).normalize()
    return out[~out.index.duplicated(keep="first")]


def _anomaly(df: pd.DataFrame, col: str) -> np.ndarray:
    """Residual from a 2-harmonic day-of-year climatology."""
    doy = df.index.dayofyear.values
    X = np.column_stack([np.ones(len(df)),
                         np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25),
                         np.sin(4 * np.pi * doy / 365.25), np.cos(4 * np.pi * doy / 365.25)])
    y = df[col].values
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return y - X @ beta


def _loyo_r2(df: pd.DataFrame, col: str) -> float:
    """Variance explained by a day-of-year climatology, scored on HELD-OUT years.

    In-sample R2 flatters a climatology badly; leave-one-year-out is the honest number
    and is what the Aqaba figures (SST 91%, chl 28%) were computed with.
    """
    y = df[col].values
    years = df.index.year.values
    doy = df.index.dayofyear.values
    X = np.column_stack([np.ones(len(df)),
                         np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25),
                         np.sin(4 * np.pi * doy / 365.25), np.cos(4 * np.pi * doy / 365.25)])
    pred = np.full(len(df), np.nan)
    for yr in np.unique(years):
        tr, te = years != yr, years == yr
        if tr.sum() < 60:
            continue
        beta, *_ = np.linalg.lstsq(X[tr], y[tr], rcond=None)
        pred[te] = X[te] @ beta
    m = np.isfinite(pred)
    if m.sum() < 60:
        return np.nan
    return float(1 - np.sum((y[m] - pred[m]) ** 2) / np.sum((y[m] - y[m].mean()) ** 2))


def analyse(region: str, min_pixels: int = 5) -> dict:
    """Run the whole battery on one region."""
    r = REGIONS[region]
    base = f"{RAW}/{region}"
    out: dict = {"region": region, "country": r["country"], "note": r["note"],
                 "width_km": round(width_km(region), 0)}

    # --- geometry
    bf = glob.glob(f"{base}/bathymetry/*.nc")
    if bf:
        b = xr.open_dataset(bf[0])
        v = next(iter(b.data_vars))
        dep = np.asarray(b[v].values, dtype=float)
        sea = dep[np.isfinite(dep) & (dep < 0)]
        out["depth_median_m"] = round(float(np.median(sea)), 0)
        out["depth_max_m"] = round(float(sea.min()), 0)
        out["shallower_than_80m_pct"] = round(100 * float((sea > -80).mean()), 1)
        b.close()

    # --- chlorophyll
    cf = sorted(glob.glob(f"{base}/chl/viirs_sq_*.nc"))
    chl = _stack(cf, "chlor_a")
    if chl is None:
        out["error"] = "no chlorophyll"
        return out
    vals = np.asarray(chl.values, dtype=float).ravel()
    vals = vals[np.isfinite(vals)]
    out["chl_median"] = round(float(np.median(vals)), 3)
    out["chl_p95"] = round(float(np.percentile(vals, 95)), 2)
    out["tail_ratio"] = round(float(np.percentile(vals, 95) / np.median(vals)), 1)

    cd = _daily(chl, "chl")
    cd = cd[cd.chl_n >= min_pixels]
    out["chl_days"] = len(cd)
    out["chl_years"] = int(cd.index.year.nunique()) if len(cd) else 0
    # coverage against every calendar day in the span actually downloaded
    if len(cd):
        span = (cd.index.max() - cd.index.min()).days + 1
        out["coverage_pct"] = round(100 * len(cd) / span, 1)
        out["px_median"] = int(cd.chl_n.median())

    # --- SST / heat stress
    wf = sorted(glob.glob(f"{base}/crw/*.nc"))
    sst = _stack(wf, "CRW_SST")
    if sst is not None:
        sd = _daily(sst, "sst")
        out["sst_median"] = round(float(sd.sst.median()), 1)
        mon = sd.groupby(sd.index.month).sst.mean()
        out["sst_seasonal_amp"] = round(float(mon.max() - mon.min()), 1)
        out["sst_warmest_month"] = int(mon.idxmax())
        out["clim_r2_sst"] = round(_loyo_r2(sd.dropna(subset=["sst"]), "sst"), 3)
        yr = sd.groupby(sd.index.year).sst.mean()
        yr = yr[(yr.index >= 1986) & (yr.index <= 2025)]
        # A "warming rate" from a handful of recent years is short-term variability, not
        # climate. Aqaba's +0.27 degC/decade rests on 40 years; anything under 25 is
        # withheld rather than reported with a caveat nobody would read.
        out["sst_years"] = int(len(yr))
        if len(yr) >= 25:
            sl, _, _, pp, _ = stats.linregress(yr.index, yr.values)
            out["warming_per_decade"] = round(sl * 10, 3)
            out["warming_p"] = float(f"{pp:.2g}")
            out["warming_years"] = len(yr)
        out["dhw_meaningful"] = bool(abs(r["lat_min"]) < TROPICAL_LAT
                                     and abs(r["lat_max"]) < TROPICAL_LAT)
    else:
        sd = None

    # --- seasonality of chlorophyll + THE decomposition
    # A day-of-year climatology fitted on 2-3 years is unstable and can score worse than
    # the mean; require enough years before reporting either it or the decomposition.
    if len(cd) > 200 and out.get("chl_years", 0) >= 5:
        cd["lchl"] = np.log10(cd.chl.clip(lower=1e-4))
        out["clim_r2_chl"] = round(_loyo_r2(cd, "lchl"), 3)
        mon = cd.groupby(cd.index.month).chl.median()
        out["chl_peak_month"] = int(mon.idxmax())
        out["chl_trough_month"] = int(mon.idxmin())
        out["chl_seasonal_amp_x"] = round(float(mon.max() / max(mon.min(), 1e-6)), 1)

    if sd is not None and len(cd) > 200 and out.get("chl_years", 0) >= 5:
        j = cd.join(sd, how="inner").dropna(subset=["lchl", "sst"])
        if len(j) > 150 and j.index.year.nunique() >= 5:
            j = j.assign(ca=_anomaly(j, "lchl"), sa=_anomaly(j, "sst"),
                         year=j.index.year, month=j.index.month)
            best = None
            for m in range(1, 13):
                s = j[j.month == m]
                if len(s) < 30 or s.year.nunique() < 4:
                    continue
                ym = s.groupby("year")[["sa", "ca"]].mean()
                if len(ym) < 4:
                    continue
                rb, pb = stats.pearsonr(ym.sa, ym.ca)
                sw = s.sa - s.groupby("year").sa.transform("mean")
                cw = s.ca - s.groupby("year").ca.transform("mean")
                rw, pw = stats.pearsonr(sw, cw)
                rec = {"month": m, "n_days": len(s), "n_years": len(ym),
                       "between_r": round(rb, 3), "between_p": round(pb, 4),
                       "within_r": round(rw, 3), "within_p": round(pw, 4)}
                if best is None or abs(rb) > abs(best["between_r"]):
                    best = rec
            if best:
                out["decomp_best_month"] = best
            # pooled over all months, for the inflation factor
            ymall = j.groupby("year")[["sa", "ca"]].mean()
            rp, _ = stats.pearsonr(j.sa, j.ca)
            swa = j.sa - j.groupby("year").sa.transform("mean")
            cwa = j.ca - j.groupby("year").ca.transform("mean")
            rwa, pwa = stats.pearsonr(swa, cwa)
            rba, pba = stats.pearsonr(ymall.sa, ymall.ca)
            out["decomp_all"] = {"pooled_r": round(rp, 3),
                                 "between_r": round(rba, 3), "between_p": round(pba, 4),
                                 "within_r": round(rwa, 3), "within_p": round(pwa, 4),
                                 "n_days": len(j), "n_years": len(ymall)}
    return out


def analyse_all(regions: list[str] | None = None) -> pd.DataFrame:
    rows = []
    for n in (regions or list(REGIONS)):
        print(f"  {n} ...", flush=True)
        try:
            rows.append(analyse(n))
        except Exception as exc:                      # noqa: BLE001 - recorded, not hidden
            print(f"    FAILED: {str(exc)[:120]}")
            rows.append({"region": n, "error": str(exc)[:120]})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    import sys
    df = analyse_all(sys.argv[1:] or None)
    os.makedirs(f"{ROOT}/data/processed", exist_ok=True)
    df.to_json(f"{ROOT}/data/processed/cross_region.json", orient="records", indent=1)
    cols = [c for c in ("region", "width_km", "depth_median_m", "chl_median", "tail_ratio",
                        "sst_median", "clim_r2_sst", "clim_r2_chl", "coverage_pct",
                        "warming_per_decade") if c in df.columns]
    print("\n" + df[cols].to_string(index=False))
    print(f"\nwrote {ROOT}/data/processed/cross_region.json")

"""Infer subsurface structure from surface-observable variables.

THE PROBLEM THIS EXISTS FOR
---------------------------
An ocean-colour sensor sees roughly one optical depth. In the Gulf of Aqaba the population
sits at 55-105 m depending on season, and measured DCM depth predicts satellite chlorophyll
at r = -0.295 (p = 0.03, deseasonalised). So when the satellite reports less chlorophyll,
two completely different things may have happened:

    the biomass declined            <- what a decline product is meant to detect
    the biomass moved deeper        <- indistinguishable from above, from space

Every satellite-only "decline" in this project is ambiguous between the two. This module
attacks that directly: predict where the deep chlorophyll maximum IS, using only variables
an operational system would actually have.

WHAT IS AND IS NOT A LEGITIMATE TARGET
--------------------------------------
CTD fluorescence gain and calibration changed repeatedly across the 2004-2018 archive:
per-cast maxima span 166x between the 5th and 95th percentile. Absolute or depth-integrated
chlorophyll is therefore NOT comparable between casts and is not a target here, despite
being the most useful quantity in principle. Only scale-free or physically-calibrated
quantities survive:

    dcm_depth_m      depth of the fluorescence maximum. An argmax, so invariant to gain.
    dcm_prominence   peak divided by the near-surface value of the SAME cast. Scale-free.
    mld_m            from temperature, physically calibrated, unaffected by the above.

PREDICTORS ARE SURFACE-ONLY, BY CONSTRUCTION
--------------------------------------------
Nothing measured by the cast itself may be a predictor. ctd_sst, ctd_mld_m and
ctd_strat_10_200 all come from the very profile being predicted; using them would both leak
the answer and defeat the point, which is to infer structure WITHOUT a ship. Predictors are
restricted to satellite and reanalysis fields plus the calendar.

THE BAR IS THE CLIMATOLOGY, NOT ZERO
------------------------------------
DCM depth has a strong seasonal cycle -- roughly 105 m in January, 55 m in March, 94 m in
July. A model that learns only that cycle has learned nothing operationally useful, and
would still post a respectable R2 against the mean. This is the same trap that produced the
project's original "April R2 = 27.7%" headline. So every model here is scored against a
day-of-year climatology baseline, on HELD-OUT YEARS, and a model that fails to beat it is
reported as a failure.

Validation is leave-one-year-out, never a random split: casts from one cruise are hours
apart and share weather, so a random split leaks almost perfectly.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from aqaba_chl.derived import profile_metrics

#: Predictors an operational system could actually obtain. Satellite + reanalysis only.
SURFACE_PREDICTORS = [
    "chl_sat_log", "crw_sst_mean", "sst_anom_mean",
    "sin_doy", "cos_doy", "sin_2doy", "cos_2doy",
]
WIND_PREDICTORS = ["wind_speed_mean", "wind_power_log", "wind_along_mean"]

#: Never allowed as predictors: measured by the same cast as the target.
LEAKY = {"ctd_sst", "ctd_mld_m", "ctd_strat_10_200", "ctd_dcm_depth_m",
         "ctd_dcm_prominence", "ctd_sss"}


def build_training_set(daily_path: str | None = None, sat_window_days: int = 4
                       ) -> pd.DataFrame:
    """One row per CTD cast: subsurface targets plus surface predictors.

    Satellite chlorophyll is matched within +/- ``sat_window_days`` because ocean colour on
    the exact cast day is often cloud-masked; the nearest valid composite within a few days
    is the same water. SST and wind are daily and gap-free, so they are matched exactly.
    """
    root = "/Users/khaled_saleh_kl1/MyStuff/All_Programming_Files/Ocean_Hackathon"
    d = pd.read_parquet(daily_path or f"{root}/data/processed/daily_analysis.parquet")
    d.index = pd.to_datetime(d.index)

    pm = profile_metrics()
    pm = pm[pm.date.notna()].copy()

    sat = d[["chl_sat_mean"]].dropna()
    rows = []
    for _, c in pm.iterrows():
        dt = c["date"]
        if dt not in d.index:
            continue
        day = d.loc[dt]
        w = sat.loc[dt - pd.Timedelta(days=sat_window_days):
                    dt + pd.Timedelta(days=sat_window_days)]
        chl = float(w.chl_sat_mean.mean()) if len(w) else np.nan
        doy = dt.dayofyear
        rows.append({
            "date": dt, "year": dt.year, "station": c["station"],
            # targets
            "dcm_depth_m": c.get("dcm_depth_m", np.nan),
            "dcm_prominence": c.get("dcm_prominence", np.nan),
            "mld_m": c.get("mld_m", np.nan),
            # surface predictors
            "chl_sat_log": np.log10(chl) if np.isfinite(chl) and chl > 0 else np.nan,
            "crw_sst_mean": day.get("crw_sst_mean", np.nan),
            "sst_anom_mean": day.get("sst_anom_mean", np.nan),
            "wind_speed_mean": day.get("wind_speed_mean", np.nan),
            "wind_along_mean": day.get("wind_along_mean", np.nan),
            "wind_power_log": (np.log10(day["wind_power_mean"])
                               if np.isfinite(day.get("wind_power_mean", np.nan))
                               and day.get("wind_power_mean", 0) > 0 else np.nan),
            "sin_doy": np.sin(2 * np.pi * doy / 365.25),
            "cos_doy": np.cos(2 * np.pi * doy / 365.25),
            "sin_2doy": np.sin(4 * np.pi * doy / 365.25),
            "cos_2doy": np.cos(4 * np.pi * doy / 365.25),
        })
    t = pd.DataFrame(rows)
    assert not (set(t.columns) & LEAKY), "a cast-measured variable leaked into predictors"
    return t


def _ridge(X, y, lam):
    """Ridge with an unpenalised intercept, standardised inside."""
    mu, sd = X.mean(0), X.std(0)
    sd = np.where(sd > 0, sd, 1.0)
    Z = (X - mu) / sd
    Z1 = np.column_stack([np.ones(len(Z)), Z])
    P = np.eye(Z1.shape[1]) * lam
    P[0, 0] = 0.0
    beta = np.linalg.solve(Z1.T @ Z1 + P, Z1.T @ y)
    return beta, mu, sd


def _ridge_predict(beta, mu, sd, X):
    Z = (X - mu) / sd
    return np.column_stack([np.ones(len(Z)), Z]) @ beta


def loyo(t: pd.DataFrame, target: str, predictors: list[str], lam: float = 1.0) -> dict:
    """Leave-one-year-out skill for a model, its climatology baseline, and the mean.

    Returns held-out R2 for each. ``skill_vs_clim`` is the only number that matters: the
    fraction of the climatology's remaining error the surface predictors remove.
    """
    cols = [c for c in predictors if c in t.columns]
    s = t.dropna(subset=[target] + cols).copy()
    if len(s) < 40 or s.year.nunique() < 5:
        return {"target": target, "n": len(s), "years": int(s.year.nunique()),
                "error": "insufficient"}

    clim_cols = [c for c in ("sin_doy", "cos_doy", "sin_2doy", "cos_2doy") if c in cols]
    y = s[target].values
    yrs = s.year.values
    pred_m = np.full(len(s), np.nan)
    pred_c = np.full(len(s), np.nan)

    for yr in np.unique(yrs):
        tr, te = yrs != yr, yrs == yr
        if tr.sum() < 30:
            continue
        b, mu, sd = _ridge(s.loc[tr, cols].values, y[tr], lam)
        pred_m[te] = _ridge_predict(b, mu, sd, s.loc[te, cols].values)
        if clim_cols:
            bc, muc, sdc = _ridge(s.loc[tr, clim_cols].values, y[tr], 1e-6)
            pred_c[te] = _ridge_predict(bc, muc, sdc, s.loc[te, clim_cols].values)
        else:
            pred_c[te] = y[tr].mean()

    ok = np.isfinite(pred_m) & np.isfinite(pred_c)
    if ok.sum() < 30:
        return {"target": target, "n": int(ok.sum()), "error": "too few held-out"}
    yy = y[ok]
    ss_tot = np.sum((yy - yy.mean()) ** 2)
    r2_m = 1 - np.sum((yy - pred_m[ok]) ** 2) / ss_tot
    r2_c = 1 - np.sum((yy - pred_c[ok]) ** 2) / ss_tot
    # fraction of the climatology's REMAINING error that the model removes
    sse_c = np.sum((yy - pred_c[ok]) ** 2)
    sse_m = np.sum((yy - pred_m[ok]) ** 2)
    return {"target": target, "n": int(ok.sum()), "years": int(s.year.nunique()),
            "n_predictors": len(cols),
            "r2_model": round(float(r2_m), 3), "r2_climatology": round(float(r2_c), 3),
            "skill_vs_clim": round(float(1 - sse_m / sse_c), 3),
            "rmse_model": round(float(np.sqrt(sse_m / ok.sum())), 1),
            "rmse_clim": round(float(np.sqrt(sse_c / ok.sum())), 1)}

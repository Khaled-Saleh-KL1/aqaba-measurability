"""Marine heatwave detection (Hobday et al. 2016) and chlorophyll response, all 23 basins.

Every previous cross-basin test in this project (``latitude_test.py``, ``cross_region.py``)
had n=23 -- one number per basin -- and lived at the edge of significance. Marine heatwave
EVENTS are the unit that turns that into hundreds of independent samples. This module:

  1. Detects MHW events per basin from daily CRW_SST against a day-of-year 90th-percentile
     climatology, fixed baseline 1991-2020, +/-5 day pooling window, >=5 consecutive days,
     events <=2 days apart merged (the standard Hobday definition).
  2. Composites the deseasonalised log10-chlorophyll anomaly from day -30 to +60 around
     every event onset that has any chlorophyll coverage at all (superposed epoch analysis),
     against a matched null built from random non-MHW, same-basin, same-calendar-month
     windows.
  3. Splits the composite by |lat|<45 vs high-latitude, and by nutrient regime
     (``reports/basin_covariates.csv``: macronutrient = exhausting, iron_hnlc = not).
  4. Reports what fraction of events are simply unobservable, which given VIIRS coverage
     of 2.6-31% and starting only in 2014, is most of them.

DATA HANDLING
-------------
11 of the 23 basins have CRW_SST at a 2-day stride for 1986-2022 (daily from 2023). Their
daily series is built by reindexing to a full daily calendar and LINEARLY INTERPOLATING the
missing days -- interpolation error was independently measured on the daily-native basins
at 0.064-0.096 degC RMS against a 2.2-2.6 degC signal SD, i.e. interpolation adds noise two
orders of magnitude smaller than the signal it is filling. This is stated, not hidden: it
means event START/END dates in strided basins can be off by up to 1 day, and very short
(5-6 day) events straddling the interpolated stretch are the ones most at risk of being an
artifact of the interpolation rather than the underlying (unobserved) daily field. Events are
NOT flagged individually as interpolated/native because the interpolated fraction is >0 for
every strided basin's entire record -- instead the per-basin qc block reports the
interpolated fraction and the basin's status is carried in the JSON so this can be filtered
downstream.

Chlorophyll (VIIRS) is NEVER interpolated -- gap-filling before a climatology fit inflates
seasonal R2 by ~1.7x (measured elsewhere in this project) and would equally bias an anomaly
composite. Only observed days (chl_n >= MIN_PIXELS) enter the deseasonalisation and the
composite; missing days are missing, both in the real composite and the null.
"""

from __future__ import annotations

import glob
import json
import os

import numpy as np
import pandas as pd
import xarray as xr
from scipy import stats

from aqaba_chl.cross_region import _anomaly, _daily, _stack
from aqaba_chl.regions import REGIONS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
COVAR_CSV = os.path.join(ROOT, "reports", "basin_covariates.csv")

BASELINE_START, BASELINE_END = 1991, 2020   # fixed 30-yr baseline, all basins, per Hobday 2016
CLIM_WINDOW = 5                              # +/- days pooled per day-of-year
CLIM_SMOOTH = 31                             # circular running-mean smoothing of clim/thresh
MIN_DURATION = 5                             # Hobday: event = >=5 consecutive days above p90
MAX_GAP = 2                                  # events <=2 days apart are merged into one
MIN_PIXELS = 5                               # chlorophyll: min valid pixels/day to count
LAG_MIN, LAG_MAX = -30, 60                   # SEA window relative to onset
NULL_ITER = 1000                             # null-composite bootstrap draws
BOOT_ITER = 1000                             # real-composite resample draws
NULL_BUFFER = 30                             # days a null anchor must sit clear of any MHW day
TROPICAL_LAT = 45.0                          # per task spec: |lat mid| < 45 = "tropical" group
MIN_EVENTS_YEAR = 1986                       # trend regression window
MIN_LAG_N = 5                                # per-lag minimum event count to report that lag


# --------------------------------------------------------------------------------------
# SST loading + interpolation
# --------------------------------------------------------------------------------------

def load_daily_sst(region: str) -> tuple[pd.Series, dict]:
    """Basin-mean daily CRW_SST, reindexed to a full calendar and linearly interpolated.

    Returns (series, qc) where qc records the interpolated fraction and basic sanity gates.
    """
    files = sorted(glob.glob(f"{RAW}/{region}/crw/*.nc"))
    da = _stack(files, "CRW_SST")
    if da is None:
        raise ValueError(f"{region}: no CRW_SST data")
    sd = _daily(da, "sst")
    native_n = len(sd)
    full_idx = pd.date_range(sd.index.min(), sd.index.max(), freq="D")
    s = sd["sst"].reindex(full_idx)
    n_missing_before = int(s.isna().sum())
    s = s.interpolate(method="linear", limit_direction="both")
    n_missing_after = int(s.isna().sum())

    qc = {
        "n_native_obs": native_n,
        "n_days_total": len(full_idx),
        "n_interpolated": n_missing_before,
        "interpolated_frac": round(n_missing_before / len(full_idx), 4),
        "n_still_missing": n_missing_after,
        "date_min": str(full_idx.min().date()),
        "date_max": str(full_idx.max().date()),
        "sst_min": round(float(s.min()), 2),
        "sst_max": round(float(s.max()), 2),
    }
    # Gate: physically implausible or degenerate fields
    qc["gate_ok"] = bool(
        n_missing_after == 0
        and -3.0 <= qc["sst_min"] <= 36.0
        and 0.0 <= qc["sst_max"] <= 40.0
        and s.std() > 0.05
    )
    return s, qc


# --------------------------------------------------------------------------------------
# Climatology, threshold, event detection (Hobday et al. 2016)
# --------------------------------------------------------------------------------------

def _circ_smooth(x: np.ndarray, win: int) -> np.ndarray:
    n = len(x)
    half = win // 2
    xi = np.concatenate([x[-half:], x, x[:half]])
    kernel = np.ones(win) / win
    return np.convolve(xi, kernel, mode="valid")


def climatology_threshold(s: pd.Series, baseline=(BASELINE_START, BASELINE_END),
                           window: int = CLIM_WINDOW, smooth: int = CLIM_SMOOTH,
                           pctl: float = 90.0) -> tuple[np.ndarray, np.ndarray, dict]:
    """Day-of-year (1..366) mean and 90th-pctl threshold, pooled +/-window days, baseline only."""
    b = s[(s.index.year >= baseline[0]) & (s.index.year <= baseline[1])]
    doy = b.index.dayofyear.values
    val = b.values
    clim = np.full(366, np.nan)
    thresh = np.full(366, np.nan)
    for d in range(1, 367):
        diff = np.abs(doy - d)
        diff = np.minimum(diff, 366 - diff)
        w = val[diff <= window]
        if len(w) >= 10:
            clim[d - 1] = np.mean(w)
            thresh[d - 1] = np.percentile(w, pctl)
    # fill any sparse slot (e.g. Feb-29 pooled from few leap years) by interpolation
    for arr in (clim, thresh):
        nanmask = np.isnan(arr)
        if nanmask.any() and not nanmask.all():
            idx = np.arange(366)
            arr[nanmask] = np.interp(idx[nanmask], idx[~nanmask], arr[~nanmask],
                                      period=366)
    clim = _circ_smooth(clim, smooth)
    thresh = _circ_smooth(thresh, smooth)
    qc = {"baseline_years": f"{baseline[0]}-{baseline[1]}", "baseline_n_obs": len(b)}
    return clim, thresh, qc


def detect_events(s: pd.Series, clim: np.ndarray, thresh: np.ndarray,
                   min_duration: int = MIN_DURATION, max_gap: int = MAX_GAP) -> list[dict]:
    """Hobday et al. 2016 MHW events: run >=min_duration days above threshold, gaps <=max_gap merged."""
    doy = s.index.dayofyear.values - 1
    doy = np.clip(doy, 0, 365)
    c = clim[doy]
    th = thresh[doy]
    hot = s.values > th

    # runs of hot days
    runs = []
    i = 0
    n = len(hot)
    while i < n:
        if hot[i]:
            j = i
            while j < n and hot[j]:
                j += 1
            runs.append([i, j - 1])   # inclusive indices
            i = j
        else:
            i += 1
    runs = [r for r in runs if (r[1] - r[0] + 1) >= min_duration]

    # merge runs separated by <= max_gap days
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] - 1 <= max_gap:
            merged[-1][1] = r[1]
        else:
            merged.append(list(r))

    events = []
    dates = s.index
    for a, b_ in merged:
        seg_sst = s.values[a:b_ + 1]
        seg_clim = c[a:b_ + 1]
        inten = seg_sst - seg_clim
        events.append({
            "onset": str(dates[a].date()),
            "end": str(dates[b_].date()),
            "onset_month": int(dates[a].month),
            "duration_days": int(b_ - a + 1),
            "mean_intensity": round(float(np.mean(inten)), 3),
            "max_intensity": round(float(np.max(inten)), 3),
            "mean_sst": round(float(np.mean(seg_sst)), 2),
            "onset_year": int(dates[a].year),
            "_onset_idx": a,   # kept for internal use, stripped before JSON
        })
    return events


def basin_mhw(region: str) -> dict:
    s, sst_qc = load_daily_sst(region)
    clim, thresh, clim_qc = climatology_threshold(s)
    events = detect_events(s, clim, thresh)

    out = {"region": region, "sst_qc": sst_qc, "clim_qc": clim_qc, "n_events": len(events)}
    if not events:
        out["events"] = []
        return out

    durs = np.array([e["duration_days"] for e in events])
    meanI = np.array([e["mean_intensity"] for e in events])
    maxI = np.array([e["max_intensity"] for e in events])
    total_days = int(durs.sum())
    n_years = s.index.year.max() - s.index.year.min() + 1

    out.update({
        "mean_duration_days": round(float(durs.mean()), 2),
        "max_duration_days": int(durs.max()),
        "mean_intensity_degC": round(float(meanI.mean()), 3),
        "mean_max_intensity_degC": round(float(maxI.mean()), 3),
        "max_intensity_degC": round(float(maxI.max()), 3),
        "total_heatwave_days": total_days,
        "record_years": int(n_years),
        "heatwave_days_per_decade": round(10 * total_days / n_years, 1),
    })

    # trend: annual heatwave-day count vs year (full, gap-free calendar so every year present)
    ann = pd.Series(0, index=range(int(s.index.year.min()), int(s.index.year.max()) + 1))
    for e in events:
        y = e["onset_year"]
        if y in ann.index:
            ann.loc[y] += e["duration_days"]
    sl, icpt, r, p, se = stats.linregress(ann.index.values, ann.values)
    out["trend_days_per_decade"] = round(sl * 10, 3)
    out["trend_p"] = float(f"{p:.3g}")
    out["trend_n_years"] = len(ann)

    ann_n = pd.Series(0, index=ann.index)
    for e in events:
        y = e["onset_year"]
        if y in ann_n.index:
            ann_n.loc[y] += 1
    sl2, _, r2, p2, _ = stats.linregress(ann_n.index.values, ann_n.values)
    out["trend_events_per_decade"] = round(sl2 * 10, 3)
    out["trend_events_p"] = float(f"{p2:.3g}")

    out["events"] = [{k: v for k, v in e.items() if k != "_onset_idx"} for e in events]
    out["_events_internal"] = events   # keep onset idx for SEA step; stripped later
    out["_sst_series"] = s
    return out


# --------------------------------------------------------------------------------------
# Chlorophyll: daily deseasonalised anomaly
# --------------------------------------------------------------------------------------

def load_daily_chl_anomaly(region: str, min_pixels: int = MIN_PIXELS) -> tuple[pd.Series, dict]:
    files = sorted(glob.glob(f"{RAW}/{region}/chl/viirs_sq_*.nc"))
    chl = _stack(files, "chlor_a")
    if chl is None:
        return pd.Series(dtype=float), {"error": "no chlorophyll data"}
    cd = _daily(chl, "chl")
    cd = cd[cd.chl_n >= min_pixels].copy()
    span = (cd.index.max() - cd.index.min()).days + 1 if len(cd) else 0
    qc = {
        "n_days_observed": len(cd),
        "record_span_days": span,
        "coverage_pct": round(100 * len(cd) / span, 2) if span else 0.0,
        "date_min": str(cd.index.min().date()) if len(cd) else None,
        "date_max": str(cd.index.max().date()) if len(cd) else None,
    }
    if len(cd) < 150 or cd.index.year.nunique() < 3:
        return pd.Series(dtype=float), qc
    cd["lchl"] = np.log10(cd.chl.clip(lower=1e-4))
    anom = _anomaly(cd, "lchl")
    ser = pd.Series(anom, index=cd.index).sort_index()
    ser = ser[~ser.index.duplicated(keep="first")]
    return ser, qc


# --------------------------------------------------------------------------------------
# Superposed epoch analysis: real composite + matched null
# --------------------------------------------------------------------------------------

LAGS = np.arange(LAG_MIN, LAG_MAX + 1)


def _event_lag_matrix(onset_dates: list[pd.Timestamp], chl_anom: pd.Series) -> np.ndarray:
    """(n_events, n_lags) matrix of chl anomaly values at each lag; NaN where unobserved."""
    idx = chl_anom.index
    lookup = pd.Series(chl_anom.values, index=idx)
    mat = np.full((len(onset_dates), len(LAGS)), np.nan)
    for i, t0 in enumerate(onset_dates):
        want = t0 + pd.to_timedelta(LAGS, unit="D")
        mat[i, :] = lookup.reindex(want).values
    return mat


def superposed_epoch(events: list[dict], chl_anom: pd.Series) -> dict:
    """Real MHW composite for one basin's events against its own chlorophyll series."""
    if chl_anom.empty or not events:
        return {"n_events_total": len(events), "n_events_observed": 0}

    onsets = [pd.Timestamp(e["onset"]) for e in events]
    mat = _event_lag_matrix(onsets, chl_anom)
    has_obs = np.isfinite(mat).any(axis=1)
    n_observed = int(has_obs.sum())
    return {
        "n_events_total": len(events),
        "n_events_observed": n_observed,
        "matrix": mat,            # kept internal; consumed by pool step
        "onsets": onsets,
        "has_obs": has_obs,
    }


def build_null_anchors(basin_events: list[dict], chl_anom: pd.Series, rng: np.random.Generator,
                        buffer: int = NULL_BUFFER) -> pd.Series:
    """Random non-MHW day pool, keyed by month, clear of any real MHW event by `buffer` days."""
    if chl_anom.empty:
        return pd.Series(dtype=object)
    bad = np.zeros(len(chl_anom.index), dtype=bool)
    idx = chl_anom.index
    for e in basin_events:
        on, off = pd.Timestamp(e["onset"]), pd.Timestamp(e["end"])
        lo, hi = on - pd.Timedelta(days=buffer), off + pd.Timedelta(days=buffer)
        bad |= (idx >= lo) & (idx <= hi)
    clean = idx[~bad]
    return pd.Series(clean.month.values, index=clean)   # value = month, for matched sampling


def pool_and_composite(all_events: list[tuple[str, dict]], chl_by_basin: dict[str, pd.Series],
                        seed: int = 0) -> dict:
    """Pool events (optionally pre-filtered to a subset) into one composite + null + bootstrap CI.

    `all_events` is a list of (region, event_dict) tuples.
    """
    rng = np.random.default_rng(seed)
    rows, onset_months, basins = [], [], []
    for region, e in all_events:
        chl = chl_by_basin.get(region)
        if chl is None or chl.empty:
            continue
        t0 = pd.Timestamp(e["onset"])
        want = t0 + pd.to_timedelta(LAGS, unit="D")
        vals = chl.reindex(want).values
        rows.append(vals)
        onset_months.append(t0.month)
        basins.append(region)

    n_total = len(all_events)
    if not rows:
        return {"n_events_total": n_total, "n_events_with_any_coverage": 0}

    mat = np.array(rows)                       # (n_candidate_events, n_lags)
    has_obs = np.isfinite(mat).any(axis=1)
    n_observed = int(has_obs.sum())
    mat_obs = mat[has_obs]
    months_obs = np.array(onset_months)[has_obs]
    basins_obs = np.array(basins)[has_obs]

    if n_observed == 0:
        return {"n_events_total": n_total, "n_events_with_any_coverage": 0}

    n_per_lag = np.isfinite(mat_obs).sum(axis=0)
    with np.errstate(invalid="ignore"):
        mean_curve = np.nanmean(mat_obs, axis=0)
    mean_curve = np.where(n_per_lag >= MIN_LAG_N, mean_curve, np.nan)

    # bootstrap CI on the real composite: resample EVENTS with replacement
    boot = np.full((BOOT_ITER, len(LAGS)), np.nan)
    for b in range(BOOT_ITER):
        pick = rng.integers(0, n_observed, n_observed)
        with np.errstate(invalid="ignore"):
            bm = np.nanmean(mat_obs[pick], axis=0)
        boot[b] = bm
    boot_lo = np.nanpercentile(boot, 2.5, axis=0)
    boot_hi = np.nanpercentile(boot, 97.5, axis=0)

    # matched null: per real observed event, draw a random non-MHW anchor in the SAME basin
    # and SAME calendar month, clear of any MHW day by NULL_BUFFER; repeat NULL_ITER times.
    anchor_pools: dict[str, pd.Series] = {}
    basin_event_lists: dict[str, list[dict]] = {}
    for region, e in all_events:
        basin_event_lists.setdefault(region, []).append(e)

    null_curves = np.full((NULL_ITER, len(LAGS)), np.nan)
    for it in range(NULL_ITER):
        draw_rows = []
        for i in range(n_observed):
            region = basins_obs[i]
            month = months_obs[i]
            chl = chl_by_basin.get(region)
            if chl is None or chl.empty:
                continue
            if region not in anchor_pools:
                anchor_pools[region] = build_null_anchors(basin_event_lists[region], chl, rng)
            pool = anchor_pools[region]
            cand = pool[pool == month]
            if len(cand) == 0:
                continue
            anchor = cand.index[rng.integers(0, len(cand))]
            want = anchor + pd.to_timedelta(LAGS, unit="D")
            draw_rows.append(chl.reindex(want).values)
        if draw_rows:
            dm = np.array(draw_rows)
            with np.errstate(invalid="ignore"):
                null_curves[it] = np.nanmean(dm, axis=0)

    null_lo = np.nanpercentile(null_curves, 2.5, axis=0)
    null_hi = np.nanpercentile(null_curves, 97.5, axis=0)
    null_median = np.nanmedian(null_curves, axis=0)

    # GLOBAL permutation test: does the whole post-onset curve deviate from the null-typical
    # shape more than a typical null realisation does? This is the number that actually
    # controls for multiple comparisons across 61 lags and their autocorrelation -- a single
    # lag poking outside a 95% band is expected by chance roughly 1 lag in 20.
    post = LAGS >= 0
    with np.errstate(invalid="ignore"):
        real_energy = np.nansum((mean_curve[post] - null_median[post]) ** 2)
        null_energy = np.nansum((null_curves[:, post] - null_median[post]) ** 2, axis=1)
    global_p = float((np.sum(null_energy >= real_energy) + 1) / (len(null_energy) + 1))

    # peak response: largest |mean_curve| at lag >= 0 (post-onset), among reportable lags
    post_mask = (LAGS >= 0) & np.isfinite(mean_curve)
    if post_mask.any():
        post_idx = np.where(post_mask)[0]
        peak_local = post_idx[np.argmax(np.abs(mean_curve[post_idx]))]
        peak_lag = int(LAGS[peak_local])
        peak_val = float(mean_curve[peak_local])
        peak_outside_null = bool(peak_val < null_lo[peak_local] or peak_val > null_hi[peak_local])
    else:
        peak_lag, peak_val, peak_local, peak_outside_null = None, None, None, False

    # recovery: first lag after the peak where the composite re-enters the null band
    recovery_lag = None
    if peak_local is not None:
        for k in range(peak_local + 1, len(LAGS)):
            if not np.isfinite(mean_curve[k]):
                continue
            if null_lo[k] <= mean_curve[k] <= null_hi[k]:
                recovery_lag = int(LAGS[k])
                break

    return {
        "n_events_total": n_total,
        "n_events_with_any_coverage": n_observed,
        "frac_unobservable": round(1 - n_observed / n_total, 4) if n_total else None,
        "lags": LAGS.tolist(),
        "n_per_lag": n_per_lag.tolist(),
        "mean_curve": [None if not np.isfinite(v) else round(float(v), 5) for v in mean_curve],
        "boot_lo": [None if not np.isfinite(v) else round(float(v), 5) for v in boot_lo],
        "boot_hi": [None if not np.isfinite(v) else round(float(v), 5) for v in boot_hi],
        "null_lo": [None if not np.isfinite(v) else round(float(v), 5) for v in null_lo],
        "null_hi": [None if not np.isfinite(v) else round(float(v), 5) for v in null_hi],
        "null_median": [None if not np.isfinite(v) else round(float(v), 5) for v in null_median],
        "peak_lag_days": peak_lag,
        "peak_value_log10chl": None if peak_val is None else round(peak_val, 5),
        "peak_outside_null_band": peak_outside_null,
        "recovery_lag_days": recovery_lag,
        "global_permutation_p": round(global_p, 4),
        "global_permutation_note": ("fraction of null-composite curves (same n events, same "
                                     "basin/month matching) whose SUMMED SQUARED DEVIATION "
                                     "from the null median, over lags 0..60, equals or "
                                     "exceeds the real composite's -- the multiple-comparison-"
                                     "aware test for whether the whole post-onset curve is "
                                     "unusual, not just its single most extreme lag."),
    }


# --------------------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------------------

def _fdr_bh(pvals: list[float]) -> list[float]:
    """Benjamini-Hochberg FDR-adjusted p-values."""
    p = np.array(pvals, dtype=float)
    n = len(p)
    order = np.argsort(p)
    ranked = p[order] * n / (np.arange(n) + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.clip(ranked, 0, 1)
    return out.tolist()


def run(regions: list[str] | None = None, seed: int = 0) -> dict:
    names = regions or list(REGIONS)
    covar = pd.read_csv(COVAR_CSV).set_index("basin_name")

    basins: dict[str, dict] = {}
    chl_by_basin: dict[str, pd.Series] = {}
    chl_qc_by_basin: dict[str, dict] = {}
    all_events: list[tuple[str, dict]] = []

    print("=== detecting MHW events per basin ===")
    for name in names:
        print(f"  {name} ...", flush=True)
        b = basin_mhw(name)
        basins[name] = b
        for e in b.get("_events_internal", []):
            all_events.append((name, e))
        chl, chl_qc = load_daily_chl_anomaly(name)
        chl_by_basin[name] = chl
        chl_qc_by_basin[name] = chl_qc
        print(f"    events={b['n_events']}  chl_days={chl_qc.get('n_days_observed', 0)}"
              f"  coverage={chl_qc.get('coverage_pct', 0)}%")

    total_events = len(all_events)
    print(f"\ntotal MHW events across {len(names)} basins: {total_events}")

    print("=== pooled composite (all basins) ===")
    pooled = pool_and_composite(all_events, chl_by_basin, seed=seed)

    # -------- group splits --------
    mid_lat = {n: (REGIONS[n]["lat_min"] + REGIONS[n]["lat_max"]) / 2 for n in names}
    tropical_names = {n for n in names if abs(mid_lat[n]) < TROPICAL_LAT}
    highlat_names = {n for n in names if abs(mid_lat[n]) >= TROPICAL_LAT}

    regime = {n: (covar.loc[n, "regime_call"] if n in covar.index else "unknown") for n in names}
    exhausting_names = {n for n in names if regime[n] == "macronutrient"}
    hnlc_names = {n for n in names if regime[n] == "iron_hnlc"}

    print("=== group composites ===")
    grp_tropical = pool_and_composite([(r, e) for r, e in all_events if r in tropical_names],
                                       chl_by_basin, seed=seed + 1)
    grp_highlat = pool_and_composite([(r, e) for r, e in all_events if r in highlat_names],
                                      chl_by_basin, seed=seed + 2)
    grp_exhausting = pool_and_composite([(r, e) for r, e in all_events if r in exhausting_names],
                                         chl_by_basin, seed=seed + 3)
    grp_hnlc = pool_and_composite([(r, e) for r, e in all_events if r in hnlc_names],
                                   chl_by_basin, seed=seed + 4)

    # FDR across the four group-split tests (tropical/high-lat/exhausting/hnlc are the
    # a-priori comparisons in item 3; the pooled all-basin test is the primary hypothesis
    # and is reported unadjusted, on its own).
    group_labels = ["tropical_lt45", "high_latitude_ge45", "nutrient_exhausting",
                     "iron_hnlc_not_exhausting"]
    group_results = [grp_tropical, grp_highlat, grp_exhausting, grp_hnlc]
    group_ps = [g.get("global_permutation_p") for g in group_results]
    if all(p is not None for p in group_ps):
        gq = _fdr_bh(group_ps)
        for g, q in zip(group_results, gq):
            g["global_permutation_q_fdr"] = round(float(q), 4)

    # -------- honest accounting --------
    viirs_era_events = [(r, e) for r, e in all_events
                         if chl_by_basin.get(r) is not None and not chl_by_basin[r].empty
                         and chl_by_basin[r].index.min() - pd.Timedelta(days=LAG_MIN) <= pd.Timestamp(e["onset"]) <= chl_by_basin[r].index.max() - pd.Timedelta(days=LAG_MAX)]
    viirs_era_pooled = pool_and_composite(viirs_era_events, chl_by_basin, seed=seed + 5)

    # -------- trend across basins, FDR-corrected --------
    trend_rows = []
    for n in names:
        b = basins[n]
        if "trend_p" in b:
            trend_rows.append({"region": n, "slope_days_per_decade": b["trend_days_per_decade"],
                                "p": b["trend_p"], "n_events": b["n_events"]})
    if trend_rows:
        qvals = _fdr_bh([r["p"] for r in trend_rows])
        for r, q in zip(trend_rows, qvals):
            r["q_fdr"] = round(float(q), 4)

    out = {
        "meta": {
            "baseline_period": f"{BASELINE_START}-{BASELINE_END}",
            "climatology_window_days": CLIM_WINDOW,
            "climatology_smooth_days": CLIM_SMOOTH,
            "min_duration_days": MIN_DURATION,
            "max_gap_days": MAX_GAP,
            "threshold_percentile": 90,
            "min_chl_pixels_per_day": MIN_PIXELS,
            "sea_lag_range_days": [LAG_MIN, LAG_MAX],
            "null_iterations": NULL_ITER,
            "bootstrap_iterations": BOOT_ITER,
            "null_buffer_days": NULL_BUFFER,
            "tropical_lat_threshold": TROPICAL_LAT,
            "min_events_per_lag_to_report": MIN_LAG_N,
            "n_basins": len(names),
            "interpolation_note": ("11 of 23 basins have CRW_SST at 2-day stride 1986-2022 "
                                    "(daily 2023-2025); reindexed to daily and linearly "
                                    "interpolated. Measured interpolation error 0.064-0.096 "
                                    "degC RMS vs 2.2-2.6 degC signal SD on the daily-native "
                                    "basins used as ground truth."),
        },
        "basins": {
            n: {k: v for k, v in b.items() if not k.startswith("_")}
            for n, b in basins.items()
        },
        "chl_coverage": chl_qc_by_basin,
        "trend_table": trend_rows,
        "total_events_all_basins": total_events,
        "composite": {
            "pooled_all_basins": pooled,
            "viirs_era_only": {**viirs_era_pooled, "n_events_pre_viirs_excluded":
                                total_events - len(viirs_era_events)},
            "tropical_lt45": {**grp_tropical, "n_basins": len(tropical_names),
                               "basins": sorted(tropical_names)},
            "high_latitude_ge45": {**grp_highlat, "n_basins": len(highlat_names),
                                    "basins": sorted(highlat_names)},
            "nutrient_exhausting": {**grp_exhausting, "n_basins": len(exhausting_names),
                                     "basins": sorted(exhausting_names)},
            "iron_hnlc_not_exhausting": {**grp_hnlc, "n_basins": len(hnlc_names),
                                          "basins": sorted(hnlc_names)},
        },
        "honest_accounting": {
            "total_mhw_events_full_record": total_events,
            "events_observed_any_chl_pooled": pooled.get("n_events_with_any_coverage"),
            "frac_unobservable_pooled": pooled.get("frac_unobservable"),
            "events_with_onset_in_viirs_era": len(viirs_era_events),
            "frac_events_pre_viirs_era": round(1 - len(viirs_era_events) / total_events, 4)
                                          if total_events else None,
            "events_observed_within_viirs_era": viirs_era_pooled.get("n_events_with_any_coverage"),
            "frac_unobservable_within_viirs_era": viirs_era_pooled.get("frac_unobservable"),
        },
    }
    return out


if __name__ == "__main__":
    import sys
    result = run(sys.argv[1:] or None)
    outpath = f"{ROOT}/data/processed/mhw_analysis.json"
    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    with open(outpath, "w") as f:
        json.dump(result, f, indent=1, default=str)
    print(f"\nwrote {outpath}")

"""Does the SST-chlorophyll relationship really reverse sign with latitude?

``reports/cross_region_analysis.md`` reported that warm years mean LESS chlorophyll in the
tropics and MORE above about 55 deg. The claim rested on twelve basins, of which exactly two
sat above 55 deg and neither reached p < 0.05, and on three methodological shortcuts that
each inflate confidence. This module removes all three and adds a control that can falsify
the claim outright.

WHAT WAS WRONG, AND WHAT REPLACES IT
------------------------------------
1. MONTH-SELECTION BIAS. The headline per basin was the best of twelve monthly correlations,
   reported with the p-value of a single test. Searching twelve and keeping the winner makes
   a p of 0.05 worth roughly 0.4. Replaced by three statistics, none of which involves a
   choice made after seeing the data:
       - every month reported, never just the winner
       - a POOLED all-month correlation, which selects nothing
       - a PERMUTATION p-value for the max-|r| statistic, which prices in the search by
         rebuilding the same max over shuffled years
2. NO MULTIPLE-TESTING CORRECTION ACROSS BASINS. Twelve basins screened at p < 0.05 yield
   about one false positive by construction. Benjamini-Hochberg FDR is now applied across
   the basin family, and across the full basin x month grid.
3. SEASONAL ALIASING -- the confound that could explain the whole finding. Above 60 deg,
   ocean colour exists only in the lit months, so a high-latitude "annual mean anomaly" is
   really a GROWING-SEASON mean, while a tropical one is genuinely year-round. Those are
   different quantities, and a sign difference between two different quantities is not
   physics. Three controls, in increasing severity:

       coverage profile   how concentrated each basin's observations are in its warm season
       common window      every basin restricted to its OWN warmest quarter, so the same
                          quantity is compared everywhere
       CALENDAR TRANSPLANT  the decisive one. Impose a polar basin's observation calendar on
                          a tropical basin and recompute. If the tropical sign FLIPS under
                          polar-like sampling, the latitude result is an artefact of when
                          the satellite can see. If it survives, aliasing is ruled out as
                          the sole explanation.

The transplant is designed to be able to destroy the finding. That is the point of running it.
"""

from __future__ import annotations

import glob
import json
import os

import numpy as np
import pandas as pd
from scipy import stats

from aqaba_chl.cross_region import RAW, _anomaly, _daily, _stack
from aqaba_chl.regions import REGIONS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(ROOT, "data", "processed")

MIN_PIXELS = 5          # valid ocean-colour pixels for a day to count
MIN_DAYS_MONTH = 20     # days in a (basin, month) cell before it is correlated
MIN_YEARS = 5           # distinct years before a between-year correlation is computed
MIN_DAYS_YEAR = 3       # days in one month-year before that year becomes a between-year point
N_PERM = 2000


def fdr(p):
    """Benjamini-Hochberg adjusted p-values."""
    p = np.asarray(p, dtype=float)
    ok = np.isfinite(p)
    out = np.full(p.shape, np.nan)
    q = p[ok]
    if q.size == 0:
        return out
    o = np.argsort(q)
    adj = np.minimum.accumulate((q[o] * q.size / (np.arange(q.size) + 1))[::-1])[::-1]
    back = np.empty_like(adj)
    back[o] = np.clip(adj, 0, 1)
    out[ok] = back
    return out


def _r(x, y):
    """Pearson r without scipy's per-call overhead; NaN if degenerate."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    x = x - x.mean()
    y = y - y.mean()
    d = np.sqrt((x * x).sum() * (y * y).sum())
    return float((x * y).sum() / d) if d > 0 else np.nan


def basin_series(region: str) -> pd.DataFrame | None:
    """Daily deseasonalised chlorophyll and SST anomalies for one basin."""
    chl = _stack(sorted(glob.glob(f"{RAW}/{region}/chl/viirs_sq_*.nc")), "chlor_a")
    sst = _stack(sorted(glob.glob(f"{RAW}/{region}/crw/*.nc")), "CRW_SST")
    if chl is None or sst is None:
        return None
    cd = _daily(chl, "chl")
    cd = cd[cd.chl_n >= MIN_PIXELS]
    if len(cd) < 100:
        return None
    cd["lchl"] = np.log10(cd.chl.clip(lower=1e-4))
    sd = _daily(sst, "sst")
    j = cd.join(sd, how="inner").dropna(subset=["lchl", "sst"])
    if len(j) < 100 or j.index.year.nunique() < MIN_YEARS:
        return None
    # Anomalies are taken against each basin's OWN day-of-year climatology, so a basin that
    # is only ever seen in summer still has its summer mean removed. That is what makes the
    # aliasing question subtle: deseasonalising does not by itself equalise the quantities.
    return j.assign(ca=_anomaly(j, "lchl"), sa=_anomaly(j, "sst"),
                    year=j.index.year, month=j.index.month)


def _annual(sub: pd.DataFrame) -> pd.DataFrame:
    """Per-year means, keeping only years with enough days to mean anything."""
    n = sub.groupby("year").size()
    keep = n[n >= MIN_DAYS_YEAR].index
    return sub[sub.year.isin(keep)].groupby("year")[["sa", "ca"]].mean()


def month_table(j: pd.DataFrame) -> pd.DataFrame:
    """Between-year and within-year correlation for EVERY month, not the best one."""
    rows = []
    for m in range(1, 13):
        s = j[j.month == m]
        if len(s) < MIN_DAYS_MONTH:
            continue
        ym = _annual(s)
        if len(ym) < MIN_YEARS:
            continue
        rb, pb = stats.pearsonr(ym.sa, ym.ca)
        sw = s.sa - s.groupby("year").sa.transform("mean")
        cw = s.ca - s.groupby("year").ca.transform("mean")
        rw, pw = stats.pearsonr(sw, cw)
        rows.append({"month": m, "n_days": len(s), "n_years": len(ym),
                     "between_r": rb, "between_p": pb, "within_r": rw, "within_p": pw})
    return pd.DataFrame(rows)


def pooled(j: pd.DataFrame) -> dict:
    """All-month between-year correlation. Selects nothing, so it needs no correction."""
    ym = _annual(j)
    if len(ym) < MIN_YEARS:
        return {}
    rb, pb = stats.pearsonr(ym.sa, ym.ca)
    sw = j.sa - j.groupby("year").sa.transform("mean")
    cw = j.ca - j.groupby("year").ca.transform("mean")
    rw, pw = stats.pearsonr(sw, cw)
    return {"pooled_between_r": rb, "pooled_between_p": pb,
            "pooled_within_r": rw, "pooled_within_p": pw, "pooled_years": len(ym)}


def perm_max(j: pd.DataFrame, n_perm: int = N_PERM, seed: int = 0) -> dict:
    """Permutation p-value for the best-of-twelve-months statistic.

    The null is "chlorophyll anomalies bear no relation to SST anomalies ACROSS years". Year
    labels are permuted as a block, so each year's SST keeps its internal structure and its
    correlation across months, and only the pairing between SST-years and chlorophyll-years
    is destroyed. Rebuilding max|r| over all twelve months inside every permutation is what
    prices in the search: the observed max is compared against the distribution of maxima,
    not against the distribution of a single correlation.
    """
    per_month = {}
    for m in range(1, 13):
        s = j[j.month == m]
        if len(s) < MIN_DAYS_MONTH:
            continue
        ym = _annual(s)
        if len(ym) >= MIN_YEARS:
            per_month[m] = ym
    if not per_month:
        return {}
    obs = {m: abs(_r(v.sa, v.ca)) for m, v in per_month.items()}
    obs_month = max(obs, key=obs.get)
    obs_max = obs[obs_month]

    years = sorted(set().union(*[set(v.index) for v in per_month.values()]))
    rng = np.random.default_rng(seed)
    null = np.empty(n_perm)
    for i in range(n_perm):
        mapping = dict(zip(years, rng.permutation(years)))
        best = 0.0
        for v in per_month.values():
            tgt = [mapping[y] for y in v.index]
            ca = v.ca.reindex(tgt)
            ok = ca.notna().values
            if ok.sum() >= MIN_YEARS:
                rr = abs(_r(v.sa.values[ok], ca.values[ok]))
                if np.isfinite(rr) and rr > best:
                    best = rr
        null[i] = best
    p = float((null >= obs_max).sum() + 1) / (n_perm + 1)
    return {"best_month": int(obs_month), "best_abs_r": float(obs_max),
            "best_signed_r": float(_r(per_month[obs_month].sa, per_month[obs_month].ca)),
            "perm_p": p, "naive_p": float(stats.pearsonr(
                per_month[obs_month].sa, per_month[obs_month].ca)[1])}


def coverage_profile(j: pd.DataFrame) -> dict:
    """How concentrated the observations are, and in which months."""
    by_m = j.groupby("month").size()
    frac = (by_m / by_m.sum()).reindex(range(1, 13), fill_value=0.0)
    sst_clim = j.groupby("month").sst.mean().reindex(range(1, 13))
    # "Warm quarter" is defined per basin from its own SST climatology rather than by
    # hemisphere, so no hemisphere is hard-coded and Peru is handled like everywhere else.
    warm = list(sst_clim.nlargest(3).index) if sst_clim.notna().sum() >= 6 else []
    return {"month_frac": {int(k): round(float(v), 4) for k, v in frac.items()},
            "warm_quarter": [int(m) for m in warm],
            "warm_quarter_obs_frac": round(float(frac[warm].sum()), 3) if warm else np.nan,
            "months_observed": int((by_m >= MIN_DAYS_MONTH).sum()),
            "n_days": int(len(j))}


def common_window(j: pd.DataFrame, warm: list[int]) -> dict:
    """Between-year correlation restricted to the basin's own warmest quarter.

    Every basin then contributes the SAME KIND of quantity -- a warm-season mean -- so a
    latitude pattern that survives here cannot be explained by the tropics being observed
    year-round while the Arctic is observed only in summer.
    """
    if not warm:
        return {}
    s = j[j.month.isin(warm)]
    ym = _annual(s)
    if len(ym) < MIN_YEARS:
        return {}
    rb, pb = stats.pearsonr(ym.sa, ym.ca)
    return {"warm_between_r": rb, "warm_between_p": pb, "warm_years": len(ym),
            "warm_days": len(s)}


def transplant(recipient: pd.DataFrame, donor_months: list[int]) -> dict:
    """Recompute a basin's correlation while it is only allowed to see the donor's months.

    THE falsification test. If the tropical sign is really an artefact of year-round
    observation, forcing a tropical basin onto an Arctic viewing calendar should flip it.
    """
    s = recipient[recipient.month.isin(donor_months)]
    if len(s) < MIN_DAYS_MONTH:
        return {}
    ym = _annual(s)
    if len(ym) < MIN_YEARS:
        return {}
    rb, pb = stats.pearsonr(ym.sa, ym.ca)
    return {"r": rb, "p": pb, "n_years": len(ym), "n_days": len(s)}


def sampling_profile(j: pd.DataFrame) -> dict:
    """How many days a basin actually contributes, per year and per calendar month."""
    per_year = j.groupby("year").size()
    per_ym = j.groupby(["year", "month"]).size()
    med_month = per_ym.groupby("month").median().reindex(range(1, 13), fill_value=0)
    return {"per_year_counts": per_year.tolist(),
            "median_month_counts": {int(m): int(v) for m, v in med_month.items()},
            "total": int(len(j))}


def rarefy(recipient: pd.DataFrame, profile: dict, mode: str = "count",
           n_iter: int = 500, seed: int = 0) -> dict:
    """Thin a well-sampled basin down to a sparse basin's sampling, repeatedly.

    High-latitude basins rest on far fewer valid days than tropical ones, so a fair
    objection is that their positive correlations are just what sparse data does -- small
    samples give unstable correlations, and an unstable correlation lands positive half the
    time. This asks the question directly rather than arguing about it: take a basin whose
    sign is confidently negative, cut it down to Norway-like sampling, and count how often
    the sign turns positive.

        mode="count"    match only the number of days per year. Isolates SPARSITY.
        mode="calendar" match the per-month counts too. Sparsity AND seasonal window
                        together, i.e. the most realistic mimic of a polar basin.

    If a tropical basin stays negative in the overwhelming majority of draws, sparse
    sampling alone cannot manufacture the high-latitude positives.
    """
    rng = np.random.default_rng(seed)
    years = sorted(recipient.year.unique())
    donor_counts = np.array(profile["per_year_counts"], dtype=int)
    med_month = profile["median_month_counts"]
    rs = []
    for _ in range(n_iter):
        picks = []
        for y in years:
            yj = recipient[recipient.year == y]
            if mode == "calendar":
                for m, k in med_month.items():
                    if k <= 0:
                        continue
                    ym = yj[yj.month == m]
                    if len(ym) == 0:
                        continue
                    take = min(int(k), len(ym))
                    picks.append(ym.iloc[rng.choice(len(ym), take, replace=False)])
            else:
                n = int(rng.choice(donor_counts))
                take = min(n, len(yj))
                if take == 0:
                    continue
                picks.append(yj.iloc[rng.choice(len(yj), take, replace=False)])
        if not picks:
            continue
        s = pd.concat(picks)
        ym = _annual(s)
        if len(ym) < MIN_YEARS:
            continue
        rr = _r(ym.sa.values, ym.ca.values)
        if np.isfinite(rr):
            rs.append(rr)
    if len(rs) < 20:
        return {}
    rs = np.array(rs)
    return {"mode": mode, "n_iter": len(rs), "median_r": float(np.median(rs)),
            "p05": float(np.percentile(rs, 5)), "p95": float(np.percentile(rs, 95)),
            "frac_positive": float((rs > 0).mean())}


def bootstrap_r(j: pd.DataFrame, n_iter: int = 1000, seed: int = 0) -> dict:
    """Resample YEARS with replacement to put an interval on a basin's own correlation.

    The high-latitude positives are quoted as single numbers off 8-12 annual points. This
    says how much of that is signal and how much is the small sample.
    """
    ym = _annual(j)
    if len(ym) < MIN_YEARS:
        return {}
    rng = np.random.default_rng(seed)
    sa, ca = ym.sa.values, ym.ca.values
    rs = []
    for _ in range(n_iter):
        idx = rng.integers(0, len(ym), len(ym))
        if len(set(idx.tolist())) < 3:
            continue
        rr = _r(sa[idx], ca[idx])
        if np.isfinite(rr):
            rs.append(rr)
    rs = np.array(rs)
    return {"boot_median": float(np.median(rs)), "boot_lo": float(np.percentile(rs, 2.5)),
            "boot_hi": float(np.percentile(rs, 97.5)),
            "boot_frac_positive": float((rs > 0).mean())}


def run(regions: list[str] | None = None, n_perm: int = N_PERM) -> dict:
    names = regions or list(REGIONS)
    series, out = {}, {}
    for n in names:
        j = basin_series(n)
        if j is None:
            print(f"  {n:<24} insufficient data — skipped")
            continue
        series[n] = j
        lat = (REGIONS[n]["lat_min"] + REGIONS[n]["lat_max"]) / 2
        rec = {"region": n, "lat": lat, "abs_lat": abs(lat),
               **pooled(j), **perm_max(j, n_perm), **coverage_profile(j)}
        rec.update(common_window(j, rec.get("warm_quarter", [])))
        out[n] = rec
        print(f"  {n:<24} {len(j):5d} d  pooled r={rec.get('pooled_between_r', np.nan):+.3f}"
              f"  best month {rec.get('best_month', 0):2d} r={rec.get('best_signed_r', np.nan):+.3f}"
              f"  perm p={rec.get('perm_p', np.nan):.4f}")
    if not out:
        return {}

    t = pd.DataFrame(out.values()).set_index("region")
    # --- Fix 1 + 2: FDR across the basin family, on statistics that select nothing
    for src, dst in [("pooled_between_p", "pooled_fdr"), ("perm_p", "perm_fdr"),
                     ("warm_between_p", "warm_fdr")]:
        if src in t:
            t[dst] = fdr(t[src].values)

    # --- full basin x month grid, FDR across all of it
    grid = []
    for n, j in series.items():
        mt = month_table(j)
        if not mt.empty:
            mt.insert(0, "region", n)
            grid.append(mt)
    grid = pd.concat(grid, ignore_index=True) if grid else pd.DataFrame()
    if not grid.empty:
        grid["between_fdr"] = fdr(grid.between_p.values)
        grid["within_fdr"] = fdr(grid.within_p.values)

    return {"per_region": t, "grid": grid, "series": series}


if __name__ == "__main__":
    import sys
    res = run(sys.argv[1:] or None)
    if res:
        t = res["per_region"]
        os.makedirs(PROC, exist_ok=True)
        t.reset_index().to_json(f"{PROC}/latitude_test.json", orient="records", indent=1)
        res["grid"].to_json(f"{PROC}/latitude_grid.json", orient="records", indent=1)
        print(f"\nwrote {PROC}/latitude_test.json and latitude_grid.json")

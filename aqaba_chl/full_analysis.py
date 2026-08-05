"""Every measured parameter against the question the project actually asks.

Earlier work used chlorophyll, SST and bathymetry -- the three variables that exist for all
twelve basins -- because its question was transferability. That constraint does not apply
here. Aqaba alone has bottle chemistry, CTD structure and now wind, and the question is
different: WHAT MAKES PHYTOPLANKTON DECLINE. So this runs the full column set.

Structure, and why in this order:

  1 CENSUS          what is jointly measurable. Every claim below is bounded by this, and
                    the binding constraint is the ~360 days carrying full chemistry.
  2 LIMITATION      which nutrient binds (N:P against Redfield). A supply anomaly in a
                    non-limiting nutrient cannot cause a decline, so this decides which of
                    the later correlations are even mechanistically admissible.
  3 DRIVERS         every parameter against chlorophyll, between-year and within-year kept
                    separate, ranked, and FDR-corrected.
  4 HEALTH          chl:pheo -- a growing community versus a degrading one. This is the
                    only variable in the archive that observes phytoplankton DYING rather
                    than merely being scarce, and it is the closest proxy for the target.
  5 STRUCTURE       MLD and DCM. Tests whether a satellite-visible decline is a loss of
                    biomass or a redistribution of it to depth.
  6 PARTITION       how much variance nutrients, physics and light jointly explain.

Two methodological commitments carried over, both of which changed earlier conclusions:

  * BETWEEN-YEAR AND WITHIN-YEAR ARE NEVER POOLED. A pooled correlation in this basin is
    dominated by the between-year component and reads as a daily-scale predictor when the
    daily-scale signal is absent. That error produced the original "April R2 = 27.7%"
    headline, which was really 86% between-year with NEGATIVE out-of-sample daily skill.

  * MULTIPLE TESTING IS CORRECTED. Section 3 screens ~40 parameters; at p < 0.05 roughly
    two will pass on noise alone. Benjamini-Hochberg FDR is reported next to the raw p, and
    the FDR column is the one to read.
"""

from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(ROOT, "data", "processed")

#: Station cohort used as the basin target. The deep cruise network, NOT the shore pier:
#: the pier reports ~285 days/yr against monthly cruises, so any pooled series is ~99.8%
#: pier and describes one shallow coastal point rather than the gulf.
COHORT = "openwater_"


def harm(idx, y):
    """Residual from a 2-harmonic day-of-year climatology."""
    doy = np.asarray(idx.dayofyear, dtype=float)
    X = np.column_stack([np.ones(len(doy)),
                         np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25),
                         np.sin(4 * np.pi * doy / 365.25), np.cos(4 * np.pi * doy / 365.25)])
    y = np.asarray(y, dtype=float)
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    return y - X @ b


def fdr(pvals):
    """Benjamini-Hochberg adjusted p-values."""
    p = np.asarray(pvals, dtype=float)
    ok = np.isfinite(p)
    out = np.full(p.shape, np.nan)
    q = p[ok]
    if q.size == 0:
        return out
    order = np.argsort(q)
    ranked = q[order] * q.size / (np.arange(q.size) + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    adj = np.empty_like(ranked)
    adj[order] = np.clip(ranked, 0, 1)
    out[ok] = adj
    return out


def decompose(df, x, y, min_days=40, min_years=4, min_per_year=5):
    """Between-year and within-year correlation of ``x`` with ``y``, never pooled.

    ``min_per_year`` is not a detail. A year represented by one or two samples produces an
    "annual mean" that is really a single observation, and because the archive's sparse
    years are also its most extreme, those points sit far from the cluster and carry
    enormous leverage. Screening chl:pheo against temperature returned r = -0.994 with
    p < 0.001 on 7 "years", of which 2013 had 2 samples and 2014 had 1; dropping just
    those two takes the same correlation to r = -0.40, p = 0.50. Leave-one-out does not
    catch it, since removing either extreme point leaves the other.

    So years are required to clear a sample count before they may become a between-year
    point at all. The within-year component is unaffected and uses every day.
    """
    s = df[[x, y]].dropna()
    if len(s) < min_days or s.index.year.nunique() < min_years:
        return None
    xa, ya = harm(s.index, s[x].values), harm(s.index, s[y].values)
    yr = s.index.year.values
    d = pd.DataFrame({"xa": xa, "ya": ya, "yr": yr})
    counts = d.groupby("yr").size()
    keep = counts[counts >= min_per_year].index
    ym = d[d.yr.isin(keep)].groupby("yr")[["xa", "ya"]].mean()
    if len(ym) < min_years:
        return None
    rb, pb = stats.pearsonr(ym.xa, ym.ya)
    xw = d.xa - d.groupby("yr").xa.transform("mean")
    yw = d.ya - d.groupby("yr").ya.transform("mean")
    if np.std(xw) == 0 or np.std(yw) == 0:
        return None
    rw, pw = stats.pearsonr(xw, yw)
    return {"n_days": len(s), "n_years": len(ym),
            "between_r": rb, "between_p": pb, "within_r": rw, "within_p": pw}


#: Variables that are the target restated rather than a driver of it. Screening ~100
#: columns will otherwise rediscover arithmetic: chl_health IS chl/(chl+pheo), so it
#: correlates with itself at 1.000 and with pheo at -0.98, and the same measurement pooled
#: into a different station cohort correlates with itself at ~0.9. Each of those outranks
#: every real driver and would sit at the top of the table looking like a discovery.
CIRCULAR = {
    "chlor_a": {"chlor_a", "chlor_a_dcm", "chl_health", "poc_chl"},
    # Satellite chlorophyll is not the same measurement as bottle chlorophyll, but any
    # in-situ quantity computed FROM bottle chlorophyll is partly guaranteed to track it.
    # POC:chl carries 1/chl, so its correlation with the satellite series is arithmetic
    # leaking through a second sensor rather than a driver.
    "chl_sat_mean": {"chlor_a", "chlor_a_dcm", "chl_health", "poc_chl"},
    "chl_health": {"chl_health", "chlor_a", "pheo"},
    "no3": {"no3", "din", "np_ratio", "si_n_ratio"},
    "din": {"din", "no3", "no2", "nh4", "np_ratio", "si_n_ratio"},
    "oxygen": {"oxygen", "aou", "o2_pct_sat"},
    "secchi_depth": {"secchi_depth", "kd", "euphotic_m"},
}
#: Cohort prefixes a bottle column may carry; stripped to compare base measurement names.
COHORTS = ("openwater_", "coastal_", "pier_", "insitu_")


def _base(col: str) -> str:
    for p in COHORTS:
        if col.startswith(p):
            return col[len(p):]
    return col


def is_circular(target: str, col: str) -> bool:
    """True if ``col`` is the target restated, or an arithmetic input to it."""
    tb, cb = _base(target), _base(col)
    if cb == tb:
        return True
    return cb in CIRCULAR.get(tb, set())


def load(path=None):
    d = pd.read_parquet(path or f"{PROC}/daily_analysis.parquet")
    d.index = pd.to_datetime(d.index)
    return d


# --------------------------------------------------------------------------- sections
def s1_census(d, out):
    print("=" * 96)
    print("1. CENSUS — what is jointly measurable")
    print("=" * 96)
    groups = {
        "satellite chl": [c for c in d if c.startswith(("chl_sat", "chl_gapfilled", "chl_noaa20"))
                          and c.endswith("_mean")],
        "heat stress": ["crw_sst_mean", "sst_anom_mean", "dhw_mean", "hotspot_mean", "baa_mean",
                        "oisst_mean", "oisst_anom_mean"],
        "wind": [c for c in d if c.startswith("wind_") and c != "wind_src"],
        "CTD structure": [c for c in d if c.startswith("ctd_")],
        "chemistry (openwater)": [c for c in d if c.startswith(COHORT)],
    }
    for g, cols in groups.items():
        cols = [c for c in cols if c in d]
        if not cols:
            continue
        n = d[cols].notna().any(axis=1).sum()
        print(f"  {g:<24} {len(cols):3d} columns, {n:6,} days with any value")
    key = {"satellite chl": "chl_sat_mean", "SST": "crw_sst_mean",
           "wind": "wind_speed_mean", "MLD": "ctd_mld_m",
           "nitrate": f"{COHORT}no3", "full chemistry": f"{COHORT}np_ratio",
           "chl health": f"{COHORT}chl_health"}
    print("\n  joint availability against satellite chlorophyll:")
    base = d["chl_sat_mean"].notna() if "chl_sat_mean" in d else None
    for lab, c in key.items():
        if c not in d:
            continue
        n = int(d[c].notna().sum())
        both = int((d[c].notna() & base).sum()) if base is not None else 0
        print(f"    {lab:<18} {n:6,} days   with satellite chl: {both:6,}")
    out["census"] = {k: int(d[c].notna().sum()) for k, c in key.items() if c in d}


def s2_limitation(d, out):
    print("\n" + "=" * 96)
    print("2. LIMITATION — which nutrient binds? (N:P against Redfield 16:1)")
    print("=" * 96)
    col = f"{COHORT}np_ratio"
    if col not in d or d[col].notna().sum() < 20:
        print("  insufficient paired N and P")
        return
    s = d[[col]].dropna()
    q = s[col].quantile([.1, .25, .5, .75, .9]).round(2)
    print(f"  n = {len(s)} days, {s.index.year.nunique()} years")
    print(f"  N:P percentiles  p10={q[.1]}  p25={q[.25]}  MEDIAN={q[.5]}  "
          f"p75={q[.75]}  p90={q[.9]}   (Redfield = 16)")
    below = 100 * float((s[col] < 16).mean())
    print(f"  {below:.1f}% of days below Redfield -> "
          f"{'NITROGEN' if below > 50 else 'PHOSPHORUS'}-limited system")
    mon = s.groupby(s.index.month)[col].median()
    print("  by month: " + "  ".join(f"{m}:{v:.1f}" for m, v in mon.items()))
    si = f"{COHORT}si_n_ratio"
    if si in d and d[si].notna().sum() > 20:
        print(f"  Si:N median {d[si].median():.2f}  "
              f"(<1 would make silicate the binding constraint for diatoms)")
    out["limitation"] = {"np_median": float(q[.5]), "pct_below_redfield": below,
                         "verdict": "N-limited" if below > 50 else "P-limited"}


def s3_drivers(d, out):
    print("\n" + "=" * 96)
    print("3. DRIVERS — every parameter vs chlorophyll, between-year and within-year")
    print("=" * 96)
    targets = [("chl_sat_mean", "satellite chl", True),
               (f"{COHORT}chlor_a", "in-situ chl (open water)", True)]
    skip = ("chl_sat", "chl_gapfilled", "chl_noaa20", f"{COHORT}chlor_a", "wind_src",
            "wind_n_", "_n_valid", "year", "month", "doy", "season", "chl_archive_gap",
            f"{COHORT}chl_health", f"{COHORT}poc_chl")
    for tcol, tlab, logit in targets:
        if tcol not in d or d[tcol].notna().sum() < 60:
            continue
        w = d.copy()
        w["_y"] = np.log10(w[tcol].clip(lower=1e-4)) if logit else w[tcol]
        cands = [c for c in w.columns
                 if pd.api.types.is_numeric_dtype(w[c]) and not c.startswith(skip)
                 and not c.endswith(("_n_valid", "_n_casts")) and c != "_y"
                 and not is_circular(tcol, c)]
        rows = []
        for c in cands:
            r = decompose(w, c, "_y")
            if r:
                rows.append({"param": c, **r})
        if not rows:
            continue
        t = pd.DataFrame(rows)
        t["between_fdr"] = fdr(t.between_p)
        t["within_fdr"] = fdr(t.within_p)
        t = t.reindex(t.between_r.abs().sort_values(ascending=False).index)
        print(f"\n  --- {tlab}  ({len(t)} parameters screened, FDR-corrected)")
        print(f"  {'parameter':<30}{'n_d':>6}{'yr':>4}   {'between r':>10}{'p':>9}{'FDR':>8}"
              f"   {'within r':>9}{'p':>9}{'FDR':>8}")
        for _, r in t.head(18).iterrows():
            star = " *" if r.between_fdr < 0.05 else "  "
            starw = " *" if r.within_fdr < 0.05 else "  "
            print(f"  {r.param:<30}{r.n_days:>6}{r.n_years:>4}   {r.between_r:>+10.3f}"
                  f"{r.between_p:>9.4f}{r.between_fdr:>8.3f}{star}"
                  f"{r.within_r:>+9.3f}{r.within_p:>9.4f}{r.within_fdr:>8.3f}{starw}")
        nb = int((t.between_fdr < 0.05).sum())
        nw = int((t.within_fdr < 0.05).sum())
        print(f"  survive FDR<0.05:  between-year {nb}/{len(t)}   within-year {nw}/{len(t)}")
        print(f"  max |within r| across ALL parameters: {t.within_r.abs().max():.3f}")
        out.setdefault("drivers", {})[tcol] = {
            "n_screened": len(t), "n_between_fdr": nb, "n_within_fdr": nw,
            "max_abs_within_r": float(t.within_r.abs().max()),
            "top": t.head(12).round(4).to_dict("records")}


def s4_health(d, out):
    print("\n" + "=" * 96)
    print("4. HEALTH — chl:pheo, the only direct observation of a DEGRADING community")
    print("=" * 96)
    hc = f"{COHORT}chl_health"
    if hc not in d or d[hc].notna().sum() < 30:
        # pheo stops in 2014 while chlorophyll runs to 2018, so this is the scarcest
        # indicator in the archive and the first to run out.
        print(f"  only {int(d.get(hc, pd.Series(dtype=float)).notna().sum())} days — "
              "phaeopigment ends 2014")
        alt = "insitu_chl_health"
        if alt in d and d[alt].notna().sum() >= 30:
            print(f"  falling back to pooled cohort ({int(d[alt].notna().sum())} days)")
            hc = alt
        else:
            return
    s = d[[hc]].dropna()
    print(f"  n = {len(s)} days, {s.index.min().date()} -> {s.index.max().date()}")
    print(f"  chl/(chl+pheo):  median {s[hc].median():.3f}   "
          f"p10 {s[hc].quantile(.1):.3f}   p90 {s[hc].quantile(.9):.3f}")
    mon = s.groupby(s.index.month)[hc].median()
    print("  by month: " + "  ".join(f"{m}:{v:.2f}" for m, v in mon.items()))
    print(f"  WORST month {int(mon.idxmin())} ({mon.min():.3f}) — most degraded community")

    skip = (hc, "wind_src", "season", "chl_archive_gap")
    cands = [c for c in d.columns if pd.api.types.is_numeric_dtype(d[c])
             and c not in skip and not c.endswith(("_n_valid", "_n_casts"))
             and not c.startswith(("year", "month", "doy"))
             and not is_circular(hc, c)]
    rows = []
    for c in cands:
        r = decompose(d, c, hc, min_days=30, min_years=4)
        if r:
            rows.append({"param": c, **r})
    if not rows:
        print("  no parameter had enough overlap")
        return
    t = pd.DataFrame(rows)
    t["between_fdr"] = fdr(t.between_p)
    t["within_fdr"] = fdr(t.within_p)
    t = t.reindex(t.between_r.abs().sort_values(ascending=False).index)
    print(f"\n  what predicts a DEGRADED community? ({len(t)} parameters, FDR-corrected)")
    print(f"  {'parameter':<30}{'n_d':>6}   {'between r':>10}{'FDR':>8}   {'within r':>9}{'FDR':>8}")
    for _, r in t.head(12).iterrows():
        print(f"  {r.param:<30}{r.n_days:>6}   {r.between_r:>+10.3f}{r.between_fdr:>8.3f}"
              f"   {r.within_r:>+9.3f}{r.within_fdr:>8.3f}")
    out["health"] = {"n": len(s), "median": float(s[hc].median()),
                     "worst_month": int(mon.idxmin()),
                     "top": t.head(10).round(4).to_dict("records")}


def s5_structure(d, out):
    print("\n" + "=" * 96)
    print("5. STRUCTURE — is a satellite decline a LOSS or a REDISTRIBUTION?")
    print("=" * 96)
    need = ["ctd_mld_m", "ctd_dcm_depth_m", "chl_sat_mean"]
    if not all(c in d for c in need):
        print("  CTD structure unavailable")
        return
    s = d[["ctd_mld_m", "ctd_dcm_depth_m", "ctd_dcm_prominence", "ctd_strat_10_200"]].dropna(
        how="all")
    print(f"  {len(s)} cast-days   MLD median {d.ctd_mld_m.median():.0f} m "
          f"(max {d.ctd_mld_m.max():.0f} m)   DCM median {d.ctd_dcm_depth_m.median():.0f} m")
    mon = d.groupby(d.index.month)[["ctd_mld_m", "ctd_dcm_depth_m"]].median()
    print("  month : " + " ".join(f"{m:>5d}" for m in mon.index))
    print("  MLD m : " + " ".join(f"{v:>5.0f}" if np.isfinite(v) else "    ."
                                  for v in mon.ctd_mld_m))
    print("  DCM m : " + " ".join(f"{v:>5.0f}" if np.isfinite(v) else "    ."
                                  for v in mon.ctd_dcm_depth_m))
    print()
    for a, b, lab in [("ctd_mld_m", "chl_sat_mean", "MLD          vs satellite chl"),
                      ("ctd_dcm_depth_m", "chl_sat_mean", "DCM depth    vs satellite chl"),
                      ("ctd_mld_m", f"{COHORT}no3", "MLD          vs nitrate"),
                      ("ctd_strat_10_200", f"{COHORT}no3", "stratif.     vs nitrate"),
                      ("ctd_mld_m", "ctd_dcm_depth_m", "MLD          vs DCM depth")]:
        if a not in d or b not in d:
            continue
        s2 = d[[a, b]].dropna()
        if len(s2) < 20:
            print(f"  {lab:<34} only {len(s2)} paired days")
            continue
        r, p = stats.pearsonr(s2[a], s2[b])
        ra, pa = stats.pearsonr(harm(s2.index, s2[a].values), harm(s2.index, s2[b].values))
        print(f"  {lab:<34} n={len(s2):4d}  raw r={r:+.3f} (p={p:.4f})   "
              f"deseasonalised r={ra:+.3f} (p={pa:.4f})")
    out["structure"] = {"mld_median": float(d.ctd_mld_m.median()),
                        "mld_max": float(d.ctd_mld_m.max()),
                        "dcm_median": float(d.ctd_dcm_depth_m.median())}


def s6_partition(d, out):
    print("\n" + "=" * 96)
    print("6. PARTITION — how much chlorophyll variance do the groups jointly explain?")
    print("=" * 96)
    print("  Descriptive variance attribution by ordinary least squares — NOT a trained")
    print("  predictor. Between-year and within-year are fitted separately because a model")
    print("  fitted on pooled data inherits the between-year signal and reports it as skill.\n")
    y0 = f"{COHORT}chlor_a"
    if y0 not in d:
        return
    blocks = {
        "nutrients": [f"{COHORT}no3", f"{COHORT}po4", f"{COHORT}sioh4", f"{COHORT}din"],
        "physics": ["crw_sst_mean", "ctd_mld_m", "ctd_strat_10_200"],
        "wind": ["wind_speed_mean", "wind_power_mean"],
        "light": [f"{COHORT}kd"],
        "chemistry": [f"{COHORT}ph", f"{COHORT}oxygen", f"{COHORT}aou", f"{COHORT}salinity"],
    }
    for name, cols in blocks.items():
        cols = [c for c in cols if c in d and d[c].notna().sum() > 30]
        if not cols:
            print(f"  {name:<12} no usable columns")
            continue
        s = d[cols + [y0]].dropna()
        if len(s) < 40 or s.index.year.nunique() < 4:
            print(f"  {name:<12} only {len(s)} complete days — skipped")
            continue
        yy = np.log10(s[y0].clip(lower=1e-4)).values
        X = s[cols].values
        ya = harm(s.index, yy)
        Xa = np.column_stack([harm(s.index, X[:, i]) for i in range(X.shape[1])])
        yr = s.index.year.values
        # between: one point per year; within: deviations from each year's mean
        dfa = pd.DataFrame(Xa, columns=cols).assign(_y=ya, _yr=yr)
        ymean = dfa.groupby("_yr").mean()
        r2b = _ols_r2(ymean[cols].values, ymean._y.values)
        Xw = Xa - dfa.groupby("_yr")[cols].transform("mean").values
        yw = ya - dfa.groupby("_yr")._y.transform("mean").values
        r2w = _ols_r2(Xw, yw)
        print(f"  {name:<12} {len(cols)} vars, n={len(s):4d} days / {len(ymean)} yr   "
              f"between-year R2={r2b:6.3f}   within-year R2={r2w:6.3f}")
        out.setdefault("partition", {})[name] = {"n_days": len(s), "n_years": len(ymean),
                                                 "r2_between": r2b, "r2_within": r2w}


def _ols_r2(X, y):
    # An OLS R2 needs comfortably more observations than predictors or it reports the fit's
    # flexibility rather than any relationship: 2 predictors on 5 annual means returned
    # R2 = 0.963 for wind before this guard, which is 3 residual degrees of freedom and
    # means nothing. Require at least 3 observations per predictor and 8 in total.
    n, k = len(y), X.shape[1]
    if n < max(8, 3 * k + 2):
        return float("nan")
    X1 = np.column_stack([np.ones(len(y)), X])
    b, *_ = np.linalg.lstsq(X1, y, rcond=None)
    resid = y - X1 @ b
    ss = np.sum((y - y.mean()) ** 2)
    return float(1 - np.sum(resid ** 2) / ss) if ss > 0 else float("nan")


def main(path=None):
    d = load(path)
    print(f"daily_analysis: {len(d):,} days, {len(d.columns)} columns, "
          f"{d.index.min().date()} -> {d.index.max().date()}\n")
    out: dict = {}
    for fn in (s1_census, s2_limitation, s3_drivers, s4_health, s5_structure, s6_partition):
        try:
            fn(d, out)
        except Exception as exc:                      # noqa: BLE001 - reported, not hidden
            print(f"\n  !! {fn.__name__} failed: {type(exc).__name__}: {str(exc)[:160]}")
    os.makedirs(PROC, exist_ok=True)
    import json
    with open(f"{PROC}/full_analysis.json", "w") as fh:
        json.dump(out, fh, indent=1, default=float)
    print(f"\nwrote {PROC}/full_analysis.json")
    return out


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)

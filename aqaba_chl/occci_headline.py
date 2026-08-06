"""The headline test, re-run on 29 bloom seasons instead of 13.

Every soft conclusion in this project is soft for one reason: the VIIRS record gives ~13
independent springs, and on 13 points the central finding (warm spring -> weak bloom,
r = -0.67) falls to permutation p = 0.115 once you price in having searched twelve months.
OC-CCI v6.0 merges SeaWiFS/MODIS/MERIS/VIIRS/OLCI back to 1997, which roughly doubles that.

This module does three things, in the only order that is honest:

  1. VALIDATE FIRST. Compare OC-CCI against the project's existing VIIRS series over their
     2012-2026 overlap. If the two disagree where they overlap, the 15 extra years are not
     measuring the same thing and nothing below is trustworthy. This gate runs before the
     headline is recomputed, not after.
  2. Re-run the between/within decomposition on the long record.
  3. Price in the month search with a permutation test, the same way
     ``latitude_test.py`` does, so the n=13 and n=29 numbers are directly comparable.

Coastal contamination is handled explicitly. The Aqaba box holds pixels up to 25 mg/m3
against a basin median near 0.24 -- in a gulf 5-25 km wide, land-adjacent pixels inject
100x outliers and a naive box mean is a land-contamination index. Cells that are invalid in
almost every composite are treated as land, and every ocean cell touching one is dropped.

Run it::

    python -m aqaba_chl.occci_headline
"""

from __future__ import annotations

import glob
import json
import logging
import os

import numpy as np
import pandas as pd
import xarray as xr
from scipy import stats

log = logging.getLogger(__name__)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(ROOT, "data", "processed")

#: A composite needs this many clean ocean pixels to be used at all. The project measured
#: day-to-day jitter at 0.273 with <=9 valid pixels against 0.090 at >=30, so 30 is the
#: boundary between an observation and a coin flip.
MIN_PIXELS = 30

#: A year needs this many composites in the window before its annual mean may become a
#: between-year point. Same guard as full_analysis.decompose: a "year" built from one or two
#: samples is a single observation with enormous leverage, and leave-one-out will not catch it.
MIN_PER_YEAR = 5

#: Fraction of composites in which a cell must be valid to count as ocean rather than land.
OCEAN_MIN_VALID_FRAC = 0.05


def load_occci(region: str = "Aqaba") -> xr.Dataset:
    files = sorted(glob.glob(os.path.join(ROOT, "data", "raw", region, "occci_8d", "*.nc")))
    if not files:
        raise FileNotFoundError(f"no OC-CCI files for {region}")
    ds = xr.open_mfdataset(files, combine="by_coords", engine="netcdf4")
    ds = ds.sortby("time")
    # The fetch is one request per calendar year and the 8-day cycle restarts each January,
    # so consecutive yearly files share their boundary composite. Drop the repeats or the
    # time axis is non-monotonic and every downstream binning breaks.
    _, first = np.unique(ds["time"].values, return_index=True)
    return ds.isel(time=np.sort(first))


def land_adjacency_mask(chl: xr.DataArray) -> np.ndarray:
    """True where a cell is usable open water: valid often enough, and not touching land.

    Land here is inferred from the data rather than from a coastline product, because what
    matters is which cells the *retrieval* fails on. A cell valid in fewer than
    OCEAN_MIN_VALID_FRAC of composites is land or permanently flagged; any ocean cell in the
    8-neighbourhood of one of those is dropped as land-adjacent.
    """
    valid_frac = np.isfinite(chl.values).mean(axis=0)
    ocean = valid_frac >= OCEAN_MIN_VALID_FRAC

    # 8-neighbour dilation of the land mask, done with shifts so scipy.ndimage is not needed.
    land = ~ocean
    near = np.zeros_like(land)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= np.roll(np.roll(land, dy, axis=0), dx, axis=1)
    # Rolling wraps at the edges; treat the box border as adjacent to unknown, so drop it.
    near[0, :] = near[-1, :] = True
    near[:, 0] = near[:, -1] = True
    return ocean & ~near


def series(ds: xr.Dataset) -> pd.DataFrame:
    """Per-composite median chlorophyll over clean open-water cells, with pixel counts."""
    chl = ds["chlor_a"].load()
    keep = land_adjacency_mask(chl)
    log.info("  open-water cells after land-adjacency mask: %d of %d (%.1f%%)",
             keep.sum(), keep.size, 100 * keep.sum() / keep.size)

    vals = chl.values.copy()
    vals[:, ~keep] = np.nan
    flat = vals.reshape(vals.shape[0], -1)

    n_valid = np.isfinite(flat).sum(axis=1)
    with np.errstate(all="ignore"):
        med = np.nanmedian(flat, axis=1)
    out = pd.DataFrame({"chl": med, "n_valid": n_valid},
                       index=pd.to_datetime(ds["time"].values))
    out.loc[out.n_valid < MIN_PIXELS, "chl"] = np.nan
    return out


def harm(idx: pd.DatetimeIndex, y: np.ndarray) -> np.ndarray:
    """Residual from a 2-harmonic day-of-year climatology — same basis as full_analysis."""
    doy = np.asarray(idx.dayofyear, dtype=float)
    X = np.column_stack([np.ones(len(doy)),
                         np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25),
                         np.sin(4 * np.pi * doy / 365.25), np.cos(4 * np.pi * doy / 365.25)])
    y = np.asarray(y, dtype=float)
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    return y - X @ b


def decompose(df: pd.DataFrame, x: str, y: str) -> dict | None:
    """Between-year and within-year correlation, never pooled. Mirrors full_analysis."""
    s = df[[x, y]].dropna()
    if len(s) < 20 or s.index.year.nunique() < 4:
        return None
    d = pd.DataFrame({"xa": harm(s.index, s[x].values),
                      "ya": harm(s.index, s[y].values),
                      "yr": s.index.year.values})
    counts = d.groupby("yr").size()
    keep = counts[counts >= MIN_PER_YEAR].index
    ym = d[d.yr.isin(keep)].groupby("yr")[["xa", "ya"]].mean()
    if len(ym) < 4:
        return None
    rb, pb = stats.pearsonr(ym.xa, ym.ya)
    xw = d.xa - d.groupby("yr").xa.transform("mean")
    yw = d.ya - d.groupby("yr").ya.transform("mean")
    rw, pw = stats.pearsonr(xw, yw)
    return {"n_years": len(ym), "n_obs": len(s),
            "between_r": round(float(rb), 3), "between_p": round(float(pb), 4),
            "within_r": round(float(rw), 3), "within_p": round(float(pw), 4),
            "years": [int(v) for v in ym.index]}


def perm_max_month(df: pd.DataFrame, x: str, y: str, n_perm: int = 2000,
                   seed: int = 0) -> dict:
    """Permutation p-value for the best-of-twelve-months statistic.

    Reporting the strongest month with the p-value of a single test is the exact error this
    project exists to warn about. Shuffling the YEAR LABELS and rebuilding the same
    best-of-twelve destroys any real interannual link while preserving the search, so the
    null distribution prices the search in.
    """
    s = df[[x, y]].dropna()
    d = pd.DataFrame({"xa": harm(s.index, s[x].values), "ya": harm(s.index, s[y].values),
                      "yr": s.index.year.values, "mo": s.index.month.values})

    # Per-month annual-mean tables, built once. Shuffling has to act on these, not on the
    # daily rows: relabelling a year on BOTH variables together just renames the points and
    # leaves every correlation identical, which is a null that tests nothing.
    tables: dict[int, pd.DataFrame] = {}
    for m in range(1, 13):
        sub = d[d.mo == m]
        cnt = sub.groupby("yr").size()
        ym = sub[sub.yr.isin(cnt[cnt >= 2].index)].groupby("yr")[["xa", "ya"]].mean()
        if len(ym) >= 6:
            tables[m] = ym
    if not tables:
        return {}

    def best_abs(ymap: dict[int, float] | None) -> tuple[float, int]:
        """Best |r| over months. ymap re-assigns each year's chl anomaly to another year."""
        best, bm = 0.0, 0
        for m, ym in tables.items():
            ya = ym.ya.values if ymap is None else np.array([ymap[yr] for yr in ym.index])
            if np.std(ya) == 0:
                continue
            r, _ = stats.pearsonr(ym.xa.values, ya)
            if abs(r) > abs(best):
                best, bm = float(r), m
        return best, bm

    obs, obs_m = best_abs(None)
    if obs_m == 0:
        return {}

    # Null: a year's chlorophyll is unrelated to that year's temperature. The chl values are
    # permuted across years CONSISTENTLY for every month, so between-month structure survives
    # and only the SST-chl link is destroyed.
    years = sorted({yr for ym in tables.values() for yr in ym.index})
    per_year = {yr: np.mean([ym.ya[yr] for ym in tables.values() if yr in ym.index])
                for yr in years}
    base = np.array([per_year[y] for y in years])
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(n_perm):
        shuffled = dict(zip(years, rng.permutation(base)))
        r, _ = best_abs(shuffled)
        if abs(r) >= abs(obs):
            hits += 1
    return {"best_month": obs_m, "best_r": round(obs, 3), "n_years_pool": len(years),
            "perm_p": round((hits + 1) / (n_perm + 1), 4), "n_perm": n_perm}


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    out: dict = {}

    log.info("Loading OC-CCI (Aqaba)...")
    ds = load_occci("Aqaba")
    occ = series(ds)
    log.info("  %d composites, %d usable (>=%d px), %s .. %s",
             len(occ), int(occ.chl.notna().sum()), MIN_PIXELS,
             occ.index.min().date(), occ.index.max().date())

    d = pd.read_parquet(os.path.join(PROC, "daily_analysis.parquet"))
    d.index = pd.to_datetime(d.index)
    sst_col = next(c for c in ("sst_mean", "crw_sst_mean", "sst") if c in d.columns)
    log.info("  using SST column '%s'", sst_col)

    # ---------------------------------------------------------------- 1. the validation gate
    log.info("\n" + "=" * 74)
    log.info("1. VALIDATION GATE — OC-CCI vs the existing VIIRS series, 2012-2026 overlap")
    log.info("=" * 74)
    # An 8-day composite is not a single day. Matching one to the nearest daily value with a
    # 4-day tolerance compares different quantities and depresses r for a purely bookkeeping
    # reason, so the daily VIIRS series is binned into the SAME 8-day windows first.
    # The composite cycle restarts each January, so the spacing is not a clean 8 days and
    # pd.cut on the edges is unsafe. Bin explicitly: each composite at t collects the daily
    # VIIRS values in [t, t + 8 days), capped at the next composite so windows never overlap.
    vs = d["chl_sat_median"].dropna()
    starts = occ.index.values
    ends = np.minimum(starts + np.timedelta64(8, "D"),
                      np.append(starts[1:], starts[-1] + np.timedelta64(8, "D")))
    lo = np.searchsorted(vs.index.values, starts, "left")
    hi = np.searchsorted(vs.index.values, ends, "left")
    vals = vs.values
    binned = pd.Series(
        [np.median(vals[a:b]) if b > a else np.nan for a, b in zip(lo, hi)],
        index=occ.index,
    )
    ov = pd.DataFrame({"occci": occ.chl, "viirs": binned}).dropna()
    ov = ov[ov.index.year >= 2012]
    if len(ov) >= 10:
        r, p = stats.pearsonr(np.log10(ov.occci), np.log10(ov.viirs))
        ratio = float((ov.occci / ov.viirs).median())
        out["validation"] = {"n": len(ov), "r_log": round(float(r), 3), "p": float(p),
                             "median_ratio_occci_over_viirs": round(ratio, 3)}
        log.info("  n = %d matched composites", len(ov))
        log.info("  r (log10 space) = %.3f, p = %.2e", r, p)
        log.info("  median ratio OC-CCI / VIIRS = %.3f", ratio)
        verdict = "PASS" if (r >= 0.7 and 0.6 <= ratio <= 1.6) else "FAIL — do not use the extension"
        log.info("  VERDICT: %s", verdict)
        out["validation"]["verdict"] = verdict
    else:
        log.warning("  too few overlapping composites (%d)", len(ov))

    # -------------------------------------------------------- 2. headline, short vs long
    log.info("\n" + "=" * 74)
    log.info("2. THE HEADLINE — Apr-Jun spring signal, VIIRS era vs full OC-CCI record")
    log.info("=" * 74)
    j = pd.DataFrame({"chl": occ.chl, "sst": d[sst_col].reindex(occ.index,
                     method="nearest", tolerance=pd.Timedelta("4D"))}).dropna()
    spring = j[j.index.month.isin([4, 5, 6])]

    # Era-stratified, because coverage is not constant: median valid pixels over Aqaba run
    # 117 (SeaWiFS only) / 313 (+MODIS+MERIS) / 207 (+VIIRS) / 210 (+OLCI). If the long-record
    # correlation is weaker than the VIIRS-era one, it matters whether that is a real dilution
    # of the signal or noise injected by the sparse early era — these rows separate the two.
    for label, sub in (("VIIRS era only (2012+)", spring[spring.index.year >= 2012]),
                       ("pre-VIIRS (1997-2011)", spring[spring.index.year < 2012]),
                       ("MODIS+ era (2002+)", spring[spring.index.year >= 2002]),
                       ("FULL OC-CCI record", spring)):
        res = decompose(sub, "sst", "chl")
        if not res:
            log.info("  %-24s insufficient", label)
            continue
        log.info("  %-24s n = %2d springs   between r = %+.3f (p = %.4f)   "
                 "within r = %+.3f (p = %.4f)", label, res["n_years"], res["between_r"],
                 res["between_p"], res["within_r"], res["within_p"])
        out.setdefault("headline", {})[label] = res

    # ------------------------------------------------------------- 3. price in the search
    log.info("\n" + "=" * 74)
    log.info("3. PERMUTATION TEST — the best-of-twelve-months statistic, search priced in")
    log.info("=" * 74)
    for label, sub in (("VIIRS era only (2012+)", j[j.index.year >= 2012]),
                       ("FULL OC-CCI record", j)):
        pm = perm_max_month(sub, "sst", "chl")
        if not pm:
            log.info("  %-24s insufficient", label)
            continue
        log.info("  %-24s best month %2d, r = %+.3f   permutation p = %.4f",
                 label, pm["best_month"], pm["best_r"], pm["perm_p"])
        out["perm_" + ("viirs" if "VIIRS" in label else "full")] = pm

    with open(os.path.join(PROC, "occci_headline.json"), "w") as f:
        json.dump(out, f, indent=1)
    log.info("\nwrote data/processed/occci_headline.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

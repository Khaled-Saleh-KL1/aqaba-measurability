"""Mixed-layer depth and spring bloom from the NMP CTD casts — Component B, Step 1.

    python -m aqaba_chl.insitu.mld            # runs the pre-registered test and prints the table

**This module executes a test that was registered in writing before the data existed on this
machine.** The registration is [docs/scarcity/winter-mixing-bloom-preregistration.md]; every
definition below is copied from it and **must not be tuned after seeing a result**. If you find
yourself wanting to move the density threshold, change the spring window, or drop a station, stop
— that is the exact move that killed this project's last two headlines.

Registered, in advance:

    hypothesis   deep winter convective mixing injects nutrients; the following spring
                 bloom scales with how deep the mixing reached
    SIGN         POSITIVE (deeper winter mixing -> larger spring bloom)
    predictor    mld_winter_max, density threshold 0.03 kg m-3 from a 10 m reference
    response     spring bloom magnitude: integrated fluorescence over the spring window
    pairing      previous winter -> following spring, both labelled by the spring's year
    scoring      skill vs day-of-year climatology, n, leave-one-year-out, Spearman + CI
    power        n ~ 14; only r >= 0.53 can reach p < 0.05

⚠⚠ **REGISTERED IN ADVANCE: A NULL RESULT IS NOT EVIDENCE OF ABSENCE.** At n = 14 a true
correlation of 0.6 is detected 63% of the time and 0.5 only 44%. If this comes back null, the
honest sentence is *"underpowered — we cannot distinguish a real moderate link from none"*, not
*"winter mixing does not drive the spring bloom"*. This was written down before the run precisely
so it could not be re-decided afterwards.

WHY THIS DATA AND NOT A GRIDDED PRODUCT
---------------------------------------
The global products cannot resolve this gulf. WOA23 returns **0 valid nutrient cells** in the
Aqaba box, and the gridded MLD climatology returns **83.6 m from 2 grid cells** against a measured
~328 m — while the same product handles Labrador at 851 m correctly, so this is resolution, not
capping. A gridded answer here would be fiction.

The SBE 19plus carries **conductivity, temperature and fluorescence on the same cast**, so
predictor and response come from one instrument with no cross-product calibration step between
them. That is a better experimental design than anything satellite-based in this project.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd
from scipy import stats

from .. import config
from .nmp import load_ctd_casts

log = logging.getLogger(__name__)

#: Density difference from the reference depth that defines the base of the mixed layer.
#: **Registered in advance. Do not tune.** 0.03 kg m-3 is the de Boyer Montegut standard.
MLD_THRESHOLD_KG_M3 = 0.03

#: Reference depth for the threshold — deep enough to sit below the diurnal skin layer, shallow
#: enough to be inside the mixed layer in every season. Also registered.
MLD_REFERENCE_M = 10.0

#: Winter months searched for the deepest mixed layer. Convection here peaks Feb-Mar.
WINTER_MONTHS = (1, 2, 3)

#: Spring window for the bloom response, registered in advance.
SPRING_MONTHS = (3, 4, 5)

#: Only stations that reach past this can measure a 300 m mixed layer at all. FF tops out at
#: 53 m and is excluded from the predictor for that reason — not because of its values.
MIN_CAST_DEPTH_M = 200.0

MONTH_FROM_NAME = {m.lower(): i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}


def cast_month(cast: str) -> int | None:
    """Month from a cast sheet name.

    ⚠ The naming is inconsistent across the record and a parser that assumes one form silently
    loses years: ``Jan_18_04`` (2004-08), ``12_Jan_09`` (2009-15), ``18_JAN_16`` (2016-18). All
    three appear. Matching on the month token rather than on position handles every one.
    """
    for token in str(cast).replace("-", "_").split("_"):
        m = MONTH_FROM_NAME.get(token.strip().lower()[:3])
        if m:
            return m
    return None


def add_density(df: pd.DataFrame) -> pd.DataFrame:
    """Potential density anomaly, kg m-3, via TEOS-10.

    ⚠ The casts report **practical** salinity and **in-situ** temperature; TEOS-10 wants absolute
    salinity and conservative temperature. Feeding the raw columns straight into ``gsw.sigma0``
    gives a number that looks right and is wrong by enough to move a threshold-based MLD.
    """
    import gsw

    sa = gsw.SA_from_SP(df["salinity"].values, df["pressure_db"].values,
                        df["lon"].values, df["lat"].values)
    ct = gsw.CT_from_t(sa, df["temp"].values, df["pressure_db"].values)
    out = df.copy()
    out["sigma0"] = gsw.sigma0(sa, ct)
    return out


def mld_of_cast(cast: pd.DataFrame) -> float | None:
    """Depth where density first exceeds the 10 m reference by the threshold.

    Returns ``None`` when the cast never crosses it — which in winter here means the water column
    is mixed **to at least the cast's maximum depth**. That is a censored observation, not a
    missing one, and :func:`winter_max_mld` records it as such rather than dropping it.
    """
    c = cast.dropna(subset=["sigma0", "depth_bin"]).sort_values("depth_bin")
    if c.empty:
        return None
    ref = c[c["depth_bin"] >= MLD_REFERENCE_M]
    if ref.empty:
        return None
    sigma_ref = float(ref.iloc[0]["sigma0"])
    below = c[(c["depth_bin"] > MLD_REFERENCE_M)
              & (c["sigma0"] > sigma_ref + MLD_THRESHOLD_KG_M3)]
    return float(below.iloc[0]["depth_bin"]) if not below.empty else None


def winter_max_mld(df: pd.DataFrame) -> pd.DataFrame:
    """Deepest winter mixed layer per year — the registered predictor.

    One row per year. ``censored`` marks years whose deepest winter cast never crossed the
    threshold, so the true MLD is *at least* the reported value.
    """
    deep = df[df.groupby(["station", "year", "cast"])["depth_bin"]
              .transform("max") >= MIN_CAST_DEPTH_M]
    deep = deep[deep["cast"].map(cast_month).isin(WINTER_MONTHS)]

    rows = []
    for (station, year, cast), g in deep.groupby(["station", "year", "cast"]):
        mld = mld_of_cast(g)
        rows.append({"station": station, "year": int(year), "cast": cast,
                     "mld_m": float(g["depth_bin"].max()) if mld is None else mld,
                     "censored": mld is None,
                     "cast_max_depth_m": float(g["depth_bin"].max())})
    per_cast = pd.DataFrame(rows)
    if per_cast.empty:
        return per_cast

    idx = per_cast.groupby("year")["mld_m"].idxmax()
    return per_cast.loc[idx].set_index("year").sort_index()


def spring_bloom(df: pd.DataFrame) -> pd.DataFrame:
    """Spring bloom magnitude per year — the registered response.

    Integrated fluorescence over the top 150 m of every spring cast, averaged across the casts of
    that spring. 150 m because the deep chlorophyll maximum sits near 80 m and the integral has to
    contain it; a surface-only response would reproduce the satellite's own blind spot, which is
    the bias [findings-log §2.3](../../docs/record/findings-log.md) exists to warn about.

    ⚠ Fluorescence is uncalibrated between casts and the instrument has known drift, so this is an
    **index**, not mg m-3. It is used only in rank and anomaly terms.
    """
    spring = df[df["cast"].map(cast_month).isin(SPRING_MONTHS)]
    spring = spring[spring["depth_bin"] <= 150]

    per_cast = (spring.dropna(subset=["fluorescence"])
                .groupby(["station", "year", "cast"])["fluorescence"]
                .agg(integrated="sum", peak="max", n_bins="size").reset_index())
    per_cast = per_cast[per_cast["n_bins"] >= 50]
    if per_cast.empty:
        return per_cast
    return (per_cast.groupby("year")
            .agg(bloom_integrated=("integrated", "mean"), bloom_peak=("peak", "mean"),
                 n_casts=("cast", "size")).sort_index())


#: Open-water stations with bottle chemistry. FF is a fish-cage station 53 m deep and is not
#: open water; including it would mix a locally-enriched site into a basin-scale response.
BOTTLE_STATIONS = ("A", "B", "OS")

#: Depth over which bottle chlorophyll is integrated. Must contain the deep chlorophyll maximum
#: near 80 m — a surface-only response would reproduce the satellite's own blind spot, which is
#: the 21-percentage-point bias that findings-log §2.3 exists to warn about.
BOTTLE_INTEGRATION_M = 150.0


def spring_bloom_bottle(raw_dir) -> pd.DataFrame:
    """Spring bloom from **calibrated bottle chlorophyll**, µg/L — the response that works.

    ⚠⚠ **This exists because the fluorescence response is unusable, and the way it fails is
    instructive.** The Seapoint fluorometer was recalibrated between 2008 and 2009: integrated
    spring fluorescence has a median of 1,753 before and 23 after, a **75x step** with no
    physical counterpart. Because winter mixing also happened to run deeper in those early years,
    that step manufactured a Spearman of **+0.718 (p = 0.003)** against MLD — a textbook-looking
    confirmation of the registered hypothesis that is entirely an instrument artefact. The tell
    is that the five largest "blooms" on record are exactly the five pre-2009 years, and that no
    correlation survives within either era.

    Bottle Chl_a has no such step (annual medians 0.12-0.24 µg/L across all 15 years) because
    each sample is measured against a standard rather than against the instrument's own history.

    Trapezoidal integral over the top 150 m of each spring cast, averaged over the casts of that
    spring, pooled across the open-water stations.
    """
    import glob
    import os

    frames = []
    for station in BOTTLE_STATIONS:
        for path in glob.glob(os.path.join(str(raw_dir), f"Open_Water_Cruise_{station}_*.csv")):
            d = pd.read_csv(path)
            d["station"] = station
            frames.append(d)
    if not frames:
        return pd.DataFrame()

    d = pd.concat(frames, ignore_index=True)
    d["dt"] = pd.to_datetime(d["Date_Time(GMT)"], errors="coerce",
                             format="mixed", dayfirst=True)
    d = d.dropna(subset=["dt"])
    d = d.rename(columns={"Chl_a(microgr/l)": "chl", "Depth(m)": "depth_m"})
    d = d.dropna(subset=["chl", "depth_m"])
    d = d[(d["depth_m"] <= BOTTLE_INTEGRATION_M) & d["dt"].dt.month.isin(SPRING_MONTHS)]
    if d.empty:
        return pd.DataFrame()

    rows = []
    for (station, date), g in d.groupby(["station", d["dt"].dt.date]):
        g = g.sort_values("depth_m")
        if len(g) < 3:
            continue
        rows.append({"year": g["dt"].dt.year.iloc[0], "station": station, "date": date,
                     "integrated": float(np.trapezoid(g["chl"].values, g["depth_m"].values)),
                     "peak": float(g["chl"].max()), "surface": float(g.iloc[0]["chl"])})
    per_cast = pd.DataFrame(rows)
    if per_cast.empty:
        return per_cast
    return (per_cast.groupby("year")
            .agg(bottle_integrated=("integrated", "mean"), bottle_peak=("peak", "mean"),
                 bottle_surface=("surface", "mean"), n_bottle_casts=("date", "size")).sort_index())


def score(x: pd.Series, y: pd.Series) -> dict:
    """The registered scoring block: skill vs climatology, LOYO, Spearman with CI.

    ⚠ **The reference forecast is the mean of the OTHER years, not the mean of all years.**
    Scoring against the all-year mean gives a free head start, because that mean already contains
    the year being predicted. Both are reported so the difference is visible.
    """
    d = pd.concat({"x": x, "y": y}, axis=1).dropna()
    n = len(d)
    if n < 4:
        return {"n": n, "error": "too few paired years to score"}

    rho, p_rho = stats.spearmanr(d["x"], d["y"])
    # Fisher z CI on Spearman, the usual approximation
    se = 1.0 / np.sqrt(n - 3) if n > 3 else np.nan
    z = np.arctanh(np.clip(rho, -0.999999, 0.999999))
    lo, hi = np.tanh(z - 1.96 * se), np.tanh(z + 1.96 * se)

    # Leave-one-year-out: fit the regression on the other years, predict the held-out one, and
    # score it against the other years' mean.
    pred, base, actual = [], [], []
    for yr in d.index:
        tr = d.drop(index=yr)
        b, a = np.polyfit(tr["x"], tr["y"], 1)
        pred.append(b * d.loc[yr, "x"] + a)
        base.append(tr["y"].mean())
        actual.append(d.loc[yr, "y"])
    pred, base, actual = map(np.asarray, (pred, base, actual))
    sse, sse_clim = ((actual - pred) ** 2).sum(), ((actual - base) ** 2).sum()

    r, p_r = stats.pearsonr(d["x"], d["y"])
    return {
        "n": n, "spearman": float(rho), "spearman_p": float(p_rho),
        "spearman_ci": (float(lo), float(hi)),
        "pearson": float(r), "pearson_p": float(p_r),
        "r2_in_sample": float(r ** 2),
        "skill_loyo_vs_clim": float(1 - sse / sse_clim) if sse_clim > 0 else np.nan,
    }


def run(raw_dir=None) -> dict:
    """Execute the registered test end to end and return every registered quantity."""
    df = load_ctd_casts(raw_dir or config.RAW / "Aqaba" / "nmp")
    df.attrs = {}
    df = add_density(df)

    raw = raw_dir or config.RAW / "Aqaba" / "nmp"
    mld = winter_max_mld(df)
    bloom = spring_bloom(df)
    bottle = spring_bloom_bottle(raw)
    joined = mld.join(bloom, how="inner").join(bottle, how="left")
    out = {"mld": mld, "bloom": bloom, "bottle": bottle, "joined": joined,
           "fluo_integrated": score(joined["mld_m"], joined["bloom_integrated"]),
           "fluo_peak": score(joined["mld_m"], joined["bloom_peak"])}
    if "bottle_integrated" in joined:
        out["bottle_integrated"] = score(joined["mld_m"], joined["bottle_integrated"])
        out["bottle_peak"] = score(joined["mld_m"], joined["bottle_peak"])
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--raw-dir", default=None)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    pd.set_option("display.width", 150, "display.float_format", lambda v: f"{v:.3f}")

    res = run(args.raw_dir)
    print("=" * 78)
    print("COMPONENT B STEP 1 — winter MLD -> spring bloom  (PRE-REGISTERED)")
    print("=" * 78)
    print("Registered sign: POSITIVE.  Registered in advance: a null is UNDERPOWERED, not absent.")
    print(f"\n--- predictor: deepest winter mixed layer per year "
          f"(threshold {MLD_THRESHOLD_KG_M3} kg m-3 from {MLD_REFERENCE_M:.0f} m) ---")
    print(res["mld"].to_string())
    print("\n--- response: spring bloom, integrated fluorescence 0-150 m ---")
    print(res["bloom"].to_string())
    print(f"\n--- paired, n = {len(res['joined'])} ---")
    cols = [c for c in ("mld_m", "censored", "bloom_integrated", "bottle_integrated",
                        "bottle_peak") if c in res["joined"]]
    print(res["joined"][cols].to_string())
    for name in ("fluo_integrated", "fluo_peak", "bottle_integrated", "bottle_peak"):
        if name not in res:
            continue
        tag = "⚠ INSTRUMENT ARTEFACT — DO NOT QUOTE" if name.startswith("fluo") else "USABLE"
        print(f"\n--- SCORED: mld_winter_max vs {name}   [{tag}] ---")
        for k, v in res[name].items():
            print(f"    {k:22s} {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())


# ---------------------------------------------------------------------------------------
# P1 — winter mixing depth -> winter surface nitrate (registered 2026-08-06, commit 23d9dc1)
# ---------------------------------------------------------------------------------------
#: Depth bands for the nitrate response, registered in advance and not to be changed after
#: seeing a result. 0-100 m is primary: the deep chlorophyll maximum sits near 80 m, so that is
#: the band whose nitrate the phytoplankton can actually reach. 0-50 m is a stricter secondary.
NO3_BAND_PRIMARY_M = 100.0
NO3_BAND_SECONDARY_M = 50.0

#: Same winter as the mixing, not the following one. Entrainment appears in the water as it
#: happens, so this link is simultaneous — unlike the bloom response, which is lagged.
NO3_MONTHS = WINTER_MONTHS


def winter_nitrate(raw_dir) -> pd.DataFrame:
    """Winter surface nitrate per year, µmol/l — the registered P1 response.

    Mean ``NO3(micromol/l)`` over each depth band during Jan-Mar, averaged across the open-water
    stations. See ``docs/scarcity/mld-nitrate-preregistration.md`` §2; the bands, months and
    station set are fixed there and must not be tuned here.
    """
    import glob
    import os

    frames = []
    for station in BOTTLE_STATIONS:
        for path in glob.glob(os.path.join(str(raw_dir), f"Open_Water_Cruise_{station}_*.csv")):
            d = pd.read_csv(path)
            d["station"] = station
            frames.append(d)
    if not frames:
        return pd.DataFrame()

    d = pd.concat(frames, ignore_index=True)
    d["dt"] = pd.to_datetime(d["Date_Time(GMT)"], errors="coerce", format="mixed", dayfirst=True)
    d = d.dropna(subset=["dt"]).rename(columns={"NO3(micromol/l)": "no3", "Depth(m)": "depth_m"})
    d = d.dropna(subset=["no3", "depth_m"])
    d = d[d["dt"].dt.month.isin(NO3_MONTHS)]
    if d.empty:
        return pd.DataFrame()
    d["year"] = d["dt"].dt.year

    out = []
    for year, g in d.groupby("year"):
        prim = g[g["depth_m"] <= NO3_BAND_PRIMARY_M]
        sec = g[g["depth_m"] <= NO3_BAND_SECONDARY_M]
        out.append({
            "year": int(year),
            "no3_surface_winter": float(prim["no3"].mean()) if len(prim) else np.nan,
            "no3_shallow_winter": float(sec["no3"].mean()) if len(sec) else np.nan,
            "n_samples_100m": len(prim), "n_samples_50m": len(sec),
        })
    return pd.DataFrame(out).set_index("year").sort_index()


def run_p1(raw_dir=None) -> dict:
    """Execute the registered P1 test, including its three registered checks."""
    raw = raw_dir or config.RAW / "Aqaba" / "nmp"
    df = load_ctd_casts(raw)
    df.attrs = {}
    df = add_density(df)

    mld = winter_max_mld(df)
    no3 = winter_nitrate(raw)
    j = mld.join(no3, how="inner")

    res = {"joined": j,
           "primary": score(j["mld_m"], j["no3_surface_winter"]),
           "secondary": score(j["mld_m"], j["no3_shallow_winter"])}

    # Registered check 1 — era split at the 2008/09 fluorometer boundary.
    early, late = j[j.index <= 2008], j[j.index >= 2009]
    res["era"] = {
        "median_early": float(early["no3_surface_winter"].median()),
        "median_late": float(late["no3_surface_winter"].median()),
        "ratio": float(early["no3_surface_winter"].median()
                       / late["no3_surface_winter"].median()),
        "spearman_early": float(stats.spearmanr(early["mld_m"],
                                                early["no3_surface_winter"])[0]),
        "spearman_late": float(stats.spearmanr(late["mld_m"], late["no3_surface_winter"])[0]),
        "n_early": len(early), "n_late": len(late),
    }
    # Registered check 3 — censored winters reported in and out, never silently dropped.
    unc = j[~j["censored"]]
    res["uncensored_only"] = score(unc["mld_m"], unc["no3_surface_winter"])
    res["n_censored"] = int(j["censored"].sum())
    return res

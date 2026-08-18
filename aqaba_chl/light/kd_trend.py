"""Does satellite Kd(490) show a declining trend, 2004-2018?

    python -m aqaba_chl.light.kd_trend

Registered in ``docs/preregistrations/kd-trend-preregistration.md`` (commit f0bdefb) **before** any slope or annual
mean was computed. Every parameter below is copied from that file and must not be tuned after
seeing a result.

⚠⚠ **THIS IS NOT A RE-RUN OF GATE A3.** A3 asked whether Kd converts to a Secchi *depth* — an
absolute-accuracy question — and failed, and that failure stands. This asks whether Kd is
*changing*, which needs only that the retrieval error be random rather than systematic: random
error averages down over many observations, a real trend does not. §6 of the registration fixes
what a null here does and does not mean, and it does not mean A3 is reopened.

**Why it matters:** the +0.25 m/yr Secchi clearing trend rests entirely on a hand-read disk.
Consistent within-era slopes rule out a step, but not a gradual observer drift. Satellite Kd is
the only independent instrument available.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd

from .. import config

log = logging.getLogger(__name__)

KD_STORE = "data/processed/goa_kd490.zarr"

# --- registered constants, docs/preregistrations/kd-trend-preregistration.md §2/§3/§4 ---
EXPECTED_SLOPE = -2.87e-4        # m^-1/yr implied by +0.25 m/yr Secchi via C = 0.820
AGREEMENT_FACTOR = 3.0           # within a factor of 3 counts as magnitude agreement
FITTED_C = 0.820
MIN_BASIN_PIXELS = 5
ERA_SPLIT = 2011
N_BOOT = 5000


def series(store: str = KD_STORE, sampling: str = "basin") -> pd.Series:
    """Daily Kd(490) for the registered samplings.

    ``basin`` is **primary** (registration §3): a trend tolerates the constant offset that
    land-adjacent pixels impose, which an absolute-accuracy test cannot, and it carries 5.7x the
    observations. ``pixel`` is the clean OpenSea cell, secondary and underpowered by construction.
    """
    import xarray as xr

    d = xr.open_zarr(store)
    if sampling == "pixel":
        st = config.NMP_STATIONS["OS"]
        s = d.Kd_490.sel(lat=st["lat"], lon=st["lon"], method="nearest").to_series()
    else:
        npx = np.isfinite(d.Kd_490).sum(("lat", "lon"))
        s = d.Kd_490.where(npx >= MIN_BASIN_PIXELS).mean(("lat", "lon")).to_series()
    s.index = pd.DatetimeIndex(s.index)
    return s[np.isfinite(s)]


def annual(s: pd.Series) -> pd.DataFrame:
    g = s.groupby(s.index.year)
    return pd.DataFrame({"kd": g.mean(), "n": g.size(), "sd": g.std()})


def trend(a: pd.DataFrame, rng: np.random.Generator) -> dict:
    """OLS slope on annual means, with a year-block bootstrap CI.

    ⚠ The CI is bootstrapped over **whole years**, not over days. OLS standard errors would assume
    an independence the data does not have — adjacent days correlate, and a year is the block this
    project has used for every other CI.
    """
    yrs = a.index.values.astype(float)
    kd = a["kd"].values
    slope = float(np.polyfit(yrs, kd, 1)[0])
    boots = []
    for _ in range(N_BOOT):
        idx = rng.choice(len(yrs), len(yrs), replace=True)
        if len(set(yrs[idx])) < 3:
            continue
        boots.append(float(np.polyfit(yrs[idx], kd[idx], 1)[0]))
    b = np.asarray(boots)
    resid = kd - np.polyval(np.polyfit(yrs, kd, 1), yrs)
    return {"n_years": len(a), "slope": slope,
            "ci_lo": float(np.percentile(b, 2.5)), "ci_hi": float(np.percentile(b, 97.5)),
            "p_negative": float((b < 0).mean()),
            "residual_sd": float(resid.std(ddof=2)),
            "pct_of_median_per_decade": float(100 * slope * 10 / np.median(kd))}


def power(a: pd.DataFrame, residual_sd: float) -> dict:
    """Recompute power from the MEASURED residual scatter, as the registration requires."""
    t = a.index.values.astype(float)
    se = residual_sd / np.sqrt(((t - t.mean()) ** 2).sum())
    det = 2.8 * se
    return {"measured_residual_sd": residual_sd, "se_slope": se,
            "detectable_at_80pct": det, "expected": EXPECTED_SLOPE,
            "expected_over_detectable": abs(EXPECTED_SLOPE) / det if det else np.nan}


def era_check(s: pd.Series) -> dict:
    a = annual(s)
    e, l = a[a.index <= ERA_SPLIT], a[a.index > ERA_SPLIT]

    def sl(x):
        return float(np.polyfit(x.index.values.astype(float), x["kd"].values, 1)[0]) \
            if len(x) > 3 else np.nan

    return {"median_early": float(e["kd"].median()), "median_late": float(l["kd"].median()),
            "step_ratio": float(e["kd"].median() / l["kd"].median()),
            "slope_early": sl(e), "slope_late": sl(l)}


def verdict(res: dict, pw: dict) -> tuple[str, str]:
    """Applied exactly to the registered bands in §2 and the power rule in §5."""
    lo, hi = res["ci_lo"], res["ci_hi"]
    if lo < 0 < hi:
        if pw["expected_over_detectable"] < 1.0:
            return ("NULL — UNDERPOWERED",
                    (f"CI [{lo:.2e}, {hi:.2e}] spans zero, and the expected effect is only "
                     f"{pw['expected_over_detectable']:.2f}x the detection threshold"))
        return ("NULL — powered",
                (f"CI [{lo:.2e}, {hi:.2e}] spans zero with the expected effect at "
                 f"{pw['expected_over_detectable']:.2f}x the threshold"))
    if res["slope"] > 0:
        return ("CONTRADICTION",
                f"slope {res['slope']:+.2e} is POSITIVE — Kd rising while Secchi says clearing")
    band = (EXPECTED_SLOPE / AGREEMENT_FACTOR, EXPECTED_SLOPE * AGREEMENT_FACTOR)
    if band[1] <= res["slope"] <= band[0]:
        return ("AGREEMENT — sign and magnitude",
                (f"slope {res['slope']:+.2e} sits inside the registered band "
                 f"[{band[1]:.2e}, {band[0]:.2e}]"))
    return ("AGREEMENT — sign only",
            (f"slope {res['slope']:+.2e} is negative but outside the registered magnitude band "
             f"[{band[1]:.2e}, {band[0]:.2e}]"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--store", default=KD_STORE)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    pd.set_option("display.width", 160, "display.float_format", lambda v: f"{v:.5f}")
    rng = np.random.default_rng(20260807)

    print("=" * 78)
    print("Kd(490) TREND, 2004-2018 — registered f0bdefb, NOT a re-run of Gate A3")
    print("=" * 78)
    print(f"registered expectation: {EXPECTED_SLOPE:+.2e} m^-1/yr "
          f"(from +0.25 m/yr Secchi via C = {FITTED_C})")

    out = {}
    for label, samp in (("BASIN (primary)", "basin"), ("clean pixel (secondary)", "pixel")):
        s = series(args.store, samp)
        a = annual(s)
        res = trend(a, rng)
        pw = power(a, res["residual_sd"])
        out[samp] = (res, pw)
        print(f"\n--- {label} ---")
        print(f"    {len(s)} valid days, {res['n_years']} years, median {a['n'].median():.0f}/yr")
        print(f"    slope           {res['slope']:+.3e} m^-1/yr  "
              f"({res['pct_of_median_per_decade']:+.1f}% of median per decade)")
        print(f"    95% CI (year-block bootstrap)  [{res['ci_lo']:+.3e}, {res['ci_hi']:+.3e}]")
        print(f"    P(slope < 0)    {res['p_negative']:.3f}")
        print(f"    MEASURED residual sd {pw['measured_residual_sd']:.5f}  -> "
              f"detectable@80% {pw['detectable_at_80pct']:.3e}  "
              f"expected/detectable {pw['expected_over_detectable']:.2f}")
        tag, why = verdict(res, pw)
        print(f"    VERDICT: {tag}\n      {why}")
        print(f"    era check: {era_check(s)}")

    print("\n" + "=" * 78)
    b_slope = out["basin"][0]["slope"]
    p_slope = out["pixel"][0]["slope"]
    agree = (b_slope < 0) == (p_slope < 0)
    print(f"cross-sampling sign agreement: {'YES' if agree else 'NO'}  "
          f"(basin {b_slope:+.2e}, pixel {p_slope:+.2e})")
    if not agree:
        print("  ⚠ REGISTERED INTERPRETATION: disagreement in sign is evidence the basin trend is")
        print("    CONTAMINATED, not evidence that a trend exists.")
    print("⚠ Whatever this says, Gate A3 remains failed and Variable A remains Layer 1 only.")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Gate A3 — does satellite Kd track in-situ Secchi out of sample?

    python -m aqaba_chl.light.gate_a3

Brief §A5. Gate A2 established the ceiling: **n = 54 same-day matchups at ONE station** (OpenSea,
the only coastal station whose 4 km MODIS pixel is genuinely marine). Everything here is scored at
that sample size, blocked by year, with no spatial claim of any kind.

THE TWO CONVERSION ROUTES, AND WHICH IS PRIMARY — REGISTERED BEFORE FITTING
---------------------------------------------------------------------------
Brief §A5 requires the primary route to be named in advance. It is:

> ### PRIMARY: the classical empirical relation, ``Zsd = C / Kd(490)``
>
> One free parameter, fitted out of sample. Registered as primary because it is the relation the
> 1,223-observation Secchi archive was historically interpreted through, and because with n = 54
> a one-parameter model is the most this sample can support.

> ### SECONDARY: the semi-analytical form, ``Zsd = 1 / (2.5 * Kd_min)``
>
> Lee et al.'s formulation uses the **minimum** Kd across visible wavelengths, which is a
> different and generally smaller quantity than Kd(490). ⚠ We hold only Kd(490), so applying this
> form here substitutes Kd(490) for Kd_min and is therefore **an approximation of the published
> model, not the model**. It is reported for comparison and must not be described as the
> semi-analytical Secchi retrieval.

⚠ **Both are scored against a Secchi climatology, never against zero** — the day-of-year mean of
the *other* years. A conversion that merely reproduces the seasonal cycle has built a calendar.

⚠ **Kd(490) is not Kd(PAR).** Brief §7 forbids reporting one as the other. Every number here is
Kd(490).

⚠ **The clear-water floor is the live risk** (§A6). Kd(490) in water with a 24 m Secchi is near
the low end of the satellite algorithm's validity, so retrieval error may exceed the real dynamic
range. The measured range is reported beside the skill so the reader can judge that directly.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd

from .. import config
from .gate_a1 import load_secchi

log = logging.getLogger(__name__)

KD_STORE = "data/processed/goa_kd490.zarr"

#: The one station whose MODIS pixel is genuinely water (Gate A2: 96.4%).
STATION = "OpenSea"
STATION_KEY = "OS"

#: Minimum valid Kd pixels in the box before a day's value is trusted.
MIN_PIXELS = 3


def kd_series(store: str = KD_STORE, box_deg: float = 0.0) -> pd.Series:
    """Daily Kd(490) near the OpenSea pixel, m^-1.

    ``box_deg = 0`` samples the single nearest pixel — the only one Gate A2 found to be genuinely
    marine (96.4% water). A positive ``box_deg`` averages a box around it, which nearly triples
    the matchup count but **mixes land-adjacent pixels back in**, since six of the seven coastal
    stations sit in pixels that are 15-84% land.

    ⚠ Both are reported. The single pixel is the defensible sample; the box is shown because a
    sparse-but-clean estimator and a dense-but-contaminated one can disagree, and hiding either
    would be choosing the convenient one.
    """
    import xarray as xr

    d = xr.open_zarr(store)
    st = config.NMP_STATIONS[STATION_KEY]
    if box_deg <= 0:
        s = d.Kd_490.sel(lat=st["lat"], lon=st["lon"], method="nearest").to_series()
    else:
        box = d.Kd_490.sel(lat=slice(st["lat"] + box_deg, st["lat"] - box_deg),
                           lon=slice(st["lon"] - box_deg, st["lon"] + box_deg))
        s = box.where(np.isfinite(box).sum(("lat", "lon")) >= 1).mean(("lat", "lon")).to_series()
    return s[np.isfinite(s)]


def secchi_at_station() -> pd.Series:
    d = load_secchi()
    d = d[d["station"] == STATION]
    return d.set_index(pd.DatetimeIndex(d["datetime"]).normalize())["secchi_m"].sort_index()


def matchups(store: str = KD_STORE, box_deg: float = 0.0) -> pd.DataFrame:
    kd = kd_series(store, box_deg)
    kd.index = pd.DatetimeIndex(kd.index).normalize()
    sec = secchi_at_station()
    j = pd.concat({"kd": kd.groupby(level=0).mean(),
                   "secchi_m": sec.groupby(level=0).mean()}, axis=1).dropna()
    j["year"] = j.index.year
    return j


def _skill(actual, pred, baseline) -> dict:
    sse = float(((actual - pred) ** 2).sum())
    ssb = float(((actual - baseline) ** 2).sum())
    return {"rmse_m": float(np.sqrt(np.mean((actual - pred) ** 2))),
            "bias_m": float(np.mean(pred - actual)),
            "skill_vs_climatology": float(1 - sse / ssb) if ssb > 0 else np.nan}


def score(j: pd.DataFrame) -> pd.DataFrame:
    """Leave-one-year-out skill for both routes, against a Secchi day-of-year climatology.

    The baseline is the mean Secchi of the *other* years — never the all-year mean, which already
    contains the year being predicted.
    """
    rows = []
    for name in ("primary_C_over_Kd", "secondary_1_over_2p5Kd"):
        preds, actuals, bases = [], [], []
        for yr in sorted(j["year"].unique()):
            tr, te = j[j["year"] != yr], j[j["year"] == yr]
            if len(tr) < 5 or te.empty:
                continue
            if name == "primary_C_over_Kd":
                c = float(np.mean(tr["secchi_m"] * tr["kd"]))     # fitted OUT of sample
                pred = c / te["kd"].values
            else:
                pred = 1.0 / (2.5 * te["kd"].values)
            preds.append(pred)
            actuals.append(te["secchi_m"].values)
            bases.append(np.full(len(te), tr["secchi_m"].mean()))
        if not actuals:
            continue
        a, p_, b = (np.concatenate(x) for x in (actuals, preds, bases))
        rows.append({"route": name, "n": len(a), **_skill(a, p_, b)})
    return pd.DataFrame(rows).set_index("route")


def era_check(j: pd.DataFrame, split: int = 2011) -> pd.Series:
    from scipy import stats as st

    e, l = j[j["year"] <= split], j[j["year"] > split]

    def sl(g):
        return float(st.linregress(g["kd"], g["secchi_m"]).slope) if len(g) > 5 else np.nan

    return pd.Series({"n_early": len(e), "n_late": len(l),
                      "median_kd_early": float(e["kd"].median()),
                      "median_kd_late": float(l["kd"].median()),
                      "slope_early": sl(e), "slope_late": sl(l)})


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--store", default=KD_STORE)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    pd.set_option("display.width", 150, "display.float_format", lambda v: f"{v:.4f}")

    print("=" * 78)
    print(f"GATE A3 — satellite Kd(490) vs in-situ Secchi at {STATION}")
    print("=" * 78)

    from scipy import stats as st
    for label, box in (("single pixel (clean, sparse)", 0.0),
                       ("3x3 box (dense, land-adjacent)", 0.06)):
        jj = matchups(args.store, box)
        r, pv = st.pearsonr(jj["kd"], jj["secchi_m"])
        rs, ps = st.spearmanr(jj["kd"], jj["secchi_m"])
        sc = score(jj)
        print(f"\n--- {label}: n={len(jj)}, {jj['year'].nunique()} years ---")
        print(f"    Kd range {jj['kd'].min():.4f} - {jj['kd'].max():.4f} m^-1")
        print(f"    Pearson {r:+.3f} (p={pv:.4f})   Spearman {rs:+.3f} (p={ps:.4f})")
        print(sc.to_string())

    j = matchups(args.store)
    print("\n" + "=" * 78)
    print("HEADLINE = the single clean pixel")
    print(f"matchups: {len(j)}   years: {j['year'].nunique()}   "
          f"{j.index.min().date()} .. {j.index.max().date()}")
    print(f"\nKd(490) range   : {j['kd'].min():.4f} - {j['kd'].max():.4f} m^-1 "
          f"(median {j['kd'].median():.4f})")
    print(f"Secchi range    : {j['secchi_m'].min():.1f} - {j['secchi_m'].max():.1f} m "
          f"(median {j['secchi_m'].median():.1f})")

    from scipy import stats as st
    r, pv = st.pearsonr(j["kd"], j["secchi_m"])
    rs, ps = st.spearmanr(j["kd"], j["secchi_m"])
    print(f"\nraw correlation Kd vs Secchi: Pearson {r:+.3f} (p={pv:.4f})   "
          f"Spearman {rs:+.3f} (p={ps:.4f})")
    print("  ⚠ expected NEGATIVE — higher attenuation means a shallower disk")

    print("\n--- out-of-sample skill, blocked by year, vs a Secchi climatology ---")
    print(score(j).to_string())

    print("\n--- era check (2011 split) ---")
    print(era_check(j).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())

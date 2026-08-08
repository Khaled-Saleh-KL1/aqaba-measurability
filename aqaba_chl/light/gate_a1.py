"""Gate A1 — does Secchi depth actually vary? The check that decides Variable A.

    python -m aqaba_chl.light.gate_a1

Turbidity failed at Gate B because nothing varied: the reef band's temporal anomaly sat at
1.16-1.60x the noise floor while its *spatial* structure was 19x. **This gate asks the same
question first**, before any retrieval code exists, because it costs minutes and it is the
cheapest possible way to be wrong.

Median Secchi here is ~24 m — exceptionally clear water. If it ranges 22-26 m over fifteen years
there is nothing for a satellite to track, and Variable A stops. That would still be a Layer 1
finding worth reporting: *underwater light in this water is effectively constant.*

REGISTERED KILL CONDITION, from the brief §A3, fixed before running
-------------------------------------------------------------------
    IQR < 15% of the median  AND  no coherent seasonal cycle   ->  STOP

Both conditions, not either. A signal that is small but seasonally coherent is still a signal;
a large spread with no structure is noise.

⚠ **Secchi is a human eyeball measurement.** Different observers, different sea states, different
eyes. Expect noise no satellite could reproduce, and do not later score that noise as satellite
error (brief §A6). The era check exists because an observer change is exactly the kind of step
the fluorometer taught this project to look for.
"""

from __future__ import annotations

import argparse
import glob
import logging
import os
import sys

import numpy as np
import pandas as pd

from .. import config

log = logging.getLogger(__name__)

#: ⚠ The source column is spelled "Sechi" in the NMP files. Not a typo here.
SECCHI_COL = "Sechi_depth(m)"
DATE_COL = "Date_Time(GMT)"

#: Registered kill threshold — IQR as a fraction of the median. Brief §A3.
MIN_IQR_FRACTION = 0.15


def load_secchi(raw_dir=None) -> pd.DataFrame:
    """Every Secchi reading from the NMP coastal cruises, with station and date.

    ⚠ **Zero is treated as missing, not as a measurement.** A Secchi depth of 0.0 m means the
    disk vanished at the surface, which in water with a 24 m median is not a plausible reading;
    it is the near-universal convention for "not recorded". Counting zeros as data would
    manufacture exactly the variability this gate exists to test for.
    """
    raw = raw_dir or config.RAW / "Aqaba" / "nmp"
    frames = []
    for path in sorted(glob.glob(os.path.join(str(raw), "Coastal_Cruise_*.csv"))):
        d = pd.read_csv(path)
        if SECCHI_COL not in d:
            continue
        d["station"] = (os.path.basename(path)
                        .replace("Coastal_Cruise_", "").replace("_2004_2018.csv", ""))
        frames.append(d)
    if not frames:
        return pd.DataFrame()

    d = pd.concat(frames, ignore_index=True)
    d["datetime"] = pd.to_datetime(d[DATE_COL], errors="coerce", format="mixed", dayfirst=True)
    d = d.dropna(subset=["datetime"]).rename(columns={SECCHI_COL: "secchi_m"})
    d["secchi_m"] = pd.to_numeric(d["secchi_m"], errors="coerce")

    n_zero = int((d["secchi_m"] == 0).sum())
    if n_zero:
        log.warning("%d Secchi readings of exactly 0.0 m treated as MISSING, not as data", n_zero)
    d.loc[d["secchi_m"] <= 0, "secchi_m"] = np.nan

    d = d.dropna(subset=["secchi_m"])
    d["year"] = d["datetime"].dt.year
    d["month"] = d["datetime"].dt.month
    return d[["datetime", "year", "month", "station", "secchi_m"]].sort_values("datetime")


def distribution(d: pd.DataFrame) -> pd.Series:
    s = d["secchi_m"]
    q = s.quantile([0.05, 0.25, 0.5, 0.75, 0.95])
    iqr = float(q.loc[0.75] - q.loc[0.25])
    med = float(q.loc[0.5])
    return pd.Series({
        "n": len(s), "min": float(s.min()), "p5": float(q.loc[0.05]),
        "p25": float(q.loc[0.25]), "median": med, "p75": float(q.loc[0.75]),
        "p95": float(q.loc[0.95]), "max": float(s.max()),
        "mean": float(s.mean()), "sd": float(s.std()),
        "cv": float(s.std() / s.mean()),
        "iqr": iqr, "iqr_over_median": iqr / med if med else np.nan,
    })


def variance_split(d: pd.DataFrame) -> pd.Series:
    """How much of the variance is seasonal, how much interannual, how much within-month noise.

    ⚠ The three parts are computed on the *same* observations and do not sum to the total,
    because the design is unbalanced — stations and months are not sampled equally. They are
    reported as variances of the respective group means, which is what tells you where the
    structure lives, not as an exact decomposition.
    """
    s = d.set_index("datetime")["secchi_m"]
    total = float(s.var())
    month_means = d.groupby("month")["secchi_m"].mean()
    year_means = d.groupby("year")["secchi_m"].mean()
    resid = d["secchi_m"] - d.groupby(["year", "month"])["secchi_m"].transform("mean")
    return pd.Series({
        "total_variance": total,
        "var_of_monthly_means": float(month_means.var()),
        "var_of_annual_means": float(year_means.var()),
        "within_month_residual_var": float(resid.var()),
        "seasonal_share": float(month_means.var() / total) if total else np.nan,
        "interannual_share": float(year_means.var() / total) if total else np.nan,
        "seasonal_amplitude_m": float(month_means.max() - month_means.min()),
        "peak_month": int(month_means.idxmax()), "trough_month": int(month_means.idxmin()),
    })


def censoring_check(d: pd.DataFrame) -> pd.DataFrame:
    """Flag stations where readings pile up at one value — the signature of hitting the bottom.

    Brief §A6: a 24 m Secchi in water shallower than 24 m is censored at the depth, not measured.
    A station whose maximum recurs often is reading the seabed, and its variance is truncated.
    """
    out = []
    for st, g in d.groupby("station"):
        mx = g["secchi_m"].max()
        at_max = int((g["secchi_m"] == mx).sum())
        out.append({"station": st, "n": len(g), "max_m": float(mx),
                    "n_at_max": at_max, "frac_at_max": at_max / len(g),
                    "suspect_bottom_limited": at_max >= max(3, 0.10 * len(g))})
    return pd.DataFrame(out).set_index("station")


def era_check(d: pd.DataFrame, split_year: int = 2011) -> pd.Series:
    """Does the record step? Observer changes are the Secchi analogue of a recalibration.

    Reported with the within-era slopes beside the step, because standing rule 6 says a step is
    not itself evidence of an artefact — an unexplained step with **no within-era structure** is.
    """
    early, late = d[d["year"] <= split_year], d[d["year"] > split_year]
    from scipy import stats as st

    def slope(g):
        if len(g) < 10:
            return np.nan
        return float(st.linregress(g["year"], g["secchi_m"]).slope)

    return pd.Series({
        "split_year": split_year,
        "median_early": float(early["secchi_m"].median()),
        "median_late": float(late["secchi_m"].median()),
        "ratio": float(early["secchi_m"].median() / late["secchi_m"].median()),
        "slope_early_m_per_yr": slope(early), "slope_late_m_per_yr": slope(late),
        "n_early": len(early), "n_late": len(late),
    })


def verdict(dist: pd.Series, var: pd.Series) -> tuple[str, str]:
    """The registered kill condition, applied exactly as written in brief §A3."""
    small = dist["iqr_over_median"] < MIN_IQR_FRACTION
    # "coherent seasonal cycle": the monthly means must span a meaningful part of the spread
    coherent = var["seasonal_amplitude_m"] > 0.5 * dist["iqr"]
    if small and not coherent:
        return ("FAIL", (f"IQR is {dist['iqr_over_median']:.1%} of the median (< "
                         f"{MIN_IQR_FRACTION:.0%}) and no coherent seasonal cycle — "
                         "underwater light in this water is effectively constant"))
    if small:
        return ("PASS (marginal)",
                (f"IQR is only {dist['iqr_over_median']:.1%} of the median, but the seasonal "
                 f"cycle spans {var['seasonal_amplitude_m']:.1f} m and is coherent"))
    return ("PASS", (f"IQR is {dist['iqr_over_median']:.1%} of the median "
                     f"({dist['iqr']:.1f} m on {dist['median']:.1f} m), seasonal amplitude "
                     f"{var['seasonal_amplitude_m']:.1f} m"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--raw-dir", default=None)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    pd.set_option("display.width", 150, "display.float_format", lambda v: f"{v:.3f}")

    d = load_secchi(args.raw_dir)
    if d.empty:
        print("no Secchi data found")
        return 2

    print("=" * 78)
    print("GATE A1 — does Secchi depth vary? (decides Variable A)")
    print("=" * 78)
    print(f"{len(d)} readings, {d['station'].nunique()} stations, "
          f"{d['datetime'].min().date()} .. {d['datetime'].max().date()}")

    dist = distribution(d)
    print("\n--- full distribution (m) ---")
    print(dist.to_string())

    var = variance_split(d)
    print("\n--- where the variance lives ---")
    print(var.to_string())

    print("\n--- monthly means (m) ---")
    print(d.groupby("month")["secchi_m"].agg(["mean", "std", "size"]).to_string())

    print("\n--- annual means (m) ---")
    print(d.groupby("year")["secchi_m"].agg(["mean", "std", "size"]).to_string())

    print("\n--- per station ---")
    print(d.groupby("station")["secchi_m"].agg(
        ["size", "min", "median", "max", "std"]).to_string())

    print("\n--- bottom-censoring check (brief §A6) ---")
    print(censoring_check(d).to_string())

    print("\n--- era check (observer change is the Secchi analogue of a recalibration) ---")
    print(era_check(d).to_string())

    tag, why = verdict(dist, var)
    print(f"\n{'=' * 78}\nVERDICT: {tag}\n  {why}\n{'=' * 78}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

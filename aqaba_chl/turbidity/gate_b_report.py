"""Gate B analysis, and the arithmetic that decides the re-specified Gate A.

    python -m aqaba_chl.turbidity.gate_b_report

Reads the scene series built by :mod:`aqaba_chl.turbidity.gate_b` and answers, in order, the four
questions the scoping brief's Gate B asks plus the one the 2026-08-07 decision moved here:

    1. sun-glint fraction                    (§3 bullet 4, moved from Gate A to here)
    2. does a clarity signal exist above noise
    3. does a known event show up as a detectable anomaly
    4. what is the signal's decorrelation time
    5. GATE A: is the 5-day revisit shorter than that decorrelation time?

THE INDEX, AND WHY IT IS A CONTRAST
-----------------------------------
The reported signal is **reef-band reflectance minus deep-water reflectance in the same scene**,
not reef-band reflectance alone. Two reasons, and both are load-bearing:

* **It cancels the scene.** Glint, aerosol and atmospheric-correction residual are near-uniform
  over a 9 km box, so subtracting a deep-water reference removes them. Absolute reef reflectance
  in this record swings sevenfold between a January and a July scene from sun geometry alone —
  none of which is water.
* **It cancels the bottom.** Over bright carbonate sand the bottom dominates absolute
  reflectance, but it is *static*: a fixed pixel set contributes a constant, which drops out of
  both the contrast and its anomaly. This is why the brief's §4 caveat — that shallow-water
  turbidity retrieval is genuinely hard here — constrains **absolute** retrieval but not
  **detection**.

⚠ The contrast is therefore an index of *change*, not a turbidity value in NTU. Nothing here is
calibrated, and §7 of the scoping brief forbids claiming it is.

⚠ **Validated against Secchi, the quantity is CLARITY.** Say clarity, not turbidity, in every
output — the ground truth in this basin measures nothing else.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd

from .gate_b import GLINT_NIR_MAX, S2_REVISIT_D, decorrelation, e_folding

log = logging.getLogger(__name__)

DEFAULT_SERIES = "data/processed/s2_reef_series.csv"

#: Cadences the intended use requires, for the second figure the 2026-08-07 decision asked to be
#: kept SEPARATE from the physics bar. Compliance and baseline monitoring report on these.
USE_CADENCES = {"monthly": 12, "quarterly": 4}


def load(path: str = DEFAULT_SERIES) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["datetime", "date"])
    for band in ("blue", "red"):
        df[f"contrast_{band}"] = df[f"{band}_reef"] - df[f"{band}_deep"]
    return df.sort_values("datetime").reset_index(drop=True)


def glint_report(df: pd.DataFrame) -> dict:
    """§3 bullet 4, finally measurable now that we are looking at pixels rather than metadata."""
    g = df["nir_deep"] > GLINT_NIR_MAX
    out = {"n_scenes": len(df), "glinted": int(g.sum()), "glint_fraction": float(g.mean()),
           "nir_deep_median_clean": float(df.loc[~g, "nir_deep"].median()),
           "nir_deep_median_glinted": float(df.loc[g, "nir_deep"].median()) if g.any() else np.nan}
    if "sun_elevation" in df and df["sun_elevation"].notna().any():
        out["sun_elev_median_clean"] = float(df.loc[~g, "sun_elevation"].median())
        out["sun_elev_median_glinted"] = float(df.loc[g, "sun_elevation"].median()) if g.any() \
            else np.nan
    by_month = df.assign(m=df["datetime"].dt.month).groupby("m")["nir_deep"].apply(
        lambda s: float((s > GLINT_NIR_MAX).mean()))
    out["glint_fraction_by_month"] = {int(k): round(v, 3) for k, v in by_month.items()}
    return out


def signal_vs_noise(df: pd.DataFrame, band: str = "red") -> dict:
    """Does the reef band vary more than the reference water does?

    The deep-water series is the noise floor: it is the same instrument, same scene, same
    processing, over water that should barely change. If the reef band's variability is not
    clearly larger, there is no signal to detect and Gate B fails on its first bullet.
    """
    clean = df[~(df["nir_deep"] > GLINT_NIR_MAX)]
    reef, deep = clean[f"{band}_reef"], clean[f"{band}_deep"]
    contrast = clean[f"contrast_{band}"]
    return {
        "n_clean_scenes": len(clean),
        "reef_sd": float(reef.std()), "deep_sd": float(deep.std()),
        "variance_ratio_reef_over_deep": float(reef.var() / deep.var()) if deep.var() > 0 else
        np.nan,
        "contrast_median": float(contrast.median()),
        "contrast_sd": float(contrast.std()),
        "contrast_iqr": float(contrast.quantile(0.75) - contrast.quantile(0.25)),
        # ⚠ Reported as a DIFFERENCE, not a ratio. The contrast median is negative here — the
        # reef band reads darker than deep water in the red — so a ratio would invert sign and
        # read as a meaningless large number.
        "contrast_p95_minus_median": float(contrast.quantile(0.95) - contrast.median()),
        "contrast_range_p5_p95": float(contrast.quantile(0.95) - contrast.quantile(0.05)),
    }


def anomaly(df: pd.DataFrame, band: str = "red") -> pd.Series:
    """Glint-free contrast anomaly, indexed by date.

    ⚠ Deseasonalised by month rather than by harmonic. With ~5-day sampling and a signal that is
    event-driven rather than cyclical, a harmonic fit would impose a shape the phenomenon does not
    have. Removing a monthly median is the weaker, safer choice.
    """
    clean = df[~(df["nir_deep"] > GLINT_NIR_MAX)].copy()
    # ⚠ Two orbits can cover this AOI on the same date. Collapse to one value per day BEFORE
    # anything else: a duplicated date breaks the lag reindex outright, and — worse if it had
    # not crashed — would let a single day contribute twice to every autocorrelation pair.
    # One look at the water per day, matching how Gate A counts usable days.
    s = clean.groupby("date")[f"contrast_{band}"].median().sort_index()
    monthly = s.groupby(s.index.month).transform("median")
    return s - monthly


def events(df: pd.DataFrame, band: str = "red", n: int = 12) -> pd.DataFrame:
    """The largest positive anomalies — candidate plume events, for bullet 3."""
    a = anomaly(df, band)
    sd = a.std()
    top = a.nlargest(n)
    return pd.DataFrame({"anomaly": top, "sigma": top / sd,
                         "month": [d.month for d in top.index]})


def gate_a_verdict(efold_d: float, revisit_d: float = S2_REVISIT_D) -> tuple[str, str]:
    """The re-specified Gate A bar: revisit must be SHORTER than the decorrelation time.

    Judges the sensor against the phenomenon rather than against another sensor, which is the
    only comparison that transfers across sensor classes. The withdrawn bar — beat MODIS's
    day-share — was unpassable by construction for any 5-day-revisit instrument anywhere.
    """
    if not np.isfinite(efold_d):
        return ("PASS", (f"the signal does not decorrelate within the sampled lags, so a "
                         f"{revisit_d:.0f}-day revisit resolves it comfortably"))
    ratio = efold_d / revisit_d
    if efold_d > revisit_d:
        return ("PASS", (f"revisit {revisit_d:.0f} d < decorrelation {efold_d:.1f} d "
                         f"(the sensor samples {ratio:.1f}x faster than the signal changes)"))
    return ("FAIL", (f"revisit {revisit_d:.0f} d >= decorrelation {efold_d:.1f} d "
                     f"(events are missed between looks)"))


def use_cadence_report(df: pd.DataFrame) -> pd.DataFrame:
    """The SECOND figure — observations per year against what the intended use requires.

    ⚠ **Kept deliberately separate from the physics bar.** They answer different questions: the
    bar asks whether the sensor can resolve the phenomenon, this asks whether it delivers often
    enough for the report the customer files. Conflating them is exactly the slippage this
    project keeps catching.
    """
    clean = df[~(df["nir_deep"] > GLINT_NIR_MAX)]
    per_year = clean.groupby(clean["datetime"].dt.year).size()
    full = per_year[(per_year.index >= 2022) & (per_year.index <= 2025)]
    obs = float(full.mean()) if len(full) else float(per_year.mean())
    rows = [{"requirement": k, "reports_per_year": v,
             "clear_obs_per_year": round(obs, 1),
             "observations_per_report": round(obs / v, 1)}
            for k, v in USE_CADENCES.items()]
    return pd.DataFrame(rows).set_index("requirement")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--series", default=DEFAULT_SERIES)
    p.add_argument("--band", default="red", choices=["red", "blue"])
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    pd.set_option("display.width", 150, "display.float_format", lambda v: f"{v:.4f}")

    df = load(args.series)
    print("=" * 78)
    print("GATE B — clarity signal over the Aqaba reef band")
    print("=" * 78)
    print(f"{len(df)} usable scenes, {df['datetime'].min().date()} .. "
          f"{df['datetime'].max().date()}")

    print("\n--- 1. SUN GLINT (§3 bullet 4, measured from imagery) ---")
    g = glint_report(df)
    for k, v in g.items():
        print(f"    {k:28s} {v}")

    print(f"\n--- 2. SIGNAL vs NOISE ({args.band} band, glint-free scenes) ---")
    for k, v in signal_vs_noise(df, args.band).items():
        print(f"    {k:32s} {v}")

    print("\n--- 3. CANDIDATE EVENTS (largest positive anomalies) ---")
    print(events(df, args.band).to_string())

    print("\n--- 4. DECORRELATION of the glint-free contrast anomaly ---")
    a = anomaly(df, args.band)
    ac = decorrelation(a)
    print(ac.to_string())
    ef = e_folding(ac)
    print(f"\n    e-folding time = {ef:.1f} days"
          if np.isfinite(ef) else "\n    e-folding time = not reached within sampled lags")

    print("\n" + "=" * 78)
    tag, why = gate_a_verdict(ef)
    print(f"GATE A (re-specified bar): {tag}\n  {why}")
    print("=" * 78)

    print("\n--- SECOND FIGURE, kept separate: delivery vs the cadence the use needs ---")
    print(use_cadence_report(df).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())

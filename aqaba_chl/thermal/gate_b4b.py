"""Tasks 3 and 4 — the matchup ladder, and wind-dependence of the skin/bulk offset.

    python -m aqaba_chl.thermal.gate_b4b

REGISTERED BEFORE RUNNING (follow-up Tasks 3 and 4)
----------------------------------------------------
**Task 3 — the ladder.** Report ``n``, bias, RMSE and the **bias confidence interval** at
``±0``, ``±1`` and ``±2`` days, for both in-situ sources.

> ⚠ **Registered in advance: ±0 remains the headline** unless the degradation at a wider window
> is negligible. The widened windows are **exploratory**. If the bias CI stops spanning zero at a
> wider window, that must be reported *with* an explicit judgement of whether it is a real
> resolution of the cool-skin question or an artefact of adding correlated observations — because
> widening the window adds days that are not independent of the ones already in, and a CI that
> narrows purely from a larger correlated ``n`` has resolved nothing.

**Task 4 — wind.** Test whether the satellite-minus-in-situ difference varies with 10 m wind
speed **in the direction cool-skin physics predicts**: the cool skin is thickest and the offset
largest at low wind, and is eroded by mixing at high wind. So the registered expectation is a
**positive** slope of (satellite − in-situ) against wind speed — the satellite should look less
cold, relative to bulk, as wind rises.

> ⚠ **No intercept is fitted anywhere**, here or in :mod:`aqaba_chl.thermal.gate_b34`. The
> existing guard test stays in force. A slope through the data is reported as a *slope*, and the
> offset itself is never absorbed into a constant.

THE SECOND IN-SITU SOURCE
-------------------------
Task 2 found the NMP pier record: **4,240 valid near-daily water temperatures, 2004-2018**,
sampled 07:00-09:00 local against a ~10:00 overpass. That is two orders of magnitude more
coincidences than the 18 monthly CTD matchups.

⚠ **It is a pier, and that is a real limitation, not a footnote.** A shore station in shallow
water is thermally unrepresentative of the open gulf, and the satellite pixel over it is
nearshore. It is reported **separately from** the CTD, never pooled with it, because they measure
different water.

⚠ **15 readings of exactly 0.0 C are a sentinel**, as with the Secchi zeros. Excluded.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd

from .. import config

log = logging.getLogger(__name__)

#: Registered ladder, in days.
WINDOWS = (0, 1, 2)

#: The pier station's coordinates — the IUI pier.
PIER = config.NMP_STATIONS["IUI"]

#: ⚠ Physically impossible for this basin: winter surface minimum is ~20-21 C. Values below this
#: are instrument or transcription faults, not measurements, and are excluded with a count.
PIER_MIN_PLAUSIBLE_C = 15.0


def load_pier() -> pd.DataFrame:
    frames = []
    for span in ("2004_2018", "2018_2019"):
        path = config.RAW / "Aqaba" / "nmp" / f"Pier_SST_Chla_{span}.csv"
        if path.exists():
            frames.append(pd.read_csv(path))
    d = pd.concat(frames, ignore_index=True)
    d["date"] = pd.to_datetime(d["Date"], errors="coerce", format="mixed",
                               dayfirst=True).dt.normalize()
    d["temp"] = pd.to_numeric(d["Temperature(deg C)"], errors="coerce")
    n0 = int((d["temp"] == 0).sum())
    nlow = int(((d["temp"] > 0) & (d["temp"] < PIER_MIN_PLAUSIBLE_C)).sum())
    if n0 or nlow:
        log.warning("pier: %d zero sentinels and %d readings below %.0f C excluded",
                    n0, nlow, PIER_MIN_PLAUSIBLE_C)
    d = d[d["temp"] >= PIER_MIN_PLAUSIBLE_C].dropna(subset=["date"])
    return d.groupby("date", as_index=False)["temp"].mean().rename(
        columns={"temp": "insitu_C"})


def ladder(sat: pd.DataFrame, insitu: pd.DataFrame, label: str,
           rng: np.random.Generator) -> pd.DataFrame:
    """n, bias, RMSE and a bootstrap CI on the bias at each registered window."""
    rows = []
    for w in WINDOWS:
        pairs = []
        for r in sat.itertuples():
            m = insitu[(insitu["date"] >= r.date - pd.Timedelta(days=w))
                       & (insitu["date"] <= r.date + pd.Timedelta(days=w))]
            if m.empty:
                continue
            pairs.append(r.sat_C - float(m["insitu_C"].mean()))
        if len(pairs) < 3:
            continue
        d = np.asarray(pairs)
        boot = [np.mean(rng.choice(d, len(d), replace=True)) for _ in range(4000)]
        rows.append({"source": label, "window_d": w, "n": len(d),
                     "bias_K": float(d.mean()), "rmse_K": float(np.sqrt((d ** 2).mean())),
                     "sd_K": float(d.std()),
                     "bias_ci_lo": float(np.percentile(boot, 2.5)),
                     "bias_ci_hi": float(np.percentile(boot, 97.5)),
                     "ci_spans_zero": bool(np.percentile(boot, 2.5) < 0
                                           < np.percentile(boot, 97.5))})
    return pd.DataFrame(rows)


def wind_series() -> pd.Series:
    """Daily 10 m wind speed. Sourced from the consolidated daily table."""
    for p in ("data/Ocean_Hackathon/data/processed/daily_analysis.parquet",
              "data/processed/daily_analysis.parquet"):
        try:
            d = pd.read_parquet(p)
        except Exception as exc:  # noqa: BLE001 — a missing candidate path is expected
            log.debug("wind source %s unavailable: %s", p, exc)
            continue
        if "wind_speed_mean" in d:
            s = d["wind_speed_mean"].dropna()
            s.index = pd.DatetimeIndex(s.index).normalize()
            return s
    return pd.Series(dtype=float)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--matchups", default="data/processed/thermal_matchups_qa.csv")
    p.add_argument("--sat-series", default="data/processed/pier_sat_series.csv")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    pd.set_option("display.width", 170, "display.float_format", lambda v: f"{v:.3f}")
    rng = np.random.default_rng(20260807)

    ctd = pd.read_csv(args.matchups, parse_dates=["date"])
    ctd_sat = ctd.rename(columns={"st_delivered_C": "sat_C"})[["date", "sat_C", "ctd_temp_C"]]

    print("=" * 78)
    print("TASK 3 — matchup ladder (±0 is the headline; wider windows are exploratory)")
    print("=" * 78)
    ctd_insitu = ctd[["date", "ctd_temp_C"]].rename(columns={"ctd_temp_C": "insitu_C"})
    tab = ladder(ctd_sat, ctd_insitu, "CTD", rng)
    print(tab.to_string(index=False))

    pier = load_pier()
    print(f"\npier in-situ: {len(pier)} daily values, "
          f"{pier['date'].min().date()} .. {pier['date'].max().date()}")
    import os
    if os.path.exists(args.sat_series):
        sat = pd.read_csv(args.sat_series, parse_dates=["date"])
        tp = ladder(sat, pier, "PIER", rng)
        print("\n--- pier ladder (reported SEPARATELY — a shore station is not open water) ---")
        print(tp.to_string(index=False))
        tab = pd.concat([tab, tp], ignore_index=True)
    else:
        print(f"  (no satellite series at {args.sat_series} yet — run extract_pier_sat first)")

    print("\n" + "=" * 78)
    print("TASK 4 — does the offset vary with wind, as cool-skin physics predicts?")
    print("=" * 78)
    w = wind_series()
    if w.empty:
        print("  no wind series available")
        return 0
    ctd_sat = ctd_sat.assign(diff=ctd_sat["sat_C"] - ctd_sat["ctd_temp_C"])
    j = ctd_sat.merge(w.rename("wind").reset_index().rename(columns={"index": "date"}),
                      on="date", how="inner")
    print(f"  matchups with wind: {len(j)} of {len(ctd_sat)}")
    if len(j) >= 8:
        from scipy import stats as st
        r, pv = st.spearmanr(j["wind"], j["diff"])
        slope = float(np.polyfit(j["wind"], j["diff"], 1)[0])
        print(f"  Spearman(wind, sat-insitu) = {r:+.3f} (p={pv:.4f})")
        print(f"  slope = {slope:+.4f} K per m/s")
        print("  ⚠ registered expectation: POSITIVE — the cool skin is eroded by mixing, so the")
        print("    satellite should look less cold relative to bulk as wind rises")
    else:
        print("  too few matchups with wind to test")
    return 0


if __name__ == "__main__":
    sys.exit(main())

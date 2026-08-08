"""Landsat cross-sensor calibration — the QC layer's first application, on our own record.

    python -m aqaba_chl.qc.cross_sensor

WHY THIS IS A QC PROBLEM AND NOT A CALIBRATION ERRAND
------------------------------------------------------
The 42-year thermal record spans TM (120 m), ETM+ (60 m) and TIRS (100 m). A trend or a marine
heatwave climatology computed across an instrument boundary inherits any offset at that boundary,
and Degree Heating Weeks is an *accumulation* — a 0.3 K bias does not average out, it integrates.
So the question "is there a step at the boundary, and is it an artefact" is precisely
:func:`aqaba_chl.qc.checks.era_step`, and this module is that check pointed at our own data.

⚠⚠ **THE 42-YEAR RECORD IS AN ARCHIVE CENSUS, NOT A PROCESSED SERIES.** ``NUMBERS.md`` reports
"Landsat thermal archive 1984-04-15 → present, 42 yr" and that row is honest: it is Gate B2's
count of *scenes in the STAC catalogue*. What is actually processed to temperatures on disk is
``data/processed/thermal_pixel_noise.csv`` — **2013-04-08 to 2026-07-24, Landsat 8 and 9 only.**
So of the three instrument boundaries the foundation brief names, exactly one can be tested today:

```text
  L5 / L7   from 1999   ✗  neither instrument processed — scenes not downloaded
  L7 / L8   from 2013   ✗  L7 not processed
  L8 / L9   from 2021   ✓  128 vs 125 scenes in the common period — TESTED BELOW
```

**Testing the other two is not analysis work, it is ingest work**, and it is the real prerequisite
for the marine-heatwave variable. Reporting it as "calibration pending" would hide that.

⚠⚠ **L8 AND L9 NEVER IMAGE THIS SITE ON THE SAME DAY.** They fly the same WRS-2 paths eight days
out of phase, by design. Measured on this record: of 76 Landsat-9 days, **68 are exactly 8 days
from the nearest Landsat-8 day** and none is closer than 5. So the obvious method — match same-day
scenes and difference them — has no sample at all, and the naive nearest-neighbour version at a
±8 day window returns **+0.424 K with sd 0.989 K**, which is dominated by real sea-surface change
over eight days rather than by anything about the sensors.

**The method that works instead** removes the seasonal cycle first and compares anomaly
*distributions* over the common period, which needs no pairing:

1. fit a two-harmonic day-of-year climatology on the whole record;
2. take each scene's anomaly from it;
3. compare the L8 and L9 anomaly means over 2021-11-10 onward;
4. **block by month and by path/row** and re-estimate, because unequal seasonal or footprint
   sampling would otherwise masquerade as a sensor offset.

Step 4 is not optional. December carries 18 L9 scenes against 11 L8, and a residual seasonal
term in the climatology would show up as a bias without it.
"""

from __future__ import annotations

import argparse
import sys

import numpy as np
import pandas as pd

from .. import config
from . import Flag

SERIES = config.PROCESSED / "thermal_pixel_noise.csv"

#: Landsat 9 became operational over this site on this date; the common period starts here.
L9_START = "2021-11-10"

#: Two harmonics. A single annual harmonic leaves visible structure in a basin whose spring
#: warming and autumn cooling are not symmetric; more than two starts fitting the sampling.
N_HARMONICS = 2

#: The per-pixel spatial noise floor already measured for this instrument, K. Any offset below
#: this is not resolvable and must not be corrected for.
PIXEL_NOISE_K = 0.112


def load(path=SERIES) -> pd.DataFrame:
    d = pd.read_csv(path, parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    d["doy"] = d.date.dt.dayofyear
    d["month"] = d.date.dt.month
    # WRS-2 path/row out of the scene id, so footprint imbalance can be blocked on.
    d["path_row"] = d.id.str.extract(r"_(\d{6})_")[0]
    return d


def anomalies(d: pd.DataFrame, value: str = "mean_C") -> pd.Series:
    """Departure from a harmonic day-of-year climatology fitted on the whole record.

    ⚠ The climatology is fitted on **both** instruments pooled. If an offset exists, the fit sits
    between them and both anomaly means are pulled toward each other — so this **attenuates** the
    estimate rather than inventing one. Stated because the opposite choice (fit on L8 only) would
    have the opposite, non-conservative bias.
    """
    w = 2 * np.pi * d.doy.to_numpy(float) / 365.25
    cols = [np.ones_like(w)]
    for k in range(1, N_HARMONICS + 1):
        cols += [np.sin(k * w), np.cos(k * w)]
    X = np.column_stack(cols)
    y = d[value].to_numpy(float)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return pd.Series(y - X @ beta, index=d.index, name="anom")


def pairing_gap_census(d: pd.DataFrame) -> dict[int, int]:
    """How many days separate each L9 acquisition from the nearest L8 one. See the docstring."""
    day = d.date.dt.normalize()
    i8 = np.unique(day[d.platform == "landsat-8"].to_numpy().astype("datetime64[D]").astype(int))
    i9 = np.unique(day[d.platform == "landsat-9"].to_numpy().astype("datetime64[D]").astype(int))
    gaps = [int(np.min(np.abs(i8 - t))) for t in i9]
    return dict(sorted(pd.Series(gaps).value_counts().items()))


def blocked_offset(d: pd.DataFrame, by, *, n_boot: int = 10_000, seed: int = 20260808,
                   min_per_block: int = 3) -> dict:
    """L8 − L9 anomaly difference computed **inside** each block, then averaged over blocks.

    Blocking is what turns a difference of means into an estimate that unequal sampling cannot
    fake. The bootstrap resamples **blocks**, not observations, because the blocks are the
    independent units once the within-block difference has been taken.
    """
    rng = np.random.default_rng(seed)
    diffs = []
    for _, g in d.groupby(by):
        a = g.loc[g.platform == "landsat-8", "anom"]
        b = g.loc[g.platform == "landsat-9", "anom"]
        if len(a) >= min_per_block and len(b) >= min_per_block:
            diffs.append(a.mean() - b.mean())
    diffs = np.asarray(diffs, float)
    if len(diffs) < 2:
        return {"flag": Flag.NOT_EVALUATED, "n_blocks": len(diffs),
                "verdict": "too few usable blocks"}
    boot = np.array([rng.choice(diffs, len(diffs), True).mean() for _ in range(n_boot)])
    lo, hi = (float(v) for v in np.percentile(boot, [2.5, 97.5]))
    excl = lo * hi > 0
    return {"flag": Flag.FAIL if excl else Flag.GOOD, "offset_K": float(diffs.mean()),
            "ci": (lo, hi), "n_blocks": len(diffs),
            "n_positive": int((diffs > 0).sum()), "excludes_zero": excl,
            "verdict": (f"L8 − L9 = {diffs.mean():+.3f} K  95% CI [{lo:+.3f}, {hi:+.3f}]  "
                        f"over {len(diffs)} blocks, {int((diffs>0).sum())} positive  "
                        f"{'EXCLUDES ZERO' if excl else 'spans zero'}")}


def run(path=SERIES) -> dict:
    d = load(path)
    d["anom"] = anomalies(d)
    ov = d[d.date >= L9_START].copy()

    naive = _naive_nearest(d)
    est = {
        "unblocked": _difference_of_means(ov),
        "month": blocked_offset(ov, "month"),
        "path_row": blocked_offset(ov, "path_row"),
        "month x path_row": blocked_offset(ov, ["month", "path_row"]),
    }
    headline = est["month x path_row"]

    from .checks import era_step
    step = era_step(ov.date, ov.anom, ov.platform)

    return {"n_total": len(d), "span": (str(d.date.min().date()), str(d.date.max().date())),
            "platforms": d.platform.value_counts().to_dict(),
            "overlap_n": ov.platform.value_counts().to_dict(),
            "gap_census": pairing_gap_census(d), "naive": naive,
            "estimates": est, "headline": headline, "era_step": step,
            "resolvable": abs(headline.get("offset_K", 0.0)) > PIXEL_NOISE_K}


def _difference_of_means(ov: pd.DataFrame) -> dict:
    """Plain L8 − L9 anomaly difference over the common period, with no blocking at all.

    Reported so the blocked estimates below have something to move away from. On its own it is
    the weaker number: unequal seasonal or footprint sampling between the two instruments would
    enter it undetected, which is exactly what blocking rules out.
    """
    a = ov.loc[ov.platform == "landsat-8", "anom"].to_numpy(float)
    b = ov.loc[ov.platform == "landsat-9", "anom"].to_numpy(float)
    diff = float(a.mean() - b.mean())
    se = float(np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))
    lo, hi = diff - 1.96 * se, diff + 1.96 * se
    return {"flag": Flag.FAIL if lo * hi > 0 else Flag.GOOD, "offset_K": diff, "ci": (lo, hi),
            "n_blocks": 0, "n_positive": 0, "excludes_zero": lo * hi > 0,
            "verdict": (f"L8 − L9 = {diff:+.3f} K  95% CI [{lo:+.3f}, {hi:+.3f}]  "
                        f"n = {len(a)} vs {len(b)}, UNBLOCKED  "
                        f"{'EXCLUDES ZERO' if lo * hi > 0 else 'spans zero'}")}


def _naive_nearest(d: pd.DataFrame, max_gap: int = 8) -> dict:
    """The wrong method, computed on purpose so the report can show what it would have said."""
    day = d.date.dt.normalize()
    l8 = d[d.platform == "landsat-8"].groupby(day).mean_C.mean().sort_index()
    l9 = d[d.platform == "landsat-9"].groupby(day).mean_C.mean().sort_index()
    i8 = l8.index.to_numpy().astype("datetime64[D]").astype(int)
    rows = []
    for t, v9 in zip(l9.index.to_numpy().astype("datetime64[D]").astype(int), l9.to_numpy(),
                     strict=True):
        k = np.abs(i8 - t)
        if k.min() <= max_gap:
            rows.append(l8.to_numpy()[int(np.argmin(k))] - v9)
    a = np.asarray(rows, float)
    return {"n": len(a), "mean_K": float(a.mean()), "sd_K": float(a.std(ddof=1)),
            "max_gap_d": max_gap}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--series", default=SERIES)
    args = ap.parse_args(argv)
    r = run(args.series)

    print("LANDSAT CROSS-SENSOR CALIBRATION — QC layer, first application")
    print(f"  processed series   {r['span'][0]} → {r['span'][1]}, n={r['n_total']}")
    print(f"  platforms          {r['platforms']}")
    print(f"  common period      from {L9_START}: {r['overlap_n']}")
    print("\n  ⚠ boundaries the brief names: L5/L7 and L7/L8 are NOT testable — those scenes are "
          "not processed.\n    Only L8/L9 exists on disk. That gap is ingest work, not analysis.")
    print(f"\n  nearest-L8 gap for each L9 day: {r['gap_census']}")
    n = r["naive"]
    print(f"  ⚠ naive ±{n['max_gap_d']}d pairing would say {n['mean_K']:+.3f} K "
          f"(sd {n['sd_K']:.3f}, n={n['n']}) — dominated by real change over the gap, not a bias")

    print("\n  ANOMALY METHOD, progressively blocked:")
    for name, e in r["estimates"].items():
        print(f"    {name:<18} {e['verdict']}")

    h = r["headline"]
    print(f"\n  HEADLINE  L8 − L9 = {h['offset_K']:+.3f} K, CI [{h['ci'][0]:+.3f}, {h['ci'][1]:+.3f}]")
    resolvable = ("RESOLVABLE — must be corrected before any cross-sensor trend or DHW"
                  if r["resolvable"] else "below the floor — do not correct")
    print(f"  vs the {PIXEL_NOISE_K} K per-pixel noise floor: {resolvable}")
    print(f"\n  within-era slope test: {r['era_step']['verdict']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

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

#: The full-archive series when it exists, else the L8/L9-only one. ⚠ They carry DIFFERENT
#: columns: the archive has ``mean_C_common`` (120 m, cross-sensor comparable) and
#: ``mean_C_native``; the older file has a single ``mean_C`` at 100 m. :func:`load` normalises.
ARCHIVE = config.PROCESSED / "thermal_archive_series.csv"
SERIES = config.PROCESSED / "thermal_pixel_noise.csv"


def default_series():
    """Prefer the 42-year archive. Falls back to the L8/L9 file so this module always runs."""
    return ARCHIVE if ARCHIVE.exists() else SERIES

#: Landsat 9 became operational over this site on this date; the common period starts here.
L9_START = "2021-11-10"

#: Two harmonics. A single annual harmonic leaves visible structure in a basin whose spring
#: warming and autumn cooling are not symmetric; more than two starts fitting the sampling.
N_HARMONICS = 2

#: The per-pixel spatial noise floor already measured for this instrument, K. Any offset below
#: this is not resolvable and must not be corrected for.
PIXEL_NOISE_K = 0.112


def load(path=None) -> pd.DataFrame:
    """Read either series and normalise it to ``value`` + ``sensor``.

    ⚠ ``value`` is ``mean_C_common`` (the 120 m aggregation) whenever the archive is present.
    Using ``mean_C_native`` here would confound a sensor offset with the aggregation scale, since
    TM is 120 m and TIRS is 100 m — see :mod:`aqaba_chl.thermal.archive`.

    ⚠ ``sensor`` is the **instrument** (tm / etm+ / tirs) when available, not the platform.
    Landsat 4 and 5 both carry TM and there is no reason to expect an offset between them; the
    boundary that matters is the instrument change.
    """
    path = path or default_series()
    d = pd.read_csv(path, parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    d["value"] = d["mean_C_common"] if "mean_C_common" in d.columns else d["mean_C"]
    d["sensor"] = d["instrument"] if "instrument" in d.columns else d["platform"]
    d["doy"] = d.date.dt.dayofyear
    d["month"] = d.date.dt.month
    d["year"] = d.date.dt.year
    # WRS-2 path/row out of the scene id, so footprint imbalance can be blocked on.
    d["path_row"] = d.id.str.extract(r"_(\d{6})_")[0]
    return d


def anomalies(d: pd.DataFrame, value: str = "value") -> pd.Series:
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


def overlaps(d: pd.DataFrame, *, min_scenes: int = 10):
    """Every instrument pair whose OPERATING PERIODS intersect, and the intersection.

    ⚠ **The overlap is a date range, not a set of shared calendar years.** Year granularity gave
    Landsat 8 ten extra months before Landsat 9 was operational, which put a within-era trend
    inside one era and flipped the artefact verdict. The window has to be
    ``[max(first_a, first_b), min(last_a, last_b)]`` and nothing wider.

    ⚠ **A pair whose periods never intersect cannot be calibrated against each other at all**, and
    no amount of statistics fixes that — it is a property of the mission timeline. Where the chain
    breaks, the record either side of the break cannot be joined without an external reference.
    """
    out = []
    sensors = sorted(d.sensor.unique())
    span = {s: (g.date.min(), g.date.max()) for s, g in d.groupby("sensor")}
    for i, a in enumerate(sensors):
        for b in sensors[i + 1:]:
            lo, hi = max(span[a][0], span[b][0]), min(span[a][1], span[b][1])
            if lo >= hi:
                continue
            m = (d.date >= lo) & (d.date <= hi)
            na = int((m & (d.sensor == a)).sum())
            nb = int((m & (d.sensor == b)).sum())
            if min(na, nb) >= min_scenes:
                out.append((a, b, (lo, hi)))
    return out


def pair_offset(d: pd.DataFrame, a: str, b: str, window, **kw) -> dict:
    """The blocked offset between two sensors over their operating-period intersection."""
    lo, hi = window
    sub = d[d.sensor.isin((a, b)) & (d.date >= lo) & (d.date <= hi)].copy()
    sub["platform"] = np.where(sub.sensor == a, "landsat-8", "landsat-9")  # reuse the block fn
    r = blocked_offset(sub, ["month", "path_row"], **kw)
    r["pair"] = f"{a} − {b}"
    r["years"] = f"{lo.date()}→{hi.date()}"
    r["n"] = f"{int((sub.sensor == a).sum())} vs {int((sub.sensor == b).sum())}"
    if "verdict" in r:
        r["verdict"] = r["verdict"].replace("L8 − L9", f"{a} − {b}")
    return r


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


def run(path=None) -> dict:
    """Every instrument boundary present in the series, plus the L8/L9 platform check."""
    d = load(path)
    d["anom"] = anomalies(d)

    pairs = overlaps(d)
    results = [pair_offset(d, a, b, win) for a, b, win in pairs]

    # Sensors present but never overlapping anything — the chain breaks here and cannot be joined.
    linked = {s for a, b, _ in pairs for s in (a, b)}
    orphans = sorted(set(d.sensor.unique()) - linked)

    # The original L8/L9 check, which is a PLATFORM split inside one instrument (TIRS).
    plat = d[d.platform.isin(("landsat-8", "landsat-9"))] if "platform" in d.columns else \
        d.iloc[0:0]
    l8l9 = None
    if len(plat) and plat.platform.nunique() == 2:
        ov = plat[plat.date >= L9_START]
        if len(ov) > 20:
            l8l9 = blocked_offset(ov, ["month", "path_row"])

    # ⚠ era_step must see ONLY the shared period. Run on the full record, an instrument that
    # operated far longer than its neighbour carries years the other never saw, and the
    # difference of means answers a question about coverage rather than about calibration.
    from .checks import era_step
    if pairs:
        a, b, (lo, hi) = pairs[0]
        sub = d[d.sensor.isin((a, b)) & (d.date >= lo) & (d.date <= hi)]
        step = era_step(sub.date, sub.anom, sub.sensor)
        step["scope"] = f"{a} vs {b}, {lo.date()}→{hi.date()} only"
    else:
        step = {"verdict": "no overlapping pair to test", "scope": "—"}

    return {"path": str(path or default_series()), "n_total": len(d),
            "span": (str(d.date.min().date()), str(d.date.max().date())),
            "sensors": d.sensor.value_counts().to_dict(),
            "years_per_sensor": {k: f"{v.min()}-{v.max()}"
                                 for k, v in d.groupby("sensor").year},
            "pairs": results, "orphans": orphans, "l8_l9": l8l9,
            "gap_census": pairing_gap_census(d) if "platform" in d.columns else {},
            "era_step": step}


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
    ap.add_argument("--series", default=None)
    args = ap.parse_args(argv)
    r = run(args.series)

    print("LANDSAT CROSS-SENSOR CALIBRATION — QC layer, first application")
    print(f"  series   {r['path']}")
    print(f"  span     {r['span'][0]} → {r['span'][1]}, n={r['n_total']}")
    for sensor, n in r["sensors"].items():
        print(f"    {sensor:<6} {n:>4} scenes   {r['years_per_sensor'][sensor]}")

    print("\n  INSTRUMENT BOUNDARIES WITH A SHARED PERIOD:")
    if not r["pairs"]:
        print("    NONE — no two instruments share a year. The record cannot be joined.")
    for e in r["pairs"]:
        print(f"    {e['pair']:<14} {e['years']:<10} n={e['n']:<10} {e.get('verdict', '')}")

    if r["orphans"]:
        print(f"\n  ⚠⚠ NOT LINKED TO ANY OTHER INSTRUMENT: {', '.join(r['orphans'])}")
        print("     A record spanning this break cannot be cross-calibrated from these data.")

    if r["l8_l9"]:
        print(f"\n  within TIRS, platform split: {r['l8_l9']['verdict']}")
        res = ("RESOLVABLE — correct before any cross-platform trend or DHW"
               if abs(r["l8_l9"]["offset_K"]) > PIXEL_NOISE_K else "below the noise floor")
        print(f"  vs the {PIXEL_NOISE_K} K per-pixel floor: {res}")

    print(f"\n  within-era slope test ({r['era_step'].get('scope', '')}):"
          f"\n    {r['era_step']['verdict']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

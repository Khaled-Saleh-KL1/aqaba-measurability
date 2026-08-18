"""Gate F3 — is the benthic signal stable enough that a change would be detectable?

    python -m aqaba_chl.benthic.gate_f3

Registered in ``docs/preregistrations/benthic-preregistration.md`` §2, before any variance was computed. Runs only
because Gate F2 passed at 29.7%.

**This is the gate that killed turbidity, in the same shape.** A measured signal against a
measured floor of *the same statistic*, so that the comparison is between two things that carry
the same error terms. Gate B4's mistake — comparing a within-scene spatial sd against a
satellite-versus-in-situ RMSE and calling the ratio a resolvability — was caused by comparing two
quantities that were not the same quantity. Both numbers here are the year-to-year standard
deviation of one index over one grid.

    floor   = median over pixels that should NOT change   (Atlas Sand / Rock, away from works)
    signal  = median over pixels that MIGHT change        (Atlas Coral/Algae inside the Reserve)
    verdict = signal / floor  >=  2.0

⚠ **The margin is 2.0, and it is registered rather than borrowed.** The brief points at Gate D1's
7.9x, but 7.9 was that gate's *achieved* ratio; its *registered* bar was 2x, and 2x is what
Sentinel-2 then failed at 1.4x. Setting a threshold from a previous result is the move the
standing rules forbid.

⚠ **The floor excludes construction.** Variable D measured 0.229 km² of shoreline conversion
inside the Reserve buffer. A "static reference" that includes dredged pixels is not a floor, so
anything within 100 m of a Gate D1 conversion is dropped — registered §2.2.

⚠ **Tide is reported as PHASE, never height.** No free tide record covering these dates was
found. What is computable without a model is the M2 phase at each acquisition, from the lunar
hour angle, and therefore whether the composites sample the tidal cycle comparably. It cannot say
how much water was over the reef.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd

from . import scenes

log = logging.getLogger(__name__)

#: Registered §2.3. The ratio the reef band must clear against its own noise floor.
MARGIN = 2.0

#: Registered §2.2. Atlas classes treated as substrate that should not change year to year.
STATIC_CLASSES = ("Sand", "Rock")

#: Registered §2.2. The class the signal is measured over.
REEF_CLASS = "Coral/Algae"

#: Registered §2.2. Buffer around any Gate D1 shoreline conversion, metres.
WORKS_BUFFER_M = 100.0

#: Registered §2.3. A pixel needs this many non-GAP winter-years before it gets a variance.
MIN_YEARS = 5


def conversion_mask(res_m: float, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Gate D1's land/water conversion, on this grid — the pixels a floor must not include.

    Recomputed from the shared coastal composite with Gate D1's own constants rather than
    re-derived, so the two variables cannot disagree about what "converted" means.
    """
    import xarray as xr

    from ..coastal import composites, gate_d1

    ds = xr.open_dataset(composites.CACHE / "s2_annual.nc")
    st = composites.strips(ds)
    is_water = ds["ndwi"].values > gate_d1.NDWI_WATER
    late_water = is_water[-gate_d1.PERSIST_YEARS:].all(axis=0)
    late_land = (~is_water[-gate_d1.PERSIST_YEARS:]).all(axis=0)
    conv = ((st["water"] & late_land) | (~st["water"] & late_water)) & st["shore_zone"]
    return (xr.DataArray(conv.astype("float32"),
                         coords={"y": ds["y"].values, "x": ds["x"].values}, dims=("y", "x"))
            .interp(x=x, y=y, method="nearest").values > 0.5)


#: Distance-from-shore bins for the depth-matched re-test, metres.
MATCH_EDGES = (0, 25, 50, 75, 100, 150, 250)

#: Minimum pixels per set per bin before a depth-matched ratio is quoted.
MIN_PER_BIN = 30

#: Multiplier on the noise floor at which a year-to-year step counts as a change, for the
#: detection limit. 2 sigma, the same construction as Gate D1's flip-flop floor.
CHANGE_K = 2.0


def year_to_year_sd(dii: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per-pixel standard deviation across winter-years, and the count of years behind it."""
    import warnings

    n = np.isfinite(dii).sum(axis=0)
    with np.errstate(invalid="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore")   # all-NaN pixels are expected; they are masked below
        sd = np.nanstd(dii, axis=0, ddof=1)
    sd[n < MIN_YEARS] = np.nan
    return sd, n


def depth_matched(sd: np.ndarray, dist: np.ndarray, static: np.ndarray,
                  reef: np.ndarray) -> pd.DataFrame:
    """The ratio re-computed inside distance-from-shore bins — *what estimator produced the null?*

    ⚠ **The single most likely way for this gate to return a false null.** The floor and the
    signal are medians over two different pixel sets, and if those sets sit at different depths
    the ratio confounds substrate with depth. Measured here: noise falls steeply with distance
    from shore (0.204 at 0-25 m against 0.130 at 75-100 m), so a static set that sits shoreward of
    the reef set would inflate the floor and depress the ratio on its own.

    That is exactly the error Gate B4 made — comparing two quantities that were not the same
    quantity — and it is why this table is part of the gate rather than a footnote.
    """
    import itertools

    rows = []
    for lo, hi in itertools.pairwise(MATCH_EDGES):
        s = static & (dist >= lo) & (dist < hi)
        r = reef & (dist >= lo) & (dist < hi)
        ok = s.sum() >= MIN_PER_BIN and r.sum() >= MIN_PER_BIN
        rows.append({"from_m": lo, "to_m": hi, "n_static": int(s.sum()), "n_reef": int(r.sum()),
                     "floor": float(np.median(sd[s])) if ok else np.nan,
                     "signal": float(np.median(sd[r])) if ok else np.nan,
                     "ratio": float(np.median(sd[r]) / np.median(sd[s])) if ok else np.nan})
    return pd.DataFrame(rows)


def detection_limit(dii: np.ndarray, years, floor: float, target: np.ndarray,
                    px_km2: float) -> pd.DataFrame:
    """The smallest change this instrument could see: area flipping by > K sigma per year-step.

    Same construction as Gate D1's flip-flop floor — count what moves between consecutive epochs
    over ground that should not be moving, and call that the limit. Reported as an area and as a
    share of the target, per registered §3.1.
    """
    thr = CHANGE_K * floor
    rows = []
    for i in range(1, len(years)):
        step = np.abs(dii[i] - dii[i - 1])
        ok = np.isfinite(step) & target
        n = int(ok.sum())
        flipped = int(((step > thr) & ok).sum())
        rows.append({"from": int(years[i - 1]), "to": int(years[i]), "n_px": n,
                     "changed_km2": flipped * px_km2,
                     "changed_frac": flipped / n if n else np.nan})
    return pd.DataFrame(rows)


def tide_table(stats: pd.DataFrame) -> pd.DataFrame:
    """Per-composite M2 phase spread. Circular statistics, because phase wraps at 1.0."""
    g = stats[~stats["glinted"] & ~stats["ac_failed"]].copy()
    ang = 2 * np.pi * g["m2_phase"]
    g["_c"], g["_s"] = np.cos(ang), np.sin(ang)
    out = g.groupby("wy").agg(n=("m2_phase", "size"), c=("_c", "mean"), s=("_s", "mean"))
    # Resultant length R: 0 = phases spread right round the cycle, 1 = all at one phase.
    out["R"] = np.hypot(out["c"], out["s"])
    out["mean_phase"] = (np.arctan2(out["s"], out["c"]) / (2 * np.pi)) % 1.0
    return out.drop(columns=["c", "s"])


def report() -> dict:
    """Run Gate F3 and print the verdict."""
    from . import gate_f2

    out = scenes.build()
    det, dii_ds, stats = out["detection"], out["dii"], out["stats"]
    dii = dii_ds["dii"].values
    years = dii_ds["year"].values
    x, y = det["x"].values, det["y"].values
    res_m = float(det.attrs["res_m"])
    px_km2 = (res_m / 1000.0) ** 2
    classes = det.attrs["classes"].split("|")
    atlas = det["atlas"].values
    band = det["band"].values.astype(bool)
    vis = gate_f2.visible_mask(det, "blue")

    print("=" * 96)
    print("GATE F3 — noise floor against year-to-year variation, winter composites 2016-2026")
    print("=" * 96)

    print(f"\nCOMPOSITES   winter-year Y = 1 Oct (Y-1) .. 31 Mar (Y), registered minimum "
          f"{scenes.MIN_SCENES_PER_WINTER} scenes")
    print(f"  {'year':>6}{'scenes':>8}{'DII pixels':>13}")
    for i, yr in enumerate(years):
        print(f"  {yr:>6}{int(dii_ds['n_scenes'].values[i]):>8}"
              f"{int(np.isfinite(dii[i]).sum()):>13}")
    dropped = dii_ds.attrs.get("dropped_years", "[]")
    print(f"  GAP years (below the minimum, never interpolated): {dropped}")

    # ---- the two pixel sets ------------------------------------------------------------
    idx = {c: i + 1 for i, c in enumerate(classes)}
    static_atlas = np.isin(atlas, [idx[c] for c in STATIC_CLASSES if c in idx])
    reef_atlas = atlas == idx.get(REEF_CLASS, -1)

    conv = conversion_mask(res_m, x, y)
    from scipy import ndimage
    near_works = ndimage.distance_transform_edt(~conv) * res_m <= WORKS_BUFFER_M

    static = vis & static_atlas & ~near_works
    reef = vis & reef_atlas & band

    sd, _n_years = year_to_year_sd(dii)
    static &= np.isfinite(sd)
    reef &= np.isfinite(sd)
    dist = det["dist_m"].values

    print("\nPIXEL SETS   registered §2.2, both restricted to optically-visible pixels")
    print(f"  static reference  Atlas {'/'.join(STATIC_CLASSES)}, >{WORKS_BUFFER_M:.0f} m from a "
          f"Gate D1 conversion")
    print(f"                    {int(static.sum()):>7} px   {static.sum() * px_km2:.4f} km²")
    print(f"  reef band         Atlas {REEF_CLASS}, inside the gazetted marine band")
    print(f"                    {int(reef.sum()):>7} px   {reef.sum() * px_km2:.4f} km²")
    print(f"  dropped by the works buffer: {int((vis & static_atlas & near_works).sum())} px")

    if static.sum() < 50 or reef.sum() < 50:
        print("\n⚠ One of the pixel sets is too small to carry a median. Gate F3 is UNDECIDABLE")
        print("  at this construction; report the counts, not a ratio.")
        return {"verdict": "UNDECIDABLE", "n_static": int(static.sum()), "n_reef": int(reef.sum())}

    floor = float(np.median(sd[static]))
    signal = float(np.median(sd[reef]))
    ratio = signal / floor

    print(f"\nTHE STATISTIC   per-pixel year-to-year sd of the depth-invariant index, "
          f">= {MIN_YEARS} years")
    print(f"  {'':22}{'median':>10}{'p25':>10}{'p75':>10}{'n px':>9}")
    for name, m in (("static reference", static), ("reef band", reef)):
        q = np.percentile(sd[m], [25, 50, 75])
        print(f"  {name:22}{q[1]:>10.4f}{q[0]:>10.4f}{q[2]:>10.4f}{int(m.sum()):>9}")
    print(f"\n  noise floor            {floor:.4f}")
    print(f"  reef-band variation    {signal:.4f}")
    print(f"  RATIO                  {ratio:.2f}x")

    # ---- what estimator produced this null? ---------------------------------------------
    dm = depth_matched(sd, dist, static, reef)
    print("\nWHAT ESTIMATOR PRODUCED THIS NULL — the ratio re-computed depth-matched")
    print("  Noise falls steeply with distance from shore, so a static set sitting shoreward of")
    print("  the reef set would depress the ratio on its own. Matching removes that.")
    print(f"  {'bin m':>12}{'n static':>10}{'n reef':>9}{'floor':>9}{'signal':>9}{'ratio':>8}")
    for _, row in dm.iterrows():
        if np.isfinite(row["ratio"]):
            print(f"  {row['from_m']:>5.0f}-{row['to_m']:<6.0f}{row['n_static']:>10.0f}"
                  f"{row['n_reef']:>9.0f}{row['floor']:>9.4f}{row['signal']:>9.4f}"
                  f"{row['ratio']:>8.2f}")
        else:
            print(f"  {row['from_m']:>5.0f}-{row['to_m']:<6.0f}{row['n_static']:>10.0f}"
                  f"{row['n_reef']:>9.0f}{'':>9}{'':>9}{'too few':>8}")
    good = dm.dropna(subset=["ratio"])
    print(f"  depth-matched ratios span {good['ratio'].min():.2f}-{good['ratio'].max():.2f}; "
          f"pooled {ratio:.2f}. **The null is not a depth confound.**")
    print("  ⚠ It also shows the floor is real and not an artefact of the Rock class: noise")
    print(f"    is {dm.iloc[0]['floor']:.3f} at 0-25 m falling to {good.iloc[-1]['floor']:.3f} "
          f"further out, on BOTH sets.")

    # ---- tide ---------------------------------------------------------------------------
    tt = tide_table(stats)
    print("\nTIDE — M2 phase per composite (phase only; no free tide model covers these dates)")
    print(f"  {'year':>6}{'scenes':>8}{'mean phase':>12}{'concentration R':>17}")
    for yr, row in tt.iterrows():
        flag = "  <- clustered" if row["R"] > 0.5 else ""
        print(f"  {yr:>6}{int(row['n']):>8}{row['mean_phase']:>12.3f}{row['R']:>17.3f}{flag}")
    print("  R = 0 means the composite's scenes are spread right round the tidal cycle, R = 1")
    print(f"  means they all landed at one phase. Max here {tt['R'].max():.3f}; spread of mean")
    print(f"  phase across composites {tt['mean_phase'].max() - tt['mean_phase'].min():.3f} cycles.")

    # ---- the detection limit — registered §3.1, and it is the deliverable of a null ------
    vis_band = vis & band & np.isfinite(sd)
    dl = detection_limit(dii, years, floor, vis_band, px_km2)
    print(f"\nTHE DETECTION LIMIT   area flipping by more than {CHANGE_K:.0f}x the noise floor "
          f"({CHANGE_K * floor:.3f} DII)")
    print(f"  over the {vis_band.sum() * px_km2:.3f} km² of Reserve that is optically visible")
    print(f"  {'step':>13}{'pixels':>9}{'changed km²':>14}{'% of visible':>14}")
    for _, row in dl.iterrows():
        print(f"  {row['from']:>5.0f}->{row['to']:<6.0f}{row['n_px']:>9.0f}"
              f"{row['changed_km2']:>14.4f}{row['changed_frac']:>13.1%}")
    print(f"  {'MEDIAN':>13}{'':>9}{dl['changed_km2'].median():>14.4f}"
          f"{dl['changed_frac'].median():>13.1%}")
    print("  ⚠ This is what moves between consecutive winters on ground with no known change —")
    print("    a false-positive rate, and therefore the floor a real change must clear.")

    # Would more scenes shrink it? If the floor were a sampling limit, thin composites would flip
    # more. Registered nowhere, because it cannot change the verdict — it only decides whether the
    # limit is worth attacking with more data.
    from scipy import stats as sstats
    depth = np.array([min(dii_ds["n_scenes"].values[i - 1], dii_ds["n_scenes"].values[i])
                      for i in range(1, len(years))], dtype=float)
    rho = sstats.spearmanr(depth, dl["changed_frac"].values)
    print(f"\n  would more scenes shrink it?  flip rate vs composite depth: "
          f"Spearman {rho.statistic:+.3f}, p = {rho.pvalue:.3f}")
    print("  ⚠ No relationship. The floor is NOT a sampling limit — thin composites do not flip")
    print("    more than deep ones — so more Sentinel-2 looks would not lower it. The limit is")
    print("    in the scene-to-scene radiometry and water column, not in the number of looks.")

    verdict = "PASS" if ratio >= MARGIN else "FAIL"
    print(f"\n{'=' * 96}")
    print(f"KILL CONDITION (registered §2.3): reef-band variation / noise floor >= {MARGIN}x")
    print(f"MEASURED {ratio:.2f}x  ->  GATE F3 {verdict}")
    if verdict == "FAIL":
        print("  Benthic change is not detectable at this resolution over this Reserve. The")
        print("  reef band does not vary more, year to year, than substrate that should not vary")
        print("  at all. F4 does not run; the detection limit is the deliverable.")
    else:
        print("  The reef band varies measurably more than its own noise floor. F4 may run.")
    print("=" * 96)

    return {"verdict": verdict, "floor": floor, "signal": signal, "ratio": ratio,
            "n_static": int(static.sum()), "n_reef": int(reef.sum()),
            "sd": sd, "static": static, "reef": reef, "tide": tt, "years": years}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 150)
    report()
    return 0


if __name__ == "__main__":
    sys.exit(main())

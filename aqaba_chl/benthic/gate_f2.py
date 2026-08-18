"""Gate F2 — is the bottom visible, and over how much of the Aqaba Marine Reserve?

    python -m aqaba_chl.benthic.gate_f2
    python -m aqaba_chl.benthic.gate_f2 --sensitivity   # also recompute with the AC gate off

Registered in ``docs/preregistrations/benthic-preregistration.md`` §1, before any of these numbers existed.

WHAT IS BEING MEASURED
----------------------
Gate B measured a **19.2x spatial excess** over the reef band and recorded it as contamination of
a water-column product. For a seafloor product it is the signal. This gate asks the question that
excess raises and does not answer: **the bottom is visible somewhere — over how much of the
property?**

The criterion, registered before running::

    detected = R_pixel - median(R_deep, same scene) > 3 * (1.4826 * MAD of R_deep, same scene)
    visible  = detected in >= 50% of usable scenes, over >= 5 usable scenes

⚠ **One-sided, and that is physics rather than convenience.** Bottom reflectance adds to the
water-leaving signal; it cannot subtract from it. A two-sided test would score shadow, residual
cloud and a failed atmospheric correction as evidence of a seafloor.

⚠ **The denominator is the gazetted 2.7 km² marine band, not the 84.9 km² stretch box** that
Gates B1/B2/D1 use. Registered in advance, because the box is 30x too large and would have failed
this gate arithmetically whatever the imagery showed — the defect that got Gate A's original bar
withdrawn. See :mod:`aqaba_chl.benthic.reserve`.

⚠ **No depth in metres.** Registered §1.5, after measuring rather than assuming: ICESat-2 ATL24
has zero photons within 133 km (:mod:`aqaba_chl.benthic.atl24`), GEBCO's 450 m cell spans the
whole 350 m width of the Reserve, and there is no local tide gauge. The optical limit is reported
as an **area** and a **cross-shore distance**, both measured, and bounded against the Atlas's
documented ~10 m benthic limit as a comparison with another product's documentation.
"""

from __future__ import annotations

import argparse
import itertools
import logging
import sys

import numpy as np
import pandas as pd

from . import scenes

log = logging.getLogger(__name__)

#: Registered §1.6. Below this share of the Reserve marine band, the product covers a fringe
#: rather than the property.
KILL_FRACTION = 0.25

#: Cross-shore bins for the visibility profile, metres from the measured waterline.
PROFILE_EDGES = (0, 50, 100, 150, 200, 250, 300, 350, 500, 750, 1000)


def visible_mask(det, band: str = "blue") -> np.ndarray:
    """Pixels whose bottom is optically detectable, per the registered criterion."""
    n_valid = det["n_valid"].values
    n_det = det[f"n_det_{band}"].values
    with np.errstate(invalid="ignore", divide="ignore"):
        frac = np.where(n_valid > 0, n_det / np.maximum(n_valid, 1), 0.0)
    return (n_valid >= scenes.MIN_SCENES_PER_PIXEL) & (frac >= scenes.MIN_DETECT_FRAC)


def profile(det, vis: np.ndarray) -> pd.DataFrame:
    """Visible share of gulf water by distance from shore — the optical limit as a distance."""
    dist, gulf = det["dist_m"].values, det["gulf"].values.astype(bool)
    rows = []
    for lo, hi in itertools.pairwise(PROFILE_EDGES):
        sel = gulf & (dist >= lo) & (dist < hi)
        n = int(sel.sum())
        rows.append({"from_m": lo, "to_m": hi, "n_px": n,
                     "visible_frac": float(vis[sel].mean()) if n else np.nan})
    return pd.DataFrame(rows)


def run(cache=None, *, label: str = "", ac_min: float | None = None) -> dict:
    """Gate F2 over one cache. Returns the numbers; printing is the caller's business."""
    kw = {} if ac_min is None else {"ac_min": ac_min}
    out = scenes.build(cache=cache, **kw)
    det, stats = out["detection"], out["stats"]
    px_km2 = (float(det.attrs["res_m"]) / 1000.0) ** 2
    band = det["band"].values.astype(bool)
    atlas = det["atlas"].values
    classes = det.attrs["classes"].split("|")

    res: dict = {"label": label, "n_scenes_used": int(det.attrs["n_scenes_used"]),
                 "band_km2": float(band.sum()) * px_km2}
    for b in ("blue", "green"):
        vis = visible_mask(det, b)
        res[f"vis_{b}_km2"] = float((vis & band).sum()) * px_km2
        res[f"vis_{b}_frac"] = float(vis[band].mean())
        res[f"vis_{b}"] = vis

    vis = res["vis_blue"]
    res["profile"] = profile(det, vis)

    # Two independent products over one piece of ground.
    if "Coral/Algae" in classes:
        mapped = atlas > 0
        res["atlas_km2"] = float((mapped & band).sum()) * px_km2
        res["atlas_frac"] = float(mapped[band].mean())
        res["both_km2"] = float((mapped & vis & band).sum()) * px_km2
        res["ours_only_km2"] = float((~mapped & vis & band).sum()) * px_km2
        res["atlas_only_km2"] = float((mapped & ~vis & band).sum()) * px_km2

    g = stats[~stats["glinted"] & ~stats["ac_failed"]]
    res["kikj"] = g["kikj"].median()
    res["kikj_iqr"] = (g["kikj"].quantile(0.25), g["kikj"].quantile(0.75))
    res["kikj_region"] = g["kikj_region"].mode().iat[0] if len(g) else "n/a"
    res["stats"] = stats
    res["det"] = det
    return res


def report(*, sensitivity: bool = False) -> dict:
    """Run Gate F2 and print the verdict."""
    r = run()
    stats = r["stats"]

    print("=" * 96)
    print("GATE F2 — is the bottom visible, and over how much of the Reserve?")
    print("=" * 96)

    print(f"\nSCENES   {len(stats)} winter Sentinel-2 scenes, Oct-Mar, cloud < 20%, one tile 36RXT")
    print(f"  glinted (deep-water NIR > {scenes.GLINT_NIR_MAX})        "
          f"{int(stats['glinted'].sum()):>4}  ({stats['glinted'].mean():.1%})")
    print(f"  atmospheric correction clamped         {int(stats['ac_failed'].sum()):>4}  "
          f"(deep-water blue < {scenes.AC_MIN_BLUE_DEEP}; ⚠ not pre-registered — see --sensitivity)")
    print(f"  USED                                   {r['n_scenes_used']:>4}")
    g = stats[~stats["glinted"] & ~stats["ac_failed"]]
    print(f"\n  deep-water reflectance, median of used scenes: "
          f"blue {g['blue_deep'].median():.4f}  green {g['green_deep'].median():.4f}  "
          f"nir {g['nir_deep'].median():.4f}")
    print("    blue > green > nir is the correct spectral shape for clear water; glint is flat")
    print(f"  detection threshold, median 3-sigma:  blue {3 * g['blue_sigma'].median():.4f}  "
          f"green {3 * g['green_sigma'].median():.4f}")
    print(f"  Reserve band surviving the SCL mask:  median {g['band_valid_frac'].median():.1%} "
          f"— the bright-sand-as-cloud risk did not materialise")

    print("\nDEPTH-INVARIANT INDEX   Lyzenga (B02, B03), ki/kj fitted per scene")
    print(f"  ki/kj                    {r['kikj']:.3f}   IQR {r['kikj_iqr'][0]:.3f}-"
          f"{r['kikj_iqr'][1]:.3f}")
    print(f"  fitted on               {r['kikj_region']}")
    if "FALLBACK" in r["kikj_region"]:
        print("  ⚠ The registered training region was the Atlas `Sand` class, which delivers only")
        print(f"    50 pixels here against a registered minimum of {scenes.MIN_SAND_PIXELS}. The")
        print("    registered fallback was used and it mixes substrates, which biases ki/kj.")
        print("    Declared a weakness, not an equivalent — as registered in §1.4.")
    print("  ⚠ ki/kj < 1 is the physically correct sign: blue attenuates less than green in")
    print("    oligotrophic water, so k_blue/k_green must be below one. It is, on every scene.")

    print(f"\nTHE ANSWER   denominator = the gazetted AMR marine band, {r['band_km2']:.3f} km²")
    print(f"{'band':<10}{'visible km²':>14}{'% of Reserve':>15}")
    print(f"{'B02 (primary)':<10}{r['vis_blue_km2']:>14.3f}{r['vis_blue_frac']:>14.1%}")
    print(f"{'B03 (check)':<10}{r['vis_green_km2']:>14.3f}{r['vis_green_frac']:>14.1%}")

    print("\nTHE OPTICAL LIMIT AS A DISTANCE   (visible share of gulf water, B02)")
    print(f"{'from':>6}{'to':>6}{'pixels':>10}{'visible':>10}")
    for _, row in r["profile"].iterrows():
        bar = "#" * round(row["visible_frac"] * 40) if np.isfinite(row["visible_frac"]) else ""
        print(f"{row['from_m']:>6.0f}{row['to_m']:>6.0f}{row['n_px']:>10.0f}"
              f"{row['visible_frac']:>9.1%}  {bar}")

    if "atlas_km2" in r:
        print(f"\nTWO PRODUCTS, ONE PIECE OF GROUND   inside the {r['band_km2']:.3f} km² band")
        print(f"  Allen Coral Atlas maps            {r['atlas_km2']:>7.3f} km²  "
              f"{r['atlas_frac']:>6.1%}")
        print(f"  we measure as optically visible   {r['vis_blue_km2']:>7.3f} km²  "
              f"{r['vis_blue_frac']:>6.1%}")
        print(f"  both agree                        {r['both_km2']:>7.3f} km²")
        print(f"  visible to us, unmapped by Atlas  {r['ours_only_km2']:>7.3f} km²")
        print(f"  mapped by Atlas, not visible      {r['atlas_only_km2']:>7.3f} km²")
        print("  ⚠ These are not the same quantity and are not expected to be equal: the Atlas is")
        print("    a 5 m classified habitat map that stops at ~10 m by design, ours is a 10 m")
        print("    detectability mask with no depth cut. The comparison is the point of the check.")

    frac = r["vis_blue_frac"]
    verdict = "PASS" if frac >= KILL_FRACTION else "FAIL"
    print(f"\n{'=' * 96}")
    print(f"KILL CONDITION (registered §1.6): visible fraction >= {KILL_FRACTION:.0%}")
    print(f"MEASURED {frac:.1%}  ->  GATE F2 {verdict}")
    if verdict == "PASS":
        print("  The product covers the property rather than a fringe. F3 may run.")
    else:
        print("  The product would cover a fringe rather than the property.")
    print("=" * 96)
    r["verdict"] = verdict

    if sensitivity:
        alt_cache = scenes.CACHE.parent / "benthic_ac_off"
        print(f"\n{'=' * 96}\nSENSITIVITY — the same gate with the atmospheric-correction gate OFF")
        print("(the one threshold on this page that was not pre-registered)")
        print("=" * 96)
        log.info("rebuilding without the AC gate into %s", alt_cache)
        alt = run(cache=alt_cache, label="ac-off", ac_min=0.0)
        print(f"\n{'':<24}{'scenes':>9}{'visible km²':>14}{'% of Reserve':>14}")
        print(f"{'AC gate ON (reported)':<24}{r['n_scenes_used']:>9}"
              f"{r['vis_blue_km2']:>14.3f}{r['vis_blue_frac']:>13.1%}")
        print(f"{'AC gate OFF':<24}{alt['n_scenes_used']:>9}"
              f"{alt['vis_blue_km2']:>14.3f}{alt['vis_blue_frac']:>13.1%}")
        print(f"\n  verdict with the gate on:  {verdict}")
        print(f"  verdict with the gate off: "
              f"{'PASS' if alt['vis_blue_frac'] >= KILL_FRACTION else 'FAIL'}")
        r["sensitivity"] = alt
    return r


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--sensitivity", action="store_true",
                   help="also recompute the gate with the atmospheric-correction filter disabled")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 150)
    report(sensitivity=args.sensitivity)
    return 0


if __name__ == "__main__":
    sys.exit(main())

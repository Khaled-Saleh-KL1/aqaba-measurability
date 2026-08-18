"""Gate D1 — is the Jordanian coast actually changing, or is there nothing to monitor?

    python -m aqaba_chl.coastal.gate_d1
    python -m aqaba_chl.coastal.gate_d1 --sensor landsat --refresh

**The cheap kill-check for Variable D.** Registered in
``docs/preregistrations/three-variables-preregistration.md`` §2.2 and §2.2a, committed as ``069c863`` / ``2860b4d``
before any change statistic was computed.

THE LESSON THIS GATE EXISTS TO OBEY
-----------------------------------
Gate B built a turbidity detector and then discovered the signal was 1.16-1.60× the noise floor —
a detector for a scene that does not change. The brief's instruction was blunt: **do not build a
detector for a static scene.** So before any chronology is produced, two questions:

    metric 1   how much land became water, or water became land?      shoreline / reclamation
    metric 2   how much land surface changed spectrally?              construction proxy

TWO METRICS, TWO DIFFERENT FALSE-POSITIVE FLOORS, AND THAT ASYMMETRY IS THE POINT
---------------------------------------------------------------------------------
::

    metric 1  land <-> water        floor = the FLIP-FLOP RATE
              |                            pixels that convert and convert back. A reclamation
              |                            does not un-reclaim itself, so every flip-flop is
              |                            tide, misregistration or a bad composite.
              |
              +-- an inland control returns ZERO here by construction: there is no
                  shoreline 5 km inland. Using it would look like a perfect floor.

    metric 2  NDBI departure        floor = the INLAND CONTROL STRIP
              |                            same desert, same platforms, same atmosphere, no
              |                            coastal development. Whatever it reports is what
              |                            the sensor succession alone produces.

⚠ **NDBI is not a built-up classifier in a desert.** Bare rock and sand sit high on it. The
registered criterion is a departure from *each pixel's own baseline*, scored against a control of
the same desert, and the quantity reported is "this surface changed" — never "this surface is now
built".

⚠ **Sentinel-2 and Landsat are reported separately and never pooled.** See
:mod:`aqaba_chl.coastal.composites`.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd
import xarray as xr

from . import composites as C

log = logging.getLogger(__name__)

#: Registered §2.2. A pixel's class change counts only if it survives this many consecutive
#: annual composites. Kills tide, single-year cloud contamination and speckle.
PERSIST_YEARS = 2

#: Registered §2.2. NDWI zero crossing — the index's own definition, not a tuned value.
NDWI_WATER = 0.0

#: Registered §2.2. NDBI departure from a pixel's baseline, in baseline standard deviations.
NDBI_SIGMA = 3.0

#: Registered §2.1. Annual composites forming the baseline epoch.
BASELINE_YEARS = 3


def _persist(flags: np.ndarray, k: int = PERSIST_YEARS) -> np.ndarray:
    """``out[t]`` is True where ``flags`` held for ``k`` consecutive years ending at ``t``.

    Shape (year, y, x) in, same shape out. The first ``k-1`` years are False by construction — a
    state cannot yet have persisted — and that is reported as a gap rather than back-filled.
    """
    out = flags.copy()
    for i in range(1, k):
        shifted = np.zeros_like(flags)
        shifted[i:] = flags[:-i]
        out &= shifted
    out[:k - 1] = False
    return out


def land_water_change(ds: xr.Dataset, strips: dict) -> pd.DataFrame:
    """Metric 1 — land/water conversion per year, with the flip-flop floor beside it.

    Scored inside ``shore_zone``: within 2 km of the **eastern** shoreline on either side of it,
    because a reclamation converts baseline *water* to land and a dredged basin does the reverse.
    Anything further out is open water or desert and cannot convert.
    """
    px_km2 = (float(ds.attrs["res_m"]) / 1000.0) ** 2
    years = ds["year"].values
    is_water = ds["ndwi"].values > NDWI_WATER
    zone = strips["shore_zone"]
    base = strips["water"]

    held_water = _persist(is_water, PERSIST_YEARS)
    held_land = _persist(~is_water, PERSIST_YEARS)

    rows = []
    for i, yr in enumerate(years):
        if i < PERSIST_YEARS - 1:
            rows.append({"year": int(yr), "n_obs_median": float(np.median(
                ds["n_obs"].values[i][zone]))})
            continue
        water_to_land = base & held_land[i] & zone
        land_to_water = ~base & held_water[i] & zone
        # Flip-flop floor: class changed from last year AND is back to what it was the year
        # before that. A reclamation does not un-reclaim itself, so this is pure noise.
        prev = is_water[i - 2] if i >= 2 else base
        flip = zone & (is_water[i] != is_water[i - 1]) & (is_water[i] == prev)
        rows.append({
            "year": int(yr),
            "n_obs_median": float(np.median(ds["n_obs"].values[i][zone])),
            "water_to_land_km2": float(water_to_land.sum() * px_km2),
            "land_to_water_km2": float(land_to_water.sum() * px_km2),
            "net_land_gain_km2": float((water_to_land.sum() - land_to_water.sum()) * px_km2),
            "flipflop_km2": float(flip.sum() * px_km2),
        })
    return pd.DataFrame(rows).set_index("year")


def largest_patches(mask: np.ndarray, px_km2: float, top: int = 3) -> dict:
    """Spatial signature of converted area. Construction is contiguous; tide noise is a ribbon."""
    from scipy import ndimage
    lab, n = ndimage.label(mask)
    if n == 0:
        return {"n_patches": 0, "largest_km2": 0.0, "share_in_top3": float("nan")}
    sizes = np.bincount(lab.ravel())[1:]
    order = np.sort(sizes)[::-1]
    return {"n_patches": int(n),
            "largest_km2": float(order[0] * px_km2),
            "share_in_top3": float(order[:top].sum() / sizes.sum())}


def cumulative_conversion(ds: xr.Dataset, strips: dict) -> dict:
    """End-to-end land/water conversion: baseline epoch against the final ``PERSIST_YEARS``."""
    px_km2 = (float(ds.attrs["res_m"]) / 1000.0) ** 2
    is_water = ds["ndwi"].values > NDWI_WATER
    zone = strips["shore_zone"]
    base = strips["water"]
    late_water = is_water[-PERSIST_YEARS:].all(axis=0)
    late_land = (~is_water[-PERSIST_YEARS:]).all(axis=0)

    w2l = base & late_land & zone
    l2w = ~base & late_water & zone
    res_m = float(ds.attrs["res_m"])
    conv = w2l | l2w
    out = {"water_to_land_km2": float(w2l.sum() * px_km2),
           "land_to_water_km2": float(l2w.sum() * px_km2),
           # ⚠ Two different regions, never one number. The box is 84.9 km2 of coastal STRETCH;
           # the corridor is the 2.8 km2 gazetted Reserve. Reporting only the first as "inside
           # the Reserve" is the mislabelling this correction exists to remove.
           "in_reserve_box_km2": float(conv[C.reserve_mask(ds)].sum() * px_km2),
           "in_reserve_gazetted_km2": float(conv[strips["reserve_gazetted"]].sum() * px_km2),
           "reserve_gazetted_km2": float(strips["reserve_gazetted"].sum() * px_km2),
           "pixel_m": res_m}
    out |= {f"w2l_{k}": v for k, v in largest_patches(w2l, px_km2).items()}
    out |= {f"l2w_{k}": v for k, v in largest_patches(l2w, px_km2).items()}
    return out


def surface_change(ds: xr.Dataset, strips: dict) -> pd.DataFrame:
    """Metric 2 — NDBI departure from each pixel's own baseline, coastal strip against control."""
    years = ds["year"].values
    ndbi = ds["ndbi"].values
    base = ndbi[:BASELINE_YEARS]
    with np.errstate(invalid="ignore"):
        mu = np.nanmean(base, axis=0)
        sd = np.nanstd(base, axis=0, ddof=1)
    # A pixel whose baseline is perfectly flat would flag on any noise, so a floor is applied to
    # the baseline sd. It is the median baseline sd over the control strip: the departure is then
    # measured in units of "how much this desert normally moves", never in units of zero.
    sd_floor = float(np.nanmedian(sd[strips["control"]]))
    sd_eff = np.maximum(np.nan_to_num(sd, nan=sd_floor), sd_floor)

    with np.errstate(invalid="ignore"):
        dep = np.abs(ndbi - mu) > (NDBI_SIGMA * sd_eff)
    dep &= np.isfinite(ndbi)
    persisted = _persist(dep, PERSIST_YEARS)

    rows = []
    for i, yr in enumerate(years):
        r = {"year": int(yr)}
        for name in ("coastal", "control"):
            m = strips[name]
            r[f"{name}_changed_frac"] = float(persisted[i][m].mean()) if m.any() else np.nan
        # ⚠ Both regions, explicitly named. `box` is the 84.9 km2 coastal stretch; `gazetted` is
        # the 2.8 km2 Reserve corridor. A column called just "reserve" invited exactly the
        # conflation this correction removes.
        r["reserve_box_changed_frac"] = (float(persisted[i][strips["reserve_coastal"]].mean())
                                         if strips["reserve_coastal"].any() else np.nan)
        gz = strips["reserve_gazetted_coastal"]
        r["reserve_gazetted_changed_frac"] = (float(persisted[i][gz].mean())
                                              if gz.any() else np.nan)
        r["excess_over_control"] = r["coastal_changed_frac"] - r["control_changed_frac"]
        rows.append(r)
    out = pd.DataFrame(rows).set_index("year")
    out.attrs["baseline_sd_floor"] = sd_floor
    return out


def build_strips(ds: xr.Dataset) -> dict:
    """Strips, plus BOTH Reserve regions — the stretch box and the gazetted corridor.

    ⚠ **Corrected 2026-08-08.** ``C.reserve_mask`` is an 84.9 km² *stretch box*; the gazetted
    Reserve is 2.8 km². Both are kept and both are reported, because they answer different
    questions and blurring them is what this correction exists to stop.

    ⚠ **The gazetted region here is the CORRIDOR, not the marine band.** A land/water conversion
    happens *at* the waterline and straddles it, so scoring it against a seaward-only band would
    miss every reclamation the moment it became land. 350 m of sea plus 50 m of land, per the
    management plan's own definition.
    """
    from ..benthic import reserve as R

    s = C.strips(ds)
    s["reserve_coastal"] = s["coastal"] & C.reserve_mask(ds)      # stretch box, as before
    res_m = float(ds.attrs["res_m"])
    cor = R.corridor(ds["x"].values, ds["y"].values, s["water"], res_m)
    s["reserve_gazetted"] = cor["corridor"]
    s["reserve_gazetted_coastal"] = s["coastal"] & cor["corridor"]
    return s


def verdict(lw: pd.DataFrame, cum: dict, sc: pd.DataFrame) -> tuple[str, str]:
    """§2.2's kill condition: static within measurement error means nothing to monitor."""
    signal = cum["water_to_land_km2"] + cum["land_to_water_km2"]
    floor = float(lw["flipflop_km2"].median())
    excess = float(sc["excess_over_control"].iloc[-1])
    ratio = signal / floor if floor > 0 else float("inf")

    moved_shore = ratio >= 2.0
    moved_surface = excess > 0 and excess >= float(sc["control_changed_frac"].iloc[-1])
    if moved_shore or moved_surface:
        parts = []
        if moved_shore:
            parts.append(f"{signal:.3f} km2 converted against a {floor:.3f} km2 flip-flop "
                         f"floor ({ratio:.1f}x)")
        if moved_surface:
            parts.append(f"coastal surface change exceeds the control by "
                         f"{excess:+.3f} in the final year")
        return "PASS", "; ".join(parts)
    return ("FAIL", (f"{signal:.3f} km2 converted against a {floor:.3f} km2 flip-flop floor "
                     f"({ratio:.1f}x) and coastal surface change is {excess:+.3f} against the "
                     "control — static within measurement error"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--sensor", choices=("s2", "landsat", "both"), default="both")
    p.add_argument("--refresh", action="store_true")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 190, "display.float_format", lambda v: f"{v:.4f}")

    sensors = ("s2", "landsat") if args.sensor == "both" else (args.sensor,)
    print("=" * 100)
    print("GATE D1 — is the Jordanian coast changing, or is there nothing to monitor?")
    print("=" * 100)
    print(f"AOI {C.AOI}   registered docs/preregistrations/three-variables-preregistration.md §2.2, §2.2a")
    print("⚠ Sentinel-2 and Landsat are separate records on separate grids and are never pooled.")

    for sensor in sensors:
        ds = C.build(sensor, refresh=args.refresh)
        s = build_strips(ds)
        px_km2 = (float(ds.attrs["res_m"]) / 1000.0) ** 2
        print(f"\n{'-' * 100}\n{sensor.upper()}  {int(ds['year'].min())}-{int(ds['year'].max())}, "
              f"{ds.sizes['year']} annual composites at {ds.attrs['res_m']:.0f} m")
        print(f"  baseline water {s['water'].sum() * px_km2:.2f} km2 | "
              f"coastal strip (0-2 km) {s['coastal'].sum() * px_km2:.2f} km2 | "
              f"control strip (5-8 km) {s['control'].sum() * px_km2:.2f} km2")
        print(f"  ⚠ two Reserve regions, never merged: "
              f"stretch-box coastal {s['reserve_coastal'].sum() * px_km2:.2f} km2 | "
              f"GAZETTED corridor {s['reserve_gazetted'].sum() * px_km2:.2f} km2 "
              f"(of which coastal-strip {s['reserve_gazetted_coastal'].sum() * px_km2:.2f})")

        lw = land_water_change(ds, s)
        print("\n  --- metric 1: land/water conversion, and its flip-flop floor (km2) ---")
        print(lw.to_string())

        cum = cumulative_conversion(ds, s)
        print("\n  --- metric 1, baseline epoch vs the final years ---")
        for k, v in cum.items():
            print(f"    {k:22s} {v}")

        sc = surface_change(ds, s)
        print(f"\n  --- metric 2: NDBI departure > {NDBI_SIGMA:.0f} sd, persisting "
              f"{PERSIST_YEARS} yr (baseline sd floor {sc.attrs['baseline_sd_floor']:.4f}) ---")
        print(sc.to_string())

        tag, why = verdict(lw, cum, sc)
        print(f"\n  VERDICT ({sensor}): {tag}\n    {why}")

    return 0


if __name__ == "__main__":
    sys.exit(main())

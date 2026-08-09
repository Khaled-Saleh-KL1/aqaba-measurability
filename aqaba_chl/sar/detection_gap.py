"""What instrument would actually see the spills that happen in the Gulf of Aqaba?

    python -m aqaba_chl.sar.detection_gap

Gate C3 established the number that matters: the confirmed 2022-08-14 spill at the Aqaba container
terminal berth was **700 m²** — it closed dive centres and oiled reef, and it sits **143× below**
the minimum feature :mod:`aqaba_chl.sar.gate_c2` is registered to call a detection.

**This module finishes that thought.** A manager who has just been told the satellite cannot see it
needs to know what can, and roughly what that costs. That is a procurement specification, not a
research result, and it is the most directly useful output of the three-variable batch.

THE TWO CONSTRAINTS ARE DIFFERENT FOR DIFFERENT SENSORS, AND CONFLATING THEM MISLEADS
--------------------------------------------------------------------------------------
::

    Sentinel-1   binding constraint = the FALSE-POSITIVE FLOOR, not resolution.
                 It resolves a 6,400 m2 dark patch, and cannot tell it from the
                 look-alikes Gate C2 exists to count. Hence the 0.1 km2 registered floor.

    Sentinel-2   binding constraint = RESOLUTION, then glint, then revisit.
                 4 pixels across at 10 m is 1,600 m2 — only 2.3x the 2022 spill.

    Commercial   resolution is not the constraint at all. Tasking latency and price are.
    / airborne

⚠ **The detection criterion is Johnson's, not one invented here.** Johnson (1958) puts *detection*
at ~2 line pairs across the critical dimension — **4 pixels** — with recognition at ~16 and
identification at ~26. It is the standard framework, it long predates this project, and using a
published criterion rather than a chosen one is the point.

⚠ **Costs are labelled by confidence and nothing is invented.** Free is free. Drone hardware has
public list prices. **Commercial SAR and VHR optical tasking are contract-priced and not published**
— ICEYE's own API documents price as a per-contract quotation — so this module reports *"obtain a
quotation"* rather than a number it cannot source.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd

from .events import CONFIRMED_EVENTS

log = logging.getLogger(__name__)

#: Johnson (1958) detection criterion: ~2 line pairs across the critical dimension.
#: 1 line pair = 2 pixels, so detection needs ~4 pixels across. Recognition ~16, identification ~26.
PX_DETECT, PX_RECOGNISE, PX_IDENTIFY = 4.0, 16.0, 26.0

#: The confirmed 2022 event, from :data:`aqaba_chl.sar.events.CONFIRMED_EVENTS`.
SPILL_M2 = 700.0

#: Ground sample distance and the constraint that actually binds, per option.
#:
#: ⚠ ``gsd_m`` for Sentinel-1 IW GRDH is the **resolution** (~20 m), not the 10 m pixel *spacing*.
#: Quoting the spacing would overstate what the instrument resolves by a factor of two — the same
#: class of error as counting TIRS pixels on the delivered 30 m grid.
SENSORS = pd.DataFrame([
    {"name": "Landsat 8/9 OLI", "gsd_m": 30.0, "access": "free",
     "revisit": "16 d (8 d with both)", "binds": "resolution"},
    {"name": "Sentinel-1 IW GRDH (VV)", "gsd_m": 20.0, "access": "free",
     "revisit": "3.1 d mean over Aqaba", "binds": "false-positive floor, NOT resolution"},
    {"name": "Sentinel-2 MSI", "gsd_m": 10.0, "access": "free",
     "revisit": "5 d orbital; 4.8% of days usable after glint", "binds": "resolution, then glint"},
    {"name": "PlanetScope", "gsd_m": 3.0, "access": "commercial",
     "revisit": "~daily", "binds": "price"},
    {"name": "ICEYE / Capella SAR spotlight", "gsd_m": 0.5, "access": "commercial, tasked",
     "revisit": "on tasking", "binds": "price and tasking latency"},
    {"name": "Pléiades Neo / WorldView", "gsd_m": 0.3, "access": "commercial, tasked",
     "revisit": "on tasking", "binds": "price and tasking latency"},
    {"name": "UAV / drone, 100 m AGL", "gsd_m": 0.05, "access": "own asset",
     "revisit": "on demand", "binds": "range and crew, not optics"},
])

#: Measured elsewhere in this project, quoted here so the arithmetic is reproducible.
S1_DAY_SHARE = 0.319          # data/processed/s1_acquisitions.csv, 1,378 days of 4,323
S2_USABLE_DAY_SHARE = 0.048   # RESULTS.md §2.12 — 4.8% of days after the 67.3% glint loss
SPILL_VISIBLE_DAYS = 3        # the 2022 cleanup ran ~7 days; 3 is the conservative reading


def equivalent_side_m(area_m2: float) -> float:
    """Side of the square of the same area — the 'critical dimension' Johnson's criterion needs."""
    return float(np.sqrt(area_m2))


def pixels_across(area_m2: float, gsd_m: float) -> float:
    return equivalent_side_m(area_m2) / gsd_m


def min_detectable_m2(gsd_m: float, px: float = PX_DETECT) -> float:
    """Smallest area spanning ``px`` resolution cells across — the sensor's floor by resolution."""
    return float((px * gsd_m) ** 2)


def look_probability(day_share: float, days: int = SPILL_VISIBLE_DAYS) -> float:
    """Chance of at least one usable look while the slick is still on the water."""
    return float(1.0 - (1.0 - day_share) ** days)


def capability(area_m2: float = SPILL_M2, sensors: pd.DataFrame = SENSORS) -> pd.DataFrame:
    """Per-sensor: pixels across the spill, the sensor's own floor, and whether it clears Johnson."""
    out = sensors.copy()
    out["px_across"] = [pixels_across(area_m2, g) for g in out["gsd_m"]]
    out["min_detect_m2"] = [min_detectable_m2(g) for g in out["gsd_m"]]
    out["spill_over_floor"] = area_m2 / out["min_detect_m2"]
    out["detects"] = out["px_across"] >= PX_DETECT
    out["recognises"] = out["px_across"] >= PX_RECOGNISE
    return out


def verdict(cap: pd.DataFrame) -> tuple[str, str]:
    free = cap[cap["access"] == "free"]
    if free["detects"].any():
        best = free[free["detects"]].iloc[0]
        return "REACHABLE FREE", f"{best['name']} clears the detection criterion"
    closest = free.loc[free["px_across"].idxmax()]
    return ("NOT REACHABLE FROM ORBIT FOR FREE",
            (f"the closest free sensor is {closest['name']} at {closest['px_across']:.1f} pixels "
             f"across against Johnson's {PX_DETECT:.0f}; it would need a spill "
             f"{closest['min_detect_m2'] / SPILL_M2:.1f}× larger"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--area-m2", type=float, default=SPILL_M2)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 190, "display.float_format", lambda v: f"{v:.3f}")

    a = args.area_m2
    side = equivalent_side_m(a)
    ev = CONFIRMED_EVENTS[CONFIRMED_EVENTS["area_km2"].notna()].iloc[0]

    print("=" * 100)
    print("THE DETECTION GAP — what would see the spills that actually happen in the Gulf of Aqaba?")
    print("=" * 100)
    print(f"Reference event : {ev['date'].date()}  {ev['what'][:70]}")
    print(f"                  {a:.0f} m2  =  {side:.1f} m across  (equivalent square)")
    print(f"Criterion       : Johnson (1958) — detection at {PX_DETECT:.0f} px across, "
          f"recognition {PX_RECOGNISE:.0f}, identification {PX_IDENTIFY:.0f}")

    cap = capability(a)
    print("\n--- can each option resolve it? ---")
    print(cap[["name", "gsd_m", "access", "px_across", "min_detect_m2", "detects",
               "recognises", "binds"]].to_string(index=False))

    print("\n--- smallest spill each FREE sensor could detect, and how it compares ---")
    for _, r in cap[cap["access"] == "free"].iterrows():
        print(f"  {r['name']:26s} {r['min_detect_m2']:9,.0f} m2   "
              f"= {r['min_detect_m2'] / a:6.1f}x the {a:.0f} m2 event")

    print("\n--- and would it even be looking? (chance of >=1 usable look in "
          f"{SPILL_VISIBLE_DAYS} days) ---")
    print(f"  Sentinel-1, any acquisition      : {look_probability(S1_DAY_SHARE):.0%}  "
          f"(day share {S1_DAY_SHARE:.1%}, mean gap 3.1 d)")
    print(f"  Sentinel-2, usable after glint   : {look_probability(S2_USABLE_DAY_SHARE):.0%}  "
          f"(day share {S2_USABLE_DAY_SHARE:.1%})")
    print("  ⚠ Sentinel-1's 68% is the chance of a LOOK, not of a detection — it cannot")
    print("    resolve this spill at any revisit rate.")

    tag, why = verdict(cap)
    print(f"\n{'=' * 100}\nVERDICT: {tag}\n  {why}\n{'=' * 100}")

    print("\n--- what closes the gap, and what it costs ---")
    print("  Costs are labelled by confidence. Nothing here is invented; where a price is not")
    print("  published, that is what is reported.\n")
    for line in COST_LINES:
        print("  " + line)
    return 0


#: ⚠ Confidence labels are part of the content, not decoration. ``[listed]`` means a public list
#: price exists; ``[quote]`` means the vendor prices per contract and no public figure exists;
#: ``[regulatory]`` means the instrument is a rule rather than a purchase.
COST_LINES = [
    "OPTION 1 — quay and headland cameras           [listed, low thousands USD/station]",
    "    The 2022 spill was AT A BERTH: a fixed, known, small location. A camera on the",
    "    quay sees a 700 m2 sheen trivially and continuously, which no orbital asset does.",
    "    ⚠ This is the single best value in the list and it is not a satellite.",
    "",
    "OPTION 2 — UAV / drone response flight         [listed, ~3-16k USD airframe + crew]",
    "    5 cm GSD at 100 m AGL = ~530 px across a 700 m2 slick — identification, not just",
    "    detection. Covers ~1 km2 per sortie. Right tool for RESPONSE and extent mapping;",
    "    wrong tool for continuous watch over 27 km of coast.",
    "",
    "OPTION 3 — PlanetScope tasking                 [quote — commercial, ~daily revisit]",
    "    3 m GSD gives ~8.8 px across: clears detection, below recognition. Daily revisit is",
    "    the real attraction, since a 3-day slick and a 5-day orbit rarely meet.",
    "",
    "OPTION 4 — VHR optical or SAR spotlight        [quote — ICEYE/Capella/Pleiades Neo]",
    "    0.3-0.5 m resolves it many times over. Vendors price per contract and publish no",
    "    rate card — ICEYE's own API returns a price only against a contract ID. Obtain a",
    "    quotation; do not plan against a guessed figure.",
    "    ⚠ Tasking latency, not resolution, is the risk: a slick cleaned up in days may be",
    "      gone before the pass is scheduled.",
    "",
    "OPTION 5 — vessel reporting and port-state control   [regulatory, ~zero marginal capex]",
    "    MARPOL Annex I already obliges masters to report discharges. The 2022 event was",
    "    identified by the port, not by a sensor. Enforcement is the cheapest detector there",
    "    is and it is already mandated.",
]

if __name__ == "__main__":
    sys.exit(main())

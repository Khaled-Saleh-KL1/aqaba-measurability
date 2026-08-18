"""Gate C3 — is there a confirmed, dated spill to validate against, and did the satellite look?

    python -m aqaba_chl.sar.gate_c3
    python -m aqaba_chl.sar.gate_c3 --no-pixels     # the record and the looks, no downloads

Registered in ``docs/preregistrations/three-variables-preregistration.md`` §1.3 as commit ``069c863``.

WHAT THIS GATE IS ALLOWED TO DO, AND THE ONE THING IT IS NOT
------------------------------------------------------------
⚠⚠ **A dark feature that looks like oil may NOT validate the detector that found it.** That is
circular, and it manufactures a validated product out of nothing. Validation requires an event
whose date came from **outside** the imagery. This module therefore starts from
:data:`CONFIRMED_EVENTS` — a table assembled from press and authority records — and only then
opens a scene.

THE TWO CONFIRMED EVENTS, AND WHY HAVING BOTH IS BETTER THAN HAVING ONE
------------------------------------------------------------------------
They sit on opposite sides of the registered detection floor, which turns a validation exercise
into a measurement of where the floor actually bites::

    registered minimum detectable feature ........ 0.100 km2  (1,000 px at 10 m)

    2016-08-23  burst pipe, ~200 t crude ......... plausibly 1-20 km2 of film   ABOVE  the floor
    2022-08-14  Flower of Sea, ~700 m2 ........... 0.0007 km2                   143x BELOW it

**What to notice:** the 2022 event is not a marginal case. It is more than two orders of magnitude
below what the registered detector can see, and it still closed dive centres and oiled reef. So
"Sentinel-1 cannot see it" is a statement about the size distribution of real spills here, not a
statement about Sentinel-1 — and it is the single most useful thing this gate can tell a manager.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd

from .. import planetary
from . import gate_c1, gate_c2
from .events import CONFIRMED_EVENTS, WINDOW_D

log = logging.getLogger(__name__)


def looks(catalogue: pd.DataFrame, events: pd.DataFrame = CONFIRMED_EVENTS,
          window_d: int = WINDOW_D) -> pd.DataFrame:
    """Every Sentinel-1 acquisition within ``window_d`` of each confirmed event."""
    rows = []
    for _, e in events.iterrows():
        near = catalogue[(catalogue["acq"] - e["date"]).abs() <= pd.Timedelta(days=window_d)]
        for _, a in near.sort_values("acq").iterrows():
            rows.append({
                "event": e["date"].date(), "acq": a["acq"],
                "lag_d": int((a["acq"] - e["date"]).days),
                "orbit": a["orbit"], "rel_orbit": a["rel_orbit"], "platform": a["platform"],
                "wind_ms": a.get("wind_ms", np.nan),
            })
    return pd.DataFrame(rows)


def detectability(events: pd.DataFrame = CONFIRMED_EVENTS) -> pd.DataFrame:
    """Each event's published size against the registered minimum feature area.

    ⚠ A ratio below 1 means the registered detector **cannot** see that event, and no amount of
    scene processing changes it: the feature is smaller than the smallest thing the detector is
    allowed to call a feature.
    """
    out = events[["date", "what", "area_km2", "volume_t"]].copy()
    out["min_feature_km2"] = gate_c2.MIN_FEATURE_KM2
    out["area_over_floor"] = out["area_km2"] / gate_c2.MIN_FEATURE_KM2
    out["px_at_10m"] = out["area_km2"] * 1e6 / 100.0
    return out


def scan_event(event_date: pd.Timestamp, mask: dict, window_d: int = WINDOW_D) -> pd.DataFrame:
    """Run the registered Gate C2 detector on every RTC scene around one event.

    Both sides of the event are scanned, deliberately. A count after the spill means nothing on
    its own — Gate C2 measured that this coast produces dark features with no spill at all — so
    the comparison that carries information is **after against before, on the same orbit**.
    """
    import requests

    lo = (event_date - pd.Timedelta(days=window_d)).strftime("%Y-%m-%dT00:00:00Z")
    hi = (event_date + pd.Timedelta(days=window_d)).strftime("%Y-%m-%dT23:59:59Z")
    body = {"collections": [gate_c2.COLLECTION], "bbox": list(gate_c2.AOI),
            "datetime": f"{lo}/{hi}", "limit": 100}
    feats = requests.post(planetary.STAC, json=body, timeout=300).json().get("features", [])
    rows = []
    for it in sorted(feats, key=lambda f: f["properties"]["datetime"]):
        t = pd.to_datetime(it["properties"]["datetime"], format="ISO8601").tz_localize(None)
        try:
            got = gate_c2.score_scene(it, mask)
        except Exception as exc:  # noqa: BLE001 — one bad scene must not lose the event
            log.warning("  %s unreadable: %s", it["id"], str(exc)[:80])
            continue
        rows.append({"event": event_date.date(), "acq": t,
                     "lag_d": int((t - event_date).days),
                     "side": "after" if t >= event_date else "before", **got})
    return pd.DataFrame(rows)


def verdict(look_tab: pd.DataFrame, det: pd.DataFrame) -> tuple[str, str]:
    """§1.3: without a confirmed dated event this stops at Layer 1. With one, say what it bought."""
    if look_tab.empty:
        return ("LAYER 1", ("confirmed dated events exist but no Sentinel-1 acquisition falls "
                            "within the window — nothing to validate against"))
    above = det[det["area_over_floor"] >= 1.0]
    unknown = det[det["area_km2"].isna()]
    looked = look_tab.groupby("event").size()
    if above.empty and unknown.empty:
        return ("LAYER 1", (f"{len(det)} confirmed events, all below the registered "
                            f"{gate_c2.MIN_FEATURE_KM2} km2 floor — the archive cannot validate "
                            "a detector against an event it cannot resolve"))
    detail = ", ".join(f"{d}: {n} acq" for d, n in looked.items())
    return ("CASE STUDY, NOT VALIDATION",
            (f"{len(looked)} of {len(det)} confirmed events have a Sentinel-1 look ({detail}); "
             "n is far too small for a detection rate, so this supports a worked example and "
             "not an operational alert"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--no-pixels", action="store_true",
                   help="the record and the looks only — no scene downloads")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 190, "display.float_format", lambda v: f"{v:.4f}")

    cat = gate_c1.load_catalogue()
    try:
        from ..ingest.era5_aux import load_wind_speed
        cat["wind_ms"] = gate_c1.wind_at(cat["acq"], load_wind_speed())
    except FileNotFoundError:
        log.warning("no ERA5 wind store — wind columns will be blank")
        cat["wind_ms"] = np.nan

    print("=" * 100)
    print("GATE C3 — validation: is there a confirmed dated spill, and did Sentinel-1 look?")
    print("=" * 100)
    print("⚠ Registered §1.3: a dark feature that looks like oil may NOT validate the detector")
    print("  that found it. Every date below came from outside the imagery.")

    print("\n--- confirmed, dated events in the Gulf of Aqaba ---")
    for _, e in CONFIRMED_EVENTS.iterrows():
        print(f"\n  {e['date'].date()}  {e['what']}")
        size = f"{e['area_km2']:.4f} km2" if pd.notna(e["area_km2"]) else "not published"
        vol = "" if pd.isna(e["volume_t"]) else f"  /  {e['volume_t']:.0f} t"
        print(f"      size    : {size}{vol}")
        print(f"      date    : {e['date_confidence']}")
        print(f"      source  : {e['source']}")

    det = detectability()
    print("\n--- published size against the REGISTERED detection floor ---")
    print(det[["date", "area_km2", "min_feature_km2", "area_over_floor", "px_at_10m"]].to_string(index=False))

    look_tab = looks(cat)
    print(f"\n--- Sentinel-1 acquisitions within ±{WINDOW_D} d of each event ---")
    print(look_tab.to_string(index=False) if len(look_tab) else "  none")

    if not args.no_pixels:
        mask = gate_c2.build_water_mask()
        for _, e in CONFIRMED_EVENTS.iterrows():
            if e["date"] < pd.Timestamp("2014-10-01"):
                continue
            print(f"\n--- registered detector, before vs after {e['date'].date()} ---")
            scan = scan_event(e["date"], mask)
            if scan.empty:
                print("  no RTC scenes returned")
                continue
            print(scan[["acq", "lag_d", "side", "n_features", "largest_feature_km2",
                        "total_feature_km2", "median_db", "water_km2"]].to_string(index=False))
            b = scan[scan["side"] == "before"]["n_features"]
            a = scan[scan["side"] == "after"]["n_features"]
            print(f"  mean features before {b.mean():.2f} (n={len(b)})  "
                  f"after {a.mean():.2f} (n={len(a)})")

    tag, why = verdict(look_tab, det)
    print(f"\n{'=' * 100}\nVERDICT: {tag}\n  {why}\n{'=' * 100}")
    print("\n⚠ Registered §1.5: no operational oil-spill alert may be claimed on this basis, and")
    print("  nothing here is 'pollution monitoring' — oil and surface films only.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Confirmed, dated oil spills in the Gulf of Aqaba — the only events allowed to validate anything.

**Dates in this table come from outside the imagery.** That is the whole point of it. Registered
``docs/preregistrations/three-variables-preregistration.md`` §1.3 forbids validating the detector against a dark
feature that looks like oil, so a spill enters this table only when an authority or the press dated
it independently.

It lives in its own module because **two gates need it for opposite reasons**, and a shared table is
the only way they cannot disagree:

    gate_c2   EXCLUDES these dates — a false-positive floor computed over a period containing a
              real spill is not a floor
    gate_c3   USES these dates — they are the only validation targets that exist

⚠ ``area_km2`` is NaN where no authority published a figure. **An unpublished size is recorded as
unknown and never estimated from a satellite scene**, which would be the same circularity §1.3
forbids, wearing a number.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

#: Days either side of an event date within which a scene is treated as event-contaminated.
WINDOW_D = 10

CONFIRMED_EVENTS = pd.DataFrame([
    {
        "date": pd.Timestamp("2016-08-23"),
        "what": "burst pipe at Aqaba port, ~200 t crude oil",
        "area_km2": np.nan,
        "volume_t": 200.0,
        "source": "Haaretz 2016-08-23; Times of Israel 2016-08-24 (leak plugged; slick reported "
                  "drifting south towards Saudi waters). Israel Nature and Parks Authority "
                  "reported no oil at the Eilat reef.",
        "date_confidence": "reported 23-24 Aug; onset may be 22 Aug",
    },
    {
        "date": pd.Timestamp("2022-08-14"),
        "what": "fuel-tank fault on the cargo ship Flower of Sea while docking, at the Aqaba "
                "container terminal berth",
        "area_km2": 0.0007,
        "volume_t": np.nan,
        "source": "ASEZA / Jordan Maritime Commission / Prince Hamzah Centre investigation opened "
                  "2022-08-14 (Jordan Times); The National 2022-08-23; oil reached Assalah Beach, "
                  "Dahab, Egypt by 2022-08-17 (Egyptian Streets).",
        "date_confidence": "cleanup and probe launched 14 Aug; spill within the preceding days",
    },
])


def contaminated(times: pd.Series, window_d: int = WINDOW_D) -> pd.Series:
    """True where a timestamp falls within ``window_d`` days of any confirmed event."""
    out = pd.Series(False, index=times.index)
    for d in CONFIRMED_EVENTS["date"]:
        out |= (pd.to_datetime(times) - d).abs() <= pd.Timedelta(days=window_d)
    return out

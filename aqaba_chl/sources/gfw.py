"""Global Fishing Watch / AIS — vessel activity. Blocked on a free registration, not on data.

    python -m aqaba_chl.sources.gfw
    GFW_API_TOKEN=... python -m aqaba_chl.sources.gfw    # once a token exists

⚠ **This probe deliberately cannot invent a number.** With no token it reports
:attr:`~aqaba_chl.sources.record.Status.BLOCKED` and the exact 401 it received. It does not fall
back to a published traffic figure, an estimate, or a "typical port" number. A blocked row and an
empty row mean opposite things — one says *go and register*, the other says *this source does not
cover us* — and the inventory is worth nothing if they look the same in a table.

WHY THIS SOURCE IS WORTH THE REGISTRATION
------------------------------------------
Aqaba is Jordan's only port and it handles fuel. Vessel traffic is therefore the most direct
available proxy for the pressure this coast is under, and it partly recovers a capability this
project already lost: direct oil-spill detection failed because real local spills sit far below
the SAR detection floor, so traffic density and anchoring are what remain.

⚠⚠ **PRESSURE AND RISK, NEVER IMPACT.** AIS says where vessels were. It does not say what they
damaged. "Anchoring pressure near the Reserve" is supportable; "anchoring damage to the Reserve"
is not, and no amount of traffic data will make it so — that needs benthic imagery over time,
which is a different variable. The foundation brief's §9 forbids the impact framing by name and
this is the second statement of it, at the point of temptation.

⚠ **AIS is not a census of vessels.** Class-A transponders are mandatory for large commercial
traffic; small craft, dive boats and anything with the transponder switched off are absent.
Coverage also depends on receiver geometry — satellite AIS over a narrow gulf hemmed by mountains
is not the same as coverage in open water. Any density map has to be read as *observed AIS
messages*, not *vessels present*.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import sys

from . import BOXES, Role, SourceRecord, Status
from ._cli import errored, run
from ._http import USER_AGENT, cache_dir, head_ok

log = logging.getLogger(__name__)

NAME = "Global Fishing Watch (AIS)"
URL = "https://globalfishingwatch.org/our-apis/"
LICENCE = "CC BY-NC 4.0 for most API products — NON-COMMERCIAL; check before any paid deliverable"
UNLOCKS = ("vessel-traffic density · anchoring pressure near the Reserve · a pollution-RISK proxy "
           "where direct SAR detection failed · ballast and biofouling introduction risk")

API_ROOT = "https://gateway.api.globalfishingwatch.org/v3"
TOKEN_ENV = "GFW_API_TOKEN"
REGISTER_URL = "https://globalfishingwatch.org/our-apis/tokens"

#: The two public activity grids, and why both are queried. ⚠ They answer different questions and
#: only the first is the traffic proxy this source was wanted for — ``fishing-effort`` is a subset
#: restricted to inferred fishing, so reporting it alone would understate vessel pressure by an
#: order of magnitude in a commercial port.
DATASETS = {
    "presence": "public-global-presence:latest",
    "fishing_effort": "public-global-fishing-effort:latest",
}

#: AIS in these products begins in 2012; the probe walks years so the in-box span is measured
#: rather than assumed from the product's global span.
FIRST_YEAR = 2012

#: ⚠ Measured, not guessed: the API rejects a wider window with
#: ``422 {"title":"date-range","detail":"Maximum of 366 days time range supported."}``.
#: One request per calendar year is therefore the coarsest legal query, not a choice.
MAX_RANGE_DAYS = 366


def _report(token: str, dataset: str, box: dict, year: int, *, refresh: bool = False) -> dict:
    """One 4wings report for one dataset over one calendar year, cached as raw bytes.

    ⚠ The response is written to disk unparsed, like every other probe in this package: a count in
    the inventory has to be re-derivable from a file rather than from a remembered API call.
    """
    import requests

    dest = cache_dir("gfw") / f"4wings_{dataset.split(':')[0]}_{year}.json"
    if dest.exists() and dest.stat().st_size > 0 and not refresh:
        return json.loads(dest.read_text())

    params = {
        "spatial-resolution": "LOW", "temporal-resolution": "ENTIRE",
        "datasets[0]": dataset, "date-range": f"{year}-01-01,{year}-12-31",
        "format": "JSON", "group-by": "FLAG",
    }
    geojson = {"type": "Polygon", "coordinates": [[
        [box["lon_min"], box["lat_min"]], [box["lon_max"], box["lat_min"]],
        [box["lon_max"], box["lat_max"]], [box["lon_min"], box["lat_max"]],
        [box["lon_min"], box["lat_min"]],
    ]]}
    r = requests.post(f"{API_ROOT}/4wings/report", params=params,
                      json={"geojson": geojson}, timeout=120,
                      headers={"Authorization": f"Bearer {token}", "User-Agent": USER_AGENT})
    r.raise_for_status()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(r.text)
    return r.json()


def _entries(payload: dict) -> list[dict]:
    """The activity rows out of a 4wings report, whatever version key they arrived under.

    ⚠ The response nests them under the dataset's *resolved version* (``public-global-presence:
    v4.0``), not under the ``:latest`` alias that was requested. Keying on the requested string
    returns nothing and looks exactly like an empty box.
    """
    out: list[dict] = []
    for entry in payload.get("entries") or []:
        for rows in (entry or {}).values():
            out += list(rows or [])
    return out


def probe(*, refresh: bool = False) -> SourceRecord:   # `refresh` is unused: nothing is cached
    token = os.environ.get(TOKEN_ENV, "").strip()
    _, code = head_ok(f"{API_ROOT}/4wings/report")

    common = {
        "name": NAME, "role": Role.INGEST, "url": URL, "licence": LICENCE, "unlocks": UNLOCKS,
        "resolution": "0.01-0.1 deg gridded activity, daily-to-monthly; per-vessel where licensed",
    }

    if not token:
        return SourceRecord(
            **common, status=Status.BLOCKED,
            access=f"needs a free API token in ${TOKEN_ENV} — register at {REGISTER_URL}",
            detail={
                "endpoint reachable": f"yes (HTTP {code} without a token — the auth wall, not an "
                                      "outage)" if code else "no — could not reach the gateway",
                "token in environment": f"NO (${TOKEN_ENV} unset)",
                "cost": "free; registration is a form and an email confirmation",
                "blocking": "Variable K (vessel traffic and anchoring pressure) cannot start",
            },
            caveats=[
                "BLOCKED, not empty. Coverage of this box is UNKNOWN — nobody has looked yet.",
                ("The licence on most GFW API products is CC BY-NC. A commercial deliverable "
                "needs a different arrangement; settle that before building on it."),
                "When it is unblocked: PRESSURE AND RISK, never impact. AIS cannot see damage.",
            ],
        )

    box = BOXES["GOA_FULL"]
    # UTC, because the probe's year window is a property of the archive and not of where it runs.
    this_year = dt.datetime.now(dt.UTC).year
    years = range(FIRST_YEAR, this_year + 1)

    try:
        grids = {label: {y: _entries(_report(token, ds, box, y, refresh=refresh)) for y in years}
                 for label, ds in DATASETS.items()}
    except Exception as exc:  # noqa: BLE001 — a failed query is ERROR, never an empty box
        return errored(NAME, Role.INGEST, URL, LICENCE,
                       "GFW 4wings report over GOA_FULL", UNLOCKS, exc)

    detail: dict[str, object] = {"token in environment": "yes",
                                 "endpoint reachable": f"HTTP {code} unauthenticated (the auth "
                                                       "wall); the queries below are authenticated"}
    summary = {}
    for label, per_year in grids.items():
        hours = {y: sum(float(r.get("hours") or 0) for r in rows) for y, rows in per_year.items()}
        active = sorted(y for y, h in hours.items() if h > 0)
        flags = {r.get("flag") for rows in per_year.values() for r in rows if r.get("flag")}
        cells = {(r.get("lat"), r.get("lon")) for rows in per_year.values() for r in rows}
        summary[label] = {"hours": sum(hours.values()), "active": active,
                          "flags": flags, "cells": cells}
        detail[f"{label}: total hours {FIRST_YEAR}-{this_year}"] = f"{sum(hours.values()):,.0f}"
        detail[f"{label}: years with activity"] = (
            f"{len(active)} of {len(list(years))} ({active[0]}-{active[-1]})" if active else "none")
        detail[f"{label}: distinct flag states"] = f"{len(flags):,}"
        detail[f"{label}: 0.1 deg cells with activity"] = f"{len(cells):,}"

    presence, fishing = summary["presence"], summary["fishing_effort"]
    span = ((f"{presence['active'][0]}", f"{presence['active'][-1]}")
            if presence["active"] else None)

    return SourceRecord(
        **common, status=Status.OK if presence["hours"] > 0 else Status.EMPTY,
        access=f"authenticated 4wings report over GOA_FULL, one request per calendar year "
               f"({FIRST_YEAR}-{this_year}), cached under data/raw/sources/gfw/",
        span=span, n_records=None,
        detail=detail,
        caveats=[
            ("⚠ n_records is deliberately EMPTY. An AIS activity grid has no record count — what "
             "it has is HOURS, and the hours above are the measurement. A cell-and-flag row count "
             "would be a property of this query's resolution, not of the source."),
            ("⚠ VESSEL COUNTS ARE NOT SUMMABLE and none is reported. The API returns `vesselIDs` "
             "per cell-and-flag; a vessel crossing four cells appears in four rows, so adding them "
             "counts one ship as four. Distinct vessels need the vessels endpoint, not this one."),
            (f"PRESENCE is the traffic proxy and FISHING EFFORT is a subset of it: "
             f"{presence['hours']:,.0f} presence hours against {fishing['hours']:,.0f} fishing "
             "hours over the same box and years. Quoting fishing effort as vessel traffic would "
             "understate a commercial port by orders of magnitude."),
            ("PRESSURE AND RISK, NEVER IMPACT. AIS says where vessels were; it does not say what "
             "they damaged. Anchoring pressure near the Reserve is supportable, anchoring damage "
             "is not, and no volume of traffic data will make it so."),
            ("AIS is not a census of vessels. Class-A transponders are mandatory for large "
             "commercial traffic only; small craft, dive boats and anything switched off are "
             "absent, and satellite reception over a narrow gulf hemmed by mountains is not open-"
             "water reception. Read every figure as OBSERVED AIS HOURS, not vessels present."),
            ("The box is GOA_FULL, which spans four countries' waters — these hours are the gulf's, "
             "not Jordan's, and not the Reserve's."),
        ],
    )


if __name__ == "__main__":
    sys.exit(run(probe, __doc__))

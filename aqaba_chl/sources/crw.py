"""NOAA Coral Reef Watch — the independent thermal record, and what it can and cannot resolve.

    python -m aqaba_chl.sources.crw

No account, no key, no registration. NOAA operates a **named Gulf of Aqaba regional virtual
station** publishing a daily series from 1985 to yesterday, and the same programme's 5 km grid is
on ERDDAP. Between them this is the second route to sea temperature in this basin, and the
standing rule says compute both and compare: our own 100 m Landsat record is the first.

⚠⚠ **THE VIRTUAL STATION IS NOT AT AQABA.** Its own header gives the polygon centre as
**34.625 E, 28.600 N** — the middle of the gulf, roughly 100 km south of Aqaba city and of the
Marine Reserve at 29.4 N. It is a *gulf-wide* polygon statistic wearing a place name. Every use
of it has to say so, and it must never be described as a record "for Aqaba" or "for the Reserve".

⚠⚠ **AND IT IS A MIN/MAX, NOT A MEAN.** The columns are ``SST_MIN``, ``SST_MAX`` and SST at the
90th-percentile hotspot pixel — polygon extrema, not a polygon average. Differencing our Reserve
mean against ``SST_MAX`` and calling the residual a bias would be comparing two different
estimands and getting a number that looks like a calibration offset. The cross-check has to be
built against a like-for-like statistic or not at all.

⚠ **5 km cannot resolve the Reserve, and the probe proves it rather than asserting it.**
:func:`reserve_cell_census` counts how many 0.05 deg CRW cells the gazetted polygon spans and
divides one cell's area by the Reserve's. One cell is ~27 km² against a property of a few km², so
CRW is **context and cross-validation at basin scale**. The reserve-scale record is ours. Say
which is which every time; the foundation brief's §9 forbids the confusion by name.

⚠ **Which Reserve area is the denominator, and why this one.** Three figures are in circulation
and they are not interchangeable: the published gazetted total (2.8 km²), the 12-vertex polygon
by shoelace (2.577 km², :func:`~aqaba_chl.benthic.reserve.gazetted_area_km2`), and the
constructed 350 m marine band (2.713 km² at 10 m, the canonical seafloor denominator in
``NUMBERS.md``). This census uses the **published 2.8 km²**, the largest of the three, so the
"how many times coarser" ratio it prints is a **lower bound** on CRW's coarseness and does not
depend on a raster run. Any of the three gives the same verdict.

⚠ **THE HEADER AND THE DATA DISAGREE ON DATE ORDER.** Measured on the live file, 2026-08-08:
the data rows are ``YYYY MM DD`` while the header's "First Valid DHW Date" reads ``1985 25 03``,
i.e. ``YYYY DD MM``. A parser that applies one convention to both silently produces a start date
in the 25th month, or — worse, for dates below 13 — a real-looking wrong date. This module parses
only the data block and ignores the header dates for exactly that reason. It is the sixteenth
silent data failure this project has recorded.
"""

from __future__ import annotations

import logging
import math
import sys

from . import Role, SourceRecord, Status
from ._cli import errored, run
from ._http import cache_dir, download

log = logging.getLogger(__name__)

NAME = "NOAA Coral Reef Watch"
URL = "https://coralreefwatch.noaa.gov/product/vs/gauges/gulf_of_aqaba.php"
LICENCE = "US Government work — public domain; cite NOAA CRW"
UNLOCKS = ("an independent basin-scale thermal record, 1985- · DHW and bleaching alerts without "
           "building them · a second route to check our 42-year Landsat record against")

VS_URL = "https://coralreefwatch.noaa.gov/product/vs/data/gulf_of_aqaba.txt"

#: CRW v3.1 grid spacing in degrees. The product is described as "5 km"; the grid is 0.05 deg,
#: which is ~5.6 km east-west at this latitude and ~5.5 km north-south. The distinction matters
#: only because a cell-count has to use the grid, not the nominal.
GRID_DEG = 0.05

#: Columns of the virtual-station data block, in file order. There is no mean SST column.
VS_COLUMNS = ("year", "month", "day", "sst_min", "sst_max", "sst_at_90th_hs",
              "ssta_at_90th_hs", "hs_90th", "dhw_from_90th_hs", "baa_7day_max")


def reserve_cell_census() -> dict[str, float]:
    """How many CRW cells the gazetted Reserve spans, and how much bigger one cell is than it.

    Pure arithmetic on the polygon bounds — no network, no raster. The point is not precision;
    it is to have the ratio printed by a command so that "5 km is too coarse for the Reserve"
    stops being a sentence someone can wave away.
    """
    from ..benthic import reserve

    lon0, lat0, lon1, lat1 = reserve.bbox_wgs84()
    # Cells are on a fixed global grid anchored at the pole/meridian, so the count is the number
    # of grid lines the polygon's extent straddles, not its extent divided by the spacing.
    nx = math.floor(lon1 / GRID_DEG) - math.floor(lon0 / GRID_DEG) + 1
    ny = math.floor(lat1 / GRID_DEG) - math.floor(lat0 / GRID_DEG) + 1
    lat_mid = 0.5 * (lat0 + lat1)
    cell_km2 = (GRID_DEG * 111.32 * math.cos(math.radians(lat_mid))) * (GRID_DEG * 110.57)
    return {
        "cells_touching_reserve": nx * ny,
        "cell_km2": cell_km2,
        "reserve_km2": reserve.PUBLISHED_TOTAL_KM2,
        "cell_over_reserve": cell_km2 / reserve.PUBLISHED_TOTAL_KM2,
    }


def parse_virtual_station(text: str) -> list[tuple[int, int, int, list[float]]]:
    """The data block only — ``(year, month, day, values)``. Header dates are ignored on purpose.

    A data row is a line whose first three whitespace-separated fields are a 4-digit year and two
    integers. That is a stricter test than "starts with a digit", which the header's
    ``1985 25 03`` also passes.
    """
    rows = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) != len(VS_COLUMNS):
            continue
        try:
            y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
            vals = [float(v) for v in parts[3:]]
        except ValueError:
            continue
        if len(str(y)) == 4 and 1 <= m <= 12 and 1 <= d <= 31:
            rows.append((y, m, d, vals))
    return rows


def probe(*, refresh: bool = False) -> SourceRecord:
    try:
        path = download(VS_URL, cache_dir("crw") / "gulf_of_aqaba_vs.txt", refresh=refresh)
        text = path.read_text()
        rows = parse_virtual_station(text)
    except Exception as exc:  # noqa: BLE001
        return errored(NAME, Role.INGEST, URL, LICENCE, "coralreefwatch.noaa.gov virtual station",
                       UNLOCKS, exc)

    if not rows:
        return SourceRecord(
            name=NAME, role=Role.INGEST, status=Status.EMPTY, url=URL, licence=LICENCE,
            access="GET the virtual-station .txt", unlocks=UNLOCKS,
            caveats=["the file downloaded but held no parseable data rows — format may have moved"],
        )

    import datetime as dt

    dates = [dt.date(y, m, d) for y, m, d, _ in rows]
    first, last = min(dates), max(dates)
    expected = (last - first).days + 1

    # The polygon centre, read from the file rather than assumed. This is the number that says
    # the station is not at Aqaba, so it is parsed, not hard-coded.
    centre: dict[str, float] = {}
    lines = text.splitlines()
    for i, line in enumerate(lines[:40]):
        if "Middle Longitude" in line and i + 1 < len(lines):
            centre["lon"] = float(lines[i + 1].strip())
        if "Middle Latitude" in line and i + 1 < len(lines):
            centre["lat"] = float(lines[i + 1].strip())

    # The census reprojects the Reserve polygon and so needs pyproj. A missing projection library
    # must not turn a successful coverage probe into an ERROR row — the CRW coverage question is
    # answered either way, and only the coarseness ratio is lost.
    try:
        census = reserve_cell_census()
    except Exception as exc:  # noqa: BLE001
        census = {"cells_touching_reserve": float("nan"), "cell_km2": float("nan"),
                  "reserve_km2": float("nan"), "cell_over_reserve": float("nan")}
        log.warning("reserve cell census unavailable (%s); coarseness ratio omitted", exc)

    detail: dict[str, object] = {
        "daily rows": f"{len(rows):,}",
        "completeness": f"{100 * len(rows) / expected:.2f}% of {expected:,} calendar days",
        "station centre": (f"{centre.get('lon', float('nan')):.4f} E, "
                           f"{centre.get('lat', float('nan')):.4f} N — MID-GULF, not Aqaba"),
        "km from the Reserve": f"~{abs(centre.get('lat', 28.6) - 29.43) * 110.57:.0f} km south",
        "CRW cells over the Reserve": f"{census['cells_touching_reserve']:.0f}",
        "one CRW cell": (f"{census['cell_km2']:.1f} km² = {census['cell_over_reserve']:.0f}x the "
                         f"{census['reserve_km2']} km² gazetted Reserve"),
        "columns": ", ".join(VS_COLUMNS[3:]),
    }

    return SourceRecord(
        name=NAME, role=Role.INGEST, status=Status.OK, url=URL, licence=LICENCE,
        access="GET coralreefwatch.noaa.gov/product/vs/data/gulf_of_aqaba.txt — no account",
        unlocks=UNLOCKS,
        span=(first.isoformat(), last.isoformat()),
        n_records=len(rows),
        resolution="5 km (0.05 deg) grid, aggregated to one gulf-wide polygon; daily",
        detail=detail,
        caveats=[
            (f"The 'Gulf of Aqaba' virtual station is centred at {centre.get('lat', 28.6):.2f} N — "
            "mid-gulf, ~90 km south of the Marine Reserve. It is a basin statistic with a place "
            "name on it, NOT a record for Aqaba."),
            ("The series is a polygon MIN/MAX plus a 90th-percentile hotspot value. There is no "
            "mean SST column. Do not difference it against our Reserve mean and call the "
            "residual a bias — they are different estimands."),
            (f"One CRW cell is {census['cell_over_reserve']:.0f}x the gazetted Reserve. No "
            "reserve-scale claim may be sourced from this product."),
            ("Header dates are YYYY DD MM while data rows are YYYY MM DD. Parse the data block "
            "only; this module does."),
        ],
    )


if __name__ == "__main__":
    sys.exit(run(probe, __doc__))

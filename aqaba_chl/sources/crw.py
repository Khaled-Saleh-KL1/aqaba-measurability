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

from .. import config
from . import Role, SourceRecord, Status
from ._cli import errored, run
from ._http import cache_dir, download, get_json

log = logging.getLogger(__name__)

NAME = "NOAA Coral Reef Watch"
URL = "https://coralreefwatch.noaa.gov/product/vs/gauges/gulf_of_aqaba.php"
LICENCE = ("MIXED — ⚠ 1985-2002 is Met Office OSTIA, ACADEMIC RESEARCH ONLY, 5-yr limit; "
           "2002- is GHRSST/NOAA, free and open. A paid product starts at 2002-06-01")
UNLOCKS = ("an independent basin-scale thermal record, 1985- · DHW and bleaching alerts without "
           "building them · a second route to check our own Landsat thermal record against")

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


# ---------------------------------------------------------------------------------------
# The gridded product — the cross-check the virtual station cannot support
# ---------------------------------------------------------------------------------------
#: ⚠ **CoralTemp v1.0 is a NIGHT-ONLY daily analysis, and this is the fact that decides the
#: cross-check.** Read off the dataset's own ``summary`` attribute, not assumed. It is blended
#: from three sources with two seams:
#:
#:     1985-2002   UK Met Office OSTIA night-only SST REANALYSIS
#:     2002-2016   NOAA/NESDIS reprocessed geo-polar blended night-only
#:     2016-       NOAA/NESDIS operational near-real-time geo-polar blended night-only
#:
#: So unlike the virtual station it *is* a single daily value per cell rather than a polygon
#: min/max — the estimand problem the station has is fixed. **A different and larger one replaces
#: it**: our Landsat record is a ~08:11 UTC *daytime* overpass, and this project has already
#: measured a **+2.161 K time-of-day artefact** against the pier (NUMBERS.md §5). Differencing a
#: daytime skin temperature against a night-only analysis measures the diurnal cycle, not a bias.
#:
#: ⚠⚠ **AND THE LICENCE IS NOT UNIFORM.** The 1985-2002 OSTIA portion carries the Met Office's
#: terms — **"pure academic research only, with no commercial or other application"**, a five-year
#: use limit, and a reproduction-licence form. The post-2002 portion is open GHRSST/NOAA. The
#: inventory's "US Government work — public domain" is correct for the recent record and WRONG for
#: the first seventeen years. Any commercial deliverable must start in 2002.
GRIDDED_ERAS: dict[str, tuple[str, str]] = {
    "OSTIA reanalysis (Met Office)": ("1985-04-01", "2002-06-01"),
    "NESDIS reprocessed": ("2002-06-01", "2016-01-01"),
    "NESDIS operational NRT": ("2016-01-01", "2100-01-01"),
}

GRIDDED_DIR = cache_dir("crw") / "gridded"
GRIDDED_ERDDAP = "https://pae-paha.pacioos.hawaii.edu/erddap/griddap/dhw_5km.csv"

#: The cell the Reserve sits in. ⚠ It spans 34.95-35.00 E, so its eastern half is inland Jordan;
#: CoralTemp still publishes a value there, which is a blended analysis over a part-land cell.
RESERVE_CELL_LAT, RESERVE_CELL_LON = 29.425, 34.975


#: The gridded variables this project pulls, and what each is for.
GRIDDED_VARS = ("CRW_SST", "CRW_SSTANOMALY", "CRW_DHW", "CRW_HOTSPOT")


def gridded_coverage(*, refresh: bool = False) -> tuple[str, str]:
    """The dataset's own ``time_coverage_start`` / ``_end``, as ``YYYY-MM-DD``. Read, not assumed.

    ⚠ The product runs **1985-04-01 to yesterday**, so the first and last calendar years are
    PARTIAL — and ERDDAP answers a request that starts before its record with a **404**, not with
    the overlap. See :func:`fetch_gridded_year`.
    """
    j = get_json("https://pae-paha.pacioos.hawaii.edu/erddap/info/dhw_5km/index.json",
                 cache_dir("crw") / "dhw_5km_info.json", refresh=refresh)
    want = {"time_coverage_start": None, "time_coverage_end": None}
    for r in j["table"]["rows"]:
        if r[1] == "NC_GLOBAL" and r[2] in want:
            want[r[2]] = str(r[4])[:10]
    if not all(want.values()):
        raise KeyError("dhw_5km info carries no time_coverage_start/_end")
    return want["time_coverage_start"], want["time_coverage_end"]


def fetch_gridded_year(var: str, year: int, *, refresh: bool = False):
    """One variable-year of the 5 km grid at the Reserve cell, cached as CSV.

    ⚠ **Pulled by YEAR because the PacIOOS ERDDAP takes ~1-2 minutes per variable-year even for a
    single cell**, and a whole-record request times out rather than being slow. The chunking is a
    property of the server, not a preference; see ``docs/record/rebuild-log.md``.

    ⚠ The griddap subset syntax indexes by COORDINATE VALUE in parentheses, not by array index.
    ``[(29.425)]`` is the cell containing that latitude; ``[29]`` would be the 30th row of the
    global grid, somewhere in the Pacific, and it returns a perfectly valid series.

    ⚠⚠ **THE FIRST AND LAST YEARS ARE PARTIAL, AND ERDDAP 404s RATHER THAN CLIPPING.** CoralTemp
    begins **1985-04-01** and ends yesterday, so a request for ``1985-01-01`` to ``1985-12-31``
    returns *404 Not Found* — not the nine months that exist. Measured 2026-08-09: a 42-year
    backfill loop lost **1985 and 2026 for all four variables** to exactly that, and the failure
    looks identical to a variable the server does not carry.

    The window is therefore **clamped to the dataset's own declared coverage**, read from its
    metadata by :func:`gridded_coverage` rather than hard-coded — a start date typed into this
    file would be a claim about somebody else's archive that nothing would recheck.
    """
    dest = GRIDDED_DIR / f"{var}_{year}.csv"
    if dest.exists() and dest.stat().st_size > 0 and not refresh:
        return dest

    lo, hi = f"{year}-01-01", f"{year}-12-31"
    try:
        cov_lo, cov_hi = gridded_coverage()
        lo, hi = max(lo, cov_lo), min(hi, cov_hi)
    except Exception as exc:  # noqa: BLE001 — an unreachable info endpoint must not stop the pull
        log.warning("coverage clamp unavailable (%s); requesting the whole calendar year", exc)
    if lo > hi:
        raise ValueError(f"{year} lies entirely outside the dataset's coverage")

    url = (f"{GRIDDED_ERDDAP}?{var}"
           f"[({lo}T12:00:00Z):1:({hi}T12:00:00Z)]"
           f"[({RESERVE_CELL_LAT}):1:({RESERVE_CELL_LAT})]"
           f"[({RESERVE_CELL_LON}):1:({RESERVE_CELL_LON})]")
    GRIDDED_DIR.mkdir(parents=True, exist_ok=True)
    from ._http import download

    return download(url, dest, refresh=refresh, timeout=600)


def gridded_series(var: str = "CRW_SST"):
    """Whatever year-chunks of the gridded product are cached, concatenated. No network.

    Pulled by year because the PacIOOS ERDDAP takes ~2 minutes per variable-year for a
    single-cell time series; see ``docs/record/rebuild-log.md``.
    """
    import pandas as pd

    frames = []
    for f in sorted(GRIDDED_DIR.glob(f"{var}_*.csv")):
        d = pd.read_csv(f, skiprows=[1])          # row 1 is the units row, not data
        # ⚠ CRW stamps every daily field at 12:00:00Z. Normalising to midnight is required or a
        # merge against a date key silently returns zero pairs.
        d["time"] = (pd.to_datetime(d["time"], errors="coerce", utc=True)
                     .dt.tz_localize(None).dt.normalize())
        frames.append(d[["time", var]].dropna())
    if not frames:
        return pd.DataFrame(columns=["time", var])
    return pd.concat(frames, ignore_index=True).sort_values("time").reset_index(drop=True)


def cross_check_against_landsat() -> dict:
    """Two routes to sea temperature at the Reserve, compared the only way that is honest.

    ⚠ **Absolute temperatures are NOT compared, and the refusal is the point.** CoralTemp is
    night-only and Landsat is a mid-morning overpass, so their difference is dominated by the
    diurnal cycle. Both are converted to anomalies against their **own** day-of-year climatology
    first; what is then compared is whether the two products agree about *departures*, which is
    the quantity a heatwave or a trend actually rests on.

    The raw absolute difference is reported alongside, unused, so the size of the diurnal term is
    visible rather than quietly divided out.
    """
    import numpy as np
    import pandas as pd

    from ..qc.checks import two_routes

    crw = gridded_series("CRW_SST").copy()
    if crw.empty:
        return {"status": "no gridded cache — run the year-chunk pull first"}

    ls = pd.read_csv(config.PROCESSED / "thermal_pixel_noise.csv", parse_dates=["date"])
    ls["day"] = ls.date.dt.normalize()
    ls = ls.groupby("day", as_index=False).mean_C.mean()

    # ⚠⚠ SHARED BASELINE — fit both day-of-year climatologies on the SAME window, or the difference
    # of anomalies measures the gap between two baselines, not between two products. A CRW cache
    # reaching back to 1986 sits below a recent Landsat mean over a warming basin, so fitting each
    # on its own span returned a spurious ~−0.46 K "disagreement"; restricted to the overlap it is
    # ~−0.045 K, agreeing with the published −0.043 K. See docs/record/decisions.md 2026-08-09 — this is
    # the failure mode that rule was written for, and it reappeared here on a fuller cache.
    lo = max(crw.time.min(), ls.day.min())
    hi = min(crw.time.max(), ls.day.max())
    crw = crw[(crw.time >= lo) & (crw.time <= hi)].copy()
    ls = ls[(ls.day >= lo) & (ls.day <= hi)].copy()

    def anom(t: pd.Series, y: pd.Series) -> pd.Series:
        w = 2 * np.pi * t.dt.dayofyear.to_numpy(float) / 365.25
        X = np.column_stack([np.ones_like(w), np.sin(w), np.cos(w), np.sin(2*w), np.cos(2*w)])
        v = y.to_numpy(float)
        return pd.Series(v - X @ np.linalg.lstsq(X, v, rcond=None)[0], index=y.index)

    crw["anom"] = anom(crw.time, crw.CRW_SST)
    ls["anom"] = anom(ls.day, ls.mean_C)

    j = ls.merge(crw, left_on="day", right_on="time", how="inner", suffixes=("_ls", "_crw"))
    if len(j) < 10:
        return {"status": f"only {len(j)} same-day pairs in the cached span"}

    absolute = two_routes(j.set_index("day").mean_C, j.set_index("day").CRW_SST,
                          name_a="Landsat 100 m (day)", name_b="CoralTemp 5 km (night)",
                          statistic_a="daytime skin temperature",
                          statistic_b="night-only blended analysis")
    anomalies = two_routes(j.set_index("day").anom_ls, j.set_index("day").anom_crw,
                           name_a="Landsat anomaly", name_b="CoralTemp anomaly",
                           statistic_a="anomaly", statistic_b="anomaly")
    r = float(np.corrcoef(j.anom_ls, j.anom_crw)[0, 1])
    return {"status": "ok", "n_pairs": len(j),
            "span": (str(j.day.min().date()), str(j.day.max().date())),
            "baseline_window": (str(lo.date()), str(hi.date())),
            "raw_mean_difference_K": float((j.mean_C - j.CRW_SST).mean()),
            "absolute": absolute, "anomaly": anomalies, "anomaly_correlation": r,
            "landsat_anom": j.set_index("day").anom_ls,
            "coraltemp_anom": j.set_index("day").anom_crw}

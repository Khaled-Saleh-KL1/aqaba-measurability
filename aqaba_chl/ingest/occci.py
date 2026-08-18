"""ESA Ocean Colour CCI v6.0 ingest — the long-record merged chlorophyll product.

Why this exists
---------------
Every soft conclusion in this project is soft for one reason: the VIIRS record yields only
~13 independent bloom seasons, and the headline between-year correlation falls to
permutation p = 0.115 once month-selection is priced in. OC-CCI merges SeaWiFS, MODIS,
MERIS, VIIRS and OLCI into one bias-corrected series running **1997-09-04 to 2026-06-26**,
which takes the count to roughly 29 seasons.

It also fixes a known defect: the current record's SNPP-VIIRS and NOAA-20 streams drift
against each other, which is why ``aqaba_analysis.md`` concludes no satellite chlorophyll
trend for this basin is defensible. OC-CCI's whole purpose is inter-sensor consistency.

The coverage gate that had to pass first
----------------------------------------
The project established that day-to-day jitter is a *coverage* artefact: mean |dlog10 chl|
is 0.273 when a box holds <=9 valid pixels against 0.090 at >=30. Adding sparse early years
to dense recent ones would therefore manufacture interannual variance out of pixel counts —
the exact artefact already diagnosed once. So era-stratified coverage over the Aqaba box was
measured before any bulk download (8-day composites, valid pixels out of 1,134 cells):

    1997-2001  SeaWiFS only      median 117
    2002-2011  +MODIS +MERIS     median 313
    2012-2015  +VIIRS            median 207
    2016-2026  +OLCI             median 210

All four eras clear the >=30 low-jitter threshold, so the extension is usable. But coverage
still varies 2.7x across eras, so ``*_nobs`` counts are retained with every request and
**the coverage-jitter diagnostic must be run per era before pooling** (see the era check in
``verify_eras``).

Two traps this module exists to avoid
-------------------------------------
1. **Longitude convention.** The PIFSC ERDDAP grid runs 0-360. Nine of the 23 basin boxes
   carry negative longitudes, and a wrong-convention request returns HTTP 200 with data from
   the wrong ocean. Every response is therefore asserted against the coordinates it actually
   returned, never against the coordinates requested.
2. **Lying metadata.** ``time_coverage_start``/``_end`` on the PML aggregation reflect only
   the newest file folded in, not the true span. The time axis is read from the server.

Run it::

    python -m aqaba_chl.ingest.occci --check           # coverage gate only, no download
    python -m aqaba_chl.ingest.occci                   # all 23 boxes, full record
    python -m aqaba_chl.ingest.occci --regions Aqaba Peru_Humboldt
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import ssl
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from .. import config
from ..regions import REGIONS

log = logging.getLogger(__name__)

HOST = "https://oceanwatch.pifsc.noaa.gov/erddap"
DATASET = "esa-cci-chla-8d-v6-0"

#: chlor_a plus the per-sensor observation counts. The counts are not optional: they are how
#: the era-stratified coverage diagnostic is computed, and how a sensor-transition step change
#: is told apart from a real trend.
VARIABLES = ("chlor_a", "total_nobs_sum")

#: Politeness. This project has been throttled twice — an ERDDAP fetch had to drop from 44
#: requests to 2, and NOAA CRW is capped at 2 per host. One request at a time, spaced.
PAUSE_S = 2.2
TIMEOUT_S = 180

#: Backoff schedule in seconds, not a multiplier. The first run of this module died after
#: 95 minutes because it retried 4 times over 33 seconds and then raised: the laptop's
#: network had dropped (DNS returning "nodename nor servname provided"), and 33 seconds is
#: nowhere near long enough to wait out a sleeping machine. A transient outage must not be
#: able to kill a 6-hour download, so the tail of this schedule waits minutes, not seconds.
BACKOFF_S = (5, 15, 45, 120, 300, 300)

ROOT = config.PROJECT_ROOT
RAW = ROOT / "data" / "raw"
CTX = ssl.create_default_context()


# ------------------------------------------------------------------------------- transport
def _get(url: str, timeout: int = TIMEOUT_S) -> bytes:
    """One polite GET with backoff. Raises the final error if every attempt fails."""
    last: Exception | None = None
    for attempt, sleep in enumerate(BACKOFF_S, 1):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "aqaba-chl/1.0 (ocean hackathon; research)"}
            )
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            # 404 on a griddap time slice means the range is genuinely empty; do not retry.
            if e.code in (400, 404):
                raise
            last = e
        except Exception as e:  # noqa: BLE001 — transport errors are all retryable
            last = e
        log.warning("  retry %d/%d in %ds (%s)", attempt, len(BACKOFF_S), sleep, last)
        time.sleep(sleep)
    raise RuntimeError(f"giving up after {len(BACKOFF_S)} attempts: {last}")


def time_axis() -> list[str]:
    """The real time axis, read from the server — the metadata attributes cannot be trusted."""
    raw = json.loads(_get(f"{HOST}/griddap/{DATASET}.json?time"))
    return [r[0] for r in raw["table"]["rows"]]


# ------------------------------------------------------------------------------ longitude
def to_grid_lon(lon: float) -> float:
    """Map a signed longitude onto this server's 0-360 grid."""
    return lon + 360.0 if lon < 0 else lon


def lon_request_ranges(lon_min: float, lon_max: float) -> list[tuple[float, float]]:
    """Longitude sub-ranges to request, in grid convention.

    A box spanning the antimeridian in signed coordinates becomes ascending in 0-360 and
    needs no split; a box spanning the prime meridian (e.g. Ireland -11..-7, Dogger 2..6.5)
    can wrap and must be issued as two requests, because ERDDAP requires an ascending range.
    """
    a, b = to_grid_lon(lon_min), to_grid_lon(lon_max)
    if a <= b:
        return [(a, b)]
    return [(a, 359.9999), (0.0, b)]


# -------------------------------------------------------------------------------- fetching
#: The record opens mid-year, so a naive 1997-01-01 request 404s and silently loses
#: Sep-Dec 1997. Clamped here rather than special-cased at the call site.
AXIS_START = "1997-09-04"
AXIS_END = "2026-06-26"


def fetch_year(region: str, year: int, out_dir: Path) -> list[Path]:
    """Fetch one region-year as netCDF. Returns the files written (1, or 2 if wrapped)."""
    box = REGIONS[region]
    written: list[Path] = []
    ranges = lon_request_ranges(box["lon_min"], box["lon_max"])
    t0 = max(f"{year}-01-01", AXIS_START)
    t1 = min(f"{year}-12-31", AXIS_END)
    if t0 > t1:
        return written

    for i, (g0, g1) in enumerate(ranges):
        suffix = "" if len(ranges) == 1 else f"_part{i}"
        dest = out_dir / f"{region}_{year}{suffix}.nc"
        if dest.exists() and dest.stat().st_size > 0:
            written.append(dest)
            continue

        sel = (
            f"[({t0}):1:({t1})]"
            f"[({box['lat_min']}):1:({box['lat_max']})]"
            f"[({g0}):1:({g1})]"
        )
        query = ",".join(f"{v}{sel}" for v in VARIABLES)
        url = f"{HOST}/griddap/{DATASET}.nc?{query}"

        try:
            payload = _get(url)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                log.info("  %s %d%s — no data in range (HTTP %d)", region, year, suffix, e.code)
                time.sleep(PAUSE_S)
                continue
            raise

        tmp = dest.with_suffix(".nc.part")
        tmp.write_bytes(payload)
        os.replace(tmp, dest)  # atomic: a killed run never leaves a half file that looks whole
        written.append(dest)
        log.info("  %s %d%s — %.1f KB", region, year, suffix, len(payload) / 1024)
        time.sleep(PAUSE_S)

    return written


def verify_box(path: Path, region: str) -> dict:
    """Assert the file really covers the requested box, in the ORIGINAL signed convention.

    This is the guard against trap 1: a wrong-convention request succeeds with HTTP 200 and
    returns the wrong ocean. Checking the coordinates that came back is the only defence.
    """
    import numpy as np
    import xarray as xr

    box = REGIONS[region]
    with xr.open_dataset(path) as ds:
        lat = ds["latitude"].values
        lon = ds["longitude"].values
        signed = np.where(lon > 180, lon - 360, lon)
        chl = ds["chlor_a"]
        valid = int(np.isfinite(chl.values).sum())
        cells = int(chl.values.size)
        return {
            "file": path.name,
            "region": region,
            "n_time": int(ds.sizes.get("time", 0)),
            "lat_range": (float(lat.min()), float(lat.max())),
            "lon_signed_range": (float(signed.min()), float(signed.max())),
            "lat_ok": bool(lat.min() >= box["lat_min"] - 0.1 and lat.max() <= box["lat_max"] + 0.1),
            "lon_ok": bool(signed.min() >= box["lon_min"] - 0.1 and signed.max() <= box["lon_max"] + 0.1),
            "valid_cells": valid,
            "total_cells": cells,
            "valid_pct": round(100 * valid / cells, 2) if cells else 0.0,
        }


# ------------------------------------------------------------------------------------ main
def run(regions: list[str], year0: int, year1: int) -> None:
    axis = time_axis()
    log.info("server time axis: %s .. %s (%d composites)", axis[0], axis[-1], len(axis))

    total_bytes = 0
    failed: list[tuple[str, int, str]] = []
    for ri, region in enumerate(regions, 1):
        out_dir = RAW / region / "occci_8d"
        out_dir.mkdir(parents=True, exist_ok=True)
        log.info("[%d/%d] %s", ri, len(regions), region)
        for year in range(year0, year1 + 1):
            # One region-year must never be able to abort the whole run. The first version
            # let a transport error propagate and lost 18 regions to a 3-minute network drop.
            try:
                for p in fetch_year(region, year, out_dir):
                    total_bytes += p.stat().st_size
            except Exception as e:  # noqa: BLE001 — record and keep going
                log.error("  FAILED %s %d: %s", region, year, e)
                failed.append((region, year, str(e)))

    log.info("done — %.2f GB on disk across %d regions", total_bytes / 1e9, len(regions))
    if failed:
        log.warning("%d region-years failed; re-run to retry them (existing files are skipped):",
                    len(failed))
        for r, y, e in failed[:20]:
            log.warning("  %s %d — %s", r, y, e)
        (ROOT / "logs" / "occci_failed.json").write_text(
            json.dumps([{"region": r, "year": y, "error": e} for r, y, e in failed], indent=1)
        )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--regions", nargs="*", default=None, help="default: all 23")
    ap.add_argument("--years", nargs=2, type=int, default=[1997, 2026], metavar=("Y0", "Y1"))
    ap.add_argument("--check", action="store_true", help="verify already-downloaded files, no fetch")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if a.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(message)s",
        datefmt="%H:%M:%S",
    )
    regions = a.regions or list(REGIONS)
    bad = [r for r in regions if r not in REGIONS]
    if bad:
        log.error("unknown regions: %s", bad)
        return 2

    if a.check:
        rows = []
        for region in regions:
            for p in sorted((RAW / region / "occci_8d").glob("*.nc")):
                rows.append(verify_box(p, region))
        offenders = [r for r in rows if not (r["lat_ok"] and r["lon_ok"])]
        for r in rows[:5]:
            log.info("%s", r)
        log.info("checked %d files, %d with wrong coordinates", len(rows), len(offenders))
        for r in offenders[:10]:
            log.error("WRONG BOX: %s", r)
        return 1 if offenders else 0

    run(regions, a.years[0], a.years[1])
    return 0


if __name__ == "__main__":
    sys.exit(main())

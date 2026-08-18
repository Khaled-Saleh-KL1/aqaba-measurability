"""CHIRPS v2.0 daily rainfall over the Wadi Yutum catchment — the Variable E rainfall series.

    python -m aqaba_chl.ingest.chirps                 # 1984-2026, ~90 s per year
    python -m aqaba_chl.ingest.chirps --years 2018 2018

Registered in ``docs/preregistrations/three-variables-preregistration.md`` §3.1a as commit ``6da3f82``.

WHY NOT ERA5, WHICH §3.1 ORIGINALLY REGISTERED
-----------------------------------------------
Two reasons, and the second is the one that matters::

    access    CDS's daily-statistics service accepts ONE YEAR per request over this box —
              probed at 10, 5, 3, 2, 1 years. 1984-2026 is 43 queued server-side requests.

    physics   §3.1 registered ERA5's 0.25 deg (~28 km) cell as a KNOWN one-directional bias:
              a desert convective cell is far smaller, so a catchment mean understates peaks.
              CHIRPS p05 is 0.05 deg — about 5.5 km — and relieves exactly that limitation.

⚠ **This is a claim about RESOLUTION, not about accuracy.** CHIRPS is a gauge-satellite blend and
the Jordanian desert is gauge-sparse, so over this catchment it leans on thermal-infrared cold-cloud
duration. Different error structure from ERA5's, not obviously a smaller one.

HOW A 1.26 GB FILE PER YEAR BECOMES A 90-SECOND READ
-----------------------------------------------------
``data.chc.ucsb.edu`` answers HTTP range requests (``206``), and the annual netCDF is chunked
``(20, 112, 400)``. fsspec + h5netcdf therefore fetch only the chunks intersecting the catchment
window — of order 250 kB of real data out of 1.26 GB.

⚠ **``SSL_CERT_FILE`` is set from ``certifi`` at import.** ``requests`` bundles its own CA store and
works out of the box; ``aiohttp``, which fsspec uses, reads the *system* store and fails on this
host with ``CERTIFICATE_VERIFY_FAILED``. The two libraries disagreeing about certificates looks
exactly like the file being missing — fsspec reports ``FileNotFoundError`` on the SSL error.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config

log = logging.getLogger(__name__)

BASE = "https://data.chc.ucsb.edu/products/CHIRPS-2.0/global_daily/netcdf/p05"

#: Registered §3.1 and unchanged by §3.1a. lat_min, lat_max, lon_min, lon_max — Wadi Yutum from
#: the Ras en Naqb escarpment to the mouth at the head of the Gulf.
CATCHMENT = (29.45, 30.00, 34.95, 35.75)

START_YEAR, END_YEAR = 1984, 2026

#: CHIRPS fill value. Anything negative is missing, never a measurement — the same class of trap as
#: the 29 Secchi zeros and the 15 pier temperatures of exactly 0.0 degC.
FILL_BELOW = 0.0

OUT = config.PROCESSED / "wadi_yutum_chirps_daily.csv"


def _use_certifi() -> None:
    try:
        import certifi
    except ImportError:
        return
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())


def fetch_year(year: int, catchment=CATCHMENT) -> pd.Series:
    """Catchment-mean daily rainfall for one year, mm/day, read over HTTP range requests."""
    import warnings

    import fsspec
    import xarray as xr

    _use_certifi()
    url = f"{BASE}/chirps-v2.0.{year}.days_p05.nc"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        f = fsspec.filesystem("http", block_size=2 ** 22).open(url)
        ds = xr.open_dataset(f, engine="h5netcdf")
        lat0, lat1, lon0, lon1 = catchment
        sub = ds["precip"].sel(latitude=slice(lat0, lat1), longitude=slice(lon0, lon1))
        vals = np.asarray(sub.values, dtype="float32")
        times = pd.DatetimeIndex(sub["time"].values).normalize()
    vals = np.where(vals < FILL_BELOW, np.nan, vals)
    return pd.Series(np.nanmean(vals, axis=(1, 2)), index=times, name="precip_mm")


#: Concurrent year fetches. Each year is an independent read of a different file, so this is
#: bounded by the server rather than by CPU. Kept modest — this is a public research host.
WORKERS = 6


def build(start: int = START_YEAR, end: int = END_YEAR, out: Path = OUT,
          *, refresh: bool = False, workers: int = WORKERS) -> pd.Series:
    """The whole record, cached to CSV. Resumes: years already in the cache are not re-fetched.

    ⚠ A year that fails is **skipped and logged**, never written as zeros. A year of zero rainfall
    and a year that was never downloaded are byte-identical downstream, and the second one would
    quietly move every rank in the event catalogue — the same trap
    ``scripts/merge_backfill.py`` refuses to write past.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    have = pd.Series(dtype="float64")
    if out.exists() and not refresh:
        have = pd.read_csv(out, index_col=0, parse_dates=True)["precip_mm"]
        log.info("%d days already cached in %s", len(have), out)

    got = {int(y) for y in have.index.year.unique()} if len(have) else set()
    todo = [y for y in range(start, end + 1) if y not in got]
    if not todo:
        return have.rename("precip_mm")
    log.info("fetching %d years with %d workers", len(todo), workers)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fetch_year, y): y for y in todo}
        for fut in as_completed(futures):
            year = futures[fut]
            try:
                s = fut.result()
            except Exception as exc:  # noqa: BLE001 — one bad year must not lose the rest
                log.error("%d failed: %s", year, str(exc).splitlines()[-1][:120])
                continue
            have = pd.concat([have, s]).sort_index()
            have = have[~have.index.duplicated(keep="last")]
            out.parent.mkdir(parents=True, exist_ok=True)
            have.rename("precip_mm").to_csv(out)
            log.info("%d: %d days, max %.2f mm, mean %.3f mm/d  (%d days cached)",
                     year, len(s), float(s.max()), float(s.mean()), len(have))
    return have.rename("precip_mm")


def load(out: Path = OUT, *, require_complete: bool = True,
         start: int = START_YEAR, end: int = END_YEAR) -> pd.Series:
    """The cached catchment-mean daily rainfall series.

    ⚠⚠ **Refuses a record with missing years unless explicitly overridden**, because Variable E's
    event criterion is a **rank over the whole record** (registered §3.2). A year that was never
    downloaded is indistinguishable downstream from a year with no rain, and dropping it silently
    promotes ten other days into the top 20 — a catalogue that looks complete and is not.

    This is the same guard, for the same reason, as ``scripts/merge_backfill.py``'s refusal to
    write when a year on the merged axis has zero observed days. Per ``docs/record/findings-log.md`` §4,
    every expensive failure in this project's ingest history was a silent one.
    """
    if not out.exists():
        raise FileNotFoundError(
            f"no CHIRPS series at {out} — run `python -m aqaba_chl.ingest.chirps`")
    s = pd.read_csv(out, index_col=0, parse_dates=True)["precip_mm"]
    s.index = pd.DatetimeIndex(s.index).normalize()
    s = s.sort_index().rename("precip_mm")

    have = set(s.index.year.unique())
    missing = [y for y in range(start, end + 1) if y not in have]
    if missing and require_complete:
        raise ValueError(
            f"CHIRPS record is INCOMPLETE — {len(missing)} of {end - start + 1} years missing: "
            f"{missing}. The event catalogue is a RANK over the whole record, so a missing year "
            "promotes other days into the top 20 and the catalogue would look complete and not "
            "be. Finish `python -m aqaba_chl.ingest.chirps`, or pass require_complete=False and "
            "state the gap in every number derived from it.")
    if missing:
        log.warning("⚠ %d years MISSING and the caller accepted it: %s", len(missing), missing)
    return s


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--years", nargs=2, type=int, metavar=("START", "END"),
                   default=[START_YEAR, END_YEAR])
    p.add_argument("--refresh", action="store_true")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    s = build(args.years[0], args.years[1], refresh=args.refresh)
    years = sorted(s.index.year.unique())
    print(f"\n{len(s):,} days, {s.index.min().date()} .. {s.index.max().date()}")
    print(f"years present: {len(years)} ({years[0]}-{years[-1]})")
    missing = [y for y in range(args.years[0], args.years[1] + 1) if y not in years]
    if missing:
        print(f"⚠ MISSING years, reported not filled: {missing}")
    print(f"mean {s.mean():.3f} mm/d   max {s.max():.2f} mm/d   "
          f"days > 0.1 mm {(s > 0.1).sum():,}")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

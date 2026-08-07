"""ERA5 pulls the three-new-variables brief needs, kept OUT of the Component B store.

    python -m aqaba_chl.ingest.era5_aux --what wind    # 10 m u/v at S1 overpass hours, 2014-
    python -m aqaba_chl.ingest.era5_aux --what precip  # Wadi Yutum catchment rainfall, 1984-
    python -m aqaba_chl.ingest.era5_aux --what both --dry-run

⚠ **These do not live in ``data/raw/era5/`` and must not.** :func:`aqaba_chl.ingest.era5.load`
globs ``era5_aqaba_*.nc`` and concatenates whatever it finds on the time axis. The wind pull below
carries **only eight hours of each day**, so dropping it into that directory would silently turn
the Component B flux store into a series with 16 missing hours a day — finite, plausible, and
wrong. Separate directories, separate prefixes.

TWO PULLS, TWO PURPOSES
-----------------------
``wind``    Gate C1. SAR oil detection works only inside a wind-speed window, so the gate is
            "what fraction of Sentinel-1 acquisitions fall inside it, by month". That needs the
            wind *at the overpass instant*, not a daily mean — a daily mean over a basin where the
            afternoon sea breeze runs hard would answer a different question.

``precip``  Variable E. A dated flood catalogue over the Wadi Yutum catchment, 1984-2026, from
            which the hyperpycnal claim gets tested against our own optical record.

⚠ **ERA5 is 0.25 deg — about 28 km.** Wadi Yutum's catchment is ~4,000 km², so it spans roughly a
dozen cells, but a desert flash flood is driven by a convective cell far smaller than one of them.
ERA5 therefore reports a catchment-scale average that **under-states peak intensity**, which biases
the event catalogue towards missing small events rather than inventing large ones. Registered in
``docs/three-variables-preregistration.md`` §3 as a known and one-directional limitation.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import pandas as pd
import xarray as xr

from .. import config
from .era5 import _client

log = logging.getLogger(__name__)

DATASET = "reanalysis-era5-single-levels"
DAILY_DATASET = "derived-era5-single-levels-daily-statistics"

# --------------------------------------------------------------------------------------
# Gate C1 — wind at the Sentinel-1 overpass
# --------------------------------------------------------------------------------------

#: N, W, S, E — the CDS ordering, matching :data:`aqaba_chl.ingest.era5.AQABA_AREA`'s northern
#: half. The Aqaba box only; the wind that matters is the wind over the scene being judged.
AQABA_WIND_AREA = [29.60, 34.80, 29.20, 35.20]

WIND_VARS = ("10m_u_component_of_wind", "10m_v_component_of_wind")

#: ⚠ **Eight hours a day, not twenty-four.** Sentinel-1 crosses this box at ~03:37 UTC descending
#: and ~15:40 UTC ascending, so hours 02-05 and 14-17 bracket both with room for orbital drift and
#: leave a neighbour on each side for linear interpolation onto the exact acquisition second. The
#: other sixteen hours would be 3x the download for a question nobody is asking.
WIND_HOURS = (2, 3, 4, 5, 14, 15, 16, 17)

WIND_DIR = config.RAW / "era5_s1_wind"

#: Sentinel-1A's first acquisitions. Nothing before this exists to score.
WIND_START_YEAR = 2014

# --------------------------------------------------------------------------------------
# Variable E — Wadi Yutum catchment rainfall
# --------------------------------------------------------------------------------------

#: N, W, S, E. A **bounding box, not a delineated watershed** — Wadi Yutum drains the highlands
#: north-east of Aqaba and enters the Gulf at the head, and this box covers the wadi from the Ras
#: en Naqb escarpment down to the mouth. At 0.25 deg it is ~3 x 4 cells, so a true delineation
#: would move perhaps one cell and is not worth a DEM. Registered before use.
WADI_YUTUM_AREA = [30.00, 34.95, 29.45, 35.75]

PRECIP_DIR = config.RAW / "era5_wadi_precip"

PRECIP_START_YEAR = 1984


def _year_blocks(start: int, end: int, size: int) -> list[list[int]]:
    years = list(range(start, end + 1))
    return [years[i:i + size] for i in range(0, len(years), size)]


def fetch_wind(start: int = WIND_START_YEAR, end: int | None = None, out_dir: Path = WIND_DIR,
               *, dry_run: bool = False, block: int = 4) -> list[Path]:
    """10 m u/v over the Aqaba box at :data:`WIND_HOURS`, one file per variable per year block.

    Blocked at four years because ``12 x 31 x 8 x 4 = 11,904`` fields sits inside the measured CDS
    ceiling of (19,440, 39,096] recorded in :mod:`aqaba_chl.ingest.era5`. One variable per request
    so the response is a bare netCDF rather than the zip a multi-variable request returns.
    """
    end = end or pd.Timestamp.now().year
    out_dir.mkdir(parents=True, exist_ok=True)
    got: list[Path] = []
    for years in _year_blocks(start, end, block):
        for var in WIND_VARS:
            path = out_dir / f"era5_s1wind_{years[0]}_{years[-1]}_{var}.nc"
            if path.exists():
                log.info("%s already on disk", path.name)
                got.append(path)
                continue
            req = {
                "product_type": ["reanalysis"],
                "variable": [var],
                "year": [str(y) for y in years],
                "month": [f"{m:02d}" for m in range(1, 13)],
                "day": [f"{d:02d}" for d in range(1, 32)],
                "time": [f"{h:02d}:00" for h in WIND_HOURS],
                "area": AQABA_WIND_AREA,
                "data_format": "netcdf",
                "download_format": "unarchived",
            }
            if dry_run:
                log.info("[dry-run] %s (%d fields)", path.name, 12 * 31 * len(WIND_HOURS) * len(years))
                continue
            try:
                _client().retrieve(DATASET, req, str(path))
                log.info("%s -> %.2f MB", path.name, path.stat().st_size / 1e6)
                got.append(path)
            except Exception as exc:  # noqa: BLE001 — one block must not lose the rest
                log.error("%s failed: %s", path.name, str(exc).splitlines()[-1][:160])
    return got


def fetch_precip(start: int = PRECIP_START_YEAR, end: int | None = None,
                 out_dir: Path = PRECIP_DIR, *, dry_run: bool = False,
                 block: int = 3) -> list[Path]:
    """Daily total precipitation over the Wadi Yutum box, from CDS's daily-statistics service.

    ⚠ **Daily sums are requested from CDS rather than summed here from hourly data.** ERA5's
    ``total_precipitation`` is an accumulation whose stamped hour is the END of the accumulation
    interval, so a hand-rolled daily sum has an off-by-one-hour trap that shifts a storm across a
    date boundary — exactly the class of silent error the event catalogue cannot survive, since an
    event dated a day early would be matched against the wrong satellite scenes.
    """
    end = end or pd.Timestamp.now().year
    out_dir.mkdir(parents=True, exist_ok=True)
    got: list[Path] = []
    for years in _year_blocks(start, end, block):
        path = out_dir / f"era5_wadi_precip_{years[0]}_{years[-1]}.nc"
        if path.exists():
            log.info("%s already on disk", path.name)
            got.append(path)
            continue
        req = {
            "product_type": "reanalysis",
            "variable": ["total_precipitation"],
            "year": [str(y) for y in years],
            "month": [f"{m:02d}" for m in range(1, 13)],
            "day": [f"{d:02d}" for d in range(1, 32)],
            "daily_statistic": "daily_sum",
            "time_zone": "utc+00:00",
            "frequency": "1_hourly",
            "area": WADI_YUTUM_AREA,
        }
        if dry_run:
            log.info("[dry-run] %s", path.name)
            continue
        try:
            _client().retrieve(DAILY_DATASET, req, str(path))
            log.info("%s -> %.2f MB", path.name, path.stat().st_size / 1e6)
            got.append(path)
        except Exception as exc:  # noqa: BLE001
            log.error("%s failed: %s", path.name, str(exc).splitlines()[-1][:160])
    return got


# --------------------------------------------------------------------------------------
# Readers
# --------------------------------------------------------------------------------------

def _open(files: list[Path]) -> xr.Dataset:
    ds = xr.open_mfdataset([str(f) for f in files], combine="by_coords",
                           compat="override", coords="minimal")
    return ds.rename({"valid_time": "time"}) if "valid_time" in ds.dims else ds


def load_wind_speed(out_dir: Path = WIND_DIR) -> pd.Series:
    """Box-mean 10 m **scalar** wind speed, m/s, indexed by UTC hour.

    ⚠ Magnitude per cell first, box mean after — ``mean(|U|) >= |mean(U)|``, and averaging the
    vectors first understates the speed whenever the field turns across the box. The same trap is
    documented at :mod:`aqaba_chl.ingest.wind`; it is repeated here because this store is read by a
    different module and the two must not disagree about what "wind speed" means.
    """
    files = sorted(out_dir.glob("era5_s1wind_*.nc"))
    if not files:
        raise FileNotFoundError(
            f"no ERA5 wind under {out_dir} — run `python -m aqaba_chl.ingest.era5_aux --what wind`")
    ds = _open(files)
    u = ds["u10"] if "u10" in ds else ds["10m_u_component_of_wind"]
    v = ds["v10"] if "v10" in ds else ds["10m_v_component_of_wind"]
    spd = (u ** 2 + v ** 2) ** 0.5
    dims = [d for d in spd.dims if d != "time"]
    s = spd.mean(dim=dims).to_series().sort_index()
    return s[~s.index.duplicated(keep="first")].rename("wind_ms")


def load_precip(out_dir: Path = PRECIP_DIR) -> pd.Series:
    """Catchment-mean daily rainfall, **mm/day**, indexed by date.

    ERA5 ``tp`` is metres of water equivalent; x1000 gives mm. The catchment mean is the mean over
    every cell in the box — see the module docstring on why that under-states a convective peak.
    """
    files = sorted(out_dir.glob("era5_wadi_precip_*.nc"))
    if not files:
        raise FileNotFoundError(
            f"no ERA5 precip under {out_dir} — run "
            "`python -m aqaba_chl.ingest.era5_aux --what precip`")
    ds = _open(files)
    tp = ds["tp"] if "tp" in ds else ds["total_precipitation"]
    dims = [d for d in tp.dims if d != "time"]
    s = (tp.mean(dim=dims) * 1000.0).to_series().sort_index()
    s = s[~s.index.duplicated(keep="first")]
    s.index = pd.DatetimeIndex(s.index).normalize()
    return s.rename("precip_mm")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--what", choices=("wind", "precip", "both"), default="both")
    p.add_argument("--start", type=int, default=None)
    p.add_argument("--end", type=int, default=None)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S")

    if args.what in ("wind", "both"):
        fetch_wind(args.start or WIND_START_YEAR, args.end, dry_run=args.dry_run)
    if args.what in ("precip", "both"):
        fetch_precip(args.start or PRECIP_START_YEAR, args.end, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())

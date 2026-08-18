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

``precip``  ⚠ **ABANDONED on access grounds — Variable E now uses** :mod:`aqaba_chl.ingest.chirps`.
            Kept because it records a measured API limit, not because it is on any live path.

⚠⚠ **MEASURED, so nobody re-probes it: ``derived-era5-single-levels-daily-statistics`` accepts
exactly ONE YEAR per request over this box.** Probed against the live API on 2026-08-07::

    10 years   REJECTED   "Your request is too large, please reduce your selection."
     5 years   REJECTED
     3 years   REJECTED
     2 years   REJECTED
     1 year    ACCEPTED

That makes 1984-2026 **43 separately queued server-side requests**, which is why
``docs/preregistrations/three-variables-preregistration.md`` §3.1a moves the rainfall series to CHIRPS. Note this
limit is far stricter than the ~19,440-field ceiling on ``reanalysis-era5-single-levels``
(:data:`aqaba_chl.ingest.era5.CDS_MAX_FIELDS_ACCEPTED`) — the derived services are budgeted
separately, so a size that works on one says nothing about the other.

⚠ **ERA5 is 0.25 deg — about 28 km.** Wadi Yutum's catchment is ~4,000 km², so it spans roughly a
dozen cells, but a desert flash flood is driven by a convective cell far smaller than one of them.
ERA5 therefore reports a catchment-scale average that **under-states peak intensity**, which biases
the event catalogue towards missing small events rather than inventing large ones. CHIRPS at
0.05 deg relieves exactly this; §3.1a is the registration for the swap.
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

#: ⚠⚠ **MEASURED: CDS runs exactly ONE request per user at a time against the CDS-MARS archive.**
#: The API says so itself — every job carries ``metadata.qos.status.user[0].info`` reading
#: *"The maximum number of per-user requests that access the CDS-MARS data is 1"*, with live
#: ``queued`` / ``running`` counts beside it. Observed on 2026-08-07: run times of 10-23 minutes
#: each and an **8-9 second handover** between consecutive jobs, against a service-wide 460
#: running / ~3,500 queued.
#:
#: **Three things follow, and the second is a mistake this file's author made twice:**
#:
#: 1. ``cdsapi`` logs only ``accepted`` / ``running``, which looks identical whether you are second
#:    in line or the service is down. **The queue state is in the job metadata, not the log** —
#:    ``GET {url}/retrieve/v1/jobs?limit=50``.
#: 2. **Splitting work across parallel clients parallelises nothing.** Two processes each fetching
#:    u and v produce *four* serial requests where two would have done. With a per-user
#:    concurrency of 1 the only lever is **fewer and smaller requests**.
#: 3. ⚠ **A killed client leaves its job holding the slot.** Cancel it with
#:    ``DELETE {url}/retrieve/v1/jobs/{jobID}`` or you queue behind yourself.
CDS_MAX_CONCURRENT_PER_USER = 1

# --------------------------------------------------------------------------------------
# Gate C1 — wind at the Sentinel-1 overpass
# --------------------------------------------------------------------------------------

#: N, W, S, E — the CDS ordering, matching :data:`aqaba_chl.ingest.era5.AQABA_AREA`'s northern
#: half. The Aqaba box only; the wind that matters is the wind over the scene being judged.
AQABA_WIND_AREA = [29.60, 34.80, 29.20, 35.20]

WIND_VARS = ("10m_u_component_of_wind", "10m_v_component_of_wind")

#: ⚠ **Four hours a day, not twenty-four, and the count is set by the CDS cost limit rather than
#: by taste.** Every Sentinel-1 acquisition over this box in the 2014-2026 catalogue falls at
#: 03:35-03:37 or 15:39-15:48 UTC, so these four hours bracket every one of them and linear
#: interpolation onto the exact acquisition second has a neighbour on each side.
#:
#: The arithmetic that fixes the number: ``13 years x 12 months x 31 days x 4 hours = 19,344``
#: fields, which sits just inside the measured CDS ceiling of 19,440 accepted (see
#: :data:`aqaba_chl.ingest.era5.CDS_MAX_FIELDS_ACCEPTED`). That makes the whole record **one
#: request per variable**. Eight hours would need four blocked requests per variable, and CDS
#: queues each one server-side for tens of minutes — 2 requests against 8 is the difference
#: between an hour and half a day.
#:
#: ⚠ An acquisition outside these hours yields **NaN**, not a wrong number:
#: :func:`aqaba_chl.sar.gate_c1.wind_at` refuses to extrapolate, and Gate C1 reports unresolved
#: acquisitions separately rather than counting them as outside the wind window.
WIND_HOURS = (3, 4, 15, 16)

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
               *, dry_run: bool = False, block: int = 20) -> list[Path]:
    """10 m u/v over the Aqaba box at :data:`WIND_HOURS`, one file per variable per year block.

    ``block`` defaults to 20 years, i.e. **the whole record in one request per variable** — see
    :data:`WIND_HOURS` for the field arithmetic that makes that fit. One variable per request so
    the response is a bare netCDF rather than the zip a multi-variable request returns.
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
                 block: int = 15) -> list[Path]:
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
    """Merge the store's files on their shared time axis.

    ⚠ ``join="outer"`` is **pinned, not inherited**. xarray is changing this default to
    ``"exact"``, which raises when the files' time axes are not identical — and they are not
    identical here by design, because CDS may deliver ``u`` as one full-range file while ``v``
    arrives in two halves. Leaving it to the default means this loader keeps working until an
    xarray upgrade turns a working store into a ``ValueError``. A default that is about to change
    under you is the same class of hazard as an undeclared reflectance offset: nothing in the call
    tells you, and the failure arrives later and elsewhere.
    """
    ds = xr.open_mfdataset([str(f) for f in files], combine="by_coords",
                           compat="override", coords="minimal", join="outer")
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
    names = {"u": ("u10", "10m_u_component_of_wind"), "v": ("v10", "10m_v_component_of_wind")}
    got = {k: next((n for n in cands if n in ds), None) for k, cands in names.items()}
    if None in got.values():
        # ⚠ Refuse rather than fall back. CDS queues each variable-year block separately, so a
        # half-downloaded store is the NORMAL mid-run state — and |u| alone is a plausible-looking
        # wind speed that is wrong by up to sqrt(2) and biased low, which would move Gate C1's
        # window fraction without anything looking broken.
        missing = [k for k, v in got.items() if v is None]
        raise FileNotFoundError(
            f"ERA5 wind store under {out_dir} is INCOMPLETE — {missing} component(s) missing "
            f"from {len(files)} file(s). Wait for `python -m aqaba_chl.ingest.era5_aux --what wind` "
            "to finish; a speed computed from one component alone is wrong and biased low.")
    u, v = ds[got["u"]], ds[got["v"]]

    # ⚠ **The two components' time axes must match, and a split store is where they stop matching.**
    # CDS delivers whatever blocks it manages, so u may arrive as one full-range file while v
    # arrives as two halves. Any step present in one component and absent from the other becomes a
    # silent NaN in the speed — harmless downstream, because `gate_c1.wind_at` refuses to
    # extrapolate and Gate C1 counts unresolved acquisitions separately rather than calling them
    # "outside the window" — but a store with a seam is a store worth knowing about. This is the
    # "two routes to the same quantity" check (`decisions.md` 2026-08-08) applied to the store's
    # own axis: u's time steps and v's time steps are two routes to "when was it windy".
    other = [d for d in u.dims if d != "time"]
    u_ok = u.notnull().any(dim=other).to_series()
    v_ok = v.notnull().any(dim=other).to_series()
    seam = int((u_ok & ~v_ok).sum() + (v_ok & ~u_ok).sum())
    if seam:
        miss = sorted(set(u_ok[u_ok & ~v_ok].index) | set(v_ok[v_ok & ~u_ok].index))
        log.warning("⚠ %d time step(s) have one wind component but not the other (%s .. %s) — "
                    "a seam between blocks. They become NaN and are reported as unresolved, "
                    "never as outside the wind window.", seam, miss[0], miss[-1])

    spd = (u ** 2 + v ** 2) ** 0.5
    dims = [d for d in spd.dims if d != "time"]
    s = spd.mean(dim=dims).to_series().sort_index()
    s = s[~s.index.duplicated(keep="first")].rename("wind_ms")
    s.attrs["seam_steps"] = seam
    s.attrs["n_files"] = len(files)
    return s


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

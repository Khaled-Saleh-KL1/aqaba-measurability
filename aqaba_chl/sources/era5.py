"""ERA5 — what is already on disk, what the brief still wants, and what a full pull would cost.

    python -m aqaba_chl.sources.era5

⚠ **This probe submits nothing.** CDS queues jobs for hours and the foundation brief's own
instruction is to submit with a waiter and not to poll. A Day-1 inventory row has to be cheap and
repeatable, so this reads the local cache and the credential file and reports the gap. The actual
pulls belong to :mod:`aqaba_chl.ingest.era5` (fluxes and wind, Component B) and
:mod:`aqaba_chl.ingest.era5_aux` (overpass-hour wind for SAR).

⚠ **THE REQUEST-SIZE CEILING IS DATASET-SPECIFIC AND HAS ALREADY BEEN MEASURED TWICE.** Both
numbers are recorded in code so nobody re-probes a live API to rediscover them:
``reanalysis-era5-single-levels`` accepts ~19,440 fields per request
(:data:`~aqaba_chl.ingest.era5.CDS_MAX_FIELDS_ACCEPTED`), while
``derived-era5-single-levels-daily-statistics`` accepts **exactly one year** over this box. A size
that works on one says nothing about the other, because the derived services are budgeted
separately.

⚠ **0.25 deg is ~28 km, and this gulf is 5-25 km wide.** Every ERA5 cell over the water is part
land. That is tolerable for the basin-scale heat-flux and wind-window work it is used for, and it
is *not* tolerable for anything claiming to describe conditions at the Reserve. The same
resolution warning that kills a CRW reserve-scale claim applies here more strongly.

WHAT THE BRIEF ADDS TO WHAT WE HOLD
------------------------------------
Held: the four heat-flux components and 10 m u/v, 2002-2018, plus a separate overpass-hour wind
pull 2014-. The brief additionally asks for 2 m temperature, dewpoint, surface solar radiation,
evaporation and **total precipitation**, and for the full 1940-present span rather than 2002-2018.
Precipitation is the one with a live consumer — the flood catalogue — and it has already been
moved to CHIRPS on access grounds (:mod:`aqaba_chl.ingest.chirps`), so it is listed here as
*superseded* rather than as a gap.
"""

from __future__ import annotations

import sys
from pathlib import Path

from . import Role, SourceRecord, Status
from ._cli import run

NAME = "ERA5 (Copernicus CDS)"
URL = "https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels"
LICENCE = "Copernicus Licence — free reuse with attribution, including commercial"
UNLOCKS = ("air-sea heat-flux climatology · the SAR wind window · wind-dependent skin/bulk "
           "correction for the thermal validation · dispersion context · the flood catalogue")

CDSAPIRC = Path.home() / ".cdsapirc"

#: Variables the foundation brief §3.1 asks for that are not in :data:`ingest.era5.VARIABLES`.
#: ``total_precipitation`` is deliberately annotated rather than silently listed as missing.
BRIEF_EXTRA_VARS = {
    "total_precipitation": "SUPERSEDED — moved to CHIRPS at 0.05 deg; see ingest.chirps",
    "surface_solar_radiation_downwards": "not yet pulled (surface_net_solar_radiation is held)",
}


def _held() -> tuple[dict[str, object], set[int], int]:
    """``(detail, years, n_files)`` for whatever is in ``data/raw/era5/``. No network.

    ⚠ The gap list is not cosmetic. The held pull skipped 2014, and a year missing from the
    middle of a span is invisible in a "2002-2018" label — which is exactly the shape of failure
    an inventory exists to surface.
    """
    from ..ingest import era5

    files = sorted(era5.RAW_DIR.glob("era5_aqaba_*.nc")) if era5.RAW_DIR.exists() else []
    years, variables = set(), set()
    for f in files:
        parts = f.stem.split("_")
        if len(parts) > 3 and parts[2].isdigit():
            years.add(int(parts[2]))
            variables.add("_".join(parts[3:]))

    detail: dict[str, object] = {
        "files held": len(files),
        "years held": f"{min(years)}-{max(years)} ({len(years)} yr)" if years else "none",
        "variables held": ", ".join(sorted(variables)) or "none",
    }
    if years:
        missing = sorted(set(range(min(years), max(years) + 1)) - years)
        detail["gaps inside the held span"] = ", ".join(map(str, missing)) or "none"
    return detail, years, len(files)


def probe(*, refresh: bool = False) -> SourceRecord:   # `refresh` is unused: nothing is fetched
    from ..ingest import era5

    detail, years, n_files = _held()
    detail["brief asks for"] = "1940-present; held span is a fraction of it"
    for var, note in BRIEF_EXTRA_VARS.items():
        detail[f"extra: {var}"] = note
    detail["request ceiling (single-levels)"] = f"{era5.CDS_MAX_FIELDS_ACCEPTED:,} fields"
    detail["request ceiling (derived daily)"] = "1 year per request — measured 2026-08-07"
    detail["area (N,W,S,E)"] = str(era5.AQABA_AREA)

    has_creds = CDSAPIRC.exists()
    detail["~/.cdsapirc"] = "present" if has_creds else "ABSENT — pulls will fail"
    try:
        import cdsapi  # noqa: F401
        detail["cdsapi installed"] = "yes"
        importable = True
    except ImportError:
        detail["cdsapi installed"] = "NO — pip install -e '.[ingest]'"
        importable = False

    status = (Status.OK if n_files and has_creds and importable
              else Status.BLOCKED if not (has_creds and importable)
              else Status.EMPTY)

    caveats = [
        ("0.25 deg (~28 km) over a gulf 5-25 km wide — every marine cell is part land. Basin "
        "scale only; never a Reserve-scale statement."),
        ("This probe submits no job. The held span is 2002-2018, not the 1940-present the brief "
        "asks for; extending it is a queued CDS pull, not an inventory action."),
    ]
    if not has_creds:
        caveats.append(f"{CDSAPIRC} is absent — a free CDS personal access token is needed first.")

    return SourceRecord(
        name=NAME, role=Role.INGEST, status=status, url=URL, licence=LICENCE,
        access="cdsapi against reanalysis-era5-single-levels — free account, jobs queue for hours",
        unlocks=UNLOCKS,
        span=(str(min(years)), str(max(years))) if years else None,
        # ⚠ Deliberately None. A netCDF file count is not a record count, and putting 49 in the
        # "in-box records" column would invite comparison with OBIS's 57,117 — two quantities
        # with nothing in common. The file count is in the detail table where it means something.
        n_records=None,
        resolution="0.25 deg (~28 km), hourly",
        detail=detail, caveats=caveats,
    )


if __name__ == "__main__":
    sys.exit(run(probe, __doc__))

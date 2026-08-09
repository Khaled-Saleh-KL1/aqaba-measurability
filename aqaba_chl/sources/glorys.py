"""GLORYS / Mercator reanalysis — held on disk, and measured to be too coarse for the interior.

    python -m aqaba_chl.sources.glorys

Foundation brief §3.8 carries the verdict already: *at 1/12° (~8 km) this is too coarse for the
gulf interior; boundary and context only.* This probe exists so that the verdict is a **printed
measurement** rather than a sentence somebody typed — the standing rule is that a number is real
only if a command prints it, and "8 km cannot resolve a 25 km gulf" is a number.

⚠ **The grid spacing is read out of the held file, not assumed from the product name.** Copernicus
Marine serves several GLORYS configurations and at least one regional product on a finer grid;
a row asserting 1/12° because the catalogue page says so is the same class of claim as an
unverified licence.

⚠ **What is held is a mixed-layer-depth extract, not a surface field.** It was pulled for the
basin-comparison work (``data/raw/glorys_mld/``, 24 basins) and never for this gulf's own physics.
So this row is honest about being a *holding*, not a stream: :mod:`aqaba_chl.qc.report` gives it a
page that says there is no series to quality-control and why.
"""

from __future__ import annotations

import sys

from .. import config
from . import Role, SourceRecord, Status
from ._cli import errored, run

NAME = "GLORYS / Mercator reanalysis"
URL = "https://data.marine.copernicus.eu/product/GLOBAL_MULTIYEAR_PHY_001_030/description"
LICENCE = "Copernicus Marine Service — free reuse with attribution, including commercial"
UNLOCKS = "boundary and regional context for the gulf's physics. NOT a local product"

HELD = config.RAW / "glorys_mld"
AQABA_FILE = "glorys_mld_Aqaba.nc"

#: The gulf's width, km. The number the resolution has to be compared against — a 25 km basin
#: sampled by 8 km cells has three across it, and the shore cells are part land.
GULF_WIDTH_KM = 25.0


def probe(*, refresh: bool = False) -> SourceRecord:
    """Read the held extract and measure its grid. No network: the file is already on disk."""
    import numpy as np
    import xarray as xr

    path = HELD / AQABA_FILE
    if not path.exists():
        return SourceRecord(
            name=NAME, role=Role.INGEST, status=Status.BLOCKED, url=URL, licence=LICENCE,
            access="copernicusmarine client, free account",
            unlocks=UNLOCKS,
            caveats=[f"nothing held at {path} — the extract has not been pulled for this basin"],
        )

    try:
        with xr.open_dataset(path) as ds:
            lat = np.asarray(ds["latitude"]) if "latitude" in ds.coords else np.asarray(ds["lat"])
            lon = np.asarray(ds["longitude"]) if "longitude" in ds.coords else np.asarray(ds["lon"])
            tname = next((c for c in ("time", "valid_time") if c in ds.coords), None)
            times = ds[tname].values if tname else None
            variables = list(ds.data_vars)
            n_values = int(sum(ds[v].size for v in variables))
    except Exception as exc:  # noqa: BLE001
        return errored(NAME, Role.INGEST, URL, LICENCE, "held NetCDF extract", UNLOCKS, exc)

    dlat = float(np.median(np.diff(lat))) if lat.size > 1 else float("nan")
    dlon = float(np.median(np.diff(lon))) if lon.size > 1 else float("nan")
    # ⚠ Degrees of longitude shrink with latitude. At 29 N a degree is 111.32*cos(29) = 97.4 km,
    # and using 111 km flat would understate the cell by 12% — in the direction that flatters the
    # product, which is the direction to be careful about.
    km_lat = abs(dlat) * 110.57
    km_lon = abs(dlon) * 111.32 * float(np.cos(np.radians(float(np.mean(lat)))))
    across = GULF_WIDTH_KM / km_lon if km_lon else float("nan")

    span = None
    if times is not None and len(times):
        import pandas as pd
        t = pd.to_datetime(times)
        span = (str(t.min().date()), str(t.max().date()))

    all_files = sorted(HELD.glob("*.nc"))
    detail: dict[str, object] = {
        "held for this basin": path.name,
        "held for other basins": f"{len(all_files) - 1} further extracts (the 12-basin comparison)",
        "variables": ", ".join(variables) or "—",
        "grid spacing (measured)": f"{dlat:.4f}° lat x {dlon:.4f}° lon "
                                   f"= {km_lat:.1f} x {km_lon:.1f} km at {float(np.mean(lat)):.1f} N",
        "cells across a 25 km gulf": f"{across:.1f}",
        "cells over the box": f"{lat.size} x {lon.size}",
        "values held": f"{n_values:,}",
    }

    return SourceRecord(
        name=NAME, role=Role.INGEST, status=Status.OK, url=URL, licence=LICENCE,
        access="copernicusmarine client (free account); held as a NetCDF extract on disk",
        unlocks=UNLOCKS,
        span=span, n_records=n_values,
        resolution=f"{abs(dlat):.4f}° = ~{km_lon:.0f} km — measured from the held file",
        detail=detail,
        caveats=[
            (f"{across:.1f} CELLS ACROSS THE GULF, and both edge cells are part land. This is "
             "boundary and context only. Presenting it as a local product is forbidden by the "
             "foundation brief §9 and the measurement above is why."),
            ("What is held is a MIXED-LAYER-DEPTH extract pulled for the multi-basin comparison, "
             "not a surface field for this gulf. There is no GLORYS stream to quality-control."),
            ("The grid spacing above is measured from the file. It is NOT read off the product "
             "description, because a catalogue page is not a measurement."),
        ],
    )


if __name__ == "__main__":
    sys.exit(run(probe, __doc__))

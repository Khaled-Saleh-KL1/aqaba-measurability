"""Dust deposition per basin from MERRA-2, the iron half of "supply from above".

Section 2.3. Dust is what lets a basin be nutrient-supplied without mixing: an iron-limited
HNLC system fertilised from the atmosphere sits on the POSITIVE side of the hypothesis, which
is the reframing the work order says "nutrients vs light" cannot express. No regime call
depends on this variable — it enters the section 5.2 regression and the iron interpretation.

PRODUCT
-------
``M2TMNXADG`` (``tavgM_2d_adg_Nx``), MERRA-2 monthly mean aerosol diagnostics extended,
0.625 deg x 0.5 deg, 1980-present. Accessed by lazy HTTPS byte-range read through
``earthaccess`` — the files are never downloaded whole, because 23 scalars do not justify the
~15 GB a bulk pull of the monthly record would cost.

⚠ **Two environment faults sit between this module and the data, and neither is a bug here.**
  1. GES DISC needs its application authorised on the Earthdata profile, or every request is
     403 while NSIDC and PO.DAAC keep working with the same credentials.
  2. macOS python.org builds ship no usable CA bundle, so the async HTTPS path dies with
     ``CERTIFICATE_VERIFY_FAILED`` while ``curl`` and ``requests`` succeed. Repaired by
     :func:`aqaba_chl.ingest.gridded.ensure_ca_bundle`, which is called on import here.

WHAT IS SUMMED, AND THE CONVERSION
----------------------------------
Dust is carried in five size bins. The work order says take dry + wet deposition and sum them::

    total = sum(DUDP001..005) + sum(DUWT001..005)          [kg m-2 s-1]

⚠ ``DUSD001..005`` (sedimentation) is a THIRD deposition pathway and is **excluded**, because
the work order names dry and wet only. Including it roughly doubles the total over dusty
basins, so the choice is load-bearing and is recorded rather than assumed.

Conversion to the units section 2.3 asks for, stated explicitly as required::

    g m-2 yr-1 = kg m-2 s-1  x  1000 g/kg  x  31_557_600 s/yr        (365.25-day Julian year)
"""

from __future__ import annotations

import logging
import os
import sys

import numpy as np
import pandas as pd
import xarray as xr

from ..ingest.gridded import ensure_ca_bundle
from . import basins as B

ensure_ca_bundle()

log = logging.getLogger(__name__)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "data", "processed", "dust_by_basin.csv")

SHORT_NAME = "M2TMNXADG"
DRY = [f"DUDP{i:03d}" for i in range(1, 6)]
WET = [f"DUWT{i:03d}" for i in range(1, 6)]

#: kg m-2 s-1 -> g m-2 yr-1
KG_M2_S_TO_G_M2_YR = 1000.0 * 365.25 * 24 * 3600

#: Climatological window. Ten whole years, inside the satellite era, cheap enough to read by
#: byte-range. Stated in the extraction notes rather than left implicit.
WINDOW = ("2010-01-01", "2019-12-31")


def open_window(start: str = WINDOW[0], end: str = WINDOW[1]) -> xr.Dataset:
    """Lazily open every monthly granule in the window, keeping only the deposition fields."""
    import earthaccess

    earthaccess.login(strategy="netrc")
    granules = earthaccess.search_data(short_name=SHORT_NAME, temporal=(start, end))
    log.info("%d granules in %s..%s", len(granules), start, end)
    files = earthaccess.open(granules)
    return xr.open_mfdataset(
        files, engine="h5netcdf", combine="by_coords",
        data_vars="minimal", coords="minimal", compat="override",
        drop_variables=None,
    )[DRY + WET]


def basin_dust(ds: xr.Dataset, basin: str) -> dict:
    """Time-mean, area-weighted dust deposition over one basin box, in g m-2 yr-1."""
    bx = B.box(basin)
    total = sum(ds[v] for v in DRY + WET)
    sub = total.sel(
        lat=slice(bx["lat_min"], bx["lat_max"]), lon=slice(bx["lon_min"], bx["lon_max"])
    )
    w = np.cos(np.deg2rad(sub.lat)).broadcast_like(sub)
    box_mean = (sub * w).sum(("lat", "lon")) / w.sum(("lat", "lon"))
    series = box_mean.compute()
    return {
        "basin": basin,
        "dust_deposition_annual": float(series.mean()) * KG_M2_S_TO_G_M2_YR,
        "dust_deposition_std": float(series.std()) * KG_M2_S_TO_G_M2_YR,
        "dust_n_months": int(series.sizes.get("time", len(series))),
        "dust_window": f"{WINDOW[0]}..{WINDOW[1]}",
        "dust_pathways": "DUDP+DUWT (sedimentation DUSD excluded)",
    }


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    ds = open_window()
    rows = []
    for i, n in enumerate(B.ALL, 1):
        rows.append(basin_dust(ds, n))
        print(f"[{i}/{len(B.ALL)}] {n}: {rows[-1]['dust_deposition_annual']:.4f} g/m2/yr",
              flush=True)
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

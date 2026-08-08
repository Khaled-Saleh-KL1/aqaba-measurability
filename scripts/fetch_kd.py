"""Pull MODIS Kd_490 over GOA_NORTH for the Secchi era — Gate A3's satellite side.

    python scripts/fetch_kd.py --years 2004 2018

Deliberately reuses ``ingest.gridded._fetch_variable`` rather than reimplementing a fetch: the
same batching, the same duplicate-granule dedupe, the same short-return guard that cost a third
of a decade the first time it was missed. One year per store so a failed year costs a year.
"""
from __future__ import annotations

import argparse
import logging
import sys
import warnings
from pathlib import Path

import xarray as xr

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aqaba_chl import config
from aqaba_chl.ingest import gridded as G

log = logging.getLogger(__name__)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--years", nargs=2, type=int, default=[2004, 2018])
    p.add_argument("--out", default=str(config.PROCESSED / "goa_kd490.zarr"))
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    warnings.filterwarnings("ignore", category=FutureWarning, module="earthaccess")
    for noisy in ("fsspec", "urllib3", "botocore", "s3fs"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    ea = G._login_earthaccess()
    box = config.GOA_NORTH
    parts = []
    for year in range(a.years[0], a.years[1] + 1):
        ds = G._fetch_variable(ea, G.KD_PRODUCTS["modis_aqua"], f"{year}-01-01",
                               f"{year}-12-31", box, "4km", workers=8)
        if ds:
            parts.append(ds)
            log.info("%d: %d days", year, len(ds.time))
    if not parts:
        print("no Kd granules")
        return 2
    out = xr.concat(parts, dim="time").sortby("time")
    out.chunk({"time": 365}).to_zarr(a.out, mode="w")
    print(f"wrote {a.out}  {dict(out.sizes)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

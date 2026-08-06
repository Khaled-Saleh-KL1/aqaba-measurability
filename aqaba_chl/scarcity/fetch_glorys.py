"""Fetch GLORYS12V1 monthly mixed-layer depth, one server-side subset per basin.

Section 2.2b and 3.2. ``mld_lever`` — the year-to-year spread of winter maximum MLD — is
where the work order says nearly all the statistical power lives, because it is the test that
uses the 23 correlation VALUES rather than 23 signs.

⚠ The full daily product is ~15.7 TB. Everything here is subset server-side by bounding box
and restricted to monthly means and the single variable ``mlotst``; a basin comes back as a
few hundred kilobytes. Never widen this to a global or daily pull.

Product ``GLOBAL_MULTIYEAR_PHY_001_030``, dataset ``cmems_mod_glo_phy_my_0.083deg_P1M-m``:
eddy-resolving 1/12 degree, 50 levels, NEMO forced by ERA5, 1993 onward.

Run it::

    python -m aqaba_chl.scarcity.fetch_glorys
"""

from __future__ import annotations

import logging
import os
import sys

import copernicusmarine as cm

from . import basins as B

log = logging.getLogger(__name__)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "data", "raw", "glorys_mld")

DATASET_ID = "cmems_mod_glo_phy_my_0.083deg_P1M-m"
VARIABLE = "mlotst"
START = "1993-01-01T00:00:00"
END = "2021-06-30T00:00:00"


def fetch(basin: str) -> str | None:
    """Subset one basin. Returns the output path, or None if it was already there."""
    bx = B.box(basin)
    fname = f"glorys_mld_{basin}.nc"
    out = os.path.join(OUT_DIR, fname)
    if os.path.exists(out) and os.path.getsize(out) > 0:
        log.info("have %s", fname)
        return None

    cm.subset(
        dataset_id=DATASET_ID,
        variables=[VARIABLE],
        minimum_longitude=bx["lon_min"],
        maximum_longitude=bx["lon_max"],
        minimum_latitude=bx["lat_min"],
        maximum_latitude=bx["lat_max"],
        start_datetime=START,
        end_datetime=END,
        output_directory=OUT_DIR,
        output_filename=fname,
        overwrite=True,
        disable_progress_bar=True,
    )
    return out


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    os.makedirs(OUT_DIR, exist_ok=True)
    names = argv or list(B.RESOLVED)
    failed = []
    for i, n in enumerate(names, 1):
        try:
            fetch(n)
            print(f"[{i}/{len(names)}] ok {n}", flush=True)
        except Exception as e:                                   # noqa: BLE001
            failed.append(n)
            print(f"[{i}/{len(names)}] FAILED {n}: {e}", flush=True)
    print(f"GLORYS DONE  ok={len(names) - len(failed)}  failed={failed}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:] or None))

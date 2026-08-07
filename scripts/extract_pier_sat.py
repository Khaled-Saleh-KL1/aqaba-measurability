"""Satellite surface temperature at the NMP pier, for every usable Landsat scene 2004-2018.

    python scripts/extract_pier_sat.py

Task 2 found 4,239 near-daily in-situ water temperatures at the pier. This extracts the
satellite side so Tasks 3 and 4 can run at n in the hundreds rather than 18.

⚠ **The pier is at the shoreline, so most of its neighbourhood is land.** Only pixels whose
``qa_pixel`` water bit is set and whose cloud/shadow bits are clear are used, and a scene is
dropped entirely if fewer than four such pixels fall inside the sampling window. The count that
survives is reported, because it — not the 4,239 — is the real sample size.
"""
from __future__ import annotations

import logging
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aqaba_chl.thermal.gate_b4b import PIER
from aqaba_chl.thermal.gate_b34 import GDAL_ENV, _sign, scenes

log = logging.getLogger(__name__)
WIN = 8
ST_SCALE, ST_OFFSET = 0.00341802, 149.0


def one(feat) -> dict | None:
    warnings.filterwarnings("ignore")
    try:
        from rasterio.warp import transform
        with rasterio.Env(**GDAL_ENV):
            with rasterio.open(_sign(feat["assets"]["lwir11"]["href"])) as ds:
                xs, ys = transform("EPSG:4326", ds.crs, [PIER["lon"]], [PIER["lat"]])
                row, col = ds.index(xs[0], ys[0])
                if row < WIN or col < WIN:
                    return None
                w = Window(col - WIN, row - WIN, 2 * WIN, 2 * WIN)
                st = ds.read(1, window=w).astype("float64")
            with rasterio.open(_sign(feat["assets"]["qa_pixel"]["href"])) as ds:
                qa = ds.read(1, window=w).astype("int64")
        good = (((qa >> 7) & 1) > 0)
        for b in (1, 2, 3, 4):
            good &= ~(((qa >> b) & 1) > 0)
        good &= st > 0
        if int(good.sum()) < 4:
            return None
        v = np.where(good, st * ST_SCALE + ST_OFFSET - 273.15, np.nan)
        p = feat["properties"]
        return {"date": pd.to_datetime(p["datetime"]).tz_localize(None).normalize(),
                "sat_C": float(np.nanmedian(v)), "n_px": int(good.sum()),
                "platform": p.get("platform")}
    except Exception:  # noqa: BLE001
        return None


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    sc = scenes("2004-01-01", "2018-12-31",
                aoi=(PIER["lon"] - 0.02, PIER["lat"] - 0.02,
                     PIER["lon"] + 0.02, PIER["lat"] + 0.02))
    log.info("%d scenes over the pier", len(sc))
    rows = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for i, got in enumerate(pool.map(one, list(sc["feat"])), 1):
            if got:
                rows.append(got)
            if i % 50 == 0:
                log.info("  %d/%d, %d usable", i, len(sc), len(rows))
    d = pd.DataFrame(rows)
    if d.empty:
        print("no usable pier pixels")
        return 2
    d.to_csv("data/processed/pier_sat_series.csv", index=False)
    print(f"wrote data/processed/pier_sat_series.csv ({len(d)} scenes with a clean water pixel)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

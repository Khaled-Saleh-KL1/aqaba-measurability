"""Per-pixel thermal noise, measured on open water — and the correct kill condition.

    python -m aqaba_chl.thermal.pixel_noise

Registered in ``docs/preregistrations/thermal-pixel-noise-preregistration.md`` (commit bcd5c32) **before** any
patch variance was computed. Every parameter below is copied from §2 of that file and must not be
tuned after seeing a result.

WHY THIS EXISTS
---------------
Gate B4 compared a within-scene **spatial sd** (1.283 K) against a satellite-vs-in-situ
**validation RMSE** (1.386 K) and concluded typical reef-scale structure cannot be mapped.
**Those are different quantities.** The validation RMSE contains terms that are common-mode
across a single scene and therefore cancel pixel-to-pixel within it::

    atmospheric-correction residual   one profile per scene
    skin/bulk offset                  same water mass, same conditions
    overpass-vs-cast time mismatch    one overpass
    geolocation error at the station  a fixed registration offset

Only **per-pixel radiometric noise** varies across a few kilometres inside one acquisition, and
that is what governs whether spatial structure is resolvable.

⚠⚠ **The measured patch variance is an UPPER BOUND on pixel noise, not an estimate of it.** Open
water is not perfectly uniform; real sub-kilometre structure — internal waves, slicks, mixing
fronts — sits inside the measurement and cannot be separated without an independent reference.
The measurement can therefore only *overstate* noise. That makes a "can map" verdict derived from
it safe, and a "cannot map" verdict derived from it unsafe unless this caveat travels with it.
"""

from __future__ import annotations

import argparse
import logging
import sys
import warnings

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

# --- registered patch definition, docs/preregistrations/thermal-pixel-noise-preregistration.md §2 ---
PATCH_LAT = (29.42, 29.50)
PATCH_LON = (34.93, 35.00)
MIN_DIST_FROM_LAND_M = 1000.0
MIN_PATCH_PX = 200
AGG_M = 100.0            # the TIRS instrument scale, never the delivered 30 m grid
PLATFORMS = ("landsat-8", "landsat-9")

ST_SCALE, ST_OFFSET = 0.00341802, 149.0
QA_BITS_BAD = (1, 2, 3, 4)
QA_BIT_WATER = 7


def patch_sd(feat: dict) -> dict | None:
    """Spatial sd of surface temperature inside the registered patch, for one scene."""
    import rasterio
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds
    from scipy import ndimage

    from .gate_b34 import GDAL_ENV, _sign

    warnings.filterwarnings("ignore")
    aoi = (PATCH_LON[0], PATCH_LAT[0], PATCH_LON[1], PATCH_LAT[1])
    try:
        with rasterio.Env(**GDAL_ENV):
            with rasterio.open(_sign(feat["assets"]["lwir11"]["href"])) as ds:
                win = from_bounds(*transform_bounds("EPSG:4326", ds.crs, *aoi),
                                  transform=ds.transform)
                st = ds.read(1, window=win).astype("float64")
                res = abs(ds.transform.a)
            with rasterio.open(_sign(feat["assets"]["qa_pixel"]["href"])) as ds:
                qa = ds.read(1, window=from_bounds(*transform_bounds("EPSG:4326", ds.crs, *aoi),
                                                   transform=ds.transform)).astype("int64")
        if st.shape != qa.shape or st.size == 0:
            return None

        water = ((qa >> QA_BIT_WATER) & 1) > 0
        bad = np.zeros(qa.shape, bool)
        for b in QA_BITS_BAD:
            bad |= ((qa >> b) & 1) > 0
        # distance from anything that is not clean water, so cloud edges are excluded too
        dist = ndimage.distance_transform_edt(water & ~bad) * res
        good = water & ~bad & (dist >= MIN_DIST_FROM_LAND_M) & (st > 0)

        # aggregate to the instrument scale before taking statistics
        blk = max(round(AGG_M / res), 1)
        h, w = good.shape
        nh, nw = h // blk, w // blk
        if nh == 0 or nw == 0:
            return None
        v = np.where(good, st * ST_SCALE + ST_OFFSET - 273.15, np.nan)
        v = v[: nh * blk, : nw * blk].reshape(nh, blk, nw, blk)
        frac = np.isfinite(v).mean(axis=(1, 3))
        cell = np.nanmean(np.where(np.isfinite(v), v, np.nan), axis=(1, 3))
        cell = np.where(frac > 0.99, cell, np.nan)      # only fully-clean 100 m cells

        n = int(np.isfinite(cell).sum())
        if n < MIN_PATCH_PX:
            return None
        p = feat["properties"]
        return {"id": feat["id"], "date": pd.to_datetime(p["datetime"]).tz_localize(None),
                "platform": p.get("platform"), "sun_elevation": p.get("view:sun_elevation"),
                "n_cells": n, "mean_C": float(np.nanmean(cell)),
                "sd_K": float(np.nanstd(cell)),
                "iqr_K": float(np.nanpercentile(cell, 75) - np.nanpercentile(cell, 25)),
                "p5_p95_K": float(np.nanpercentile(cell, 95) - np.nanpercentile(cell, 5))}
    except Exception as exc:  # noqa: BLE001
        log.debug("%s failed: %s", feat.get("id"), exc)
        return None


def main(argv: list[str] | None = None) -> int:
    from concurrent.futures import ThreadPoolExecutor

    from .gate_b34 import scenes

    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--start", default="2013-04-01")
    p.add_argument("--end", default="2026-08-01")
    p.add_argument("--out", default="data/processed/thermal_pixel_noise.csv")
    p.add_argument("--workers", type=int, default=8)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 160, "display.float_format", lambda v: f"{v:.3f}")

    aoi = (PATCH_LON[0], PATCH_LAT[0], PATCH_LON[1], PATCH_LAT[1])
    sc = scenes(args.start, args.end, aoi=aoi)
    sc = sc[sc["platform"].isin(PLATFORMS)]
    log.info("%d L8/L9 scenes over the registered patch", len(sc))

    rows = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i, got in enumerate(pool.map(patch_sd, list(sc["feat"])), 1):
            if got:
                rows.append(got)
            if i % 25 == 0:
                log.info("  %d/%d scenes, %d usable", i, len(sc), len(rows))

    d = pd.DataFrame(rows)
    if d.empty:
        print("no scenes met the registered patch criteria")
        return 2
    d.to_csv(args.out, index=False)

    print("\n" + "=" * 78)
    print("PER-PIXEL THERMAL NOISE — measured on the registered open-water patch")
    print("=" * 78)
    print(f"{len(d)} scenes, {d['date'].min().date()} .. {d['date'].max().date()}, "
          f"median {int(d['n_cells'].median())} clean 100 m cells per scene")
    print("\n--- distribution of the per-scene spatial sd (K) ---")
    print(d["sd_K"].describe(percentiles=[0.25, 0.5, 0.75]).to_string())
    print(f"\n  MEDIAN per-pixel noise (upper bound): {d['sd_K'].median():.3f} K")
    print(f"  IQR: {d['sd_K'].quantile(0.25):.3f} - {d['sd_K'].quantile(0.75):.3f} K")

    print("\n--- does the noise floor vary? ---")
    d["month"] = d["date"].dt.month
    d["season"] = np.where(d["month"].isin([6, 7, 8]), "JJA",
                           np.where(d["month"].isin([12, 1, 2]), "DJF", "other"))
    print(d.groupby("season")["sd_K"].agg(["size", "median"]).to_string())
    print()
    print(d.groupby("platform")["sd_K"].agg(["size", "median"]).to_string())
    se = pd.to_numeric(d["sun_elevation"], errors="coerce")
    if se.notna().sum() > 10:
        from scipy import stats as st
        r, pv = st.spearmanr(se[se.notna()], d.loc[se.notna(), "sd_K"])
        print(f"\n  sd vs sun elevation: Spearman {r:+.3f} (p={pv:.4f})")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""The 42-year thermal series — extending the record from 13 processed years to the whole archive.

    python -m aqaba_chl.thermal.archive --start 1984-01-01 --end 2013-04-08

REGISTERED BEFORE IT WAS RUN — 2026-08-08
------------------------------------------
This is the ingest Variable G is actually blocked on. ``NUMBERS.md`` reports a 42-year Landsat
thermal archive and that row is honest — it is Gate B2's count of *scenes in the catalogue*. What
existed as temperatures on disk was ``thermal_pixel_noise.csv``: **2013-04-08 to 2026-07-24,
Landsat 8 and 9 only**. This module processes the other 29 years.

⚠ **This is a NEW module rather than a widening of** :mod:`aqaba_chl.thermal.pixel_noise`.
That module is pre-registered in ``docs/preregistrations/thermal-pixel-noise-preregistration.md`` with
``AGG_M = 100`` and ``PLATFORMS = (landsat-8, landsat-9)``, and its published per-pixel noise
figure rests on both. Editing it to admit TM and ETM+ would silently change a registered
measurement. It is left untouched and its numbers stand.

THE AGGREGATION PROBLEM, AND THE REGISTERED ANSWER
---------------------------------------------------
Collection 2 delivers every sensor's surface temperature on a **30 m grid**, and none of them
resolves 30 m. The STAC asset metadata carries the true footprint and the two disagree:

```text
  sensor        asset      instrument gsd     delivered grid
  TM   (L4/L5)  lwir            120 m              30 m
  ETM+ (L7)     lwir             60 m              30 m
  TIRS (L8/L9)  lwir11          100 m              30 m
```

So a single aggregation scale cannot be right for all three. **100 m is finer than TM's own
footprint**, which would manufacture correlated cells, inflate the cell count and *understate* the
spatial sd — exactly the ``grid_vs_instrument`` failure this project already met at 12.8x.

**Registered, before any pre-2013 scene was read:** every scene is aggregated **twice** and both
are written.

1. ``*_native`` — at the scene's own instrument gsd, read from the asset metadata per scene, never
   assumed. This is the honest scale for a **noise** statistic, and it is NOT comparable between
   sensors.
2. ``*_common`` — at **120 m**, the coarsest instrument in the archive, for every scene. This is
   the only scale at which a TM cell and a TIRS cell mean the same thing, and it is therefore the
   one the **cross-sensor calibration** must use.

⚠ **Do not mix them.** A cross-sensor offset computed on ``mean_C_native`` would confound sensor
bias with aggregation scale. :mod:`aqaba_chl.qc.cross_sensor` reads the ``_common`` columns.

⚠ **A patch mean is far less sensitive to aggregation than a patch sd**, so the two mean columns
will nearly agree and the two sd columns will not. That is expected, not a bug — and if the means
ever diverge materially, something is wrong with the masking rather than with the scale.

WHAT IS DELIBERATELY UNCHANGED FROM THE REGISTERED PATCH
---------------------------------------------------------
The open-water patch, the 1 km land-distance buffer, the QA bits, the 0.99 clean-fraction rule and
the 200-cell minimum are copied verbatim from
``docs/preregistrations/thermal-pixel-noise-preregistration.md`` §2 via :mod:`aqaba_chl.thermal.pixel_noise`. Only
the sensor set, the asset name and the aggregation scale change, and all three are forced by the
instruments rather than chosen.

⚠ **The scene-level ``eo:cloud_cover < 20`` prefilter is inherited** from
:func:`aqaba_chl.thermal.gate_b34.scenes` and kept for comparability with the 2013-2026 series. It
costs usable days — per-pixel QA would catch the rest — and relaxing it is a separate, registered
change, not a tuning knob.

⚠⚠ **ETM+ SLC-off, AND THE CRITERION IT BREAKS — measured 2026-08-08.** Landsat 7 lost its
scan-line corrector on 2003-05-31 and scenes after that carry wedge-shaped nodata gaps. The
registered 1 km land-distance buffer is implemented as *distance from any pixel that is not clean
water*, and a nodata wedge is not clean water — **so the wedges act like shoreline**. Measured on
``LE07_L2SP_174040_20121216``:

```text
  distance from any non-clean-water pixel   max  771 m   ->     0 usable pixels
  distance from LAND only                   max 4294 m   -> 26,445 usable pixels (1,406 cells)
```

**The buffer excludes the entire image.** That is why post-2003 Landsat 7 is absent from the
series, why 2012 has no usable scene at all, and therefore why TM (ending 2011-10) and TIRS
(starting 2013-03) never overlap and **the 42-year record cannot be joined end to end**.

:data:`DistanceFrom` makes the choice explicit. ``NON_WATER`` is the registered behaviour and the
default; ``LAND`` treats nodata as *missing data* rather than as shoreline, which is what the
buffer was for — land contaminates a thermal footprint, a data gap does not.

⚠ **This is a criterion change, not a bug fix, and it is NOT a no-op.** Measured: identical on
every scene with zero nodata, but scenes whose footprint only partly covers the patch (path 174
row 039) also carry edge nodata, and there the two rules differ — 3,558 vs 7,514 good pixels on
``LT05_L2SP_174039_19950820``. So it changes figures in the existing 2013-2026 series too.
**Both are therefore produced and reported; neither is silently adopted.** The published
``pixel_noise`` figures stand as computed under ``NON_WATER``.

⚠ The output carries ``slc_off`` either way, so any L7 statistic can be split on it.
"""

from __future__ import annotations

import argparse
import logging
import sys
import warnings
from enum import StrEnum

import numpy as np
import pandas as pd

from .. import config
from .pixel_noise import (
    MIN_DIST_FROM_LAND_M,
    MIN_PATCH_PX,
    PATCH_LAT,
    PATCH_LON,
    QA_BIT_WATER,
    QA_BITS_BAD,
    ST_OFFSET,
    ST_SCALE,
)

log = logging.getLogger(__name__)

OUT = config.PROCESSED / "thermal_archive_series.csv"

#: The coarsest instrument in the archive. Every scene is additionally aggregated to this so that
#: a TM cell and a TIRS cell are the same object. See the registration above.
COMMON_AGG_M = 120.0

#: Fallback instrument footprint if the STAC asset omits ``gsd``. ⚠ Only a fallback — the per-scene
#: metadata is authoritative, and a scene that needs this is counted and reported.
GSD_FALLBACK = {"tm": 120.0, "etm+": 60.0, "tirs": 100.0, "oli": 100.0}

#: The date Landsat 7's scan-line corrector failed. Everything after carries wedge gaps.
SLC_OFF_DATE = pd.Timestamp("2003-05-31")


class DistanceFrom(StrEnum):
    """What the 1 km buffer measures distance FROM. See the module docstring."""

    #: The registered behaviour: distance from any pixel that is not clean water. Degenerate on
    #: any scene carrying nodata, because a data gap is treated as shoreline.
    NON_WATER = "nonwater"
    #: Distance from LAND only. Nodata is missing data, excluded from the sample but not treated
    #: as a contaminating edge.
    LAND = "land"


def _st_asset(feat: dict) -> str:
    """``lwir11`` on TIRS, ``lwir`` on TM and ETM+. Measured, not assumed — see the module docs."""
    for key in ("lwir11", "lwir"):
        if key in feat["assets"]:
            return key
    raise KeyError("no thermal asset on this scene")


def instrument_gsd(feat: dict) -> tuple[float, bool]:
    """``(metres, from_metadata)`` — the instrument's true footprint for this scene.

    ⚠ ``properties.gsd`` is **30 m for every sensor** because it describes the delivered grid. The
    asset-level ``gsd`` is the instrument's. Reading the wrong one is the whole trap.
    """
    a = feat["assets"][_st_asset(feat)]
    g = a.get("gsd")
    if g:
        return float(g), True
    instr = (feat["properties"].get("instruments") or ["tirs"])[-1]
    return GSD_FALLBACK.get(instr, 100.0), False


def _aggregate(v: np.ndarray, res_m: float, agg_m: float) -> np.ndarray:
    """Block-mean to ``agg_m``, keeping only blocks that are >99% clean. NaN elsewhere."""
    blk = max(round(agg_m / res_m), 1)
    h, w = v.shape
    nh, nw = h // blk, w // blk
    if nh == 0 or nw == 0:
        return np.empty((0, 0))
    b = v[: nh * blk, : nw * blk].reshape(nh, blk, nw, blk)
    frac = np.isfinite(b).mean(axis=(1, 3))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")     # all-NaN blocks are expected over land
        cell = np.nanmean(b, axis=(1, 3))
    return np.where(frac > 0.99, cell, np.nan)


def _stats(cell: np.ndarray, suffix: str) -> dict:
    ok = np.isfinite(cell)
    if not ok.any():
        return {}
    v = cell[ok]
    return {f"n_cells_{suffix}": int(v.size), f"mean_C_{suffix}": float(v.mean()),
            f"sd_K_{suffix}": float(v.std()),
            f"iqr_K_{suffix}": float(np.percentile(v, 75) - np.percentile(v, 25))}


#: Attempts per scene before giving up. The Planetary Computer signs every asset read, and that
#: endpoint throttles under concurrency — a failure there says nothing about the scene.
MAX_ATTEMPTS = 3

#: Concurrency. ⚠ Measured: 12 workers throttled the signing endpoint hard enough to lose most of
#: the archive. 6 with retries completes. Raising this is not free.
DEFAULT_WORKERS = 6


def scene_stats(feat: dict,
                distance_from: DistanceFrom = DistanceFrom.NON_WATER) -> dict | None:
    """One scene → both aggregations, with retries.

    Three outcomes, and keeping them apart is the whole point:

    - a dict of statistics — the scene was read and met the criteria;
    - ``None`` — the scene was read and **genuinely failed** the registered patch criteria;
    - a dict carrying ``_failed`` — the **read broke** after every retry, which says nothing at
      all about the scene and must never be counted as a rejection.
    """
    import time

    aoi = (PATCH_LON[0], PATCH_LAT[0], PATCH_LON[1], PATCH_LAT[1])
    last: Exception | None = None
    for attempt in range(MAX_ATTEMPTS):
        try:
            return _read_scene(feat, aoi, distance_from)
        except Exception as exc:  # noqa: BLE001 — one scene must not stop the run
            last = exc
            if attempt < MAX_ATTEMPTS - 1:
                time.sleep(1.5 * (attempt + 1))
    # ⚠⚠ NEVER swallow this. The first version of this module logged at DEBUG and returned None,
    # and transient throttling of the Planetary Computer signing endpoint then deleted ~1,700
    # scenes without a word — producing a plausible 542-scene "42-year record" with a ten-year
    # hole that was very nearly reported as a property of the ARCHIVE. It is a property of the
    # error handling. Failures are counted, attributed and printed by main().
    return {"_failed": True, "id": feat.get("id"),
            "reason": type(last).__name__, "detail": str(last)[:140]}


def _read_scene(feat: dict, aoi: tuple,
                distance_from: DistanceFrom = DistanceFrom.NON_WATER) -> dict | None:
    """The read itself. Raises on transport failure so :func:`scene_stats` can retry it."""
    import numpy as np
    import rasterio
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds
    from scipy import ndimage

    from .gate_b34 import GDAL_ENV, _sign

    warnings.filterwarnings("ignore")
    gsd, from_meta = instrument_gsd(feat)
    with rasterio.Env(**GDAL_ENV):
        with rasterio.open(_sign(feat["assets"][_st_asset(feat)]["href"])) as ds:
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
    gap = st == 0                       # nodata: SLC-off wedges and scene-edge clipping
    if distance_from is DistanceFrom.LAND:
        land = ~water & ~gap
        dist = (ndimage.distance_transform_edt(~land) * res if land.any()
                else np.full(st.shape, np.inf))
        good = water & ~bad & ~gap & (dist >= MIN_DIST_FROM_LAND_M) & (st > 0)
    else:
        dist = ndimage.distance_transform_edt(water & ~bad) * res
        good = water & ~bad & (dist >= MIN_DIST_FROM_LAND_M) & (st > 0)
    v = np.where(good, st * ST_SCALE + ST_OFFSET - 273.15, np.nan)

    native = _stats(_aggregate(v, res, gsd), "native")
    common = _stats(_aggregate(v, res, COMMON_AGG_M), "common")
    if not common or common["n_cells_common"] < _min_cells(COMMON_AGG_M):
        return None

    p = feat["properties"]
    date = pd.to_datetime(p["datetime"]).tz_localize(None)
    instr = (p.get("instruments") or ["?"])[-1]
    return {"id": feat["id"], "date": date, "platform": p.get("platform"),
            "instrument": instr, "gsd_m": gsd, "gsd_from_metadata": from_meta,
            "cloud_cover": p.get("eo:cloud_cover"),
            "slc_off": bool(instr == "etm+" and date > SLC_OFF_DATE),
            "distance_from": str(distance_from),
            **native, **common}


def _min_cells(agg_m: float) -> int:
    """The registered 200-cell floor was set at 100 m. Scale it by area so the *patch fraction*
    it represents is preserved rather than the raw count — a 120 m grid over the same water has
    fewer cells for purely geometric reasons and would otherwise fail a threshold it should pass.
    """
    return max(round(MIN_PATCH_PX * (100.0 / agg_m) ** 2), 25)


def main(argv: list[str] | None = None) -> int:
    from concurrent.futures import ThreadPoolExecutor

    from .gate_b34 import scenes

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--start", default="1984-01-01")
    ap.add_argument("--end", default="2026-08-01")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    ap.add_argument("--distance-from", choices=[d.value for d in DistanceFrom],
                    default=DistanceFrom.NON_WATER.value,
                    help="what the 1 km buffer measures FROM. 'nonwater' is the registered "
                         "behaviour; 'land' treats nodata as missing rather than as shoreline")
    ap.add_argument("--append", action="store_true",
                    help="merge into an existing --out instead of replacing it")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")

    aoi = (PATCH_LON[0], PATCH_LAT[0], PATCH_LON[1], PATCH_LAT[1])
    sc = scenes(args.start, args.end, aoi=aoi)
    log.info("%d scenes over the registered patch, %s to %s | buffer measured from %s",
             len(sc), args.start, args.end, args.distance_from)
    if sc.empty:
        return 2
    log.info("by platform: %s", sc.platform.value_counts().to_dict())

    import collections

    rows, rejected, failed = [], 0, collections.Counter()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        from functools import partial
        fn = partial(scene_stats, distance_from=DistanceFrom(args.distance_from))
        for i, got in enumerate(pool.map(fn, list(sc["feat"])), 1):
            if got is None:
                rejected += 1                    # read fine, failed the patch criteria
            elif got.get("_failed"):
                failed[got["reason"]] += 1       # never read — NOT a rejection
            else:
                rows.append(got)
            if i % 100 == 0:
                log.info("  %d/%d  usable %d  rejected %d  READ-FAILED %d",
                         i, len(sc), len(rows), rejected, sum(failed.values()))

    n_failed = sum(failed.values())
    log.info("done: %d usable, %d rejected on criteria, %d read failures %s",
             len(rows), rejected, n_failed, dict(failed) if failed else "")

    d = pd.DataFrame(rows)
    if d.empty:
        log.error("no scene met the registered patch criteria")
        return 2

    from pathlib import Path
    out = Path(args.out)
    if args.append and out.exists():
        prev = pd.read_csv(out, parse_dates=["date"])
        d = (pd.concat([prev, d], ignore_index=True)
             .drop_duplicates(subset="id", keep="last").sort_values("date"))
    d = d.sort_values("date")
    d.to_csv(out, index=False)

    print("\n" + "=" * 78)
    print("THERMAL ARCHIVE SERIES — the 42-year record, two aggregations per scene")
    print("=" * 78)
    print(f"  wrote {out}   n = {len(d)}")
    print(f"  span  {d.date.min().date()} → {d.date.max().date()}")
    print(f"  of {len(sc)} scenes: {len(d)} usable, {rejected} rejected on the registered "
          f"criteria, {n_failed} READ FAILURES")
    if n_failed:
        print(f"  ⚠⚠ {n_failed} scenes were never read: {dict(failed)}")
        print("     These are NOT rejections. Re-run with --append to recover them; a gap in the")
        print("     series caused by read failures is not a property of the archive.")
    print()
    g = d.groupby("instrument").agg(n=("mean_C_common", "size"), first=("date", "min"),
                                    last=("date", "max"), gsd=("gsd_m", "median"),
                                    cells=("n_cells_common", "median"),
                                    sd_native=("sd_K_native", "mean"),
                                    sd_common=("sd_K_common", "mean"))
    print(g.to_string())
    if not d.gsd_from_metadata.all():
        n = int((~d.gsd_from_metadata).sum())
        print(f"\n  ⚠ {n} scenes fell back to the hard-coded instrument gsd")
    if d.slc_off.any():
        print(f"  ⚠ {int(d.slc_off.sum())} Landsat-7 scenes are post-SLC-failure (wedge gaps)")
    print("\n  ⚠ cross-sensor work uses the *_common (120 m) columns. The *_native columns are")
    print("    each sensor's own footprint and are NOT comparable between sensors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

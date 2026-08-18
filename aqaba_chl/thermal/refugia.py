"""Variable H — thermal refugia inside the gazetted Reserve. Three gates, and a named confound.

    python -m aqaba_chl.thermal.refugia --census        # H1 only: is there anything to map?
    python -m aqaba_chl.thermal.refugia --write         # the whole run, and the per-cell map

REGISTERED BEFORE ANY SCENE WAS READ — ``docs/preregistrations/thermal-refugia-preregistration.md``, 2026-08-09.
Every parameter below is copied from that file and must not be tuned after seeing a result.

THE SHAPE OF THE PROBLEM, IN ONE BLOCK
---------------------------------------
```text
  gazetted marine area   2.713 km²      a band 350 m wide and ~7 km long
  TIRS footprint          100 m         so THREE cells across the band, at best
  aggregation used        120 m         never finer than the instrument (see the registration)
  the land is 350 m away  everywhere    and a desert shore in summer is far hotter than the sea
```

⚠⚠ **THE CONFOUND IS NAMED IN ADVANCE AND IT IS LAND ADJACENCY.** A 100 m thermal footprint a
hundred metres from a hot shore contains land radiance in its point-spread function. The
shore-side cells will read warm and the seaward cells cool *for a reason that is not the water*.
This is a spatial gradient in **measurement quality**, and the standing rule says to test whether
a spatially clustered result coincides with where quality is lowest before believing it. So
:func:`land_confound` runs on every result and a pattern monotone in distance-from-land is
reported as **CONFOUNDED**, whatever its amplitude and whatever its stability.

⚠ **The registered 1 km land buffer cannot be used here and its absence is the whole difficulty.**
:mod:`aqaba_chl.thermal.pixel_noise` requires 1,000 m from land; the Reserve is 350 m wide, so
that rule deletes it entirely. The H1 census therefore reports cell counts at several distances
rather than picking one, because picking one after seeing the map is the search this project
prices into a permutation test.

⚠ **A uniform cross-sensor offset cancels here, and Variable G's blocker does not apply.** Every
value is an anomaly from *its own scene's* Reserve mean, so the measured +0.276 K L8/L9 step —
constant across a 7 km scene — subtracts out exactly. A *spatially varying* offset would not, and
nothing in this module can rule one out.
"""

from __future__ import annotations

import argparse
import logging
import sys
import warnings

import numpy as np
import pandas as pd

from .. import config
from ..benthic import reserve
from .pixel_noise import QA_BIT_WATER, QA_BITS_BAD, ST_OFFSET, ST_SCALE

log = logging.getLogger(__name__)

OUT_CELLS = config.PROCESSED / "thermal_refugia_cells.csv"
OUT_SCENES = config.PROCESSED / "thermal_refugia_scenes.csv"

# --- registered parameters, docs/preregistrations/thermal-refugia-preregistration.md §2 and §4 ---
AGG_M = 120.0                       # never finer than the 100 m TIRS footprint
GRID_M = 30.0                       # the delivered Collection 2 grid
PLATFORMS = ("landsat-8", "landsat-9")
START, END = "2013-04-08", "2026-08-01"
WATER_FRACTION = 0.50               # a cell is water if it is water in >= half the usable scenes
MIN_CELLS_PER_SCENE = 20
MIN_SCENES_PER_CELL = 30
MIN_MAPPED_CELLS = 20               # below this, H fails at Gate 1
N_BOOT, SEED = 10_000, 20260809
PIXEL_NOISE_K = 0.112
DISTANCE_STEPS_M = (0.0, 60.0, 120.0, 240.0)
STABILITY_R = 0.5

#: Padding on the Reserve bbox, degrees. Enough that the distance transform has land to measure
#: from on both sides; the band itself is clipped to the gazetted polygon regardless.
PAD_DEG = 0.02

DEFAULT_WORKERS = 6
MAX_ATTEMPTS = 3


# =======================================================================================
# The destination grid — fixed once, so every scene stacks
# =======================================================================================

def target_grid():
    """A fixed UTM 36N grid over the padded Reserve bbox. Returns ``(transform, w, h, x, y)``.

    ⚠ **Every scene is reprojected onto THIS grid rather than read in its own.** Path 174/039 and
    174/040 cover the Reserve with different extents, and reading each in its own window returns
    arrays that look alignable and are offset by a fraction of a pixel. A per-cell mean over
    misaligned stacks is a blur, not a map — and it would look entirely plausible.
    """
    from rasterio.transform import from_origin
    from rasterio.warp import transform_bounds

    lon0, lat0, lon1, lat1 = reserve.bbox_wgs84(pad_deg=PAD_DEG)
    x0, y0, x1, y1 = transform_bounds("EPSG:4326", f"EPSG:{reserve.EPSG}", lon0, lat0, lon1, lat1)
    # Snap to the 30 m grid so the 120 m blocks are the same cells on every run.
    x0, y0 = np.floor(x0 / GRID_M) * GRID_M, np.floor(y0 / GRID_M) * GRID_M
    x1, y1 = np.ceil(x1 / GRID_M) * GRID_M, np.ceil(y1 / GRID_M) * GRID_M
    w, h = int((x1 - x0) / GRID_M), int((y1 - y0) / GRID_M)
    tr = from_origin(x0, y1, GRID_M, GRID_M)
    x = x0 + GRID_M * (np.arange(w) + 0.5)
    y = y1 - GRID_M * (np.arange(h) + 0.5)
    return tr, w, h, x, y


def scenes():
    """Landsat 8/9 scenes intersecting the Reserve, cloud-prefiltered as the archive is."""
    from .gate_b34 import scenes as stac_scenes

    lon0, lat0, lon1, lat1 = reserve.bbox_wgs84(pad_deg=PAD_DEG)
    d = stac_scenes(START, END, aoi=(lon0, lat0, lon1, lat1))
    return d[d.platform.isin(PLATFORMS)].reset_index(drop=True)


def _read_onto_grid(feat: dict, grid) -> tuple[np.ndarray, np.ndarray] | None:
    """One scene's surface temperature and QA, resampled onto the fixed grid. ``None`` on miss."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.warp import reproject

    from .gate_b34 import GDAL_ENV, _sign

    tr, w, h, _x, _y = grid
    dst_crs = f"EPSG:{reserve.EPSG}"
    warnings.filterwarnings("ignore")

    out = {}
    with rasterio.Env(**GDAL_ENV):
        for key, dtype, fill, resamp in (("lwir11", "float64", np.nan, Resampling.bilinear),
                                         ("qa_pixel", "int64", 1, Resampling.nearest)):
            if key not in feat["assets"]:
                return None
            with rasterio.open(_sign(feat["assets"][key]["href"])) as ds:
                dst = np.full((h, w), fill, dtype=dtype)
                reproject(source=rasterio.band(ds, 1), destination=dst,
                          src_transform=ds.transform, src_crs=ds.crs,
                          dst_transform=tr, dst_crs=dst_crs, resampling=resamp,
                          src_nodata=0, dst_nodata=fill)
                out[key] = dst
    return out["lwir11"], out["qa_pixel"]


def _clean_celsius(st: np.ndarray, qa: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """``(celsius_or_nan, is_water)`` under the registered QA rules. Nodata is NaN, not zero."""
    water = ((qa.astype("int64") >> QA_BIT_WATER) & 1) > 0
    bad = np.zeros(qa.shape, bool)
    for b in QA_BITS_BAD:
        bad |= ((qa.astype("int64") >> b) & 1) > 0
    ok = np.isfinite(st) & (st > 0) & ~bad
    return np.where(ok, st * ST_SCALE + ST_OFFSET - 273.15, np.nan), water & ok


def _block(a: np.ndarray, how: str = "mean") -> np.ndarray:
    """Aggregate the 30 m grid to :data:`AGG_M`, keeping blocks that are >99% finite."""
    blk = round(AGG_M / GRID_M)
    h, w = a.shape
    nh, nw = h // blk, w // blk
    b = a[: nh * blk, : nw * blk].reshape(nh, blk, nw, blk)
    if how == "any":
        return b.any(axis=(1, 3))
    if how == "frac":
        return b.mean(axis=(1, 3))
    frac = np.isfinite(b).mean(axis=(1, 3))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        cell = np.nanmean(b, axis=(1, 3))
    return np.where(frac > 0.99, cell, np.nan)


# =======================================================================================
# The run
# =======================================================================================

def ingest(limit: int | None = None, workers: int = DEFAULT_WORKERS):
    """Read every scene onto the fixed grid. Returns ``(stack, water_freq, meta, grid)``.

    ``stack`` is ``(n_scenes, ny, nx)`` of 120 m cell temperatures in Celsius, NaN where unusable.

    ⚠ Three outcomes per scene and they are kept apart, as everywhere else in this project: a
    usable array, a rejection on the registered criteria, or a **read failure**, which says
    nothing about the scene and is counted separately. Silent read-failure handling produced a
    believable false finding in this project twice.
    """
    import collections
    import time
    from concurrent.futures import ThreadPoolExecutor

    grid = target_grid()
    sc = scenes()
    if limit:
        sc = sc.iloc[:limit]
    log.info("%d Landsat 8/9 scenes over the Reserve, %s to %s", len(sc), START, END)

    def one(feat):
        for attempt in range(MAX_ATTEMPTS):
            try:
                got = _read_onto_grid(feat, grid)
                if got is None:
                    return ("rejected", None, None)
                st, qa = got
                c, water = _clean_celsius(st, qa)
                return ("ok", _block(np.where(water, c, np.nan)), _block(water.astype(float),
                                                                        how="frac"))
            except Exception as exc:  # noqa: BLE001
                if attempt == MAX_ATTEMPTS - 1:
                    return (f"read-failed:{type(exc).__name__}", None, None)
                time.sleep(1.5 * (attempt + 1))
        return ("read-failed:unknown", None, None)

    arrays, wfrac, meta, outcome = [], [], [], collections.Counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, ((status, cell, wf), row) in enumerate(
                zip(pool.map(one, list(sc["feat"])), sc.itertuples(), strict=True), 1):
            outcome[status.split(":")[0]] += 1
            if status == "ok":
                arrays.append(cell)
                wfrac.append(wf)
                meta.append({"id": row.id, "date": row.date, "platform": row.platform})
            if i % 50 == 0:
                log.info("  %d/%d  usable %d  %s", i, len(sc), len(arrays), dict(outcome))

    if not arrays:
        raise RuntimeError(f"no usable scene: {dict(outcome)}")
    return (np.stack(arrays), np.nanmean(np.stack(wfrac), axis=0),
            pd.DataFrame(meta), grid, dict(outcome), len(sc))


def band_mask(water_freq: np.ndarray, grid) -> dict:
    """The gazetted marine band on the 120 m grid, plus distance from the Jordanian shore.

    Reuses :func:`aqaba_chl.benthic.reserve.marine_band`, which already handles the two traps this
    region has produced — measuring distance to the **eastern land only**, and from the **largest
    connected water body only** so the Tala Bay marina cannot act as a shoreline.
    """
    _tr, _w, _h, x, y = grid
    blk = round(AGG_M / GRID_M)
    xc = x[: (len(x) // blk) * blk].reshape(-1, blk).mean(axis=1)
    yc = y[: (len(y) // blk) * blk].reshape(-1, blk).mean(axis=1)
    water = np.nan_to_num(water_freq) >= WATER_FRACTION
    m = reserve.marine_band(xc, yc, water, AGG_M)
    return {"band": m["band"], "dist_m": m["dist_m"], "gulf": m["gulf"],
            "x": xc, "y": yc, "n_water_bodies": m["n_water_bodies"]}


def census(stack: np.ndarray, bm: dict) -> dict:
    """GATE H1 — is there anything to map? Cell counts by distance from the Jordanian shore."""
    n_obs = np.isfinite(stack).sum(axis=0)
    rows = {}
    for d in DISTANCE_STEPS_M:
        sel = bm["band"] & (bm["dist_m"] >= d)
        mapped = sel & (n_obs >= MIN_SCENES_PER_CELL)
        rows[f"≥ {d:.0f} m from land"] = {
            "cells in band": int(sel.sum()),
            f"with ≥{MIN_SCENES_PER_CELL} scenes": int(mapped.sum()),
            "area km²": round(float(sel.sum()) * (AGG_M / 1000) ** 2, 3),
        }
    return {"by_distance": rows,
            "cells_in_band": int(bm["band"].sum()),
            "mapped": int((bm["band"] & (n_obs >= MIN_SCENES_PER_CELL)).sum()),
            "band_area_km2": round(float(bm["band"].sum()) * (AGG_M / 1000) ** 2, 3),
            "gazetted_km2": reserve.gazetted_area_km2(),
            "median scenes per band cell": int(np.median(n_obs[bm["band"]]))
                                           if bm["band"].any() else 0}


def anomaly_map(stack: np.ndarray, bm: dict) -> dict:
    """GATE H2 — the mean within-scene anomaly per cell, with a bootstrap over SCENES."""
    rng = np.random.default_rng(SEED)
    band = bm["band"]
    v = np.where(band[None, :, :], stack, np.nan)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        scene_mean = np.nanmean(v.reshape(len(v), -1), axis=1)
        n_per_scene = np.isfinite(v.reshape(len(v), -1)).sum(axis=1)
    keep = n_per_scene >= MIN_CELLS_PER_SCENE
    anom = v[keep] - scene_mean[keep][:, None, None]

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mean_anom = np.nanmean(anom, axis=0)
        n_obs = np.isfinite(anom).sum(axis=0)
    mapped = band & (n_obs >= MIN_SCENES_PER_CELL)
    mean_anom = np.where(mapped, mean_anom, np.nan)

    vals = mean_anom[mapped]
    spread = float(np.nanstd(vals)) if vals.size else float("nan")
    # The floor the pattern has to beat: per-pixel noise attenuated by averaging over scenes.
    floor = PIXEL_NOISE_K / np.sqrt(max(int(keep.sum()), 1))

    boot = np.empty(N_BOOT)
    idx = np.arange(anom.shape[0])
    for i in range(N_BOOT):
        pick = rng.choice(idx, len(idx), True)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            boot[i] = np.nanstd(np.nanmean(anom[pick], axis=0)[mapped])
    lo, hi = (float(q) for q in np.percentile(boot, [2.5, 97.5]))

    return {"mean_anom": mean_anom, "mapped": mapped, "n_obs": n_obs,
            "n_scenes_used": int(keep.sum()), "n_scenes_rejected": int((~keep).sum()),
            "spread_K": spread, "spread_ci": (lo, hi), "floor_K": float(floor),
            "range_K": (float(np.nanmin(vals)) if vals.size else np.nan,
                        float(np.nanmax(vals)) if vals.size else np.nan),
            "passes": bool(vals.size and lo > floor),
            "anom": anom, "keep": keep}


def stability(anom: np.ndarray, meta: pd.DataFrame, keep: np.ndarray, mapped: np.ndarray) -> dict:
    """GATE H3 — does the map reproduce? Odd years against even years, blocked by year."""
    years = pd.DatetimeIndex(meta.date[keep].to_numpy()).year.to_numpy()
    odd, even = years % 2 == 1, years % 2 == 0
    if odd.sum() < 10 or even.sum() < 10:
        return {"r": float("nan"), "verdict": "too few scenes in one parity class to split"}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = np.nanmean(anom[odd], axis=0)[mapped]
        b = np.nanmean(anom[even], axis=0)[mapped]
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 10:
        return {"r": float("nan"), "verdict": "too few cells present in both halves"}
    r = float(np.corrcoef(a[ok], b[ok])[0, 1])
    return {"r": r, "n_cells": int(ok.sum()),
            "n_odd": int(odd.sum()), "n_even": int(even.sum()),
            "passes": r >= STABILITY_R,
            "verdict": (f"odd-year vs even-year map r = {r:.3f} over {int(ok.sum())} cells "
                        f"({int(odd.sum())} vs {int(even.sum())} scenes) — "
                        + ("reproduces" if r >= STABILITY_R
                           else f"DOES NOT reproduce against the registered r ≥ {STABILITY_R}"))}


def land_confound(mean_anom: np.ndarray, mapped: np.ndarray, dist_m: np.ndarray) -> dict:
    """⚠ THE NAMED CONFOUND. Is the pattern just distance from a hot shore?

    A monotone relationship between the anomaly and distance-from-land is the signature of land
    radiance entering a 100 m footprint, not of a thermal refugium. Registered in §6 of the
    preregistration **before** the run, so that a strong, stable, entirely spurious map cannot be
    reinterpreted afterwards.
    """
    from scipy import stats

    a, d = mean_anom[mapped], dist_m[mapped]
    ok = np.isfinite(a) & np.isfinite(d)
    if ok.sum() < 10:
        return {"verdict": "too few cells to test", "confounded": None}
    rho, p = stats.spearmanr(d[ok], a[ok])
    slope = np.polyfit(d[ok], a[ok], 1)[0] * 100.0
    confounded = bool(abs(rho) > 0.5 and p < 0.05)
    return {"spearman_rho": float(rho), "p": float(p), "K_per_100m": float(slope),
            "n_cells": int(ok.sum()), "confounded": confounded,
            "verdict": (f"anomaly vs distance-from-land: rho = {rho:+.3f} (p = {p:.2g}), "
                        f"{slope:+.3f} K per 100 m"
                        + ("  — ⚠⚠ CONFOUNDED WITH LAND ADJACENCY. This is a gradient in "
                           "measurement quality, not a refugium."
                           if confounded else "  — no monotone land gradient"))}


def run(limit: int | None = None, workers: int = DEFAULT_WORKERS) -> dict:
    stack, wfreq, meta, grid, outcome, n_found = ingest(limit=limit, workers=workers)
    bm = band_mask(wfreq, grid)
    out: dict = {"scenes_found": n_found, "outcome": outcome, "n_usable": len(stack),
                 "meta": meta, "band": bm, "census": census(stack, bm)}
    if out["census"]["mapped"] < MIN_MAPPED_CELLS:
        out["verdict"] = ("H1 FAIL — fewer than the registered minimum of "
                          f"{MIN_MAPPED_CELLS} mappable cells. The census IS the result.")
        return out

    h2 = anomaly_map(stack, bm)
    out["h2"] = h2
    out["h3"] = stability(h2["anom"], meta, h2["keep"], h2["mapped"])
    out["confound"] = land_confound(h2["mean_anom"], h2["mapped"], bm["dist_m"])
    return out


def cells_frame(out: dict) -> pd.DataFrame:
    """One row per mapped cell: position, distance from land, mean anomaly, observation count."""
    bm, h2 = out["band"], out["h2"]
    yy, xx = np.nonzero(h2["mapped"])
    return pd.DataFrame({
        "x_utm36n": bm["x"][xx], "y_utm36n": bm["y"][yy],
        "dist_from_land_m": bm["dist_m"][yy, xx],
        "mean_anomaly_K": h2["mean_anom"][yy, xx],
        "n_scenes": h2["n_obs"][yy, xx],
    }).sort_values("mean_anomaly_K")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--census", action="store_true", help="run H1 only and stop")
    ap.add_argument("--limit", type=int, default=None, help="first N scenes only (a smoke test)")
    ap.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    ap.add_argument("--write", action="store_true", help=f"write {OUT_CELLS.name}")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")

    out = run(limit=args.limit, workers=args.workers)
    c = out["census"]

    print("\n" + "=" * 80)
    print("VARIABLE H — THERMAL REFUGIA IN THE GAZETTED AQABA MARINE RESERVE")
    print("=" * 80)
    print(f"  scenes found {out['scenes_found']}   usable {out['n_usable']}   {out['outcome']}")
    if any(k.startswith("read-failed") for k in out["outcome"]):
        print("  ⚠⚠ read failures are NOT rejections — re-run to recover them before quoting")

    print(f"\n  GATE H1 — IS THERE ANYTHING TO MAP?  (aggregation {AGG_M:.0f} m, never finer "
          f"than the 100 m TIRS footprint)")
    print(f"    gazetted polygon {c['gazetted_km2']:.3f} km²   "
          f"constructed band {c['band_area_km2']:.3f} km²   "
          f"water bodies found {out['band']['n_water_bodies']}")
    print(f"    {'distance from the Jordanian shore':<34} {'cells':>7} {'mapped':>8} {'km²':>8}")
    for k, v in c["by_distance"].items():
        print(f"    {k:<34} {v['cells in band']:>7} "
              f"{v[f'with ≥{MIN_SCENES_PER_CELL} scenes']:>8} {v['area km²']:>8.3f}")
    print(f"    median scenes per band cell    {c['median scenes per band cell']}")
    print(f"    ⚠ distance is measured on the {AGG_M:.0f} m grid, so it is QUANTISED to multiples "
          f"of {AGG_M:.0f} m —")
    print("      the 0 m and 60 m rows are the same cells, and that is the resolution of the")
    print("      question rather than a bug. A 350 m band admits at most three of these cells.")

    if "verdict" in out:
        print(f"\n  ❌ {out['verdict']}")
        print("     The 1 km land buffer used elsewhere in this project would delete the Reserve")
        print("     entirely; that is why the census reports several distances instead of one.")
        return 2

    h2, h3, cf = out["h2"], out["h3"], out["confound"]
    print("\n  GATE H2 — DOES THE PATTERN EXCEED THE NOISE FLOOR?")
    print(f"    scenes used {h2['n_scenes_used']} ({h2['n_scenes_rejected']} rejected: "
          f"<{MIN_CELLS_PER_SCENE} cells in band)")
    print(f"    spatial sd of the mean anomaly  {h2['spread_K']:.3f} K   "
          f"95% CI [{h2['spread_ci'][0]:.3f}, {h2['spread_ci'][1]:.3f}]")
    print(f"    range across mapped cells       {h2['range_K'][0]:+.3f} … {h2['range_K'][1]:+.3f} K")
    print(f"    floor = {PIXEL_NOISE_K} K / √{h2['n_scenes_used']} = {h2['floor_K']:.4f} K")
    print(f"    {'✅ PASSES' if h2['passes'] else '❌ FAILS'} the registered H2 condition")

    print("\n  GATE H3 — DOES IT REPRODUCE?  (blocked by year, per decisions.md)")
    print(f"    {h3['verdict']}")

    print("\n  ⚠⚠ THE NAMED CONFOUND — registered in §6 BEFORE the run")
    print(f"    {cf['verdict']}")

    print("\n  VERDICT")
    if cf.get("confounded"):
        print("    ❌ NOT A REFUGIUM MAP. The pattern is monotone in distance from a hot desert")
        print("       shore, which is a gradient in measurement quality. Registered §6 says this")
        print("       outcome is reported as confounded whatever the amplitude or the stability.")
    elif h2["passes"] and h3.get("passes"):
        print("    ✅ A stable spatial pattern above the noise floor, with no monotone land")
        print("       gradient. Report as WHERE IT HAS BEEN COOLER — not as a projection, and")
        print("       not as a depth-controlled result; no bathymetric control was applied.")
    else:
        print("    ❌ H FAILS. See the gate that did not pass, above.")

    if args.write:
        df = cells_frame(out)
        OUT_CELLS.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(OUT_CELLS, index=False)
        out["meta"].to_csv(OUT_SCENES, index=False)
        print(f"\n  wrote {OUT_CELLS}  ({len(df)} cells)")
        print(f"  wrote {OUT_SCENES}  ({len(out['meta'])} scenes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

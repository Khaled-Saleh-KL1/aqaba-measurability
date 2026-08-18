"""The shared Sentinel-2 layer for Gates F2-F4: one grid, one mask set, one streaming pass.

    python -m aqaba_chl.benthic.scenes --build       # ~250 scenes, cached afterwards

Gates F2, F3 and F4 all need the same 10 m winter imagery over the Reserve. Reading it three
times would be three chances for the three gates to disagree about what "a usable scene", "deep
water" or "the reef band" means — the same reason :mod:`aqaba_chl.coastal.composites` is shared
between Gates D1 and D2.

WHAT ONE PASS PRODUCES
----------------------
Streaming, so that ~250 scenes x 3 bands never sit in memory at once::

    scene_stats.csv      one row per scene: glint, deep-water median and sigma per band,
                         valid-pixel count, the fitted ki/kj, the M2 tidal phase
    detection.nc         per-pixel n_valid and n_detected per band, over every usable scene
    winter_dii.nc        per-winter-year median depth-invariant index, the input to F3 and F4

THE GRID AND THE MASKS ARE FIXED ONCE
-------------------------------------
⚠ **The pixel set does not vary scene to scene.** Water masks are built once from the 2015-17
composite and reused, exactly as the turbidity work did. A per-scene water mask would let the
denominator move underneath a time series, so a year with more haze would appear to have less
reef rather than fewer good pixels.

⚠ **All of Sentinel-2 here is one MGRS tile, 36RXT.** Measured, not assumed — 645 scenes over the
AOI, 2015-08 to 2026-08, all from one tile. So none of the two-tile machinery
:mod:`coastal.composites` needs applies, and there is no per-date tile-merging step to get wrong.

THE BANDS
---------
``B02`` (492 nm) is **primary**: in oligotrophic water the attenuation minimum sits in the blue,
so it is the band that reaches deepest. ``B03`` (560 nm) is the registered cross-check. ``B08``
(833 nm) is the glint diagnostic and is never used as signal. All three are native 10 m, so the
grid is a measurement rather than an interpolation; ``SCL`` is 20 m and is resampled nearest **on
read**, never by array slicing — the turbidity work measured that slicing walks off the shoreline
by ~2 pixels because the two clipped grids are not an exact 2x.

⚠ **The Sentinel-2 baseline 04.00 offset is applied** through :func:`aqaba_chl.planetary.to_reflectance`,
which is why ``baseline`` is carried out of the STAC search and passed down. Uncorrected it puts
a ~1,000 DN step into January 2022 — the middle of this series — that looks exactly like an
ecosystem change.
"""

from __future__ import annotations

import argparse
import logging
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from .. import config, planetary
from . import gate_f1, reserve

log = logging.getLogger(__name__)

#: Registered AOI for the benthic work: the Reserve stretch plus enough gulf to hold a
#: >1000 m deep-water reference. lon_min, lat_min, lon_max, lat_max.
AOI = (34.94, 29.392, 35.00, 29.468)

#: 10 m — the native resolution of B02/B03/B08. Anything finer would be interpolation.
RES_M = 10.0

#: Deep-water reference: further than this from the eastern shore. Unchanged from
#: :data:`aqaba_chl.turbidity.gate_b.DEEP_BAND_M`, so "deep water" means one thing in this project.
DEEP_M = 1000.0

#: Registered §1.3. Detection threshold in robust sigmas, one-sided.
K_SIGMA = 3.0

#: Registered §1.3. A pixel is optically visible if detected in at least this share of scenes.
MIN_DETECT_FRAC = 0.5

#: Registered §1.3 / §2.1. A pixel needs this many usable scenes before it gets a verdict.
MIN_SCENES_PER_PIXEL = 5

#: Registered §2.1. Winter is Oct-Mar; a winter-year Y runs 1 Oct (Y-1) to 31 Mar (Y).
WINTER_MONTHS = (10, 11, 12, 1, 2, 3)

#: Registered §2.1. Below this a winter-year is a GAP and is never interpolated.
MIN_SCENES_PER_WINTER = 3

#: Unchanged from the turbidity work, where it was set from physics before any series was built.
GLINT_NIR_MAX = 0.02

#: ⚠⚠ **NOT in the pre-registration — added after the first pass, and reported both ways.**
#:
#: Minimum deep-water blue reflectance for a scene's atmospheric correction to be believed. Seven
#: of 165 glint-free winter scenes came back with a deep-water blue median of **0.0001 - 0.0040**
#: against a median of **0.0256** and a 5-95% range of 0.0059 - 0.0345, one of them with a robust
#: sigma of **exactly zero** — every deep-water pixel identical. That is Sen2Cor's surface
#: reflectance **clamped at its floor**, not water: in a basin with a 24 m median Secchi depth the
#: water-leaving reflectance at 490 nm cannot be a thousandth of a percent.
#:
#: The per-scene effect is severe, because the detection test is ``excess > K * sigma``: with
#: ``R_deep ~ 0`` and ``sigma ~ 0`` the threshold collapses and **that scene calls the whole gulf
#: a detected seafloor**, including water 4 km offshore. A failed atmospheric correction does not
#: produce an error or a NaN; it produces a scene in which everything is visible.
#:
#: ⚠ **This threshold was chosen after seeing the failures, which is the move this project's rules
#: forbid for a result — so it is not applied to one.** It is a quality gate on an *input*, set
#: from a physical impossibility rather than from a p-value, and :func:`aqaba_chl.benthic.gate_f2`
#: recomputes the entire gate with it switched off and prints both answers side by side. Same
#: handling as Gate D2's replacement criterion, which was registered stating in the commit that
#: the naive version had already been seen to pass.
#:
#: ⚠ **Measured, and it is the honest correction to the paragraph above: at the aggregate level
#: this gate changes almost nothing** — 164 scenes and 0.802 km² visible with it off, 158 and
#: 0.806 km² with it on, **29.6% against 29.7% of the Reserve**, PASS either way. The registered
#: "detected in >= 50% of scenes" rule was already absorbing it, because 7 bad scenes in 165
#: cannot carry a majority vote. **The majority-vote construction was doing more work than it was
#: registered to do**, and that is why the guard is kept but its importance is not overstated.
AC_MIN_BLUE_DEEP = 0.005

#: Registered §1.4. Minimum Atlas `Sand` pixels before ki/kj is fitted on them rather than on the
#: mixed-substrate fallback.
MIN_SAND_PIXELS = 200

CLOUD_MAX = 20.0
START, END = "2015-06-01T00:00:00Z", "2026-12-31T23:59:59Z"

CACHE = config.PROCESSED / "benthic"

BANDS = {"blue": "B02", "green": "B03", "nir": "B08", "mask": "SCL"}

#: GDAL tuning for windowed COG reads over HTTP. Without EMPTY_DIR, GDAL lists the whole prefix on
#: every open. Copied from the turbidity work, where a non-windowed read cost 32 s/scene.
GDAL_ENV = {
    "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
    "GDAL_HTTP_MULTIPLEX": "YES",
    "GDAL_HTTP_VERSION": "2",
    "VSI_CACHE": "TRUE",
    "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
}


def winter_year(ts: pd.Series) -> pd.Series:
    """Winter-year Y = 1 Oct (Y-1) .. 31 Mar (Y), so a season is never split at New Year."""
    return ts.dt.year + (ts.dt.month >= 10).astype(int)


def grid():
    """The fixed 10 m UTM 36N analysis grid: x centres, y centres, affine transform."""
    return gate_f1._grid(AOI, RES_M)


def masks(sensor: str = "s2") -> dict[str, np.ndarray]:
    """Water, gulf, deep-water reference, Reserve marine band and distance — built once.

    Water comes from the cached coastal composite's baseline years, nearest-resampled from 20 m
    onto the 10 m grid. Using an existing, already-audited water mask rather than a new one keeps
    Variable F's coastline identical to Variable D's.
    """
    import xarray as xr

    from ..coastal import composites

    x, y, _ = grid()
    ds = xr.open_dataset(composites.CACHE / f"{sensor}_annual.nc")
    w20 = composites.baseline_water(ds)
    water = (xr.DataArray(w20.astype("float32"),
                          coords={"y": ds["y"].values, "x": ds["x"].values}, dims=("y", "x"))
             .interp(x=x, y=y, method="nearest").values > 0.5)
    m = reserve.marine_band(x, y, water, RES_M)
    m["deep"] = m["gulf"] & (m["dist_m"] > DEEP_M)
    m["x"], m["y"] = x, y
    return m


def atlas_classes() -> tuple[np.ndarray, list[str]]:
    """The Atlas benthic map burned onto this grid. ``0`` is unmapped, ``i+1`` is ``classes[i]``."""
    import pyproj
    from rasterio.features import rasterize

    x, y, transform = grid()
    fc = gate_f1.fetch(gate_f1.LAYERS[0])
    tr = pyproj.Transformer.from_crs("EPSG:4326", reserve.EPSG, always_xy=True)
    classes = sorted({f["properties"]["class_name"] for f in fc["features"]})
    idx = {c: i + 1 for i, c in enumerate(classes)}
    shapes = [(gate_f1._to_utm(f["geometry"], tr), idx[f["properties"]["class_name"]])
              for f in fc["features"] if f.get("geometry")]
    return rasterize(shapes, out_shape=(len(y), len(x)), transform=transform,
                     fill=0, dtype="int32"), classes


def m2_phase(ts: pd.Timestamp) -> float:
    """M2 tidal phase at ``ts``, in cycles [0, 1), from the lunar hour angle.

    ⚠ **This is phase, never amplitude.** It needs no tide model because it is astronomy: the
    principal lunar semidiurnal constituent has a period of 12.4206012 hours, so the phase at a
    given instant follows from elapsed time alone. It answers the registered question — do the
    composites sample the tidal cycle comparably — and it cannot answer how much water was over
    the reef, which needs a model this project does not have.
    """
    epoch = pd.Timestamp("2000-01-01 00:00:00")
    hours = (ts - epoch).total_seconds() / 3600.0
    return float((hours / 12.4206012) % 1.0)


def _read(href: str, transform, shape, resampling) -> np.ndarray:
    import rasterio
    from rasterio.windows import from_bounds

    west, north = transform * (0, 0)
    east, south = transform * (shape[1], shape[0])
    with rasterio.open(planetary.sign(href)) as ds:
        win = from_bounds(west, south, east, north, transform=ds.transform)
        return ds.read(1, window=win, out_shape=shape,
                       resampling=resampling, boundless=True, fill_value=0).astype("float32")


def read_scene(row, m: dict) -> dict | None:
    """One scene → reflectance arrays and its deep-water statistics, or ``None`` if unusable.

    Returns ``None`` rather than zeros for a scene that cannot be measured — a scene that failed
    must not enter the series as though it had been observed.
    """
    import rasterio
    from rasterio.enums import Resampling

    _, _, transform = grid()
    shape = m["gulf"].shape
    warnings.filterwarnings("ignore")
    try:
        a = row["assets"]
        with rasterio.Env(**GDAL_ENV):
            scl = _read(a[BANDS["mask"]], transform, shape, Resampling.nearest)
            ok = planetary.valid_mask("s2", scl)
            out = {}
            for name in ("blue", "green", "nir"):
                raw = _read(a[BANDS[name]], transform, shape, Resampling.nearest)
                v = planetary.to_reflectance("s2", raw, row.get("baseline"))
                v[(raw <= 0) | ~ok] = np.nan       # L2A nodata is 0, before the offset
                out[name] = v

        deep = m["deep"]
        n_deep = int(np.isfinite(out["blue"][deep]).sum())
        if n_deep < 500:
            return None
        rec = {"id": row["id"], "datetime": row["datetime"], "wy": int(row["wy"]),
               "baseline": row.get("baseline"), "cloud": row.get("cloud"), "n_deep": n_deep,
               "n_valid": int(np.isfinite(out["blue"]).sum()),
               # ⚠ How much of the Reserve band the SCL mask threw away. Bright carbonate sand in
               # shallow water is a classic SCL misclassification as cloud (8/9) or snow, and
               # dropping it would delete exactly the pixels this gate exists to measure. Carried
               # per scene so the loss is visible rather than inferred.
               "band_valid_frac": float(np.isfinite(out["blue"][m["band"]]).mean())}
        for name in ("blue", "green", "nir"):
            d = out[name][deep]
            med = float(np.nanmedian(d))
            rec[f"{name}_deep"] = med
            rec[f"{name}_sigma"] = float(1.4826 * np.nanmedian(np.abs(d - med)))
        rec["glinted"] = bool(rec["nir_deep"] > GLINT_NIR_MAX)
        rec["m2_phase"] = m2_phase(row["datetime"])
        return {"stats": rec, "arrays": out}
    except Exception as exc:  # noqa: BLE001 — one bad scene must not lose the pass
        log.debug("scene %s failed: %s", row.get("id"), exc)
        return None


def fit_kikj(blue: np.ndarray, green: np.ndarray, stats: dict,
             sand: np.ndarray, shallow: np.ndarray) -> tuple[float, int, str]:
    """Lyzenga's attenuation-coefficient ratio for this scene. Returns (ki/kj, n, which region).

    ``a = (var(ln Xi) - var(ln Xj)) / (2 cov(Xi, Xj))`` then ``ki/kj = a + sqrt(a^2 + 1)``, on
    deep-water-subtracted radiances over one substrate at many depths.
    """
    if int(sand.sum()) >= MIN_SAND_PIXELS:
        region, tag = sand, "Atlas Sand"
    else:
        region, tag = shallow, "FALLBACK mixed-substrate"
    xi = blue[region] - stats["blue_deep"]
    xj = green[region] - stats["green_deep"]
    good = np.isfinite(xi) & np.isfinite(xj) & (xi > 0) & (xj > 0)
    if good.sum() < MIN_SAND_PIXELS:
        return float("nan"), int(good.sum()), tag
    li, lj = np.log(xi[good]), np.log(xj[good])
    cov = np.cov(li, lj)
    if not np.isfinite(cov[0, 1]) or cov[0, 1] == 0:
        return float("nan"), int(good.sum()), tag
    a = (cov[0, 0] - cov[1, 1]) / (2 * cov[0, 1])
    return float(a + np.sqrt(a * a + 1)), int(good.sum()), tag


def build(*, refresh: bool = False, workers: int = 8,
          ac_min: float = AC_MIN_BLUE_DEEP, cache=None) -> dict:
    """The single streaming pass. Caches scene stats, detection counts and winter DII composites.

    ``ac_min`` is the atmospheric-correction quality gate (:data:`AC_MIN_BLUE_DEEP`). Passing
    ``0.0`` disables it and writes to a separate cache, which is how Gate F2 prints the answer
    both ways.
    """
    import xarray as xr

    cache = CACHE if cache is None else cache
    cache.mkdir(parents=True, exist_ok=True)
    stats_p = cache / "scene_stats.csv"
    det_p = cache / "detection.nc"
    dii_p = cache / "winter_dii.nc"
    if stats_p.exists() and det_p.exists() and dii_p.exists() and not refresh:
        log.info("benthic cache from %s", cache)
        return {"stats": pd.read_csv(stats_p, parse_dates=["datetime"]),
                "detection": xr.open_dataset(det_p), "dii": xr.open_dataset(dii_p)}

    m = masks()
    codes, classes = atlas_classes()
    sand = (codes == (classes.index("Sand") + 1)) & m["gulf"] if "Sand" in classes else np.zeros_like(m["gulf"])
    shallow = m["gulf"] & (m["dist_m"] <= reserve.MARINE_WIDTH_M)
    x, y, _ = grid()
    shape = m["gulf"].shape
    log.info("grid %d x %d at %.0f m; gulf %d px, deep %d px, band %d px, Atlas Sand %d px",
             shape[1], shape[0], RES_M, m["gulf"].sum(), m["deep"].sum(), m["band"].sum(),
             sand.sum())

    scenes = planetary.search("s2", AOI, START, END, CLOUD_MAX)
    scenes["wy"] = winter_year(scenes["datetime"])
    scenes = scenes[scenes["datetime"].dt.month.isin(WINTER_MONTHS)].reset_index(drop=True)
    log.info("%d winter scenes, cloud < %.0f%%", len(scenes), CLOUD_MAX)

    n_valid = np.zeros(shape, dtype="int16")
    n_det = {"blue": np.zeros(shape, dtype="int16"), "green": np.zeros(shape, dtype="int16")}
    per_year: dict[int, list[np.ndarray]] = {}
    rows = []

    def job(i_row):
        return read_scene(i_row[1], m)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, got in enumerate(pool.map(job, scenes.iterrows()), 1):
            if i % 25 == 0:
                log.info("  %d/%d scenes read, %d usable", i, len(scenes), len(rows))
            if got is None:
                continue
            st, arr = got["stats"], got["arrays"]
            # A clamped atmospheric correction collapses the detection threshold to zero and makes
            # the whole gulf read as seafloor. See AC_MIN_BLUE_DEEP.
            st["ac_failed"] = bool(st["blue_deep"] < ac_min or st["blue_sigma"] <= 0)
            if st["glinted"] or st["ac_failed"]:
                rows.append(st)
                continue
            valid = np.isfinite(arr["blue"]) & np.isfinite(arr["green"])
            n_valid += valid
            for name in ("blue", "green"):
                excess = arr[name] - st[f"{name}_deep"]
                n_det[name] += (excess > K_SIGMA * st[f"{name}_sigma"]) & valid

            ratio, n_fit, tag = fit_kikj(arr["blue"], arr["green"], st, sand, shallow)
            st["kikj"], st["kikj_n"], st["kikj_region"] = ratio, n_fit, tag
            if np.isfinite(ratio):
                xi = arr["blue"] - st["blue_deep"]
                xj = arr["green"] - st["green_deep"]
                with np.errstate(invalid="ignore", divide="ignore"):
                    dii = np.log(np.where(xi > 0, xi, np.nan)) - ratio * np.log(
                        np.where(xj > 0, xj, np.nan))
                per_year.setdefault(st["wy"], []).append(dii.astype("float32"))
            rows.append(st)

    stats = pd.DataFrame(rows).sort_values("datetime").reset_index(drop=True)
    stats.to_csv(stats_p, index=False)

    det = xr.Dataset({"n_valid": (("y", "x"), n_valid),
                      "n_det_blue": (("y", "x"), n_det["blue"]),
                      "n_det_green": (("y", "x"), n_det["green"]),
                      "gulf": (("y", "x"), m["gulf"]), "deep": (("y", "x"), m["deep"]),
                      "band": (("y", "x"), m["band"]), "dist_m": (("y", "x"), m["dist_m"]),
                      "atlas": (("y", "x"), codes)},
                     coords={"y": y, "x": x})
    det.attrs.update(k_sigma=K_SIGMA, min_detect_frac=MIN_DETECT_FRAC, res_m=RES_M,
                     epsg=reserve.EPSG, aoi=str(AOI), classes="|".join(classes),
                     ac_min=ac_min, n_scenes_used=int(len(stats)
                                                      - stats["glinted"].sum()
                                                      - stats["ac_failed"].sum()))
    det.to_netcdf(det_p)

    years = sorted(y_ for y_, v in per_year.items() if len(v) >= MIN_SCENES_PER_WINTER)
    dropped = sorted(set(per_year) - set(years))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dii = xr.Dataset(
            {"dii": (("year", "y", "x"),
                     np.stack([np.nanmedian(np.stack(per_year[k]), axis=0) for k in years])),
             "n_scenes": ("year", [len(per_year[k]) for k in years])},
            coords={"year": years, "y": y, "x": x})
    dii.attrs.update(min_scenes=MIN_SCENES_PER_WINTER, dropped_years=str(dropped), res_m=RES_M)
    dii.to_netcdf(dii_p)
    log.info("wrote %s, %s, %s", stats_p.name, det_p.name, dii_p.name)
    if dropped:
        log.warning("winter-years below the registered minimum, left as GAPs: %s", dropped)
    return {"stats": stats, "detection": det, "dii": dii}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--build", action="store_true")
    p.add_argument("--refresh", action="store_true")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--ac-min", type=float, default=AC_MIN_BLUE_DEEP)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    out = build(refresh=args.refresh, workers=args.workers, ac_min=args.ac_min)
    s = out["stats"]
    print(f"\n{len(s)} scenes read, {int(s['glinted'].sum())} glinted "
          f"({s['glinted'].mean():.1%}), {int(s['ac_failed'].sum())} atmospherically failed, "
          f"{int((~s['glinted'] & ~s['ac_failed']).sum())} used")
    print(out["dii"])
    return 0


if __name__ == "__main__":
    sys.exit(main())

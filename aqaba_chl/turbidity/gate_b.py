"""Gate B — is there a clarity signal over the Aqaba reef band, and how long is its memory?

    python -m aqaba_chl.turbidity.gate_b --years 2022 2026

Gate B runs **before** Gate A, by decision of 2026-08-07. Gate A's original bar (beat MODIS's
day-share) was withdrawn as unpassable by construction — a 5-day-revisit sensor cannot out-cover
a daily one anywhere on Earth. The replacement bar is the one the forecastability instrument
already uses and which §4 of the scoping brief named before any of this ran:

> **The revisit interval must be shorter than the signal's own decorrelation time.**

That judges the sensor against the *phenomenon* rather than against a different sensor, which is
the only comparison that transfers across sensor classes. **Gate B measures the decorrelation
time; Gate A is then decided arithmetically from it.**

WHAT IS BEING MEASURED, AND WHAT IS DELIBERATELY NOT
-----------------------------------------------------
⚠ **The question is "can we detect a plume?", not "can we measure absolute turbidity?"** Median
Secchi depth here is **24 m** — exceptionally clear water. That cuts both ways and the direction
matters:

    absolute turbidity   BAD   the signal sits near the retrieval noise floor, and over bright
                               carbonate sand the bottom contaminates the water-leaving signal
    event detection      GOOD  an enormous contrast ratio against a near-zero background

Detection is both the easier problem and the one the intended users have. Nothing here claims an
absolute turbidity retrieval.

⚠ **Bottom reflectance is handled by construction, not by correction.** In optically shallow
water over carbonate sand the bottom dominates the absolute reflectance — but it is *static*. So
this module fixes the pixel set once and works in **temporal anomalies** relative to each pixel
set's own median. A constant bottom contribution cancels out of an anomaly; only the
water-column change survives. The absolute values are therefore not interpretable as turbidity
and are not reported as such.

⚠ **Validation is against Secchi depth, so the validated quantity is CLARITY, not turbidity.**
The NMP record carries 1,223 Secchi measurements and **no** turbidity, beam-attenuation or TSS
column. Layer 2 for this variable means Layer 2 **for clarity specifically**; calling it
turbidity validation would be an overclaim.

THE BANDS
---------
``red`` (B04, 665 nm) is the standard suspended-sediment proxy — sediment scatters strongly in
the red while clear water absorbs it, so it carries the largest plume contrast with the smallest
atmospheric-correction error.

``nir`` (B08, 842 nm) over **deep** water is the sun-glint diagnostic. Water absorbs NIR almost
completely, so deep-water NIR should be near zero; when it is not, the scene is glinted or the
atmospheric correction has failed. This is how §3's sun-glint bullet is answered — from imagery,
which is where it always belonged, rather than from catalogue metadata which does not carry it.
"""

from __future__ import annotations

import argparse
import logging
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

STAC = "https://earth-search.aws.element84.com/v1/search"

#: A ~9 km stretch of the Jordanian coast spanning the port and industrial frontage — where a
#: sediment event would originate if one occurs. Kept modest so each scene is a windowed COG
#: read rather than a full-tile download.
AOI = (34.96, 29.40, 35.02, 29.52)

#: Distance-from-shore bands, metres. The reef band is the target; the deep band is the
#: reference for glint and for the clean-water signal.
REEF_BAND_M = (0.0, 300.0)
DEEP_BAND_M = 1000.0

#: SCL classes. 6 is water; 4/5/7 are the vegetated/bare/unclassified land classes used to build
#: the distance-from-shore transform.
SCL_WATER, SCL_LAND = 6, (4, 5, 7)
SCL_BAD = (0, 1, 3, 8, 9, 10)   # nodata, saturated, shadow, cloud x3, cirrus

#: Sentinel-2 revisit at this latitude with the full constellation, from Gate A's census: the
#: measured median gap between any scenes was exactly 5 days.
S2_REVISIT_D = 5.0

#: Minimum water pixels before a scene's band median is trusted.
MIN_PIXELS = 200

#: GDAL tuning for reading COGs over HTTP. Without EMPTY_DIR, GDAL lists the whole S3 prefix on
#: every open; without the range-request settings it re-fetches headers per read.
GDAL_ENV = {
    "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
    "AWS_NO_SIGN_REQUEST": "YES",
    "GDAL_HTTP_MULTIPLEX": "YES",
    "GDAL_HTTP_VERSION": "2",
    "VSI_CACHE": "TRUE",
    "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
}

#: Deep-water NIR reflectance above which a scene is called sun-glinted.
#:
#: ⚠ **Set from physics BEFORE the series was built, not fitted to it.** Liquid water absorbs
#: near-infrared almost completely, so water-leaving reflectance at 842 nm over clear deep water
#: is negligible — conventionally treated as < 0.01-0.02. A deep-water NIR above this is not
#: coming out of the water, so the scene carries glint or a failed atmospheric correction either
#: way, and its reef-band value cannot be trusted.
#:
#: Measured on two scenes before this was fixed: a January scene (sun elevation 36.8 deg) reads
#: blue 0.029 / red 0.015 / NIR 0.012 — the correct decreasing spectral shape for clear water. A
#: July scene (sun elevation 69.8 deg) reads 0.095 / 0.084 / 0.082 — **spectrally flat and seven
#: times higher**, which is the signature of glint, since glint is a mirror reflection and
#: therefore nearly wavelength-independent.
GLINT_NIR_MAX = 0.02

#: Bands read per scene. blue is carried because in water this clear it is the most sensitive to
#: a change in clarity; red is the conventional suspended-sediment proxy; nir is the glint
#: diagnostic and is not used as a signal.
BANDS = ("blue", "red", "nir")


def search(aoi=AOI, start="2022-01-01", end=None, cloud_max=40.0) -> list[dict]:
    """Sentinel-2 L2A scenes over the AOI. Unauthenticated — AWS open data via Earth Search."""
    import requests

    end = end or pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d")
    out, page = [], None
    while True:
        body = {"collections": ["sentinel-2-l2a"], "bbox": list(aoi),
                "datetime": f"{start}T00:00:00Z/{end}T00:00:00Z",
                "query": {"eo:cloud_cover": {"lt": cloud_max}}, "limit": 100}
        if page:
            body["next"] = page
        r = requests.post(STAC, json=body, timeout=180)
        r.raise_for_status()
        j = r.json()
        out += j.get("features", [])
        nxt = [ln for ln in j.get("links", []) if ln.get("rel") == "next"]
        if not nxt:
            break
        page = nxt[0].get("body", {}).get("next")
        if not page:
            break
    return out


def _masks(scl: np.ndarray, pixel_m: float = 20.0):
    """Reef-band water, deep water, and a bad-pixel mask, from one SCL array.

    ``pixel_m`` is the ground size of one cell of ``scl`` as passed in — 20 m for a native SCL
    read, 10 m once it has been reprojected onto a band grid. Getting it wrong scales every
    distance-from-shore band by two.
    """
    from scipy import ndimage

    land = np.isin(scl, SCL_LAND)
    water = scl == SCL_WATER
    bad = np.isin(scl, SCL_BAD)
    dist = ndimage.distance_transform_edt(~land) * pixel_m
    reef = water & (dist >= REEF_BAND_M[0]) & (dist < REEF_BAND_M[1])
    deep = water & (dist >= DEEP_BAND_M)
    return reef, deep, bad


def read_scene(feat: dict, aoi=AOI) -> dict | None:
    """One scene → reef-band and deep-water medians per band, plus the NIR glint diagnostic.

    Returns ``None`` when the scene has too few clean water pixels to summarise, which is a
    refusal rather than a zero — a scene that could not be measured must not enter the series as
    if it had been.

    ⚠ **Windowed reads, not clip-after-open.** The first version of this used
    ``rioxarray.open_rasterio(url).rio.clip_box(...)``, which pulls the **entire 241 MB raster**
    across the network and then throws away 99% of it. Measured cost: ~32 s per scene, which is
    6.6 hours for this record. A ``rasterio`` window read fetches only the COG tiles that overlap
    the box — **1.6 MB in 3.3 s**. Same numbers, 150x less data. If you ever see this loop crawl,
    check that the read is still windowed.

    ⚠ **SCL is resampled on read, not after.** ``ds.read(out_shape=...)`` with nearest-neighbour
    puts the 20 m mask straight onto the 10 m band grid by geography. Doing it afterwards with
    array slicing is what produced the earlier alignment drift: the two clipped grids are not an
    exact 2x (measured 1.9985 / 1.9934 with a 10 m bounds offset), so ``[::2]`` walks off the
    shoreline by ~2 pixels across a band only 34 pixels wide.
    """
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds

    warnings.filterwarnings("ignore")
    try:
        a = feat["assets"]
        with rasterio.Env(**GDAL_ENV):
            with rasterio.open(a["red"]["href"]) as ds:
                bounds = transform_bounds("EPSG:4326", ds.crs, *aoi)
                win = from_bounds(*bounds, transform=ds.transform)
                red = ds.read(1, window=win).astype("float32")
                shape = red.shape

            with rasterio.open(a["scl"]["href"]) as ds:
                b2 = transform_bounds("EPSG:4326", ds.crs, *aoi)
                scl = ds.read(1, window=from_bounds(*b2, transform=ds.transform),
                              out_shape=shape, resampling=Resampling.nearest)

            reef, deep, bad = _masks(scl.astype(int), pixel_m=10.0)
            if reef.sum() < MIN_PIXELS or deep.sum() < MIN_PIXELS:
                return None

            out = {"id": feat["id"],
                   "datetime": pd.to_datetime(feat["properties"]["datetime"]).tz_localize(None),
                   "cloud_scene": feat["properties"].get("eo:cloud_cover"),
                   "n_reef": int(reef.sum()), "n_deep": int(deep.sum()),
                   "bad_frac": float(bad.mean())}

            for band in BANDS:
                if band == "red":
                    v = red / 10000.0
                else:
                    with rasterio.open(a[band]["href"]) as ds:
                        b3 = transform_bounds("EPSG:4326", ds.crs, *aoi)
                        v = ds.read(1, window=from_bounds(*b3, transform=ds.transform),
                                    out_shape=shape,
                                    resampling=Resampling.bilinear).astype("float32") / 10000.0
                v[v <= 0] = np.nan          # L2A nodata is 0
                rv, dv = v[reef], v[deep]
                out[f"{band}_reef"] = float(np.nanmedian(rv))
                out[f"{band}_deep"] = float(np.nanmedian(dv))
                # ⚠ The SPATIAL tail, and it is the statistic a detector actually needs.
                # A plume from a point source covers a small part of a 9 km band, so a median
                # over that band dilutes it towards nothing — the same class of error as
                # estimating a signal with something that discards it. The within-scene excess
                # (p95 minus median of the SAME pixels in the SAME scene) is immune to every
                # scene-wide additive term: glint offset, aerosol, and the static bottom mean
                # all cancel, because they move the whole band together.
                out[f"{band}_reef_p95"] = float(np.nanpercentile(rv, 95))
                out[f"{band}_reef_excess"] = float(np.nanpercentile(rv, 95) - np.nanmedian(rv))
                out[f"{band}_deep_excess"] = float(np.nanpercentile(dv, 95) - np.nanmedian(dv))

        out["glinted"] = bool(out["nir_deep"] > GLINT_NIR_MAX)
        out["sun_elevation"] = feat["properties"].get("view:sun_elevation")
        return out
    except Exception as exc:  # noqa: BLE001 — one bad scene must not lose the run
        log.debug("scene %s failed: %s", feat.get("id"), exc)
        return None


def build_series(feats: list[dict], workers: int = 8) -> pd.DataFrame:
    rows = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, got in enumerate(pool.map(read_scene, feats), 1):
            if got:
                rows.append(got)
            if i % 25 == 0:
                log.info("  %d/%d scenes read, %d usable", i, len(feats), len(rows))
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["date"] = df["datetime"].dt.normalize()
    return df.sort_values("datetime").reset_index(drop=True)


def decorrelation(series: pd.Series, lags=(5, 10, 15, 20, 30, 45, 60, 90, 180)) -> pd.DataFrame:
    """Autocorrelation of the anomaly at each lag, on observed pairs only.

    ⚠ Same estimator as ``verification.anomaly_autocorrelation`` so the number is directly
    comparable to chlorophyll's. Lags start at 5 days because that is the sampling interval —
    asking about a 1-day lag would be asking about pairs that do not exist.
    """
    s = series.dropna()
    out = []
    for lag in lags:
        pair = s.reindex(s.index + pd.Timedelta(days=lag))
        ok = np.isfinite(pair.values)
        out.append({"lag_days": lag, "n_pairs": int(ok.sum()),
                    "autocorr": float(np.corrcoef(s.values[ok], pair.values[ok])[0, 1])
                    if ok.sum() > 3 else np.nan})
    return pd.DataFrame(out).set_index("lag_days")


def e_folding(ac: pd.DataFrame) -> float:
    """Lag at which the autocorrelation first falls below 1/e, linearly interpolated.

    This is the number the re-specified Gate A bar is compared against.
    """
    thr = 1.0 / np.e
    prev_lag, prev_r = 0.0, 1.0
    for lag, row in ac.iterrows():
        r = row["autocorr"]
        if not np.isfinite(r):
            continue
        if r < thr:
            if prev_r == r:
                return float(lag)
            return float(prev_lag + (prev_r - thr) / (prev_r - r) * (lag - prev_lag))
        prev_lag, prev_r = float(lag), r
    return float("inf")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--years", nargs=2, type=int, default=[2022, 2026])
    p.add_argument("--cloud-max", type=float, default=40.0)
    p.add_argument("--out", default="data/processed/s2_reef_series.csv")
    p.add_argument("--workers", type=int, default=8)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 150, "display.float_format", lambda v: f"{v:.4f}")

    log.info("searching Earth Search (unauthenticated)...")
    feats = search(start=f"{args.years[0]}-01-01", end=f"{args.years[1]}-12-31",
                   cloud_max=args.cloud_max)
    log.info("%d scenes under %.0f%% cloud", len(feats), args.cloud_max)

    df = build_series(feats, workers=args.workers)
    if df.empty:
        print("no usable scenes")
        return 2
    df.to_csv(args.out, index=False)
    print(f"\nwrote {args.out}  ({len(df)} usable scenes of {len(feats)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

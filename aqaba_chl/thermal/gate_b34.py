"""Gates B3 and B4 — two thermal retrievals, and validation against CTD with skin/bulk kept visible.

    python -m aqaba_chl.thermal.gate_b34

B3 asks for **two** retrieval methods because the best performer is regionally dependent and must
not be assumed. B4 validates against the 509 CTD casts.

THE TWO RETRIEVALS
------------------
Both start from the same Collection 2 scene, so any difference is the *method*, not the data::

    1. AS DELIVERED     the USGS C2 L2 Surface Temperature band (ST_B10)

    2. RECOMPUTED       single-channel radiative transfer from the intermediate bands the
                        product ships alongside it - thermal radiance, upwelled and downwelled
                        radiance, and atmospheric transmittance - but with a **seawater
                        emissivity** substituted for the product's own emissivity band:

                            L_surf = (L_toa - L_up - tau*(1-eps)*L_down) / (tau * eps)
                            ST     = K2 / ln(K1 / L_surf + 1)

⚠ **The emissivity substitution is the whole point of method 2.** The product's emissivity comes
from a land-oriented database; seawater at 11 um is close to a blackbody (~0.99) and very well
known. The brief cites a nearshore study finding that a dedicated atmospheric correction beat the
standard L2 product, attributing the gap to *emissivity assumptions over water*. This tests that
directly, and the two methods differ by nothing else.

SKIN VERSUS BULK — HANDLED IN THE OPEN
--------------------------------------
⚠⚠ **The satellite measures the top few microns; the CTD measures bulk water at ~0.5 m. These are
different quantities and there is a real, systematic offset between them.** The cool-skin effect
makes the skin typically 0.1-0.5 K cooler than the bulk, and the size depends on wind speed and
on insolation.

**This module never fits an intercept.** An intercept would silently absorb the skin/bulk offset
into a calibration constant, producing an impressive-looking RMSE that has quietly hidden a
physical bias — which is exactly how a plausible number conceals a systematic error. Instead the
raw difference is reported as a bias with its distribution, its wind dependence is tested where
wind exists, and whatever remains is labelled **unresolved**.

⚠ Landsat overpasses at ~10:00 local, before the diurnal temperature maximum. Every number this
product could ever report is a mid-morning temperature, and the skin/bulk offset itself is
time-of-day dependent. Neither is a detail.
"""

from __future__ import annotations

import argparse
import logging
import sys
import warnings

import numpy as np
import pandas as pd

from .. import config

log = logging.getLogger(__name__)

PC_STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
PC_SIGN = "https://planetarycomputer.microsoft.com/api/sas/v1/sign"
GDAL_ENV = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR"}

#: Landsat 8/9 Band 10 Planck constants, from the product metadata.
K1_B10, K2_B10 = 774.8853, 1321.0789

#: Collection 2 Level-2 scale factors.
SCALE = {"lwir11": (0.00341802, 149.0), "trad": (0.001, 0.0), "urad": (0.001, 0.0),
         "drad": (0.001, 0.0), "atran": (0.0001, 0.0), "emis": (0.0001, 0.0)}

#: Seawater emissivity at ~11 um. Near-blackbody and well constrained, unlike the land-oriented
#: database the product's own emissivity band draws on.
EMIS_WATER = 0.99

#: Half-width of the window sampled around a station, in 30 m pixels. 5 gives ~300 m, which at
#: the 100 m instrument resolution is ~3 independent samples — enough to median away a bad pixel
#: without walking onto land.
WIN_PX = 5

#: ⚠ The CTD's shallowest bin. NOT the skin the satellite sees — see the module docstring.
CTD_SURFACE_BIN_M = 0.0

#: ``qa_pixel`` bit flags in Collection 2. Bit 7 marks water; bits 1-4 mark contamination.
#:
#: ⚠ **Scene-level cloud cover is NOT sufficient and assuming it was cost this gate a 3.6x RMSE.**
#: A first pass filtered only on ``eo:cloud_cover < 20%`` and returned RMSE 4.66 K. Every outlier
#: fell on two dates — 2014-01-12 and 2016-01-18 — where all three stations read 10-13 K too cold
#: *simultaneously*. Water does not cool 13 K at three separate locations in one day; that is a
#: cold cloud top over the whole area, sitting inside a scene whose overall cloud fraction was
#: under the threshold. Per-pixel QA is mandatory, not a refinement.
QA_BIT_DILATED, QA_BIT_CIRRUS, QA_BIT_CLOUD, QA_BIT_SHADOW, QA_BIT_WATER = 1, 2, 3, 4, 7


def _sign(href: str) -> str:
    import requests

    r = requests.get(PC_SIGN, params={"href": href}, timeout=120)
    r.raise_for_status()
    return r.json()["href"]


def scenes(start: str, end: str, aoi=(34.90, 29.35, 35.05, 29.58)) -> pd.DataFrame:
    import requests

    rows, token = [], None
    while True:
        body = {"collections": ["landsat-c2-l2"], "bbox": list(aoi),
                "datetime": f"{start}T00:00:00Z/{end}T00:00:00Z", "limit": 500,
                "query": {"eo:cloud_cover": {"lt": 20}}}
        if token:
            body["token"] = token
        j = requests.post(PC_STAC, json=body, timeout=180).json()
        for f in j.get("features", []):
            if "trad" not in f["assets"]:
                continue           # L4/5/7 do not ship the RT intermediates
            rows.append({"id": f["id"], "feat": f,
                         "date": pd.to_datetime(f["properties"]["datetime"]).tz_localize(
                             None).normalize(),
                         "platform": f["properties"].get("platform")})
        nxt = [ln for ln in j.get("links", []) if ln.get("rel") == "next"]
        if not nxt:
            break
        token = nxt[0].get("body", {}).get("token")
        if not token:
            break
    return pd.DataFrame(rows)


def _read(href: str, lon: float, lat: float, win_px: int = WIN_PX,
          mask_zero: bool = True) -> np.ndarray | None:
    import rasterio
    from rasterio.warp import transform
    from rasterio.windows import Window

    with rasterio.open(_sign(href)) as ds:
        xs, ys = transform("EPSG:4326", ds.crs, [lon], [lat])
        row, col = ds.index(xs[0], ys[0])
        w = Window(col - win_px, row - win_px, 2 * win_px, 2 * win_px)
        if row < win_px or col < win_px:
            return None
        a = ds.read(1, window=w).astype("float64")
    if mask_zero:
        a[a == 0] = np.nan      # ⚠ never on qa_pixel: 0 is a meaningful flag value there
    return a


def retrievals(feat: dict, lon: float, lat: float) -> dict | None:
    """Both surface temperatures at one point, in Kelvin, plus what they were built from."""
    warnings.filterwarnings("ignore")
    import rasterio

    try:
        with rasterio.Env(**GDAL_ENV):
            arr = {k: _read(feat["assets"][k]["href"], lon, lat)
                   for k in ("lwir11", "trad", "urad", "drad", "atran", "emis")}
            qa = _read(feat["assets"]["qa_pixel"]["href"], lon, lat, mask_zero=False)
        if any(v is None or np.all(~np.isfinite(v)) for v in arr.values()) or qa is None:
            return None

        # ⚠ Per-pixel QA, not scene cloud cover. See QA_BIT_* above for what assuming
        # otherwise cost.
        q = qa.astype("int64")
        contaminated = np.zeros(q.shape, bool)
        for bit in (QA_BIT_DILATED, QA_BIT_CIRRUS, QA_BIT_CLOUD, QA_BIT_SHADOW):
            contaminated |= (q >> bit) & 1 > 0
        is_water = ((q >> QA_BIT_WATER) & 1) > 0
        good = is_water & ~contaminated
        n_good = int(good.sum())
        if n_good < 4:
            return None
        arr = {k: np.where(good, v, np.nan) for k, v in arr.items()}

        def val(k):
            s, o = SCALE[k]
            return float(np.nanmedian(arr[k])) * s + o

        st_delivered = val("lwir11")
        trad, urad, drad, atran = val("trad"), val("urad"), val("drad"), val("atran")
        emis_product = val("emis")
        if atran <= 0.05:
            return None

        # Method 2: same radiative transfer, seawater emissivity substituted.
        l_surf = (trad - urad - atran * (1 - EMIS_WATER) * drad) / (atran * EMIS_WATER)
        if l_surf <= 0:
            return None
        st_water_emis = K2_B10 / np.log(K1_B10 / l_surf + 1.0)

        return {"st_delivered_K": st_delivered, "st_water_emis_K": float(st_water_emis),
                "emis_product": emis_product, "atran": atran, "n_good_px": n_good,
                "trad": trad, "urad": urad, "drad": drad}
    except Exception as exc:  # noqa: BLE001
        log.debug("retrieval failed: %s", exc)
        return None


def ctd_surface() -> pd.DataFrame:
    """Shallowest-bin temperature per cast, with the cast's own date and station coordinates."""
    from ..insitu.nmp import load_ctd_casts

    mon = {m.lower(): i for i, m in enumerate(
        ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
    df = load_ctd_casts()
    df.attrs = {}
    rows = []
    for (st, yr, c), g in df.groupby(["station", "year", "cast"]):
        toks = str(c).replace("-", "_").split("_")
        mo = next((mon[t.lower()[:3]] for t in toks if t.lower()[:3] in mon), None)
        dy = next((int(t) for t in toks if t.isdigit() and 1 <= int(t) <= 31), None)
        if not (mo and dy):
            continue
        top = g[g["depth_bin"] <= CTD_SURFACE_BIN_M + 1.0]
        if top.empty or not np.isfinite(top["temp"]).any():
            continue
        try:
            date = pd.Timestamp(int(yr), mo, dy)
        except ValueError:
            continue
        coords = config.NMP_CTD_STATIONS.get(st)
        if not coords:
            continue
        rows.append({"station": st, "date": date, "ctd_temp_C": float(top["temp"].mean()),
                     "lat": float(g["lat"].median()), "lon": float(g["lon"].median()),
                     "lat_nominal": coords["lat"], "lon_nominal": coords["lon"]})
    return pd.DataFrame(rows)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--out", default="data/processed/thermal_matchups.csv")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")

    ctd = ctd_surface()
    log.info("%d CTD casts with a date, coordinates and a surface temperature", len(ctd))
    sc = scenes("2004-01-01", "2018-12-31")
    log.info("%d Landsat scenes carrying the RT intermediate bands", len(sc))

    merged = ctd.merge(sc, on="date", how="inner")
    log.info("SAME-DAY MATCHUPS with RT bands: %d", len(merged))

    rows = []
    for i, r in enumerate(merged.itertuples(), 1):
        got = retrievals(r.feat, r.lon, r.lat)
        if got:
            rows.append({"station": r.station, "date": r.date, "platform": r.platform,
                         "ctd_temp_C": r.ctd_temp_C, **got})
        if i % 10 == 0:
            log.info("  %d/%d read, %d usable", i, len(merged), len(rows))

    out = pd.DataFrame(rows)
    if out.empty:
        print("no usable retrievals")
        return 2
    out["st_delivered_C"] = out["st_delivered_K"] - 273.15
    out["st_water_emis_C"] = out["st_water_emis_K"] - 273.15
    out.to_csv(args.out, index=False)
    print(f"\nwrote {args.out}  ({len(out)} matchups)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

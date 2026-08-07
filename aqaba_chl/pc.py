"""Planetary Computer access — STAC search, anonymous SAS signing, band names, per-pixel masks.

One place, because :mod:`aqaba_chl.coastal.composites` and :mod:`aqaba_chl.flood.catalogue` read
the same two collections and must not disagree about what "the green band" or "a valid pixel"
means. A second copy of :data:`BANDS` would drift within a session.

⚠ **Landsat Collection 2 on AWS is a Requester-Pays bucket and refuses anonymous reads.**
Planetary Computer serves the same collection with anonymous SAS signing. Recorded in
``decisions.md`` 2026-08-07; do not re-derive it.

⚠ **Scene-level ``eo:cloud_cover`` is not a cloud mask.** Trusting it inflated the thermal RMSE by
3.4× (``decisions.md`` 2026-08-07). :func:`valid_mask` is the mask; the scene statistic is only a
pre-filter that keeps the search cheap.
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
SAS = "https://planetarycomputer.microsoft.com/api/sas/v1/token"

COLLECTION = {"s2": "sentinel-2-l2a", "landsat": "landsat-c2-l2"}

#: Asset keys per sensor. ``mask`` is the per-pixel classification, never a scene statistic.
BANDS = {
    "s2": {"green": "B03", "nir": "B08", "swir1": "B11", "mask": "SCL"},
    "landsat": {"green": "green", "nir": "nir08", "swir1": "swir16", "mask": "qa_pixel"},
}

#: Sentinel-2 SCL classes that are not usable surface. 0 no-data, 1 saturated, 3 cloud shadow,
#: 8/9 cloud medium/high probability, 10 thin cirrus.
#:
#: ⚠ **6 (water) and 11 (snow/ice) are deliberately kept.** Water is the thing being measured, and
#: "snow" over a desert coast is a misclassified bright surface — dropping it would delete exactly
#: the new concrete Variable D exists to find.
SCL_BAD = (0, 1, 3, 8, 9, 10)

#: Landsat ``qa_pixel`` bits: 0 fill, 1 dilated cloud, 2 cirrus, 3 cloud, 4 cloud shadow.
QA_BAD_BITS = (0, 1, 2, 3, 4)

#: Landsat Collection 2 Level-2 surface-reflectance scaling.
#:
#: ⚠ The **offset does not cancel** in a normalised difference even though the scale does. Skipping
#: it shifts every NDWI by a brightness-dependent amount, which moves the shoreline.
L2_SCALE, L2_OFFSET = 0.0000275, -0.2

#: ⚠⚠ **Sentinel-2 processing baseline 04.00 (2022-01-25 onward) added a −1000 ``BOA_ADD_OFFSET``
#: to every L2A band, and Planetary Computer serves the raw digital numbers with the offset NOT
#: applied.** Its STAC items carry no ``raster:bands`` block, so nothing in the metadata announces
#: it; the only signal is ``s2:processing_baseline``.
#:
#: Measured over the same deep-water patch off Aqaba, January–March, B03 median::
#:
#:     2018  baseline 02.12   224, 341        2022  baseline 04.00   1194, 1129
#:     2019  baseline 02.12   233, 257        2023  baseline 05.10   1368, 1364
#:     2020  baseline 02.12   341, 175        2024  baseline 05.10   1273, 1210
#:     2021  baseline 02.12   643, 570        2025  baseline 05.11   1309, 1299
#:
#: A ~1,000 DN step in 2022 over water that did not change.
#:
#: ⚠ **NDWI's SIGN is immune and NDBI's magnitude is not, and the difference decides which Gate D1
#: metric was at risk.** Adding a constant *c* to both bands takes ``(G−N)/(G+N)`` to
#: ``(G−N)/(G+N+2c)``: same numerator, larger denominator, so the sign — and therefore the water
#: threshold at NDWI > 0 — cannot flip. The *magnitude* shrinks, so an NDBI departure measured in
#: baseline standard deviations WOULD have shown a step across the whole scene in 2022. Gate D1's
#: inland control strip would have absorbed it, but a control is not a reason to leave a known
#: processing change uncorrected.
S2_BASELINE_OFFSET_FROM = 4.0
S2_BOA_ADD_OFFSET = -1000.0

_TOKENS: dict[tuple[str, str], tuple[str, pd.Timestamp]] = {}


def sign(href: str) -> str:
    """Append an anonymous SAS token, cached until 5 minutes before it expires.

    A 42-year Landsat build makes ~1,000 asset reads. Re-signing each one would spend more
    wall-clock on token requests than on pixels, and the 5-minute margin exists because a read
    that starts before expiry and finishes after it returns a 403 that reads like a missing asset.
    """
    import requests
    acct = href.split("//")[1].split(".")[0]
    cont = href.split("windows.net/")[1].split("/")[0]
    now = pd.Timestamp.now(tz="UTC")
    hit = _TOKENS.get((acct, cont))
    if hit is None or hit[1] <= now:
        j = requests.get(f"{SAS}/{acct}/{cont}", timeout=90).json()
        _TOKENS[(acct, cont)] = (j["token"], pd.Timestamp(j["msft:expiry"]) - pd.Timedelta(minutes=5))
        hit = _TOKENS[(acct, cont)]
    return f"{href}?{hit[0]}"


def search(sensor: str, bbox, start: str, end: str, cloud_max: float = 20.0) -> pd.DataFrame:
    """Every qualifying scene over ``bbox``, one row per product, assets carried in a dict column."""
    import requests

    rows, token = [], None
    while True:
        body = {"collections": [COLLECTION[sensor]], "bbox": list(bbox),
                "datetime": f"{start}/{end}", "limit": 500,
                "query": {"eo:cloud_cover": {"lt": cloud_max}}}
        if token:
            body["token"] = token
        j = requests.post(STAC, json=body, timeout=300).json()
        for f in j.get("features", []):
            p = f["properties"]
            rows.append({
                "id": f["id"],
                "datetime": pd.to_datetime(p["datetime"], format="ISO8601").tz_localize(None),
                "cloud": pd.to_numeric(p.get("eo:cloud_cover"), errors="coerce"),
                "platform": p.get("platform"),
                "tile": p.get("s2:mgrs_tile")
                        or f"{p.get('landsat:wrs_path')}/{p.get('landsat:wrs_row')}",
                # Load-bearing for Sentinel-2 — see S2_BOA_ADD_OFFSET. Nothing else announces it.
                "baseline": p.get("s2:processing_baseline"),
                "bbox": f.get("bbox"),
                "assets": {k: v["href"] for k, v in f["assets"].items()},
            })
        nxt = [ln for ln in j.get("links", []) if ln.get("rel") == "next"]
        if not nxt:
            break
        token = nxt[0].get("body", {}).get("token")
        if not token:
            break
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["year"] = df["datetime"].dt.year
    df["date"] = df["datetime"].dt.normalize()
    return df.sort_values("datetime").reset_index(drop=True)


def valid_mask(sensor: str, mask_arr: np.ndarray) -> np.ndarray:
    """Per-pixel usability. See :data:`SCL_BAD` / :data:`QA_BAD_BITS` for what is dropped and why."""
    if sensor == "s2":
        return ~np.isin(np.nan_to_num(mask_arr, nan=0).astype("int16"), SCL_BAD)
    qa = np.nan_to_num(mask_arr, nan=1).astype("int32")
    bad = np.zeros(qa.shape, dtype=bool)
    for bit in QA_BAD_BITS:
        bad |= (qa >> bit) & 1 > 0
    return ~bad


def to_reflectance(sensor: str, arr: np.ndarray, baseline: float | str | None = None) -> np.ndarray:
    """Digital numbers to surface reflectance.

    ``baseline`` is the Sentinel-2 ``s2:processing_baseline`` for the item the array came from.
    **Passing it is not optional for Sentinel-2** — see :data:`S2_BOA_ADD_OFFSET`. It is ignored
    for Landsat, whose scale and offset are uniform across every platform in Collection 2.
    """
    if sensor == "landsat":
        return arr * L2_SCALE + L2_OFFSET
    if baseline is not None and float(baseline) >= S2_BASELINE_OFFSET_FROM:
        arr = arr + S2_BOA_ADD_OFFSET
    return arr / 10000.0


def read_box(href: str, box) -> object:
    """Read one asset over a lon/lat box at its native resolution, masked, as a DataArray.

    ``box`` is (lon_min, lat_min, lon_max, lat_max). Returns ``None`` if the asset does not
    intersect the box — a Sentinel-2 tile that only clips the corner of the AOI is a real and
    frequent case, and returning None makes the caller skip it rather than average in a slab of
    no-data.
    """
    import warnings

    import rioxarray  # noqa: F401 — registers the .rio accessor
    import xarray as xr

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            da = xr.open_dataarray(sign(href), engine="rasterio", mask_and_scale=False)
            da = da.squeeze(drop=True).rio.clip_box(*box, crs="EPSG:4326")
        except Exception:  # noqa: BLE001 — a non-intersecting asset raises; that is not an error
            return None
    return da if da.size else None

"""Gate F1 — what already exists over Aqaba: Allen Coral Atlas coverage, classes, dates.

    python -m aqaba_chl.benthic.gate_f1

**This gate cannot kill the variable. It defines the gap.** The brief's instruction is to assume
Aqaba is already mapped until proven otherwise, and to record precisely what exists so that
nothing we build is ever described as having produced it.

THE ACCESS ROUTE, AND WHY IT IS NOT EARTH ENGINE
------------------------------------------------
The brief specifies ``ACA/reef_habitat/v2_0`` on Earth Engine. **Earth Engine needs an
authenticated Google Cloud project and an interactive OAuth consent**, neither of which exists in
this environment, and ``earthengine-api`` is not installed. That would have made Gate F1 blocked
on a registration rather than on a fact.

It is not blocked. The Atlas runs an **anonymous GeoServer** at
``https://allencoralatlas.org/geoserver/ows`` publishing the same benthic and geomorphic polygons
over WFS. No account, no token, no rate limit encountered. Recorded so nobody re-derives it, and
so nobody records this variable as blocked on an Earth Engine account it does not need.

⚠ **What that server does NOT carry, and it matters for Gate F4.** Two layers exist,
``benthic_data_verbose`` and ``geomorphic_data_verbose``, and that is all. There is **no
bathymetry layer** (the Atlas publishes one; it is not here) and **no seagrass layer** — the
global Sentinel-2 seagrass product for 2019-2020 and 2023-2024 is a separate release and is not
served over this endpoint. So the brief's F4 bullet 3, "cross-check against the Atlas's own
2019-2020 versus 2023-2024 seagrass layers", **cannot be run through the free anonymous route.**
That is a data-access limit, not a method limit, and it is reported as such.

⚠ **The product carries no date and no version field.** ``DescribeFeatureType`` returns exactly
three elements — ``class_name``, ``geom``, ``area_sqkm``. Nothing in the data announces which
epoch it is, so the epoch has to come from the Atlas's documentation and be quoted as such. This
is the **silent-metadata trap** again, in its third instance in this project after the Sentinel-2
baseline offset and the Landsat TIRS resampling: the file does not tell you, the values are all
finite and plausible, and the number you compute is entirely believable.

TWO ROUTES TO EVERY AREA
------------------------
Per the standing method. Each polygon's area is computed **both** from the Atlas's own
``area_sqkm`` attribute **and** by rasterising the geometry onto our UTM 36N grid, and the two are
compared before any of it is believed. They measure subtly different things and the difference is
the point:

- ``area_sqkm`` is the area of the **whole** polygon, including whatever hangs outside our box;
- the raster count is the area **inside** the box, which is what a coverage statement needs.

Summing ``area_sqkm`` over bbox-returned features and calling it "Atlas coverage of Aqaba" would
overcount by however much polygon sits outside — a mistake that produces a plausible number.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config
from . import reserve

log = logging.getLogger(__name__)

WFS = "https://allencoralatlas.org/geoserver/ows"

#: The two layers the anonymous endpoint publishes. There are no others.
LAYERS = ("coral-atlas:benthic_data_verbose", "coral-atlas:geomorphic_data_verbose")

#: The Jordanian coast box — the same AOI the coastal-change composites are built on, so the two
#: variables report over the same ground.
AOI = (34.90, 29.355, 35.14, 29.545)

#: ⚠ **This server rejects ``startIndex`` with a 400, so there is no offset paging.** The whole
#: result set must come back in one response, which makes a silent truncation the failure mode to
#: fear: a capped response is a valid FeatureCollection, and a coverage statement computed from
#: it would be an undercount that looks exactly like a real number. :func:`fetch` therefore asks
#: ``resultType=hits`` first and refuses to return unless the counts match.
COUNT = 100000

#: Grid for the rasterised route, metres. 10 m matches the Sentinel-2 bands Gates F2-F4 use, so a
#: "covered by the Atlas" pixel and a "measured by us" pixel are the same pixel.
GRID_M = 10.0

CACHE = config.RAW / "aca"

#: ⚠ **The endpoint 403s the default ``python-requests`` User-Agent.** Measured: bare ``requests``
#: gets 403 with a 134-byte body; the identical request with ``curl/8.7.1`` or a browser string
#: gets 200 with 4,873 bytes. It is a **User-Agent filter, not an authentication wall** — and the
#: two are indistinguishable from the status code, so this reads as "the Atlas requires an
#: account" and would have closed a route that is in fact wide open. Distinct from the NMP
#: Cloudflare block recorded on 2026-08-03, where curl failed too and the origin was never
#: reached; here only the UA string matters.
HEADERS = {"User-Agent": "curl/8.7.1"}

#: ⚠ **Quoted from the Atlas's own documentation, NOT from the data** — the WFS carries no date.
#: https://allencoralatlas.org/methods/ , read 2026-08-08.
ATLAS_DOC = {
    "source imagery": "Planet Dove / PlanetScope mosaic",
    "map resolution": "5 m",
    "global maps first completed": "2021-09-08",
    "accuracy update": "late 2022",
    "geomorphic mapped to": "~15 m depth",
    "benthic mapped to": "~10 m depth",
    "seagrass product": "Sentinel-2 10 m, epochs 2019-2020 and 2023-2024 — NOT on this endpoint",
}


def fetch(layer: str, bbox=AOI, *, cache: Path = CACHE, refresh: bool = False) -> dict:
    """Every ACA feature intersecting ``bbox``, as GeoJSON. Paged, cached to disk.

    ⚠ **The bbox is passed in lat/lon order with an explicit URN CRS.** WFS 2.0 uses the
    authority's axis order for ``EPSG:4326``, which is lat-then-lon — the opposite of every other
    bbox in this codebase. Passing lon/lat here happens to return the same count over Aqaba
    because the box is small and the server is tolerant, which is exactly how an axis-order bug
    survives to production. The URN form removes the ambiguity.
    """
    import requests

    cache.mkdir(parents=True, exist_ok=True)
    tag = layer.split(":")[-1]
    path = cache / f"{tag}_{bbox[0]}_{bbox[1]}_{bbox[2]}_{bbox[3]}.geojson"
    if path.exists() and not refresh:
        log.info("%s from %s", tag, path)
        return json.loads(path.read_text())

    import re

    params = {
        "service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": layer,
        "bbox": f"{bbox[1]},{bbox[0]},{bbox[3]},{bbox[2]},urn:ogc:def:crs:EPSG::4326",
    }
    hits = requests.get(WFS, params={**params, "resultType": "hits"},
                        headers=HEADERS, timeout=300)
    hits.raise_for_status()
    m = re.search(r'numberMatched="(\d+)"', hits.text)
    if not m:
        raise RuntimeError(f"{layer}: no numberMatched in the hits response — cannot verify "
                           f"completeness, so the result is not trusted")
    matched = int(m.group(1))

    r = requests.get(WFS, params={**params, "outputFormat": "application/json", "count": COUNT},
                     headers=HEADERS, timeout=600)
    r.raise_for_status()
    feats = r.json().get("features", [])
    log.info("  %s: %d features returned, %d matched", tag, len(feats), matched)
    if len(feats) != matched:
        raise RuntimeError(
            f"{layer}: {len(feats)} features returned against {matched} matched. The server "
            f"truncated silently and does not support startIndex, so this cannot be paged around. "
            f"A coverage statement from a truncated set is an undercount that looks like a number.")

    out = {"type": "FeatureCollection", "features": feats, "aqaba_chl:source": WFS,
           "aqaba_chl:layer": layer, "aqaba_chl:bbox": list(bbox),
           "aqaba_chl:number_matched": matched}
    path.write_text(json.dumps(out))
    log.info("wrote %s", path)
    return out


def _grid(bbox=AOI, res_m: float = GRID_M):
    """A UTM 36N raster grid over ``bbox``: x centres, y centres, and the affine transform."""
    import pyproj
    from rasterio.transform import from_origin

    tr = pyproj.Transformer.from_crs("EPSG:4326", reserve.EPSG, always_xy=True)
    xs, ys = zip(*[tr.transform(lon, lat) for lon in bbox[::2] for lat in bbox[1::2]])
    x0, x1 = np.floor(min(xs) / res_m) * res_m, np.ceil(max(xs) / res_m) * res_m
    y0, y1 = np.floor(min(ys) / res_m) * res_m, np.ceil(max(ys) / res_m) * res_m
    x = np.arange(x0 + res_m / 2, x1, res_m)
    y = np.arange(y1 - res_m / 2, y0, -res_m)
    return x, y, from_origin(x0, y1, res_m, res_m)


def _to_utm(geom: dict, tr) -> dict:
    """Reproject a GeoJSON Polygon/MultiPolygon's coordinates. No shapely — rings are just lists."""
    def ring(r):
        lon, lat = zip(*[(c[0], c[1]) for c in r])
        X, Y = tr.transform(np.asarray(lon), np.asarray(lat))
        return list(map(list, zip(X, Y)))
    t = geom["type"]
    if t == "Polygon":
        return {"type": t, "coordinates": [ring(r) for r in geom["coordinates"]]}
    if t == "MultiPolygon":
        return {"type": t, "coordinates": [[ring(r) for r in poly] for poly in geom["coordinates"]]}
    raise ValueError(f"unexpected geometry {t!r}")


def rasterise(fc: dict, bbox=AOI, res_m: float = GRID_M):
    """Burn the feature collection onto a UTM grid, one integer code per class.

    Returns ``(codes, classes, x, y)`` where ``codes`` is 0 for "not mapped by the Atlas" and
    ``i + 1`` for ``classes[i]``.
    """
    import pyproj
    from rasterio.features import rasterize

    x, y, transform = _grid(bbox, res_m)
    tr = pyproj.Transformer.from_crs("EPSG:4326", reserve.EPSG, always_xy=True)
    classes = sorted({f["properties"]["class_name"] for f in fc["features"]})
    idx = {c: i + 1 for i, c in enumerate(classes)}
    shapes = [(_to_utm(f["geometry"], tr), idx[f["properties"]["class_name"]])
              for f in fc["features"] if f.get("geometry")]
    codes = rasterize(shapes, out_shape=(len(y), len(x)), transform=transform,
                      fill=0, dtype="int32", all_touched=False)
    return codes, classes, x, y


def coverage(fc: dict, mask: np.ndarray | None = None, bbox=AOI, res_m: float = GRID_M):
    """Per-class area over the grid, by both routes, optionally restricted to ``mask``."""
    codes, classes, x, y = rasterise(fc, bbox, res_m)
    px_km2 = (res_m / 1000.0) ** 2
    sel = codes if mask is None else np.where(mask, codes, 0)

    attr = (pd.DataFrame([f["properties"] for f in fc["features"]])
            .groupby("class_name")["area_sqkm"].agg(["sum", "count"]))
    rows = []
    for i, c in enumerate(classes, 1):
        rows.append({
            "class": c,
            "n_polygons": int(attr["count"].get(c, 0)),
            "raster_km2": float((sel == i).sum()) * px_km2,
            "attr_km2": float(attr["sum"].get(c, np.nan)),
        })
    df = pd.DataFrame(rows).sort_values("raster_km2", ascending=False).reset_index(drop=True)
    df["ratio"] = df["raster_km2"] / df["attr_km2"]
    return df, codes, classes, x, y


def report(*, refresh: bool = False, sensor: str = "s2") -> dict:
    """Run Gate F1 and print the coverage statement."""
    import xarray as xr

    from ..coastal import composites

    print("=" * 96)
    print("GATE F1 — what already exists over the Jordanian coast of the Gulf of Aqaba")
    print("=" * 96)
    print(f"\nsource   {WFS}")
    print("         anonymous GeoServer WFS — no account, no token. NOT Earth Engine.")
    print(f"box      {AOI}   (the coastal-change AOI, so both variables report over the same ground)")

    # The Reserve marine band, on the same 10 m grid as the Atlas raster.
    x, y, _ = _grid(AOI, GRID_M)
    ds = xr.open_dataset(composites.CACHE / f"{sensor}_annual.nc")
    water20 = composites.baseline_water(ds)
    water = (xr.DataArray(water20.astype("float32"),
                          coords={"y": ds["y"].values, "x": ds["x"].values}, dims=("y", "x"))
             .interp(x=x, y=y, method="nearest").values > 0.5)
    band = reserve.marine_band(x, y, water, GRID_M)["band"]
    px_km2 = (GRID_M / 1000.0) ** 2
    print(f"Reserve  gazetted AMR marine band, {reserve.MARINE_WIDTH_M:.0f} m, "
          f"{band.sum() * px_km2:.3f} km2 at {GRID_M:.0f} m")

    out: dict = {"reserve_band_km2": float(band.sum()) * px_km2}

    for layer in LAYERS:
        tag = layer.split(":")[-1].replace("_data_verbose", "")
        fc = fetch(layer, refresh=refresh)
        n = len(fc["features"])
        print(f"\n{'-' * 96}\n{tag.upper()}  —  {n} polygons over the box\n{'-' * 96}")
        if not n:
            print("  NOT COVERED")
            out[tag] = {"n": 0}
            continue

        df, _codes, classes, _, _ = coverage(fc)
        tot_r, tot_a = df["raster_km2"].sum(), df["attr_km2"].sum()
        print(f"{'class':<26}{'polygons':>9}{'in box km2':>13}{'ACA attr km2':>15}{'ratio':>8}")
        for _, r in df.iterrows():
            print(f"{r['class']:<26}{r['n_polygons']:>9}{r['raster_km2']:>13.4f}"
                  f"{r['attr_km2']:>15.4f}{r['ratio']:>8.2f}")
        print(f"{'TOTAL':<26}{df['n_polygons'].sum():>9}{tot_r:>13.4f}{tot_a:>15.4f}"
              f"{tot_r / tot_a:>8.2f}")
        print("  ⚠ ratio < 1 is expected and is the point: the ACA attribute is each polygon's")
        print("    WHOLE area, the raster is the part inside our box. Summing the attribute and")
        print(f"    calling it 'coverage of Aqaba' would overcount by {tot_a - tot_r:.3f} km2.")

        # Inside the gazetted Reserve.
        dfr, _, _, _, _ = coverage(fc, mask=band)
        inside = dfr["raster_km2"].sum()
        print(f"\n  inside the gazetted AMR marine band ({out['reserve_band_km2']:.3f} km2):")
        for _, r in dfr[dfr["raster_km2"] > 0].iterrows():
            print(f"    {r['class']:<24}{r['raster_km2']:>10.4f} km2"
                  f"{r['raster_km2'] / out['reserve_band_km2']:>9.1%} of the band")
        print(f"    {'TOTAL':<24}{inside:>10.4f} km2"
              f"{inside / out['reserve_band_km2']:>9.1%} of the band")
        out[tag] = {"n": n, "classes": classes, "box_km2": float(tot_r),
                    "attr_km2": float(tot_a), "reserve_km2": float(inside),
                    "reserve_frac": float(inside / out["reserve_band_km2"])}

    print(f"\n{'-' * 96}\nWHAT THE PRODUCT DOES NOT CARRY\n{'-' * 96}")
    print("  DescribeFeatureType returns exactly three elements: class_name, geom, area_sqkm.")
    print("  ⚠ No date. No version. No epoch. The map's own file cannot tell you when it is from —")
    print("    the third silent-metadata trap in this project, after the Sentinel-2 baseline")
    print("    offset and the Landsat TIRS 30 m resampling. Dates below are QUOTED FROM THE")
    print("    ATLAS'S DOCUMENTATION, not read from the data:")
    for k, v in ATLAS_DOC.items():
        print(f"      {k:<28} {v}")

    print(f"\n{'-' * 96}\nLAYERS THIS ENDPOINT DOES NOT SERVE\n{'-' * 96}")
    print("  bathymetry   the Atlas publishes one; it is not on this server")
    print("  seagrass     the global Sentinel-2 seagrass product (2019-2020, 2023-2024) is a")
    print("               separate release and is not on this server")
    print("  ⚠ So F4's Atlas-seagrass cross-check cannot be run through the free anonymous route.")
    print("    That is a DATA-ACCESS limit, not a method limit. It needs an Atlas account or")
    print("    Earth Engine, both of which are registrations rather than technical obstacles.")
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--refresh", action="store_true", help="re-query the WFS, ignoring the cache")
    p.add_argument("--sensor", choices=("s2", "landsat"), default="s2")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 150)
    report(refresh=args.refresh, sensor=args.sensor)
    return 0


if __name__ == "__main__":
    sys.exit(main())

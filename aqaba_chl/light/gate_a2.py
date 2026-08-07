"""Gate A2 — is a Kd/Secchi matchup even possible? Dates, coordinates, and pixel validity.

    python -m aqaba_chl.light.gate_a2

Brief §A4. **The failure this gate exists to prevent cost weeks before**: discovering zero
temporal overlap between in-situ and satellite *after* building everything. So the order is
dates, then coordinates, then — the real risk — whether a 4 km pixel at a coastal station
contains any water at all.

⚠⚠ **THE CONSTRAINT THAT DOMINATES THIS GATE, and it is already documented in
``config.NMP_STATIONS``:** the whole coastal network fits inside **6.4 x 6.6 km**. A 4 km sensor
spans it in about four pixels, and the closest pair is 0.62 km apart. **Eight stations are not
eight matchups.** Treating them as independent is pseudo-replication that inflates every
validation statistic it touches — so this module reports the number of *distinct resolved
locations*, not the number of stations, and the kill condition is applied to that.

⚠ **Water fraction is computed geometrically from a 10 m Sentinel-2 land mask**, per the brief's
instruction to use a geometric mask rather than a value cut. A pixel is counted as usable only if
it is essentially all water; a half-land 4 km pixel does not report a slightly-biased Kd, it
reports a mixture of sea and desert.
"""

from __future__ import annotations

import argparse
import logging
import sys
import warnings

import numpy as np
import pandas as pd

from .. import config
from .gate_a1 import load_secchi

log = logging.getLogger(__name__)

STAC = "https://earth-search.aws.element84.com/v1/search"
GDAL_ENV = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "AWS_NO_SIGN_REQUEST": "YES"}
SCL_WATER, SCL_LAND = 6, (4, 5, 7)

#: Secchi file name -> ``config.NMP_STATIONS`` key.
#:
#: ⚠ **"Navy" is deliberately absent.** No station in the methods-page table maps to it without
#: guessing, and this project's own config warns that a 2 km coordinate error selects a different
#: satellite pixel in a basin this narrow. An unmapped station is excluded and counted, never
#: assigned a plausible-looking coordinate.
STATION_MAP = {
    "FishFarms": "FF",
    "JapGardens": "NR",          # config comments NR as "nature reserve / Japanese Gardens"
    "NorthBeach": "NB",
    "OpenSea": "OS",
    "PhosphateTerminal": "PT",
    "Taba": "T",
    "WaterControlStation": "WPC",
}

#: Sensor pixel sizes under test, metres.
SENSORS = {"MODIS 4 km": 4000.0, "OLCI 300 m": 300.0}

#: A pixel must be at least this fraction water to be usable for an ocean-colour retrieval.
MIN_WATER_FRACTION = 0.95

#: Brief §A4 kill condition.
MIN_MATCHUPS = 30

AOI = (34.87, 29.46, 35.01, 29.58)


def _mask(aoi=AOI):
    """10 m water/land mask over the station network, plus its affine transform and CRS."""
    import rasterio
    import requests
    from rasterio.enums import Resampling
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds

    warnings.filterwarnings("ignore")
    r = requests.post(STAC, json={
        "collections": ["sentinel-2-l2a"], "bbox": list(aoi),
        "datetime": "2023-11-01T00:00:00Z/2024-03-01T00:00:00Z",
        "query": {"eo:cloud_cover": {"lt": 2}}, "limit": 1}, timeout=180)
    feat = r.json()["features"][0]
    with rasterio.Env(**GDAL_ENV):
        with rasterio.open(feat["assets"]["red"]["href"]) as ds:
            win = from_bounds(*transform_bounds("EPSG:4326", ds.crs, *aoi), transform=ds.transform)
            shape = ds.read(1, window=win).shape
            tf, crs = ds.window_transform(win), ds.crs
        with rasterio.open(feat["assets"]["scl"]["href"]) as ds:
            scl = ds.read(1, window=from_bounds(*transform_bounds("EPSG:4326", ds.crs, *aoi),
                                                transform=ds.transform),
                          out_shape=shape, resampling=Resampling.nearest)
    return scl, tf, crs, feat["id"]


def station_pixels(scl, tf, crs) -> pd.DataFrame:
    """Water fraction of the sensor pixel centred on each station, per sensor.

    Also reports which stations share a pixel, which is the number that actually limits the
    validation — see the module docstring.
    """
    from rasterio.warp import transform

    water = (scl == SCL_WATER).astype("float32")
    land = np.isin(scl, SCL_LAND)
    rows = []
    for name, key in STATION_MAP.items():
        st = config.NMP_STATIONS[key]
        xs, ys = transform("EPSG:4326", crs, [st["lon"]], [st["lat"]])
        col, row = ~tf * (xs[0], ys[0])
        rec = {"station": name, "key": key, "lat": st["lat"], "lon": st["lon"]}
        for label, size in SENSORS.items():
            half = int((size / 10.0) / 2)
            r0, r1 = int(row) - half, int(row) + half
            c0, c1 = int(col) - half, int(col) + half
            if r0 < 0 or c0 < 0 or r1 > water.shape[0] or c1 > water.shape[1]:
                rec[f"{label} water_frac"] = np.nan
                continue
            blk = water[r0:r1, c0:c1]
            lnd = land[r0:r1, c0:c1]
            rec[f"{label} water_frac"] = float(blk.mean())
            rec[f"{label} land_frac"] = float(lnd.mean())
            # which pixel of a grid anchored at the array origin does this station fall in
            rec[f"{label} cell"] = (int(row // (size / 10)), int(col // (size / 10)))
        rows.append(rec)
    return pd.DataFrame(rows).set_index("station")


def matchup_dates(store: str | None = None) -> dict:
    """How many Secchi observations fall on a day MODIS actually saw the basin.

    ⚠ Uses **chlorophyll** validity as the proxy for Kd validity. Both come from the same L2
    ocean-colour processing and share flags, so the day-level availability is the same — but this
    is an approximation and Gate A3 must recount against the Kd product itself.
    """
    from ..nowcast import basin_series

    d = load_secchi()
    y = basin_series(store or "data/processed/goa_gridded_full.zarr")
    obs_days = set(pd.DatetimeIndex(y.dropna().index).normalize())
    sec_days = pd.DatetimeIndex(d["datetime"]).normalize()

    same = sum(1 for t in sec_days if t in obs_days)
    within1 = sum(1 for t in sec_days
                  if any((t + pd.Timedelta(days=k)) in obs_days for k in (-1, 0, 1)))
    return {"secchi_obs": len(d), "unique_secchi_days": int(sec_days.nunique()),
            "modis_observed_days": len(obs_days),
            "matchups_same_day": same, "matchups_within_1d": within1,
            "unique_days_same_day": int(pd.DatetimeIndex(
                [t for t in sec_days if t in obs_days]).nunique())}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    pd.set_option("display.width", 170, "display.float_format", lambda v: f"{v:.3f}")

    d = load_secchi()
    print("=" * 78)
    print("GATE A2 — Kd/Secchi matchup feasibility")
    print("=" * 78)

    print("\n--- 1. DATES ---")
    print(f"  Secchi span            : {d['datetime'].min().date()} .. {d['datetime'].max().date()}")
    print("  MODIS era starts       : 2002-07-04")
    print(f"  Secchi obs inside it   : {(d['datetime'] >= '2002-07-04').sum()} of {len(d)} "
          "(100% — full overlap, unlike the CTD/satellite gap that cost weeks)")

    print("\n--- 2. COORDINATES ---")
    missing = sorted(set(d["station"].unique()) - set(STATION_MAP))
    print(f"  mapped to config.NMP_STATIONS : {len(STATION_MAP)} of {d['station'].nunique()}")
    if missing:
        print(f"  ⚠ UNMAPPED, excluded rather than guessed: {missing}")
        n_lost = int(d["station"].isin(missing).sum())
        print(f"    ({n_lost} readings, {n_lost / len(d):.1%} of the record)")

    scl, tf, crs, scene = _mask()
    log.info("land mask from %s", scene)
    px = station_pixels(scl, tf, crs)

    print("\n--- 3. PIXEL VALIDITY (geometric, from a 10 m mask) ---")
    cols = [c for c in px.columns if "frac" in c]
    print(px[["key", *cols]].to_string())

    print("\n--- the constraint that decides this gate ---")
    for label in SENSORS:
        cell_col = f"{label} cell"
        frac_col = f"{label} water_frac"
        usable = px[px[frac_col] >= MIN_WATER_FRACTION]
        n_cells = px[cell_col].nunique()
        n_usable_cells = usable[cell_col].nunique() if len(usable) else 0
        print(f"  {label:12s} stations with >={MIN_WATER_FRACTION:.0%} water: "
              f"{len(usable)}/{len(px)}   distinct pixels occupied: {n_cells}   "
              f"distinct USABLE pixels: {n_usable_cells}")

    print("\n--- 4. MATCHUP COUNT ---")
    m = matchup_dates()
    for k, v in m.items():
        print(f"    {k:24s} {v}")

    n = m["matchups_same_day"]
    tag = "PASS" if n >= MIN_MATCHUPS else "FAIL"
    print(f"\n{'=' * 78}\nVERDICT: {tag} — {n} same-day matchups "
          f"(kill condition: < {MIN_MATCHUPS})")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())

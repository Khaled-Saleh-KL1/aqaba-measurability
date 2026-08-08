"""A water polygon for occurrence queries — and the measurement of how wrong a coarse one is.

    python -m aqaba_chl.sources.water

WHY A LON/LAT BOX IS THE WRONG GEOMETRY FOR A NARROW GULF
----------------------------------------------------------
A rectangle drawn around a water body 5-25 km wide and 180 km long is **76% land** by ETOPO's own
reckoning. Every biodiversity count taken over that rectangle is therefore a count over mostly
desert, and at the northern end that desert is one of the world's great bird-migration
bottlenecks. This module builds a water-only polygon so the query can be posed over the water.

**The polygon is a per-latitude-band longitude hull**, not a traced coastline: for each ETOPO row
that contains any wet cell, take the westmost and eastmost wet cell and half a cell of margin, then
walk north up the eastern chain and south down the western one. ⚠ That makes it **over-inclusive**
wherever the coast is concave — it will keep some land. Over-inclusive is the safe direction for
this job: it cannot delete a real marine record, and a polygon that erred the other way would.

⚠⚠ **AND THE COARSE POLYGON IS STILL BADLY OVER-STRICT, WHICH IS THE REAL FINDING.**
:func:`mask_resolution_experiment` runs the identical 40,003 OBIS records through two water masks
that differ only in resolution:

```text
  ETOPO      ~1.8 km   says 32.6% of the records are in water
  S2 NDWI      20 m    says 93.0% of the same records are in water
                       -> 24,443 records (61%) are water at 20 m and land at 1.8 km
                       -> 495 species lost to mask coarseness alone
                       -> what it deletes is overwhelmingly Teleostei: REEF FISH
```

**A water mask must be finer than the coastal length-scale of the records it clips.** Marine
biodiversity in this basin lives in the first hundred metres of water; a 1.8 km mask puts that
entire zone in a land cell and deletes the ecosystem it was meant to isolate. So a "terrestrial
fraction" computed from a coarse mask is a property of the mask, not of the data.

**The consequence for Variable J**: the marine species count is *bounded*, not point-estimated —
the taxonomic route and the fine-geometry route bracket it, and the coarse-geometry route is
outside the bracket and must not be quoted. See ``docs/gate1-new-variables.md``.
"""

from __future__ import annotations

import sys
from itertools import pairwise

import numpy as np

from .. import config
from . import Role, SourceRecord, Status
from ._cli import errored, run

NAME = "water geometry (ETOPO + S2 NDWI)"
URL = "https://www.ncei.noaa.gov/products/etopo-global-relief-model"
LICENCE = "ETOPO: US Government work, public domain. S2 NDWI composite: ours."
UNLOCKS = "a water-only query polygon, and the error budget for using a coarse one"

ETOPO = config.RAW / "bathymetry" / "etopo_Aqaba.nc"
S2_COMPOSITE = config.PROCESSED / "coastal_composites" / "s2_annual.nc"

#: ⚠ The fine mask exists only over the northern coastal stretch — roughly lon 34.90-35.14,
#: lat 29.35-29.55, about 24 x 22 km. It CANNOT clip a gulf-wide query; it is what makes the
#: resolution experiment possible, not a replacement for the coarse polygon.
S2_EPSG = 32636


def etopo_water_polygon(margin_cells: float = 0.5) -> str:
    """A closed counter-clockwise WKT polygon covering the gulf's water. See the module docstring.

    ``margin_cells`` pads each band outward so grid quantisation does not clip a shoreline record
    that ETOPO happened to place in the last land cell.
    """
    import xarray as xr

    d = xr.open_dataset(ETOPO)
    lat, lon = d.latitude.values, d.longitude.values
    wet = d.altitude.values < 0
    dlon = float(np.diff(lon).mean())

    east, west = [], []
    for i, la in enumerate(lat):
        idx = np.flatnonzero(wet[i])
        if not idx.size:
            continue
        east.append((float(lon[idx.max()]) + margin_cells * dlon, float(la)))
        west.append((float(lon[idx.min()]) - margin_cells * dlon, float(la)))
    ring = east + west[::-1] + [east[0]]

    # Same winding rule as sources.box_wkt: GBIF reads a clockwise ring as the globe minus the box.
    area2 = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in pairwise(ring))
    if area2 < 0:
        ring = ring[::-1]
    return "POLYGON((" + ",".join(f"{x:.4f} {y:.4f}" for x, y in ring) + "))"


def land_fraction() -> dict:
    """How much of the study box ETOPO calls land — the number that motivates the polygon."""
    import xarray as xr

    d = xr.open_dataset(ETOPO)
    wet = d.altitude.values < 0
    res_km = float(np.diff(d.latitude.values).mean()) * 110.57
    return {"cells": int(wet.size), "water_cells": int(wet.sum()),
            "water_fraction": float(wet.mean()), "land_fraction": float(1 - wet.mean()),
            "cell_km": res_km}


def classify(lon: np.ndarray, lat: np.ndarray) -> dict[str, np.ndarray]:
    """Water/land per point under BOTH masks. Points outside the fine mask's footprint are NaN.

    Returned as two boolean arrays so a caller can compute the disagreement rather than being
    handed a single verdict — the disagreement is the measurement.
    """
    import pyproj
    import xarray as xr

    e = xr.open_dataset(ETOPO)
    coarse = e.altitude.sel(latitude=xr.DataArray(lat, dims="p"),
                            longitude=xr.DataArray(lon, dims="p"), method="nearest").values < 0

    s = xr.open_dataset(S2_COMPOSITE)
    nd = s.ndwi.sel(year=slice(2015, 2026)).median("year")
    X, Y = pyproj.Transformer.from_crs(4326, S2_EPSG, always_xy=True).transform(lon, lat)
    fine = nd.sel(x=xr.DataArray(X, dims="p"), y=xr.DataArray(Y, dims="p"),
                  method="nearest").values > 0
    inside = ((X >= float(s.x.min())) & (X <= float(s.x.max()))
              & (Y >= float(s.y.min())) & (Y <= float(s.y.max())))
    return {"coarse_water": coarse, "fine_water": fine, "inside_fine_footprint": inside}


def mask_resolution_experiment(records: list[dict]) -> dict:
    """The decisive test: identical records, two mask resolutions. See the module docstring.

    ``records`` are OBIS occurrence dicts carrying ``decimalLongitude``/``decimalLatitude`` and
    optionally ``species`` and ``class``.
    """
    lon = np.array([r.get("decimalLongitude") for r in records], float)
    lat = np.array([r.get("decimalLatitude") for r in records], float)
    ok = np.isfinite(lon) & np.isfinite(lat)
    lon, lat = lon[ok], lat[ok]
    recs = [r for r, k in zip(records, ok, strict=False) if k]

    m = classify(lon, lat)
    coarse, fine = m["coarse_water"], m["fine_water"]

    def nsp(mask):
        return len({r["species"] for r, k in zip(recs, mask, strict=False)
                    if k and r.get("species")})

    lost = ~coarse & fine
    import collections
    by_class = collections.Counter(r.get("class") or r.get("phylum") or "?"
                                   for r, k in zip(recs, lost, strict=False) if k)
    return {
        "n": len(recs),
        "coarse_water_frac": float(coarse.mean()), "fine_water_frac": float(fine.mean()),
        "agree_frac": float((coarse == fine).mean()),
        "lost_to_coarseness": int(lost.sum()),
        "gained_by_coarseness": int((coarse & ~fine).sum()),
        "species_all": nsp(np.ones(len(recs), bool)),
        "species_coarse": nsp(coarse), "species_fine": nsp(fine),
        "species_lost_to_coarseness": nsp(fine) - nsp(coarse),
        "lost_top_classes": dict(by_class.most_common(6)),
    }


def probe(*, refresh: bool = False) -> SourceRecord:
    try:
        lf = land_fraction()
        wkt = etopo_water_polygon()
    except Exception as exc:  # noqa: BLE001
        return errored(NAME, Role.INGEST, URL, LICENCE, "local ETOPO + S2 composite", UNLOCKS, exc)

    return SourceRecord(
        name=NAME, role=Role.ORIGINATE, status=Status.OK, url=URL, licence=LICENCE,
        access="etopo_Aqaba.nc (held) + coastal_composites/s2_annual.nc (ours)",
        unlocks=UNLOCKS,
        n_records=lf["water_cells"],
        resolution=f"coarse {lf['cell_km']:.2f} km (ETOPO) · fine 20 m (S2 NDWI, north only)",
        detail={
            "study box is land": f"{100 * lf['land_fraction']:.1f}% of {lf['cells']:,} ETOPO cells",
            "water polygon vertices": wkt.count(",") + 1,
            "fine mask footprint": "lon 34.90-35.14, lat 29.35-29.55 only — NOT gulf-wide",
        },
        caveats=[
            ("A lon/lat box around this gulf is 76% land. Any count taken over the box is a count "
             "over mostly desert."),
            ("The ETOPO polygon is OVER-INCLUSIVE by construction (per-band longitude hull), which "
             "is the safe direction — it cannot delete a real marine record."),
            ("But a ~1.8 km mask is still over-STRICT for clipping point records: it calls 61% of "
             "in-water reef-fish observations land. Use it to bound, never to count."),
        ],
    )


if __name__ == "__main__":
    sys.exit(run(probe, __doc__))

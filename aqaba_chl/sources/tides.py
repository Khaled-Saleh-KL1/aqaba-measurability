"""Tide stage at every satellite overpass — the covariate PSMSL structurally cannot supply.

    python -m aqaba_chl.sources.tides                 # the Gate 1 report
    python -m aqaba_chl.sources.tides --write         # ... and the overpass covariate CSV

WHY A MODEL AND NOT A GAUGE
----------------------------
:mod:`aqaba_chl.sources.psmsl` established that Variable I fails twice, and the two failures are
different in kind. The trend fails on **coverage** — three gauges, all Israeli, longest single
record 10 years, a 38-year hole, and a metric-only station that forbids the splice. That verdict
stands and nothing here touches it.

The tide-stage covariate failed on **product**: PSMSL publishes monthly means, which have had the
tidal signal averaged out of them by construction. That is not a coverage problem, and it is
satisfiable without any local gauge at all — a global barotropic tide model predicts height at
any coordinate and any instant from altimeter-derived harmonic constituents.

⚠ **EOT20 was chosen because it is the only one that needs no registration.** FES2014, FES2022 and
TPXO9 all sit behind an AVISO or OSU account. EOT20 (Hart-Davis et al.) is published open on
SEANOE and downloads anonymously — 2.3 GB, which is why it lands in ``data/raw/tides/`` and is
gitignored like every other bulk input.

⚠⚠ **THE MODEL HAS NO WET CELL AT THE RESERVE, AND THE EXTRAPOLATION IS JUSTIFIED BY MEASUREMENT
RATHER THAN BY HOPE.** EOT20 is 0.125 deg — **13.9 km** — against a gulf 5-25 km wide, so the
entire head of the gulf is land in its grid: at 29.5 N every cell is masked, and the northernmost
wet cell is at **29.375 N, 34.875 E, 11.1 km from the Marine Reserve**. Measured, not inferred:
with ``extrapolate=False`` pyTMD returns a masked value for **every single timestep** at the
Reserve. That is the same resolution problem that keeps CRW (5 km) and ERA5 (28 km) at basin scale.

**What makes it survivable here, and would not survive for temperature:** the tide at the head of
this gulf is a co-oscillation with the Red Sea, so it is spatially near-uniform. Measured across
the wet cells over 28.5-29.5 N by :func:`spatial_uniformity`:

```text
  M2   amplitude 26.41 - 27.19 cm   spread 0.78 cm   phase circular sd 0.47 deg = 1.0 min
  S2   amplitude  8.72 -  9.28 cm   spread 0.57 cm   phase circular sd 2.98 deg = 6.2 min
  N2   amplitude  8.02 - 10.00 cm   spread 1.98 cm   phase circular sd 2.98 deg = 6.2 min
```

So sampling 11 km away costs **under a centimetre of amplitude and about a minute of phase on
M2**. That is an error budget, printed by the command, not an assumption.

⚠ **The uniformity argument holds for the constituents that carry the signal, and not for the
rest.** 2N2, J1, M4 and S1 have phase circular sds of 30-150 minutes over the same cells — but
their amplitudes are 0.2-4 cm, so they contribute little to the total and their disagreement is
mostly the model having almost nothing to fit. Do not quote the uniformity claim for a minor
constituent.

⚠ It licenses *tide stage*; it does not license any claim about local water level, currents, or
the shallow-water constituents a 13.9 km altimetric model cannot see at all.

WHAT THE COVARIATE IS FOR
--------------------------
Coastal and benthic composites are built from scenes acquired at unknown points in the tidal
cycle. If the tide range here is a few tens of centimetres and the beach slope is shallow, the
waterline moves between acquisitions and a "shoreline change" is partly a tide-stage difference.
This module produces the column that lets that be **tested** rather than assumed away.

⚠ **It is a covariate, not a correction.** Nothing here adjusts a composite. The output is a
per-acquisition tide height to be regressed against, so that the question "are these composites
comparable" gets an answer with a number on it.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config
from . import Role, SourceRecord, Status
from ._cli import errored

NAME = "EOT20 ocean tide model"
URL = "https://doi.org/10.17882/79489"
LICENCE = "CC-BY 4.0 — open, no registration; cite Hart-Davis et al. (2021), SEANOE"
UNLOCKS = ("tide stage at every Landsat / Sentinel-2 / Sentinel-1 acquisition — the "
           "composite-comparability covariate PSMSL cannot supply")

MODEL_DIR = config.RAW / "tides" / "EOT20" / "ocean_tides"
OUT_CSV = config.PROCESSED / "overpass_tide.csv"

#: The Reserve's own position, where we would sample if the model had a wet cell there.
RESERVE_LON, RESERVE_LAT = 34.971, 29.429

#: EOT20 grid spacing, degrees.
GRID_DEG = 0.125

#: Acquisition tables to stamp, and the column holding the UTC timestamp.
#: ⚠ Landsat comes from the thermal scene census, which is Landsat 8/9 only (2013-). The
#: 1984-2012 Landsat acquisitions are not in a processed table yet, so this covariate does not
#: reach the early coastal composites. Stated rather than silently short.
ACQUISITIONS: dict[str, tuple[Path, str]] = {
    "landsat": (config.PROCESSED / "thermal_pixel_noise.csv", "date"),
    "sentinel2": (config.PROCESSED / "s2_scene_census.csv", "datetime"),
    "sentinel1": (config.PROCESSED / "s1_acquisitions.csv", "datetime"),
}


def _constituent(name: str):
    import xarray as xr
    return xr.open_dataset(MODEL_DIR / f"{name}_ocean_eot20.nc")


def available_constituents() -> list[str]:
    return sorted(p.name.split("_")[0] for p in MODEL_DIR.glob("*_ocean_eot20.nc"))


def nearest_wet_cell(lon: float = RESERVE_LON, lat: float = RESERVE_LAT,
                     con: str = "M2") -> dict:
    """The closest cell EOT20 considers ocean, and how far it is from where we wanted to sample.

    ⚠ Returns the distance explicitly because that distance is the whole argument. A silent
    nearest-neighbour lookup would hide a 10 km displacement behind a clean-looking number.
    """
    d = _constituent(con)
    a = d.amplitude
    sub = a.sel(lat=slice(lat - 1.0, lat + 1.0), lon=slice(lon - 1.0, lon + 1.0))
    la = sub.lat.values[:, None] * np.ones((1, sub.lon.size))
    lo = np.ones((sub.lat.size, 1)) * sub.lon.values[None, :]
    wet = np.isfinite(sub.values)
    if not wet.any():
        raise RuntimeError("no wet EOT20 cell within 1 degree of the requested point")
    dy = (la - lat) * 110.57
    dx = (lo - lon) * 111.32 * np.cos(np.radians(lat))
    dist = np.hypot(dx, dy)
    dist[~wet] = np.inf
    i, j = np.unravel_index(np.argmin(dist), dist.shape)
    return {"lon": float(lo[i, j]), "lat": float(la[i, j]), "distance_km": float(dist[i, j]),
            "requested": (lon, lat), "amplitude_cm": float(sub.values[i, j])}


def spatial_uniformity(lat_range=(28.5, 29.5), lon_range=(34.5, 35.1)) -> dict:
    """The error budget for sampling away from the Reserve. See the module docstring.

    Reports, per constituent, the amplitude and phase spread over the gulf's wet cells. The
    smallness of those spreads is what licenses the extrapolation — so it is computed, printed,
    and guarded by a test rather than asserted in prose.
    """
    out = {}
    for c in available_constituents():
        d = _constituent(c)
        a = d.amplitude.sel(lat=slice(*lat_range), lon=slice(*lon_range)).values
        p = d.phase.sel(lat=slice(*lat_range), lon=slice(*lon_range)).values
        if not np.isfinite(a).any():
            continue
        # Phase wraps, so its spread is a circular range — a linear max-min over -180/180 is
        # meaningless. Same reason the benthic work uses circular statistics for tidal phase.
        ph = np.radians(p[np.isfinite(p)])
        r = np.hypot(np.nanmean(np.cos(ph)), np.nanmean(np.sin(ph)))
        circ_sd_deg = float(np.degrees(np.sqrt(-2 * np.log(max(r, 1e-12)))))
        out[c] = {"amp_min_cm": float(np.nanmin(a)), "amp_max_cm": float(np.nanmax(a)),
                  "amp_spread_cm": float(np.nanmax(a) - np.nanmin(a)),
                  "phase_circ_sd_deg": circ_sd_deg,
                  "phase_circ_sd_min": circ_sd_deg / 360 * 12.42 * 60,
                  "n_wet_cells": int(np.isfinite(a).sum())}
    return out


#: pyTMD's own layout: ``<TIDE_ROOT>/EOT20/ocean_tides/*.nc``. The SEANOE archive unzips to a bare
#: ``ocean_tides/``, so the extra ``EOT20/`` level has to be created by hand after downloading.
TIDE_ROOT = config.RAW / "tides"

#: ⚠ **``extrapolate=True`` is mandatory here and is not a convenience.** Measured on this model
#: and this point: with ``extrapolate=False`` pyTMD returns a masked value for **every single
#: timestep**, because the Reserve sits in a cell EOT20 calls land. The number below exists only
#: because we explicitly asked the model to reach out to the nearest wet cells, and every output
#: row carries that fact.
EXTRAPOLATE = True

#: Kilometres pyTMD may reach for a wet cell. 25 km comfortably covers the ~10 km to the nearest
#: one while staying inside the region where :func:`spatial_uniformity` shows the tide barely
#: changes. Raising it would start averaging in the open Red Sea.
CUTOFF_KM = 25.0

#: ⚠ pyTMD 3.0.9 accepts only ``linear`` and ``nearest`` here; ``spline``/``bilinear``/``cubic``
#: raise ``ValueError: Unknown interpolation method``. Probed, not read off the docstring.
METHOD = "linear"


def predict(times: pd.DatetimeIndex, lon: float = RESERVE_LON,
            lat: float = RESERVE_LAT) -> pd.DataFrame:
    """Tide height (m) at each UTC instant, from EOT20 via pyTMD.

    ⚠ **Ocean tide only** — the load tide is a separate EOT20 product and is not applied. For a
    waterline question the ocean tide is what moves the water; the load tide moves the crust by a
    few centimetres and is the smaller term. Named so nobody assumes it is in here.

    ⚠ Returns an ``extrapolated`` column that is ``True`` on every row, because at this location
    it always is. See :data:`EXTRAPOLATE`.
    """
    import pyTMD

    z = pyTMD.compute.tide_elevations(
        np.array([lon]), np.array([lat]), times.to_numpy(),
        directory=str(TIDE_ROOT), model="EOT20", type="time series",
        standard="datetime", method=METHOD, extrapolate=EXTRAPOLATE, cutoff=CUTOFF_KM)
    tide = np.ma.filled(np.asarray(z, dtype=float).ravel(), np.nan)
    return pd.DataFrame({"time_utc": times, "tide_m": tide,
                         "extrapolated": np.isfinite(tide) & EXTRAPOLATE})


def stamp_acquisitions(which: str | None = None) -> pd.DataFrame:
    """Tide height at every acquisition in every table listed in :data:`ACQUISITIONS`."""
    frames = []
    for name, (path, col) in ACQUISITIONS.items():
        if which and name != which:
            continue
        if not path.exists():
            continue
        d = pd.read_csv(path)
        t = pd.to_datetime(d[col], errors="coerce", utc=True).dropna()
        if t.empty:
            continue
        pred = predict(pd.DatetimeIndex(t.dt.tz_localize(None)))
        pred.insert(0, "sensor", name)
        frames.append(pred)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def probe(*, refresh: bool = False) -> SourceRecord:
    if not MODEL_DIR.exists() or not available_constituents():
        return SourceRecord(
            name=NAME, role=Role.INGEST, status=Status.BLOCKED, url=URL, licence=LICENCE,
            access=f"download {URL} and unzip ocean_tides/ into {config.rel(MODEL_DIR)}",
            unlocks=UNLOCKS,
            caveats=["model files absent — 2.3 GB, open, no registration"])
    try:
        cell = nearest_wet_cell()
        unif = spatial_uniformity()
        m2 = unif.get("M2", {})
        sample = predict(pd.DatetimeIndex(pd.date_range("2024-01-01", periods=48, freq="h")))
    except Exception as exc:  # noqa: BLE001
        return errored(NAME, Role.INGEST, URL, LICENCE, "EOT20 via pyTMD", UNLOCKS, exc)

    rng = float(sample.tide_m.max() - sample.tide_m.min())
    return SourceRecord(
        name=NAME, role=Role.INGEST, status=Status.OK, url=URL, licence=LICENCE,
        access=f"EOT20 constituents on disk at {config.rel(MODEL_DIR)}, evaluated with pyTMD",
        unlocks=UNLOCKS,
        span=("any instant", "any instant"),
        n_records=len(available_constituents()),
        resolution=f"{GRID_DEG} deg (~13.9 km) — NO wet cell at the Reserve",
        detail={
            "constituents": ", ".join(available_constituents()),
            "nearest wet cell": (f"{cell['lat']:.3f} N, {cell['lon']:.3f} E — "
                                 f"{cell['distance_km']:.1f} km from the Reserve"),
            "M2 amplitude spread over the gulf head": f"{m2.get('amp_spread_cm', float('nan')):.2f} cm",
            "M2 phase circular sd": (f"{m2.get('phase_circ_sd_deg', float('nan')):.2f} deg = "
                                     f"{m2.get('phase_circ_sd_min', float('nan')):.1f} min"),
            "48 h range at the Reserve (extrapolated)": f"{rng:.3f} m",
        },
        caveats=[
            ("13.9 km grid over a gulf 5-25 km wide: the head of the gulf is LAND in this model. "
             f"Sampling is at the nearest wet cell, {cell['distance_km']:.1f} km away."),
            ("The extrapolation is licensed by measured spatial uniformity — sub-centimetre "
             "amplitude and ~1 minute of phase across the gulf head — NOT by assumption. It does "
             "not license any claim about local water level or currents."),
            "Ocean tide only; the load tide is a separate product and is not applied.",
            ("A covariate, not a correction. Nothing here adjusts a composite; it supplies the "
             "column that lets comparability be tested."),
        ],
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help=f"write {OUT_CSV}")
    ap.add_argument("--sensor", choices=list(ACQUISITIONS))
    args = ap.parse_args(argv)

    rec = probe()
    from ._cli import render_console
    print(render_console(rec))
    if rec.status is not Status.OK:
        return 1

    print("\nSPATIAL UNIFORMITY over the gulf head — the extrapolation error budget")
    print(f"  {'con':<5}{'amp min':>9}{'amp max':>9}{'spread':>9}{'phase circ sd':>16}{'= minutes':>11}")
    for c, u in spatial_uniformity().items():
        print(f"  {c:<5}{u['amp_min_cm']:>9.2f}{u['amp_max_cm']:>9.2f}{u['amp_spread_cm']:>9.2f}"
              f"{u['phase_circ_sd_deg']:>16.2f}{u['phase_circ_sd_min']:>11.1f}")

    if args.write:
        cell = nearest_wet_cell()
        df = stamp_acquisitions(args.sensor)
        if df.empty:
            print("\nno acquisition table found — nothing written")
            return 1
        df["model"] = "EOT20"
        df["sample_lon"], df["sample_lat"] = cell["lon"], cell["lat"]
        df["sample_offset_km"] = round(cell["distance_km"], 2)
        OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(OUT_CSV, index=False)
        print(f"\nwrote {OUT_CSV}  ({len(df):,} acquisitions)")
        print(df.groupby("sensor").tide_m.agg(["count", "min", "max", "std"]).round(3).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())

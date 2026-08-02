"""Synthetic gridded data satisfying :mod:`aqaba_chl.schema`.

Exists so that Dev B, C, D and E can write and test code on day one, before any real
download has completed. It is deliberately *awkward* in the same ways real data is:

* a genuine annual cycle, so a climatology fitted on it is meaningful (task D1);
* ~60% of days missing entirely and ~30% of pixels missing on the rest, so masking and
  gap-handling code meets real edge cases immediately (tasks B1, D2, E3);
* log-normal chlorophyll spanning a decade, so anyone computing statistics in linear
  space gets the wrong answer here rather than in production (task C3).

The values are plausible, not real. Never report a number derived from this module.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import xarray as xr

from . import config

# Northern Gulf of Aqaba surface chlorophyll: ~0.1 mg m-3 in the stratified summer,
# rising toward ~0.6 after winter convective mixing. Bloom peaks late Feb / early Mar.
_LOG10_CHL_SUMMER = -1.00  # log10(0.10)
_LOG10_CHL_WINTER = -0.22  # log10(0.60)
_BLOOM_PEAK_DOY = 60

_SST_MIN_C, _SST_MAX_C = 21.0, 27.0
_SST_PEAK_DOY = 240  # late August

_DEFAULT_SEED = 20260802


def climatology_log10_chl(doy: np.ndarray) -> np.ndarray:
    """The annual cycle the fixture is built on — the signal D1's climatology should recover."""
    centre = (_LOG10_CHL_WINTER + _LOG10_CHL_SUMMER) / 2
    amplitude = (_LOG10_CHL_WINTER - _LOG10_CHL_SUMMER) / 2
    return centre + amplitude * np.cos(2 * np.pi * (doy - _BLOOM_PEAK_DOY) / 365.25)


def load_fixture(
    *,
    years: int = 3,
    n_lat: int = 12,
    n_lon: int = 12,
    missing_day_frac: float = 0.60,
    missing_pixel_frac: float = 0.30,
    seed: int = _DEFAULT_SEED,
) -> xr.Dataset:
    """Return a synthetic dataset that passes :func:`aqaba_chl.schema.validate`.

    Parameters mirror the properties a caller might need to stress: shrink ``years`` for a
    fast unit test, raise ``missing_day_frac`` to simulate a worse observing record.
    """
    rng = np.random.default_rng(seed)

    time = pd.date_range("2021-01-01", periods=round(years * 365.25), freq="D")
    doy = time.dayofyear.to_numpy()

    box = config.GOA_NORTH
    # lat descending, lon ascending — see schema.py for why.
    lat = np.linspace(box["lat_max"], box["lat_min"], n_lat, dtype="float32")
    lon = np.linspace(box["lon_min"], box["lon_max"], n_lon, dtype="float32")

    shape = (len(time), n_lat, n_lon)

    log10_chl = climatology_log10_chl(doy)[:, None, None] + rng.normal(0, 0.15, shape)
    chl = np.power(10.0, log10_chl).astype("float32")

    sst_centre = (_SST_MAX_C + _SST_MIN_C) / 2
    sst_amp = (_SST_MAX_C - _SST_MIN_C) / 2
    sst = (
        sst_centre
        + sst_amp * np.cos(2 * np.pi * (doy - _SST_PEAK_DOY) / 365.25)[:, None, None]
        + rng.normal(0, 0.4, shape)
    ).astype("float32")

    # Cloud, glint and simple non-overpass: whole days vanish.
    day_missing = rng.random(len(time)) < missing_day_frac
    # Partial coverage on the days that survive.
    pixel_missing = rng.random(shape) < missing_pixel_frac

    gone = day_missing[:, None, None] | pixel_missing
    chl[gone] = np.nan
    sst[gone] = np.nan

    n_valid = np.isfinite(chl).sum(axis=(1, 2)).astype("int32")

    ds = xr.Dataset(
        data_vars={
            "chlor_a": (("time", "lat", "lon"), chl, {"units": "mg m-3"}),
            "sst": (("time", "lat", "lon"), sst, {"units": "degree_Celsius"}),
            "n_valid": (("time",), n_valid, {"units": "count"}),
        },
        coords={"time": time, "lat": lat, "lon": lon},
        attrs={
            "sensor": "synthetic",
            "algorithm": "synthetic",
            "source_product": "aqaba_chl.fixtures.load_fixture",
            "region": "GOA_NORTH",
            "created_utc": "fixture",
            "pipeline_version": "0.1.0",
            "warning": "SYNTHETIC DATA — plausible, not real. Never report a number from this.",
        },
    )
    return ds

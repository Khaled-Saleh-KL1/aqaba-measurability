"""The gridded-data contract.

This module is the single definition that the synthetic fixture and every real ingest path
must both satisfy. Four workstreams write code against this shape, so:

    If a real product cannot satisfy the contract, change the contract here and fix the
    fixture in the same commit — never relax it locally in an ingest module.

Conventions, and why each one is not arbitrary:

    lat descending, lon ascending
        Matches NASA L3 mapped products, so real ingest needs no flip. A mismatch shows up
        as silently upside-down maps, which look plausible.

    missing data is NaN, never a sentinel
        Downstream masking tests ``isnull()``. A -999 would read as a valid very-low
        chlorophyll value in a basin where 0.1 mg m-3 is genuinely normal.

    chlor_a in mg m-3
        Numerically identical to ug/L. One unit string, everywhere.
"""

from __future__ import annotations

import numpy as np

GRIDDED_SCHEMA = {
    "dims": ("time", "lat", "lon"),
    "coords": {
        "time": "datetime64[ns]",
        "lat": "float32",
        "lon": "float32",
    },
    "vars": {
        "chlor_a": {"dims": ("time", "lat", "lon"), "dtype": "float32", "units": "mg m-3"},
        "sst": {"dims": ("time", "lat", "lon"), "dtype": "float32", "units": "degree_Celsius"},
        "n_valid": {"dims": ("time",), "dtype": "int32", "units": "count"},
    },
    "attrs_required": (
        "sensor",
        "algorithm",
        "source_product",
        "region",
        "created_utc",
        "pipeline_version",
    ),
}

#: Values below this in chlor_a are treated as sentinel leakage, not real measurements.
SENTINEL_FLOOR = -1.0


def validate(ds) -> None:
    """Raise ``ValueError`` listing **every** contract violation found.

    Collects all problems before raising rather than failing on the first, so one run
    surfaces the whole set. Returns ``None`` on success — it never returns ``False``,
    because a boolean return invites being ignored.
    """
    problems: list[str] = []

    for dim in GRIDDED_SCHEMA["dims"]:
        if dim not in ds.dims:
            problems.append(f"missing dim {dim!r}")

    for coord, dtype in GRIDDED_SCHEMA["coords"].items():
        if coord not in ds.coords:
            problems.append(f"missing coord {coord!r}")
            continue
        actual = ds[coord].dtype
        if not np.issubdtype(actual, np.dtype(dtype).type):
            problems.append(f"coord {coord!r} has dtype {actual}, expected {dtype}")

    for name, spec in GRIDDED_SCHEMA["vars"].items():
        if name not in ds.data_vars:
            problems.append(f"missing variable {name!r}")
            continue
        var = ds[name]
        if tuple(var.dims) != spec["dims"]:
            problems.append(f"variable {name!r} has dims {tuple(var.dims)}, expected {spec['dims']}")
        if var.dtype != np.dtype(spec["dtype"]):
            problems.append(f"variable {name!r} has dtype {var.dtype}, expected {spec['dtype']}")
        if var.attrs.get("units") != spec["units"]:
            problems.append(
                f"variable {name!r} has units {var.attrs.get('units')!r}, expected {spec['units']!r}"
            )

    if "lat" in ds.coords and ds.sizes.get("lat", 0) > 1:
        lat = ds["lat"].values
        if not np.all(np.diff(lat) < 0):
            problems.append("lat must be strictly descending (NASA L3 mapped convention)")

    if "lon" in ds.coords and ds.sizes.get("lon", 0) > 1:
        lon = ds["lon"].values
        if not np.all(np.diff(lon) > 0):
            problems.append("lon must be strictly ascending")

    if "time" in ds.coords and ds.sizes.get("time", 0) > 1:
        time = ds["time"].values
        deltas = np.diff(time)
        if not np.all(deltas > np.timedelta64(0)):
            problems.append("time must be strictly increasing")
        one_day = np.timedelta64(1, "D")
        if not np.all(deltas == one_day):
            problems.append(
                "time must be a complete daily axis — missing days are all-NaN slices, "
                "never absent rows (see task A2)"
            )

    if "chlor_a" in ds.data_vars:
        finite = ds["chlor_a"].values
        finite = finite[np.isfinite(finite)]
        if finite.size and finite.min() < SENTINEL_FLOOR:
            problems.append(
                f"chlor_a contains values below {SENTINEL_FLOOR} — sentinel leakage; "
                "missing data must be NaN"
            )

    for attr in GRIDDED_SCHEMA["attrs_required"]:
        if attr not in ds.attrs:
            problems.append(f"missing required attr {attr!r}")

    if problems:
        raise ValueError(
            "dataset violates GRIDDED_SCHEMA:\n  - " + "\n  - ".join(problems)
        )

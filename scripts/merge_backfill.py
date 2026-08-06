"""Join the 2002-2015 backfill onto the 2016-2025 store, behind a validation gate.

    python scripts/merge_backfill.py                      # dry run: check and report only
    python scripts/merge_backfill.py --write              # write data/processed/goa_gridded_full.zarr

Why this exists: the in-situ record runs 2004-2018 and the gridded satellite store starts 2016,
so the overlap is **two years** and the satellite has essentially never been validated against
water. Merging turns that into ~14 years and is the critical path for task C2.

⚠ **This never overwrites `goa_gridded.zarr`.** It writes a new store and leaves the original
alone. Promoting the merged store is a human decision, and reversing an in-place overwrite of a
decade of downloads is not possible.

THE GATE, AND WHY EACH CHECK IS THERE
-------------------------------------
The dangerous failures in this project's ingest history were **silent** ones — a counter advancing
more slowly than it should, an array of zeros that reads as valid ocean, three years silently
double-weighted (see ``docs/findings-log.md`` §4). Every check below exists because something
shaped like it has already gone wrong here:

    grid alignment       lat/lon must match exactly, or years are stacked onto a shifted basin
    no duplicate dates   CMR lists granules twice from 2023; a duplicated date double-weights
                         that day in every climatology built afterwards
    no all-zero years    a "successful" year of exactly zero valid pixels is a failed pull that
                         validates, and it drags a climatology toward zero rather than erroring
    plausible range      chlorophyll outside 0.01-10 mg m-3 in this basin is a unit error or
                         sentinel leakage, not a bloom
    continuous axis      a gap-free daily axis distinguishes "no data that day" from "no row"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aqaba_chl import config, schema

BACKFILL_DIR = config.INTERIM / "backfill"
OUT = config.PROCESSED / "goa_gridded_full.zarr"

#: Chlorophyll outside this range in the northern Gulf of Aqaba is an error, not a measurement.
#: The measured record sits at p5 0.088 / median 0.191 / p95 0.322 mg m-3, so these bounds are
#: loose by more than an order of magnitude on both sides and only catch real corruption.
CHL_MIN, CHL_MAX = 0.01, 10.0


def load_years() -> list[tuple[int, xr.Dataset]]:
    stores = sorted(BACKFILL_DIR.glob("goa_*.zarr"))
    out = []
    for p in stores:
        year = int(p.stem.split("_")[-1])
        out.append((year, xr.open_zarr(p)))
    return out


def check(ds: xr.Dataset, label: str) -> list[str]:
    """Every reason this dataset must not be merged. Empty list means it may."""
    problems = []
    n_days = int((ds.n_valid > 0).sum())
    if n_days == 0:
        problems.append(f"{label}: zero days with any valid pixel — failed pull, not a quiet year")
    if ds.indexes["time"].has_duplicates:
        dupes = len(ds.time) - len(ds.indexes["time"].unique())
        problems.append(f"{label}: {dupes} duplicate timestamps")

    vals = ds.chlor_a.values
    finite = vals[np.isfinite(vals)]
    if finite.size:
        lo, hi = float(finite.min()), float(finite.max())
        if lo < CHL_MIN or hi > CHL_MAX:
            problems.append(f"{label}: chlor_a range [{lo:.4g}, {hi:.4g}] outside "
                            f"[{CHL_MIN}, {CHL_MAX}] mg m-3")
        if lo <= schema.SENTINEL_FLOOR:
            problems.append(f"{label}: sentinel leakage — min {lo}")
    return problems


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--write", action="store_true", help="write the merged store (default: dry run)")
    p.add_argument("--out", default=str(OUT))
    p.add_argument("--allow-missing-years", action="store_true",
                   help="write even though whole years on the axis have no data (see the gate)")
    args = p.parse_args(argv)

    existing = xr.open_zarr(config.GRIDDED_STORE)
    years = load_years()
    if not years:
        print(f"no backfill stores under {BACKFILL_DIR} — run scripts/backfill_modis.sh first")
        return 1

    print(f"existing store: {existing.time.values[0].astype('M8[D]')} .. "
          f"{existing.time.values[-1].astype('M8[D]')}  "
          f"({int((existing.n_valid > 0).sum())} days with data)")
    print(f"backfill years found: {len(years)}  ({years[0][0]}..{years[-1][0]})\n")

    problems: list[str] = []
    for year, ds in years:
        if not (np.allclose(ds.lat.values, existing.lat.values)
                and np.allclose(ds.lon.values, existing.lon.values)):
            problems.append(f"{year}: grid does not match the existing store")
        problems += check(ds, str(year))
        print(f"  {year}  days with data {int((ds.n_valid > 0).sum()):4d} / {len(ds.time):4d}"
              f"  ({int((ds.n_valid > 0).sum()) / len(ds.time):5.1%})")

    # ⚠ A backfill year that overlaps the existing store would be double-counted. The existing
    # store wins on overlap: it carries real SST, the backfill years do not.
    overlap = [y for y, _ in years if y >= pd.Timestamp(existing.time.values[0]).year]
    if overlap:
        print(f"\n  note: {overlap} overlap the existing store — the existing store wins there")

    if problems:
        print("\nGATE FAILED — nothing written:")
        for msg in problems:
            print(f"  ✗ {msg}")
        return 2

    merged = xr.concat(
        [ds for y, ds in years if y not in overlap] + [existing], dim="time"
    ).sortby("time")
    full = pd.date_range(merged.time.values[0], merged.time.values[-1], freq="D")
    merged = merged.reindex(time=full)
    merged["n_valid"] = merged["n_valid"].fillna(0).astype("int32")

    for name, spec in schema.GRIDDED_SCHEMA["vars"].items():
        merged[name] = merged[name].astype(spec["dtype"])
        merged[name].attrs["units"] = spec["units"]
    merged.attrs.update(existing.attrs)
    merged.attrs["source_product"] = (
        f"{existing.attrs.get('source_product', '')} + MODISA_L3m_CHL backfill "
        f"{years[0][0]}-{max(y for y, _ in years if y not in overlap)} (chlorophyll only)"
    )
    schema.validate(merged)

    n_days = int((merged.n_valid > 0).sum())
    print(f"\nmerged: {full[0].date()} .. {full[-1].date()}  {len(full)} days, "
          f"{n_days} with data ({n_days / len(full):.1%})")
    print("\nDays with data per year:")
    per_year = merged.n_valid.to_pandas().resample("YE").apply(lambda x: int((x > 0).sum()))
    print(per_year.to_string())

    # ⚠ The gate that this dry run was written to catch. Reindexing onto a gap-free axis turns a
    # year that was never downloaded into a year of all-NaN slices with n_valid == 0 — which is
    # byte-identical to a year the satellite genuinely never saw. A climatology fitted over that
    # store is fitted on a hole and cannot tell. Whole empty years are therefore a hard stop.
    empty = [int(t.year) for t, v in per_year.items() if v == 0]
    if empty:
        print(f"\n⚠ WHOLE YEARS WITH NO DATA: {empty}")
        print("  On a gap-free axis these are indistinguishable from years the sensor never saw.")
        print("  Almost certainly they were simply not fetched — finish the backfill first:")
        print(f"      bash scripts/backfill_modis.sh {min(empty)} {max(empty)}")
        if not args.allow_missing_years:
            print("  Refusing to write. Pass --allow-missing-years only if the hole is real.")
            return 3

    if not args.write:
        print("\ndry run — pass --write to create the store")
        return 0

    merged.chunk({"time": 365}).to_zarr(args.out, mode="w")
    print(f"\nwrote {args.out}")
    print("⚠ goa_gridded.zarr is untouched. Promote the merged store deliberately, not by habit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

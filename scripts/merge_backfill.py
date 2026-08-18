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
double-weighted (see ``docs/record/findings-log.md`` §4). Every check below exists because something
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

#: A year's MEDIAN outside this band means the whole array is wrong — a unit slip, a scaling
#: error, or the wrong variable. The measured record sits at median 0.191 mg m-3, so this band is
#: loose by a factor of ~20 either way and can only fire on genuine corruption.
#:
#: ⚠ This is deliberately a check on the *median*, not the max. An earlier version of this gate
#: bounded the maximum and blocked the merge on a single pixel of 19.68 mg m-3 in 2012 — which is
#: a contaminated pixel, a real but entirely different problem, and one the production store
#: already carries (max 29.18). Bounding the max conflated "this array is corrupt" with "this
#: array contains some bad pixels"; only the first may block a merge.
CHL_MEDIAN_MIN, CHL_MEDIAN_MAX = 0.01, 4.0

#: Individual pixels above this are not plausible open-water values in this basin (p95 = 0.322,
#: literature 0.1-0.6) and are almost certainly land adjacency or cloud edge. Counted and
#: reported, never silently dropped and never a merge blocker — see :func:`suspect_pixels`.
CHL_PIXEL_SUSPECT = 1.0


def load_years() -> list[tuple[int, xr.Dataset]]:
    stores = sorted(BACKFILL_DIR.glob("goa_*.zarr"))
    out = []
    for p in stores:
        year = int(p.stem.split("_")[-1])
        out.append((year, xr.open_zarr(p)))
    return out


def suspect_pixels(ds: xr.Dataset) -> tuple[int, float]:
    """Count of implausibly high pixels and the highest one. A report, not a verdict.

    ⚠ **Not a merge blocker, and not something to fix by censoring here.** These are a land-mask
    problem — the box is 0.45° x 0.55° around a gulf 5-25 km wide, so a large share of it is land
    and the ingest applies no land-adjacency buffer. That buffer is task B1's job, and inventing a
    threshold in a merge script would be exactly the kind of unregistered, undocumented cut this
    project's scoring rules forbid.

    Their measured effect is recorded in ``RESULTS.md`` §1.8: 1.3% of observed days carry one,
    the skill scores move by less than 0.01, and the 1-day anomaly autocorrelation moves from
    +0.686 to +0.623. Conclusions are unaffected; the numbers are not exact.
    """
    v = ds.chlor_a.values
    finite = v[np.isfinite(v)]
    if not finite.size:
        return 0, float("nan")
    return int((finite > CHL_PIXEL_SUSPECT).sum()), float(finite.max())


def check(ds: xr.Dataset, label: str) -> list[str]:
    """Every reason this dataset must not be merged. Empty list means it may.

    Only whole-array corruption blocks. Individual bad pixels are reported by
    :func:`suspect_pixels` and do not, because the store this is being merged into already
    carries them — a gate that rejects new data for a defect the destination already has is not
    protecting anything.
    """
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
        med, lo = float(np.median(finite)), float(finite.min())
        if not (CHL_MEDIAN_MIN <= med <= CHL_MEDIAN_MAX):
            problems.append(f"{label}: median chlor_a {med:.4g} outside "
                            f"[{CHL_MEDIAN_MIN}, {CHL_MEDIAN_MAX}] mg m-3 — the array is wrong, "
                            f"not merely noisy")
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
        n_sus, hi = suspect_pixels(ds)
        flag = f"   ⚠ {n_sus} pixels > {CHL_PIXEL_SUSPECT} mg m-3, max {hi:.2f}" if n_sus else ""
        print(f"  {year}  days with data {int((ds.n_valid > 0).sum()):4d} / {len(ds.time):4d}"
              f"  ({int((ds.n_valid > 0).sum()) / len(ds.time):5.1%}){flag}")

    # The destination's own contamination, printed beside the incoming years' so the comparison
    # is on screen rather than in someone's memory. Blocking new data for a defect the existing
    # store already has would protect nothing.
    ex_sus, ex_hi = suspect_pixels(existing)
    print(f"\n  existing store for comparison: {ex_sus} pixels > {CHL_PIXEL_SUSPECT} mg m-3, "
          f"max {ex_hi:.2f} — this is a pre-existing land-mask gap (task B1), not a backfill "
          f"defect. Measured effect: RESULTS.md §1.8")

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

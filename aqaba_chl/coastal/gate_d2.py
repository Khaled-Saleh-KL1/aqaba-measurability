"""Gate D2 — does the change detection find coastal works it was never told about?

    python -m aqaba_chl.coastal.gate_d2
    python -m aqaba_chl.coastal.gate_d2 --sensor landsat

Registered in ``docs/three-variables-preregistration.md`` §2.3 as commit ``069c863``.

THE ORDER OF OPERATIONS IS THE WHOLE TEST
------------------------------------------
::

    1. assemble the known-works list from public sources     <-- BEFORE any change map is opened
    2. produce the change map from Gate D1, blind
    3. overlay 1 on 2 and ask what the map found

Reading a change map and *then* finding a project to match it is the same circularity Gate C3 is
forbidden from committing with oil. :data:`KNOWN_WORKS` was committed before
:func:`aqaba_chl.coastal.gate_d1.cumulative_conversion` was ever run.

⚠ **The change map is produced by Gate D1 with no knowledge of these locations.** This module reads
that map; it does not re-derive it with the answers in hand.

**Kill condition, registered §2.3:** if a known major development is invisible in the change
detection, the method does not work, whatever Gate D1 said.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd

from . import composites as C
from . import gate_d1

log = logging.getLogger(__name__)

#: Coastal works on the Jordanian shore with dates from public sources. Assembled 2026-08-07,
#: **before** any change map was inspected.
#:
#: ⚠ ``lon``/``lat`` are the published or gazetteer position of the works, not a position read off
#: a change map. ``radius_km`` is a generous search radius around it, because a port occupies
#: kilometres and a point coordinate for one is a label, not a boundary.
KNOWN_WORKS = pd.DataFrame([
    {
        "name": "Aqaba New Port (relocation to the southern industrial zone)",
        "lon": 34.9750, "lat": 29.3900, "radius_km": 3.0,
        "start_year": 2013, "end_year": 2014,
        "what": "four new berths, 800 m of quay wall, breakwater, revetment, intake/outfall "
                "pipes; 800,000 m3 of dredging and land reclamation",
        "source": "BAM International / MAG, completed June 2014 (BAM press release; "
                  "Dredging Today 2014-06-03; Construction Week Online site visit)",
    },
    {
        "name": "Aqaba Container Terminal expansion",
        "lon": 34.9950, "lat": 29.4750, "radius_km": 2.0,
        "start_year": 2013, "end_year": 2015,
        "what": "container terminal built out by BAM International in 2013",
        "source": "Oxford Business Group, Jordan 2015 report; BAM International",
    },
    {
        "name": "Marsa Zayed (old port site redevelopment)",
        "lon": 35.0000, "lat": 29.5150, "radius_km": 2.5,
        "start_year": 2024, "end_year": 2026,
        "what": "old main port shut down and demolished; mixed-use waterfront development "
                "including ~300 marina berths",
        "source": "Al Maabar / Marsa Zayed; Jordan Times; under implementation since 2024",
    },
])


def _grid_index(ds, lon: float, lat: float) -> tuple[int, int]:
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", C.EPSG, always_xy=True)
    x, y = tr.transform(lon, lat)
    return int(np.abs(ds["y"].values - y).argmin()), int(np.abs(ds["x"].values - x).argmin())


def change_map(ds, strips: dict) -> dict[str, np.ndarray]:
    """The blind change map: Gate D1's own criteria, unmodified, with no site knowledge."""
    is_water = ds["ndwi"].values > gate_d1.NDWI_WATER
    base = strips["water"]
    zone = strips["shore_zone"]
    late_water = is_water[-gate_d1.PERSIST_YEARS:].all(axis=0)
    late_land = (~is_water[-gate_d1.PERSIST_YEARS:]).all(axis=0)

    ndbi = ds["ndbi"].values
    b = ndbi[:gate_d1.BASELINE_YEARS]
    with np.errstate(invalid="ignore"):
        mu, sd = np.nanmean(b, axis=0), np.nanstd(b, axis=0, ddof=1)
    floor = float(np.nanmedian(sd[strips["control"]]))
    sd_eff = np.maximum(np.nan_to_num(sd, nan=floor), floor)
    with np.errstate(invalid="ignore"):
        dep = np.abs(ndbi - mu) > (gate_d1.NDBI_SIGMA * sd_eff)
    dep &= np.isfinite(ndbi)
    surf = gate_d1._persist(dep, gate_d1.PERSIST_YEARS)[-1]

    return {
        "water_to_land": base & late_land & zone,
        "land_to_water": ~base & late_water & zone,
        "surface_changed": surf,
    }


def first_year_flagged(ds, strips: dict, cmap_key: str, rr: int, cc: int, rad_px: int) -> float:
    """The earliest annual composite in which the site shows the change. Tests the DATE, not just
    the place — a method that finds a 2014 port in 2014 is a different claim from one that finds it.
    """
    is_water = ds["ndwi"].values > gate_d1.NDWI_WATER
    base = strips["water"]
    zone = strips["shore_zone"]
    held_land = gate_d1._persist(~is_water, gate_d1.PERSIST_YEARS)
    held_water = gate_d1._persist(is_water, gate_d1.PERSIST_YEARS)
    sl = (slice(max(0, rr - rad_px), rr + rad_px), slice(max(0, cc - rad_px), cc + rad_px))
    for i, yr in enumerate(ds["year"].values):
        m = ((base & held_land[i] & zone) if cmap_key == "water_to_land"
             else (~base & held_water[i] & zone))
        if m[sl].sum() > 0:
            return float(yr)
    return float("nan")


#: Registered §2.3a.
N_NULL_BOXES = 200
NULL_PCTL = 95.0
SEED = 20260807
#: Registered §2.3a: [works_start − 2, works_end + 3].
TIMING_SLACK = (-2, 3)


def _cumulative_converted(ds, strips: dict) -> np.ndarray:
    """(year, y, x) — converted-vs-baseline, per year, on Gate D1's own criteria."""
    is_water = ds["ndwi"].values > gate_d1.NDWI_WATER
    base, zone = strips["water"], strips["shore_zone"]
    held_land = gate_d1._persist(~is_water, gate_d1.PERSIST_YEARS)
    held_water = gate_d1._persist(is_water, gate_d1.PERSIST_YEARS)
    return ((base & held_land & zone) | (~base & held_water & zone))


#: Registered §2.3b. Two exclusion rules, neither neutral, and the answer is the bracket.
EXCLUSIONS = ("centre", "overlap")


def null_centres(ds, strips: dict, radius_km: float, works: pd.DataFrame,
                 exclude: str) -> tuple[np.ndarray, np.ndarray, float]:
    """Candidate box centres on the baseline shoreline, and the share the rule removed.

    ``exclude="centre"``   registered §2.3a: drop centres inside a works radius. **Contaminated** —
                           59.9% (Landsat) / 81.0% (S2) of surviving boxes still OVERLAP a works
                           site, so the null contains the treatment and is biased towards FAIL.
    ``exclude="overlap"``  registered §2.3b: drop centres within (box radius + works radius), so no
                           box touches a works site. Leaves only the least-developed 40% / 19% of
                           the shoreline, so it is biased towards PASS.
    """
    from scipy import ndimage

    res_km = float(ds.attrs["res_m"]) / 1000.0
    shore = strips["water"] & ~ndimage.binary_erosion(strips["water"])
    ys, xs = np.nonzero(shore)
    if not len(ys):
        return ys, xs, 0.0
    rad = round(radius_km / res_km)
    keep = np.ones(len(ys), dtype=bool)
    for _, w in works.iterrows():
        wr, wc = _grid_index(ds, w["lon"], w["lat"])
        wrad = round(w["radius_km"] / res_km)
        reach = wrad if exclude == "centre" else wrad + rad
        keep &= ~((np.abs(ys - wr) <= reach) & (np.abs(xs - wc) <= reach))
    return ys[keep], xs[keep], float(1.0 - keep.mean())


def spatial_null(ds, strips: dict, radius_km: float, works: pd.DataFrame,
                 exclude: str = "centre", n: int = N_NULL_BOXES,
                 seed: int = SEED, year_index: int = -1) -> np.ndarray:
    """Converted area in ``n`` random same-size boxes on the baseline shoreline. Registered §2.3a/b.

    This is the floor a site has to clear, measured on the same coastline in the same years — the
    project's standard move, applied here because "any converted pixel in a 3 km box" is passed by
    a shoreline that wobbles by one pixel.

    ⚠ Boxes overlap heavily whichever rule is used: a 27 km coast cannot hold 200 independent
    2-3 km boxes. **Neither bound is the answer; the bracket is** — see :data:`EXCLUSIONS`.
    """
    rng = np.random.default_rng(seed)
    res_km = float(ds.attrs["res_m"]) / 1000.0
    px_km2 = res_km ** 2
    conv = _cumulative_converted(ds, strips)[year_index]

    ys, xs, _ = null_centres(ds, strips, radius_km, works, exclude)
    if not len(ys):
        return np.array([])

    rad = round(radius_km / res_km)
    pick = rng.choice(len(ys), size=min(n, len(ys)), replace=len(ys) < n)
    out = []
    for i in pick:
        r, c = ys[i], xs[i]
        sl = (slice(max(0, r - rad), r + rad), slice(max(0, c - rad), c + rad))
        out.append(conv[sl].sum() * px_km2)
    return np.asarray(out)


def null_by_year(ds, strips: dict, radius_km: float, works: pd.DataFrame, exclude: str,
                 n: int = N_NULL_BOXES, seed: int = SEED) -> np.ndarray:
    """The null's ``NULL_PCTL`` percentile **for every annual composite**, one value per year.

    Same box centres in every year — a redrawn sample each year would put sampling noise into the
    threshold's own time series and make the "first year cleared" a coin flip.
    """
    rng = np.random.default_rng(seed)
    res_km = float(ds.attrs["res_m"]) / 1000.0
    px_km2 = res_km ** 2
    conv = _cumulative_converted(ds, strips)

    ys, xs, _ = null_centres(ds, strips, radius_km, works, exclude)
    if not len(ys):
        return np.full(conv.shape[0], np.nan)
    rad = round(radius_km / res_km)
    pick = rng.choice(len(ys), size=min(n, len(ys)), replace=len(ys) < n)
    slices = [(slice(max(0, ys[i] - rad), ys[i] + rad), slice(max(0, xs[i] - rad), xs[i] + rad))
              for i in pick]
    out = []
    for i in range(conv.shape[0]):
        areas = np.array([conv[i][sl].sum() * px_km2 for sl in slices])
        out.append(float(np.percentile(areas, NULL_PCTL)))
    return np.asarray(out)


def score_sites(ds, strips: dict, works: pd.DataFrame = KNOWN_WORKS) -> pd.DataFrame:
    """What the blind change map contains at each known site, against the registered §2.3a null."""
    cmap = change_map(ds, strips)
    conv_by_year = _cumulative_converted(ds, strips)
    years = ds["year"].values
    res_km = float(ds.attrs["res_m"]) / 1000.0
    px_km2 = res_km ** 2

    rows = []
    for _, w in works.iterrows():
        rr, cc = _grid_index(ds, w["lon"], w["lat"])
        rad = round(w["radius_km"] / res_km)
        sl = (slice(max(0, rr - rad), rr + rad), slice(max(0, cc - rad), cc + rad))

        row = {"name": w["name"].split(" (")[0],
               "works_years": f"{w['start_year']}-{w['end_year']}"}
        for k, m in cmap.items():
            row[f"{k}_km2"] = float(m[sl].sum() * px_km2)
        row["converted_km2"] = row["water_to_land_km2"] + row["land_to_water_km2"]

        lo = w["start_year"] + TIMING_SLACK[0]
        hi = w["end_year"] + TIMING_SLACK[1]
        row["timing_window"] = f"{lo}-{hi}"

        for ex in EXCLUSIONS:
            # ⚠ The null is recomputed FOR EACH YEAR. Comparing year i's site area against the
            # FINAL year's null p95 compares two different quantities: conversion accumulates
            # everywhere, so an early year is scored against a threshold from a coast that had
            # decades more time to change, and every site then "first clears" in year one.
            per_year = null_by_year(ds, strips, w["radius_km"], works, ex)
            thr = per_year[-1]
            row[f"p95_{ex}"] = thr
            row[f"over_{ex}"] = (row["converted_km2"] / thr
                                 if thr and np.isfinite(thr) else np.nan)
            first = np.nan
            for i, yr in enumerate(years):
                t_i = per_year[i]
                if np.isfinite(t_i) and conv_by_year[i][sl].sum() * px_km2 > t_i:
                    first = float(yr)
                    break
            row[f"first_year_{ex}"] = first
            row[f"spatial_{ex}"] = bool(np.isfinite(thr) and row["converted_km2"] > thr)
            row[f"timing_{ex}"] = bool(np.isfinite(first) and lo <= first <= hi)

        # Registered §2.3b: both bounds -> DETECTED, neither -> NOT DETECTED, else BRACKETED.
        hits = sum(row[f"spatial_{ex}"] and row[f"timing_{ex}"] for ex in EXCLUSIONS)
        row["outcome"] = ("DETECTED" if hits == len(EXCLUSIONS)
                          else "NOT DETECTED" if hits == 0 else "BRACKETED")
        rows.append(row)
    return pd.DataFrame(rows)


def verdict(tab: pd.DataFrame, ds) -> tuple[str, str]:
    """§2.3's kill condition under §2.3b: DETECTED / NOT DETECTED / BRACKETED, per site."""
    covered = tab[tab["works_years"].str.split("-").str[1].astype(int) >= int(ds["year"].min())]
    if covered.empty:
        return ("NOT APPLICABLE",
                (f"no known works fall inside this sensor's window ({int(ds['year'].min())}-"
                 f"{int(ds['year'].max())})"))
    counts = covered["outcome"].value_counts().to_dict()
    detail = ", ".join(f"{n} {k.lower()}" for k, n in counts.items())
    if counts.get("DETECTED", 0) == len(covered):
        return "PASS", f"all {len(covered)} known works clear both null bounds and the timing window"
    if counts.get("NOT DETECTED", 0) == len(covered):
        return ("FAIL", (f"all {len(covered)} known works are invisible against both null bounds — "
                         "§2.3's kill condition is met"))
    return ("BRACKETED", (f"{detail} of {len(covered)} known works. ⚠ Not a soft pass: a 27 km "
                          "coastline cannot supply a spatial null disjoint from 2-3 km works "
                          "boxes, so the test cannot decide"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--sensor", choices=("s2", "landsat", "both"), default="both")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 200, "display.float_format", lambda v: f"{v:.4f}")

    print("=" * 104)
    print("GATE D2 — retrospective detection of known coastal works, without being told where")
    print("=" * 104)
    print("⚠ The known-works list below was committed BEFORE any change map was opened.")
    print("\n--- known works on the Jordanian coast, from public sources ---")
    for _, w in KNOWN_WORKS.iterrows():
        print(f"\n  {w['name']}  ({w['start_year']}-{w['end_year']})")
        print(f"      at      : {w['lat']:.4f} N, {w['lon']:.4f} E  (+/- {w['radius_km']:.1f} km)")
        print(f"      what    : {w['what']}")
        print(f"      source  : {w['source']}")

    for sensor in (("s2", "landsat") if args.sensor == "both" else (args.sensor,)):
        ds = C.build(sensor)
        strips = gate_d1.build_strips(ds)
        tab = score_sites(ds, strips)
        print(f"\n{'-' * 104}\n{sensor.upper()}  {int(ds['year'].min())}-{int(ds['year'].max())} "
              f"at {ds.attrs['res_m']:.0f} m")

        print("\n  --- how much of the coast each exclusion rule removes (registered §2.3b) ---")
        for ex in EXCLUSIONS:
            shares = [null_centres(ds, strips, w["radius_km"], KNOWN_WORKS, ex)[2]
                      for _, w in KNOWN_WORKS.iterrows()]
            print(f"    {ex:8s} removes {min(shares):.1%}-{max(shares):.1%} of shoreline centres")

        cols = ["name", "works_years", "converted_km2", "surface_changed_km2",
                "p95_centre", "over_centre", "first_year_centre",
                "p95_overlap", "over_overlap", "first_year_overlap",
                "timing_window", "outcome"]
        print("\n  --- each site against BOTH null bounds ---")
        print(tab[cols].to_string(index=False))

        tag, why = verdict(tab, ds)
        print(f"\n  VERDICT ({sensor}): {tag}\n    {why}")

    print("\n⚠ Registered §2.3b: neither null bound is the answer. The centre-excluded null still")
    print("  contains the works and is biased to FAIL; the overlap-excluded null keeps only the")
    print("  least-developed coast and is biased to PASS. Report the bracket.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

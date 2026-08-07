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


def score_sites(ds, strips: dict, works: pd.DataFrame = KNOWN_WORKS) -> pd.DataFrame:
    """What the blind change map contains at each known site, and when it first appeared."""
    cmap = change_map(ds, strips)
    res_km = float(ds.attrs["res_m"]) / 1000.0
    px_km2 = res_km ** 2
    rows = []
    for _, w in works.iterrows():
        rr, cc = _grid_index(ds, w["lon"], w["lat"])
        rad = round(w["radius_km"] / res_km)
        sl = (slice(max(0, rr - rad), rr + rad), slice(max(0, cc - rad), cc + rad))
        row = {"name": w["name"], "works_years": f"{w['start_year']}-{w['end_year']}"}
        for k, m in cmap.items():
            row[f"{k}_km2"] = float(m[sl].sum() * px_km2)
        row["first_w2l_year"] = first_year_flagged(ds, strips, "water_to_land", rr, cc, rad)
        row["first_l2w_year"] = first_year_flagged(ds, strips, "land_to_water", rr, cc, rad)
        row["detected"] = bool((row["water_to_land_km2"] + row["land_to_water_km2"]) > 0
                               or row["surface_changed_km2"] > 0)
        rows.append(row)
    return pd.DataFrame(rows)


def verdict(tab: pd.DataFrame, ds) -> tuple[str, str]:
    """§2.3's kill condition, applied to the works this sensor could physically have seen."""
    covered = tab[tab["works_years"].str.split("-").str[1].astype(int) >= int(ds["year"].min())]
    if covered.empty:
        return ("NOT APPLICABLE",
                (f"no known works fall inside this sensor's window ({int(ds['year'].min())}-"
                 f"{int(ds['year'].max())})"))
    missed = covered[~covered["detected"]]
    if len(missed):
        return ("FAIL", (f"{len(missed)} of {len(covered)} known works invisible in the blind "
                         f"change map: {', '.join(missed['name'])}"))
    return ("PASS", (f"all {len(covered)} known works inside this sensor's window appear in the "
                     "blind change map"))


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
        print(tab.to_string(index=False))
        tag, why = verdict(tab, ds)
        print(f"\n  VERDICT ({sensor}): {tag}\n    {why}")

    return 0


if __name__ == "__main__":
    sys.exit(main())

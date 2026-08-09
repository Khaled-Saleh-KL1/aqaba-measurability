"""The Aqaba Marine Reserve — the gazetted boundary, and the 350 m marine band inside it.

    python -m aqaba_chl.benthic.reserve

WHY THIS MODULE EXISTS
----------------------
Every previous gate in this project used ``coastal.composites.RESERVE`` — the box
``(34.95, 29.38, 35.03, 29.48)``, registered as "the Aqaba Marine Reserve stretch". That box is
**7.8 x 11.1 km, about 87 km²**. The gazetted reserve is **2.8 km²**.

The box was the right object for what it was used for: Gate B1 counted thermal pixels in a
*stretch of coast*, and Gate D1 reported shoreline conversion inside a *buffer*. It is the wrong
denominator for Gate F2, whose kill condition is a **fraction of the Reserve**. Scoring
"what share of the Reserve is optically visible" against an 87 km² box that runs out to 900 m
water would divide by roughly 35× too much and fail the gate by construction — the same class of
error as Gate A's original bar, which no candidate could pass.

⚠ **So this module does not replace the box; it adds the gazetted polygon beside it.** Gates
B1/B2/D1 keep their denominator and their published numbers. Gate F states which of the two it is
using, every time.

THE BOUNDARY, AND WHERE IT COMES FROM
-------------------------------------
`Aqaba Marine Reserve Management Plan 2022-2026 <https://www.undp.org/sites/g/files/zskgke326/
files/2023-03/AMR%20Managemnt%20Plan%202022-2026.pdf>`_ (UNDP / ASEZA / Ministry of Environment),
Figure 3, "Aqaba Marine Reserve Boundaries with coordinates" — a table of **12 vertices** credited
to ASEZA, 2020. The plan's own text:

    "The AMR extends over 7km in length from the Passenger Terminal in the north to the Royal
    Diving Club in the southern boundary limit of the AMR. The park's terrestrial boundary
    currently lies 50 m east of the Mean High-Water Mark (MHWM) and the marine boundary lying
    350m west of the MHWM."

and its data sheet: declared **8 December 2020**, IUCN Category VI, **2.8 km² of 96 km²** of
Jordanian territorial water (3%), **7 km of 27 km** of coastline (26%), managed by ASEZA.

⚠ **The coordinates are in Jordan Transverse Mercator (EPSG:3066), not UTM.** The plan calls them
"UTM coordinates". They are not: a UTM 36N northing at this latitude is ~3,264,000 and these read
~255,000-261,000. Read as UTM they are unusable; read as JTM they land on the Aqaba coast at
34.964-34.978 E, 29.399-29.459 N — the southern Jordanian shore, matching the data sheet's stated
location, "Southern Beach, Aqaba". **Identified by transformation, not assumed** — EPSG:28191,
EPSG:28193 and EPSG:2039 were each tested and each put the reserve in a different country.

⚠ **Vertex 2's northing is illegible in the source.** The scan reads ``2614.6``, which is not a
coordinate. It sits between vertex 1 (261367) and vertex 3 (259990) and is the seaward partner of
vertex 1, so it is recorded here as **261416** with the uncertainty declared. Across every
reading consistent with the digits the polygon area spans **2.571 - 2.610 km², a 1.5% range** —
see :func:`verify`. **Nothing in Gate F depends on it**: the marine band is constructed from the
measured waterline and the Reserve's alongshore extent, and the northern terminus moves that
extent by at most 51 m out of 6,700.

HOW THE TWELVE VERTICES ARE ORGANISED
-------------------------------------
They are **six cross-shore pairs**, not a traced outline. Odd vertices are landward, even are
seaward, and the measured pair separations are 514 / 423 / 398 / 408 / 399 / 5 m against the
50 + 350 = 400 m corridor the text specifies. The last pair is 5 m apart — the southern terminus,
where the two chains meet.

Six alongshore points over 7 km is **1.2 km vertex spacing**, so the polygon is a coarse outline
that cannot follow the waterline. That is why :func:`marine_band` exists.

TWO ROUTES TO THE RESERVE, AND THEY AGREE
-----------------------------------------
Per the standing method — *when two routes to the same quantity exist, compute both and compare*:

    gazetted polygon, shoelace in JTM          2.577 km²   against a published 2.8
    landward chain path length                 7.596 km    against a published 7 km
    constructed 350 m marine band              see verify()  against a published 2.45 km²
                                                            (7 km x 350 m)

and the boundary was checked against our own measured waterline before anything was built on it:
**5 of 6 landward vertices fall on land and 5 of 6 seaward vertices fall in water** on the 2015-17
Sentinel-2 composite. Both exceptions have named physical causes rather than being slop:

- the southern terminus (vertices 11/12, 5 m apart) sits on the beach, so its seaward member
  reads land;
- the landward vertex at (303791, 255807) reads water because it falls inside the **Tala Bay
  marina basin** — a detached artificial water body, which is precisely the eleventh silent trap
  recorded in ``decisions.md`` on 2026-08-07. :func:`marine_band` measures distance from the
  **largest connected water component** for exactly this reason, so the marina cannot contribute
  a shoreline.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np

log = logging.getLogger(__name__)

#: Jordan Transverse Mercator. The CRS the management plan's Figure 3 table is actually in.
JTM = "EPSG:3066"

#: UTM 36N — the grid every optical product in this project is built on.
EPSG = 32636

#: The 12 gazetted vertices, verbatim from Figure 3 of the AMR Management Plan 2022-2026,
#: in JTM metres. Odd = landward (50 m east of MHWM), even = seaward (350 m west of MHWM).
#:
#: ⚠ Vertex 2's northing is reconstructed — the source reads ``2614.6``. See the module docstring.
AMR_VERTICES_JTM: tuple[tuple[int, int], ...] = (
    (303763, 261367), (303251, 261416),   # 1, 2   northern terminus (Passenger Terminal)
    (302907, 259990), (302485, 260020),   # 3, 4
    (303563, 258217), (303167, 258253),   # 5, 6
    (303317, 257340), (302909, 257339),   # 7, 8
    (303791, 255807), (303402, 255897),   # 9, 10  landward point falls in the Tala Bay marina
    (302664, 254716), (302669, 254716),   # 11, 12 southern terminus (Royal Diving Club)
)

#: Index 2 is unreadable in the source; these are the readings consistent with its digits.
#: :func:`verify` reports the area under each so the choice can be seen to not matter.
VERTEX_2_N_CANDIDATES = (261406, 261416, 261467)

#: Published figures, for the cross-check. AMR Management Plan 2022-2026 data sheet.
PUBLISHED_TOTAL_KM2 = 2.8
PUBLISHED_COAST_KM = 7.0
PUBLISHED_JORDAN_TERRITORIAL_KM2 = 96.0
PUBLISHED_JORDAN_COAST_KM = 27.0

#: Marine boundary, metres west of the Mean High-Water Mark. From the plan's own text.
MARINE_WIDTH_M = 350.0

#: Terrestrial boundary, metres east of the MHWM. Carried for completeness; Variable F is marine.
TERRESTRIAL_WIDTH_M = 50.0

#: 7 km x 350 m — the marine area the plan's own definition implies, and the bar the constructed
#: band is checked against.
PUBLISHED_MARINE_KM2 = PUBLISHED_COAST_KM * MARINE_WIDTH_M / 1000.0


def landward() -> list[tuple[int, int]]:
    """The six landward vertices, north to south, in JTM metres."""
    return list(AMR_VERTICES_JTM[0::2])


def seaward() -> list[tuple[int, int]]:
    """The six seaward vertices, north to south, in JTM metres."""
    return list(AMR_VERTICES_JTM[1::2])


def ring_jtm() -> list[tuple[int, int]]:
    """The gazetted polygon as a closed ring: landward north-to-south, seaward south-to-north."""
    return landward() + seaward()[::-1]


def _shoelace(pts) -> float:
    """Polygon area in the units of ``pts``, squared. Sign discarded — orientation is not fixed."""
    x, y = np.asarray(pts, dtype=float).T
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def gazetted_area_km2() -> float:
    """Area of the 12-vertex gazetted polygon, by shoelace in JTM. Compare to 2.8 km²."""
    return _shoelace(ring_jtm()) / 1e6


def alongshore_km() -> float:
    """Path length of the landward chain. Compare to the published 7 km."""
    return float(np.sum(np.hypot(*np.diff(np.asarray(landward(), dtype=float), axis=0).T))) / 1000.0


def to_crs(pts, src: str = JTM, dst: str | int = EPSG) -> list[tuple[float, float]]:
    """Reproject a list of (x, y). ``always_xy`` so the axis order is lon/lat, never lat/lon."""
    import pyproj
    tr = pyproj.Transformer.from_crs(src, dst, always_xy=True)
    xs, ys = tr.transform(*zip(*pts))
    return list(zip(np.atleast_1d(xs), np.atleast_1d(ys)))


def bbox_wgs84(pad_deg: float = 0.0) -> tuple[float, float, float, float]:
    """Lon/lat bounding box of the gazetted polygon: (lon_min, lat_min, lon_max, lat_max)."""
    lonlat = to_crs(AMR_VERTICES_JTM, JTM, 4326)
    lons, lats = zip(*lonlat)
    return (min(lons) - pad_deg, min(lats) - pad_deg, max(lons) + pad_deg, max(lats) + pad_deg)


def northing_span_utm() -> tuple[float, float]:
    """The Reserve's alongshore extent as a UTM 36N northing range, (south, north).

    ⚠ **This is an approximation of "alongshore", and it is honest only because this coast runs
    nearly north-south.** At the AMR the shoreline bears about 10-15° off north, so a northing
    band and a true alongshore band differ by a few percent at the ends. Stated rather than
    hidden; a shore-following parameterisation would be a different and heavier object, and the
    quantity it would change — the *denominator* of the visible fraction — is reported both ways
    by :func:`verify` against the published area.
    """
    ys = [y for _, y in to_crs(AMR_VERTICES_JTM)]
    return float(min(ys)), float(max(ys))


def marine_band(x: np.ndarray, y: np.ndarray, water: np.ndarray, res_m: float,
                width_m: float = MARINE_WIDTH_M) -> dict[str, np.ndarray]:
    """The Reserve's marine area on a UTM 36N grid: gulf water within ``width_m`` of the shore.

    ``water`` is a boolean water mask on the ``(y, x)`` grid — for optical composites, ``NDWI > 0``
    from the baseline years. Returns the band plus the intermediate masks, because a caller that
    cannot inspect ``gulf`` and ``dist_m`` cannot tell a real coverage number from a masking bug.

    ⚠ **Distance is measured to the EASTERN (Jordanian) land only, and from the largest connected
    water body only.** Two separate traps, both already paid for in this project:

    1. The AOI contains Egypt and Israel as well as Jordan. A plain distance-to-land transform
       would put Sinai coastline into a Jordanian statistic.
    2. Sentinel-2 at 20 m resolves 239 detached inland water bodies over this AOI, the Tala Bay
       marina among them, and one of the gazetted landward vertices falls inside it. Buffering
       from any water pixel would draw a "shoreline" around a marina basin and inflate the band.
       (``decisions.md`` 2026-08-07, the eleventh silent trap.)
    """
    from scipy import ndimage

    lab, n = ndimage.label(water)
    gulf = water if n <= 1 else (lab == (np.bincount(lab.ravel())[1:].argmax() + 1))

    # The eastern shoreline, per image row: the largest x-index that is gulf. Land east of it is
    # Jordan. Rows with no gulf water contribute nothing.
    east_land = np.zeros_like(gulf, dtype=bool)
    for i in range(gulf.shape[0]):
        idx = np.flatnonzero(gulf[i])
        if idx.size:
            east_land[i, idx.max() + 1:] = True
    east_land &= ~gulf

    dist_m = ndimage.distance_transform_edt(~east_land) * res_m

    y0, y1 = northing_span_utm()
    in_span = np.broadcast_to(((y >= y0) & (y <= y1))[:, None], gulf.shape)

    return {
        "gulf": gulf,
        "east_land": east_land,
        "dist_m": dist_m,
        "in_span": in_span,
        "band": gulf & (dist_m <= width_m) & in_span,
        "n_water_bodies": int(n),
    }


def corridor(x: np.ndarray, y: np.ndarray, water: np.ndarray, res_m: float,
             seaward_m: float = MARINE_WIDTH_M,
             landward_m: float = TERRESTRIAL_WIDTH_M) -> dict[str, np.ndarray]:
    """The **whole** gazetted Reserve: 350 m of sea plus 50 m of land, over its alongshore extent.

    :func:`marine_band` is the right region for a question about the seafloor. It is the wrong one
    for a question about the **shoreline**, because a land/water conversion happens *at* the
    waterline and therefore straddles both sides of it. Gate D1 measures exactly that, so it needs
    this corridor rather than the band.

    Returns ``sea``, ``land`` and their union ``corridor``. Total area should come to roughly the
    published 2.8 km² — 7 km x 400 m — and :func:`verify` prints it against that figure.
    """
    from scipy import ndimage

    m = marine_band(x, y, water, res_m, width_m=seaward_m)
    gulf, in_span = m["gulf"], m["in_span"]

    # Distance from the gulf, evaluated on land: how far inland a pixel sits from the waterline.
    dist_from_gulf = ndimage.distance_transform_edt(~gulf) * res_m
    east = m["east_land"]

    sea = m["band"]
    land = east & (dist_from_gulf <= landward_m) & in_span
    return {"sea": sea, "land": land, "corridor": sea | land, "gulf": gulf,
            "dist_m": m["dist_m"], "in_span": in_span}


def verify(sensor: str = "s2") -> dict[str, float]:
    """Print every cross-check on the Reserve geometry, and return the numbers.

    Route 1 is the gazetted polygon; route 2 is the band constructed from our own measured
    waterline. Neither is trusted because it looks right — they are compared against each other
    and against the two figures the management plan publishes.
    """
    import xarray as xr

    from ..coastal import composites

    out: dict[str, float] = {}
    out["gazetted_km2"] = gazetted_area_km2()
    out["alongshore_km"] = alongshore_km()

    print("THE GAZETTED POLYGON — AMR Management Plan 2022-2026, Figure 3 (ASEZA 2020)")
    print("  vertices                       12, as 6 cross-shore pairs")
    print(f"  CRS, identified not assumed    {JTM} (Jordan Transverse Mercator)")
    lo = bbox_wgs84()
    print(f"  lon/lat extent                 {lo[0]:.4f} .. {lo[2]:.4f} E, {lo[1]:.4f} .. {lo[3]:.4f} N")
    print(f"  area, shoelace in JTM          {out['gazetted_km2']:.3f} km2"
          f"   against a published {PUBLISHED_TOTAL_KM2} km2"
          f"  ({out['gazetted_km2'] / PUBLISHED_TOTAL_KM2:.0%})")
    print(f"  landward chain path length     {out['alongshore_km']:.3f} km"
          f"    against a published {PUBLISHED_COAST_KM:.0f} km")
    widths = [float(np.hypot(a[0] - b[0], a[1] - b[1])) for a, b in zip(landward(), seaward())]
    print(f"  cross-shore pair widths        {', '.join(f'{w:.0f}' for w in widths)} m"
          f"   against {TERRESTRIAL_WIDTH_M:.0f} + {MARINE_WIDTH_M:.0f} = "
          f"{TERRESTRIAL_WIDTH_M + MARINE_WIDTH_M:.0f} m")

    print("\n  vertex-2 northing is illegible in the source — area under each candidate reading:")
    for cand in VERTEX_2_N_CANDIDATES:
        # ⚠ Vertex order matters and getting it wrong is silent. The ring is landward
        # north-to-south then seaward south-to-north, so the replaced vertex 2 is the LAST
        # element, not the first. Splicing it in at the front gives a self-intersecting bowtie
        # whose shoelace area is finite, plausible and wrong (2.218 against 2.577 km2).
        ring = landward() + seaward()[:0:-1] + [(303251, cand)]
        print(f"    N = {cand}   {_shoelace(ring) / 1e6:.4f} km2")

    ds = xr.open_dataset(composites.CACHE / f"{sensor}_annual.nc")
    res_m = float(ds.attrs["res_m"])
    water = composites.baseline_water(ds)
    x, y = ds["x"].values, ds["y"].values
    m = marine_band(x, y, water, res_m)
    px_km2 = (res_m / 1000.0) ** 2

    out["band_km2"] = float(m["band"].sum()) * px_km2
    out["res_m"] = res_m

    print(f"\nTHE CONSTRUCTED MARINE BAND — {sensor} composite at {res_m:.0f} m, "
          f"{MARINE_WIDTH_M:.0f} m from our own measured waterline")
    print(f"  detached water bodies in AOI   {m['n_water_bodies']}  (all excluded; the gulf is the "
          f"largest connected component)")
    print(f"  band area                      {out['band_km2']:.3f} km2"
          f"   against a published {PUBLISHED_MARINE_KM2:.2f} km2 (7 km x 350 m)"
          f"  ({out['band_km2'] / PUBLISHED_MARINE_KM2:.0%})")
    # The published 2.45 uses a coastline rounded to 7 km. Against the length we actually measured
    # off the gazetted chain the two routes agree far more tightly, and that is the real check —
    # a 9% "discrepancy" that is entirely the rounding of its own input is not a discrepancy.
    implied = out["alongshore_km"] * MARINE_WIDTH_M / 1000.0
    out["band_vs_measured_length"] = out["band_km2"] / implied
    print(f"  ... against the MEASURED length {implied:.3f} km2 "
          f"({out['alongshore_km']:.3f} km x {MARINE_WIDTH_M:.0f} m)"
          f"  ({out['band_vs_measured_length']:.1%})")

    cor = corridor(x, y, water, res_m)
    out["corridor_km2"] = float(cor["corridor"].sum()) * px_km2
    out["corridor_land_km2"] = float(cor["land"].sum()) * px_km2
    print(f"\n  whole corridor (350 m sea + {TERRESTRIAL_WIDTH_M:.0f} m land)"
          f"  {out['corridor_km2']:.3f} km2   against a published {PUBLISHED_TOTAL_KM2} km2"
          f"  ({out['corridor_km2'] / PUBLISHED_TOTAL_KM2:.0%})")
    print(f"    of which land                 {out['corridor_land_km2']:.3f} km2")
    print("    ⚠ This, not the band, is the region for a SHORELINE question — a land/water")
    print("      conversion happens at the waterline and straddles both sides of it (Gate D1).")

    # The vertex probe — the check that decided whether any of this was trustworthy.
    ndwi = ds["ndwi"].isel(year=slice(0, composites.BASELINE_YEARS)).median("year")
    hits = {"landward": [], "seaward": []}
    for name, pts in (("landward", landward()), ("seaward", seaward())):
        for px, py in to_crs(pts):
            hits[name].append(float(ndwi.sel(x=px, y=py, method="nearest").values))
    n_land_ok = sum(v <= 0 for v in hits["landward"])
    n_sea_ok = sum(v > 0 for v in hits["seaward"])
    out["vertices_as_expected"] = float(n_land_ok + n_sea_ok)
    print("\n  vertex probe against our own waterline (NDWI > 0 is water)")
    print(f"    landward on land             {n_land_ok}/6   "
          f"NDWI {', '.join(f'{v:+.3f}' for v in hits['landward'])}")
    print(f"    seaward in water             {n_sea_ok}/6   "
          f"NDWI {', '.join(f'{v:+.3f}' for v in hits['seaward'])}")
    print("    the two exceptions are named, not slop: the southern terminus sits on the beach,")
    print("    and the landward vertex at (303791, 255807) falls inside the Tala Bay marina basin")

    print("\nFOR CONTRAST — the box every earlier gate used, coastal.composites.RESERVE")
    r = composites.RESERVE
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", EPSG, always_xy=True)
    bx0, by0 = tr.transform(r[0], r[1])
    bx1, by1 = tr.transform(r[2], r[3])
    box_km2 = abs(bx1 - bx0) * abs(by1 - by0) / 1e6
    out["legacy_box_km2"] = box_km2
    print(f"  {r}")
    print(f"  area                           {box_km2:.1f} km2 — "
          f"{box_km2 / PUBLISHED_TOTAL_KM2:.0f}x the gazetted reserve")
    print("  ⚠ correct for Gates B1/B2/D1, which report over a STRETCH of coast.")
    print("    Wrong as the denominator of a 'fraction of the Reserve'. Gate F2 uses the band.")
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--sensor", choices=("s2", "landsat"), default="s2")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    verify(args.sensor)
    return 0


if __name__ == "__main__":
    sys.exit(main())

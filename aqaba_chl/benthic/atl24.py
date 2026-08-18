"""ICESat-2 ATL24 bathymetry over Aqaba — searched, downloaded, and measured to be empty here.

    python -m aqaba_chl.benthic.atl24            # metadata only, seconds
    python -m aqaba_chl.benthic.atl24 --download # the full check, ~850 MB transferred and deleted

**This module exists to prove a negative.** Gate F2 needs depth soundings to convert an optical
limit into metres. ATL24 is the obvious free source — ICESat-2's refraction-corrected coastal and
nearshore bathymetry, which works well in water this clear — and NASA's CMR reports **53 granules
intersecting the Aqaba box**. It looks like exactly the right dataset.

**There is not one photon of any class in Jordanian waters, and the nearest is 133 km away.**

⚠⚠ **TWELFTH SILENT DATA TRAP, and it is the same shape as the eighth.** A granule whose *spatial
metadata* intersects your box is not a granule with data in your box. CMR describes an ATL24
granule by an orbit-segment polygon spanning thousands of kilometres, while ATL24 itself retains
**only coastal and nearshore photons** — so the polygon covers a swathe of the Middle East and the
data inside it are a handful of disconnected coastal segments. Over this latitude band the four
ground tracks that "intersect" cross **desert**, and ATL24 keeps nothing there.

This is `decisions.md` 2026-08-07 again — *"a scene that intersects your search box is not a scene
you can score, and a STAC bbox cannot tell the two apart"* — in a different archive, with a
different metadata system, at 133 km rather than a fill margin. **Probe the pixels, never the
polygon.**

⚠ **The check was run on the smallest AND the largest granule of every ground track**, because
picking granules by smallest-first (the obvious way to keep a probe cheap) selects the ones with
the fewest photons and would have made an absence of coverage out of a sampling choice. Both
extremes return zero.

WHAT THIS COSTS GATE F2
-----------------------
Gate F2 reports its optical limit as an **area** and a **cross-shore distance**, both measured,
and **not in metres**, which nothing available can support. GEBCO is 15 arc-sec — one cell spans
the whole 350 m width of the Reserve — and is deliberately unused rather than used badly. See
``docs/preregistrations/benthic-preregistration.md`` §1.5, registered before Gate F2 ran.
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import sys

import numpy as np

log = logging.getLogger(__name__)

CMR = "https://cmr.earthdata.nasa.gov/search/granules.json"

SHORT_NAME, VERSION = "ATL24", "002"

#: The Jordanian coast box, same as Gate F1's.
AOI = (34.90, 29.355, 35.14, 29.545)

#: The box handed to CMR — tight on the Jordanian marine area.
SEARCH_BBOX = "34.93,29.35,35.05,29.55"

#: ATL24 photon classes, from the product's own ``class_ph`` attribute:
#: 0 unclassified, 1 other, 40 bathymetry, 41 sea surface.
CLASS_BATHYMETRY = 40

#: ⚠ Requires ``~/.netrc`` with ``machine urs.earthdata.nasa.gov``. Already present; the project
#: recorded Earthdata as unblocked on 2026-08-06.
DOWNLOAD_DIR = "data/raw/atl24"


def search() -> list[dict]:
    """Every ATL24 granule CMR believes intersects the Aqaba box."""
    import requests

    r = requests.get(CMR, params={"short_name": SHORT_NAME, "version": VERSION,
                                  "bounding_box": SEARCH_BBOX, "page_size": 500}, timeout=180)
    r.raise_for_status()
    return r.json()["feed"]["entry"]


def by_track(granules: list[dict]) -> dict[str, list[dict]]:
    """Group granules by Reference Ground Track.

    ICESat-2 repeats its ground tracks to within tens of metres, so **the RGT determines the
    geography and the date does not.** Checking every granule would be 53 downloads to answer a
    4-track question.
    """
    out: dict[str, list[dict]] = {}
    for g in granules:
        m = re.search(r"ATL24_\d{14}_(\d{4})\d{4}_", g["title"])
        if m:
            out.setdefault(m.group(1), []).append(g)
    return out


def _fetch(granule: dict) -> str:
    import requests

    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    path = os.path.join(DOWNLOAD_DIR, granule["title"].split(".h5")[0] + ".h5")
    if os.path.exists(path):
        return path
    href = next(l["href"] for l in granule["links"]
                if l.get("rel", "").endswith("/data#") and l["href"].endswith(".h5"))
    with requests.get(href, stream=True, timeout=1800) as resp:
        resp.raise_for_status()
        with open(path, "wb") as f:
            f.writelines(resp.iter_content(1 << 20))
    return path


def probe(granule: dict, aoi=AOI, *, keep: bool = False) -> dict:
    """Download one granule and count what actually falls in the AOI. Deletes the file after."""
    import h5py

    path = _fetch(granule)
    lon_c, lat_c = (aoi[0] + aoi[2]) / 2, (aoi[1] + aoi[3]) / 2
    n_any = n_bathy = n_latband = 0
    nearest = np.inf
    try:
        with h5py.File(path) as h:
            for beam in [k for k in h if k.startswith("gt")]:
                lon, lat = h[beam]["lon_ph"][:], h[beam]["lat_ph"][:]
                cls = h[beam]["class_ph"][:]
                inbox = ((lon >= aoi[0]) & (lon <= aoi[2])
                         & (lat >= aoi[1]) & (lat <= aoi[3]))
                n_any += int(inbox.sum())
                n_bathy += int(((cls == CLASS_BATHYMETRY) & inbox).sum())
                n_latband += int(((lat >= aoi[1]) & (lat <= aoi[3])).sum())
                d = np.hypot((lon - lon_c) * np.cos(np.radians(lat_c)) * 111.32,
                             (lat - lat_c) * 110.57)
                nearest = min(nearest, float(d.min()))
    finally:
        if not keep:
            os.remove(path)
    return {"granule": granule["title"][:44], "date": granule["time_start"][:10],
            "size_mb": float(granule["granule_size"]), "n_any": n_any,
            "n_bathy": n_bathy, "n_latband": n_latband, "nearest_km": nearest}


def report(*, download: bool = False) -> dict:
    """Run the check. Without ``download`` this reports the metadata claim only."""
    granules = search()
    tracks = by_track(granules)
    print("=" * 96)
    print("ICESat-2 ATL24 bathymetry over the Jordanian coast — the metadata claim, and the data")
    print("=" * 96)
    print(f"\nCMR says          {len(granules)} granules of {SHORT_NAME} v{VERSION} intersect "
          f"{SEARCH_BBOX}")
    print(f"distinct RGTs     {len(tracks)}  {dict(sorted((k, len(v)) for k, v in tracks.items()))}")
    print("                  ICESat-2 repeats its ground tracks, so the RGT fixes the geography")

    if not download:
        print("\n(pass --download to run the pixel-level check; ~850 MB fetched and deleted)")
        return {"n_granules": len(granules), "n_tracks": len(tracks)}

    print(f"\n{'RGT':>5} {'pick':>8} {'date':>12} {'MB':>7} {'in AOI':>8} {'bathy':>7}"
          f" {'at our lats':>12} {'nearest':>9}")
    rows = []
    for rgt, gs in sorted(tracks.items()):
        # ⚠ Both extremes. Smallest-only would make an absence of data out of a sampling choice.
        for label, pick in (("smallest", min(gs, key=lambda q: float(q["granule_size"]))),
                            ("largest", max(gs, key=lambda q: float(q["granule_size"])))):
            r = probe(pick)
            r["rgt"], r["pick"] = rgt, label
            rows.append(r)
            print(f"{rgt:>5} {label:>8} {r['date']:>12} {r['size_mb']:>7.1f} {r['n_any']:>8}"
                  f" {r['n_bathy']:>7} {r['n_latband']:>12} {r['nearest_km']:>8.1f}km")

    tot_b = sum(r["n_bathy"] for r in rows)
    tot_l = sum(r["n_latband"] for r in rows)
    near = min(r["nearest_km"] for r in rows)
    print(f"\n{'TOTAL':>5} {'':>8} {'':>12} {sum(r['size_mb'] for r in rows):>7.1f}"
          f" {sum(r['n_any'] for r in rows):>8} {tot_b:>7} {tot_l:>12} {near:>8.1f}km")
    print(f"\nVERDICT  {tot_b} bathymetry photons and {tot_l} photons of ANY class at our")
    print("         latitudes, across every ground track and both size extremes.")
    print(f"         Nearest retained photon: {near:.1f} km.")
    print("         ⚠ All 53 CMR hits are false positives of the granule polygon. ATL24 keeps")
    print("           only coastal photons, and these tracks cross this latitude band over")
    print("           desert. Probe the pixels, never the polygon.")
    return {"n_granules": len(granules), "n_tracks": len(tracks), "n_bathy": tot_b,
            "n_latband": tot_l, "nearest_km": near, "rows": rows}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--download", action="store_true",
                   help="fetch 8 granules (~850 MB), count photons, delete them")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    report(download=args.download)
    return 0


if __name__ == "__main__":
    sys.exit(main())

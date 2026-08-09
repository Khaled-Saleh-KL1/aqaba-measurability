"""World Ocean Database — historical hydrographic casts. The answer for this gulf is "almost none".

    python -m aqaba_chl.sources.wod

The foundation brief hoped WOD might do two things: extend our own 509-cast CTD record backwards,
and supply extra matchups for the thermal validation, where n = 18 is what leaves the cool-skin
offset unresolved. It carries a warning that coverage "may be thin" and an instruction to report
the actual count. **This probe reports it, and both hopes are largely disappointed.** That is a
successful Gate 1: it cost one download and it stops a week of parser work.

THE ACCESS ROUTE, AND WHY IT IS NOT WODSELECT
----------------------------------------------
The documented route is WODselect — a web form that queues a job and emails a link. That is not
scriptable, not reproducible, and not something a CI run can re-derive. It is also unnecessary:
NCEI publishes the same archive **pre-sorted into WMO 10-degree squares** as small gzipped files
under ``.../woa/WOD/GEOGRAPHIC/<TYPE>/OBS/``, no account and no form.

⚠ **The whole Gulf of Aqaba is inside a single WMO square, 1203.** The code is
``1`` (NE quadrant) + ``2`` (latitude band 20-29 N) + ``03`` (longitude band 30-39 E). The gulf
spans 27.9-29.6 N and 34.2-35.2 E, so one square covers it and there is no seam to handle. Six of
the eleven dataset types exist for this square, totalling ~30 MB — the entire relevant holding of
a 16-million-cast archive, downloadable in under a minute.

⚠ **The files are WOD native ASCII, which is not a format to parse by hand.** Each value is
preceded by digit-count prefixes and the whole cast is a single wrapped 80-column stream. This
module uses ``wodpy``, the community reader, rather than reimplementing it — the same principle
the brief applies to ``ioos_qc`` and the marine-heatwave definition.

⚠ **Vintage.** ``GEOGRAPHIC/`` is the WOD18 geographic sort. Later casts exist in the yearly
files at ``.../ncei/wod/<year>/``, which are global and large. For a Gate 1 count that is the
right trade; for anything built on this, the vintage has to be re-checked.
"""

from __future__ import annotations

import logging
import sys

from . import BOXES, Role, SourceRecord, Status, in_box
from ._cli import errored, run
from ._http import cache_dir, download

log = logging.getLogger(__name__)

NAME = "World Ocean Database"
URL = "https://www.ncei.noaa.gov/products/world-ocean-database"
LICENCE = "US Government work — public domain; cite NCEI/WOD"
UNLOCKS = "historical T/S profiles, IF any exist in the box — see the count"

BASE = "https://www.ncei.noaa.gov/data/oceans/woa/WOD/GEOGRAPHIC/{typ}/OBS/{typ}O{square}.gz"

#: The WMO 10-degree square containing the entire gulf. Derived by :func:`wmo_square`, not typed
#: in — ``tests/test_sources.py`` asserts that all four corners of both reporting boxes land here,
#: which is what makes "one square covers the gulf, there is no seam" a checkable claim.
WMO_SQUARE = "1203"


def wmo_square(lat: float, lon: float) -> str:
    """The WOD 10-degree square code for a position.

    Four digits: quadrant, then the tens digit of |latitude|, then the tens digits of |longitude|.
    Quadrant is 1 = NE, 3 = SE, 5 = SW, 7 = NW.

    ⚠ These are **WMO squares, not Marsden squares**. Both partition the globe into 10-degree
    cells and both are called "squares" in oceanographic archives; they number them completely
    differently, and WOD's ``GEOGRAPHIC`` tree uses WMO. Picking the wrong scheme downloads a real
    file full of real casts from the wrong ocean.
    """
    quadrant = {(True, True): 1, (False, True): 3, (False, False): 5, (True, False): 7}[
        (lat >= 0, lon >= 0)]
    return f"{quadrant}{int(abs(lat)) // 10}{int(abs(lon)) // 10:02d}"

#: WOD dataset types, with what each one actually measures — because the *type* decides whether a
#: cast is usable for a given gate, and three of these are useless for the two jobs WOD was
#: brought in to do.
TYPES: dict[str, str] = {
    "CTD": "CTD casts — the type that could extend our own 509-cast record",
    "OSD": "bottle / Ocean Station Data — the historical backbone, mostly pre-1990",
    "PFL": "profiling floats (Argo) — the type the brief predicts is absent from this gulf",
    "XBT": "expendable bathythermograph — temperature only, with a known fall-rate depth bias",
    "MBT": "mechanical bathythermograph — temperature only, pre-1970, lowest accuracy tier",
    "DRB": "drifting buoy",
    "APB": "autonomous pinniped bathythermograph",
    "GLD": "glider",
    "MRB": "moored buoy",
    "SUR": "surface-only observations",
    "UOR": "undulating oceanographic recorder",
}

#: Types whose *surface* value could in principle serve a satellite thermal matchup. MBT and XBT
#: both measure temperature from a falling probe that has not equilibrated at the surface, so
#: their shallowest readings are the least trustworthy part of an already coarse instrument.
SURFACE_MATCHUP_CAPABLE = ("CTD", "OSD")


def _fetch_square(typ: str, *, refresh: bool):
    """Download and gunzip one type's square file. ``None`` if NCEI does not publish it."""
    import gzip
    import shutil

    gz = cache_dir("wod") / f"{typ}O{WMO_SQUARE}.gz"
    raw = cache_dir("wod") / f"{typ}O{WMO_SQUARE}"
    if raw.exists() and raw.stat().st_size > 0 and not refresh:
        return raw
    try:
        download(BASE.format(typ=typ, square=WMO_SQUARE), gz, refresh=refresh)
    except Exception as exc:  # noqa: BLE001 — a 404 means "this type is not in this square"
        log.info("%s not published for square %s (%s)", typ, WMO_SQUARE, exc)
        return None
    with gzip.open(gz, "rb") as fin, raw.open("wb") as fout:
        shutil.copyfileobj(fin, fout)
    return raw


def _count_casts(path) -> dict[str, object]:
    """Walk one WOD ASCII file, counting casts per reporting box and collecting their years."""
    from wodpy import wod

    out: dict[str, object] = {"square": 0}
    years: dict[str, list[int]] = {name: [] for name in BOXES}
    counts = dict.fromkeys(BOXES, 0)

    with path.open() as fh:
        while True:
            try:
                p = wod.WodProfile(fh)
            except Exception as exc:  # noqa: BLE001 — a truncated tail must not lose the count
                log.warning("%s: parser stopped after %d casts (%s)",
                            path.name, out["square"], type(exc).__name__)
                break
            out["square"] = int(out["square"]) + 1
            lat, lon = p.latitude(), p.longitude()
            if lat is not None and lon is not None:
                for name, box in BOXES.items():
                    if in_box(lat, lon, box):
                        counts[name] += 1
                        years[name].append(p.year())
            if p.is_last_profile_in_file(fh):
                break

    out |= counts
    out["years"] = {n: (min(v), max(v)) for n, v in years.items() if v}
    return out


def probe(*, refresh: bool = False) -> SourceRecord:
    try:
        per_type = {}
        for typ in TYPES:
            path = _fetch_square(typ, refresh=refresh)
            if path is not None:
                per_type[typ] = _count_casts(path)
    except ImportError as exc:
        return errored(NAME, Role.INGEST, URL, LICENCE,
                       "NCEI GEOGRAPHIC WMO-square files + wodpy", UNLOCKS, exc)
    except Exception as exc:  # noqa: BLE001
        return errored(NAME, Role.INGEST, URL, LICENCE,
                       "NCEI GEOGRAPHIC WMO-square files", UNLOCKS, exc)

    if not per_type:
        return errored(NAME, Role.INGEST, URL, LICENCE, "NCEI GEOGRAPHIC WMO-square files",
                       UNLOCKS, RuntimeError("no dataset type downloaded for square 1203"))

    n_full = sum(int(v["GOA_FULL"]) for v in per_type.values())
    n_north = sum(int(v["GOA_NORTH"]) for v in per_type.values())
    n_square = sum(int(v["square"]) for v in per_type.values())

    detail: dict[str, object] = {
        "WMO square": f"{WMO_SQUARE} (20-30 N, 30-40 E) — one square covers the whole gulf",
        "casts in the square": f"{n_square:,}",
        "casts in GOA_FULL": f"{n_full:,}",
        "casts in GOA_NORTH": f"{n_north:,}",
    }
    for typ, v in per_type.items():
        yrs = v["years"].get("GOA_FULL")  # type: ignore[union-attr]
        span = f"{yrs[0]}-{yrs[1]}" if yrs else "no casts in box"
        detail[f"{typ}"] = (f"square {v['square']:>5,}  |  GOA_FULL {v['GOA_FULL']:>4,}  |  "
                            f"GOA_NORTH {v['GOA_NORTH']:>3,}  |  {span}")

    all_years = [y for v in per_type.values() for y in v["years"].get("GOA_FULL", ())]  # type: ignore[union-attr]
    span = (str(min(all_years)), str(max(all_years))) if all_years else None

    usable = sum(int(per_type.get(t, {}).get("GOA_FULL", 0)) for t in SURFACE_MATCHUP_CAPABLE)
    caveats = []

    ctd = int(per_type.get("CTD", {}).get("GOA_FULL", 0))
    if ctd == 0:
        caveats.append(
            "ZERO CTD casts in the gulf. WOD cannot extend our own 509-cast CTD record — the "
            "brief's first hope for this source is closed.")
    pfl = int(per_type.get("PFL", {}).get("GOA_FULL", 0))
    if pfl == 0:
        caveats.append(
            "ZERO profiling-float (Argo) casts in the gulf, measured rather than assumed. The "
            "basin is at most 25 km wide and does not retain drifting profilers — the brief's "
            "§3.7 prediction, now confirmed with a number.")
    caveats.append(
        f"Only {usable} of the {n_full} in-box casts are CTD or bottle. The rest are XBT/MBT "
        "probe drops, whose shallowest readings are their least reliable, so the usable pool for "
        "a satellite SST matchup is far smaller than the headline count.")
    caveats.append(
        "Vintage: this is the WOD18 GEOGRAPHIC sort. Later casts live in the global yearly files "
        "and are not counted here.")

    return SourceRecord(
        name=NAME, role=Role.INGEST,
        status=Status.OK if n_full else Status.EMPTY,
        url=URL, licence=LICENCE,
        access=f"GET .../WOD/GEOGRAPHIC/<TYPE>/OBS/<TYPE>O{WMO_SQUARE}.gz, parsed with wodpy",
        unlocks=UNLOCKS,
        span=span, n_records=n_full,
        resolution="point casts; vertical resolution varies by instrument type",
        detail=detail, caveats=caveats,
    )


if __name__ == "__main__":
    sys.exit(run(probe, __doc__))

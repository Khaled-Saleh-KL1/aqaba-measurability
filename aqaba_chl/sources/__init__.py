"""The multi-source measurement layer — everything this project ingests that it did not measure.

    python -m aqaba_chl.sources.inventory          # every probe, then write docs/method/source-inventory.md
    python -m aqaba_chl.sources.obis               # any single probe, on its own

WHY THIS IS NOT ``aqaba_chl.ingest``
------------------------------------
``ingest/`` fetches the **satellite products this project analyses** and lands them in the
gridded store: it knows about the schema, the mask library and the zarr layout, and everything it
pulls is destined to become one of our own measurements. ``sources/`` is the opposite shape. It
answers a prior question — *does this source cover our box at all, and what is it allowed to
support?* — for a dozen providers whose data mostly never enters the store.

So a probe here is deliberately shallow. It fetches the smallest thing that answers the coverage
question, caches the bytes, and returns one :class:`~aqaba_chl.sources.record.SourceRecord`.
Nothing here computes a result. That is Gate 1's whole point: **it is cheap, and it runs before
anything is built.** Two variables in this project cost days by building first.

THE THREE ROLES, WHICH ARE NOT DECORATION
-----------------------------------------
Every row carries a :class:`~aqaba_chl.sources.record.Role`::

    ORIGINATE       we produce the measurement           thermal · chlorophyll · coastal · QC
    INGEST + ADD    they measure, we QC and fuse         ERA5 · CRW · OBIS · PSMSL · AIS
    SERVE AS        their number, attributed, as         Allen Coral Atlas · NMP Eilat
    CONTEXT         context, at their resolution         coral and fish series

The middle row is the one that matters commercially: it is exactly what this project would do
with an in-situ sensor team's telemetry, which is the reason the sensor team is one source among
a dozen rather than a dependency. The distinction is enforced in review and stated on every row —
see ``ROLE_MAY_CLAIM``.

⚠ **THE BOX IS NOT THE RESERVE, AND NEITHER IS THE COUNTRY.** Three nested regions are in play
and confusing them has already produced one withdrawn number in this project:

    GOA_FULL        1.00 x 1.65 deg   the whole gulf, four countries' waters
    GOA_NORTH       0.45 x 0.55 deg   the northern basin, Jordan AND Israel
    gazetted AMR    2.713 km²         the Aqaba Marine Reserve — see aqaba_chl.benthic.reserve

Every probe reports **both** boxes because a global provider's coverage of the gulf says nothing
about its coverage of the Jordanian end, and because the difference between the two is itself the
finding on more than one source below. **No probe reports over the gazetted polygon**: none of
these products resolves 2.7 km², and offering a Reserve-scoped count from a 5 km grid would
invite exactly the claim §9 of the foundation brief forbids.
"""

from __future__ import annotations

from .. import config
from .record import ROLE_MAY_CLAIM, Role, SourceRecord, Status

__all__ = [
    "BOXES",
    "PROBES",
    "ROLE_MAY_CLAIM",
    "Role",
    "SourceRecord",
    "Status",
    "box_wkt",
    "in_box",
    "load_probe",
]

#: The two reporting regions, in the order every output lists them. Names are the keys used in
#: every ``detail`` dict, so a reader can diff one source's coverage against another's.
BOXES: dict[str, dict[str, float]] = {
    "GOA_FULL": config.GOA_FULL,
    "GOA_NORTH": config.GOA_NORTH,
}


def box_wkt(box: dict[str, float]) -> str:
    """A closed counter-clockwise ``POLYGON`` in lon/lat, which is what OBIS and GBIF both want.

    ⚠ Both APIs take **lon lat** order inside the WKT while every dict in this project is written
    lat-first, and both accept a reversed polygon without complaint — GBIF interprets a
    clockwise ring as the whole globe minus the box, which returns a count of order 10⁹ rather
    than an error. Counter-clockwise is not a style preference here.
    """
    x0, x1 = box["lon_min"], box["lon_max"]
    y0, y1 = box["lat_min"], box["lat_max"]
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    return "POLYGON((" + ",".join(f"{x:.4f} {y:.4f}" for x, y in ring) + "))"


def in_box(lat: float, lon: float, box: dict[str, float]) -> bool:
    """Inclusive point-in-box. Used by the probes that filter a downloaded file themselves."""
    return (box["lat_min"] <= lat <= box["lat_max"]
            and box["lon_min"] <= lon <= box["lon_max"])


#: Probe module name -> one-line purpose. The inventory runs them in this order, which is the
#: foundation brief's Day-1 order: no-account sources first, credential-gated ones last, so a
#: run without any credentials still produces most of the table.
#:
#: ⚠ **The last five are Tier 2** (brief §3.7-§4.3). They were added after Day 1 and three of them
#: report on data already held rather than fetching anything, because a source this project has on
#: disk and has never written a row for is worse than one it has never touched: the holding gets
#: used, and nothing states its licence or its resolution limit.
PROBES: dict[str, str] = {
    "crw": "NOAA Coral Reef Watch — SST, DHW, bleaching alerts, 5 km, 1985-",
    "obis": "OBIS — marine biodiversity occurrence",
    "gbif": "GBIF — all-taxa occurrence, for the effort and land-contamination check",
    "water": "the water geometry itself — why a lon/lat box is the wrong query shape here",
    "psmsl": "PSMSL — tide gauges, for the sea-level TREND (which fails)",
    "tides": "EOT20 — tide STAGE at overpass, which no gauge here can supply",
    "wod": "World Ocean Database — historical hydrographic casts",
    "gfw": "Global Fishing Watch / AIS — vessel activity",
    "era5": "ERA5 — atmospheric reanalysis, 0.25 deg, 1940-",
    "argo": "Argo GDAC / Copernicus CORA — the float count, MEASURED rather than inferred",
    "glorys": "GLORYS / Mercator — held, and measured to be too coarse for the interior",
    "nmp": "Israel NMP / IUI Eilat — the longest ecological record, with two binding constraints",
    "aca": "Allen Coral Atlas — held, licence UNVERIFIED, and the seagrass gap",
    "fao": "FAO FishStatJ / GASTAT — a recorded decision NOT to ingest",
}


def load_probe(name: str):
    """Import a probe module by name. Lazy so one missing optional dep cannot break the registry.

    ``wodpy`` and ``cdsapi`` are each needed by exactly one probe. Importing the whole registry
    eagerly would make ``python -m aqaba_chl.sources.obis`` fail on an unrelated missing wheel.
    """
    from importlib import import_module

    if name not in PROBES:
        raise KeyError(f"unknown source {name!r}; known: {', '.join(PROBES)}")
    return import_module(f"{__name__}.{name}")

"""GBIF — all-taxa occurrence, run mainly to measure how *unusable* the raw box count is.

    python -m aqaba_chl.sources.gbif

GBIF is the second of the two routes to biodiversity occurrence (:mod:`aqaba_chl.sources.obis` is
the first), and the standing rule says compute both and compare. Here the comparison is the
deliverable rather than a check, because the two are measuring different universes and the gap
between them is a property of the study box, not of the ecosystem.

⚠⚠ **THE BOX IS MOSTLY DESERT AND THE COUNT IS MOSTLY BIRDS.** A lon/lat rectangle around a gulf
that is 5-25 km wide is overwhelmingly land, and the land at its northern end is one of the most
intensively birdwatched migration bottlenecks on Earth. So the headline GBIF count for this box
is dominated by terrestrial vertebrate sightings and says nothing whatever about the sea. The
probe therefore reports **Aves as an explicit share of the total** — the single number that stops
someone quoting the box count as a marine biodiversity figure.

This is a worked instance of the standing rule about spatially clustered results: before
believing a count over a region, check what the region actually contains. Here the answer is
"a bird observatory", and it is visible only because the taxonomic breakdown was requested.

⚠ **GBIF has no marine flag.** There is no query parameter that returns "only marine records", so
the marine subset cannot be isolated on the server. OBIS *is* the marine cut, curated as such,
which is why OBIS is the source of record for Variable J and GBIF is the contamination check.

⚠ **Facets need ``facetMincount``.** Asking for ``facet=kingdom`` with a geometry filter and no
``facetMincount`` returns an empty facet list rather than an error — measured against the live
API on 2026-08-08. A probe that trusted the empty list would report "no taxa" over 222k records.
"""

from __future__ import annotations

import logging
import sys

from .. import config
from . import BOXES, Role, SourceRecord, Status, box_wkt
from ._cli import errored, run
from ._http import cache_dir, get_json

log = logging.getLogger(__name__)

NAME = "GBIF"
URL = "https://www.gbif.org"
API = "https://api.gbif.org/v1/occurrence/search"
LICENCE = ("MIXED per record — measured over the box: CC-BY 74.8%, ⚠ CC-BY-NC 18.7%, CC0 6.5%. "
           "Filter on licence; the box count is not redistributable as one object")
UNLOCKS = "the effort-and-contamination check on OBIS; terrestrial context for the coastal work"

#: GBIF backbone class keys, resolved against ``api.gbif.org/v1/species/<key>`` rather than
#: assumed — a wrong key here would silently mislabel the dominant class in the headline caveat.
CLASS_NAMES = {
    "212": "Aves", "220": "Magnoliopsida", "225": "Gastropoda", "197": "Alphaproteobacteria",
    "362": "Gammaproteobacteria", "196": "Liliopsida", "229": "Malacostraca", "206": "Anthozoa",
    "216": "Insecta", "359": "Mammalia", "358": "Reptilia", "204": "Actinopterygii",
}
AVES_KEY = "212"


def _search(box_name: str, box: dict, *, facet: str | None, refresh: bool) -> dict:
    params = {"geometry": box_wkt(box), "limit": 0}
    suffix = "count"
    if facet is not None:
        # facetMincount is not optional — see the module docstring.
        params |= {"facet": facet, "facetMincount": 1, "facetLimit": 12}
        suffix = f"facet_{facet}"
    return get_json(API, cache_dir("gbif") / f"{box_name}_{suffix}.json",
                    params=params, refresh=refresh)


def probe(*, refresh: bool = False) -> SourceRecord:
    try:
        counts = {n: _search(n, b, facet=None, refresh=refresh)["count"] for n, b in BOXES.items()}
        classes = _search("GOA_FULL", BOXES["GOA_FULL"], facet="classKey", refresh=refresh)
        yearf = _search("GOA_FULL", BOXES["GOA_FULL"], facet="year", refresh=refresh)
    except Exception as exc:  # noqa: BLE001
        return errored(NAME, Role.INGEST, URL, LICENCE, "api.gbif.org/v1 polygon query",
                       UNLOCKS, exc)

    n_full = counts["GOA_FULL"]
    buckets = (classes.get("facets") or [{}])[0].get("counts", [])

    # ⚠ The year facet is truncated by facetLimit, and GBIF returns buckets by descending count,
    # NOT by year. So the min and max here are the extremes of the *most populous* years, which
    # is a lower bound on the true span — stated rather than presented as the record's extent.
    years = sorted(int(b["name"]) for b in (yearf.get("facets") or [{}])[0].get("counts", [])
                   if b["name"].isdigit())

    detail: dict[str, object] = {f"{n} records": f"{c:,}" for n, c in counts.items()}
    aves = next((b["count"] for b in buckets if b["name"] == AVES_KEY), 0)
    if n_full:
        detail["Aves share"] = f"{aves:,} of {n_full:,} = {100 * aves / n_full:.1f}% — BIRDS"
    for b in buckets[:6]:
        detail[f"class {CLASS_NAMES.get(b['name'], b['name'])}"] = f"{b['count']:,}"

    caveats = [
        ("NOT a marine count. GBIF carries no marine flag; the marine cut is OBIS. Never quote a "
        "GBIF box count as a biodiversity figure for the gulf."),
        "OCCURRENCE, NOT ABUNDANCE — the same prohibition as OBIS, and the same reason.",
        ("The span shown is read off a truncated year facet ordered by record count, so it is "
         "a LOWER bound on the record's true extent, not the extent."),
    ]
    if n_full and aves / n_full > 0.25:
        caveats.insert(0, (
            f"{100 * aves / n_full:.0f}% of the box's records are birds. The lon/lat rectangle "
            "around this gulf is mostly desert, and its northern end is a world-class migration "
            "watchpoint. The headline count is a terrestrial number."))

    return SourceRecord(
        name=NAME, role=Role.INGEST,
        status=Status.OK if n_full else Status.EMPTY,
        url=URL, licence=LICENCE,
        access="GET api.gbif.org/v1/occurrence/search?geometry=<WKT>&limit=0  — no account",
        unlocks=UNLOCKS,
        span=(str(years[0]), str(years[-1])) if years else None,
        n_records=n_full,
        resolution="point occurrences; coordinateUncertaintyInMeters present on a minority",
        detail=detail,
        caveats=caveats,
    )


if __name__ == "__main__":
    sys.exit(run(probe, __doc__))


# ---------------------------------------------------------------------------------------
# Per-record access — a SAMPLE, and the cap is stated wherever the numbers are used
# ---------------------------------------------------------------------------------------
#: ⚠⚠ **GBIF's search API refuses an offset past 100,000** (the download API is the route to the
#: whole set, and it queues a job and emails a link). The box holds 222,136 records, so anything
#: this function returns is a SAMPLE of at most 45% of them and every figure derived from it has
#: to say so. :mod:`aqaba_chl.qc.report` prints the cap next to the flag counts.
MAX_OFFSET = 100_000
PAGE = 300

OCC_FIELDS = ("key", "decimalLongitude", "decimalLatitude", "eventDate", "year",
              "scientificName", "basisOfRecord", "classKey")

#: Attempts per page before a page is given up on. ⚠⚠ **The first version of this function had
#: none, and it cost the whole pull.** 334 sequential requests ran for about three hours, one of
#: them hit a read timeout, the exception propagated out of the loop, and **every page already
#: fetched was discarded** — three hours of work thrown away by one transient socket. A long
#: sequential download without per-request retry is not a download, it is a lottery.
PAGE_ATTEMPTS = 4

#: Pages between checkpoint writes. ⚠ The partial file is what makes a killed or timed-out run
#: resumable instead of wasted, and it is the same *usable / rejected / never read* discipline the
#: rest of this project applies to scenes — here applied to pages.
CHECKPOINT_EVERY = 20


def occurrences(box_name: str = "GOA_FULL", *, limit: int = MAX_OFFSET, refresh: bool = False,
                fetch: bool = True):
    """A capped sample of in-box occurrences, cached to one parquet. Needs ``pyarrow``.

    ``fetch=False`` reads the cache or raises — see :func:`aqaba_chl.sources.obis.occurrences`.

    ⚠ **Ordered by GBIF's internal relevance, not randomly and not by date**, so this is a sample
    in the sense of "the first N the API will hand over" and not in the statistical sense. It is
    adequate for finding coordinate and date faults, which do not depend on the sampling frame,
    and it is **not** adequate for any count, share or trend. The report uses it for the former
    only.
    """
    import pandas as pd
    import requests

    from ._http import USER_AGENT

    dest = cache_dir("gbif") / f"occurrences_{box_name}_{limit}.parquet"
    if dest.exists() and not refresh:
        return pd.read_parquet(dest)
    if not fetch:
        # ⚠ The QC layer's loaders never go to the wire — a reliability report has to be
        # re-derivable from the bytes on disk, and one that quietly re-downloaded would
        # describe a different record from the inventory row beside it.
        raise FileNotFoundError(
            f"no cached GBIF occurrences at {config.rel(dest)} — run "
            "python -c 'from aqaba_chl.sources import gbif; gbif.occurrences()'")

    import time

    wkt = box_wkt(BOXES[box_name])
    part = dest.with_suffix(".partial.parquet")

    # Resume from a checkpoint if one is there. ⚠ Offsets are the resume key, not row counts:
    # GBIF's ordering is stable within a query, so re-requesting from the last completed offset
    # returns the same records — but a page that returned fewer rows than PAGE would desync a
    # row-count-based resume.
    rows: list[dict] = []
    start = 0
    if part.exists() and not refresh:
        prev = pd.read_parquet(part)
        rows = prev.to_dict("records")
        start = int(prev.attrs.get("next_offset", len(prev)))
        log.info("resuming the GBIF pull at offset %d with %d rows already held", start, len(rows))

    failed: list[int] = []
    for offset in range(start, min(limit, MAX_OFFSET), PAGE):
        j = None
        for attempt in range(PAGE_ATTEMPTS):
            try:
                r = requests.get(API, params={"geometry": wkt, "limit": PAGE, "offset": offset},
                                 timeout=180, headers={"User-Agent": USER_AGENT})
                r.raise_for_status()
                j = r.json()
                break
            except Exception as exc:  # noqa: BLE001 — a transient socket is not a coverage answer
                if attempt == PAGE_ATTEMPTS - 1:
                    # ⚠⚠ NEVER let this abort the loop. One timed-out page is one page; raising
                    # here is what discarded three hours of a completed pull on 2026-08-09.
                    log.warning("offset %d gave up after %d attempts (%s) — page SKIPPED, "
                                "not counted as absent", offset, PAGE_ATTEMPTS, type(exc).__name__)
                    failed.append(offset)
                else:
                    time.sleep(2.0 * (attempt + 1))
        if j is None:
            continue
        rows += [{k: rec.get(k) for k in OCC_FIELDS} for rec in j.get("results", [])]
        if offset and offset % (PAGE * CHECKPOINT_EVERY) == 0:
            cp = pd.DataFrame(rows)
            cp.attrs["next_offset"] = offset + PAGE
            cp.to_parquet(part, index=False)
        if j.get("endOfRecords"):
            break

    d = pd.DataFrame(rows)
    # ⚠ The skipped pages are recorded ON the artefact. A sample with holes in it is still a
    # usable sample for coordinate and date faults — but "we fetched everything" and "we fetched
    # everything except eleven pages" are different statements and only one of them is true.
    d.attrs["pages_skipped"] = failed
    d.to_parquet(dest, index=False)
    if failed:
        log.warning("%d of %d pages were skipped after retries: offsets %s",
                    len(failed), len(range(start, min(limit, MAX_OFFSET), PAGE)), failed[:10])
    part.unlink(missing_ok=True)
    return d

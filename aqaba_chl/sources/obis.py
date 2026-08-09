"""OBIS — marine biodiversity occurrence for the Aqaba box. Gate 1 for Variable J.

    python -m aqaba_chl.sources.obis

Free, open, no account, no key. The v3 API answers a polygon query directly, so the whole Gate 1
question — *how many records, how many species, over what span* — costs two HTTP calls and
returns in seconds. This is the cheapest gate in the project and it is why it runs first.

⚠⚠ **OCCURRENCE IS NOT ABUNDANCE, AND THIS IS THE ONE PLACE IT WILL BE MISREAD.** Every record
here says *this taxon was observed at this point at this time*. None of them says how many, how
dense, or what fraction of the bottom it covered. Three consequences, all of which have to travel
with the number rather than sit in a footnote:

- **A rising record count is a rising number of surveys**, not a recovering ecosystem. The
  strongest signal in almost any occurrence archive is when a taxonomist visited.
- **A species absent from the box was very likely never looked for there.** Absence of an
  occurrence is not evidence of absence, and this basin's records are dominated by a handful of
  expeditions.
- **Species richness is effort-limited.** A box with more records will show more species almost
  regardless of its ecology.

So the honest products of this source are an **inventory** (what has ever been recorded here),
a **taxonomic breadth** figure, and an **invasive-species watchlist**. Not a trend. The
foundation brief's §9 forbids the trend explicitly and this docstring is the second statement of
that prohibition, at the point of temptation.

⚠ **The box is four countries' water.** ``GOA_FULL`` spans Jordanian, Israeli, Egyptian and Saudi
territorial waters, and the northern box still spans Jordan and Israel. Nothing OBIS returns can
be described as a Jordanian inventory without a per-record spatial cut this probe does not do.

TWO ROUTES, AND THEY DISAGREE ON PURPOSE
----------------------------------------
:mod:`aqaba_chl.sources.gbif` asks the identical polygon of GBIF, which aggregates OBIS among
hundreds of other publishers. Per the standing rule, both are computed and compared. They are
**not** expected to agree: GBIF is all-taxa and OBIS is marine-only, so the ratio between them
over a box containing this much desert is a measurement of how terrestrial the box is — which is
the number that decides whether a GBIF-derived figure means anything here at all.
"""

from __future__ import annotations

import sys

from . import BOXES, Role, SourceRecord, Status, box_wkt
from ._cli import errored, run
from ._http import cache_dir, get_json

NAME = "OBIS"
URL = "https://obis.org"
API = "https://api.obis.org/v3"
LICENCE = ("MIXED per dataset — ⚠ 42.8% of in-box records (23 of 86 datasets) are CC-BY-NC. "
           "Measured 2026-08-08, NOT 'a few'. Filter on licence before any redistribution")
UNLOCKS = "species inventory · invasive watchlist · a biodiversity baseline for WH reporting"

#: Recorded in the Gulf of Eilat/Aqaba literature and flagged for the invasive-species work.
#: Queried by name rather than inferred, because "invasive" is not a field OBIS carries.
INVASIVE_WATCHLIST = ("Pterois miles", "Chama pacifica", "Spondylus spinosus")


def _statistics(box_name: str, box: dict, *, refresh: bool) -> dict:
    """OBIS ``/statistics`` for one polygon: records, species, taxa, datasets, year range."""
    return get_json(
        f"{API}/statistics",
        cache_dir("obis") / f"statistics_{box_name}.json",
        params={"geometry": box_wkt(box)},
        refresh=refresh,
    )


def probe(*, refresh: bool = False) -> SourceRecord:
    try:
        stats = {n: _statistics(n, b, refresh=refresh) for n, b in BOXES.items()}
    except Exception as exc:  # noqa: BLE001 — every failure mode here is a reportable row
        return errored(NAME, Role.INGEST, URL, LICENCE, "api.obis.org/v3 polygon query",
                       UNLOCKS, exc)

    full = stats["GOA_FULL"]
    yr = full.get("yearrange") or [None, None]

    detail: dict[str, object] = {}
    for name, s in stats.items():
        detail[f"{name} records"] = f"{s.get('records', 0):,}"
        detail[f"{name} species"] = f"{s.get('species', 0):,}"
        detail[f"{name} taxa"] = f"{s.get('taxa', 0):,}"
        detail[f"{name} datasets"] = f"{s.get('datasets', 0):,}"

    # The northern basin as a share of the gulf. A low share means every gulf-wide richness
    # figure is carried by water that is not ours, which changes what the inventory may say.
    n_full = full.get("records") or 0
    n_north = stats["GOA_NORTH"].get("records") or 0
    if n_full:
        detail["GOA_NORTH share"] = f"{100 * n_north / n_full:.1f}% of the gulf-wide records"

    return SourceRecord(
        name=NAME, role=Role.INGEST,
        status=Status.OK if n_full else Status.EMPTY,
        url=URL, licence=LICENCE,
        access="GET api.obis.org/v3/statistics?geometry=<WKT polygon>  — no account",
        unlocks=UNLOCKS,
        span=(str(yr[0]), str(yr[1])) if yr and yr[0] else None,
        n_records=n_full,
        resolution="point occurrences; positional precision varies by dataset and is often absent",
        detail=detail,
        caveats=[
            ("OCCURRENCE, NOT ABUNDANCE — no biomass, density or cover. A count trend is a "
            "survey-effort trend; see this module's docstring before plotting anything over time."),
            ("The box spans four countries' waters (GOA_NORTH still spans two). Not a Jordanian "
            "inventory without a per-record spatial cut this probe does not perform."),
            (f"Year range {yr[0]}-{yr[1]} includes Linnaean-era literature records whose "
            "coordinates were assigned retrospectively; early positions are not survey positions."),
        ],
    )


if __name__ == "__main__":
    sys.exit(run(probe, __doc__))


# ---------------------------------------------------------------------------------------
# Per-record access — what the reliability report needs and the probe deliberately does not
# ---------------------------------------------------------------------------------------
#: Fields pulled per record. ⚠ Kept to the minimum the QC layer can act on: a position, a date and
#: a name. The full record is ~40 fields and 57,117 of them is a download nobody needs in order to
#: answer "are any of these on land or dated in the future".
OCC_FIELDS = ("id", "decimalLongitude", "decimalLatitude", "eventDate", "date_year",
              "scientificName", "basisOfRecord")

#: Records per page. OBIS caps ``size`` at 10,000 and pages by ``after=<last id>`` rather than by
#: offset, which is why this is a loop and not a single call with a large limit.
PAGE = 10_000


def occurrences(box_name: str = "GOA_FULL", *, refresh: bool = False, fetch: bool = True):
    """Every in-box occurrence, as a DataFrame, cached to one parquet. Needs ``pyarrow``.

    ``fetch=False`` reads the cache or raises. :mod:`aqaba_chl.qc.streams` passes it, because a
    reliability report that silently downloaded would describe a different record from the
    inventory row beside it.

    ⚠ **This is not what the Gate 1 probe does and must not replace it.** :func:`probe` answers
    "does this source cover the box" from a single ``/statistics`` call, which is the cheap
    question the foundation brief gates Day 1 on. This pulls the records themselves, because
    :mod:`aqaba_chl.qc.report` cannot run a position test on an aggregate — and it is a few
    megabytes and a dozen round trips, which is exactly the cost a Gate 1 probe must not carry.
    """
    import pandas as pd

    dest = cache_dir("obis") / f"occurrences_{box_name}.parquet"
    if dest.exists() and not refresh:
        return pd.read_parquet(dest)
    if not fetch:
        # ⚠ The QC layer's loaders never go to the wire — a reliability report has to be
        # re-derivable from the bytes on disk, and one that quietly re-downloaded would
        # describe a different record from the inventory row beside it.
        raise FileNotFoundError(
            f"no cached OBIS occurrences at {dest} — run "
            "python -c 'from aqaba_chl.sources import obis; obis.occurrences()'")

    import requests

    from ._http import USER_AGENT

    wkt = box_wkt(BOXES[box_name])
    rows, after = [], None
    while True:
        params = {"geometry": wkt, "size": PAGE, "fields": ",".join(OCC_FIELDS)}
        if after:
            params["after"] = after
        r = requests.get(f"{API}/occurrence", params=params, timeout=180,
                         headers={"User-Agent": USER_AGENT})
        r.raise_for_status()
        page = r.json().get("results") or []
        if not page:
            break
        rows += page
        after = page[-1]["id"]
        if len(page) < PAGE:
            break
    d = pd.DataFrame(rows)
    # ⚠ Written even when empty, so a later run cannot mistake "we never pulled" for "there is
    # nothing here" — the EMPTY-versus-ERROR distinction the whole inventory rests on.
    d.to_parquet(dest, index=False)
    return d

"""Israel NMP / IUI Eilat — the longest ecological record for this water, and its two constraints.

    python -m aqaba_chl.sources.nmp

Eilat's National Monitoring Program publishes open, downloadable meteorological, oceanographic and
ecological series for the **same enclosed basin**, from 2004: CTD casts, coral cover and density,
fish community, sea-urchin populations, nutrients. Nothing on the Jordanian side comes close to it
in length.

⚠⚠ **TWO CONSTRAINTS, BOTH BINDING, AND NEITHER IS OPTIONAL.**

**1 — The record has at least two undisclosed discontinuities.** ``docs/nmp-fluorometer-
discontinuity.md``: a ~77x level change in the Seapoint fluorescence channel rolled out
**station by station across eleven months of 2008-09**, and a further drift-then-step through
late 2011 into 2012, with **no corresponding change in the bottle chlorophyll measured on the same
casts**. It nearly produced a false positive in our own work at p = 0.0026, in the registered
direction of a pre-registered hypothesis. **Any variable drawn from this record gets the era-split
check before use** — :mod:`aqaba_chl.qc.report`'s page for this stream runs it.

**2 — The record is Israeli.** Downloading an open published dataset is not outward contact and
does not conflict with the project's standing decision. But in any Jordanian-facing output it is
cited as **open regional scientific data**, implying no relationship with its operators, and its
coral and fish series are **context**, explicitly labelled, never presented as Jordanian
measurements. Variable N is the row where overclaiming here is most tempting and most damaging.

⚠ **Ten stations inside 6.4 x 6.6 km.** A 4 km sensor spans the whole network in four pixels and
the closest pair is 0.62 km apart. Treating them as ten independent matchups is pseudo-replication
that inflates every validation statistic — see :data:`aqaba_chl.config.NMP_STATIONS`.
"""

from __future__ import annotations

import sys

from .. import config
from . import Role, SourceRecord, Status
from ._cli import errored, run
from ._http import head_ok

NAME = "Israel NMP / IUI Eilat"
URL = "https://iui-eilat.huji.ac.il/Research/NMPMeteoData.aspx"
LICENCE = ("❓ UNVERIFIED — openly published and openly downloaded; no terms were located. Cite "
           "as OPEN REGIONAL SCIENTIFIC DATA and imply no relationship with its operators")
UNLOCKS = ("the longest continuous ecological record for this water · an independent SST "
           "cross-check · coral and fish context we cannot originate")

HELD = config.PROCESSED / "nmp_ctd_binned.parquet"

#: The eras from ``docs/findings/nmp-fluorometer-discontinuity.md`` §1. ⚠ 2008 is deliberately absent from
#: all three: the first break rolled out station by station across eleven months of 2008-09, so
#: that year is neither era and pooling it into either one manufactures a clean cutover that did
#: not happen.
ERAS: dict[str, tuple[int, int]] = {
    "2004-2007": (2004, 2007),
    "2009-2011": (2009, 2011),
    "2012-": (2012, 2100),
}


def probe(*, refresh: bool = False) -> SourceRecord:
    """Report the held CTD record and whether the portal still serves. No re-download."""
    if not HELD.exists():
        return SourceRecord(
            name=NAME, role=Role.CONTEXT, status=Status.BLOCKED, url=URL, licence=LICENCE,
            access="iui-eilat.huji.ac.il — open download of Station_*.xls",
            unlocks=UNLOCKS,
            caveats=[f"nothing held at {HELD} — the record has not been ingested"],
        )

    try:
        import pandas as pd

        d = pd.read_parquet(HELD)
    except Exception as exc:  # noqa: BLE001
        return errored(NAME, Role.CONTEXT, URL, LICENCE, "held parquet", UNLOCKS, exc)

    reachable, code = head_ok(URL)
    casts = d.groupby(["station", "year", "cast"]).size()

    detail: dict[str, object] = {
        "binned samples held": f"{len(d):,}",
        "distinct casts": f"{len(casts):,}",
        "stations": f"{d.station.nunique()} — {', '.join(sorted(d.station.unique()))}",
        "years": f"{int(d.year.min())}-{int(d.year.max())}",
        "variables": "temperature, salinity, fluorescence (binned by depth)",
        "max depth bin": f"{d.depth_bin.max():.0f} m",
        "portal reachable": f"{reachable} (HTTP {code})",
    }

    # The break, re-measured from the held record rather than quoted from the write-up. The
    # write-up is the authority on the mechanism; this line is the authority on the numbers still
    # being in the file we hold.
    med = {}
    for label, (y0, y1) in ERAS.items():
        m = d[(d.year >= y0) & (d.year <= y1)].fluorescence
        if len(m):
            med[label] = float(m.median())
            detail[f"median fluorescence {label}"] = f"{med[label]:.3f} raw units, n={len(m):,}"
    if "2004-2007" in med and med.get("2012-"):
        detail["level change across the breaks"] = (
            f"{med['2004-2007'] / med['2012-']:.1f}x — re-measured here, not quoted")
    detail["exact zeros in fluorescence"] = f"{int((d.fluorescence == 0).sum()):,}"

    return SourceRecord(
        name=NAME, role=Role.CONTEXT, status=Status.OK, url=URL, licence=LICENCE,
        access="open download of Station_*.xls from iui-eilat.huji.ac.il; held as a parquet",
        unlocks=UNLOCKS,
        span=(f"{int(d.year.min())}-01-01", f"{int(d.year.max())}-12-31"),
        n_records=len(casts),
        resolution="point CTD casts at 10 stations inside 6.4 x 6.6 km; ~monthly",
        detail=detail,
        caveats=[
            ("EILAT, NOT JORDAN. Coral and fish series from this programme are CONTEXT, "
             "explicitly labelled. No statement about Jordanian coral cover or fish abundance "
             "may be sourced here — foundation brief §9."),
            ("AT LEAST TWO UNDISCLOSED DISCONTINUITIES in the fluorescence channel, one rolling "
             "out station by station over eleven months. THE ERA-SPLIT CHECK IS MANDATORY before "
             "any variable uses this record. See docs/findings/nmp-fluorometer-discontinuity.md."),
            ("Exact zeros are recorded as measurements in this record. They are inside every "
             "plausible range and pass every gross-range test."),
            ("Ten stations inside 6.4 x 6.6 km, nine of them coastal by their own descriptions. "
             "Treating them as independent matchups is pseudo-replication."),
            ("The licence is UNVERIFIED. Open publication is not a licence, and no terms were "
             "located."),
        ],
    )


if __name__ == "__main__":
    sys.exit(run(probe, __doc__))

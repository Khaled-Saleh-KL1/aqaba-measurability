"""FAO FishStatJ and Saudi GASTAT — regional context, and a deliberate non-ingest.

    python -m aqaba_chl.sources.fao

Foundation brief §4.3, in full: *regional fisheries and aquaculture statistics. Jordan's own
marine fishery is negligible — roughly 27 km of coast dominated by a port. **Regional context
only.***

⚠⚠ **THIS ROW EXISTS TO RECORD A DECISION NOT TO INGEST, AND THAT IS ITS WHOLE VALUE.** An
inventory that silently omits a source it considered is indistinguishable from one that never
heard of it, and the next person to read the brief re-opens the question. The decision and its
reason are:

```text
  what FAO FishStatJ is    annual NATIONAL capture and aquaculture tonnage, by species group
  what this project needs  observations inside a 1.0 x 1.65 deg box, with a position and a date
  why they do not meet     a national annual total has no position inside the box and no
                           temporal resolution finer than a year. There is no per-box count to
                           report, no stream to quality-control, and nothing a gate can consume
```

So the probe confirms the source is reachable and reports the shape of what it serves. **It does
not report an in-box record count, because the concept does not exist for this product** — and a
row carrying ``n_records`` from a national total would be exactly the kind of number that reads as
a measurement in a table skim.

⚠ **Not a statement that Jordanian fisheries data is unavailable.** It is a statement that FAO's
product is the wrong shape for this project's questions. If a variable ever needs national
tonnage as a covariate, this row is where to start and the download is a few minutes' work.
"""

from __future__ import annotations

import sys

from . import Role, SourceRecord, Status
from ._cli import run
from ._http import head_ok

NAME = "FAO FishStatJ / Saudi GASTAT"
URL = "https://www.fao.org/fishery/en/statistics/software/fishstatj"
LICENCE = "CC BY-NC-SA 3.0 IGO for FAO statistical databases — ⚠ NON-COMMERCIAL"
UNLOCKS = "regional fisheries and aquaculture context. NOT a measurement of anything in the box"

#: Checked rather than assumed reachable. A dead link in an inventory is a row that has quietly
#: stopped being true.
ENDPOINTS = {
    "FAO FishStatJ": URL,
    "FAO FishStat data collections": "https://www.fao.org/fishery/en/collection/global_capture",
    "Saudi GASTAT": "https://www.stats.gov.sa/en",
}

#: Jordan's marine fishery, from the brief's own framing. The reason the source is context only.
JORDAN_COAST_KM = 27.0


def probe(*, refresh: bool = False) -> SourceRecord:
    reach = {}
    for name, url in ENDPOINTS.items():
        ok, code = head_ok(url)
        reach[name] = f"{'reachable' if ok else 'NOT reachable'} (HTTP {code})"

    n_up = sum(1 for v in reach.values() if v.startswith("reachable"))
    detail: dict[str, object] = dict(reach)
    detail |= {
        "product shape": "annual NATIONAL tonnage by species group — no position, no sub-annual "
                         "time step",
        "in-box record count": "NOT DEFINED for this product, and deliberately not invented",
        "Jordan's marine coast": f"{JORDAN_COAST_KM:g} km, dominated by a port",
        "decision": "NOT INGESTED. Regional context only; re-open it only if a variable needs "
                    "national tonnage as a covariate",
    }

    return SourceRecord(
        name=NAME, role=Role.CONTEXT,
        # ⚠ BLOCKED, not EMPTY and not OK. Nothing here was measured in the box, so OK would
        # overstate; the box is not empty of fish, so EMPTY would be a false Gate 1 answer. What
        # is true is that no usable stream is available from this product as it is published.
        status=Status.BLOCKED if n_up else Status.ERROR,
        url=URL, licence=LICENCE,
        access="FishStatJ desktop application or the FAO data collections download — not an API",
        unlocks=UNLOCKS,
        span=None, n_records=None,
        resolution="national, annual",
        detail=detail,
        caveats=[
            ("NOT INGESTED, BY DECISION, and this row records the decision. A national annual "
             "total has no position inside the study box and no sub-annual time step — there is "
             "no per-box count to report and no stream to quality-control."),
            ("FAO statistical databases are CC BY-NC-SA 3.0 IGO — NON-COMMERCIAL. Settle that "
             "before any figure derived from them enters a paid deliverable."),
            ("Jordan's marine fishery is negligible against a 27 km coast dominated by a port. "
             "Regional context only, and a Jordanian tonnage figure is not a Reserve figure."),
        ],
    )


if __name__ == "__main__":
    sys.exit(run(probe, __doc__))

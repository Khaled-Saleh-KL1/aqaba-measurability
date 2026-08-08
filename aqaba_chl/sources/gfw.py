"""Global Fishing Watch / AIS — vessel activity. Blocked on a free registration, not on data.

    python -m aqaba_chl.sources.gfw
    GFW_API_TOKEN=... python -m aqaba_chl.sources.gfw    # once a token exists

⚠ **This probe deliberately cannot invent a number.** With no token it reports
:attr:`~aqaba_chl.sources.record.Status.BLOCKED` and the exact 401 it received. It does not fall
back to a published traffic figure, an estimate, or a "typical port" number. A blocked row and an
empty row mean opposite things — one says *go and register*, the other says *this source does not
cover us* — and the inventory is worth nothing if they look the same in a table.

WHY THIS SOURCE IS WORTH THE REGISTRATION
------------------------------------------
Aqaba is Jordan's only port and it handles fuel. Vessel traffic is therefore the most direct
available proxy for the pressure this coast is under, and it partly recovers a capability this
project already lost: direct oil-spill detection failed because real local spills sit far below
the SAR detection floor, so traffic density and anchoring are what remain.

⚠⚠ **PRESSURE AND RISK, NEVER IMPACT.** AIS says where vessels were. It does not say what they
damaged. "Anchoring pressure near the Reserve" is supportable; "anchoring damage to the Reserve"
is not, and no amount of traffic data will make it so — that needs benthic imagery over time,
which is a different variable. The foundation brief's §9 forbids the impact framing by name and
this is the second statement of it, at the point of temptation.

⚠ **AIS is not a census of vessels.** Class-A transponders are mandatory for large commercial
traffic; small craft, dive boats and anything with the transponder switched off are absent.
Coverage also depends on receiver geometry — satellite AIS over a narrow gulf hemmed by mountains
is not the same as coverage in open water. Any density map has to be read as *observed AIS
messages*, not *vessels present*.
"""

from __future__ import annotations

import os
import sys

from . import Role, SourceRecord, Status
from ._cli import run
from ._http import head_ok

NAME = "Global Fishing Watch (AIS)"
URL = "https://globalfishingwatch.org/our-apis/"
LICENCE = "CC BY-NC 4.0 for most API products — NON-COMMERCIAL; check before any paid deliverable"
UNLOCKS = ("vessel-traffic density · anchoring pressure near the Reserve · a pollution-RISK proxy "
           "where direct SAR detection failed · ballast and biofouling introduction risk")

API_ROOT = "https://gateway.api.globalfishingwatch.org/v3"
TOKEN_ENV = "GFW_API_TOKEN"
REGISTER_URL = "https://globalfishingwatch.org/our-apis/tokens"


def probe(*, refresh: bool = False) -> SourceRecord:   # `refresh` is unused: nothing is cached
    token = os.environ.get(TOKEN_ENV, "").strip()
    _, code = head_ok(f"{API_ROOT}/4wings/report")

    common = {
        "name": NAME, "role": Role.INGEST, "url": URL, "licence": LICENCE, "unlocks": UNLOCKS,
        "resolution": "0.01-0.1 deg gridded activity, daily-to-monthly; per-vessel where licensed",
    }

    if not token:
        return SourceRecord(
            **common, status=Status.BLOCKED,
            access=f"needs a free API token in ${TOKEN_ENV} — register at {REGISTER_URL}",
            detail={
                "endpoint reachable": f"yes (HTTP {code} without a token — the auth wall, not an "
                                      "outage)" if code else "no — could not reach the gateway",
                "token in environment": f"NO (${TOKEN_ENV} unset)",
                "cost": "free; registration is a form and an email confirmation",
                "blocking": "Variable K (vessel traffic and anchoring pressure) cannot start",
            },
            caveats=[
                "BLOCKED, not empty. Coverage of this box is UNKNOWN — nobody has looked yet.",
                ("The licence on most GFW API products is CC BY-NC. A commercial deliverable "
                "needs a different arrangement; settle that before building on it."),
                "When it is unblocked: PRESSURE AND RISK, never impact. AIS cannot see damage.",
            ],
        )

    # [untested] — no token has existed in this environment, so this branch has never run.
    return SourceRecord(
        **common, status=Status.ERROR,
        access=f"${TOKEN_ENV} is set, but this probe's authenticated path is unwritten",
        detail={"token in environment": "yes", "endpoint reachable": f"HTTP {code}"},
        caveats=[
            ("[untested] A token is present but the authenticated query is not implemented. "
            "Implement the 4wings report call and re-run; do NOT report coverage until it does."),
        ],
    )


if __name__ == "__main__":
    sys.exit(run(probe, __doc__))

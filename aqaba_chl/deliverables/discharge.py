"""A-7 — desalination discharge monitoring. ⚠⚠ A PROPOSAL. No discharge analysis exists.

    python -m aqaba_chl.deliverables.discharge --write

⚠⚠ **THIS IS NOT A BASELINE AND MUST NOT BE READ AS ONE.** No discharge-specific analysis exists in
this project: no plume work, no brine modelling, no outfall geometry, and **no row in `NUMBERS.md`**
— a proposal does not get one. What follows is a monitoring protocol and a detection limit,
proposed.

⚠⚠ **IT CANNOT BECOME A BASELINE UNTIL THE OUTFALL LOCATION IS DEFINED.** That is an **owner
action**, not an analysis task. Until a location exists there is nothing to take a "before" of.

⚠⚠ **ONCE THE PLANT DISCHARGES, THE "BEFORE" IS GONE PERMANENTLY.** This artefact cannot be
produced retroactively at any budget. That is the entire argument for doing it early, and it is the
only urgent thing on this page.

⚠ **The 0.112 K precision quoted here is A-1's, attributed to A-1.** It is what the thermal record
achieves pixel-to-pixel. It is **not** a discharge result and there is no discharge result.
"""

from __future__ import annotations

import sys

from ..sources.record import Role
from . import Artefact, table, write

COMMAND = "python -m aqaba_chl.deliverables.discharge --write"

PROTOCOL = [
    ("before any discharge", "freeze a dated, versioned thermal baseline over the outfall zone",
     "irreplaceable — cannot be produced later"),
    ("monthly, ongoing", "scene-mean and per-pixel anomaly against the frozen baseline",
     "detects a surface signature at the record's own precision"),
    ("each survey", "in-water CTD at depth over and around the outfall",
     "the only route to the brine signature; satellites cannot"),
    ("annually", "re-run the era checks — level AND boundary — across the baseline join",
     "an instrument change mid-programme would otherwise read as a plume"),
]


def build() -> str:
    return f"""
## ⚠⚠ Status: PROPOSED. Nothing here has been measured.

**No discharge analysis exists in this project.** There is no plume model, no brine work, no
outfall geometry, and no row in `NUMBERS.md` — a proposal does not get one. Everything below is a
design.

## Why it cannot start yet, and whose action that is

**The outfall location is not defined.** A baseline is a statement about a place; without one there
is no zone to freeze, no control to compare against, and no way to size the detection question.
⚠ **Defining it is an owner action**, not an analysis task.

## ⚠⚠ Why it is nonetheless urgent

**Once the plant discharges, the "before" is gone permanently.** No budget, instrument or method
recovers a pre-discharge baseline after the fact. Every month of delay is a month of baseline that
cannot be bought back, and this is the only time-critical item in the whole deliverable set.

## What the thermal record could detect, if pointed at a defined zone

| quantity | value | source |
| --- | --- | --- |
| per-pixel spatial precision | **0.112 K** | **A-1** — attributed there, not a discharge result |
| typical thermal plume, literature | 1–3 °C above ambient | external, for scale only |
| summer observability | ~100% of months carry usable scenes | A-1 coverage table |

⚠ A plume 1–3 °C above ambient sits an order of magnitude above the record's pixel-to-pixel noise,
so the **surface** signature is detectable in principle. That is a statement about the instrument,
not a finding about any discharge.

## ⚠⚠ The physics that decides the monitoring design

**Brine is denser than seawater and sinks.** The surface thermal signature is real and **partial**;
the impact is at depth, and **salinity at depth is in-water only — no satellite will ever provide
it.** A monitoring programme built on the thermal record alone measures the half that is easy.

See `deliverables/salinity/` — the CTD record is the depth half, and it is the reason that
artefact exists.

## Proposed protocol

{table(PROTOCOL, ("when", "what", "why"))}

## What would make this a deliverable

1. **An outfall location.** Owner action.
2. A frozen, dated, versioned baseline over that zone, signed off as pre-discharge.
3. A monitoring cadence agreed with whoever will act on it.

Until (1), this page is a design and is labelled as one.
"""


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    art = Artefact(
        slug="discharge", file="discharge_baseline.md",
        title="⚠ PROPOSED — desalination discharge monitoring, and why it cannot start yet",
        # ⚠ GULF is the basin this proposal concerns. The OUTFALL ZONE — the scope a real
        # baseline would carry — does not exist yet, which is the point of the page and is stated
        # in the fitness line rather than smuggled into the scope field as a word.
        command=COMMAND, scope="GULF",
        tier=Role.CONTEXT,
        fitness="FIT for deciding whether to commission a pre-discharge baseline and when; NOT FIT "
                "as a baseline, and NOT a discharge measurement — none exists",
        audience="the project company; IFC / EBRD / AIIB / EIB independent monitors")
    if "--write" in argv:
        print(f"wrote {write(art, build())}")
    else:
        print(build())
    return 0


if __name__ == "__main__":
    sys.exit(main())

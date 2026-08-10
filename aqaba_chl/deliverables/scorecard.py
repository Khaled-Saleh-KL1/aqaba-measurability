"""BUN-1 — Jordan's nine monitoring priorities, one page, with the instrument where not from space.

    python -m aqaba_chl.deliverables.scorecard --write

⚠ **Assembly only.** Every verdict and number here is quoted from the artefact that produced it;
nothing is computed on this page. Where a row says CLOSED, the mechanism is in
`deliverables/diagnostic/measurability_report.md` and the instrument that would work is named there
with a rough cost.

⚠⚠ **"CLOSED WITH A MECHANISM" IS A DELIVERED RESULT, NOT A GAP.** Five of the nine cannot be done
from orbit over this water, each for a measured reason. Reading those rows as failures is the
single most likely misreading of this page, and it inverts what the work is worth: a monitoring
plan that skips five dead ends is the product.
"""

from __future__ import annotations

import sys

from ..sources.record import Role
from . import Artefact, table, write

COMMAND = "python -m aqaba_chl.deliverables.scorecard --write"

NINE = [
    ("Sea temperature, reef scale", "✅ **DELIVERED**",
     "0.112 K per-pixel · 1,452 scenes · 1984–2026", "satellite — ours, 100 m",
     "`deliverables/sst/`"),
    ("Tide stage at overpass", "✅ **DELIVERED**",
     "3,372 acquisitions · −0.48 to +0.55 m", "model (EOT20) — no gauge needed",
     "`deliverables/tides/`"),
    ("Biodiversity baseline", "✅ **DELIVERED** as a bounded inventory",
     "1,057–1,629 species, north stretch", "archive (OBIS) — not a trend",
     "`deliverables/biodiversity/`"),
    ("Coastal change", "📈 **CHRONOLOGY**",
     "1.051 km² converted vs a 0.134 km² floor = 7.9×", "satellite — 42 years, load-bearing",
     "`deliverables/coastal/`"),
    ("Oil and surface films", "⛔ **CLOSED — mechanism**",
     "the 2022 spill was 700 m², **143× below the SAR floor**",
     "drone survey · shore watch · vessel reporting", "`deliverables/diagnostic/`"),
    ("Turbidity", "⛔ **CLOSED — mechanism**",
     "signal 1.16–1.60× noise · **August blind, 9.6 yr**",
     "in-water turbidity meter, a few hundred dollars", "`deliverables/diagnostic/`"),
    ("Underwater light (Kd)", "⛔ **CLOSED — mechanism**",
     "0.023–0.050 m⁻¹ against ±30–40% error — **the error bar is the signal**",
     "PAR sensors · or the existing Secchi programme", "`deliverables/diagnostic/`"),
    ("Benthic change", "⛔ **CLOSED — mechanism**",
     "11.2% per winter step · only 29.7% optically visible",
     "higher-resolution imagery · in-water transects", "`deliverables/diagnostic/`"),
    ("Thermal refugia", "⛔ **CLOSED — mechanism**",
     "land adjacency −0.578 K/100 m (p = 1.2e-22) over a 350 m reserve",
     "**in-water loggers** — footprint must fit inside 350 m", "`deliverables/diagnostic/`"),
]


def build() -> str:
    delivered = sum(1 for r in NINE if "DELIVERED" in r[1])
    closed = sum(1 for r in NINE if "CLOSED" in r[1])
    return f"""
**{delivered} delivered · 1 chronology · {closed} closed with a measured mechanism.**

{table(NINE, ("priority", "verdict", "the number", "instrument, if not from space", "artefact"))}

## ⚠⚠ How to read the CLOSED rows

**They are results, not gaps.** Each names a measured reason a satellite cannot answer that
question over *this* water, and the instrument that can. Five of nine is not a poor hit rate — it
is a monitoring plan with five dead ends already removed, and each was removed for a few days of
analysis rather than a procurement cycle.

⚠ **Two of the five are physical, not technical.** Sinking brine and hyperpycnal flood sediment
have no surface expression at all; no sensor improvement reaches them, ever.

## What this page does not say

**Not that these verdicts transfer.** Every limit is measured on this water — clear, narrow,
glint-prone, hemmed by hot desert. A turbidity verdict here says nothing about a turbid estuary.

**Not that the delivered three are reef-scale for every purpose.** Read each artefact's own fitness
line; two of them are basin-scale and say so.

**Not a forecast of what a bigger budget buys.** Where the mechanism is physical, it buys nothing.
"""


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    art = Artefact(
        slug="scorecard", file="nine_priorities.md",
        title="Jordan's nine monitoring priorities — verdict, number, and the instrument",
        command=COMMAND, scope="GULF", tier=Role.ORIGINATE,
        fitness="FIT for the 2027–2030 management plan and for deciding what to procure; NOT FIT "
                "as a verdict for any other basin — every limit is measured on this water",
        audience="ASEZA; the 2027–2030 management plan")
    if "--write" in argv:
        dest = write(art, build())
        import csv
        with (dest.parent / "nine_priorities.csv").open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(("priority", "verdict", "number", "instrument", "artefact"))
            w.writerows([[c.replace("**", "") for c in r] for r in NINE])
        print(f"wrote {dest}")
    else:
        print(build())
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""A-5 — the coastal change chronology, and a control design that cannot exist here.

    python -m aqaba_chl.deliverables.coastal --write

⚠⚠ **WHY 42 YEARS IS LOAD-BEARING AND 12 IS NOT.** The signal clears its own noise floor **7.9×**
over 43 years of Landsat and only **1.4×** over 12 years of Sentinel-2 — which fails the registered
bar. The archive length is not a nicety; it is the reason the finding exists at all.

⚠⚠ **THE SPATIAL-CONTROL DESIGN CANNOT EXIST IN JORDAN, BY CONSTRUCTION.** It needs **33.00 km** of
coast and Jordan has **29.21 km**. That is not a data gap to fill — it is a geometric impossibility,
and it generalises to every small-coastline state.
"""

from __future__ import annotations

import sys

from ..sources.record import Role
from . import Artefact, table, write

COMMAND = "python -m aqaba_chl.deliverables.coastal --write"

CHRONOLOGY = [
    ("converted area, 1984–2026", "**1.051 km²**", "`python -m aqaba_chl.coastal.gate_d1`"),
    ("flip-flop noise floor", "**0.134 km²**", "as above"),
    ("signal over floor", "**7.9×**", "as above"),
    ("coastal surface change", "**23.3%**", "as above"),
    ("inland control", "**2.9%**", "as above"),
    ("monotone since", "**1988**", "as above"),
    ("before–after, three sites", "**1.96× · 2.32× · 4.64×**", "as above"),
]
FEASIBILITY = [
    ("coast required for ONE disjoint null draw", "**33.00 km**", "2·k·r + 2·ΣR, k=3, ΣR=7.5, r=3.0"),
    ("coast Jordan has", "**29.21 km**", "measured"),
    ("shortfall", "**3.79 km**", "the design cannot be run, at any budget"),
]


def build() -> str:
    return f"""
## The chronology

{table(CHRONOLOGY, ("quantity", "value", "command"))}

**1.051 km² of coast converted against a 0.134 km² flip-flop floor — 7.9× the noise.** The inland
control moves 2.9% against the coast's 23.3%, so the change is coastal rather than a processing
artefact affecting the whole scene.

## ⚠ Why the 42-year archive is load-bearing

| record | span | signal / floor |
| --- | --- | --- |
| Landsat | 43 years | **7.9×** |
| Sentinel-2 | 12 years | **1.4×** — fails the registered bar |

**The same coast, the same method, and only one of them supports the claim.** A 12-year record here
does not produce a weaker version of this finding; it produces no finding.

## The feasibility result — a separable section, and it is the transferable half

{table(FEASIBILITY, ("quantity", "value", "note"))}

⚠⚠ **A spatial-control design for this question needs 33.00 km of coastline and Jordan has 29.21.**
Not "we lack the data" — **the design cannot be constructed**, because the country is shorter than
the minimum separation the null draws require. No budget, sensor or method changes that.

**This generalises to every small-coastline state**, and it is worth more outside Jordan than the
chronology is: it tells anyone attempting a coastal control design how much coast they need before
they start.

## ⚠ What this is not

**Not a causal attribution.** Conversion is measured; what drove it is not in these data.

**Not a Reserve-scale statement** without restating the scope — the gazetted corridor is 3.03 km²
and the stretch box is 84.9 km², and a conversion figure over one is not a figure over the other.
"""


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    art = Artefact(
        slug="coastal", file="coastal_report.md",
        title="Coastal change 1984–2026 — and a control design Jordan is too short for",
        command=COMMAND, scope="BOX", tier=Role.ORIGINATE,
        fitness="FIT for a 42-year conversion chronology and for the control-design feasibility "
                "bound; NOT FIT for causal attribution or for Reserve-scale claims unrestated",
        audience="ASEZA planning; World Heritage state-of-conservation reporting")
    if "--write" in argv:
        dest = write(art, build())
        import csv
        with (dest.parent / "coastal_chronology.csv").open("w", newline="") as fh:
            w = csv.writer(fh); w.writerow(("quantity", "value", "source"))
            w.writerows([(a, b.replace("**", ""), c) for a, b, c in CHRONOLOGY])
        print(f"wrote {dest}")
    else:
        print(build())
    return 0


if __name__ == "__main__":
    sys.exit(main())

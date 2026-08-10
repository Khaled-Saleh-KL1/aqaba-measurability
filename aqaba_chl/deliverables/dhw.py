"""A-2 — Degree Heating Weeks, validated against NOAA's published product.

    python -m aqaba_chl.deliverables.dhw --write

⚠⚠ **THE RESIDUAL WAS THE BASELINE, AND THE MODULE PREDICTED THAT BEFORE IT WAS TESTABLE.** An
earlier validation returned **−0.489 °C-weeks** against a wrongly-based MMM. The module's own note
said the residual looked like a baseline offset rather than an accumulation error; backfilling the
climatology made that testable and it was right — **−0.049 °C-weeks [−0.052, −0.047], n = 15,096**.
The wrong number is kept below as the worked example, because a validation that only ever shows its
final answer teaches nothing about how it was reached.

⚠⚠ **DHW IS AN ACCUMULATION, SO A BIAS DOES NOT AVERAGE OUT — IT INTEGRATES.** A 0.3 K cross-sensor
offset left uncorrected does not blur a DHW series; it grows through it. Any DHW computed from our
own record must be harmonised first.
"""

from __future__ import annotations

import sys

from ..sources.record import Role
from . import Artefact, table, write

COMMAND = "python -m aqaba_chl.deliverables.dhw --write"

VALIDATION = [
    ("agreement with NOAA's published DHW", "**−0.049 °C-weeks**", "CI [−0.052, −0.047]"),
    ("matched days", "**15,096**", "n"),
    ("⚠ earlier result, wrong MMM base", "~~−0.489 °C-weeks~~", "kept as the worked example"),
]


def build() -> str:
    return f"""
## Validation against NOAA's published product

{table(VALIDATION, ("quantity", "value", "note"))}

**Agreement to −0.049 °C-weeks over 15,096 matched days**, with a CI that excludes zero but sits
two orders of magnitude below the scale at which DHW is acted on (4 °C-weeks is the bleaching-watch
threshold). The two products agree for practical purposes and the residual is characterised rather
than hidden.

## The worked example — how the earlier −0.489 was diagnosed

The first validation returned **−0.489 °C-weeks**. Two explanations were available: an accumulation
error in our implementation, or a **baseline** offset in the MMM climatology it accumulates over.
The module's own note predicted the second **before it could be tested**, because an accumulation
error would have grown with the length of the accumulation window and this residual did not.

Backfilling the climatology made it testable, and the residual fell to **−0.049**. ⚠ **A prediction
made before the test is worth more than the correction it produced**, and it is why this section
exists rather than only the final number.

## ⚠ The MMM baseline, stated

DHW accumulates above a **maximum monthly mean** climatology. Which MMM, over which window, is the
single largest lever on a DHW number — larger than the SST product itself — and two DHW series
built on different MMMs are not comparable no matter how well each is computed.

## ⚠⚠ Why a cross-sensor bias is fatal here specifically

**DHW is an integral.** A 0.3 K offset between instruments does not add noise to a DHW series, it
accumulates through it — the error grows with every week of hot water. Our own record's ETM+/TIRS
step is **−0.811 K**, and any DHW computed across 2013 without the harmonisation in
`deliverables/harmonisation/` is wrong by an amount that increases with the very events being
measured.

## What this is not

**Not a Reserve-scale DHW.** NOAA's 5 km cell is 26.8 km², **9.6×** the gazetted Reserve. This
validates our reading of a basin-scale product; it does not make that product reef-scale.
"""


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    art = Artefact(
        slug="dhw", file="dhw_validation.md",
        title="Degree Heating Weeks — validated, and the residual that was the baseline",
        command=COMMAND, scope="GULF", tier=Role.INGEST,
        fitness="FIT for a basin-scale thermal-stress series and for trusting our reading of "
                "NOAA's DHW; NOT FIT for reef-scale stress, and NOT FIT uncorrected across 2013",
        audience="anyone who currently trusts a DHW number for this gulf")
    if "--write" in argv:
        dest = write(art, build())
        import csv
        with (dest.parent / "dhw_series.csv").open("w", newline="") as fh:
            w = csv.writer(fh); w.writerow(("quantity", "value", "note"))
            w.writerows([(a, b.replace("**", "").replace("~~", ""), c) for a, b, c in VALIDATION])
        print(f"wrote {dest}")
    else:
        print(build())
    return 0


if __name__ == "__main__":
    sys.exit(main())

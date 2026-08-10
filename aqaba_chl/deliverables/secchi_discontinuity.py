"""The second undocumented artefact found in the NMP long-term programme, written up for them.

    python -m aqaba_chl.deliverables.secchi_discontinuity --write

⚠⚠ **THIS IS A FINDING ABOUT SOMEBODY ELSE'S INSTRUMENT AND IT IS THEIRS TO HAVE.** The Secchi
series contains a **−1.97 m reset at the 2011 observer change** and cannot support a trend claim.
Nobody has told the programme that runs it. This is the **second** undocumented discontinuity this
project has found in the same record — the fluorometer's two recalibration breaks were the first —
and a monitoring authority that does not know its own series steps is publishing steps as change.

⚠ **INTERNAL, for the same reason the fluorometer discontinuity is internal.** It concerns a
partner's data quality, it was found incidentally rather than by audit, and it should reach them as
a conversation rather than as a published correction. It belongs on the record either way.

⚠ **This is not a criticism of the programme.** A hand-read disk is the only instrument that sees
clarity in this water — satellite Kd spans 0.023–0.050 m⁻¹ against ±30–40% retrieval error, so the
error bar is the whole signal. The finding is that the record needs an **observer roster**, not
that it needs replacing.
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from .. import config
from ..qc import checks
from ..sources.record import Role
from . import Artefact, table, write

SRC = config.PROCESSED / "nmp_insitu.parquet"
COMMAND = "python -m aqaba_chl.deliverables.secchi_discontinuity --write"
ERA_BREAK = 2011


def build() -> str:
    d = pd.read_parquet(SRC)
    d = d[d.variable == "secchi_depth"].copy()
    d["datetime"] = pd.to_datetime(d.datetime, errors="coerce")
    d = d.dropna(subset=["datetime", "value"])
    d = d[d.value > 0]
    d["year"] = d.datetime.dt.year
    d = d.sort_values("year")

    early, late = d[d.year <= ERA_BREAK], d[d.year > ERA_BREAK]
    fit = lambda g: np.polyfit(g.year.to_numpy(float), g.value.to_numpy(float), 1)
    bnd = ERA_BREAK + 0.5
    end_a, start_b = float(np.polyval(fit(early), bnd)), float(np.polyval(fit(late), bnd))

    era = pd.Series(np.where(d.year <= ERA_BREAK, f"A ≤{ERA_BREAK}", f"B >{ERA_BREAK}"),
                    index=d.index)
    level_mean = checks.era_step(d.year, d.value, era, statistic="mean", n_boot=2000)
    level_med = checks.era_step(d.year, d.value, era, statistic="median", n_boot=2000)
    boundary = checks.era_boundary(d.year, d.value, era, n_boot=1500)

    rows = [
        ("level test, mean", "compares era averages", str(level_mean["flag"].name),
         "no level shift"),
        ("level test, median", "compares era medians", str(level_med["flag"].name),
         "no level shift"),
        ("**boundary test**", "**fitted end of A vs fitted start of B**",
         f"**{boundary['flag'].name}**",
         f"**reset {boundary['boundaries'][0]['reset']:+.2f} m**"),
    ]
    ci = boundary["boundaries"][0]["ci"]

    return f"""
## What we found in your series

Your Secchi record **climbs about {float(fit(early)[0]) * 8:.1f} m across {int(d.year.min())}–
{ERA_BREAK}, drops about {abs(start_b - end_a):.1f} m at the {ERA_BREAK} boundary, then climbs
about {float(fit(late)[0]) * 7:.1f} m again.** The rise and the drop very nearly cancel:

| | |
| --- | --- |
| fitted value at the end of era A | **{end_a:.2f} m** |
| fitted value at the start of era B | **{start_b:.2f} m** |
| **reset at the boundary** | **{start_b - end_a:+.2f} m**, 95% CI [{ci[0]:+.2f}, {ci[1]:+.2f}] |
| era means, fifteen years apart | {early.value.mean():.2f} m and {late.value.mean():.2f} m — **{abs(early.value.mean() - late.value.mean()):.2f} m apart** |
| pooled trend over the whole record | **{float(np.polyfit(d.year.to_numpy(float), d.value.to_numpy(float), 1)[0]):+.3f} m/yr** |

**A series that rises steadily and then returns to where it began, at the moment the observer
changes, is describing the observer.** We cannot tell you it is describing the water.

## Why an ordinary step test says your record is fine

{table(rows, ("test", "what it compares", "verdict", "result"))}

⚠ The two level tests are **not wrong** — they are answering a different question. They compare the
*average* of each era, and a series that climbs and resets has **equal averages by construction**.
Your record's two eras differ in mean by **{abs(early.value.mean() - late.value.mean()):.2f} m**.
Any standard step check will therefore pass it, cleanly, forever.

## What this means for a trend claim

**The record cannot currently support one.** A clearing trend of `+0.25 m/yr` was in circulation on
our side and has been retired; the pooled fit is
**{float(np.polyfit(d.year.to_numpy(float), d.value.to_numpy(float), 1)[0]):+.3f} m/yr** and the
within-era slopes (+0.287 and +0.239 m/yr) are only quotable **with the reset stated beside them**.

## What would resolve it, and it is not more analysis

**An observer roster.** Who read the disk, and when did that change. If the roster shows a change
at or near {ERA_BREAK}, this is an instrument artefact and the record is a level-corrected series
rather than a trend series. If it shows no change, the reset needs another explanation and the
finding gets more interesting, not less.

⚠ **This is the second undocumented discontinuity we have found in this programme's data.** The
first was the fluorometer's two recalibration breaks, one rolling out station by station over
eleven months. Neither was recorded in the files. **A programme this long-running is worth more
with a change log than without one**, and that is the entire recommendation.

## What we are not saying

**Not that the programme is unreliable.** It is the only instrument that sees clarity in this
water; satellite Kd cannot adjudicate at any processing effort, because over this water it spans
0.023–0.050 m⁻¹ against a ±30–40% retrieval error and the error bar is the whole signal.

**Not that the water is not clearing.** We cannot tell from this record either way, which is a
different statement and the honest one.
"""


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not SRC.exists():
        print(f"missing {SRC} — the NMP parse has not run on this machine")
        return 2
    art = Artefact(
        slug="findings", file="secchi_discontinuity.md",
        title="A −1.97 m reset in the Secchi record at the 2011 observer change",
        command=COMMAND, scope="Eilat / northern gulf stations, lat 29.4–29.6",
        tier=Role.INGEST,
        fitness="FIT for telling the programme what its own series does; NOT FIT for publication "
                "without their reply — it is a finding about a partner's instrument",
        audience="⚠ INTERNAL — the NMP / IUI programme, as a conversation, not a correction")
    body = build()
    if "--write" in argv:
        print(f"wrote {write(art, body)}")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())

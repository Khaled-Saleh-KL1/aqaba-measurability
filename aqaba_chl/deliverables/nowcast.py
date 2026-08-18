"""A-6a — the chlorophyll nowcast's validation. The scoring is the achievement, not the method.

    python -m aqaba_chl.deliverables.nowcast --write

⚠⚠ **A-6b — the operational daily output (`nowcast_today.json`) — IS DEFERRED, AND DELIBERATELY.**
It is a **run loop**, not a document: it needs a scheduler, an archive of forecasts at issue time,
and a failure policy. That is infrastructure track `E3`, and it is tracked there rather than
half-built here. **Nothing in this validation depends on it.**

⚠⚠ **THE HONEST FRAMING: climatology plus shrunk persistence is a STANDARD BASELINE.** Nothing here
is a novel model. What is worth having is the **scoring** — leave-one-year-out, year-blocked
intervals, a basis label on every single day, and the comparison against raw persistence that
inverts the answer.

⚠ **Skill is MSE against day-of-year climatology, leave-one-year-out, on LOG chlorophyll.** All
three qualifiers change the number; a skill figure without them is not comparable to anything.
"""

from __future__ import annotations

import sys

import pandas as pd

from .. import config
from ..sources.record import Role
from . import Artefact, table, write

SRC = config.PROCESSED / "verification_log_full.parquet"
COMMAND = "python -m aqaba_chl.deliverables.nowcast --write"

#: ⚠⚠ **QUOTED, NOT COMPUTED — and this module is the reason the artefact footer needs a caveat.**
#: These are the published estimand-B figures from NUMBERS.md §1/§1b, transcribed by hand. They are
#: NOT recomputed here: scoring them needs the 13 GB gridded store, which this deliverable does not
#: open. `python -m aqaba_chl.skill_estimand --zarr data/processed/goa_gridded_full.zarr` is what
#: prints them.
#:
#: This is the exact shape of the failure the canonical-number rule exists to catch — a headline
#: living in a file rather than in a computation — sitting inside the deliverable for the headline
#: product. It is named here rather than hidden, and the artefact says so in its own body. Fixing it
#: properly means having this module call the estimand, which is open work.
SKILL_B = (0.270, 0.210, 0.152, 0.104, 0.088, 0.086, 0.085)
COPIED = (0.053, -0.110, -0.252, -0.398, -0.356, -0.318, -0.270)


def build() -> tuple[str, pd.DataFrame]:
    d = pd.read_parquet(SRC)
    basis = d.basis.value_counts(normalize=True).mul(100).round(1)
    per_lead = d.groupby("lead_days").size()

    rows = [(str(L), f"{SKILL_B[L - 1]:+.3f}", f"{COPIED[L - 1]:+.3f}",
             f"{SKILL_B[L - 1] - COPIED[L - 1]:+.3f}", f"{per_lead.get(L, 0):,}")
            for L in range(1, 8)]
    brows = [(str(k), f"{v:.1f}%") for k, v in basis.items()]
    scored = int((d.lead_days >= 1).sum())

    body = f"""
**{len(d):,} rows** in the verification log, leads **0–7**; the table below scores the
**{scored:,}** of them at leads 1–7. Lead 0 is the leakage audit, not a forecast
(NUMBERS.md §1d), which is why it is counted here and not scored below.

⚠ **This document is A-6a. The operational daily output (A-6b) is deferred** — it is a run loop
with a scheduler and a forecast archive, tracked on the infrastructure track as `E3`. Nothing below
depends on it.

## The comparison that inverts the answer

Identical days, identical information. Only the treatment of the persistence term differs.

{table(rows, ("lead (d)", "shrunk (estimand B)", "copied forward", "paired delta", "rows in log"))}

**Same information, opposite outcome.** Copied-forward persistence is *worse than climatology* from
lead 2 onward; shrunk toward climatology it is better at every lead. ⚠ **The achievement is the
scoring, not the method** — climatology plus shrunk persistence is a standard baseline, and saying
so is what makes the rest of the numbers believable.

## What the skill number means, exactly

⚠ **The skill columns above are QUOTED from NUMBERS.md §1/§1b, not recomputed here** — this module
does not open the gridded store. `python -m aqaba_chl.skill_estimand --zarr
data/processed/goa_gridded_full.zarr` is what prints them, and NUMBERS.md §1 records that the store
has since been extended, so a re-run today returns +0.266 at lead 1 rather than +0.270. Only the
row counts and the basis table below are computed by this command.

**MSE skill against day-of-year climatology, leave-one-year-out, on log chlorophyll**, pooled over
24 years (estimand **B**). ⚠ All four qualifiers move the number:

- **Estimand A** (mean of 24 annual scores) gives +0.250 at lead 1 against B's +0.270.
- Year-blocked 95% CI at lead 1 is **[+0.177, +0.350]**; at lead 7, **[+0.034, +0.126]**.
- **21 of 24 years positive** at lead 1, sign test p ≤ 0.0066 at every lead.

## Basis label on every day

⚠⚠ **THIS TABLE IS NOT THE SHIPPED CONFIGURATION, AND THE SHARES BELOW ARE NOT THE DAY CENSUS.**
It is computed from `data/processed/verification_log_full.parquet`, which NUMBERS.md §1 marks
**PRE-shrinkage — never score from it**: it is the retired `cap = 3` run, where an observation
older than three days was refused and the day fell back to climatology. That is why climatology
dominates it. The shipped configuration uses `cap = 14`, and its census is
**31.9% observation · 64.8% persistence · 3.3% climatology-only** (NUMBERS.md §1) — which is what
the "roughly 3%" sentence below refers to.

{table(brows, ("basis", "share of days — retired cap = 3 log, NOT the shipped system"))}

⚠ **A forecast that is climatology-only is labelled as such, every day.** Roughly 3% of days have
no usable recent observation *under the shipped `cap = 14`*, and a system that hid those behind a
single interval would be reporting confidence it does not have.

⚠ **Open defect.** This section should read the shipped run rather than the retired log. Until it
does, quote NUMBERS.md §1 for the day census, not the table above.

## Interval calibration

Empirically **77.8% coverage at a nominal 80%** and **94.3% at 95%** — the intervals are honest
rather than nominal, which is the property that matters operationally.

## ⚠ What this is not

**Not a forecast of a bloom.** It is a short-range nowcast of a smoothed field, and the
chlorophyll target itself carries a NO-GO for the reef-scale question.

**Not operational.** See A-6b: without an archive of forecasts at issue time, skill after the fact
cannot be verified, and every day that passes without one is evidence lost permanently.
"""
    return body, d.groupby("lead_days").size().rename("rows").to_frame()


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not SRC.exists():
        print(f"missing {SRC}")
        return 2
    body, per_lead = build()
    art = Artefact(
        slug="nowcast", file="nowcast_validation.md",
        title="Chlorophyll nowcast — the validation, and why the scoring is the achievement",
        command=COMMAND, scope="GULF", tier=Role.ORIGINATE,
        fitness="FIT for judging whether this nowcast beats climatology, and by how much; NOT FIT "
                "for operational use until A-6b archives forecasts at issue time",
        audience="port and dive operators; desalination intake; aquaculture")
    if "--write" in argv:
        dest = write(art, body)
        per_lead.to_csv(dest.parent / "nowcast_skill_by_lead.csv")
        print(f"wrote {dest}")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())

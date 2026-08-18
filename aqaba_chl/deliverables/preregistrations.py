"""BUN-4 — every pre-registration and its outcome, including the kills and the one reversal.

    python -m aqaba_chl.deliverables.preregistrations --write

⚠⚠ **THIS IS WHAT MAKES EVERY OTHER NUMBER BELIEVABLE, AND IT ONLY WORKS BECAUSE THE FAILURES ARE
HERE TOO.** An archive of registrations that all succeeded is a marketing document. Four hypotheses
were killed under criteria written before the run, and **one kill was reversed** when the
implementation rather than the hypothesis turned out to be at fault.

⚠⚠ **A PREREGISTRATION IS NEVER EDITED AFTER THE FACT.** Its only value is that it records what was
predicted *before* the data were seen; rewriting the body destroys precisely that. Where a
registration has been overtaken, it is marked **SUPERSEDED** and the original text stands.

⚠ **Assembly only.** Outcomes are quoted from `docs/record/decisions.md` and each registration; nothing is
recomputed here.
"""

from __future__ import annotations

import sys

from .. import config
from ..sources.record import Role
from . import Artefact, table, write

COMMAND = "python -m aqaba_chl.deliverables.preregistrations --write"
DOCS = config.PROJECT_ROOT / "docs"

REGISTRATIONS = [
    ("preregistrations/thermal-pixel-noise-preregistration.md", "Per-pixel spatial noise floor",
     "✅ **HELD**", "0.112 K — the number every spatial product rests on"),
    ("preregistrations/three-variables-preregistration.md", "Turbidity · underwater light · oil",
     "⛔ **ALL THREE KILLED**",
     ("each under criteria written before the run: 1.16–1.60× noise with August blind; "
      "Kd error bar equal to the signal; the 2022 spill 143× below the SAR floor")),
    ("preregistrations/kd-trend-preregistration.md", "Kd as an independent check on the Secchi trend",
     "⛔ **KILLED — and now SUPERSEDED**",
     ("Kd cannot corroborate at any effort. ⚠ The trend it was to corroborate has since been "
      "retired: the Secchi record is a sawtooth with a −1.97 m reset at the 2011 observer "
      "change")),
    ("preregistrations/benthic-preregistration.md", "Benthic change detection in the Reserve",
     "⛔ **KILLED**",
     "detection limit 11.2% per winter step over the 29.7% that is optically visible"),
    ("preregistrations/marine-heatwave-preregistration.md", "Marine heatwave metrics from our record",
     "🟡 **KILLED, THEN SPLIT**",
     ("Hobday's metrics are integrals over consecutive days and we observe 7.34% of them. The "
      "variable survives as a PAIR — CRW says when, we say where")),
    ("preregistrations/thermal-refugia-preregistration.md", "Persistent cool refugia inside the Reserve",
     "⛔ **KILLED BY ITS OWN §6**",
     ("a 0.620 K pattern reproducing at r = 0.999, killed by the land-adjacency confound the "
      "registration required testing: −0.578 K per 100 m, p = 1.2e-22")),
    # ⚠ These two live under docs/scarcity/ with the 23-basin study they belong to, not under
    # docs/preregistrations/. They were MISSING from this archive until 2026-08-17, so it announced
    # six registrations while eight were on disk — an archive that under-reports its own kills is
    # the one kind of error this document cannot afford.
    ("scarcity/mld-nitrate-preregistration.md", "Winter mixing depth → winter surface nitrate",
     "✅ **HELD**",
     ("run 2026-08-06 unmodified: Spearman +0.882, p = 1.4e-5. The mechanism the bloom "
      "registration below could not find in the chlorophyll is present in the nutrient")),
    ("scarcity/winter-mixing-bloom-preregistration.md", "Winter mixing depth → the spring bloom",
     "⛔ **NULL**",
     ("run 2026-08-06 unmodified on the full 509-cast record. The registration named the sign and "
      "the power before the run, and the run did not deliver them")),
]

REVERSAL = """
## ⚠⚠ The kill that was reversed — and why it is the most important row here

**A null indicts the implementation as well as the hypothesis.** One registered kill was later
overturned when the *code*, not the hypothesis, turned out to be at fault: `checks.era_step` on
**means** reported *"no detectable step"* across the NMP fluorometer's **77× discontinuity** — a
break this project had itself documented. The era had a median of 0.32 and a standard deviation of
43.9, and a bootstrap on a difference of means over that tail returns a CI three orders of magnitude
wide that spans zero.

Run on **medians**, the step is there. The verdict was reversed, `era_step` now takes a `statistic`
argument, and `qc.report` runs **both at every boundary** and prints their disagreement as a finding
rather than resolving it.

⚠ **The same rule fired again on 2026-08-10, one level up.** `era_step` returned a confident null on
the Secchi sawtooth because it compares era *averages* and a sawtooth has equal averages by
construction. That is not a wrong statistic — it is a **test battery that cannot represent the
shape**, and it produced a clean answer on every instance of it until `checks.era_boundary` was
added. **An implementation that cannot represent a class of artefact returns a null for every
instance of it.**
"""


def build() -> str:
    rows = []
    for fname, subject, outcome, detail in REGISTRATIONS:
        exists = "✅" if (DOCS / fname).exists() else "⚠ missing"
        label = fname.rsplit("/", 1)[-1]
        rows.append((f"[`{label}`](../../docs/{fname})", subject, outcome, detail, exists))

    killed = sum(1 for r in REGISTRATIONS if "KILLED" in r[2])
    return f"""
**{len(REGISTRATIONS)} registrations · {killed} hypotheses killed under criteria written before the
run · 1 kill reversed when the implementation was at fault.**

⚠ An archive in which everything succeeded would be worth nothing. The kills are the evidence that
the criteria were real, and the reversal is the evidence that the kills were themselves audited.

{table(rows, ("registration", "subject", "outcome", "what happened", "on disk"))}
{REVERSAL}
## Why a registration is never edited

A pre-registration's only value is that it records what was predicted **before** the data were
seen. Editing the body after the fact destroys exactly that, so an overtaken registration is marked
**SUPERSEDED** in place and its original text stands — see `kd-trend-preregistration.md`, overtaken
when the trend it was written to corroborate was retired.

## What this archive is for

Every number this project publishes rests on the claim that its criteria were fixed in advance.
**This is where that claim is checkable.** A reader who doubts a result can read what was predicted
before it, including for the results that did not survive.
"""


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    art = Artefact(
        slug="preregistrations", file="preregistration_archive.md",
        # ⚠ Five, not four: the body counts `KILLED` across REGISTRATIONS and prints 5. A typed
        # title that disagrees with the number the command computes is the one defect this
        # artefact's own footer promises cannot happen — keep the two in step.
        title="The pre-registration archive — five kills, one reversal, nothing edited",
        command=COMMAND, scope="GULF", tier=Role.ORIGINATE,
        fitness="FIT for auditing whether this project's criteria were fixed in advance; NOT FIT "
                "as a results summary — several rows here are hypotheses that did not survive",
        audience="any reviewer deciding how much to trust the rest of these artefacts")
    if "--write" in argv:
        print(f"wrote {write(art, build())}")
    else:
        print(build())
    return 0


if __name__ == "__main__":
    sys.exit(main())

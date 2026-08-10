"""A-1 — sea temperature at reef scale, and the two accuracies that are not the same number.

    python -m aqaba_chl.deliverables.sst --write

⚠⚠ **ABSOLUTE ACCURACY AND SPATIAL NOISE ARE DIFFERENT QUANTITIES AND MAPPING RESTS ON THE SECOND.**
Absolute accuracy (1.386 K against in-situ) is for comparing a pixel to a thermometer. Per-pixel
spatial noise (0.112 K) is for comparing one pixel to its neighbour. A discharge plume, a refugium
and a cross-shore gradient are all comparisons of the second kind, and quoting the first against
them understates this record by an order of magnitude.

⚠⚠ **THE INSTRUMENTS ARE NOT JOINED HERE.** ETM+ sits −0.811 K from TIRS. Any statistic crossing
2013 must be harmonised first — see the A-3 harmonisation note — and this series is deliberately
delivered uncorrected so the correction is visible rather than baked in.
"""

from __future__ import annotations

import sys

import pandas as pd

from .. import config
from ..sources.record import Role
from . import Artefact, discrepancy, table, write

SRC = config.PROCESSED / "thermal_archive_series.csv"
COMMAND = "python -m aqaba_chl.deliverables.sst --write"
#: NUMBERS.md §"Usable scenes, registered criteria". ⚠ Kept as a cross-check, not as the source:
#: if the archive is re-run and this is not updated with it, the artefact must SAY so rather than
#: quietly print a different number. It was 1,435 before the 2026-08-10 read-failure recovery.
DOC_SCENES = 1452


def build() -> tuple[str, pd.DataFrame]:
    d = pd.read_csv(SRC, parse_dates=["date"]).dropna(subset=["mean_C_native"])
    per_inst = d.groupby("instrument").agg(
        scenes=("id", "count"), first=("date", "min"), last=("date", "max"),
        mean_C=("mean_C_native", "mean"), sd_K=("sd_K_native", "mean"))
    rows = [(i, f"{r.scenes:,}", f"{r.first:%Y-%m}", f"{r.last:%Y-%m}",
             f"{r.mean_C:.2f}", f"{r.sd_K:.3f}") for i, r in per_inst.iterrows()]

    monthly = d.assign(month=d.date.dt.month).groupby("month").agg(
        scenes=("id", "count"), mean_C=("mean_C_native", "mean"))
    mrows = [(f"{m:02d}", f"{r.scenes:,}", f"{r.mean_C:.2f}") for m, r in monthly.iterrows()]

    flag = ""
    if len(d) != DOC_SCENES:
        flag = discrepancy("usable scene count", f"{DOC_SCENES:,}", f"{len(d):,}",
                           note="The archive was re-run on 2026-08-10 to recover read failures; "
                                "the census rows may not have moved with it.")

    body = f"""
**{len(d):,} usable scenes**, {d.date.min():%Y-%m-%d} → {d.date.max():%Y-%m-%d}, scene means over
the registered open-water patch.
{flag}
## The two accuracies, and which one mapping uses

| quantity | value | what it is for |
| --- | --- | --- |
| absolute accuracy vs in-situ | **1.386 K** (n = 18 pairs, **12 independent casts**) | comparing a pixel to a thermometer |
| **per-pixel spatial noise** | **0.112 K** | **comparing one pixel to its neighbour** |

⚠ **Every spatial product this project makes rests on the second number.** A plume, a refugium, a
cross-shore gradient — all are pixel-to-pixel comparisons, and the 1.386 K figure is the wrong
yardstick for them. ⚠ The 18 pairs come from only 12 independent casts; the cast-clustered
interval is **[−0.957, +0.430]** against a naive **[−0.846, +0.462]**.

## By instrument — and they are NOT joined

{table(rows, ("instrument", "scenes", "first", "last", "mean °C", "mean sd K"))}

⚠⚠ **ETM+ sits −0.811 K from TIRS.** This series is delivered **uncorrected**. Any statistic that
crosses the 2013 boundary — a trend, a heatwave count, a degree-heating accumulation — must apply
the harmonisation first; see `deliverables/harmonisation/`. Exceedance over the same record is
**21.1% uncorrected against 37.8% harmonised**, a 16.7 pp gap that looks entirely reasonable either
way.

## Coverage by month

{table(mrows, ("month", "scenes", "mean °C"))}

## What this is not

**Not a daily record.** Landsat revisits every 8–16 days and the archive observes ~7% of calendar
days. Anything defined on consecutive days — Hobday marine-heatwave metrics above all — cannot be
computed from it, and interpolating to daily manufactures the quantity being measured.

**Not gap-free.** 2012 has no usable scene and is left empty rather than filled.
"""
    return body, per_inst


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not SRC.exists():
        print(f"missing {SRC}")
        return 2
    body, per_inst = build()
    art = Artefact(
        slug="sst", file="sst_report.md",
        title="Sea temperature at 100 m — and the accuracy that mapping actually uses",
        command=COMMAND, scope="GULF", tier=Role.ORIGINATE,
        fitness="FIT for pixel-to-pixel spatial comparison at 0.112 K; NOT FIT for absolute "
                "thermometry, and NOT FIT across the 2013 boundary without harmonisation",
        audience="ASEZA; desalination lenders and their monitors; reef managers")
    if "--write" in argv:
        dest = write(art, body)
        per_inst.to_csv(dest.parent / "sst_series.csv")
        print(f"wrote {dest}")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())

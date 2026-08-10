"""C-10 — depth-resolved salinity from our own CTD casts. Misfiled as a satellite failure.

    python -m aqaba_chl.deliverables.salinity --write

⚠⚠ **THIS WAS FILED UNDER "SATELLITE CANNOT DO THIS" WITHOUT ANYONE ASKING WHETHER WE ALREADY HELD
IT.** We do — 509 casts, 2004–2018, depth-binned. The correction is the deliverable as much as the
series is: *a capability can be absent from the satellite record and present in the filing cabinet*,
and no amount of remote-sensing work would ever have found it.

⚠⚠ **WHY DEPTH-RESOLVED SALINITY IS THE ONE THAT MATTERS FOR DISCHARGE.** Brine is **denser than
seawater and sinks**. Its signature is at depth, and **no satellite will ever measure it** — the
surface thermal plume is real but partial, and a monitoring programme built on surface data alone
would miss the layer the impact happens in. This is in-water only, permanently.

⚠ **Not real time.** These are historical casts; the newest is 2018. Anything operational needs an
in-water sensor, and that is a procurement, not an analysis.
"""

from __future__ import annotations

import sys

import pandas as pd

from .. import config
from ..sources.record import Role
from . import Artefact, table, write

SRC = config.PROCESSED / "nmp_ctd_binned.parquet"
COMMAND = "python -m aqaba_chl.deliverables.salinity --write"

#: ⚠ The fluorometer's two undisclosed breaks make its era check mandatory; salinity carries no
#: such documented discontinuity, but the same era boundaries are reported so a reader can see
#: that the check ran rather than assuming it was unnecessary.
ERA_BREAKS = (2009, 2012)


def build() -> tuple[str, pd.DataFrame]:
    d = pd.read_parquet(SRC).dropna(subset=["salinity"])
    d = d[(d.salinity > 30) & (d.salinity < 45)]          # physically possible for this basin

    by_depth = d.groupby("depth_bin").salinity.agg(["count", "mean", "std", "min", "max"])
    shallow = by_depth.head(12)
    rows = [(f"{int(z)}", f"{r['count']:,.0f}", f"{r['mean']:.3f}", f"{r['std']:.3f}",
             f"{r['min']:.2f}", f"{r['max']:.2f}") for z, r in shallow.iterrows()]

    era = d.assign(era=pd.cut(d.year, [-1, *ERA_BREAKS, 9999],
                              labels=[f"≤{ERA_BREAKS[0]}",
                                      f"{ERA_BREAKS[0] + 1}–{ERA_BREAKS[1]}",
                                      f">{ERA_BREAKS[1]}"]))
    era_rows = [(str(k), f"{g.salinity.count():,}", f"{g.salinity.mean():.3f}",
                 f"{g.salinity.median():.3f}") for k, g in era.groupby("era", observed=True)]

    body = f"""
**{d.cast.nunique():,} casts** at **{d.station.nunique()} stations**, {int(d.year.min())}–
{int(d.year.max())}, **{len(d):,} depth-binned salinity samples** after screening to a physically
possible band (30–45). Depth reaches **{d.depth_bin.max():.0f} m**.

## ⚠ The correction this artefact carries

Salinity was recorded as a **satellite limitation** — true, and beside the point. It was never
asked whether the project already held it in situ. It did. A capability can be absent from the
remote-sensing record and sitting in a filing cabinet, and only an inventory of what is *held*
finds that; no amount of further satellite work would have.

## Why depth, and why this is permanently in-water

**Brine is denser than seawater and sinks.** The discharge signature that matters is at depth, and
**no satellite will ever retrieve it.** The surface thermal plume is real and partial; a monitoring
design that stops at the surface is measuring the half that is easy rather than the half that
carries the impact.

## Salinity by depth bin — the top {len(shallow)} bins

{table(rows, ("depth (m)", "n", "mean", "sd", "min", "max"))}

## Era check

The fluorometer in this same record carries **two undisclosed recalibration breaks**, so every
NMP-derived series is reported across the same era boundaries rather than pooled — not because a
salinity break is known, but so a reader can see the check ran.

{table(era_rows, ("era", "n", "mean", "median"))}

## What it does not do

**Not real time** — the newest cast is {int(d.year.max())}. An operational discharge programme
needs an in-water sensor; that is a procurement, not an analysis.

**Not a trend.** Station occupancy is uneven across years and these are opportunistic cruise casts,
so a change in the mean between eras is a change in where and when the ship went at least as much
as a change in the water.
"""
    return body, by_depth


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not SRC.exists():
        print(f"missing {SRC} — the NMP parse has not run on this machine")
        return 2
    body, by_depth = build()
    art = Artefact(
        slug="salinity", file="salinity_note.md",
        title="Salinity, depth-resolved — held all along, and in-water only",
        command=COMMAND, scope="Eilat / northern gulf stations, lat 29.4–29.6",
        tier=Role.ORIGINATE,
        fitness="FIT for a depth-resolved pre-discharge baseline and for stratification context; "
                "NOT FIT for real-time monitoring or for any trend claim",
        audience="the desalination project company and its independent monitors; ASEZA")
    if "--write" in argv:
        dest = write(art, body)
        csv = dest.parent / "salinity_series.csv"
        by_depth.round(4).to_csv(csv)
        print(f"wrote {dest}\nwrote {csv}")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())

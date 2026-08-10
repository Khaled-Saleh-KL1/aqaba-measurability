"""C-12 — tide stage at every satellite overpass, as a covariate somebody can open.

    python -m aqaba_chl.deliverables.tides --write

⚠⚠ **MODELLED AT EVERY OVERPASS, NEVER MEASURED.** EOT20 has **no wet cell at the Reserve**: with
extrapolation off it returns a masked value at every single timestep. Every height here was reached
by extrapolating to the nearest wet cell **11.1 km away**, and the note says so on the artefact
because the CSV will be opened without it.

⚠ **NOT the sea-level trend, which FAILED Gate 1 on coverage** — 3 gauges, 0 Jordanian, longest 10
years with a 38-year hole. Two verdicts, two reasons; a reader who meets them together will merge
them, so they are separated in the note by name.

WHAT LICENSES THE 11.1 KM REACH — MEASURED, NOT ASSUMED
--------------------------------------------------------
The tide here co-oscillates with the Red Sea and is near-uniform across the gulf head: **M2
amplitude spreads 0.78 cm** and **M2 phase has a circular sd of 0.47° = 1.0 min**. ⚠ That holds for
M2/S2/N2/K1/K2 and **not** for the minor constituents, which spread 30–150 min of phase. The reach
is defensible for the semidiurnal signal a composite comparison needs and for nothing finer.
"""

from __future__ import annotations

import shutil
import sys

import pandas as pd

from .. import config
from ..sources.record import Role
from . import Artefact, table, write

SRC = config.PROCESSED / "overpass_tide.csv"
COMMAND = "python -m aqaba_chl.deliverables.tides --write"


def build() -> str:
    d = pd.read_csv(SRC, parse_dates=["time_utc"])
    per_sensor = [
        (s, f"{len(g):,}", f"{g.tide_m.min():+.3f}", f"{g.tide_m.max():+.3f}",
         f"{g.tide_m.mean():+.3f}", f"{g.tide_m.std():.3f}")
        for s, g in d.groupby("sensor")
    ]
    extrap = 100 * float(d.extrapolated.mean()) if "extrapolated" in d else 100.0
    reach = float(d.sample_offset_km.max()) if "sample_offset_km" in d else 11.1

    return f"""
**{len(d):,} satellite acquisitions carry a modelled tide height**, spanning
{d.time_utc.min():%Y-%m-%d} → {d.time_utc.max():%Y-%m-%d}, range
**{d.tide_m.min():+.2f} to {d.tide_m.max():+.2f} m**.

## What this is for

A **covariate**. It tells the coastal and benthic work whether two composites are comparable
across tide state — a shoreline measured at +0.5 m and one measured at −0.5 m are not the same
shoreline, and at this range the difference is comparable to the change being looked for.

## ⚠ What it is not

**It is not a measurement.** {extrap:.0f}% of these values are extrapolated, and the model is
evaluated **{reach:.1f} km** from the Reserve because EOT20 has no wet cell there. With
extrapolation off it returns a masked value at every timestep — there is no unextrapolated
version of this table.

**It is not the sea-level trend.** That verdict is a separate FAIL on coverage: 3 gauges, 0 of them
Jordanian, the longest 10 years with a 38-year hole. Nothing in this file speaks to sea level.

## Per sensor

{table(per_sensor, ("sensor", "acquisitions", "min (m)", "max (m)", "mean (m)", "sd (m)"))}

## Why reaching 11.1 km is defensible, and where it stops being so

The tide at the head of this gulf co-oscillates with the Red Sea and is spatially near-uniform:
**M2 amplitude spreads 0.78 cm** across the gulf head and **M2 phase has a circular sd of
0.47° = 1.0 min**. Extrapolating a signal that flat over 11 km moves it by far less than the
sampling interval of anything it is used to stratify.

⚠ **That argument covers M2, S2, N2, K1 and K2 only.** The minor constituents (2N2, J1, M4, S1)
spread **30–150 minutes** of phase at 0.2–4 cm amplitude, so this table must not be used for any
question that turns on their timing.
"""


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not SRC.exists():
        print(f"missing {SRC} — run `python -m aqaba_chl.sources.tides --write` first")
        return 2

    art = Artefact(
        slug="tides", file="tide_covariate_note.md",
        title="Tide stage at satellite overpass — a covariate, modelled",
        command=COMMAND, scope="GULF", tier=Role.INGEST,
        fitness="FIT for stratifying composites by tide state; NOT FIT for any claim about "
                "measured water level, and NOT the sea-level trend",
        audience="the coastal and benthic workstreams; anyone comparing two composites")
    body = build()
    if "--write" in argv:
        dest = write(art, body)
        out_csv = dest.parent / "overpass_tide.csv"
        shutil.copyfile(SRC, out_csv)          # a copy, never a move: other code reads the source
        print(f"wrote {dest}\nwrote {out_csv}")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())

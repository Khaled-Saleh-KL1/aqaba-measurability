"""C-13 — the air–sea flux climatology, and the fitness caveat that is not a flag caveat.

    python -m aqaba_chl.deliverables.flux --write

⚠⚠ **ERA5 FLAGS CLEAN AND EVERY CELL OVER THIS WATER IS PART LAND.** At 0.25° a cell is ~28 km
across a gulf that is 5–25 km wide, so no cell here is sea. The QARTOD table for this stream is
spotless and that is a statement about *values*; it says nothing about whether the numbers describe
this water. Well-behaved and wrong for fine coastal work — **state both, on the artefact**.

⚠ **THE VALUES ARE HOURLY ACCUMULATIONS IN J/m², NOT INSTANTANEOUS W/m².** They differ by a factor
of 3,600. This module divides once, here, and says so — a flux quoted in the wrong one of those two
units is off by three and a half orders of magnitude and still looks like a plausible number.

**Sign convention:** ERA5 surface fluxes are positive **downward** (into the surface). A negative
latent heat flux is the sea losing heat by evaporation, which over this basin is the dominant term
and the reason the annual cycle looks the way it does.
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from ..sources.record import Role
from . import Artefact, table, write

COMMAND = "python -m aqaba_chl.deliverables.flux --write"

#: ERA5 short names and what each is. ⚠ `ssr`/`str` are NET radiation, not incoming — a common
#: misread that turns a heat budget into a radiation budget.
VARS = {
    "ssr":  ("net shortwave", "surface net solar radiation"),
    "str":  ("net longwave", "surface net thermal radiation"),
    "slhf": ("latent heat", "surface latent heat flux — evaporation"),
    "sshf": ("sensible heat", "surface sensible heat flux"),
}
SECONDS_PER_HOUR = 3600.0


def build() -> tuple[str, pd.DataFrame]:
    from ..ingest import era5

    ds = era5.load()
    time_name = "valid_time" if "valid_time" in ds.coords else "time"
    box = ds.mean(dim=[d for d in ds.sizes if d not in (time_name,)])

    idx = pd.to_datetime(np.asarray(ds[time_name].values))
    # ⚠⚠ Build from ARRAYS against the datetime index, never from pd.Series carrying their own
    # default RangeIndex. `DataFrame({...}, index=idx)` REINDEXES BY LABEL, so integer-labelled
    # Series against a DatetimeIndex match nothing and every column silently becomes NaN — which
    # then summed to a perfectly balanced 0.0 W/m² heat budget. Caught 2026-08-10 only because a
    # zero annual mean over a warming basin is impossible; nothing in the table looked wrong.
    frame = {label: np.asarray(box[short].values, float) / SECONDS_PER_HOUR
             for short, (label, _) in VARS.items() if short in box}
    df = pd.DataFrame(frame, index=idx)
    if {"u10", "v10"} <= set(box.data_vars):
        df["wind speed"] = np.hypot(np.asarray(box.u10.values, float),
                                    np.asarray(box.v10.values, float))
    components = [c for c in df if c in
                  {"net shortwave", "net longwave", "latent heat", "sensible heat"}]
    # ⚠ `min_count=1` or an all-missing hour sums to 0.0 and reads as a closed budget. The union
    # time axis from open_mfdataset guarantees such hours exist: the four flux variables are each
    # finite over only ~35-41% of it.
    df["net heat flux"] = df[components].sum(axis=1, min_count=len(components))

    monthly = df.groupby(df.index.month).mean()
    monthly.index.name = "month"
    rows = [(f"{m:02d}", *[f"{monthly.loc[m, c]:+.1f}" if c != "wind speed"
                           else f"{monthly.loc[m, c]:.2f}" for c in monthly.columns])
            for m in monthly.index]
    cols = tuple(monthly.columns)

    net = df["net heat flux"]
    gain = monthly["net heat flux"].idxmax()
    loss = monthly["net heat flux"].idxmin()
    body = f"""
Monthly climatology of the surface energy budget over the Aqaba box, from
**{df.index.min():%Y-%m-%d} to {df.index.max():%Y-%m-%d}** ({len(df):,} hourly steps).

⚠⚠ **Read the fitness verdict before any number below.** ERA5's QARTOD table for this stream is
**CLEAN** and every one of its cells over this water is **part land** — 0.25° is ~28 km across a
gulf 5–25 km wide. These values describe the basin's atmosphere, not the Reserve's sea surface,
and no flag count will ever say so. That is a fitness statement, and it is a different object from
a flag statement.

## Monthly climatology — W/m², positive downward

{table(rows, ("month", *cols))}

⚠ **Units.** ERA5 publishes these as hourly **accumulations in J/m²**; every figure above has been
divided by {SECONDS_PER_HOUR:,.0f} s to give **W/m²**. The two differ by three and a half orders of
magnitude and both look plausible on a page.

## What the budget says

Net heat flux is most positive in **month {gain:02d}** ({monthly.loc[gain, 'net heat flux']:+.1f}
W/m², the sea gaining) and most negative in **month {loss:02d}**
({monthly.loc[loss, 'net heat flux']:+.1f} W/m², losing). Annual mean
**{net.mean():+.1f} W/m²**.

⚠ A non-zero annual mean over a basin that is not warming without limit is a reminder that this is
a **grid-cell budget over mostly land**, not a closed heat budget for the water.

## What it feeds, and what it must not

**Feeds:** thermal interpretation at basin scale, discharge-dispersion context, the flood
catalogue's forcing.

**Must not feed:** anything describing the Reserve, the 350 m coastal band, or a difference between
two points inside this gulf. For those the cell is the wrong object, not merely a coarse one.
"""
    return body, monthly


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    try:
        body, monthly = build()
    except FileNotFoundError as exc:
        print(f"ERA5 not on this machine ({exc}) — run `python -m aqaba_chl.ingest.era5` first")
        return 2

    art = Artefact(
        slug="flux", file="flux_note.md",
        title="Air–sea flux climatology — basin scale, and clean is not fit",
        command=COMMAND, scope="GULF", tier=Role.INGEST,
        fitness="FIT for basin-scale forcing and thermal interpretation; NOT FIT for the Reserve "
                "or any fine coastal structure — every cell over this water is part land",
        audience="the thermal, discharge-context and flood workstreams")
    if "--write" in argv:
        dest = write(art, body)
        csv = dest.parent / "flux_climatology.csv"
        monthly.round(3).to_csv(csv)
        print(f"wrote {dest}\nwrote {csv}")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())

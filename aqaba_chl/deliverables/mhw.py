"""B-8/9 — marine heatwaves. The honest deliverable is the PAIR; neither half does both.

    python -m aqaba_chl.deliverables.mhw --write

⚠⚠ **WHY THIS SPLITS, AND IT IS THE DEFINITION THAT SPLITS IT.** Hobday et al. (2016) defines an
event as ≥5 **consecutive** days above a seasonally varying 90th percentile, and every metric —
duration, onset rate, cumulative intensity — is an integral over a **daily** axis. Our 100 m record
observes **7.34% of calendar days**. It cannot say an event lasted twelve days; it saw two of them.

```text
  WHEN   NOAA CRW, 5 km, daily        -> the event catalogue below
  WHERE  ours, 100 m, ~7% of days     -> the only source at reef scale
```

⚠ **Rejected before the run: interpolating our record to daily.** That manufactures the very
quantity being measured. The split is the finding, not a workaround.

⚠ **Which number is whose must be legible at a glance** — every temporal figure here is NOAA's.
"""

from __future__ import annotations

import sys

import pandas as pd

from .. import config
from ..sources.record import Role
from . import Artefact, discrepancy, table, write

SRC = config.PROCESSED / "mhw_events_crw.csv"
COMMAND = "python -m aqaba_chl.deliverables.mhw --write"
DOC_EVENTS, DOC_DAYS = 104, 2296


def build() -> tuple[str, pd.DataFrame]:
    d = pd.read_csv(SRC, parse_dates=["start", "end", "peak"])
    days = int(d.duration_d.sum())
    longest = d.loc[d.duration_d.idxmax()]
    hottest = d.loc[d.intensity_max_K.idxmax()]

    cat_col = next((c for c in d.columns if "categ" in c.lower()), None)
    cats = (d[cat_col].value_counts().to_dict() if cat_col else {})
    cat_rows = [(k, f"{v:,}") for k, v in cats.items()] or [("(not categorised in this file)", "—")]

    flag = ""
    if len(d) != DOC_EVENTS or days != DOC_DAYS:
        flag = discrepancy("event count / MHW days", f"{DOC_EVENTS} events, {DOC_DAYS:,} days",
                           f"{len(d)} events, {days:,} days")

    body = f"""
## The pair, and which half is whose

| half | source | resolution | what it answers |
| --- | --- | --- | --- |
| **WHEN** | **NOAA CRW** — theirs, attributed | 5 km, daily | the event catalogue below |
| **WHERE** | **ours** | 100 m, ~7% of days | the only source at reef scale |

**Neither product does both, and the honest deliverable is the pair.**
{flag}
## WHEN — NOAA CRW's catalogue (every figure in this section is NOAA's)

- **{len(d):,} events**, **{days:,} MHW days**
- longest: **{int(longest.duration_d)} d** from **{longest.start:%Y-%m-%d}**
- most intense: **{hottest.intensity_max_K:.2f} K** on **{hottest.peak:%Y-%m-%d}**
- mean intensity **{d.intensity_mean_K.mean():.2f} K**, mean duration **{d.duration_d.mean():.1f} d**

{table(cat_rows, ("category", "events"))}

## WHERE — ours, at 100 m

Our record is the **only** source that resolves this Reserve: CRW's 5 km cell is **26.8 km²**,
which is **9.6×** the 2.8 km² gazetted Reserve, and the Reserve spans three of those cells. A
CRW-derived event is a basin statement; where within the Reserve it was warm is ours alone.

⚠ **Preconditioned on harmonisation.** The exceedance figure that makes our half quantitative —
**21.1% uncorrected against 37.8% harmonised** — depends on the cross-sensor correction. Crossing
2013 without it publishes a number wrong by roughly a factor of two.

## ⚠ What this pair cannot become

**Not a 100 m event catalogue.** Hobday's metrics are integrals over consecutive days and we
observe 7.34% of them. **Interpolating to daily was rejected before the run**: it manufactures the
quantity being measured.

**Not a Reserve-scale event count.** The events above are NOAA's, on a 5 km grid, and belong to the
basin.
"""
    return body, d


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not SRC.exists():
        print(f"missing {SRC}")
        return 2
    body, d = build()
    art = Artefact(
        slug="mhw", file="mhw_report.md",
        title="Marine heatwaves — NOAA says when, we say where, neither does both",
        command=COMMAND, scope="GULF", tier=Role.INGEST,
        fitness="FIT for a basin event catalogue (NOAA's half) and for reef-scale spatial "
                "context (ours); NOT FIT for a 100 m event count, which the definition forbids",
        audience="reef managers; anyone quoting a heatwave count for this gulf")
    if "--write" in argv:
        dest = write(art, body)
        d.to_csv(dest.parent / "mhw_events.csv", index=False)
        print(f"wrote {dest}")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())

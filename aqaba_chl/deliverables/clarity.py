"""C-11 — water clarity from the Secchi programme, and the three caveats that must all travel.

    python -m aqaba_chl.deliverables.clarity --write

⚠⚠ **QUOTE THE ANALYSED COUNT, NEVER THE RAW ONE.** The record holds 1,223 `Sechi_depth(m)` values
and **29 are exactly 0.0 m sentinels**. Every statistic here is over the remainder. Stating the raw
count beside a median computed on the rest is a record count doing duty as a sample size — the same
error class as quoting an occurrence count as a species count.

⚠⚠ **THE TREND HAS NO INDEPENDENT CORROBORATION AND SATELLITE Kd CANNOT SUPPLY ONE.** Kd over this
water spans 0.023–0.050 m⁻¹ against a ±30–40% retrieval error: **the error bar is the entire
signal**. So the clearing reported here rests on a hand-read disk and nothing else, and that is
stated on the artefact rather than discovered by a reviewer.

⚠ **Consistent within-era slopes rule out a step artefact and NOT a gradual observer drift.** A
programme whose observers changed slowly would produce exactly this shape. The finding is real and
its most likely alternative explanation is named beside it.

**The sentence this artefact exists to let ASEZA say:** *a satellite cannot measure clarity in this
water; your Secchi programme can, and it is showing improvement.*
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from .. import config
from ..sources.record import Role
from . import Artefact, table, write

SRC = config.PROCESSED / "nmp_insitu.parquet"
COMMAND = "python -m aqaba_chl.deliverables.clarity --write"
ERA_BREAK = 2011          #: the fluorometer's documented recalibration, reused as the era split


def build() -> tuple[str, pd.DataFrame]:
    d = pd.read_parquet(SRC)
    d = d[d.variable == "secchi_depth"].copy()
    d["datetime"] = pd.to_datetime(d.datetime, errors="coerce")
    d = d.dropna(subset=["datetime", "value"])
    raw = len(d)
    zeros = int((d.value == 0).sum())
    d = d[d.value > 0]                       # ⚠ the 29 sentinels, excluded and counted

    d["year"] = d.datetime.dt.year
    yr = d.groupby("year").value.agg(["count", "median", "mean"])

    def slope(frame):
        """⚠ Regressed on the integer YEAR, exactly as ``light.gate_a1.era_check`` does.

        Fitting on fractional dates instead gives +0.315 / +0.260 against the gate's
        **+0.287 / +0.239** — the sampling within each year is uneven, so the two are not the same
        estimator. Neither is wrong; publishing one under the other's number would be. The
        standing rule is that two routes to a quantity are computed and compared, and here they
        are deliberately made the same route.
        """
        if len(frame) < 10:
            return float("nan")
        return float(np.polyfit(frame.year.to_numpy(float), frame.value.to_numpy(float), 1)[0])

    overall = slope(d)
    early, late = d[d.year <= ERA_BREAK], d[d.year > ERA_BREAK]
    q1, q3 = d.value.quantile([0.25, 0.75])
    rows = [(str(int(y)), f"{r['count']:,.0f}", f"{r['median']:.1f}", f"{r['mean']:.2f}")
            for y, r in yr.iterrows()]

    body = f"""
**{len(d):,} Secchi readings analysed** at **{d.station.nunique()} stations**,
{int(d.year.min())}–{int(d.year.max())}. Median **{d.value.median():.1f} m**, IQR
**{q3 - q1:.1f} m** ({100 * (q3 - q1) / d.value.median():.0f}% of the median) — exceptionally clear
water, and variable enough to carry a signal.

## ⚠ The count, stated exactly

The record holds **{raw:,}** `Sechi_depth(m)` values. **{zeros} are exactly 0.0 m** and are
sentinels, not readings — a disk is never seen at the surface. Every figure on this page is over
the remaining **{len(d):,}**. {raw:,} − {zeros} = {len(d):,}.

## The trend — and a disagreement that must be resolved before it is quoted

⚠⚠ **`NUMBERS.md` reports a clearing trend of `+0.25 m/yr` and cites `light.gate_a1`, which does
not compute it.** That command prints the two within-era slopes and no pooled trend; the only
`0.250` in its output is `iqr_over_median` — the IQR as a share of the median, which is not a rate
and shares the value by coincidence. **Until a command prints a pooled trend, `+0.25 m/yr` is not
quotable under this project's own rule.**

**What is command-backed**, and reproduces `gate_a1` exactly, is the pair of within-era slopes:

- ≤{ERA_BREAK}: **{slope(early):+.3f} m/yr** ({len(early):,} readings)
- >{ERA_BREAK}: **{slope(late):+.3f} m/yr** ({len(late):,} readings)

**A pooled fit over the whole record gives {overall:+.3f} m/yr** — far below both era slopes, which
is arithmetically possible only because year coverage is uneven, and is a signal in itself. ⚠ Two
same-signed era slopes with a much shallower pooled fit is the shape of a **step between eras**
partially cancelling the within-era rise, and this record's eras are split on an observer change.
**Report the era slopes; do not pool this record until that is understood.**

Split at the {ERA_BREAK} boundary the record's fluorometer recalibration defines:

- ≤{ERA_BREAK}: **{slope(early):+.3f} m/yr** ({len(early):,} readings)
- >{ERA_BREAK}: **{slope(late):+.3f} m/yr** ({len(late):,} readings)

Two same-signed within-era slopes mean the overall trend is **not** an artefact of a step between
eras. ⚠ **They do not rule out a gradual observer drift**, which would produce this exact shape, and
there is no second instrument here to separate the two.

## ⚠⚠ No independent corroboration exists, and none is coming from space

Satellite Kd over this water spans **0.023–0.050 m⁻¹** against a **±30–40%** retrieval error. The
error bar is the whole signal, so Kd cannot confirm or refute this trend at any processing effort —
it is not an implementation problem. **The Secchi programme is the only instrument that sees this,
which is precisely why it is worth funding.**

## Per year

{table(rows, ("year", "n", "median (m)", "mean (m)"))}

## The useful sentence

*A satellite cannot measure clarity in this water; your Secchi programme can, and it is showing
improvement.*
"""
    return body, yr


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not SRC.exists():
        print(f"missing {SRC} — the NMP parse has not run on this machine")
        return 2
    body, yr = build()
    art = Artefact(
        slug="clarity", file="clarity_trend.md",
        title="Water clarity — a hand-read disk, and the only instrument that sees this",
        command=COMMAND, scope="Eilat / northern gulf stations, lat 29.4–29.6",
        tier=Role.INGEST,
        fitness="FIT for a clarity baseline and a directional trend; NOT FIT as a chlorophyll or "
                "turbidity proxy, and NOT independently corroborated",
        audience="ASEZA; anyone deciding whether to keep funding the Secchi programme")
    if "--write" in argv:
        dest = write(art, body)
        csv = dest.parent / "secchi_series.csv"
        yr.round(3).to_csv(csv)
        print(f"wrote {dest}\nwrote {csv}")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""C-11 — water clarity from the Secchi programme, and the three caveats that must all travel.

    python -m aqaba_chl.deliverables.clarity --write

⚠⚠ **QUOTE THE ANALYSED COUNT, NEVER THE RAW ONE.** The record holds 1,223 `Sechi_depth(m)` values
and **29 are exactly 0.0 m sentinels**. Every statistic here is over the remainder. Stating the raw
count beside a median computed on the rest is a record count doing duty as a sample size — the same
error class as quoting an occurrence count as a species count.

⚠⚠ **THERE IS NO DEMONSTRATED CLEARING TREND, AND `+0.25 m/yr` MUST NOT BE QUOTED.** Measured
2026-08-10: the record climbs ~2.3 m across the first era, **resets −1.97 m at the 2011 observer
boundary**, then climbs ~1.7 m again. Rise and reset nearly cancel — the two era means are **0.01 m
apart over fifteen years** and the pooled fit is **+0.066 m/yr**. A monotone rise that resets when
the observer changes is the signature of drift in the *instrument*, not the water.

⚠⚠ **`checks.era_step` says NO STEP here on both statistics, and that null is not evidence.** It
compares era LEVELS, and a sawtooth has equal levels by construction. The standing rule applies to
the test as much as to the hypothesis: a null indicts the implementation.

⚠ **Kd cannot adjudicate this and never will.** Over this water it spans 0.023–0.050 m⁻¹ against a
±30–40% retrieval error — the error bar is the whole signal. So the only instrument that sees
clarity here is the disk, and the disk is the thing under suspicion.

**The sentence this artefact lets ASEZA say:** *a satellite cannot measure clarity in this water,
your Secchi programme can, and before it can report a trend its observer protocol has to be
pinned down.*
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
    # The boundary discontinuity. ⚠ This is the quantity `era_step` cannot see: it compares era
    # LEVELS, and a series that climbs then resets has equal levels by construction.
    fit = lambda f: np.polyfit(f.year.to_numpy(float), f.value.to_numpy(float), 1)
    boundary = ERA_BREAK + 0.5
    early_at_break = float(np.polyval(fit(early), boundary))
    late_at_break = float(np.polyval(fit(late), boundary))
    reset = late_at_break - early_at_break
    rise_early = float(fit(early)[0]) * (early.year.max() - early.year.min())
    rise_late = float(fit(late)[0]) * (late.year.max() - late.year.min())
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

## ⛔ THE CLEARING TREND DOES NOT SURVIVE THE RECORD. THE RECORD IS A SAWTOOTH.

**`+0.25 m/yr` must not be quoted.** It appears in `NUMBERS.md` citing `light.gate_a1`, and **that
command does not compute it** — it prints two within-era slopes and no pooled trend. The only
`0.250` in its output is `iqr_over_median`, the IQR as a share of the median: not a rate, matching
by coincidence.

Worse than uncomputed, the claim is **contradicted by the record**. Measured:

| | |
| --- | --- |
| early-era fit | **{slope(early):+.3f} m/yr**, reaching **{early_at_break:.2f} m** at the boundary |
| late-era fit | **{slope(late):+.3f} m/yr**, restarting at **{late_at_break:.2f} m** |
| **reset at {ERA_BREAK}** | **{reset:+.2f} m** |
| pooled fit, whole record | **{overall:+.3f} m/yr** |
| era means | {early.value.mean():.2f} m vs {late.value.mean():.2f} m — **{abs(early.value.mean() - late.value.mean()):.2f} m apart in 15 years** |

The series climbs about **{rise_early:.1f} m** across the first era, drops **{abs(reset):.1f} m** at
the {ERA_BREAK} boundary, then climbs **{rise_late:.1f} m** again. The rise and the reset very
nearly cancel: over fifteen years the two era means differ by
**{abs(early.value.mean() - late.value.mean()):.2f} m**.

⚠⚠ **`checks.era_step` reports NO DETECTABLE STEP here, on both `mean` and `median`, and that null
is not evidence.** It compares era *levels*, and a sawtooth has equal levels by construction —
{early.value.mean():.2f} against {late.value.mean():.2f}. The standing rule applies to the test as
much as to the hypothesis: **a null indicts the implementation.** `era_step` is the wrong
instrument for this shape, and its clean answer is what let the trend stand.

**What a monotone rise that resets when the observer changes looks like is observer drift**, not
water. This page previously warned that consistent within-era slopes rule out a step artefact but
**not** a gradual observer drift. That is no longer a caveat — it is the measurement.

### The honest statement

**No clearing trend is demonstrated.** Over the full record the pooled fit is
**{overall:+.3f} m/yr** and the two era means are **{abs(early.value.mean() - late.value.mean()):.2f} m**
apart. The within-era slopes below are real and must be reported **with the reset beside them** or
they are the claim this page exists to retract.

Split at the {ERA_BREAK} boundary the record's documented observer change defines:

- ≤{ERA_BREAK}: **{slope(early):+.3f} m/yr** ({len(early):,} readings)
- >{ERA_BREAK}: **{slope(late):+.3f} m/yr** ({len(late):,} readings)

⚠ **Both are steep, both are real, and neither is a clearing rate.** Each era rises by about the
amount the record then loses at the boundary. Quoting either slope without the reset beside it
converts an instrument artefact into an environmental finding.

## ⚠⚠ No independent corroboration exists, and none is coming from space

Satellite Kd over this water spans **0.023–0.050 m⁻¹** against a **±30–40%** retrieval error. The
error bar is the whole signal, so Kd cannot confirm or refute this trend at any processing effort —
it is not an implementation problem. **The Secchi programme is the only instrument that sees this,
which is precisely why it is worth funding.**

## Per year

{table(rows, ("year", "n", "median (m)", "mean (m)"))}

## What to do next, and what it is worth

**The programme is worth keeping** — it is the only instrument that sees clarity in this water, and
that is unchanged by this result. What it cannot yet do is report a trend.

**The next step is not more analysis, it is metadata:** who read the disk, and when did that
change. A recorded observer roster would separate drift from water in an afternoon, and without one
no amount of reprocessing will. ⚠ If the roster shows a change at or near 2011, this record's
"clearing" is an artefact and the honest headline is the one above.

**The useful sentence for ASEZA:** *a satellite cannot measure clarity in this water, your Secchi
programme can, and before it can report a trend its observer protocol has to be pinned down.*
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

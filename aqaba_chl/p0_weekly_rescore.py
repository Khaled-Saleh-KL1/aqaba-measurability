"""P0 — re-score the weekly SST -> chlorophyll claim with a shrunk estimator.

    python -m aqaba_chl.p0_weekly_rescore

**Why this exists.** ``-11.4% out-of-sample weekly skill`` is the most-quoted number in this
project and the opening line of every version of the pitch. It has exactly the shape of the
artefact found at Aqaba on 2026-08-06: an estimator that copies a predictor forward unshrunk
scores ``2r - 1`` against climatology, which is negative for **any** ``r < 0.5``, whether or not
information exists. A negative skill therefore does not distinguish "no signal" from "wrong
estimator" — and this project has already recorded one kill on that confusion.

WHAT THE SEARCH FOUND BEFORE ANY RE-SCORING
--------------------------------------------
⚠ **The number has no source.** ``-11.4`` appears in four markdown files and in **no Python file,
no JSON output, and no commit in the history of any script**. By this project's own standing rule
— *a number is only real if the file names the command that prints it* — it was never eligible to
be quoted.

⚠ **Its attribution is also wrong.** ``docs/briefs/aqaba-forecast-system-brief.md`` §3 records it as
"OOS skill -11.4% across 23 basins". The 23-basin artefact is ``cross_region.json``, and that file
contains **no skill field of any kind** — only correlations (``pooled_r``, ``between_r``,
``within_r``). The 23-basin run never computed a skill score. ``reports/aqaba_analysis.md`` and
``findings-log`` §2.1 both attribute the figure to **Aqaba alone** (13 springs, 361 days), which
is the more likely provenance.

So this module does not "re-run" anything. It computes, from scratch and with the command
recorded, what the quantity should have been under both estimators.

THE TWO ESTIMATORS
------------------
Both are fitted leave-one-year-out and scored against a day-of-year climatology::

    unshrunk   yhat = x_anom * (sd_y / sd_x)      slope forced to 1 in standardised units
    shrunk     yhat = beta * x_anom               beta fitted on the OTHER years

The unshrunk form is what "use SST to predict chlorophyll" means if you do not shrink. It is not a
straw man: it is the natural implementation, and it is what an information-discarding estimator
looks like.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

log = logging.getLogger(__name__)

#: Weekly resampling — the claim under test is explicitly the *weekly* one.
FREQ = "W"

#: Harmonics in the day-of-year climatology removed from both series before scoring. Matches
#: nowcast.N_HARMONICS so the baseline is the same shape as everywhere else in the project.
N_HARMONICS = 2

DEFAULT_DAILY = Path("data/Ocean_Hackathon/data/processed/daily_analysis.parquet")
DEFAULT_BASINS = Path("data/Ocean_Hackathon/data/processed/cross_region.json")


def _harm(doy: np.ndarray, n: int = N_HARMONICS) -> np.ndarray:
    cols = [np.ones(len(doy))]
    for k in range(1, n + 1):
        cols += [np.sin(2 * np.pi * k * doy / 365.25), np.cos(2 * np.pi * k * doy / 365.25)]
    return np.column_stack(cols)


def deseasonalise(s: pd.Series) -> pd.Series:
    """Residual from a day-of-year harmonic climatology, fitted on all years.

    ⚠ In-sample here **on purpose**: the climatology is the *baseline*, and both estimators are
    scored against the same one. What must be out-of-sample is the SST->chl relationship, and it
    is — see :func:`score_both`.
    """
    ok = s.dropna()
    X = _harm(ok.index.dayofyear.values)
    beta, *_ = np.linalg.lstsq(X, ok.values, rcond=None)
    return pd.Series(ok.values - X @ beta, index=ok.index)


def score_both(x: pd.Series, y: pd.Series) -> dict:
    """Leave-one-year-out skill of predicting ``y`` from ``x``, under both estimators.

    ``x`` and ``y`` are anomalies on a common index. Returns the skill of each against a
    climatology baseline of zero anomaly — which is exactly "quote the seasonal average".
    """
    d = pd.concat({"x": x, "y": y}, axis=1).dropna()
    years = sorted({t.year for t in d.index})
    if len(d) < 30 or len(years) < 4:
        return {"n": len(d), "n_years": len(years), "error": "too little data"}

    pred_shrunk, pred_unshrunk, actual = [], [], []
    for yr in years:
        tr = d[[t.year != yr for t in d.index]]
        te = d[[t.year == yr for t in d.index]]
        if len(tr) < 20 or te.empty:
            continue
        # shrunk: least-squares slope through the origin, fitted on the other years
        denom = float((tr["x"] ** 2).sum())
        beta = float((tr["x"] * tr["y"]).sum() / denom) if denom > 0 else 0.0
        # unshrunk: slope forced to 1 in standardised units — "copy the anomaly across"
        sx, sy = tr["x"].std(), tr["y"].std()
        scale = float(sy / sx) if sx > 0 else 0.0
        pred_shrunk.append(beta * te["x"].values)
        pred_unshrunk.append(scale * te["x"].values)
        actual.append(te["y"].values)

    if not actual:
        return {"n": len(d), "error": "no scorable year"}
    ps, pu, a = (np.concatenate(v) for v in (pred_shrunk, pred_unshrunk, actual))
    sse_clim = float((a ** 2).sum())          # the climatology predicts zero anomaly
    r, p = stats.pearsonr(d["x"], d["y"])
    return {
        "n": len(a), "n_years": len(years),
        "r": float(r), "r_p": float(p),
        "skill_unshrunk": float(1 - ((a - pu) ** 2).sum() / sse_clim),
        "skill_shrunk": float(1 - ((a - ps) ** 2).sum() / sse_clim),
        "identity_2r_minus_1": float(2 * r - 1),
        "identity_r_squared": float(r ** 2),
    }


def aqaba(daily_path: Path = DEFAULT_DAILY) -> dict:
    """The empirical re-score, on the record the original claim was almost certainly made from."""
    d = pd.read_parquet(daily_path)
    chl_col = "chl_sat_mean"
    sst_col = next((c for c in ("crw_sst_mean", "sst_mean", "sst_sat_mean") if c in d), None)
    if sst_col is None or chl_col not in d:
        raise KeyError(f"need {chl_col} and an SST column; have {list(d.columns)[:20]}")

    pair = d[[chl_col, sst_col]].dropna()
    weekly = pair.resample(FREQ).mean().dropna()
    y = deseasonalise(np.log(weekly[chl_col]))
    x = deseasonalise(weekly[sst_col])
    out = score_both(x, y)
    out.update(sst_column=sst_col, freq=FREQ,
               span=f"{weekly.index.min().date()}..{weekly.index.max().date()}")
    return out


def basins_analytic(path: Path = DEFAULT_BASINS) -> pd.DataFrame:
    """What each basin's weekly skill must be under each estimator, from its recorded ``within_r``.

    ⚠ **Analytic, not empirical, and labelled as such.** ``2r - 1`` and ``r^2`` are the population
    skills of the two estimators at correlation ``r``; the recorded ``within_r`` values are
    in-sample, so a real out-of-sample run would score slightly below both. That does not affect
    the conclusion, because the *sign* of the gap between the two columns does not depend on it.
    """
    rows = json.loads(Path(path).read_text())
    out = []
    for b in rows:
        dec = b.get("decomp_all") or {}
        r = dec.get("within_r")
        if r is None:
            continue
        out.append({"basin": b["region"], "within_r": r, "n_days": dec.get("n_days"),
                    "skill_unshrunk_2r_1": 2 * r - 1, "skill_shrunk_r2": r ** 2})
    return pd.DataFrame(out).set_index("basin").sort_values("within_r")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--daily", default=str(DEFAULT_DAILY))
    p.add_argument("--basins", default=str(DEFAULT_BASINS))
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    pd.set_option("display.width", 150, "display.float_format", lambda v: f"{v:.3f}")

    print("=" * 78)
    print("P0 — weekly SST -> chlorophyll, re-scored with a shrunk estimator")
    print("=" * 78)

    print("\n--- Aqaba, empirical, leave-one-year-out ---")
    try:
        res = aqaba(Path(args.daily))
        for k, v in res.items():
            print(f"    {k:24s} {v}")
    except Exception as exc:  # noqa: BLE001 — report, do not hide
        print(f"    unavailable: {type(exc).__name__}: {exc}")
        res = {}

    print("\n--- all basins, analytic from recorded within-year r ---")
    try:
        tab = basins_analytic(Path(args.basins))
        print(tab.to_string())
        print(f"\n    basins where the UNSHRUNK estimator scores below zero: "
              f"{int((tab.skill_unshrunk_2r_1 < 0).sum())}/{len(tab)}")
        print(f"    basins where the SHRUNK estimator scores below zero:   "
              f"{int((tab.skill_shrunk_r2 < 0).sum())}/{len(tab)}")
    except Exception as exc:  # noqa: BLE001
        print(f"    unavailable: {type(exc).__name__}: {exc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

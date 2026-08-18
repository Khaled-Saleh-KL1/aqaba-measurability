"""What exactly is "the skill score", and was its shrinkage coefficient ever fitted in-sample?

    python -m aqaba_chl.skill_estimand                    # every table below, full store
    python -m aqaba_chl.skill_estimand --zarr <store>     # any other store

⚠ **The store grows; the published numbers do not.** Every figure this module contributed to
``NUMBERS.md`` §1 was computed on 2026-08-08 against a store spanning 2002-01-01 → 2025-12-31,
8,766 days, 2,713 observed, 24 years. Commit ``a324393`` ran the gridded store forward to the
record's edge, so the default store now spans 2002-01-01 → 2026-08-10, 8,988 days, 2,740
observed, 25 years, and the same command prints +0.266 at lead 1 and +0.083 at lead 7 instead of
the published +0.270 and +0.085. The conclusion is unchanged — positive at every lead, no
interval touching zero — and the drift is set out with both columns in ``NUMBERS.md`` §1 under
"THE STORE HAS MOVED UNDER THESE FIGURES". Read that box before comparing what this prints
against what is published. The prose below quotes the 24-year run.

Two questions from an external review on 2026-08-08, both of which had to be answered from the
code rather than from the write-up, plus four items left open the day before. This module exists
because none of the numbers involved had a command beside them: the year-blocked bootstrap CIs in
``RESULTS.md`` §2.3 were produced by an uncommitted ad-hoc run and were **not** reproducible from
anything in the repository. They now are, and this is the file that prints them.

⚠ It computes nothing new about the ocean. Every forecast it scores comes from
:func:`aqaba_chl.verification.backfill`, unchanged. What is new is the *accounting*.

Q1 — WHICH ESTIMAND
-------------------
Two defensible definitions of "skill over 24 years", and they are not the same number because
skill is a nonlinear ratio::

    A   mean over years of  (1 - SSE_y / SSE_clim_y)     every year weighted equally
    B   1 - (Σ_y SSE_y) / (Σ_y SSE_clim_y)               variance-weighted; loud years dominate

**This project reports B.** :func:`verification._skill` sums ``sq_error`` and ``sq_error_clim``
over whatever group it is handed, and :func:`verification.score_by_lead` groups by lead alone, so
all 24 years enter one ratio. Neither definition is wrong; the estimand simply has to be stated,
and until now it was not. Both are printed side by side at every lead below.

⚠ **B exceeds A at every lead where the gap is material** (+0.020 to +0.030 at leads 0-3, under
0.005 from lead 4 out). B > A means the high-variance years — the ones with a large climatological
error to beat — are the years where the forecast does relatively better. That is a real property
of the basin and not an artefact, but it does mean **the headline is not the typical year's
skill**. The typical year is A.

Q1b — DOES THE BOOTSTRAP RESAMPLE THE SAME QUANTITY
---------------------------------------------------
Yes, and this was checked rather than assumed. The published CI at lead 1, [+0.175, +0.352],
reproduces here as **[+0.177, +0.350]** from resampling *years* and recomputing the pooled ratio
inside each draw. Resampling the 24 precomputed annual scores instead gives **[+0.186, +0.311]** —
27% narrower, and the wrong interval for a pooled headline. Both are printed at every lead so
the match can be checked rather than trusted; the residual difference against the published pair
is Monte-Carlo noise at the ±0.002 scale quantified under ``SEED`` below.

So the bootstrap already matched the estimand and **no interval needed republishing for this
reason**. What did need republishing is the four leads that never had an interval at all.

Q2 — HOW THE SHRINKAGE COEFFICIENT WAS FITTED
----------------------------------------------
**Per held-out year, on the other 23 — protocol (ii), genuinely out-of-sample.** It is not, and
never was, fitted once on all 24 years. The call is inside the ``for yr in years`` loop of
:func:`verification.backfill` and both of its arguments exclude the scored year::

    _fit_by_gap(train_anom,                          # truth anomalies, other 23 years
                prim_anom[prim_anom.index.year != yr],   # source anomalies, other 23 years
                range(1, max_gap + 1))

So there is **no leakage magnitude to report for this shrinkage** — the in-sample variant was
never run and is not what any published lead number rests on. That is the opposite of the
persistence cap (§2.1), where nested selection gave +0.084 against +0.123 tuned on all years and
the 0.039 between them is a measured selection bias. The two must not be confused: the cap is a
*discrete choice over a registered set* and could leak; β is a *slope refitted per fold* and does
not. This is a **third** shrinkage, distinct from both the cap and the OLCI β, and its protocol
was verified here rather than inherited from either.

⚠ **β is indexed by GAP, not by lead.** There is no per-lead coefficient in the codebase. At lead
``L`` the reading in hand is between ``L`` and ``PERSISTENCE_MAX_AGE_D`` days old and the slope
for its actual age is applied, so a lead consumes a *mixture* of gap-fits. Both cuts are reported:
by gap (the parameter that exists) and by lead (the mixture that lead applies).

Across the 24 folds the fits are stable — at gap 1 d, β spans 0.623-0.636; at 7 d, 0.257-0.307.
Directly comparable to the OLCI β's 0.266-0.324 across 9 folds (§2.4), and tighter, on 23
training years per fold instead of 8.

STILL-OPEN ITEMS FROM 2026-08-07, ALL CLOSED HERE
--------------------------------------------------
* **Intervals at leads 2, 4 and 6** — published only for 1, 3, 5, 7. Now every lead.
* **The paired shrunk-minus-raw difference**, with its own year-blocked CI rather than the
  difference of two separately-blocked numbers. The unshrunk run is row-for-row paired with the
  shrunk one (same days, same source, same gap — asserted, not assumed), so the difference is
  taken within year before anything is resampled.
* **A sign test per lead**, both on "is this year's skill positive" and on "did shrinking beat
  copying this year".
* **Whether the lead-1 pool excludes days the satellite also saw.** It does, by construction and
  by audit: zero of 2,687 persistence rows draw on a source dated on or after the target day, the
  minimum gap is 1 day, and lead 0 comes out *bit-identical* to lead 1 — which is the cleanest
  possible proof, since lead 0 is the case where the target day's own reading would be available
  if the leave-today-out guard were not holding.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys

import numpy as np
import pandas as pd
from scipy import stats

from . import config
from .nowcast import MIN_PIXELS, basin_series
from .verification import LEADS, backfill

log = logging.getLogger(__name__)

FULL_STORE = config.PROCESSED / "goa_gridded_full.zarr"

#: Bootstrap draws. Matches ``light.kd_trend`` and the OLCI blocking in §2.4 so intervals in this
#: project are all built the same way.
N_BOOT = 5000

#: Registered so every rerun prints the same interval. Changing it moves the last digit of every
#: CI below and nothing else; if it ever moves more than that, the interval was never stable.
#:
#: ⚠ Each lead draws from its own stream, ``SEED + lead`` for the skill intervals and
#: ``SEED + 1000 + lead`` for the paired deltas, rather than sharing one advancing generator. With
#: a shared stream every interval depends on how many leads were printed before it, so adding a
#: lead to the table silently moves the others.
#:
#: Leads 0 and 1 are the **same 2,713 rows** (see :func:`lead1_audit`) drawn on two different
#: streams, so the gap between their intervals is pure Monte-Carlo error and needs no separate
#: convergence check: at N_BOOT = 5000 it is 0.0005 on the lower bound and 0.0019 on the upper.
#: Every interval below is good to about ±0.002, which is why they are quoted to three decimals.
SEED = 20260808


# ---------------------------------------------------------------------------------------
# The two estimands
# ---------------------------------------------------------------------------------------
def annual_sums(vlog: pd.DataFrame, lead: int) -> pd.DataFrame:
    """Per-year squared-error sums at one lead — the substrate both estimands are built from.

    Keeping the *sums* rather than the annual scores is what makes the pooled bootstrap possible:
    B has to re-divide inside every draw, and a precomputed ratio cannot be re-divided.
    """
    d = vlog[vlog["lead_days"] == lead]
    g = d.groupby(d["target_date"].dt.year)[["sq_error", "sq_error_clim"]].sum()
    g["n"] = d.groupby(d["target_date"].dt.year).size()
    g["skill_year"] = 1 - g["sq_error"] / g["sq_error_clim"]
    return g


def estimand_a(g: pd.DataFrame) -> float:
    """Mean of the annual skill scores. Every year weighted equally — the typical year."""
    return float(g["skill_year"].mean())


def estimand_b(g: pd.DataFrame) -> float:
    """One skill score from pooled MSEs. Variance-weighted — what this project reports."""
    return float(1 - g["sq_error"].sum() / g["sq_error_clim"].sum())


def year_block_bootstrap(g: pd.DataFrame, rng: np.random.Generator) -> dict:
    """Resample whole years with replacement; recompute BOTH estimands inside every draw.

    ⚠ The B column re-divides the resampled sums. Resampling the precomputed annual scores and
    averaging them is a bootstrap of **A**, and using it for a pooled headline understates the
    interval — here by about 3 points of width at lead 1. That is the specific error the review
    asked about, and the published intervals do not make it.
    """
    idx = rng.integers(0, len(g), size=(N_BOOT, len(g)))
    se, sc = g["sq_error"].values[idx].sum(1), g["sq_error_clim"].values[idx].sum(1)
    b = 1 - se / sc
    a = g["skill_year"].values[idx].mean(1)
    return {
        "b_lo": float(np.percentile(b, 2.5)), "b_hi": float(np.percentile(b, 97.5)),
        "b_p_gt0": float((b > 0).mean()),
        "a_lo": float(np.percentile(a, 2.5)), "a_hi": float(np.percentile(a, 97.5)),
        "a_p_gt0": float((a > 0).mean()),
    }


def sign_test(positive: int, n: int) -> float:
    """Two-sided exact binomial against a coin. The blocking test §11 rule 2 asks for."""
    return float(stats.binomtest(positive, n, 0.5).pvalue)


# ---------------------------------------------------------------------------------------
# Paired shrunk vs unshrunk
# ---------------------------------------------------------------------------------------
def pair(shrunk: pd.DataFrame, raw: pd.DataFrame) -> pd.DataFrame:
    """Join the two replays on (target_date, lead) and verify they really are paired.

    ⚠ Raises if the two runs ever chose a different source or a different gap for the same row.
    Differencing two runs that scored different days would be a comparison of pools, not of
    estimators, and it would be invisible in the output.
    """
    k = ["target_date", "lead_days"]
    m = shrunk[k + ["basis", "days_since_last_obs", "sq_error", "sq_error_clim"]].merge(
        raw[k + ["basis", "days_since_last_obs", "sq_error"]], on=k, suffixes=("", "_raw"))
    if len(m) != len(shrunk):
        raise ValueError(f"pairing lost rows: {len(shrunk)} shrunk -> {len(m)} matched")
    same_basis = (m["basis"] == m["basis_raw"]).all()
    same_gap = (m["days_since_last_obs"].fillna(-1)
                == m["days_since_last_obs_raw"].fillna(-1)).all()
    if not (same_basis and same_gap):
        raise ValueError("shrunk and unshrunk runs disagree on source or gap — not paired")
    m["year"] = m["target_date"].dt.year
    return m


def paired_delta(m: pd.DataFrame, lead: int, rng: np.random.Generator) -> dict:
    """Shrunk minus unshrunk at one lead, differenced WITHIN year before resampling.

    The delta is a difference of two pooled ratios sharing one denominator, so it is bootstrapped
    as a single quantity: one year-resample, both numerators recomputed on it. Subtracting two
    independently-blocked CIs would invent a covariance that is not there — the two estimators saw
    the identical days.
    """
    d = m[m["lead_days"] == lead]
    g = d.groupby("year")[["sq_error", "sq_error_raw", "sq_error_clim"]].sum()
    obs = ((1 - g["sq_error"].sum() / g["sq_error_clim"].sum())
           - (1 - g["sq_error_raw"].sum() / g["sq_error_clim"].sum()))
    idx = rng.integers(0, len(g), size=(N_BOOT, len(g)))
    sc = g["sq_error_clim"].values[idx].sum(1)
    dl = (g["sq_error_raw"].values[idx].sum(1) - g["sq_error"].values[idx].sum(1)) / sc
    wins = int(((1 - g["sq_error"] / g["sq_error_clim"])
                > (1 - g["sq_error_raw"] / g["sq_error_clim"])).sum())
    return {
        "shrunk": float(1 - g["sq_error"].sum() / g["sq_error_clim"].sum()),
        "raw": float(1 - g["sq_error_raw"].sum() / g["sq_error_clim"].sum()),
        "delta": float(obs),
        "lo": float(np.percentile(dl, 2.5)), "hi": float(np.percentile(dl, 97.5)),
        "p_gt0": float((dl > 0).mean()),
        "years_shrunk_wins": wins, "n_years": len(g), "sign_p": sign_test(wins, len(g)),
    }


# ---------------------------------------------------------------------------------------
# The shrinkage coefficient, per fold
# ---------------------------------------------------------------------------------------
def beta_by_gap(trace: pd.DataFrame) -> pd.DataFrame:
    """Spread of β across the 24 leave-one-year-out folds, at each gap.

    This is the table the review asked for by name — the analogue of "0.266-0.324 across 9 folds"
    reported for the OLCI β in §2.4.
    """
    t = trace[trace["source"] == "persistence"]
    g = t.groupby("gap")["beta"]
    return pd.DataFrame({
        "folds": g.size(), "beta_min": g.min(), "beta_max": g.max(),
        "beta_mean": g.mean(), "beta_sd": g.std(ddof=1),
        "spread": g.max() - g.min(),
        "min_pairs": t.groupby("gap")["n_pairs"].min(),
    })


def beta_by_lead(vlog: pd.DataFrame, trace: pd.DataFrame, leads=LEADS) -> pd.DataFrame:
    """The β a lead actually applies, per fold — the gap-fits weighted by how often each is used.

    ⚠ A lead has no coefficient of its own. This is the row-weighted mean of the gap-fits that the
    forecasts at that lead drew on, computed within each held-out year, so ``beta_min``/``beta_max``
    are a genuine across-fold spread and not a spread across gaps.
    """
    d = vlog[vlog["basis"] == "persistence"].copy()
    d["held_out_year"] = d["target_date"].dt.year
    d["gap"] = d["days_since_last_obs"].astype(int)
    j = d.merge(trace[trace["source"] == "persistence"],
                on=["held_out_year", "gap"], how="left", validate="many_to_one")
    if j["beta"].isna().any():
        raise ValueError("a scored persistence row has no fitted slope behind it")
    rows = []
    for lead in leads:
        s = j[j["lead_days"] == lead]
        per_fold = s.groupby("held_out_year")["beta"].mean()
        rows.append({
            "lead": lead, "n_rows": len(s), "folds": len(per_fold),
            "beta_min": per_fold.min(), "beta_max": per_fold.max(),
            "beta_mean": float(s["beta"].mean()), "spread": per_fold.max() - per_fold.min(),
            "gap_median": float(s["gap"].median()), "gap_max": int(s["gap"].max()),
        })
    return pd.DataFrame(rows).set_index("lead")


# ---------------------------------------------------------------------------------------
# The lead-1 pool audit
# ---------------------------------------------------------------------------------------
def lead1_audit(vlog: pd.DataFrame) -> dict:
    """Does any lead-1 forecast rest on a reading of the day it is being graded against?

    Every scored target date **is** a MODIS observation day — that is what makes it scorable — so
    the question is not whether the satellite saw the target date but whether the forecast was
    allowed to use it. Four independent checks, all of which must hold.
    """
    d1 = vlog[vlog["lead_days"] == 1].copy()
    snap = d1["predictors_snapshot"].map(json.loads)
    d1["last_obs"] = pd.to_datetime([s["last_obs_date"] for s in snap])
    pers = d1[d1["basis"] == "persistence"]
    l0 = vlog[vlog["lead_days"] == 0].set_index("target_date")["sq_error"].sort_index()
    l1 = vlog[vlog["lead_days"] == 1].set_index("target_date")["sq_error"].sort_index()
    return {
        "lead1_rows": len(d1),
        "persistence_rows": len(pers),
        "climatology_rows": int((d1["basis"] == "climatology").sum()),
        "source_on_target_day": int((pers["last_obs"] >= pers["target_date"]).sum()),
        "source_after_issue_date": int(
            (pers["last_obs"] > pers["target_date"] - pd.Timedelta(days=1)).sum()),
        "min_gap_d": float(pers["days_since_last_obs"].min()),
        "max_gap_d": float(pers["days_since_last_obs"].max()),
        "lead0_identical_to_lead1": bool(np.allclose(l0.values, l1.values)),
    }


# ---------------------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------------------
def _report(vs: pd.DataFrame, vr: pd.DataFrame, trace: pd.DataFrame, leads) -> None:
    pd.set_option("display.width", 130, "display.float_format", lambda v: f"{v:.4f}")

    print("=" * 100)
    print("SKILL ESTIMAND AND SHRINKAGE PROTOCOL — regenerated")
    print("=" * 100)
    print(f"scored days {vs['target_date'].nunique()}  years "
          f"{vs['target_date'].dt.year.nunique()}  leads {list(leads)}  "
          f"boot {N_BOOT} seed {SEED}")

    print("\n--- Q1 · the two estimands, side by side at every lead ---")
    print("    A = mean of annual skills (every year equal) | B = pooled MSE ratio (REPORTED)")
    rows = []
    for lead in leads:
        g = annual_sums(vs, lead)
        pos = int((g["skill_year"] > 0).sum())
        rows.append({"lead": lead, "n": int(g["n"].sum()), "years": len(g),
                     "B_pooled": estimand_b(g), "A_mean_year": estimand_a(g),
                     "B_minus_A": estimand_b(g) - estimand_a(g),
                     "year_min": g["skill_year"].min(), "year_max": g["skill_year"].max(),
                     "years_gt0": f"{pos}/{len(g)}", "sign_p": sign_test(pos, len(g))})
    print(pd.DataFrame(rows).set_index("lead").to_string())

    print("\n--- Q1b · year-block bootstrap, BOTH estimands, every lead ---")
    print("    B: resample years, recompute the pooled ratio inside each draw  <- matches the")
    print("       published intervals, and is the correct one for a pooled headline")
    print("    A: resample the precomputed annual scores, one per year in the store  <- narrower;")
    print("       NOT the headline's CI")
    rows = []
    for lead in leads:
        b = year_block_bootstrap(annual_sums(vs, lead), np.random.default_rng(SEED + lead))
        rows.append({"lead": lead,
                     "B_CI": f"[{b['b_lo']:+.4f}, {b['b_hi']:+.4f}]", "B_P_gt0": b["b_p_gt0"],
                     "A_CI": f"[{b['a_lo']:+.4f}, {b['a_hi']:+.4f}]", "A_P_gt0": b["a_p_gt0"],
                     "B_width": b["b_hi"] - b["b_lo"], "A_width": b["a_hi"] - b["a_lo"]})
    print(pd.DataFrame(rows).set_index("lead").to_string())

    print("\n--- paired SHRUNK minus UNSHRUNK, differenced within year, then year-blocked ---")
    m = pair(vs, vr)
    rows = []
    for lead in leads:
        r = paired_delta(m, lead, np.random.default_rng(SEED + 1000 + lead))
        rows.append({"lead": lead, "shrunk": r["shrunk"], "raw_copied": r["raw"],
                     "delta": r["delta"], "delta_CI": f"[{r['lo']:+.4f}, {r['hi']:+.4f}]",
                     "P_gt0": r["p_gt0"],
                     "years_won": f"{r['years_shrunk_wins']}/{r['n_years']}",
                     "sign_p": r["sign_p"]})
    print(pd.DataFrame(rows).set_index("lead").to_string())

    print("\n--- Q2 · shrinkage β per HELD-OUT-YEAR fold, by gap (protocol ii, out-of-sample) ---")
    print("    compare: OLCI β spans 0.266-0.324 across 9 folds (RESULTS.md §2.4)")
    print(beta_by_gap(trace).to_string())

    print("\n--- Q2 · the β mixture each LEAD applies, spread across the leave-one-year-out "
          "folds ---")
    print(beta_by_lead(vs, trace, leads).to_string())

    print("\n--- lead-1 pool: no forecast may rest on the day it is graded against ---")
    for k, v in lead1_audit(vs).items():
        print(f"    {k:28s} {v}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--zarr", default=str(FULL_STORE),
                   help="gridded store to score (default: the full backfilled store at "
                        "data/processed/goa_gridded_full.zarr, whatever span it now holds; "
                        "NUMBERS.md §1 was computed on its 24-year state)")
    p.add_argument("--min-pixels", type=int, default=MIN_PIXELS)
    args = p.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S")

    y = basin_series(args.zarr, min_pixels=args.min_pixels)
    log.info("series %s .. %s (%d days, %d observed)",
             y.index[0].date(), y.index[-1].date(), len(y), int(y.notna().sum()))

    trace: list[dict] = []
    vs = backfill(y, beta_trace=trace)
    vr = backfill(y, shrink=False)
    _report(vs, vr, pd.DataFrame(trace), LEADS)
    return 0


if __name__ == "__main__":
    sys.exit(main())

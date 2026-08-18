"""The verification log — every forecast this project makes, and what actually happened.

Task A3 of ``docs/briefs/aqaba-forecast-system-brief.md``. This is deliberately the first thing built
after the data contract, because it is the only artefact that compounds: after one season it is
a labelled dataset of *forecast conditions → forecast error*, which is what tells you **when**
the system is trustworthy rather than how accurate it is on average.

It is also the scoring substrate. Every number this project publishes about short-range skill is
computed by grouping this table — nothing is quoted from a docstring or a previous run. Regenerate
with::

    python -m aqaba_chl.verification            # writes data/processed/verification_log.parquet
    python -m aqaba_chl.verification --report   # + the skill/calibration tables for RESULTS.md

THE ONE RULE
------------
**Every forecast is scored against day-of-year climatology, never against zero and never as raw
R².** A model that reproduces the seasonal cycle perfectly has built a calendar, not a forecast::

    skill = 1 - MSE_model / MSE_climatology

This project has had findings destroyed by unchecked baselines. The most recent: a nowcast
reported R² = 0.684 that turned out to be the *climatology's own* R², with the model adding
+0.062 over it. Both columns are therefore carried side by side in every table below and
``sq_error_clim`` is stored on every row so no aggregation can lose the baseline.

HOW A ROW IS MADE HONEST
------------------------
Three separate leakage guards, all of which have to hold at once:

1. **Leave-one-year-out climatology.** The year being scored contributes neither to the harmonic
   fit nor to the anomaly distribution its intervals are read from. Fitting on all years and
   reporting percentiles against the same data inflates every number in the output, and is the
   standard way this kind of product lies.
2. **Leave-today-out.** On a day the satellite *did* see the basin, the forecast is made as if it
   had not: the observation is withheld from the issue-time state and then used as the truth.
   Without this there is nothing to score, because the only days with a known answer are the days
   we saw — scoring an observation against itself is circular.
3. **Only the past.** Issue-time state is drawn from ``y[y.index <= issue_date]``. Observations
   from the target year *before* the issue date are legitimately available in real time and are
   used; the target day itself never is.

WHAT ``basis`` MEANS, AND WHY IT IS THE MOST IMPORTANT COLUMN
-------------------------------------------------------------
``observation``  the satellite saw the basin — a measurement, not a forecast
``persistence``  it saw it recently enough that the anomaly has not decorrelated
``climatology``  nobody has looked recently; this is the seasonal average and it says so

Brief rule 7: when a prediction rests on climatology because nothing was observed, the output
says so. That is this column, and it is written before the answer is known.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import config
from .nowcast import (
    MIN_PIXELS,
    PERSISTENCE_MAX_AGE_D,
    basin_series,
    fit_climatology,
    predict_climatology,
)

log = logging.getLogger(__name__)

LOG_STORE = config.PROCESSED / "verification_log.parquet"

#: Leads to log. 0 is the nowcast-on-an-observed-day case; 1-3 is the firm range; 4-7 is the
#: probabilistic tail the brief refuses to promise until it is scored. Beyond 7 the anomaly
#: autocorrelation is indistinguishable from zero and every forecast is the climatology by
#: construction, so logging it would pad the table with rows that cannot inform anything.
LEADS = (0, 1, 2, 3, 4, 5, 6, 7)

#: A year needs this many observed days before its climatology is worth fitting. Matches
#: ``nowcast.leave_one_year_out``.
MIN_TRAIN_OBS = 50

#: Nominal interval widths. Empirical coverage of each is checked in :func:`calibration` — a
#: nominal 80% that contains 60% of actuals is a broken product, not a conservative one.
INTERVALS = ((0.80, "80"), (0.95, "95"))

COLUMNS = [
    "issue_date", "target_date", "lead_days",
    "predicted_value", "predicted_lo_80", "predicted_hi_80",
    "predicted_lo_95", "predicted_hi_95",
    "basis", "days_since_last_obs", "climatology_value", "predictors_snapshot",
    "actual_value", "actual_obs_date", "error",
    "in_80_interval", "in_95_interval", "sq_error", "sq_error_clim",
]


# ---------------------------------------------------------------------------------------
# Issue-time state
# ---------------------------------------------------------------------------------------
def _fit_by_gap(
    target_anom: pd.Series, source_anom: pd.Series, gaps: range, min_n: int = 20,
    *, shrink: bool = True,
) -> dict[int, tuple[float, np.ndarray]]:
    """Per gap: how much of a ``g``-day-old anomaly to believe, and how wrong it still is.

    Returns ``{gap: (beta, residuals)}`` where ``beta`` is the least-squares slope of the truth
    anomaly on the source anomaly ``g`` days earlier, and ``residuals`` is what is left after
    applying it. Both are measured on training years only.

    ⚠ ``beta`` is indexed by **gap, not by lead** — the age of the reading that is actually in
    hand, which at lead ``L`` is anything from ``L`` to ``PERSISTENCE_MAX_AGE_D``. There is no
    per-lead coefficient anywhere in this module. :mod:`aqaba_chl.skill_estimand` reports both the
    gap-indexed fits and the per-lead mixture of them that a lead actually applies.

    ``shrink=False`` forces every slope to 1.0 — *copy the old anomaly forward unchanged*, which
    is what this module did before 2026-08-06 and what :mod:`aqaba_chl.skill_estimand` scores the
    shrunk estimator against. It is not a tuning knob; nothing in the pipeline sets it.

    ⚠⚠ **``beta`` is the whole reason the medium-range horizons are usable, and omitting it is
    the single most expensive mistake made in this module's history.** Copying an old anomaly
    forward unchanged — ordinary persistence — is only a good estimator when the correlation is
    high. For a source with correlation ``r`` against the truth::

        copy it unchanged   skill = 2r - 1     negative whenever r < 0.5
        shrink it by r      skill = r^2        non-negative for every r

    At a 7-day gap in this basin r is about +0.30, so unshrunk persistence scores **-0.41** while
    shrunk persistence scores **+0.10** on the same days. An earlier version of this project
    measured the first number, concluded the 4-7 day horizon carried no information, and killed
    it. The information was there; the estimator was throwing it away. See ``RESULTS.md`` §2.3.

    The same argument, in the same direction, applies to OLCI — see
    :func:`aqaba_chl.olci.correct_to_modis`. Whenever a predictor here is noisy, shrink it by the
    slope you measured; never rescale it to look like the target.

    ⚠ ``gap = 0`` is meaningful only for a **second sensor**. For the primary source it is the
    truth regressed on itself, giving beta 1 and zero residual — a forecast with no error and no
    meaning. Callers pass ``range(1, ...)`` for the primary and ``range(0, ...)`` for a secondary.
    """
    out: dict[int, tuple[float, np.ndarray]] = {}
    for g in gaps:
        shifted = source_anom.reindex(target_anom.index - pd.Timedelta(days=g))
        ok = np.isfinite(shifted.values)
        if ok.sum() < min_n:
            continue
        src, tgt = shifted.values[ok], target_anom.values[ok]
        var = float(np.var(src))
        # Through the origin: an anomaly is already centred, so an intercept would only fit the
        # training years' mean departure and carry it into a year that never had it.
        beta = float((src * tgt).sum() / (src * src).sum()) if var > 0 else 0.0
        beta = min(max(beta, 0.0), 1.0)  # a negative or >1 slope is noise, not an anti-forecast
        if not shrink:
            beta = 1.0
        out[g] = (beta, tgt - beta * src)
    return out


def _quantiles(sample: np.ndarray, level: float) -> tuple[float, float]:
    tail = (1 - level) / 2 * 100
    return float(np.percentile(sample, tail)), float(np.percentile(sample, 100 - tail))


def _issue_state(obs: pd.Series, issue_date: pd.Timestamp) -> tuple[pd.Timestamp | None, float]:
    """Date and value of the most recent observation at or before ``issue_date``.

    ``obs`` must already be restricted to observed days. Returns ``(None, nan)`` before the
    record starts.
    """
    prior = obs.index[obs.index <= issue_date]
    if not len(prior):
        return None, float("nan")
    last = prior[-1]
    return last, float(obs.loc[last])


# ---------------------------------------------------------------------------------------
# Backfill
# ---------------------------------------------------------------------------------------
def backfill(
    y: pd.Series,
    *,
    leads: tuple[int, ...] = LEADS,
    min_train_obs: int = MIN_TRAIN_OBS,
    persistence_max_age_d: int = PERSISTENCE_MAX_AGE_D,
    truth: pd.Series | None = None,
    secondary: pd.Series | None = None,
    secondary_basis: str = "olci",
    shrink: bool = True,
    beta_trace: list[dict] | None = None,
) -> pd.DataFrame:
    """Replay the whole historical record and log every forecast that could have been made.

    One row per (target_date, lead) where the target day has an observation to score against —
    a forecast with no possible answer is not a verification record, it is a prediction, and it
    belongs in the log only once it is made operationally.

    ``y`` is the daily basin-mean series with gaps left as NaN (see :func:`nowcast.basin_series`;
    it never interpolates, for exactly this reason — a filled day is indistinguishable from an
    observed one downstream).

    The scored year is held out of the climatology, the anomaly distribution and the increment
    spread. Everything else comes from data that existed at ``issue_date``.

    ``truth`` separates *what the system is graded against* from *what it could see*. It defaults
    to ``y``, so single-sensor scoring is unchanged.

    ``secondary`` adds a second observation source — in practice bias-corrected OLCI from
    :mod:`aqaba_chl.olci`, already expressed in mg m-3 on the truth sensor's scale. It is never
    truth and never contributes to the climatology; it only ever supplies issue-time state, and
    only on days where its **measured** residual spread beats the primary's.

    ⚠ The climatology, the anomaly distribution and the interval widths are always fitted on
    ``truth``. A climatology built from a sensor that damps the seasonal cycle by a third would
    move the yardstick that every claim in this project is measured against.

    ``shrink=False`` runs the same replay with every gap's slope forced to 1.0 — the unshrunk
    "copy it forward" estimator this module used before 2026-08-06. Row-for-row paired with the
    default run (same days, same chosen source, same gap), so the two are differenced honestly;
    see :mod:`aqaba_chl.skill_estimand`.

    ``beta_trace``, if given, is appended one dict per (held-out year, source, gap) with the slope
    that fold fitted and the number of matched pairs behind it. That is the only way to see the
    per-fold spread of the shrinkage coefficient, because the log stores the *applied* forecast
    and not the coefficient that produced it.
    """
    truth = y if truth is None else truth
    obs_all = y.dropna()          # what the system can SEE
    truth_all = truth.dropna()    # what it is GRADED against
    years = sorted(truth_all.index.year.unique())
    max_gap = max(leads) + persistence_max_age_d
    rows: list[dict] = []

    for yr in years:
        train = truth_all[truth_all.index.year != yr]
        test = truth_all[truth_all.index.year == yr]
        if len(train) < min_train_obs or test.empty:
            log.info("year %d skipped: %d training observations", yr, len(train))
            continue

        beta = fit_climatology(train)
        train_anom = pd.Series(
            np.log(train.values) - predict_climatology(beta, train.index), index=train.index
        )
        clim_band = {name: _quantiles(train_anom.values, lvl) for lvl, name in INTERVALS}

        # Every candidate source is expressed as anomalies against the SAME climatology — the
        # truth sensor's. That is what "corrected onto the MODIS scale" means operationally, and
        # it is why a second sensor can never move the yardstick.
        sources: dict[str, tuple[pd.Series, dict[int, tuple[float, np.ndarray]]]] = {}
        prim_anom = pd.Series(
            np.log(obs_all.values) - predict_climatology(beta, obs_all.index), index=obs_all.index)
        sources["persistence"] = (
            prim_anom, _fit_by_gap(train_anom, prim_anom[prim_anom.index.year != yr],
                                   range(1, max_gap + 1), shrink=shrink))
        if secondary is not None:
            sec = secondary.dropna()
            sec_anom = pd.Series(
                np.log(sec.values) - predict_climatology(beta, sec.index), index=sec.index)
            sources[secondary_basis] = (
                # The explicit 0 is the point — contrast the primary's range(1, ...) above.
                # A second sensor may read the target day; the truth sensor may not.
                sec_anom, _fit_by_gap(train_anom, sec_anom[sec_anom.index.year != yr],
                                      range(0, max_gap + 1), shrink=shrink))  # noqa: PIE808

        if beta_trace is not None:
            for name, (_, fits) in sources.items():
                for g, (b_g, resid) in sorted(fits.items()):
                    beta_trace.append({"held_out_year": int(yr), "source": name, "gap": g,
                                       "beta": float(b_g), "n_pairs": len(resid),
                                       "n_train_obs": len(train)})

        for target_date, actual in test.items():
            clim_log = float(predict_climatology(beta, pd.DatetimeIndex([target_date]))[0])
            actual_log = float(np.log(actual))

            for lead in leads:
                issue_date = target_date - pd.Timedelta(days=lead)

                # Pick the source with the smallest MEASURED residual spread at its own gap —
                # not the freshest reading, and not a sensor ranked by reputation. The training
                # years decide, so a noisy second sensor is used only where it actually wins.
                #
                # ⚠ Leave-today-out is asymmetric here, and deliberately: the truth sensor's own
                # value on the target day is invisible (using it would be circular), but a
                # *different* instrument's reading of the same day is a legitimate observation
                # and is exactly the case a coverage sensor exists to serve.
                best = None
                for name, (anom_src, fits) in sources.items():
                    cutoff = issue_date if name == "persistence" else min(issue_date, target_date)
                    usable = anom_src.index[
                        (anom_src.index <= cutoff)
                        & ((anom_src.index < target_date) | (name != "persistence"))]
                    if not len(usable):
                        continue
                    src_date = usable[-1]
                    g = (target_date - src_date).days
                    if g > persistence_max_age_d or g not in fits:
                        continue
                    b_g, resid = fits[g]
                    var = float(np.var(resid))
                    if best is None or var < best[0]:
                        best = (var, name, src_date, g, resid, b_g * float(anom_src.loc[src_date]))

                if best is None:
                    centre, basis, band = clim_log, "climatology", clim_band
                    last_date, last_val, gap = None, None, None
                else:
                    _, basis, last_date, gap, spread, shrunk_anom = best
                    # ⚠ No mean-residual correction here, deliberately. Adding one cost 0.004 of
                    # skill: the true mean increment is ~0, so estimating it per year only adds
                    # estimation noise. A source with a genuine systematic offset is corrected
                    # where it is created (:func:`olci.correct_to_modis`), not patched here, and
                    # any residual offset stays visible in the interval rather than being
                    # silently absorbed.
                    centre = clim_log + shrunk_anom
                    band = {n: _quantiles(spread, lvl) for lvl, n in INTERVALS}
                    last_val = float(np.exp(shrunk_anom + float(predict_climatology(
                        beta, pd.DatetimeIndex([last_date]))[0])))

                # ⚠ Reported in log space throughout. Chlorophyll is log-normal here; an
                # interval built in mg m-3 would be symmetric about the mean and wrong on both
                # tails. Convert for display only, never for scoring.
                err = actual_log - centre
                rows.append({
                    "issue_date": issue_date,
                    "target_date": target_date,
                    "lead_days": lead,
                    "predicted_value": centre,
                    "predicted_lo_80": centre + band["80"][0],
                    "predicted_hi_80": centre + band["80"][1],
                    "predicted_lo_95": centre + band["95"][0],
                    "predicted_hi_95": centre + band["95"][1],
                    "basis": basis,
                    "days_since_last_obs": gap,
                    "climatology_value": clim_log,
                    "predictors_snapshot": json.dumps({
                        "last_obs_date": None if last_date is None else str(last_date.date()),
                        "last_obs_chl": None if last_date is None else round(last_val, 5),
                        "obs_age_d": gap,
                        "n_train_obs": len(train),
                        "held_out_year": int(yr),
                    }),
                    "actual_value": actual_log,
                    "actual_obs_date": target_date,
                    "error": err,
                    "in_80_interval": bool(
                        centre + band["80"][0] <= actual_log <= centre + band["80"][1]),
                    "in_95_interval": bool(
                        centre + band["95"][0] <= actual_log <= centre + band["95"][1]),
                    "sq_error": err ** 2,
                    "sq_error_clim": (actual_log - clim_log) ** 2,
                })

    out = pd.DataFrame(rows, columns=COLUMNS)
    return out.sort_values(["target_date", "lead_days"]).reset_index(drop=True)


# ---------------------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------------------
def _skill(g: pd.DataFrame) -> pd.Series:
    """Skill of a group of forecasts against the climatology they were scored beside.

    ``r2_forecast`` and ``r2_climatology`` are carried alongside deliberately: the difference
    between them is the whole product, and an R² quoted without its baseline is the specific
    mistake that cost this project a headline.
    """
    sse, sse_clim = g["sq_error"].sum(), g["sq_error_clim"].sum()
    var = ((g["actual_value"] - g["actual_value"].mean()) ** 2).sum()
    return pd.Series({
        "n": len(g),
        "rmse_log": float(np.sqrt(g["sq_error"].mean())),
        "r2_forecast": float(1 - sse / var) if var > 0 else np.nan,
        "r2_climatology": float(1 - sse_clim / var) if var > 0 else np.nan,
        "skill_vs_clim": float(1 - sse / sse_clim) if sse_clim > 0 else np.nan,
    })


def score_by_basis(vlog: pd.DataFrame, lead: int | None = None) -> pd.DataFrame:
    """Skill split by what the forecast was actually resting on."""
    d = vlog if lead is None else vlog[vlog["lead_days"] == lead]
    by = d.groupby("basis", group_keys=False).apply(_skill, include_groups=False)
    return pd.concat([by, pd.DataFrame({"ALL": _skill(d)}).T])


def score_by_lead(vlog: pd.DataFrame) -> pd.DataFrame:
    """Skill as a function of how far ahead the forecast was made.

    This is the table that decides whether the 4-7 day layer ships. Brief §12: it dies if skill
    ≤ 0 at those leads. Report it whatever it says.
    """
    return vlog.groupby("lead_days", group_keys=False).apply(_skill, include_groups=False)


def calibration(vlog: pd.DataFrame, lead: int | None = None) -> pd.DataFrame:
    """Empirical coverage of the nominal intervals — brief rule 6.

    A nominal 80% interval must contain about 80% of actuals. Materially above is not "safe",
    it is an interval too wide to act on; materially below is a product that will surprise
    somebody who trusted it.
    """
    d = vlog if lead is None else vlog[vlog["lead_days"] == lead]
    out = []
    for key, g in list(d.groupby("basis")) + [("ALL", d)]:
        out.append({
            "basis": key, "n": len(g),
            "nominal_80": 0.80, "empirical_80": float(g["in_80_interval"].mean()),
            "nominal_95": 0.95, "empirical_95": float(g["in_95_interval"].mean()),
        })
    return pd.DataFrame(out).set_index("basis")


# ---------------------------------------------------------------------------------------
# Product-facing day accounting — the number that is NOT the skill
# ---------------------------------------------------------------------------------------
def basis_census(y: pd.Series, persistence_max_age_d: int = PERSISTENCE_MAX_AGE_D) -> pd.DataFrame:
    """What share of *calendar* days each basis would serve, on the full daily axis.

    ⚠ This is a different question from :func:`score_by_basis` and the two have been confused in
    this project's own notes, which is why two incompatible basis splits are in circulation.

        **census (here)**  — denominator is every day on the daily axis, including days nobody
                             ever observed. Answers "what will the product say on a random day?"
        **scoring**        — denominator is days with an observation to score against, with that
                             observation withheld. Answers "when it speaks, is it right?"

    An observation day cannot appear in the scoring table as ``observation`` (scoring a
    measurement against itself is circular) and a never-observed day cannot appear at all. So
    the two tables disagree by construction and both are correct. Quote the census for coverage
    claims and the scoring table for skill claims, and never mix them.
    """
    obs = y.dropna()
    idx = y.index
    prev = pd.Series(obs.index, index=obs.index).reindex(idx).ffill()
    age = (idx - pd.DatetimeIndex(prev)).days

    basis = np.where(
        y.notna(), "observation",
        np.where(pd.notna(age) & (age <= persistence_max_age_d), "persistence", "climatology"))
    counts = pd.Series(basis).value_counts()
    out = pd.DataFrame({"days": counts, "share": counts / len(idx)})
    out.loc["blind (not observation)"] = [
        len(idx) - counts.get("observation", 0), 1 - counts.get("observation", 0) / len(idx)]
    out.loc["blind (no recent obs)"] = [counts.get("climatology", 0),
                                        counts.get("climatology", 0) / len(idx)]
    return out


def gap_stats(y: pd.Series) -> pd.Series:
    """Revisit statistics — the constraint that actually binds this product.

    The brief's central mechanism finding is that the satellite forgets the basin about as fast
    as the basin forgets itself. These are the numbers on the instrument side of that sentence;
    :func:`anomaly_autocorrelation` gives the ocean side.
    """
    obs = y.dropna()
    gaps = pd.Series(obs.index).diff().dt.days.dropna()
    return pd.Series({
        "n_days_axis": len(y),
        "n_days_observed": len(obs),
        "usable_day_share": len(obs) / len(y),
        "gap_median_d": float(gaps.median()),
        "gap_mean_d": float(gaps.mean()),
        "gap_share_ge_4d": float((gaps >= 4).mean()),
        "gap_max_d": float(gaps.max()),
    })


def anomaly_autocorrelation(y: pd.Series, lags=(1, 2, 3, 5, 7, 14, 30, 45)) -> pd.DataFrame:
    """Autocorrelation of the log-chlorophyll anomaly at each lag, on observed pairs only.

    ⚠ Fitted on all years, unlike everything in the verification log. This is a description of
    the signal, not a forecast, so there is nothing to leak into — but it means the number is
    not comparable to a skill score and must not be quoted as one.
    """
    beta = fit_climatology(y)
    obs = y.dropna()
    anom = pd.Series(np.log(obs.values) - predict_climatology(beta, obs.index), index=obs.index)
    out = []
    for lag in lags:
        pair = anom.reindex(anom.index + pd.Timedelta(days=lag))
        ok = np.isfinite(pair.values)
        out.append({
            "lag_days": lag, "n_pairs": int(ok.sum()),
            "autocorr": float(np.corrcoef(anom.values[ok], pair.values[ok])[0, 1])
            if ok.sum() > 2 else np.nan,
        })
    return pd.DataFrame(out).set_index("lag_days")


def climatology_variance_explained(y: pd.Series, min_train_obs: int = MIN_TRAIN_OBS) -> pd.DataFrame:
    """How much of the chlorophyll signal is just the calendar — in sample and out.

    ⚠ Both rows are needed and they differ a lot. The in-sample number is what a harmonic fit
    reports about the data it was fitted on; the out-of-sample number is what a calendar would
    actually have told you about a year it had never seen. Only the second is a baseline a
    forecast can be scored against, and it is the one the skill scores use.

    Reported on log chlorophyll (the space everything is modelled in) and on raw mg m-3, because
    this project's own notes carry both and they are not interchangeable.
    """
    obs = y.dropna()
    beta_all = fit_climatology(obs)
    fit_log = predict_climatology(beta_all, obs.index)
    actual_log = np.log(obs.values)

    rows = [{
        "basis": "in-sample (all years)",
        "r2_log": float(1 - ((actual_log - fit_log) ** 2).sum()
                        / ((actual_log - actual_log.mean()) ** 2).sum()),
        "r2_linear": float(1 - ((obs.values - np.exp(fit_log)) ** 2).sum()
                           / ((obs.values - obs.values.mean()) ** 2).sum()),
        "n": len(obs),
    }]

    pred_log, keep = [], []
    for yr in sorted(obs.index.year.unique()):
        train, test = obs[obs.index.year != yr], obs[obs.index.year == yr]
        if len(train) < min_train_obs or test.empty:
            continue
        pred_log.append(predict_climatology(fit_climatology(train), test.index))
        keep.append(test)
    if keep:
        held = pd.concat(keep)
        p = np.concatenate(pred_log)
        a = np.log(held.values)
        rows.append({
            "basis": "leave-one-year-out",
            "r2_log": float(1 - ((a - p) ** 2).sum() / ((a - a.mean()) ** 2).sum()),
            "r2_linear": float(1 - ((held.values - np.exp(p)) ** 2).sum()
                               / ((held.values - held.values.mean()) ** 2).sum()),
            "n": len(held),
        })
    return pd.DataFrame(rows).set_index("basis")


# ---------------------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------------------
def _report(y: pd.Series, vlog: pd.DataFrame, min_pixels: int) -> None:
    pd.set_option("display.width", 120, "display.float_format", lambda v: f"{v:.3f}")

    print(f"\n{'=' * 78}\nVERIFICATION LOG — regenerated numbers")
    print(f"{'=' * 78}")
    print(f"series: {y.index[0].date()} .. {y.index[-1].date()}  "
          f"({len(y)} days, MIN_PIXELS={min_pixels})")
    print(f"log:    {len(vlog)} rows, {vlog['target_date'].nunique()} scored target days, "
          f"leads {sorted(vlog['lead_days'].unique())}")

    print("\n--- coverage and revisit (instrument side) ---")
    print(gap_stats(y).to_string())

    print("\n--- day census: what the product SAYS on a calendar day ---")
    print(basis_census(y).to_string())

    print("\n--- anomaly memory (ocean side) ---")
    print(anomaly_autocorrelation(y).to_string())

    print("\n--- how much is just the calendar ---")
    print(climatology_variance_explained(y).to_string())

    print("\n--- skill by basis, lead 1 (the firm range) ---")
    print(score_by_basis(vlog, lead=1).to_string())

    print("\n--- skill by lead ---")
    print(score_by_lead(vlog).to_string())

    print("\n--- interval calibration, lead 1 ---")
    print(calibration(vlog, lead=1).to_string())

    print("\n--- interval calibration, all leads ---")
    print(calibration(vlog).to_string())


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--zarr", default=None, help="gridded store (default: config.GRIDDED_STORE)")
    p.add_argument("--out", default=None, help="parquet path for the log")
    p.add_argument("--min-pixels", type=int, default=MIN_PIXELS)
    p.add_argument("--report", action="store_true", help="print the tables RESULTS.md needs")
    args = p.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S")

    y = basin_series(args.zarr or str(config.GRIDDED_STORE), min_pixels=args.min_pixels)
    vlog = backfill(y)

    out = Path(args.out or LOG_STORE)
    out.parent.mkdir(parents=True, exist_ok=True)
    vlog.to_parquet(out, index=False)
    log.info("wrote %s (%d rows)", out, len(vlog))

    if args.report:
        _report(y, vlog, args.min_pixels)
    return 0


if __name__ == "__main__":
    sys.exit(main())

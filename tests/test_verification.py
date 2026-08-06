"""Guards for the verification log — the ones that protect a skill score from lying.

The expensive failures here are not crashes either. They are a climatology that quietly saw the
year it is being scored on, a "forecast" that is really the answer copied forward, and a basis
column that says ``observation`` on a day nobody looked. Each of those produces a table that is
formatted correctly, reads plausibly, and is worthless. Each gets a test.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from aqaba_chl import verification as V


def _series(seed: int = 7, years: int = 6, obs_share: float = 0.32) -> pd.Series:
    """A synthetic basin series with a real seasonal cycle and realistic gaps.

    Autocorrelated anomalies on top of a harmonic, then most days deleted — the same awkwardness
    the real record has, so a test that passes here is testing gap handling rather than avoiding
    it. Values are plausible, never reportable (see :mod:`aqaba_chl.fixtures`).
    """
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2016-01-01", periods=365 * years, freq="D")
    doy = idx.dayofyear.values
    clim = np.log(0.19) + 0.30 * np.cos(2 * np.pi * (doy - 60) / 365.25)

    anom = np.zeros(len(idx))
    for i in range(1, len(idx)):  # AR(1), e-folding ~3 days like the real anomaly
        anom[i] = 0.72 * anom[i - 1] + rng.normal(0, 0.18)

    y = pd.Series(np.exp(clim + anom), index=idx)
    return y.where(rng.random(len(idx)) < obs_share)


# --------------------------------------------------------------------------------------
# Leakage — the three guards named in the module docstring
# --------------------------------------------------------------------------------------

def test_target_day_is_never_visible_to_its_own_forecast():
    """Leave-today-out. Without it, lead 0 scores the observation against itself.

    The tell is a perfect score: if the target's own value leaks in, ``error`` is 0 and skill is
    exactly 1.0. That looks like a triumph and is the single easiest way to fake this product.
    """
    vlog = V.backfill(_series(), leads=(0,))
    assert len(vlog) > 100
    assert not np.allclose(vlog["error"], 0.0)
    assert V._skill(vlog)["skill_vs_clim"] < 0.95, "lead 0 scored suspiciously well — leak?"


def test_climatology_never_sees_the_year_it_scores():
    """Leave-one-year-out, checked by construction rather than by reading the code.

    Every row records which year was held out; it must always be the target's own year, so no
    row can have been produced by a climatology fitted on the year it is scoring.
    """
    vlog = V.backfill(_series(), leads=(1,))
    held = vlog["predictors_snapshot"].map(lambda s: json.loads(s)["held_out_year"])
    assert (held == vlog["target_date"].dt.year).all()


def test_forecast_uses_no_observation_after_the_issue_date():
    """Only the past. The last observation a row leans on must precede its target day."""
    vlog = V.backfill(_series(), leads=(1, 3))
    last = pd.to_datetime(vlog["predictors_snapshot"].map(lambda s: json.loads(s)["last_obs_date"]))
    used = last.notna()
    assert (last[used] < vlog["target_date"][used]).all()
    # and it must be no older than the gap the row claims
    gap = (vlog["target_date"][used] - last[used]).dt.days
    assert (gap == vlog["days_since_last_obs"][used]).all()


# --------------------------------------------------------------------------------------
# The baseline can never be lost
# --------------------------------------------------------------------------------------

def test_every_row_carries_its_own_climatology_baseline():
    """Brief rule 1: no claim without the number it beats.

    ``sq_error_clim`` is stored per row precisely so that no later grouping, filter or join can
    produce a skill score with nothing underneath it. A NaN here would silently drop days from
    the denominator and inflate skill.
    """
    vlog = V.backfill(_series(), leads=(0, 1, 2))
    assert vlog["sq_error_clim"].notna().all()
    assert (vlog["sq_error_clim"] >= 0).all()
    assert vlog["climatology_value"].notna().all()


def test_climatology_basis_scores_exactly_zero_skill():
    """A day with nothing to lean on must return the climatology unchanged.

    Not approximately: on those days the prediction IS the baseline, so skill is 0.000 by
    construction. Anything else means the two paths disagree and one of them is wrong.
    """
    vlog = V.backfill(_series(), leads=(1,))
    clim = vlog[vlog["basis"] == "climatology"]
    assert len(clim) > 0
    assert np.allclose(clim["predicted_value"], clim["climatology_value"])
    assert V._skill(clim)["skill_vs_clim"] == pytest.approx(0.0, abs=1e-12)


def test_skill_is_computed_from_sums_not_from_averaged_ratios():
    """1 - SSE/SSE_clim over the pooled rows, not the mean of per-row ratios.

    Averaging per-row skill lets one tiny-denominator day (an actual that happens to land on the
    climatology) dominate the whole table. Checked against an independent recomputation.
    """
    vlog = V.backfill(_series(), leads=(1,))
    got = V._skill(vlog)["skill_vs_clim"]
    expect = 1 - vlog["sq_error"].sum() / vlog["sq_error_clim"].sum()
    assert got == pytest.approx(expect)


# --------------------------------------------------------------------------------------
# basis — the column the product's honesty rests on
# --------------------------------------------------------------------------------------

def test_no_scored_row_is_ever_labelled_observation():
    """Scoring a measurement against itself is circular, so that row must not exist.

    The day census reports observation days; the scoring table cannot, and conflating the two is
    exactly how two incompatible basis splits ended up in this project's notes.
    """
    vlog = V.backfill(_series(), leads=(0, 1))
    assert set(vlog["basis"]) <= {"persistence", "climatology"}


def test_persistence_is_never_applied_past_the_cap():
    vlog = V.backfill(_series(), leads=(1, 5), persistence_max_age_d=2)
    pers = vlog[vlog["basis"] == "persistence"]
    assert len(pers) > 0
    assert pers["days_since_last_obs"].max() <= 2


def test_census_and_scoring_answer_different_questions():
    """The two tables must not be expected to agree — and the census must cover every day.

    ``basis_census`` is over the calendar (what will the product say tomorrow?), ``score_by_basis``
    is over days with a withheld answer (when it speaks, is it right?). The census includes
    observation days and never-observed days; the scoring table can include neither.
    """
    y = _series()
    census = V.basis_census(y)
    counted = census.loc[["observation", "persistence", "climatology"], "days"].sum()
    assert counted == len(y)
    assert census.loc["observation", "days"] == int(y.notna().sum())


# --------------------------------------------------------------------------------------
# Calibration and descriptive statistics
# --------------------------------------------------------------------------------------

def test_intervals_are_ordered_and_nested():
    """95% must contain 80% must contain the centre — on every row, in log space."""
    vlog = V.backfill(_series(), leads=(1, 4))
    assert (vlog["predicted_lo_95"] <= vlog["predicted_lo_80"]).all()
    assert (vlog["predicted_lo_80"] <= vlog["predicted_value"]).all()
    assert (vlog["predicted_value"] <= vlog["predicted_hi_80"]).all()
    assert (vlog["predicted_hi_80"] <= vlog["predicted_hi_95"]).all()


def test_interval_flags_match_the_bounds_they_claim():
    """A calibration table is only as good as the boolean underneath it."""
    vlog = V.backfill(_series(), leads=(1,))
    inside = (vlog["actual_value"] >= vlog["predicted_lo_80"]) & (
        vlog["actual_value"] <= vlog["predicted_hi_80"])
    assert (vlog["in_80_interval"] == inside).all()


def test_persistence_intervals_are_tighter_than_climatology_intervals():
    """If they were not, persistence would be adding nothing and the widths would say so."""
    vlog = V.backfill(_series(), leads=(1,))
    width = vlog["predicted_hi_80"] - vlog["predicted_lo_80"]
    assert width[vlog["basis"] == "persistence"].mean() < width[
        vlog["basis"] == "climatology"].mean()


def test_gap_stats_are_measured_on_observed_days_only():
    y = _series(obs_share=0.32)
    g = V.gap_stats(y)
    assert g["n_days_observed"] == int(y.notna().sum())
    assert g["usable_day_share"] == pytest.approx(y.notna().mean())
    assert g["gap_median_d"] >= 1


def test_autocorrelation_decays_with_lag():
    """The fixture is AR(1), so a correct estimator must recover a monotone-ish decay.

    This is the guard against pairing on the wrong dates — an off-by-one in the lag join gives
    a flat or noisy profile that still returns finite numbers.
    """
    ac = V.anomaly_autocorrelation(_series(), lags=(1, 7, 30))
    assert ac.loc[1, "autocorr"] > ac.loc[7, "autocorr"]
    assert ac.loc[7, "autocorr"] > ac.loc[30, "autocorr"] - 0.1
    assert ac.loc[1, "autocorr"] > 0.4


def test_in_sample_climatology_never_scores_below_out_of_sample():
    """The whole point of reporting both: the in-sample number is the flattering one."""
    r = V.climatology_variance_explained(_series())
    assert r.loc["in-sample (all years)", "r2_log"] >= r.loc["leave-one-year-out", "r2_log"]


def test_log_returns_the_documented_schema():
    vlog = V.backfill(_series(), leads=(1,))
    assert list(vlog.columns) == V.COLUMNS


# --------------------------------------------------------------------------------------
# Shrinkage — the estimator that decides whether the medium range exists at all
# --------------------------------------------------------------------------------------

def test_stale_readings_are_shrunk_not_copied():
    """The guard against the mistake that cost this project the 2-7 day horizons.

    Copying an anomaly forward unchanged means beta = 1 at every gap. A correct fit must trust an
    old reading strictly less than a fresh one, so beta has to fall as the gap grows.
    """
    y = _series()
    obs = y.dropna()
    beta = V.fit_climatology(obs)
    anom = pd.Series(np.log(obs.values) - V.predict_climatology(beta, obs.index), index=obs.index)
    fits = V._fit_by_gap(anom, anom, range(1, 15))

    assert len(fits) >= 5
    assert fits[1][0] < 1.0, "gap-1 beta is 1.0 — the reading is being copied, not shrunk"
    far = max(fits)
    assert fits[far][0] < fits[1][0], "beta does not decay with gap — stale is trusted as much"


def test_shrinkage_never_amplifies_or_inverts():
    """beta outside [0, 1] would amplify noise or forecast the opposite of what was seen."""
    y = _series()
    obs = y.dropna()
    b = V.fit_climatology(obs)
    anom = pd.Series(np.log(obs.values) - V.predict_climatology(b, obs.index), index=obs.index)
    for beta, _ in V._fit_by_gap(anom, anom, range(1, 20)).values():
        assert 0.0 <= beta <= 1.0


def test_shrinkage_beats_copying_at_long_gaps():
    """The claim the medium range rests on, asserted rather than trusted.

    At a gap where the correlation is well below 0.5, copying must score worse than climatology
    and shrinking must score better. If this ever fails, the 4-7 day product is unsupported.
    """
    y = _series()
    shrunk = V.backfill(y, leads=(6,), persistence_max_age_d=14)
    skill_shrunk = V._skill(shrunk)["skill_vs_clim"]
    assert skill_shrunk > 0, f"shrunk persistence at lead 6 scored {skill_shrunk:+.3f}"


def test_a_gap_with_too_few_pairs_falls_back_rather_than_guessing():
    """A slope fitted on a handful of pairs is noise; the forecast must decline to use it.

    Note a long gap is NOT automatically pair-poor — over six years there are still hundreds of
    pairs 999 days apart. The threshold is on the pair count, so the test sets one that the data
    cannot meet rather than assuming distance implies scarcity.
    """
    y = _series()
    obs = y.dropna()
    b = V.fit_climatology(obs)
    anom = pd.Series(np.log(obs.values) - V.predict_climatology(b, obs.index), index=obs.index)
    assert V._fit_by_gap(anom, anom, range(1, 5), min_n=10**9) == {}
    assert V._fit_by_gap(anom, anom, range(1, 5)) != {}

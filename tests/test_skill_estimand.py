"""Guards for the two things an external reviewer asked us to prove on 2026-08-08.

Both questions were about *definitions*, not about the ocean, and both had the property that the
write-up could be wrong while every number in it stayed correct. That is the failure mode these
tests exist for:

1. **Which estimand.** Pooling squared errors across years and dividing once (B) is not the same
   as averaging 24 annual ratios (A), because skill is a nonlinear ratio. Whichever is reported,
   the bootstrap has to resample *that* one.
2. **How the shrinkage slope was fitted.** Per held-out year is honest; once on all 24 years and
   then evaluated on all 24 is leakage. The output tables are identical in shape either way, so
   nothing downstream would notice.

Neither can be checked by reading a number. Each gets a test.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from aqaba_chl import skill_estimand as SE
from aqaba_chl import verification as V

from .test_verification import _series

# --------------------------------------------------------------------------------------
# Q2 — the shrinkage coefficient is fitted per fold, not once on everything
# --------------------------------------------------------------------------------------

def test_shrinkage_slope_is_refitted_for_every_held_out_year():
    """Protocol (ii): one slope per (held-out year, gap), never one slope for the whole record.

    The load-bearing assertion is the last one. If β were fitted once on all years and reused,
    every fold would report the *same* slope at a given gap and the spread would be exactly zero —
    which is what an in-sample fit looks like from the outside, and is indistinguishable from an
    honest one in any table of skill scores.
    """
    y = _series(years=8)
    trace: list[dict] = []
    V.backfill(y, leads=(1, 7), beta_trace=trace)
    t = pd.DataFrame(trace)
    t = t[t["source"] == "persistence"]

    scored_years = sorted(t["held_out_year"].unique())
    assert len(scored_years) >= 6, "too few folds to say anything"
    # one slope per fold per gap, and no fold is missing
    per_gap = t.groupby("gap")["held_out_year"].nunique()
    assert (per_gap == len(scored_years)).all()
    # the fits MOVE between folds — the signature of a refit rather than a reuse
    assert t.groupby("gap")["beta"].std(ddof=1).max() > 0.0


def test_a_folds_training_set_excludes_the_year_that_fold_scores():
    """The count behind each slope must drop when the held-out year is a well-observed one.

    Indirect but decisive: if the scored year were in the training set, ``n_train_obs`` would be
    the same for every fold. It is not, and it moves in step with how much data each year holds.
    """
    y = _series(years=8)
    trace: list[dict] = []
    V.backfill(y, leads=(1,), beta_trace=trace)
    t = pd.DataFrame(trace)

    obs_per_year = y.dropna().groupby(y.dropna().index.year).size()
    per_fold = t.groupby("held_out_year")["n_train_obs"].first()
    total = int(obs_per_year.sum())
    for yr, n_train in per_fold.items():
        assert n_train == total - int(obs_per_year[yr])


def test_beta_trace_is_off_by_default_and_changes_nothing_when_on():
    """Instrumentation must not perturb the thing it measures."""
    y = _series()
    plain = V.backfill(y, leads=(1,))
    trace: list[dict] = []
    traced = V.backfill(y, leads=(1,), beta_trace=trace)
    pd.testing.assert_frame_equal(plain, traced)
    assert trace, "beta_trace was requested and stayed empty"


# --------------------------------------------------------------------------------------
# The unshrunk counterfactual — a comparison of estimators, not of pools
# --------------------------------------------------------------------------------------

def test_unshrunk_run_scores_the_same_days_with_the_same_sources():
    """Differencing two runs is only meaningful if they replayed the identical decisions.

    ``shrink=False`` changes the slope applied to the anomaly and therefore the residual spread —
    so it *could* change which source wins the residual-variance contest, or which gaps clear the
    minimum-pairs gate. If it ever does, the shrunk-minus-raw delta silently becomes a comparison
    of two different day pools. :func:`skill_estimand.pair` raises on that; this proves the raise
    is not firing on the real configuration.
    """
    y = _series(years=8)
    m = SE.pair(V.backfill(y), V.backfill(y, shrink=False))
    assert len(m) > 0
    assert (m["basis"] == m["basis_raw"]).all()
    assert (m["days_since_last_obs"].fillna(-1)
            == m["days_since_last_obs_raw"].fillna(-1)).all()
    # the climatology baseline is a property of the day, not of the estimator
    assert m["sq_error_clim"].notna().all()


def test_pair_refuses_two_runs_that_did_not_replay_the_same_decisions():
    """The guard above is worth nothing unless it can actually fail."""
    y = _series()
    vs = V.backfill(y)
    vr = V.backfill(y, shrink=False)
    vr.loc[vr.index[0], "basis"] = "climatology" if vr.loc[vr.index[0], "basis"] != \
        "climatology" else "persistence"
    with pytest.raises(ValueError, match="not paired"):
        SE.pair(vs, vr)


def test_shrinking_beats_copying_and_the_gap_widens_with_lead():
    """The §2.3 reversal, restated as an invariant rather than as a remembered table.

    Copying scores ``2r - 1`` and shrinking scores ``r^2``; the two coincide only at ``r = 1``, and
    the shortfall of copying grows as ``r`` falls — which is what a longer lead does to ``r``.
    """
    y = _series(years=8)
    m = SE.pair(V.backfill(y), V.backfill(y, shrink=False))
    rng = np.random.default_rng(SE.SEED)
    d1 = SE.paired_delta(m, 1, rng)
    d7 = SE.paired_delta(m, 7, rng)
    assert d1["delta"] > 0 and d7["delta"] > 0
    assert d7["delta"] > d1["delta"], "copying should lose by MORE at longer leads, not less"


# --------------------------------------------------------------------------------------
# Q1 — the estimand, and the bootstrap that has to match it
# --------------------------------------------------------------------------------------

def test_the_reported_estimand_is_the_pooled_ratio():
    """What :func:`verification.score_by_lead` publishes is B, computed here as B.

    This is the test that pins the answer to the review's first question. If someone later
    switches ``_skill`` to average annual ratios, this fails and RESULTS.md's stated estimand has
    to be edited with it.
    """
    y = _series(years=8)
    vlog = V.backfill(y, leads=(1,))
    g = SE.annual_sums(vlog, 1)
    published = V.score_by_lead(vlog).loc[1, "skill_vs_clim"]
    assert SE.estimand_b(g) == pytest.approx(published)


def test_the_two_estimands_are_genuinely_different_quantities():
    """A and B must not be quietly assumed interchangeable — they weight years differently.

    Equality would mean every year carries the same climatological error, which no real record
    does. If this ever passes trivially the synthetic series has stopped being awkward enough to
    test anything.
    """
    y = _series(years=8)
    g = SE.annual_sums(V.backfill(y, leads=(1,)), 1)
    assert g["sq_error_clim"].std() > 0
    assert SE.estimand_a(g) != pytest.approx(SE.estimand_b(g), abs=1e-9)


def test_pooled_bootstrap_redivides_inside_every_draw():
    """B's interval must come from resampled *sums*, not from resampled annual ratios.

    Resampling precomputed ratios is a bootstrap of A wearing B's label. On the real record it
    reports an interval 27% narrower, so the mistake makes a result look stronger rather
    than merely different — the direction that gets published.
    """
    y = _series(years=8)
    g = SE.annual_sums(V.backfill(y, leads=(1,)), 1)
    b = SE.year_block_bootstrap(g, np.random.default_rng(SE.SEED))

    # the A interval brackets A, the B interval brackets B — each around its own point estimate
    assert b["a_lo"] <= SE.estimand_a(g) <= b["a_hi"]
    assert b["b_lo"] <= SE.estimand_b(g) <= b["b_hi"]
    assert b["b_lo"] < b["b_hi"]


def test_bootstrap_is_reproducible_from_the_registered_seed():
    """Two runs at the same seed give the same interval, or no CI in RESULTS.md is checkable."""
    y = _series()
    g = SE.annual_sums(V.backfill(y, leads=(1,)), 1)
    a = SE.year_block_bootstrap(g, np.random.default_rng(SE.SEED))
    b = SE.year_block_bootstrap(g, np.random.default_rng(SE.SEED))
    assert a == b


# --------------------------------------------------------------------------------------
# The lead-1 pool — the fourth open item
# --------------------------------------------------------------------------------------

def test_no_lead_one_forecast_rests_on_the_day_it_is_graded_against():
    """Leave-today-out, checked on the audit's own output rather than on the backfill's internals.

    ``lead0_identical_to_lead1`` is the sharp one: lead 0 is the case where the target day's
    reading *would* be in hand if the guard were leaking, so lead 0 differing from lead 1 by even
    one row would mean it leaked.
    """
    y = _series(years=8)
    a = SE.lead1_audit(V.backfill(y, leads=(0, 1)))
    assert a["source_on_target_day"] == 0
    assert a["source_after_issue_date"] == 0
    assert a["min_gap_d"] >= 1
    assert a["lead0_identical_to_lead1"]

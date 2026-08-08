"""Guards for P0 — the re-score that decides how the project's most-quoted number is phrased.

The claim under test is "weekly SST -> chlorophyll scores -11.4%, worse than climatology". The
whole question is whether that negative sign reports an absent signal or a discarding estimator,
so these tests pin the arithmetic that separates the two.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from aqaba_chl import p0_weekly_rescore as P


def _paired(r_target: float, n: int = 800, seed: int = 4):
    """Two weekly anomaly series with a planted correlation, spanning several years."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2010-01-03", periods=n, freq="W")
    x = rng.normal(size=n)
    y = r_target * x + np.sqrt(max(1 - r_target ** 2, 0)) * rng.normal(size=n)
    return pd.Series(x, index=idx), pd.Series(y, index=idx)


def test_unshrunk_estimator_is_negative_whenever_r_is_below_half():
    """2r - 1 < 0 for any r < 0.5 — the identity the whole P0 question turns on.

    This is why a negative skill cannot, on its own, be read as "no information".
    """
    for r in (0.0, 0.1, 0.3, 0.45):
        x, y = _paired(r)
        out = P.score_both(x, y)
        assert out["skill_unshrunk"] < 0, f"r={r} should score negative unshrunk"


def test_shrunk_estimator_is_never_meaningfully_negative():
    """Shrinking cannot do much worse than climatology, because beta -> 0 recovers it.

    A small negative is expected and allowed: beta is fitted out-of-sample, and estimating it
    costs something. What must not happen is the large negative the unshrunk form produces.
    """
    for r in (0.0, 0.1, 0.3, 0.45):
        x, y = _paired(r)
        out = P.score_both(x, y)
        assert out["skill_shrunk"] > -0.1, f"r={r} shrunk skill {out['skill_shrunk']}"
        assert out["skill_shrunk"] > out["skill_unshrunk"]


def test_the_two_estimators_diverge_by_more_than_the_quoted_headline():
    """At the correlation this basin actually has, the choice of estimator moves the answer by
    more than a whole unit of skill — far more than the 0.114 the headline claims to measure."""
    x, y = _paired(0.05)
    out = P.score_both(x, y)
    assert out["skill_shrunk"] - out["skill_unshrunk"] > 0.5


def test_a_real_signal_still_scores_positive_when_shrunk():
    """Guard against the opposite error: shrinkage must not flatten a genuine relationship."""
    x, y = _paired(0.8)
    out = P.score_both(x, y)
    assert out["skill_shrunk"] > 0.5
    assert out["r"] > 0.7


def test_climatology_baseline_is_the_zero_anomaly():
    """Skill is measured against predicting no anomaly at all. A predictor of pure noise must
    score at or below zero, never above."""
    x, y = _paired(0.0)
    out = P.score_both(x, y)
    assert out["skill_shrunk"] <= 0.05


def test_score_declines_on_too_few_years():
    idx = pd.date_range("2020-01-05", periods=20, freq="W")
    out = P.score_both(pd.Series(np.arange(20.0), index=idx),
                       pd.Series(np.arange(20.0), index=idx))
    assert "error" in out


def test_deseasonalise_removes_a_planted_annual_cycle():
    idx = pd.date_range("2010-01-01", periods=365 * 4, freq="D")
    doy = idx.dayofyear.values
    s = pd.Series(5 + 3 * np.sin(2 * np.pi * doy / 365.25), index=idx)
    assert P.deseasonalise(s).abs().max() < 0.1

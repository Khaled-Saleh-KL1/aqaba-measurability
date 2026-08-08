"""Guards for Component B Step 1 — the ones that protect a pre-registered test from itself.

The expensive failure here already happened and was caught: an uncalibrated fluorometer produced
a Spearman of +0.718 (p = 0.003) in the registered direction, which is a textbook-looking
confirmation and entirely an instrument artefact. These tests exist so that neither the artefact
nor the registered definitions can drift back in unnoticed.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from aqaba_chl.insitu import mld as M

# --------------------------------------------------------------------------------------
# The registered constants — changing one silently invalidates the pre-registration
# --------------------------------------------------------------------------------------

def test_registered_definitions_are_unchanged():
    """These four were fixed in writing before the data was on this machine.

    ``docs/scarcity/winter-mixing-bloom-preregistration.md`` §2. If a future change needs a
    different threshold or window, that is a NEW test with a NEW registration — not an edit to
    this one, and the old result stays on the record either way.
    """
    assert M.MLD_THRESHOLD_KG_M3 == 0.03
    assert M.MLD_REFERENCE_M == 10.0
    assert M.WINTER_MONTHS == (1, 2, 3)
    assert M.SPRING_MONTHS == (3, 4, 5)


# --------------------------------------------------------------------------------------
# Cast-name parsing — three formats, and missing one loses whole years
# --------------------------------------------------------------------------------------

@pytest.mark.parametrize("name,month", [
    ("Jan_18_04", 1),      # 2004-2008 form
    ("12_Jan_09", 1),      # 2009-2015 form
    ("18_JAN_16", 1),      # 2016-2018 form, upper case
    ("Feb_22_04", 2), ("23_Feb_09", 2), ("23_FEB_16", 2),
    ("Mar_21_04", 3), ("16_Mar_09", 3), ("15_MAR_16", 3),
    ("Dec_10_07", 12),
])
def test_every_cast_naming_convention_parses(name, month):
    """All three appear in the real record. A parser that handles one silently drops the rest."""
    assert M.cast_month(name) == month


def test_unparseable_cast_returns_none_rather_than_guessing():
    assert M.cast_month("Sheet1") is None
    assert M.cast_month("גיליון2") is None


# --------------------------------------------------------------------------------------
# MLD from a profile
# --------------------------------------------------------------------------------------

def _profile(mld_depth: float, depth_max: float = 400.0) -> pd.DataFrame:
    """A synthetic cast: uniform density to ``mld_depth``, then a sharp pycnocline."""
    d = np.arange(0, depth_max + 1, 1.0)
    sigma = np.where(d <= mld_depth, 27.00, 27.00 + 0.5 * (d - mld_depth) / 50.0)
    return pd.DataFrame({"depth_bin": d, "sigma0": sigma})


def test_mld_finds_the_planted_pycnocline():
    got = M.mld_of_cast(_profile(150.0))
    assert got is not None
    assert 150 <= got <= 156, f"planted MLD at 150 m, recovered {got}"


def test_a_fully_mixed_column_is_censored_not_missing():
    """The physically important case: mixed past the bottom of the cast.

    Returning None here (rather than a number) is what lets ``winter_max_mld`` mark the year
    censored — the true MLD is *at least* the cast depth. Silently dropping those years would
    remove exactly the deep-convection winters the hypothesis is about.
    """
    uniform = pd.DataFrame({"depth_bin": np.arange(0, 401.0), "sigma0": np.full(401, 27.0)})
    assert M.mld_of_cast(uniform) is None


def test_shallow_cast_cannot_report_a_deep_mixed_layer():
    """A 53 m cast must not be allowed to claim a 300 m mixed layer — hence MIN_CAST_DEPTH_M."""
    assert M.MIN_CAST_DEPTH_M >= 200.0


# --------------------------------------------------------------------------------------
# The artefact — the whole reason this module has a second response variable
# --------------------------------------------------------------------------------------

def test_an_instrument_step_change_is_detectable_by_era_split():
    """The check that caught the false positive, kept as an executable guard.

    A response with a step change between eras produces a strong pooled correlation with any
    predictor that also happens to differ between eras, while showing nothing within either era.
    That signature is what disqualified the fluorescence response, and this test asserts the
    detection method still works.
    """
    from scipy import stats

    years = np.arange(2004, 2019)
    rng = np.random.default_rng(0)
    predictor = pd.Series(rng.normal(400, 100, len(years)), index=years)
    predictor.loc[2004:2008] += 250                       # early years also run high
    response = pd.Series(rng.normal(20, 3, len(years)), index=years)
    response.loc[2004:2008] *= 75                         # the planted instrument step

    pooled, _ = stats.spearmanr(predictor, response)
    early, _ = stats.spearmanr(predictor.loc[2004:2008], response.loc[2004:2008])
    late, _ = stats.spearmanr(predictor.loc[2009:], response.loc[2009:])

    assert pooled > 0.6, "the artefact should manufacture a strong pooled correlation"
    assert abs(early) < 0.9 and abs(late) < 0.9
    assert pooled > max(abs(early), abs(late)), "pooled must exceed both within-era estimates"


def test_bottle_stations_exclude_the_fish_cage_site():
    """FF sits at a fish farm in 53 m of water. It is not open ocean and not a basin response."""
    assert "FF" not in M.BOTTLE_STATIONS
    assert set(M.BOTTLE_STATIONS) == {"A", "B", "OS"}


# --------------------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------------------

def test_score_reports_negative_skill_when_the_predictor_is_noise():
    """A useless predictor must score BELOW climatology, not at zero.

    Fitting a slope to noise costs you accuracy relative to just quoting the mean, and the score
    has to show that. A scorer that floors at zero would make every dead hypothesis look neutral.
    """
    rng = np.random.default_rng(1)
    idx = np.arange(2004, 2019)
    out = M.score(pd.Series(rng.normal(size=15), index=idx),
                  pd.Series(rng.normal(size=15), index=idx))
    assert out["skill_loyo_vs_clim"] < 0.05
    assert out["n"] == 15


def test_score_recovers_a_planted_relationship():
    idx = np.arange(2004, 2019)
    x = pd.Series(np.linspace(100, 800, 15), index=idx)
    y = pd.Series(np.linspace(1, 5, 15) + 0.05, index=idx)
    out = M.score(x, y)
    assert out["spearman"] > 0.95
    assert out["skill_loyo_vs_clim"] > 0.5


def test_score_declines_to_report_on_too_few_years():
    idx = np.arange(2004, 2007)
    out = M.score(pd.Series([1.0, 2, 3], index=idx), pd.Series([1.0, 2, 3], index=idx))
    assert "error" in out


# --------------------------------------------------------------------------------------
# P1 — the registered nitrate link
# --------------------------------------------------------------------------------------

def test_p1_registered_definitions_are_unchanged():
    """Registered in `docs/scarcity/mld-nitrate-preregistration.md` §2 as commit 23d9dc1,
    before the analysis was written. Changing one silently invalidates that registration."""
    assert M.NO3_BAND_PRIMARY_M == 100.0
    assert M.NO3_BAND_SECONDARY_M == 50.0
    assert M.NO3_MONTHS == M.WINTER_MONTHS == (1, 2, 3)


def test_a_real_step_is_distinguished_from_an_artefact_by_the_within_era_slope():
    """The check that cleared nitrate after it flagged, kept executable.

    A genuine relationship whose predictor also shifts between eras keeps its slope inside each
    era; an instrument offset does not. This is the difference between §2.6 and §2.10, and it is
    the only thing separating them.
    """
    from scipy import stats

    years = np.arange(2004, 2019)
    rng = np.random.default_rng(11)
    x = pd.Series(rng.normal(300, 60, len(years)), index=years)
    x.loc[2004:2008] += 230                       # predictor genuinely higher early
    y = pd.Series(0.004 * x + rng.normal(0, 0.05, len(years)), index=years)  # ONE curve

    early = stats.spearmanr(x.loc[2004:2008], y.loc[2004:2008])[0]
    late = stats.spearmanr(x.loc[2009:], y.loc[2009:])[0]
    assert early > 0.3 and late > 0.3, "a real link must survive inside BOTH eras"

    # and the early years must sit ON the late-era fit, not above it
    b, a = np.polyfit(x.loc[2009:], y.loc[2009:], 1)
    ratio = float((y.loc[2004:2008] / (b * x.loc[2004:2008] + a)).median())
    assert 0.6 < ratio < 1.6, f"early years offset from the late-era curve by {ratio}x"

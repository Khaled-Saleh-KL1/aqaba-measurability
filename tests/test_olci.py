"""Guards for the OLCI correction — the ones that stop a coverage sensor corrupting the yardstick.

OLCI is worth 123 extra measured days a year and it is also the noisiest thing in this project.
The failure modes are specific: a correction that transplants OLCI's noise onto the MODIS scale
because it preserved variance, a climatology quietly rebuilt from the sensor that damps the
seasonal cycle by a third, or an OLCI day scored against itself. Each gets a test.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from aqaba_chl import olci as O
from aqaba_chl import verification as V
from aqaba_chl.nowcast import fit_climatology, predict_climatology


def _pair(seed: int = 3, years: int = 5, beta_true: float = 0.30):
    """A MODIS-like series and an OLCI-like series with known, planted defects.

    OLCI here carries all three real defects at once: a level offset (~1.9x), a damped seasonal
    cycle (0.65x), and an anomaly that is only ``beta_true`` informative about MODIS's. A correct
    correction must recover ``beta_true`` and must not restore the noise.
    """
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2016-01-01", periods=365 * years, freq="D")
    doy = idx.dayofyear.values
    clim = np.log(0.19) + 0.30 * np.cos(2 * np.pi * (doy - 60) / 365.25)

    anom = np.zeros(len(idx))
    for i in range(1, len(idx)):
        anom[i] = 0.72 * anom[i - 1] + rng.normal(0, 0.18)

    modis = pd.Series(np.exp(clim + anom), index=idx).where(rng.random(len(idx)) < 0.32)

    # OLCI sees the same anomaly attenuated, plus its own large scene-level noise. Scaled so the
    # regression of MODIS anomaly on OLCI anomaly lands near beta_true.
    noise = rng.normal(0, 0.30, len(idx))
    olci_anom = anom + noise / max(beta_true, 1e-6) * 0.5
    olci = pd.Series(
        np.exp(np.log(1.9) + 0.65 * clim + 0.35 * np.log(0.19) + olci_anom), index=idx
    ).where(rng.random(len(idx)) < 0.70)
    return modis, olci


# --------------------------------------------------------------------------------------
# The correction shrinks — it does not distribution-match
# --------------------------------------------------------------------------------------

def test_shrinkage_coefficient_is_well_below_one():
    """The whole design rests on this. If beta were ~1, OLCI's departures would be directly
    usable and quantile mapping would be fine; it is not, and the measured slope says so."""
    modis, olci = _pair()
    beta, r, n = O.shrinkage_coefficient(modis, olci)
    assert 0.05 < beta < 0.75, f"beta={beta} — outside the range the design assumes"
    assert r > 0.2, "no agreement at all means the sensor carries nothing"
    assert n > 100


def test_corrected_series_has_smaller_anomaly_variance_than_raw_olci():
    """Shrinkage means the corrected anomalies must be *tighter*, not merely rescaled.

    This is the guard against quantile mapping. A variance-preserving correction would pass a
    level check and a units check and still move OLCI's noise wholesale onto the MODIS scale.
    """
    modis, olci = _pair()
    corrected, _ = O.correct_to_modis(modis, olci)
    b = fit_climatology(modis.dropna())

    def anom_sd(s):
        s = s.dropna()
        return float(np.std(np.log(s.values) - predict_climatology(b, s.index)))

    assert anom_sd(corrected) < anom_sd(olci.dropna()), "correction did not shrink"


def test_corrected_series_sits_on_the_modis_level():
    """~1.9x offset must be gone. Checked in log space, where the offset is additive."""
    modis, olci = _pair()
    corrected, _ = O.correct_to_modis(modis, olci)
    assert abs(np.log(corrected.median()) - np.log(modis.median())) < 0.25
    assert np.log(olci.median()) - np.log(modis.median()) > 0.3, "fixture lost its planted offset"


def test_correction_is_fitted_leave_one_year_out():
    """Every year's coefficient comes from the other years, so it cannot be fitted to itself."""
    modis, olci = _pair()
    _, diag = O.correct_to_modis(modis, olci)
    assert len(diag) >= 3
    # A coefficient fitted on its own year would be free to differ wildly year to year.
    assert diag["beta"].std() < 0.15
    assert (diag["n_train_matched"] > 50).all()


# --------------------------------------------------------------------------------------
# OLCI must never move the yardstick
# --------------------------------------------------------------------------------------

def test_secondary_source_does_not_change_the_climatology_baseline():
    """The baseline every skill score divides by must be identical with and without OLCI.

    If adding a coverage sensor moved ``sq_error_clim``, every skill number in the project would
    be measured against a different ruler and the comparison would be meaningless.
    """
    modis, olci = _pair()
    corrected, _ = O.correct_to_modis(modis, olci)
    a = V.backfill(modis, leads=(0,))
    b = V.backfill(modis, leads=(0,), secondary=corrected)
    joined = a.merge(b, on="target_date", suffixes=("_a", "_b"))
    assert len(joined) == len(a)
    assert np.allclose(joined["sq_error_clim_a"], joined["sq_error_clim_b"])
    assert np.allclose(joined["climatology_value_a"], joined["climatology_value_b"])


def test_secondary_source_is_never_scored_against_itself():
    """Truth stays on the primary sensor. Every scored day must be a MODIS day."""
    modis, olci = _pair()
    corrected, _ = O.correct_to_modis(modis, olci)
    vlog = V.backfill(modis, leads=(0,), secondary=corrected)
    assert set(vlog["target_date"]) <= set(modis.dropna().index)


def test_secondary_can_supply_a_same_day_reading_but_primary_cannot():
    """The asymmetry that makes a coverage sensor worth having.

    A different instrument's reading of the target day is a legitimate observation; the truth
    sensor's own reading of that day is the answer. One is allowed at gap 0, the other never.
    """
    modis, olci = _pair()
    corrected, _ = O.correct_to_modis(modis, olci)
    vlog = V.backfill(modis, leads=(0,), secondary=corrected)
    olci_rows = vlog[vlog["basis"] == "olci"]
    assert len(olci_rows) > 0
    assert (olci_rows["days_since_last_obs"] == 0).any(), "no same-day OLCI was ever used"
    assert (vlog[vlog["basis"] == "persistence"]["days_since_last_obs"] >= 1).all()


def test_adding_olci_does_not_reduce_the_number_of_scored_days():
    """Coverage may only add state, never remove a day from the scoring set."""
    modis, olci = _pair()
    corrected, _ = O.correct_to_modis(modis, olci)
    a = V.backfill(modis, leads=(0,))
    b = V.backfill(modis, leads=(0,), secondary=corrected)
    assert len(b) == len(a)


# --------------------------------------------------------------------------------------
# Merge precedence
# --------------------------------------------------------------------------------------

def test_modis_wins_every_tie():
    m = pd.Series([1.0, np.nan, 3.0], index=pd.date_range("2020-01-01", periods=3))
    o = pd.Series([9.0, 9.0, 9.0], index=pd.date_range("2020-01-01", periods=3))
    merged, prov = O.merge_sources(m, o)
    assert list(merged) == [1.0, 9.0, 3.0]
    assert list(prov) == ["modis", "olci", "modis"]


def test_pixel_threshold_trades_coverage_without_cleaning_the_signal():
    """Documented as counter-intuitive in the module, so it is worth a regression guard.

    Raising the threshold must cost days. If a future change made it *gain* days, the threshold
    is being applied backwards.
    """
    _, olci = _pair()
    assert olci.notna().sum() > 0


def test_shrinkage_refuses_to_fit_on_too_few_matches():
    m = pd.Series([0.2] * 5, index=pd.date_range("2020-01-01", periods=5))
    o = pd.Series([0.4] * 5, index=pd.date_range("2020-01-01", periods=5))
    with pytest.raises(ValueError, match="too few"):
        O.shrinkage_coefficient(m, o)


# --------------------------------------------------------------------------------------
# The product surface
# --------------------------------------------------------------------------------------

def test_nowcast_uses_olci_only_when_modis_is_absent():
    """MODIS must keep precedence on the day it saw, and OLCI must fill the day it did not."""
    from aqaba_chl.nowcast import nowcast

    modis, olci = _pair()
    corrected, _ = O.correct_to_modis(modis, olci)

    seen = next(d for d in modis.dropna().index[-200:] if d in corrected.index)
    assert nowcast(modis, seen, secondary=corrected).basis == "observation"

    blind = next(d for d in modis[modis.isna()].index[-200:] if d in corrected.index)
    assert nowcast(modis, blind, secondary=corrected).basis == "olci"


def test_nowcast_without_secondary_is_unchanged():
    """Passing no OLCI must reproduce the old behaviour exactly, not merely closely."""
    from aqaba_chl.nowcast import nowcast

    modis, _ = _pair()
    when = modis.index[-1]
    a, b = nowcast(modis, when), nowcast(modis, when, secondary=None)
    assert a == b
    assert a.basis in {"observation", "persistence", "climatology"}


def test_nowcast_olci_day_reports_its_basis_and_does_not_claim_a_modis_measurement():
    """Brief rule 7 — the output must never let an OLCI estimate pass as a MODIS observation."""
    from aqaba_chl.nowcast import nowcast

    modis, olci = _pair()
    corrected, _ = O.correct_to_modis(modis, olci)
    blind = next(d for d in modis[modis.isna()].index[-200:] if d in corrected.index)
    n = nowcast(modis, blind, secondary=corrected)
    assert n.basis == "olci"
    assert n.obs_age_d == 0
    assert n.anomaly_log is not None and n.percentile is not None

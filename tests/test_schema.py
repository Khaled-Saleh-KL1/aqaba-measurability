"""Contract tests for the gridded-data schema and the synthetic fixture.

These are the only tests in the skeleton. Every workstream adds its own alongside them —
see the task file named in each module's docstring.
"""

import numpy as np
import pytest

from aqaba_chl import schema
from aqaba_chl.fixtures import load_fixture


def test_fixture_satisfies_contract():
    schema.validate(load_fixture())  # raises on any violation


def test_fixture_has_realistic_gaps():
    """Dense data would let four workstreams ship code that breaks on the first real download."""
    ds = load_fixture()
    null_fraction = float(ds.chlor_a.isnull().mean())
    assert null_fraction > 0.5, f"fixture is too dense to be useful: {null_fraction:.2f}"

    empty_days = int((ds.n_valid == 0).sum())
    assert empty_days > 0, "fixture must contain days with no observations at all"


def test_fixture_has_an_annual_cycle():
    """D1's climatology is only meaningful if there is a cycle to recover."""
    ds = load_fixture()
    monthly = np.log10(ds.chlor_a).groupby("time.month").mean()
    assert float(monthly.max() - monthly.min()) > 0.3


def test_n_valid_matches_the_data():
    ds = load_fixture()
    counted = np.isfinite(ds.chlor_a.values).sum(axis=(1, 2))
    assert np.array_equal(counted, ds.n_valid.values)


def test_ascending_lat_is_rejected():
    """Upside-down maps look plausible, so the contract has to catch this."""
    ds = load_fixture().isel(lat=slice(None, None, -1))
    with pytest.raises(ValueError, match="descending"):
        schema.validate(ds)


def test_sentinel_values_are_rejected():
    """A -999 would read as valid very-low chlorophyll in an oligotrophic basin."""
    ds = load_fixture()
    ds["chlor_a"].values[0, 0, 0] = -999.0
    with pytest.raises(ValueError, match="sentinel"):
        schema.validate(ds)


def test_missing_days_are_rejected():
    """Absent rows and all-NaN rows are different; only the second is allowed."""
    ds = load_fixture()
    gappy = ds.isel(time=[0, 1, 5, 6])
    with pytest.raises(ValueError, match="complete daily axis"):
        schema.validate(gappy)


def test_validate_reports_every_problem_at_once():
    ds = load_fixture().drop_vars(["sst", "n_valid"])
    with pytest.raises(ValueError) as excinfo:
        schema.validate(ds)
    assert "sst" in str(excinfo.value) and "n_valid" in str(excinfo.value)

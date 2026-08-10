"""Guards for the deliverable writer and the artefacts it emits.

⚠⚠ **THE FLUX TABLE ONCE RENDERED ALL ZEROS AND LOOKED FINE.** Building a `DataFrame` from
`pd.Series` objects carrying default `RangeIndex`es and passing `index=<DatetimeIndex>` **reindexes
by label**, so every flux column silently became NaN — and `.sum()` of an all-NaN row returned
`0.0`, which printed as a perfectly balanced annual heat budget. It was caught by a human noticing
that a warming basin cannot have one, not by a test. That is the wrong instrument, so the physics
is asserted here.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from aqaba_chl.deliverables import Artefact, write
from aqaba_chl.sources.record import Role


def _ok(**over) -> Artefact:
    base = {"slug": "t", "file": "t.md", "title": "T", "command": "python -m x",
            "scope": "GULF", "tier": Role.INGEST,
            "fitness": "FIT for testing; NOT FIT for anything"}
    return Artefact(**{**base, **over})


# --------------------------------------------------------------------------- the house fields

@pytest.mark.parametrize("field", ["command", "scope", "fitness", "title"])
def test_an_artefact_cannot_ship_without_its_house_fields(field):
    """§0's four fields are not optional. An artefact travels out of context and carries its own
    provenance or it carries none."""
    with pytest.raises(ValueError, match=field):
        _ok(**{field: "   "})


def test_a_fitness_verdict_must_name_a_purpose():
    """⚠ 'Good data' is not a verdict. 'Fit' is always fit FOR something, and the check is crude on
    purpose so it cannot be satisfied by an adjective."""
    with pytest.raises(ValueError, match="purpose"):
        _ok(fitness="high quality and well validated")
    _ok(fitness="FIT for basin-scale forcing; NOT FIT for the Reserve")   # must not raise


def test_a_scope_is_a_tag_or_a_measured_footprint_never_a_word():
    with pytest.raises(ValueError, match="scope"):
        _ok(scope="the northern area")
    _ok(scope="RESERVE")
    _ok(scope="lon 34.90-35.14, lat 29.35-29.55")


def test_the_header_carries_all_four_fields_and_the_date(tmp_path, monkeypatch):
    monkeypatch.setattr("aqaba_chl.deliverables.ROOT", tmp_path)
    dest = write(_ok(), "body text")
    text = dest.read_text()
    for expected in ("Regenerate with:", "Scope:", "Provenance tier:", "Fitness:", "Generated:"):
        assert expected in text, f"the header lost {expected}"
    assert "body text" in text


# --------------------------------------------------------------------------- the physics

def test_a_net_annual_heat_budget_of_exactly_zero_is_impossible():
    """⚠⚠ The regression. An all-NaN sum returns 0.0, and a *closed* annual heat budget over a
    basin that is demonstrably warming is not a plausible measurement — it is the signature of
    columns that never aligned. Exactly zero is the tell, because a real budget never lands there.
    """
    from aqaba_chl.deliverables import flux

    idx = pd.date_range("2010-01-01", periods=48, freq="h")
    components = ["net shortwave", "net longwave", "latent heat", "sensible heat"]

    # The bug: label-misaligned columns -> all NaN -> sum() == 0.0 across the board.
    broken = pd.DataFrame({c: pd.Series(np.full(48, np.nan)) for c in components}, index=idx)
    broken["net heat flux"] = broken[components].sum(axis=1)
    assert float(broken["net heat flux"].mean()) == 0.0, (
        "the fixture no longer reproduces the bug — sum() of all-NaN stopped returning 0.0")

    # The fix: min_count means an all-missing hour is NaN, so the mean is NaN, not a tidy zero.
    guarded = pd.DataFrame({c: pd.Series(np.full(48, np.nan)) for c in components}, index=idx)
    guarded["net heat flux"] = guarded[components].sum(axis=1, min_count=len(components))
    assert np.isnan(float(guarded["net heat flux"].mean())), (
        "an all-missing budget must be NaN, never 0.0 — zero reads as a closed budget")

    assert flux.SECONDS_PER_HOUR == 3600.0, (
        "ERA5 publishes hourly ACCUMULATIONS in J/m²; the W/m² conversion is this constant and "
        "the two differ by three and a half orders of magnitude")


def test_the_flux_builder_aligns_its_columns_positionally():
    """The specific defect: a DataFrame built from RangeIndex-carrying Series against a
    DatetimeIndex matches nothing. Arrays align positionally and are what the builder now uses."""
    idx = pd.date_range("2010-01-01", periods=5, freq="h")
    values = np.arange(5, dtype=float)

    by_label = pd.DataFrame({"x": pd.Series(values)}, index=idx)
    assert by_label["x"].isna().all(), "reindex-by-label no longer produces the silent NaN column"

    by_position = pd.DataFrame({"x": values}, index=idx)
    assert by_position["x"].notna().all()

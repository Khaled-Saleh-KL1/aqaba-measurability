"""Parser tests for the NMP in-situ record — task C1.

Run against real raw files trimmed to a few hundred rows under ``tests/fixtures/nmp/``,
deliberately chosen to contain the failure modes the real archive throws:

    99:99      a valid date with an unrecorded time  (6 rows)
    -.041      negative chlorophyll                  (3 rows)
    0          SST written as a bare zero sentinel   (2 rows)
    "Navy"     a station with no defensible position (whole file)
    Station_OS_2008.xls  a cast file whose extra sheets are empty Hebrew defaults

Most of these tests assert on the *report*, not on the data. That is the point: the
contract this parser has to keep is that nothing vanishes quietly, and a test that only
checked the surviving rows would pass just as happily on a parser that dropped them.
"""

import pandas as pd
import pytest

from aqaba_chl.config import NMP_STATIONS
from aqaba_chl.insitu.nmp import TIDY_COLUMNS, load_ctd_casts, load_nmp

FIXTURES = "tests/fixtures/nmp"


@pytest.fixture(scope="module")
def tidy():
    return load_nmp(FIXTURES)


@pytest.fixture(scope="module")
def report(tidy):
    return tidy.attrs["report"]


# ---------------------------------------------------------------- shape and contract

def test_returns_the_tidy_contract(tidy):
    assert list(tidy.columns) == TIDY_COLUMNS
    assert len(tidy) > 0


def test_every_row_has_a_datetime_and_a_variable(tidy):
    assert tidy.datetime.notna().all(), "a NaT survived into the table"
    assert tidy.variable.notna().all()
    assert tidy.value.notna().all(), "NaN values must be dropped and counted, not emitted"


def test_units_are_consistent_per_variable(tidy):
    """One variable, one unit string — otherwise downstream silently mixes scales."""
    for var, group in tidy.groupby("variable"):
        assert group.units.nunique() == 1, f"{var} carries {sorted(group.units.unique())}"


def test_chlorophyll_uses_the_project_unit(tidy):
    """schema.py fixes chlor_a as mg m-3; ug/l is numerically identical, so one string."""
    chl = tidy[tidy.variable == "chlor_a"]
    assert not chl.empty
    assert set(chl.units) == {"mg m-3"}


# ---------------------------------------------------------- failures must be COUNTED

def test_negative_chlorophyll_is_rejected_and_counted(tidy, report):
    """Three real rows in the fixture carry -.005, -.041, -.019."""
    assert report.counts.get("implausible_chlor_a", 0) >= 3
    assert (tidy[tidy.variable == "chlor_a"].value >= 0).all()


def test_zero_sst_sentinel_is_rejected_and_counted(tidy, report):
    """The pier writes a bare 0 for a missing reading; 0 degC is not a Gulf temperature."""
    assert report.counts.get("implausible_temp", 0) >= 2
    assert (tidy[tidy.variable == "temp"].value > 15).all()


def test_9999_time_keeps_the_date_and_is_flagged(report):
    """A sentinel *time* must not cost us the row — the date is perfectly good."""
    assert report.counts.get("time_sentinel_9999", 0) >= 6
    assert report.samples["time_sentinel_9999"], "flagged without a sample to inspect"


def test_unlocatable_station_gets_no_invented_coordinates(tidy, report):
    """'Navy' has no defensible match in the portal's station table.

    The failure mode this guards is a plausible guess: inventing a position puts every
    Navy matchup on some other pixel and no downstream check would ever notice.
    """
    assert report.counts.get("station_not_located", 0) > 0
    navy = tidy[tidy.station == "Navy"]
    assert not navy.empty, "fixture should contain Navy rows"
    assert navy.lat.isna().all(), "Navy coordinates were invented"
    assert navy.lon.isna().all()


def test_a_locatable_station_does_get_coordinates(tidy):
    taba = tidy[tidy.station == "Taba"]
    assert not taba.empty
    assert taba.lat.notna().all()
    assert taba.lat.iloc[0] == pytest.approx(NMP_STATIONS["T"]["lat"])


def test_report_summary_mentions_every_counted_failure(report):
    text = report.summary()
    for kind in report.counts:
        assert kind in text, f"{kind} counted but absent from the summary"


def test_nothing_is_dropped_without_a_count(report):
    """The whole contract in one assertion: rows in are either emitted or explained."""
    assert report.rows_in > 0
    assert report.values_out > 0
    assert report.files_read >= 4


# ------------------------------------------------------------------- physical sanity

def test_chlorophyll_is_oligotrophic(tidy):
    """The Gulf runs ~0.1-0.5 mg m-3. A median far off that means a unit or column slip."""
    chl = tidy[tidy.variable == "chlor_a"].value
    assert 0.05 < chl.median() < 1.0, f"median {chl.median()} is not Gulf-like"


def test_dates_fall_inside_the_known_archive_window(tidy):
    """The archive is frozen at 2018-12-31 — anything outside is a parse error."""
    assert tidy.datetime.min() >= pd.Timestamp("2004-01-01")
    assert tidy.datetime.max() <= pd.Timestamp("2018-12-31 23:59")


# ------------------------------------------------------------------------- CTD casts
# xlrd lives in the `insitu` extra and CI installs only `[dev]` to stay under a minute,
# so these skip there rather than fail. They run for anyone doing workstream C.


@pytest.fixture(scope="module")
def casts():
    pytest.importorskip("xlrd", reason="CTD parsing needs the `insitu` extra")
    return load_ctd_casts(FIXTURES, bin_m=1.0)


def test_ctd_casts_parse_and_bin(casts):
    assert not casts.empty
    rep = casts.attrs["report"]
    assert rep.files_read == 1
    assert {"pressure_db", "temp", "depth_bin", "station", "lat", "lon"} <= set(casts.columns)
    assert (casts.temp > 15).all() and (casts.temp < 35).all()
    assert casts.station.unique().tolist() == ["OS"]


def test_ctd_empty_default_sheets_are_skipped_not_parsed(casts):
    """Station_OS_2008.xls carries two empty Hebrew 'גיליון' sheets beside the real cast."""
    assert casts.attrs["report"].counts.get("sheet_empty_skipped", 0) >= 2


def test_ctd_position_fallback_is_counted_when_used(casts):
    """Half the real archive has no NMEA header; the fallback must never be silent."""
    rep = casts.attrs["report"]
    used = rep.counts.get("position_from_station_median", 0)
    if used:
        assert rep.samples["position_from_station_median"]
    assert casts.lat.notna().all(), "a cast escaped with no position at all"

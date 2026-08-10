"""Guards for the QC layer — including the ones that stop it manufacturing a finding."""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import pytest

from aqaba_chl.qc import PROJECT_CHECKS, Flag, checks


def test_a_step_with_a_within_era_slope_is_not_called_an_artefact():
    """The discriminator. A trending series has a step between eras and is not broken.

    Getting this backwards would let the layer condemn every warming record it is pointed at.
    """
    t = pd.Series(np.arange(200.0))
    y = pd.Series(0.02 * np.arange(200.0) + np.random.default_rng(0).normal(0, 0.05, 200))
    era = pd.Series(["a"] * 100 + ["b"] * 100)
    r = checks.era_step(t, y, era, n_boot=500)
    assert r["flag"] is not Flag.FAIL
    assert "within-era slope" in r["verdict"]


def test_a_step_with_no_within_era_slope_is_the_artefact_signature():
    """The fluorometer signature: flat, jump, flat."""
    rng = np.random.default_rng(1)
    t = pd.Series(np.arange(200.0))
    y = pd.Series(np.r_[rng.normal(0, 0.05, 100), rng.normal(1.0, 0.05, 100)])
    era = pd.Series(["a"] * 100 + ["b"] * 100)
    r = checks.era_step(t, y, era, n_boot=500)
    assert r["flag"] is Flag.FAIL
    assert "artefact signature" in r["verdict"]


def test_two_routes_refuses_to_difference_different_estimands():
    """The CRW correction, encoded. A min/max minus a mean is not a bias, and must not return one."""
    a = pd.Series([1.0, 2.0, 3.0], index=[1, 2, 3])
    b = pd.Series([1.1, 2.1, 3.1], index=[1, 2, 3])
    r = checks.two_routes(a, b, statistic_a="polygon maximum", statistic_b="regional mean")
    assert r["flag"] is Flag.FAIL and r["comparable"] is False
    assert "REFUSED" in r["verdict"]
    # Same statistic: it computes, as before.
    ok = checks.two_routes(a, b, statistic_a="mean", statistic_b="mean")
    assert ok["comparable"] and "bias" in ok


def test_sentinels_and_exact_zeros_are_both_caught():
    """-99999 fails; an exact zero is suspect, because zero is inside every plausible range."""
    assert checks.sentinel(pd.Series([1.0, -99999.0, 2.0]))["flag"] is Flag.FAIL
    assert checks.sentinel(pd.Series([1.0, 0.0, 2.0]))["flag"] is Flag.SUSPECT
    assert checks.sentinel(pd.Series([1.0, 2.0, 3.0]))["flag"] is Flag.GOOD
    assert checks.sentinel(pd.Series([1.0, 1.0, 1.0, 2.0]))["longest_identical_run"] == 3


def test_the_delivered_grid_inflation_reproduces_the_landsat_thermal_case():
    """30 m grid from a 100 m instrument overstated a Reserve pixel count by 12.8x."""
    r = checks.grid_vs_instrument(30.0, 100.0)
    assert r["flag"] is Flag.FAIL
    assert 11 < r["pixel_count_inflation"] < 13
    assert checks.grid_vs_instrument(100.0, 100.0)["flag"] is Flag.GOOD


def test_every_project_check_names_the_incident_that_produced_it():
    """A check whose provenance is forgotten is the first thing to be simplified away."""
    # ⚠ era_boundary joined on 2026-08-10. It is a second SHAPE of era artefact, not a second
    # statistic: era_step compares era averages and is structurally blind to a sawtooth, which
    # has equal era means by construction. See checks.era_boundary.
    assert set(PROJECT_CHECKS) == {"era_step", "era_boundary", "two_routes", "sentinel",
                                   "grid_vs_instrument", "declared_crs", "drift"}
    assert all(len(v) > 40 for v in PROJECT_CHECKS.values())


def test_qartod_runs_and_the_aggregate_is_the_worst_flag():
    """ioos_qc is the implementation; what we own is the config and the aggregation rule."""
    pytest.importorskip("ioos_qc")
    from aqaba_chl.qc import qartod
    idx = pd.date_range("2020-01-01", periods=10, freq="D")
    s = pd.Series([25.0, 25.1, 25.2, 99.0, 25.3, 25.2, 25.1, 25.0, 24.9, 24.8], index=idx)
    f = qartod.run(s, qartod.THERMAL)
    assert f["gross_range"].max() == int(Flag.FAIL)
    # ⚠ f["aggregate"], not f.aggregate — the latter is DataFrame.aggregate, the method.
    assert f["aggregate"].max() == int(Flag.FAIL)


def test_the_cross_sensor_offset_survives_blocking_and_exceeds_the_noise_floor():
    """The layer's first real finding. If it stops holding, Variable G's prerequisite changed."""
    from aqaba_chl.qc import cross_sensor
    if not cross_sensor.SERIES.exists():
        pytest.skip("thermal series not held")
    r = cross_sensor.run(cross_sensor.SERIES)   # pin the L8/L9 file, not whatever is newest
    h = r["l8_l9"]
    assert h is not None and h["excludes_zero"], "the L8-L9 offset CI excluded zero when written"
    assert abs(h["offset_K"]) > cross_sensor.PIXEL_NOISE_K
    assert r["gap_census"].get(0) is None, "L8 and L9 never image this site on the same day"


def test_an_overlap_is_an_operating_period_not_a_set_of_calendar_years():
    """Year granularity gave L8 ten months before L9 flew, and that flipped the artefact verdict.

    The window must be [max(first), min(last)]. This guards the regression directly: a sensor
    whose record starts mid-year must not contribute its pre-overlap scenes.
    """
    import pandas as pd

    from aqaba_chl.qc import cross_sensor
    # a runs Jan-Dec; b starts in November and runs past a's end. The true intersection is
    # 2021-11-20 → 2021-12-01, and a's twelve January scenes must be outside it.
    d = pd.DataFrame({
        "date": pd.to_datetime(["2021-01-05"] * 12 + ["2021-12-01"] * 12
                               + ["2021-11-20"] * 6 + ["2021-12-15"] * 6),
        "sensor": ["a"] * 24 + ["b"] * 12,
    })
    d["year"] = d.date.dt.year
    pairs = cross_sensor.overlaps(d, min_scenes=5)
    assert pairs, "a and b overlap between 2021-11-20 and 2021-12-01"
    _, _, (lo, hi) = pairs[0]
    assert lo == pd.Timestamp("2021-11-20"), "the window starts when the LATER sensor starts"
    assert hi == pd.Timestamp("2021-12-01"), "and ends when the EARLIER sensor ends"
    assert d[(d.sensor == "a") & (d.date >= lo) & (d.date <= hi)].shape[0] == 12, \
        "a's January scenes must fall outside the overlap window"


def test_sensors_that_never_co_operate_are_reported_as_unlinked_not_silently_joined():
    """If TM and TIRS never overlap, a 42-year series cannot be calibrated end to end.

    The module must say so rather than emitting a number for a pair it cannot compare.
    """
    import pandas as pd

    from aqaba_chl.qc import cross_sensor
    d = pd.DataFrame({
        "date": pd.to_datetime(["1990-01-01"] * 20 + ["2020-01-01"] * 20),
        "sensor": ["tm"] * 20 + ["tirs"] * 20,
    })
    d["year"] = d.date.dt.year
    assert cross_sensor.overlaps(d) == [], "non-overlapping sensors must yield no pair"


# --------------------------------------------------------------------------------------
# The archive ingest — the criterion that excluded an entire instrument era
# --------------------------------------------------------------------------------------

def test_a_data_gap_is_not_shoreline():
    """SLC-off wedges made the 1 km buffer exclude whole images. Measured, not hypothesised.

    Under the registered ``NON_WATER`` rule the buffer measures distance from any pixel that is
    not clean water, so a nodata wedge acts like a coastline. On LE07 2012-12-16 that left max
    distance 771 m against a 1,000 m threshold and therefore ZERO usable pixels; measuring from
    land only gave 4,294 m and 26,445. This test reproduces the mechanism on a synthetic scene so
    the two rules can never be silently merged.
    """
    import numpy as np
    from scipy import ndimage

    from aqaba_chl.thermal.archive import DistanceFrom

    res = 30.0
    water = np.ones((200, 200), bool)
    water[:, :5] = False                      # a genuine coast on the left edge
    gap = np.zeros_like(water)
    gap[:, 60::20] = True                     # SLC-style wedges every 600 m
    water[gap] = False                        # nodata reads as not-water, which is the trap

    d_nonwater = ndimage.distance_transform_edt(water) * res
    land = np.zeros_like(water)
    land[:, :5] = True
    d_land = ndimage.distance_transform_edt(~land) * res

    assert d_nonwater.max() < 1000, "wedges every 600 m cap the non-water distance below 1 km"
    assert d_land.max() > 1000, "distance from land alone is unaffected by the wedges"
    assert DistanceFrom.NON_WATER != DistanceFrom.LAND


def test_the_registered_rule_is_still_the_default():
    """The alternative changes published figures on any scene with nodata, so it must be opt-in."""
    import inspect

    from aqaba_chl.thermal.archive import DistanceFrom, scene_stats
    default = inspect.signature(scene_stats).parameters["distance_from"].default
    assert default is DistanceFrom.NON_WATER


# --------------------------------------------------------------------------------------
# The three faults the layer found in ITSELF, the first time it was pointed at data
# --------------------------------------------------------------------------------------
# Each of these produced a confident, plausible, wrong page. They are pinned here because all
# three were invisible until a report existed to print a flag count, and a regression in any of
# them would be invisible again.

def test_flat_line_thresholds_are_observations_and_are_converted_to_seconds():
    """ioos_qc takes SECONDS. Configured in observations, the test flagged 100% of every stream.

    On the thermal archive: ``flat_line=(3, 5, 1e-6)`` passed straight through gave
    ``count = int(3 / 691181) = 0``, a one-value window, a range of 0 below the tolerance, and
    1,435 of 1,435 scenes FAIL — which made the aggregate FAIL for the whole record.
    """
    pytest.importorskip("ioos_qc")
    from ioos_qc import qartod as q

    from aqaba_chl.qc import qartod
    idx = pd.date_range("2020-01-01", periods=60, freq="8D")   # a Landsat-like cadence
    s = pd.Series(np.linspace(24.0, 26.0, 60), index=idx)

    raw = q.flat_line_test(inp=s.to_numpy(), tinp=idx.to_numpy(),
                           suspect_threshold=3, fail_threshold=5, tolerance=1e-6)
    assert (raw == int(Flag.FAIL)).all(), "the un-converted call is the bug, and it flags all"

    f = qartod.run(s, qartod.THERMAL)
    assert (f["flat_line"] == int(Flag.GOOD)).all(), "converted, a monotone ramp is not flat"


def test_rate_of_change_is_configured_per_hour_and_the_fail_threshold_is_passed_through():
    """The config says per hour; ioos_qc wants per second. 3600x, and it could never fire."""
    pytest.importorskip("ioos_qc")
    from aqaba_chl.qc import qartod

    idx = pd.date_range("2020-01-01", periods=8, freq="D")
    # +3 K in one day = 0.125 K/h, over SST_ANALYSIS's 0.10 K/h fail threshold.
    s = pd.Series([25.0, 25.1, 25.2, 28.2, 25.3, 25.2, 25.1, 25.0], index=idx)
    f = qartod.run(s, qartod.SST_ANALYSIS)
    assert f["rate_of_change"].max() == int(Flag.FAIL), \
        "a 3 K/day jump must FAIL; if this passes, the per-hour conversion was dropped"


def test_a_non_positive_median_interval_skips_the_test_instead_of_raising():
    """Ten stations on one day gives a median interval of 0; an unsorted axis gives a negative.

    ioos_qc divides its thresholds by that interval, so both produce a negative window length and
    a ValueError several frames from the cause. The test must be SKIPPED WITH A REASON, which is
    a different outcome from "ran and was clean".
    """
    pytest.importorskip("ioos_qc")
    from aqaba_chl.qc import qartod

    idx = pd.DatetimeIndex(["2020-01-01"] * 10)
    f = qartod.run(pd.Series(np.arange(10.0) + 25.0, index=idx), qartod.CAST_TEMPERATURE)
    assert "flat_line" not in f.columns, "a test that cannot run must not produce a column"
    assert "flat_line" in f.attrs["skipped"], "and the reason must be recorded for the page"


def test_the_psmsl_gross_range_is_built_from_the_stations_own_datum():
    """An RLR band applied to metric files condemned 275 of 275 values on the first run.

    RLR sits near 7000 mm by construction of the datum; a metric file is in whatever datum the
    national authority uses. The band has to come from the station, not from the product.
    """
    from aqaba_chl.qc import qartod

    metric = pd.Series([120.0, 130.0, 125.0, -99999.0, 128.0])
    cfg = qartod.sea_level_metric(metric)
    lo, hi, slo, shi = cfg.gross_range
    assert lo < 125 < hi and slo < 125 < shi, "the station's own values must sit inside the band"
    assert not (lo <= -99999 <= hi), "the -99999 marker must still fall outside it"
    # And the RLR config must NOT be defensible here — that is the whole point of the split.
    assert not (qartod.SEA_LEVEL.gross_range[0] <= 125 <= qartod.SEA_LEVEL.gross_range[1])


def test_era_step_finds_a_step_the_mean_hides_behind_a_heavy_tail():
    """The fluorometer case. A 30x median drop, invisible to a bootstrap on the difference of means.

    Measured on the held NMP record: era 2009-2011 has a median of 0.32 and a standard deviation
    of 43.9. The mean-based test reported "no detectable step" across the discontinuity this
    project documented itself, which is the null indicting the implementation.
    """
    rng = np.random.default_rng(9)
    t = pd.Series(np.arange(400.0))
    a = rng.normal(10.0, 0.5, 200)
    b = rng.normal(0.3, 0.1, 200)
    b[::20] = rng.uniform(200, 480, len(b[::20]))          # the heavy tail
    y = pd.Series(np.r_[a, b])
    era = pd.Series(["early"] * 200 + ["late"] * 200)

    by_mean = checks.era_step(t, y, era, n_boot=800, statistic="mean")
    by_median = checks.era_step(t, y, era, n_boot=800, statistic="median")
    assert by_mean["flag"] is Flag.GOOD, "the mean-based test is fooled by the tail"
    assert by_median["flag"] is not Flag.GOOD, "the median-based test must find it"
    assert by_median["step"] > 5, "and must recover roughly the true level change"


# --------------------------------------------------------------------------------------
# The report — the outcomes it must never merge
# --------------------------------------------------------------------------------------

def test_multi_variate_refuses_a_companion_derived_from_the_primary():
    """CRW's HotSpot is SST minus a climatology. Corroborating one against the other tests
    subtraction, and returns a beautifully clean result that means nothing."""
    from aqaba_chl.qc import qartod

    s = pd.Series([25.0, 26.0, 27.0], index=pd.date_range("2020-01-01", periods=3))
    r = qartod.multi_variate(s, s, primary_roc=0.5, companion_roc=0.5,
                             companion_derived_from_primary="HotSpot = SST - MMM")
    assert r["applicable"] is False and "REFUSED" in r["verdict"]


def test_the_worst_flag_is_a_severity_order_not_a_numeric_max():
    """MISSING is 9 and FAIL is 4. A numeric max makes eight NaNs outrank twenty-six failures."""
    from aqaba_chl.qc.report import StreamReport
    from aqaba_chl.qc.streams import STREAMS

    rep = StreamReport(stream=STREAMS["thermal_landsat"], held=True)
    rep.flags["v"] = pd.DataFrame({"aggregate": [int(Flag.GOOD), int(Flag.FAIL),
                                                 int(Flag.MISSING)]})
    assert rep.worst is Flag.FAIL


def test_a_stream_with_no_series_is_never_rendered_as_a_clean_page():
    """Five registered streams cannot produce a series. Each must say which kind of absent."""
    from aqaba_chl.qc import report
    from aqaba_chl.qc.streams import STREAMS

    for key in ("gfw", "fao_fishstat", "allen_coral_atlas", "cora_argo", "glorys"):
        rep = report.analyse(STREAMS[key])
        assert not rep.held, f"{key} must not load a series"
        assert len(rep.reason) > 60, f"{key} must explain WHICH kind of absent it is"
        page = report.render_page(rep, when=dt.datetime(2026, 8, 9, tzinfo=dt.UTC))
        assert "NO SERIES" in page and "Nothing below this line ran" in page
        assert "## 1 · QARTOD" not in page, "no flag table on an absent stream"

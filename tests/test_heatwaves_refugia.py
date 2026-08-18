"""Guards for Variables G and H — mostly the refusals, because both die on a refusal.

Neither variable's headline is a number. G's is *our record cannot carry the Hobday definition and
CRW's can*; H's is *the pattern is real, stable, and confounded with land adjacency*. Both verdicts
are produced by code that declines to compute something, and code that declines is exactly the
code nobody notices when it stops declining.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from aqaba_chl.thermal import heatwaves as H
from aqaba_chl.thermal import refugia as R

# --------------------------------------------------------------------------------------
# G — the instrument chain, and the refusal to accumulate across an open one
# --------------------------------------------------------------------------------------

def test_the_registered_buffer_rule_leaves_the_chain_OPEN_and_g_refuses():
    """Under NON_WATER, post-2003 Landsat 7 is excluded and TIRS is linked to nothing.

    DHW is an accumulation, so crossing an uncalibrated boundary integrates the offset rather than
    averaging it out. The module must **refuse**, not caveat.
    """
    from aqaba_chl.qc.cross_sensor import ARCHIVE

    if not ARCHIVE.exists():
        pytest.skip("the registered-rule archive is not held")
    c = H.chain(ARCHIVE)
    assert not c.closes, "the NON_WATER archive has an unlinked instrument"
    assert "tirs" in c.unlinked
    assert "uncalibrated" in c.reason


def test_the_land_rule_closes_the_chain_and_corrects_etm_onto_tirs():
    """And the correction is the measured -0.811 K, applied with its sign the right way round."""
    from aqaba_chl import config

    land = config.PROCESSED / "thermal_archive_land.csv"
    if not land.exists():
        pytest.skip("the land-rule archive is not held")
    c = H.chain(land)
    assert c.closes and not c.unlinked
    # etm+ - tirs is NEGATIVE, so ETM+ reads cooler and must be warmed onto the TIRS scale.
    assert c.offsets["etm+"] > 0.5, "the sign must warm ETM+, not cool it"
    assert c.offsets["tirs"] == 0.0
    # TM is linked only THROUGH ETM+, and its own term spans zero, so it inherits and nothing more.
    assert c.offsets["tm"] == pytest.approx(c.offsets["etm+"])
    assert c.ci["tm"] is None, "an inherited correction carries no CI of its own"


def test_hobday_refuses_a_climatology_base_under_ten_years():
    """A seasonally varying 90th percentile fitted on a warming decade is not that percentile."""
    idx = pd.date_range("2015-01-01", "2019-12-31", freq="D")
    s = pd.Series(25 + 3 * np.sin(2 * np.pi * idx.dayofyear / 365.25), index=idx)
    with pytest.raises(ValueError, match="under 10 years"):
        H.hobday(s, clim_base=(2015, 2019))


def test_the_marineheatwaves_numpy2_shim_is_a_no_op_on_the_mathematics():
    """We patch two index expressions and an alias. If the patch ever changes a result, fail here.

    A synthetic series with one obvious 20-day warm excursion must produce exactly one event whose
    duration is that excursion. This is the guard that says the shim did not quietly alter Hobday.
    """
    pytest.importorskip("marineHeatWaves")
    idx = pd.date_range("1990-01-01", "2019-12-31", freq="D")
    # ⚠ The seasonal cycle needs NOISE on it. A noiseless sinusoid puts the 90th percentile
    # essentially on the curve, and float wiggle then produces one spurious event per year — 31 of
    # them on the first attempt at this test. That was the test being wrong, not the shim.
    rng = np.random.default_rng(20260809)
    base = 25 + 3 * np.sin(2 * np.pi * idx.dayofyear / 365.25)
    s = pd.Series(base + rng.normal(0, 0.5, len(idx)), index=idx)
    hot = (idx >= "2015-07-01") & (idx <= "2015-07-20")
    s[hot] += 4.0

    r = H.hobday(s, clim_base=(1990, 2019))
    ev = H.events_frame(r)
    assert len(ev) == 1, f"one excursion must give one event, got {len(ev)}"
    assert 18 <= int(ev.duration_d.iloc[0]) <= 22, "and its duration must be the excursion's"
    assert ev.intensity_max_K.iloc[0] > 3.0
    assert pd.Timestamp("2015-07-01") <= ev.peak.iloc[0] <= pd.Timestamp("2015-07-20")


def test_the_dhw_two_routes_check_says_it_is_testing_arithmetic_not_temperature():
    """Both routes start from CRW's own SST. Presenting that as validation would be a lie."""
    r = H.dhw_two_routes()
    if r.get("status"):
        pytest.skip(r["status"])
    assert "BOTH ROUTES START FROM CRW'S OWN SST" in r["⚠ what this does and does not test"]


def test_dhw_never_goes_negative_and_ignores_hotspots_below_one_kelvin():
    """CRW's convention, so the comparison is like for like rather than nearly like for like."""
    idx = pd.date_range("2020-01-01", periods=200, freq="D")
    mmm = pd.Series(28.0, index=range(1, 13))
    cool = pd.Series(25.0, index=idx)                       # 3 K BELOW the MMM throughout
    assert H.dhw_from_daily(cool, mmm).max() == 0.0
    warm_but_under_floor = pd.Series(28.5, index=idx)       # +0.5 K — under the 1 K floor
    assert H.dhw_from_daily(warm_but_under_floor, mmm).max() == 0.0
    hot = pd.Series(30.0, index=idx)                        # +2 K, over the floor
    assert H.dhw_from_daily(hot, mmm).max() > 20.0


# --------------------------------------------------------------------------------------
# H — the named confound, and the aggregation that must never be finer than the instrument
# --------------------------------------------------------------------------------------

def test_the_aggregation_is_never_finer_than_the_tirs_footprint():
    """90 m would manufacture correlated cells and understate the spatial spread — 11.1x, met."""
    assert R.AGG_M >= 100.0, "TIRS resolves 100 m; a finer grid is the grid_vs_instrument trap"
    assert R.AGG_M % R.GRID_M == 0, "the aggregation must be a whole multiple of the 30 m grid"


def test_land_adjacency_is_detected_as_a_confound_rather_than_read_as_a_refugium():
    """A pattern monotone in distance from a hot shore is measurement quality, not water.

    Registered in the preregistration §6 BEFORE the run, precisely so that a strong and stable but
    entirely spurious map could not be reinterpreted afterwards.
    """
    dist = np.tile(np.array([120.0, 240.0, 360.0, 480.0]), 12)
    mapped = np.ones(dist.shape, bool)
    # Cool far from land, warm near it — the land-contamination signature.
    anom = -0.004 * dist + np.random.default_rng(0).normal(0, 0.02, dist.shape)
    r = R.land_confound(anom, mapped, dist)
    assert r["confounded"] is True
    assert "CONFOUNDED WITH LAND ADJACENCY" in r["verdict"]

    # A pattern with no distance relationship must NOT be condemned.
    rng = np.random.default_rng(1)
    r2 = R.land_confound(rng.normal(0, 0.3, dist.shape), mapped, dist)
    assert r2["confounded"] is False


def test_the_reserve_band_is_the_gazetted_polygon_and_not_the_stretch_box():
    """Every earlier thermal gate used an 84.9 km² box against a 2.7 km² property."""
    pytest.importorskip("pyproj")  # ships with the [geo] extra, not with [dev]
    from aqaba_chl.benthic import reserve

    lon0, lat0, lon1, lat1 = reserve.bbox_wgs84(pad_deg=R.PAD_DEG)
    # The padded bbox is still a fraction of a degree, i.e. nothing like the stretch box.
    assert (lon1 - lon0) < 0.15 and (lat1 - lat0) < 0.15
    assert reserve.gazetted_area_km2() < 3.0


def test_the_registered_kill_conditions_are_constants_not_inline_numbers():
    """A threshold that lives inline is a threshold somebody can tune after seeing a map."""
    assert R.MIN_MAPPED_CELLS == 20
    assert R.MIN_SCENES_PER_CELL == 30
    assert R.STABILITY_R == 0.5
    assert R.PIXEL_NOISE_K == 0.112
    assert R.SEED == 20260809


def test_a_uniform_sensor_offset_cancels_in_the_within_scene_anomaly():
    """Why H is not blocked on the cross-sensor correction that G is blocked on.

    Adding a constant to every cell of a scene leaves every cell's departure from that scene's own
    mean untouched. A spatially VARYING offset would not cancel, and nothing here can rule one out.
    """
    rng = np.random.default_rng(3)
    stack = rng.normal(25.0, 0.5, (40, 6, 6))
    band = np.zeros((6, 6), bool)
    band[1:5, 1:5] = True
    bm = {"band": band, "dist_m": np.full((6, 6), 240.0)}

    a = R.anomaly_map(stack, bm)
    shifted = stack.copy()
    shifted[20:] += 0.811                       # a uniform offset on half the scenes
    b = R.anomaly_map(shifted, bm)

    np.testing.assert_allclose(a["mean_anom"][a["mapped"]], b["mean_anom"][b["mapped"]],
                               atol=1e-12)

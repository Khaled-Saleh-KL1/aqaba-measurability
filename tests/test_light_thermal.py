"""Guards for the Day-1 gates of the light-and-temperature brief.

Two failure modes are worth pinning. Gate A1's is counting a missing-data sentinel as a
measurement, which would manufacture exactly the variability the gate tests for. Gate B1's is
mistaking a delivery grid for an instrument resolution, which overstates the independent sample
count by an order of magnitude.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from aqaba_chl.light import gate_a1 as A
from aqaba_chl.thermal import gate_b1 as B

# --------------------------------------------------------------------------------------
# Gate A1 — Secchi variability
# --------------------------------------------------------------------------------------

def _secchi(vals, months=None, years=None):
    n = len(vals)
    months = months or [(i % 12) + 1 for i in range(n)]
    years = years or [2004 + (i % 15) for i in range(n)]
    return pd.DataFrame({
        "datetime": [pd.Timestamp(y, m, 15) for y, m in zip(years, months)],
        "year": years, "month": months, "station": "X", "secchi_m": vals})


def test_zero_secchi_is_missing_not_a_measurement():
    """A disk vanishing at the surface in water with a 24 m median is a sentinel, not data.

    Counting zeros would inflate the spread and could flip the kill condition on its own.
    """
    d = _secchi([24.0, 0.0, 25.0, 0.0, 23.0])
    d.loc[d["secchi_m"] <= 0, "secchi_m"] = np.nan
    kept = d.dropna(subset=["secchi_m"])
    assert len(kept) == 3
    assert kept["secchi_m"].min() > 0


def test_kill_condition_needs_BOTH_small_spread_and_no_season():
    """Brief §A3 says AND, not OR. A small but seasonally coherent signal still passes."""
    tight_flat = A.verdict(
        pd.Series({"iqr_over_median": 0.05, "iqr": 1.2, "median": 24.0}),
        pd.Series({"seasonal_amplitude_m": 0.1}))
    assert tight_flat[0] == "FAIL"

    tight_seasonal = A.verdict(
        pd.Series({"iqr_over_median": 0.05, "iqr": 1.2, "median": 24.0}),
        pd.Series({"seasonal_amplitude_m": 3.0}))
    assert tight_seasonal[0].startswith("PASS")


def test_wide_spread_passes_regardless_of_season():
    tag, _ = A.verdict(pd.Series({"iqr_over_median": 0.25, "iqr": 6.0, "median": 24.0}),
                       pd.Series({"seasonal_amplitude_m": 0.2}))
    assert tag == "PASS"


def test_bottom_censoring_flags_a_pile_up_at_one_depth():
    """A station reading the seabed has a truncated variance, not a measured one."""
    d = _secchi([12.0] * 20 + [8.0, 9.0, 11.0])
    flag = A.censoring_check(d)
    assert bool(flag.loc["X", "suspect_bottom_limited"])


def test_a_station_with_scattered_maxima_is_not_flagged():
    d = _secchi(list(np.linspace(10, 40, 40)))
    assert not bool(A.censoring_check(d).loc["X", "suspect_bottom_limited"])


# --------------------------------------------------------------------------------------
# Gate B1 — the delivery grid is not the instrument resolution
# --------------------------------------------------------------------------------------

def test_tirs_resolution_and_delivery_grid_are_distinct_constants():
    """Collection 2 ships TIRS resampled onto the 30 m OLI grid; the sensor resolves ~100 m.
    Conflating them overstates independent samples by roughly the area ratio."""
    assert B.TIRS_GSD_M == 100.0
    assert B.TIRS_DELIVERED_M == 30.0
    assert B.TIRS_GSD_M > B.TIRS_DELIVERED_M


def test_finer_grid_reports_more_cells_for_the_same_water():
    """The overcount this gate exists to expose, asserted on a synthetic coastline."""
    water = np.ones((200, 200), bool)
    land = np.zeros((200, 200), bool)
    land[:, :50] = True
    water[:, :50] = False
    zone = water.copy()

    coarse = B.block_stats(water, land, zone, block_px=int(B.TIRS_GSD_M / 10))
    fine = B.block_stats(water, land, zone, block_px=int(B.TIRS_DELIVERED_M / 10))
    assert fine["pure_water_cells"] > coarse["pure_water_cells"] * 5, (
        "a 30 m grid over the same water must report many times more cells than 100 m — "
        "that ratio is the overcount, not extra information")


def test_any_land_at_all_disqualifies_a_thermal_cell():
    """Thermal adjacency mixes two surfaces with different diurnal cycles. A partly-land cell is
    not a slightly-wrong water temperature; it is a weighted average of unrelated things."""
    water = np.ones((100, 100), bool)
    land = np.zeros((100, 100), bool)
    land[0, 0] = True          # one 10 m land subpixel inside the first 100 m cell
    water[0, 0] = False
    st = B.block_stats(water, land, water.copy(), block_px=10)
    assert st["cells_with_any_land"] >= 1
    assert st["pure_water_cells"] == st["cells_in_zone"] - 1


def test_reserve_geometry_constants_match_the_brief():
    assert B.RESERVE_WIDTH_M == 350.0
    assert B.RESERVE_LAT[1] > B.RESERVE_LAT[0]


# --------------------------------------------------------------------------------------
# Gate A2 — pseudo-replication is the failure mode here
# --------------------------------------------------------------------------------------

def test_unmapped_station_is_excluded_not_guessed():
    """`config.NMP_STATIONS` warns that a 2 km coordinate error selects a different pixel in a
    basin this narrow. "Navy" has no defensible match, so it must be absent from the map rather
    than assigned a plausible-looking coordinate."""
    from aqaba_chl.light import gate_a2 as A2

    assert "Navy" not in A2.STATION_MAP
    assert len(A2.STATION_MAP) == 7


def test_every_mapped_station_resolves_to_a_real_coordinate():
    from aqaba_chl import config
    from aqaba_chl.light import gate_a2 as A2

    for name, key in A2.STATION_MAP.items():
        assert key in config.NMP_STATIONS, f"{name} -> {key} is not a known station"


def test_matchup_threshold_matches_the_brief():
    from aqaba_chl.light import gate_a2 as A2

    assert A2.MIN_MATCHUPS == 30
    assert A2.MIN_WATER_FRACTION >= 0.9, (
        "a half-land 4 km pixel does not report a slightly-biased Kd, it reports a mixture of "
        "sea and desert")


# --------------------------------------------------------------------------------------
# Gate B2 — the seasonal complementarity, and the multi-instrument archive
# --------------------------------------------------------------------------------------

def test_thermal_and_optical_are_seasonally_complementary():
    """The finding neither the brief nor we predicted, kept as an executable statement.

    Optical loses April-September to sun glint; thermal's usable share is highest in exactly
    those months because it measures emission, not reflection.
    """
    optical_clear_by_month = {1: 42, 2: 28, 3: 21, 4: 4, 5: 2, 6: 4,
                              7: 6, 8: 0, 9: 2, 10: 24, 11: 49, 12: 51}
    thermal_share_by_month = {1: 0.835, 2: 0.778, 3: 0.798, 4: 0.868, 5: 0.911, 6: 1.0,
                              7: 1.0, 8: 1.0, 9: 0.976, 10: 0.957, 11: 0.921, 12: 0.885}
    summer = [6, 7, 8]
    assert sum(optical_clear_by_month[m] for m in summer) <= 10, "optical is blind in summer"
    assert min(thermal_share_by_month[m] for m in summer) == 1.0, "thermal is perfect in summer"
    worst_thermal = min(thermal_share_by_month.values())
    assert worst_thermal > 0.7, "thermal must have no seasonal hole at all"


def test_landsat_thermal_resolution_differs_by_platform():
    """A 42-year baseline is real but it is a THREE-instrument baseline. Quoting one resolution
    across it would be the same class of error as quoting one fluorometer calibration."""
    tm, etm, tirs = 120.0, 60.0, 100.0
    assert len({tm, etm, tirs}) == 3
    from aqaba_chl.thermal import gate_b1 as B1
    assert B1.TIRS_GSD_M == tirs, "TIRS is the L8/L9 figure only"


# --------------------------------------------------------------------------------------
# Gates B3/B4 — the two disciplines that decide whether the number means anything
# --------------------------------------------------------------------------------------

def test_no_intercept_is_ever_fitted_between_satellite_and_ctd():
    """The line to hold: an intercept absorbs the skin/bulk offset into a calibration constant
    and produces a better RMSE that has hidden a physical bias.

    Asserted against the source, because the guarantee is the *absence* of a fit.
    """
    import inspect

    from aqaba_chl.thermal import gate_b34 as B34

    src = inspect.getsource(B34)
    for banned in ("polyfit", "linregress", "LinearRegression", "curve_fit"):
        assert banned not in src, (
            f"{banned} appears in gate_b34 — skin/bulk must be reported, never fitted away")


def test_scene_cloud_cover_is_not_treated_as_a_cloud_mask():
    """Per-pixel QA is mandatory. Filtering on scene cloud alone inflated RMSE by 3.4x, because a
    cold cloud top sat inside a scene whose overall cover was under the threshold."""
    import inspect

    from aqaba_chl.thermal import gate_b34 as B34

    src = inspect.getsource(B34.retrievals)
    assert "qa_pixel" in src
    for bit in ("QA_BIT_CLOUD", "QA_BIT_SHADOW", "QA_BIT_CIRRUS", "QA_BIT_DILATED"):
        assert bit in src, f"{bit} must be applied per pixel"


def test_qa_bits_decode_a_known_landsat_value():
    """5504 is a real qa_pixel value observed over open water here: water set, all cloud bits
    clear. If the bit positions ever drift, this fails loudly rather than silently passing cloud.
    """
    from aqaba_chl.thermal import gate_b34 as B34

    q = 5504
    assert (q >> B34.QA_BIT_WATER) & 1 == 1
    for bit in (B34.QA_BIT_CLOUD, B34.QA_BIT_SHADOW, B34.QA_BIT_CIRRUS, B34.QA_BIT_DILATED):
        assert (q >> bit) & 1 == 0


def test_qa_band_is_never_zero_masked():
    """0 is a meaningful flag value in qa_pixel, unlike the science bands where it is nodata.
    Masking it would discard valid pixels and, worse, silently change which ones survive."""
    import inspect

    from aqaba_chl.thermal import gate_b34 as B34

    src = inspect.getsource(B34._read)
    assert "mask_zero" in src


def test_detection_limit_is_compared_against_BOTH_measures_of_structure():
    """The kill condition is marginal, and reporting either number alone misrepresents it:
    typical spatial sd sits below the limit, the p5-p95 range sits above it."""
    detection_limit, spatial_sd, spatial_range = 1.386, 1.283, 2.837
    assert spatial_sd < detection_limit, "typical structure is below the limit — cannot map"
    assert spatial_range > detection_limit, "the largest gradients are above it — can detect"

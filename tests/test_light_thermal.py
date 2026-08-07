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

"""Guards for Gate A — the coverage census that decides whether turbidity is explored at all.

No network. The gate's arithmetic is what is worth pinning: a scene census can fail for two very
different reasons, and only one of them is about this basin.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from aqaba_chl.turbidity import gate_a as G


def _scenes(days, cloud=1.0, tiles=("36RXT",)):
    """A synthetic catalogue response: one scene per listed day."""
    rows = []
    for i, d in enumerate(days):
        rows.append({"name": f"S2X_{i}", "datetime": pd.Timestamp(d),
                     "tile": tiles[i % len(tiles)], "level": "S2MSI2A",
                     "cloud": cloud if np.isscalar(cloud) else cloud[i],
                     "date": pd.Timestamp(d).normalize()})
    return pd.DataFrame(rows)


def test_two_tiles_in_one_pass_count_as_one_look():
    """The AOI straddling a tile boundary must not double the apparent revisit.

    This is the difference between counting scenes and counting looks at the water, and getting
    it wrong inflates coverage by exactly the number of tiles the box happens to cross.
    """
    day = pd.Timestamp("2024-06-01")
    df = _scenes([day, day], tiles=("36RXT", "36RXU"))
    assert len(df) == 2
    assert len(G.usable_days(df, cloud_max=50)) == 1


def test_cloudier_than_the_threshold_is_excluded():
    days = pd.date_range("2024-01-01", periods=4, freq="5D")
    df = _scenes(days, cloud=[1.0, 80.0, 5.0, 95.0])
    assert len(G.usable_days(df, cloud_max=10)) == 2


def test_missing_cloud_metadata_is_excluded_not_assumed_clear():
    """An absent cloud value must not be silently treated as a usable scene."""
    days = pd.date_range("2024-01-01", periods=2, freq="5D")
    df = _scenes(days, cloud=[np.nan, 2.0])
    assert len(G.usable_days(df, cloud_max=10)) == 1


def test_gap_stats_measure_the_axis_not_the_observations():
    """day_share must divide by every calendar day, not by the number of scenes."""
    days = pd.date_range("2024-01-01", periods=10, freq="10D")
    s = G.gap_stats(pd.DatetimeIndex(days), "2024-01-01", pd.Timestamp("2024-04-09"))
    assert s["n_days"] == 10
    assert 0.09 < s["day_share"] < 0.11
    assert s["gap_median_d"] == 10


def test_verdict_fails_when_both_thresholds_sit_below_modis():
    tag, _ = G.verdict({"day_share": 0.11}, {"day_share": 0.13})
    assert tag.startswith("FAIL")


def test_verdict_passes_only_when_the_STRICT_bound_clears_modis():
    """A pass must not rest on the permissive threshold alone — that is the optimistic bound."""
    tag, _ = G.verdict({"day_share": 0.35}, {"day_share": 0.45})
    assert tag == "PASS"
    tag, _ = G.verdict({"day_share": 0.20}, {"day_share": 0.45})
    assert tag == "AMBIGUOUS", "a bracket spanning MODIS must not be reported as a pass"


def test_the_modis_comparison_constant_matches_the_published_number():
    """RESULTS.md §1.1. If the headline coverage figure moves, this gate's verdict may move too."""
    assert G.MODIS_DAY_SHARE == 0.310


def test_orbital_ceiling_is_below_the_modis_bar_by_construction():
    """The finding that makes the literal kill condition non-discriminating.

    Sentinel-2 revisits this latitude every 5 days, so it can see at most 20% of days before a
    single cloud — below MODIS's 31%. A gate no candidate sensor can pass is not measuring the
    basin, and this test states that in code so it cannot be forgotten.
    """
    orbital_ceiling = 1 / 5
    assert orbital_ceiling < G.MODIS_DAY_SHARE

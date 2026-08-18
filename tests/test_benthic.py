"""Guards for Variable F — the four ways this variable could quietly become wrong.

None of these needs the network or the scene cache. Each one guards a mistake that was either
made and caught during the run, or that the standing rules say costs a headline.
"""

from __future__ import annotations

import inspect

import numpy as np
import pytest

from aqaba_chl.benthic import atl24, gate_f2, gate_f3, gate_f4, reserve, scenes

# --------------------------------------------------------------------------------------
# The denominator
# --------------------------------------------------------------------------------------

def test_the_gazetted_reserve_is_thirty_times_smaller_than_the_box_earlier_gates_used():
    """Gates B1/B2/D1 report over an 87 km² *stretch* box. The gazetted reserve is 2.8 km².

    Scoring "what fraction of the Reserve is visible" against the box would fail Gate F2
    arithmetically whatever the imagery showed — the defect that got Gate A's original bar
    withdrawn. If these two ever come within an order of magnitude of each other, someone has
    redefined one of them and the kill condition needs re-deriving.
    """
    from aqaba_chl.coastal import composites

    lon0, lat0, lon1, lat1 = composites.RESERVE
    # Crude but sufficient: degrees to km at 29.4 N.
    box_km2 = (lon1 - lon0) * 111.32 * np.cos(np.radians(29.43)) * (lat1 - lat0) * 110.57
    assert box_km2 > 20 * reserve.PUBLISHED_TOTAL_KM2


def test_the_gazetted_polygon_reproduces_its_own_published_area_and_length():
    """The 12 vertices are transcribed from a scanned figure. If a digit is wrong, the area moves.

    Published: 2.8 km² over 7 km of coast. Anything outside a 15% band means the transcription
    or the CRS identification broke.
    """
    assert reserve.gazetted_area_km2() == pytest.approx(reserve.PUBLISHED_TOTAL_KM2, rel=0.15)
    assert reserve.alongshore_km() == pytest.approx(reserve.PUBLISHED_COAST_KM, rel=0.15)


def test_the_reserve_vertices_are_read_as_jordan_transverse_mercator_not_utm():
    """The management plan calls them "UTM coordinates" and they are not.

    Read as UTM 36N a northing of ~255,000 is 3,000 km from Aqaba. Read as EPSG:3066 they land on
    the Jordanian coast. This asserts the transform still puts them there.
    """
    pytest.importorskip("pyproj")  # ships with the [geo] extra, not with [dev]
    lon0, lat0, lon1, lat1 = reserve.bbox_wgs84()
    assert 34.9 < lon0 < 35.1 and 34.9 < lon1 < 35.1
    assert 29.35 < lat0 < 29.55 and 29.35 < lat1 < 29.55


# --------------------------------------------------------------------------------------
# The detection criterion
# --------------------------------------------------------------------------------------

def test_bottom_detection_is_one_sided():
    """A bottom can only ADD to the water-leaving signal.

    A two-sided test would score shadow, residual cloud and a clamped atmospheric correction as
    evidence of a seafloor, which is how a visibility fraction gets inflated without anything
    looking broken. The excess must never be wrapped in an absolute value.
    """
    src = inspect.getsource(scenes.build)
    assert "excess = arr[name] - st[f\"{name}_deep\"]" in src
    assert "np.abs(excess)" not in src and "abs(excess)" not in src


def test_the_reserve_marine_band_is_measured_from_the_gulf_not_from_any_water():
    """Sentinel-2 resolves 239 detached inland water bodies here, the Tala Bay marina among them.

    One of the gazetted landward vertices falls inside that marina. Buffering from any water pixel
    would draw a shoreline around a marina basin. ``decisions.md`` 2026-08-07, eleventh trap.
    """
    src = inspect.getsource(reserve.marine_band)
    assert "ndimage.label" in src and "bincount" in src


# --------------------------------------------------------------------------------------
# The null
# --------------------------------------------------------------------------------------

def test_gate_f3_margin_is_the_registered_two_not_the_achieved_seven_point_nine():
    """The brief points at Gate D1's 7.9x. That was D1's *achieved* ratio; its bar was 2x.

    Setting a threshold from a previous result is the move the standing rules forbid.
    """
    assert gate_f3.MARGIN == 2.0


def test_gate_f4_refuses_to_report_a_change_product_when_f3_fails():
    """F4 is conditional on F3 passing, in the brief and in the registration.

    F3 failed at 0.94x, so the only thing F4 may emit is a null plus a detection limit. This
    guards the branch that enforces it.
    """
    src = inspect.getsource(gate_f4.report)
    assert 'f3["verdict"] != "FAIL"' in src
    assert "NOT A CHANGE PRODUCT" in inspect.getsource(gate_f4).upper()


def test_the_spatial_structure_check_cannot_promote_a_null_to_a_finding():
    """Check 1 came back CLUSTERED, which is exactly the shape of a post-hoc reversal.

    Spatially correlated noise produces patches. The module must say so where the verdict is
    printed, not only in a docstring, because the printed page is what gets quoted.
    """
    src = inspect.getsource(gate_f4.report)
    assert "Clustered is NOT the same as real" in src


def test_tide_is_reported_as_phase_and_never_as_height():
    """No free tide model covers these dates. M2 phase needs none — it is astronomy.

    Phase must stay in [0, 1) cycles and must never be dressed up as an amplitude.
    """
    import pandas as pd

    vals = [scenes.m2_phase(pd.Timestamp(f"2020-01-{d:02d} 08:23:00")) for d in range(1, 28)]
    assert all(0.0 <= v < 1.0 for v in vals)
    src = inspect.getsource(scenes.m2_phase)
    assert "metre" not in src.lower() and "amplitude" in src.lower()


# --------------------------------------------------------------------------------------
# The data traps
# --------------------------------------------------------------------------------------

def test_the_atl24_absence_was_checked_on_the_largest_granule_not_only_the_smallest():
    """Picking granules smallest-first is the cheap way to probe, and it biases towards empty.

    An absence of coverage established only on the smallest files is a sampling choice wearing a
    finding's clothes.
    """
    src = inspect.getsource(atl24.report)
    assert "min(gs" in src and "max(gs" in src


def test_gate_f2_verdict_does_not_depend_on_the_unregistered_atmospheric_gate():
    """The AC filter was added after seeing the first pass, so it must be shown not to matter.

    Measured: 29.7% with it on, 29.6% with it off, PASS either way. The module must retain the
    switch that lets a reader reproduce both.
    """
    assert "ac_min" in inspect.signature(scenes.build).parameters
    assert "ac_min" in inspect.signature(gate_f2.run).parameters

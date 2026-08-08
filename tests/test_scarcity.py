"""Guards for the scarcity test — the ones that protect against silent wrongness.

The expensive failures in this analysis are not crashes. They are a hemisphere mapping that
inverts a third of the table, a rule that reads the correlations it is supposed to be blind to,
and an empty profile that comes back looking like a measurement. Each gets a test.
"""

from __future__ import annotations

import ast
import os

import numpy as np
import pytest

from aqaba_chl.scarcity import basins as B
from aqaba_chl.scarcity import classify as C
from aqaba_chl.scarcity import woa

SRC = os.path.dirname(os.path.abspath(B.__file__))


def _imports(module_filename: str) -> set[str]:
    """Every module name imported by a source file, relative or absolute."""
    with open(os.path.join(SRC, module_filename)) as fh:
        tree = ast.parse(fh.read())
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.add(node.module or "")
            names.update(a.name for a in node.names)
    return names


# --------------------------------------------------------------------------------------
# The blindness separation
# --------------------------------------------------------------------------------------

def test_classify_cannot_see_the_correlations():
    """Section 4 requires the regime rule to be applied blind.

    A previous result in this project was killed by an unpriced post-hoc threshold search.
    This test is what makes repeating it require deliberate effort rather than forgetfulness.
    """
    assert "correlations" not in _imports("classify.py")


def test_build_writes_the_call_without_the_correlations():
    """The covariate builder joins nothing to ``r`` either — that happens downstream."""
    assert "correlations" not in _imports("build.py")


# --------------------------------------------------------------------------------------
# Hemisphere handling — the bug that has already bitten this project twice
# --------------------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("basin", "hemi", "winter_period", "winter_months"),
    [
        ("Aqaba", "N", B.WOA_WINTER_JFM, (1, 2, 3)),
        ("Labrador_Sea", "N", B.WOA_WINTER_JFM, (1, 2, 3)),
        ("Peru_Humboldt", "S", B.WOA_SUMMER_JAS, (7, 8, 9)),
        ("GreatBarrierReef", "S", B.WOA_SUMMER_JAS, (7, 8, 9)),
        ("SouthernOcean_Atlantic", "S", B.WOA_SUMMER_JAS, (7, 8, 9)),
    ],
)
def test_local_winter_is_hemisphere_corrected(basin, hemi, winter_period, winter_months):
    assert B.hemisphere(basin) == hemi
    assert B.local_winter_period(basin) == winter_period
    assert B.local_winter_months(basin) == winter_months
    assert B.local_summer_period(basin) != B.local_winter_period(basin)


def test_southern_basins_exist_so_the_mapping_is_exercised():
    """A hemisphere test over an all-northern set proves nothing."""
    assert sum(B.hemisphere(n) == "S" for n in B.RESOLVED) >= 3


# --------------------------------------------------------------------------------------
# The registry
# --------------------------------------------------------------------------------------

def test_twenty_three_basins_from_two_registries():
    assert len(B.ALL) == 23
    assert len(B.RESOLVED) == 19          # aqaba_chl.regions
    assert len(B.EXTERNAL) == 4           # Khaled's polar expansion
    assert all(B.is_resolved(n) for n in B.ALL)


def test_box_provenance_is_recorded_per_basin():
    """Which registry a geometry came from must survive into the output, not be folded away."""
    assert B.box_source("Labrador_Sea") == "aqaba_chl.regions"
    assert B.box_source("GulfOfAlaska") == "khaled_registry_2026-08-05"


def test_no_basin_box_crosses_the_dateline():
    """``lon_min > lon_max`` would make every ``slice()`` in this package silently return
    nothing or the complement. SouthernOcean_Pacific (-170..-160) is the near miss."""
    for n in B.ALL:
        b = B.box(n)
        assert b["lon_min"] < b["lon_max"], n
        assert b["lat_min"] < b["lat_max"], n


def test_unknown_basins_refuse_to_produce_a_box():
    """Section 1: a wrong box corrupts every downstream number silently. Better to raise."""
    for name in ("Atlantis", "NotABasin"):
        with pytest.raises(KeyError, match="no bounding box"):
            B.box(name)


@pytest.mark.parametrize(
    ("basin", "quoted_lat"),
    [
        ("Ireland_CelticSea", 52.0), ("Scotland_Hebrides", 57.5), ("Labrador_Sea", 57.0),
        ("Bering_Shelf", 58.0), ("Norway_Lofoten", 68.5), ("Barents_Sea", 74.0),
        ("SouthernOcean_Atlantic", -56.0), ("GreatBarrierReef", -18.0),
        ("Peru_Humboldt", -14.0), ("USA_California", 36.0),
        # the four from Khaled's registry, checked against the same session record
        ("GulfOfAlaska", 57.0), ("Okhotsk_Sea", 52.5),
        ("SouthernOcean_Indian", -50.0), ("SouthernOcean_Pacific", -60.0),
    ],
)
def test_centroids_match_the_published_session_record(basin, quoted_lat):
    """The boxes here are the boxes that produced the published correlations.

    The session record quotes a centroid latitude per basin. If a box is ever edited, this
    test fails and the correlation values stop belonging to the geometry.
    """
    assert B.centroid_lat(basin) == pytest.approx(quoted_lat, abs=0.05)


# --------------------------------------------------------------------------------------
# Nutricline — three outcomes that must never collapse into two
# --------------------------------------------------------------------------------------

DEPTHS = np.array([0.0, 50.0, 100.0, 200.0, 800.0])


def test_nutricline_interpolates_between_standard_levels():
    nc = woa.nutricline(DEPTHS, np.array([0.0, 0.0, 2.0, 5.0, 20.0]), 1.0)
    assert nc.status == "found"
    assert nc.depth_m == pytest.approx(75.0)


def test_replete_surface_is_not_a_nutricline_at_zero():
    """HNLC: section 3.1 forbids assigning 0, because that inverts the class."""
    nc = woa.nutricline(DEPTHS, np.array([25.0, 25.0, 26.0, 27.0, 30.0]), 1.0)
    assert nc.status == "replete_surface"
    assert nc.depth_m is None
    assert nc.undefined is True


def test_below_profile_is_not_the_same_as_replete_surface():
    """An ultra-oligotrophic basin and an HNLC one are opposite regimes."""
    nc = woa.nutricline(DEPTHS, np.array([0.0, 0.05, 0.1, 0.2, 0.4]), 1.0)
    assert nc.status == "below_profile"
    assert nc.undefined is False        # must NOT trigger rule 1


def test_empty_profile_is_no_data_not_a_deep_nutricline():
    """Aqaba: 2 cells, both empty. The first version returned ``below_profile`` here, which
    became a measured-looking mixing gap of -716 m for a basin with no measurements."""
    nc = woa.nutricline(DEPTHS, np.full(5, np.nan), 1.0)
    assert nc.status == "no_data"
    assert nc.undefined is False


# --------------------------------------------------------------------------------------
# The rule itself
# --------------------------------------------------------------------------------------

def test_rule_order_is_first_match_wins():
    """A basin satisfying both rule 1 and rule 2 must take rule 1 — that ordering is what
    diverts 12 of 19 basins, and it is the documented defect, not an accident."""
    call = C.classify(
        nutricline_undefined=True, no3_surface_winter=9.0,
        no3_surface_summer=0.1, mixing_gap=500.0,
    )
    assert call.regime == "supply_from_above"
    assert call.rule_triggered.startswith("1:")


def test_missing_nutrient_data_yields_no_call():
    call = C.classify(
        nutricline_undefined=False, no3_surface_winter=float("nan"),
        no3_surface_summer=float("nan"), mixing_gap=None,
    )
    assert call.regime == "ambiguous"
    assert call.predicted_sign == 0


def test_season_fixed_variant_differs_only_in_the_repleteness_field():
    kw = {"nutricline_undefined": False, "no3_surface_winter": 8.0,
          "no3_surface_summer": 0.2, "mixing_gap": -50.0}
    assert C.classify(**kw).regime == "supply_from_above"
    assert C.classify(**kw, variant=C.RULE_SEASON_FIXED).regime == "supply_from_below_weak"

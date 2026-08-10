"""The mask-resolution experiment, and the edge-clamp that made it look irreproducible.

⚠⚠ **THE BUG THIS FILE EXISTS FOR.** ``water.classify`` returns three arrays and
``mask_resolution_experiment`` read two of them. The third, ``inside_fine_footprint``, marks the
records the 20 m S2 composite actually covers — and the selection uses ``method="nearest"``, so a
record outside that footprint is **clamped to the nearest edge cell** and handed that cell's
verdict. It does not come back NaN. It comes back wrong, and plausible.

Measured on the real record set, 2026-08-10:

```text
  including the 2,110 outside points   fine mask 91.6% water, 1,283 species
  restricted to where both masks see   fine mask 93.1% water, 1,057 species
```

A 226-species swing, produced entirely by edge-clamping. It is also why the published figures were
briefly and wrongly declared an irreproducible snapshot: a rerun silently compared a **different
population** from the one they came from, so the numbers moved for a reason nobody could find by
filtering record fields.

⚠ These tests use injected masks, so they run without the gitignored ETOPO and S2 composites.
"""

from __future__ import annotations

from unittest import mock

import numpy as np
import pytest

from aqaba_chl.sources import water


def _records(n: int) -> list[dict]:
    """``n`` occurrences, each a distinct species so counts and record indices line up."""
    return [{"decimalLongitude": 35.0, "decimalLatitude": 29.4,
             "species": f"sp{i}", "class": "Teleostei"} for i in range(n)]


def _masks(n: int, *, outside: int, outside_says_water: bool):
    """Coarse/fine/footprint arrays where the last ``outside`` records are out of footprint."""
    inside = np.ones(n, bool)
    inside[n - outside:] = False
    fine = np.zeros(n, bool)
    fine[: n - outside] = True              # every in-footprint record is water at 20 m
    coarse = np.zeros(n, bool)
    coarse[: (n - outside) // 2] = True     # the coarse mask keeps half of them
    if outside_says_water:
        fine[n - outside:] = True           # the edge clamp calls the outside points water
    return {"coarse_water": coarse, "fine_water": fine, "inside_fine_footprint": inside}


def test_records_outside_the_fine_footprint_are_excluded_from_the_comparison():
    """⚠ The comparison is *identical records under both masks*, so it is only defined where both
    masks have an opinion. Out-of-footprint records are not a sample of anything."""
    n, outside = 100, 20
    with mock.patch.object(water, "classify",
                           return_value=_masks(n, outside=outside, outside_says_water=True)):
        e = water.mask_resolution_experiment(_records(n))
    assert e["n"] == n - outside, "out-of-footprint records were counted in the comparison"
    assert e["n_outside_fine_footprint"] == outside, "the exclusion was not reported"
    assert e["fine_water_frac"] == pytest.approx(1.0), (
        "every in-footprint record is water at 20 m; the fraction must not be diluted by records "
        "the fine mask never saw")


def test_the_edge_clamp_moves_the_answer_and_the_fix_removes_it():
    """The regression itself: including clamped points changes both the water fraction and the
    species count. If this ever stops differing, the fixture no longer reproduces the bug."""
    n, outside = 100, 20
    masks = _masks(n, outside=outside, outside_says_water=True)
    with mock.patch.object(water, "classify", return_value=masks):
        fixed = water.mask_resolution_experiment(_records(n))
        buggy = water.mask_resolution_experiment(_records(n), whole_box=True)

    assert buggy["n"] == n and fixed["n"] == n - outside
    assert buggy["fine_water_frac"] == pytest.approx(1.0)
    assert buggy["species_fine"] > fixed["species_fine"], (
        "the clamped points added species the fine mask never actually placed in water — this is "
        "the 1,283-vs-1,057 swing in miniature")


def test_a_record_outside_the_footprint_is_never_silently_dropped():
    """⚠ Excluding is right; excluding *quietly* is the failure this project keeps meeting. The
    count has to leave the function, or 'we compared 39,930' reads as 'there were 39,930'."""
    n, outside = 60, 11
    with mock.patch.object(water, "classify",
                           return_value=_masks(n, outside=outside, outside_says_water=False)):
        e = water.mask_resolution_experiment(_records(n))
    assert e["n_outside_fine_footprint"] == outside
    assert e["n"] + e["n_outside_fine_footprint"] == n, (
        "the excluded records must still add up to the box's population")


def test_species_lost_is_reported_as_a_set_difference_as_well_as_a_net():
    """⚠ `nsp(fine) - nsp(coarse)` is a difference of two COUNTS. It equals the number of species
    the coarse mask deletes only when coarse's species are a subset of fine's — and the ETOPO
    polygon is over-inclusive by construction, so it can retain a record the fine mask calls land.
    Both figures are published rather than one being quietly assumed to be the other."""
    n = 40
    inside = np.ones(n, bool)
    fine = np.zeros(n, bool)
    fine[:20] = True
    coarse = np.zeros(n, bool)
    coarse[10:30] = True                    # overlaps fine, and reaches past it
    with mock.patch.object(water, "classify", return_value={
            "coarse_water": coarse, "fine_water": fine, "inside_fine_footprint": inside}):
        e = water.mask_resolution_experiment(_records(n))

    assert e["species_only_in_fine"] == 10, "species present in fine and absent from coarse"
    assert e["species_lost_to_coarseness"] == 0, (
        "the net is zero here because both masks keep 20 species — which is exactly why the net "
        "alone would hide that ten species are deleted")
    assert e["species_only_in_fine"] != e["species_lost_to_coarseness"], (
        "the two figures must be able to differ, or reporting both is theatre")

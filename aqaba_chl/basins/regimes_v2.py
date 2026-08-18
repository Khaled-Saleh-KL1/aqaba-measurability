"""Classification rule v2 — limitation regime from the ANNUAL MINIMUM surface nitrate.

Supersedes the rule in :mod:`aqaba_chl.basins.regimes_v1`, which is retained unchanged so both
versions can be published side by side. The revision and its justification are recorded in
``reports/rule_amendment_v2_2026-08-05.md``, written before this module was applied.

WHY v1 WAS WRONG
----------------
v1 clause 1 read ``no3_surface_winter >= 5 -> iron_hnlc``. That is inverted. High WINTER
surface nitrate is the signature of a basin that mixes nutrients up in winter -- the
supply-from-below case, the opposite of what the clause meant to catch. HNLC means failure
to draw down during the GROWING SEASON. Under v1, Ireland (7.16 winter -> 0.65 summer),
Scotland (7.67 -> 1.08), North Sea (7.24 -> 0.61) and Norway (10.12 -> 0.59) were all called
iron_hnlc while exhausting their nitrate every summer.

The winter/summer framing was itself unsound: Oman runs 0.692 in winter to 8.416 in summer
because the southwest monsoon upwells in JJA, so any winter-versus-summer contrast has the
seasonal sign backwards for every upwelling system in the set. v2 removes the season framing
rather than patching it.

THE RULE
--------
    no3_surface_min = min(surface nitrate) across ALL TWELVE monthly fields

    1. no3_surface_min >= 2.0        -> supply_from_above   (predicted POSITIVE)
    2. no3_surface_min <  1.0        -> supply_from_below   (predicted NEGATIVE)
    3. 1.0 <= no3_surface_min < 2.0  -> ambiguous           (no prediction)

    within class 2:  mixing_gap = mld_winter_max - nitracline_depth
                     > 0  -> strong negative expected
                     <= 0 -> weak negative expected

Taking the annual MINIMUM asks only whether the basin ever exhausts macronutrients, without
caring which month it happens in, so a monsoon upwelling system and a stratified shelf sea
are treated on the same footing.

Sea ice is NOT part of classification in v2. It is an observability property, not a
limitation regime, and in v1 it blocked the canonical HNLC basin in the whole set
(SouthernOcean_Atlantic, 24.67 -> 24.49) from being labelled as such. It now appears only in
the data-quality flag. The ``light`` class is also gone: no basin approached v1's 60% PAR
threshold, and that nothing qualifies is itself the reportable result.
"""

from __future__ import annotations

import numpy as np

#: Class 1 boundary: at or above this the basin never exhausts macronutrients.
NO3_SUPPLY_ABOVE = 2.0      # umol/kg
#: Class 2 boundary: below this the basin runs out.
NO3_SUPPLY_BELOW = 1.0      # umol/kg
#: Nitracline definition. Deliberately the SAME number as NO3_SUPPLY_ABOVE so that the
#: sub-split introduces no new threshold into the rule.
NITRACLINE_NO3 = 2.0        # umol/kg

CLASS_ABOVE = "supply_from_above"
CLASS_BELOW = "supply_from_below"
CLASS_AMBIG = "ambiguous"
CLASS_UNCLASS = "unclassifiable"


def nitracline_depth(profile_no3, depths) -> float:
    """Shallowest standard level whose annual-mean nitrate reaches NITRACLINE_NO3.

    NaN when the profile never reaches the threshold at any depth -- a basin with no
    nitrate reservoir within reach has no nitracline, and inventing one by extrapolation
    would fabricate the very quantity the sub-split turns on.
    """
    p = np.asarray(profile_no3, dtype=float)
    d = np.asarray(depths, dtype=float)
    ok = np.isfinite(p)
    if not ok.any():
        return np.nan
    hit = np.where(ok & (p >= NITRACLINE_NO3))[0]
    if hit.size == 0:
        return np.nan
    return float(d[hit[0]])


def classify_v2(no3_min, mld_winter_max=None, nitracline=None, unclassifiable=False):
    """Apply rule v2. Returns (regime_call, rule_triggered, predicted_sign, mixing_gap).

    ``unclassifiable`` short-circuits everything: a basin the source grids cannot resolve is
    excluded rather than given a call the data cannot support.
    """
    if unclassifiable:
        return CLASS_UNCLASS, "excluded_unresolvable_by_source_grids", "", np.nan

    if no3_min is None or not np.isfinite(no3_min):
        return CLASS_AMBIG, "no_surface_nitrate", "", np.nan

    gap = np.nan
    if mld_winter_max is not None and nitracline is not None \
            and np.isfinite(mld_winter_max) and np.isfinite(nitracline):
        gap = float(mld_winter_max - nitracline)

    if no3_min >= NO3_SUPPLY_ABOVE:
        return CLASS_ABOVE, "clause1_no3_min>=2.0", "positive", gap

    if no3_min < NO3_SUPPLY_BELOW:
        if np.isfinite(gap):
            strength = "strong" if gap > 0 else "weak"
            return CLASS_BELOW, f"clause2_no3_min<1.0_mixing_gap_{strength}", \
                f"negative_{strength}", gap
        return CLASS_BELOW, "clause2_no3_min<1.0_gap_unknown", "negative", gap

    return CLASS_AMBIG, "clause3_1.0<=no3_min<2.0", "", gap


#: Shelf-fraction cut for the open-ocean sensitivity. Shelf seas run on tidal mixing and
#: benthic regeneration rather than the stratification-nutrient coupling under test, so they
#: are separable rather than silently pooled.
OPEN_OCEAN_SHELF_MAX = 0.30

"""The regime rule of section 4, applied mechanically.

⚠ **This module must never import** :mod:`aqaba_chl.scarcity.correlations`. The rule is
pre-specified and applied blind; joining to ``r`` happens downstream, after this has run and
its output is on disk. A previous result in this project was killed by an unpriced post-hoc
threshold search, and the point of the separation is that repeating that mistake requires
deliberately defeating a test rather than merely forgetting.

THE RULE, VERBATIM FROM THE WORK ORDER, FIRST MATCH WINS
--------------------------------------------------------
1. ``nutricline_undefined`` OR ``no3_surface_winter >= 5``  -> ``supply_from_above``  (positive)
2. ``mixing_gap > 0``                                       -> ``supply_from_below``  (negative)
3. ``mixing_gap <= 0`` AND ``no3_surface_summer < 1``       -> ``supply_from_below_weak``
                                                               (negative, small |r|)
4. otherwise                                                -> ``ambiguous``          (no call)

:data:`RULE_AS_WRITTEN` is that, unmodified, and it is the pre-registered primary result
whatever else is computed. :data:`RULE_SEASON_FIXED` is a variant that differs in one respect,
documented in ``docs/classification_rule.md`` and never substituted for the primary silently.
Both are reported.
"""

from __future__ import annotations

from dataclasses import dataclass

#: Section 4 thresholds. Provisional per the work order, and unchanged from it.
NO3_REPLETE_WINTER = 5.0
NO3_DRAWDOWN_SUMMER = 1.0
REDFIELD_N_P = 16.0

RULE_AS_WRITTEN = "as_written"
RULE_SEASON_FIXED = "season_fixed"

PREDICTED_SIGN = {
    "supply_from_above": +1,
    "supply_from_below": -1,
    "supply_from_below_weak": -1,
    "ambiguous": 0,
}


@dataclass
class Call:
    regime: str
    rule_triggered: str
    predicted_sign: int
    note: str = ""


def classify(
    *,
    nutricline_undefined: bool,
    no3_surface_winter: float,
    no3_surface_summer: float,
    mixing_gap: float | None,
    variant: str = RULE_AS_WRITTEN,
) -> Call:
    """Apply the regime rule to one basin's covariates.

    ``variant=RULE_SEASON_FIXED`` changes exactly one thing: rule 1's repleteness test reads
    the LOCAL SUMMER surface nitrate instead of the local winter one. The reasoning is in
    ``docs/classification_rule.md``; in one line, section 3.1 defines the edge case as
    "permanently nutrient-replete", and a basin replete in winter alone is not permanently
    replete — it is a basin whose winter mixing resupplied it, which is the definition of
    supply from below. Nothing else differs, and the primary result remains the rule as
    written.
    """
    import math

    if any(math.isnan(x) for x in (no3_surface_winter, no3_surface_summer)):
        return Call("ambiguous", "no_data", 0, "no WOA nutrient coverage in the box")

    replete = no3_surface_summer if variant == RULE_SEASON_FIXED else no3_surface_winter
    replete_field = "no3_surface_summer" if variant == RULE_SEASON_FIXED else "no3_surface_winter"

    if nutricline_undefined:
        return Call("supply_from_above", "1:nutricline_undefined", +1)
    if replete >= NO3_REPLETE_WINTER:
        return Call("supply_from_above", f"1:{replete_field}>={NO3_REPLETE_WINTER}", +1)
    if mixing_gap is None:
        return Call("ambiguous", "no_mixing_gap", 0, "MLD or nutricline unavailable")
    if mixing_gap > 0:
        return Call("supply_from_below", "2:mixing_gap>0", -1)
    if no3_surface_summer < NO3_DRAWDOWN_SUMMER:
        return Call("supply_from_below_weak", "3:gap<=0 & summer drawdown", -1)
    return Call("ambiguous", "4:otherwise", 0)


def np_ratio(no3: float, po4: float) -> float:
    """Winter N:P against Redfield 16:1 — separates N- from P-limitation inside the
    ``supply_from_below`` class. The northern Red Sea is documented P-limited in summer, so
    that subclass is expected to be non-empty."""
    return float("nan") if not po4 else no3 / po4

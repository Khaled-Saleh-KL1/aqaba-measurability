"""The existing temperature-chlorophyll correlations, kept deliberately quarantined.

⚠ **Nothing in the classification path may import this module.** Section 4 of the work order
requires the regime rule to be applied blind, because a previous result in this project died
of an unpriced post-hoc threshold search. ``test_scarcity_blindness.py`` asserts that
:mod:`aqaba_chl.scarcity.classify` does not reach this file, so the separation survives
refactoring by someone who does not know why it is there.

TWO CONVENTIONS, AND THE WORK-ORDER TABLE MIXES THEM
----------------------------------------------------
The session record contains two different statistics both called "r", and the table in
``docs/briefs/scarcity-hypothesis-workorder.md`` section 1 draws from both. They are not comparable
and the difference is not small:

    MONTH_SELECTED   best-of-twelve monthly between-year correlations, per basin. This is a
                     search over twelve tests reported with the p-value of one. Aqaba's
                     headline -0.745 is this statistic, and it is the value that FAILED
                     permutation testing (p 0.0035 -> 0.115).
    POOLED           all-month between-year correlation. Selects nothing, so it needs no
                     permutation correction. Aqaba is -0.302 here.

The gap is not a rounding difference. Norway is +0.646 month-selected and **+0.100** pooled,
with a bootstrap sign stability of 60% — a coin flip presented as the strongest positive in
the table. Ireland changes sign outright: -0.507 month-selected, +0.449 pooled.

**POOLED is canonical for this analysis.** It is the statistic the 23-basin latitude test used,
so it is the one the +0.394 Spearman benchmark in section 5.3 was computed against; comparing
a scarcity sort built on one convention with a latitude sort built on the other would be
meaningless. Every row below is tagged with which it is.

WHAT IS RECOVERABLE AND WHAT IS NOT
-----------------------------------
Eighteen pooled values are quoted numerically in the session record. Five are not: Barents,
Great Barrier Reef, and the three Southern Ocean sectors. Their SIGNS are still recoverable,
because the record prints the full sign sequence sorted by latitude:

    + - + - - - - - - - - - - + - - + - + - + + +

Sorting all 23 basins by centroid latitude reproduces that string exactly, and every one of
the eighteen known signs lands in the right place — which both decodes the missing five and
independently confirms the latitude ordering. Signs are recorded below as ``sign_only``.

⚠ A sign is not a magnitude, and section 3.2 — the magnitude test, "where nearly all your
statistical power is" — cannot use these five. They are five of the eight high-latitude
basins. Re-derive all 23 pooled values from one code path before running section 5.2.
"""

from __future__ import annotations

#: Pooled all-month between-year r. The canonical convention. ``None`` where only a sign is
#: recoverable — never fill these in from the month-selected column.
POOLED: dict[str, float | None] = {
    "Oman_ArabianSea": -0.782,
    "UAE_ArabianGulf": -0.656,
    "Labrador_Sea": -0.618,
    "Djibouti_GulfAden": -0.505,
    "Egypt_RedSea": -0.475,
    "USA_GulfOfMaine": -0.474,
    "USA_California": -0.434,
    "Aqaba": -0.302,
    "Peru_Humboldt": -0.242,
    "Baltic_Proper": -0.196,
    "Okhotsk_Sea": -0.192,
    "Saudi_RedSea": -0.147,
    "NorthSea_Dogger": -0.070,
    "Norway_Lofoten": +0.100,
    "Scotland_Hebrides": +0.376,
    "Ireland_CelticSea": +0.449,
    "Bering_Shelf": +0.524,
    "GulfOfAlaska": +0.613,
    # --- magnitude never written down; sign decoded from the latitude-sorted sign sequence
    "Barents_Sea": None,
    "GreatBarrierReef": None,
    "SouthernOcean_Atlantic": None,
    "SouthernOcean_Indian": None,
    "SouthernOcean_Pacific": None,
}

#: Sign of the pooled r for all 23, including the five with no magnitude on record.
SIGN: dict[str, int] = {
    "SouthernOcean_Pacific": +1,
    "SouthernOcean_Atlantic": -1,
    "SouthernOcean_Indian": +1,
    "GreatBarrierReef": -1,
    "Peru_Humboldt": -1,
    "Djibouti_GulfAden": -1,
    "Oman_ArabianSea": -1,
    "Saudi_RedSea": -1,
    "UAE_ArabianGulf": -1,
    "Egypt_RedSea": -1,
    "Aqaba": -1,
    "USA_California": -1,
    "USA_GulfOfMaine": -1,
    "Ireland_CelticSea": +1,
    "Okhotsk_Sea": -1,
    "NorthSea_Dogger": -1,
    "GulfOfAlaska": +1,
    "Labrador_Sea": -1,
    "Scotland_Hebrides": +1,
    "Baltic_Proper": -1,
    "Bering_Shelf": +1,
    "Norway_Lofoten": +1,
    "Barents_Sea": +1,
}

#: Best-of-twelve monthly r, with the winning month. Recorded ONLY so that a value met
#: elsewhere can be identified as this statistic rather than mistaken for POOLED. Do not
#: analyse these.
MONTH_SELECTED: dict[str, tuple[float, str]] = {
    "Peru_Humboldt": (-0.950, "Oct"),
    "Egypt_RedSea": (-0.935, "Mar"),
    "UAE_ArabianGulf": (-0.886, "Nov"),
    "Oman_ArabianSea": (-0.838, "Oct"),
    "Aqaba": (-0.745, "Mar"),
    "Djibouti_GulfAden": (-0.658, "Nov"),
    "USA_GulfOfMaine": (-0.656, "Jun"),
    "Norway_Lofoten": (+0.646, "May"),
    "Scotland_Hebrides": (+0.623, "Aug"),
    "USA_California": (-0.605, "Mar"),
    "Ireland_CelticSea": (-0.507, "Feb"),
    "Saudi_RedSea": (+0.381, "Aug"),
}

#: Bootstrap sign stability over 1000 year-resamples, where the record reports it. Section 5.1
#: must weight by this: a sign that holds 60% of the time is not an observation of a sign.
SIGN_STABILITY: dict[str, float] = {
    "Oman_ArabianSea": 0.99,
    "Egypt_RedSea": 0.97,
    "USA_California": 0.94,
    "Ireland_CelticSea": 0.90,
    "Aqaba": 0.86,
    "Scotland_Hebrides": 0.80,
    "Norway_Lofoten": 0.60,
}

#: The benchmark section 5.3 must beat: Spearman of pooled r against centroid latitude over all
#: 23 basins. The hypothesis fails if ``mixing_gap`` does not sort better than this.
LATITUDE_BENCHMARK_SPEARMAN = 0.394
LATITUDE_BENCHMARK_P = 0.063

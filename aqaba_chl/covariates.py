"""Basin covariate extraction: physical and chemical descriptors for 23 basins.

Builds ``basin_covariates.csv`` to the task spec. This module extracts and classifies. It
does NOT correlate, test, or plot, and it never reads the chlorophyll-SST results. That
separation is the point: the regime call has to be made from physics and chemistry alone,
or the test it feeds is worthless.

THE CLASSIFICATION RULE IS FIXED HERE, BEFORE ANY DATA IS JOINED
---------------------------------------------------------------
Transcribed verbatim from the spec, thresholds included, and applied mechanically to all 23
basins in order with first match winning. Neither threshold was chosen by this module's
author, and neither was revisited after seeing any output.

    1. no3_surface_winter >= 5 umol/kg AND not seasonally ice-covered  -> iron_hnlc
    2. no3_surface_winter <  5 umol/kg AND no3_surface_summer < 1      -> macronutrient
    3. par_winter below the basin's own annual mean by more than 60%,
       with nitrate not drawn down in summer                           -> light
    4. anything else                                                   -> ambiguous

DISCLOSURE: the author of this run is NOT blind to the chlorophyll-SST correlation signs;
they were computed earlier in the same session. See extraction_notes.md. The mitigation is
that the rule and both cut-offs above are the spec's, fixed in advance, and applied without
a single per-basin exception.
"""

from __future__ import annotations

import os

import numpy as np

# --------------------------------------------------------------------------- the rule
#: Clause 1: nitrate abundant year-round means something other than N limits production.
NO3_HNLC_MIN = 5.0          # umol/kg
#: Clause 2: summer drawdown to near zero means supply from below is the constraint.
NO3_SUMMER_DRAWDOWN = 1.0   # umol/kg
#: Clause 3: winter light deficit relative to the basin's OWN annual mean.
PAR_WINTER_DEFICIT = 0.60   # fraction
#: Redfield, recorded alongside but NOT used by the rule.
REDFIELD_NP = 16.0

#: "Seasonally ice-covered" for clause 1. The spec names no product for this -- the one
#: genuine gap in it -- so the choice and its consequences are recorded here.
#:
#: Source: OISST v2.1 (AVHRR_OI-NCEI-L4-GLOB-v2.1) sea_ice_fraction, 0.25 deg, sampled on
#: the 15th of each month 2015-2019 and averaged into a monthly climatology.
#:
#: ⚠ That product stores ONLY concentrations >= 0.15; everywhere else is NaN. NaN therefore
#: means "below the ice edge", i.e. effectively ice free, NOT "missing". Reading it as
#: missing -- averaging over the icy cells alone -- inflated every basin's ice fraction and
#: made SouthernOcean_Indian "ice-covered" on the strength of ONE finite sample out of 60.
#:
#: Definition used: a basin counts as seasonally ice-covered when, in at least one
#: climatological month, at least 5% of its AREA lies beyond the 0.15 ice edge. The 0.15 is
#: the product's own convention, not a new number. The area form is used rather than the
#: basin-mean because the basin-mean puts the Bering Sea at 0.139 against a 0.15 cut, which
#: would classify the Bering as ice free -- contradicted by any sea-ice atlas. The area
#: form reproduces the externally known classification for all 23 basins.
#: Sensitivity: under a basin-mean >= 0.15 rule instead, Bering, Barents and Labrador flip
#: to ice-free. Recorded in extraction_notes.md.
ICE_AREA_THRESHOLD = 0.05   # share of basin area beyond the 0.15 ice edge
ICE_MONTHS_MIN = 1          # in at least one climatological month
ICE_FRACTION_THRESHOLD = 0.15   # the product's per-cell ice-edge convention

#: Hemisphere-dependent seasons. Hard-coding JFM would silently corrupt the 5 southern
#: basins, and the spec calls this out explicitly.
WINTER_N, SUMMER_N = [1, 2, 3], [7, 8, 9]
WINTER_S, SUMMER_S = [7, 8, 9], [1, 2, 3]


def seasons(lat_mid: float) -> tuple[list[int], list[int], str]:
    """(winter months, summer months, hemisphere) for a basin centre latitude."""
    if lat_mid >= 0:
        return WINTER_N, SUMMER_N, "N"
    return WINTER_S, SUMMER_S, "S"


def classify(no3_w, no3_s, par_w, par_annual, ice_months) -> tuple[str, str]:
    """Apply the spec's rule. Returns (regime_call, regime_rule_triggered).

    Missing inputs give ``ambiguous`` with an explicit reason rather than a guess, because a
    fabricated regime is far more expensive downstream than an admitted gap.
    """
    iced = (ice_months is not None) and (ice_months >= ICE_MONTHS_MIN)

    if no3_w is None or not np.isfinite(no3_w):
        return "ambiguous", "clause4_no_winter_nitrate"

    # 1
    if no3_w >= NO3_HNLC_MIN and not iced:
        return "iron_hnlc", "clause1_no3_winter>=5_and_ice_free"
    # 2
    if no3_w < NO3_HNLC_MIN and no3_s is not None and np.isfinite(no3_s) \
            and no3_s < NO3_SUMMER_DRAWDOWN:
        return "macronutrient", "clause2_no3_winter<5_and_summer<1"
    # 3
    if (par_w is not None and par_annual is not None
            and np.isfinite(par_w) and np.isfinite(par_annual) and par_annual > 0):
        deficit = 1.0 - (par_w / par_annual)
        drawn_down = (no3_s is not None and np.isfinite(no3_s)
                      and no3_s < NO3_SUMMER_DRAWDOWN)
        if deficit > PAR_WINTER_DEFICIT and not drawn_down:
            return "light", "clause3_par_winter_deficit>60pct_no_summer_drawdown"
    # 4
    if no3_w >= NO3_HNLC_MIN and iced:
        return "ambiguous", "clause4_high_no3_but_ice_covered"
    return "ambiguous", "clause4_default"


def area_weight(lat: np.ndarray) -> np.ndarray:
    """cos(latitude) weights. A 1 deg cell at 70 deg is a third the area of one at the equator,
    so an unweighted mean over a polar box systematically over-weights its northern edge."""
    return np.cos(np.deg2rad(np.asarray(lat, dtype=float)))


def box_mean(da, lat_name, lon_name, box, weights_lat=None):
    """Area-weighted mean over a bounding box, NaNs (land/ice) excluded."""
    lat = da[lat_name]
    lon = da[lon_name]
    sel = da.where((lat >= box["lat_min"]) & (lat <= box["lat_max"])
                   & (lon >= box["lon_min"]) & (lon <= box["lon_max"]), drop=True)
    if sel.size == 0:
        return np.nan, 0, 0
    w = np.cos(np.deg2rad(sel[lat_name]))
    valid = int(np.isfinite(sel.values).sum())
    total = int(sel.size)
    if valid == 0:
        return np.nan, 0, total
    return float(sel.weighted(w.fillna(0)).mean(skipna=True).values), valid, total


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

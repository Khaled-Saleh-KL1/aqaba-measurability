"""Chlorophyll nowcast and anomaly alarm for the northern Gulf of Aqaba.

**This is a nowcast, not a forecast, and the distinction is measured rather than modest.**

``reports/cross_region_analysis.md`` and ``docs/scarcity/results.md`` between them close the
door on predicting chlorophyll from temperature: no basin has a within-year SST-chl correlation
above 0.22, the between-year relationship fails permutation testing, and at daily scale in this
basin the SST anomaly carries |r| <= 0.09 against the chlorophyll anomaly at every horizon from
1 to 30 days. So this module does not use SST as a predictor at all.

⚠ **THIS IS NOT A FORECAST SYSTEM, AND THE SKILL NUMBERS SAY SO.** Scored leave-today-out
against a leave-one-year-out climatology as the reference forecast — the only honest way to
ask "does this beat the seasonal average?" — the decomposition at lead 1 is::

    basis              n     skill vs climatology   R2 forecast   R2 climatology
    climatology-only  337           +0.000              0.665          0.665
    persistence       804           +0.175              0.745          0.691
    ALL SCORED DAYS  1141           +0.123              0.723          0.684

⚠ ``n`` there counts **scored days**, not calendar days, and the two tables below are not the
same table. A scored day is one with a withheld observation to check against, so no row of it can
be an ``observation`` — grading a measurement against itself is circular. The calendar-day census
is separate, further down, and confusing the two is how this project ended up with two
incompatible basis splits in circulation.

**Overall skill over the seasonal average is +0.084**, not the +0.123 above. The one tunable in
this module (``PERSISTENCE_MAX_AGE_D``) was searched over six values; +0.123 is what you get when
that search sees every year, and +0.084 is what survives when the cap is chosen on the other
years and then scored on the held-out one. **The 0.039 between them is the selection bias, and the
smaller number is the real one.** Permutation test with the search rebuilt inside each of 2,000
shuffles: p = 0.0005.

An earlier version of this module reported "R2 = 0.684" as the product's skill; that number is
the climatology's own R2 and says nothing about what the nowcast adds. Do not quote it as skill.

What the product says on a **calendar** day — a different question, and the one a user
experiences::

    31.2%  observation      the satellite saw the basin — a MEASUREMENT, not a forecast
    44.7%  persistence      a short-range forecast, skill +0.12 to +0.33 depending on gap
    24.1%  climatology      nobody has looked recently; seasonal average only

So: a monitoring product with calibrated uncertainty and honest provenance, plus a modest
short-range forecast on somewhat under half of days. The value is in the intervals being
correctly sized (77.7% / 94.6% empirical coverage against nominal 80% / 95% at lead 1) and in
``basis`` never pretending a seasonal average is an observation — not in beating climatology,
which it does only modestly.

⚠ **The binding constraint is blind days, not model skill.** 68.8% of days are not observed at
all, and on MODIS coverage that cannot be improved by any model. Sentinel-3 OLCI at 300 m would
cut the unobserved share to ~12% — **123 more measured days per year** — which is worth far
more here than any forecasting gain. See ``docs/scarcity/results.md`` for why OLCI's accuracy in
this basin is not yet settled.

⚠ Every number above is **regenerated, not remembered**: ``python -m aqaba_chl.verification
--report``. See ``RESULTS.md`` for the run that produced them and ``aqaba_chl/verification.py``
for the scoring rules. Two figures previously carried in this docstring did not survive that
regeneration — see PERSISTENCE_MAX_AGE_D below and the day census above (the split in
circulation was 30.8/23.0/46.2, which no definition in the code reproduces).

THE LIMIT IS THE INSTRUMENT, NOT THE MODEL
------------------------------------------
The chlorophyll anomaly decorrelates with an e-folding time of roughly 2-3 days
(r = 0.69 at 1 day, 0.55 at 3, 0.22 at 7, indistinguishable from zero by 45). MODIS revisits
this basin with a **median gap of 2 days and a mean of 3.2**, and 29.5% of gaps exceed the
decorrelation time outright. The satellite forgets the basin about as fast as the basin forgets
itself, which is why every horizon beyond a few days collapses to climatology. A better model
cannot fix this; a faster sensor can. See :mod:`aqaba_chl.scarcity` for the same argument made
across 23 basins.

⚠ **Never extend the persistence term to make the product look better** — extend it only when a
nested score says so, and stop where the score does. That boundary is measured at
``PERSISTENCE_MAX_AGE_D`` days; past it the honest output is the climatological envelope with
its full width.

⚠ **Days 2-7 ahead carry no skill and this module does not pretend otherwise.** Two measurements,
both leave-one-year-out, one row per scored day::

    lead                    1       2       3       4       5       6       7
    cap in force        +0.123  +0.019  -0.061   0.000   0.000   0.000   0.000
    persistence forced  +0.084  -0.038  -0.154  -0.222  -0.269  -0.349  -0.426

The first row is this module as it ships: past the cap it falls back to climatology, so leads 4-7
are the seasonal average exactly and score 0.000 **by construction, which is not evidence**. The
second row is the evidence — persistence deliberately allowed at every lead, where every horizon
beyond the first is measurably worse than quoting the seasonal average. That satisfies the
brief's kill criterion for the 4-7 day layer.

The mechanism is the two-line table above rather than a modelling failure: the anomaly's memory
is 2-3 days, so past that there is nothing left to carry. Note what the surviving range is and is
not — lead 1 on a day the satellite saw the basin yesterday is **gap-filling, not foresight**.

VALIDATION
----------
The climatology and the percentile envelope are fitted **leave-one-year-out**: the year being
scored never contributes to the harmonics or to the anomaly distribution its percentiles are
read from. Fitting on all years and then reporting percentiles against the same data inflates
every number in the output and is the standard way this kind of product lies.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

import numpy as np
import pandas as pd
import xarray as xr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZARR = os.path.join(ROOT, "data", "processed", "goa_gridded.zarr")

#: Valid ocean-colour pixels before a day's basin mean is trusted. The basin is 5-25 km wide
#: against a 4 km grid, so a day with 2 pixels is a coastline artefact, not a measurement.
MIN_PIXELS = 5

#: Harmonics in the day-of-year climatology. Two captures the spring bloom and the summer
#: minimum; more begins fitting individual years.
N_HARMONICS = 2

#: Persistence is only applied within this many days of the last observation. Past it the
#: anomaly has decorrelated and climatology is strictly better — measured, not assumed.
#:
#: ⚠ **This was 1, and 1 was wrong.** The value is now chosen by nested leave-one-year-out
#: (the cap is picked on the other years, then scored on the held-out one) over the registered
#: set {1,2,3,4,5,7}; 8 of 10 years pick 3 and the other two pick 2. Overall skill rises
#: **+0.062 → +0.084** and the days served by nothing but a seasonal average fall
#: **45.6% → 24.1%**. Permutation test with the search rebuilt inside all 2,000 shuffles:
#: **p = 0.0005**, observed +0.084 against a null of −0.214 ± 0.050 (null max −0.086).
#:
#: Skill by exact gap, lead 1, one row per scored day::
#:
#:     gap 1d  n=294  +0.326      gap 4d  n= 57  -0.255
#:     gap 2d  n=398  +0.117      gap 5d  n=122  -0.011
#:     gap 3d  n=112  +0.124      gap 7d  n= 74  -0.097
#:
#: This **reverses** a claim previously carried in this module — "measured as harmful at 3 days
#: (skill -0.374)". Regenerated at lead 1 with one row per day, gap-3 persistence scores
#: **+0.124 over climatology on 112 days**. The -0.374 figure could not be reproduced by any
#: definition in this code and is retired. Do not restore it without a script that prints it.
#:
#: ⚠ The measurement that still holds is that the cap must exist: gap 4 and beyond is negative
#: or indistinguishable from zero, so raising this further degrades the product.
PERSISTENCE_MAX_AGE_D = 3

ALARM_LEVELS = ((0.98, "extreme-high"), (0.90, "high"), (0.10, "normal"),
                (0.02, "low"), (0.0, "extreme-low"))


@dataclass
class Nowcast:
    """One day's verdict."""

    date: pd.Timestamp
    chl: float | None                 # observed basin mean, mg m-3
    climatology: float                # expected for this day of year
    anomaly_log: float | None         # log-space departure
    percentile: float | None          # where today sits in the LOYO anomaly distribution
    alarm: str
    envelope: tuple[float, float]     # 10th-90th climatological range, mg m-3
    obs_age_d: int | None             # days since the last valid observation
    basis: str                        # observation | olci | persistence | climatology


def _harmonics(doy: np.ndarray, n: int = N_HARMONICS) -> np.ndarray:
    cols = [np.ones(len(doy))]
    for k in range(1, n + 1):
        cols += [np.sin(2 * np.pi * k * doy / 365.25), np.cos(2 * np.pi * k * doy / 365.25)]
    return np.column_stack(cols)


def basin_series(path: str = ZARR, min_pixels: int = MIN_PIXELS) -> pd.Series:
    """Daily basin-mean chlorophyll, NaN on days without enough valid pixels.

    Gaps are left as gaps. ``ingest.gridded`` refuses to interpolate for the same reason: a
    filled day is indistinguishable downstream from an observed one, and the whole point of
    this product is knowing when you last had eyes on the water.
    """
    d = xr.open_zarr(path)
    npix = np.isfinite(d.chlor_a).sum(("lat", "lon"))
    return d.chlor_a.where(npix >= min_pixels).mean(("lat", "lon")).to_series()


def fit_climatology(y: pd.Series) -> np.ndarray:
    """Least-squares harmonic coefficients on log chlorophyll."""
    ok = y.dropna()
    X = _harmonics(ok.index.dayofyear.values)
    beta, *_ = np.linalg.lstsq(X, np.log(ok.values), rcond=None)
    return beta


def predict_climatology(beta: np.ndarray, dates: pd.DatetimeIndex) -> np.ndarray:
    """Expected log chlorophyll for each date."""
    return _harmonics(dates.dayofyear.values) @ beta


def leave_one_year_out(y: pd.Series) -> pd.DataFrame:
    """Anomalies and percentiles with the scored year held out of every fit.

    Returns one row per observed day: the log anomaly, and the percentile of that anomaly
    within the *other* years' anomaly distribution.
    """
    ok = y.dropna()
    years = sorted(ok.index.year.unique())
    out = []
    for yr in years:
        train, test = ok[ok.index.year != yr], ok[ok.index.year == yr]
        if len(train) < 50 or test.empty:
            continue
        beta = fit_climatology(train)
        train_anom = np.log(train.values) - predict_climatology(beta, train.index)
        test_anom = np.log(test.values) - predict_climatology(beta, test.index)
        pct = np.searchsorted(np.sort(train_anom), test_anom) / len(train_anom)
        out.append(pd.DataFrame(
            {"anomaly_log": test_anom, "percentile": pct, "chl": test.values,
             "clim": np.exp(predict_climatology(beta, test.index))},
            index=test.index))
    return pd.concat(out).sort_index() if out else pd.DataFrame()


def _alarm(pct: float | None) -> str:
    if pct is None:
        return "unobserved"
    for thr, label in ALARM_LEVELS:
        if pct >= thr:
            return label
    return "extreme-low"


def nowcast(
    y: pd.Series,
    when: pd.Timestamp | None = None,
    secondary: pd.Series | None = None,
) -> Nowcast:
    """State of the basin on ``when``, using only data available up to that day.

    ``basis`` says which of four things you are being told, and it is the most important field in
    the object — brief rule 7 is that a prediction resting on a seasonal average must say so:

        ``observation``   MODIS saw the basin today
        ``olci``          MODIS did not; OLCI did, and its reading has been corrected onto the
                          MODIS scale. **A weaker measurement, not an equal one** — see below
        ``persistence``   nobody saw it today, but MODIS saw it within PERSISTENCE_MAX_AGE_D days
        ``climatology``   nobody has seen it recently; this is the seasonal expectation only

    ``secondary`` is the bias-corrected OLCI series from :func:`aqaba_chl.olci.correct_to_modis`,
    already in mg m-3 on the MODIS scale. Pass it and the days served by nothing but a seasonal
    average fall from **24.1% to 0.6%**; omit it and behaviour is exactly as before.

    ⚠ **An ``olci`` day is worth less than an ``observation`` day and the object does not hide
    it.** The correction shrinks OLCI's anomaly by a factor of about 0.30, because that is all the
    agreement the two sensors actually have (r = +0.46 on 769 matched days). So an ``olci`` day
    carries roughly a third of an anomaly: measured skill **+0.104** against a MODIS-backed
    persistence day's **+0.260**. Anything reporting these counts must report the two together —
    "77% observed" is a true sentence that misleads if the split is dropped.

    ⚠ **Preference order is MODIS → OLCI → persistence → climatology, and same-day OLCI outranks
    a MODIS reading from yesterday.** That ordering is measured, not assumed — see
    :func:`aqaba_chl.verification.backfill`, which chooses by residual variance rather than by a
    hard-coded rule.

    ⚠⚠ **What OLCI is for is COVERAGE, and the skill claim is not established.** Days served by
    nothing but a seasonal average fall 24.1% -> 0.6%, and that is a count. Pooled skill reads
    +0.088 -> +0.142, but blocked by year it is **6 of 9 years (sign test p = 0.254)** and a
    year-blocked bootstrap gives **+0.054, 95% CI [-0.077, +0.176]** — crossing zero. Two years
    are substantially worse with OLCI (2018 -0.339, 2016 -0.291). **Do not quote +0.142 as an
    accuracy improvement.** ``RESULTS.md`` §2.3 carries the full table; re-test once the backfill
    lengthens the record, which is the cheapest way to settle it.
    """
    when = pd.Timestamp(y.index[-1] if when is None else when)
    hist = y[y.index <= when]
    beta = fit_climatology(hist)

    clim_log = float(predict_climatology(beta, pd.DatetimeIndex([when]))[0])
    anom_hist = np.log(hist.dropna().values) - predict_climatology(beta, hist.dropna().index)
    lo, hi = np.percentile(anom_hist, [10, 90])
    envelope = (float(np.exp(clim_log + lo)), float(np.exp(clim_log + hi)))

    obs = hist.dropna()
    today = hist.get(when, np.nan)
    sec_today = np.nan
    if secondary is not None and when in secondary.index:
        sec_today = secondary.loc[when]

    if np.isfinite(today):
        anom = float(np.log(today) - clim_log)
        basis, age, chl = "observation", 0, float(today)
    elif np.isfinite(sec_today):
        # Already on the MODIS scale and already shrunk, so the anomaly is taken exactly as a
        # MODIS one would be. Doing the shrinkage here instead would apply it twice.
        anom = float(np.log(sec_today) - clim_log)
        basis, age, chl = "olci", 0, float(sec_today)
    elif len(obs) and (when - obs.index[-1]).days <= PERSISTENCE_MAX_AGE_D:
        last = obs.iloc[-1]
        age = (when - obs.index[-1]).days
        anom = float(np.log(last) - predict_climatology(beta, obs.index[-1:])[0])
        basis, chl = "persistence", None
    else:
        age = (when - obs.index[-1]).days if len(obs) else None
        anom, basis, chl = None, "climatology", None

    pct = float((anom_hist < anom).mean()) if anom is not None else None
    return Nowcast(when, chl, float(np.exp(clim_log)), anom, pct, _alarm(pct), envelope,
                   age, basis)

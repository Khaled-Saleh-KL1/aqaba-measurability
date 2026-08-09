"""Chlorophyll nowcast and anomaly alarm for the northern Gulf of Aqaba.

**This is a nowcast, not a forecast, and the distinction is measured rather than modest.**

``reports/cross_region_analysis.md`` and ``docs/scarcity/results.md`` between them close the
door on predicting chlorophyll from temperature: no basin has a within-year SST-chl correlation
above 0.22, the between-year relationship fails permutation testing, and at daily scale in this
basin the SST anomaly carries |r| <= 0.09 against the chlorophyll anomaly at every horizon from
1 to 30 days. So this module does not use SST as a predictor at all.

⚠ **It IS a short-range forecast, and it took a corrected estimator to see that.** Until
2026-08-06 this module reported that everything past day 1 was worthless. That was an artefact of
copying old anomalies forward unchanged; see SHRINKAGE below. Scored leave-today-out
against a leave-one-year-out climatology as the reference forecast — the only honest way to
ask "does this beat the seasonal average?" — the decomposition at lead 1 is::

    basis              n     skill vs climatology   R2 forecast   R2 climatology
    climatology-only   26           +0.000              0.498          0.498
    persistence      2687           +0.274              0.731          0.629
    ALL SCORED DAYS  2713           +0.270              0.728          0.628

⚠ ``n`` there counts **scored days**, not calendar days, and the two tables below are not the
same table. A scored day is one with a withheld observation to check against, so no row of it can
be an ``observation`` — grading a measurement against itself is circular. The calendar-day census
is separate, further down, and confusing the two is how this project ended up with two
incompatible basis splits in circulation.

**Overall skill over the seasonal average is +0.270**, on 24 years and 2,713 scored days.
Year-blocked: **21 of 24 years positive, bootstrap 95% CI [+0.175, +0.352]**, which does not
include zero. Earlier versions of this module reported +0.062 and then +0.123 on a 10-year record
with an unshrunk estimator; both are superseded.

⚠ **+0.270 is the POOLED estimand** — squared errors summed over all 24 years and divided once,
which is variance-weighted. The mean of the 24 annual scores is **+0.250**, and that is the number
to quote for *a typical year*. Both at every lead: ``python -m aqaba_chl.skill_estimand``, and
``RESULTS.md`` §2.27a.

An earlier version of this module reported "R2 = 0.684" as the product's skill; that number is
the climatology's own R2 and says nothing about what the nowcast adds. Do not quote it as skill.

What the product says on a **calendar** day — a different question, and the one a user
experiences::

    31.9%  observation      the satellite saw the basin — a MEASUREMENT, not a forecast
    64.8%  persistence      a real forecast, shrunk toward climatology by the gap's own slope
     3.3%  climatology      nobody has looked in a fortnight; seasonal average only

So: a monitoring product with calibrated uncertainty and honest provenance, plus a modest
short-range forecast on somewhat under half of days. The value is in the intervals being
correctly sized (77.8% / 94.3% empirical coverage against nominal 80% / 95% at lead 1) and in
``basis`` never pretending a seasonal average is an observation.

⚠ **The binding constraint is blind days, not model skill.** 68.8% of days are not observed at
all, and on MODIS coverage that cannot be improved by any model. Sentinel-3 OLCI at 300 m would
cut the unobserved share to ~12% — **123 more measured days per year** — which is worth far
more here than any forecasting gain. See ``docs/scarcity/results.md`` for why OLCI's accuracy in
this basin is not yet settled.

⚠ Every number above is **regenerated, not remembered**: ``python -m aqaba_chl.verification
--report``. See ``RESULTS.md`` for the run that produced them and ``aqaba_chl/verification.py``
for the scoring rules. Two figures previously carried in this docstring did not survive that
regeneration — see PERSISTENCE_MAX_AGE_D below and the day census above (the split in
circulation was 30.8/23.0/46.2, which no definition in the code reproduces). All figures here are
on the 24-year store ``goa_gridded_full.zarr``; the 10-year numbers they replace are kept in
RESULTS.md rather than deleted.

SHRINKAGE — THE ONE IDEA THIS MODULE RUNS ON
--------------------------------------------
The chlorophyll anomaly decorrelates slowly enough to be useful for about a fortnight. Measured
on 24 years, observed pairs only::

    lag       1d      3d      7d     14d     30d     45d     90d
    autocorr  +0.755  +0.490  +0.301  +0.241  +0.139  +0.086  +0.002

The question is what to DO with a reading that old, and there are two answers with opposite
consequences. For a source correlated ``r`` with the truth::

    copy it forward unchanged   skill = 2r - 1     NEGATIVE whenever r < 0.5
    shrink it by r              skill = r^2        non-negative for every r

At a 7-day gap ``r`` is +0.30, so copying scores **-0.41** against climatology while shrinking
scores **+0.10** on the very same days. Copying is not a conservative choice — it is an actively
harmful one, and its harm grows as the reading ages.

⚠ **This module used to copy, and therefore used to report that days 2-7 were worthless.** That
conclusion was wrong, and it had already been written into the build brief as a satisfied kill
criterion. What was missing was never information; it was an estimator that stops trusting a
stale reading in proportion to how stale it is. Measured both ways, leave-one-year-out, one row
per scored day, 24 years::

    lead                1       2       3       4       5       6       7
    copied forward  +0.053  -0.110  -0.252  -0.398  -0.356  -0.318  -0.270
    SHRUNK          +0.270  +0.210  +0.152  +0.104  +0.088  +0.086  +0.085

Year-blocked so this is not a repeat of the same mistake: at lead 7, **19 of 24 years positive,
bootstrap 95% CI [+0.031, +0.125]**, excluding zero. **Every lead 1-7 now has an interval and none
includes zero** — leads 2, 4 and 6 were added 2026-08-08 (``RESULTS.md`` §2.27b).

⚠ **The slope is refitted for every held-out year, on the other 23** — protocol (ii), not one fit
on all 24. Across the folds it is stable: 0.623-0.636 at a 1-day gap, 0.257-0.307 at 7 days. It is
indexed by **gap, not by lead**; a lead applies whichever slope matches the age of the reading
actually in hand. Paired against copying on the identical days, shrinking wins by **+0.217 at lead
1 and +0.355 at lead 7**, 19-22 of 24 years each, every CI excluding zero.

⚠ Two things this does NOT license. **Lead 1 on a day the satellite looked yesterday is still
gap-filling, not foresight** — describe it accurately. And the skill at leads 4-7 is **+0.09**,
which is real, blocked and small; it is not a weather forecast and must not be sold as one.

THE INSTRUMENT IS STILL THE BINDING CONSTRAINT
-----------------------------------------------
MODIS revisits this basin with a **median gap of 2 days and a mean of 3.2**, and sees it on only
31.9% of days. Shrinkage extracts more from each look; it does not produce more looks. A faster
sensor still beats a better estimator here. See :mod:`aqaba_chl.scarcity` for the same argument
made across 23 basins.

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

#: How old an observation may be and still inform the forecast.
#:
#: ⚠ **This was 1, then 3, and both were too small — because both were chosen for an estimator
#: that was throwing information away.** See SHRINKAGE below. Once the old anomaly is shrunk by
#: its measured slope rather than copied forward, a stale observation degrades *gracefully*
#: toward climatology instead of actively harming the forecast, so the cap stops being a safety
#: device and becomes a coverage choice.
#:
#: Chosen at the plateau, measured on 24 years, lead 1, with shrinkage in force::
#:
#:     cap    3d      7d     14d     21d     30d
#:     skill  +0.234  +0.266  +0.270  +0.270  +0.270
#:     blind   25.3%    8.2%    3.3%    2.6%    2.2%
#:
#: 14 is where skill stops improving; past it only ~1% more coverage is bought and the source is
#: so heavily shrunk it is nearly the climatology anyway.
PERSISTENCE_MAX_AGE_D = 14

#: Minimum matched pairs before a gap's shrinkage slope is trusted rather than falling back to
#: climatology. Below this the slope is noise, and a noisy slope applied to a noisy anomaly is
#: how a forecast becomes worse than saying nothing.
MIN_PAIRS_FOR_SHRINKAGE = 20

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


def _shrinkage_at_gap(anom: pd.Series, gap: int,
                      min_pairs: int = MIN_PAIRS_FOR_SHRINKAGE) -> float | None:
    """How much of a ``gap``-day-old anomaly to believe, from this history alone.

    The least-squares slope through the origin of today's anomaly on the anomaly ``gap`` days
    earlier, over every such pair in ``anom``. Returns ``None`` when there are too few pairs to
    estimate it, which the caller must treat as "fall back to climatology" rather than as 1.0.

    Clamped to [0, 1]: a slope above 1 would amplify a noisy reading, and a negative one would
    forecast the opposite of what was seen, which is noise being read as an anti-signal.

    ⚠ Fitted on all of ``anom``, which for :func:`nowcast` is every observation up to and
    including the issue date — correct for an operational call, where all past data is available.
    It is **not** the leave-one-year-out estimate used for scoring; see
    :func:`aqaba_chl.verification.backfill`, which refits per held-out year. Never quote a skill
    number computed with this function.
    """
    prev = anom.reindex(anom.index - pd.Timedelta(days=gap))
    ok = np.isfinite(prev.values)
    if ok.sum() < min_pairs:
        return None
    src, tgt = prev.values[ok], anom.values[ok]
    denom = float((src * src).sum())
    if denom <= 0:
        return None
    return float(min(max((src * tgt).sum() / denom, 0.0), 1.0))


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
    accuracy improvement.** ``RESULTS.md`` §2.4 carries the full table; re-test once the backfill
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
        # Already on the MODIS scale and already shrunk by olci.correct_to_modis, so this anomaly
        # is taken exactly as a MODIS one would be. Shrinking again here would apply it twice.
        anom = float(np.log(sec_today) - clim_log)
        basis, age, chl = "olci", 0, float(sec_today)
    elif len(obs) and (when - obs.index[-1]).days <= PERSISTENCE_MAX_AGE_D:
        age = (when - obs.index[-1]).days
        raw = float(np.log(obs.iloc[-1]) - predict_climatology(beta, obs.index[-1:])[0])
        # ⚠ SHRINK IT. Copying a `age`-day-old anomaly forward unchanged is only sound while the
        # correlation is high; at a 7-day gap here it is ~+0.30, where copying scores -0.41
        # against climatology and shrinking scores +0.10. This module used to copy, which is why
        # it used to conclude that everything past day 1 was worthless.
        shrink = _shrinkage_at_gap(pd.Series(anom_hist, index=obs.index), age)
        anom = None if shrink is None else raw * shrink
        basis, chl = ("persistence", None) if anom is not None else ("climatology", None)
        if anom is None:
            age = None
    else:
        age = (when - obs.index[-1]).days if len(obs) else None
        anom, basis, chl = None, "climatology", None

    pct = float((anom_hist < anom).mean()) if anom is not None else None
    return Nowcast(when, chl, float(np.exp(clim_log)), anom, pct, _alarm(pct), envelope,
                   age, basis)

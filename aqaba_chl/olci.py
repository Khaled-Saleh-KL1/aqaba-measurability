"""Sentinel-3 OLCI at 300 m — the coverage sensor, corrected onto the MODIS scale.

Brief §5 A1 improvement 1: *"the single largest available improvement, and it is engineering,
not modelling."* MODIS sees this basin on 31.2% of days; OLCI sees it on **69.7%**. The problem is
that OLCI's values cannot be used as they arrive.

WHAT IS WRONG WITH OLCI HERE, MEASURED
--------------------------------------
Three separate defects, and they need three different responses::

    defect                          MODIS    OLCI    response
    ----------------------------------------------------------------------------
    level         median mg m-3     0.191    0.358   offset  (absorbed by the
                                                             MODIS climatology)
    seasonal amplitude, log          0.542    0.372   NOT rescaled - see below
    anomaly autocorr @ 1 day        +0.686   +0.066   SHRINK the anomaly

⚠ **The response to the damped seasonal cycle is not to rescale it.** The brief's hybrid design
is to build the climatology from MODIS, whose amplitude matches in-situ, and use OLCI only for
the *departure* from it. Stretching OLCI's cycle back up would amplify its noise by the same
factor for no gain, because the seasonal part is already known from MODIS.

⚠ **The response to the noise is shrinkage, and this is the part that is easy to get wrong.**
The obvious reading of "bias-correct OLCI onto the MODIS scale" is quantile mapping — force
OLCI's distribution onto MODIS's. **Do not do that here.** Quantile mapping preserves variance by
construction, and OLCI's anomaly variance is mostly noise, so it would faithfully transplant that
noise onto the MODIS scale and make the product worse while looking better calibrated.

The measurement that settles it, on 769 days both sensors saw::

    corr(MODIS anomaly, OLCI anomaly)        = +0.461     <- real information
    regression slope, MODIS anom ~ OLCI anom = +0.297     <- but 3x too large

An OLCI anomaly of +0.5 implies a MODIS anomaly of about +0.15, not +0.5. So the correction is a
**regression onto the MODIS anomaly**, which shrinks toward climatology by exactly the amount the
noise justifies::

    log_chl_corrected(t) = climatology_MODIS(t) + beta * anomaly_OLCI(t),   beta ~ 0.30

That is the least-squares optimal use of a noisy predictor, and it is why a corrected OLCI day is
worth less than a MODIS day but much more than nothing.

WHAT THIS MODULE DOES NOT CLAIM
-------------------------------
OLCI is used for **current-state observation only**. It never contributes to the climatology, to
the anomaly distribution that intervals are read from, or to any truth column. Every skill number
involving OLCI is scored against MODIS, on days MODIS also saw — so the estimate is graded against
the sensor whose amplitude matches the water, never against itself.

⚠ Coverage here is 2016-04-25 to 2024-12-31, which is **shorter at both ends** than the MODIS
store. Blind-day claims must state the window; quoting an OLCI-improved coverage figure against
the full 2016-2025 axis silently credits OLCI for days it does not cover.
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd
import xarray as xr

from . import config
from .nowcast import fit_climatology, predict_climatology

log = logging.getLogger(__name__)

OLCI_NC = config.RAW / "olci" / "olci_goa_north_300m.nc"

#: Valid 300 m pixels before a day's OLCI basin mean is trusted. The box holds 8,019 pixels and a
#: typical clear day returns ~2,700.
#:
#: ⚠ Raising this does **not** clean the signal, which is the single most counter-intuitive fact
#: about this sensor here: the noise is **scene-level** (atmospheric correction and land adjacency
#: across a narrow desert gulf), not pixel-level, so averaging more pixels from the same bad scene
#: averages the same bad scene. Requiring 2,000 pixels instead of 50 costs 15 points of coverage
#: (69.7% -> 54.5%) and moves the MODIS agreement by 0.01. Spend the coverage instead.
MIN_PIXELS_OLCI = 50


def olci_series(path=OLCI_NC, min_pixels: int = MIN_PIXELS_OLCI) -> pd.Series:
    """Daily basin-mean OLCI chlorophyll, mg m-3, NaN on days without enough valid pixels.

    Raw values on OLCI's own scale — roughly 1.9x the MODIS level. Not usable until passed
    through :func:`correct_to_modis`.
    """
    d = xr.open_dataset(path)
    npix = np.isfinite(d.CHL).sum(("latitude", "longitude"))
    s = d.CHL.where(npix >= min_pixels).mean(("latitude", "longitude")).to_series()
    s.index = pd.DatetimeIndex(s.index).normalize()
    return s[~s.index.duplicated(keep="first")].sort_index()


def shrinkage_coefficient(modis: pd.Series, olci: pd.Series) -> tuple[float, float, int]:
    """Least-squares slope of the MODIS anomaly on the OLCI anomaly, on days both saw.

    Returns ``(beta, correlation, n_matched)``. ``beta`` is the shrinkage factor; a value near 1
    would mean OLCI's departures are directly usable, and near 0 that they are pure noise. Both
    sensors' anomalies are taken against their **own** climatology, so the slope measures
    agreement about the departure and is not contaminated by the level or amplitude offsets.
    """
    bm, bo = fit_climatology(modis.dropna()), fit_climatology(olci.dropna())
    am = pd.Series(np.log(modis.dropna().values)
                   - predict_climatology(bm, modis.dropna().index), index=modis.dropna().index)
    ao = pd.Series(np.log(olci.dropna().values)
                   - predict_climatology(bo, olci.dropna().index), index=olci.dropna().index)
    j = pd.concat({"m": am, "o": ao}, axis=1, sort=True).dropna()
    if len(j) < 30:
        raise ValueError(f"only {len(j)} matched days — too few to fit a shrinkage coefficient")
    beta = float(np.polyfit(j["o"].values, j["m"].values, 1)[0])
    return beta, float(np.corrcoef(j["m"], j["o"])[0, 1]), len(j)


def correct_to_modis(
    modis: pd.Series, olci: pd.Series, *, min_train_obs: int = 50,
) -> tuple[pd.Series, pd.DataFrame]:
    """OLCI days re-expressed as MODIS-scale chlorophyll, leave-one-year-out.

    For every year in turn, the climatologies and the shrinkage coefficient are fitted on the
    *other* years, then applied to this one. Fitting the correction on all years and then scoring
    against MODIS on those same years would be scoring a fit against its own training data — the
    exact failure this project's brief opens by warning about.

    Returns ``(corrected_series_mg_m3, diagnostics_by_year)``. The corrected series is defined only
    on days OLCI saw, and carries no value on days it did not.
    """
    out, diag = {}, []
    for yr in sorted(olci.dropna().index.year.unique()):
        m_tr = modis[modis.index.year != yr].dropna()
        o_tr = olci[olci.index.year != yr].dropna()
        o_te = olci[olci.index.year == yr].dropna()
        if len(m_tr) < min_train_obs or len(o_tr) < min_train_obs or o_te.empty:
            log.info("olci year %d skipped: %d/%d training days", yr, len(m_tr), len(o_tr))
            continue

        beta, r, n = shrinkage_coefficient(m_tr, o_tr)
        bm, bo = fit_climatology(m_tr), fit_climatology(o_tr)
        anom_olci = np.log(o_te.values) - predict_climatology(bo, o_te.index)
        corrected = predict_climatology(bm, o_te.index) + beta * anom_olci

        out.update(dict(zip(o_te.index, np.exp(corrected))))
        diag.append({"year": yr, "beta": beta, "corr": r, "n_train_matched": n,
                     "n_days_corrected": len(o_te)})

    s = pd.Series(out).sort_index()
    s.index = pd.DatetimeIndex(s.index)
    return s, pd.DataFrame(diag).set_index("year")


def merge_sources(modis: pd.Series, corrected_olci: pd.Series) -> tuple[pd.Series, pd.Series]:
    """One observation series with MODIS taking precedence, plus a per-day provenance label.

    ⚠ MODIS wins every tie **by design, not by accident**: on a day both sensors saw, the MODIS
    value is the better measurement (its amplitude matches in-situ, its 1-day autocorrelation is
    +0.69 against OLCI's +0.07) and it is also the truth column, so preferring OLCI there would
    both degrade the estimate and corrupt the scoring.

    Returns ``(series, provenance)`` where provenance is ``modis`` / ``olci`` / NaN per day.
    """
    idx = modis.index.union(corrected_olci.index)
    m = modis.reindex(idx)
    o = corrected_olci.reindex(idx)
    merged = m.where(m.notna(), o)
    prov = pd.Series(np.where(m.notna(), "modis", np.where(o.notna(), "olci", None)), index=idx)
    return merged, prov

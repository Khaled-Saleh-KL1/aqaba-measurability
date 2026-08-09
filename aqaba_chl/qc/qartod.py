"""QARTOD tests via ``ioos_qc`` — the community implementation, deliberately not reimplemented.

    from aqaba_chl.qc import qartod
    flags = qartod.run(series, config=qartod.THERMAL)

⚠ **We do not write these tests.** NOAA IOOS maintains them, they are the reference implementation
that operational programmes are audited against, and a hand-rolled spike test that disagrees with
QARTOD by one flag is worse than useless in a report meant to be trusted. The value this module
adds is the **configuration** — the per-stream thresholds — and those are the part that is ours to
justify.

⚠⚠ **Passing QARTOD is not a clean bill of health.** Every one of the sixteen silent failures this
project has recorded would pass every test in this file: they were plausible values telling a
false story. QARTOD screens values; :mod:`aqaba_chl.qc.checks` screens the story. The report runs
both and a stream that skipped the second is marked as such.

WHAT ``ioos_qc`` SHIPS, AND THE ONE TEST IT DOES NOT
-----------------------------------------------------
```text
  gross range      ioos_qc.qartod.gross_range_test       theirs
  spike            ioos_qc.qartod.spike_test             theirs
  rate of change   ioos_qc.qartod.rate_of_change_test    theirs
  flat line        ioos_qc.qartod.flat_line_test         theirs
  climatological   ioos_qc.qartod.climatology_test       theirs — but the CLIMATOLOGY is ours
  position         ioos_qc.qartod.location_test          theirs
  multi-variate    NOT SHIPPED                           ours, see multi_variate()
```

QARTOD manual test 12 (multi-variate) has no implementation in ``ioos_qc`` 2.3, so
:func:`multi_variate` is the one test here this project wrote. It is labelled as such wherever it
appears in a report, because "QARTOD says" and "we say, following the QARTOD manual" are different
claims and only the first is auditable against somebody else's code.

⚠⚠ **THE SEVENTEENTH SILENT FAILURE WAS IN THIS FILE — measured 2026-08-09, on the first run that
ever pointed it at data.** ``ioos_qc`` takes the flat-line thresholds in **seconds** and the
rate-of-change threshold in **units per second**. This module's configs were written in
*consecutive observations* and *per hour*, and nothing anywhere complained:

```text
  flat_line=(3, 5, 1e-6) passed as seconds, on an 8-day cadence
      count = int(3 / 691181) = 0  ->  a one-value window  ->  range 0 < tolerance
      => 1,435 of 1,435 scenes flagged FAIL, and therefore aggregate = FAIL for the whole record
      correctly converted (3 x 691181 s): 1,435 GOOD, 0 flagged

  rate_of_change=(0.05, 0.10) K/h passed as K/s
      => a threshold of 180 K/hour. It could not fire on any ocean anywhere.
      The fail threshold was also never passed through at all.
```

A 100%-FAIL column is the one failure mode a flag table cannot hide, which is the only reason this
was caught the moment a report existed to print it — the layer had been "working" since it was
written. :func:`run` now converts both, and the configs stay in the units a reviewer can argue
about. ``tests/test_qc.py`` pins the conversion in both directions.

⚠ **The climatological test's threat model is self-reference.** ``climatology_test`` is theirs;
the seasonal envelope it screens against has to come from somewhere, and for every stream here
that somewhere is *the stream's own record* — no independent climatology exists for a 100 m
thermal series over this reserve. A self-fitted envelope can find an outlier against the record's
own seasonality and **can never find a systematic offset**, because the offset moves the envelope
with it. :func:`climatology_from_series` says so in its return value and the report prints it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import Flag


@dataclass(slots=True)
class Climatology:
    """How to build a day-of-year envelope from a record. Robust, and deliberately not quantiles.

    ⚠ **Quantile bands flag a fixed share of the record by construction.** A 1st/99th-percentile
    band marks ~2% of any series SUSPECT whether or not anything is wrong with it, which makes the
    flag count uninterpretable — the number a reliability report exists to publish. A median ±
    k·σ_robust band instead flags whatever the data's own tails justify, so a clean stream really
    can score zero.

    σ_robust is the IQR/1.349 estimator: it does not move when a handful of outliers are present,
    which matters because the outliers are what the test is for.
    """

    #: Half-width of the day-of-year window, in days. 15 gives a ~31-day sample per DOY, which at
    #: 8-16 day satellite revisit is a few dozen scenes per window across a 42-year record.
    window_days: int = 15
    #: Suspect at median ± k·σ_robust, fail beyond the wider one.
    k_suspect: float = 3.0
    k_fail: float = 5.0
    #: Below this many values in a window the envelope is not estimated and the day is
    #: NOT_EVALUATED. ⚠ Silently widening a thin window instead is how a test stops testing.
    min_n: int = 20


@dataclass(slots=True)
class Config:
    """Per-stream QARTOD thresholds. Every field is a judgement and carries its reason inline."""

    #: (fail_lo, fail_hi, suspect_lo, suspect_hi) in the stream's own units.
    gross_range: tuple[float, float, float, float] | None = None
    #: Threshold on |x[i] - (x[i-1]+x[i+1])/2|. Suspect then fail.
    spike: tuple[float, float] | None = None
    #: Max change **per hour**, suspect then fail. ⚠ ``ioos_qc`` wants units per SECOND; the
    #: conversion happens in :func:`run`, not here, so a threshold stays legible as a rate a
    #: person can argue about. See the module docstring on why that conversion is load-bearing.
    rate_of_change: tuple[float, float] | None = None
    #: (suspect_run, fail_run, tolerance) for the flat-line test, in **consecutive observations**.
    #: ⚠ ``ioos_qc`` wants SECONDS. :func:`run` converts using the series' own median interval.
    flat_line: tuple[int, int, float] | None = None
    #: Day-of-year envelope spec, or None to skip the climatological test.
    climatology: Climatology | None = None
    #: (lon_min, lat_min, lon_max, lat_max) for the position test. Only occurrence and cast
    #: streams carry coordinates per record; a gridded product's position is not a measurement.
    location: tuple[float, float, float, float] | None = None
    notes: dict[str, str] = field(default_factory=dict)


# =======================================================================================
# The configurations — one per stream variable. THIS IS THE PART THAT IS OURS.
# =======================================================================================
# ⚠ A threshold copied from a textbook global range screens nothing in an enclosed basin whose
# entire annual span is 20-31 C. Every gross range below is set from a *measured* envelope over
# this water, widened by a stated margin, and the margin is the judgement being published.

#: Sea temperature over the northern Gulf of Aqaba, 100 m Landsat scene means.
#: ⚠ The gross range is set from the CRW virtual station's own 41-year envelope (20.4-31.0 C
#: observed) widened by 3 K, NOT from a textbook ocean range: a global -2..40 C window would pass
#: literally every value this basin can produce and screen nothing.
THERMAL = Config(
    gross_range=(15.0, 36.0, 19.0, 32.0),
    spike=(2.0, 4.0),
    # ⚠ Scene means are 8-16 days apart, so a per-hour rate is meaningless here and is left off
    # rather than set to a number that would never trigger. Turn it on for a moored stream.
    rate_of_change=None,
    flat_line=(3, 5, 1e-6),
    climatology=Climatology(),
    notes={
        "gross_range": "CRW 1985-2026 envelope over this basin, widened 3 K",
        "rate_of_change": "OFF — irregular 8-16 day sampling makes a per-hour rate undefined",
        "flat_line": "an exact repeat of a scene mean to 1e-6 K is a duplicate, not weather",
        "climatology": "self-fitted on this record — finds outliers, CANNOT find an offset",
    },
)

#: Sea level in millimetres, **RLR datum**, monthly means. Only correct for ``.rlrdata`` files.
SEA_LEVEL = Config(
    gross_range=(6000.0, 8000.0, 6500.0, 7500.0),
    spike=(200.0, 500.0),
    flat_line=(4, 8, 1e-6),
    climatology=Climatology(window_days=45, min_n=10),
    notes={"gross_range": "PSMSL RLR values sit near 7000 mm by construction of the datum",
           "climatology": "45-day window: monthly data gives ~3 values per 15-day window",
           "⚠ RLR ONLY": "this band is a property of the RLR DATUM, not of the sea. Applied to a "
                         "metric file it flags 100% — see sea_level_metric()"},
)


def sea_level_metric(values: pd.Series) -> Config:
    """A datum-relative config for a PSMSL **metric** series. Built per station, at load time.

    ⚠⚠ **AN ABSOLUTE GROSS RANGE IS NOT DEFENSIBLE FOR METRIC DATA, AND ASSUMING ONE FLAGGED
    EVERY VALUE.** PSMSL publishes two products: RLR, reduced to a Revised Local Reference datum
    and comparable between stations, and *metric*, the values as supplied by the national
    authority in whatever datum that authority uses. :data:`SEA_LEVEL`'s 6000-8000 mm band is a
    property of the RLR construction. Pointed at the cached ``.metdata`` files on the first run of
    the reliability report it returned **275 of 275 values FAIL** — a whole source condemned by a
    unit-of-datum error, which is the same shape of mistake as the flat-line seconds bug and was
    found the same way.

    What is defensible is a band around **each station's own median**, which is what this builds.
    It can find a physically impossible excursion and it deliberately cannot find a datum offset —
    a datum offset is exactly what the RLR product exists to remove, and these files have not had
    it removed.
    """
    v = pd.to_numeric(values, errors="coerce")
    v = v[v > -9000]                                   # drop the -99999 marker before the median
    med = float(v.median()) if len(v) else 0.0
    return Config(
        gross_range=(med - 5000.0, med + 5000.0, med - 2000.0, med + 2000.0),
        spike=(200.0, 500.0),
        flat_line=(4, 8, 1e-6),
        climatology=Climatology(window_days=45, min_n=10),
        notes={"gross_range": f"THIS STATION'S OWN median ({med:,.0f} mm) ± 2 m suspect, ± 5 m "
                              "fail. A metric datum is arbitrary, so an absolute band is not a "
                              "statement about the sea",
               "⚠ what it cannot find": "a datum offset or a datum change. That is what the RLR "
                                        "product removes, and these are metric files",
               "⚠ sentinel": "-99999 is PSMSL's missing marker. It is caught here by the gross "
                             "range AND by checks.sentinel, which is the intended redundancy"},
    )

#: A daily gridded SST analysis (CoralTemp, CRW gridded, GLORYS surface). Tighter than THERMAL:
#: an analysis is smoothed in space and time, so a 4 K day-to-day spike is not a real seawater
#: excursion in this basin, it is a blend artefact.
SST_ANALYSIS = Config(
    gross_range=(15.0, 36.0, 19.0, 32.0),
    spike=(1.0, 2.0),
    rate_of_change=(0.05, 0.10),
    flat_line=(5, 10, 1e-6),
    climatology=Climatology(window_days=11, min_n=100),
    notes={"spike": "tighter than the Landsat config — an ANALYSIS is smoothed, so a 2 K "
                    "one-day excursion is an artefact of the blend, not weather",
           "rate_of_change": "0.05 K/h = 1.2 K/day suspect; the basin's fastest observed "
                             "daily change over the cached record",
           "climatology": "11-day window: a daily product gives ~23 values per DOY per decade"},
)

#: SST at a pixel whose LOCATION moves. ⚠ CRW's virtual station reports the value at the 90th-
#: percentile HotSpot pixel inside the polygon, and which pixel that is changes day to day — so a
#: day-to-day difference is partly the pixel hopping across the basin and not the water changing.
#: Identical to :data:`SST_ANALYSIS` except that the rate-of-change test is off for that reason.
SST_AT_MOVING_PIXEL = Config(
    gross_range=(15.0, 36.0, 19.0, 32.0),
    spike=(1.5, 3.0),
    rate_of_change=None,
    flat_line=(5, 10, 1e-6),
    climatology=Climatology(window_days=11, min_n=100),
    notes={"rate_of_change": "OFF — the reporting pixel MOVES. On this series the SST_ANALYSIS "
                             "rate threshold flagged 1,417 of 15,193 values (9.3%), which is "
                             "the polygon's spatial spread being read as temporal change",
           "spike": "looser than SST_ANALYSIS for the same reason"},
)

#: SST anomaly, in K, from a product that publishes its own climatology.
SST_ANOMALY = Config(
    gross_range=(-8.0, 8.0, -4.0, 4.0),
    spike=(1.0, 2.0),
    flat_line=(5, 10, 1e-6),
    # ⚠ NO climatological test. An anomaly is already a departure from a climatology; screening it
    # against a second, self-fitted one tests our fit against theirs and calls the disagreement a
    # data fault. That is a two-routes question and it belongs in checks.two_routes.
    climatology=None,
    notes={"climatology": "OFF — an anomaly already has a climatology removed; re-screening it "
                          "would test our fit against theirs and blame the data"},
)

#: Degree Heating Weeks, in C-weeks. ⚠ An ACCUMULATOR, and the config has to respect that.
DHW = Config(
    gross_range=(-0.001, 40.0, -0.001, 20.0),
    # ⚠ NO spike test. DHW is a 12-week rolling accumulation, so consecutive values are ~99%
    # shared by construction; a spike test on it measures the window, not the water.
    spike=None,
    rate_of_change=(0.02, 0.05),
    # ⚠ NO flat-line test either: DHW is EXACTLY zero for most of every year in this basin, and a
    # 200-day run of true zeros is the normal state of a healthy reef, not a stuck sensor.
    flat_line=None,
    climatology=None,
    notes={"gross_range": "negative DHW is impossible by definition; the fail floor is -0.001 "
                          "to allow float noise around zero and nothing more",
           "spike": "OFF — a 12-week accumulator shares ~99% of its window between neighbours",
           "flat_line": "OFF — long runs of exact zero are the healthy state, not a stuck value",
           "climatology": "OFF — a zero-inflated accumulator has no meaningful seasonal spread"},
)

#: Coral Bleaching HotSpot, in K above the maximum monthly mean. Zero-inflated like DHW.
HOTSPOT = Config(
    gross_range=(-10.0, 15.0, -6.0, 8.0),
    spike=(1.0, 2.0),
    flat_line=None,
    climatology=None,
    notes={"flat_line": "OFF — HotSpot is clipped at 0 for most of the year in this basin"},
)

#: Tide height at overpass, metres, from EOT20. ⚠ This is a MODEL OUTPUT, not a measurement, and
#: the tests below can only find our own extraction bugs — a tide model cannot have a fouled
#: sensor. Said explicitly because a green flag table here is otherwise over-read.
TIDE_HEIGHT = Config(
    gross_range=(-1.5, 1.5, -0.8, 0.8),
    spike=(0.5, 1.0),
    flat_line=(3, 6, 1e-9),
    climatology=None,
    notes={"gross_range": "the measured EOT20 range over this basin is -0.48..+0.55 m; the "
                          "suspect span is that widened ~50%, the fail span nearly 3x",
           "climatology": "OFF — the tide's cycle is lunar-solar, not annual; a day-of-year "
                          "envelope is the wrong period and would flag spring tides",
           "⚠ what this can find": "an extraction or interpolation bug in OUR pipeline. A model "
                                   "has no drift, no fouling and no calibration."},
)

#: 2 m air temperature over the box, ERA5, C.
AIR_TEMP = Config(
    gross_range=(-5.0, 55.0, 5.0, 45.0),
    spike=(6.0, 12.0),
    rate_of_change=(4.0, 8.0),
    flat_line=(6, 12, 1e-6),
    climatology=Climatology(window_days=11, min_n=100),
    notes={"gross_range": "Aqaba is a hot desert coast; a 45 C suspect ceiling is routine "
                          "summer air here and a 30 C ceiling would flag every July"},
)

#: A surface heat-flux component, ERA5 accumulated J/m2 per hour. Sign convention: downward
#: positive. ⚠ The range is per-hour accumulation, not W/m2 — a factor of 3600 apart.
HEAT_FLUX = Config(
    gross_range=(-4.0e6, 4.0e6, -2.0e6, 3.5e6),
    spike=(2.0e6, 4.0e6),
    flat_line=(6, 24, 1e-6),
    climatology=None,
    notes={"gross_range": "hourly ACCUMULATIONS in J/m2, not W/m2. 3.5e6 J/m2/h ~ 970 W/m2, "
                          "just under the clear-sky solar maximum at this latitude",
           "flat_line": "night-time solar flux is exactly zero for 10+ consecutive hours every "
                        "day, so the suspect run has to sit above a winter night"},
)

#: Net SOLAR radiation specifically. ⚠ It is EXACTLY ZERO every night, so the generic
#: :data:`HEAT_FLUX` flat-line run length flags every winter night: measured, 12,551 of 61,344
#: hourly values (20.5%) SUSPECT, which is the dark. The suspect run has to sit above the longest
#: night at this latitude (13.9 h at the December solstice, 29.4 N).
SOLAR_FLUX = Config(
    gross_range=(-1.0, 4.0e6, -1.0, 3.5e6),
    spike=(2.0e6, 4.0e6),
    flat_line=(16, 30, 1e-6),
    climatology=None,
    notes={"gross_range": "net solar cannot be negative; the -1 floor allows float noise at zero",
           "flat_line": "16 h suspect, above the 13.9 h December night at 29.4 N. A 30 h run of "
                        "identical values spans a whole daylight period and is a real fault",
           "⚠ why not HEAT_FLUX": "the shared flux config's 6 h suspect run flagged 20.5% of the "
                                  "record. That was night, not a stuck value"},
)

#: In-water cast temperature, C, from WOD or the NMP CTD record.
CAST_TEMPERATURE = Config(
    gross_range=(15.0, 36.0, 19.0, 32.0),
    spike=(2.0, 4.0),
    flat_line=(5, 10, 1e-9),
    climatology=None,
    location=(34.20, 27.90, 35.20, 29.55),
    notes={"gross_range": "the Gulf of Aqaba is ~21 C at depth year-round; a 15 C floor is well "
                          "under anything this basin produces at any depth",
           "climatology": "OFF — a profile's value depends on depth far more than on day of "
                          "year, so a DOY envelope pooled over depth is meaningless",
           "location": "GOA_FULL. A cast outside the box in a file selected BY box is a "
                       "coordinate error, ours or theirs"},
)

#: In-water salinity, PSU. The Gulf of Aqaba is one of the saltiest open basins on Earth.
CAST_SALINITY = Config(
    gross_range=(30.0, 45.0, 38.0, 42.0),
    spike=(0.5, 1.0),
    flat_line=(5, 10, 1e-9),
    climatology=None,
    location=(34.20, 27.90, 35.20, 29.55),
    notes={"gross_range": "40.0-40.9 PSU is the normal range for this basin; a 35 PSU 'global "
                          "ocean' suspect band would flag nothing and miss a freshening"},
)

#: Fluorescence / chlorophyll proxy from the NMP record. ⚠ THE SENTINEL IS THE POINT HERE.
FLUORESCENCE = Config(
    gross_range=(-0.5, 500.0, 0.0, 100.0),
    spike=(20.0, 50.0),
    flat_line=(5, 10, 1e-9),
    climatology=None,
    notes={"⚠ why the ranges are wide": "this record's documented defect is a station-by-station "
                                        "discontinuity and exact zeros, NOT out-of-range values. "
                                        "Every value passes the gross range. See checks.era_step "
                                        "and checks.sentinel, which are what catch it."},
)

#: An occurrence record — no measured value, only a position and a date.
OCCURRENCE = Config(
    gross_range=None, spike=None, rate_of_change=None, flat_line=None, climatology=None,
    location=(34.20, 27.90, 35.20, 29.55),
    notes={"⚠ value tests": "NOT APPLICABLE. An occurrence has no measured quantity to range-"
                            "check. The position test and the date checks are the whole of what "
                            "QARTOD can say about it, and the report says so rather than "
                            "printing an empty flag table."},
)


# =======================================================================================
# Building a climatology, and the honesty that has to travel with it
# =======================================================================================

def climatology_from_series(t: pd.Series, y: pd.Series, spec: Climatology):
    """A day-of-year envelope fitted on the record itself. Returns ``(config, provenance)``.

    ⚠⚠ **Self-fitted, and that bounds what the test can find.** No independent climatology exists
    for a 100 m thermal series over this reserve, so the envelope comes from the same values it
    then screens. It can therefore find a value that is anomalous *for its time of year within
    this record* and it cannot find a systematic offset, a drift, or a step — those move the
    envelope with them. The report prints this sentence next to the flag counts; do not remove it
    from either place.

    ⚠ The window wraps at the year boundary, so 1 January is scored against late December as well
    as early January. Without the wrap, the first and last two weeks of every year are scored
    against half a window and flag at several times the rate of the rest of the record.
    """
    from ioos_qc.qartod import ClimatologyConfig

    doy = pd.to_datetime(t).dt.dayofyear.to_numpy()
    v = pd.to_numeric(y, errors="coerce").to_numpy(float)
    ok = np.isfinite(v)
    doy, v = doy[ok], v[ok]

    cc = ClimatologyConfig()
    covered, thin = 0, 0
    for d in range(1, 367):
        # Circular distance on a 366-day year, so the window wraps rather than truncating.
        delta = np.abs(doy - d)
        sel = np.minimum(delta, 366 - delta) <= spec.window_days
        n = int(sel.sum())
        if n < spec.min_n:
            thin += 1
            continue
        w = v[sel]
        med = float(np.median(w))
        iqr = float(np.percentile(w, 75) - np.percentile(w, 25))
        sigma = iqr / 1.349 or float(np.std(w))
        if sigma <= 0:
            thin += 1
            continue
        cc.add(tspan=(d, d), period="dayofyear",
               vspan=(med - spec.k_suspect * sigma, med + spec.k_suspect * sigma),
               fspan=(med - spec.k_fail * sigma, med + spec.k_fail * sigma))
        covered += 1

    provenance = {
        "source": "SELF-FITTED on this record — no independent climatology exists for it",
        "window": f"±{spec.window_days} days, wrapped at the year boundary",
        "band": f"median ± {spec.k_suspect}·σ_robust suspect, ± {spec.k_fail}·σ_robust fail "
                "(σ_robust = IQR/1.349)",
        "days covered": f"{covered} of 366",
        "days too thin to estimate": f"{thin} (fewer than {spec.min_n} values in window)",
        "⚠ what it cannot find": "a systematic offset, a drift or a step — a self-fitted envelope "
                                 "moves with all three. Those are checks.era_step and checks.drift.",
    }
    return (cc if covered else None), provenance


# =======================================================================================
# QARTOD test 12 — multi-variate. Ours, because ioos_qc does not ship it.
# =======================================================================================

def multi_variate(primary: pd.Series, companion: pd.Series, *,
                  primary_roc: float, companion_roc: float,
                  name_primary: str = "primary", name_companion: str = "companion",
                  companion_derived_from_primary: str | None = None) -> dict:
    """Does a second, independent variable corroborate the primary's excursions?

    QARTOD manual test 12. ``ioos_qc`` 2.3 does not implement it, so this one is ours and is
    labelled as ours everywhere it is reported.

    The logic is the manual's: an excursion in the primary that a *related* variable also shows is
    probably real; the same excursion with the companion quiet has nothing physical behind it::

        |Δprimary| > primary_roc  and  |Δcompanion| > companion_roc   ->  GOOD, corroborated
        |Δprimary| > primary_roc  and  |Δcompanion| <= companion_roc  ->  SUSPECT, unexplained
        |Δprimary| <= primary_roc                                     ->  GOOD

    ⚠⚠ **The companion must be independent, and this function refuses when it is not.** CRW
    publishes SST, SST anomaly, HotSpot and DHW; the last three are arithmetic functions of the
    first. Corroborating SST against its own HotSpot returns a beautifully clean result that means
    nothing at all — it tests subtraction. Pass ``companion_derived_from_primary`` naming the
    derivation and this declines, in the same shape as :func:`aqaba_chl.qc.checks.two_routes`'
    estimand guard and for the same reason.
    """
    if companion_derived_from_primary:
        return {"flag": Flag.FAIL, "applicable": False,
                "verdict": f"REFUSED — {name_companion} is derived from {name_primary} "
                           f"({companion_derived_from_primary}). Corroboration against a "
                           "function of the primary tests arithmetic, not the water.",
                "counts": {}}

    j = pd.concat([pd.to_numeric(primary, errors="coerce").rename("p"),
                   pd.to_numeric(companion, errors="coerce").rename("c")], axis=1).dropna()
    if len(j) < 3:
        return {"flag": Flag.NOT_EVALUATED, "applicable": True, "n": len(j),
                "verdict": f"only {len(j)} timestamps where both {name_primary} and "
                           f"{name_companion} exist — nothing to corroborate against",
                "counts": {}}

    dp, dc = j.p.diff().abs(), j.c.diff().abs()
    excursion = dp > primary_roc
    corroborated = excursion & (dc > companion_roc)
    unexplained = excursion & (dc <= companion_roc)

    flags = pd.Series(int(Flag.GOOD), index=j.index)
    flags[unexplained] = int(Flag.SUSPECT)
    flags.iloc[0] = int(Flag.NOT_EVALUATED)     # no predecessor, so no delta

    n_x, n_u = int(excursion.sum()), int(unexplained.sum())
    return {
        "flag": Flag.SUSPECT if n_u else Flag.GOOD, "applicable": True, "n": len(j),
        "flags": flags, "n_excursions": n_x, "n_unexplained": n_u,
        "n_corroborated": int(corroborated.sum()),
        "counts": {f.name: int((flags == int(f)).sum()) for f in Flag if (flags == int(f)).any()},
        "verdict": (f"{n_x} excursions in {name_primary} over {len(j)} shared timestamps; "
                    f"{int(corroborated.sum())} corroborated by {name_companion}, "
                    f"{n_u} unexplained"
                    + (" — the unexplained ones are what a human should look at" if n_u
                       else " — every excursion has a companion signal")),
    }


# =======================================================================================
# Running them
# =======================================================================================

def median_interval_s(t) -> float:
    """Median spacing of a time axis, in seconds — the unit ``ioos_qc``'s thresholds are in.

    ⚠ **Median, not mean.** This project's series are satellite acquisitions with multi-year
    holes in them. The mean interval of the Landsat archive is inflated by the 2012 gap and by
    the pre-1999 sparsity; the median is the cadence the instrument actually has when it is
    working, which is what a run-length threshold is about.

    ⚠⚠ **Returns 0 or a negative number rather than clamping**, and :func:`run` treats both as
    "this test cannot run". Clamping to 1 second was the first version and it hid two conditions
    that must not be hidden: a record sampling ten stations on the same day (median 0), and an
    unsorted time axis (median negative). ``ioos_qc`` divides its thresholds by this interval, so
    a clamp turns either into a window of negative length and a ``ValueError`` several frames
    away from the cause.
    """
    dt = np.diff(pd.to_datetime(pd.Series(t)).to_numpy())
    if dt.size == 0:
        return 0.0
    return float(np.median(dt).astype("timedelta64[s]").astype(float))


def run(series: pd.Series, config: Config, *, time: pd.Series | None = None,
        lon: pd.Series | None = None, lat: pd.Series | None = None) -> pd.DataFrame:
    """Apply every configured test. Returns one column of flags per test, plus ``aggregate``.

    ``aggregate`` is the **worst** flag across tests, which is the QARTOD convention: a value that
    fails any test fails. NOT_EVALUATED never outvotes a real result.

    ⚠ A test with no configuration produces **no column at all** rather than a column of
    NOT_EVALUATED. The report then names it as unconfigured, with the reason from
    ``config.notes``. A silent column of 2s would read in a table as "we ran it and it was fine".
    """
    from ioos_qc import qartod as q

    v = pd.to_numeric(series, errors="coerce").to_numpy(float)
    t = (pd.to_datetime(time).to_numpy() if time is not None
         else pd.to_datetime(series.index).to_numpy())
    out = pd.DataFrame(index=series.index)
    #: Tests that were configured and still could not run, with the reason. ⚠ Kept separate from
    #: "not configured": the report prints them differently, because a test that was asked for and
    #: did not happen is a hole and a test that was deliberately switched off is a judgement.
    skipped: dict[str, str] = {}

    # A cast record samples ten stations on the same day, so consecutive rows are not consecutive
    # in time and the median spacing is zero. Every ioos_qc test that divides by that interval
    # then returns inf, overflows the window index, and raises — or worse, does not.
    dt_ok = median_interval_s(t) > 0

    if config.gross_range:
        fl, fh, sl, sh = config.gross_range
        out["gross_range"] = q.gross_range_test(inp=v, fail_span=(fl, fh), suspect_span=(sl, sh))
    if config.spike:
        s, f = config.spike
        out["spike"] = q.spike_test(inp=v, suspect_threshold=s, fail_threshold=f)
    if config.rate_of_change:
        if not dt_ok:
            skipped["rate_of_change"] = ("the median interval between observations is not "
                                         f"positive ({median_interval_s(t):g} s) — this record "
                                         "samples several stations on the same day, so a "
                                         "per-hour rate is undefined")
        else:
            s, f = config.rate_of_change
            # ⚠ PER HOUR -> PER SECOND. See the module docstring: the config is written in the
            # unit a reviewer can argue about and ioos_qc wants the other one.
            out["rate_of_change"] = q.rate_of_change_test(inp=v, tinp=t, threshold=s / 3600.0,
                                                          fail_threshold=f / 3600.0)
    if config.flat_line:
        if not dt_ok:
            skipped["flat_line"] = ("the median interval between observations is not positive "
                                    f"({median_interval_s(t):g} s), so the observations-to-"
                                    "seconds conversion is undefined. A run of identical values "
                                    "is still caught by checks.sentinel's longest-identical-run "
                                    "figure")
        else:
            sr, fr, tol = config.flat_line
            dt = median_interval_s(t)
            # ⚠ OBSERVATIONS -> SECONDS, against the series' own median interval. A thin series
            # with a long gap in it would otherwise convert against a cadence it does not have;
            # the median is used rather than the mean for exactly that reason.
            out["flat_line"] = q.flat_line_test(inp=v, tinp=t, suspect_threshold=sr * dt,
                                                fail_threshold=fr * dt, tolerance=tol)
    if config.climatology is not None:
        cc, _prov = climatology_from_series(pd.Series(t), series, config.climatology)
        if cc is not None:
            out["climatology"] = q.climatology_test(config=cc, inp=v, tinp=pd.to_datetime(t),
                                                    zinp=np.zeros_like(v))
    if config.location is not None and lon is not None and lat is not None:
        x0, y0, x1, y1 = config.location
        out["location"] = q.location_test(lon=pd.to_numeric(lon, errors="coerce").to_numpy(float),
                                          lat=pd.to_numeric(lat, errors="coerce").to_numpy(float),
                                          bbox=(x0, y0, x1, y1))

    cols = list(out.columns)
    out["aggregate"] = (out[cols].replace(int(Flag.NOT_EVALUATED), np.nan).max(axis=1)
                        .fillna(int(Flag.NOT_EVALUATED)).astype(int)) if cols else int(Flag.NOT_EVALUATED)
    out.attrs["skipped"] = skipped
    return out


def summarise(flags: pd.DataFrame) -> dict[str, dict[str, int]]:
    """Counts per flag value per test — what the reliability report tabulates."""
    names = {int(f): f.name for f in Flag}
    return {col: {names.get(int(k), str(k)): int(n)
                  for k, n in flags[col].value_counts().sort_index().items()}
            for col in flags.columns}


#: Every test name this module can produce, in report order. A stream's page lists all of them and
#: marks the ones it did not run, so "not configured" and "configured and clean" stay distinct.
ALL_TESTS: tuple[str, ...] = ("gross_range", "spike", "rate_of_change", "flat_line",
                              "climatology", "location", "multi_variate")

#: Which of those ``ioos_qc`` owns. The rest is ours and is marked so in every table.
IOOS_TESTS: frozenset[str] = frozenset(ALL_TESTS) - {"multi_variate"}

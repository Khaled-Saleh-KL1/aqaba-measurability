"""Variable G — marine heatwaves. Hobday et al. (2016), on two records that each lack half of it.

    python -m aqaba_chl.thermal.heatwaves            # the gate report
    python -m aqaba_chl.thermal.heatwaves --write    # ... and the event tables

REGISTERED BEFORE IT WAS RUN — 2026-08-09, ``docs/preregistrations/marine-heatwave-preregistration.md``.

WHAT THE BRIEF ASKED FOR, AND THE ONE THING IT DID NOT ANTICIPATE
------------------------------------------------------------------
Foundation brief §5 G: implement the Hobday hierarchical definition — events against a seasonally
varying 90th-percentile climatology, characterised by duration, mean/max/cumulative intensity,
onset and decline rate, frequency and total MHW days — using ``marineHeatWaves`` rather than
re-deriving it, and cross-check DHW from our own record against NOAA CRW's.

⚠⚠ **HOBDAY IS DEFINED ON A DAILY, GAP-FREE SERIES, AND OUR RECORD IS NEITHER.** Duration is
"5 or more consecutive days above the threshold". Onset and decline rates are intensity divided by
the number of days to the peak. Cumulative intensity is a **sum over days**. Every one of the
event metrics the brief lists is an integral over a daily axis. Landsat revisits this site every
8-16 days and misses most of those to cloud, so the record cannot state that an event lasted
twelve days — it saw two of them.

This is not a reason to skip the variable. It is the **gate result**, and it partitions cleanly:

```text
  WHEN did events happen, and how long          CRW CoralTemp, daily, 1985-  -> Hobday runs
                                                properly. INGEST + ADD: theirs, QC'd by us.

  WHERE, at reef scale, was it warmer           our 100 m Landsat record -> nobody else has it,
                                                and it cannot date an event.

  neither product does both, and the honest product is the PAIR
```

So this module runs the reference implementation on the record that can carry it, and reports our
own record as an **exceedance** series — the fraction of observed scenes above the same seasonally
varying 90th percentile — which is a statistic a sparse record genuinely supports.

⚠⚠ **THE 2013 BOUNDARY: THE -0.811 K STEP MUST BE CORRECTED FIRST, AND UNDER THE REGISTERED
BUFFER RULE IT CANNOT BE.** DHW is an accumulation, so a 0.8 K offset integrates rather than
averaging out. :mod:`aqaba_chl.qc.cross_sensor` measures the correction on the LAND-rule archive
(``etm+ - tirs = -0.811 K``, CI excludes zero) — and on the **registered** ``NON_WATER`` archive
TIRS is not linked to any other instrument at all, because post-2003 Landsat 7 is excluded by the
SLC-off wedges. Under the registered rule the 42-year chain does not close and this module refuses
to cross 2013. That refusal is :func:`chain`, and it is checked at runtime, not assumed.

⚠ **A bias correction whose CI spans zero is not a correction.** ``etm+ - tm`` is -0.078 K with a
CI of [-0.701, +0.309]. Applying it would be fitting noise; not applying it leaves an unquantified
term in the TM era. Both are stated, and the TM-era numbers carry the wider uncertainty.
"""

from __future__ import annotations

import argparse
import logging
import sys
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .. import config
from ..qc import cross_sensor

log = logging.getLogger(__name__)

OUT = config.PROCESSED / "mhw_events_crw.csv"

#: The Hobday defaults, named rather than left implicit. ⚠ **Registered — not tuned.** Every one
#: is the paper's own value; changing any of them after seeing a result is a search over
#: thresholds and would have to be priced into a permutation test.
HOBDAY = {
    "pctile": 90,             # the threshold percentile
    "windowHalfWidth": 5,     # ±5 days of surrounding data per day-of-year
    "smoothPercentileWidth": 31,
    "minDuration": 5,         # days above threshold to be an event
    "maxGap": 2,              # days below threshold that do not break an event
}

#: Hobday's climatology base period. ⚠ **A 30-year base is the convention and CRW's cached grid
#: does not have one** — it starts in 2013 here. The virtual station does: 1985-2026. The base
#: period is therefore taken from the virtual station and stated on every output, because a
#: 90th percentile computed over a warming decade is not the same threshold as one computed over
#: the standard base and would understate event frequency in the recent years.
CLIM_BASE = (1985, 2014)

#: NOAA CRW's DHW convention, so ours is computed the same way and the comparison is like for
#: like. HotSpot is SST minus the maximum monthly mean climatology, accumulated over 12 weeks,
#: counting only HotSpots at or above 1 K, and divided by 7 to express weeks.
DHW_WINDOW_DAYS = 84
DHW_HOTSPOT_FLOOR_K = 1.0

#: ⚠⚠ **CRW's OWN maximum-monthly-mean base period, and using anything else makes the two-routes
#: check meaningless.** DHW is HotSpot accumulated, HotSpot is SST minus the MMM, and the MMM is a
#: *climatology* — so two DHW series computed from the same SST but different MMM baselines differ
#: by the baseline, not by the arithmetic. Before the 1985-2012 backfill the cache started in 2013
#: and the MMM had to be taken from that decade; the residual was then **-0.489 C-weeks** and the
#: module said so. On CRW's own base it is a different and smaller number, and the difference
#: between those two residuals is the baseline term made visible.
MMM_BASE = (1985, 1993)


@dataclass(slots=True)
class Chain:
    """Whether the instrument chain closes, and the offsets that put every era on one scale."""

    closes: bool
    reason: str
    #: instrument -> additive correction, K, onto the TIRS scale.
    offsets: dict[str, float]
    #: instrument -> the CI of that correction, or None where none was applied.
    ci: dict[str, tuple[float, float] | None]
    unlinked: list[str]


def chain(series_path=None) -> Chain:
    """Read :mod:`aqaba_chl.qc.cross_sensor`'s measured offsets and decide whether G may proceed.

    ⚠ **This is a runtime check, not a comment.** The registered ``NON_WATER`` archive leaves TIRS
    orphaned, so a Degree Heating Week accumulated across 2013 on that file would be summing two
    instruments with an unmeasured offset between them. :func:`main` stops there rather than
    printing a number with a caveat under it.
    """
    r = cross_sensor.run(series_path)
    offsets: dict[str, float] = {"tirs": 0.0}
    ci: dict[str, tuple[float, float] | None] = {"tirs": None}

    pairs = {p["pair"]: p for p in r["pairs"]}
    etm_tirs = pairs.get("etm+ − tirs")
    etm_tm = pairs.get("etm+ − tm")

    if r["orphans"]:
        return Chain(False,
                     f"{', '.join(r['orphans'])} is not linked to any other instrument in this "
                     "series, so no offset onto a common scale exists and an accumulation across "
                     "that boundary would sum two uncalibrated instruments",
                     offsets, ci, r["orphans"])
    if etm_tirs is None:
        return Chain(False, "no ETM+/TIRS overlap in this series — the 2013 boundary is untestable",
                     offsets, ci, r["orphans"])

    # etm+ - tirs = d  =>  an ETM+ value sits d K above a TIRS one, so subtract d to land on TIRS.
    d = float(etm_tirs["offset_K"])
    offsets["etm+"] = -d
    ci["etm+"] = tuple(etm_tirs["ci"])

    if etm_tm is not None:
        d2 = float(etm_tm["offset_K"])
        lo, hi = etm_tm["ci"]
        if lo * hi > 0:
            # etm+ - tm = d2  =>  tm sits -d2 above etm+; onto TIRS: (+d2) then (-d)
            offsets["tm"] = d2 - d
            ci["tm"] = (lo - d, hi - d)
        else:
            # ⚠ CI spans zero. Applying it would be fitting noise; the honest correction is the
            # ETM+ one alone, and the TM era then carries this pair's width as unquantified.
            offsets["tm"] = -d
            ci["tm"] = None
    return Chain(True,
                 f"every instrument is linked; ETM+ is corrected by {offsets['etm+']:+.3f} K onto "
                 "the TIRS scale",
                 offsets, ci, [])


def harmonised(series_path=None) -> tuple[pd.DataFrame, Chain]:
    """The archive with every scene put on the TIRS radiometric scale. Refuses if it cannot be."""
    c = chain(series_path)
    d = cross_sensor.load(series_path)
    d["value_raw"] = d["value"]
    d["offset_K"] = d.sensor.map(c.offsets).fillna(0.0)
    d["value"] = d.value_raw + d.offset_K
    return d, c


# =======================================================================================
# Hobday, on the record that can carry it
# =======================================================================================

def crw_daily() -> pd.Series:
    """CRW's daily SST for the Reserve cell, from the cached grid. Gap-free is CHECKED, not hoped.

    ⚠ ``marineHeatWaves.detect`` takes an ordinal time vector and an equal-length temperature
    vector and assumes they are consecutive days. Handing it a series with holes silently shifts
    every event: the function has no way to know that index i+1 is eleven days after index i.
    A missing day is therefore filled with NaN and the count of fills is reported.
    """
    from ..sources import crw

    d = crw.gridded_series("CRW_SST")
    if d.empty:
        raise FileNotFoundError("no CRW gridded cache — see aqaba_chl.sources.crw.GRIDDED_DIR")
    s = pd.Series(d.CRW_SST.to_numpy(float), index=pd.DatetimeIndex(d.time)).sort_index()
    s = s[~s.index.duplicated()]
    full = pd.date_range(s.index.min(), s.index.max(), freq="D")
    return s.reindex(full)


def _detect():
    """``marineHeatWaves.detect``, made to run on NumPy 2. **The algorithm is untouched.**

    ⚠⚠ **``marineHeatWaves`` 0.28 predates NumPy 2 and does not run under it.** Three edits, all
    textual, none touching the algorithm:

    ```text
      doy[tt]    = doy_leapYear[(month_leapYear == month[tt]) * ...]     -> ...[0]
      doyClim[i] = doy_leapYear[(month_leapYear == monthClim[i]) * ...]  -> ...[0]
      np.NaN                                                            -> np.nan   (x4)
    ```

    NumPy ≤ 1.24 silently unwrapped a one-element array assigned into a scalar slot; NumPy 2
    raises ``ValueError: setting an array element with a sequence`` from inside the day-of-year
    mapping, several frames from anything a caller controls. Both masks match **exactly one** day
    by construction, so ``[0]`` is a no-op on the mathematics. ``np.NaN`` was removed outright in
    NumPy 2.0 and ``np.nan`` is the same object.

    ⚠ **Why patch rather than reimplement.** The brief says to use the reference implementation
    rather than re-deriving Hobday, and a hand-rolled version that disagreed by one event would be
    indefensible. Patching two indexing expressions keeps their code the authority. ⚠ **Why patch
    rather than pin NumPy 1.** The rest of this project is on NumPy 2 and downgrading it for one
    module would be a far larger change with a far larger blast radius.

    ⚠ This is a **runtime rewrite of an installed third-party function** and it is ugly on
    purpose. It is kept here, in the open, rather than as an edit to ``site-packages`` that no
    checkout would reproduce. If ``marineHeatWaves`` ever ships a NumPy 2 release, delete this
    function and call ``mhw.detect`` directly; ``tests/test_heatwaves.py`` pins the behaviour
    either way.
    """
    import inspect

    import marineHeatWaves as mhw

    src = inspect.getsource(mhw.detect)
    patched = src.replace(
        "doy[tt] = doy_leapYear[(month_leapYear == month[tt]) * (day_leapYear == day[tt])]",
        "doy[tt] = doy_leapYear[(month_leapYear == month[tt]) * (day_leapYear == day[tt])][0]",
    ).replace(
        "doyClim[i] = doy_leapYear[(month_leapYear == monthClim[i]) * "
        "(day_leapYear == dayClim[i])]",
        "doyClim[i] = doy_leapYear[(month_leapYear == monthClim[i]) * "
        "(day_leapYear == dayClim[i])][0]",
    ).replace("np.NaN", "np.nan")
    if patched == src:                      # upstream has fixed it — use theirs unchanged
        return mhw.detect
    ns = dict(mhw.__dict__)
    exec(compile(patched, mhw.__file__, "exec"), ns)   # noqa: S102 — their source, two indexes
    return ns["detect"]


def hobday(s: pd.Series, clim_base: tuple[int, int] = CLIM_BASE) -> dict:
    """The reference implementation, on a daily series. Returns its ``mhw`` and ``clim`` dicts.

    ⚠ **We do not reimplement Hobday.** ``marineHeatWaves`` is Eric Oliver's implementation, the
    one the 2016 paper is distributed with; a hand-rolled version that disagreed by one event
    would be indefensible in a report meant to be trusted. What is ours is the input series, the
    base period and the decision about which record may carry the method at all.
    """
    t = np.array([d.toordinal() for d in s.index.to_pydatetime()])
    # ⚠ A WRITABLE copy. ``detect`` pads and interpolates the array in place, and a
    # pandas-backed view is read-only — which surfaces as
    # ``ValueError: assignment destination is read-only`` from inside their code.
    temp = np.array(s.to_numpy(float), copy=True)

    lo = max(clim_base[0], s.index.min().year)
    hi = min(clim_base[1], s.index.max().year)
    if hi - lo < 9:
        raise ValueError(f"climatology base {lo}-{hi} is under 10 years — refusing to fit a "
                         "seasonally varying 90th percentile on it")
    events, clim = _detect()(t, temp, climatologyPeriod=[lo, hi], **HOBDAY)
    return {"events": events, "clim": clim, "base": (lo, hi),
            "n_filled": int(np.isnan(temp).sum()), "n_days": len(temp)}


def events_frame(res: dict) -> pd.DataFrame:
    """Hobday's event dict as one row per event, with the metrics the brief names."""
    e = res["events"]
    if not e["n_events"]:
        return pd.DataFrame()
    return pd.DataFrame({
        "start": pd.to_datetime([pd.Timestamp.fromordinal(int(x)) for x in e["time_start"]]),
        "end": pd.to_datetime([pd.Timestamp.fromordinal(int(x)) for x in e["time_end"]]),
        "peak": pd.to_datetime([pd.Timestamp.fromordinal(int(x)) for x in e["time_peak"]]),
        "duration_d": e["duration"],
        "intensity_mean_K": e["intensity_mean"],
        "intensity_max_K": e["intensity_max"],
        "intensity_cumulative_Kd": e["intensity_cumulative"],
        "rate_onset_K_per_d": e["rate_onset"],
        "rate_decline_K_per_d": e["rate_decline"],
        "category": e["category"],
    })


# =======================================================================================
# What a sparse record CAN say: exceedance at the times it observed
# =======================================================================================

def exceedance(obs: pd.Series, clim_thresh: pd.Series) -> dict:
    """Fraction of OBSERVED scenes above a daily 90th-percentile threshold, by year and era.

    ⚠⚠ **This is not a heatwave statistic and must never be presented as one.** An exceedance
    fraction says how often the scenes we happened to acquire were hot. It cannot say how long
    anything lasted, and it inherits every bias in *when* Landsat acquires — a cloud-free
    mid-morning overpass is not a random sample of days. It is reported because it is the honest
    upper limit of what an 8-16 day record supports, and because the alternative on offer is
    interpolating to daily and calling the result an event.
    """
    j = pd.concat([obs.rename("obs"), clim_thresh.rename("thr")], axis=1, join="inner").dropna()
    if j.empty:
        return {"n": 0, "verdict": "no day where both an observation and a threshold exist"}
    over = j.obs > j.thr
    by_year = (pd.DataFrame({"over": over, "year": j.index.year})
               .groupby("year").over.agg(["sum", "size"]))
    by_year["frac"] = by_year["sum"] / by_year["size"]
    return {"n": len(j), "n_over": int(over.sum()), "frac": float(over.mean()),
            "by_year": by_year,
            "verdict": (f"{int(over.sum())} of {len(j)} observed scenes ({100 * over.mean():.1f}%) "
                        "sat above CRW's seasonally varying 90th percentile for their day")}


# =======================================================================================
# Degree Heating Weeks, two routes
# =======================================================================================

def dhw_from_daily(s: pd.Series, mmm: pd.Series) -> pd.Series:
    """CRW's DHW recipe on a daily series: 12-week accumulation of HotSpots >= 1 K, over 7.

    ``mmm`` is the maximum monthly mean climatology indexed by month, which is CRW's own baseline
    for HotSpot. Computing DHW from a *different* baseline and then differencing it against CRW's
    would be the two-routes error this project keeps meeting: the disagreement would be the
    baselines, not the products.
    """
    hs = s - s.index.month.map(mmm).to_numpy(float)
    hs = hs.where(hs >= DHW_HOTSPOT_FLOOR_K, 0.0)
    return hs.rolling(f"{DHW_WINDOW_DAYS}D", min_periods=1).sum() / 7.0


def maximum_monthly_mean(s: pd.Series, base: tuple[int, int]) -> pd.Series:
    """The MMM climatology: mean per calendar month over the base period, then the max month."""
    b = s[(s.index.year >= base[0]) & (s.index.year <= base[1])]
    monthly = b.groupby(b.index.month).mean()
    return pd.Series(float(monthly.max()), index=range(1, 13))


def dhw_two_routes() -> dict:
    """Ours against CRW's published DHW for the same cell and the same days."""
    from ..qc.checks import two_routes
    from ..sources import crw

    theirs = crw.gridded_series("CRW_DHW")
    if theirs.empty:
        return {"status": "no cached CRW_DHW"}
    s = crw_daily()
    # ⚠ Clamp to what the record actually holds rather than assuming it reaches CRW's base.
    lo = max(MMM_BASE[0], int(s.index.min().year))
    hi = min(MMM_BASE[1], int(s.index.max().year))
    mmm = maximum_monthly_mean(s.dropna(), (lo, hi))
    ours = dhw_from_daily(s, mmm)
    b = pd.Series(theirs.CRW_DHW.to_numpy(float), index=pd.DatetimeIndex(theirs.time))
    r = two_routes(ours, b, name_a="our DHW from CRW SST", name_b="CRW published DHW",
                   statistic_a="degree heating weeks", statistic_b="degree heating weeks")
    r["MMM base used"] = f"{lo}-{hi} (CRW's standard is {MMM_BASE[0]}-{MMM_BASE[1]})"
    r["MMM value"] = f"{float(mmm.iloc[0]):.3f} °C"
    r["⚠ what this does and does not test"] = (
        "BOTH ROUTES START FROM CRW'S OWN SST, so this validates our DHW ARITHMETIC against "
        "theirs and nothing else — it is NOT an independent check of the temperature. Any "
        f"residual is the MMM baseline first: ours is computed over {lo}-{hi} from the cached "
        "grid, and CRW's operational MMM is a re-centred product of its own.")
    return r


# =======================================================================================
# The gate
# =======================================================================================

def cadence(d: pd.DataFrame) -> dict:
    """Can our own record carry Hobday? Measured, and the answer decides the whole variable."""
    day = pd.DatetimeIndex(d.date).normalize().unique().sort_values()
    gaps = np.diff(day.to_numpy().astype("datetime64[D]").astype(int))
    per_year = pd.Series(1, index=day).groupby(day.year).size()
    return {
        "observed days": len(day),
        "span_years": round((day.max() - day.min()).days / 365.25, 1),
        "median gap (days)": int(np.median(gaps)) if gaps.size else 0,
        "mean gap (days)": round(float(gaps.mean()), 1) if gaps.size else 0.0,
        "longest gap (days)": int(gaps.max()) if gaps.size else 0,
        "days per year, median": int(per_year.median()),
        "years with <12 observed days": int((per_year < 12).sum()),
        "fraction of calendar days observed":
            f"{100 * len(day) / ((day.max() - day.min()).days + 1):.2f}%",
        "⚠ Hobday needs": f"a consecutive daily series; minDuration is "
                          f"{HOBDAY['minDuration']} days and maxGap is {HOBDAY['maxGap']}",
    }


def run(series_path=None) -> dict:
    d, c = harmonised(series_path)
    out: dict = {"chain": c, "cadence": cadence(d), "n_scenes": len(d),
                 "span": (str(d.date.min().date()), str(d.date.max().date()))}

    try:
        s = crw_daily()
        res = hobday(s)
        out["crw"] = res
        out["crw_events"] = events_frame(res)
        thr = pd.Series(res["clim"]["thresh"], index=s.index)
        obs = d.groupby(pd.DatetimeIndex(d.date).normalize()).value.mean()
        out["exceedance"] = exceedance(obs, thr)
        out["exceedance_raw"] = exceedance(
            d.groupby(pd.DatetimeIndex(d.date).normalize()).value_raw.mean(), thr)
    except Exception as exc:  # noqa: BLE001 — the gate still reports without the daily record
        out["crw_error"] = f"{type(exc).__name__}: {exc}"

    out["dhw"] = dhw_two_routes()
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--series", default=None,
                    help="thermal archive CSV. ⚠ the registered NON_WATER run leaves TIRS "
                         "unlinked; pass the land-rule file to cross 2013")
    ap.add_argument("--write", action="store_true", help=f"write {OUT}")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")

    r = run(args.series)
    c: Chain = r["chain"]

    print("=" * 80)
    print("VARIABLE G — MARINE HEATWAVES, Hobday et al. (2016)")
    print("=" * 80)
    print(f"  our record   {r['span'][0]} → {r['span'][1]}, {r['n_scenes']:,} scenes")

    print("\n  GATE G1a — DOES THE INSTRUMENT CHAIN CLOSE?")
    print(f"    {'✅ YES' if c.closes else '❌ NO'} — {c.reason}")
    for sensor, off in sorted(c.offsets.items()):
        band = c.ci.get(sensor)
        if band is not None:
            note = f"measured, CI [{band[0]:+.3f}, {band[1]:+.3f}]"
        elif sensor == "tirs":
            note = "the reference scale — nothing to correct onto itself"
        else:
            # ⚠ TM inherits ETM+'s correction because TM is only linked to TIRS *through* ETM+.
            # Its own TM-ETM+ term spans zero and is therefore NOT applied — which is a different
            # statement from "no correction applied", and the two must not read the same.
            note = ("inherited via ETM+; its own TM−ETM+ term spans zero and is NOT applied, "
                    "so this era carries that width unquantified")
        print(f"      {sensor:<6} {off:+.3f} K onto the TIRS scale   {note}")
    if not c.closes:
        print("\n    ⚠⚠ REFUSING to accumulate anything across the unlinked boundary. DHW is an")
        print("       integral; an uncalibrated 0.8 K step does not average out of it. Re-run")
        print("       with --series data/processed/thermal_archive_land.csv, where the chain")
        print("       closes, and carry that criterion change into every figure.")

    print("\n  GATE G1b — CAN OUR RECORD CARRY THE HOBDAY DEFINITION?")
    for k, v in r["cadence"].items():
        print(f"      {k:<38} {v}")
    print("    ❌ NO. Duration, onset rate, decline rate and cumulative intensity are all")
    print("       integrals over CONSECUTIVE DAYS. This record observes a few percent of them.")
    print("       Interpolating to daily would manufacture the very quantity being measured.")

    if "crw" in r:
        res, ev = r["crw"], r["crw_events"]
        print("\n  HOBDAY ON THE RECORD THAT CAN CARRY IT — CRW CoralTemp, the Reserve cell")
        print(f"      series            {res['n_days']:,} consecutive days, "
              f"{res['n_filled']:,} missing and filled with NaN")
        clipped = tuple(res["base"]) != CLIM_BASE
        print(f"      climatology base  {res['base'][0]}-{res['base'][1]}  "
              + (f"(⚠ CLIPPED — the cached grid cannot reach the {CLIM_BASE[0]}-"
                 f"{CLIM_BASE[1]} standard)" if clipped else "(the registered 30-year standard)"))
        print(f"      events            {len(ev):,}")
        if len(ev):
            print(f"      total MHW days    {int(ev.duration_d.sum()):,}")
            print(f"      longest           {int(ev.duration_d.max())} d, "
                  f"{ev.loc[ev.duration_d.idxmax(), 'start'].date()}")
            print(f"      most intense      {ev.intensity_max_K.max():.2f} K on "
                  f"{ev.loc[ev.intensity_max_K.idxmax(), 'peak'].date()}")
            print("      by category       "
                  + ", ".join(f"{k} {int(v)}"
                              for k, v in ev.category.value_counts().items()))
            print("\n      the five largest by cumulative intensity:")
            top = ev.nlargest(5, "intensity_cumulative_Kd")
            for _, e in top.iterrows():
                print(f"        {e.start.date()} → {e.end.date()}  {int(e.duration_d):>3} d  "
                      f"max {e.intensity_max_K:.2f} K  cum {e.intensity_cumulative_Kd:.1f} K·d  "
                      f"{e.category}")

        x, xr_ = r["exceedance"], r["exceedance_raw"]
        print("\n  WHAT OUR OWN RECORD CAN SAY — exceedance at observed times, NOT events")
        print(f"      harmonised   {x['verdict']}")
        print(f"      uncorrected  {xr_['verdict']}")
        print(f"      ⚠ the {abs(x['frac'] - xr_['frac']) * 100:.1f} pp difference between those "
              "two lines IS the cross-sensor correction.")
        print("      ⚠ NOT a heatwave frequency. Landsat's cloud-free mid-morning overpasses are")
        print("        not a random sample of days, and no duration is measurable from them.")
    else:
        print(f"\n  ⚠ CRW daily record unavailable: {r.get('crw_error')}")

    print("\n  DHW — TWO ROUTES")
    dhw = r["dhw"]
    print(f"      {dhw.get('verdict', dhw.get('status'))}")
    if "⚠ what this does and does not test" in dhw:
        print(f"      ⚠ {dhw['⚠ what this does and does not test']}")

    if args.write and "crw_events" in r and len(r["crw_events"]):
        OUT.parent.mkdir(parents=True, exist_ok=True)
        r["crw_events"].to_csv(OUT, index=False)
        print(f"\n  wrote {OUT}")

    print("\n  ⚠⚠ WHAT MAY NOT BE CLAIMED FROM THIS RUN")
    print("     · no Hobday event metric from OUR record — the cadence gate above says why")
    print("     · no reserve-scale heatwave claim from CRW — one 5 km cell is ~10x the Reserve")
    print("     · no 42-year MHW climatology under the registered buffer rule — the chain is open")
    print("     · the DHW agreement above tests our arithmetic, not our temperature")
    return 0 if c.closes else 2


if __name__ == "__main__":
    sys.exit(main())

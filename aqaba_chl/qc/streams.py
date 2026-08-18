"""The stream registry — every measurement series this project holds, and how to load one.

    from aqaba_chl.qc import streams
    streams.load("crw_gridded")          # -> StreamData, or raises NotHeld

A **stream** is not the same object as a **source**. ``docs/method/source-inventory.md`` has one row per
provider and answers *does this cover our box*; a stream is a series of values with a time axis
that quality control can actually be run against. The two lists differ in both directions and the
difference is load-bearing:

```text
  a source with no stream     GFW (blocked), FAO (annual national statistics), the water
                              geometry itself — nothing to flag, and the page says why
  a stream with no source     our own Landsat thermal record. It is the one we ORIGINATE, so it
                              has no inventory row, and it is the stream most in need of QC
  one source, many streams    CRW publishes a virtual station AND a 5 km grid, on different
                              geometries with different estimands. Two pages, never merged
```

⚠ **A stream that is not held is not a stream that is clean.** :exc:`NotHeld` carries the reason
and :mod:`aqaba_chl.qc.report` prints it as its own outcome. Collapsing "we have no data" into a
zero-flag table is the exact shape of the silent failure this project has now recorded seventeen
times.

⚠ **Loaders read from disk and cache. They do not fetch — there is no exception.** A reliability
report must be re-derivable from the bytes a probe already saved; one that quietly re-downloaded
would describe a different record from the one the inventory row beside it describes. Occurrence
records are the awkward case, because the Gate 1 probes deliberately cache only the ``/statistics``
aggregate: those loaders call ``occurrences(fetch=False)``, which reads the cache **or raises with
the command to populate it**. A stream that has never been pulled renders as ⬛ no series, with
that command on the page.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .. import config
from ..sources import BOXES
from ..sources.record import Role
from . import qartod


class NotHeld(Exception):
    """The stream's data is not on this machine. The reason is the message, and it is printed."""


@dataclass(slots=True)
class Variable:
    """One measured quantity inside a stream, with the QARTOD config that screens it."""

    values: pd.Series                      # time-indexed
    units: str
    cfg: qartod.Config
    what: str = ""
    #: Per-record position, where the stream has one. Only casts and occurrences do.
    lon: pd.Series | None = None
    lat: pd.Series | None = None
    #: Set when zero is a real reading for this quantity, so ``checks.sentinel`` does not flag it.
    zero_is_real: bool = False


@dataclass(slots=True)
class StreamData:
    """What a loader returns: the variables, and whatever the project checks need to run."""

    variables: dict[str, Variable]
    #: Era label aligned with ``era_var``'s index — the input to ``checks.era_step``.
    era: pd.Series | None = None
    era_var: str | None = None
    era_what: str = ""
    #: The series the era check should run on, when it must not be the raw values. ⚠ For any
    #: stream with a seasonal cycle this has to be an ANOMALY: two eras that sampled different
    #: months differ in raw mean for reasons that have nothing to do with the instrument, and the
    #: step the check then reports is the sampling calendar.
    era_values: pd.Series | None = None
    #: Measured facts to print above the flag tables. Free-form, one row each.
    facts: dict[str, object] = field(default_factory=dict)
    #: Sentences a reader must carry with the numbers.
    caveats: list[str] = field(default_factory=list)


#: The four kinds of absence this project distinguishes. ⚠ ``no credential`` and ``genuinely
#: empty`` imply different next actions — one is an owner action, the other is a Gate 1 answer —
#: so a stream with no fitness answer names WHICH kind it is rather than going blank.
ABSENCE_KINDS = ("no credential", "no time axis", "never ingested by decision", "genuinely empty")

FIT, NOT_FIT, UNKNOWN = "FIT", "NOT FIT", "UNKNOWN"
GRADES = (FIT, NOT_FIT, UNKNOWN)


@dataclass(frozen=True, slots=True)
class Fitness:
    """Fit FOR WHAT — the verdict a clean flag table does not give you.

    ⚠⚠ **A flag table is a statement about VALUES, not about fitness for a purpose.** ERA5 flags
    CLEAN and every one of its cells over this water is part land: well-behaved, and wrong for
    fine coastal work. The two verdicts are different objects, and collapsing them is banned by
    ``docs/method/deliverables-checklist.md`` §0.

    ⚠ **A verdict with no purpose attached is not a verdict, and a blank one reads as a pass.**
    Both are refused in :meth:`__post_init__` rather than at render time, because the registry
    below is the boundary: a stream added without an honest verdict has to fail on **import**,
    where somebody notices, rather than ship a silent pass on a page.

    The grade is its own field and not a prefix on the prose, on purpose.
    :func:`aqaba_chl.qc.report.render_summary` publishes the flag-clean-but-unfit count, and a
    headline number recovered by parsing the front of a sentence is the exact shape of silent
    failure this layer exists to catch.
    """

    grade: str             #: one of :data:`GRADES`
    purpose: str           #: fit for WHAT — the claim this project's deliverables need from it
    because: str           #: one line, drawn from the stream's own caveats
    absence: str = ""      #: one of :data:`ABSENCE_KINDS`; required when the grade is UNKNOWN

    def __post_init__(self) -> None:
        if self.grade not in GRADES:
            raise ValueError(f"fitness grade {self.grade!r} is not one of {GRADES}")
        if not self.purpose.strip():
            raise ValueError(f"a {self.grade} verdict with no purpose attached is not a verdict")
        if not self.because.strip():
            raise ValueError(f"a {self.grade} verdict for {self.purpose!r} carries no reason")
        if (self.grade == UNKNOWN) != bool(self.absence):
            raise ValueError(f"{UNKNOWN} needs one of {ABSENCE_KINDS}, and only {UNKNOWN} takes "
                             f"one; got grade={self.grade!r} absence={self.absence!r}")
        if self.absence and self.absence not in ABSENCE_KINDS:
            raise ValueError(f"absence kind {self.absence!r} is not one of {ABSENCE_KINDS}")

    def __str__(self) -> str:
        return (f"{self.grade} for {self.purpose} — {self.because}"
                + (f"  [absence: {self.absence}]" if self.absence else ""))


@dataclass(slots=True)
class Stream:
    """One page of the reliability report."""

    key: str
    name: str
    role: Role
    what: str                              # one line: what the series IS
    provenance: str                        # the command or path that produces it
    licence: str                           # the verdict, from sources.licences where one exists
    load: Callable[[], StreamData]
    #: The verdict a clean flag table does not give. Required, so a stream cannot be registered
    #: without one — see :class:`Fitness`.
    fitness: Fitness
    #: ``(delivered_grid_m, instrument_footprint_m)`` where the product is resampled. None where
    #: the question does not arise — a tide gauge has no grid.
    grid_vs_instrument: tuple[float, float] | None = None
    #: ``checks.two_routes`` spec: the other route to the same quantity, as a callable returning
    #: ``(a, b, name_a, name_b, statistic_a, statistic_b)``.
    two_routes: Callable[[], tuple] | None = None
    #: ``qartod.multi_variate`` spec: ``(primary_var, companion_callable, roc_p, roc_c, name_c)``.
    multi_variate: tuple | None = None
    #: Why a check cannot run for this stream. Keyed by check name; printed in place of a verdict.
    not_applicable: dict[str, str] = field(default_factory=dict)
    inventory_row: str | None = None       # the sources/ probe that owns the row, if any


# =======================================================================================
# Loaders
# =======================================================================================

def _need(path, what: str):
    if not path.exists():
        raise NotHeld(f"{what} — expected at {path.relative_to(config.PROJECT_ROOT)}")
    return path


# --- our own thermal record ------------------------------------------------------------

def _load_thermal() -> StreamData:
    """The 42-year Landsat archive at 120 m common aggregation. The one stream we originate."""
    from .cross_sensor import ARCHIVE, anomalies, load

    _need(ARCHIVE, "the thermal archive series has not been ingested")
    d = load(ARCHIVE)
    v = pd.Series(d.value.to_numpy(float), index=pd.DatetimeIndex(d.date))
    return StreamData(
        variables={"sea_surface_temperature": Variable(
            v, "°C", qartod.THERMAL, "scene mean over the registered open-water patch")},
        era=pd.Series(d.instrument.to_numpy(), index=v.index),
        era_var="sea_surface_temperature",
        # ⚠ ANOMALIES, not raw scene means. TM's usable scenes are not seasonally balanced against
        # TIRS's, so a raw difference of era means is partly a difference of sampling calendars.
        era_values=pd.Series(anomalies(d).to_numpy(), index=v.index),
        era_what=("instrument (TM / ETM+ / TIRS) — the boundary Variable G accumulates across. "
                  "⚠ The DEFINITIVE treatment is `python -m aqaba_chl.qc.cross_sensor`, which "
                  "also restricts each pair to its operating-period intersection and blocks by "
                  "month and path/row; this page runs the plain adjacent-pair check"),
        facts={
            "scenes": f"{len(d):,}",
            "instruments": ", ".join(f"{k} {n}" for k, n in d.instrument.value_counts().items()),
            "aggregation": "120 m (the coarsest instrument in the archive), NOT the 30 m grid",
            "buffer rule": "NON_WATER (registered). The alternative LAND rule holds "
                           f"{_land_rule_scenes()} scenes against this run's {len(d):,} — see "
                           "aqaba_chl.thermal.archive.DistanceFrom",
        },
        caveats=[
            ("This is the ONE stream in this report that we originate, so nobody else's QC has "
             "seen it. That is the argument for running the layer on it first."),
            ("Scene means over an open-water patch, NOT a Reserve-scale product and NOT a daily "
             "series — the cadence is 8-16 days and the 2012 gap is a whole year wide."),
        ],
    )


# --- NOAA Coral Reef Watch --------------------------------------------------------------

#: The virtual station's columns, and the config each is screened with. ⚠ ``dhw`` and ``hs`` are
#: arithmetic functions of the SST field, which is why the multi-variate test refuses them.
_VS_VARS = {
    "sst_min": (qartod.SST_ANALYSIS, "°C", "polygon MINIMUM, not a mean"),
    "sst_max": (qartod.SST_ANALYSIS, "°C", "polygon MAXIMUM, not a mean"),
    "sst_at_90th_hs": (qartod.SST_AT_MOVING_PIXEL, "°C",
                       "SST at the 90th-percentile hotspot pixel — ⚠ that pixel MOVES"),
    "ssta_at_90th_hs": (qartod.SST_ANOMALY, "K", "anomaly at that pixel"),
    "hs_90th": (qartod.HOTSPOT, "K", "Coral Bleaching HotSpot, 90th percentile"),
    "dhw_from_90th_hs": (qartod.DHW, "°C-weeks", "Degree Heating Weeks"),
    "baa_7day_max": (None, "class", "Bleaching Alert Area, an ordinal class 0-4"),
}


def _load_crw_vs() -> StreamData:
    from ..sources import crw
    from ..sources._http import cache_dir

    path = _need(cache_dir("crw") / "gulf_of_aqaba_vs.txt",
                 "the CRW virtual station has not been fetched — run sources.crw")
    rows = crw.parse_virtual_station(path.read_text())
    if not rows:
        raise NotHeld("the cached virtual-station file holds no parseable data rows")

    idx = pd.DatetimeIndex([dt.date(y, m, d) for y, m, d, _ in rows])
    vals = np.array([v for *_, v in rows], float)
    cols = crw.VS_COLUMNS[3:]

    variables = {}
    for i, name in enumerate(cols):
        cfg, units, what = _VS_VARS.get(name, (None, "", ""))
        if cfg is None:
            continue
        variables[name] = Variable(pd.Series(vals[:, i], index=idx), units, cfg, what,
                                   zero_is_real=name in ("hs_90th", "dhw_from_90th_hs"))

    # The blend eras, which are a property of the PRODUCT and not of the water. Every one of them
    # is a different instrument suite, so this is the same question as the Landsat boundary.
    era = pd.Series(index=idx, dtype=object)
    for label, (lo, hi) in crw.GRIDDED_ERAS.items():
        era[(idx >= lo) & (idx < hi)] = label

    return StreamData(
        variables=variables,
        era=era, era_var="sst_max",
        era_what="the three-way blend behind CoralTemp: OSTIA reanalysis → NESDIS reprocessed → "
                 "NESDIS operational NRT",
        facts={"daily rows": f"{len(rows):,}",
               "span": f"{idx.min().date()} → {idx.max().date()}",
                "polygon centre": "34.625 E, 28.600 N — MID-GULF, ~92 km from the Reserve",
               "⚠ there is no mean SST column": "the series is a polygon min/max plus a "
                                                "90th-percentile hotspot value"},
        caveats=[
            ("A basin statistic wearing a place name. It is not a record 'for Aqaba' and no "
             "reserve-scale claim may be sourced from it."),
            ("MIN/MAX, not a mean. Differencing it against our Reserve mean returns a plausible "
             "number that is not a bias — checks.two_routes refuses the comparison by design."),
            ("Header dates are YYYY DD MM while data rows are YYYY MM DD. Only the data block is "
             "parsed here."),
        ],
    )


def _load_crw_gridded() -> StreamData:
    from ..sources import crw

    variables, spans = {}, []
    cfgs = {"CRW_SST": (qartod.SST_ANALYSIS, "°C", False),
            "CRW_SSTANOMALY": (qartod.SST_ANOMALY, "K", False),
            "CRW_DHW": (qartod.DHW, "°C-weeks", True),
            "CRW_HOTSPOT": (qartod.HOTSPOT, "K", True)}
    for var, (cfg, units, zero_ok) in cfgs.items():
        d = crw.gridded_series(var)
        if d.empty:
            continue
        s = pd.Series(d[var].to_numpy(float), index=pd.DatetimeIndex(d.time))
        variables[var] = Variable(s, units, cfg,
                                  f"the single 0.05° cell containing the Reserve "
                                  f"({crw.RESERVE_CELL_LAT} N, {crw.RESERVE_CELL_LON} E)",
                                  zero_is_real=zero_ok)
        spans.append((s.index.min(), s.index.max()))
    if not variables:
        raise NotHeld("no CRW gridded year-chunks are cached — see sources.crw.GRIDDED_DIR")

    sst = variables["CRW_SST"].values
    era = pd.Series(index=sst.index, dtype=object)
    for label, (lo, hi) in crw.GRIDDED_ERAS.items():
        era[(sst.index >= lo) & (sst.index < hi)] = label

    return StreamData(
        variables=variables, era=era, era_var="CRW_SST",
        era_what=("the CoralTemp blend seams. ⚠ BOTH are now testable: the 1985-2012 backfill "
                  "brought the 2002 OSTIA → NESDIS boundary inside the cached span, and it is "
                  "the one that matters commercially — everything before it is non-commercial "
                  "Met Office OSTIA"),
        facts={"variables cached": ", ".join(variables),
               "span": f"{min(a for a, _ in spans).date()} → {max(b for _, b in spans).date()}",
               "cell": "34.95-35.00 E — its EASTERN HALF IS INLAND JORDAN, and CoralTemp still "
                       "publishes a blended value there",
               "⚠ partial years, recovered": "1985 starts 1985-04-01 and 2026 ends at the "
                                             "product's last day. ERDDAP 404s a whole-year "
                                             "request that straddles either edge; the window is "
                                             "clamped to the dataset's declared coverage"},
        caveats=[
            ("CoralTemp is a NIGHT-ONLY analysis and our Landsat record is a ~08:11 UTC daytime "
             "overpass. Their absolute difference measures the diurnal cycle, not a bias."),
            ("One 0.05° cell is ~27 km² against a 2.8 km² Reserve — 10x. Context and "
             "cross-validation at basin scale, never a reserve-scale product."),
            ("1985-2002 is Met Office OSTIA, academic research only. A paid deliverable starts "
             "at 2002-06-01."),
        ],
    )


# --- PSMSL -------------------------------------------------------------------------------

def _load_psmsl() -> StreamData:
    from ..sources import psmsl
    from ..sources._http import cache_dir

    files = sorted(cache_dir("psmsl").glob("*.metdata"))
    if not files:
        raise NotHeld("no PSMSL station files are cached — run sources.psmsl")

    variables, n_sentinel = {}, 0
    for f in files:
        # ⚠ PARSED WITHOUT THE SENTINEL FILTER, on purpose. psmsl.parse_series drops -99999 and
        # that is correct for the probe; a reliability report that never saw them would publish a
        # clean sentinel check on a record that is full of them.
        rows = []
        for line in f.read_text().splitlines():
            parts = [p.strip() for p in line.split(";")]
            if len(parts) < 2:
                continue
            try:
                rows.append((float(parts[0]), float(parts[1])))
            except ValueError:
                continue
        if not rows:
            continue
        t = np.array([r[0] for r in rows])
        v = np.array([r[1] for r in rows])
        n_sentinel += int((v == psmsl.MISSING).sum())
        # Decimal years -> timestamps. PSMSL centres each monthly value in its month.
        idx = pd.DatetimeIndex([pd.Timestamp(int(y), 1, 1) + pd.Timedelta(days=(y % 1) * 365.25)
                                for y in t])
        s = pd.Series(v, index=idx)
        # ⚠ A PER-STATION config. These are METRIC files, whose datum is whatever the national
        # authority uses; the RLR band would flag every value. See qartod.sea_level_metric.
        variables[f"sea_level_{f.stem}"] = Variable(
            s, "mm", qartod.sea_level_metric(s),
            f"PSMSL station {f.stem}, metric datum, monthly means")

    if not variables:
        raise NotHeld("the cached PSMSL files hold no parseable values")
    return StreamData(
        variables=variables,
        facts={"stations cached": len(variables),
               "-99999 sentinels present in the raw files": f"{n_sentinel:,}",
               "Jordanian gauges": "0 — every PSMSL holding in this gulf is at the Israeli end"},
        caveats=[
            ("Monthly means. The tidal signal has been averaged out by construction, so this "
             "cannot supply the tide-stage covariate it was brought in for."),
            ("Metric datum, not RLR. Metric-only stations have no datum continuity and MUST NOT "
             "be spliced together to manufacture a longer record."),
            "The licence is UNVERIFIED — no terms were found anywhere on psmsl.org.",
        ],
    )


# --- EOT20 tide stage ---------------------------------------------------------------------

def _load_tides() -> StreamData:
    path = _need(config.PROCESSED / "overpass_tide.csv",
                 "the overpass tide covariate has not been written — run sources.tides --write")
    d = pd.read_csv(path, parse_dates=["time_utc"]).sort_values("time_utc")
    # ⚠ Several sensors share an overpass minute, so the raw file has duplicate timestamps. A
    # rate-of-change or flat-line test on duplicated instants measures the duplication.
    d = d.drop_duplicates(subset="time_utc")
    v = pd.Series(d.tide_m.to_numpy(float), index=pd.DatetimeIndex(d.time_utc))
    return StreamData(
        variables={"tide_height": Variable(v, "m", qartod.TIDE_HEIGHT,
                                           "EOT20 predicted height at each acquisition instant")},
        facts={"acquisitions": f"{len(d):,} unique instants of {len(pd.read_csv(path)):,} rows",
               "range": f"{v.min():+.2f} … {v.max():+.2f} m",
                "extrapolated from the nearest wet cell": f"{int(d.extrapolated.sum()):,}",
               "nearest wet cell": "29.375 N, 34.875 E — 11.1 km from the Reserve"},
        caveats=[
            ("A MODEL OUTPUT, not a measurement. These tests can find a bug in our extraction; a "
             "tide model has no drift, no fouling and no calibration to lose."),
            ("EOT20 is 0.125° = 13.9 km and has no wet cell at the Reserve. The extrapolation is "
             "justified by a measured spatial-uniformity budget, not by hope."),
        ],
    )


# --- ERA5 -----------------------------------------------------------------------------------

#: The ERA5 short names held on disk, with the config each is screened by.
_ERA5_VARS = {
    "slhf": (qartod.HEAT_FLUX, "J m⁻² h⁻¹", "surface latent heat flux"),
    "sshf": (qartod.HEAT_FLUX, "J m⁻² h⁻¹", "surface sensible heat flux"),
    "ssr": (qartod.SOLAR_FLUX, "J m⁻² h⁻¹", "surface net solar radiation — zero every night"),
    "str": (qartod.HEAT_FLUX, "J m⁻² h⁻¹", "surface net thermal radiation"),
}


def _load_era5() -> StreamData:
    import xarray as xr

    files = sorted((config.RAW / "era5").glob("*.nc"))
    if not files:
        raise NotHeld("no ERA5 files on disk — see ingest.era5")

    by_var: dict[str, list] = {}
    for f in files:
        with xr.open_dataset(f) as ds:
            for name in ds.data_vars:
                if str(name) in _ERA5_VARS:
                    by_var.setdefault(str(name), []).append(
                        ds[name].mean(dim=("latitude", "longitude")).load())

    variables = {}
    for name, parts in by_var.items():
        cfg, units, what = _ERA5_VARS[name]
        s = xr.concat(parts, dim="valid_time").to_series().sort_index()
        s = s[~s.index.duplicated()]
        variables[name] = Variable(s, units, cfg, f"{what}, box mean over the 7x5 ERA5 grid")
    if not variables:
        raise NotHeld("the ERA5 files on disk hold none of the four flux components")

    span = min(v.values.index.min() for v in variables.values()), \
        max(v.values.index.max() for v in variables.values())
    return StreamData(
        variables=variables,
        facts={"files": len(files), "variables": ", ".join(variables),
               "span": f"{span[0].date()} → {span[1].date()}",
               "grid": "0.25° = ~28 km, over a gulf 5-25 km wide"},
        caveats=[
            ("EVERY ERA5 CELL OVER THIS WATER IS PART LAND. Tolerable for the basin-scale flux "
             "and wind work it is used for; not tolerable for anything describing the Reserve."),
            ("Hourly ACCUMULATIONS in J/m² over the preceding hour, not instantaneous W/m². The "
             "two are a factor of 3600 apart and the gross range below is in the former."),
            ("The brief asks for 1940-present plus 2 m temperature, dewpoint, downwelling solar "
             "and evaporation. Held is 2002-2018 and four flux components."),
        ],
    )


# --- occurrence records --------------------------------------------------------------------

def _occurrence_stream(d: pd.DataFrame, *, lon_col: str, lat_col: str, year_col: str,
                       source: str, sampled: str | None) -> StreamData:
    """Shared shape for OBIS and GBIF: a position, a date, and nothing to range-check."""
    lon = pd.to_numeric(d[lon_col], errors="coerce")
    lat = pd.to_numeric(d[lat_col], errors="coerce")
    year = pd.to_numeric(d[year_col], errors="coerce")

    # A synthetic time axis: the record's year. QARTOD's value tests do not apply to an
    # occurrence, so this exists only to give the position test an index to report against.
    idx = pd.DatetimeIndex(pd.to_datetime(year.fillna(1900).clip(1500, 2100).astype(int),
                                          format="%Y", errors="coerce"))
    v = Variable(pd.Series(np.zeros(len(d)), index=idx), "—", qartod.OCCURRENCE,
                 "an occurrence record: a position and a date, with no measured quantity",
                 lon=pd.Series(lon.to_numpy(), index=idx), lat=pd.Series(lat.to_numpy(), index=idx),
                 zero_is_real=True)

    # ⚠ Naive local date on purpose: this is a sanity bound on a publication year,
    # not a timestamp, and a timezone would imply a precision it does not have.
    this_year = dt.datetime.now(dt.UTC).year
    facts = {
        "records": f"{len(d):,}",
         "missing coordinates": f"{int(lon.isna().sum() | lat.isna().sum()):,}",
        "at exactly (0, 0) — 'null island'": f"{int(((lon == 0) & (lat == 0)).sum()):,}",
         "missing year": f"{int(year.isna().sum()):,}",
        "dated in the future": f"{int((year > this_year).sum()):,}",
         "dated before 1700": f"{int((year < 1700).sum()):,}",
        "year range": (f"{int(year.min())} → {int(year.max())}" if year.notna().any() else "—"),
    }
    if sampled:
        facts["⚠ SAMPLE"] = sampled
    return StreamData(
        variables={"occurrence": v}, facts=facts,
        caveats=[
            ("OCCURRENCE, NOT ABUNDANCE. No biomass, density or cover. A count trend is a "
             "survey-effort trend, and no QARTOD flag can rescue that."),
            (f"The {source} box spans four countries' waters. Not a Jordanian inventory without "
             "a per-record spatial cut that neither the probe nor this loader performs."),
            ("The position test is the only QARTOD test that applies. A clean flag table here "
             "means the coordinates are inside the box, and nothing more."),
        ],
    )


def _load_obis() -> StreamData:
    from ..sources import obis

    try:
        d = obis.occurrences("GOA_FULL", fetch=False)
    except FileNotFoundError as exc:
        raise NotHeld(str(exc)) from exc
    if d.empty:
        raise NotHeld("the OBIS occurrence pull returned nothing")
    return _occurrence_stream(d, lon_col="decimalLongitude", lat_col="decimalLatitude",
                              year_col="date_year", source="OBIS", sampled=None)


def _load_gbif() -> StreamData:
    from ..sources import gbif

    try:
        d = gbif.occurrences("GOA_FULL", fetch=False)
    except FileNotFoundError as exc:
        raise NotHeld(str(exc)) from exc
    if d.empty:
        raise NotHeld("the GBIF occurrence pull returned nothing")
    return _occurrence_stream(
        d, lon_col="decimalLongitude", lat_col="decimalLatitude", year_col="year", source="GBIF",
        sampled=(f"{len(d):,} of 222,136 in-box records. GBIF's search API refuses an offset past "
                 "100,000, so this is what the API will hand over and NOT a random sample. "
                 "Adequate for coordinate and date faults; useless for any share or trend."))


# --- World Ocean Database -------------------------------------------------------------------

def _load_wod() -> StreamData:
    """Surface values of every in-box cast, from the cached WMO-square files."""
    from ..sources import wod
    from ..sources._http import cache_dir

    files = [p for typ in wod.TYPES
             if (p := cache_dir("wod") / f"{typ}O{wod.WMO_SQUARE}").exists()]
    if not files:
        raise NotHeld("no WOD square files are cached — run sources.wod")

    from wodpy import wod as wodpy

    rows = []
    for path in files:
        typ = path.name[:3]
        with path.open() as fh:
            while True:
                try:
                    p = wodpy.WodProfile(fh)
                except Exception:  # noqa: BLE001 — a truncated tail must not lose the casts read
                    break
                lat, lon = p.latitude(), p.longitude()
                if lat is not None and lon is not None and _in(lat, lon):
                    t, s = p.t(), p.s()
                    rows.append({
                        "type": typ, "lat": lat, "lon": lon,
                        "date": pd.Timestamp(p.year(), max(p.month(), 1), max(p.day() or 1, 1)),
                        "temp": float(t[0]) if len(t) and np.isfinite(t[0]) else np.nan,
                        "sal": float(s[0]) if len(s) and np.isfinite(s[0]) else np.nan})
                if p.is_last_profile_in_file(fh):
                    break
    if not rows:
        raise NotHeld("the cached WOD files hold no casts inside GOA_FULL")

    d = pd.DataFrame(rows).sort_values("date")
    idx = pd.DatetimeIndex(d.date)
    lon, lat = pd.Series(d.lon.to_numpy(), index=idx), pd.Series(d.lat.to_numpy(), index=idx)
    variables = {
        "surface_temperature": Variable(pd.Series(d.temp.to_numpy(), index=idx), "°C",
                                        qartod.CAST_TEMPERATURE, "shallowest value of each cast",
                                        lon=lon, lat=lat),
        "surface_salinity": Variable(pd.Series(d.sal.to_numpy(), index=idx), "PSU",
                                     qartod.CAST_SALINITY, "shallowest value of each cast",
                                     lon=lon, lat=lat),
    }
    return StreamData(
        variables=variables,
        facts={"in-box casts": f"{len(d):,}",
               "by type": ", ".join(f"{k} {n}" for k, n in d.type.value_counts().items()),
               "span": f"{d.date.min().date()} → {d.date.max().date()}",
                "casts with a surface temperature": f"{int(d.temp.notna().sum()):,}",
               "casts with a surface salinity": f"{int(d.sal.notna().sum()):,}"},
        caveats=[
            ("ZERO CTD and ZERO Argo casts in this gulf. WOD cannot extend our own 509-cast "
             "record and cannot supply the missing thermal matchups."),
            ("XBT and MBT are falling probes whose SHALLOWEST reading is their least reliable, "
             "which is precisely the value a satellite matchup would use."),
            "WOD18 GEOGRAPHIC vintage. Later casts live in the global yearly files.",
        ],
    )


def _in(lat: float, lon: float) -> bool:
    b = BOXES["GOA_FULL"]
    return b["lat_min"] <= lat <= b["lat_max"] and b["lon_min"] <= lon <= b["lon_max"]


# --- the NMP CTD record ------------------------------------------------------------------------

def _nmp_dates(cast: pd.Series, year: pd.Series) -> tuple[pd.DatetimeIndex, int]:
    """Cast labels to dates. ⚠ **The record uses TWO label formats and neither is documented.**

    ```text
      Mon_DD_YY   Jan_18_04, Mar_12_07   the early years
      DD_MON_YY   19_Sep_11, 12_FEB_13   the later years, and the month is upper-cased
    ```

    Parsing only the first — which is what the first version of this loader did — silently kept
    **735 of 6,000+ surface samples and reported a span ending in 2008** on a record that runs to
    2018. The file was not short; the parser was. Both formats are tried, the ``year`` column is
    treated as authoritative for the year, and **anything still unparsed is counted and returned**
    rather than dropped quietly.
    """
    s = cast.astype(str).str.strip()
    a = pd.to_datetime(s, format="%b_%d_%y", errors="coerce")
    b = pd.to_datetime(s.str.title(), format="%d_%b_%y", errors="coerce")
    got = a.fillna(b)
    # ⚠ The label's two-digit year and the ``year`` column can disagree; the column wins, because
    # it came from the workbook's own sheet name rather than from a free-text cast label.
    out = pd.to_datetime({"year": pd.to_numeric(year, errors="coerce"),
                          "month": got.dt.month, "day": got.dt.day}, errors="coerce")
    return pd.DatetimeIndex(out), int(got.isna().sum())


def _load_nmp() -> StreamData:
    """Eilat's National Monitoring Program CTD casts. ⚠ The era-split check is MANDATORY here."""
    path = _need(config.PROCESSED / "nmp_ctd_binned.parquet",
                 "the NMP CTD record has not been ingested")
    d = pd.read_parquet(path)
    # Surface bin only: pooling depths would put a 22 C surface value and a 21 C 700 m value in
    # the same gross-range test and in the same day-of-year window.
    d = d[d.depth_bin <= 1]
    idx, n_unparsed = _nmp_dates(d.cast, d.year)
    keep = idx.notna()
    d, idx = d[keep], idx[keep]
    # ⚠ SORT BY THE PARSED DATE, not by the cast label. ``cast`` is a string, so sorting on it
    # orders the record alphabetically by month name — April, August, December — and the time
    # axis then runs backwards in places. ioos_qc divides its thresholds by the median interval,
    # which goes negative and raises a window-length error several frames from the cause. Found
    # exactly that way on the first run of this loader.
    order = np.argsort(idx.to_numpy(), kind="stable")
    d, idx = d.iloc[order], idx[order]
    lon, lat = pd.Series(d.lon.to_numpy(), index=idx), pd.Series(d.lat.to_numpy(), index=idx)

    variables = {
        "temperature": Variable(pd.Series(d.temp.to_numpy(float), index=idx), "°C",
                                qartod.CAST_TEMPERATURE, "0-1 m bin", lon=lon, lat=lat),
        "salinity": Variable(pd.Series(d.salinity.to_numpy(float), index=idx), "PSU",
                             qartod.CAST_SALINITY, "0-1 m bin", lon=lon, lat=lat),
        "fluorescence": Variable(pd.Series(d.fluorescence.to_numpy(float), index=idx), "raw",
                                 qartod.FLUORESCENCE, "0-1 m bin — the record with the "
                                 "documented undisclosed discontinuity"),
    }
    # ⚠ The documented breaks, from docs/findings/nmp-fluorometer-discontinuity.md §1. 2008 belongs to
    # NEITHER era on purpose: the first break rolled out station by station across eleven months
    # of 2008-09, so assigning that year to either side manufactures a clean cutover that did not
    # happen and would make the step look sharper than the record supports.
    from ..sources.nmp import ERAS

    era = pd.Series(pd.NA, index=idx, dtype=object)
    for label, (y0, y1) in ERAS.items():
        era[(idx.year >= y0) & (idx.year <= y1)] = label
    return StreamData(
        variables=variables, era=era, era_var="fluorescence",
        era_what="the documented fluorometer discontinuity — see "
                 "docs/findings/nmp-fluorometer-discontinuity.md",
        facts={"surface samples": f"{len(d):,}",
               "stations": f"{d.station.nunique()} — {', '.join(sorted(d.station.unique()))}",
                "span": f"{idx.min().date()} → {idx.max().date()}",
               "cast labels that would not parse": f"{n_unparsed:,} "
                "(counted, not silently dropped)",
               "exact zeros in fluorescence": f"{int((d.fluorescence == 0).sum()):,}"},
        caveats=[
            ("EILAT, NOT JORDAN. Context only, explicitly labelled, and never presented as a "
             "Jordanian measurement. Cite it as open regional scientific data."),
            ("THE ERA-SPLIT CHECK IS MANDATORY BEFORE ANY VARIABLE USES THIS RECORD. At least two "
             "undisclosed breaks, one rolling out station by station over eleven months."),
            ("Ten stations inside 6.4 x 6.6 km. Treating them as ten independent matchups is "
             "pseudo-replication."),
        ],
    )


# --- streams that do not exist, and the reason ------------------------------------------------

def _blocked(reason: str) -> Callable[[], StreamData]:
    def _load() -> StreamData:
        raise NotHeld(reason)
    return _load


# =======================================================================================
# Cross-stream specs — the two-routes and multi-variate pairings
# =======================================================================================

def _land_rule_scenes() -> str:
    p = config.PROCESSED / "thermal_archive_land.csv"
    return f"{len(pd.read_csv(p)):,}" if p.exists() else "not run"


def _harmonic_anomaly(t: pd.Series, y: pd.Series, n_harmonics: int = 2) -> pd.Series:
    """Departure from an ``n``-harmonic day-of-year climatology fitted on the values given."""
    w = 2 * np.pi * pd.DatetimeIndex(t).dayofyear.to_numpy(float) / 365.25
    cols = [np.ones_like(w)]
    for k in range(1, n_harmonics + 1):
        cols += [np.sin(k * w), np.cos(k * w)]
    X = np.column_stack(cols)
    v = np.asarray(y, float)
    return pd.Series(v - X @ np.linalg.lstsq(X, v, rcond=None)[0], index=pd.DatetimeIndex(t))


def _thermal_vs_crw() -> tuple:
    """Our Landsat anomaly against CoralTemp's, on shared days. Anomalies, never absolutes.

    ⚠ The absolute comparison is refused upstream by ``checks.two_routes``' estimand guard: a
    daytime skin temperature and a night-only blended analysis are different quantities and this
    project has already measured a +2.161 K time-of-day artefact.

    ⚠⚠ **BOTH CLIMATOLOGIES ARE FITTED ON THE SHARED SPAN, AND THE FIRST VERSION OF THIS FUNCTION
    WAS NOT.** Fitting the Landsat climatology on 1984-2026 and CoralTemp's on its cached
    2013-2025 makes the two baselines different objects: over a warming basin the recent Landsat
    scenes sit above a 42-year mean while the CRW anomalies are centred on their own decade, and
    the difference of the two anomaly series then measures **the gap between the two baselines**,
    not the gap between the two products. Measured, on the first run of this report: **+0.861 K
    over 313 days** against the **-0.043 K** the like-for-like comparison gives on the same water.
    An 0.9 K "product disagreement" that is entirely an artefact of the fitting window is exactly
    the shape of finding this layer exists to stop, and it was produced by this layer's own code.
    """
    from ..sources import crw
    from .cross_sensor import ARCHIVE

    crw_d = crw.gridded_series("CRW_SST")
    if crw_d.empty or not ARCHIVE.exists():
        raise NotHeld("needs both the CRW gridded cache and the thermal archive")

    ls = pd.read_csv(ARCHIVE, parse_dates=["date"])
    ls_day = ls.groupby(ls.date.dt.normalize()).mean_C_common.mean()
    crw_day = pd.Series(crw_d.CRW_SST.to_numpy(float), index=pd.DatetimeIndex(crw_d.time))

    lo = max(ls_day.index.min(), crw_day.index.min())
    hi = min(ls_day.index.max(), crw_day.index.max())
    ls_day, crw_day = ls_day[lo:hi], crw_day[lo:hi]
    if len(ls_day) < 10 or len(crw_day) < 10:
        raise NotHeld(f"the two products share only {lo.date()}→{hi.date()}")

    return (_harmonic_anomaly(ls_day.index, ls_day),
            _harmonic_anomaly(crw_day.index, crw_day),
            f"Landsat 120 m anomaly ({lo.date()}→{hi.date()} baseline)",
            "CoralTemp 5 km anomaly (same baseline window)",
            "anomaly", "anomaly")


def _crw_sst_companion() -> pd.Series:
    from ..sources import crw

    d = crw.gridded_series("CRW_SST")
    if d.empty:
        raise NotHeld("no CRW gridded cache")
    return pd.Series(d.CRW_SST.to_numpy(float), index=pd.DatetimeIndex(d.time))


# =======================================================================================
# The registry
# =======================================================================================

STREAMS: dict[str, Stream] = {
    "thermal_landsat": Stream(
        key="thermal_landsat", name="Landsat thermal archive (ours)", role=Role.ORIGINATE,
        what="scene-mean sea surface temperature at 120 m over the registered open-water patch, "
             "1984-2026, from TM / ETM+ / TIRS",
        provenance="python -m aqaba_chl.thermal.archive",
        licence="OURS — the scenes are USGS public domain; the series is this project's",
        load=_load_thermal,
        fitness=Fitness(
            FIT, "long-baseline thermal change over the registered open-water patch, 1984-2026",
            "the one stream we originate, so nobody else's QC has seen it. ⚠ Scene means at 120 m "
            "on an 8-16 day cadence with a year-wide 2012 gap — NOT a Reserve-polygon product and "
            "NOT a daily series"),
        grid_vs_instrument=(30.0, 100.0),
        two_routes=_thermal_vs_crw,
        multi_variate=("sea_surface_temperature", _crw_sst_companion, 1.5, 0.5,
                       "CoralTemp 5 km SST"),
        not_applicable={
            "declared_crs": "verified elsewhere — the reserve polygon's CRS is checked in "
             "aqaba_chl.benthic.reserve, and the scenes carry a UTM CRS read from "
             "the file rather than declared in a document",
            "drift": "no in-water reference exists for this record. checks.drift against no "
             "reference reduces to a slope test, which the era-step check already runs",
        },
        inventory_row=None),

    "crw_virtual_station": Stream(
        key="crw_virtual_station", name="NOAA CRW — Gulf of Aqaba virtual station",
        role=Role.INGEST,
        what="a daily gulf-wide polygon min/max plus 90th-percentile hotspot values, 1985-",
        provenance="python -m aqaba_chl.sources.crw",
        licence="⚠️ VERIFIED_MIXED — 1985-2002 is Met Office OSTIA, academic research only. A "
                "paid deliverable starts at 2002-06-01",
        load=_load_crw_vs,
        fitness=Fitness(
            NOT_FIT, "any Reserve-scoped or Jordanian-coast claim",
            "a basin statistic wearing a place name — the polygon centre is 92 km from the "
            "Reserve, and the series is a polygon MIN/MAX, not a mean. Fit for gulf-scale context "
            "only, and differencing it against our Reserve mean is refused by design"),
        grid_vs_instrument=None,
        multi_variate=("sst_at_90th_hs", None, 0.0, 0.0, "hs_90th (the HotSpot field)"),
        not_applicable={
            "grid_vs_instrument": "a polygon statistic has no grid — the question is the polygon, "
             "and the polygon is 92 km from the Reserve",
            "declared_crs": "plain lon/lat in the file header; no projected coordinates are used",
             "drift": "an operational analysis is reprocessed, not deployed. Its failure mode is "
             "a blend seam, which is the era-step check above",
        },
        inventory_row="crw"),

    "crw_gridded": Stream(
        key="crw_gridded", name="NOAA CRW — CoralTemp 5 km grid at the Reserve cell",
        role=Role.INGEST,
        what="daily SST, SST anomaly, HotSpot and DHW for the single 0.05° cell containing the "
             "Reserve",
        provenance="python -m aqaba_chl.sources.crw  (year-chunk ERDDAP pulls)",
        licence="⚠️ VERIFIED_MIXED — as the virtual station: OSTIA before 2002-06-01",
        load=_load_crw_gridded,
        fitness=Fitness(
            NOT_FIT, "any Reserve-scale product",
            "one 0.05° cell is ~27 km² against a 2.8 km² Reserve — 10x — and its EASTERN HALF IS "
            "INLAND JORDAN. Night-only, so its absolute difference from our daytime record "
            "measures the diurnal cycle. Fit for basin-scale context and cross-validation on "
            "anomalies, never on absolutes"),
        grid_vs_instrument=(5000.0, 5000.0),
        multi_variate=("CRW_SST", None, 0.0, 0.0, "CRW_HOTSPOT"),
        not_applicable={
            "declared_crs": "ERDDAP serves plain lon/lat; no projection is declared or assumed",
             "drift": "as the virtual station — reprocessed, not deployed",
        },
        inventory_row="crw"),

    "psmsl": Stream(
        key="psmsl", name="PSMSL tide gauges", role=Role.INGEST,
        what="monthly mean sea level, metric datum, for every gauge in GOA_FULL",
        provenance="python -m aqaba_chl.sources.psmsl",
        licence="❓ UNVERIFIED — no licence text was found anywhere on psmsl.org. Do not rely on "
                "it in a deliverable until someone reads the actual terms",
        load=_load_psmsl,
        fitness=Fitness(
            NOT_FIT, "the tide-stage covariate it was brought into this project for",
            "MONTHLY MEANS — the tidal signal has been averaged out by construction. Metric "
            "datum, so the gauges have no datum continuity and must not be spliced, and every "
            "PSMSL holding in this gulf is at the Israeli end"),
        grid_vs_instrument=None,
        not_applicable={
            "grid_vs_instrument": "a point gauge has no grid",
             "declared_crs": "station positions are lon/lat in the catalogue file",
            "two_routes": "there is no second route. No Jordanian gauge exists and the altimetry "
             "alternative cannot resolve a 25 km gulf",
            "drift": "gauge drift is real and is a datum question. It is exactly what the RLR "
             "product exists to handle, and these are METRIC files, so the check would "
             "be measuring the datum rather than the instrument",
        },
        inventory_row="psmsl"),

    "eot20_tides": Stream(
        key="eot20_tides", name="EOT20 tide stage at overpass", role=Role.INGEST,
        what="predicted tide height at every satellite acquisition instant, 2014-2026",
        provenance="python -m aqaba_chl.sources.tides --write",
        licence="✅ VERIFIED_OPEN — CC-BY 4.0 (SEANOE), commercial use permitted with attribution",
        load=_load_tides,
        fitness=Fitness(
            FIT, "tide stage at each satellite acquisition instant, as a covariate",
            "a MODEL OUTPUT and not a measurement, which is why it cannot drift, foul or lose a "
            "calibration; the 11.1 km extrapolation to the nearest wet cell is justified by a "
            "measured spatial-uniformity budget. ⚠ It carries no information about the real water"),
        grid_vs_instrument=(13900.0, 13900.0),
        not_applicable={
            "declared_crs": "lon/lat throughout; the extraction point is a measured 11.1 km from "
             "the Reserve and that distance is the error budget, not a CRS question",
            "two_routes": "the second route would be a local gauge. There is none — that is the "
             "whole reason this stream is a model",
            "drift": "A MODEL CANNOT DRIFT. Reported as not-applicable rather than as clean, "
             "because a green cell here would be read as a statement about instruments",
        },
        inventory_row="tides"),

    "era5": Stream(
        key="era5", name="ERA5 surface fluxes", role=Role.INGEST,
        what="hourly box-mean latent, sensible, net solar and net thermal surface fluxes",
        provenance="python -m aqaba_chl.sources.era5  (pulls: ingest.era5)",
        licence="✅ VERIFIED_OPEN — Copernicus Licence, commercial use permitted with attribution",
        load=_load_era5,
        # ⚠⚠ THE EXAMPLE §0 OF THE DELIVERABLES CHECKLIST USES. This stream's flag table is CLEAN
        # and its fitness verdict is NOT FIT, and the two must be legible side by side without
        # reading prose. If these ever agree, the field has stopped doing its job.
        fitness=Fitness(
            NOT_FIT, "anything describing the Reserve or fine coastal structure",
            "EVERY ERA5 CELL OVER THIS WATER IS PART LAND — 0.25° = ~28 km over a gulf 5-25 km "
            "wide. Fit only for the basin-scale flux and wind work it is used for, and the values "
            "are hourly ACCUMULATIONS in J/m², a factor of 3600 from instantaneous W/m²"),
        grid_vs_instrument=(28000.0, 28000.0),
        not_applicable={
            "declared_crs": "regular lon/lat grid in the NetCDF, verified on read",
             "two_routes": "the second route is a local flux tower. There is none on this coast",
            "drift": "a reanalysis is re-run, not deployed. Its analogue is a model-version "
             "change, which is an era question and needs a version field we do not hold",
        },
        inventory_row="era5"),

    "obis": Stream(
        key="obis", name="OBIS marine occurrence", role=Role.INGEST,
        what="every marine occurrence record inside GOA_FULL — position, date, name",
        provenance="python -m aqaba_chl.sources.obis  (records: sources.obis.occurrences)",
        licence="⚠️ VERIFIED_MIXED — 42.8% of in-box records sit in non-commercial or unstated "
                "datasets. Filter on licence before any redistribution",
        load=_load_obis,
        fitness=Fitness(
            NOT_FIT, "any abundance, share or trend claim, and any Jordanian inventory",
            "OCCURRENCE, NOT ABUNDANCE — a count trend is a survey-effort trend, and no QARTOD "
            "flag can rescue that. The box spans four countries' waters with no per-record "
            "spatial cut. Fit for a presence list, carrying its licence filter"),
        grid_vs_instrument=None,
        not_applicable={
            "grid_vs_instrument": "point occurrences have no grid. The analogous fault is "
             "coordinate precision, which most of these records omit",
            "declared_crs": "WGS84 is asserted per record by the publisher and cannot be "
             "independently checked without a locality string to geocode",
            "two_routes": "GBIF is the second route and is a DIFFERENT population — it carries "
             "no marine flag, and 62.7% of its box records are birds",
            "drift": "no instrument. Effort drift is real and dominant, and it is not this check",
        },
        inventory_row="obis"),

    "gbif": Stream(
        key="gbif", name="GBIF all-taxa occurrence", role=Role.INGEST,
        what="a capped sample of in-box occurrence records — the effort and land-contamination "
             "check on OBIS",
        provenance="python -m aqaba_chl.sources.gbif  (records: sources.gbif.occurrences)",
        licence="⚠️ VERIFIED_MIXED — CC-BY 74.8%, CC-BY-NC 18.7%, CC0 6.5%, measured over the box",
        load=_load_gbif,
        fitness=Fitness(
            NOT_FIT, "any share or trend, and any use of the pull as a random sample",
            "GBIF's search API refuses an offset past 100,000, so what is held is what the API "
            "will hand over and NOT a sample of the 222,136 in-box records. Fit for coordinate "
            "and date faults, and as the effort and land-contamination check on OBIS"),
        grid_vs_instrument=None,
        not_applicable={
            "grid_vs_instrument": "as OBIS",
             "declared_crs": "as OBIS",
            "two_routes": "as OBIS, in the other direction",
             "drift": "as OBIS",
        },
        inventory_row="gbif"),

    "wod": Stream(
        key="wod", name="World Ocean Database casts", role=Role.INGEST,
        what="surface temperature and salinity of every in-box historical cast",
        provenance="python -m aqaba_chl.sources.wod",
        licence="✅ VERIFIED_OPEN — US Government work, public domain",
        load=_load_wod,
        fitness=Fitness(
            NOT_FIT, "extending our own CTD record, or supplying the missing thermal matchups",
            "ZERO CTD and ZERO Argo casts in this gulf, and XBT and MBT are falling probes whose "
            "SHALLOWEST reading — precisely the value a satellite matchup would use — is their "
            "least reliable. Fit as a historical cast inventory"),
        grid_vs_instrument=None,
        not_applicable={
            "grid_vs_instrument": "point casts have no grid",
             "declared_crs": "lon/lat in the WOD ASCII header",
            "two_routes": "the second route would be our own CTD record. It is 500 km and "
             "several decades away from these casts — there is no overlap to compare",
            "drift": "each cast is an independent deployment; there is no instrument to follow "
             "through time",
        },
        inventory_row="wod"),

    "nmp_ctd": Stream(
        key="nmp_ctd", name="NMP / IUI Eilat CTD record", role=Role.CONTEXT,
        what="surface temperature, salinity and fluorescence from Eilat's National Monitoring "
             "Program, 2004-",
        provenance="data/processed/nmp_ctd_binned.parquet  (ingest: aqaba_chl.insitu)",
        licence="❓ UNVERIFIED — open published data, downloaded openly. Cite as open regional "
                "scientific data; imply no relationship with its operators",
        load=_load_nmp,
        fitness=Fitness(
            NOT_FIT, "any Jordanian or Reserve-scoped claim, and any use of the fluorometer "
                     "before its era-split check has run",
            "EILAT, NOT JORDAN, and the record carries at least two undisclosed fluorometer "
            "breaks, one rolling out station by station over eleven months. Ten stations inside "
            "6.4 x 6.6 km are not ten independent matchups. Fit as explicitly labelled regional "
            "context"),
        grid_vs_instrument=None,
        not_applicable={
            "grid_vs_instrument": "point casts have no grid",
             "declared_crs": "station coordinates are degrees-decimal-minutes in the methods "
             "page and were converted once, with the lat/lon order checked "
             "against the Hebrew header — see config.NMP_STATIONS",
            "two_routes": "no second route to Eilat's fluorometer exists",
        },
        inventory_row=None),

    "gfw": Stream(
        key="gfw", name="Global Fishing Watch / AIS", role=Role.INGEST,
        what="vessel activity — Variable K's only input",
        provenance="python -m aqaba_chl.sources.gfw",
        licence="🚫 VERIFIED_RESTRICTED — CC BY-NC 4.0 on most API products. Settle this BEFORE "
                "building on it, not after",
        # ⚠ The reason changed on 2026-08-10 and the old one was becoming a lie: a token IS held,
        # and `sources.gfw` now measures 4,373,198 AIS presence hours over GOA_FULL, 2012-2026.
        # What is still absent is a per-VALUE series for QARTOD to screen — the 4wings endpoint
        # returns activity aggregated over a cell, a flag and a window, so there is nothing here
        # to flag point by point. NO SERIES remains right; "no token" stopped being why.
        load=_blocked("NO SERIES — but no longer for want of a credential. A token is held and "
                      "`python -m aqaba_chl.sources.gfw` measures in-box activity. The 4wings API "
                      "returns hours AGGREGATED over cell, flag and time window, not a per-value "
                      "series, so QARTOD has nothing to screen point by point. Coverage is "
                      "MEASURED; per-value reliability is undefined for this product shape."),
        # ⚠ The absence kind moved with it: this stopped being `no credential` on 2026-08-10.
        fitness=Fitness(
            UNKNOWN, "Variable K's vessel-activity input",
            "coverage is MEASURED, not unknown — 4,373,198 AIS presence hours over GOA_FULL, "
            "2012-2026. What is missing is the time axis QARTOD needs: 4wings returns hours "
            "AGGREGATED over cell, flag and window, so per-value reliability is undefined for "
            "this product shape. ⚠ The licence (CC BY-NC on most API products) is still unsettled "
            "and has to be settled before anything is built on it",
            absence="no time axis"),
        inventory_row="gfw"),

    "glorys": Stream(
        key="glorys", name="GLORYS / Mercator reanalysis", role=Role.INGEST,
        what="1/12° physical reanalysis — boundary and context only",
        provenance="data/raw/glorys_mld/  (ingest: aqaba_chl.ingest.glorys)",
        licence="✅ VERIFIED_OPEN — Copernicus Marine, free reuse with attribution",
        load=_blocked("held on disk as a mixed-layer-depth extract only, not as a surface series. "
                      "At 1/12° (~8 km) over a gulf 5-25 km wide it is boundary and context "
                      "only, so no reserve-scale stream is derivable from it and none is built."),
        fitness=Fitness(
            UNKNOWN, "any reserve-scale surface series",
            "held only as a mixed-layer-depth extract, and at 1/12° (~8 km) over a gulf 5-25 km "
            "wide no surface stream was built from it — a decision, not an outage. Its "
            "reliability is untested because there is nothing on disk to test",
            absence="never ingested by decision"),
        inventory_row="glorys"),

    "allen_coral_atlas": Stream(
        key="allen_coral_atlas", name="Allen Coral Atlas", role=Role.CONTEXT,
        what="5 m benthic and geomorphic habitat polygons — a snapshot, not a series",
        provenance="data/raw/aca/*.geojson",
        licence="❓ UNVERIFIED — held from an earlier gate and never licence-checked. CHECK "
                "BEFORE ANY REPUBLICATION",
        load=_blocked("A SNAPSHOT, NOT A TIME SERIES. QARTOD screens values through time and "
                      "there is no time axis here. What this product needs instead is the "
                      "coverage audit already written up in docs/findings/seagrass-mapping-gap.md."),
        fitness=Fitness(
            UNKNOWN, "any change-through-time claim about habitat",
            "a 5 m SNAPSHOT, not a series. QARTOD screens values through time and there is no "
            "time axis here, so no flag table can be produced either way. What this product needs "
            "instead is the coverage audit in docs/findings/seagrass-mapping-gap.md",
            absence="no time axis"),
        inventory_row="aca"),

    "fao_fishstat": Stream(
        key="fao_fishstat", name="FAO FishStatJ / GASTAT", role=Role.CONTEXT,
        what="regional fisheries and aquaculture statistics",
        provenance="not ingested — row only",
        licence="✅ VERIFIED_OPEN — FAO open data, attribution required",
        load=_blocked("NOT INGESTED, BY DECISION. Jordan's marine fishery is negligible — ~27 km "
                      "of coast dominated by a port — so these are annual national statistics "
                      "serving as regional context, and there is no measurement stream in them "
                      "for this project to quality-control."),
        fitness=Fitness(
            UNKNOWN, "any measured fisheries series for this coast",
            "annual national statistics, never ingested BY DECISION — Jordan's marine fishery is "
            "~27 km of port-dominated coast, so these serve as regional context and hold no "
            "measurement stream to quality-control",
            absence="never ingested by decision"),
        inventory_row="fao"),

    "cora_argo": Stream(
        key="cora_argo", name="Copernicus CORA / Argo", role=Role.INGEST,
        what="Argo profiling floats inside the gulf — the count the brief asks to measure",
        provenance="python -m aqaba_chl.sources.argo",
        licence="✅ VERIFIED_OPEN — Argo data are free and unrestricted (Argo Programme / CC-BY)",
        # ⚠ Both halves are now measured, and they were measured from different archives on
        # purpose — a float count read off a reanalysis that ingests Argo is not a float count.
        load=_blocked("ZERO floats inside the box, measured — see the argo probe's inventory row. "
                      "An empty box is a Gate 1 ANSWER, not a missing stream, and there is "
                      "nothing to flag in zero profiles. ⚠ CORA's own half is now measured too "
                      "(2026-08-10) and agrees without being asked to: its objective analysis "
                      "carries an analysed value in 0 of 32 grid cells over GOA_FULL across 786 "
                      "months, while the same read returns 2,100 of 2,100 cells in the open "
                      "Indian Ocean. The gulf is narrower than the product's longitude spacing."),
        fitness=Fitness(
            UNKNOWN, "in-situ profile coverage inside the gulf",
            "ZERO floats inside the box, MEASURED — and CORA's half agrees from a different "
            "archive: an analysed value in 0 of 32 cells over GOA_FULL across 786 months, against "
            "2,100 of 2,100 in the open Indian Ocean. ⚠ This is the one absence that is a finding "
            "rather than a gap — an empty box is a Gate 1 answer, and there is nothing to flag in "
            "zero profiles. Do not read it as 'not yet fetched'",
            absence="genuinely empty"),
        inventory_row="argo"),
}


def load(key: str) -> StreamData:
    """Load one stream by key. Raises :exc:`NotHeld` with a printable reason."""
    if key not in STREAMS:
        raise KeyError(f"unknown stream {key!r}; known: {', '.join(STREAMS)}")
    return STREAMS[key].load()

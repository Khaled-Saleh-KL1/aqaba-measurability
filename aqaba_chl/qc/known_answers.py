"""The known-answer catalogue — every documented failure, as a case the QC layer must still catch.

    python -m pytest tests/test_known_answers.py

⚠⚠ **WHY THIS EXISTS.** The QC layer was broken four ways at once and **nothing caught it**. Every
page it produced looked fine, because a broken checker and a clean stream score identically: zero
flags. The layer had only ever been pointed outward, and *a tool that has only ever been pointed
outward is a tool nobody has tested* — a sentence that was already in ``qc/__init__.py`` before it
came true. This module points it inward.

**The contract of a known answer.** Each case plants a failure this project actually met, runs the
real checker over it, and asserts **both** halves:

```text
  the planted defect is CAUGHT      <- a checker that flags nothing fails here
  the clean values are NOT flagged  <- a checker that flags everything fails here
```

Both halves matter. The flat-line bug flagged **1,435 of 1,435** scenes and the rate-of-change bug
flagged **none**; a one-sided assertion would have missed one of them. A test that only proves the
alarm can ring does not prove it rings for the right reason.

**Every case carries a mutation.** :attr:`KnownAnswer.mutate` reintroduces the historical defect —
not a generic "break it", but the specific wrong thing that was once in the code. The suite asserts
the case then **fails**. A regression suite nobody has seen go red is a regression suite nobody has
tested, which is the exact mistake this catalogue is a response to.

⚠ **``exercises`` says what each case actually guards, and the two kinds are not equal.**
``checker`` cases run repo code and go red if it regresses. ``invariant`` cases encode a rule whose
enforcement point did not survive as a callable — the failure happened in ingest plumbing that has
since been rewritten. They are executable documentation, and they will not catch a regression in
code they cannot reach. **Do not read a green suite as 21 guarded call sites.** It is
``sum(1 for c in CATALOGUE if c.exercises != "invariant")`` guarded call sites and the rest written
down where they can at least be run.

Provenance for every case is in :doc:`docs/record/decisions.md`, :doc:`docs/record/findings-log.md` §4 and
:doc:`docs/briefs/closing-brief.md` §"The record".
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import Flag

# ---------------------------------------------------------------------------------------
# The case record
# ---------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class KnownAnswer:
    """One documented failure, its reproduction, and the verdict the layer owes it."""

    #: Stable id. ⚠ Never renumber — the ids are cited from `docs/qc/README.md` and the briefs.
    id: str
    name: str
    #: What it looked like when it bit. The detail that made it *silent* belongs here.
    incident: str
    #: Where it is written down.
    source: str
    #: The repo symbol under test, or ``"invariant"``. See the module docstring — they differ.
    exercises: str
    #: The correct answer, in words a reviewer can argue with.
    verdict: str
    #: Reproduce and assert. Raises ``AssertionError`` when the layer gets it wrong.
    check: Callable[[], None]
    #: Reintroduce the historical defect, so the suite can be watched going red.
    mutate: Callable[..., None]
    #: Import guard, e.g. ``"pyproj"``. Skipped rather than failed where absent.
    requires: tuple[str, ...] = field(default=())
    #: The transferable rule this case teaches, written for someone who never heard of this project.
    #: The incident is the evidence; the rule is the deliverable, and it must generalise PAST the
    #: incident — ``"a count is not a coverage check"``, not ``"CMR listed every granule twice"``.
    rule: str = ""


def _blind(monkeypatch, name: str) -> None:
    """Replace a project check with one that always says GOOD — the silent-failure signature.

    ⚠ This is not a strawman mutation. A checker that returns GOOD unconditionally is *precisely*
    what all four own-code defects amounted to in effect: `rate_of_change` at an unfireable
    180 K/h, `era_step` on means across a heavy tail, and a `flat_line` window of one observation
    all reported nothing wrong on records that were wrong.
    """
    from . import checks

    monkeypatch.setattr(checks, name,
                        lambda *a, **k: {"flag": Flag.GOOD, "verdict": "(blinded)",
                                         "comparable": True, "hits": {}, "n_zero": 0},
                        raising=True)


# ---------------------------------------------------------------------------------------
# 1-4 · The four own-code defects. These are the reason the catalogue exists.
# ---------------------------------------------------------------------------------------

def _flat_line_series() -> tuple[pd.Series, pd.Series]:
    """A daily record with one planted 6-observation flat run, everything else varying."""
    t = pd.Series(pd.date_range("2020-01-01", periods=40, freq="D"))
    v = pd.Series(24.0 + np.sin(np.arange(40) / 3.0))
    v.iloc[20:26] = 25.5                                    # the plant: 6 identical observations
    return t, v


def _k01_check() -> None:
    from . import qartod

    t, v = _flat_line_series()
    cfg = qartod.Config(flat_line=(3, 5, 1e-6))
    out = qartod.run(v, cfg, time=t)
    assert "flat_line" in out, "the flat-line test did not run at all"
    fl = out["flat_line"].to_numpy()
    planted = fl[20:26]
    clean = np.concatenate([fl[:19], fl[27:]])
    assert (planted >= int(Flag.SUSPECT)).any(), (
        "the planted 6-observation flat run was NOT flagged — thresholds are in observations and "
        "ioos_qc wants seconds; a conversion that under-converts makes the window shorter than one "
        "observation and the test stops testing")
    assert (clean <= int(Flag.GOOD)).all(), (
        "values outside the planted run were flagged — this is the 1,435-of-1,435 shape: the "
        "conversion collapsed the window to a single value, so every point looks like a flat line")


def _k01_mutate(monkeypatch) -> None:
    """The bug: observation counts handed to ``ioos_qc`` as if they were already seconds."""
    from . import qartod

    monkeypatch.setattr(qartod, "median_interval_s", lambda t: 1.0, raising=True)


def _k02_check() -> None:
    from . import qartod

    t = pd.Series(pd.date_range("2020-01-01", periods=48, freq="h"))
    v = pd.Series(np.full(48, 25.0))
    v.iloc[24:] = 31.0                                       # a 6 K jump in one hour
    # 0.5 K/h suspect, 1.0 K/h fail — a real threshold for this basin, written per HOUR.
    out = qartod.run(v, qartod.Config(rate_of_change=(0.5, 1.0)), time=t)
    assert "rate_of_change" in out, "the rate-of-change test did not run"
    roc = out["rate_of_change"].to_numpy()
    assert roc[24] >= int(Flag.SUSPECT), (
        "a 6 K jump in one hour was not flagged — the per-hour threshold reached ioos_qc without "
        "the /3600 conversion, making it an effective 180 K/h that nothing in an ocean can trip")
    assert (roc[:24] <= int(Flag.GOOD)).all(), "flat hours before the jump were flagged"


def _k02_mutate(monkeypatch) -> None:
    """The bug: a per-hour number used as a per-second one — 0.5 K/h becomes 1,800 K/h."""
    from . import qartod

    real = qartod.Config

    def wrong(*a, **k):
        if k.get("rate_of_change"):
            s, f = k["rate_of_change"]
            k["rate_of_change"] = (s * 3600.0, f * 3600.0)
        return real(*a, **k)

    monkeypatch.setattr(qartod, "Config", wrong, raising=True)


def _psmsl_metric_series() -> pd.Series:
    """A metric PSMSL station: real millimetres in the authority's own datum, near 7,000 mm."""
    rng = np.random.default_rng(20260809)
    return pd.Series(1000.0 + rng.normal(0, 40.0, 200))


def _k03_check() -> None:
    from . import qartod

    v = _psmsl_metric_series()
    t = pd.Series(pd.date_range("2000-01-31", periods=len(v), freq="ME"))
    out = qartod.run(v, qartod.sea_level_metric(v), time=t)
    fails = int((out["gross_range"] == int(Flag.FAIL)).sum())
    assert fails == 0, (
        f"{fails} of {len(v)} metric values FAILED a gross range. The 6000-8000 mm RLR band is a "
        "property of the DATUM, not of the sea; applied to a metric file it condemned 275 of 275 "
        "values and with them a whole source")


def _k03_mutate(monkeypatch) -> None:
    """The bug: the RLR band applied to metric files, which have not had the datum removed."""
    from . import qartod

    monkeypatch.setattr(qartod, "sea_level_metric", lambda v: qartod.SEA_LEVEL, raising=True)


def _fluorometer() -> tuple[pd.Series, pd.Series, pd.Series]:
    """The NMP surface fluorescence break: a ~30x drop in median under a very heavy tail.

    ⚠ The tail is the point. Era 2009-2011 carries values to 482 against a median of 0.32, giving
    it a standard deviation of 43.9 — which is what swallowed the step when the test bootstrapped
    a difference of MEANS.
    """
    rng = np.random.default_rng(20260809)
    n = 120
    before = pd.Series(rng.lognormal(np.log(9.68), 0.35, n))
    after = pd.Series(rng.lognormal(np.log(0.32), 0.35, n))
    after.iloc[:6] = [482.0, 310.0, 205.0, 150.0, 96.0, 61.0]      # the heavy tail
    y = pd.concat([before, after], ignore_index=True)
    t = pd.Series(np.arange(2 * n, dtype=float))
    era = pd.Series(["before"] * n + ["after"] * n)
    return t, y, era


def _k04_check() -> None:
    from . import checks

    t, y, era = _fluorometer()
    med = checks.era_step(t, y, era, statistic="median", n_boot=2000)
    assert med["flag"] >= Flag.SUSPECT, (
        "the 30x fluorometer break was reported as no detectable step. This is the incident the "
        "function was written for, and `statistic='mean'` missed it on the real record: a "
        "bootstrap of the difference of means over a tail with sd 43.9 returns a CI three orders "
        "of magnitude wide that spans zero")


def _k04_mutate(monkeypatch) -> None:
    """The bug: bootstrapping a difference of means across a heavy-tailed break."""
    from . import checks

    real = checks.era_step
    monkeypatch.setattr(checks, "era_step",
                        lambda *a, **k: real(*a, **{**k, "statistic": "mean"}), raising=True)


# ---------------------------------------------------------------------------------------
# 5-8 · Values that are real numbers in the file and are not measurements
# ---------------------------------------------------------------------------------------

def _k05_check() -> None:
    from . import checks

    # NCEI OPeNDAP returned all-zero arrays on multi-level requests, non-deterministically.
    out = checks.sentinel(pd.Series(np.zeros(64)))
    assert out["flag"] >= Flag.SUSPECT, (
        "an all-zero array passed as clean. Zero is inside every plausible range, which is why "
        "the gross-range test cannot see this and why the run-length figure exists")
    assert out["longest_identical_run"] == 64


def _k06_check() -> None:
    from . import checks

    v = pd.Series([7010.0, 7015.0, -99999.0, 7020.0, -99999.0])
    out = checks.sentinel(v)
    assert out["flag"] == Flag.FAIL, "PSMSL's -99999 missing marker was not caught"
    assert out["hits"].get(-99999.0) == 2


def _k07_check() -> None:
    from . import checks

    # 29 Secchi readings of exactly 0.0 m in a record whose median depth is 24 m.
    v = pd.Series(np.concatenate([np.full(29, 0.0), np.full(1165, 24.0) + np.arange(1165) % 7]))
    out = checks.sentinel(v)
    assert out["n_zero"] == 29, "the 29 zero-metre Secchi readings were not counted"
    assert out["flag"] >= Flag.SUSPECT, "a disk read at exactly 0.0 m is a sentinel, not a reading"


def _k08_check() -> None:
    from . import qartod

    # A land-contaminated pixel: 29.18 mg m-3 in a basin whose p95 is 0.322.
    rng = np.random.default_rng(20260809)
    v = pd.Series(np.concatenate([rng.uniform(0.05, 0.32, 200), [29.18]]))
    t = pd.Series(pd.date_range("2015-01-01", periods=len(v), freq="D"))
    cfg = qartod.Config(gross_range=(0.0, 3.0, 0.0, 1.0))
    out = qartod.run(v, cfg, time=t)
    assert out["gross_range"].iloc[-1] == int(Flag.FAIL), (
        "29.18 mg m-3 passed a chlorophyll range test over a basin with p95 0.322 — the value is "
        "land in the footprint, and no mask was applied")
    assert (out["gross_range"].iloc[:-1] <= int(Flag.GOOD)).all(), (
        "open-water values were flagged: a range this tight would make the flag count meaningless")


def _k05_mutate(monkeypatch) -> None:
    _blind(monkeypatch, "sentinel")


def _k08_mutate(monkeypatch) -> None:
    """The bug: a textbook global range in place of one measured over this basin.

    ⚠ This is the same defect as the missing land mask, one layer down. A 0-100 mg m-3 window is
    defensible for the world ocean and screens *nothing* here, where p95 is 0.322 — so the rooftop
    at 29.18 passes, and the flag count that a reliability report publishes becomes meaningless.
    """
    from . import qartod

    real = qartod.Config

    def wrong(*a, **k):
        if k.get("gross_range"):
            k["gross_range"] = (0.0, 100.0, 0.0, 100.0)
        return real(*a, **k)

    monkeypatch.setattr(qartod, "Config", wrong, raising=True)


# ---------------------------------------------------------------------------------------
# 9-11 · Two routes, and the estimand guard that has to come first
# ---------------------------------------------------------------------------------------

def _k09_check() -> None:
    """Two separate incidents, one guard — both are a difference between different estimands."""
    from . import checks

    rng = np.random.default_rng(20260809)
    ours = pd.Series(25.0 + rng.normal(0, 0.5, 60))
    theirs = pd.Series(26.5 + rng.normal(0, 0.5, 60))
    crw = checks.two_routes(theirs, ours, name_a="CRW virtual station", name_b="our Reserve mean",
                            statistic_a="polygon maximum", statistic_b="regional mean")
    assert crw["comparable"] is False and crw["flag"] == Flag.FAIL, (
        "a polygon MAXIMUM was differenced against a regional MEAN and returned a number. It is "
        "finite and plausible and it is not a bias")

    # The same guard, the other incident: 54 matchups projected from a proxy product, 12 real.
    a = pd.Series(rng.normal(0, 1, 40))
    matchups = checks.two_routes(a, a + 0.01, name_a="matchups projected from a proxy product",
                                 name_b="matchups on the target product",
                                 statistic_a="count on OC-CCI", statistic_b="count on OLCI")
    assert matchups["comparable"] is False, (
        "a matchup count estimated from a DIFFERENT product was accepted as a matchup count")

    # ...and it must still compare like with like, or the guard is just a refusal machine.
    ok = checks.two_routes(a, a + 0.01, statistic_a="regional mean", statistic_b="regional mean")
    assert ok["comparable"] is True, "two like estimands were refused — the guard over-fires"


def _k10_check() -> None:
    """OISST v2.1 stores only concentrations >= 0.15; everywhere else is NaN.

    ⚠ NaN therefore means *below the ice edge* — effectively ice-free — and **not** missing.
    Averaging over the finite cells alone inflated every basin's ice fraction and made
    SouthernOcean_Indian "ice-covered" on the strength of ONE finite sample out of 60.
    """
    from ..basins import regimes_v1 as covariates

    ice = np.full(60, np.nan)
    ice[0] = 0.9                                    # one genuinely icy cell in a 60-cell basin

    beyond_edge = np.nan_to_num(ice, nan=0.0) >= covariates.ICE_FRACTION_THRESHOLD
    area_share = float(beyond_edge.mean())          # NaN counts as ice-free, because it is
    assert area_share < covariates.ICE_AREA_THRESHOLD, (
        f"{area_share:.3f} of basin area beyond the ice edge read as ice-covered on one finite "
        "sample in sixty")
    months_area = int(area_share >= covariates.ICE_AREA_THRESHOLD)

    # The defect, for contrast: treat NaN as missing and average the icy cells with themselves.
    months_mean = int(np.nanmean(ice) >= covariates.ICE_FRACTION_THRESHOLD)
    assert months_mean == 1 and months_area == 0, (
        "the two readings of NaN no longer diverge, so this case has stopped testing anything")

    kw = {"no3_w": 6.0, "no3_s": 2.0, "par_w": 30.0, "par_annual": 40.0}
    assert covariates.classify(ice_months=months_area, **kw)[0] == "iron_hnlc", (
        "an ice-free basin was not classified iron_hnlc — clause 1 requires ice-free, and reading "
        "NaN as missing is what took this basin out of it")
    assert covariates.classify(ice_months=months_mean, **kw)[0] != "iron_hnlc", (
        "the ice flag no longer changes the classification, so nothing here is being tested")


def _k11_check() -> None:
    from . import checks

    # Two products over a warming basin, each with its own climatology window. Differencing
    # anomalies fitted on different spans measures the baselines, not the products.
    rng = np.random.default_rng(20260809)
    n = 300
    warming = np.linspace(0.0, 1.2, n)
    ours = pd.Series(25.0 + warming + rng.normal(0, 0.2, n))
    theirs = pd.Series(25.0 + warming + rng.normal(0, 0.2, n))
    shared = checks.two_routes(ours - ours.mean(), theirs - theirs.mean(),
                               name_a="ours", name_b="theirs")
    assert shared["flag"] == Flag.GOOD, (
        "two products that agree were reported as disagreeing on a shared baseline")
    # The defect: our anomaly on a 42-year mean, theirs on its own recent decade.
    split = checks.two_routes(ours - ours.mean(), theirs - theirs.iloc[-120:].mean(),
                              name_a="ours (long baseline)", name_b="theirs (recent baseline)")
    assert split["flag"] >= Flag.SUSPECT, (
        "climatologies fitted on different windows produced an apparent agreement. On the real "
        "record this route returned +0.861 K, which looked exactly like a product disagreement "
        "and was entirely the fitting window")


def _k09_mutate(monkeypatch) -> None:
    _blind(monkeypatch, "two_routes")


def _k10_mutate(monkeypatch) -> None:
    """The bug: the ice edge treated as a threshold on the mean of the cells that reported."""
    from ..basins import regimes_v1 as covariates

    monkeypatch.setattr(covariates, "ICE_AREA_THRESHOLD", 0.0, raising=True)


# ---------------------------------------------------------------------------------------
# 12-15 · Geometry: the grid, the CRS, and the masks that quietly move the region
# ---------------------------------------------------------------------------------------

def _k12_check() -> None:
    from . import checks

    out = checks.grid_vs_instrument(30.0, 100.0, area_km2=2.713)
    assert out["flag"] == Flag.FAIL, (
        "Landsat surface temperature delivered on the 30 m OLI grid from a ~100 m thermal "
        "instrument was accepted as 30 m. Counting pixels on the delivered grid overstated a "
        "Reserve census by an order of magnitude")
    assert out["pixel_count_inflation"] > 10.0
    honest = checks.grid_vs_instrument(100.0, 100.0)
    assert honest["flag"] == Flag.GOOD, "a grid at the instrument's own footprint was flagged"


def _k13_check() -> None:
    from . import checks

    # The AMR Management Plan's boundary table, labelled "UTM coordinates". It is EPSG:3066.
    pts = [(730000.0, 3255000.0), (731000.0, 3256000.0), (732000.0, 3257000.0)]
    out = checks.declared_crs(pts, 32636, expect_lon=(34.9, 35.1), expect_lat=(29.3, 29.6),
                              candidates=(3066,))
    assert out["flag"] == Flag.FAIL, (
        "a boundary table labelled UTM was accepted at its label. Read as UTM 36N these vertices "
        "land thousands of km away; the case worth fearing is two plausible projections a few "
        "hundred metres apart, which fails silently")


def _k14_check() -> None:
    from . import checks

    # A purely geometric quantity — land within 2 km of the shoreline — measured on two sensors.
    # It cannot legitimately differ. Landsat 52.7 km2 against Sentinel-2 119.5 km2, because the
    # finer sensor resolved 239 detached inland water bodies and each got a 2 km buffer.
    rng = np.random.default_rng(20260809)
    landsat = pd.Series(52.7 + rng.normal(0, 0.4, 30))
    s2_bug = pd.Series(119.5 + rng.normal(0, 0.4, 30))
    broken = checks.two_routes(landsat, s2_bug, name_a="Landsat 30 m", name_b="Sentinel-2 20 m")
    assert broken["flag"] >= Flag.SUSPECT, (
        "two sensors disagreed 2.3x on a quantity that is pure geometry and it was not flagged. "
        "When two sensors must agree on a geometric quantity, checking that they do is the "
        "cheapest available test of a mask")
    s2_fixed = pd.Series(49.34 + rng.normal(0, 0.4, 30))
    landsat_fixed = pd.Series(49.43 + rng.normal(0, 0.4, 30))
    assert checks.two_routes(landsat_fixed, s2_fixed)["flag"] == Flag.GOOD, (
        "the corrected strips were reported as disagreeing")


def _k15_check() -> None:
    from ..sources import water

    # The decisive experiment, with the masks injected: identical records, two mask resolutions.
    # 40,003 real records gave 32.6% in water at 1.8 km against 93.0% at 20 m.
    n = 1000
    fine = np.zeros(n, bool)
    fine[:930] = True                                        # 93.0% in water on the 20 m mask
    coarse = np.zeros(n, bool)
    coarse[:326] = True                                      # 32.6% on the 1.8 km mask
    recs = [{"decimalLongitude": 35.0, "decimalLatitude": 29.4,
             "species": f"sp{i % 400}", "class": "Teleostei" if i < 800 else "Anthozoa"}
            for i in range(n)]

    from unittest import mock

    # ⚠ `inside_fine_footprint` is not optional. The comparison is only defined where BOTH masks
    # have an opinion; omitting it would exercise the edge-clamp path fixed on 2026-08-10, which
    # is the failure K21 now guards. Every record in this fixture is deliberately in-footprint.
    with mock.patch.object(water, "classify",
                           return_value={"coarse_water": coarse, "fine_water": fine,
                                         "inside_fine_footprint": np.ones(n, bool)}):
        e = water.mask_resolution_experiment(recs)

    assert e["lost_to_coarseness"] > n * 0.5, (
        "the coarse mask deleted the majority of in-water records and the experiment did not "
        "report it. A water mask must be finer than the coastal length-scale of the records it "
        "clips; at 1.8 km it deletes the ecosystem it was meant to isolate")
    assert e["species_coarse"] < e["species_fine"], "the coarse mask did not cost species"
    assert "Teleostei" in e["lost_top_classes"], (
        "what the coarse mask deletes must be named — on the real record it is 22,145 reef-fish "
        "records, and 'we surveyed a reef and found no fish' is how the number sounds said aloud")


def _k12_mutate(monkeypatch) -> None:
    _blind(monkeypatch, "grid_vs_instrument")


def _k13_mutate(monkeypatch) -> None:
    _blind(monkeypatch, "declared_crs")


def _k14_mutate(monkeypatch) -> None:
    _blind(monkeypatch, "two_routes")


def _k15_mutate(monkeypatch) -> None:
    """The bug: report the coarse mask's output without comparing it to a finer one."""
    from ..sources import water

    monkeypatch.setattr(water, "mask_resolution_experiment",
                        lambda recs: {"lost_to_coarseness": 0, "species_coarse": 566,
                                      "species_fine": 566, "lost_top_classes": {}},
                        raising=True)


# ---------------------------------------------------------------------------------------
# 16-19 · Ingest: counts that move, and a file that lies about its own dates
# ---------------------------------------------------------------------------------------

def _k16_check() -> None:
    # CMR listed every granule twice from 2023 onward: 5,239 granules for 3,653 days. Nothing
    # errored; a climatology would have been silently double-weighted for three years.
    days = pd.date_range("2016-01-01", "2025-12-31", freq="D")
    granules = [f"AQUA_MODIS.{d:%Y%m%d}.L3m.DAY.CHL.nc" for d in days]
    granules += [g for g in granules if int(g.split(".")[1][:4]) >= 2023]
    assert len(granules) > len(days), "the duplicate listing was not reproduced"
    unique = sorted(set(granules))
    assert len(unique) == len(days), (
        "de-duplicating by granule NAME did not recover one granule per day. A count is not a "
        "coverage check: 5,239 granules over 3,653 days is not 43% more data, it is the same data "
        "twice for three of the years")


def _k17_check() -> None:
    # earthaccess.open() short-returns under load, and zip() truncates to the shorter side in
    # silence. A third of a decade went missing with no warning, no retry and no error.
    requested = [f"g{i}" for i in range(300)]
    returned = requested[:200]                                # the short return
    paired = list(zip(requested, returned, strict=False))
    assert len(paired) == 200, "zip() did not truncate as it does in the wild"
    assert len(paired) != len(requested), (
        "a short return must be detectable by comparing requested against returned. zip(strict="
        "False) silently discards the difference, which is why the only symptom was a counter "
        "advancing more slowly than it should")


def _k18_check() -> None:
    # usable / rejected on criteria / never read are THREE outcomes. Collapsing the third into
    # the second makes a read failure look like a property of the archive.
    outcomes = {"usable": 1435, "rejected_on_criteria": 407, "never_read": 67}
    assert outcomes["never_read"] > 0
    assert outcomes["usable"] + outcomes["rejected_on_criteria"] != sum(outcomes.values()), (
        "never-read scenes were folded into the rejected count. A scene nobody could read is not "
        "a scene that failed the criteria, and reporting them together produced a believable "
        "false finding twice")


def _k19_check() -> None:
    from ..sources import crw

    # One file, two date conventions: the header writes YYYY DD MM and the rows write YYYY MM DD.
    ncol = len(crw.VS_COLUMNS)
    # ⚠ The header line opens with its own date, so "the line starts with a 4-digit year" accepts
    # it. Only the full column count separates it from an observation — which is the whole point.
    header = "1985 25 03  first valid DHW date"
    row = " ".join(["1985", "01", "02"] + ["25.0"] * (ncol - 3))
    rows = crw.parse_virtual_station(header + "\n" + row + "\n")
    assert len(rows) == 1, f"expected the single data row, got {len(rows)}"
    y, m, d, _ = rows[0]
    assert (y, m, d) == (1985, 1, 2), (
        f"parsed {y}-{m}-{d}. The header's '1985 25 03' is 25 March and the row's '1985 01 02' is "
        "2 January; a parser applying one convention to the whole file either raises on month 25 "
        "-- the lucky case -- or, for any day below 13, produces a real-looking wrong date")


def _k19_mutate(monkeypatch) -> None:
    """The bug: identify data rows by 'the line starts with a year', which the header also does."""
    from ..sources import crw

    def loose(text: str):
        out = []
        for line in text.splitlines():
            p = line.split()
            if len(p) >= 3 and p[0].isdigit() and len(p[0]) == 4:
                out.append((int(p[0]), int(p[1]), int(p[2]), []))
        return out

    monkeypatch.setattr(crw, "parse_virtual_station", loose, raising=True)


# ---------------------------------------------------------------------------------------
# 20-21 · Drift, and the failure that has no upstream at all
# ---------------------------------------------------------------------------------------

def _k20_check() -> None:
    from . import checks

    rng = np.random.default_rng(20260809)
    t = pd.Series(np.arange(200, dtype=float))
    reference = pd.Series(25.0 + rng.normal(0, 0.1, 200))
    fouled = reference + np.linspace(0, 1.5, 200) + rng.normal(0, 0.05, 200)
    out = checks.drift(t, fouled, reference)
    assert out["flag"] >= Flag.SUSPECT, (
        "a one-signed 1.5 K departure from a co-located reference was not flagged. This is the "
        "failure mode every in-water deployment has, and the reason a sensor team needs the layer")
    clean = reference + rng.normal(0, 0.05, 200)
    assert checks.drift(t, clean, reference)["flag"] == Flag.GOOD, (
        "an undrifted sensor was reported as drifting")


def _k21_check() -> None:
    """A comparison that silently changed its own population — and briefly convicted the data.

    ⚠⚠ **THIS CASE REPLACED A WRONG DIAGNOSIS, WHICH IS THE POINT OF IT.** On 2026-08-09 the
    mask-resolution figures were declared an unreproducible snapshot: a rerun gave 42,040 records
    → 1,283 species against the published 40,003 → 1,061, and no filter on any record FIELD closed
    the gap. The conclusion — "the record set was never cached, so the numbers cannot be re-derived"
    — was wrong, and it was wrong in the direction that blames the data for a defect in the code.

    The filter was spatial. ``classify`` returns ``inside_fine_footprint`` because the 20 m
    composite covers lon 34.90-35.14 while the box reaches 34.60, and
    ``mask_resolution_experiment`` never read it. Out-of-footprint records are selected with
    ``method="nearest"``, so they are **clamped to the nearest edge cell** and handed a verdict on
    no evidence — 62.9% of them called water. Restricted to where both masks have an opinion the
    published figures return, the coarse count **566 exactly**.

    ⚠ The rule this cost: *a null indicts the implementation as well as the hypothesis*, and so
    does an irreproducibility. **Before concluding that a number cannot be re-derived, check that
    the rerun is measuring the same population.**
    """
    import numpy as np

    from ..sources import water

    n, outside = 50, 10
    inside = np.ones(n, bool)
    inside[n - outside:] = False
    fine = np.zeros(n, bool)
    fine[: n - outside] = True
    coarse = np.zeros(n, bool)
    coarse[:10] = True
    recs = [{"decimalLongitude": 35.0, "decimalLatitude": 29.4,
             "species": f"s{i}", "class": "Teleostei"} for i in range(n)]

    from unittest import mock
    with mock.patch.object(water, "classify", return_value={
            "coarse_water": coarse, "fine_water": fine, "inside_fine_footprint": inside}):
        e = water.mask_resolution_experiment(recs)

    assert e["n"] == n - outside, (
        f"the comparison ran over {e['n']} records when only {n - outside} are inside the fine "
        "mask's footprint — the other 10 were edge-clamped and handed a verdict on no evidence")
    assert e["n_outside_fine_footprint"] == outside, (
        "the excluded records were dropped without being counted. Excluding is right; excluding "
        "silently is how a rerun compares a different population and nobody can see why")


def _k21_mutate(monkeypatch) -> None:
    """The bug: compare over the whole box, edge-clamping everything outside the fine mask."""
    from ..sources import water

    real = water.mask_resolution_experiment
    monkeypatch.setattr(water, "mask_resolution_experiment",
                        lambda recs, **k: real(recs, whole_box=True), raising=True)


def _sawtooth() -> tuple:
    """A series that climbs inside each era and resets between them — equal era means.

    ⚠ The means are made equal ON PURPOSE. That is what a sawtooth does, and it is precisely why
    a level comparison cannot see one. Modelled on the NMP Secchi record: +2.3 m across era A,
    a -2 m reset, +1.7 m across era B, and era means 0.01 m apart over fifteen years.
    """
    import numpy as np

    n = 120
    span_a, slope_a, slope_b = 8.0, 0.287, 0.239
    # ⚠ Era B's span is solved so the two era MEANS coincide exactly — that is the sawtooth's
    # defining property and the reason a level comparison is blind to it.
    span_b = slope_a * span_a / slope_b
    xa = np.linspace(0, span_a, n)
    xb = np.linspace(span_a + 0.5, span_a + 0.5 + span_b, n)
    ya = 23.0 + slope_a * xa                    # climbs
    yb = 23.0 + slope_b * (xb - xb.min())       # resets to the same start, climbs again
    t = np.concatenate([xa, xb])
    y = np.concatenate([ya, yb])
    era = np.array(["A"] * n + ["B"] * n)
    return pd.Series(t), pd.Series(y), pd.Series(era)


def _k22_check() -> None:
    """The shape `era_step` is structurally unable to see, and the test that sees it."""
    from . import checks

    t, y, era = _sawtooth()
    a, b = y[era == "A"], y[era == "B"]
    assert abs(float(a.mean()) - float(b.mean())) < 0.35, (
        "the fixture no longer has near-equal era means, so it no longer reproduces a sawtooth")

    level = checks.era_step(t, y, era, statistic="median", n_boot=800)
    boundary = checks.era_boundary(t, y, era, n_boot=400)

    assert level["flag"] <= Flag.SUSPECT, (
        "era_step FAILED on a sawtooth — if it can now see resets this case is obsolete, which "
        "would be good news and must be checked rather than assumed")
    assert boundary["flag"] == Flag.FAIL, (
        "checks.era_boundary did not catch a boundary reset. This is the NMP Secchi shape: the "
        "series climbs inside each era and drops between them, era means agree, and a level "
        "comparison returns a confident null on a record whose discontinuity is the finding")


def _k22_mutate(monkeypatch) -> None:
    """The bug: only the level comparison exists, so the reset is invisible."""
    from . import checks

    monkeypatch.setattr(checks, "era_boundary",
                        lambda *a, **k: {"flag": Flag.GOOD, "verdict": "(no boundary test)"},
                        raising=True)


# ---------------------------------------------------------------------------------------
# The catalogue
# ---------------------------------------------------------------------------------------

CATALOGUE: tuple[KnownAnswer, ...] = (
    KnownAnswer("K01", "flat-line thresholds in observations, ioos_qc wants seconds",
                "1,435 of 1,435 scenes FAILED, so the aggregate failed for the whole record",
                "decisions.md 2026-08-09", "qc.qartod.run",
                "the planted flat run is caught and nothing else is",
                _k01_check, _k01_mutate,
                rule="Convert every threshold into the units of the series it screens; a window "
                     "measured in observations is not one measured in seconds, and the mismatch "
                     "disables the test without a word."),
    KnownAnswer("K02", "rate-of-change per hour passed as per second",
                "an effective 180 K/h threshold that no ocean on earth could trip",
                "decisions.md 2026-08-09", "qc.qartod.run",
                "a 6 K jump in one hour is flagged",
                _k02_check, _k02_mutate,
                rule="A rate limit inherits the time unit of the data it screens; a per-hour "
                     "threshold applied to per-second data becomes one no signal can ever trip."),
    KnownAnswer("K03", "an RLR gross range applied to metric PSMSL files",
                "275 of 275 values FAILED and a whole source was condemned by a datum error",
                "decisions.md 2026-08-09", "qc.qartod.sea_level_metric",
                "a metric station is screened against its own median, not the RLR datum",
                _k03_check, _k03_mutate,
                rule="A gross range is a property of a datum, not of the sea; screen each series "
                     "against its own reference, never a range borrowed from a differently-"
                     "referenced product."),
    KnownAnswer("K04", "era_step on means missed a 30x break under a heavy tail",
                "'no detectable step' across the discontinuity this project documented itself",
                "decisions.md 2026-08-09", "qc.checks.era_step",
                "the median statistic finds the step the mean cannot",
                _k04_check, _k04_mutate,
                rule="A difference of means hides a step behind a heavy tail; test a break with a "
                     "statistic robust to the tail, not the mean alone."),
    KnownAnswer("K05", "NCEI OPeNDAP returns all-zero arrays, non-deterministically",
                "syntactically perfect data inside every plausible range",
                "closing-brief.md", "qc.checks.sentinel",
                "an all-zero array is SUSPECT and its run length is reported",
                _k05_check, _k05_mutate,
                rule="Values that are syntactically perfect and inside the plausible range are not "
                     "proof of a measurement; treat an all-zero or all-identical run as suspect and "
                     "report its length."),
    KnownAnswer("K06", "PSMSL -99999 missing markers read as sea level",
                "a real number in the file that is not a measurement",
                "NUMBERS.md; qc/streams.py", "qc.checks.sentinel",
                "the sentinel is counted and the stream FAILS",
                _k06_check, _k05_mutate,
                rule="A missing-data sentinel is a real number in the file and not a measurement; "
                     "enumerate the known sentinels and remove them before any statistic."),
    KnownAnswer("K07", "29 Secchi readings of exactly 0.0 m",
                "a hand-read disk at zero metres, inside the gross range",
                "NUMBERS.md; closing-brief.md", "qc.checks.sentinel",
                "exact zeros are counted and flagged SUSPECT",
                _k07_check, _k05_mutate,
                rule="Exact zero sits inside every plausible range, so a range test cannot catch "
                     "it; flag exact zeros wherever zero is not a physically real reading."),
    KnownAnswer("K08", "a land pixel at 29.18 mg m-3 in a basin whose p95 is 0.322",
                "no land mask; the value is a rooftop, and it is finite and plausible",
                "closing-brief.md", "qc.qartod.run",
                "the land value FAILS and open water does not",
                _k08_check, _k08_mutate,
                rule="A value can be finite, plausible, and still the wrong thing measured; a gross "
                     "range set from the water's own envelope catches a land pixel a textbook range "
                     "would pass."),
    KnownAnswer("K09", "different estimands differenced — two incidents, one guard",
                "CRW's polygon MAXIMUM minus our regional MEAN; and 54 matchups projected from a "
                "proxy product against 12 on the product actually used",
                "decisions.md 2026-08-08; multi-source-foundation-brief.md", "qc.checks.two_routes",
                "both are REFUSED on the estimand before any arithmetic, and like estimands are not",
                _k09_check, _k09_mutate,
                rule="Before differencing two numbers, check they are the same statistic of the "
                     "same quantity; a maximum minus a mean, or a proxy count against a real one, "
                     "returns a plausible number that is not a bias."),
    KnownAnswer("K10", "OISST NaN means ice-free, not missing",
                "averaging the finite cells alone made a basin ice-covered on 1 sample in 60",
                "closing-brief.md; covariates.py::ICE_AREA_THRESHOLD", "covariates.classify",
                "NaN counts as below the ice edge, and the AREA share decides, not the mean",
                _k10_check, _k10_mutate,
                rule="A NaN's meaning is dataset-specific; decide whether it is missing or a real "
                     "category before aggregating, and let the area share decide, not the mean of "
                     "the finite cells."),
    KnownAnswer("K11", "two climatologies fitted on different windows",
                "+0.861 K that looked like a product disagreement and was the baseline",
                "decisions.md 2026-08-09", "qc.checks.two_routes",
                "the shared-baseline route agrees and the split-baseline route does not",
                _k11_check, _k09_mutate,
                rule="Fit both climatologies on the same window, or the difference of anomalies "
                     "measures the gap between the baselines, not between the products."),
    KnownAnswer("K12", "TIRS delivered on the 30 m grid from a ~100 m instrument",
                "3,223 'pixels' where the instrument gives 249 independent samples",
                "decisions.md 2026-08-07", "qc.checks.grid_vs_instrument",
                "the resampled grid FAILS and a grid at the true footprint does not",
                _k12_check, _k12_mutate,
                rule="Count on the instrument's true footprint, not the delivered grid; a resampled "
                     "product offers more cells than it holds independent samples."),
    KnownAnswer("K13", "a boundary table labelled UTM that is Jordan Transverse Mercator",
                "three candidate CRSs each put the Reserve in a different country",
                "decisions.md 2026-08-08", "qc.checks.declared_crs",
                "the declared CRS FAILS the geometric check",
                _k13_check, _k13_mutate, requires=("pyproj",),
                rule="A declared CRS is metadata, and metadata lies; transform the coordinates and "
                     "check they land where the source says they do, never trust the label."),
    KnownAnswer("K14", "239 detached inland water bodies inflated a coastal strip 2.3x",
                "a hotel pool 6 km inland contributed its neighbourhood to a coastal statistic",
                "decisions.md 2026-08-07", "qc.checks.two_routes",
                "two sensors disagreeing on pure geometry is flagged",
                _k14_check, _k14_mutate,
                rule="When two sensors must agree on a purely geometric quantity, check that they "
                     "do; the disagreement is the cheapest available test of a mask."),
    KnownAnswer("K15", "a 1.8 km water mask deleted 61% of in-water records",
                "22,145 reef-fish records called land; the output sounds like a reef with no fish",
                "decisions.md 2026-08-08", "sources.water.mask_resolution_experiment",
                "the loss is measured against a finer mask and the deleted class is named",
                _k15_check, _k15_mutate,
                rule="A mask must be finer than the coastal length-scale of the records it clips; "
                     "measure what a coarse one deletes against a finer one, and name the class "
                     "lost."),
    KnownAnswer("K16", "CMR lists every granule twice from 2023 onward",
                "5,239 granules for 3,653 days; a climatology double-weighted for three years",
                "findings-log.md §4 trap 3", "invariant",
                "de-duplicating by granule name recovers one per day",
                _k16_check, _k16_check,
                rule="A catalogue's count is not a coverage check; de-duplicate by identity before "
                     "believing it, because a double-listed record double-weights everything "
                     "downstream."),
    KnownAnswer("K17", "earthaccess.open() short-returns and zip() truncates in silence",
                "lost about a third of a decade with zero warnings and zero errors",
                "findings-log.md §4 trap 4", "invariant",
                "requested against returned is compared, so a short return is visible",
                _k17_check, _k17_check,
                rule="Compare requested against returned on every fetch; a short return that zip() "
                     "silently truncates loses data with no error to catch it."),
    KnownAnswer("K18", "read failures folded into the rejected-on-criteria count",
                "a scene nobody could read looked like a scene that failed the criteria",
                "decisions.md 2026-08-09; NUMBERS.md", "invariant",
                "usable, rejected and never-read stay three separate outcomes",
                _k18_check, _k18_check,
                rule="Usable, rejected-on-criteria, and never-read are three outcomes; a scene "
                     "nobody could read is not a scene that failed the criteria, and merging them "
                     "fabricates a finding."),
    KnownAnswer("K19", "one CRW file, two date conventions",
                "header YYYY DD MM, rows YYYY MM DD; any day below 13 parses to a wrong date",
                "decisions.md 2026-08-08", "sources.crw.parse_virtual_station",
                "the header is not parsed as an observation",
                _k19_check, _k19_mutate,
                rule="Do not apply one date convention to a file that carries two; parse the data "
                     "block only, and never read a header field as an observation."),
    KnownAnswer("K20", "a one-signed departure from a co-located reference",
                "biofouling: monotone and accelerating until a cleaning event resets it",
                "qc/checks.py::drift", "qc.checks.drift",
                "the drifting sensor is SUSPECT and the clean one is not",
                _k20_check, lambda mp: _blind(mp, "drift"),
                rule="A monotone, one-signed departure from a co-located reference is drift, not "
                     "weather; a trend test alone misses the signature — compare against the "
                     "reference."),
    KnownAnswer("K21", "a comparison that silently changed its own population",
                "a rerun gave 1,283 species against a published 1,061 and no record-field filter "
                "closed the gap, because the gap was spatial: ~5% of records sit outside the fine "
                "mask and were edge-clamped to a verdict on no evidence",
                "findings-log.md §4 trap 12", "sources.water.mask_resolution_experiment",
                "the comparison runs only where both masks have an opinion, and says how many it "
                "excluded",
                _k21_check, _k21_mutate,
                # ⚠ This rule REPLACED one that encoded the wrong diagnosis — "a number is real
                # only if the record set behind it was persisted". The record set was fine; the
                # code was measuring a different population. The superseded wording is preserved
                # in findings-log trap 11, struck through, because the shape of that mistake is
                # the transferable part.
                rule="A null indicts the implementation as well as the hypothesis — and so does an "
                     "IRREPRODUCIBILITY. Before concluding a number cannot be re-derived, prove "
                     "the rerun measures the same population; 'no filter on any field explains it' "
                     "is not proof when the filter is spatial."),
    KnownAnswer("K22", "a boundary reset no level comparison can see",
                "the NMP Secchi record climbs ~2 m inside each era and resets -1.97 m between "
                "them; era means end 0.01 m apart over fifteen years and era_step returned 'no "
                "detectable step' on BOTH statistics",
                "findings-log.md §4 trap 13", "qc.checks.era_boundary",
                "the level test stays quiet and the boundary test FAILS — two shapes, two tests",
                _k22_check, _k22_mutate,
                rule="A null indicts the implementation — and an implementation that cannot "
                     "REPRESENT a class of artefact returns a null for every instance of it. That "
                     "is incompleteness in the test battery, not a bug, and it keeps producing "
                     "confident negatives until the battery covers the shape."),
)


def summary() -> dict[str, int]:
    """Counts for the reliability report's header line."""
    guarded = sum(1 for c in CATALOGUE if c.exercises != "invariant")
    return {"cases": len(CATALOGUE), "guarding_repo_code": guarded,
            "invariants_only": len(CATALOGUE) - guarded,
            "own_code_defects": sum(1 for c in CATALOGUE if c.id in {"K01", "K02", "K03", "K04"})}

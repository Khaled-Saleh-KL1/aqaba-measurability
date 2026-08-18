"""Guards for Variables C (oil / surface films), D (coastal change) and E (floods).

Each test below pins one way a plausible-looking number could be manufactured. They are cheap; the
failures they prevent have each already happened once in this project under a different variable.

    the failure                                  where it bit before
    -----------------------------------------    ------------------------------------------
    a verdict quietly taken from a friendlier     Gate A's kill condition, re-specified only
    threshold than the registered one             after a recorded human decision
    a false-positive floor computed over a        the thermal RMSE, inflated 3.4x by a scene
    period containing the very signal it          statistic standing in for a per-pixel mask
    is meant to exclude
    two sensors pooled across a resolution        the fluorometer break, where a step change
    or calibration step                           at an instrument boundary read as a trend
    a "signature" count with no false-positive    the MLD-fluorescence correlation, p = 0.003
    rate beside it                                and entirely an artefact
"""

from __future__ import annotations

import inspect

import numpy as np
import pandas as pd
import pytest

from aqaba_chl import planetary
from aqaba_chl.coastal import composites as C
from aqaba_chl.coastal import gate_d1 as D1
from aqaba_chl.coastal import gate_d2 as D2
from aqaba_chl.flood import catalogue as E
from aqaba_chl.sar import events as EV
from aqaba_chl.sar import gate_c1 as C1
from aqaba_chl.sar import gate_c2 as C2
from aqaba_chl.sar import gate_c3 as C3

# --------------------------------------------------------------------------------------
# Gate C1 — the wind window
# --------------------------------------------------------------------------------------

def _cat(times, winds, orbit="ASCENDING"):
    acq = pd.to_datetime(list(times))
    return pd.DataFrame({"acq": acq, "wind_ms": list(winds), "orbit": orbit,
                         "rel_orbit": 87, "platform": "S1A"})


def test_registered_wind_window_is_3_to_10_and_is_the_primary():
    """The bounds are Brekke & Solberg (2005). Changing them is a new registration, not an edit."""
    assert C1.WIND_WINDOWS[C1.PRIMARY] == (3.0, 10.0)
    assert C1.PRIMARY == "primary 3-10"


def test_verdict_uses_the_primary_window_and_never_a_wider_one():
    """A gate that reports three windows and grades itself on the friendliest is not a gate.

    Constructed so the primary fails and both sensitivity windows would pass: every scene sits at
    11 m/s, outside 3-10 but inside 2-12 and 3-14.
    """
    times = pd.date_range("2015-01-01", "2016-12-31", freq="5D")
    df = _cat(times, [11.0] * len(times))
    assert C1.verdict(df)[0] == "FAIL"
    assert C1.verdict(df, "permissive 2-12")[0] == "PASS"


def test_kill_condition_is_a_median_over_COMPLETE_years_only():
    """A part-year at either end would drag the median down for a reason unrelated to wind.

    The same shape of error as counting a never-downloaded year as an observed zero, which
    ``scripts/merge_backfill.py`` refuses to write.
    """
    times = list(pd.date_range("2015-11-01", "2018-02-01", freq="7D"))
    df = _cat(times, [5.0] * len(times))
    assert C1.complete_years(df) == [2016, 2017]


def test_unresolved_wind_is_not_counted_as_outside_the_window():
    """An acquisition whose wind is unknown is not an acquisition the wind disqualified."""
    times = pd.date_range("2016-01-01", "2016-12-25", freq="5D")
    winds = [5.0] * len(times)
    df = _cat(times, winds)
    df.loc[df.index[:10], "wind_ms"] = np.nan
    tab = C1.per_year(df)
    assert tab.loc[2016, "wind_known"] == len(times) - 10
    assert tab.loc[2016, "usable_share"] == 1.0


def test_wind_is_interpolated_to_the_acquisition_instant_not_averaged_over_the_day():
    """~06:40 and ~18:40 local sit on opposite sides of the sea breeze; a daily mean loses that."""
    hours = pd.date_range("2020-06-01 00:00", "2020-06-01 23:00", freq="1h")
    wind = pd.Series(np.linspace(0, 23, len(hours)), index=hours)
    acq = pd.Series(pd.to_datetime(["2020-06-01 03:30", "2020-06-01 15:30"]))
    got = C1.wind_at(acq, wind)
    assert np.isclose(got.iloc[0], 3.5, atol=0.01)
    assert np.isclose(got.iloc[1], 15.5, atol=0.01)
    assert got.iloc[1] != got.iloc[0] != wind.mean()


def test_the_catalogue_deduplicates_on_the_acquisition_minute():
    """CDSE lists IW_GRDH_1S and IW_GRDH_1S-COG for one pass; counting both doubles the cadence."""
    src = inspect.getsource(C1.fetch_acquisitions)
    assert 'dt.floor("min")' in src
    assert 'drop_duplicates(subset=["acq"]' in src


# --------------------------------------------------------------------------------------
# Gate C2 — the false-positive floor
# --------------------------------------------------------------------------------------

def test_dark_threshold_is_relative_to_the_scene_and_never_absolute():
    """An absolute dB threshold would flag every calm scene entirely and call it oil.

    Two identical scenes differing only by a uniform 6 dB offset — a calm day and a windy one —
    must produce the same feature count.
    """
    rng = np.random.default_rng(0)
    water = np.ones((400, 400), dtype=bool)
    base = rng.gamma(shape=4.4, scale=1 / 4.4, size=(400, 400)).astype("float32") * 0.05
    base[150:260, 150:260] *= 10 ** (-6 / 10)          # a real 6 dB hole
    calm = detect_count(base, water)
    windy = detect_count(base * 10 ** (6 / 10), water)  # whole scene 6 dB brighter
    assert calm == windy == 1


def detect_count(arr, water):
    return C2.detect(arr, water, res_m=20.0)["n_features"]


def test_speckle_alone_does_not_make_a_feature():
    """4.4-look speckle at 10 m must not clear the registered 0.1 km2 minimum on its own."""
    rng = np.random.default_rng(1)
    water = np.ones((500, 500), dtype=bool)
    speckle = rng.gamma(shape=4.4, scale=1 / 4.4, size=(500, 500)).astype("float32") * 0.04
    assert C2.detect(speckle, water, res_m=20.0)["n_features"] == 0


def test_boxcar_runs_in_linear_power_not_in_dB():
    """The mean of a log is not the log of a mean; averaging in dB biases the floor low."""
    src = inspect.getsource(C2.detect)
    log_at = src.index("np.log10")
    filt_at = src.index("uniform_filter")
    assert filt_at < log_at, "the boxcar must be applied before the dB conversion"


def test_the_floor_excludes_scenes_around_a_confirmed_spill():
    """A floor computed over a period containing a real spill is not a floor. Registered §1.2."""
    src = inspect.getsource(C2.main)
    assert "events.contaminated" in src
    times = pd.Series(pd.to_datetime(["2016-08-25", "2019-03-04", "2022-08-11"]))
    flags = EV.contaminated(times)
    assert list(flags) == [True, False, True]


def test_the_water_mask_is_not_derived_from_the_radar_itself():
    """Deriving water from backscatter classifies every calm patch and every slick as land."""
    src = inspect.getsource(C2.build_water_mask)
    assert 'planetary.search("s2"' in src
    assert "vv" not in src.replace("MASK_YEARS", "")


# --------------------------------------------------------------------------------------
# Gate C3 — validation, and the circularity it may not commit
# --------------------------------------------------------------------------------------

def test_every_confirmed_event_carries_a_source_outside_the_imagery():
    for _, e in EV.CONFIRMED_EVENTS.iterrows():
        assert isinstance(e["source"], str) and len(e["source"]) > 20
        assert isinstance(e["date_confidence"], str)


def test_an_unpublished_spill_size_stays_unknown_and_is_never_estimated():
    """Filling it from a satellite scene is the circularity §1.3 forbids, wearing a number."""
    unknown = EV.CONFIRMED_EVENTS[EV.CONFIRMED_EVENTS["area_km2"].isna()]
    assert len(unknown) >= 1
    src = inspect.getsource(C3)
    for banned in ("fillna", "estimate_area", "area_from_scene"):
        assert banned not in src


def test_detectability_compares_published_size_against_the_REGISTERED_floor():
    det = C3.detectability()
    assert (det["min_feature_km2"] == C2.MIN_FEATURE_KM2).all()
    small = det[det["date"] == pd.Timestamp("2022-08-14")].iloc[0]
    assert small["area_over_floor"] < 0.01, "the 2022 event is two orders below the floor"


# --------------------------------------------------------------------------------------
# Gate D1 / D2 — coastal change
# --------------------------------------------------------------------------------------

def _composite(years, ndwi, ndbi=None):
    import xarray as xr
    ndwi = np.asarray(ndwi, dtype="float32")
    ndbi = np.zeros_like(ndwi) if ndbi is None else np.asarray(ndbi, dtype="float32")
    ds = xr.Dataset(
        {"ndwi": (("year", "y", "x"), ndwi), "ndbi": (("year", "y", "x"), ndbi),
         "n_obs": (("year", "y", "x"), np.full(ndwi.shape, 6, dtype="int16"))},
        coords={"year": list(years),
                "y": np.arange(ndwi.shape[1]) * -20.0 + 3_270_000,
                "x": np.arange(ndwi.shape[2]) * 20.0 + 690_000})
    ds.attrs.update(res_m=20.0, epsg=C.EPSG, sensor="test")
    return ds


def test_water_threshold_is_the_index_zero_crossing_not_a_tuned_value():
    assert D1.NDWI_WATER == 0.0
    assert C.BASELINE_YEARS == 3


def test_a_single_year_flip_does_not_count_as_conversion():
    """Registered §2.2: a class change counts only after PERSIST_YEARS. Kills tide and cloud."""
    flags = np.array([[[True]], [[True]], [[False]], [[True]], [[True]]])
    got = D1._persist(flags, 2)[:, 0, 0]
    assert list(got) == [False, True, False, False, True]


def test_persistence_never_backfills_the_opening_years():
    flags = np.ones((4, 1, 1), dtype=bool)
    assert not D1._persist(flags, 3)[:2].any()
    assert D1._persist(flags, 3)[2:].all()


def test_the_flipflop_floor_counts_a_reclamation_as_zero_noise():
    """A pixel that turns to land and stays land is signal; one that oscillates is the floor."""
    pytest.importorskip("pyproj")  # ships with the [geo] extra, not with [dev]
    n = 6
    ndwi = np.zeros((n, 4, 8), dtype="float32")
    ndwi[:, :, :4] = 0.3                       # left half water in the baseline
    ndwi[3:, 1, 1] = -0.3                      # one pixel reclaimed from year 3 on
    ndwi[::2, 2, 2] = -0.3                     # one pixel oscillating every other year
    ds = _composite(range(2015, 2015 + n), ndwi)
    strips = D1.build_strips(ds)
    lw = D1.land_water_change(ds, strips)
    assert lw["water_to_land_km2"].iloc[-1] > 0
    assert lw["flipflop_km2"].iloc[-1] > 0


def test_sentinel2_and_landsat_composites_are_never_pooled():
    """A 30 m pixel on the waterline covers 9x the mixed-pixel area of a 10 m one."""
    assert C.GRID_M["s2"] != C.GRID_M["landsat"]
    src = inspect.getsource(D1.main)
    assert "for sensor in sensors" in src
    # Every reported table is built inside the per-sensor loop, so no cross-sensor concat exists.
    assert "pd.concat" not in src


def test_ndbi_is_never_called_a_built_up_classifier():
    """Bare rock and sand sit high on NDBI in a desert. The claim is 'changed', not 'is built'."""
    for mod in (D1, D2):
        src = inspect.getsource(mod)
        assert "built_up" not in src and "is_built" not in src
    assert "changed_frac" in inspect.getsource(D1.surface_change)


def test_metric_1_does_not_use_the_inland_control_as_its_floor():
    """There is no shoreline 5 km inland, so the control returns zero and looks like a perfect floor."""
    src = inspect.getsource(D1.land_water_change)
    assert "control" not in src
    assert "flip" in src


def test_known_works_are_committed_with_dates_and_sources_before_any_map_is_read():
    for _, w in D2.KNOWN_WORKS.iterrows():
        assert w["start_year"] <= w["end_year"]
        assert isinstance(w["source"], str) and len(w["source"]) > 15
        assert 29.3 < w["lat"] < 29.6 and 34.9 < w["lon"] < 35.1


def test_marsa_zayed_start_is_the_cornerstone_year_with_2024_kept_as_a_sensitivity():
    """A one-year error in a works date is the difference between a pre-window and a post-window."""
    mz = D2.KNOWN_WORKS[D2.KNOWN_WORKS["name"] == "Marsa Zayed"].iloc[0]
    assert mz["start_year"] == 2025
    assert mz["start_year_alt"] == 2024
    assert "foundation stone" in mz["source"]


def test_spatial_null_feasibility_is_arithmetic_and_opens_no_change_map():
    """Part 1 is a result, not a method: it must not depend on a threshold or on any imagery."""
    src = inspect.getsource(D2.null_feasibility)
    for banned in ("ndwi", "ndbi", "NDWI_WATER", "NDBI_SIGMA", "percentile"):
        assert banned not in src
    # L_coast > 2*k*r + 2*sum(R): with k=3, sum R=7.5, r=3 the requirement is 33 km.
    assert 2 * 3 * 3.0 + 2 * 7.5 == 33.0


def test_placebo_windows_are_the_same_length_as_the_treatment_windows():
    """An unequal-length comparison is not a placebo — more composites means less noise."""
    years = np.arange(1984, 2027)
    pre, post, L = D2._windows(years, 2013, 2014, D2.WINDOW_L)
    assert len(pre) == len(post) == L == 3
    assert list(years[pre]) == [2010, 2011, 2012]
    assert list(years[post]) == [2015, 2016, 2017]
    for a, b in D2._placebo_pairs(years, 2013, L):
        assert len(a) == len(b) == L
        assert years[b[-1]] < 2013, "a placebo window must lie entirely before the works"


def test_a_short_post_period_shrinks_the_PRE_window_too():
    """Marsa Zayed has 2 post composites; the pre window must shrink to match, not stay at 3."""
    years = np.arange(1984, 2027)
    pre, post, L = D2._windows(years, 2025, 2026, D2.WINDOW_L)
    assert L == 2 and len(pre) == len(post) == 2
    assert list(years[pre]) == [2023, 2024]
    assert list(years[post]) == [2025, 2026]


def test_detection_uses_the_placebo_MAXIMUM_not_a_percentile():
    """With 8-13 placebo pairs a 95th percentile IS the maximum; §3.3a paid for that once."""
    src = inspect.getsource(D2.before_after)
    assert "plac.max()" in src
    assert "percentile" not in src


def test_the_control_is_the_same_pixels_earlier_and_never_a_neighbouring_stretch():
    """This is what makes Part 2 impossible to contaminate — no other coastline enters it."""
    src = inspect.getsource(D2.before_after)
    for banned in ("null_centres", "spatial_null", "rng", "choice"):
        assert banned not in src


# --------------------------------------------------------------------------------------
# Variable E — the flood catalogue
# --------------------------------------------------------------------------------------

def _precip(values, start="1984-01-01"):
    idx = pd.date_range(start, periods=len(values), freq="D")
    return pd.Series(values, index=idx, name="precip_mm")


def test_events_are_selected_by_RANK_and_never_by_the_absolute_mm_bar():
    """ERA5's catchment mean understates convective peaks, so a point-gauge bar returns nothing.

    Every value here is below the descriptive 10 mm bar; the catalogue must still fill.
    """
    vals = np.zeros(4000)
    vals[::150] = np.linspace(0.5, 5.0, len(vals[::150]))
    ev = E.events(_precip(vals))
    assert len(ev) == E.TOP_N
    assert not ev["clears_abs_mm"].any()
    src = inspect.getsource(E.events)
    assert "ABS_MM" in src and "precip >= ABS_MM" not in src


def test_a_multi_day_storm_is_one_event():
    vals = np.zeros(3000)
    vals[100:105] = [20.0, 30.0, 25.0, 15.0, 10.0]     # one storm, five wet days
    vals[500::100] = 1.0
    ev = E.events(_precip(vals))
    storm = ev[(ev["date"] >= "1984-04-01") & (ev["date"] <= "1984-04-30")]
    assert len(storm) <= 1, "a five-day storm must not spend five slots of the catalogue"


def test_the_catalogue_reports_the_mm_value_so_it_cannot_pass_as_a_climatology():
    vals = np.zeros(3000)
    vals[::120] = np.linspace(1, 40, len(vals[::120]))
    ev = E.events(_precip(vals))
    assert "precip_mm" in ev.columns and "clears_abs_mm" in ev.columns


def test_control_dates_are_drawn_from_the_events_own_months_and_stay_clear_of_them():
    vals = np.zeros(4000)
    vals[::130] = np.linspace(1, 40, len(vals[::130]))
    p = _precip(vals)
    ev = E.events(p)
    ctrl = E.control_dates(p, ev)
    assert len(ctrl) > 0
    assert set(pd.DatetimeIndex(ctrl).month) <= set(ev["month"])
    for c in ctrl:
        assert all(abs((c - e).days) > E.WINDOW_D for e in ev["date"])


def test_the_detection_statistic_is_a_spatial_EXCESS_not_a_polygon_median():
    """A polygon median dilutes a point-source plume — the error that killed Gate B's first pass."""
    src = inspect.getsource(E._polygon_excess)
    assert "percentile(vals, 95)" in src and "np.median(vals)" in src
    assert "-" in src.split("return")[-1]


def test_the_verdict_cannot_confirm_the_mechanism_without_the_control_rate():
    ev_tab = pd.DataFrame({"date": pd.to_datetime(["2000-01-01", "2001-01-01"]),
                           "sensor": "landsat", "signature": [False, False], "no_look": False})
    ct_tab = pd.DataFrame({"date": pd.to_datetime(["2000-06-01"]), "sensor": "landsat",
                           "signature": [False], "no_look": False})
    tag, why = E.verdict(ev_tab, ct_tab)
    assert tag == "HYPERPYCNAL CONFIRMED"
    assert "control hit rate" in why


def test_a_signature_rate_at_or_below_the_control_indicts_the_implementation():
    """decisions.md's standing rule: a null indicts the estimator as well as the hypothesis."""
    ev_tab = pd.DataFrame({"date": pd.to_datetime(["2000-01-01", "2001-01-01"]),
                           "sensor": "landsat", "signature": [True, False], "no_look": False})
    ct_tab = pd.DataFrame({"date": pd.to_datetime(["2000-06-01", "2001-06-01"]),
                           "sensor": "landsat", "signature": [True, False], "no_look": False})
    tag, why = E.verdict(ev_tab, ct_tab)
    assert tag == "NOT SPECIFIC"
    assert "implementation" in why


def test_variable_e_never_presents_itself_as_a_forecast():
    src = inspect.getsource(E)
    assert "NOT A PRODUCT" in src
    for banned in ("def forecast", "predict_flood", "flood_forecast"):
        assert banned not in src


# --------------------------------------------------------------------------------------
# Shared optical reader
# --------------------------------------------------------------------------------------

def test_the_sentinel2_baseline_offset_is_applied_from_baseline_04():
    """Baseline 04.00 added a −1000 BOA offset and Planetary Computer serves the raw DN."""
    dn = np.array([1224.0], dtype="float32")
    old = planetary.to_reflectance("s2", dn, "02.12")
    new = planetary.to_reflectance("s2", dn, "05.10")
    assert np.isclose(old[0], 0.1224)
    assert np.isclose(new[0], 0.0224)


def test_the_offset_cannot_flip_the_ndwi_water_threshold():
    """The sign is immune — same numerator, larger denominator. NDBI's magnitude is not."""
    g, n = np.array([300.0]), np.array([250.0])
    raw = (g - n) / (g + n)
    shifted = ((g + 1000) - (n + 1000)) / ((g + 1000) + (n + 1000))
    assert np.sign(raw) == np.sign(shifted)
    assert abs(shifted[0]) < abs(raw[0])


def test_landsat_reflectance_applies_the_offset_as_well_as_the_scale():
    """The scale cancels in a normalised difference; the offset does not, and it moves the shore."""
    dn = np.array([10000.0], dtype="float32")
    assert np.isclose(planetary.to_reflectance("landsat", dn)[0], 10000 * planetary.L2_SCALE + planetary.L2_OFFSET)


def test_scene_cloud_cover_is_never_used_as_the_pixel_mask():
    src = inspect.getsource(C._scene_indices)
    assert "planetary.valid_mask" in src
    assert "eo:cloud_cover" not in src


def test_an_incomplete_rainfall_record_is_refused_because_the_criterion_is_a_rank(tmp_path):
    """A year never downloaded is indistinguishable from a year with no rain, and dropping it
    silently promotes ten other days into the top 20. Same guard as merge_backfill's."""
    from aqaba_chl.ingest import chirps

    idx = pd.date_range("1984-01-01", "1985-12-31", freq="D")
    p = tmp_path / "s.csv"
    pd.Series(0.0, index=idx, name="precip_mm").to_csv(p)

    chirps.load(p, start=1984, end=1985)          # complete for its declared window: fine
    try:
        chirps.load(p, start=1984, end=1990)      # 5 years missing: must refuse
    except ValueError as exc:
        assert "INCOMPLETE" in str(exc) and "RANK" in str(exc)
    else:
        raise AssertionError("load() accepted a record with five missing years")


# --------------------------------------------------------------------------------------
# The detection gap — what would actually see a 700 m2 spill
# --------------------------------------------------------------------------------------

def test_detection_criterion_is_johnsons_and_not_one_invented_here():
    """A published criterion cannot be tuned to the answer; a chosen one can."""
    from aqaba_chl.sar import detection_gap as G
    assert (G.PX_DETECT, G.PX_RECOGNISE, G.PX_IDENTIFY) == (4.0, 16.0, 26.0)
    assert "Johnson" in G.__doc__


def test_sentinel1_gsd_is_the_RESOLUTION_not_the_pixel_spacing():
    """Quoting 10 m spacing for a ~20 m resolution overstates what it resolves by 2x — the same
    class of error as counting TIRS pixels on the delivered 30 m grid."""
    from aqaba_chl.sar import detection_gap as G
    s1 = G.SENSORS[G.SENSORS["name"].str.startswith("Sentinel-1")].iloc[0]
    assert s1["gsd_m"] == 20.0
    assert "NOT resolution" in s1["binds"]


def test_no_free_sensor_reaches_the_confirmed_spill():
    from aqaba_chl.sar import detection_gap as G
    cap = G.capability(G.SPILL_M2)
    assert not cap[cap["access"] == "free"]["detects"].any()
    s2 = cap[cap["name"] == "Sentinel-2 MSI"].iloc[0]
    assert 2.0 < s2["px_across"] < 3.0, "S2 is the closest free option and is still short"
    assert G.verdict(cap)[0].startswith("NOT REACHABLE")


def test_every_cost_line_carries_a_confidence_label():
    """A guessed price presented as a figure is exactly what this project exists to prevent."""
    from aqaba_chl.sar import detection_gap as G
    headers = [ln for ln in G.COST_LINES if ln.startswith("OPTION")]
    assert len(headers) >= 5
    for ln in headers:
        assert any(tag in ln for tag in ("[listed", "[quote", "[regulatory")), ln


def test_a_split_wind_store_merges_and_reports_its_seam(tmp_path):
    """CDS delivers whatever blocks it manages, so u may arrive full-range while v arrives in two
    halves. The merge must work, and any step with one component but not the other must be
    reported rather than becoming a silent NaN nobody counted."""
    import warnings

    import xarray as xr

    # open_mfdataset chunks through dask, which ships with the `ingest` extra that CI does
    # not install. This exercises the ingest path rather than the data contract, so it skips
    # there rather than earning dask a place in the install.
    pytest.importorskip("dask", reason="the multi-file merge needs the `ingest` extra")

    from aqaba_chl.ingest import era5_aux as A

    def mk(name, var, y0, y1, val):
        t = pd.date_range(f"{y0}-01-01 03:00", f"{y1}-12-31 16:00", freq="6h")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            xr.Dataset({var: (("valid_time", "latitude", "longitude"),
                              np.full((len(t), 2, 2), val, dtype="float32"))},
                       coords={"valid_time": t, "latitude": [29.5, 29.25],
                               "longitude": [34.9, 35.1]}).to_netcdf(tmp_path / name)

    mk("era5_s1wind_2014_2026_10m_u_component_of_wind.nc", "u10", 2014, 2026, 3.0)
    mk("era5_s1wind_2014_2019_10m_v_component_of_wind.nc", "v10", 2014, 2019, 4.0)
    mk("era5_s1wind_2020_2026_10m_v_component_of_wind.nc", "v10", 2020, 2026, 4.0)

    s = A.load_wind_speed(tmp_path)
    assert s.index.min().year == 2014 and s.index.max().year == 2026
    assert s.index.is_monotonic_increasing and not s.index.duplicated().any()
    resolved = s.dropna()
    assert np.allclose(resolved.values, 5.0), "sqrt(3^2 + 4^2) on every resolved step"
    # the seam is counted, not hidden
    assert s.attrs["seam_steps"] == int(s.isna().sum())
    assert s.attrs["n_files"] == 3

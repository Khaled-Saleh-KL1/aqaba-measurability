"""Guards for Gate B — the clarity signal, the glint filter, and the re-specified Gate A bar.

No network. What is worth pinning here is the arithmetic that turns pixels into a verdict: the
contrast construction that cancels the bottom, the physics-set glint threshold, and the bar that
replaced an unpassable one.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from aqaba_chl.turbidity import gate_b as B
from aqaba_chl.turbidity import gate_b_report as R


def _series(n=200, start="2022-01-01", step=5, reef_extra=0.004, nir=0.005, seed=0):
    """A synthetic scene series: reef sits slightly above deep water, with noise."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=n, freq=f"{step}D")
    deep = 0.012 + rng.normal(0, 0.0005, n)
    reef = deep + reef_extra + rng.normal(0, 0.0008, n)
    return pd.DataFrame({
        "id": [f"S2_{i}" for i in range(n)], "datetime": idx, "date": idx,
        "cloud_scene": 1.0, "n_reef": 40000, "n_deep": 100000, "bad_frac": 0.0,
        "blue_reef": reef + 0.01, "blue_deep": deep + 0.01,
        "red_reef": reef, "red_deep": deep,
        "nir_reef": nir, "nir_deep": nir,
        "glinted": np.asarray(nir) > B.GLINT_NIR_MAX,
        "sun_elevation": 50.0,
    }).assign(contrast_red=lambda d: d.red_reef - d.red_deep,
              contrast_blue=lambda d: d.blue_reef - d.blue_deep)


# --------------------------------------------------------------------------------------
# The glint filter
# --------------------------------------------------------------------------------------

def test_glint_threshold_is_the_physics_value_not_a_fitted_one():
    """Registered before the series was built. Water absorbs NIR almost completely, so
    deep-water NIR above ~0.02 is not water-leaving radiance."""
    assert B.GLINT_NIR_MAX == 0.02


def test_glinted_scenes_are_excluded_from_the_signal():
    clean = _series(nir=0.005)
    glint = _series(nir=0.09, seed=1)
    df = pd.concat([clean, glint], ignore_index=True)
    assert R.glint_report(df)["glint_fraction"] == 0.5
    assert R.signal_vs_noise(df)["n_clean_scenes"] == len(clean)


def test_a_spectrally_flat_bright_scene_is_what_glint_looks_like():
    """The diagnostic that identified it: glint is a mirror reflection, so it raises every band
    almost equally, whereas clear water falls steeply from blue to NIR."""
    water = {"blue": 0.029, "red": 0.015, "nir": 0.012}
    glint = {"blue": 0.095, "red": 0.084, "nir": 0.082}
    assert water["blue"] / water["nir"] > 2.0, "clear water must fall steeply across the spectrum"
    assert glint["blue"] / glint["nir"] < 1.3, "glint must be near-flat"
    assert glint["nir"] > B.GLINT_NIR_MAX and water["nir"] < B.GLINT_NIR_MAX


# --------------------------------------------------------------------------------------
# The contrast construction
# --------------------------------------------------------------------------------------

def test_contrast_cancels_a_scene_wide_offset():
    """Glint, aerosol and AC residual are near-uniform over 9 km, so a scene-wide additive
    offset must leave the reef-minus-deep contrast untouched. This is what makes the index
    robust to the sevenfold seasonal swing in absolute reflectance."""
    df = _series()
    a = (df["red_reef"] - df["red_deep"]).values
    shifted = ((df["red_reef"] + 0.07) - (df["red_deep"] + 0.07)).values
    assert np.allclose(a, shifted)


def test_contrast_cancels_a_static_bottom_contribution():
    """Bright carbonate sand adds a large CONSTANT to the reef band. It must drop out of the
    anomaly, which is why shallow-water bottom contamination limits absolute retrieval but not
    change detection."""
    df = _series()
    withbottom = df.copy()
    withbottom["red_reef"] = withbottom["red_reef"] + 0.05      # static bottom contribution
    withbottom["contrast_red"] = withbottom["red_reef"] - withbottom["red_deep"]
    a1 = R.anomaly(df)
    a2 = R.anomaly(withbottom)
    assert np.allclose(a1.values, a2.values, atol=1e-12)


# --------------------------------------------------------------------------------------
# The re-specified Gate A bar
# --------------------------------------------------------------------------------------

def test_gate_a_passes_when_revisit_is_shorter_than_memory():
    tag, _ = R.gate_a_verdict(efold_d=12.0, revisit_d=5.0)
    assert tag == "PASS"


def test_gate_a_fails_when_the_signal_changes_faster_than_the_sensor_looks():
    tag, _ = R.gate_a_verdict(efold_d=3.0, revisit_d=5.0)
    assert tag == "FAIL"


def test_gate_a_bar_is_about_the_phenomenon_not_another_sensor():
    """The withdrawn bar compared against MODIS's day-share, which no 5-day sensor can clear
    anywhere. The replacement must not reference another sensor at all."""
    import inspect
    src = inspect.getsource(R.gate_a_verdict)
    assert "MODIS_DAY_SHARE" not in src
    assert "revisit" in src and "decorrelation" in src


def test_e_folding_interpolates_between_sampled_lags():
    ac = pd.DataFrame({"autocorr": [0.9, 0.5, 0.2], "n_pairs": [100, 100, 100]},
                      index=pd.Index([5, 10, 20], name="lag_days"))
    ef = B.e_folding(ac)
    assert 10 < ef < 20, f"1/e = 0.368 sits between the 10 d and 20 d lags, got {ef}"


def test_e_folding_reports_infinity_when_memory_outlasts_the_sampled_lags():
    ac = pd.DataFrame({"autocorr": [0.9, 0.8, 0.7], "n_pairs": [50, 50, 50]},
                      index=pd.Index([5, 10, 20], name="lag_days"))
    assert not np.isfinite(B.e_folding(ac))


# --------------------------------------------------------------------------------------
# The second figure must stay separate
# --------------------------------------------------------------------------------------

def test_use_cadence_is_reported_separately_from_the_physics_bar():
    """They answer different questions and conflating them is the slippage the 2026-08-07
    decision explicitly warned against, so they must not share a code path."""
    import inspect
    assert "efold" not in inspect.getsource(R.use_cadence_report)
    assert "cadence" not in inspect.getsource(R.gate_a_verdict).lower()


def test_use_cadence_counts_only_glint_free_observations():
    df = pd.concat([_series(n=100, nir=0.005), _series(n=100, nir=0.09, seed=2)],
                   ignore_index=True)
    tab = R.use_cadence_report(df)
    assert (tab["clear_obs_per_year"] <= 100).all()


def test_mask_distance_scales_with_the_pixel_size_it_is_told():
    """A 20 m SCL grid and a 10 m reprojected one must not give the same distance in metres for
    the same pixel count — getting this wrong doubles every distance-from-shore band."""
    scl = np.full((60, 60), B.SCL_WATER)
    scl[:2, :] = B.SCL_LAND[0]
    reef20, _, _ = B._masks(scl, pixel_m=20.0)
    reef10, _, _ = B._masks(scl, pixel_m=10.0)
    assert reef10.sum() > reef20.sum(), (
        "a 300 m band spans 30 cells at 10 m but only 15 at 20 m, so the 10 m mask must "
        "select MORE cells — asserting this the other way round is the off-by-two that "
        "the pixel_m argument exists to prevent")

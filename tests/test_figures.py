"""Guards for the figure engine — the stamp that must be present, and the line that must not.

The two figure-specific failure modes this project has already paid for: a picture that travels
without its caveat (the caveat lives in slide notes and is lost on a screenshot), and a trend line
fitted across an uncorrected instrument step (an artefact with a p-value). Both are asserted here.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

# The figures package imports matplotlib at load (aqaba_chl/figures/_style.py). CI installs
# core+dev only — the app extra is deliberately excluded (see .github/workflows/ci.yml) — so skip
# this whole module cleanly there rather than crash collection for the entire suite.
pytest.importorskip("matplotlib")

from aqaba_chl import figures
from aqaba_chl.figures import _style


def _bare_fig():
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    return fig


def _close(fig):
    import matplotlib.pyplot as plt

    plt.close(fig)


def test_finish_raises_when_any_stamp_is_missing():
    """scope, caveat and command are not optional — a figure without them looks finished and is not."""
    for missing in ("scope", "caveat", "command"):
        kw = {"scope": "GULF", "caveat": "a caveat that travels", "command": "python -m demo"}
        kw[missing] = ""
        fig = _bare_fig()
        with pytest.raises(ValueError):
            _style.finish(fig, **kw)
        _close(fig)


def test_finish_rejects_a_scope_outside_the_numbers_md_vocabulary():
    """A figure scoped to a region convention does not name is mis-scoped, and it is caught here."""
    fig = _bare_fig()
    with pytest.raises(ValueError):
        _style.finish(fig, scope="NEARSHORE", caveat="c", command="python -m demo")
    _close(fig)


def test_finish_stamps_all_three_onto_the_figure():
    fig = _bare_fig()
    _style.finish(fig, scope="RESERVE", caveat="the caveat that travels", command="python -m demo")
    text = " ".join(t.get_text() for t in fig.texts)
    assert "RESERVE" in text and "the caveat that travels" in text and "python -m demo" in text
    _close(fig)


def test_the_registry_discovers_the_three_demo_figures_each_with_a_claim():
    """`--list` prints the claim of every registered figure; a claimless figure is a broken row."""
    reg = figures.registry()
    for name in ("f1_cross_sensor", "f2_two_routes", "f3_archive"):
        assert name in reg, f"{name} was not discovered by the registry"
        assert reg[name].claim.strip(), f"{name} registered no claim for --list"


def test_instrument_colours_are_defined_once_and_imported_not_repeated():
    """TM/ETM+/TIRS get one colour each, in _style, shared by every figure that draws them."""
    from aqaba_chl.figures import f3_archive

    assert set(_style.INSTRUMENT_COLOURS) == {"tm", "etm+", "tirs"}
    assert len(set(_style.INSTRUMENT_COLOURS.values())) == 3, "the three instruments must differ"
    # The figure must use the shared mapping object, not a private copy that could drift.
    assert f3_archive.INSTRUMENT_COLOURS is _style.INSTRUMENT_COLOURS


def test_f3_draws_no_trend_or_regression_line():
    """The record crosses an uncorrected −0.811 K step at 2013; a slope fitted across it is an
    artefact with a p-value. F3 draws points and reference markers only — nothing may vary in both
    axes, which is the signature of a fitted line."""
    from aqaba_chl.figures import f3_archive

    df = pd.DataFrame({
        "date": pd.to_datetime(["2000-06-01", "2001-06-01", "2014-06-01", "2015-06-01"]),
        "value": [22.0, 23.0, 24.0, 25.0],
        "sensor": ["tm", "tm", "tirs", "tirs"],
    })
    fig = f3_archive.render(series=df)
    for ax in fig.axes:
        for line in ax.lines:
            varies_x = len(set(np.atleast_1d(line.get_xdata()).tolist())) > 1
            varies_y = len(set(np.atleast_1d(line.get_ydata()).tolist())) > 1
            assert not (varies_x and varies_y), (
                "a line varying in both x and y on F3 is a trend/regression artist — "
                "reference markers vary in only one axis")
    _close(fig)


@pytest.mark.parametrize("name", ["f1_cross_sensor", "f2_two_routes", "f3_archive"])
def test_each_demo_figure_renders_and_stamps_its_command(name):
    """End-to-end on this machine's data; skipped where the gitignored inputs are not held."""
    fig_spec = figures.registry()[name]
    try:
        fig = fig_spec.render()
    except figures.InputMissing:
        pytest.skip(f"{name}: gitignored input not on this machine")
    text = " ".join(t.get_text() for t in fig.texts)
    assert "python -m" in text, f"{name} rendered without stamping its source command"
    _close(fig)


def test_the_crw_cross_check_fits_a_shared_baseline_not_two_separate_ones():
    """F2 rests on this. decisions.md 2026-08-09: fitting each day-of-year climatology on its OWN
    span turns a CRW cache reaching back to 1986 into a spurious ~−0.46 K "disagreement" against a
    2013-onward Landsat series. On the shared window the two products agree to well under 0.2 K.
    Skipped where the gridded cache / pixel-noise series are not on this machine."""
    from aqaba_chl.sources import crw

    r = crw.cross_check_against_landsat()
    if r.get("status") != "ok":
        pytest.skip("CRW gridded cache / thermal_pixel_noise not held")
    bias = r["anomaly"]["bias"]
    assert abs(bias) < 0.2, (
        f"shared-baseline anomaly bias {bias:+.3f} K is too large — a value near −0.46 K is the "
        "own-baseline regression the shared-window fit exists to prevent (decisions.md 2026-08-09)")

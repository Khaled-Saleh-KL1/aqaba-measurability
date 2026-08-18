"""Guards for the four supporting figures — the claim-ledger rules, made executable.

Kept separate from ``test_figures.py`` so the engine's own guards and these do not collide while
both task branches are open. What is asserted here is what ``docs/briefs/mvp-demo-brief.md`` §3 forbids:

  * F4 may never show 566 as a bare result — struck through AND marked do-not-quote.
  * F6 may never call the tide measured — it is modelled and extrapolated 11.1 km.
  * F7 may never colour UNVERIFIED as open, and never conflate it with never-audited.

⚠ F4 and F6 read gitignored inputs that are absent on most machines, so their end-to-end tests
skip. **The injected-data tests below do not skip** — they exercise the same ``render`` through
``Figure.render(data)``, which is why that parameter exists. A figure nobody can run is a figure
nobody has checked.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

# render/registry load matplotlib via aqaba_chl/figures/_style.py; CI installs core+dev only (the
# app extra is deliberately excluded — see .github/workflows/ci.yml), so skip this module there
# rather than fail every render test. Local/dev runs with matplotlib installed run them all.
pytest.importorskip("matplotlib")

from aqaba_chl import figures

SUPPORTING = ["f4_mask_resolution", "f5_reserve_resolution", "f6_tide_covariate",
              "f7_inventory_timeline"]


def _close(fig):
    import matplotlib.pyplot as plt

    plt.close(fig)


def _text_of(fig) -> str:
    """Every string drawn anywhere on the figure — stamps, titles, annotations, tick labels."""
    parts = [t.get_text() for t in fig.texts]
    for ax in fig.axes:
        parts += [ax.get_title(), ax.get_xlabel(), ax.get_ylabel()]
        parts += [t.get_text() for t in ax.texts]
        if (leg := ax.get_legend()) is not None:
            parts += [t.get_text() for t in leg.get_texts()]
            if leg.get_title() is not None:
                parts.append(leg.get_title().get_text())
    return " ".join(parts)


# --------------------------------------------------------------------------- fixtures (injected)

def _f4_data() -> dict:
    """A miniature of ``water.mask_resolution_experiment`` plus the two masks it compares."""
    rng = np.random.default_rng(20260809)
    n = 60
    coarse = np.zeros(n, bool)
    coarse[:20] = True
    fine = np.zeros(n, bool)
    fine[:50] = True
    return {
        # Today's run, footprint-restricted. ⚠ 566 is unchanged and reproduces exactly; the rest
        # drifted by two days of OBIS growth. See sources.water.mask_resolution_experiment on why
        # the comparison is defined only where both masks have an opinion.
        "experiment": {
            "n": 39_930, "n_outside_fine_footprint": 2_110,
            "coarse_water_frac": 0.326, "fine_water_frac": 0.931,
            "lost_to_coarseness": 24_390, "species_coarse": 566, "species_fine": 1_057,
            "species_lost_to_coarseness": 491, "species_only_in_fine": 491,
            "lost_top_classes": {"Teleostei": 22_124},
        },
        "lon": rng.uniform(34.90, 35.14, n),
        "lat": rng.uniform(29.35, 29.55, n),
        "masks": {"coarse_water": coarse, "fine_water": fine},
    }


def _f6_table() -> pd.DataFrame:
    t = pd.date_range("2016-01-01", periods=90, freq="9D", tz="UTC")
    rng = np.random.default_rng(20260809)
    return pd.DataFrame({
        "sensor": np.tile(["landsat", "sentinel2", "sentinel1"], 30),
        "time_utc": t,
        "tide_m": rng.uniform(-0.48, 0.55, len(t)),
        "sample_offset_km": 11.1,
    })


def _f7_data() -> dict:
    return {"n_audited": 10, "rows": [
        {"name": "OBIS", "status": "ok", "verdict": "VERIFIED_MIXED",
         "span": (1758.0, 2026.0), "n": 57_117},
        {"name": "World Ocean Database", "status": "ok", "verdict": "VERIFIED_OPEN",
         "span": (1896.0, 2017.0), "n": 153},
        {"name": "PSMSL", "status": "ok", "verdict": "UNVERIFIED",
         "span": (1962.0, 2019.0), "n": 264},
        {"name": "Global Fishing Watch (AIS)", "status": "blocked",
         "verdict": "VERIFIED_RESTRICTED", "span": None, "n": None},
        {"name": "GLORYS / Mercator reanalysis", "status": "blocked", "verdict": "NOT_AUDITED",
         "span": None, "n": None},
    ]}


# --------------------------------------------------------------------------- registry & stamps

def test_the_registry_discovers_all_four_supporting_figures_each_with_a_claim():
    reg = figures.registry()
    for name in SUPPORTING:
        assert name in reg, f"{name} was not discovered by the registry"
        assert reg[name].claim.strip(), f"{name} registered no claim for --list"


@pytest.mark.parametrize("name", SUPPORTING)
def test_each_supporting_figure_renders_and_stamps_its_command(name):
    """End-to-end on this machine's data; skipped where the gitignored inputs are not held."""
    try:
        fig = figures.registry()[name].render()
    except figures.InputMissing:
        pytest.skip(f"{name}: gitignored input not on this machine")
    assert "python -m" in " ".join(t.get_text() for t in fig.texts), (
        f"{name} rendered without stamping its source command")
    _close(fig)


@pytest.mark.parametrize(("name", "arg"), [
    ("f4_mask_resolution", _f4_data), ("f6_tide_covariate", _f6_table),
    ("f7_inventory_timeline", _f7_data)])
def test_the_blockable_figures_render_from_injected_data(name, arg):
    """The render path of every figure runs here even where its real input is absent."""
    from importlib import import_module

    fig = import_module(f"aqaba_chl.figures.{name}").render(arg())
    text = " ".join(t.get_text() for t in fig.texts)
    assert "python -m" in text and "⚠" in text, f"{name} lost a stamp on the injected path"
    _close(fig)


# --------------------------------------------------------------------------- the ledger rules

def test_f4_strikes_through_the_566_and_marks_it_do_not_quote():
    """mvp-demo-brief §3: 566 is a mask artefact outside the bracket. It gets BOTH marks, because a
    strike-through survives a screenshot of the panel and a caption underneath it does not."""
    from aqaba_chl.figures import f4_mask_resolution

    fig = f4_mask_resolution.render(_f4_data())
    text = _text_of(fig)
    assert "566" in text, "the coarse count must be shown — hiding it is not the same as marking it"
    assert "DO NOT QUOTE" in text.upper()
    assert "1,057–1,629" in text, "the honest bracket must appear beside the artefact"
    # The strike itself: a horizontal figure-level line, drawn over the measured text extent.
    strikes = [a for a in fig.artists
               if hasattr(a, "get_ydata") and len(set(np.atleast_1d(a.get_ydata()))) == 1]
    assert strikes, "no strike-through artist was drawn over the 566"
    _close(fig)


def test_f6_says_modelled_and_never_says_measured():
    """The claim ledger's wording is 'modelled at every overpass, extrapolated 11 km'."""
    from aqaba_chl.figures import f6_tide_covariate

    fig = f6_tide_covariate.render(_f6_table())
    text = _text_of(fig).lower()
    assert "modelled" in text and "extrapolated" in text
    assert "11.1" in text, "the 11.1 km extrapolation distance must be on the image"
    assert "measured" not in text, "F6 must never present a modelled tide as measured"
    _close(fig)


def test_f6_does_not_reuse_the_instrument_palette_for_platforms():
    """TM/ETM+/TIRS colours are learned on F1 and F3. Reusing them to mean Landsat/S2/S1 here would
    teach a reader one mapping and then contradict it."""
    from aqaba_chl.figures import _style, f6_tide_covariate

    used = {c for c, _, _ in f6_tide_covariate._SENSOR_STYLE.values()}
    assert len(used) == len(f6_tide_covariate._SENSOR_STYLE), "each sensor needs its own colour"
    assert used.isdisjoint(_style.INSTRUMENT_COLOURS.values()), (
        "a sensor colour here also means an instrument on F1/F3 — one colour, two meanings")


def test_f7_gives_unverified_its_own_colour_and_never_the_open_one():
    """PSMSL's terms were never located. 'Unverified' is not 'open', and the colours must differ."""
    from aqaba_chl.figures import f7_inventory_timeline as f7

    style = f7._VERDICT_STYLE
    assert {"VERIFIED_OPEN", "VERIFIED_MIXED", "VERIFIED_RESTRICTED", "UNVERIFIED"} <= set(style)
    colours = [c for c, _, _ in style.values()]
    assert len(set(colours)) == len(colours), "two verdicts sharing a colour is two verdicts hidden"
    assert style["UNVERIFIED"][0] != style["VERIFIED_OPEN"][0]
    # NOT_AUDITED is a fifth state: "we never looked" is not "we looked and found nothing".
    assert style["NOT_AUDITED"][0] not in (style["UNVERIFIED"][0], style["VERIFIED_OPEN"][0])


def test_f7_states_the_species_bracket_so_a_record_count_cannot_be_read_as_species():
    """GBIF's in-box count is 222,136 and §3 bans that number as a biodiversity claim. F7 draws it
    as an OCCURRENCE count and states the bracket on the image so the two cannot be confused."""
    from aqaba_chl.figures import f7_inventory_timeline as f7

    fig = f7.render(_f7_data())
    text = _text_of(fig)
    assert "1,057–1,629" in text, "the species bracket must appear on the image"
    assert "records" in text.lower() and "occurrence" in text.lower()
    _close(fig)


def test_f7_draws_a_row_for_every_source_including_the_ones_with_no_in_box_record():
    """An inventory that silently dropped its blocked sources would read as five sources, and which
    nine were dropped is the interesting part."""
    from aqaba_chl.figures import f7_inventory_timeline as f7

    d = _f7_data()
    fig = f7.render(d)
    labels = [t.get_text() for t in fig.axes[0].get_yticklabels()]
    assert {r["name"] for r in d["rows"]} == set(labels)
    _close(fig)


def test_f7_survives_a_span_that_is_not_a_date_and_draws_it_as_unbounded():
    """``sources.tides`` reports ``span=("any instant", "any instant")`` unconditionally — a harmonic
    model predicts, it does not record. Parsing that as a year raised ``ValueError`` and took the
    whole ``--all`` run down with it on 2026-08-09, because the CLI only catches ``InputMissing``.

    The row must survive AND stay distinguishable: an unbounded model is not 42 years of
    observation, and it is not a source we hold nothing from either."""
    from aqaba_chl.figures import f7_inventory_timeline as f7

    assert f7._year("any instant") is None, "a non-date endpoint must not be coerced into a year"
    assert f7._year("1984") == 1984.0
    assert f7._year("1984-04-15") == pytest.approx(1984 + 105 / 366)

    d = _f7_data()
    d["rows"].append({"name": "EOT20 ocean tide model", "status": "ok",
                      "verdict": "VERIFIED_OPEN", "span": None, "timeless": True, "n": 17})
    fig = f7.render(d)
    text = _text_of(fig)
    assert "modelled, never observed" in text, "the unbounded band must say why it has no span"
    assert "17 components" in text, "a model's count is components, never records"
    # It keeps its row, and it is NOT filed under the no-record sources.
    labels = [t.get_text() for t in fig.axes[0].get_yticklabels()]
    assert "EOT20 ocean tide model" in labels
    assert "EOT20 ocean tide model" not in [
        t.get_text() for t in fig.axes[0].texts if "no in-box record" in t.get_text()]
    _close(fig)


def test_f5_is_scoped_to_the_reserve_and_carries_the_resolution_caveat():
    from aqaba_chl.figures import f5_reserve_resolution

    try:
        fig = f5_reserve_resolution.render()
    except figures.InputMissing:
        pytest.skip("pyproj not installed — F5 reprojects the gazetted polygon")
    text = _text_of(fig)
    assert "RESERVE" in text
    assert "100 m grid resolves the property" in text
    _close(fig)

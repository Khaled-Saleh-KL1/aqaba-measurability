"""The static demo is derived, self-contained, and explicit when figures are absent."""

from __future__ import annotations

import html
import inspect
import re
from datetime import date

from aqaba_chl import demo


def test_every_displayed_canonical_value_came_from_numbers():
    page = demo.render(generated_on=date.min)
    assert page.rows
    assert all(html.escape(row.value) in page.html for row in page.rows)
    assert all(row in demo.read_canonical_rows() for row in page.rows)
    # ⚠ The page must SAY it is not the forecast. It carries no skill figure and no lead table, so
    # a reader who arrives believing it is the forecast has been misled by the page's silence.
    # The wording changed on 2026-08-17 — the old flat "This is not a chlorophyll forecast" read as
    # a denial that the project has one, which stopped being true once the 7-day nowcast shipped.
    # What is asserted is the disclaimer's PRESENCE, not its exact phrasing.
    assert "measurement layer, not the forecast" in page.html


def test_canonical_values_are_not_copied_into_the_generator():
    source = inspect.getsource(demo)
    page = demo.render(generated_on=date.min)
    assert all(row.value not in source for row in page.rows)


def test_missing_figures_are_labelled_instead_of_hidden(tmp_path):
    page = demo.render(figures_dir=tmp_path, generated_on=date.min)
    assert page.figures == ()
    assert "Figure pending" in page.html


def test_a_figure_is_embedded_as_a_data_url(tmp_path):
    figure = tmp_path / "f1_cross_sensor.png"
    figure.write_bytes(b"synthetic image bytes")
    page = demo.render(figures_dir=tmp_path, generated_on=date.min)
    assert 'src="data:image/png;base64,' in page.html
    assert not re.search(r'(?:src|href)=["\']https?://', page.html)


def test_write_and_out_create_the_requested_file(tmp_path):
    output = tmp_path / "brief.html"
    assert demo.main(["--write", "--out", str(output)]) == 0
    assert output.read_text(encoding="utf-8").startswith("<!doctype html>")
    assert f"--out {output}" in output.read_text(encoding="utf-8")

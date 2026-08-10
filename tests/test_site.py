"""The site's one rule, enforced: no number is hardcoded in the display layer.

⚠⚠ **WHY THIS GUARD EXISTS.** The A-1 discrepancy happened because a scene count was hardcoded
from a checklist while `NUMBERS.md` said something else. A site is the likeliest place in this
project for a stale figure to live, because **nobody re-derives what they can already see on a
page** — so the display layer is checked mechanically rather than by review.

Two checks, because one is not enough:

```text
  STRUCTURAL  templates.py contains no numeric literal and no multi-digit run in any string —
              so a figure cannot ORIGINATE there
  SEMANTIC    every figure rendered on the built home page carries a data-source attribute and
              traces to NUMBERS.md or the panel JSON — so a figure cannot ARRIVE unattributed
```

⚠ `theme.py` (CSS) and `panel.py` (SVG geometry) are exempt and quarantined for exactly that
reason: their numbers are pixels, and keeping them out of `templates.py` is what makes the
structural check meaningful rather than impossible.
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import pytest

from aqaba_chl import config
from aqaba_chl.site import data, markdown, templates

DISPLAY = Path(templates.__file__)
SITE = config.PROJECT_ROOT / "site"


def _numbers_in(obj) -> list[float]:
    """Every numeric leaf of the panel JSON — what a derived figure must round to."""
    if isinstance(obj, bool):
        return []
    if isinstance(obj, (int, float)):
        return [float(obj)]
    if isinstance(obj, dict):
        return [n for v in obj.values() for n in _numbers_in(v)]
    if isinstance(obj, list):
        return [n for v in obj for n in _numbers_in(v)]
    return []


# --------------------------------------------------------------------------- structural

def test_the_display_layer_contains_no_numeric_literal():
    """A number cannot originate in the display layer, because there are none in it."""
    tree = ast.parse(DISPLAY.read_text(encoding="utf-8"))
    numbers = [n for n in ast.walk(tree)
               if isinstance(n, ast.Constant) and isinstance(n.value, (int, float))
               and not isinstance(n.value, bool)]
    assert not numbers, (
        f"{DISPLAY.name} contains numeric literals at lines "
        f"{[n.lineno for n in numbers]} — every figure must be passed in, read from source")


def test_no_multi_digit_run_appears_in_any_display_string():
    """⚠ An AST check alone would miss `f'<p>1435 scenes</p>'`, which is a string, not a number.

    Single digits are allowed — `utf-8` and `initial-scale=1` are HTML boilerplate, not figures.
    Any run of two or more digits is a measurement and must not be here.
    """
    tree = ast.parse(DISPLAY.read_text(encoding="utf-8"))
    offenders = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            for m in re.finditer(r"\d{2,}", node.value):
                offenders.append((node.lineno, m.group(0)))
    assert not offenders, (
        f"{DISPLAY.name} carries multi-digit runs {offenders} — a figure typed into a template")


# --------------------------------------------------------------------------- semantic

@pytest.fixture(scope="module")
def built(tmp_path_factory):
    from aqaba_chl import site

    return site.build(tmp_path_factory.mktemp("site"))


def test_the_site_builds_from_a_clean_directory(built):
    out = built["out"]
    assert (out / "index.html").exists()
    assert built["pages"] > built["artefacts"], "section indexes were not written"


def test_every_displayed_figure_carries_a_source(built):
    """⚠ A figure with no `data-source` is a figure nobody can trace. There must be none."""
    html = (built["out"] / "index.html").read_text(encoding="utf-8")
    figs = re.findall(r'<span class="fig" data-source="([^"]*)">([^<]*)</span>', html)
    assert figs, "the home page rendered no tagged figures at all"
    unsourced = [v for src, v in figs if not src.strip()]
    assert not unsourced, f"figures with an empty source: {unsourced}"


def test_every_home_page_figure_traces_to_numbers_md_or_the_panel(built):
    """The semantic half: a value on the page must exist in a source file, not just claim one."""
    html = (built["out"] / "index.html").read_text(encoding="utf-8")
    numbers_text = (config.PROJECT_ROOT / "NUMBERS.md").read_text(encoding="utf-8")
    panel_json = json.dumps(json.loads((SITE / "nowcast.json").read_text())) \
        if (SITE / "nowcast.json").exists() else ""
    scorecard_text = json.dumps(data.scorecard())

    haystack = numbers_text + panel_json + scorecard_text
    # ⚠ Values sourced from a COMMAND are derived and cannot appear verbatim — the +1-day forecast
    # is climatology times a shrunk anomaly, and rounding alone puts it out of the JSON text. Those
    # are checked NUMERICALLY against the command's own output; values sourced from NUMBERS.md must
    # still appear there literally, because a ledger figure is quoted, not computed.
    panel_numbers = _numbers_in(json.loads((SITE / "nowcast.json").read_text())) \
        if (SITE / "nowcast.json").exists() else []

    missing = []
    for src, value in re.findall(r'<span class="fig" data-source="([^"]*)">([^<]*)</span>', html):
        token = re.search(r"\d[\d,.]*", value)
        if not token:
            continue
        bare = token.group(0).rstrip(".,")
        if bare in haystack or bare.replace(",", "") in haystack:
            continue
        if "NUMBERS.md" not in src:
            shown = float(bare.replace(",", ""))
            places = len(bare.partition(".")[2])
            if any(round(n, places) == shown for n in panel_numbers):
                continue
        missing.append((bare, src))
    assert not missing, (
        f"figures on the home page that appear in no source file: {missing}. Either the value is "
        "derived and must record its derivation, or it was typed in")


def test_absent_data_names_which_kind_of_absent():
    """Matching the stream pages: 'no credential' and 'genuinely empty' are different rows."""
    out = templates.absent("The nowcast panel", "the verification log is not on this machine")
    assert "not shown:" in out and "not on this machine" in out


def test_the_built_site_has_no_runtime_network_dependency(built):
    """⚠ It must render on a laptop with no network, which is where it will be shown."""
    for page in built["out"].glob("*.html"):
        text = page.read_text(encoding="utf-8")
        assert "<script" not in text, f"{page.name} pulls script"
        assert "@import" not in text, f"{page.name} imports a stylesheet"
        assert 'link rel="stylesheet"' not in text, f"{page.name} links an external stylesheet"


# --------------------------------------------------------------------------- the converter

def test_the_markdown_subset_renders_what_the_artefacts_actually_use():
    src = ("# T\n\n> a note\n\n| a | b |\n| --- | --- |\n| 1 | 2 |\n\n"
           "- [x] done\n- [ ] todo\n\n```text\ncode\n```\n\n**b** ~~s~~ `c` [l](x.md)\n")
    out = markdown.render(src)
    for expected in ("<h1", "<blockquote>", "<table>", "<ul>", "<pre>", "<strong>", "<del>",
                     "<code>", 'href="x.html"'):
        assert expected in out, f"the converter dropped {expected}"


def test_markdown_escapes_before_it_marks_up():
    assert "&lt;script&gt;" in markdown.render("<script>alert(1)</script>")


# --------------------------------------------------------------------------- the panel must exist

def test_the_home_page_has_the_panel_or_a_labelled_absence_never_neither(built):
    """⚠⚠ THE FAILURE THIS TEST EXISTS FOR HAPPENED ON OUR OWN PAGE.

    The panel rendered completely and sat below all nine scorecard rows, under the fold, and read as
    missing. A panel that is absent must SAY it is absent — a home page with nothing where the
    live thing should be reads as a design choice rather than as a fault.
    """
    html = (built["out"] / "index.html").read_text(encoding="utf-8")
    # ⚠ Match the class USAGE, never the bare name: the stylesheet is inlined into every page,
    # so `"absent-panel" in html` is true on a healthy page because the CSS rule is there. That
    # false positive is the same one a grep for "absent" produced while diagnosing this bug.
    # ⚠ Structural, not textual. An earlier version keyed on "th percentile" and broke the day
    # the panel correctly stopped printing one — with no observation there is no anomaly, so
    # there is nothing to rank against the season and a percentile would be manufactured.
    has_panel = 'class="panel"' in html and 'class="headline"' in html
    has_absence = 'class="panel absent-panel"' in html
    assert has_panel or has_absence, (
        "the home page shows neither a nowcast panel nor a labelled absence — the panel vanished")
    assert not (has_panel and has_absence), "the page shows both a panel and its absence"


def test_an_absent_panel_names_its_kind_and_the_command_that_fixes_it():
    """Matching the stream pages: 'no data file' and 'archive empty' are different rows, and each
    prints what to run. An absence with no remedy is a dead end wearing a label."""
    out = templates.panel_absent(
        "NO DATA FILE — the verification log is not on this machine. "
        "Fix: `python -m aqaba_chl.verification --report`")
    assert "NO DATA FILE" in out and "absent-kind" in out
    assert "Fix:" in out, "an absence must print the command that resolves it"


def test_the_panel_sits_beside_the_scorecard_on_the_first_screen(built):
    """⚠ Placement is the bug that was reported. Both must live inside the hero grid; the panel
    following the whole nine-row table is what made it read as absent."""
    html = (built["out"] / "index.html").read_text(encoding="utf-8")
    start = html.find('<div class="hero"')
    assert start >= 0, "the hero band is missing — the panel is not beside the scorecard"
    hero = html[start:html.find("<h2 id=", start) if "<h2 id=" in html[start:] else len(html)]
    assert 'class="scorecard"' in hero, "the scorecard is not in the hero band"
    assert ('class="panel"' in hero or 'class="panel absent-panel"' in hero), (
        "the panel is not in the hero band")
    assert ".hero{display:grid" in html, "the hero band has no grid, so it will stack"

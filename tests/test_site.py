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
    missing = []
    for src, value in re.findall(r'<span class="fig" data-source="([^"]*)">([^<]*)</span>', html):
        token = re.search(r"\d[\d,.]*", value)
        if not token:
            continue
        bare = token.group(0).rstrip(".,")
        if bare in haystack or bare.replace(",", "") in haystack:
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

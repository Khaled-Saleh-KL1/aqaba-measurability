"""Guards for the fitness verdict — the field that stops a clean flag table reading as a pass.

⚠ **Nothing here loads a series, and nothing here needs `ioos_qc`** — except the one smoke test at
the bottom, which skips itself. The verdict is declared on the ``Stream`` and rendered from a
``StreamReport``, so every other case builds the report by hand. That is deliberate: CI installs
``[dev,geo]`` only, and a suite that skipped itself wholesale on the lean install would leave the
four rules this file exists to enforce unguarded on every pull request.

The rules, all four from ``docs/method/deliverables-checklist.md`` §0:

```text
  a verdict is never blank          a missing verdict reads as a pass
  a verdict names a purpose         "fit" is always fit FOR something
  an absence names its kind         "no token" and "genuinely zero" are different next actions
  the two verdicts may disagree     ERA5 flags CLEAN and every cell over this water is part land
```
"""

from __future__ import annotations

import datetime as dt

import pandas as pd
import pytest

from aqaba_chl.qc import Flag, report, streams

WHEN = dt.datetime(2026, 8, 10, tzinfo=dt.UTC)


def _clean_report(key: str) -> report.StreamReport:
    """A held stream whose every value passed. ⚠ No variables, so no loader and no ``ioos_qc``."""
    rep = report.StreamReport(stream=streams.STREAMS[key], held=True)
    rep.flags["synthetic"] = pd.DataFrame({"aggregate": [int(Flag.GOOD)] * 3})
    return rep


# =======================================================================================
# The field itself
# =======================================================================================

def test_every_registered_stream_has_a_fitness_verdict_with_a_purpose():
    """Fifteen streams, fifteen verdicts. ⚠ A blank one would read as a pass."""
    assert len(streams.STREAMS) == 15
    for key, s in streams.STREAMS.items():
        f = s.fitness
        assert f.grade in streams.GRADES, f"{key} carries no recognised grade"
        assert f.purpose.strip(), f"{key}: a verdict with no purpose attached is not a verdict"
        assert f.because.strip(), f"{key}: a verdict with no reason is not auditable"


def test_a_stream_with_no_fitness_answer_says_which_kind_of_unknown_it_is():
    """'No token' and 'genuinely zero' imply different next actions and must not be collapsed."""
    unknown = {k: s.fitness for k, s in streams.STREAMS.items()
               if s.fitness.grade == streams.UNKNOWN}
    assert unknown, "the blocked streams cannot all carry a graded verdict"
    for key, f in unknown.items():
        assert f.absence in streams.ABSENCE_KINDS, f"{key}: {f.absence!r} is not a known kind"
    # Both ends of the distinction are actually present, which is why the kinds are kept apart.
    # ⚠ "no credential" is deliberately NOT asserted: GFW's token landed on 2026-08-10 and it
    # moved to "no time axis", so no stream sits in that kind today. The kind stays in
    # ABSENCE_KINDS because render_summary prints a row per kind, empty ones included — an
    # absence kind is retired when the project stops distinguishing it, not when it empties.
    kinds = {f.absence for f in unknown.values()}
    assert {"no time axis", "genuinely empty"} <= kinds
    assert len(kinds) >= 2, "collapsing every absence into one kind is the failure mode"


def test_a_verdict_that_would_read_as_a_pass_cannot_be_constructed():
    """The negative control. Validation sits at the registry boundary, so it fails on import."""
    with pytest.raises(ValueError, match="not a verdict"):
        streams.Fitness(streams.FIT, "   ", "no purpose attached")
    with pytest.raises(ValueError, match="carries no reason"):
        streams.Fitness(streams.FIT, "a purpose", "")
    with pytest.raises(ValueError, match="is not one of"):
        streams.Fitness("PROBABLY FINE", "a purpose", "a reason")
    # UNKNOWN without its kind, and a graded verdict smuggling one in.
    with pytest.raises(ValueError, match="needs one of"):
        streams.Fitness(streams.UNKNOWN, "a purpose", "a reason")
    with pytest.raises(ValueError, match="needs one of"):
        streams.Fitness(streams.FIT, "a purpose", "a reason", absence="no credential")
    with pytest.raises(ValueError, match="is not one of"):
        streams.Fitness(streams.UNKNOWN, "a purpose", "a reason", absence="we forgot")


# =======================================================================================
# Rendering — the verdict has to be scannable, not buried in section 3
# =======================================================================================

def test_era5s_flag_verdict_and_fitness_verdict_visibly_disagree():
    """⚠⚠ THE EXAMPLE §0 USES. ERA5 flags CLEAN and every cell over this water is part land."""
    rep = _clean_report("era5")
    assert rep.worst is Flag.GOOD
    assert rep.stream.fitness.grade == streams.NOT_FIT

    page = report.render_page(rep, when=WHEN)
    assert "✅ CLEAN" in page, "the flag headline must still say what the values did"
    assert "**NOT FIT**" in page, "the fitness verdict must contradict it, in the reader's face"
    assert "part land" in page.lower(), "the reason has to be on the page, not only the grade"


def test_the_fitness_verdict_renders_near_the_top_and_not_only_in_section_3():
    """Section 3 explains. It does not carry the verdict — a reader must not have to get there."""
    page = report.render_page(_clean_report("era5"), when=WHEN)
    assert page.index("**Fitness**") < page.index("## 1 · QARTOD")
    assert page.index("**Fitness**") < page.index("## 3 · What this page does NOT say")
    assert "## 3 · What this page does NOT say" in page, "section 3 stays"


def test_a_stream_with_zero_flags_still_renders_a_fitness_verdict():
    """Nothing ran is not clean, and it is not unfit either. The verdict is still owed."""
    rep = report.StreamReport(stream=streams.STREAMS["era5"], held=True)
    assert rep.worst is None and not rep.flags

    page = report.render_page(rep, when=WHEN)
    assert "NOTHING RAN" in page
    assert "**Fitness**" in page and "**NOT FIT**" in page
    assert page.index("**Fitness**") < page.index("## 1 · QARTOD")


def test_a_stream_with_no_series_still_renders_a_fitness_verdict():
    """The ⬛ pages are exactly where a missing field would be read as a pass."""
    for key in ("gfw", "cora_argo"):
        rep = report.StreamReport(stream=streams.STREAMS[key], held=False, reason="synthetic")
        page = report.render_page(rep, when=WHEN)
        assert "NO SERIES" in page
        assert "**UNKNOWN**" in page, f"{key} must not render without a verdict"
        assert "kind of absence" in page, f"{key} must name WHICH kind of unknown it is"


def test_the_index_carries_the_verdict_as_its_own_column():
    reps = [_clean_report(k) for k in streams.STREAMS]
    idx = report.render_index(reps, when=WHEN)
    assert "| Stream | Role | Flags | Fitness" in idx
    assert "reliability_summary.md" in idx, "the index points at the summary"
    for s in streams.STREAMS.values():
        assert f"**{s.fitness.grade}** for {s.fitness.purpose}" in idx


# =======================================================================================
# The summary — and the one number it exists to publish
# =======================================================================================

def test_the_summary_publishes_the_flag_clean_but_unfit_count():
    """⚠ Derived from the reports, never asserted. One clean-and-fit, one clean-and-not."""
    reps = [_clean_report("thermal_landsat"), _clean_report("era5")]
    assert [r.stream.fitness.grade for r in reps] == [streams.FIT, streams.NOT_FIT]

    out = report.render_summary(reps, when=WHEN)
    assert "**1 of 2 registered streams score a CLEAN flag table and are still NOT FIT**" in out
    assert "[era5](era5.md)" in out
    assert "**1 of 2.**" in out and "**2 of 2.**" not in out


def test_the_summary_counts_every_kind_of_absence_separately():
    """No absence without its kind — the blocked streams, each with its own next action."""
    reps = [report.StreamReport(stream=s, held=False, reason="synthetic")
            for s in streams.STREAMS.values()]
    out = report.render_summary(reps, when=WHEN)

    for kind in streams.ABSENCE_KINDS:
        assert f"**{kind}**" in out, f"the summary drops the {kind!r} kind"
    assert "[cora_argo](cora_argo.md)" in out and "[gfw](gfw.md)" in out
    # Every stream appears in the all-streams table, so none can vanish from the counts.
    for key in streams.STREAMS:
        assert f"({key}.md)" in out


def test_the_summary_does_not_claim_a_disagreement_it_did_not_find():
    """A zero has to read as a zero. The manufactured-finding guard, in the other direction."""
    reps = [report.StreamReport(stream=streams.STREAMS["era5"], held=False, reason="synthetic")]
    out = report.render_summary(reps, when=WHEN)
    assert "**0 of 1 registered streams score a CLEAN flag table and are still NOT FIT**" in out
    assert "*None on this run.*" in out


# =======================================================================================
# Smoke — the command itself, which everything above deliberately does not run
# =======================================================================================

def test_a_partial_run_writes_neither_the_index_nor_the_summary(tmp_path):
    """⚠ A count over some of the streams that reads as all of them is a manufactured finding.

    Runs on every machine and needs no extra: ``gfw`` is blocked by design — no token is held
    anywhere — so no loader succeeds and no QARTOD test runs, whatever is installed.
    """
    out = tmp_path / "qc"
    assert report.main(["--stream", "gfw", "--write", "--out", str(out)]) == 0

    assert (out / "gfw.md").exists(), "the matched page is still written"
    assert not (out / "README.md").exists(), "a partial run must not rewrite the index"
    assert not (out / "reliability_summary.md").exists(), "nor the counts, which is worse"


def test_the_command_writes_the_whole_deliverable(tmp_path):
    """SMOKE. ⚠ The only test that runs ``main()``; everything above renders from hand-built reports.

    That gap is not hypothetical. ``--out`` pointing outside the repo root had never worked —
    ``Path.relative_to`` raises rather than returning an absolute path — so the run died **after
    writing the first page and before the index**, leaving a directory that looks like a report.
    Every renderer was covered and the command was not.

    ⚠ Needs the ``qc`` extra: any stream that *does* load on this machine runs real QARTOD. It is
    also the slowest test here on a full-cache machine, because it loads every held stream.
    """
    pytest.importorskip("ioos_qc")
    out = tmp_path / "qc"
    assert report.main(["--write", "--out", str(out)]) == 0

    for key in streams.STREAMS:
        page = (out / f"{key}.md").read_text()
        assert "**Fitness**" in page, f"{key} was published without a fitness verdict"
        # ⚠ Near the top means LINES, not a share of the page: a ⬛ no-series page is short, so a
        # byte-ratio test calls its own header block "buried". The verdict is the first row of the
        # identity table under the flag headline, which is line ~13 held and ~15 not held.
        assert "**Fitness**" in "\n".join(page.splitlines()[:20]), f"{key} buries the verdict"

    summary = (out / "reliability_summary.md").read_text()
    assert f"of {len(streams.STREAMS)} registered streams score a CLEAN flag table" in summary
    for key in streams.STREAMS:
        assert f"({key}.md)" in summary, f"{key} vanished from the counts"
    assert "reliability_summary.md" in (out / "README.md").read_text()

"""B-6 — the known-answer regression suite. Every documented failure, still caught.

⚠⚠ **The QC layer was broken four ways and nothing caught it**, because a broken checker and a
clean stream score identically: zero flags. This suite is the instrument pointed at the instrument.

Three things run here, and the third is the one that makes the other two mean anything:

```text
  1  every case in the catalogue gets the right verdict          <- the suite is green
  2  the catalogue is complete and its ids are stable            <- nobody quietly drops a case
  3  reintroducing each historical defect turns its case RED     <- the suite has teeth
```

⚠ **(3) is not ceremony.** A regression suite nobody has watched fail is a regression suite nobody
has tested — which is precisely the mistake that let four defects live in the QC layer. Each case
carries the *specific* wrong thing that was once in the code, not a generic break.

The catalogue itself is [`aqaba_chl/qc/known_answers.py`](../aqaba_chl/qc/known_answers.py); it is
importable so the reliability report can cite it rather than restate it.
"""

from __future__ import annotations

import importlib

import pytest

# The QARTOD known-answer cases (K01–K03, K08) run ioos_qc via aqaba_chl/qc/qartod.py; CI installs
# core+dev only, so skip this suite where ioos_qc is absent — the same way the rest of the qc tests
# skip. Local/dev runs with the qc extra installed exercise every case.
pytest.importorskip("ioos_qc")

from aqaba_chl.qc import known_answers as ka

CASES = ka.CATALOGUE
IDS = [c.id for c in CASES]


def _skip_if_missing(case) -> None:
    for mod in case.requires:
        if importlib.util.find_spec(mod) is None:
            pytest.skip(f"{case.id} needs {mod}, which is not installed")


# --------------------------------------------------------------------------- 1 · the answers

@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_the_layer_still_catches_every_documented_failure(case):
    """The catalogue, run against the real checkers. This is B-6's headline."""
    _skip_if_missing(case)
    case.check()


# --------------------------------------------------------------------------- 2 · completeness

def test_the_catalogue_holds_twenty_one_cases_with_stable_unique_ids():
    """⚠ Never renumber. The ids are cited from `docs/qc/README.md` and the deliverables checklist,
    and a renumbered catalogue silently re-points every one of those references."""
    assert len(CASES) == 21, f"the catalogue holds {len(CASES)} cases, not the documented 21"
    assert len(set(IDS)) == 21, "duplicate case ids"
    assert IDS == sorted(IDS), "ids are out of order — they are cited positionally"
    assert IDS[0] == "K01" and IDS[-1] == "K21"


def test_every_case_names_its_source_its_target_and_a_verdict():
    """A case whose provenance has been lost is the first thing to get 'simplified' away."""
    for c in CASES:
        assert c.incident.strip(), f"{c.id} does not say what the failure looked like"
        assert c.source.strip(), f"{c.id} does not say where it is written down"
        assert c.verdict.strip(), f"{c.id} does not state the correct answer"
        assert callable(c.check) and callable(c.mutate)


def test_the_four_own_code_defects_are_present_and_labelled():
    """A-4 sells '21 catches, 4 of them in this project's own QC layer'. Both halves must be true."""
    s = ka.summary()
    assert s["cases"] == 21
    assert s["own_code_defects"] == 4
    own = {c.id for c in CASES if c.id in {"K01", "K02", "K03", "K04"}}
    assert own == {"K01", "K02", "K03", "K04"}
    for c in CASES:
        if c.id in own:
            assert c.exercises.startswith("qc."), f"{c.id} must exercise the QC layer itself"


def test_the_suite_does_not_overstate_what_it_guards():
    """⚠ `invariant` cases cannot catch a regression in code they do not reach. The count is
    published so a green suite is never read as 21 guarded call sites."""
    s = ka.summary()
    assert s["guarding_repo_code"] + s["invariants_only"] == 21
    assert s["guarding_repo_code"] >= 15, (
        "fewer than 15 cases still reach repo code — the suite has drifted into documentation")


# --------------------------------------------------------------------------- 3 · the teeth

@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_reintroducing_the_defect_turns_this_case_red(case, monkeypatch):
    """Break the checker on purpose; the case must fail.

    ⚠ A case that stays green under its own historical defect is asserting something the defect
    did not violate — it is testing the wrong thing, and it would not have caught the incident it
    was written for.
    """
    _skip_if_missing(case)
    if case.exercises == "invariant":
        pytest.skip(f"{case.id} encodes an invariant with no checker to break — see the module "
                    "docstring on why these are counted separately")
    case.mutate(monkeypatch)
    with pytest.raises(AssertionError):
        case.check()

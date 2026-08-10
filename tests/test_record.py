"""Guards for the silent-failure record — the rule is the deliverable, not the incident.

These are pure: they render the catalogue to text and never call a case's ``check()``, so they run
with no optional dependency installed. The catalogue's own reproductions are exercised separately by
``tests/test_known_answers.py``, which this file does not touch.
"""

from __future__ import annotations

from aqaba_chl.qc import known_answers as ka
from aqaba_chl.qc import record

_DATE = "2026-08-10"


def test_every_case_carries_a_non_empty_rule():
    missing = [c.id for c in ka.CATALOGUE if not c.rule.strip()]
    assert not missing, f"cases with no extracted rule: {missing}"


def test_no_rule_is_merely_its_incident_or_name_restated():
    """The rule must generalise PAST the incident — a rule equal to the incident is a war story,
    and a war story is not something a reader who never heard of this project can use tomorrow."""
    for c in ka.CATALOGUE:
        assert c.rule.strip().lower() != c.incident.strip().lower(), f"{c.id}: rule == incident"
        assert c.rule.strip().lower() != c.name.strip().lower(), f"{c.id}: rule == name"


def test_the_rendered_document_contains_every_case_id():
    doc = record.render(date=_DATE)
    for c in ka.CATALOGUE:
        assert c.id in doc, f"{c.id} is missing from the rendered record"


def test_the_four_own_code_defects_render_before_the_rest():
    """A record that leads with other people's data is an advertisement; the own-code four lead."""
    doc = record.render(date=_DATE)
    own_last = max(doc.index(cid) for cid in record.OWN_CODE)
    others = [c.id for c in ka.CATALOGUE if c.id not in record.OWN_CODE]
    first_other = min(doc.index(cid) for cid in others)
    assert own_last < first_other, "an own-code defect renders after a non-own-code case"


def test_the_document_states_the_guarded_versus_invariant_split_read_from_summary():
    """The 17/4 split is read from summary(), not typed — a green suite must never read as 21
    guarded call sites."""
    s = ka.summary()
    doc = record.render(date=_DATE)
    assert f"{s['guarding_repo_code']} of {s['cases']}" in doc
    assert str(s["invariants_only"]) in doc and "invariant" in doc.lower()


def test_write_carries_the_generating_command_and_the_date_in_the_footer(tmp_path):
    doc = record.write(tmp_path / "silent-failures.md", date=_DATE).read_text()
    assert record.COMMAND in doc and _DATE in doc


def test_summary_keeps_its_four_contract_keys_unchanged():
    """`qc/report.py::render_index` reads exactly these four; renaming or dropping one breaks a file
    someone else holds this week. Adding a dataclass field (the rule) must not disturb them."""
    assert set(ka.summary()) == {"cases", "guarding_repo_code", "invariants_only", "own_code_defects"}

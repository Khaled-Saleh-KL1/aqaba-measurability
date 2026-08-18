# TASK — Turn the known-answer catalogue into the silent-failure record

> Cut from: [docs/method/deliverables-checklist.md](../../../method/deliverables-checklist.md) BUN-2
> Assignee: Mahmoud · Priority: normal · Created: 2026-08-09
> Done when: `python -m aqaba_chl.qc.record --write` generates `deliverables/record/silent-failures.md` from the catalogue — 21 catches, each with what it looked like, how it was caught, and **the general rule extracted** — and a test fails if any case is missing one.

**Never write a catch into the document by hand.** The document is generated from
`known_answers.py`. A hand-written entry is a claim whose provenance has been stripped off, and it
will outlive the case it was copied from.

**Never let a case ship without its extracted rule.** *"CMR lists granules twice"* is a war story.
*"A count is not a coverage check"* is the thing a reader can use tomorrow. The rule is the
deliverable; the incident is the evidence for it.

## Context — why this exists

The checklist calls BUN-2 **"the credibility artefact — nothing else you own does this job."** It
is 21 catches across external products and this project's own code, four times over, each with
what it looked like, how it was caught, and the general rule extracted.

Most of it already exists as code. [`aqaba_chl/qc/known_answers.py`](../../../../aqaba_chl/qc/known_answers.py)
holds `CATALOGUE` — 21 `KnownAnswer` records, each carrying `id`, `name`, `incident`, `source`,
`exercises` and `verdict`, and each with a live `check()` that replays the failure against the real
checkers. `python -m pytest tests/test_known_answers.py` runs them.

**Two things are missing.** The `KnownAnswer` record has no field for the *extracted rule* — the
transferable sentence — and nothing renders the catalogue as a document a person can open.

⚠ **This is assembly and one new field, not a rewrite.** The cases work and are covered by a
negative control that reintroduces each historical defect. Do not restructure `check()` or
`mutate()`.

```text
  known_answers.py   CATALOGUE  (+ rule field)   <- you add one field
        |
        v
  qc/record.py       render()                    <- you write this
        |
        v
  deliverables/record/silent-failures.md
```

```mermaid
flowchart LR
    C["known_answers.py<br/>CATALOGUE + rule <i>(new field)</i>"] --> R["qc/record.py :: render<br/><i>you write this</i>"]
    R --> D["deliverables/record/<br/>silent-failures.md"]
    C --> T["tests/test_record.py<br/>every case has a rule"]
```

**What to notice:** nothing flows *into* `known_answers.py` from the renderer. That one-way arrow
is what keeps the document impossible to edit by hand — there is no path from the document back to
the catalogue.

## Files — yours, and everyone else's

| Yours to edit | Do not touch (someone else holds it this week) |
| --- | --- |
| `aqaba_chl/qc/known_answers.py` | `aqaba_chl/qc/report.py`, `aqaba_chl/qc/streams.py` |
| `aqaba_chl/qc/record.py` *(new)* | `aqaba_chl/thermal/**`, `aqaba_chl/figures/**` |
| `deliverables/record/` | `aqaba_chl/sources/tides.py`, `aqaba_chl/flux.py` |
| `tests/test_record.py` *(new)* | `docs/qc/**`, `NUMBERS.md` |

⚠⚠ **`known_answers.summary()` returns four keys — `cases`, `guarding_repo_code`,
`invariants_only`, `own_code_defects` — and `qc/report.py::render_index` reads them.** Someone is
editing `report.py` in parallel. **Adding keys is safe; renaming, removing or changing the meaning
of those four breaks their file.** Adding a field to `KnownAnswer` is safe.

## Exactly what to do

1. Branch: `git checkout -b feat/silent-failure-record`.
2. Read `aqaba_chl/qc/known_answers.py` end to end — the module docstring explains the contract
   each case honours, including why `exercises` distinguishes `checker` cases from `invariant` ones.
3. Add a `rule: str` field to the `KnownAnswer` dataclass — the transferable sentence, written so it
   is useful to someone who has never heard of this project.
4. Fill it in for all 21 cases. ⚠ The rule must generalise **past the incident**. Several are
   already stated inside the module's docstrings and in `docs/record/decisions.md` — reuse that wording
   rather than inventing a second phrasing of the same rule.
5. Write `aqaba_chl/qc/record.py` with a `--write` CLI rendering
   `deliverables/record/silent-failures.md`. Group the cases so the reader can navigate: **the four
   found in this project's own QC layer first**, because a record that only indicts other people's
   data is an advertisement rather than a credibility artefact.
6. Each entry carries: the id, what it looked like, how it was caught (the `exercises` symbol), the
   verdict owed, the extracted rule, and its source document.
7. The document must state, at the top, what the suite **does not** guard: `summary()` reports that
   **17 of 21 cases reach repo code and 4 encode an invariant** whose enforcement point did not
   survive as a callable. Read the numbers from `summary()`; do not type them.
8. Add the generating command and the date in the footer.
9. Write `tests/test_record.py`: every case has a non-empty `rule`; the rendered document contains
   all 21 ids; the four own-code defects appear before the rest; and the document states the
   guarded-versus-invariant split.
10. `python -m aqaba_chl.qc.record --write`, then `make lint && make test`.

The distinction that decides whether this artefact is worth anything:

```text
CORRECT:  rule = "A count is not a coverage check — probe the pixels, never the polygon."
WRONG:    rule = "CMR listed every granule twice from 2023."   # that is the incident, again

CORRECT:  the four own-code defects lead the document
WRONG:    21 catches, all of them someone else's fault        # reads as marketing
```

## Definition of done

- [ ] `KnownAnswer` carries a `rule` field and all 21 cases have a non-empty one
- [ ] Every rule generalises past its incident — none is the incident restated
- [ ] `python -m aqaba_chl.qc.record --write` generates `deliverables/record/silent-failures.md`
- [ ] The four own-code defects appear first
- [ ] The document states the guarded-versus-invariant split, read from `summary()`, not typed
- [ ] The footer carries the generating command and the date
- [ ] `tests/test_record.py` covers the four cases in step 9
- [ ] `make lint && make test` pass, and `tests/test_known_answers.py` still passes unchanged
- [ ] `summary()`'s four existing keys are unchanged (`git diff` proves it)

## 🤖 Prompt for your AI

Paste this to your agent as-is:

```text
You are working in the Ocean_Hakathon_The_Core repo (Gulf of Aqaba ocean observation), on a new
branch feat/silent-failure-record.

GOAL: generate deliverables/record/silent-failures.md from the existing known-answer catalogue —
21 documented failures, each with what it looked like, how it was caught, and the general rule
extracted. This is BUN-2 in docs/method/deliverables-checklist.md, which calls it "the credibility
artefact".

CONTEXT: aqaba_chl/qc/known_answers.py already holds CATALOGUE - 21 KnownAnswer records with id,
name, incident, source, exercises and verdict, each with a live check() that replays the failure
against the real checkers, plus a mutate() that reintroduces the historical defect so the suite can
be watched going red. Run python -m pytest tests/test_known_answers.py to see it. Two things are
missing: there is no field for the EXTRACTED RULE (the transferable sentence), and nothing renders
the catalogue as a document. This is assembly plus one field, not a rewrite. Read
known_answers.py's module docstring first - it explains the contract each case honours - then
CONTRIBUTING.md.

DO:
1. Add a `rule: str` field to the KnownAnswer dataclass.
2. Fill it in for all 21 cases. Reuse wording already in the module docstrings and
   docs/record/decisions.md rather than inventing a second phrasing of the same rule.
3. Write aqaba_chl/qc/record.py with a --write CLI rendering
   deliverables/record/silent-failures.md, with the four own-code defects (K01-K04) FIRST.
4. Each entry: id, what it looked like, how it was caught (the `exercises` symbol), the verdict
   owed, the extracted rule, the source document.
5. At the top, state what the suite does NOT guard, reading the numbers from
   known_answers.summary() rather than typing them.
6. Footer: the generating command and the date.
7. Write tests/test_record.py.

CONSTRAINTS:
- known_answers.summary() returns four keys - cases, guarding_repo_code, invariants_only,
  own_code_defects - and aqaba_chl/qc/report.py::render_index reads them. Someone is editing
  report.py in parallel. ADDING keys or dataclass fields is safe; renaming, removing or changing
  the meaning of those four breaks their file.
- Do NOT edit aqaba_chl/qc/report.py, qc/streams.py, docs/qc/**, aqaba_chl/thermal/**,
  aqaba_chl/figures/**, aqaba_chl/sources/tides.py, aqaba_chl/flux.py or NUMBERS.md.
- Do NOT restructure any case's check() or mutate(). They work and are covered by a negative
  control; changing them silently weakens the suite.
- Every rule must generalise PAST its incident, because the incident is evidence and the rule is
  the deliverable - a reader who has never heard of this project must be able to use it tomorrow.
- Never write a catch into the document by hand. It is generated from the catalogue; a hand-written
  entry is a claim with its provenance removed.
- The four own-code defects lead the document, because a record that only indicts other people's
  data is an advertisement rather than a credibility artefact.

VERIFY: run python -m aqaba_chl.qc.record --write, then make lint && make test, and confirm
tests/test_known_answers.py still passes unchanged. Report what changed and paste the rendered
rules for K01-K04.
```

# `tests/` — what runs, and what it is actually guarding

32 test modules (`git ls-files 'tests/test_*.py' | wc -l`), no `conftest.py`, an empty
`__init__.py`, and real fixture data in [`fixtures/nmp/`](fixtures/nmp/) — five files, including a
Sea-Bird legacy `.xls`. 440 `def test_` functions are defined and **462 items collect** once
parametrisation is expanded — but the summary line below adds up to 465, because three modules
(`test_figures.py`, `test_figures_supporting.py`, `test_known_answers.py`) hit `pytest.importorskip`
at *import* time, contribute no collected items at all, and are each reported as one whole-module
skip on top of the 462. So `462 collected + 3 module skips = 447 passed + 18 skipped`; neither
number is wrong and they are counting different things.

## Running it

```bash
make install          # core + dev, ~20 s, no credentials, no geospatial stack
make test             # -> python -m pytest
```

`[tool.pytest.ini_options]` in `pyproject.toml` sets `testpaths = ["tests"]` and
`addopts = "-q"`, so a bare `python3 -m pytest` from the repo root does the same thing.

**Measured on a core + `[dev]` install, from the repo root:**

```
447 passed, 18 skipped in 23.26s
```

Nothing fails. **The 18 skips are optional-extra guards, not failures.** Each one is a
`pytest.importorskip` (three of them at module level) for a package the core install
deliberately does not carry:

| Skips | Missing package | Extra that supplies it |
|---|---|---|
| 6 | `ioos_qc` | `qc` — one of them skips [`test_known_answers.py`](test_known_answers.py) whole |
| 5 | `pyproj` | `geo` |
| 3 | `xlrd` | `insitu` — CTD parsing |
| 2 | `matplotlib` | `app` — this is where all plotting lives; it skips [`test_figures.py`](test_figures.py) and [`test_figures_supporting.py`](test_figures_supporting.py) whole |
| 1 | `marineHeatWaves` | `qc` |
| 1 | `earthaccess` | `ingest` |

To clear them, install what they want: `pip install -e ".[dev,geo,qc,app,insitu,ingest]"`.
`pytest -rs` prints every skip with its reason, which is the fastest way to see which extra you
are missing. To run one module, `python3 -m pytest tests/test_verification.py -v`.

CI ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml)) is ubuntu-latest on Python 3.11:
`pip install -e ".[dev,geo]"`, then `ruff check aqaba_chl tests`, then `pytest -v`. `geo` is
installed there on purpose — `pyproj` is one fast self-contained wheel, and a mislabelled CRS
puts the Reserve polygon 3,000 km from Aqaba, so those five guards run for real in CI rather
than skipping.

---

## The guards worth knowing about

Most of this suite is ordinary. Five parts are not, and they are the reason the folder is worth
reading.

### 1. The repository lints its own prose

[`test_claims.py`](test_claims.py) walks **every tracked `*.md` file** — it shells out to
`git ls-files -z -- '*.md'`, so a document is in scope the moment it is added — and fails the
build if any of eleven retracted claim shapes appears in visible prose.

These are not banned numbers. They are banned *assertions*, and the difference is the whole
design. The decision log, the findings ledger and the canonical-number tables all have to repeat
bad wording in order to explain why it is bad. So each rule is a pair: a `pattern` that matches
the affirmative claim shape, and an `allowed_context` that lets the line through when it carries
a word like `never`, `not`, `wrong`, `forbidden`, `flag` or `catch`. Before matching,
`_claim_lines()` drops fenced code blocks, strips inline code spans, and removes
`~~struck-through~~` text — visibly retired wording is not a claim.

Each rule also carries the **required replacement wording**, printed in the failure message. For
example, `42-year thermal record` used without qualification is rejected in favour of
"42 years available in archive, 13 processed at 100 m — 1,435 scenes now ingested"; `566 species`
is rejected in favour of the bracket "between 1,057 and 1,629 marine species over the north
stretch". The eleven rules cover, in order: the thermal-record framing; the coarse-mask species
count; an unevidenced clearing rate; an unexplained sensor step; a GBIF occurrence count dressed
up as biodiversity; an absolute-temperature agreement; a sea-level record this project does not
hold; a tide stage nobody measured; coral cover on the Jordanian side that was never surveyed;
a shipping number that is still blocked on an access token; and a reserve-scale reading of a
basin-scale product.

Two further tests keep the guard honest in both directions: one plants three bad sentences in a
scratch file and asserts all three are caught; the other plants three *prohibitions* of the same
wording and asserts none of them is. A rule that cannot tell a claim from its retraction would
make the ledger unwritable.

**If you add a document to this repository, this test polices it.** Run it on its own:

```bash
python3 -m pytest tests/test_claims.py -q
```

### 2. Three leakage guards, over the same forecast path

A forecast that has seen its own answer produces a table that is formatted correctly, reads
plausibly, and is worthless. [`test_verification.py`](test_verification.py) holds three guards
that must pass simultaneously, each checked on the log's own output rather than by reading the
code:

- `test_target_day_is_never_visible_to_its_own_forecast` — leave-today-out. If the target's value
  leaks in, the error is exactly zero and skill is exactly 1.0. The test asserts lead-0 skill
  stays below 0.95, because a perfect score is the tell, not the triumph.
- `test_climatology_never_sees_the_year_it_scores` — leave-one-year-out, verified by
  construction: every row records which year was held out, and it must always be the target's own
  year.
- `test_forecast_uses_no_observation_after_the_issue_date` — the last observation a row leans on
  must precede its target day, and the gap must equal the `days_since_last_obs` the row claims.

[`test_skill_estimand.py`](test_skill_estimand.py) adds the sharp version of the first one:
`lead0_identical_to_lead1` must hold. Lead 0 is the case where the target day's reading *would*
be in hand if the guard were leaking, so lead 0 differing from lead 1 by even one row would prove
a leak. The same module checks that the bootstrap is reproducible from its registered seed —
otherwise no confidence interval quoted in `RESULTS.md` is checkable.

### 3. Known-answer tests with teeth

[`test_known_answers.py`](test_known_answers.py) runs a catalogue of 22 documented failures — the
things that once went wrong here — against the real checkers. `summary()` reports
`{'cases': 22, 'guarding_repo_code': 19, 'invariants_only': 3, 'own_code_defects': 4}`, and a test
asserts those numbers, so a green suite can never be read as 22 guarded call sites when only 19
reach repo code.

The third layer is the one that makes the other two mean anything:
`test_reintroducing_the_defect_turns_this_case_red` monkeypatches each historical defect back into
the code and asserts the case now **fails**. A regression test nobody has watched fail is a
regression test nobody has tested — which is exactly how four defects lived in the QC layer
undetected, since a broken checker and a clean stream score identically at zero flags.

⚠ **Never renumber the case ids.** They run K01–K22, must stay sorted and unique, and are cited
from [`docs/qc/README.md`](../docs/qc/README.md) and the deliverables checklist. A test asserts
all of that.

### 4. No number may originate in the display layer

[`test_site.py`](test_site.py) checks the generated site two ways, because one is not enough:

- **Structural** — it parses `aqaba_chl/site/templates.py` with `ast` and asserts there is no
  numeric literal anywhere, and no run of two or more digits inside any string constant. Single
  digits pass, because `utf-8` and `initial-scale=1` are boilerplate rather than measurements.
  `theme.py` (CSS) and `panel.py` (SVG geometry) are quarantined and exempt for exactly that
  reason: their numbers are pixels, and keeping them out of `templates.py` is what makes the
  structural check possible at all.
- **Semantic** — it builds the site and asserts every figure on the home page carries a data
  source and traces back to `NUMBERS.md` or the nowcast panel JSON.

The guard exists because a scene count was once hardcoded from a checklist while `NUMBERS.md`
said something else. A site is the likeliest place in this project for a stale figure to live,
because nobody re-derives what they can already see on a page.

### 5. A classifier that is not allowed to see the answers

[`test_scarcity.py`](test_scarcity.py) reads the import statements of `aqaba_chl/scarcity/classify.py`
and `build.py` and asserts that neither imports `correlations.py`. The classification rule is
supposed to be blind to the correlations it is graded against; this test is what keeps it that
way when someone reaches for a helper that happens to live next door.

---

## When you add a test

Same rule as the rest of the repository: the test names the failure it prevents, not the function
it calls. Every module in this folder opens with a docstring saying what the expensive mistake
would have been. Keep that — a test whose provenance has been lost is the first thing to get
"simplified" away. See [`CONTRIBUTING.md`](../CONTRIBUTING.md) for the review standard and
[`aqaba_chl/README.md`](../aqaba_chl/README.md) for what each subpackage under test does.

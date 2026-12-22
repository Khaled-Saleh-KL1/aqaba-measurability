# Contributing to the Gulf of Aqaba chlorophyll forecast

This is the coding standard for this repo. It is written to be read and followed by **both
audiences that change this codebase**:

- **Human engineers** — anyone sending a change, from outside or in, working against one shared
  data contract.
- **Autonomous AI agents** — much of this codebase was written by agents working from these rules,
  so an agent will read this file more often than a person will.

So "you" below means *whoever is making the change*, machine or human. The rules are the same for
both. They are what keep parallel workstreams composable instead of producing several incompatible
pipelines by day two. The no-bylines rule below is not a way of hiding who wrote something:
authorship is recorded per commit, by the human who reviewed and merged it, and `git log` is the
record.

> **Read when:** before your first change here, and again before you open a pull request.
> **Last verified:** 2026-08-17, against `python3 -m pytest` — **447 passed, 18 skipped**, ~23 s.
> **Owns:** the standard — directives, invariants, layering, checks, where finished work goes.
> **Does not own:** *what* was planned ([docs/plans/aqaba-chl-forecast.md](docs/plans/aqaba-chl-forecast.md)) ·
> what was already settled ([docs/record/decisions.md](docs/record/decisions.md)) · the numbers themselves ([NUMBERS.md](NUMBERS.md)).

Read the **two Prime Directives** first — they are non-negotiable and they are what a review
(human or automated) checks first. Then the **load-bearing invariants**, which are the ones that
produce plausible-looking wrong answers rather than errors.

⚠ **The chlorophyll forecast this repo is named after is not what it ended up proving.**
[docs/plans/aqaba-chl-forecast.md](docs/plans/aqaba-chl-forecast.md) carries its own
**PREMISE CHALLENGED** banner: round-two research returned NO-GO on the chlorophyll target, and
the plan is kept unrewritten as the record of what was decided before that evidence arrived. The
data spine, masking, registry and run loop survive it; the target variable did not. **The
distinction is the predictor as much as the horizon:** the **1–7 day** forecast that works and
shipped predicts chlorophyll from its own last observation, shrunk toward the day-of-year
climatology — pooled skill **+0.270** at lead 1 falling to **+0.085** at lead 7
([NUMBERS.md](NUMBERS.md) §1). The round-two NO-GO was on a **1–4 week** chlorophyll forecast, and
the **−0.008** weekly re-score scored a *SST → chlorophyll* product — a different predictor, not
the shipped estimator at a longer lead, which has never been scored past lead 7
([RESULTS.md](RESULTS.md) §2.8, [FINDINGS.md](FINDINGS.md) §1). Read that banner before you treat
anything in the plan as current.

**Before you change anything, read what the project already knows.** The four reader-facing
documents are [FINDINGS.md](FINDINGS.md) (what was established, and what was retracted),
[NUMBERS.md](NUMBERS.md) (one canonical value per figure, each with the command that prints it),
[RESULTS.md](RESULTS.md) (the derivations, append-only) and [docs/README.md](docs/README.md) (the
map of everything else). Most "shouldn't we try…" questions are answered in one of them, or in
[docs/record/decisions.md](docs/record/decisions.md).

---

## Prime Directive 1 — Docs track code, in the same change

**If you change the code, you MUST update the documentation in the *same* change.** A behavioral
change shipped with a stale doc is a regression, not a smaller version of done. Code is the ground
truth for *what runs*; the docs are the ground truth for *why it runs that way, what it costs, and
what was already ruled out* — when they disagree, a reader is misled, and the next agent acts on a
lie it has no hallway to check.

This is a hard requirement, not a courtesy. Concretely:

| If you change… | Update, in the same change… |
| --- | --- |
| The gridded contract (`aqaba_chl/schema.py::GRIDDED_SCHEMA`) | `aqaba_chl/fixtures.py` and `tests/test_schema.py` — **and tell the team.** Four workstreams write against this shape; a contract change is a breaking change |
| Region box, sensor list, seasons or paths (`aqaba_chl/config.py`) | the module's own comments, plus every doc that quotes the number. Everything imports `config` |
| An ingest path, product id, or CMR provider | the module docstring, `gridded.py::PRODUCTS_VERIFIED_ON`, and [docs/record/decisions.md](docs/record/decisions.md) if you burned an afternoon discovering it |
| A mask, a flag set, or a buffer | the invariants below (`True` means keep; buffers in kilometres), plus the doc that owns the number it changes |
| A model, a baseline, or a scoring choice | the report it feeds (`reports/`) and [docs/record/decisions.md](docs/record/decisions.md) — a scoring choice is a decision, not an implementation detail |
| A new module | the layout map in `aqaba_chl/__init__.py`, and the tables in `aqaba_chl/README.md` |
| The install flow, layout, ownership, or the "start here" steps | root [README.md](README.md) |
| A number someone else acts on (pixel counts, availability, skill scores) | a file in `reports/`, **and post it to the channel** — a table nobody sees is not a deliverable |
| An approach you tried and abandoned | [docs/record/decisions.md](docs/record/decisions.md), one line, append-only |
| A figure anyone may quote (a value, a count, a score) | [NUMBERS.md](NUMBERS.md) — the canonical value **and the command that prints it**, or it is not quotable |

How to find the owning doc: [docs/plans/aqaba-chl-forecast.md § Segmentation](docs/plans/aqaba-chl-forecast.md#segmentation)
is the **canonical index** of owner, deliverable, estimate and dependency — do not duplicate that
table anywhere else; link to it. If your change has **no** doc that owns it, that is a gap: add a
short section or say so in the commit message rather than leaving the behavior undocumented.

**For AI agents specifically:** treat "update the docs" as part of the definition of done for the
task, in the same turn as the code edit — not a follow-up you might forget. Before you finish,
diff your code change against the doc that owns it and confirm they still agree.

## Prime Directive 2 — Write docs in the house style

Docs here are written for the same two readers as the code, and the style is not decoration — it
is what makes a doc survive being grepped into six weeks from now by someone who was not in the
conversation.

- **Hold only what the code cannot.** Never restate a signature, a field list, or a dict literal
  the code already states — anchor to it (`` `aqaba_chl/schema.py::validate` ``). Spend the words
  on cross-cutting flows, invariants, the *why*, and the sharp edges.
- **Spend words where the system is strange.** The highest-value sentence shape is *"Unlike what
  you'd expect, X — because Y."* Where we match convention, a pointer is enough.
- **Say when something is ugly on purpose,** and why it stays. `config.py::NMP_STATIONS` ships
  empty on purpose; the `!data/**/` line in `.gitignore` is load-bearing. Both are annotated in
  place, and both would otherwise be "cleaned up" by the next well-meaning contributor.
- **Operational header first** on any doc longer than a screen: `Status` / `Last verified` /
  `Owns` / `Does not own` / `Read when`. Then the invariants, *before* any walkthrough.
- **Tag the tense.** Unmarked prose = verified current behavior; `[spec]` = intended;
  `[planned]` = future; `[untested]` = written but never run. Never mix them unmarked. `A2` and
  `A3` are code-complete and have **never fetched a byte** — that distinction is the whole reason
  the tags exist.
- **Prefer claims that fail loudly.** Anchor a load-bearing claim to a symbol, a test name, or a
  command someone can run. A prose paraphrase stays grammatical for years after it stops being true.
- **Format matches shape:** tables for parallel facts, `text` fences for topology, literals for
  data shapes, prose only for judgment. Any flow or architecture section gets **both** an ASCII
  diagram and a Mermaid one, so the file means the same thing in a terminal and in a preview pane.
- **One canonical home per fact.** Second mentions are links, never restatements. The one
  deliberate exception is a **prohibition**, which is stated twice: once on the first screen, once
  at the point of temptation in the module that could break it.
- **No marketing words, and no AI-attribution bylines.** The docs speak for the project.
- **Diff-friendly:** roughly one sentence per line, wrapped near 100 columns, flat headings.

Models to copy, in this repo: [`aqaba_chl/schema.py`](aqaba_chl/schema.py)'s docstring (a contract
that explains why each convention is not arbitrary) and
[docs/plans/aqaba-chl-forecast.md](docs/plans/aqaba-chl-forecast.md) (a plan that keeps its own
superseded premise on the record instead of quietly rewriting it).

New docs go where the tree already puts them: plans in [docs/plans/](docs/plans/), scoping and
work briefs in [docs/briefs/](docs/briefs/), a registered hypothesis in
[docs/preregistrations/](docs/preregistrations/) *before* the run that tests it, the project's own
record in [docs/record/](docs/record/), a standalone finding in [docs/findings/](docs/findings/),
and anything finished in [docs/archive/](docs/archive/)`YYYY-MM-DD/` with a row added to
[docs/archive/README.md](docs/archive/README.md). `docs/qc/` is **generated** — edit the code that
writes it, never the pages.

---

## Architecture rule: artifacts are the interface, imports point downward

The package is one Python package with three layers. Calls only ever point **downward**, and
workstreams reach each other through **files on disk**, never through sideways imports.

```text
       ┌──────────────────────────────────────────────────────────────┐
 CLI   │  python -m aqaba_chl.ingest.gridded   ·   streamlit app  ·   │
       │  the E3 run loop                                             │
       └───────────────────────────┬──────────────────────────────────┘
                                   ▼
       ┌─ workstream modules ─────────────────────────────────────────┐
       │  ingest/ (A)   sources/ (B)   insitu/ (C)   nowcast+skill (D) │
       │                       registry · site/ (E)                     │
       └───────────────────────────┬──────────────────────────────────┘
                                   ▼
       ┌─ contract (imports nothing else in the project) ─────────────┐
       │  config.py · schema.py · fixtures.py                         │
       └──────────────────────────────────────────────────────────────┘

  Sideways, between workstreams — artifacts only, never imports:

    ingest/ ──▶ data/processed/goa_gridded.zarr ──▶ qc/ · nowcast · baselines
    insitu/ ──▶ data/processed/nmp_insitu.parquet ──▶ matchup · validation
    nowcast ──▶ data/processed/forecasts/ (append-only) ──▶ site/ · scoring
```

```mermaid
flowchart TD
    CLI["CLI · python -m aqaba_chl.* · dashboard · run loop"]
    subgraph WS["workstream modules"]
        ING["ingest/ (A)"]
        MSK["sources/ (B)"]
        INS["insitu/ (C)"]
        MOD["features · baselines · model (D)"]
        REG["registry · site/ (E)"]
    end
    subgraph CON["contract — imports nothing else in the project"]
        CFG["config.py"]
        SCH["schema.py"]
        FIX["fixtures.py"]
    end
    CLI --> WS
    WS --> CON
    ING -. "goa_gridded.zarr" .-> MSK
    ING -. "goa_gridded.zarr" .-> MOD
    INS -. "nmp_insitu.parquet" .-> MOD
    MOD -. "forecasts/" .-> REG
```

**What to notice:** there is no arrow *between* workstream boxes. `thermal/` never imports
`ingest/`; it opens the zarr store and trusts `schema.validate`. That is what lets five people
work at once, and it is what makes the synthetic fixture a sufficient stand-in for real data.

Three rules follow from the picture:

1. **The contract layer imports nothing from the project.** `config.py`, `schema.py` and
   `fixtures.py` are the bottom. Everything imports them; they import no workstream module.
   Changing them is a breaking change for four people — see Directive 1.
2. **Workstreams communicate through artifacts, not imports.** Write your output to the path named
   in `config.py` (`GRIDDED_STORE`, `INSITU_TABLE`, `FORECAST_REGISTRY`) and read other
   workstreams' output from there. Never hardcode a relative path; never import a sibling
   workstream's module to reuse a helper — if a helper is genuinely shared, it moves down to the
   contract layer.
3. **Heavy dependencies are imported inside the function that needs them**, never at module top
   level, and a missing one raises an *actionable* error. `make install` installs `[dev]` and CI
   installs `[dev,geo]`; a top-level `import earthaccess` in `ingest/` would break `make test` for
   everyone who is not running an ingest. The pattern to copy is
   [`gridded.py::_login_earthaccess`](aqaba_chl/ingest/gridded.py) — it names the exact
   `pip install -e ".[ingest]"` to run, and `CredentialsMissing` exits `2` instead of dumping a
   library traceback.

Anything that produces an artifact is runnable as `python -m aqaba_chl.<module>` with a
`main(argv) -> int`, so a result can be reproduced from the command line without a notebook.

## Load-bearing invariants (never break these)

These are ordered by how expensive they are to break. Every one of them fails *silently* — you get
a plausible number, not an exception.

- **Never gap-fill, interpolate or smooth during ingest.** Task `B2` is measuring exactly how many
  observation days exist; any filling upstream corrupts that measurement and the corruption is not
  detectable downstream. Missing days are all-NaN slices with `n_valid == 0`, never absent rows —
  a baseline computing "yesterday's value" over compacted rows treats a day five weeks back as
  adjacent (`gridded.py::to_daily_axis`).
- **Never ship a point prediction as a forecast.** A prediction without quantified uncertainty is
  not a forecast. Intervals or nothing — **never a single forecast line**: every forecast is a fan
  or an interval, because a solid line is what a viewer remembers as certainty.
- **Never report a score without its baseline on the same line.** `CRPS 0.164` means nothing;
  `0.164 vs 0.191 for damped persistence` is a result.
- **Missing data is NaN, never a sentinel.** A `-999` reads as a valid very-low chlorophyll value
  in a basin where 0.1 mg m⁻³ is genuinely normal. `schema.validate` rejects anything below
  `SENTINEL_FLOOR`.
- **Latitude descends, longitude ascends, and the time axis is complete and daily.** Matches NASA
  L3m so real ingest needs no flip; a mismatch shows up as an upside-down map, which looks
  plausible. Run `schema.validate(ds)` at the end of any path that writes gridded data — every
  ingest route ends in `gridded.py::finalize`, which validates before returning.
- **`True` means keep**, in every mask, consistently. Mixed conventions combined with a logical AND
  produce plausible-looking wrong answers.
- **Buffers are specified in kilometres, never pixels.** Sensors here span 0.3 km to 4 km
  (`config.SENSOR_PIXEL_KM`), so a 3-pixel buffer is 0.9 km on OLCI and 12 km on MODIS — wider
  than the basin itself.
- **Never validate satellite against satellite and call it validation.** The NMP in-situ record is
  the project's only independent ground truth; a model trained on satellite chlorophyll and scored
  against satellite chlorophyll has reproduced another algorithm's output, not reality.
- **A contract check raises; it never returns a boolean.** `schema.validate` collects *every*
  violation and raises with the full list, because a `bool` return invites
  `if not valid: log.warning(...)` and the contract stops being a contract.

## Data, credentials and the `.gitignore`

- **Never commit data.** `data/**` is gitignored; only the `.gitkeep` structure is tracked. Same
  for `models/`, `logs/` and `reports/figs/` — each of those four keeps a tracked `README.md` that
  explains why the folder is empty, so a visitor who clicks in meets prose rather than a bare
  `.gitkeep`. Two narrow exceptions are annotated in `.gitignore` in place: `data/processed/` holds
  21 tracked analysis *outputs*, 9,098,693 bytes (8.7 MiB) as counted by
  [data/README.md](data/README.md), and `!data/processed/thermal_*.csv` re-includes seven derived series
  the QC report cannot rebuild cheaply. Everything under `data/` that is somebody else's bytes
  stays ignored.
- **Never commit credentials.** NASA Earthdata and Copernicus Marine both write to `$HOME` —
  `earthaccess.login(persist=True)` and `copernicusmarine login`. `.netrc`, `.env`, `*.pem` and
  `secrets.*` are gitignored; do not add a path around them.
- **Two `.gitignore` patterns are load-bearing and look redundant.** `!data/**/` sits between
  `data/**` and `!data/**/.gitkeep` because git will not descend into a directory its parent
  pattern excluded — a negation without the directory line silently does nothing. And the leading
  slash in `/site/` is load-bearing: written as `site/` it matched every directory named `site` at
  any depth, including `aqaba_chl/site/`, the generator's own source, so a commit shipped tests for
  code that was not in the repo and said nothing. Both are commented in place; do not "simplify"
  either.
- **The generated site is not tracked, its inputs are.** `python -m aqaba_chl.site --build`
  rebuilds every file under `site/` from committed sources, so the output is derived; the artefacts
  it renders — `deliverables/` and `docs/qc/` — are tracked, which is what makes it reproducible
  without carrying dozens of generated HTML files through every diff.

## Size limits

- Aim for **no module over ~400 lines** and **no function over ~80**. ⚠ **The codebase stopped
  meeting the first half of that under the nine-day horizon, and the honest statement is that it is
  an aim, not an invariant.** Sixteen modules exceed ~400 lines today; the largest are
  `qc/streams.py` at 1,117, `qc/report.py` at 951, `qc/known_answers.py` at 904, `registry.py` at
  840 and `ingest/gridded.py` at 704. Print the current list yourself rather than trusting this
  paragraph: `find aqaba_chl -name '*.py' | xargs wc -l | sort -rn`. Do not add to the list without
  saying why in the commit. When a module outgrows
  it, split along the seam the workstream already has — `ingest/` is a package with one module per
  task (`gridded.py` = `A2`, `l2.py` = `A3`), and `insitu/`, `basins/` and `gulf/` are laid out to
  grow the same way (see each package's `__init__.py` docstring for what belongs in it).
- Extract phases into named helpers, and keep the ones that are easy to get silently wrong **pure**
  — `granule_date`, `bbox_subset`, `to_daily_axis` and `availability_summary` all take data in and
  return data out, which is why they can be tested without a NASA account.

## Local checks (CI runs the same two)

```bash
make install     # core + dev deps only, ~20 s, no credentials needed
make lint        # ruff check aqaba_chl tests
make test        # pytest — 447 passed, 18 skipped, ~23 s (2026-08-17)
make fixture     # sanity-check the synthetic dataset
```

The 18 skips are not failures: they are the tests that need an optional extra — `[geo]`, `[qc]`,
`[ingest]`, or a plotting backend — and they skip cleanly on a core+dev install. If a test *errors*
on an optional import instead of skipping, that is a bug in the test; the fix is
`pytest.importorskip("...")` at the top of the module.

[.github/workflows/ci.yml](.github/workflows/ci.yml) runs exactly `ruff check` + `pytest`, and only
when someone starts it (Actions tab, Run workflow). It installs `[dev,geo]` — the ingest/model/app extras are heavy and
none of them are needed to prove the data contract holds, but `pyproj` is one fast wheel and
without it the Reserve CRS tests skip, which is the same as not having them when a mislabelled CRS
puts the polygon 3,000 km from Aqaba. Two consequences:

- **Tests must run with no network and no credentials.** The model to copy is
  [tests/test_ingest_gridded.py](tests/test_ingest_gridded.py): the pure helpers carry the logic
  that is easy to get silently wrong (latitude orientation, the daily axis, `n_valid`), so they are
  tested directly rather than through an integration run nobody can execute.
- **A top-level import of an extra breaks CI**, and it breaks it for everyone — see architecture
  rule 3.

Ruff config lives in `pyproject.toml` (line length 100, target `py311`). Where an idiom is
deliberate, silence it inline with a reason, the way `gridded.py` does for
`# noqa: BLE001 — one bad granule must not kill a 20-year pull`. Do not scatter bare `# noqa`.

New code ships tests in the same change. A module with no test is a module whose docstring is the
only claim that it works.

## Naming — names must tell the truth

- **Sensor keys are the keys in `config.SENSOR_PIXEL_KM`** — `modis_aqua`, `viirs_snpp`,
  `olci_s3a`, `olci_s3b`, `pace_oci` — used identically in module code, filenames, report tables
  and dashboard labels. Not `MODIS-Aqua`, not `S3A`. A rename here means a silent join failure
  three workstreams away.
- **Chlorophyll is `chlor_a` in `mg m-3`.** Numerically identical to µg/L; one variable name, one
  unit string, everywhere.
- **The target is the log₁₀ chlorophyll *anomaly*, not the absolute level.** If a variable, column
  or plot axis says "chl" when it holds an anomaly, rename it — that confusion is exactly how a
  model gets credit for having learned the calendar.
- If a name stops telling the truth after your change, rename it *and* update the doc that
  references it (Directive 1).

## Commits and PRs

- Conventional-commit prefixes, matching the existing history: `feat(scope):`, `fix(scope):`,
  `docs:`, `chore:` — scopes are the workstream surface (`ingest`, `masks`, `insitu`, `model`,
  `app`).
- **Two-phase by ritual:** commit the code change first, then the documentation it forces, as a
  second commit. Directive 1 asks for the same *change*, not the same commit — `479b88d
  feat(ingest)` followed by `7a40a1a docs:` is the shape.
- Branch off `main`. Don't commit or push unless asked — on this repo an agent proposes the commit
  and a human presses the button.
- A commit message says what changed and why it had to; it does not carry AI-attribution trailers.
  That is not anonymity: the commit is authored by the person who reviewed and merged it, and they
  are answerable for it. A trailer naming a model would move the responsibility to something that
  cannot hold it.

## Where things go when you finish

| Kind | Goes to |
| --- | --- |
| A finished piece of work | [docs/archive/](docs/archive/)`YYYY-MM-DD/` **plus a row in its index** — an unindexed folder is a defect |
| A machine-written artefact (a table, a scorecard, a figure set) | [deliverables/](deliverables/)`<topic>/`, written by a `python -m aqaba_chl.deliverables.<topic>` command and regenerable from it |
| A hand-written finding or a source-access note | [reports/](reports/) — e.g. [reports/aqaba_analysis.md](reports/aqaba_analysis.md), [reports/c1_nmp_access.md](reports/c1_nmp_access.md) |
| A number anyone may quote | [NUMBERS.md](NUMBERS.md), with the command beside it — and the derivation appended to [RESULTS.md](RESULTS.md) |
| An approach you abandoned | [docs/record/decisions.md](docs/record/decisions.md) — one line, append-only, so nobody re-proposes it |
| A decision a future maintainer would reasonably undo | [docs/record/decisions.md](docs/record/decisions.md), long form: chosen because / did not choose / cost accepted / reopen if |
| A new plan | [docs/plans/](docs/plans/), with a `## Segmentation` section so it can be cut into pieces |
| A hypothesis you are about to test | [docs/preregistrations/](docs/preregistrations/), **before** the run — a prediction registered after the result is not a prediction |

**Read [docs/record/decisions.md](docs/record/decisions.md) before proposing an alternative.** It exists because
agents reset between sessions: an approach that was tried and abandoned will be re-proposed,
sincerely and competently, until it is written down. It is append-only — a reversal is a new dated
entry that references the old one, never an edit.

## Out of scope

Recorded as non-goals in [docs/record/decisions.md](docs/record/decisions.md), not open questions: individual-based
models of phytoplankton cells, data assimilation into a coupled biogeochemical model, HAB/toxic-bloom
prediction, blue-carbon MRV and policy tooling, and forecaster training. The coral-bleaching / DHW
product is held as the **named fallback** if gate `G1` or `G2` fails — deliberately not built in
parallel, so a failed gate produces a pivot rather than two half-products.

Production hardening (real orchestration, auth, monitoring, migrations) is not part of this effort
either. Propose it separately rather than folding it into a task.

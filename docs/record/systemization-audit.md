# Systemization — what is real code, what is not, and how to close the gap

> ⚠⚠ **DATED SELF-AUDIT — read it as of 2026-08-07, not as a description of the repository today.**
> Its architecture argument holds: the package still has the shape §1, §4 and §5 describe, and §2's
> admission about the permutation test is still the most honest paragraph here, which is why the
> file is kept. **Its counts do not hold.** The table below says "2,275 lines, 313 passing"; the
> suite today is **447 passed, 18 skipped** (`python3 -m pytest`, 2026-08-17), and the module count
> has grown with it. Treat every figure in this file as a 2026-08-07 measurement.
> **Its Stage 2–4 conversion path is a plan, not a description** — `python -m aqaba_chl.pipeline run
> <target>` at §5 names a DAG runner that was never built, and there is no `aqaba_chl/pipeline.py`.
> **Stage 1 is still open:** there is no `aqaba_chl/permutation.py`, so the number §2 is about
> remains one this repository documents that it cannot re-run.
> This file lived at the repository root until 2026-08-17. It moved here because it is a dated
> internal audit of a moment in the build, not a statement of what the repository is — for that,
> see [README.md](../../README.md) and [FINDINGS.md](../../FINDINGS.md).

> **Status:** written 2026-08-07, after a reproducibility audit of the repository as it stands.
> **Owns:** the honest inventory of what exists as software versus what exists only as a result,
> and the concrete path from one to the other.
> **Does not own:** the science ([RESULTS.md](../../RESULTS.md)), the numbers ([NUMBERS.md](../../NUMBERS.md)),
> the reasoning ([docs/record/decisions.md](decisions.md)).

## The short answer

**No — the analysis is not ad-hoc bash. It is a committed, tested Python package, and bash was
used to *invoke* it.** But the instinct behind the question is sound, and the audit found three
real gaps. Two of them are cosmetic. **One is a genuine violation of this project's own rules.**

| | |
|---|---|
| Module code | **6,565 lines**, 36 files, 19 with command-line entry points |
| Tests | **2,275 lines, 313 passing**, covering leakage, estimators, masks and thresholds |
| Every gate, ingest and scoring step | a committed module with a CLI |
| ⚠ **Numbers with no committed producer** | **~9, including one load-bearing** |
| ⚠ Orchestration layer | **none** |
| ⚠ Packaging for another operator | **none** |

---

## 1 · What is genuinely real

This is not a notebook and not a pile of one-liners. The package has a deliberate shape.

```text
  aqaba_chl/
  ├── schema.py            the data contract every ingest path must satisfy
  ├── config.py            region boxes, station coordinates, paths — one source of truth
  ├── ingest/              gridded.py · era5.py · l2.py        satellite + reanalysis pulls
  ├── insitu/              nmp.py · mld.py · consolidate.py    CTD, bottles, Component B
  ├── verification.py      THE SCORING SUBSTRATE — every skill number is grouped out of this
  ├── nowcast.py           the product surface
  ├── olci.py              second-sensor bias correction
  ├── light/               gate_a1 · gate_a2 · gate_a3 · kd_trend       Variable A
  ├── thermal/             gate_b1 · gate_b2 · gate_b34 · gate_b4b · pixel_noise
  ├── turbidity/           gate_a · gate_b · gate_b_report
  └── scarcity/            the 23-basin cross-region programme
```

```mermaid
flowchart TB
    CFG["config.py + schema.py<br/>one contract, one source of truth"]
    ING["ingest/<br/>MODIS · OLCI · ERA5 · Landsat"]
    INS["insitu/<br/>CTD · bottles · Secchi · pier"]
    VER["verification.py<br/>THE SCORING SUBSTRATE"]
    GATE["light/ · thermal/ · turbidity/<br/>one module per registered gate"]
    OUT["RESULTS.md · NUMBERS.md<br/>every figure + its command"]

    CFG --> ING --> VER
    CFG --> INS --> VER
    VER --> GATE --> OUT
    CFG -.-> GATE

    classDef good fill:#d4edda,stroke:#155724,color:#000
    class CFG,VER good
```

**What the diagram is meant to show:** there is exactly one arrow into scoring. No gate computes
its own skill score — they all go through `verification.py`, which is why a leakage bug is fixed
in one place. That is the single best structural decision in the repository and it should survive
any rewrite.

### Three things the architecture already gets right

1. **A data contract that is enforced, not documented.** `schema.py::validate` raises with the
   full list of violations and never returns a boolean, so a contract violation cannot be
   downgraded to a warning.
2. **Scoring is centralised and leakage is tested, not trusted.** Three separate guards —
   leave-one-year-out, leave-today-out, only-the-past — each with a named test. Removing one
   fails the suite rather than quietly inflating a number.
3. **The expensive knowledge is in the code, not in someone's head.** Twelve silent data failures
   are documented at the point of temptation: the 150× COG read bug, the SCL alignment drift, the
   30 m-vs-100 m resampling trap, the fluorometer break, the Requester-Pays blocker.

---

## 2 · ⚠ The real gap — numbers that no command can regenerate

This project's **first standing rule** is *a number is real only if a command prints it*. The
audit found that rule is violated by roughly nine published figures. They were computed by inline
`python -c` invocations during analysis and never committed.

| Number | Where it appears | Producer |
|---|---|---|
| **Permutation test, p = 0.0005** | persistence cap justification | ⚠ **scratchpad file, lost** |
| Nested cap selection, +0.084 vs +0.123 | `nowcast.PERSISTENCE_MAX_AGE_D` docstring | inline |
| Within-Reserve spatial sd 1.283 K, range 2.837 K | thermal mapping verdict | inline |
| Bootstrap CI on thermal RMSE [0.777, 1.882] | Gate B4 | inline |
| Secchi ↔ chlorophyll correlation −0.125 | Gate A1 | inline |
| Pier seasonal bias, −0.09 → +3.46 K | Task 3 | inline |
| Fluorescence era-split, +0.20 / −0.19 | the artefact catch | inline |
| Kd matchup diagnosis, 12 vs 54 | Gate A3 | inline |
| OLCI per-year bootstrap CI [−0.077, +0.176] | §2.4 | inline |

**The permutation test is the serious one.** It is what justified changing
`PERSISTENCE_MAX_AGE_D` from 1 to 3 — a change that altered the product's headline skill — and it
**cannot currently be re-run**. Everything else is recoverable in minutes; that one needs
rewriting from the description in the docstring.

⚠ **This is not a small irony.** The rule exists because a previous headline (−11.4%) lived in
four markdown files and no code. The same failure recurred, in a smaller way, while enforcing it.

### The other two gaps, which are ordinary

**No orchestration.** There are 19 CLIs and no way to run them in the right order. Reproducing the
project from a clean checkout means knowing that `backfill_modis.sh` precedes `merge_backfill.py`
precedes `verification --report`, and that Gate B3 needs Gate B1's geometry. That ordering exists
only in `RESULTS.md` prose and in this conversation.

**No packaging for another operator.** It runs on this machine with these credentials. There is no
service, no scheduler, no state store, no API. That is appropriate for what it has been — a
research instrument — and insufficient for what it is being asked to become.

---

## 3 · The conversion path

Four stages, ordered by value per unit of work. **Stage 1 is not optional** — it repairs a rule
violation. The rest is engineering.

### Stage 1 — close the reproducibility gap (about a day)

Every number in `NUMBERS.md` must have a committed producer.

1. **Rewrite the permutation test** as `aqaba_chl/permutation.py` with a CLI, from the method
   recorded in `nowcast.PERSISTENCE_MAX_AGE_D`'s docstring: shuffle anomaly values within each
   year, rebuild the full cap search inside every one of 2,000 shuffles, report the null
   distribution. Verify it reproduces p ≈ 0.0005 — **and if it does not, that is a finding, not a
   bug to hide.**
2. **Move the other eight inline computations** into the modules that own their subject —
   `pixel_noise.py` gains the within-Reserve structure measurement, `gate_a1.py` gains the
   chlorophyll cross-check, and so on.
3. **Add a test that enforces the rule mechanically**: parse `NUMBERS.md`, extract every
   `python -m …` command, assert each resolves to an importable module with a `main`. A weaker
   version already exists in this audit; make it a test so it cannot rot.

> **Done looks like:** `pytest tests/test_numbers_are_reproducible.py` passes, and no figure in
> `NUMBERS.md` lacks a command.

### Stage 2 — orchestration (two to three days)

Replace "know the order" with "declare the order."

- One entry point — `python -m aqaba_chl.pipeline run <target>` — over a **declared DAG** of
  stages, each with inputs, outputs and a validation gate.
- **Content-addressed caching**: a stage that has run against unchanged inputs is skipped. The
  MODIS backfill is 90 minutes and should never run twice.
- **Checkpoint after every stage**, which is already the lesson of findings-log §4 trap 9 — an
  hour was lost twice to writing nothing until the end.
- Prefer a small hand-rolled DAG over Airflow or Prefect here. The graph is ~15 nodes and the
  operational burden of a scheduler exceeds its value at this size.

⚠ **Do not let the DAG own the validation gates.** They belong to the modules, where the domain
knowledge is. The DAG decides *what runs when*; the module decides *whether the result is
admissible*.

### Stage 3 — make it a product surface (one to two weeks)

Only this stage turns an instrument into a system.

| Component | What it does | Why it is not optional at this stage |
|---|---|---|
| **Forecast store** | append-only verification log, already specified in `verification.py` | it is what lets skill be recomputed as truth arrives |
| **Scheduled run** | daily ingest → nowcast → append | without it, the product is a snapshot |
| **API / export** | today's value, provenance, interval | `basis` must travel with every number |
| **Diagnostic-as-a-service** | run Layer 1 on an arbitrary bounding box | this is the part that generalises, and it already works |

⚠ **The `basis` field is not a nicety.** Rule 7 says a prediction resting on climatology must say
so. Any API that drops it converts an honest product into a dishonest one.

### Stage 4 — what would need real engineering

Deliberately last, and worth naming so it is not assumed:

- **Credential management.** Four providers, currently in `~/.netrc` and `~/.cdsapirc`.
- **Cost and rate limits.** CDS queues, Requester-Pays buckets, CMR throttling.
- **Backfill vs live paths.** They have different failure modes and currently share code.
- **Monitoring the silent failures.** Twelve are documented; the meta-lesson is that the dangerous
  ones produce no error. A production system needs assertions on the things that would look normal
  if they broke — counters that advance too slowly, arrays that are all one value, years that are
  suspiciously empty.

---

## 4 · What to keep, whatever gets rebuilt

If any of this is rewritten, these are the parts whose absence would cost the most:

1. **`verification.py` as the single scoring path**, with its three leakage guards.
2. **The registration discipline** — a pre-registration committed *alone*, before the analysis
   exists, so the commit timestamp is the proof. Used seven times here; it caught a false positive
   at p = 0.003 and reversed two verdicts.
3. **`schema.py` raising rather than returning a boolean.**
4. **The twelve documented silent failures**, each recorded at the point of temptation.
5. **`decisions.md`** — the record of what was tried and abandoned. It is the only artefact that
   stops the same dead end being re-proposed in three months, and it is unrecoverable from code.

---

## 5 · Honest summary

**It is real software with a research repository's discipline and a research repository's gaps.**
The scoring, ingest, gate and test layers are genuine, tested and committed. The orchestration and
delivery layers do not exist. And a handful of numbers — one of them load-bearing — currently sit
outside the rule the project holds everything else to.

**Stage 1 should happen regardless of whether anything else does**, because it is not a feature.
It is the difference between results that can be defended and results that are remembered.

---

## (worth revisiting) — notes from the ingest-build session

Added 2026-08-06 by the session that wrote `aqaba_chl/ingest/`. These are things a
systemization pass is likely to get wrong, written by the party that made the mistakes.

### The gap is coverage, not bash

Nothing load-bearing ever lived only in a shell command. The decade pull ran through
`python -m aqaba_chl.ingest.gridded` — argparse, batching, retries, checkpointing, tests.
The genuinely ad-hoc work was three throwaway things, and none of it is missing:

| Ad-hoc thing | Where its result was persisted |
| --- | --- |
| CMR product discovery | `CHL_PRODUCTS` / `L2_PRODUCTS` + `PRODUCTS_VERIFIED_ON` in the ingest modules |
| Store inspections (`open_zarr`, print stats) | nowhere — throwaway by design |
| Chart palette validation | not part of the system |

### ⚠ Three packages are STUBS, not implementations

Their directories exist and their `__init__.py` names the owning task, so a reader
scanning module names will assume the capability exists. It does not.

| Path | Lines | Task | What is actually absent |
| --- | --- | --- | --- |
| `aqaba_chl/masks/` | 16 | `B1` | land-adjacency buffer, depth mask, `l2_flags` decoding |
| `aqaba_chl/app/` | 11 | `E2` | the dashboard |
| — | — | `E3` | **the scheduled run loop** |

**`E1` was the one that mattered, and it landed on 2026-08-10** — `aqaba_chl/registry.py`, 38
tests. Until a forecast is archived at issue time with the data situation that produced it, the
system can forecast but cannot tell you whether it forecasts *well*: skill is only measurable
after the fact, and an overwritten forecast is gone. Both rules it had to enforce are enforced,
and neither is left to discipline:

- **Append-only is a property of the storage layout, not a convention.** One immutable parquet
  file per (issue date, run), published with `os.link` — which *fails* on an existing
  destination where `os.replace` would silently clobber it. A re-run is `run_seq=002` beside an
  untouched `001`; the module exposes no update or delete, and a test asserts that by scanning its
  own public names. **There is deliberately no `actual_value` column**: a column that cannot be
  filled at write time is one somebody fills in later, which is an update. Scoring is a derived
  join that writes nothing.
- **CRPS is a marked import site** (`registry._resolve_crps` → `aqaba_chl.model`, task `D3`).
  Until `D3` lands the column is NaN and `crps_source` records the reason on every row — never a
  zero, which reads as a perfect score. `score()` emits a `verification`-shaped table so
  `score_by_lead` and `calibration` are reused rather than reimplemented.

⚠ **A schema change to that store is permanent** — old files cannot be migrated, because
migrating them means rewriting rows. Rows carry `schema_version`, the reader tolerates a union of
column sets, and `record()` warns by name when it sees a column it does not know.

### Do not re-derive the ingest traps — they are already written down

`docs/record/findings-log.md` §4 catalogues ten failure modes that each cost real hours. Point at it;
do not rediscover it. The dangerous ones produced **no error at all**:

- `earthaccess.open()` **short-returns** under load; `zip()` then truncates silently — lost
  ~⅓ of a decade with zero warnings, zero retries, zero errors.
- CMR **lists every granule twice from 2023 onward** — would have double-weighted three years
  of any climatology, and still passed schema validation.
- A logger at INFO under a root handler at WARNING — a multi-hour run went completely silent.

**The meta-rule for any systemization work: instrument the thing that would look normal if it
broke.** Every silent failure above was caught only by a counter advancing more slowly than
arithmetic said it should.

### Two structural habits worth keeping

- **Checkpoint before anything long-running.** Nothing was written until the whole pull
  finished, and that cost an hour twice. `gridded.py` now writes chlorophyll before SST is
  attempted.
- **Declare verified facts in the registry rather than probing for them.** `MODISA_L3m_SST`
  carries `streamable=False` because probing for it cost a batch *and* once hung a run
  indefinitely (120 sockets, 0% CPU, no timeout).

### One stale claim to fix while you are in here

`docs/record/findings-log.md` §2.5 still describes the latitude gradient as surviving. It did not —
expanding from 12 to 23 basins collapsed it (Spearman +0.580 → +0.394, p = 0.063; high-latitude
alone +0.220, p = 0.47), and Labrador and the Gulf of Alaska sit at the same latitude with
opposite signs. That is the last known-stale claim in the repo.

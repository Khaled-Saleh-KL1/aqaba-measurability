# TASK — Recover the thermal archive, then ship the cross-sensor harmonisation note

> Cut from: [docs/method/deliverables-checklist.md](../../../method/deliverables-checklist.md) B-2 and A-3
> Assignee: Khaled · Priority: normal · Created: 2026-08-09
> Done when: `python -m aqaba_chl.thermal.archive --append --workers 4` reports **0 read failures or an explained count**, and `deliverables/harmonisation/` holds `offsets.csv`, `harmonisation_note.md` and one generated figure.

**Never fold a read failure into the rejected-on-criteria count.** *Usable*, *rejected on criteria*
and *never read* are three outcomes. A scene nobody could read is not a scene that failed the
criteria, and reporting them together produced a believable false finding twice on this project.

**Never publish an offset without saying which overlap period produced it.** An overlap is an
**operating period, not shared calendar years** — at year granularity a trend sat inside one era
and flipped a verdict.

## Context — why this exists

`NUMBERS.md` records the archive census as **"1,909 / ETM+ 583 / TIRS 532 are slightly low — 67
read failures in that run are unrecovered."** Those 67 scenes were never read, not rejected, and
the counts downstream of them are low by an unknown amount. The recovery is cheap: read failures
are throttling, and this project has already measured that **6 workers lost 102 scenes and 4
workers lost 27**.

The second half is the deliverable the archive unblocks. **A-3 is the only item on the whole
checklist with an audience outside Jordan** — every Landsat thermal user on earth has the same
2013 boundary in their record. The headline it has to land: *anyone computing a thermal statistic
from Landsat across the 2013 boundary without cross-sensor correction publishes a number wrong by
roughly a factor of two, and it looks entirely reasonable.*

```text
  archive --append --workers 4      recover the 67
        |
        v
  qc.cross_sensor                   per-instrument offsets + CIs
        |
        v
  deliverables/harmonisation/       offsets.csv · note · figure
```

```mermaid
flowchart LR
    A["thermal.archive<br/>--append --workers 4"] --> B["qc.cross_sensor<br/>offsets + CIs"]
    B --> C["thermal/harmonisation.py<br/><i>you write this</i>"]
    C --> D["deliverables/harmonisation/"]
    B -.-> E["figures/f8_harmonisation.py<br/><i>you write this</i>"]
    E --> D
```

**What to notice:** the chain is linear and it starts at the archive — the offsets are recomputed
*after* recovery, so the numbers in your note may differ from the ones quoted below. **The command's
output wins.**

## Files — yours, and everyone else's

| Yours to edit | Do not touch (someone else holds it this week) |
| --- | --- |
| `aqaba_chl/thermal/archive.py` | `aqaba_chl/qc/report.py`, `aqaba_chl/qc/streams.py` |
| `aqaba_chl/thermal/harmonisation.py` *(new)* | `aqaba_chl/qc/known_answers.py`, `aqaba_chl/qc/record.py` |
| `aqaba_chl/figures/f8_harmonisation.py` *(new)* | `aqaba_chl/sources/tides.py`, `aqaba_chl/flux.py` |
| `deliverables/harmonisation/`, `tests/test_harmonisation.py` | any `deliverables/` folder that is not `harmonisation/` |

⚠ **`NUMBERS.md` and `docs/method/figure-spec.md` are shared.** Edit **only** the rows your commands
changed — the archive census rows in §5 and a new F8 row. Never reflow or reformat a section you
did not change; that is what turns a clean merge into a conflict.

⚠ **`aqaba_chl/figures/__init__.py` and `_style.py` are read-only for everyone.** The registry
discovers any `f<n>_*.py` module exposing a module-level `FIGURE`; registering means *existing*.
`FIGURE.name` must equal the module name or `registry()` raises.

## Exactly what to do

1. Branch: `git checkout -b feat/harmonisation-note`.
2. `uv pip install -e ".[app]"` — matplotlib lives in the `app` extra, not core.
3. Reproduce the gap: `python -m aqaba_chl.thermal.archive --workers 4 --append`. `main()` already
   prints `done: N usable, N rejected on criteria, N read failures` and then
   `⚠⚠ N scenes were never read: {...}`. **Record the before and after counts.**
4. Re-run the land-rule variant the same way, because the harmonisation reads it:
   `python -m aqaba_chl.thermal.archive --append --workers 4 --distance-from land --out data/processed/thermal_archive_land.csv`
5. If failures remain after a second pass, **lower `--workers` again and say so in the note** —
   `DEFAULT_WORKERS = 6` at `archive.py:196` is the value that lost 102. A remaining count is
   acceptable; an unexplained one is not.
6. Recompute the offsets and keep the output: `python -m aqaba_chl.qc.cross_sensor` and
   `python -m aqaba_chl.qc.cross_sensor --series data/processed/thermal_archive_land.csv`.
   For reference, the pre-recovery values were **L8 − L9 = +0.276 K, CI [+0.102, +0.449], 19/22
   blocks positive** and **ETM+ − TIRS = −0.811 K, CI [−1.081, −0.556], 3/24 blocks positive**.
7. Write `aqaba_chl/thermal/harmonisation.py` with a `--write` CLI producing
   `deliverables/harmonisation/offsets.csv` (one row per instrument pair: offset, CI, n blocks,
   share positive, overlap period) and `harmonisation_note.md`. The note must carry the scope tag,
   the provenance tier, the generating command and the date, and must state the exceedance
   comparison — pre-recovery **423 of 1,119 scenes = 37.8% harmonised against 236 of 1,119 = 21.1%
   uncorrected, a 16.7 pp gap** — recomputed from `python -m aqaba_chl.thermal.heatwaves --series
   data/processed/thermal_archive_land.csv`.
8. Write `aqaba_chl/figures/f8_harmonisation.py` — offsets with CIs per instrument pair, zero
   marked. Stamp it through `_style.finish(fig, scope=..., caveat=..., command=...)`, which raises
   if any of the three is missing.
9. Write `tests/test_harmonisation.py`: the note names its overlap periods; `offsets.csv` has one
   row per pair with a CI; and a test that `chain()` still refuses across an open boundary.
10. `make lint && make test`, then update `NUMBERS.md` and `docs/method/figure-spec.md` in the docs commit.

The two temptations that produce a wrong note:

```text
CORRECT:  "ETM+ -0.811 K onto TIRS, overlap 1999-2003 operating period, 24 blocks"
WRONG:    "ETM+ -0.811 K onto TIRS"                 # no overlap named — unusable by a reader

CORRECT:  chain() exits 2 across an open boundary, and the note says it refuses at runtime
WRONG:    the note caveats the boundary in prose while chain() accumulates across it anyway
```

## Definition of done

- [ ] `python -m aqaba_chl.thermal.archive --append --workers 4` reports 0 read failures, or a count with a stated reason
- [ ] Both archive variants re-run; the census rows in `NUMBERS.md` match what the command now prints
- [ ] `python -m aqaba_chl.thermal.harmonisation --write` produces `offsets.csv` + `harmonisation_note.md`
- [ ] The note states scope, tier, generating command, date, and the overlap period behind every offset
- [ ] The exceedance comparison appears as a percentage-point gap, recomputed after recovery
- [ ] `python -m aqaba_chl.figures --only f8_harmonisation` writes `.png` and `.svg`
- [ ] `tests/test_harmonisation.py` covers the three cases in step 9
- [ ] `make lint && make test` pass
- [ ] `figures/__init__.py` and `_style.py` are unmodified (`git diff --stat` proves it)

## 🤖 Prompt for your AI

Paste this to your agent as-is:

```text
You are working in the Ocean_Hakathon_The_Core repo (Gulf of Aqaba ocean observation), on a new
branch feat/harmonisation-note.

GOAL: two things. (1) Recover the 67 unrecovered read failures in the Landsat thermal archive.
(2) Produce deliverables/harmonisation/ — offsets.csv, harmonisation_note.md and one generated
figure — the cross-sensor harmonisation deliverable described in docs/method/deliverables-checklist.md
under A-3.

CONTEXT: this repo enforces "a number is real only if a command prints it". NUMBERS.md currently
says "1,909 / ETM+ 583 / TIRS 532 are slightly low - 67 read failures in that run are unrecovered":
those scenes were never read, not rejected, and this project has measured that read failures are
throttling (6 workers lost 102 scenes, 4 workers lost 27). A-3 is the only deliverable on the list
with an audience outside Jordan, because every Landsat thermal user has the same 2013 instrument
boundary. Read docs/method/deliverables-checklist.md A-3 and CONTRIBUTING.md before writing code; house
style is strict and reviewed, and docs change in the same unit of work as code.

DO:
1. uv pip install -e ".[app]"  (matplotlib is in the app extra, not core)
2. Run: python -m aqaba_chl.thermal.archive --workers 4 --append
   Then:  python -m aqaba_chl.thermal.archive --append --workers 4 --distance-from land --out data/processed/thermal_archive_land.csv
   Record the usable / rejected / read-failure counts before and after.
3. Recompute offsets: python -m aqaba_chl.qc.cross_sensor  and the same with
   --series data/processed/thermal_archive_land.csv
4. Write aqaba_chl/thermal/harmonisation.py with a --write CLI producing
   deliverables/harmonisation/offsets.csv and harmonisation_note.md.
5. Write aqaba_chl/figures/f8_harmonisation.py exposing a module-level FIGURE whose name equals
   the module name, stamped via _style.finish(fig, scope=, caveat=, command=).
6. Write tests/test_harmonisation.py.
7. Update NUMBERS.md census rows and docs/method/figure-spec.md with an F8 row.

CONSTRAINTS:
- Do NOT edit aqaba_chl/qc/report.py, qc/streams.py, qc/known_answers.py, qc/record.py,
  sources/tides.py or aqaba_chl/flux.py. Other people hold those files this week and are working
  in parallel; touching them causes a merge conflict, not a bug.
- Do NOT edit aqaba_chl/figures/__init__.py or _style.py. The registry discovers any f<n>_*.py
  module exposing FIGURE, so registering means existing.
- In NUMBERS.md and docs/method/figure-spec.md edit ONLY the rows your commands changed. Never reflow a
  section you did not change.
- Never fold a read failure into the rejected-on-criteria count, because a scene nobody could read
  is not a scene that failed the criteria, and conflating them produced a false finding twice here.
- Every offset must name the OVERLAP PERIOD that produced it, because an overlap is an operating
  period rather than shared calendar years, and at year granularity a trend sat inside one era and
  flipped a verdict.
- Do not invent numbers. The offsets change after recovery: recompute and use what the command
  prints, not the values quoted in any document.
- The note must state scope, provenance tier, generating command and date on the artefact itself.

VERIFY: run python -m aqaba_chl.thermal.archive --append --workers 4 and paste the final
usable/rejected/read-failure line; run python -m aqaba_chl.figures --only f8_harmonisation; then
make lint && make test. Report what changed and paste harmonisation_note.md's headline paragraph.
```

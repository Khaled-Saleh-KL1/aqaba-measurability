# TASK — Build the figure engine and the three demo figures

> Cut from: [docs/method/figure-spec.md](../../../method/figure-spec.md) F1–F3 · [docs/briefs/mvp-demo-brief.md](../../../briefs/mvp-demo-brief.md) §4 D1
> Assignee: open · Priority: urgent · Created: 2026-08-09
> Done when: `python -m aqaba_chl.figures --all` writes F1, F2, F3 as `.png` and `.svg`, each stamped with its scope tag, caveat and source command.

**Never plot absolute Landsat temperature against absolute CoralTemp temperature**, because
CoralTemp is a night-only analysis and our overpass is 08:11 UTC — the difference measures the
diurnal cycle, not a bias. `aqaba_chl.qc.checks.two_routes` refuses that comparison in code.

**Never draw a trend line through the 42-year thermal record**, because it crosses an uncorrected
−0.811 K instrument step at 2013 and a fitted slope across it is an artefact with a p-value.

## Context — why this exists

This project enforces one rule above all: **a number is real only if a command prints it.** It has
governed every value in `NUMBERS.md` and has never been applied to the pictures. `docs/archive/chlorophyll-era-pages/dashboard.html`
and its two siblings were hand-made, cannot be regenerated, and describe the *chlorophyll* target —
which carries a NO-GO. `grep -r matplotlib aqaba_chl/` returns nothing: there is no figure code at all.

You are building the module that fixes that, plus the three figures that are the demo spine. F1 is
the strongest thing this project can show — the QC layer catching a real +0.276 K bias between
Landsat 8 and 9 in our own flagship record, with the naive method beside it giving +0.424 K of pure
seasonal drift.

You own `aqaba_chl/figures/` — the scaffold and F1–F3. **TASK-2 adds F4–F7 to the same package in
parallel**, so the registry contract below is a hard interface, not a suggestion.

```text
  figures/__init__.py   registry + CLI          ← you own, TASK-2 registers into it
  figures/_style.py     finish() + palette      ← you own, TASK-2 imports it
  figures/f1..f3_*.py   one module per figure   ← you own
  figures/f4..f7_*.py   one module per figure   ← TASK-2 owns
```

```mermaid
flowchart LR
    S["_style.py<br/>finish() · instrument colours"] --> F1["f1_cross_sensor"]
    S --> F2["f2_two_routes"]
    S --> F3["f3_archive"]
    S -.-> T2["f4–f7<br/><i>TASK-2</i>"]
    F1 & F2 & F3 --> R["__init__.py<br/>registry + CLI"]
    T2 -.-> R
```

**What to notice:** `_style.py` is the only file both tasks touch, and only TASK-2 *reads* it. One
module per figure means no two people ever edit the same file.

## Exactly what to do

1. `git status`. If `aqaba_chl/qc/qartod.py`, `sources/obis.py` or `sources/gbif.py` show as
   modified, **stop and ask the lead** — a parallel session has uncommitted work there.
2. `uv pip install -e ".[app]"`. matplotlib is not installed by `make install`; it lives in the
   `app` extra. This is the first thing that will fail otherwise.
3. Confirm the inputs exist: `ls data/processed/thermal_archive_series.csv
   data/processed/thermal_archive_land.csv data/raw/sources/crw/gridded`. **All are gitignored** —
   if they are absent you are on the wrong machine; see
   [docs/method/figure-spec.md](../../../method/figure-spec.md) § *Before you start* for the rebuild cost (~2 h).
4. Write `aqaba_chl/figures/_style.py`. It must export a `finish(fig, *, scope, caveat, command)`
   that stamps all three onto the figure and **raises if any is missing**. Also fix the instrument
   palette here — TM, ETM+, TIRS get one colour each, defined once, imported everywhere.
   Colour-blind safe; never red/green alone for pass/fail.
5. Write `aqaba_chl/figures/__init__.py` with a **registry** (a dict of name → callable) and a CLI:
   `--all`, `--only <name>`, `--list`. TASK-2 must be able to add figures without editing this file.
6. Write `f1_cross_sensor.py`. Two panels: left, the naive ±8 d nearest-neighbour pairing (sd
   0.989 K); right, the month × path/row blocked estimate, **+0.276 K, CI [+0.102, +0.449]**.
   Numbers from `python -m aqaba_chl.qc.cross_sensor`.
7. Write `f2_two_routes.py`. Landsat **anomaly** vs CoralTemp **anomaly**, 1:1 line, residual
   histogram. **−0.043 K, CI [−0.130, +0.044], n = 283, r = 0.721** from
   `python -m aqaba_chl.sources.crw`.
8. Write `f3_archive.py`. Scene mean vs time from `thermal_archive_series.csv`, coloured by
   instrument, boundaries marked, **2012 left visibly empty**.
9. Run `python -m aqaba_chl.figures --all`, then `make lint && make test`.
10. Update [docs/method/figure-spec.md](../../../method/figure-spec.md) in the same commit — move F1–F3 off `[spec]`.

The two temptations that produce a wrong figure:

```text
CORRECT:  F2 plots anomaly vs anomaly, captioned "ANOMALIES, not temperatures"
WRONG:    F2 plots °C vs °C — a clean-looking scatter that measures day-minus-night

CORRECT:  F3 leaves 2012 blank and draws no slope
WRONG:    F3 interpolates 2012 and fits a 42-year trend — an artefact with a p-value
```

## Definition of done

- [ ] `python -m aqaba_chl.figures --all` writes F1, F2, F3 as both `.png` and `.svg` to `reports/figs/`
- [ ] `python -m aqaba_chl.figures --list` prints each figure's claim
- [ ] `finish()` raises when scope, caveat or command is missing — add a test that asserts it
- [ ] A test asserts F3's axes contain no trend/regression artist
- [ ] Instrument colours defined once in `_style.py`, imported not repeated
- [ ] `make lint && make test` pass
- [ ] [docs/method/figure-spec.md](../../../method/figure-spec.md) F1–F3 no longer marked `[spec]`

## 🤖 Prompt for your AI

Paste this to your agent as-is:

```text
You are working in the Ocean_Hakathon_The_Core repo (Gulf of Aqaba ocean observation).

GOAL: create aqaba_chl/figures/ — a figure package with a registry and CLI — and the three demo
figures F1, F2, F3 specified in docs/method/figure-spec.md.

CONTEXT: this repo enforces "a number is real only if a command prints it" for every value in
NUMBERS.md, but has never applied it to its pictures — grep for matplotlib across aqaba_chl/
returns nothing, and the three existing HTML dashboards are hand-made and describe an abandoned
chlorophyll target. You are building the thing that makes visuals regenerable. Read
docs/method/figure-spec.md and docs/briefs/mvp-demo-brief.md end to end first, then CONTRIBUTING.md — house
style is strict and reviewed: docs change in the same commit as code, prohibitions are stated
twice, and load-bearing claims anchor to a symbol, a test name or a command.

DO:
1. Run `git status`. If aqaba_chl/qc/qartod.py, sources/obis.py or sources/gbif.py are modified,
   STOP and report — a parallel session has uncommitted work there.
2. Run `uv pip install -e ".[app]"` (matplotlib is in the app extra, not core).
3. Write aqaba_chl/figures/_style.py exporting finish(fig, *, scope, caveat, command) which
   stamps all three onto the image and raises if any is missing; plus a fixed TM/ETM+/TIRS colour
   mapping, colour-blind safe.
4. Write aqaba_chl/figures/__init__.py with a name->callable REGISTRY and a CLI supporting --all,
   --only NAME and --list.
5. Write f1_cross_sensor.py, f2_two_routes.py, f3_archive.py per docs/method/figure-spec.md F1-F3.
6. Update docs/method/figure-spec.md in the same commit: F1-F3 are no longer [spec].

CONSTRAINTS:
- F2 must plot ANOMALIES, never absolute temperatures, because CoralTemp is a night-only analysis
  and our Landsat overpass is 08:11 UTC — differencing them measures the diurnal cycle, not a
  bias. aqaba_chl.qc.checks.two_routes refuses that comparison in code; mirror the refusal.
- F3 must not draw a trend line and must leave 2012 empty rather than interpolating, because the
  record crosses an uncorrected -0.811 K instrument step at 2013 and 2012 has no usable scene at
  all. Both are findings, not gaps to smooth.
- F1 must show the naive method beside the correct one, because the naive +0.424 K is seasonal
  drift rather than a bias and showing both is what makes the figure a demonstration of judgement.
- Every figure must stamp scope tag, caveat and source command ON the image, because the image is
  what gets screenshotted out of context and a caveat in slide notes does not travel.
- Use a registry, because TASK-2 adds four more figures in parallel and must not edit your files.
- Do not invent numbers. Every value comes from NUMBERS.md or the command named in the spec row.
- If an input file is missing, stop and report rather than rendering a partial figure — a chart
  hides a missing half-archive far better than a table, and that exact failure produced a false
  finding on 2026-08-08.

VERIFY: run `python -m aqaba_chl.figures --all` then `make lint && make test`. Report what
changed, paste the list of files written to reports/figs/, and paste F1's panel titles and full
caption text so the scope tag, caveat and command can be checked without opening the image.
```

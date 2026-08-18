# TASK — Land the measurement-reliability report: fix, test, commit

> ## ✅ CLOSED 2026-08-09 — kept as the originating spec; how it actually went differs
> This doc's premise — *"1,505 finished lines, one `git checkout` from gone, fix a single
> `NameError` at `streams.py:146`"* — is **not what happened**. A parallel session **built** the
> layer as a genuine deliverable (`report.py` 699 lines, `streams.py` 952) and, on first pointing
> it at data, found and fixed **four** faults, none of them that `NameError`:
> flat-line thresholds in observations vs seconds · rate-of-change per-hour passed as per-second ·
> an RLR gross range applied to metric PSMSL files · `era_step` bootstrapping a difference of
> *means* across a break it should have caught (now runs mean|median at every boundary).
>
> **Outcome:** §B1/§B2/§B4 CLOSED · 15 pages generated under [`docs/qc/`](../../qc/README.md) (9 with a
> series) · `make lint && make test` green (352 passed) · D4 marked shipped. The four DoD test
> cases below live in `tests/test_qc.py`, not a separate `test_qc_report.py`. Verified end-to-end:
> the CLI renders `thermal_landsat` and degrades honestly to `UNKNOWN`/not-held where data is
> absent. Kept verbatim below as the record of what was asked.

> Cut from: [docs/briefs/mvp-demo-brief.md](../../briefs/mvp-demo-brief.md) §4 D4 · [docs/briefs/multi-source-foundation-brief.md](../../briefs/multi-source-foundation-brief.md) §B1
> Assignee: open · Priority: **urgent — 1,505 lines are untracked and one `git checkout` from gone** · Created: 2026-08-09
> Done when: `python -m aqaba_chl.qc.report --write` renders every stream without a loader error, tests cover it, and the whole thing is committed.

**Never commit these files without running every stream first.** The layer's own discipline is
that a read failure is not a rejection — a page that renders because its loader crashed is the
exact failure this report exists to catch, in the report itself.

**Never "fix" a broken loader by removing the stream.** A stream whose loader fails must render as
`UNKNOWN`, which is what the current code already does correctly.

## Context — why this exists

⚠ **This task is not a build. It is a rescue.** A parallel session has already written the
deliverable — `aqaba_chl/qc/report.py` (638 lines) and `aqaba_chl/qc/streams.py` (867 lines), with
a working CLI covering **15 streams**: `thermal_landsat`, `crw_virtual_station`, `crw_gridded`,
`psmsl`, `eot20_tides`, `era5`, `obis`, `gbif`, `wod`, `nmp_ctd`, `gfw`, `glorys`,
`allen_coral_atlas`, `fao_fishstat`, `cora_argo`.

That list quietly closes [foundation-brief §B4](../../briefs/multi-source-foundation-brief.md) too — the
five sources that had no inventory row (`nmp_ctd`, `glorys`, `allen_coral_atlas`, `fao_fishstat`,
`cora_argo`) all have loaders now.

**Three things stand between that and done:**

```text
  1  IT IS BROKEN     streams.py:146  NameError: name '_land_rule_scenes' is not defined
                      thermal_landsat — the flagship stream — cannot load
  2  IT IS UNTESTED   grep for qc.report across tests/ returns nothing
  3  IT IS UNTRACKED  1,505 lines, git-invisible, no commit
```

⚠ The design is sound and should not be redone. When the loader failed it printed *"THE LOADER
ITSELF FAILED … reliability is UNKNOWN, not clean"* rather than an empty clean page — which is
precisely the distinction this repo has burned two days learning to make. Fix the bug; keep the
behaviour.

## Exactly what to do

1. **Coordinate before you touch anything.** `aqaba_chl/qc/qartod.py`, `sources/obis.py` and
   `sources/gbif.py` are also modified and uncommitted by the same session. Confirm nobody is
   still editing, then work on a branch.
2. Reproduce: `python -m aqaba_chl.qc.report --stream thermal_landsat`. Expected output today:
   `NameError: name '_land_rule_scenes' is not defined` from `streams.py:146`.
3. Read `streams.py` around line 146. The call sits in a message comparing the land-rule scene
   count against this run's — decide whether to implement `_land_rule_scenes()` (read
   `data/processed/thermal_archive_land.csv`) or drop the comparison. **Prefer implementing it**:
   the two archive variants differing (1,435 vs 1,909) is a real finding worth surfacing on the page.
4. Run **every** stream: `python -m aqaba_chl.qc.report --write`. Each must either render or say
   `UNKNOWN` with its reason. Note which report `NotHeld` — that is expected for anything whose
   data is not on this machine, and it is not a failure.
5. Write `tests/test_qc_report.py`. At minimum:
   - a stream whose loader raises renders `UNKNOWN`, never a clean page
   - a stream with zero flags still renders its project-check section
   - the GBIF page states the 100,000-of-222,136 record cap
   - a self-fitted climatology is labelled as such
6. `make lint && make test`.
7. Commit in two phases per the repo's ritual: code first (`qc/`, `sources/`, `tests/`), then docs.
8. In the docs commit: mark [foundation-brief](../../briefs/multi-source-foundation-brief.md) **§B1 done**,
   **§B2 done**, and **§B4 done for the five streams that now have loaders**. Update
   [mvp-demo-brief.md](../../briefs/mvp-demo-brief.md) §4 D4 off `[planned]`.

The distinction the page turns on, which the existing code already gets right — keep it:

```text
CORRECT:  "NO SERIES — the loader itself failed. Reliability is UNKNOWN, not clean."
WRONG:    "0 flagged — stream is clean"    # every silent failure would score exactly this
```

## Definition of done

- [ ] `python -m aqaba_chl.qc.report --stream thermal_landsat` renders without a `NameError`
- [ ] `python -m aqaba_chl.qc.report --write` runs all 15 streams; every one renders or says `UNKNOWN`
- [ ] `tests/test_qc_report.py` exists and covers the four cases in step 5
- [ ] `make lint && make test` pass
- [ ] Everything committed — `git status` clean apart from gitignored data
- [ ] Foundation brief §B1, §B2 and the §B4 rows marked done; demo brief D4 off `[planned]`

## 🤖 Prompt for your AI

Paste this to your agent as-is:

```text
You are working in the Ocean_Hakathon_The_Core repo (Gulf of Aqaba ocean observation).

GOAL: finish, test and commit an existing but broken and untracked QC reporting layer —
aqaba_chl/qc/report.py (638 lines) and aqaba_chl/qc/streams.py (867 lines).

CONTEXT: this is a rescue, not a build. A parallel session wrote the whole deliverable and left it
untracked, untested, and failing on one undefined function. The foundation brief calls this
artefact "the product": one measurement-reliability page per ingested stream, because the claim
this project sells is not "we have data" but "we can tell you what is trustworthy about your
data". The CLI already covers 15 streams. Read aqaba_chl/qc/__init__.py, qc/checks.py and
qc/qartod.py's docstrings before changing anything, then CONTRIBUTING.md.

DO:
1. Run `git status`. Expect qc/qartod.py, sources/obis.py, sources/gbif.py modified and
   qc/report.py, qc/streams.py untracked. Confirm with the lead that nobody is still editing them,
   then branch.
2. Reproduce: `python -m aqaba_chl.qc.report --stream thermal_landsat`. You will get
   `NameError: name '_land_rule_scenes' is not defined` at aqaba_chl/qc/streams.py:146.
3. Fix it. Prefer IMPLEMENTING _land_rule_scenes() over deleting the call: it reads
   data/processed/thermal_archive_land.csv and the two archive variants disagreeing (1,435 scenes
   under the registered criteria vs 1,909 under the land rule) is a real finding worth surfacing.
4. Run `python -m aqaba_chl.qc.report --write` and check every stream renders or reports UNKNOWN.
5. Write tests/test_qc_report.py covering: a failing loader renders UNKNOWN not a clean page; a
   zero-flag stream still renders its project-check section; the GBIF page states the
   100,000-of-222,136 cap; a self-fitted climatology is labelled as such.
6. Commit code first, then docs, per the repo's two-phase ritual.

CONSTRAINTS:
- Do not redesign the module. Its error handling is already right — when the loader failed it
  printed "reliability is UNKNOWN, not clean" instead of an empty clean page, which is the exact
  distinction this repo spent two days learning to make. Fix the bug and keep the behaviour.
- Never resolve a broken loader by removing the stream, because a missing stream looks like a
  stream that was never relevant, and an UNKNOWN one looks like what it is.
- A page must never imply a stream is clean because QARTOD found nothing, because all seventeen
  silent failures this project recorded would pass every QARTOD test — they were plausible values
  telling a false story. QARTOD screens values; qc/checks.py screens the story. Both go on the page.
- A stream that raises NotHeld because its data is not on this machine is expected, not a failure.
  Report it as not held; do not fabricate a page.

VERIFY: run `python -m aqaba_chl.qc.report --write`, then `make lint && make test`, then
`git status`. Report what changed, paste the per-stream summary line for all 15 streams, and paste
the full text of the thermal_landsat page.
```

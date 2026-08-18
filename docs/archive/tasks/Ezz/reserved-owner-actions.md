# RESERVED — owner actions, and the one decision nobody else can take

> Cut from: [docs/method/deliverables-checklist.md](../../../method/deliverables-checklist.md) Tier 0 and C-14
> Assignee: Ezz · Priority: normal · Created: 2026-08-09
> Done when: each item below is either done or explicitly deferred with a reason on the checklist.

**Never let anyone else restate the 566** — and as of 2026-08-10, **nobody should restate it at
all.** It was measured, it reproduces **exactly**, and it stays banned because it is the correct
output of an inadequate mask.

⚠⚠ **THE C-14 PREMISE WAS WRONG AND OPTION A WAS DRAFTED AND REVERTED.** The figures were never
irreproducible. `mask_resolution_experiment` ignored `classify`'s `inside_fine_footprint` array and
edge-clamped the ~5% of records outside the 20 m composite — calling 62.9% of them water on no
evidence — so a rerun compared a different population and moved the species count from 1,057 to
1,283. **The values 680 and 1,283 are artefacts of that bug and must not be quoted.** What shipped
instead: the bug fixed, the drift refreshed (1,061 → 1,057, two days of OBIS growth), and **F4
rendering for the first time**. See `docs/record/decisions.md` 2026-08-10 and `findings-log` trap 12.

**Never assign work that depends on these.** Nothing in the four task folders does — that is
deliberate, and the reason each of the items below is parked here rather than cut into a task.

## Context — why this exists

Four tasks went out on 2026-08-09 (Khaled, Yaman, Mahmoud, Hamzeh). Each is independent: no shared
files, no shared branch, and **none blocked on anything in this file.** What remains here is the
work that cannot be delegated — two accounts and one judgement call — plus what each unblocks when
it lands.

⚠ **B-3 is gone, not pending.** Commercial licensing stopped gating anything when the project moved
to EU/UN-funded science; it is marked retired on the checklist with the reasoning. What survives is
**attribution** — CC-BY and citation duties are conditions of *use*, not of sale — and that stays
recorded in [`source-inventory.md`](../../../method/source-inventory.md).

## The three items — two are done

| # | What | State |
| --- | --- | --- |
| **B-4** | Global Fishing Watch API token | ✅ **CLOSED 2026-08-10** — held, verified, **and the query written**. Variable K unblocked |
| **B-5** | Copernicus Marine account | ✅ **CLOSED 2026-08-10** — held, and CORA's row measured for the first time |
| **C-14** | **The `566` decision** | ✅ **CLOSED 2026-08-10 — and it did not need the restatement.** See below |

**What the two probes now print** (`5d399e2`):

- **GFW** — an authenticated 4wings report over `GOA_FULL`, one request per calendar year, cached:
  **4,373,198 AIS presence hours, 2012–2026, 100 flag states, 108 cells.** ⚠ Fishing effort over
  the same box and years is **1,455 hours** — a factor of ~3,000 — so the subset must never be
  quoted as vessel traffic. ⚠ No vessel count is reported: `vesselIDs` is per cell-and-flag, so a
  ship crossing four cells appears four times. **Hours are the measurement.**
- **CORA** — its objective analysis carries an analysed value in **0 of 32 grid cells** over
  `GOA_FULL` across 786 months; the gulf is narrower than the product's longitude spacing, which
  resolves our box with **2 longitude cells**. Two controls prove the read rather than the absence:
  **648 of 4,500** cells in the Red Sea proper, **2,100 of 2,100** in the open Indian Ocean. Where
  it does analyse nearby, `TEMP_PCTVAR` sits at **100%** of background variance — nothing observed
  constrains it — against 90% in open ocean. ⚠ CORA's **discrete** observations were deliberately
  not counted: that product is **1,080,117 files / 177.39 GB**, files-only, no spatial index, so an
  in-box count is an ingest rather than a probe.

⚠ **Both streams are still `NO SERIES`, and the reason changed rather than the verdict** — it is now
about product *shape* (an aggregated activity grid has no per-value series for QARTOD to screen),
not about a missing login. The `docs/qc/gfw.md` STALE banner is gone, erased by a regeneration that
had earned it. ⚠ Re-running alone would **not** have fixed that page: the *"no GFW API token is
held"* sentence lived in `qc/streams.py`, not in the probe, so the regeneration would have replaced
an honest stale marker with a confidently false page. The reason string was rewritten first.

## ✅ DONE 2026-08-10 — the two probes

> Landed in `3d750fe` (code) and `5d399e2` (docs), guarded by
> `tests/test_probes_authenticated.py` — 7 cases over injected payloads, because a probe nobody can
> test without a token is a probe nobody has tested. `make lint` clean, 444 passed.
>
> ⚠ **Step 9 below was wrong when written and is kept as the record of it.** It said regenerating
> would erase the STALE banner, which assumed the page text came from the probe. It came from a
> hardcoded `_blocked(...)` string in `qc/streams.py`. Regenerating alone would have swapped an
> honest stale marker for a confidently false page — the reason string had to be rewritten first.
> ⚠ That file is **Yaman's** this week; it was safe only because it was committed to `main` before
> he branched, and his task now carries a heads-up to branch off current `main`.

Neither file is claimed by the four handed-out tasks, so this can run alongside them without
touching anyone.

1. Branch: `git checkout -b feat/authenticated-probes`.
2. Load the token: `set -a; . ./.env; set +a`. ⚠ `.env` is gitignored and `chmod 600` — never commit
   it, and never echo `$GFW_API_TOKEN` into output that gets pasted anywhere.
3. In `aqaba_chl/sources/gfw.py`, fix the reachability call first: `probe()` calls
   `head_ok(f"{API_ROOT}/4wings/report")` **without** the token, which is why it has always printed
   HTTP 401. Send the `Authorization: Bearer` header so the code reports the auth state it actually
   has.
4. Implement the authenticated branch — a 4wings report over `GOA_FULL`
   (lon 34.2–35.2, lat 27.9–29.55), returning in-box activity, its span and a record count. Verified
   working shape: `GET /v3/vessels/search` with `Authorization: Bearer` returns **200**.
5. ⚠ **Report `EMPTY` only if the query runs and returns nothing.** If the query cannot run, the
   status stays `ERROR` and coverage stays `UNKNOWN` — a stream that was never queried must never
   render as a stream with no vessels.
6. In `aqaba_chl/sources/argo.py`, add the CORA check the module currently describes but does not
   perform. The dataset id is **`cmems_obs-ins_glo_phy-temp-sal_my_cora_irr`** (found with
   `copernicusmarine describe --contains CORA`; `cora-oa_P1M` and `easycora_irr` are the other two).
7. ⚠ **Keep the GDAC measurement and CORA's row separate.** The module's whole design is that the
   Argo index answers *"do floats profile here"* without an account, and CORA's access state is
   reported beside it rather than merged into it. CORA ingests Argo, so it **cannot contradict the
   measured zero** — if it disagrees, that is a finding about CORA, not about the gulf.
8. Re-run both: `python -m aqaba_chl.sources.gfw` and `python -m aqaba_chl.sources.argo`.
9. Regenerate the reliability pages: `python -m aqaba_chl.qc.report --write`. **This erases the
   STALE banner on `docs/qc/gfw.md`**, which is how that banner is meant to end.
10. `make lint && make test`, then update the checklist's B-4 and B-5 rows with what the probes now
    measure.

```text
CORRECT:  query runs, returns nothing  -> EMPTY, "0 vessels in box, measured"
WRONG:    query cannot run             -> EMPTY          # never queried is not zero

CORRECT:  CORA checked, reported beside the GDAC zero
WRONG:    CORA's answer merged into the GDAC count       # one product, two vintages
```

## C-14 — what the decision actually is

`water.mask_resolution_experiment` has **no caller anywhere in the repo**, and the record set behind
the published figures was never cached — only its statistics were. Measured on 2026-08-09:

| quantity | `NUMBERS.md` | reproduced today |
| --- | --- | --- |
| records in the experiment | 40,003 | **42,040** |
| species, 20 m fine mask | 1,061 | **1,283** |
| ⚠ species, 1.8 km coarse mask | ~~566~~ | **680** |
| species lost to coarseness | 495 | **603** |

Widening `sources.obis.OCC_FIELDS` to pull `species` and `class` is confirmed safe — OBIS serves
both and a re-pull returns **57,117 records, delta 0**. It does not bring the numbers back.

**Three options, and the third is the current state:**

```text
  A  restate to today's values   F4 renders; 566 -> 680 moves in mvp-demo-brief §3,
                                 tests/test_claims.py, F4's strike-through, and the
                                 1,061-2,225 bracket stamped on F7's image
  B  widen OCC_FIELDS, cache a GOA_NORTH pull, decide the numbers later
  C  leave it                    F4 keeps reporting BLOCKED and saying why  <- today
```

⚠ **Whichever way it goes, cache the record set** — the parquet is three megabytes and it is the
entire difference between a number and a claim. That rule is now
[findings-log trap 11](../../../record/findings-log.md).

### ⚠⚠ The blast radius is NINE files, not four — corrected 2026-08-10

An earlier count in this file said the `566` moved in four places. **It was wrong.** Measured
across the tree, `566` appears in **17 tracked files**; under option A these **nine** need a real
edit, and **three of them enforce the value in code**:

| File | `566` | must change under A |
| --- | ---: | --- |
| `NUMBERS.md` | 3 | the canonical rows, plus the `SNAPSHOT 2026-08-08` block |
| `RESULTS.md` | 2 | the derivation |
| `aqaba_chl/figures/f4_mask_resolution.py` | 5 | the strike-through and both panel labels |
| `docs/briefs/mvp-demo-brief.md` | 2 | §3, the claim ledger |
| `docs/record/gate1-new-variables.md` | 2 | Variable J's verdict |
| `docs/method/figure-spec.md` | 4 | F4's spec row |
| **`tests/test_claims.py`** | 4 | **enforced** — the banned pattern is `\b566\s+(?:marine\s+)?species\b` |
| **`tests/test_figures_supporting.py`** | 6 | **enforced** — F4's fixture and its strike assertions |
| **`aqaba_chl/qc/known_answers.py`** | 2 | **enforced** — K15's reproduction |

⚠ **Three files must NOT be edited**, and knowing which is half the job:
[`decisions.md`](../../../record/decisions.md), [`findings-log.md`](../../../record/findings-log.md) and this file's own
audit history are **append-only records of what was true when written**. A reversal is a new dated
entry referencing the old one, never an edit to it.

✅ **`K21` disarms itself and will not fight you.** Its first line is
`if "40,003" not in text: return` — retire the snapshot rows and the guard stands down rather than
failing. That was deliberate; it is why option A does not break Mahmoud's suite.

### Is it startable right now? Yes — checked 2026-08-10

- **No branch conflict.** `feat/fitness-verdict`, the record and the tides/flux branches do not
  exist yet, and none of the nine files above is in any of the four teammates' declared write-sets.
- **The re-pull works.** Verified: widening `OCC_FIELDS` returns **57,117 records, delta 0**, and a
  `GOA_NORTH` pull returns **42,040**. ⚠ Both scratch parquets have since been cleared, so budget
  ~2 minutes to pull again — and **cache it into the repo's own `data/raw/sources/obis/` this
  time**, which is the whole lesson of trap 11.
- **Nothing else in Tier 0 is waiting on it.** B-2 is done on a merged branch; B-4, B-5 and B-6 are
  closed. C-14 is the last open item in this file.

## Definition of done

- [x] B-4: a GFW token exists — held, and verified against the live API
- [x] B-5: a Copernicus Marine account exists — held, credentials report valid
- [x] The two probes that use them are written — `3d750fe`, guarded by `tests/test_probes_authenticated.py`
- [ ] C-14: option A, B or C chosen and recorded in [`docs/record/decisions.md`](../../../record/decisions.md)
- [ ] If A: `NUMBERS.md`, `mvp-demo-brief.md` §3, `tests/test_claims.py` and F4 all move together
- [ ] The checklist reflects whichever way each went

## 🤖 Prompt for your AI — the two probes

Paste this to your agent as-is:

```text
You are working in the Ocean_Hakathon_The_Core repo (Gulf of Aqaba ocean observation), on a new
branch feat/authenticated-probes.

GOAL: write the two authenticated probes whose credentials now exist but whose queries do not —
Global Fishing Watch (aqaba_chl/sources/gfw.py) and Copernicus CORA (aqaba_chl/sources/argo.py).

CONTEXT: both credentials are held and verified. The GFW token is in the gitignored .env as
GFW_API_TOKEN; load it with `set -a; . ./.env; set +a`. Copernicus Marine is logged in at
$HOME/.copernicusmarine/. Neither probe uses them. gfw.py calls head_ok() WITHOUT the token, so the
HTTP 401 it prints was never evidence about the token; its authenticated branch is marked
[untested] and is unwritten, and the probe currently returns ERROR. argo.py has no CORA code path
at all - it measures the Argo GDAC index directly, which needs no account, and reports CORA's
access state separately. Read both modules' docstrings before changing anything, then
CONTRIBUTING.md.

DO:
1. In gfw.py, send Authorization: Bearer on the reachability call so it reports the auth state it
   actually has, then implement the authenticated 4wings report over GOA_FULL
   (lon 34.2-35.2, lat 27.9-29.55) returning in-box activity, span and a record count.
   A verified-working shape is GET /v3/vessels/search with the Bearer header, which returns 200.
2. In argo.py, add the CORA coverage check using dataset id
   cmems_obs-ins_glo_phy-temp-sal_my_cora_irr via the copernicusmarine client.
3. Re-run: python -m aqaba_chl.sources.gfw and python -m aqaba_chl.sources.argo
4. Regenerate: python -m aqaba_chl.qc.report --write. This erases the hand-placed STALE banner at
   the top of docs/qc/gfw.md, which is how that banner is meant to end.
5. Update docs/method/deliverables-checklist.md B-4 and B-5 with what the probes now measure.

CONSTRAINTS:
- Report EMPTY only if the query RUNS and returns nothing. If it cannot run, the status stays ERROR
  and coverage stays UNKNOWN, because a stream that was never queried must never render as a stream
  with no vessels - "never looked" and "looked and found nothing" imply different next actions.
- Keep the Argo GDAC measurement and CORA's row SEPARATE. CORA is a reanalysis that ingests Argo,
  so it cannot contradict the measured zero; if it appears to, that is a finding about CORA and not
  about the gulf. The module is deliberately built this way - do not merge them.
- Never commit .env or echo $GFW_API_TOKEN into any output. It is gitignored and chmod 600.
- Do NOT edit aqaba_chl/qc/report.py, qc/streams.py, qc/known_answers.py, qc/record.py,
  aqaba_chl/thermal/**, aqaba_chl/figures/**, aqaba_chl/sources/tides.py or aqaba_chl/flux.py.
  Four teammates hold those files and are working in parallel.
- Do not invent numbers. Coverage figures come from the query you ran, or they do not exist.

VERIFY: run both probes and paste their full records, then make lint && make test, then confirm
docs/qc/gfw.md no longer carries the STALE banner. Report what changed.
```

## 🤖 Prompt for your AI — C-14

Paste this to your agent as-is — **only after the decision in C-14 is made**, and tell it which
option you chose:

```text
You are working in the Ocean_Hakathon_The_Core repo (Gulf of Aqaba ocean observation).

GOAL: apply the owner's decision on the "566 species" figure. The chosen option is: <A / B / C>.

CONTEXT: water.mask_resolution_experiment has no caller in the repo, and the record set behind the
published 1,061 / 566 / 495 figures was never cached - only its statistics were. A GOA_NORTH pull
today returns 42,040 records against the recorded 40,003, giving 1,283 / 680 / 603. Widening
sources.obis.OCC_FIELDS to include species and class is confirmed safe (a re-pull returns 57,117
records, delta 0) but does not reproduce the recorded values. The 566 is load-bearing in four
places, three of them enforced by tests. Read NUMBERS.md §5b(ii) including the SNAPSHOT block,
docs/record/decisions.md 2026-08-09, and docs/method/figure-spec.md Tier 2 before changing anything.

DO (option A only):
1. Widen OCC_FIELDS to include species and class, and cache a GOA_NORTH occurrences parquet.
2. Re-run the experiment and update NUMBERS.md §5b(ii), removing the SNAPSHOT block.
3. Update docs/briefs/mvp-demo-brief.md §3, tests/test_claims.py, and F4's strike-through together.
4. Re-run python -m aqaba_chl.figures --all; F4 must render and F7's bracket must agree.

DO (option B only):
1. Widen OCC_FIELDS and cache a GOA_NORTH occurrences parquet. Change NO published number.
2. Leave F4 BLOCKED and leave the SNAPSHOT block in place.

CONSTRAINTS:
- Never move the 566 in one place only. It appears in NUMBERS.md, docs/briefs/mvp-demo-brief.md §3,
  tests/test_claims.py and on F4 and F7; a partial change leaves the ledger self-contradicting and
  test_claims.py will fail, which is the test doing its job.
- Never delete the struck-through row. This repo keeps superseded figures on the record with a
  mark rather than removing them.
- Cache the record set any headline is computed from, not just the statistic - that is the failure
  this whole item exists because of (findings-log trap 11).
- Do not touch aqaba_chl/qc/, aqaba_chl/thermal/, aqaba_chl/flux.py or aqaba_chl/sources/tides.py
  if the four handed-out tasks are still open; those files are held by other people.

VERIFY: make lint && make test, then python -m aqaba_chl.figures --all. Report what changed and
paste every location where the 566 or its replacement now appears.
```

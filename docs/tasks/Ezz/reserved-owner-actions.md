# RESERVED — owner actions, and the one decision nobody else can take

> Cut from: [docs/deliverables-checklist.md](../../deliverables-checklist.md) Tier 0 and C-14
> Assignee: Ezz · Priority: normal · Created: 2026-08-09
> Done when: each item below is either done or explicitly deferred with a reason on the checklist.

**Never let anyone else restate the 566.** It moves in four places at once and three of them are
enforced by tests. It is a lead's decision, not a figure's.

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
recorded in [`source-inventory.md`](../../source-inventory.md).

## The three items — two are done

| # | What | State |
| --- | --- | --- |
| **B-4** | Global Fishing Watch API token | ✅ **held and verified 2026-08-09** — in the gitignored `.env` as `GFW_API_TOKEN` |
| **B-5** | Copernicus Marine account | ✅ **held and verified 2026-08-09** — `$HOME/.copernicusmarine/`, credentials report valid |
| **C-14** | **The `566` decision** — see below | ⬜ open. Yours alone |

⚠⚠ **Both credentials work, and neither row is measured yet — do not let anyone read the first as
the second.** What each is actually waiting on now is *code*, not a login:

- **GFW** — the token authenticates: the same endpoint gives **401 without it and 422 with it**, and
  a live query returns **200** (Jordanian tug `AQABA`, 1,873,212 AIS messages, 2012 → 2026). But
  `sources/gfw.py` calls `head_ok()` **without** the token, so the HTTP 401 it prints was never
  evidence about the token at all, and its authenticated branch is `[untested]` and unwritten. The
  probe now returns `ERROR`. **Coverage of the box is still UNKNOWN.**
- **CORA** — `sources/argo.py` has **no CORA code path**. It measures the Argo GDAC index directly,
  which needs no account, and reports CORA's access state separately — so it still prints *"CORA was
  NOT checked"* and will keep printing it until someone writes the query.

⚠ `docs/qc/gfw.md` is now **stale**: it says *"no GFW API token is held"*. Regenerating it before
the authenticated path exists would flip that page from `BLOCKED` to `ERROR`, which is a **worse**
thing to publish — `BLOCKED` names a missing credential, `ERROR` names broken code. Write the query
first, then regenerate.

## Exactly what to do — write the two probes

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
[findings-log trap 11](../../findings-log.md).

## Definition of done

- [x] B-4: a GFW token exists — held, and verified against the live API
- [x] B-5: a Copernicus Marine account exists — held, credentials report valid
- [ ] The two probes that use them are written, so `UNKNOWN` becomes a measured row
- [ ] C-14: option A, B or C chosen and recorded in [`docs/decisions.md`](../../decisions.md)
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
5. Update docs/deliverables-checklist.md B-4 and B-5 with what the probes now measure.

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
docs/decisions.md 2026-08-09, and docs/figure-spec.md Tier 2 before changing anything.

DO (option A only):
1. Widen OCC_FIELDS to include species and class, and cache a GOA_NORTH occurrences parquet.
2. Re-run the experiment and update NUMBERS.md §5b(ii), removing the SNAPSHOT block.
3. Update docs/mvp-demo-brief.md §3, tests/test_claims.py, and F4's strike-through together.
4. Re-run python -m aqaba_chl.figures --all; F4 must render and F7's bracket must agree.

DO (option B only):
1. Widen OCC_FIELDS and cache a GOA_NORTH occurrences parquet. Change NO published number.
2. Leave F4 BLOCKED and leave the SNAPSHOT block in place.

CONSTRAINTS:
- Never move the 566 in one place only. It appears in NUMBERS.md, docs/mvp-demo-brief.md §3,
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

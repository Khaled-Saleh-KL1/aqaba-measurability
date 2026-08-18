# TASK — Assemble the one-page demo and make the claim ledger enforceable

> Cut from: [docs/briefs/mvp-demo-brief.md](../../briefs/mvp-demo-brief.md) §4 D2 and §3
> Assignee: open · Priority: normal · Created: 2026-08-09
> Done when: `python -m aqaba_chl.demo --write` generates a single self-contained HTML page from the figures and `NUMBERS.md`, and `tests/test_claims.py` fails if a forbidden claim appears in any tracked doc.

**Never hand-write a number into the page.** Every figure it embeds comes from
`aqaba_chl.figures`, every number from `NUMBERS.md`. A hand-typed value is a claim with its
provenance stripped off, and it outlives the number it was copied from.

**Never delete `docs/archive/chlorophyll-era-pages/dashboard.html` or its two siblings.** They are superseded, not wrong-headed;
this repo keeps a superseded artefact on the record with a banner rather than removing it.

## Context — why this exists

The thing to open in front of someone is currently `docs/archive/chlorophyll-era-pages/dashboard.html` — hand-made, 96 KB, not
regenerable, and about **chlorophyll**, which carries a NO-GO. This task replaces it with a page
built from commands.

The second half matters more than it sounds. [docs/briefs/mvp-demo-brief.md](../../briefs/mvp-demo-brief.md) §3 is
a claim ledger: the exact wording for every claim, and three that would be actively damaging said
wrong. A ledger nobody can enforce is a ledger that drifts. You are turning it into a test.

The three it must catch:

```text
  "566 marine species"          → what a 1.8 km mask returns after deleting 22,145 reef-fish
                                  records. Aloud: "we surveyed a reef and found no fish."
  "42-year thermal record"      → unqualified. It is 13 years processed, 42 in archive.
  "-0.811 K sensor bias"        → measured, NOT explained. Say "a step we must correct".
```

⚠ **You depend on TASK-1** for figures and, ideally, TASK-3 for the reliability pages. Build the
page skeleton and `test_claims.py` first — **both can start immediately**, before any figure
exists — then wire the figures in as they land.

## Exactly what to do

1. `git status`. If `aqaba_chl/qc/qartod.py`, `sources/obis.py` or `sources/gbif.py` show as
   modified, **stop and ask the lead** — a parallel session has uncommitted work there.
2. Write `tests/test_claims.py` **first**. It greps every tracked `.md` for forbidden phrasings and
   fails with the correct wording in the message. Start from the ledger in
   [docs/briefs/mvp-demo-brief.md](../../briefs/mvp-demo-brief.md) §3.
   ⚠ It must **allow** the phrases where they appear *as prohibitions* — the ledger itself, the
   decision log and `NUMBERS.md`'s struck-through row all mention "566" legitimately. Match on the
   claim shape, not the bare number, or you will fail the docs that exist to prevent the claim.
3. Run `make test` — `test_claims.py` must pass against the repo as it stands today. If it fails,
   you have found a real claim leak: fix the doc, do not weaken the test.
4. Write `aqaba_chl/demo.py` with `--write` and `--out`. It must:
   - read the canonical values from `NUMBERS.md` rather than restating them
   - embed the figures from `reports/figs/` (base64 or relative, but **self-contained** so the
     page opens from a file:// URL with no server)
   - carry the narrative spine from [docs/briefs/mvp-demo-brief.md](../../briefs/mvp-demo-brief.md) §2 —
     originate → cross-validate → the QC layer bites → the product
   - print, in the page footer, the command that generated it and the date
5. ⚠ Add a banner to `docs/archive/chlorophyll-era-pages/dashboard.html` and the two other HTML files marking them **superseded,
   chlorophyll-era, not regenerable**, and pointing at the new page. Do not delete them.
6. Run `python -m aqaba_chl.demo --write`, open the result, confirm it renders offline.
7. `make lint && make test`, then update [docs/briefs/mvp-demo-brief.md](../../briefs/mvp-demo-brief.md) §4 D2 off
   `[planned]` in the same commit.

The distinction the test exists to enforce:

```text
CORRECT:  test flags "566 marine species" and "we found 566 species"
CORRECT:  test allows "⚠ DO NOT QUOTE — ~~566 species~~, a mask artefact"
WRONG:    test greps for "566" and fails NUMBERS.md, decisions.md and the ledger itself
```

## Definition of done

- [ ] `tests/test_claims.py` passes on the repo as it stands, and fails on a deliberately
      inserted `"42-year thermal record"` in a scratch doc
- [ ] `python -m aqaba_chl.demo --write` produces one HTML file that opens offline with no server
- [ ] Every number on the page traces to `NUMBERS.md`; no value is typed into `demo.py`
- [ ] The page footer prints its generating command and date
- [ ] The three old HTML files carry a superseded banner and are **not** deleted
- [ ] `make lint && make test` pass
- [ ] [docs/briefs/mvp-demo-brief.md](../../briefs/mvp-demo-brief.md) §4 D2 no longer `[planned]`

## 🤖 Prompt for your AI

Paste this to your agent as-is:

```text
You are working in the Ocean_Hakathon_The_Core repo (Gulf of Aqaba ocean observation).

GOAL: two deliverables. (1) tests/test_claims.py, which fails if a forbidden claim appears in any
tracked markdown. (2) aqaba_chl/demo.py, which generates one self-contained HTML page from the
figures in reports/figs/ and the canonical values in NUMBERS.md.

CONTEXT: the current thing to show is docs/archive/chlorophyll-era-pages/dashboard.html — hand-made, not regenerable, and about
the chlorophyll target which carries a NO-GO. docs/briefs/mvp-demo-brief.md §3 is a claim ledger giving
the exact wording for every claim this project may make; a ledger nobody can enforce drifts, so
half this task is turning it into a test. Read docs/briefs/mvp-demo-brief.md end to end first, then
CONTRIBUTING.md. House style is strict: docs change in the same commit as code, and prohibitions
are stated twice.

DO:
1. Run `git status`. If aqaba_chl/qc/qartod.py, sources/obis.py or sources/gbif.py are modified,
   STOP and report — a parallel session has uncommitted work there.
2. Write tests/test_claims.py FIRST, from the ledger in docs/briefs/mvp-demo-brief.md §3. Run `make test`
   and confirm it passes against the repo as it stands.
3. Write aqaba_chl/demo.py with --write and --out, generating one self-contained HTML page.
4. Add a "superseded, chlorophyll era, not regenerable" banner to docs/archive/chlorophyll-era-pages/dashboard.html and the two
   other docs/*.html files. Do NOT delete them.
5. Update docs/briefs/mvp-demo-brief.md §4 D2 off [planned] in the same commit.

CONSTRAINTS:
- test_claims.py must match on the CLAIM SHAPE, not on bare numbers, because "566", "42-year" and
  "-0.811" all appear legitimately in NUMBERS.md, docs/record/decisions.md and the ledger itself — those
  documents exist to prevent the claim and must not be failed by the test that enforces it.
- If test_claims.py fails on the current repo, you have found a real leak: fix the document, never
  weaken the test.
- No number may be typed into demo.py. Read them from NUMBERS.md, because a hand-typed value is a
  claim with its provenance removed and it outlives the number it was copied from.
- The page must open from a file:// URL with no server, because it will be shown on a laptop with
  no network.
- Do not delete the old HTML dashboards. This repo keeps superseded artefacts on the record with a
  banner; deleting one loses the evidence that the premise changed.
- If reports/figs/ is empty, build the page skeleton with placeholders and say so — a parallel
  task is generating the figures.

VERIFY: run `make test` (test_claims.py must pass), then `python -m aqaba_chl.demo --write` and
open the output offline. Report what changed, paste the list of numbers the page pulled from
NUMBERS.md, and paste the forbidden-claim patterns test_claims.py checks.
```

# docs — the paper trail

`docs/` is the project's paper trail — the research it started from, the work orders it ran, the
hypotheses it registered before running them, the decisions it will not revisit, and the generated
reliability pages. Nothing here is deleted; superseded material carries a banner and stays.

> **Status:** current — one row per folder, and every folder has its own index
> **Last verified:** 2026-08-17, against `git ls-files docs/`
> **Owns:** which folder a document is in, which of them are generated, and what to open first
> **Does not own:** canonical values ([../NUMBERS.md](../NUMBERS.md)) · derivations
> ([../RESULTS.md](../RESULTS.md)) · the reader-facing summary ([../FINDINGS.md](../FINDINGS.md)) ·
> how to work in this repo ([../CONTRIBUTING.md](../CONTRIBUTING.md))
> **Read when:** you have landed in `docs/` and cannot tell which document is the current one

---

## The folders

| Folder | What lives there | Index |
| --- | --- | --- |
| `research/` | The two round-one deep-research reports, the round-two follow-up that returned **NO-GO** on a skilful 1–4 week chlorophyll forecast, and the peer-reviewed paper this project scores itself against | [research/README.md](research/README.md) |
| `briefs/` | Nine work orders and scoping briefs, including the live one and the claim ledger | [briefs/README.md](briefs/README.md) |
| `preregistrations/` | Six of the eight pre-registrations — criteria fixed, committed and hash-cited before the run | [preregistrations/README.md](preregistrations/README.md) |
| `method/` | How a figure is drawn, what each source *is*, and what was promised against what shipped | [method/README.md](method/README.md) |
| `record/` | The append-only decision log, the findings and rebuild logs, the Gate 1 verdict register, the self-audit | [record/README.md](record/README.md) |
| `findings/` | Two standalone measured findings about somebody else's monitoring record | [findings/README.md](findings/README.md) |
| `qc/` | **GENERATED** — the measurement-reliability pages, one per stream, plus the headline verdict | [qc/README.md](qc/README.md) |
| `scarcity/` | The 23-basin "scarcity sets the sign" study, and the two pre-registrations that belong to it | [scarcity/README.md](scarcity/README.md) |
| `plans/` | The chlorophyll-forecast build plan, retained unrewritten under a **PREMISE CHALLENGED** banner | [plans/README.md](plans/README.md) |
| `archive/` | Completed task folders, the retired per-person handoffs, and the hand-made chlorophyll-era HTML pages | [archive/README.md](archive/README.md) |
| `assets/` | The one figure the Carey et al. conversion embeds | [assets/README.md](assets/README.md) |

One file sits at the `docs/` root and is not in any folder: [mvp-demo.html](mvp-demo.html), the
single-file demo page, which is generated (see below).

---

## Start here

Three documents, in this order, get a stranger to the current state of the project.

| Read | Why |
| --- | --- |
| [briefs/multi-source-foundation-brief.md](briefs/multi-source-foundation-brief.md) §A | The live work order — the one that stopped this being a satellite project. Its own header says **Days 1–3 executed, §8's definition of done is 6 of 7 complete**, last verified 2026-08-09 against `python -m aqaba_chl.sources.inventory` and `python -m aqaba_chl.qc.report`. §A is the handoff status; §B is what remains |
| [research/follow-up/Claude-followup.md](research/follow-up/Claude-followup.md) | The most consequential document in `docs/`. It returns **NO-GO** on a skilful 1–4 week chlorophyll forecast for Aqaba and names the pivot; every later brief and plan is written around that verdict |
| [method/figure-spec.md](method/figure-spec.md) | One row per visual: its claim, its input, its scope, the command that draws it, and the caveat that must travel with it. Read it before putting any figure in front of a person |

Then [mvp-demo.html](mvp-demo.html) if you want the whole argument on one page — 1.28 MB, figures
embedded as base64 data URLs so it opens over `file://` with nothing installed.

---

## Generated — never hand-edit

Three things under `docs/` are written by a command. Editing them by hand is undone by the next
run, and the pages say so in their own headers.

| Path | Written by | Files |
| --- | --- | --- |
| [qc/](qc/README.md) | `python -m aqaba_chl.qc.report --write` — needs the `qc` extra (`pip install -e ".[qc]"`), or it stops part-way with `ModuleNotFoundError: No module named 'ioos_qc'` | 17 pages: one for each of the 15 registered streams, [qc/reliability_summary.md](qc/reliability_summary.md), and [qc/README.md](qc/README.md) — the index is generated too |
| [method/source-inventory.md](method/source-inventory.md) | `python -m aqaba_chl.sources.inventory --write` | 1 |
| [mvp-demo.html](mvp-demo.html) | `python -m aqaba_chl.demo --write` | 1 |

**The rule these pages state about themselves: if a page is wrong, fix the generator.** Not the
markdown. A hand-patched number in a generated page is a number no command prints.

---

## What is in each folder

### `research/` — the research this started from

Two round-one reports, the round-two exchange that overturned the product, and the framework paper.
The round-one ChatGPT report was later found to contain three verifiable factual errors, documented
by the team; the round-one Claude report got the science right but never proposed a product, which
is what the round-two prompts were written to fix.
[research/follow-up/README.md](research/follow-up/README.md) is the gap map and lists the three
points where the two reports flatly contradict each other.
Full list: [research/README.md](research/README.md).

### `briefs/` — work orders and scoping briefs

Nine briefs, of which two are load-bearing today: the foundation brief above, and
[briefs/mvp-demo-brief.md](briefs/mvp-demo-brief.md) — the **claim ledger**, the exact permitted
wording for every claim this project makes, enforced on every tracked markdown file by
`python -m pytest tests/test_claims.py`. [briefs/closing-brief.md](briefs/closing-brief.md) is the
ALIVE / DEAD / OPEN ledger at the end of the exploratory phase.
[briefs/aqaba-forecast-system-brief.md](briefs/aqaba-forecast-system-brief.md) is **superseded** —
its own header says `RESULTS.md` outranks it on every number.
Full list: [briefs/README.md](briefs/README.md).

### `preregistrations/` — criteria fixed before the run

⚠ **There are eight pre-registrations, not six.** Six live in
[preregistrations/](preregistrations/README.md); two more —
[scarcity/mld-nitrate-preregistration.md](scarcity/mld-nitrate-preregistration.md) and
[scarcity/winter-mixing-bloom-preregistration.md](scarcity/winter-mixing-bloom-preregistration.md) —
live with the study they belong to. They meet the same standard: committed alone, hash cited, run
unmodified. The generated archive at
[../deliverables/preregistrations/preregistration_archive.md](../deliverables/preregistrations/preregistration_archive.md)
announces **6 registrations** because it indexes only the `docs/preregistrations/` folder; that is a
generator scope, not a second definition of what counts.

Outcomes, hypotheses and commit hashes: [preregistrations/README.md](preregistrations/README.md).

### `record/` — what was decided, and what was learned

[record/decisions.md](record/decisions.md) is the append-only decision log — 147 KB, the largest
markdown file in `docs/` — holding the non-goals and every abandoned approach. It exists because agents
reset between sessions and will otherwise re-propose dead ideas.
[record/findings-log.md](record/findings-log.md) is the narrative of the six times the team changed
its mind. [record/gate1-new-variables.md](record/gate1-new-variables.md) is the Gate 1 verdict
register for variables G–N, 7 of 7 answered.
[record/systemization-audit.md](record/systemization-audit.md) is the self-audit answering *is this
real software or ad-hoc bash?* — read it knowing it is half-current: its architecture argument
holds, its counts are stale, and its Stage 1 is still unresolved.
Full list: [record/README.md](record/README.md).

### `findings/` — measured findings about other people's records

Two documents that stand alone because they are useful to somebody who will never run this code:
[findings/nmp-fluorometer-discontinuity.md](findings/nmp-fluorometer-discontinuity.md) and
[findings/seagrass-mapping-gap.md](findings/seagrass-mapping-gap.md), the latter addressed to ASEZA.
See [findings/README.md](findings/README.md).

### `scarcity/` — the 23-basin study

Whether "scarcity sets the sign" generalises off this basin, with its results, its classification
rule, its per-product extraction notes and its two pre-registrations. The results document tells the
reader explicitly not to conclude the hypothesis is refuted.
See [scarcity/README.md](scarcity/README.md).

### `plans/` and `archive/`

[plans/](plans/README.md) holds the original chlorophyll-forecast build plan, kept unrewritten under
a PREMISE CHALLENGED banner: the data spine survives, the target variable does not.
[archive/](archive/README.md) holds three things — `2026-08-02/` (the completed scaffold task),
`tasks/` (the retired per-person handoff tree and the three stray `TASK-*` files), and
`chlorophyll-era-pages/` (the hand-made HTML dashboards of the chlorophyll era, which carry a
SUPERSEDED banner and cannot be regenerated).

---

## Where the numbers live

Canonical values live in [../NUMBERS.md](../NUMBERS.md), derivations in
[../RESULTS.md](../RESULTS.md), the reader-facing summary in [../FINDINGS.md](../FINDINGS.md).
**Where a document here disagrees with `NUMBERS.md`, `NUMBERS.md` wins** — it is the only one that
names the command beside every figure.

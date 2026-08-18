# The record

This folder holds the append-only files: what was decided, what was found, what each new variable
cost, and what the repository looks like to an auditor. It exists because **agents and people
reset between sessions.** An approach that was tried and abandoned will be re-proposed —
sincerely, competently, and at full cost — until it is written down somewhere it cannot be
quietly edited away. That is the whole justification for the folder, and it is stated at the top
of [`decisions.md`](decisions.md) itself.

The rule for every file here: **newest at the bottom, never edit or delete an entry.** A reversal
is a new dated entry that references the old one. The struck-through mistakes are kept on purpose
— [`findings-log.md`](findings-log.md) keeps a retraction that was itself retracted, because the
shape of the mistake was worth more than a clean log.

| File | What it is | Status |
| --- | --- | --- |
| [decisions.md](decisions.md) | The append-only decision log, and the largest markdown file in `docs/`. Holds the non-goals and every abandoned approach, each with the reason it was abandoned. Read it before proposing anything that sounds obvious | current |
| [findings-log.md](findings-log.md) | The narrative of what was learned, organised around the six times the team changed its mind — including a permutation test killing the project's own headline (Aqaba p 0.0035 → 0.115) | current |
| [rebuild-log.md](rebuild-log.md) | One entry per variable, answering a single question: what did this need that nothing before it anticipated? Written up as the evidence behind the fixed-price / not-fixed-price commercial split | current |
| [gate1-new-variables.md](gate1-new-variables.md) | The Gate 1 verdict register for variables G–N, **7 of 7 answered as of 2026-08-09**, each with a named mechanism for why it passed or failed. The rule at the top is that nothing below Gate 1 may be built until its Gate 1 reports | current |
| [systemization-audit.md](systemization-audit.md) | The self-audit answering "is this real software or ad-hoc bash?". Its architecture argument holds and its Stage 1 reproducibility gap is still open, but the module and test counts in its §1 table are from 2026-08-07 and the package has grown well past them | partly superseded — read the argument, not the counts |

**How this differs from the other folders.** [`../preregistrations/`](../preregistrations/)
records what was predicted before a run; this folder records what was decided and what came back.
[`../findings/`](../findings/) holds two standalone findings written for outside audiences.
[`../method/`](../method/) holds the specs and inventories that say how something is made.

Canonical values live in [`../../NUMBERS.md`](../../NUMBERS.md) and derivations in
[`../../RESULTS.md`](../../RESULTS.md). Where a log entry disagrees with NUMBERS.md, NUMBERS.md
wins — it is the only one that names the command that prints the figure.

# Briefs and work orders

Every variable this project attempted was scoped in writing first: what the question is, what
would count as an answer, what would kill it, and what may not be claimed if it dies. That is
what a brief is. They are kept as a folder of their own because a brief is an **instruction with
an expiry date** — once the work has run, the brief is history and the result outranks it. None
is deleted; the superseded premise stays on the record.

Status column: **current** — still the live instruction · **historical** — the work it ordered has
run, and the outcome lives elsewhere · **superseded** — the document is contradicted by a later
one and says so itself.

| File | What it is | Status |
| --- | --- | --- |
| [multi-source-foundation-brief.md](multi-source-foundation-brief.md) | The live work order that turned this from a satellite project into a multi-source measurement layer, with satellite as one input among a dozen. §A/§B are the handoff status: Days 1–3 executed, §8's definition of done **6 of 7 complete**, last verified 2026-08-09 | **current — start here** |
| [mvp-demo-brief.md](mvp-demo-brief.md) | The demonstration narrative and the claim ledger: the exact permitted wording for every claim, and the handful that would be actively damaging said wrong. §3 is what [`tests/test_claims.py`](../../tests/test_claims.py) enforces mechanically over every tracked Markdown file | current |
| [variable-agnostic-scoping.md](variable-agnostic-scoping.md) | Asks whether the measurement-reliability pipeline transfers off chlorophyll, and draws the Layer 1 (diagnostic, runs anywhere) / Layer 2 (needs ground truth) split the commercial case rests on | current |
| [light-and-temperature-brief.md](light-and-temperature-brief.md) | Scoping brief for underwater light (MODIS Kd) and 100 m Landsat sea temperature, written after the Aqaba Marine Reserve's UNESCO inscription on 25 July 2026. Both variables have since been gated and answered | historical |
| [three-new-variables-brief.md](three-new-variables-brief.md) | Scoping brief for variables C (oil and surface films), D (coastal construction) and E (floods), including the hyperpycnal-flow argument that reframed the earlier water-clarity failure. All three were then registered and run — see [../preregistrations/three-variables-preregistration.md](../preregistrations/three-variables-preregistration.md) | historical |
| [benthic-change-brief.md](benthic-change-brief.md) | Scoping brief for Variable F, the last untested variable, arguing that the spatial excess previously recorded as turbidity contamination is actually the seafloor. Registered as [../preregistrations/benthic-preregistration.md](../preregistrations/benthic-preregistration.md) and run the same day | historical |
| [scarcity-hypothesis-workorder.md](scarcity-hypothesis-workorder.md) | Work order for testing "scarcity sets the sign" across 23 basins. It shipped with its basin bounding-box table deliberately blank as a MUST-FILL-IN gate. The rule scored **14 of 22** against the latitude rule's 18 of 23 — worse than the hypothesis it was built to replace ([../scarcity/](../scarcity/)) | historical |
| [closing-brief.md](closing-brief.md) | Not a build document but a settlement document: the ALIVE / DEAD / OPEN ledger at the end of the exploratory phase, and §5's standing method rules. Several of its figures have since been superseded by regenerated ones | historical, partly superseded |
| [aqaba-forecast-system-brief.md](aqaba-forecast-system-brief.md) | The original build brief for a phytoplankton forecasting system. Its own §0 now says [`RESULTS.md`](../../RESULTS.md) outranks it on every number, and several §2 figures are marked `[superseded]` in place | **superseded** |

## The rule every brief opens with

Each one repeats the same instruction in its §0: **`RESULTS.md` is canonical, and nothing in a
brief overrides a number that a command prints.** Where a brief and
[`../../NUMBERS.md`](../../NUMBERS.md) disagree, NUMBERS.md wins — it is the only document that
names the command beside the figure.

The method rules the briefs inherit — score against day-of-year climatology, block by year,
register the search before running it, treat a null as an indictment of the implementation as
well as the hypothesis — are set out in `closing-brief.md` §5 and enforced through
[`../preregistrations/`](../preregistrations/) and [`../record/decisions.md`](../record/decisions.md).

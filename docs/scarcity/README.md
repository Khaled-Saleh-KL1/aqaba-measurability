# Scarcity — the 23-basin cross-region study

"Scarcity" is a working name, and it says nothing to a stranger. This is what it means.

**The question.** Does *nutrient scarcity*, rather than *latitude*, set the sign of the
chlorophyll–temperature relationship in a basin? The project's own latitude-gradient headline had
just failed a permutation test — Aqaba moved from **p = 0.0035 to p = 0.115** once the month-search
was rebuilt inside 2,000 shuffles ([`../record/findings-log.md`](../record/findings-log.md) §2.5).
This study is the replacement hypothesis, tested across **23 basins** on 2026-08-05.

**The answer, first.** The replacement scored **worse than the thing it was built to replace.**

| | |
| --- | --- |
| Scarcity rule | **14 of 22** correct, Fisher exact **p = 0.051** |
| Latitude rule | **18 of 23** correct |
| Where the two disagree | latitude wins **3 for 3** |
| Falsification criterion 2 | **met** — `\|r\|` is unrelated to `mld_lever`, Spearman **+0.073**, p = **0.773** |
| Why | rule 1 absorbs 16 of 23 basins before the mechanism is consulted, and all 8 of its errors are false positives |

⚠ **The results document instructs the reader not to conclude that the hypothesis is refuted.**
Two of its three falsification criteria remain unevaluable or untested, five of 23 `r` values are
sign-only, and the study is marked **interim**: four of the six work-order tests still cannot run.
A rule that loses is not a mechanism that is absent.

## The five files

| File | What it holds |
| --- | --- |
| [`results.md`](results.md) | The outcome above, the 2×2 sign test, the sanity checks, and the variants that were tried rather than only the one that scored best. |
| [`classification_rule.md`](classification_rule.md) | Exactly which rule was applied, to what, and when — with a **blindness disclosure up front**: §4 asked that the rule be applied without seeing the correlation signs, and that was not fully achievable, because the work order itself publishes 18 of the 23 `r` values before any code ran. What was preserved instead is stated in the same paragraph. |
| [`extraction_notes.md`](extraction_notes.md) | Per-product extraction notes — WOA23, GLORYS12V1, ETOPO, MERRA-2 — written specifically to say where the numbers are weak, "since the results document is written to suppress that skepticism". Read it before trusting any number in `results.md`. |
| [`mld-nitrate-preregistration.md`](mld-nitrate-preregistration.md) | Committed alone as `23d9dc1` before the analysis existed. **The link HELD**: Spearman **+0.882**, p = **1.4 × 10⁻⁵**, 95% CI **[+0.675, +0.960]**, leave-one-year-out skill **+0.610**, n = **15** winters, 2004–2018. Derivation in [`../../RESULTS.md`](../../RESULTS.md) §2.10. |
| [`winter-mixing-bloom-preregistration.md`](winter-mixing-bloom-preregistration.md) | Ran **unmodified** on the full 509-cast record and returned **NULL**: Spearman **+0.014** (p = 0.96), leave-one-year-out skill **−0.211**. Registered in advance: at this n the honest statement is *underpowered*, not *no relationship*. That null is what relocated the search to nitrate. |

### Two of these are pre-registrations

`mld-nitrate-preregistration.md` and `winter-mixing-bloom-preregistration.md` are pre-registrations
by the same standard as the six in [`../preregistrations/`](../preregistrations/): committed alone,
hash cited, run unmodified. They live here because they belong to this study. **There are eight in
total**, not the six that the generated index at
[`../../deliverables/preregistrations/preregistration_archive.md`](../../deliverables/preregistrations/preregistration_archive.md)
counts.

## Where this came from, and where it goes

The work order that commissioned the study is
[`../briefs/scarcity-hypothesis-workorder.md`](../briefs/scarcity-hypothesis-workorder.md). It
shipped with its basin list deliberately left blank — *"BASIN LIST — MUST BE FILLED IN BEFORE
STARTING"*, with the instruction to copy the bounding boxes verbatim from the code that produced
the correlation values rather than redraw them. That gate is why the boxes are traceable.

Full derivations: [`../../RESULTS.md`](../../RESULTS.md) §2.10. Canonical values:
[`../../NUMBERS.md`](../../NUMBERS.md).

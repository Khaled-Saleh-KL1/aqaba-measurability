# ⚠ SUPERSEDED — chlorophyll era — kept on the record, not current

> **Do not quote a number out of this folder.** Nothing here has a producing command and nothing
> here can be regenerated. Two of the three files predate a correction that the surviving markdown
> already carries, so they still show figures the project has retired. They are kept because the
> record stays: a project that deletes what it got wrong has destroyed the only evidence that it
> checks itself.
>
> Read [`../README.md`](../README.md) for what this folder was part of, and the repo-root
> `RESULTS.md` and `NUMBERS.md` for what the project concluded and which numbers are canonical.

## The three files, and why each is behind the banner

### `aqaba_analysis.html`

The styled sibling of [`../aqaba_analysis.md`](../aqaba_analysis.md). Last touched in commit
`27cf8a9` (2026-08-05); the markdown was revised in `0e40afa` (2026-08-06) *specifically to retire
the headline*. **This page therefore predates the retraction** and still contains a live `−11.4`
that the markdown corrects at its line 40.

The retired claim was that within-year weekly skill was −11.4 %, "worse than simply quoting
climatology". That figure had no reproducible source and its sign was an artefact of an estimator
that copies the predictor forward unshrunk. The correct figure is **≈ 0.00** — say **no useful
weekly skill**, and never "worse than nothing". `NUMBERS.md` records the correction in its
retired-values table.

### `cross_region_analysis.html`

The styled sibling of [`../cross_region_analysis.md`](../cross_region_analysis.md). Hand-made, no
producing command, chlorophyll era.

⚠ The latitude gradient it presents was later killed by this project's own permutation test: with
the month search rebuilt inside 2,000 shuffles, Aqaba went from p 0.0035 to p 0.115, and only Peru
and Egypt survived. See [`../../docs/record/findings-log.md`](../../docs/record/findings-log.md)
§2.5. The page shows the result before that test was run.

### `aqaba_analysis_handverified.md`

The earlier hand-verified draft: 114 findings, of which 23 were put through adversarial
verification — 14 survived, 9 refuted. Superseded by [`../aqaba_analysis.md`](../aqaba_analysis.md),
which says so itself at its line 283: its April headline is superseded by that document's §1.

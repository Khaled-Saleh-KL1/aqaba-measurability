# `models/`

This folder is for fitted model artefacts and is gitignored ([`.gitignore:36`](../.gitignore) is
`models/**`, with `!models/.gitkeep` holding the directory open).

It is empty today, and that is accurate rather than incomplete. The shipped nowcast is a
**shrunk-persistence estimator computed from the gridded store at scoring time**, not a serialised
model — there is nothing to save. See [../deliverables/nowcast](../deliverables/nowcast) for what
it produces and [../NUMBERS.md](../NUMBERS.md) §1b for the paired comparison against copying
yesterday forward. The quantile model and CRPS scoring sit behind the `model` extra in
[../pyproject.toml](../pyproject.toml), which was never built.

# Method

Three files that say **how** something is made rather than what it found: what each visual claims
and which command draws it, what every external data source is and what its licence permits, and
what turns a capability into an artefact a person can open. They are separated from the briefs
because a brief is an instruction that expires when the work is done, while these are consulted
every time a figure is drawn or a source is quoted.

| File | What it is | Status |
| --- | --- | --- |
| [figure-spec.md](figure-spec.md) | One row per visual: its claim, its input, its scope tag, the command that draws it, and the caveat that must travel with it. ⚠ Its header still says **all seven render as of 2026-08-10** (`python -m aqaba_chl.figures --all`, exit 0), which is stale: `f8_harmonisation.py` landed the same day, so there are eight modules, `f1`–`f8` (`git ls-files 'aqaba_chl/figures/f*.py'`), and the spec's own Tier 2 section carries F8, marked BUILT 2026-08-10. It warns that every input is gitignored and that `matplotlib` lives in the `app` extra, not in `make install` | current |
| [source-inventory.md](source-inventory.md) | Catalogue of every stream this project ingests but did not measure — licence, access route, in-box span and count. **11 usable · 1 empty · 2 blocked · 0 errored** of 14 probed. Every count is *in-box*, and no row is a Jordanian figure | ⚠ **generated** |
| [deliverables-checklist.md](deliverables-checklist.md) | The fifteen-capability-to-fifteen-artefact checklist, and the rule that a capability is not a deliverable. Its 2026-08-09 audit banner records that 29 of 31 headline numbers were command-backed while only one named artefact file was on disk | current, with a stale banner — `deliverables/` now holds 29 artefact files, committed 2026-08-10 with the nowcast validation regenerated 2026-08-17, plus its own index |

## ⚠ source-inventory.md is generated — do not hand-edit it

It is written by:

```
python -m aqaba_chl.sources.inventory --write
```

Its own header says so: *"generated — do not hand-edit; fix the probe and re-run"*. An edit here
survives exactly until the next run and then disappears without a diff anyone will read. **If a
row is wrong, the probe is wrong** — fix `aqaba_chl/sources/` and regenerate. The same rule
governs [`../qc/`](../qc/), which is written by `python -m aqaba_chl.qc.report --write` — that one
needs the `qc` extra (`pip install -e ".[qc]"`) or it stops part-way with
`ModuleNotFoundError: No module named 'ioos_qc'`.

The other two files in this folder are hand-written and may be edited normally.

---

Canonical values and the command that prints each one: [`../../NUMBERS.md`](../../NUMBERS.md).
Derivations: [`../../RESULTS.md`](../../RESULTS.md). What each source *means* for a variable is a
Gate 1 verdict, not an inventory row — see [`../record/gate1-new-variables.md`](../record/gate1-new-variables.md).

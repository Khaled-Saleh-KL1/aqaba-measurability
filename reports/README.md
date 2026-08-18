# `reports/` — the chlorophyll-forecast era, closed

**None of the twelve files in this folder has a producing command** — twelve is everything at this
level except this index, which is why `git ls-files reports/ | grep -c '^reports/[^/]*$'` returns 13. There is no writer anywhere in
`aqaba_chl/`, `scripts/` or the `Makefile` that targets `reports/`. Grepping the package for every
filename here returns only modules that *cite* these reports in their docstrings —
`aqaba_chl/regions.py:8`, `aqaba_chl/basins/battery.py:3`, `aqaba_chl/basins/regimes_v2.py:5`,
`aqaba_chl/insitu/nmp.py:7` and others. The one module that writes a file named
`basin_covariates.csv` (`aqaba_chl/scarcity/build.py`) writes it to `data/processed/`, not here.
Everything in this folder was typed by a person.

## The era split — this folder is not `deliverables/`

|  | `reports/` | [`../deliverables/`](../deliverables/README.md) |
| --- | --- | --- |
| Written | 2026-08-03 → 2026-08-06 | committed 2026-08-10; the nowcast validation regenerated 2026-08-17 |
| How | by hand — free-form narrative, field notes, a letter template | by command, header contract enforced in code |
| Subject | *what suppresses phytoplankton* | *what can and cannot be measured over this water* |
| Regenerable | no | yes, every file |

They are **not** redundant and neither supersedes the other wholesale: this folder holds the
investigation, `deliverables/` holds the instrument. **If you are here to see the current work, go
to [`../deliverables/`](../deliverables/README.md).** If you are here to see how the project talked
itself out of its own headline, stay.

## What is here

| File | What it is | Headline |
| --- | --- | --- |
| [`aqaba_analysis.md`](aqaba_analysis.md) | the founding analysis of what suppresses phytoplankton | "86 % of the covariance sits in 13 annual means." Apr–Jun pooled r = −0.366, between-year −0.683, within-year −0.073 (not significant). Provenance line: 114 findings · 94 adversarially verified · 47 survived, 47 refuted. ⚠ Carries its own in-place "Corrected 2026-08-06" note at line 40 retiring the −11.4 % weekly-skill headline; the correct figure is ≈ 0.00 |
| [`cross_region_analysis.md`](cross_region_analysis.md) | does the Aqaba finding hold in eleven other basins | "Five regions reach p < 0.005 between years. Not one has a within-year correlation above \|0.22\|." The discovery is that the sign flips with latitude — Peru −0.950 to Norway Lofoten +0.646 |
| [`c1_data_inventory.md`](c1_data_inventory.md) | catalogue of the 481 MB acquired into `data/raw/` | "The Israel NMP public archive is frozen at 2018-12-31", verified three ways. 510 CTD casts, 58 files, 322 MB, 1,555,920 scan records |
| [`c1_nmp_access.md`](c1_nmp_access.md) | how the NMP archive was reached past a Cloudflare block | its own update box retracts three of its findings in place. Line 51 records the NMP licence as "Free use; acknowledgement required — confirmed, quoted"; the repo-root `DATA-LICENSE.md` carries the terms for every source |
| [`c1_jordan_mss_request.md`](c1_jordan_mss_request.md) | a data-request letter to the Marine Science Station, Aqaba | ⚠ **DRAFTED, NOT SENT.** *Sent on* / *Replied on* / *Outcome* are still *(fill in)*. It is a to-do, not an output |
| [`basin_covariates.csv`](basin_covariates.csv) (v1, 23 × 26) and [`basin_covariates_v2.csv`](basin_covariates_v2.csv) (23 × 35) | per-basin covariates under classification rules v1 and v2 | ⚠ v1 is superseded by v2 — `rule_v1_v2_comparison.md` documents four outright misclassifications — but it is **not** archived, because `aqaba_chl/basins/heatwaves.py:55` reads it at this exact path |
| [`extraction_notes.md`](extraction_notes.md) | every judgement call behind v1 | opens with an unusual disclosure: "The author of this extraction is NOT blind to the chlorophyll–SST correlation signs." |
| [`rule_amendment_v2_2026-08-05.md`](rule_amendment_v2_2026-08-05.md) | the rule change, written **before** it was run | "No correlation values were consulted in deciding this revision." The diagnosis: v1 clause 1 was an inversion |
| [`rule_v1_v2_comparison.md`](rule_v1_v2_comparison.md) | v1 against v2, basin by basin | v2 leaves 22 basins in the statistics, 21 of them with a directional prediction — 16 negative, 5 positive |
| [`occci_headline_2026-08-06.md`](occci_headline_2026-08-06.md) | the headline re-tested on 29 seasons of ESA OC-CCI | n = 599, r = 0.751 in log10 space, p = 1.2e-109; only 194 of 1,204 cells (16.1%) survive as clean open water |
| [`subsurface_reconstruction_2026-08-06.md`](subsurface_reconstruction_2026-08-06.md) | can surface data locate the deep chlorophyll maximum | DCM depth skill against climatology +0.097, p = 0.0025 — "the first thing in this project that beats a day-of-year climatology on held-out years" — but "Is not a product": R² = 0.195, RMSE 27 m against a target spanning 50–150 m |
| [`figs/`](figs/README.md) | the eight figures | generated, gitignored, not committed — see its own README |
| [`archive/`](archive/README.md) | three superseded files | ⚠ two of them still show retired numbers — see its own README before quoting anything from it |

## A note on three files that never existed

The root `README.md` and `CONTRIBUTING.md` both used to describe the contents of this folder as
`g1_pixel_census.md`, `c3_validation.md` and `d3_forecast_skill.md`.
`git log --all -- reports/g1_pixel_census.md` returns nothing: those three files have never existed
on any ref, in any commit. Both citations are corrected in this change.

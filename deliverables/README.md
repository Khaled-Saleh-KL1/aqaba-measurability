# `deliverables/` — the artefacts, and the contract they cannot ship without

**Start here.** This is the current era of the project: 29 artefact files, committed 2026-08-10 —
`nowcast/nowcast_validation.md` was regenerated on 2026-08-17 after the gridded store moved — every
one of them written by a command you can re-run, plus this index, which is why
`git ls-files deliverables/` returns 30.

## The contract

Every markdown file in this folder is emitted by
[`aqaba_chl/deliverables/__init__.py`](../aqaba_chl/deliverables/__init__.py)`::write()`, and that
function **raises rather than emit an artefact missing any of four header fields**:

| Field | What it is | What happens if it is missing or vague |
| --- | --- | --- |
| `command` | the exact command that regenerates *this* file | `ValueError` |
| `scope` | one of `RESERVE`, `CORRIDOR`, `BOX`, `GULF`, or an explicit footprint with numbers in it | `ValueError` — a vague word is refused |
| `tier` | provenance: ORIGINATE · INGEST+ADD · SERVE-AS-CONTEXT | `ValueError` |
| `fitness` | fit **for what**, and not fit for what | `ValueError` — the check demands the word *for*, so an adjective cannot satisfy it |

That is why every `.md` here opens with the same block and closes with the same sentence:
*"Every figure above comes from that command; none is typed in here."* The rule exists because a
clean flag table was once read as a statement of fitness, and because a pixel count computed over a
box thirty times too large was published with no scope on it. An artefact travels out of context;
it carries its own provenance or it carries none. The rule it enforces is written out in
[`docs/method/deliverables-checklist.md`](../docs/method/deliverables-checklist.md) §0.

The same discipline applies to images: `aqaba_chl/figures/_style.py::finish()` raises rather than
draw a figure without its scope tag, caveat and generating command stamped onto it.

`reports/` is the **other** era — hand-written, chlorophyll-forecast, closed, and not a single file
in it has a producing command. See [`../reports/README.md`](../reports/README.md).

## What is here

| Folder | What it measures | Headline | Command |
| --- | --- | --- | --- |
| [`biodiversity/`](biodiversity/inventory_note.md) | how many marine species are on record in the northern gulf | between 1,057 and 1,629 marine species over the north stretch — a bracket, not a count, over the same 39,930 records | `python -m aqaba_chl.deliverables.biodiversity --write` |
| [`clarity/`](clarity/clarity_trend.md) | water clarity from 1,194 hand-read Secchi depths, 2004–2018 | the record is a sawtooth; pooled fit +0.066 m/yr; era means 24.22 m vs 24.21 m, 0.01 m apart in fifteen years | `python -m aqaba_chl.deliverables.clarity --write` |
| [`coastal/`](coastal/coastal_report.md) | land converted along the coast, 1984–2026, Landsat | 1.051 km² converted against a 0.134 km² flip-flop floor = 7.9×; and a spatial-control design needs 33.00 km of coast where Jordan has 29.21 km | `python -m aqaba_chl.deliverables.coastal --write` |
| [`dhw/`](dhw/dhw_validation.md) | whether our Degree Heating Weeks agree with NOAA's | −0.049 °C-weeks, CI [−0.052, −0.047], over 15,096 matched days | `python -m aqaba_chl.deliverables.dhw --write` |
| [`diagnostic/`](diagnostic/measurability_report.md) | the five monitoring questions a satellite cannot answer over this water, each with a mechanism | ⚠ self-declared assembly artefact — `measurability_report.md:15-16` says every figure is quoted from `NUMBERS.md` and its own command, and nothing is computed there | `python -m aqaba_chl.deliverables.measurability --write` |
| [`discharge/`](discharge/discharge_baseline.md) | a **proposed** desalination-discharge monitoring design | "Status: PROPOSED. Nothing here has been measured." | `python -m aqaba_chl.deliverables.discharge --write` |
| [`findings/`](findings/secchi_discontinuity.md) | a letter to the partner programme about a break in **their** series | reset at the 2011 observer boundary −1.97 m, 95% CI [−3.13, −0.78] | `python -m aqaba_chl.deliverables.secchi_discontinuity --write` |
| [`flux/`](flux/flux_note.md) | monthly air–sea heat budget over the Aqaba box, ERA5, 2002–2018, 149,016 hourly steps | May +22.9 W/m², December −58.1 W/m², annual mean −12.1 W/m²; the fitness verdict overrides the clean QC table, because every ERA5 cell over this water is part land | `python -m aqaba_chl.deliverables.flux --write` |
| [`harmonisation/`](harmonisation/harmonisation_note.md) | the additive offsets that put the Landsat thermal archive on one scale | ETM+ − TIRS = −0.799 K [−1.050, −0.558]; L8 − L9 = +0.239 K; 71% of the archive predates TIRS; exceedance 37.1% harmonised against 21.2% uncorrected | `python -m aqaba_chl.thermal.harmonisation --write` |
| [`mhw/`](mhw/mhw_report.md) | marine heatwaves, split into NOAA's "when" and this project's "where" | 104 events, 2,296 MHW days, longest 203 d, most intense 3.70 K | `python -m aqaba_chl.deliverables.mhw --write` |
| [`nowcast/`](nowcast/nowcast_validation.md) | whether a chlorophyll nowcast beats day-of-year climatology | 2,713 scored days at each of leads 1–7; shrunk skill +0.270 at lead 1 falling to +0.085 at lead 7, against +0.053 → −0.270 copied forward; interval coverage 77.8% at a nominal 80% | `python -m aqaba_chl.deliverables.nowcast --write` |
| [`preregistrations/`](preregistrations/preregistration_archive.md) | the audit trail of what was predicted before each run | — | `python -m aqaba_chl.deliverables.preregistrations --write` |
| [`record/`](record/silent-failures.md) | the catalogue of data that was finite, plausible and wrong | 22 documented silent failures; 19 of 22 reach live repo code; 4 of the 22 were found inside this project's own QC layer | `python -m aqaba_chl.qc.record --write` |
| [`salinity/`](salinity/salinity_note.md) | depth-resolved salinity from CTD casts | 195 salinity-bearing casts of the 509 in the record, 4 stations, 2004–2018, 211,358 depth-binned salinity samples, depth reaching 863 m | `python -m aqaba_chl.deliverables.salinity --write` |
| [`scorecard/`](scorecard/nine_priorities.md) | Jordan's nine stated monitoring priorities, scored | 3 delivered · 1 chronology · 5 closed with a measured mechanism — two of those five are physical, not technical | `python -m aqaba_chl.deliverables.scorecard --write` |
| [`sst/`](sst/sst_report.md) | Landsat sea temperature at 100 m | 1,452 usable scenes, 1984-04-15 → 2026-07-24; absolute accuracy 1.386 K (n = 18 pairs from 12 independent casts) against per-pixel spatial noise of 0.112 K; 2012 has no usable scene and is left empty | `python -m aqaba_chl.deliverables.sst --write` |
| [`tides/`](tides/tide_covariate_note.md) | modelled tide height at every satellite overpass | 3,372 acquisitions, 2013-04-08 → 2026-08-06, range −0.48 to +0.55 m. "It is not a measurement. 100% of these values are extrapolated" — from an EOT20 cell 11.1 km away | `python -m aqaba_chl.deliverables.tides --write` |

## Known defects — read this before you quote a CSV

Publishing this list is the point of the folder. None of it is fixed as of 2026-08-10.

1. **`nowcast/nowcast_skill_by_lead.csv` contains no skill.** `nowcast.py:95` writes
   `groupby("lead_days").size()` — row counts, 2,713 per lead. The skill values that give the file
   its name exist only in the markdown, and the CSV is indexed 0–7 while the markdown table runs
   leads 1–7.
2. **Three artefacts hard-code numbers their own footer promises are computed.** `SKILL_B` and
   `COPIED` are module constants at `nowcast.py:33-34`; the −0.811 K cross-sensor step is written
   into the prose at `sst.py:11`, `sst.py:72` and `dhw.py:65`; the exceedance pair
   "21.1% uncorrected against 37.8% harmonised" is written into the prose at `sst.py:75` and
   `mhw.py:77`. The harmonisation deliverable computes those same quantities live and prints
   −0.799 K and 37.1% against 21.2%, so `sst/sst_report.md`'s "16.7 pp gap" and
   `harmonisation/harmonisation_note.md`'s "+15.9 percentage points" cannot both be right. Prefer
   the harmonisation numbers: they are the ones a command printed on the run that wrote them.
3. **`harmonisation/` is the one deliverable that bypasses `deliverables.write()`.** It does its own
   `write_text` (`aqaba_chl/thermal/harmonisation.py:212`), so it carries no `Fitness:` field and no
   `Status: GENERATED` line. It is the exception that shows what the contract is for.
4. **Several `*_series.csv` files are the markdown table dumped to CSV, not a series.**
   `dhw/dhw_series.csv` is three rows of prose-shaped values. The genuinely tabular ones are
   `tides/overpass_tide.csv` (3,372 rows), `salinity/salinity_series.csv` (864),
   `mhw/mhw_events.csv` (104), `clarity/secchi_series.csv` (15) and
   `flux/flux_climatology.csv` (12).

## Where the numbers are settled

⚠ **The nowcast row's skill figures are the published 24-year values.** Commit `a324393` ran the
gridded store forward to the record's edge, so the same command today prints +0.266 at lead 1 and
+0.083 at lead 7 instead of +0.270 and +0.085. The conclusion is unchanged — positive at every
lead, no interval touching zero — and both columns are set out in [`../NUMBERS.md`](../NUMBERS.md)
§1 under *THE STORE HAS MOVED UNDER THESE FIGURES*.

[`../NUMBERS.md`](../NUMBERS.md) is the canonical value table and the record of what was retired.
[`../RESULTS.md`](../RESULTS.md) is what the project concluded. Where an artefact here and
`NUMBERS.md` disagree, `NUMBERS.md` records which one won and why.

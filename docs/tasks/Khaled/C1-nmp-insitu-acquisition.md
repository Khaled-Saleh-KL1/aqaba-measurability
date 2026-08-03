# TASK — C1 · Acquire and parse the Israel NMP in-situ record

> Cut from: [aqaba-chl-forecast](../../plans/aqaba-chl-forecast.md) §C (provenance — this file stands alone)
> Assignee: Dev C · Priority: **urgent — start immediately, no dependencies** · Created: 2026-08-02
> Done when: `data/processed/nmp_insitu.parquet` holds a tidy long-format table (`datetime, station, lat, lon, depth_m, variable, value, units, source_file`) covering the NMP chlorophyll record, **or** `reports/c1_nmp_access.md` documents precisely why it could not be obtained.

**Never:** silently drop rows you could not parse. Every unparsed line is counted and a sample is written to the report. A validation dataset that quietly lost half its records produces confident, wrong validation statistics — which is worse than having none.

## Context — why this exists

This is the **only independent ground truth in the project.** Everything else is satellite data, and if we train on satellite chlorophyll and validate on satellite chlorophyll we have validated nothing about reality — we have only shown a model can reproduce another model's output.

The Israel National Monitoring Program at the Gulf of Eilat (`iui-eilat.huji.ac.il`) reportedly publishes a long-term in-situ record — CTD, nutrients, chlorophyll, *Synechococcus* counts, meteorology — as downloadable text ([Claude:95](../../Claude-deep-research.md#L95)). ⚠ **That claim is unverified.** It came from a research report, not from anyone opening the site. Your first hour either confirms it or kills it.

Jordan's Marine Science Station "Station A" is the other candidate, but is described as available only on request ([ChatGPT:72](../../ChatGPT-deep-research.md#L72)) — treat it as a secondary, slow path.

**This task is allowed to fail.** A clear, fast "the data is not obtainable, here is what I tried and who to email" is a genuine deliverable — it changes what Dev D can claim about the model and it changes what goes on the dashboard.

## Exactly what to do

1. **Timebox the access question to 60 minutes.** Open `iui-eilat.huji.ac.il`, find the NMP data portal, and establish: what variables, what depths, what date range, what file format, what licence, and whether there is an API or only manual download. Write these into `reports/c1_nmp_access.md` **as you go**, not at the end.

2. **If it is downloadable:** pull the full chlorophyll record plus temperature, salinity, nitrate, phosphate and *Synechococcus* counts if present. Store raw files untouched under `data/raw/nmp/` — never edit a raw file; all repair happens in the parser.

3. **Write `aqaba_chl/insitu/nmp.py`** with `load_nmp(raw_dir) -> pd.DataFrame` producing the tidy long format above. Expect the mess: fixed-width columns, inconsistent headers between years, `-999` sentinels, Hebrew or mixed encodings (try `utf-8`, then `cp1255`, then `latin-1`), and depth in a column that changes name across decades. **Count and report every failure mode**; do not let a bare `except: pass` anywhere near this file.

4. **Record the station geometry.** Get the station coordinates from the portal metadata, not from a guess — Dev C's next task (`C2`) matches satellite pixels to these coordinates and a 2 km coordinate error is a wholly different pixel in a basin this narrow. Record them in `aqaba_chl/config.py` as `NMP_STATIONS`.

5. **Note the measurement method.** Is chlorophyll fluorometric or HPLC, and at what depths? Satellites see only the first optical depth — on the order of tens of metres in water this clear — while the summer deep chlorophyll maximum sits near 80 m. `C3` needs to know which depths are comparable at all, so record depth availability explicitly.

6. **Write `tests/test_nmp.py`** against two or three real raw files committed as small fixtures under `tests/fixtures/nmp/` (a few hundred lines each, not the full record).

7. **Start the Jordan Station A request in parallel**, on day one, since it is slow: identify the contact at the Marine Science Station / University of Jordan and send the request. Record who was contacted and when in the report. Even if it never arrives, the attempt is documented.

8. Commit on `feat/C1-nmp`, and post the record's date range and variable list to team chat — Dev D needs to know how much validation data exists before deciding what to claim.

## Definition of done

- [ ] `reports/c1_nmp_access.md` documents variables, depths, date range, format, licence, and access method — **written even if acquisition succeeded**
- [ ] Either `data/processed/nmp_insitu.parquet` exists, or the report states precisely what blocked it and who was contacted
- [ ] Raw files preserved unmodified under `data/raw/nmp/`
- [ ] Parser reports counts of parsed vs unparsed rows, with a sample of failures
- [ ] `NMP_STATIONS` coordinates in `config.py` sourced from portal metadata, not estimated
- [ ] Chlorophyll measurement method and depth coverage recorded
- [ ] `pytest tests/test_nmp.py` passes against committed raw fixtures
- [ ] Jordan Station A request sent and logged

## 🤖 Prompt for your AI

Paste this to your agent as-is:

```text
You are working in the repo Ocean_Hakathon_The_Core on branch feat/C1-nmp.
Read aqaba_chl/config.py first. This task has no code dependencies — start immediately.

GOAL: acquire the Israel National Monitoring Program (NMP) in-situ record for the Gulf of
Eilat/Aqaba from iui-eilat.huji.ac.il, write a parser producing a tidy long-format table,
and document the dataset's real properties.

CONTEXT: see docs/plans/aqaba-chl-forecast.md. We are building a satellite-based
chlorophyll forecasting service. This NMP record is the ONLY independent ground truth in
the entire project — everything else is satellite data, and validating satellite-trained
models against satellite data proves nothing about reality. A research report claims this
dataset is publicly downloadable as text files (CTD, nutrients, chlorophyll,
Synechococcus counts), but that claim is UNVERIFIED — nobody on the team has opened the
site. Confirming or killing it is the first hour's work. This task is allowed to fail:
a fast, clear "not obtainable, here is what I tried and who I emailed" is a real
deliverable that changes what the team can claim.

DO:
1. Timebox the access investigation to about 60 minutes. Establish and write into
   reports/c1_nmp_access.md AS YOU GO (not at the end): available variables, sampling
   depths, station coordinates, date range, file formats, licence/citation terms, and
   whether an API exists or only manual download.
2. If downloadable, retrieve the chlorophyll record plus temperature, salinity, nitrate,
   phosphate and Synechococcus counts where present. Store raw files UNMODIFIED under
   data/raw/nmp/.
3. Write aqaba_chl/insitu/nmp.py with load_nmp(raw_dir) -> pandas DataFrame in tidy long
   format with columns: datetime, station, lat, lon, depth_m, variable, value, units,
   source_file. Expect messy real-world data: fixed-width columns, headers that change
   between years, -999 style sentinels, mixed encodings (try utf-8, then cp1255, then
   latin-1), and depth columns renamed across decades. Count every parse failure and
   include a sample of failing lines in the report.
4. Record the true station coordinates from the portal metadata into config.py as
   NMP_STATIONS. Do not estimate them: a downstream task matches satellite pixels to
   these coordinates and in a basin 5-25 km wide a 2 km coordinate error selects an
   entirely different pixel.
5. Record whether chlorophyll is measured fluorometrically or by HPLC, and at which
   depths. This matters because satellites see only the first optical depth (tens of
   metres in water this clear) while the summer deep chlorophyll maximum sits near 80 m,
   so a later task must know which depths are comparable at all.
6. Write tests/test_nmp.py against two or three small real raw files committed as
   fixtures under tests/fixtures/nmp/ (a few hundred lines each, not the full record).

CONSTRAINTS:
- NEVER use a bare `except: pass` or silently drop unparsed rows. Count them, sample them,
  report them. Validation statistics computed on a dataset that quietly lost half its
  records are confidently wrong, and nothing downstream could detect it.
- Never modify files under data/raw/ — all repair happens in the parser, so the raw record
  stays re-parseable when the parser is later found to be wrong.
- Do not fabricate station coordinates, date ranges or variable lists if the portal is
  unreachable. Write "not obtainable" and say what you tried. A fabricated coordinate here
  silently corrupts every validation statistic the project later reports.
- If the site is unreachable or requires credentials we do not have, stop after the
  timebox and report — do not spend hours scraping.

VERIFY: confirm reports/c1_nmp_access.md exists and answers all seven properties listed in
step 1. If acquisition succeeded, run
`python -c "import pandas as pd; d=pd.read_parquet('data/processed/nmp_insitu.parquet'); print(d.shape); print(d.variable.value_counts()); print(d.datetime.min(), d.datetime.max()); print(sorted(d.depth_m.unique())[:20])"`
and run pytest tests/test_nmp.py -v. Report what changed, paste the date range, variable
counts and depth list, and state the parsed/unparsed row counts.
```

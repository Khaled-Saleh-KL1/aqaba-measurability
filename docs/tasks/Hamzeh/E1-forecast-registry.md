# TASK — E1 · Build the forecast registry

> Cut from: [aqaba-chl-forecast](../../plans/aqaba-chl-forecast.md) §E (provenance — this file stands alone)
> Assignee: **Hamzeh** · Priority: **urgent — start immediately, only needs the schema** · Created: 2026-08-02 · Assigned: 2026-08-03
> Done when: `aqaba_chl.registry.record(forecast)` appends an immutable row per (issue_date, valid_date, quantile), `registry.score(as_of)` joins archived forecasts to observations that have since arrived and returns CRPS per lead, and `pytest tests/test_registry.py` proves a recorded forecast can never be silently overwritten.

**Never:** update or delete a registry row. A forecast is a claim made at a moment in time; rewriting it destroys the only record of what the system actually said. Corrections are new rows with a new `model_version`, never edits.

## Context — why this exists

A forecasting system that does not archive its forecasts cannot know whether it works. Skill is only measurable after the fact — you need what you said on 1 March next to what happened on 15 March, and if the forecast was overwritten by the next day's run, that comparison is gone forever.

Carey et al. put this in the cyberinfrastructure challenge ([paper:371-382](../../phytoplankton-forecasting-system.md#L371-L382)): the automated loop must persist its output as part of the run, not as an afterthought. Neither source research report mentions archiving at all.

**Build this before the dashboard.** It only depends on the schema, so it can start on day one, and every later run then accumulates evidence instead of discarding it. A dashboard built first will silently be built on unarchived forecasts and the first three days of skill data will be lost.

## Exactly what to do

1. **Write `aqaba_chl/registry.py`** backed by a partitioned parquet dataset at `data/processed/forecasts/` (partitioned by `issue_year`). Parquet over a database because it needs no server and Dev D can read it straight into pandas.

2. **Define the record schema** — one row per (issue_date, valid_date, quantile):

   | Column | Why it must be there |
   | --- | --- |
   | `issue_date`, `valid_date`, `lead_days` | the forecast's identity |
   | `quantile`, `value_anomaly`, `value_chl` | the distribution, in both target and interpretable units |
   | `model_version`, `feature_set`, `training_cutoff` | so a skill change can be attributed to a model change |
   | `n_valid_obs_28d`, `obs_age_days` | the data situation at issue time — a bad forecast during a cloud gap is a different failure from a bad forecast on good data |
   | `sensor`, `algorithm` | which retrieval produced the inputs |
   | `created_utc` | append order, independent of `issue_date` |

3. **Make appends idempotent but non-destructive.** Re-running the same `(issue_date, model_version)` must not duplicate rows; it must raise unless `allow_rerun=True`, and with that flag it writes a **new** partition with an incremented `run_seq` rather than replacing the old one.

4. **Write `score(as_of)`** joining archived forecasts to observations that have since arrived, returning CRPS and pinball loss per lead per model version. Reuse the scoring functions from `D3` — do not reimplement, or two different CRPS definitions will drift and nobody will notice which is which.

5. **Write `latest()`** returning the most recent forecast as a tidy frame for Dev E's own dashboard, and `history(valid_date)` returning every forecast ever made *for* a given date, ordered by lead. That second one is the honest picture of a forecasting system and is worth putting on the dashboard: it shows a prediction converging — or not — as the date approaches.

6. **Seed it with backtest forecasts.** Once `D3` lands, replay its cross-validated predictions into the registry so the skill panel has content on day one rather than after a month of live running. Tag them `model_version="backtest-<hash>"` so they are distinguishable from live forecasts forever.

7. **Write `tests/test_registry.py`**: appending twice with the same key raises; `allow_rerun=True` produces two retrievable runs; `score()` returns nothing for forecasts whose `valid_date` has not yet arrived; no public function can delete a row.

8. Commit on `feat/E1-registry`.

```text
CORRECT:  re-run writes run_seq=2 alongside run_seq=1        # both recoverable
WRONG:    re-run overwrites the partition                    # the system's actual claim
                                                             # on that date is now unknowable
```

## Definition of done

- [ ] Partitioned parquet registry at `data/processed/forecasts/`, one row per (issue_date, valid_date, quantile)
- [ ] Data-situation columns (`n_valid_obs_28d`, `obs_age_days`) recorded at issue time
- [ ] Re-running the same key raises unless `allow_rerun=True`, which appends rather than replaces
- [ ] `score()` reuses `D3`'s CRPS implementation
- [ ] `history(valid_date)` returns the convergence view across leads
- [ ] Backtest forecasts replayed and tagged distinguishably
- [ ] `pytest tests/test_registry.py -v` passes, including the no-overwrite test

## 🤖 Prompt for your AI

Paste this to your agent as-is:

```text
You are working in the repo Ocean_Hakathon_The_Core on branch feat/E1-registry.
Read aqaba_chl/schema.py first. This task depends only on the schema — start immediately;
the model does not need to exist yet.

GOAL: build aqaba_chl/registry.py, an append-only archive of every forecast the system
issues, plus after-the-fact skill scoring against observations that arrive later.

CONTEXT: see docs/plans/aqaba-chl-forecast.md. A forecasting system that does not archive
its forecasts cannot know whether it works — skill is only measurable retrospectively, by
putting what the system said on 1 March next to what happened on 15 March. If the next
day's run overwrote the forecast, that comparison is gone permanently. Carey et al. place
this inside the cyberinfrastructure challenge: persistence is part of the automated run,
not an afterthought. Neither research report behind this project mentions archiving at
all. Build this BEFORE the dashboard, because a dashboard built first will run on
unarchived forecasts and lose its first days of skill evidence.

DO:
1. Back the registry with a partitioned parquet dataset at data/processed/forecasts/,
   partitioned by issue_year. Parquet rather than a database: no server needed and it
   reads straight into pandas.
2. One row per (issue_date, valid_date, quantile) with columns: issue_date, valid_date,
   lead_days, quantile, value_anomaly, value_chl, model_version, feature_set,
   training_cutoff, n_valid_obs_28d, obs_age_days, sensor, algorithm, created_utc.
   The data-situation columns matter: a bad forecast issued during a three-week cloud gap
   is a different failure mode from a bad forecast issued on fresh data, and without those
   columns the two are indistinguishable later.
3. Make record() idempotent but NON-DESTRUCTIVE: re-running the same
   (issue_date, model_version) raises unless allow_rerun=True, and with that flag it writes
   a new partition with an incremented run_seq rather than replacing anything.
4. Write score(as_of) joining archived forecasts to observations that have since arrived,
   returning CRPS and pinball loss per lead per model_version. IMPORT the scoring functions
   from the modelling module rather than reimplementing them — two CRPS definitions will
   drift and nobody will notice which number came from which.
5. Write latest() returning the most recent forecast as a tidy frame, and
   history(valid_date) returning every forecast ever issued FOR a given date ordered by
   lead. The second shows a prediction converging (or failing to) as the date approaches,
   which is the honest picture of a forecasting system.
6. Once trained model backtests exist, replay their cross-validated predictions into the
   registry tagged model_version="backtest-<hash>" so the skill view has content
   immediately and backtests stay permanently distinguishable from live forecasts.
7. Write tests/test_registry.py: appending twice with the same key raises; allow_rerun
   yields two retrievable runs; score() returns nothing for forecasts whose valid_date has
   not yet arrived; no public function can delete a row.

CONSTRAINTS:
- NEVER update or delete a registry row, and expose no API that can. A forecast is a claim
  made at a moment in time; rewriting it destroys the only evidence of what the system
  actually said, and that evidence is the entire point of the archive.
- Do not reimplement CRPS. Import it. A second implementation that differs by a
  normalisation constant would silently make the dashboard and the model report disagree.
- Record the data situation at issue time, not at scoring time — it is not recoverable
  later once the store has been updated with newly arrived observations.
- Do not build any UI here.

VERIFY: run pytest tests/test_registry.py -v (all pass, including the no-overwrite test).
Then round-trip a synthetic forecast:
`python -c "from aqaba_chl import registry; ..."` — record one, read it back with latest(),
and confirm a second record() with the same key raises. Report what changed and paste the
test output.
```

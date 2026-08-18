# Hamzeh — assigned tasks

| | |
| --- | --- |
| **Workstream** | **E — product surface and the operational loop** ([segmentation table](../../../plans/aqaba-chl-forecast.md#segmentation)) |
| **Assigned now** | `E1` — the forecast registry: archive every forecast at issue time. ✅ **landed** as `aqaba_chl/registry.py` (commit `50bb16c`); the task file itself was never committed |
| **Follows in this workstream** | `E2` dashboard · `E3` scheduled run loop — handed over once `E1` lands |

## Start here

**`E1` has no code dependencies beyond the schema — you can start right now.** `A1` shipped
`aqaba_chl/schema.py` and a committed synthetic fixture and is already archived to
[2026-08-02](../../2026-08-02/), so you are not waiting on the ingest pulls, the masks, or
the model. Read `aqaba_chl/schema.py` first; that is the whole dependency.

Why it matters: **a forecasting system that does not archive its forecasts cannot know whether it
works.** Skill is only measurable after the fact — what the system said on 1 March next to what
actually happened on 15 March. If the next day's run overwrote the forecast, that comparison is
gone permanently, and no amount of later work recovers it.

**Build this before the dashboard**, which is also yours. A dashboard built first runs on
unarchived forecasts and silently loses its first days of skill evidence. The ordering is the whole
reason `E1` is a separate task from `E2`.

⚠ **The one rule that cannot be bent: never update or delete a registry row, and expose no API
that can.** A forecast is a claim made at a moment in time. A re-run writes `run_seq=2` alongside
`run_seq=1` — it never replaces it. The task file says this twice on purpose.

## Two steps of the task are blocked — build around them, don't wait

`E1` steps 4 and 6 (`score()` reusing `D3`'s CRPS, and replaying backtests into the registry) both
need `D3`, which does not exist yet. `D3` also points at a target that is **being re-planned**: the
plan carries a [PREMISE CHALLENGED](../../../plans/aqaba-chl-forecast.md) banner after round-two
research returned NO-GO on the chlorophyll target.

**Workstream `E` itself is unaffected** — an append-only forecast archive is correct whatever the
system ends up forecasting. So:

| Step | Do now? |
| --- | --- |
| `record()`, `latest()`, `history()`, the schema, the no-overwrite tests | ✅ yes — this is the task |
| `score()` — CRPS/pinball per lead | ⚠ write the join and the shape; leave the metric as a marked import site for `D3`. **Do not reimplement CRPS**, or two definitions drift and nobody notices which number is which |
| Backtest replay tagged `model_version="backtest-<hash>"` | ⛔ blocked on `D3`. Leave the entry point, not the data |

Check with the lead before assuming anything about what `D3` will produce.

## Environment

```bash
make install     # core + dev deps, ~20 s, no credentials needed
make test
make fixture     # summary of the synthetic dataset you can code against
```

`E1` needs no extras and no accounts — everything it touches is local parquet under
`data/processed/forecasts/`. Commit on `feat/E1-registry`.

## Where things go

| Kind | Goes to |
| --- | --- |
| A finished task | [../../archive/](../../) + a row in its index |
| A finding others act on | `reports/` at the repo root |
| An approach you abandoned | [../../decisions.md](../../../record/decisions.md) — one line, so nobody re-proposes it |

**Why this folder exists:** `docs/tasks/` is gitignored *except* these per-person folders. The
unassigned backlog stays on the lead's machine; a task becomes visible to the team the moment it
becomes yours.

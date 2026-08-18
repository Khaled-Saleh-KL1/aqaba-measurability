# Khaled — assigned tasks

| | |
| --- | --- |
| **Workstream** | **C — in-situ ground truth and validation** ([segmentation table](../../../plans/aqaba-chl-forecast.md#segmentation)) |
| **Assigned now** | `C1` — acquire and parse the Israel NMP in-situ record. ✅ **landed** as `aqaba_chl/insitu/nmp.py`, written up in [`reports/c1_nmp_access.md`](../../../../reports/c1_nmp_access.md); the task file itself was never committed |
| **Follows in this workstream** | `C2` matchup engine · `C3` validation report — handed over once `C1` lands |

## Start here

**`C1` has no code dependencies — you can start right now.** It does not wait on the data spine,
the masks, or anything else.

Why it matters: the NMP record is the **only independent ground truth in the whole project.**
Everything else is satellite data, and a model trained on satellite chlorophyll and validated
against satellite chlorophyll has proven nothing about reality.

⚠ **Your first hour is a yes/no question, not a build.** A research report claims
`iui-eilat.huji.ac.il` publishes this record as downloadable text — **nobody has verified that.**
Timebox the access investigation to ~60 minutes and write what you find into
`reports/c1_nmp_access.md` as you go, not at the end.

**This task is allowed to fail.** A fast, clear *"not obtainable, here is what I tried and who I
emailed"* is a real deliverable — it changes what the team can claim and what goes on the
dashboard. Don't grind on it silently.

Start the Jordan Station A request on day one too, since it is slow. Even if it never arrives, the
attempt is documented.

## Environment

```bash
make install     # core + dev deps, ~20 s, no credentials needed
make test        # 25 passed
make fixture     # summary of the synthetic dataset you can code against
```

`C1` needs no extras. When you reach `C2` you'll want `pip install -e ".[ingest]"`.

## Where things go

| Kind | Goes to |
| --- | --- |
| A finished task | [../../archive/](../../) + a row in its index |
| A finding others act on | `reports/` at the repo root |
| An approach you abandoned | [../../decisions.md](../../../record/decisions.md) — one line, so nobody re-proposes it |

**Why this folder exists:** `docs/tasks/` is gitignored *except* these per-person folders. The
unassigned backlog stays on the lead's machine; a task becomes visible to the team the moment it
becomes yours.

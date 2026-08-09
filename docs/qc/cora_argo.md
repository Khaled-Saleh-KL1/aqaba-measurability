# Measurement reliability — Copernicus CORA / Argo

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-09, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../source-inventory.md](../source-inventory.md)) · what may be claimed from it ([../gate1-new-variables.md](../gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ⬛ NO SERIES — and that is the finding, not a gap in this report

> ZERO floats inside the box, measured — see the argo probe's inventory row. An empty box is a Gate 1 ANSWER, not a missing stream, and there is nothing to flag in zero profiles.

| | |
| --- | --- |
| **Role** | `ingest+add` — ours to quality-control and fuse; the measurement is theirs |
| **What it is** | Argo profiling floats inside the gulf — the count the brief asks to measure |
| **Licence** | ✅ VERIFIED_OPEN — Argo data are free and unrestricted (Argo Programme / CC-BY) |
| **Provenance** | `python -m aqaba_chl.sources.argo` |
| **Inventory row** | [`argo`](../source-inventory.md) |

**Nothing below this line ran.** A flag table is not printed, because an empty flag
table and a clean flag table are indistinguishable at a glance and only one of them
is true here.


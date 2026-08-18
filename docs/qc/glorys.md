# Measurement reliability — GLORYS / Mercator reanalysis

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../method/source-inventory.md](../method/source-inventory.md)) · what may be claimed from it ([../record/gate1-new-variables.md](../record/gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ⬛ NO SERIES — and that is the finding, not a gap in this report

> held on disk as a mixed-layer-depth extract only, not as a surface series. At 1/12° (~8 km) over a gulf 5-25 km wide it is boundary and context only, so no reserve-scale stream is derivable from it and none is built.

| | |
| --- | --- |
| **Fitness** | ❓ **UNKNOWN** for any reserve-scale surface series — held only as a mixed-layer-depth extract, and at 1/12° (~8 km) over a gulf 5-25 km wide no surface stream was built from it — a decision, not an outage. Its reliability is untested because there is nothing on disk to test  ·  *kind of absence:* **never ingested by decision** |
| **Role** | `ingest+add` — ours to quality-control and fuse; the measurement is theirs |
| **What it is** | 1/12° physical reanalysis — boundary and context only |
| **Licence** | ✅ VERIFIED_OPEN — Copernicus Marine, free reuse with attribution |
| **Provenance** | `data/raw/glorys_mld/  (ingest: aqaba_chl.ingest.glorys)` |
| **Inventory row** | [`glorys`](../method/source-inventory.md) |

**Nothing below this line ran.** A flag table is not printed, because an empty flag
table and a clean flag table are indistinguishable at a glance and only one of them
is true here.


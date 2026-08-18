# Measurement reliability — Copernicus CORA / Argo

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../method/source-inventory.md](../method/source-inventory.md)) · what may be claimed from it ([../record/gate1-new-variables.md](../record/gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ⬛ NO SERIES — and that is the finding, not a gap in this report

> ZERO floats inside the box, measured — see the argo probe's inventory row. An empty box is a Gate 1 ANSWER, not a missing stream, and there is nothing to flag in zero profiles. ⚠ CORA's own half is now measured too (2026-08-10) and agrees without being asked to: its objective analysis carries an analysed value in 0 of 32 grid cells over GOA_FULL across 786 months, while the same read returns 2,100 of 2,100 cells in the open Indian Ocean. The gulf is narrower than the product's longitude spacing.

| | |
| --- | --- |
| **Fitness** | ❓ **UNKNOWN** for in-situ profile coverage inside the gulf — ZERO floats inside the box, MEASURED — and CORA's half agrees from a different archive: an analysed value in 0 of 32 cells over GOA_FULL across 786 months, against 2,100 of 2,100 in the open Indian Ocean. ⚠ This is the one absence that is a finding rather than a gap — an empty box is a Gate 1 answer, and there is nothing to flag in zero profiles. Do not read it as 'not yet fetched'  ·  *kind of absence:* **genuinely empty** |
| **Role** | `ingest+add` — ours to quality-control and fuse; the measurement is theirs |
| **What it is** | Argo profiling floats inside the gulf — the count the brief asks to measure |
| **Licence** | ✅ VERIFIED_OPEN — Argo data are free and unrestricted (Argo Programme / CC-BY) |
| **Provenance** | `python -m aqaba_chl.sources.argo` |
| **Inventory row** | [`argo`](../method/source-inventory.md) |

**Nothing below this line ran.** A flag table is not printed, because an empty flag
table and a clean flag table are indistinguishable at a glance and only one of them
is true here.


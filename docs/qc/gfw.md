# Measurement reliability — Global Fishing Watch / AIS

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../method/source-inventory.md](../method/source-inventory.md)) · what may be claimed from it ([../record/gate1-new-variables.md](../record/gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ⬛ NO SERIES — and that is the finding, not a gap in this report

> NO SERIES — but no longer for want of a credential. A token is held and `python -m aqaba_chl.sources.gfw` measures in-box activity. The 4wings API returns hours AGGREGATED over cell, flag and time window, not a per-value series, so QARTOD has nothing to screen point by point. Coverage is MEASURED; per-value reliability is undefined for this product shape.

| | |
| --- | --- |
| **Fitness** | ❓ **UNKNOWN** for Variable K's vessel-activity input — coverage is MEASURED, not unknown — 4,373,198 AIS presence hours over GOA_FULL, 2012-2026. What is missing is the time axis QARTOD needs: 4wings returns hours AGGREGATED over cell, flag and window, so per-value reliability is undefined for this product shape. ⚠ The licence (CC BY-NC on most API products) is still unsettled and has to be settled before anything is built on it  ·  *kind of absence:* **no time axis** |
| **Role** | `ingest+add` — ours to quality-control and fuse; the measurement is theirs |
| **What it is** | vessel activity — Variable K's only input |
| **Licence** | 🚫 VERIFIED_RESTRICTED — CC BY-NC 4.0 on most API products. Settle this BEFORE building on it, not after |
| **Provenance** | `python -m aqaba_chl.sources.gfw` |
| **Inventory row** | [`gfw`](../method/source-inventory.md) |

**Nothing below this line ran.** A flag table is not printed, because an empty flag
table and a clean flag table are indistinguishable at a glance and only one of them
is true here.


# Measurement reliability — Global Fishing Watch / AIS

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../source-inventory.md](../source-inventory.md)) · what may be claimed from it ([../gate1-new-variables.md](../gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ⬛ NO SERIES — and that is the finding, not a gap in this report

> NO SERIES — but no longer for want of a credential. A token is held and `python -m aqaba_chl.sources.gfw` measures in-box activity. The 4wings API returns hours AGGREGATED over cell, flag and time window, not a per-value series, so QARTOD has nothing to screen point by point. Coverage is MEASURED; per-value reliability is undefined for this product shape.

| | |
| --- | --- |
| **Role** | `ingest+add` — ours to quality-control and fuse; the measurement is theirs |
| **What it is** | vessel activity — Variable K's only input |
| **Licence** | 🚫 VERIFIED_RESTRICTED — CC BY-NC 4.0 on most API products. Settle this BEFORE building on it, not after |
| **Provenance** | `python -m aqaba_chl.sources.gfw` |
| **Inventory row** | [`gfw`](../source-inventory.md) |

**Nothing below this line ran.** A flag table is not printed, because an empty flag
table and a clean flag table are indistinguishable at a glance and only one of them
is true here.


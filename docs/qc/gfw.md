# Measurement reliability — Global Fishing Watch / AIS

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-09, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../source-inventory.md](../source-inventory.md)) · what may be claimed from it ([../gate1-new-variables.md](../gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ⬛ NO SERIES — and that is the finding, not a gap in this report

> BLOCKED — no GFW API token is held. This is an owner action (register for a free token), not an engineering task, and until it lands there is no series to flag. Coverage is UNKNOWN, not zero.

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


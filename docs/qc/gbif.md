# Measurement reliability — GBIF all-taxa occurrence

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../source-inventory.md](../source-inventory.md)) · what may be claimed from it ([../gate1-new-variables.md](../gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ⬛ NO SERIES — and that is the finding, not a gap in this report

> no cached GBIF occurrences at /Users/ezz/Documents/GitHub/Ocean_Hakathon_The_Core/data/raw/sources/gbif/occurrences_GOA_FULL_100000.parquet — run python -c 'from aqaba_chl.sources import gbif; gbif.occurrences()'

| | |
| --- | --- |
| **Fitness** | ⚠️ **NOT FIT** for any share or trend, and any use of the pull as a random sample — GBIF's search API refuses an offset past 100,000, so what is held is what the API will hand over and NOT a sample of the 222,136 in-box records. Fit for coordinate and date faults, and as the effort and land-contamination check on OBIS |
| **Role** | `ingest+add` — ours to quality-control and fuse; the measurement is theirs |
| **What it is** | a capped sample of in-box occurrence records — the effort and land-contamination check on OBIS |
| **Licence** | ⚠️ VERIFIED_MIXED — CC-BY 74.8%, CC-BY-NC 18.7%, CC0 6.5%, measured over the box |
| **Provenance** | `python -m aqaba_chl.sources.gbif  (records: sources.gbif.occurrences)` |
| **Inventory row** | [`gbif`](../source-inventory.md) |

**Nothing below this line ran.** A flag table is not printed, because an empty flag
table and a clean flag table are indistinguishable at a glance and only one of them
is true here.


# Measurement reliability — Allen Coral Atlas

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> **Last verified:** 2026-08-10, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../method/source-inventory.md](../method/source-inventory.md)) · what may be claimed from it ([../record/gate1-new-variables.md](../record/gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ⬛ NO SERIES — and that is the finding, not a gap in this report

> A SNAPSHOT, NOT A TIME SERIES. QARTOD screens values through time and there is no time axis here. What this product needs instead is the coverage audit already written up in docs/findings/seagrass-mapping-gap.md.

| | |
| --- | --- |
| **Fitness** | ❓ **UNKNOWN** for any change-through-time claim about habitat — a 5 m SNAPSHOT, not a series. QARTOD screens values through time and there is no time axis here, so no flag table can be produced either way. What this product needs instead is the coverage audit in docs/findings/seagrass-mapping-gap.md  ·  *kind of absence:* **no time axis** |
| **Role** | `serve-as-context` — theirs, attributed, at their resolution — never restated as our result |
| **What it is** | 5 m benthic and geomorphic habitat polygons — a snapshot, not a series |
| **Licence** | ❓ UNVERIFIED — held from an earlier gate and never licence-checked. CHECK BEFORE ANY REPUBLICATION |
| **Provenance** | `data/raw/aca/*.geojson` |
| **Inventory row** | [`aca`](../method/source-inventory.md) |

**Nothing below this line ran.** A flag table is not printed, because an empty flag
table and a clean flag table are indistinguishable at a glance and only one of them
is true here.


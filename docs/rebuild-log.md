# Rebuild log — what each new source or variable needed that nothing before it anticipated

> **Status:** live, append-only — newest at the bottom, never edit an entry  
> **Last verified:** 2026-08-08, against `python -m aqaba_chl.sources.inventory`  
> **Owns:** the per-variable *unanticipated* component list, and what each one cost  
> **Does not own:** why an approach was abandoned ([decisions.md](decisions.md)) · what a source
> *is* ([source-inventory.md](source-inventory.md)) · results ([../RESULTS.md](../RESULTS.md))  
> **Read when:** estimating a new variable, or being asked whether this work can be fixed-price

## Why this file exists, and why it is a commercial asset

Gate D taught the lesson this log records: **what has to be rebuilt for a new variable is not
predictable from the previous variable.** Glint detection and 10 m shoreline masking decided the
turbidity outcome and were on nobody's list beforehand.

So the log is not a changelog. Every entry answers one question — *what did this need that no
prior variable needed?* — and the accumulated answer is the evidence behind the pricing split:

```text
LAYER 1   the rules, the gates, the QC       transfers intact          → can be fixed-price
LAYER 2   the retrieval, the readers,        does NOT transfer         → cannot be fixed-price
          the format traps, the geometry     (this log is the proof)
```

**A short entry is as informative as a long one.** "Needed nothing new" is a finding — it is the
only evidence that Layer 1 has stopped growing.

## How to append

One `###` block per variable or source layer, in the order it was built. Inside it, one row per
component. Keep the four columns; add rows, never reshape the table.

| Column | Means |
| --- | --- |
| Component | The thing that had to be built or learned |
| Why unforeseeable | What about the *previous* variable would have had to be different for anyone to predict it |
| Cost | Rough, honest. "20 min" and "half a day" are both useful; "some" is not |
| Transfers? | Whether the **next** variable gets it for free |

---

## 2026-08-08 — the multi-source layer (`aqaba_chl/sources/`)

Seven sources probed in one pass — CRW, OBIS, GBIF, PSMSL, WOD, GFW, ERA5. This is the first
work in the project whose subject is *other people's data as data*, rather than a physical
quantity, and it needed a different kind of component from every variable before it.

| Component | Why unforeseeable | Cost | Transfers? |
| --- | --- | --- | --- |
| **WOD native-ASCII reader (`wodpy`)** | Every prior ingest was netCDF, GeoTIFF, CSV, GeoJSON or Zarr — all self-describing. WOD encodes each value behind digit-count prefixes in an 80-column wrapped stream, with no header saying so | 40 min, mostly deciding *not* to hand-roll it | ❌ one format, one archive |
| **WMO 10-degree square addressing** (`sources/wod.py::wmo_square`) | Prior spatial addressing was a bbox handed to STAC/CMR, or a tile id. WOD's geographic tree is indexed by a 1950s quadrant scheme, and it is one digit away from Marsden squares, which number the same cells differently | 25 min | ❌ WOD only |
| **Polygon winding as a correctness property** (`sources/__init__.py::box_wkt`) | Every prior spatial query used a bbox *tuple*, which has no winding. GBIF accepts a clockwise ring and silently answers for the whole globe minus the box | 15 min once suspected; unbounded if not | ✅ any WKT-taking API |
| **`facetMincount` on GBIF** | An aggregation that returns an empty list rather than an error is a new shape of API lie. Prior traps were in *files* | 20 min | ❌ GBIF only |
| **Datum-continuity as metadata** (PSMSL metric vs RLR) | No prior source published two versions of one series where joining them is forbidden. Not a quality flag, not a version — a *comparability* property with no analogue in any satellite product | 30 min | ⚠ partial — the concept transfers to any gauge or station network |
| **A three-way "no"** (`Status.EMPTY` / `BLOCKED` / `ERROR`) | Every prior gate was pass/fail because we always held the data. An inventory has to distinguish *the box is empty*, *we lack a credential*, and *the probe broke* — three different next actions that a boolean destroys | 20 min | ✅ **Layer 1** — belongs to the QC layer now |
| **Role as a first-class field** (`originate` / `ingest+add` / `serve-as-context`) | Nothing before this needed provenance-of-*claim* in the data model, because everything before it was ours | 20 min | ✅ **Layer 1** |
| **Estimand matching before a cross-check** (CRW min/max vs our mean) | The standing rule says compute both routes and compare. It did not say *check they are the same statistic first* — every prior two-route check happened to compare like with like | 30 min | ✅ **Layer 1** — promote to the QC layer's two-routes function |

### What it needed that WAS anticipated

Cheap, and worth recording: the standing rules all fired without modification. Two-routes
(OBIS vs GBIF) produced the bird finding. "Report per month, not per year" generalised to
"report per box, not per provider" without argument. The sentinel-value rule caught PSMSL's
`-99999` before it was ever summed. **Layer 1 cost nothing here. Layer 2 cost the whole day.**

### The one that was predicted and came true

The brief predicted zero Argo floats in the gulf and instructed us to measure rather than assume.
Measured: **0 PFL casts in 1,036 in the square.** Recorded because a *confirmed* prediction is the
only evidence that the estimation is improving at all.

---

## Template for the next entry

```markdown
## YYYY-MM-DD — <variable or layer>

| Component | Why unforeseeable | Cost | Transfers? |
| --- | --- | --- | --- |
|  |  |  |  |

### What it needed that WAS anticipated
```

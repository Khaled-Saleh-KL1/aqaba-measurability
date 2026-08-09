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

## 2026-08-08 (later) — the five corrections, and one of them generalises

Five findings from Day 1 were re-examined; three had used the wrong product or the wrong geometry
rather than hitting a thin one. The components that took the time were not the fixes — they were
the *checks that showed a fix was needed*.

| Component | Why unforeseeable | Cost | Transfers? |
| --- | --- | --- | --- |
| **A "does the provider also publish a gridded product?" step** | Every prior source had exactly one delivery shape. CRW publishes a fixed-point convenience product *and* a grid, and the convenience one is what a search engine surfaces | 30 min | ✅ **Layer 1** — belongs in the source-inventory checklist |
| **Per-era licence parsing** | No prior source had a licence that *changed inside the record*. CoralTemp's 1985-2002 portion is Met Office OSTIA, non-commercial, five-year limit; post-2002 is open | 40 min | ⚠ partial — the concept transfers; the parsing does not |
| **A mask-resolution experiment as a first-class method** | Prior masks were used at one resolution, so "is this mask fine enough" never arose. Answering it needed the *same records* pushed through two masks | 1.5 h | ✅ **Layer 1** — the generalisation is below |
| **OBIS `/checklist` habitat flags** | The occurrence endpoint has no habitat field; the marine cut lives on a different endpoint that returns per-taxon flags | 25 min | ❌ OBIS only |
| **A registration-free tide model, and finding which one** | FES2014, FES2022 and TPXO9 all need an account. EOT20 is open on SEANOE — but the search cost more than the use | 45 min | ❌ one-time |
| **`extrapolate=True` as a declared, flagged decision** | No prior product had *zero* valid cells at the target. pyTMD silently returns masked values, so the failure is a column of NaN rather than an error | 30 min | ✅ **Layer 1** — any point extraction from a coarse grid |
| **Circular statistics for a spatial phase spread** | Gate F needed circular stats for tidal phase in *time*; this needed them for phase across *space*, and a linear max−min over -180/180 is meaningless | 20 min | ✅ **Layer 1** |
| **Anomaly-distribution comparison instead of matched pairs** | Every prior cross-check had coincident observations. L8 and L9 are 8 days out of phase **by design** and never coincide, so the standard method has no sample at all | 1 h | ✅ **Layer 1** — any two sensors on a shared repeat cycle |
| **Cluster bootstrap over casts rather than pairs** | Pseudo-replication was already a documented risk in *space* (ten stations, four pixels). Nobody had written down its form in *time* | 30 min | ✅ **Layer 1** |

### The one that generalises beyond this basin

**A water mask must be finer than the coastal length-scale of the records it clips.** Clipping
biodiversity occurrences to a ~1.8 km water mask deleted **61% of records that a 20 m mask calls
water**, and what it deleted was **reef fish** — the ecosystem the clip existed to isolate. The
rule has a shape worth reusing:

```text
  mask resolution  >>  the width of the habitat band the records occupy   ->  the clip is a lie
  and the "terrestrial fraction" it reports measures the MASK, not the data
```

Every narrow water body has this problem — fjords, straits, atoll lagoons, estuaries — and it is
invisible unless you run two masks. **A single-mask clip cannot detect its own error.**

### What it needed that WAS anticipated

The two-routes rule fired three times and paid three times: OBIS vs GBIF found the bird
contamination, taxonomic vs geometry found the mask problem, and Landsat vs CoralTemp gave the
first positive cross-validation of the thermal record. The estimand guard added on 2026-08-08
earned itself back within a day by refusing the day-vs-night comparison.

---

## Template for the next entry

```markdown
## YYYY-MM-DD — <variable or layer>

| Component | Why unforeseeable | Cost | Transfers? |
| --- | --- | --- | --- |
|  |  |  |  |

### What it needed that WAS anticipated
```

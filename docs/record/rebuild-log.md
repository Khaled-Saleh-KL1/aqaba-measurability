# Rebuild log — what each new source or variable needed that nothing before it anticipated

> **Status:** live, append-only — newest at the bottom, never edit an entry  
> **Last verified:** 2026-08-09, against `python -m aqaba_chl.sources.inventory`  
> **Owns:** the per-variable *unanticipated* component list, and what each one cost  
> **Does not own:** why an approach was abandoned ([decisions.md](decisions.md)) · what a source
> *is* ([source-inventory.md](../method/source-inventory.md)) · results ([../RESULTS.md](../../RESULTS.md))  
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

## 2026-08-09 — the QC report layer, and Variables G and H

The largest entry so far, and the shape of it is the finding: **most of what this needed was
needed by the QC layer itself, not by the variables.** Two variables took an afternoon each once
the layer worked. The layer took a day, and four of its components exist because pointing it at
real data broke it.

| Component | Why unforeseeable | Cost | Transfers? |
| --- | --- | --- | --- |
| **A stream registry distinct from the source inventory** | Every prior list was one row per *provider*. QC needs one row per *series*, and the two differ in both directions — CRW is one source and two streams, our thermal record is a stream with no source, GFW is a source with no stream | 2 h | ✅ **Layer 1** |
| **Unit conversion between our config and `ioos_qc`'s API** | Nothing before had a *third-party* threshold API. `ioos_qc` takes seconds and units-per-second; a config written in observations and per-hour is silently accepted and flags 100% of everything | 1 h | ✅ **Layer 1** — and the lesson generalises to every library threshold |
| **A "configured but could not run" outcome, distinct from "not configured"** | Prior checks either ran or were absent. A cast record samples ten stations on one day, giving a median interval of zero, so a test can be asked for and still be undefined | 40 min | ✅ **Layer 1** |
| **A per-station, data-derived gross range** | Every prior threshold was a property of the *quantity*. PSMSL metric values are in whatever datum a national authority chose, so the band is a property of the **station** | 45 min | ✅ **Layer 1** — any product with a local datum |
| **A robust (median) variant of the era-step test** | The fluorometer break was found by eye, not by this function, so nobody had asked whether a bootstrap on means could see it. It cannot, when one era has an sd of 43.9 | 1 h | ✅ **Layer 1** — the most transferable thing here |
| **A shared-window rule for two-routes climatologies** | Every prior two-route check compared products over the same span by accident. Fitting two climatologies on different windows makes the *baselines* the thing being differenced — 0.9 K of pure artefact | 45 min | ✅ **Layer 1** — promote to `checks.two_routes` when a second case appears |
| **A derived-companion guard for the multi-variate test** | QARTOD test 12 assumes an *independent* companion. CRW publishes SST, anomaly, HotSpot and DHW, and three of those are arithmetic on the first — corroboration would test subtraction | 30 min | ✅ **Layer 1** — same shape as the estimand guard |
| **Implementing QARTOD test 12 at all** | The brief said "use `ioos_qc` rather than writing our own". `ioos_qc` 2.3 ships six of the seven | 1 h | ✅ **Layer 1** |
| **A NumPy 2 shim for `marineHeatWaves`** | The brief said use the reference implementation. Nothing said the reference implementation is from 2016 and does not run on the NumPy this project is on — two array-to-scalar assignments and `np.NaN` | 1 h | ❌ one-time, and deletable when upstream ships |
| **A writable-copy rule for third-party in-place code** | Our own code never mutates its input, so a read-only pandas-backed array had never surfaced. `detect` pads and interpolates in place | 15 min | ⚠ partial — the habit transfers |
| **A fixed destination grid + reproject, for stacking scenes** | Every prior thermal statistic was *per scene* — a mean, an sd — so alignment never mattered. A per-**pixel** map across 637 scenes from two path/rows needs one grid, or the mean is a blur that looks fine | 1.5 h | ✅ **Layer 1** — any per-pixel multi-scene product |
| **A cast-label parser for two undocumented formats** | The NMP record uses `Mon_DD_YY` early and `DD_MON_YY` late. Parsing one silently kept 735 of 6,000+ samples and reported a span ending ten years early | 30 min | ❌ NMP only — but "count what would not parse" is Layer 1 |
| **Per-page retry and checkpointing on a long paged pull** | Every prior download was one request, or a handful. GBIF's occurrence sample is 334 sequential pages over ~3 h, and at that length a transient socket is not a possibility but a certainty — the first run lost all of it to one timeout. The *usable / rejected / never-read* rule existed for scenes and had never been applied to pages | 45 min | ✅ **Layer 1** — any paged API pull long enough to be interrupted |
| **A coverage clamp on a chunked archive pull** | Every prior chunked download had whole units. CoralTemp starts 1985-04-01 and ends yesterday, and ERDDAP answers a whole-year request straddling either edge with a **404** rather than the overlap — indistinguishable from a variable it does not carry. Eight variable-years lost before the window was clamped to the dataset's own declared coverage | 40 min | ✅ **Layer 1** — any chunked pull from an archive with a start date |
| **Naming the confound BEFORE the run, in the registration** | Prior pre-registrations named thresholds and kill conditions. None had to name *a specific physical mechanism that would produce a beautiful false positive* — because no prior variable was measured at a scale where the instrument's own footprint touches the thing it is not measuring | 45 min | ✅ **Layer 1** — the highest-value 45 minutes in this table |

### What this entry says about the pricing split

**Fourteen of the sixteen rows transfer.** That is the highest Layer 1 share of any entry in this
log, and it is not luck: the QC layer *is* Layer 1 by construction, so building it converts
would-be Layer 2 work into reusable rules. The two that do not transfer are both **third-party
format archaeology** — a 2016 library's NumPy assumptions, and one Israeli monitoring programme's
spreadsheet labels — which is exactly where the log has predicted non-transferable cost every time.

⚠ **The cheapest row is the one that decided a variable.** Naming land adjacency as Variable H's
likely confound cost 45 minutes and is the only reason a 0.620 K pattern reproducing at r = 0.999
was reported as confounded rather than as a discovery. **A pre-registration that only names
thresholds is half a pre-registration.**

---

## Template for the next entry

```markdown
## YYYY-MM-DD — <variable or layer>

| Component | Why unforeseeable | Cost | Transfers? |
| --- | --- | --- | --- |
|  |  |  |  |

### What it needed that WAS anticipated
```

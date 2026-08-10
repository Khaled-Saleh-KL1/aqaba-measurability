# Marine species — a bracket, and what an inadequate mask does

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.biodiversity --write`  
> **Scope:** north stretch, lon 34.90–35.14, lat 29.35–29.55  
> **Provenance tier:** INGEST+ADD — someone measured, we QC'd and fused  
> **Fitness:** FIT for a presence inventory and a bounded richness claim; NOT FIT for abundance, trend, or any Jordanian-waters claim  
> **Audience:** ASEZA; World Heritage state-of-conservation reporting  
> **Generated:** 2026-08-10

## The number

**1,057 – 1,629 marine species** over the north stretch.

**It is a bracket, not a count, and both ends are over the same 39,930 records.** The lower end
asks *was this observed in water*; the upper asks *is this taxon marine*. Neither question is the
other, and the honest output is the pair.

| route | species | scope |
|---|---|---|
| lower — geometric, in water on the 20 m mask | 1,057 | north stretch |
| upper — taxonomic, OBIS `is_marine` at species rank | 1,629 of 1,641 (99.3%) | north stretch |
| gulf-wide taxonomic, reported separately | 2,225 of 2,237 (99.5%) | `GULF` (GOA_FULL) |

⚠ **The gulf-wide figure is a different claim, not a wider version of the same one.** It is
taxonomic only — no geometric filter — and it covers a box four times the area across four
countries' waters. It is not an end of this bracket.

## ⚠ What no row here supports

**No trend.** Occurrence is not abundance: a rising count is a rising number of surveys. There is
no time axis in these data that means what a time axis usually means.

**No Jordanian inventory.** `GOA_FULL` spans Jordanian, Israeli, Egyptian and Saudi waters, and the
north stretch still spans two.

**No absence claim.** A species missing from the box was very likely never looked for there.

## Methods — and the worked example of an inadequate mask

The identical **39,930** records were run through two water masks differing only in resolution:

- **20 m** Sentinel-2 NDWI: **93.1%** called water
- **1.8 km** ETOPO: **32.6%** called water

The gap is **24,390 records (61.1%)**
that are water at 20 m and land at 1.8 km, and what it deletes is overwhelmingly **Teleostei —
22,124 reef-fish records**, because marine biodiversity in
this basin lives in the first hundred metres of water and a 1.8 km cell puts that entire zone on
land.

⚠⚠ **The coarse mask returns 566 species. That figure is banned as a result.**
It sits **outside** the bracket, which makes it a mask artefact rather than a conservative estimate,
and it is reproduced here only to show what an inadequate mask does. **A water mask must be finer
than the coastal length-scale of the records it clips.**

⚠ The comparison excludes **2,110** in-box records that lie outside the
20 m composite's footprint. It is defined only where both masks have an opinion; including them
edge-clamps a verdict onto records the fine mask never saw.

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.biodiversity --write`. Every figure above comes from that command; none is typed in here.

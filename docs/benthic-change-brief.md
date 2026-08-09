# Scoping Brief — Variable F: Benthic Change

**For:** Claude Code, starting from zero context.
**Scope:** Gulf of Aqaba, Jordanian coast, with the Aqaba Marine Reserve as the priority area.
**Status:** exploration. Nothing is claimed until a gate passes.
**This is the last untested variable.** Everything else on Jordan's monitoring list now has a verdict with a named mechanism.

---

## 0. Read first

1. **`RESULTS.md` is canonical.** Nothing here overrides a number a command prints.
2. **`decisions.md` rules apply unchanged.** In particular:
   - Score every predictive claim against climatology, never raw R²
   - Block cross-validation by year, never random
   - Register any threshold or parameter search before running
   - Split by year or era before believing a pooled statistic
   - **A null indicts the implementation as well as the hypothesis**
   - **A matchup count estimated from a different product is not a matchup count**
   - **Check temporal ordering before believing an event-response result**
   - **When two routes to the same quantity exist, compute both and compare**
   - A number is real only if a command prints it

---

## 1. Why this variable, and why now

### The evidence comes from our own failure

Gate B (turbidity) reported that the reef band's **spatial excess is 19.2×** the deep-water reference, while its **temporal anomaly is only 1.60×** — the brightest 5% of pixels are the same shallow sand in every scene.

We recorded that as contamination. **For a seafloor product it is the signal.**

Without intending to, we measured that the bottom in Aqaba produces a strong, stable, repeatable optical signature at 10 m across a 34-pixel-wide band. That is the precondition for benthic work, and it is already demonstrated in our own data rather than assumed.

### The constraint that killed turbidity does not bind here

| | Turbidity (failed) | Benthic change |
|---|---|---|
| What varies | Water column, day to day | Seafloor, year to year |
| Cadence needed | Daily | A few clean scenes per year |
| Our clean-scene rate | ~29/yr — **fatal** | ~29/yr — **ample** |
| Summer blindness (67.3% glint) | Fatal | Tolerable — use winter scenes |
| Signal strength | 1.16–1.60× noise | 19.2× spatial excess, measured |

Glint removes 67.3% of scenes and blinds April–September. For an annual product built from winter composites, that is a scheduling constraint rather than a kill.

### And there is a policy hook

In the UNESCO conservation-status assessment, coral reefs, terrestrial and open-sea ecosystems were rated **Good** — **seagrasses were rated Fair**, the only ecosystem below Good in the property. There is also an active programme training Reserve staff in remote sensing and GIS for long-term monitoring, so ASEZA is being prepared to consume exactly this kind of output.

---

## 2. ⚠ What already exists — read before scoping anything

**Global benthic mapping is done. Do not propose to do it again.**

- The **Allen Coral Atlas** maps the world's shallow coral reefs — geomorphic zonation and benthic habitat at **5 m resolution**, from PlanetScope composites, produced by a machine-learning approach trained on a global reference dataset. Free via Google Earth Engine (`ACA/reef_habitat/v2_0`).
- The Atlas also mapped **global shallow seagrass at 10 m from Sentinel-2**, for **2019–2020 and 2023–2024**.
- Comparable regional work exists in the northern Red Sea: 438 km² near NEOM mapped with Sentinel-2 and a hierarchical Random Forest, validated by drone surveys at 12 locations, reaching **84.15% geomorphic and 72.97% benthic accuracy**.

**First task is therefore to check whether Aqaba is covered**, and at what date. Assume it is until proven otherwise.

### What is genuinely open

1. **Change over time.** The Atlas is a handful of epochs, not a series. Nobody has an annual benthic change record for Aqaba.
2. **Local validation of a global product.** The Atlas is globally trained. Whether it is correct *here* is unknown — and checking a global product against local conditions is exactly what this project's instrument does.
3. **Seagrass specifically.** The Atlas includes seagrass in the benthic map **only where it is part of a coral reef**, so standalone seagrass beds may be under-represented.

### ⚠ The blocker that constrains everything below

**Field data are required for training and validating benthic maps.** We have none. No drone surveys, no photo transects, no benthic cover records.

Consequences, and they are not negotiable:

- ❌ **Classification is out.** We cannot say "this pixel is coral" without labels.
- ✅ **Relative change detection is in.** "These pixels changed spectrally between 2016 and 2026" requires no labels.
- ✅ **Comparison against the Atlas is in.** We can test whether an independent global product agrees with what we measure.

Scope this as **Layer 1 change detection**, not habitat mapping. Say so in every output.

---

## 3. Gates

Run in order. Stop at the first failure. **Nothing is built before Gate F1 reports.**

### Gate F1 — Is Aqaba already mapped, and at what dates? *(hours)*

1. Query `ACA/reef_habitat/v2_0` on Earth Engine over the Aqaba box. Report coverage, classes present, and epoch dates.
2. Check the Atlas seagrass layers (2019–2020, 2023–2024) for coverage.
3. Search for any other published benthic map of the Jordanian coast.

**This does not kill the variable** — it defines the gap. Record precisely what exists so we never claim to have produced it.

**Deliverable:** a coverage statement, and a written definition of what remains unmapped or unmeasured.

### Gate F2 — Is the bottom actually visible, and to what depth? *(1 day)*

The 19.2× spatial excess proves *a* bottom signal. It does not prove the signal is depth-resolved or usable for change.

1. Build a **depth-invariant index** from paired Sentinel-2 bands (blue/green is standard for clear water) so bottom type can be separated from depth. Register the band pair and the method before computing.
2. Report the **maximum depth at which bottom reflectance is distinguishable from the deep-water reference**. In water with a 24 m median Secchi, expect roughly 15–25 m, but measure it rather than assuming.
3. Report **how much of the Reserve falls above that depth limit.** The Reserve runs ~350 m from shore on a steep slope, so a substantial fraction may be below optical depth.

**Kill condition:** if less than ~25% of the Reserve area is optically visible, the product covers a fringe rather than the property. Report the fraction as a number either way — it is a Layer 1 finding in its own right.

### Gate F3 — Is the signal stable enough that change would be detectable? *(1–2 days)*

This is the equivalent of "does the coast actually change", and it is where turbidity died.

1. Build **annual winter composites**, 2016–2026, from glint-free Sentinel-2 scenes. Use the winter half deliberately — that is when the glint-free scenes are (Oct–Mar: 22.4/yr; Apr–Sep: 1.9/yr).
2. Measure the **year-to-year repeatability of the depth-invariant index over pixels expected to be static** — bare deep sand, hard substrate away from the reef. That variability is the **noise floor**.
3. Measure the **actual year-to-year variation across the reef band.**
4. Report the ratio.

**Kill condition:** if reef-band variation does not clear its own noise floor by a registered margin, benthic change is not detectable at this resolution. Register the margin before running — D1 used 7.9× against a flip-flop floor; use a comparable construction and state it.

⚠ **Apply the Sentinel-2 baseline 04.00 offset.** Every L2A product from January 2022 onward carries the undeclared −1000 reflectance offset. Uncorrected, it produces a step in 2022 that looks exactly like a real ecosystem change. This is trap #12 in `decisions.md` and it would land squarely in the middle of this time series.

⚠ **Tide stage.** The Gulf's tidal range is small, but a systematic difference in tide stage between composites shifts apparent shallow-water reflectance. Report the tide stage distribution per composite and flag it if the composites are not comparable.

### Gate F4 — Does anything actually change? *(1–2 days)*

Only if F3 passes.

1. Compute the change field across the Reserve, 2016 → 2026.
2. Report total area changed, its spatial distribution, and its direction.
3. **Cross-check against the Atlas.** Compare our change field with the Atlas's own 2019–2020 versus 2023–2024 seagrass layers where they overlap. Two independent routes to the same quantity — compute both and compare, per the standing method.
4. **Sanity-check against known events.** The coastal-change work already dated construction and port activity. Does benthic change cluster near known development, or is it uniform? Uniform change across a whole reserve is more likely an artefact than an ecosystem shift.

⚠ **Temporal ordering.** If a change appears to precede its putative cause, it is not that cause. This rule already overturned the flood signature result.

**Kill condition:** if change is indistinguishable from the noise floor, report a null with the detection limit stated — *we can detect a benthic change of X% area per year; nothing exceeded it over eleven years.* That is a valid baseline statement for a World Heritage property.

---

## 4. What the product would be, if the gates pass

In priority order. **None of these may be claimed before its gate passes.**

1. **An annual benthic change record, 2016–2026** — eleven epochs where the global Atlas has two or three. Direction and location of change, no habitat labels.
2. **An independent check on the Atlas** — does a globally trained product agree with local measurement here? Either answer is publishable-grade information for ASEZA.
3. **A detection limit** — the smallest benthic change measurable in this water, stated as a number. This is the Layer 1 output and it is valuable even if F4 returns a null.
4. **A seagrass-specific look** — the one ecosystem rated *Fair*, and the class the Atlas covers least well.

**Explicitly not:** habitat classification, coral cover percentages, or species-level anything. Those need field data we do not have.

---

## 5. Data sources — free, verified

| Source | For | Account |
|---|---|---|
| **Sentinel-2 L2A** (Copernicus Data Space) | 10–60 m, 2015–, the primary sensor | CDSE (free) |
| **Allen Coral Atlas** (`ACA/reef_habitat/v2_0`, Earth Engine) | Existing benthic and geomorphic map, 5 m | Earth Engine (free) |
| **Allen Coral Atlas seagrass layers** | 2019–2020, 2023–2024, 10 m | Earth Engine (free) |
| **Landsat 4–9** (Planetary Computer) | 30 m, 1984– — coarse for benthic, useful for context | None; anonymous SAS verified |
| Existing repo assets | 10 m land mask, glint detector, coastal-change machinery | Held |

**Reuse, do not rebuild:** the glint detector (deep-water NIR > 0.02), the Sentinel-2 10 m water mask, the reef-band geometry (34 px, ~~249~~ **233** pure-water thermal pixels — recounted against the gazetted polygon, RESULTS.md §2.26a), and the composite machinery from the coastal-change work.

> ⚠ **All three were reused and all three held.** The glint detector rejected 38.2% of winter scenes unchanged; the water mask became Gate F's coastline; the composite machinery became the winter-DII builder. **The 249 was the one number in this paragraph that turned out to be wrong, and Variable F is what found it** — the boundary this brief asked for in Gate F1 is the boundary that corrected Gate B1.

⚠ Landsat C2 on AWS is Requester-Pays. Use Planetary Computer.

---

## 6. Build order

```
FIRST — the cheap checks. Nothing built before these report.
  [x] F1  what already exists (Atlas coverage, dates, classes)   PASS — Aqaba IS mapped; 19.8%
  [x] F2  optical depth limit + % of Reserve visible             PASS — 29.7% vs a 25% bar

THEN — only if the Reserve is meaningfully visible
  [x] F3  noise floor vs actual year-to-year variation           FAIL — 0.94x vs a 2.0x bar
  [x] F4  the change field, cross-checked against the Atlas      NULL — detection limit reported
```

Two variables in this project cost time by building before checking. Do not make it three.

**It did not become a third.** The order held: F1 cost hours and returned the gap as a number,
F2 and F3 were built on one shared streaming pass over 267 scenes, and F3's failure stopped F4
from being built as a product. Nothing was built before its gate reported.

---

## 7. Definition of done

- [x] F1 reported — 533 benthic + 230 geomorphic Atlas polygons; **19.8% of the gazetted marine
      band is mapped**, so the gap is the other 80%. Atlas seagrass on this coast: **2 polygons,
      800 m²**
- [x] F2 reported — **29.7% of the Reserve optically visible** (0.806 km² of 2.713), visibility
      82.5% → 0% between the shore and 350 m. ⚠ **Depth in metres is NOT reported**: ATL24 is
      empty within 133 km, GEBCO cannot resolve a 350 m band, and saying so is the finding
- [x] F3 reported — floor **0.1548**, reef-band variation **0.1449**, **ratio 0.94× against a
      registered 2.0× margin → FAIL**; depth-matched 0.80–1.13, and not a sampling limit
- [x] F4 reported — **null**, with the detection limit at **11.2% of the visible Reserve per
      winter step (0.090 km²/yr)**, nothing exceeding it in eleven years
- [x] Cross-check against the Atlas performed and reported — **we see 89% of what the Atlas maps**
      (0.477 of 0.538 km²) plus 0.328 km² it does not. ⚠ The **seagrass** comparison the brief
      asked for is **not obtainable through the free route**: the anonymous GeoServer serves
      benthic and geomorphic only, and that was registered before it was attempted
- [x] `RESULTS.md` §2.25 and `NUMBERS.md` §4e updated, with a source command per figure
- [x] The rebuild log — `RESULTS.md` §2.25g. **Every diagnostic rule transferred and not one
      instrument did**: a gazetted boundary from a scanned figure, a national grid mislabelled in
      its own source, an index with a *fitted* parameter, a per-scene atmospheric-correction gate,
      a metadata-lied probe, circular statistics, and a morphology permutation null

---

## 8. What may NOT be claimed

- **Not** habitat classification, coral cover, or species. No field data
- **Not** that we produced a benthic map. The Allen Coral Atlas exists and covers this at 5 m
- **Not** change without correcting the Sentinel-2 baseline 04.00 offset
- **Not** change below the measured noise floor
- **Not** anything about parts of the Reserve deeper than the measured optical limit
- **Not** attribution of change to a cause without the temporal-ordering check

---

## 9. Framing note

This is the eighth variable tested and the last one available. Two have produced Layer 2 products — chlorophyll and sea temperature. One produced a chronology — coastal change. Four produced quantified negatives with named mechanisms.

If F fails, the honest close is a complete answer to a real government commitment: *of the nine variables Jordan named on inscription, here is what a satellite can deliver in this specific water, here is what it cannot, here is the mechanism in each case, and here is the instrument you would need instead.*

Nobody else has that, and it does not require this gate to pass.

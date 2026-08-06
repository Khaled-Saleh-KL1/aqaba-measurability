# Scoping Brief — Is the System Variable-Agnostic?

**Question:** we built a measurement-reliability pipeline and tested it on chlorophyll. Does it transfer to other variables — starting with turbidity and suspended sediment — and does that make it a business?

**Status:** exploration. Nothing here is claimed until a gate in §3 passes.

**Standing rules from `closing-brief.md` §5 apply unchanged.** Score against climatology, block by year, register searches, split by era before believing a pooled statistic, and assume a null indicts the implementation as well as the hypothesis.

---

## 1. The thesis

The pipeline is two products with different transfer properties. Keep them separate in every document and every pitch.

```
                    ┌─────────────────────────────────────┐
                    │      LAYER 1 — THE DIAGNOSTIC       │
                    │   "can this be measured here?"      │
                    │                                      │
                    │  • how often can you see the water  │
                    │  • how long are the blind gaps      │
                    │  • how fast does the signal change  │
                    │  • how much is just the calendar    │
                    │  • is the AOI bigger than a pixel   │
                    │  • what sensor would fix it         │
                    │                                      │
                    │  RUNS ANYWHERE · needs no ground    │
                    │  truth · already done on 23 basins  │
                    └──────────────────┬──────────────────┘
                                       │
                              if the answer is yes
                                       │
                    ┌──────────────────▼──────────────────┐
                    │    LAYER 2 — THE CALIBRATED BUILD   │
                    │   "here is the number, and how      │
                    │    confident we are"                │
                    │                                      │
                    │  • validate against in-situ         │
                    │  • correct sensor bias              │
                    │  • calibrated uncertainty           │
                    │  • provenance on every day          │
                    │                                      │
                    │  NEEDS LOCAL GROUND TRUTH ·         │
                    │  Aqaba only, or client-supplied     │
                    └─────────────────────────────────────┘
```

Layer 1 is the cheap, repeatable, everywhere product. Layer 2 is the expensive, defensible one. **The business is selling Layer 1 broadly and Layer 2 where ground truth exists.**

---

## 2. What transfers and what does not

Audited honestly against what the chlorophyll build actually contains.

### Transfers unchanged — variable-independent

| Component | Why it doesn't care what it's measuring |
|---|---|
| Skill scoring against day-of-year climatology | Pure statistics |
| Year-blocked cross-validation | Pure statistics |
| Registered search + permutation with the search priced in | Methodology |
| Era/split checks before believing a pooled statistic | Methodology |
| Gap distribution and decorrelation diagnostics | Operates on any time series |
| Verification log schema and leakage guards | Bookkeeping |
| Provenance labelling (observed / recent / climatology) | Bookkeeping |
| Shrinkage rather than copying for persistence | General estimator theory |
| Bounding-box ingest and AOI pixel-count check | Geometry |

**This is the part that took fifteen days. It is done and it is free for every new variable.**

### Must be rebuilt per variable

| Component | Why |
|---|---|
| The retrieval algorithm | Chlorophyll uses blue-green; turbidity uses red/NIR |
| Sensor and product choice | MODIS 4 km vs Sentinel-2 10 m |
| Atmospheric-correction failure modes | Different bands fail differently |
| Ground-truth instrument | Bottle chlorophyll vs a turbidity meter |
| Plausible-range and contamination checks | A 29 mg m⁻³ chlorophyll is absurd; a 29 NTU turbidity is a Tuesday |
| Climatology shape | Turbidity is event-driven, chlorophyll is seasonal |

**Estimate: ~70% carries, ~30% is new work per variable.** For turbidity that is days-to-weeks, not months — but it is not zero, and it must be scored from scratch.

### Does NOT transfer at all

Layer 2 outside Aqaba. Bias correction and validation both require local in-situ measurements. Without them you have Layer 1 only. **Say this explicitly in any pitch** — claiming a calibrated product for a basin with no ground truth is the one overclaim that would destroy the project's credibility.

---

## 3. Gates — nothing is claimed until these pass

Run in order. Stop at the first failure.

### Gate A — coverage. Two hours. Do this first. → **RUN 2026-08-07: FAILS AS WRITTEN**

> ## ⚠ Gate A result — and the gate itself is the finding
>
> **Run:** `python -m aqaba_chl.turbidity.gate_a` · census at `data/processed/s2_scene_census.csv`
> · guards `tests/test_gate_a.py` · 1,502 products, tile 36RXT, 2016-01-01 → 2026-08-04,
> queried unauthenticated from the CDSE catalogue (search needs no account).
>
> | | usable days | share of axis | median gap |
> |---|---|---|---|
> | any scene | 587 | 15.2% | **5 d** |
> | cloud ≤ 40% | 510 | **13.2%** | 5 d |
> | cloud ≤ 10% | 425 | **11.0%** | 5 d |
> | **MODIS, the named bar** | — | **31.0%** | 2 d |
>
> **VERDICT: FAIL against the kill condition as literally written.** 11.0–13.2% is below 31.0%
> at both thresholds. Per §9, that stops the exploration.
>
> ### But the failure is orbital, not local — and that changes what it means
>
> | | |
> |---|---|
> | 2022+ day share (all satellites flying) | **19.6%** |
> | Theoretical ceiling at 5-day revisit | **20.0%** |
> | **Sentinel-2 is delivering** | **98% of its physical maximum over this basin** |
> | Median scene cloud cover | **0.61%** |
> | Days lost to cloud at ≤40% | 13.1% |
>
> **Aqaba is close to a best case for Sentinel-2.** The acquisition is near-perfect and the sky
> is among the clearest anywhere. Nothing about this basin caused the failure.
>
> ⚠⚠ **Sentinel-2 cannot see more than 20% of days anywhere on Earth at this latitude, and the
> bar is 31%. So no Sentinel-2 product could ever pass this gate** — not here, not in the Red
> Sea, not in the Gulf. A gate that every candidate fails by construction is not measuring the
> candidate. This is standing rule 5 — *a null indicts the implementation as well as the
> hypothesis* — applied to a gate rather than to a model.
>
> **The decision is a scoping one and is deliberately left open here:** either accept the kill
> and stop, or re-specify the bar against a cadence turbidity actually needs. The second is
> legitimate — §4 of this document already argues plumes persist and that this is a measurement
> not a forecast, so a 5-day cadence may be entirely adequate — but **re-specifying a bar after
> seeing the number that failed it is exactly the move this project's rules forbid doing
> quietly.** It needs a human decision, recorded, before Gate B is touched.
>
> ### Two side findings
>
> **1. The archive gaps are a catalogue artefact, not missing acquisitions.** The four largest
> holes are 275 d, 185 d, 100 d and 95 d — and they begin on 2017-06-30, 2020-03-31, 2019-06-30
> and 2021-03-31. **Every one starts on a quarter boundary.** That is an indexing or reprocessing
> pattern, not weather and not orbit. The full-window figure of 15.2% therefore understates real
> availability; **the 2022+ figure of 19.6% is the honest current rate.**
>
> **2. Gate C's first bullet already passes** — checked out of sequence because it costs seconds
> and materially informs the decision above, not because Gate A passed. The NMP coastal cruise
> files carry **`Sechi_depth(m)`: 1,223 measurements, 15 years (2004–2018), 8 stations**, median
> 24 m. So a validation route for water clarity **exists and is substantial**, which is the
> outcome that could have been fatal and is not. There is no turbidity, beam-attenuation or TSS
> column anywhere in the record — Secchi is the whole of it.
>
> ⚠ **Sun-glint fraction is not reported.** It is not in catalogue metadata and cannot be
> assessed without opening imagery. §3 asks for it at Gate A; the honest answer is that it
> belongs to Gate B. Reported as unmeasured rather than estimated.

### Gate A — coverage. Two hours. Do this first.

Count usable Sentinel-2 scenes over the Aqaba reef band, 2016–present.

- Cloud-masked usable scene count per year
- Gap distribution between usable scenes
- Valid water pixels inside the reef band after land and cloud masking
- Sun-glint affected fraction

**Kill condition:** if usable revisit is worse than MODIS's effective coverage, turbidity is not a viable product here and the exploration stops. This is the same check that has been skipped twice in this project and bitten twice.

### Gate B — signal exists and is resolvable → **RUN 2026-08-07: bullets 1 and 3 FAIL**

> ## Gate B result — and Gate A cannot be reached
>
> **Run:** `python -m aqaba_chl.turbidity.gate_b` then `...gate_b_report` · 743 scenes searched,
> **712 read**, series at `data/processed/s2_reef_series_v2.csv` · guards `tests/test_gate_b.py`
>
> | bullet | verdict |
> |---|---|
> | ≥10 pixels across the reef band at 10 m | ✅ **PASS — 34 pixels**, exactly the ~30 §4 predicted |
> | sun-glint fraction (moved here from Gate A) | ✅ measured — **67.3% of scenes** |
> | turbidity varies more than sensor noise | ❌ **FAIL — 1.16–1.60× the noise floor** |
> | a known event shows up as a visible anomaly | ❌ **FAIL — no response to the largest flood in the record** |
>
> ### Sun glint is the binding constraint, and no cloud metric can see it
>
> | filter | usable days |
> |---|---|
> | catalogue, any scene | 15.2% |
> | after cloud ≤ 40% | 13.2% |
> | **after cloud AND glint** | **4.8%** |
>
> **Glint removes 2.75× more scenes than cloud does.** Gate A's 19.6% was an upper bound by a
> factor of ~3. Clean scenes have median sun elevation **40.2°** and deep-water NIR **0.012**;
> glinted scenes **67.7°** and **0.058** — a clean physical separation, since glint is a mirror
> reflection and therefore spectrally flat while clear water falls steeply blue→NIR.
>
> **And it is seasonal to the point of being disqualifying:**
>
> | month | J | F | M | A | M | J | J | A | S | O | N | D |
> |---|---|---|---|---|---|---|---|---|---|---|---|---|
> | clear scenes in 9.6 yr | 42 | 28 | 21 | 4 | 2 | 4 | 6 | **0** | 2 | 24 | 49 | 51 |
>
> **Oct–Mar: 22.4 clear looks/year. Apr–Sep: 1.9/year. August: zero in 9.6 years.**
>
> ### Why bullet 1 fails, and it took two estimators to be sure
>
> The first index — reef-band **median** minus deep-water median — showed a 6.9× variance ratio
> against the reference. But a median over a 9 km band is the wrong estimator for a point-source
> plume: it dilutes exactly what it should find, which is the same class of error as an unshrunk
> persistence estimator. So it was re-run with the statistic a detector actually uses, the
> **within-scene spatial excess** (p95 − median of the same pixels in the same scene), which
> cancels every scene-wide additive term — glint offset, aerosol, and the static bottom all move
> the whole band together.
>
> | | reef | deep-water reference | ratio |
> |---|---|---|---|
> | spatial excess, median | 0.0653 | 0.0034 | **19.2×** |
> | **its temporal anomaly, sd** | **0.0200** | **0.0125** | **1.60×** |
>
> **That gap is the finding.** The reef band has large *spatial* structure — 19× the reference —
> and almost none of it varies in time. It is static bathymetry and habitat: the brightest 5% of
> the band is the same shallow sand in every scene. The **temporal** anomaly sits at 1.16–1.60×
> the noise floor of water that should not change at all. In blue it is 1.16× — indistinguishable.
>
> ### Why bullet 3 fails
>
> The largest regional flood in the record — the Jordan flash floods of **25 October 2018** —
> produced no detectable response at the nearest clear scene, three days later:
>
> ```text
>   2018-10-13   -0.1 sigma      2018-11-07   +0.3 sigma
>   2018-10-28   -0.2 sigma   ← 3 days after the flood
>   2018-11-02   -1.5 sigma      2018-11-17   +0.6 sigma
> ```
>
> ⚠ **Caveat, stated because it weakens the test:** those floods were centred on Petra and the
> Dead Sea, not demonstrably on the Aqaba catchment. This is the largest candidate event in the
> record, not a confirmed local one. No confirmed local dredging or discharge event was available
> to test against.
>
> And the largest anomalies in the whole record remain glint-correlated: **+6.9σ in a 62%-glinted
> month, +5.7σ in a 92%-glinted month.** The largest excursion in a low-glint month is only +2.5σ.
>
> ### ⚠⚠ Gate A cannot be judged, and reporting it as FAIL would be reporting a number that does not exist
>
> The re-specified bar compares revisit against **the signal's decorrelation time**. Both indices
> return an "e-folding" of 2.8–3.6 days — but the autocorrelation is not a decay curve:
>
> ```text
>   lag        5d      10d     15d     20d     30d     45d
>   red     -0.111  +0.025  +0.275  -0.362  +0.373  +0.319
>   blue    +0.128  +0.012  +0.086  +0.083  +0.052  +0.119
> ```
>
> That is noise. The "e-folding" is pure interpolation between r = 1 at lag 0 and r ≈ 0 at the
> shortest lag the 5-day orbit can measure. It means **"no detectable autocorrelation at any lag
> ≥ 5 days"** — which is not the same statement as "the memory is 3 days", and only the second
> would license a Gate A verdict.
>
> **With no detectable signal there is no decorrelation time, so the bar has nothing to compare
> against.** Gate A is *unreachable*, not failed. Recording it as a FAIL would attribute to the
> sensor a limitation that belongs to the phenomenon — or to our ability to see it.
>
> ### What this does and does not close
>
> **Closes:** a *basin-scale* clarity-change product for the Jordanian reef band from Sentinel-2.
> The record cannot support one, and the reason is threefold — glint costs two thirds of scenes,
> the summer half-year is blind, and what survives shows no temporal structure above noise.
>
> **Does not close**, and these are named so they are not mistaken for tested:
>
> - **A point-source detector at a known outfall.** Everything here is a statistic over a 9 km
>   band. A detector watching a specific discharge point, with its own local reference, is a
>   different and much easier problem. **Untested — we do not have outfall coordinates.**
> - **Glint correction.** Standard in shallow-water reef remote sensing (NIR-based methods) and
>   could recover part of the 67%. Not attempted.
> - **A sensor with a different overpass or tilt.** The glint geometry is structural to
>   Sentinel-2's ~10:30 overpass at this latitude, not a property of the water. **This is a Layer 1
>   answer in its own right: "what sensor would fix it" — one that does not look at the specular
>   point in summer.**
> - **Whether events simply are rare here.** An arid coast with no rivers and a small port may
>   genuinely have little to detect. "No events found" and "events undetectable" are different
>   claims and this run cannot separate them.

### Gate B — signal exists and is resolvable

- Does measured turbidity vary more than sensor noise across the record?
- Is the reef band ≥ 10 pixels wide at 10 m? (It should be ~30 — that's the entire premise)
- Does an obvious event (a known storm, a dredging period, a flood) show up as a visible anomaly?

**Kill condition:** if a known event produces no detectable signal, the retrieval is not working.

### Gate C — validation possible

- Does the NMP record contain turbidity, Secchi depth, or beam attenuation?
- If not, is a handheld turbidity meter plus a boat feasible? (Secchi disk ≈ $30, meter ≈ few hundred)
- Is there any historical turbidity measurement for this water at all?

**Kill condition:** no validation route means Layer 1 only for turbidity. Not fatal — but it must be stated, not glossed.

### Gate D — the diagnostic reproduces → **PARTIALLY ANSWERED by running Gates A–B**

> Gate D asks for the honest measure of how agnostic the system really is. Running a second
> variable end to end produced that measure as a side effect, so it is recorded here even though
> Gate B failed and the sequence formally stops.
>
> **Carried over unchanged — the §2 "transfers" list held up:**
>
> | Component | Reused verbatim |
> |---|---|
> | Anomaly construction against a fitted seasonal baseline | ✅ |
> | Decorrelation / e-folding estimator | ✅ same function, same definition as chlorophyll's |
> | Gap and day-share statistics | ✅ same definitions as `RESULTS.md` §1.1 |
> | "Split by era before believing a pooled statistic" | ✅ caught the glint-month correlation |
> | "A null indicts the implementation" | ✅ forced the second estimator, then the noise floor |
> | Registering a threshold before looking | ✅ the glint cut, set from physics |
>
> **Had to be built new — and one of them was NOT on the §2 "must be rebuilt" list:**
>
> | Component | On the §2 list? |
> |---|---|
> | Retrieval bands (red/NIR instead of blue-green) | yes, predicted |
> | Sensor and product choice (S2 10 m vs MODIS 4 km) | yes, predicted |
> | Plausible-range and contamination checks | yes, predicted |
> | **Sun-glint detection and filtering** | ⚠ **NO — this was missed entirely** |
> | **Distance-from-shore masking / land adjacency at 10 m** | ⚠ **NO — chlorophyll never needed it** |
>
> ⚠ **The 70/30 estimate in §2 was optimistic in kind, not just in degree.** The statistical
> machinery did transfer, essentially free, exactly as claimed. But the two components that
> **decided the outcome** — glint and nearshore masking — were both absent from the list of things
> that needed rebuilding. The lesson is that what must be rebuilt per variable is not predictable
> from the previous variable, because each new variable brings failure modes the old one never
> had. **Budget for unknown-unknowns in the retrieval layer, not just for known new work.**
>
> **So the agnosticism claim, stated honestly:** the *diagnostic* is variable-agnostic — every
> statistic in Layer 1 ran on a new variable without modification and produced an interpretable
> answer, including the answer "no". The *retrieval* is not, and its per-variable cost cannot be
> estimated from the outside. §7's prohibition stands: agnosticism is demonstrated for the
> measurement-reliability layer only, and Gate B did not pass, so nothing broader may be claimed.

### Gate D — the diagnostic reproduces

Run the existing Layer 1 diagnostic on turbidity. Report coverage, gaps, decorrelation, climatology fraction. **If the pipeline runs on a new variable with only the retrieval swapped, the agnosticism thesis is demonstrated.** If it needs structural changes, document exactly what and why — that's the honest measure of how agnostic it really is.

---

## 4. Why turbidity is the right first test

Three reasons it is easier than chlorophyll, and they map onto the three things that beat you:

| What beat you on chlorophyll | Why turbidity avoids it |
|---|---|
| 4 km pixels vs a 5–25 km gulf | Sentinel-2 at 10 m → ~30 pixels across a reef band under 300 m wide |
| Atmospheric correction wrecked the blue-green bands | Sediment scatters strongly in red/NIR, where AC error is smallest |
| Signal memory (~5 d) close to revisit | Plumes are spatially coherent, tied to a fixed outfall, and persist |

Plus a fourth: **you are measuring, not forecasting.** No skill score to beat, no baseline to clear. "Here is the plume today" is a measurement.

**Honest counterweight:** turbidity retrieval in optically shallow water over bright carbonate sand is genuinely hard — bottom reflectance contaminates the water signal. Aqaba's reef band is exactly that environment. Expect this to be the main technical obstacle and budget for it.

---

## 5. Variable portfolio — ranked by feasibility here

Only for scoping. Nothing below is claimed.

| Variable | Sensor | Feasibility in Aqaba | Who cares |
|---|---|---|---|
| **Turbidity / suspended sediment** | Sentinel-2 10 m | **High** — strong signal, right bands | ASEZA, desalination, port |
| **Benthic / reef habitat change** | Sentinel-2 10 m | **High** — very clear water, established methods | ASEZA, marine park |
| **Satellite-derived bathymetry** | Sentinel-2 10 m | **High** — clarity is ideal for it | Port, coastal planning |
| **Thermal surface plumes** | Landsat TIRS ~100 m | Medium — see caveat | Desalination, power |
| **Shoreline / coastal change** | Sentinel-2 time series | Medium — slow-moving, long record | ASEZA, planning |
| Chlorophyll | MODIS 4 km | Done. Modest | — |
| CDOM / dissolved organics | Sentinel-3 | Low — optically complex, no ground truth | — |
| Surface salinity | SMOS/SMAP ~40 km | **Not viable** — coarser than the gulf | — |
| Oil/surface films | Sentinel-1 SAR | Untested — different sensor family entirely | Port |

⚠ **Critical caveat on brine.** Desalination brine is *denser* than seawater and sinks. It may have little or no surface optical or thermal signature. Do not promise brine-plume detection from satellite. What you can legitimately offer is **turbidity and sediment in the discharge zone, plus the pre-discharge baseline** — which is what the lender obligation actually asks for. Verify the physics before any claim.

---

## 6. The business model, if the gates pass

**Layer 1 — diagnostic.** Per basin, per variable. *"Can this be measured here, how well, what would it cost to do better."* No ground truth needed. Precompute broadly rather than running per client — that is what makes it a product rather than a service.

**Layer 2 — calibrated build.** Where ground truth exists or a client can supply it. Validated, bias-corrected, calibrated uncertainty, honest provenance.

**Layer 3 — baseline archive.** The historical record for a specific water body, processed and validated. Cannot be generated retroactively. This is the one with an existing obligation behind it.

The pitch sentence, only if the gates pass:

> Point us at a stretch of water and a thing you want to know about it. We tell you whether it can be measured, how reliably, and what it would take. Where there are ground measurements, we build the calibrated product too.

---

## 7. What may NOT be claimed

- **Not** that the system is variable-agnostic until Gate D demonstrates it on a second variable
- **Not** that turbidity works in Aqaba until Gate A and B pass
- **Not** a calibrated product anywhere without local ground truth
- **Not** brine-plume detection — physics unverified, plume likely negatively buoyant
- **Not** that the chlorophyll skill numbers are impressive. They are small, real, and honestly scored. **The honesty is the achievement, not the magnitude.** Anyone who knows time-series work will recognise shrunk persistence as the standard estimator
- **Not** "algae bloom prevention." Aqaba is ultra-oligotrophic; the project's own work established the risk here is scarcity, not excess

---

## 8. Data sources — free, verified

| Source | For | Account |
|---|---|---|
| **Sentinel-2 MSI** (Copernicus Data Space) | Turbidity, sediment, bathymetry, benthic — 10–60 m, 5-day revisit, 2015– | Free CDSE account |
| **Landsat 8/9** (USGS EarthExplorer) | 30 m optical + ~100 m thermal, 2013–; Landsat archive extends to the 1970s for change detection | Free USGS account |
| **Sentinel-1 SAR** (CDSE) | Surface films, all-weather | Same CDSE account |
| MODIS Aqua (OB.DAAC) | Chlorophyll, long record | Held |
| Sentinel-3 OLCI (CMEMS) | Chlorophyll coverage | Held |
| ERA5 (CDS) | Wind, heat flux, radiation | Free CDS account |
| NMP in-situ | Ground truth — check for turbidity/Secchi | Held |

---

## 9. Sequence

```
  Gate A  ──►  Gate B  ──►  Gate C  ──►  Gate D  ──►  claim agnosticism
  coverage     signal      validation   diagnostic
  2 hours      1 day       1 day        1 day
     │
     └─► if it fails, stop. Turbidity is not viable here and
         that is itself a Layer 1 result worth reporting.
```

Total to a defensible answer: **under a week.** Do not build anything before Gate A.

---

## 10. Definition of done for this exploration

- [x] **Gate A run and reported — FAILS as written (§3).** The failure is orbital, not local:
      Sentinel-2 delivers 98% of its physical maximum here under one of the clearest skies on
      Earth, and its 20% ceiling sits below the 31% bar by construction.
- [x] **Bar re-specified 2026-08-07** by recorded decision: revisit must be shorter than the
      signal's own decorrelation time. Gates re-ordered so B runs first.
- [x] **Gate B run — bullets 1 and 3 FAIL**, bullet 2 passes (34 pixels), glint measured at 67.3%.
- [x] **Gate A unreachable**, not failed: with no detectable signal there is no decorrelation
      time for the bar to compare against.
- [x] Gate C bullet 1 answered: 1,223 Secchi measurements. **Clarity is the only validatable
      quantity** — there is no turbidity, beam-attenuation or TSS column in the record.
- [x] **A written statement of which components transferred and which did not** — Gate D above.
- [ ] Gates C (remaining bullets) and D formal run — **moot**: the sequence stops at B.
- [x] ~~A written statement of exactly which pipeline components needed changing~~ — Gate D above
- [x] **Layer 1 diagnostic output for turbidity, in the same format as chlorophyll** — day share,
      gap distribution, decorrelation, noise floor, all on the same definitions. Reported below.
- [x] **An honest paragraph on what the system can and cannot claim to be agnostic about** — Gate D

---

## 11. Layer 1 diagnostic — clarity, Jordanian reef band, in the chlorophyll format

The deliverable §10 asks for, in the same shape as `RESULTS.md` §1 so the two are comparable.

| | chlorophyll (MODIS 4 km) | **clarity (Sentinel-2 10 m)** |
|---|---|---|
| Record | 2002–2025, 24 yr | 2017–2026, 9.6 yr |
| Pixels across the target | ~4 across a 5–25 km gulf | **34 across a 300 m reef band** |
| Days observed | **31.0%** | 15.2% raw → **4.8% after glint** |
| Median gap | 2 d | **5 d** (orbital, not weather) |
| Dominant loss mechanism | cloud + narrow basin | **sun glint, 67.3% of scenes** |
| Seasonal blind period | none | **Apr–Sep, 1.9 looks/yr; Aug zero** |
| Anomaly memory | ~5 d e-folding, +0.24 at 14 d | **none detectable at ≥ 5 d** |
| Signal vs noise floor | climatology explains 63% | **1.16–1.60×, i.e. at the floor** |
| Verdict | forecastable, modestly | **not measurable at basin scale** |

**The instrument worked.** It was pointed at a new variable and returned a clear, negative,
quantified answer with the mechanism named — which is what §9 said a failure at this gate would
be worth: *"that is itself a Layer 1 result worth reporting."*

⚠ **What to tell ASEZA**, stated in the only terms the ground truth supports: *the Jordanian reef
band cannot be monitored for water-clarity change from Sentinel-2 at basin scale. Two thirds of
scenes are lost to sun glint, the April–September half-year is effectively blind, and what remains
shows no clarity variation above the sensor's own noise. A point-source detector at a known
discharge location remains untested and is a different, easier problem.*

If Gate A fails, that answer still has value: it tells you the reef band cannot be monitored optically at useful cadence, which is a Layer 1 finding and a real thing to tell ASEZA.

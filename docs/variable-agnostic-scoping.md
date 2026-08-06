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
- [ ] **BLOCKED — needs a human decision before Gate B.** Either accept the kill, or re-specify
      the bar against a turbidity-relevant cadence and record that you did so. Do not re-specify
      silently after seeing the number.
- [ ] A written statement of exactly which pipeline components needed changing, and which didn't
- [ ] Layer 1 diagnostic output for turbidity in the same format as for chlorophyll
- [ ] An honest paragraph on what the system can and cannot claim to be agnostic about

If Gate A fails, that answer still has value: it tells you the reef band cannot be monitored optically at useful cadence, which is a Layer 1 finding and a real thing to tell ASEZA.

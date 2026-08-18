# Build Brief — Underwater Light and High-Resolution Sea Temperature

**For:** Claude Code, starting from zero context.
**Scope:** Gulf of Aqaba, with priority on the Aqaba Marine Reserve boundary.
**Why now:** the Reserve was inscribed on the UNESCO World Heritage List on **25 July 2026**, and Jordan published its own monitoring priority list two weeks ago. Two items on that list are things we can attempt and have never tested.

---

## 0. Read this first

1. **Read `RESULTS.md`.** It is canonical. Nothing in this document overrides a number a command can print.
2. **Read `decisions.md`.** Every standing rule there applies here unchanged.
3. If a number below disagrees with `RESULTS.md`, `RESULTS.md` wins and this document is wrong.

### The rules that govern everything (from `decisions.md`)

1. Score every predictive claim against day-of-year climatology. Never raw R².
2. Cross-validate **blocked by year**. Never random splits — adjacent days correlate at r ≈ 0.69.
3. Register any search over thresholds, lags or hyperparameters **before** running, and price it into a permutation test.
4. **Split by year or era before believing any pooled statistic.** Three such checks in one day; two failed.
5. **A null indicts the implementation as well as the hypothesis.** Verify the estimator isn't discarding information before recording a kill. This has already reversed one kill in this project.
6. A step is not itself evidence of an artefact; an unexplained step with no within-era slope is.
7. **A number is real only if a command prints it.** One headline in this project existed in four markdown files and no code.
8. Report failed tests in the same document as successful ones.

---

## 1. Why these two variables

Jordan's official statement on the inscription commits to strengthening long-term environmental monitoring of nine things: **water quality, pollution, desalination discharge, sea temperature, salinity, turbidity, sedimentation, underwater light, and underwater noise.**

Mapped against what a satellite can deliver and what we have already tested:

| Their priority | Satellite-measurable | Our status |
|---|---|---|
| Water quality | Partly — chlorophyll, Kd, turbidity | Chlorophyll works (small, honest) |
| Pollution | SAR surface films only | Untested |
| Desalination discharge | Thermal maybe; brine sinks so optical probably not | Untested |
| **Sea temperature** | **Yes — Landsat TIRS ~100 m** | **← THIS BRIEF, Variable B** |
| Salinity | No — SMOS/SMAP ~40 km, coarser than the gulf | Not viable |
| Turbidity | Tested | **FAILED** (Gate B) |
| Sedimentation | Partly | Same failure mode |
| **Underwater light** | **Yes — Kd from ocean colour** | **← THIS BRIEF, Variable A** |
| Underwater noise | No — needs hydrophones | Not viable |

The Second Aqaba Marine Reserve Integrated Management Plan covers **2027–2030**, so it is being drafted now. Monitoring capability written into a plan beats monitoring capability pitched against one.

### Geography that decides everything below

The Reserve's marine boundary extends roughly **350 m** west of the mean high-water mark, over about **7 km** of coastline. That is the whole property.

- At Landsat TIRS 100 m: **3–4 pixels wide**. Marginal, and thermal adjacency from land is a real risk.
- At MODIS 4 km: **less than one pixel, and that pixel is land-contaminated.**
- The operational global thermal product monitoring this World Heritage site **physically cannot resolve it.** That is the strongest argument for Variable B — and also the reason Gate A1 exists.

---

## 2. Established facts to carry forward

Regenerate rather than trust. These come from prior runs in this repo.

**Assets in hand**
- 24-year MODIS chlorophyll record, 2,795 observed days, backfill validated independently (monthly-cycle r = +0.956)
- 509 CTD casts, 4 stations (A, B, OS, FF), 2004–2018 monthly, to 860 m — **each cast carries a temperature profile**
- Bottle chemistry: nitrate, phosphate, Chl_a
- **1,223 Secchi depth measurements, 8 stations, 15 years, median 24 m** — from the NMP coastal cruises
- Working nowcast: skill +0.270 at lead 1 down to +0.085 at lead 7, year-blocked, 21/24 years positive at lead 1

**Hard-won lessons that apply directly here**
- MODIS usable days 31.2%, median gap 2 d, longest 41 d. Anomaly memory e-folding ~5 days
- Sun glint removed 67.3% of Sentinel-2 scenes and **no cloud metric catches it**. Optical usable days fell 15.2% → 4.8%. April–September is effectively blind for reflected-light methods
- OLCI 300 m damps the true seasonal cycle by 40% while adding scene-level noise. Corrected by regression **shrinkage** (β ≈ 0.30), never quantile mapping
- Turbidity failed because the signal was 1.16–1.60× the noise floor: the reef band has enormous **spatial** structure (19.2× vs deep water) and almost none **temporal** (1.60×). The bright pixels are the same sand in every scene
- Eight silent data failures found so far, two of them in our own code. Assume the ninth exists

---

## 3. The two-layer structure

```
LAYER 1 — DIAGNOSTIC          runs anywhere, no ground truth, fixed price
  can this be measured here, how well, what would fix it

LAYER 2 — CALIBRATED BUILD    needs local ground truth, cannot be quoted in advance
  validated, bias-corrected, calibrated uncertainty, provenance per day
```

**Both variables in this brief have Layer 2 potential, which is rare** — Secchi validates Kd, CTD temperature validates SST. That is the whole reason they are worth attempting.

Gate D taught us that what must be rebuilt per variable is **not predictable from the previous variable**. Glint detection and 10 m shoreline masking decided the turbidity outcome and were on neither list. Expect at least one component here that nothing in the chlorophyll or turbidity build anticipated. Log it when it appears — that log is a commercial asset.

---

# VARIABLE A — UNDERWATER LIGHT (Kd)

## A1. What it is

The **diffuse attenuation coefficient**, Kd, in m⁻¹ — how fast light dims with depth. High Kd means murky; low Kd means clear. Kd(490) is the standard satellite product; Kd(PAR) is what biology cares about. **They are not the same and conversion is required — do not treat them as interchangeable.**

Secchi depth is the classic in-situ measure of the same physical property, which is why 1,223 Secchi readings make this a Layer 2 candidate on day one.

## A2. Why this may work where turbidity failed

Different question, different sensor, different scale, and it has ground truth:

| | Turbidity (failed) | Underwater light |
|---|---|---|
| Question | Detect a local anomaly | Measure a water-column property |
| Sensor | Sentinel-2 10 m | MODIS 4 km / OLCI 300 m |
| Scale | 300 m reef band | Basin |
| Record | 9.6 years | 24 years, already built |
| Ground truth | None (no turbidity column exists) | **1,223 Secchi measurements** |
| Glint exposure | Catastrophic (67.3%) | Same as chlorophyll — already characterised |

It also closes a scientific loop: the 2022 literature finding that **light** limits growth in the deeply-mixed northern Gulf is exactly where our Component B null landed. Measuring underwater light is not a pivot away from the science — it is the missing variable in it.

## A3. Gate A1 — does Secchi actually vary? → **RUN 2026-08-07: PASS**

> **`python -m aqaba_chl.light.gate_a1`** · guards `tests/test_light_thermal.py` ·
> 1,194 readings, 8 stations, 2004-01-21 → 2018-12-11
>
> | | value | kill threshold |
> |---|---|---|
> | median | 24.0 m | — |
> | **IQR** | **6.0 m = 25.0% of median** | **< 15% → stop** |
> | range | **4 – 42 m** | — |
> | CV | 0.190 | — |
> | seasonal amplitude | **4.2 m** | needs a coherent cycle |
>
> **PASS on both limbs, not one.** The spread is 25% of the median — well clear of the 15% bar —
> *and* the seasonal cycle is coherent: clearest in **October** (26.3 m), murkiest in **March**
> (22.1 m). Variable A is alive.
>
> **Where the variance lives:** seasonal 10.9%, interannual 6.1%, within-month residual 32.5% of
> total. Most of the variance is short-timescale — consistent with a hand-read disk, and a warning
> that per-cast matchups will be noisy even if the seasonal signal is real.
>
> ### Three things the gate turned up that were not asked for
>
> **1. ⚠ 29 readings of exactly 0.0 m, treated as missing.** A Secchi disk vanishing at the
> surface in water with a 24 m median is a sentinel, not a measurement. Counting them would have
> inflated the spread and could have flipped the verdict on its own. Guarded by a test.
>
> **2. ✅ No era step — and the within-era slopes agree.** Median 24.0 m before 2011 vs 25.0 m
> after (ratio 0.96), with slopes of **+0.287 and +0.239 m/yr** in the two eras. Standing rule 6
> is satisfied in the *reassuring* direction: consistent slopes across a boundary are a real
> trend, not an observer change. **The water has been getting clearer by roughly 0.25 m/yr.**
>
> **3. ⚠ No station is bottom-limited.** Maxima are 35–42 m and each occurs once or twice, so
> nothing is reading the seabed. §A6's censoring concern does not apply here. ⚠ **NorthBeach has
> exactly one reading** and must be excluded from anything per-station.
>
> ### ⚠ And one finding that changes what Kd can be validated against
>
> Clarity here is **not** a chlorophyll proxy. Correlating the two monthly climatologies gives
> **Pearson −0.125 (p = 0.70)**, Spearman −0.203 (p = 0.53) — directionally right at the March
> minimum, but not significant. In water this oligotrophic (0.10–0.26 mg m⁻³) phytoplankton
> contributes little to attenuation, so Secchi is driven by something else.
>
> **Good news and bad news together.** Good: Secchi carries information chlorophyll does not, so
> Variable A is not a repackaging of the existing product. Bad: **chlorophyll cannot be used to
> validate it**, and §A6's clear-water-floor warning is sharpened — the Kd signal we are asking a
> satellite to retrieve is close to that of pure water.

## A3-original. Gate A1 — does Secchi actually vary? **Run this first. Minutes, not hours.**

This is the single check that decides whether Variable A is alive.

Turbidity failed because nothing varied. Median Secchi is 24 m — very clear water. If Secchi ranges 22–26 m over 15 years there is nothing to measure and we stop here.

Compute and report from the NMP Secchi column:

- Full distribution: min, p5, p25, median, p75, p95, max
- Coefficient of variation
- Seasonal cycle: monthly means and its amplitude
- Interannual: annual means, and the range across years
- **Per station**, since 8 stations may behave differently
- The variance split: how much is seasonal, how much interannual, how much within-month noise

**Kill condition:** if the interquartile range is under roughly 15% of the median and there is no coherent seasonal cycle, Variable A stops here. Record it as a Layer 1 finding — *"underwater light in this water is effectively constant"* — which is itself worth reporting to ASEZA.

**Do not proceed to A2 until this is reported.**

## A4. Gate A2 — matchup feasibility → **RUN 2026-08-07: PASS, but only just and at ONE location**

> **`python -m aqaba_chl.light.gate_a2`**
>
> **1. Dates — clean pass.** Secchi runs 2004-01-21 → 2018-12-11 and **all 1,194 readings fall
> inside the MODIS era**. The zero-overlap failure that cost weeks on the CTD side does not recur.
>
> **2. Coordinates — 7 of 8, and the eighth is excluded rather than guessed.** Six map
> unambiguously to `config.NMP_STATIONS`; "JapGardens" maps to `NR` on the config's own comment.
> ⚠ **"Navy" has no defensible match** — no station in the methods table corresponds without
> guessing, and this project's config warns that a 2 km error selects a different pixel here.
> **Excluded: 171 readings, 14.3% of the record.** Resolving it would recover them.
>
> **3. Pixel validity — this is what decides the gate.** Water fraction of the pixel centred on
> each station, computed geometrically from a 10 m Sentinel-2 mask:
>
> | station | MODIS 4 km water | OLCI 300 m water |
> |---|---|---|
> | OpenSea | **0.964** ✅ | **1.000** ✅ |
> | WaterControlStation | 0.839 | **1.000** ✅ |
> | PhosphateTerminal | 0.778 | **1.000** ✅ |
> | Taba | 0.626 | 0.803 |
> | JapGardens | 0.564 | 0.943 |
> | NorthBeach | 0.418 | 0.171 |
> | FishFarms | 0.148 | **0.000** |
>
> **At MODIS 4 km exactly ONE station sits in a genuinely marine pixel.** Six of seven are 15–84%
> land. This is the constraint `config.NMP_STATIONS` already warned about — the whole network fits
> in 6.4 × 6.6 km, so a 4 km sensor spans it in four pixels and only one of those is water.
>
> **4. Matchup count — and the difference between the two numbers is the finding.**
>
> | | count |
> |---|---|
> | same-day matchups, all 7 stations | **316** ← pseudo-replication, do not use |
> | unique matchup **days** | 54 |
> | **defensible matchups (usable pixel only)** | **54, at ONE location** |
>
> 316 is 7 stations × ~54 days, and six of those stations are looking at land. **The honest
> number is 54 same-day observations at OpenSea**, spread over 15 years — about 3.6 per year.
>
> ### Verdict: PASS (54 ≥ 30), with two caveats that must travel with it
>
> ⚠ **Single location.** Any Kd validation here is validated at one point, not across the basin.
> Nothing may be claimed about spatial skill.
>
> ⚠ **The OLCI fallback (§A4 point 4) was tested and it does NOT rescue this.** OLCI resolves the
> stations far better — 3 of 7 pixels are ≥95% water and all 7 occupy distinct pixels — but
> Sentinel-3 launched in 2016 and Secchi ends in 2018, so the overlap is **2016-05 → 2018-12** and
> yields only **9 unique matchup days**. Better pixels, almost no ground truth to match them to.
>
> **So the two sensors fail in opposite directions**: MODIS has 15 years of overlap and one usable
> pixel; OLCI has three usable pixels and 2.7 years of overlap. **MODIS at OpenSea is the only
> viable route**, and Gate A3 must be scored as n = 54 at a single station, blocked by year.

## A4-original. Gate A2 — matchup feasibility

The failure that cost us weeks before was discovering **zero temporal overlap** between in-situ and satellite after building everything. Check it first this time.

1. **Dates.** Do the Secchi dates fall inside the MODIS record (2002–present)? Report the overlap span and the number of Secchi observations inside it.
2. **Coordinates.** Do the 8 Secchi stations have coordinates? If not, this is a blocker — say so immediately.
3. **Pixel validity — the big risk.** The stations are coastal, the gulf is 5–25 km wide, and MODIS pixels are 4 km. A pixel centred on a coastal station is largely land or mixed. **Report, per station, how many valid unmixed water pixels exist within a defensible matchup radius.** Use the geometric land mask from task B1, not a value cut.
4. If MODIS pixels are unusable at the coastal stations, test **OLCI 300 m for Kd specifically.** Note that OLCI's known failure was in absolute chlorophyll; Kd is a band-ratio product with different sensitivities, so it may behave differently. **Test it, do not assume either way.**

**Kill condition:** fewer than ~30 usable matchups. Report the count before doing anything else with it.

## A5. Gate A3 — retrieval and validation → **RUN 2026-08-07: FAILS. Variable A is Layer 1 only.**

> **`python -m aqaba_chl.light.gate_a3`** · Kd(490) pulled 2004–2018 via `scripts/fetch_kd.py`
>
> ### The matchup count was smaller than Gate A2 projected, and the reason matters
>
> A2 estimated 54. **The real count is 12.** A2 counted days the *basin* had ≥5 valid
> **chlorophyll** pixels; Kd at the single clean OpenSea pixel is far sparser — **306 valid days
> in 5,479**, against 2,713 for basin chlorophyll. **A matchup count estimated from a different
> product is not a matchup count.**
>
> | sampling | n | years | Kd range (m⁻¹) | Pearson | **skill vs climatology** |
> |---|---|---|---|---|---|
> | **single clean pixel** (headline) | **12** | 8 | 0.0232–0.0502 | −0.420 (p = 0.17) | **−1.43** |
> | 3×3 box (land-adjacent) | 35 | 15 | 0.0183–0.0872 | **−0.469 (p = 0.004)** | **−2.98** |
>
> Both reported, neither hidden. The box nearly triples n and makes the correlation **significant**
> — but its skill is **worse**, and it mixes in the land-adjacent pixels Gate A2 disqualified.
>
> ### ⚠ The correlation is real; the retrieval is not
>
> **Kd(490) does carry clarity information** — the sign is as expected and at n = 35 the
> correlation is significant. **But converting it to a Secchi depth scores −1.4 to −3.0 against a
> Secchi climatology**: far worse than simply quoting the seasonal average. Detecting a
> relationship and building a calibrated product are different things, and only the first survives.
>
> The secondary route scores **−8.1** with a −12.4 m bias, exactly as the registration warned it
> might: it needs Kd_min across visible wavelengths and we substituted Kd(490), so this is an
> approximation of the published model and its failure is not evidence against that model.
>
> ### §A6's clear-water floor, now quantified — this is the mechanism
>
> Measured Kd(490) spans **0.023–0.050 m⁻¹** at the clean pixel. Pure seawater is ~0.016–0.018
> m⁻¹, so the entire observed range sits within a factor of ~3 of the physical floor, and MODIS
> Kd_490 uncertainty in clear water is conventionally ±30–40%. **The retrieval uncertainty is
> comparable to the whole dynamic range.** That is not a fixable implementation detail; it is the
> §A6 risk arriving exactly as written.
>
> ### Verdict, per §A5's kill condition
>
> **Satellite Kd does not track in-situ Secchi out of sample better than a Secchi climatology.**
> **Variable A is Layer 1 only.** The detection limit, as a number: with Kd spanning ~0.027 m⁻¹
> against a ±30–40% retrieval uncertainty on a median of 0.031 m⁻¹, **the satellite cannot resolve
> clarity changes smaller than roughly the full observed range.**
>
> ⚠ **What this does not say.** Gate A1 established that clarity here genuinely varies (IQR 25% of
> median, a coherent seasonal cycle; ⛔ the +0.25 m/yr trend is RETIRED as a sawtooth artefact). That variation is real and worth
> monitoring — **the Secchi record measures it well and the satellite does not.** The Layer 1
> finding for ASEZA is therefore useful and specific: *underwater light in this water varies
> meaningfully, but MODIS-class ocean colour cannot measure it here; the in-situ programme is the
> instrument, and it should continue.*

## A5-original. Gate A3 — retrieval and validation

Only if A1 and A2 pass.

- Pull **Kd_490** from the same OB.DAAC MODIS source already used for chlorophyll. Same sensor, same processing version, same pipeline.
- Two conversion routes to Secchi, and **register which is primary before fitting**:
  - the classical empirical relationship between Secchi depth and Kd
  - the modern semi-analytical Secchi model based on the minimum Kd across visible wavelengths
- Fit the satellite-to-in-situ relationship **out of sample, blocked by year**. Report RMSE, bias, and skill against a climatology of Secchi.
- Run the **era check**: does anything step across a boundary? The fluorometer taught us to look. Secchi is a human eyeball measurement — observer changes are a real artefact risk. Report within-era slopes as well as any step.

**Kill condition:** if satellite Kd does not track in-situ Secchi out of sample better than a Secchi climatology, Variable A is Layer 1 only. Report the detection limit either way.

## A6. Watch for

- **Clear-water floor.** Kd(490) in oligotrophic water runs very low, near the low end of satellite algorithm validity. Retrieval error may exceed the real dynamic range. Report the algorithm's stated uncertainty alongside the measured range.
- **Secchi is subjective.** Different observers, different conditions, different eyes. Expect noise the satellite cannot possibly reproduce, and don't score it as satellite error.
- **Depth limit.** A 24 m Secchi in water shallower than 24 m hits the bottom and is censored. Flag any station where that can happen.

---

# VARIABLE B — HIGH-RESOLUTION SEA TEMPERATURE

## B1. Why this is worth attempting

- **Sea temperature actively varies.** Unlike chlorophyll and clarity here, there is a large seasonal signal and real interannual variability. The thing that killed the previous two attempts does not apply.
- **Thermal is immune to sun glint.** Thermal emission, not reflection. The 67.3% loss that blinded us April–September does not exist in these bands.
- **The resolution gap is documented.** Available SST products are too coarse to assess the fine-scale (sub-kilometre) variation relevant to coral bleaching. TIRS at 100 m is finer than MODIS at 1 km, VIIRS at 750 m, or Sentinel-3 SLSTR at 1 km — and coastal SST gradients occur at finer scales than open-ocean ones.
- **NOAA Coral Reef Watch monitors Aqaba at 5 km.** The Reserve is 350 m wide. The operational product cannot resolve the site it is monitoring.
- **We have ground truth.** 509 CTD casts carry temperature profiles.
- **Long archive.** Landsat 7 since 1999 at 60 m (scan-line corrector failure from 2003 causes data gaps), Landsat 8 since 2013 and Landsat 9 since 2021 at 100 m, all on 16-day cycles with mid-morning overpasses. L8+L9 gives roughly 8-day combined revisit.
- **The desalination outfall will have a thermal signature**, unlike brine's optical signature, which may not exist at all because brine is negatively buoyant and sinks.

## B2. Gate B1 — pixel geometry → **RUN 2026-08-07: PASS**

> **`python -m aqaba_chl.thermal.gate_b1`** · mask from Sentinel-2 SCL at **10 m** (scene
> S2B_36RXT_20240229, 0.21% cloud), Reserve approximated as lat 29.395–29.460 within 350 m of shore.
>
> | | count |
> |---|---|
> | Reserve water area | **3.017 km²** |
> | 100 m cells intersecting the Reserve | 303 |
> | **100 m cells that are ENTIRELY water** | **249** |
> | cells containing any land | 54 |
> | median land fraction in-zone | **0.000** |
>
> **PASS — 249 pure-water TIRS samples inside the Reserve.** The brief's "3–4 pixels wide" was
> right about the *width* and understated the *budget*: the Reserve is ~3.5 pixels across but
> ~70 long, so the property holds a few hundred independent thermal samples, not a handful.
>
> Wider context: 1,187 pure 100 m water cells inside the 1 km reef band, 2,444 across the AOI.
>
> ### ⚠⚠ The trap this gate caught — the delivery grid is not the instrument resolution
>
> Landsat Collection 2 ships TIRS **resampled onto the 30 m OLI grid**, but the thermal
> instrument's ground sample distance is **100 m**. Evaluated on the delivered grid the same water
> reports:
>
> | grid | "pure water pixels" in the Reserve |
> |---|---|
> | TIRS instrument, 100 m | **249** |
> | TIRS delivered, 30 m | **3,223** |
> | | **12.9× overcount** |
>
> Anyone counting on the 30 m grid would believe they had ~3,200 independent thermal samples
> where the instrument provides 249. Every uncertainty estimate built on that would be wrong by
> √12.9 ≈ 3.6×. **Report thermal statistics at 100 m and treat the 30 m grid as a resampling.**
> Guarded by `tests/test_light_thermal.py::test_finer_grid_reports_more_cells_for_the_same_water`.
>
> ⚠ **The mask is Sentinel-2, not Landsat, and deliberately.** The shoreline is what the geometry
> is measured against, so it should be resolved as sharply as possible: 10 m gives ~100 subpixels
> per 100 m cell. Using Landsat's own mask would mean measuring a 100 m footprint with a ruler
> derived from the same optics.
>
> ⚠ **The Reserve boundary is a geometric approximation, not the gazetted polygon**, which is not
> in hand. The conclusion is robust to a few hundred metres either way — a pixel budget this size
> does not hinge on it — but **the exact counts must not be quoted as the Reserve's own.**
>
> ### Blocker found for the later thermal gates
>
> Landsat Collection 2 on AWS sits in a **Requester Pays** bucket and returns
> *"Anonymous users cannot invoke requests against Requester Pays buckets"*. **Microsoft Planetary
> Computer serves the same collection with anonymous SAS signing (verified, HTTP 200)** and is the
> route for Gates B2–B4. No USGS account needed.

## B2-original. Gate B1 — pixel geometry. **Run this first.**

The Reserve is ~350 m wide. TIRS is ~100 m. That is 3–4 pixels, and thermal adjacency is a known nearshore problem: pixels near the shoreline can mix land and water, and land and water have very different diurnal cycles.

Report:
- How many TIRS pixels fall **entirely** within the Reserve boundary (no land fraction)
- How many fall within the wider reef band and the gulf as a whole
- The land-fraction distribution across the nearshore strip
- Whether a defensible pure-water sample exists inside the Reserve at all

**Kill condition:** if there is no pure-water pixel inside the Reserve boundary, Variable B cannot serve the Reserve directly. It may still serve the wider gulf — report both separately and do not conflate them.

## B3. Gate B2 — coverage → **RUN 2026-08-07: PASS, and summer is its BEST season**

> **`python -m aqaba_chl.thermal.gate_b2`** · Planetary Computer, anonymous · 1,980 scenes
> 1999–2026, plus 698 more back to **1984** on a second query.
>
> | | |
> |---|---|
> | scenes with a thermal band | **1,980 of 1,980** |
> | usable days (cloud ≤ 20%) | **959** — 9.5% of the axis |
> | **median gap** | **8 days** — exactly the L8/L9 phasing |
> | p90 gap / max gap | 16 d / 80 d |
> | recent yield (2023–25) | **44–58 usable days per year** |
> | median scene cloud | **0.25%** |
>
> ### ⚠ The per-month table is the point — thermal has NO seasonal hole
>
> | month | J | F | M | A | M | **J** | **J** | **A** | S | O | N | D |
> |---|---|---|---|---|---|---|---|---|---|---|---|---|
> | usable share | 0.84 | 0.78 | 0.80 | 0.87 | 0.91 | **1.00** | **1.00** | **1.00** | 0.98 | 0.96 | 0.92 | 0.89 |
>
> **June, July and August are 100% usable** — the exact three months the optical record loses
> entirely to sun glint (Apr–Sep: 1.9 clear looks per year, August zero in 9.6 years).
>
> **Thermal and optical are seasonally complementary, and neither of us predicted that.** Optical
> works Oct–Mar, thermal works best Jun–Aug. For a site whose thermal-stress risk is a *summer*
> phenomenon, the sensor that survives summer is the one that matters.
>
> Cloud was verified rather than assumed, as instructed: median 0.25%, and 0.00% in June–September.
>
> ### The archive is 42 years, not 27
>
> The brief expected Landsat 7 from 1999. **Landsat 4/5 push the thermal record back to
> 1984-04-15** — 698 pre-1999 scenes, all carrying thermal, 596 usable on 337 days, at a steady
> 16–27 usable days per year throughout the 1980s and 1990s.
>
> ⚠ **Resolution is not constant across that archive** and must not be quoted as one number:
> Landsat 4/5 TM thermal is **120 m**, Landsat 7 ETM+ is **60 m**, Landsat 8/9 TIRS is **100 m**.
> A 42-year baseline is real but it is a *three-instrument* baseline, and cross-sensor consistency
> is unverified — exactly the kind of step the fluorometer taught this project to check for before
> trusting a long record.
>
> **This materially strengthens §B6 item 2**: a high-resolution thermal baseline for a World
> Heritage site, potentially back to 1984, for water that NOAA Coral Reef Watch monitors at 5 km.

## B3-original. Gate B2 — coverage

Cloud is negligible in Aqaba (median scene cloud 0.61% for Sentinel-2), but **verify rather than assume.** That assumption has been wrong twice.

- Usable scene count per year for L7, L8, L9 separately and combined
- Gap distribution
- **Report per month.** Glint made summer disappear for optical; confirm thermal does not have its own seasonal hole
- Note the overpass time and that it is mid-morning, not the diurnal maximum

## B3b. Split-window — **BLOCKED ON DATA ACCESS, not on method** (2026-08-07)

> Split-window is the genuinely different retrieval: it corrects the atmosphere **internally**,
> from differential water-vapour absorption between Bands 10 and 11, rather than importing an
> external profile as the single-channel method does. It needs **Band 11 top-of-atmosphere
> brightness temperature**, which is a Level-1 product.
>
> | route to Landsat Level-1 with Band 11 | status |
> |---|---|
> | Planetary Computer `landsat-c2-l1` | ❌ **temporal extent ends 2013-01-07**, platforms Landsat 1–5 only — no TIRS at all |
> | AWS `usgs-landsat` | ❌ **Requester-Pays bucket**, refuses anonymous reads (found at Gate B1) |
> | USGS EarthExplorer | account + non-COG bulk order |
> | Google Earth Engine | account |
>
> **The Collection 2 Level-2 product ships no Band 11 asset** — only `lwir11`, which is the
> band-10 surface temperature. So B3b cannot be run from either free anonymous source.
>
> **This is a blocker, not a result.** It says nothing about whether split-window would outperform
> single-channel here — Band 11's greater stray-light sensitivity means it might not, and that
> would have been worth knowing either way. Reopening it needs a USGS or Earth Engine account,
> which is a ten-minute registration, not a technical obstacle.
>
> ⚠ **B3a's finding stands and is unaffected:** the emissivity substitution changed the answer by
> 0.003 K because Collection 2 already uses a near-correct seawater emissivity (0.9880). That is a
> valid negative result about *emissivity*, and it was never a two-method comparison.

## B4-RESULT. Gates B3a + B4 → **RUN 2026-08-07**

> **`python -m aqaba_chl.thermal.gate_b34`** · matchups at `data/processed/thermal_matchups_qa.csv`
>
> ### B3a — the two retrievals turn out to be one retrieval
>
> Both were built as specified: the delivered C2 L2 Surface Temperature, and a **recomputed
> single-channel radiative transfer** from the intermediate bands the product ships alongside it
> (`trad`, `urad`, `drad`, `atran`), with seawater emissivity substituted.
>
> | | bias | RMSE |
> |---|---|---|
> | as delivered | −0.187 K | 1.386 K |
> | recomputed, ε = 0.99 | −0.192 K | 1.389 K |
>
> **They differ by 0.003 K. These are not two methods.** The reason is measurable: **the product's
> own emissivity over this water is 0.9880, identical on every matchup**, against the 0.99 the
> recomputation substitutes. The nearshore study §B4 cites attributed its improvement to
> *emissivity assumptions over water* — **that hypothesis does not transfer here**, because
> Collection 2 already applies a near-correct seawater value. A genuinely different second method
> would have to change the **atmospheric** correction, not the emissivity.
>
> ### ⚠⚠ B4 — a 3.4× error in our own implementation, found before it was reported
>
> The first pass returned **RMSE 4.66 K** against the brief's 0.2–1.1 K expectation band. The
> outliers decided it:
>
> ```text
>   station   date         CTD      satellite   diff
>   A         2014-01-12   22.4 C    9.7 C     -12.8 K
>   OS        2014-01-12   22.5 C    9.8 C     -12.6 K
>   FF        2014-01-12   22.5 C   12.4 C     -10.1 K
> ```
>
> **All three stations read 10–13 K too cold on the same day.** Water does not cool 13 K at three
> separate locations at once — that is a cold cloud top, inside a scene whose *overall* cloud
> cover was below the 20% filter. **Scene-level cloud cover is not a cloud mask**, and per-pixel
> `qa_pixel` was missing.
>
> The outliers were **not** dropped. The mask was fixed and everything re-run:
>
> | | n | bias | median | RMSE |
> |---|---|---|---|---|
> | scene cloud only | 23 | −1.732 K | −0.271 | **4.660 K** |
> | **per-pixel QA** | 18 | **−0.187 K** | +0.073 | **1.386 K** |
>
> **One date was responsible for a 3.4× RMSE inflation.** The mask also correctly rejects Landsat 7
> SLC-off gap pixels, which the first pass was silently averaging across.
>
> ### Validation, with confidence intervals because n = 18
>
> | | value | 95% CI |
> |---|---|---|
> | RMSE | **1.386 K** | [0.777, 1.882] |
> | bias | −0.187 K | **[−0.863, +0.403]** |
>
> RMSE sits just above the brief's 0.2–1.1 K expectation band, and the CI overlaps it.
>
> ### ⚠⚠ SKIN VERSUS BULK — REPORTED AS UNRESOLVED, NOT FITTED AWAY
>
> **No intercept is fitted anywhere in this module.** An intercept would have absorbed the
> skin/bulk offset into a calibration constant and produced a better-looking RMSE that had quietly
> hidden a physical bias.
>
> | | |
> |---|---|
> | expected cool-skin offset (literature) | 0.1 – 0.5 K, satellite cooler |
> | measured bias | −0.187 K — **CI spans zero** |
> | scatter (sd) | 1.373 K |
> | **offset ÷ scatter** | **0.22×** |
>
> **The offset we are trying to see is roughly a fifth of our noise, so it cannot be measured at
> n = 18.** The sign is right and the magnitude is plausible, and that is all that may be said.
> **Reported as unresolved.** Resolving it needs more matchups and a wind record spanning them —
> the wind series available here starts in 2011 while the CTD casts start in 2004, so a
> wind-dependent cool-skin model cannot be fitted across the matchup set either.
>
> ### ⚠⚠ CORRECTED 2026-08-07 — the mapping verdict below was WRONG and is overturned
>
> The section that follows compared the within-Reserve spatial sd against the **validation
> RMSE**. Those are different quantities: the RMSE carries atmospheric-correction residual,
> skin/bulk offset, overpass-vs-cast time mismatch and geolocation error, **all common-mode within
> a scene** and therefore cancelling pixel-to-pixel. Measured directly on a registered open-water
> patch (`docs/preregistrations/thermal-pixel-noise-preregistration.md`, 491 scenes):
>
> | comparison | noise floor | vs 1.283 K structure | verdict |
> |---|---|---|---|
> | ~~validation RMSE~~ | 1.386 K | 0.93 | ~~cannot map~~ **wrong comparison** |
> | **per-pixel noise** | **0.112 K** (IQR 0.079–0.167) | **11.5** | **CAN map** |
>
> **Reef-scale thermal structure is resolvable at ~11× the pixel noise.** §B6 items 1 and 2 —
> reef-scale thermal structure and a high-resolution baseline — are **supported**, not just item 3.
> The 1.386 K remains the correct figure for *absolute accuracy against in-situ*, which is a
> different claim from *spatial resolvability*.
>
> ⚠ Noise is seasonal: **0.076 K in DJF, 0.147 K in JJA**, tracking sun elevation at Spearman
> +0.531. Quote the median with its IQR.
>
> ### ~~The detection limit, as a number — and the kill condition is genuinely marginal~~ `[superseded]`
>
> §B5 asks whether RMSE exceeds the spatial variation we want to detect. Measured on eight L8/9
> scenes over the Reserve, QA-masked:
>
> | | value | vs detection limit |
> |---|---|---|
> | **detection limit (RMSE, 1σ)** | **1.386 K** | — |
> | typical within-Reserve spatial sd | 1.283 K | **0.93× — below the limit** |
> | within-Reserve p5–p95 range | 2.837 K | **2.05× — above the limit** |
>
> **So the answer is neither pass nor fail, and saying either alone would misrepresent it:**
>
> - **Typical reef-scale structure cannot be mapped.** The everyday spatial sd is at or under the
>   uncertainty, so a routine thermal map of the Reserve would be showing mostly noise.
> - **The strongest gradients can be detected.** Anything above roughly **1.4 K** is resolvable,
>   and the Reserve routinely spans ~2.8 K between its coolest and warmest 5%.
>
> ⚠ Part of that 1.283 K "structure" is itself retrieval noise, so the ratio of 0.93 is an upper
> bound on the real signal-to-noise. ~~The honest product statement is anomaly detection above
> ~1.4 K, not thermal mapping — which is §B6 item 3, not items 1 or 2.~~ **RETRACTED: measured
> per-pixel noise is 0.112 K, so mapping IS supported. See the correction above.**
>
> ⚠ n = 18 spans 2013–2018 only, because the RT intermediate bands ship with Landsat 8/9. The
> pre-2013 archive can still be validated against the delivered ST band, but not with the
> two-method comparison.

## B4. Gate B3 — retrieval

Retrieval method has **regional dependence** — the best performer varies by coastal area. Do not assume; test at least two and report both.

- **Split-window**, using both TIRS bands
- **Single-channel / radiative-transfer**, which several studies find more accurate over water for TIRS

Note that Band 10 is generally preferred over Band 11 because of reduced stray-light sensitivity. On product choice, one nearshore validation study found Collection 2 Level 1 processed with a dedicated atmospheric correction tool outperformed the standard Level 2 surface-temperature product, attributing the difference to emissivity assumptions for water and to atmospheric parameter retrieval. **Test the products rather than defaulting to the convenient one.**

## B5. Gate B4 — validation against CTD

- Extract surface temperature from the shallowest valid bin of each of the 509 casts
- Match to Landsat scenes by date and location; report the matchup count **before** analysing
- ⚠ **Skin versus bulk.** The satellite measures the top few microns; the CTD measures bulk water at some depth. There is a systematic offset that varies with wind and time of day. **Model it explicitly or report it as an unresolved bias — do not silently absorb it into a fit.**
- Report RMSE, bias, and how they vary with distance from shore. Published nearshore validations land roughly in the 0.2–1.1 K range depending on product and processing, so that's a reasonable expectation band, not a target to hit
- Cross-check against the meteorological station SST series if the record is accessible

**Kill condition:** if RMSE exceeds the amplitude of the spatial variation we are trying to detect, the product cannot resolve reef-scale structure. Report the detection limit as a number.

## B6. What the product would be

In priority order, and only after the gates pass:

1. **Reef-scale thermal structure** — how the Reserve's water differs from the open gulf, and whether that difference is stable or varies
2. **A high-resolution thermal baseline**, potentially back to 1999, for a site that has never had one at this scale
3. **Anomaly detection** — is any part of the Reserve running warmer than its own history
4. **Discharge detection**, once the desalination plant operates

---

## 4. Data sources — free, verified

| Source | For | Resolution / period | Account |
|---|---|---|---|
| **MODIS Aqua Kd_490** (NASA OB.DAAC) | Underwater light | 4 km, daily, 2002– | Earthdata (held) |
| **Sentinel-3 OLCI KD490** (CMEMS) | Kd fallback at 300 m | 300 m, daily, ~2016– | Copernicus Marine (held) |
| **Landsat 8/9 Collection 2** (USGS EarthExplorer / AWS) | Thermal, 100 m | 16 d each, 2013– / 2021– | Free USGS account |
| **Landsat 7** | Thermal, 60 m, longer archive | 16 d, 1999– (SLC gaps after 2003) | Same |
| **ECOSTRESS** (ISS, ~70 m) | Optional thermal cross-check | Irregular | Earthdata |
| **NMP Secchi** | Kd ground truth | 1,223 obs, 8 stations, 15 yr | Held |
| **NMP CTD temperature** | SST ground truth | 509 casts, 4 stations | Held |
| ERA5 (CDS) | Wind — needed for skin/bulk correction | 0.25°, hourly | CDS account |

**Do not block on request-based data.** ASEZA and Marine Science Station records are valuable but not on the critical path.

---

## 5. Build order

```
DAY 1 ─────────────────────────────────────────────────
  [ ] Gate A1 — does Secchi vary?          ← minutes, decides Variable A
  [ ] Gate B1 — pure-water TIRS pixels      ← hours, decides Variable B
  Report both before writing any retrieval code.

DAY 2–3 ───────────────────────────────────────────────
  [ ] Gate A2 — Kd matchup feasibility (dates, coords, pixel validity)
  [ ] Gate B2 — thermal coverage per month, per satellite

DAY 4–7 ───────────────────────────────────────────────
  [ ] Gate A3 — Kd retrieval + out-of-sample validation vs Secchi
  [ ] Gate B3/B4 — two retrieval methods, CTD validation, skin/bulk handled

THEN ──────────────────────────────────────────────────
  [ ] Layer 1 diagnostic output for whichever variables survive,
      in the same format as the chlorophyll and turbidity reports
  [ ] Log every component that had to be rebuilt and was on neither list
```

**Nothing is built before its Gate 1 reports.** Both previous variables cost time by building before checking.

---

## 6. Definition of done

- [ ] Gate A1 reported — Secchi variability quantified, pass or fail
- [ ] Gate B1 reported — pure-water pixel count inside the Reserve, pass or fail
- [ ] For each surviving variable: matchup count, out-of-sample skill against climatology, detection limit as a number
- [ ] For each failing variable: a Layer 1 statement of *why*, with the mechanism named — the turbidity failure produced a genuinely useful finding and these should too
- [ ] `RESULTS.md` and `NUMBERS.md` updated, each figure with the command that prints it
- [ ] The rebuild log: which components were needed here that neither previous variable anticipated

---

## 7. What may NOT be claimed

- **Not** that either variable works until its gates pass
- **Not** a calibrated (Layer 2) product without demonstrated out-of-sample agreement with in-situ
- **Not** Kd(PAR) when we measured Kd(490), or vice versa
- **Not** that we can detect the desalination discharge — the plant is not operating and brine's surface signature is unverified
- **Not** salinity or underwater noise from satellite. They are on Jordan's list; they are not measurable this way. Say so plainly — that honesty is worth more than a claim
- **Not** that the chlorophyll skill numbers are impressive. They are small, real and honestly scored; the scoring is the achievement
- **Not** anything about the Reserve specifically if Gate B1 shows no pure-water pixels inside its boundary. The gulf and the Reserve are different claims

---

## 8. Framing note

If both variables fail, we still have something worth presenting: a quantified statement of which of Jordan's nine stated monitoring priorities are satellite-deliverable in this specific water, and which are not, with the mechanism named in each case. That is exactly what a management plan being drafted for 2027–2030 needs, and nobody else has done it.

The turbidity failure already proved the instrument works by returning a quantified negative with a named cause. Two more of those would be a worse outcome than success — but not a bad one.

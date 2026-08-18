# Pre-registration — Variables C (oil / surface films), D (coastal construction), E (floods)

> **Status:** registered · **Registered:** 2026-08-07, **before** any threshold-bearing statistic
> was computed.
> **Owns:** every threshold, window, polygon and kill condition used by the three gates below.
> **Does not own:** the outcomes ([RESULTS.md](../../RESULTS.md) §2.21+), the canonical figures
> ([NUMBERS.md](../../NUMBERS.md)), the reasoning ([decisions.md](../record/decisions.md)).
> **Source brief:** [three-new-variables-brief.md](../briefs/three-new-variables-brief.md).

**Why this file exists.** `decisions.md` requires that any threshold or parameter search is
registered before it is run, and this project has twice had a result move after a threshold was
chosen in sight of the answer. Three variables here need eight thresholds between them. All eight
are below, with the reasoning that fixed each one, and **none may be changed after a number is
seen** — a changed threshold is a new dated entry in this file, not an edit.

**What had already happened when this was written, stated so it cannot be mistaken for a clean
slate:**

| Done before registration | Why it does not contaminate anything |
|---|---|
| Sentinel-1 catalogue census over Aqaba (1,319 distinct acquisitions, 2014–2026) | A count of acquisitions. No threshold in this file is informed by it, and the wind window below comes from published literature, not from our scene count |
| Data-access probes (CDSE OData, Planetary Computer SAS signing, CDS `cdsapi`) | HTTP status checks |
| ERA5 downloads started | Raw acquisition. No statistic computed |

Nothing else had been run.

---

## 0. Orientation — the three tests in one table

| | Variable C | Variable D | Variable E |
|---|---|---|---|
| **Question** | Can Sentinel-1 see oil and surface films here, and how often? | Is the Jordanian coast changing enough to be worth monitoring? | Is flood sediment really invisible to optical satellites here? |
| **Sensor** | Sentinel-1 GRD / RTC, 10 m | Sentinel-2 10 m (2015–), Landsat 30 m (1984–) | Landsat + Sentinel-2 + ERA5 rainfall |
| **Cheap kill-check** | **C1** wind window | **D1** is anything changing? | — (the whole variable is cheap) |
| **Then** | **C2** false-positive floor → **C3** validation | **D2** retrospective detection | one test, one verdict |
| **Ceiling if it passes** | Layer 1 capability statement; Layer 2 needs C3 | Layer 2 change chronology, 1984– | mechanism confirmed or refuted; **never a product** |
| **Registered n** | 1,319 acquisitions before wind filtering | 42 annual composites | **20** events (§3.2) |

⚠ **Variable E is not a product and no outcome makes it one.** It closes an open question about
the Gate B clarity null. Brief §E3 forbids a flood forecast, and so does this registration.

---

## 1. Variable C — oil and surface films

### 1.0 Scope, fixed before any output exists

Every output of Variable C says **"oil and surface films"** and never "pollution". Sentinel-1
detects surface roughness damping. Sewage, nutrients, solid waste and dissolved chemicals produce
no such signature and are not in scope at any confidence level. This is registered because the
temptation to widen the label appears *after* a detector works, not before.

### 1.1 Gate C1 — the wind window

The physics is two-sided. Below the lower bound the sea surface is too smooth for capillary-wave
damping to produce contrast, so the whole scene is dark and a slick is indistinguishable from calm
water. Above the upper bound wave breaking mixes oil into the water column and re-roughens the
surface over it.

| Registered parameter | Value | Source / reasoning |
|---|---|---|
| **Primary wind window** | **3.0 – 10.0 m/s** at 10 m | Brekke & Solberg (2005), *Oil spill detection by satellite remote sensing*, Remote Sensing of Environment **95**(1) 1–13, §3.1 — the range most consistently reported for reliable slick contrast |
| Secondary window, permissive | 2.0 – 12.0 m/s | Reported alongside as a sensitivity band. **The verdict is taken from the primary window only** |
| Secondary window, wide | 3.0 – 14.0 m/s | as above |
| Wind source | ERA5 10 m u/v, 0.25°, hourly | `aqaba_chl.ingest.era5_aux.load_wind_speed` |
| Wind statistic | **scalar** speed per cell, then box mean | `mean(|U|) ≥ |mean(U)|`; averaging vectors first understates speed when the field turns |
| Time alignment | **linear interpolation to the acquisition instant** | Not a daily mean. A daily mean over a basin with an afternoon sea breeze answers a different question |
| Scene set | distinct IW GRDH acquisitions, deduplicated by acquisition minute | CDSE lists `IW_GRDH_1S` and `IW_GRDH_1S-COG` for the same pass; counting both doubles the cadence |

**Reported, all of it, whatever the answer:**

1. fraction of acquisitions inside the primary window, **broken down by month**
2. usable-scene count **per year**
3. the same table for both secondary windows
4. the by-month table for the *ascending* and *descending* passes separately — they sample
   ~06:40 and ~18:40 local, which are different points on the sea-breeze cycle

> ⚠ **The by-month breakdown is the load-bearing part, not the annual number.** Sentinel-2's
> annual usable share looked survivable and hid a season with zero clear looks in August
> (`decisions.md` 2026-08-07). A wind window that closes every summer is the same failure wearing
> different clothes.

**Kill condition, registered:** fewer than **20 usable scenes per year** — taken as the **median
across complete calendar years** — means the detection cadence is too sparse to be a monitoring
product. Reported as a Layer 1 finding either way.

### 1.2 Gate C2 — the look-alike rate, and the false-positive floor

Dark patches in SAR are produced by low-wind cells, wind shadows behind terrain, biogenic
surfactant slicks, rain cells, ship wakes and current fronts. Aqaba sits between two mountain
ranges that channel and shadow wind, so the first of those is expected to be acute here.

| Registered parameter | Value | Reasoning |
|---|---|---|
| Product | Planetary Computer `sentinel-1-rtc`, **VV** γ⁰, 10 m | Terrain-corrected and radiometrically calibrated; anonymous SAS signing verified. VV because surface-roughness contrast is strongest in co-polarisation |
| Water AOI | lon **34.94 – 35.06**, lat **29.34 – 29.56**, water pixels only | The Jordanian coastal water including the Reserve |
| Land exclusion | pixels within **200 m** of land are dropped | Terrain shadow and layover put land-like returns into near-shore water |
| Speckle reduction | **7 × 7 boxcar mean in linear power**, before dB conversion | IW GRDH is ~4.4-look; a per-pixel threshold on 4.4 looks flags speckle, not slicks |
| **Dark-pixel threshold** | **≥ 3.0 dB below the scene's own water median** | Scene-relative, so it is immune to absolute calibration drift and to the wind level of the day — which is exactly what an absolute threshold would confound |
| **Minimum feature area** | **0.1 km²** (1,000 pixels at 10 m) as one connected component | Below this, a "feature" is a speckle cluster |
| Scene sample | **≥ 50 scenes**, drawn at random across all seasons and both passes, restricted to the Gate C1 primary wind window | Brief §C3 |
| No-known-spill period | the whole sampled period, unless Gate C3 finds a confirmed dated event, in which case those dates are excluded from the floor | A floor computed over a period containing a real spill is not a floor |

**Reported:** dark features per scene (mean, median, and the share of scenes with ≥ 1), plus that
rate broken down by wind speed within the window — the low-wind end is where look-alikes are
predicted to concentrate, and a floor that is flat in wind would be surprising and worth saying.

**Kill condition, registered:** if dark features appear in **more than 50% of scenes** with no
known cause, the detector cannot separate oil from wind, and the number reported is the floor
rather than a capability.

### 1.3 Gate C3 — validation, and the one thing that may not be done

Search for port authority, PERSGA, or published records of confirmed spills in the Gulf of Aqaba
**with dates**. If no confirmed dated event exists, Variable C stops at Layer 1 and says so.

> ⚠ **Registered prohibition.** A dark feature that looks like oil may not be used to validate a
> detector that found it. This is circular and would manufacture a validated product out of
> nothing. If §1.2's floor is the only number Variable C produces, that is the result.

### 1.4 What may be claimed if the gates pass

| | |
|---|---|
| ✅ | Detection capability and its cadence, **with the false-positive floor stated in the same sentence** |
| ✅ | What a slick of a given size would look like, given the measured floor |
| ❌ | An operational oil-spill alert — needs C3 |
| ❌ | "Pollution monitoring" — see §1.0 |

---

## 2. Variable D — coastal construction and dredging

### 2.0 Why land should be easier, and why that is not assumed

Every failure so far has been a water target: dark, low-contrast, glint-prone. Land is bright and
high-contrast, glint is a water-surface phenomenon, and there is no clear-water floor. **That is a
reason to expect success, not evidence of it** — Gate D1 exists because the brief's own lesson from
the clarity null was *do not build a detector for a static scene*.

### 2.1 The area, and the control that makes it measurable

```text
                  N
   ┌──────────────────────────────┐  29.56  ← Israeli border
   │        CONTROL STRIP         │
   │   inland desert, no coastal  │        offset ≥ 3 km inland,
   │   development                │        equal area
   ├──────────────────────────────┤
   │        COASTAL STRIP         │        shore ± 2 km,
   │   port · resorts · Reserve   │        lon 34.94 – 35.06
   └──────────────────────────────┘  29.34  ← Saudi border
        27 km of Jordanian coast
```

**What to notice:** every statistic below is computed **twice** — once on the coastal strip and
once on the inland control — and the control's value is the false-positive floor. This rules out
the failure mode where sensor changes, atmospheric-correction changes, or the 1984→2026 platform
succession produce a "change" signal that has nothing to do with construction.

| Registered parameter | Value |
|---|---|
| Coastal strip | lon **34.94 – 35.06**, lat **29.34 – 29.56** |
| Reserve buffer, reported separately | lon **34.95 – 35.03**, lat **29.38 – 29.48** (matches Gates B1/B2) |
| Inland control strip | same latitude band, shifted **+0.06° east** (≈ 5.8 km inland), same area |
| Sentinel-2 window | 2015 – 2026, 10 m |
| Landsat window | 1984 – 2026, 30 m |
| Cloud filter | scene `eo:cloud_cover` ≤ 20%, **plus** per-pixel QA masking | Scene cloud cover is not a cloud mask — that error cost 3.4× on the thermal RMSE |
| Annual composite | per-pixel **median** of every qualifying scene in the calendar year |
| Minimum scenes per annual composite | **4** — years below this are reported as gaps, never interpolated |

⚠ **Sentinel-2 and Landsat results are reported separately and never pooled.** A 30 m and a 10 m
shoreline are different measurements of the same coast, and a 30 m pixel straddling the waterline
is 9× the mixed-pixel area. Pooling them would put a resolution change into the middle of a trend.

### 2.2 Gate D1 — is anything actually changing?

**Metric 1 — land/water conversion (shoreline and reclamation).**

| Registered parameter | Value | Reasoning |
|---|---|---|
| Index | **NDWI** = (Green − NIR) / (Green + NIR) | McFeeters (1996). Green/NIR is the classic water discriminator and both bands exist on every platform from Landsat 5 TM to Sentinel-2 |
| Water threshold | **NDWI > 0.0** | The index's own zero crossing, not a tuned value |
| **Persistence requirement** | a pixel counts as converted only if the new class holds for **≥ 2 consecutive annual composites** | Kills tide, single-year cloud contamination and speckle. Land reclamation does not un-reclaim itself |
| Reported | net land-area change in m², per year, coastal strip and control | |

**Metric 2 — surface change on land (construction proxy).**

| Registered parameter | Value | Reasoning |
|---|---|---|
| Index | **NDBI** = (SWIR1 − NIR) / (SWIR1 + NIR) | |
| Baseline epoch | first **3** available annual composites of each platform's window | |
| **Change criterion** | annual NDBI departs from the pixel's own baseline mean by **> 3 baseline standard deviations**, and holds for **≥ 2 consecutive years** | |
| Reported | changed-pixel fraction per year, coastal strip **and control** | |

> ⚠ **NDBI is not a built-up classifier in a desert and is not used as one.** Bare rock and sand
> sit high on NDBI, which is why the registered criterion is a *departure from a pixel's own
> baseline*, scored against a control strip of the same desert. The quantity reported is "this
> surface changed", never "this surface is now built".

**Kill condition, registered:** if the coastal strip's land/water change and changed-pixel fraction
are both **within the inland control's own values**, the coast is static within measurement error
and there is nothing to monitor.

### 2.2a AMENDMENT, 2026-08-07 — the control strip as first registered was not a control

**Registered before any change statistic was computed.** Filed as a new dated entry rather than an
edit, per this file's own rule.

**What was wrong.** §2.1 defined the control as the coastal strip "shifted +0.06° east". The
coastal strip is lon 34.94–35.06, so the shifted strip is lon 35.00–35.06 — **half of it is the
coastal strip itself.** A control that overlaps the treatment is not a control, and had this run as
written the control's "false-positive floor" would have contained the very construction it was
meant to exclude, biasing the verdict towards *no detectable change*.

**Why this is not a threshold moved in sight of an answer:** the defect is geometric and visible
without opening a single pixel. Nothing below is informed by any change statistic.

**The corrected definitions.** Both strips are now defined by **distance from the baseline
shoreline** rather than by a longitude offset, because the Jordanian coast runs diagonally
(SSW–NNE) and no rectangle follows it.

| Registered parameter | Value |
|---|---|
| AOI | lon **34.90 – 35.14**, lat **29.355 – 29.545** |
| Baseline shoreline | the water mask of the first 3 annual composites of each platform's window, NDWI > 0.0 as already registered |
| **Coastal strip** | land pixels **0 – 2 km** from the baseline shoreline |
| **Inland control strip** | land pixels **5 – 8 km** from the baseline shoreline |
| Both restricted to | pixels **east of the water in their own image row** — the eastern shore is Jordan; the western shore at these latitudes is Sinai and, at the head, Israel |
| Latitude clip | 29.355 (Saudi border) – 29.545 (Israeli border), so no foreign coast enters either strip |

⚠ **An inland control cannot be a control for metric 1.** There is no land/water boundary 5 km
inland, so it returns zero by construction and would look like a perfect floor. Metric 1 gets its
own floor instead, registered here:

> **The flip-flop rate.** Count pixels that change class between consecutive annual composites and
> then change *back*. A reclamation does not un-reclaim itself, so every flip-flop is noise — tide,
> misregistration, or a cloud-contaminated composite. That rate, measured on the same pixels in the
> same years, is metric 1's false-positive floor and needs no external strip.

Reported alongside it, because the two failure modes look different in space: the **largest
connected converted patch** and the **share of converted area in the largest three patches**.
Construction is contiguous; tide and misregistration are a thin ribbon smeared along the whole
shoreline.

**Sampling and grid, registered here because they were not registered before:**

| Registered parameter | Value | Reasoning |
|---|---|---|
| Scenes per annual composite | the **6 least-cloudy** qualifying scenes of that year, minimum **4** | A median over a desert with near-zero cloud gains almost nothing from the 7th scene, and 12 years × 2 tiles × 4 bands makes the difference between an afternoon and a week |
| Analysis grid | **20 m** for Sentinel-2, **30 m** for Landsat | Sentinel-2's SWIR is natively 20 m, so 20 m is the finest grid on which NDBI is a measurement rather than an interpolation |
| Tiles | Sentinel-2 **36RXT + 36RYT**, mosaicked per date | The AOI straddles the tile boundary; one tile alone truncates the control strip |

### 2.3 Gate D2 — retrospective detection of known works

Identify coastal construction or dredging projects on the Jordanian coast with dates from public
sources. Then test whether the §2.2 pipeline flags them **without being told where to look** — the
change map is produced first, the known-project locations are overlaid afterwards.

**Kill condition, registered:** if a known major development is invisible in the change detection,
the method does not work, whatever D1 said.

⚠ Registered order: the project list is assembled **before** the change map is inspected, and
committed to this file as an appendix when it exists. Reading a change map and then finding a
project to match it is the same circularity §1.3 forbids for oil.

### 2.3a AMENDMENT, 2026-08-07 — §2.3 had no detection criterion, and the obvious reading passes by construction

**Declared plainly: the naive version was run first and it returned PASS.** This amendment is
written *after* seeing that, which is the situation this file exists to make dangerous. What
follows is therefore stated in full, including why the replacement is not a threshold chosen to
produce a particular answer.

**What happened.** §2.3 said "test whether the pipeline detects them without being told where to
look" and never defined *detects*. The obvious reading — any converted pixel inside the site's
search radius — gave:

| site | works | converted area found | first year flagged |
|---|---|---|---|
| Aqaba New Port | 2013–2014 | 0.385 km² | **1987** |
| Container Terminal | 2013–2015 | 0.105 km² | **1987** |
| Marsa Zayed | 2024–2026 | 0.181 km² | **1987** |

**A 2024 project cannot be detected in 1987.** The criterion is passed by a multi-kilometre box
placed anywhere on a shoreline that wobbles by a pixel — it measures the box size, not the works.
A test that nothing can fail is not a test; this is standing rule 5 applied to Gate D2, exactly as
it was applied to Gate A's kill condition on 2026-08-07.

**The replacement, registered here.** Detection now has to clear a **spatial null** and a **timing
window**, and a site must clear both:

| Registered parameter | Value |
|---|---|
| Spatial null | **200 random boxes** of the same radius, centred on baseline-shoreline pixels inside the AOI, excluding any box whose centre lies within a known-works radius |
| Detection, spatial | the site's converted area exceeds the **95th percentile** of that null |
| Detection, timing | the year in which the site's converted area **first** exceeds the null p95 falls in **[works_start − 2, works_end + 3]** |
| Verdict | a site counts as detected only if **both** hold |
| Seed | **20260807**, as elsewhere in this file |

**Why this is not answer-shopping.** The replacement was not chosen from a menu of thresholds
after seeing which one gave PASS. It is the standard this project already applies everywhere else —
score a signal against a floor measured on the same data, and check the timing — and it is *harder*
than the criterion it replaces in both dimensions. It can turn a PASS into a FAIL and cannot turn a
FAIL into a PASS.

⚠ **Registered limitation of the spatial null.** Jordan's coast is 27 km long and the boxes are
2–3 km in radius, so 200 draws overlap heavily and are not independent. The null therefore answers
"is this site more changed than a typical stretch of *this* coast?" — which is the right question,
and a stricter one than a null drawn from undeveloped coastline would be, because this whole
coastline is developed.

### 2.3b AMENDMENT, 2026-08-07 — §2.3a's null excludes by centre and is therefore contaminated; the result becomes a bracket

**Written after §2.3a returned FAIL on both sensors, and before the second bound below was
computed.** Standing rule 4 — *a null indicts the implementation as well as the hypothesis, so
before honouring a kill, ask what estimator produced it* — is what prompted the check.

**The defect, measured.** §2.3a excludes a null box when its **centre** lies inside a known-works
radius. A box centred just outside that radius still *overlaps* the works almost entirely. Measured
on the shoreline pixels of each sensor:

| | Landsat 30 m | Sentinel-2 20 m |
|---|---|---|
| candidate centres removed by the registered centre rule | 8–13% per site | 6–30% per site |
| candidate boxes that actually **overlap** some known-works site | **59.9%** | **81.0%** |

So the majority of the null contains the treatment. Its p95 is raised by the works themselves, and
a site is being asked to out-change a distribution that is largely made of it. That biases the
verdict **towards FAIL**.

**Why the obvious fix is not neutral either.** Excluding by overlap leaves only 40% (Landsat) /
19% (Sentinel-2) of shoreline positions, and those survivors are precisely the *least* developed
stretches. That null is too low, and biases the verdict **towards PASS**.

**Registered replacement: report the bracket, not a point.**

| Registered parameter | Value |
|---|---|
| Lower-bias bound | null with **centre** exclusion (as §2.3a) — contaminated, biased to FAIL |
| Upper-bias bound | null with **overlap** exclusion, centre distance > (box radius + works radius) — biased to PASS |
| Verdict, DETECTED | the site clears **both** bounds, and clears the timing window |
| Verdict, NOT DETECTED | the site clears **neither** bound |
| Verdict, **BRACKETED** | the site clears the overlap-excluded null but not the centre-excluded one — **the coast is too short for a spatial null to settle it, and that is the finding** |

⚠ **A bracketed outcome is not a soft pass and may not be reported as one.** It says the test cannot
decide, for a reason about the geometry of Jordan's coastline rather than about the method or the
works. Gate D2's kill condition is not satisfied and not refuted in that case, and Variable D's
attribution claim stops there.

### 2.3c AMENDMENT, 2026-08-08 — the spatial null is *unavailable*, not merely awkward; Gate D2 becomes before-after at the site

Two parts. The first is a **result** and is not a threshold at all. The second replaces the design.

#### Part 1 — a Layer 1 finding: spatial controls do not exist on a coastline this short

§2.3b measured that 59.9% (Landsat) / 81.0% (Sentinel-2) of candidate null boxes overlap the works
they exist to exclude. That is not bad luck, it is arithmetic, and the arithmetic generalises.

A null box of radius *r* avoids a works site of radius *R<sub>i</sub>* only if its centre lies more
than *r + R<sub>i</sub>* away, so each site removes a stretch **2(r + R<sub>i</sub>)** of usable
coastline. A **single** disjoint null draw therefore requires

```text
    L_coast  >  2·k·r + 2·Σ R_i          k = number of works sites
```

and a null *distribution* requires several times that.

| quantity | Jordanian coast |
|---|---|
| eastern shoreline path length, measured | **29.2 km** (Landsat 30 m) / 32.8 km (Sentinel-2 20 m) |
| works sites *k* | 3 |
| Σ R<sub>i</sub> | 7.5 km |
| box radius *r* (matched to the largest site) | 3.0 km |
| **length required for one disjoint draw** | **33.0 km** |

**33 km required against 29 km available.** A disjoint null does not exist for a single draw, never
mind a distribution — the test was unavailable before any statistic was computed.

> **Report this as a Layer 1 result in its own right.** *Spatial controls are unavailable for
> coastal change detection in a country whose coastline is not long relative to its
> developments*, and the inequality above is the test any such state can apply to itself before
> spending anything. Jordan (27 km of coast), Bosnia-Herzegovina (~20 km), Slovenia (~47 km),
> Togo, Benin, DR Congo and Monaco are all in this class. **It is not a fact about Aqaba.**

#### Part 2 — the replacement: each site against its own history

**The control becomes the same pixels at an earlier time**, so the contamination problem disappears
by construction and 42 years of Landsat supplies decades of clean "before" for any recent project.

| Registered parameter | Value |
|---|---|
| Site footprint | registered lon/lat ± `radius_km`, intersected with Gate D1's `shore_zone` (metric 1) or `coastal` strip (metric 2) |
| **Window length L** | **3** annual composites — reduced per site *only* where the post-period is shorter, and the pre and placebo windows are **always matched to the same L** |
| **Pre window** | the L composites immediately **before** `works_start` |
| **Post window** | the first L composites at or after `works_end + 1` (`works_start` for an ongoing project) |
| **Placebo pairs** | every adjacent non-overlapping (L, L) window pair lying entirely inside `[record start, works_start − 1]` |
| **Metric 1** | fraction of site shore-zone pixels whose **majority water class** differs between the two windows |
| **Metric 2** | fraction of site land pixels whose window-B mean NDBI departs from window-A mean by **> 3 × window-A sd** — the same 3σ Gate D1 registered |
| **DETECTION** | the treatment change **exceeds the maximum placebo change at that same site**, on either metric |
| Reported alongside | treatment ÷ max(placebo), treatment ÷ median(placebo), and the number of placebo pairs |

**Why the maximum and not a percentile.** With 8–13 placebo pairs a 95th percentile *is* the
maximum. §3.3a already paid for pretending otherwise once in this file. "Exceeds every quiet-period
change this site has ever shown" is the same bar, honestly named.

**Registered works dates, from public sources:**

| site | `works_start` | `works_end` | source |
|---|---|---|---|
| Aqaba New Port | **2013** | **2014** | BAM International / MAG; completed June 2014; 800,000 m³ dredged and reclaimed (BAM press release; Dredging Today 2014-06-03) |
| Aqaba Container Terminal berth expansion | **2011** | **2013** | quay 540 → 1,000 m (+460 m), $140 m, BAM/MAG; 200 m milestone 2013-03-11; completed end 2013 (CGR Group; Oxford Business Group Jordan 2015) |
| Marsa Zayed | **2025** | ongoing | first-phase **foundation stone laid 2025** by King Abdullah II (Royal Hashemite Court; Jordan Times). ⚠ Al Maabar describes the project as *under implementation since 2024*, so **2024 is registered as a sensitivity date** and both are reported |

⚠ **Registered in advance, not discovered:** Marsa Zayed's post-period is **2 composites (2025,
2026)** and 2026 is partial, so L = 2 for that site on both sensors. It is underpowered by
construction, and saying so now is the difference between a limitation and an excuse.

⚠ **Sentinel-2 can only test Marsa Zayed.** Its record starts 2015, after the other two projects
finished, so it has no pre-period for them. Reported as *not applicable*, never as *not detected*.

**Registered before running — how the verdict may move:**

| outcome | reading |
|---|---|
| all sites detected | the method attributes change to named projects; Variable D can carry a per-project chronology |
| some detected | report which, and let the undetected ones bound what the method can attribute |
| none detected | §2.3's kill condition is met **on a design that cannot be contaminated** — a much stronger negative than §2.3b's bracket, and §D4's chronology stays coast-wide |

#### Why moving this bar is legitimate, stated so the distinction survives

This is the third specification Gate D2 has had, and the reason each move was allowed is the same
one that justified re-specifying Gate A's bar on 2026-08-07:

| move | what was wrong with the old bar | legitimate? |
|---|---|---|
| §2.3 → §2.3a | "any converted pixel in the box" dated **Marsa Zayed, a 2024–25 project, to 1987** | ✅ **a validity failure** — the bar returned an impossible answer, so it was not measuring what it claimed |
| §2.3a → §2.3b | the null excluded by centre and so **contained the treatment** in 60–81% of draws | ✅ a validity failure — the control was not a control |
| §2.3b → §2.3c | a disjoint null **cannot exist** on 29 km of coast (Part 1) | ✅ a validity failure — the test was unavailable, provably, before any statistic |

**A bar that is demonstrably broken can be moved. A bar that merely gave a result we disliked
cannot.** Every move above is of the first kind and each is recorded with the specific defect that
condemned it. If a future move cannot name a defect of that sort, it is not permitted.

---

## 3. Variable E — the flood-event catalogue and the hyperpycnal test

### 3.0 What is being tested

Published work says desert flash floods entering the Gulf of Aqaba are sediment-laden enough to
be **negatively buoyant**, so they plunge and travel along the bottom as hyperpycnal gravity flows
rather than spreading at the surface. If that holds here, flood sediment is physically invisible to
optical remote sensing, and the Gate B clarity null was never an instrument failure.

**Right now that is a citation applied to our null. This test asks our own data.**

### 3.1 The rainfall series

| Registered parameter | Value |
|---|---|
| Source | ERA5 `total_precipitation`, CDS **daily-statistics** service, `daily_sum`, UTC |
| Catchment box | N **30.00**, W **34.95**, S **29.45**, E **35.75** — Wadi Yutum from the Ras en Naqb escarpment to the mouth |
| Statistic | **catchment-mean** daily total, mm/day |
| Window | **1984 – 2026**, matching the Landsat archive |

> ⚠ **ERA5's 0.25° cell is ~28 km and a desert convective cell is far smaller.** The catchment mean
> therefore **understates peak intensity**, and it does so in one direction only: it can miss a
> small storm, it cannot invent a large one. Registered here so the direction of the bias is fixed
> before any total is seen.

### 3.1a AMENDMENT, 2026-08-07 — the rainfall source moves to CHIRPS, at 0.05°

**Registered before any event was selected.** Filed as a new dated entry, per this file's own rule.

**The operational reason.** CDS's `derived-era5-single-levels-daily-statistics` service accepts
**one year per request** over this box — probed at 10, 5, 3, 2 and 1 years, and only 1 year was
accepted. The 1984–2026 record is therefore 43 separately queued server-side requests, which is not
a viable path.

**The scientific reason, which matters more.** §3.1 registered ERA5's 0.25° cell as a known
one-directional bias: ~28 km against a far smaller convective cell, so the catchment mean
understates peaks. **CHIRPS v2.0 is 0.05° — about 5.5 km — so it relieves the exact limitation
§3.1 declared**, and it starts in 1981, covering the whole Landsat window.

| Registered parameter | Value |
|---|---|
| Source | **CHIRPS v2.0 global daily, p05 (0.05°)**, `data.chc.ucsb.edu`, annual netCDF read by HTTP range request over the catchment window |
| Catchment box | **unchanged** — N 30.00, W 34.95, S 29.45, E 35.75 |
| Statistic | **unchanged** — catchment-mean daily total, mm/day |
| Window | **unchanged** — 1984–2026 |
| Missing-data sentinel | values `< 0` are CHIRPS's `-9999` fill and are excluded, never averaged |
| ERA5 | **abandoned on access grounds, not on method.** Nothing here says ERA5 would have given a different catalogue |

⚠ **Nothing in §3.2 changes.** The event criterion is a **rank** — the top 20 declustered days —
so it does not depend on the units, the magnitude, or the resolution of the source. The descriptive
10 mm bar and the 7-day declustering window are also unchanged.

⚠ **Declared for the record: one number was seen before this amendment was written.** The
feasibility read of the 2018 file printed that year's maximum catchment-mean daily total,
**8.44 mm**, and the annual mean, 0.31 mm/day. Neither can tune anything — the selection criterion
is a rank fixed in `069c863`, and the 10 mm bar was fixed in the same commit. It is recorded here
because "I only glanced at it" is exactly the sentence this file exists to make unnecessary.

⚠ **CHIRPS is a gauge-satellite blend and the Jordanian desert is gauge-sparse**, so over this
catchment it leans on thermal-infrared cold-cloud duration. That is a different error structure from
ERA5's, not obviously a smaller one — it is better *resolved*, which is the specific thing §3.1
needed. Do not read the switch as a claim of higher accuracy.

### 3.2 The event threshold — a rank criterion, and why

The published Aqaba intensities are **point gauge** 24-hour totals: 34 mm (1953), 65 mm (1975),
42.5 mm (1980). Applying those numbers directly to an ERA5 catchment mean would compare two
different physical quantities and, given §3.1's one-directional bias, would very likely return an
empty catalogue that looked like "no floods happened".

| Registered criterion | Value | Reasoning |
|---|---|---|
| **Primary** | the **top 20** catchment-mean daily totals in 1984–2026, after declustering | Fixes *n* in advance at the brief's own published base rate — roughly one event every two years over 42 years ≈ 21. Immune to the ERA5 magnitude bias because it is a **rank**, not a level |
| Declustering | **one event per 7-day window**; the window's maximum day is the event date | A multi-day storm is one flood, and counting its days separately would spend the catalogue on a single event |
| **Secondary, reported alongside** | the **mm value** of every event, and how many clear an absolute **10 mm** catchment-mean | The rank criterion cannot tell you whether the events are physically flood-like. This can |

> ⚠ **A rank threshold returns 20 events whether or not any of them is a flood.** That is its cost,
> registered in advance and paid deliberately: the purpose of Variable E is a per-event optical
> check, so the number of events *is* the power. The secondary column is what stops the catalogue
> being mistaken for a flood frequency estimate. **The catalogue is not a flood climatology and may
> not be quoted as one.**

### 3.3 The optical-signature test

| Registered parameter | Value |
|---|---|
| Mouth polygon | lon **34.98 – 35.02**, lat **29.50 – 29.54** — water off the Wadi Yutum outlet at the head of the Gulf |
| Reference polygon | lon **34.94 – 34.98**, lat **29.40 – 29.44** — open water, same basin, ~11 km south |
| Scenes | every Landsat and Sentinel-2 scene within **±10 days** of each event date, per-pixel QA masked |
| Detection statistic | **within-scene spatial excess**: p95 − median of a turbidity-sensitive index over the mouth polygon, minus the same quantity over the reference polygon |
| Index | Green-band surface reflectance (the band a sediment plume brightens most against clear water, and present on every platform 1984–2026) |
| Baseline | the same statistic on every qualifying scene in a **±45-day seasonal window** around the event date, **excluding** ±10 days of any event |
| **Signature criterion** | post-event value exceeds the **95th percentile** of that baseline distribution |

**The detection statistic is the one Gate B had to arrive at the second time.** A polygon *median*
dilutes a point-source plume over the whole polygon, which is the same class of error as unshrunk
persistence; the within-scene spatial excess cancels glint offset, aerosol and static bottom
reflectance because all three move the whole polygon together (`decisions.md` 2026-08-07).

**Registered negative control:** the identical test on **20 randomly chosen non-event dates**,
drawn from the same months as the events. Its hit rate is the false-positive rate, and no
"signature" count is interpretable without it.

### 3.3a AMENDMENT, 2026-08-07 — the baseline as first registered cannot estimate a 95th percentile

**Registered before any scene was opened.** Filed as a new dated entry, per this file's own rule.

**What was wrong.** §3.3 set the baseline as "every qualifying scene in a ±45-day seasonal window
around the event date". Over one such window a single sensor delivers of order **10 scenes**, and a
95th percentile of 10 values *is* the maximum. The registered criterion — "exceeds the 95th
percentile of the baseline" — would then have meant "exceeds every baseline scene", a much harsher
and undeclared test, and its strictness would have varied event by event with however many scenes
that particular window happened to contain.

**Why this is not a threshold moved in sight of an answer:** it is arithmetic about sample size,
settled without opening a scene. The criterion itself (p95) is unchanged; only the sample it is
computed from changes, and it changes in the direction that makes the declared criterion mean what
it says.

| Registered replacement | Value |
|---|---|
| Baseline pool | **120 scenes per sensor**, drawn **10 per calendar month** at random, from scenes ≥ 10 days away from every event date |
| Comparison | an event scene is compared against the baseline scenes of **its own calendar month ± 1**, pooled across all years |
| Sampling seed | **20260807**, fixed here so the draw is reproducible |
| If a month yields fewer than 10 qualifying scenes | take all of them and report the shortfall; never substitute a neighbouring month silently |

⚠ **Pooling across years is a deliberate trade and it costs something.** The baseline now contains
interannual variability that a same-year window would have excluded, which makes it **wider** and
the test **more conservative** — a signature has to clear more to count. That is the safe direction
for a test whose headline outcome is a null.

### 3.4 How the verdict may move — registered before any scene is opened

| Outcome | Interpretation |
|---|---|
| No signature at any event, **and** the control's rate is comparable | **Hyperpycnal confirmed in our own data.** The mechanism is demonstrated, not merely cited |
| Signature at large events only | A magnitude threshold exists — report it, with the mm value that separates them |
| Signature at most events, **above the control rate** | The hyperpycnal explanation does not hold here, and the Gate B clarity null needs re-examining |
| Signature rate ≈ control rate, both high | The **statistic** is not specific. Indicts the implementation, not the hypothesis — `decisions.md`'s standing rule |

> ⚠ **Registered power warning.** Roughly 20 events over 42 years, of which only those since 2015
> have 10 m coverage. **This test can confirm or refute a mechanism; it cannot support a predictive
> claim at that n**, and no outcome below turns it into one. A null here is *underpowered until the
> control rate says otherwise* — the Kd trend test was reported as a powered null on an optimistic
> power estimate and only the registration's own §5 caught it.

---

## 4. Standing rules that apply to all three, restated at the point of temptation

1. **Score against climatology, never raw R² or a correlation.** Gate A3's two samplings moved the
   correlation from *p* = 0.17 to *p* = 0.004 while the skill got twice as bad ([RESULTS.md](../../RESULTS.md) §0).
2. **Block cross-validation by year, never randomly.**
3. **Split any pooled statistic by year or era before believing it.**
4. **A null indicts the implementation as well as the hypothesis.** Before honouring any kill
   condition here, state what estimator produced the null.
5. **A matchup count estimated from a different product is not a matchup count.** Count the product
   being claimed.
6. **A number is real only if a command prints it.**

## 5. Definition of done

- [ ] This file committed **before** any of the analyses exist
- [ ] Gate C1 reported: wind-window fraction by month, usable scenes per year, verdict
- [ ] Gate D1 reported: land/water and surface change, coastal strip **and** control, verdict
- [ ] For survivors only: C2 false-positive floor, D2 retrospective detection, C3 validation hunt
- [ ] Variable E: dated catalogue with mm values, optical verdict, **and the negative control rate**
- [ ] For every failure, the mechanism named — same format as the clarity and light write-ups
- [ ] `RESULTS.md` and `NUMBERS.md` updated with a source command per figure
- [ ] The rebuild log: which components were needed here that no previous variable anticipated

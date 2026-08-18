# Pre-registration — Variable F, Gates F2 / F3 / F4 (benthic change)

**Registered:** 2026-08-08, **before** any depth-invariant index, noise floor or change field was
computed. Registration committed **alone** as `4d1a3ae`; the analysis was written after it. Gate
F1 had already run — it is a coverage census, not a test, and its result is quoted below because
it sets two of the thresholds registered here.
**Status:** ✅ **RUN 2026-08-08. F2 PASS · F3 FAIL · F4 reported as the registered null.**

---

## 0a. OUTCOME — the bottom is visible, and its signal is indistinguishable from bare rock

| Gate | Registered bar | Measured | Verdict |
|---|---|---|---|
| **F2** visible share of the gazetted marine band | ≥ **25%** | **29.7%** (B02) · 30.8% (B03) | **PASS** |
| **F3** reef-band variation ÷ noise floor | ≥ **2.0×** | **0.94×** (0.1449 ÷ 0.1548) | **FAIL** |
| **F4** change field | conditional on F3 | not run as a product | **NULL** |

**The deliverable, per §3.1:** of the Reserve's 2.713 km² of gazetted marine area, **29.7%
(0.806 km²) has an optically detectable bottom**, and over it we can detect a benthic change of
more than **11.2% of the visible area between consecutive winters — 0.090 km²/yr**. **Over eleven
years nothing exceeded it.**

**What this registration bought, concretely:**

- **§1.1 saved the gate.** The denominator was fixed at 2.713 km² before the fraction was known.
  Against the 84.9 km² box every earlier gate calls "the Reserve", 0.806 km² is 0.9% and F2 fails
  by arithmetic.
- **§2.3 saved the verdict.** The margin was registered at 2.0 rather than the 7.9 the brief
  points at. Both give FAIL here, but 7.9 was an *achieved* value and copying it would have set a
  threshold from a previous result.
- **§1.5 was right in advance.** Depth in metres was registered as not measurable *before* ATL24
  was searched; the search then confirmed it at 133 km. That is the difference between a
  limitation and an excuse.
- **§3.3 was right in advance.** The Atlas seagrass cross-check was registered as unobtainable
  through the free route before it was attempted, so its absence is a recorded data-access limit
  rather than a quietly dropped deliverable.

⚠ **One threshold on the page was NOT registered** — the atmospheric-correction quality gate
(`AC_MIN_BLUE_DEEP = 0.005`), added after seven scenes came back with deep-water blue clamped to
the product's floor. It is declared wherever it appears and the gate is recomputed with it
disabled: **29.6% against 29.7%, PASS either way.** The registered "≥ 50% of scenes" rule had
already absorbed it.
**Run it:** `python -m aqaba_chl.benthic.gate_f2` · `gate_f3` · `gate_f4`
**Scope:** `docs/briefs/benthic-change-brief.md`. **Standing rules:** `docs/record/decisions.md`.

> **This registers what will be tested and what will count as a failure, before the numbers
> exist.** The project has twice had a gate whose bar could not be failed (Gate A's original
> kill condition, Gate D2's first criterion) and once had a pooled statistic that did not survive
> a year split. Everything below is fixed now so none of those can be repaired after the fact.

---

## 0. What is already known, and therefore not being tested

Gate F1 ran first and returned a coverage census. Two of its numbers are inputs here:

| | |
|---|---|
| Allen Coral Atlas **covers** the Jordanian coast | 533 benthic + 230 geomorphic polygons |
| Atlas benthic extent inside the gazetted AMR marine band | **0.538 km² of 2.713 km² = 19.8%** |
| Atlas documented mapping depth | benthic **~10 m**, geomorphic **~15 m** |
| Atlas seagrass on this coast | **2 polygons, 0.0008 km²** |

⚠ **The Atlas's 19.8% is not a prediction of Gate F2's answer and must not be read as one.** The
Atlas stops at ~10 m by design and uses a different sensor at 5 m. Our optical limit is a
different quantity measured a different way. That the two can be compared is the *point* of F2's
cross-check; assuming they must agree would destroy the comparison.

---

## 1. Gate F2 — is the bottom visible, and over how much of the Reserve?

### 1.1 The denominator, fixed in advance

**The gazetted Aqaba Marine Reserve marine band**: gulf water within **350 m** of the measured
waterline, over the Reserve's alongshore extent, per `aqaba_chl/benthic/reserve.py`. Its area is
**2.713 km² at 10 m**, cross-checked against the management plan's own 7 km × 350 m = 2.45 km²
and against the measured alongshore length (2.659 km², agreeing to **100.4%**).

⚠ **Not `coastal.composites.RESERVE`.** That box is 84.9 km², thirty times the gazetted reserve,
and correct for what Gates B1/B2/D1 used it for. Scoring a "fraction of the Reserve" against it
would fail the gate arithmetically whatever the imagery showed — the same defect as Gate A's
withdrawn bar. Registered now, before the fraction is known.

### 1.2 Bands, and which is primary

| | band | why |
|---|---|---|
| **primary** | **B02, 492 nm, 10 m** | least attenuated in oligotrophic water, so it penetrates deepest |
| cross-check | B03, 560 nm, 10 m | the conventional partner; reported beside B02, never instead of it |
| glint | B08, 833 nm | deep-water NIR, the existing detector |
| mask | SCL, 20 m | resampled nearest onto the 10 m grid **on read**, never by slicing |

**Registered: B02 is primary and B03 is the cross-check.** Both are computed and both are
reported. If they disagree, the disagreement is the finding and neither is dropped.

### 1.3 The detectability criterion

Deep water is the reference. For each usable scene, over pixels **> 1000 m** from the eastern
shore (`turbidity.gate_b.DEEP_BAND_M`, unchanged):

```
R_deep   = median reflectance of the deep-water reference, that band, that scene
sigma    = 1.4826 x MAD of the same pixels          (robust; a few cloud edges must not set it)
detected = R_pixel - R_deep > K * sigma             one-sided, because a bottom can only ADD
```

**Registered: K = 3.** A pixel is called **optically visible** if it is detected in **≥ 50% of the
usable scenes**, so that one anomalous scene cannot manufacture visibility.

⚠ **One-sidedness is a physical claim, not a convenience.** Bottom reflectance adds to the
water-leaving signal; it cannot subtract. A two-sided test would count negative excursions —
shadow, residual cloud, a failed atmospheric correction — as evidence of a seafloor.

### 1.4 The depth-invariant index

Lyzenga (1978, 1981), on the pair (B02, B03), after subtracting the per-scene deep-water median:

```
a       = (var(ln X_i) - var(ln X_j)) / (2 * cov(ln X_i, ln X_j))
ki/kj   = a + sqrt(a^2 + 1)
DII     = ln(X_i) - (ki/kj) * ln(X_j)
```

**Registered training region for `ki/kj`: pixels the Atlas maps as `Sand`** — one substrate, many
depths, which is exactly the assumption the estimator makes. **Minimum 200 pixels.** If fewer, the
registered fallback is all optically-visible pixels inside the reef band, which mixes substrates
and biases `ki/kj`; **whichever was used is printed with the number**, and the fallback is
declared a weakness rather than an equivalent.

### 1.5 Depth in metres — registered as NOT measurable, with the search recorded

**No depth soundings exist for Jordanian waters in any free archive we hold. This was measured,
not assumed:**

- **ICESat-2 ATL24** (refraction-corrected coastal bathymetry) reports **53 granules intersecting
  the Aqaba box** in CMR. All 53 are false positives of the granule polygon. Checked on **8
  granules covering all 4 distinct ground tracks — the smallest and the largest of each, so the
  check cannot be an artefact of picking small files** — every beam returns **zero photons of any
  class at our latitudes**, nearest retained photon **133 km** away. ATL24 keeps only
  coastal/nearshore photons and these tracks cross this latitude band over desert.
- **GEBCO** is 15 arc-sec, about 450 m. One cell spans the entire 350 m cross-shore width of the
  Reserve. Deliberately not used: it would put a number on the page that the grid cannot support.
- **UHSLC** has no Eilat or Aqaba station.

**Registered consequence: Gate F2 reports the optical limit as an AREA and a CROSS-SHORE DISTANCE,
which are measured, and does not report it in metres, which is not.** The depth is bounded only by
comparison with the Atlas's documented ~10 m benthic limit, stated as a comparison with another
product's documentation and never as a measurement of ours.

### 1.6 Kill condition

**If less than 25% of the gazetted AMR marine band is optically visible, the product covers a
fringe rather than the property.** The fraction is reported as a number either way — it is a
Layer 1 finding whichever side of 25% it lands on.

---

## 2. Gate F3 — is the signal stable enough that change would be detectable?

Runs **only if F2 passes**. This is where turbidity died, and the construction is deliberately the
same shape: a measured signal against a measured floor of the same statistic.

### 2.1 Composites

- **Winter only.** Oct–Mar delivers 22.4 clear looks/year against 1.9 in Apr–Sep; August has zero
  in 9.6 years. This is a scheduling constraint, not a kill, for an annual product.
- **Winter-year Y = 1 Oct (Y−1) → 31 Mar (Y)**, so a composite is never split across a calendar
  boundary mid-season. Years **2016–2026**.
- **Glint rejection before anything else**: deep-water NIR median > **0.02** (unchanged, set from
  physics in the turbidity work).
- **Minimum 3 usable scenes per winter-year**; below that the year is a **GAP** and is not
  interpolated. (`composites.MIN_SCENES_PER_YEAR` is 4 for a full calendar year; winter is half
  the year, so 3.)
- Per-pixel value = **median DII across the winter's usable scenes**.

⚠ **The Sentinel-2 baseline 04.00 offset is applied** via `pc.to_reflectance`, guarded by an
existing test. Uncorrected it puts a ~1,000 DN step into 2022 that would look exactly like an
ecosystem change, in the middle of this series. Trap #10/#12 in `decisions.md`.

### 2.2 The two pixel sets, registered before any variance is computed

| | definition |
|---|---|
| **static reference** (the floor) | optically-visible pixels the Atlas maps as **`Sand`** or **`Rock`**, excluding any pixel within **100 m** of a Gate D1 shoreline conversion |
| **reef band** (the signal) | optically-visible pixels the Atlas maps as **`Coral/Algae`**, inside the gazetted marine band |

The construction-exclusion buffer is registered because Variable D already measured 0.229 km² of
conversion inside the Reserve buffer. A floor computed over pixels that were dredged is not a
floor.

> ⚠ **Post-hoc note, 2026-08-08 — the registered text above is left unedited, as a registration
> must be.** That 0.229 km² was scoped to the 84.9 km² stretch **box**, not to the gazetted
> Reserve; against the gazetted corridor it is **0.036 km²** (RESULTS.md §2.26b). **The
> registration is unaffected**: the buffer excludes pixels near *any* Gate D1 conversion
> regardless of which region it was totalled over, so the exclusion Gate F3 actually applied is
> the same one either way. Recorded because a reader checking the premise would otherwise find a
> retired number and no explanation.

### 2.3 The statistic and the margin

For each pixel with ≥ 5 non-GAP winter-years, the **year-to-year standard deviation** of its DII.
The floor is the **median** of that over the static reference; the signal is the **median** over
the reef band.

**Registered margin: the ratio must be ≥ 2.0×.**

⚠ **2.0 is the registered bar, not 7.9.** The brief points at Gate D1's 7.9×, but 7.9 was the
*achieved* ratio; the *registered* bar in that gate was **2×**, and it is the bar Sentinel-2 then
failed at 1.4×. Copying an achieved value into a new registration would be setting a threshold
from a result. 2.0 it is.

### 2.4 Tide — what will be reported, and what cannot be

No free tide record covering these dates was found (UHSLC has no local station; FES and TPXO
require registration). Sentinel-2 is sun-synchronous, so overpass local time is effectively fixed
and tide phase varies **only with date**.

**Registered: report the M2 tidal phase at each scene's acquisition time**, computed from the
lunar hour angle — this needs no tide model because it is astronomy, not amplitude — and report
its **circular spread within each composite** and the **difference in mean phase between
composites**. A composite whose phases cluster is flagged.

⚠ **This gives phase, never height.** It can show that composites sample the tidal cycle
comparably; it cannot say how many centimetres of water were over the reef. Stated as such.

---

## 3. Gate F4 — does anything actually change?

Runs **only if F3 passes**.

1. Change field across the Reserve, first available winter-year → last.
2. **Report total area changed, its spatial distribution, and its direction** (DII up or down).
3. **Atlas cross-check.** ⚠ Registered now, before it is attempted: **the Atlas seagrass layers
   for 2019–2020 and 2023–2024 are NOT on the anonymous GeoServer** — it serves exactly two
   layers, benthic and geomorphic, with no bathymetry and no seagrass. So the brief's F4 bullet 3
   as written **cannot be run through the free route**, and that is a data-access limit, not a
   method limit. The cross-check that CAN be run and is registered as the substitute: **does our
   change field concentrate inside or outside the Atlas's mapped benthic extent?** Two independent
   products over one piece of ground.
4. **Temporal ordering, against the Variable D chronology.** Any change attributed to a dated work
   must FOLLOW it. This rule already overturned the flood result.
5. **Spatial sanity.** Uniform change across the whole reserve is more likely an artefact than an
   ecosystem shift; clustering near dated development is the signature of a real one.

### 3.1 Kill condition

If change is indistinguishable from the F3 noise floor, **report a null with the detection limit
stated as a number**: *we can detect a benthic change of X% of Reserve area per year; nothing
exceeded it over eleven years.* That is a valid baseline statement for a World Heritage property
and is a deliverable, not a failure.

---

## 4. What may not be claimed, whatever the numbers say

- **Not** habitat classification, coral cover, or species. No field data exist for this coast.
- **Not** that we produced a benthic map. The Atlas exists and covers this at 5 m.
- **Not** a depth in metres. See §1.5.
- **Not** change below the measured noise floor.
- **Not** anything about the parts of the Reserve that F2 measures as optically invisible.
- **Not** attribution to a cause without the §3 temporal-ordering check.
- ⚠ **Not** an Atlas seagrass comparison. It is not obtainable through the free route (§3.3).

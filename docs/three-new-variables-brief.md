# Scoping Brief — Three New Variables

**For:** Claude Code, starting from zero context.
**Scope:** Gulf of Aqaba, Jordanian coast, with the Aqaba Marine Reserve as the priority area.
**Status:** exploration. Nothing is claimed until a gate passes.

---

## 0. Read first

1. **`RESULTS.md` is canonical.** Nothing here overrides a number a command prints.
2. **`decisions.md` rules apply unchanged**, in particular:
   - Score every predictive claim against climatology, never raw R²
   - Block cross-validation by year, never random
   - Register any threshold or parameter search before running
   - Split by year or era before believing a pooled statistic
   - **A null indicts the implementation as well as the hypothesis**
   - **A matchup count estimated from a different product is not a matchup count**
   - A number is real only if a command prints it

## 1. Where the project stands

Four variables tested so far:

| Variable | Verdict | Cause |
|---|---|---|
| Chlorophyll (MODIS 4 km) | ✅ Layer 2 | Works, modest skill, honestly scored |
| Sea temperature (Landsat 100 m) | ✅ Layer 2, mapping | 1.386 K absolute, **0.112 K spatial** |
| Underwater light (MODIS Kd) | ❌ Layer 1 only | Clear-water floor — error bar equals the signal |
| Water clarity (Sentinel-2 10 m) | ❌ Layer 1 only | Signal 1.16–1.60× noise; 67.3% glint loss |

**A finding that reframes the clarity failure.** Published work shows desert flash floods entering the Gulf of Aqaba are heavily sediment-laden and disperse underwater as **hyperpycnal gravity flows** — the sediment-water mixture is denser than seawater, so it plunges and travels along the bottom rather than spreading at the surface.

That means the clarity null was never an instrument failure. **Flood sediment is physically invisible to optical remote sensing here**, and no resolution or glint correction changes that. Record this as the mechanism behind the Gate B result.

It is also the same physics as desalination brine, which is likewise negatively buoyant.

---

## 2. Variable C — Oil and surface pollution (Sentinel-1 SAR)

### C0. Scope honestly

Jordan's monitoring list names "pollution" broadly — sewage, solid waste, nutrients, chemicals, oil. **Sentinel-1 detects oil and surface films only.** Every output must say "oil and surface films", never "pollution". Claiming the broader item would be an overclaim.

Context: routine operational spills from vessels loading, unloading and transporting oil have been reported as a major Red Sea pollution source, with growing accident risk from oil traffic. Aqaba is Jordan's only port and handles fuel.

### C1. Why radar, and why it might work here

Oil damps short capillary waves, leaving a locally smooth patch that reflects radar away from the sensor — so slicks appear as **dark areas against a brighter, wind-roughened sea**.

Properties that matter given every failure so far:

- **Immune to sun glint.** The mechanism that removed 67.3% of Sentinel-2 scenes does not exist in radar
- **Immune to cloud, works at night**
- **Free**, Copernicus Data Space, same account already held
- **6–12 day revisit** at this latitude
- Detection is a **contrast** problem, not an absolute-calibration problem — so the clear-water floor that killed Kd does not apply

### C2. Gate C1 — the wind window. **Run this first. Hours, not days.**

SAR oil detection only works inside a wind-speed window. Too little wind and the whole sea goes dark, indistinguishable from a slick. Too much and oil is mixed down and the sea surface roughens over it.

Take the working window as roughly **3–10 m/s** — but **register the exact bounds before computing anything**, and cite the source used.

Procedure:
1. List every Sentinel-1 acquisition over the Aqaba box, with its exact timestamp
2. Pull **ERA5 10 m wind** (0.25°, hourly, 1940–present, free CDS account) at those timestamps
3. Report the fraction of scenes inside the window, **broken down by month** — the glint lesson was that a good annual number can hide a blind season
4. Report the resulting usable-scene count per year

**Kill condition:** if fewer than ~20 usable scenes per year fall in the wind window, detection cadence is too sparse to be a monitoring product. Report it as a Layer 1 finding either way.

### C3. Gate C2 — the look-alike problem

This is the known hard problem in SAR oil detection and it must be quantified, not assumed away. Dark patches are also produced by:

- Low-wind cells and wind shadows behind terrain — **acute here, since Aqaba sits between two mountain ranges that channel wind**
- Biogenic slicks from natural surfactants
- Rain cells
- Ship wakes and internal waves
- Upwelling and current fronts

Procedure:
1. Take a random sample of at least 50 scenes across seasons
2. Detect dark features with a registered threshold
3. Report the **rate of dark features per scene** in a period with no known spill
4. That rate is your **false-positive floor**

**Kill condition:** if dark features appear in most scenes with no known cause, the detector cannot distinguish oil from wind. State the floor as a number.

### C4. Gate C3 — validation

Without a confirmed event, this is Layer 1 only. Look for:
- Port authority or PERSGA records of confirmed spills in the Gulf of Aqaba with dates
- Published case studies of Red Sea spills with coordinates
- Any documented incident, however small

**If no confirmed event with a date exists, say so and stop at Layer 1.** Do not validate against a feature you believe is oil because it looks like oil.

### C5. What may be claimed

- ✅ Detection capability and its cadence, with the false-positive floor stated
- ✅ A statement of what a slick of a given size would look like
- ❌ Not an operational oil-spill alert without validation against a confirmed event
- ❌ Not "pollution monitoring" — oil and surface films only

---

## 3. Variable D — Coastal construction and dredging

### D0. Why it's in scope

Sedimentation from construction and dredging is a documented coral threat, and port facilities sited near the Reserve may create sediment flows. This is a marine-conservation variable measured on land, not mission drift.

### D1. Why it should be easier than everything so far

Every failure to date has been a **water** target: dark, low-contrast, glint-prone. Land is bright and high-contrast, so:

- No glint problem (glint is a water-surface phenomenon)
- No clear-water floor
- Signal-to-noise is an order of magnitude better
- Sentinel-2 at 10 m since 2015; Landsat at 30 m back to 1984 for the long record

### D2. Gate D1 — is there anything to detect?

Same lesson as clarity: do not build a detector for a static scene.

1. Compute annual built-area and shoreline position along the Jordanian coast, 2015–2026 (Sentinel-2) and 1984–2026 (Landsat 30 m)
2. Report the magnitude and rate of change
3. Report change **inside the Reserve buffer** separately from the wider coast

**Kill condition:** if the coastline and built area are static within measurement error, there is nothing to monitor. Given known port and resort development this is unlikely, but check rather than assume.

### D3. Gate D2 — retrospective detection of known events

Identify construction or dredging projects with known dates from public sources. Test whether the pipeline detects them **without being told where to look**.

**Kill condition:** if a known major development is invisible in the change detection, the method does not work.

### D4. What this becomes

If both gates pass, the product is a **development and disturbance chronology** for the Jordanian coast — annual, back to 1984, with change quantified inside and outside the Reserve. That is exactly the kind of evidence a World Heritage state-of-conservation report needs, and it cannot be reconstructed later.

---

## 4. Variable E — Flood events

### E0. Be clear about what this is and isn't

**This is not a product.** It is a test that closes an open question, and it is cheap.

The hyperpycnal finding says flood sediment is invisible to optical satellites. That is currently a claim from the literature applied to our null. **We can test it in our own data.**

Also note: rainfall forecasting for Aqaba already exists and is provided by the Jordan Meteorological Department. We are not competing with that.

### E1. The test — a flood-event catalogue

1. Build a rainfall series over the Wadi Yutum catchment from ERA5, 1984–2026
2. Register a flood threshold **before** looking at any imagery — use published Aqaba rainfall intensities as the basis and cite them. Historical events include 24-hour totals of 34 mm (1953), 65 mm (1975), 42.5 mm (1980)
3. Produce a dated event catalogue. Expect roughly one event every two years — flash floods of varying magnitude have hit Aqaba on average biennially over recent decades, with frequency reported to be increasing
4. For each event, pull every optical scene within ±10 days and test for **any** surface signature at the wadi mouth

### E2. What each outcome means

| Outcome | Interpretation |
|---|---|
| No optical signature at any event | **Confirms hyperpycnal.** The mechanism is now demonstrated in our own data, not just cited |
| Signature at large events only | A magnitude threshold exists — report it |
| Signature at most events | The hyperpycnal explanation does not hold here, and the Gate B clarity null needs re-examining |

⚠ **Rare-event warning.** Roughly 20 events over 42 years. Register the base rate and the power in advance. This test can confirm a mechanism; it cannot support a predictive claim at that n.

### E3. What may not be claimed

- ❌ Not a flood forecast — that is the met service's job
- ❌ Not sediment delivery to the reef — the transport is underwater and unobservable
- ✅ A dated event catalogue, and a mechanism confirmed or refuted

---

## 5. Data sources — free, verified

| Source | For | Account |
|---|---|---|
| **Sentinel-1 GRD** (Copernicus Data Space) | Oil, surface films — 6–12 d, all-weather | CDSE (free) |
| **Sentinel-2 MSI** (CDSE) | Construction, shoreline — 10 m, 2015– | CDSE (free) |
| **Landsat 4–9** (Planetary Computer) | Long change record — 30 m, 1984– | None; anonymous SAS signing verified |
| **ERA5 10 m wind + precipitation** (CDS) | Wind window, catchment rainfall — hourly, 1940– | CDS (free) |
| Jordan Meteorological Department | Aqaba rainfall records | Public reports |

**Reminder:** Landsat C2 on AWS is Requester-Pays. Use Planetary Computer.

---

## 6. Build order

```
FIRST — the cheap kill-checks. Nothing is built before these report.
  [ ] Gate C1  wind window fraction, by month        ~hours
  [ ] Gate D1  is the coast actually changing?       ~hours

THEN — only for variables that survived
  [ ] Gate C2  look-alike rate / false-positive floor
  [ ] Gate D2  retrospective detection of known works
  [ ] Gate C3  hunt for a confirmed spill with a date

CHEAP AND SEPARATE — run whenever
  [ ] Variable E  flood catalogue + optical signature test
```

Both previous variables cost time by building before checking. Do not repeat it.

---

## 7. Definition of done

- [ ] Gate C1 and D1 reported, pass or fail, with numbers
- [ ] For survivors: false-positive floor, detection cadence, validation status
- [ ] For failures: the mechanism named, in the same format as the clarity and light write-ups
- [ ] The flood catalogue with its optical-signature verdict
- [ ] `RESULTS.md` and `NUMBERS.md` updated with a source command per figure
- [ ] The rebuild log: which components were needed here that no previous variable anticipated

---

## 8. What may NOT be claimed

- Not "pollution monitoring" — oil and surface films only, and only in the wind window
- Not an operational alert for anything without validation against a confirmed dated event
- Not flood forecasting
- Not sediment delivery to the reef — physically unobservable from orbit
- Not that any variable works before its gates pass

## 9. Framing note

If all three fail, we still gain: a quantified statement of which of Jordan's nine stated monitoring priorities are satellite-deliverable in this specific water, with the mechanism named for each failure. The clarity and light failures already proved that output has value. Three more would be a worse outcome than success — but not a bad one.

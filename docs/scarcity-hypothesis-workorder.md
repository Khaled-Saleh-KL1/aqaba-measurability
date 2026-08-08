# Work Order — Testing "Scarcity Sets the Sign"

**For:** Claude Code
**Status of inputs:** basin list is INCOMPLETE — see §1. Do not start §3 until it is filled in.

---

## 0. The hypothesis, in one sentence

Stratification traps cells in the light (helps) and cuts nutrient supply from below (hurts). Which effect wins depends on what the basin was already short of. Sharpened axis:

> **Does the limiting resource come from below?**
> - **Yes** (nitrate, phosphate, silicate — delivered by mixing) → stratification cuts supply → **negative** temperature–chlorophyll correlation
> - **No** (light from above; iron from dust and shelf) → stratification only helps → **positive**

This reframing is deliberate: it puts iron-limited HNLC systems on the positive side, which "nutrients vs light" does not.

Known anchors to reproduce: **Gulf of Alaska r = +0.613** (nitrate-replete, iron/light constrained), **Labrador r = −0.618** (deep-convection nutrient resupply). Same latitude, opposite sign.

---

## 1. ⚠️ BASIN LIST — MUST BE FILLED IN BEFORE STARTING

The 23 basins and their exact bounding boxes must come from the existing pipeline. Do not redraw boxes, do not infer names, do not substitute. Copy them verbatim from the code that produced the correlation values.

| # | basin_name (pipeline string) | lat_min | lat_max | lon_min | lon_max | hemisphere | r (existing) |
|---|---|---|---|---|---|---|---|
| 1 | Djibouti (Gulf of Aden) |  |  |  |  | N | -0.658 |
| 2 | Peru (Humboldt) |  |  |  |  | S | -0.950 |
| 3 | Great Barrier Reef |  |  |  |  | S | — |
| 4 | Oman (Arabian Sea) |  |  |  |  | N | -0.838 |
| 5 | Saudi (Red Sea) |  |  |  |  | N | +0.381 |
| 6 | UAE (Arabian Gulf) |  |  |  |  | N | -0.886 |
| 7 | Egypt (Red Sea) |  |  |  |  | N | -0.935 |
| 8 | Gulf of Aqaba | 29.00 | 29.55 | 34.60 | 35.05 | N | -0.745 ⚠ |
| 9 | California |  |  |  |  | N | -0.605 |
| 10 | Gulf of Maine |  |  |  |  | N | -0.656 |
| 11 | Ireland (Celtic Sea) |  |  |  |  | N | +0.449 |
| 12 | Okhotsk |  |  |  |  | N | -0.192 |
| 13 | North Sea (Dogger) |  |  |  |  | N | -0.070 |
| 14 | Southern Ocean |  |  |  |  | S | — |
| 15 | Labrador |  |  |  |  | N | -0.618 |
| 16 | Gulf of Alaska |  |  |  |  | N | +0.613 |
| 17 | Scotland (Hebrides) |  |  |  |  | N | +0.376 |
| 18 | Baltic Proper |  |  |  |  | N | -0.196 |
| 19 | Bering Shelf |  |  |  |  | N | +0.524 |
| 20 | Norway (Lofoten) |  |  |  |  | N | +0.646 |
| 21 | Barents |  |  |  |  | N | — |

> **Filled 2026-08-05 from the session record — read before use.**
> **Bounding boxes are NOT here.** Only Gulf of Aqaba was ever written down outside the pipeline
> (`aqaba_chl/config.py::GOA_NORTH`). The other 20 live in Khaled's basin registry — dump them from
> the config rather than reconstructing them, because a wrong box corrupts every downstream number
> silently.
> ⚠ **The `r` column mixes sources.** Some values are best-of-12-month figures from the original
> twelve basins; others come from the 23-basin expansion. **Aqaba appears in the record as both
> −0.745 (month-selected) and −0.302 (fixed window)** — the −0.745 shown here is the one that
> *failed* permutation testing (p 0.0035 → 0.115). Do not mix conventions in one column; pick one
> and re-derive all 21 from the same code path.
> Latitudes are the values quoted in analysis; treat as approximate basin centroids, not box edges.
> Two basins from the 23 are not recoverable from the session record and are missing here.

Note from the existing results: 10 basins lie below \|45°\| and **all 10 are negative**; 6 of those 10 are in the Red Sea / Arabian region. That clustering drives the effective sample size — see §6.

Also needed from the existing pipeline, per basin:
- the correlation **value** `r`, not just its sign
- the number of years and observations behind it
- the exact chlorophyll product, sensor, and processing version used
- whether `r` is contemporaneous annual-mean vs annual-mean (assumed) or something else

---

## 2. Data sources — all free, all confirmed available

Verify current versions on access; these products get reissued.

### 2.1 Nutrients — World Ocean Atlas 2023 (NOAA NCEI)

<cite index="40-1">Inorganic nutrients (phosphate, silicate, nitrate) are available at one-degree resolution for 1965–2022,</cite> <cite index="39-1">in netCDF, ASCII, CSV and shapefile formats,</cite> <cite index="44-1">at standard depth levels for annual, seasonal and monthly compositing periods.</cite> Note that <cite index="44-1">quarter-degree fields exist for temperature and salinity only</cite> — nutrients are 1° and that is the resolution ceiling for this analysis.

- Landing page: `https://www.ncei.noaa.gov/access/world-ocean-atlas-2023/`
- Data root: `https://www.ncei.noaa.gov/data/oceans/woa/WOA23/`
- Take: **nitrate, phosphate, silicate**, 1° grid, **seasonal** fields (monthly nutrient coverage thins with depth — check Table 4 of the WOA23 documentation for depth limits per averaging period before assuming monthly works).
- <cite index="42-1">WOA seasons: winter = Jan–Mar, spring = Apr–Jun, summer = Jul–Sep, fall = Oct–Dec.</cite> **These are calendar seasons, not hemisphere-corrected.** For southern-hemisphere basins, "local winter" = the Jul–Sep field. Get this wrong and roughly a third of the table is silently inverted.
- Depth levels needed: surface (0 m), and the full profile down to ~300 m for the nutricline calculation (§3.1).
- Units are µmol/kg. Do not assume µmol/L.

### 2.2 Mixed layer depth — two products, use both

**(a) Climatology — de Boyer Montégut (free, no account, small download).**
<cite index="66-1">Monthly MLD climatology on a 1°×1° grid, computed per profile with a density threshold of 0.03 kg/m³ from a 10 m reference depth.</cite> <cite index="65-1">Based on ~7.3 million casts from Argo and the NOAA World Ocean Database between 1970 and 2021, including marine-mammal and ice-tethered profiler data for the high latitudes</cite> — that last point matters for Barents and Southern Ocean coverage.

- `https://www.seanoe.org/data/00806/91774/` (DOI 10.17882/91774)
- A variant with a 5 m reference depth exists at `https://www.seanoe.org/data/00870/98226/` — **pick one and use it for all 23 basins.** Recommend the 10 m version.

**(b) Interannual — GLORYS12V1 (needs a free Copernicus Marine account).**
<cite index="47-1">Eddy-resolving 1/12° reanalysis with 50 vertical levels covering 1993 onward, NEMO forced by ERA5 in recent years, with daily and monthly mean files including mixed layer depth.</cite>

- Product ID: `GLOBAL_MULTIYEAR_PHY_001_030`
- Variable: `mlotst`
- Access via the `copernicusmarine` Python toolbox
- ⚠️ <cite index="48-1">The full daily dataset is ~15.7 TB.</cite> **Subset by bounding box server-side and use monthly means.** Do not attempt a global or daily pull.

⚠️ **Deep-convection failure mode.** Many MLD products cap or underestimate depth where convection is deep. Labrador convection reaches well past 1000 m; the Gulf of Aqaba routinely reaches ~300 m and was measured near 860 m in the exceptionally cold winter of 1992. If a product returns 150 m for Labrador, the product is wrong. Flag it; do not accept it.

### 2.3 Dust deposition — MERRA-2 (Earthdata login required)

<cite index="59-1">Collection M2TMNXADG (`tavgM_2d_adg_Nx`), monthly mean aerosol diagnostics (extended), 0.625° × 0.5°, containing dry and wet deposition of each aerosol component and dust emission and sedimentation per size bin, covering 1980–present.</cite>

- `https://disc.gsfc.nasa.gov/` → search M2TMNXADG
- Take dust dry + wet deposition, sum them, annual mean. Convert to g m⁻² yr⁻¹ and state the conversion.
- Cross-check option: <cite index="58-1">M2TMNXAER (`tavgM_2d_aer_Nx`) carries dust column mass density and 550 nm aerosol optical thickness</cite> if the deposition fields are awkward.

### 2.4 PAR

NASA OB.DAAC L3 monthly PAR — **same sensor and same processing version as the chlorophyll already in the pipeline.** Do not mix sensors; a sensor change mid-record will look like a climate signal.

### 2.5 Bathymetry

GEBCO or ETOPO. Mean and max depth, plus shelf fraction (fraction of box shallower than 200 m).

### 2.6 Climate indices (for §5.4)

NOAA PSL climate indices: Niño 3.4, DMI/IOD, NAO, PDO, NPGO, and a monsoon index for the Arabian basins. Monthly, free, no account.

---

## 3. Derived variables — the four that matter

### 3.1 Nutricline depth and the mixing gap ← **highest priority**

MLD alone does not tell you whether mixing reaches nutrients. A 100 m mixed layer over a nutricline at 60 m resupplies the surface; the same 100 m over a nutricline at 300 m does nothing.

```
nutricline_depth      = shallowest depth where WOA nitrate first exceeds 1.0 µmol/kg
                        (interpolate between standard levels; use the LOCAL WINTER field)
mixing_gap            = mld_winter_max − nutricline_depth
```

**Prediction:** `mixing_gap > 0` (mixing reaches the nutricline) → negative `r`. `mixing_gap < 0` → positive `r`.

Sensitivity: recompute with thresholds of 0.5 and 2.0 µmol/kg and report all three. If the sign sort flips with the threshold, say so — that is a result, not a problem to hide.

Edge case: in permanently nutrient-replete basins (HNLC), surface nitrate never drops below the threshold, so `nutricline_depth` is undefined/zero. Flag these explicitly as `nutricline_undefined` rather than assigning 0 — they are the positive-sign class by construction, and conflating "no nutricline" with "nutricline at the surface" would invert them.

### 3.2 MLD interannual variability — the size of the lever

A lever that does not move cannot do anything. From GLORYS per-year winter maxima:

```
mld_winter_max[year]  = max monthly mlotst in the local winter of that year
mld_lever             = std(mld_winter_max) across years
mld_range_clim        = mld_winter_max_clim − mld_summer_min_clim
```

**Prediction:** `|r|` scales with `mld_lever`. Permanently stratified oligotrophic basins have a tiny lever and should show weak correlations regardless of sign; deep-convection basins should show strong ones.

This is the test that uses your 23 correlation **values** instead of 23 signs, and it is where nearly all your statistical power is.

### 3.3 PAR anomaly — as a confounder, not a classifier

Warm years are often sunny years. A positive `r` in a light-limited basin could be direct insolation with no stratification involved. Build per-basin annual PAR anomaly and re-run the temperature–chlorophyll correlation as a **partial correlation controlling for PAR**. If the sign survives, the mechanism story holds. If it collapses, you were measuring sunshine.

### 3.4 Lag structure

Current correlations are contemporaneous annual means. The mechanism is winter mixing → spring production. Build and compare:

| Variant | Predictor | Response |
|---|---|---|
| A (existing) | annual mean SST, year *t* | annual mean chl, year *t* |
| B | winter mean SST, year *t* | spring mean chl, year *t* |
| C | winter max MLD, year *t* | spring mean chl, year *t* |
| D | winter max MLD, year *t* | annual mean chl, year *t* |

**Prediction:** C > B > A in magnitude. If the lagged mechanistic version beats the contemporaneous proxy version, that is mechanism confirmation rather than pattern-matching.

---

## 4. Regime classification — write the rule, then apply it blind

**Do not look at the correlation signs while assigning regimes.** A previous result in this project was killed by an unpriced post-hoc threshold search. Do not repeat it.

Procedure: pull data → write the rule to a file → apply mechanically to all 23 → only then join to `r`.

Primary rule (apply in order, first match wins):

1. `nutricline_undefined` OR `no3_surface_winter ≥ 5 µmol/kg` → **`supply_from_above`** (predicted sign: **positive**)
2. `mixing_gap > 0` → **`supply_from_below`** (predicted sign: **negative**)
3. `mixing_gap ≤ 0` AND `no3_surface_summer < 1 µmol/kg` → **`supply_from_below_weak`** (predicted sign: **negative, small |r|**)
4. otherwise → **`ambiguous`** (no prediction)

Also record `np_ratio_winter` against Redfield (16:1) so N- and P-limitation can be separated later inside the `supply_from_below` class. The northern Red Sea is documented as phosphate-limited in summer, so expect that subclass to be non-empty.

Thresholds (5 µmol/kg, 1 µmol/kg) are provisional. **Change them only before seeing any signs, and log the change and the reason.** Changing them afterwards invalidates the test.

---

## 5. Tests — pre-specify all of these before running any

### 5.1 Sign test (weak, run it anyway)
2×2 contingency of predicted sign × actual sign, Fisher's exact test. Report effective sample size, not nominal.

### 5.2 Magnitude test (this is the real one)
Regress `r` (continuous) on `mixing_gap`, `mld_lever`, `no3_surface_winter`, `par_annual`, `mean_depth`. Report coefficients with block-bootstrapped CIs.

### 5.3 Comparison against the dead hypothesis
Does `mixing_gap` sort the signs better than latitude did? The latitude benchmark to beat is **Spearman +0.394 (p = 0.063)** on 23 basins. State this comparison explicitly.

### 5.4 Teleconnection check
Regress each basin's chlorophyll anomaly on the relevant climate index. If Labrador tracks NAO and Gulf of Alaska tracks PDO/NPGO, that is an alternative explanation for the same sign split and must be reported alongside, not buried.

### 5.5 Pixel-level (the biggest unlock — do this last, do it carefully)

Drop the spatial averaging. Every pixel has its own time series, its own `r`, its own MLD and nutricline. This turns n = 23 into a real regression surface — **and it lets you test a prediction the basin-level analysis cannot:** if scarcity sets the sign, the sign should **flip within a single basin** along a nutricline/MLD gradient. The Gulf of Alaska should differ between its HNLC offshore core and its shelf-influenced margin. That is an internal replication with a pre-specified spatial prediction.

⚠️ **Pixels are not independent.** Going pixel-level does NOT dissolve the pseudo-replication problem — it relocates it. Ocean decorrelation scales are roughly 50–100 km, so a basin yields tens of effectively independent samples, not thousands. Computing p-values off n = 50,000 pixels produces absurd numbers and destroys the paper's credibility on exactly the point it is otherwise strongest.

Therefore, split the two jobs:
- **Estimating the functional form** → use every pixel.
- **Inference** → spatial block bootstrap (blocks ≥ 100 km), or a mixed model with basin as a random effect. Build the inference machinery FIRST, before you see any pretty coefficients.

Also handle: reanalysis MLD is much smoother than pixel-scale chlorophyll (scale mismatch — note it); and pixel data density varies enormously with latitude, so weight or threshold by observation count before comparing `r` values.

---

## 6. Falsification criteria — commit to these in writing before running

The hypothesis **fails** if:
- `mixing_gap` sorts signs no better than latitude did (Spearman ≤ +0.394), **or**
- `|r|` shows no relationship with `mld_lever` (CI on the coefficient spans zero), **or**
- the temperature signal does not survive partial correlation controlling for PAR in the positive-sign basins

Compute statistical power **before** running §5.1. With ~23 basins and an effective independence closer to 12–15 after the Red Sea cluster, a 2×2 sign test only reaches significance on a near-perfect sort. Know that going in so you are not arguing about 18/23 afterwards.

---

## 7. Deliverables

1. `basin_covariates.csv` — one row per basin, every field in §2–§3, plus `regime_call` and `rule_triggered`
2. `mld_winter_max_by_year.csv` — basin × year, from GLORYS
3. `classification_rule.md` — the rule as applied, timestamped, written before the join
4. `results.md` — every test in §5, including the ones that failed
5. `extraction_notes.md` — product versions, masked-area fractions per basin, hemisphere handling, every judgement call
6. Code, reproducible end to end from raw downloads

## 8. Sanity checks — run before anything else

| Check | Expected | If it fails |
|---|---|---|
| Aqaba `mld_winter_max` | order 300 m | MLD product capping, or box over land/coast |
| Labrador `mld_winter_max` | much deeper than Aqaba, hundreds to >1000 m | same |
| Gulf of Alaska `no3_surface_winter` | high, not drawn down (HNLC) | wrong depth level or wrong field |
| Every basin | `mld_winter_max > mld_summer_min` | hemisphere bug — check the S-hemisphere season mapping |

Report all four whether they pass or fail.

## 9. Do not

- Do not compute or look at correlation signs before the regime rule is written and applied
- Do not adjust thresholds after seeing results without logging the change
- Do not drop or substitute a basin because it looks awkward
- Do not report pixel-level p-values without spatial block bootstrapping
- Do not fill a missing value with a nearby basin's value — leave it empty and note why
- Do not stop at the first test that works

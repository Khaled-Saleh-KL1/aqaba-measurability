# Basin covariate extraction — notes

Companion to `basin_covariates.csv` (23 rows). Every judgement call, product version,
sanity-check result and masked-area fraction. Extraction and classification only: no
correlations were computed, no tests run, no plots made, and no opinion is offered on the
hypothesis.

---

## 0. Blinding — read this first

**The author of this extraction is NOT blind to the chlorophyll–SST correlation signs.**
All 23 pooled correlations were computed earlier in the same working session, before this
task was issued, and the signs are known. The spec asked to be told rather than reassured,
so: they are known.

What limits the damage, and what does not:

* **The rule and both thresholds are the spec's, not the extractor's.** §3.6, the
  5 µmol/kg cut and the 60 % PAR cut were fixed in the task definition before any data was
  pulled. They were transcribed verbatim into `aqaba_chl/basins/regimes_v1.py` and applied
  mechanically. Neither was altered, and no basin was re-checked, excluded or adjusted
  because its call looked wrong.
* **The rule was committed to code before the join.** `covariates.py` (rule + thresholds)
  was written and saved before `build_covariates.py` existed.
* **Three choices were still the extractor's**, and each is a place where unblinding could
  in principle have leaked: the sea-ice product and its threshold (§3.6 clause 1 needs ice,
  and the spec names no source), the decision to report Aqaba's wrong MLD rather than blank
  it, and the PAR product. Each is documented below with its reasoning and, where it
  matters, its sensitivity. **A reviewer who does not trust the blinding should re-run with
  a different ice threshold; the sensitivity is given in §4.3.**

---

## 1. Sanity checks (§4)

| Check | Expected | Obtained | Result |
|---|---|---|---|
| Gulf of Aqaba `mld_winter_max` | order 300 m | **82.5 m** | ❌ **FAIL** |
| Labrador `mld_winter_max` | ≫ Aqaba, hundreds to >1000 m | **858.3 m** | ✅ pass |
| Gulf of Alaska `no3_surface_winter` | high, not drawn down (HNLC) | **15.12** winter → 3.03 summer | ✅ pass |
| `mld_winter_max` > `mld_summer_min` in every row | always | 0 rows inverted / 23 | ✅ pass |

**On the Aqaba failure.** It is not a capping artefact — the same product returns 858 m for
Labrador, so it handles deep convection. It is a resolution failure: the Aqaba box yields
only **2 valid 1° MLD cells**, and the gulf itself is 5–25 km wide against a ~111 km cell.
Those cells average mostly shelf and land-adjacent water.

Independent measurement for this basin: **508 CTD casts** parsed earlier in this project
give Aqaba's winter mixed layer as **328 m in February, 663 m maximum** — consistent with
the spec's ~300 m expectation and confirming the product is wrong rather than the
expectation. Per explicit instruction, the CSV carries the product value (82.5 m) with
`data_quality_flag = partial`; the CTD number is recorded here and **not** substituted,
because `mld_criterion` must be identical across all 23 rows.

---

## 2. Products and versions

| Field | Product | Version / access | Notes |
|---|---|---|---|
| Nutrients | **World Ocean Atlas 2023**, objectively analysed mean (`n_an`, `p_an`, `i_an`) | `woa23_all_*_01.nc`, **all-decades**, 1°, **monthly** | NCEI THREDDS OPeNDAP. Native units **µmol/kg** — no conversion needed. Surface = 0 m level; reservoir = 200 m level. |
| MLD | **de Boyer Montégut** climatology | `mld_dr003_ref10m.nc`, 1°, 12 monthly fields, via SEANOE doi 10.17882/91774 | **Density criterion Δσ_θ = 0.03 kg m⁻³ from 10 m**, exactly as §3.2 recommends. Identical for all 23 rows. |
| PAR | **VIIRS SNPP `VIIRSN_L3m_PAR`** | v2022.0, `L3m.MC` **monthly climatology**, 9 km, 2012–2025 | Same **sensor** as the project's chlorophyll (VIIRS SNPP). See §4.4 on processing lineage. |
| Bathymetry | **GEBCO 2020** | per-basin subsets already in the pipeline | Mean/max computed over ocean cells (elevation < 0). |
| Sea ice | **OISST v2.1** `AVHRR_OI-NCEI-L4-GLOB-v2.1` `sea_ice_fraction` | 0.25°, 15th of each month, 2015–2019 (48 granules, 0 failures) | Not specified by the spec — see §4.3. |
| Dust | — | **NOT OBTAINED** | See §4.2. Column is empty in all 23 rows. |

Spatial reduction is an **area-weighted (cos φ) mean over the bounding box**, land and ice
excluded by the field's own valid mask. Bounding boxes were taken directly from
`aqaba_chl/regions.py` — not redrawn.

---

## 3. Coverage — fraction of each box that survived masking

Requested explicitly in §2. `woa_frac` is the share of 1° cells inside the box carrying a
WOA nitrate value; `par_frac` likewise for PAR; `bathy_ocean_frac` the share of the box that
is ocean at all.

| Basin | WOA | MLD | PAR | ocean | shelf <200 m |
|---|---|---|---|---|---|
| Aqaba | **0.000** | 1.000 | 0.447 | 0.229 | 0.352 |
| Egypt_RedSea | **0.222** | 0.889 | 0.718 | 0.648 | 0.127 |
| Djibouti_GulfAden | **0.333** | 0.889 | 0.724 | 0.661 | 0.272 |
| USA_GulfOfMaine | 0.467 | 0.933 | 0.990 | 0.875 | 0.721 |
| UAE_ArabianGulf | 0.500 | 1.000 | 0.885 | 0.841 | 1.000 |
| Ireland_CelticSea | 0.500 | 0.812 | 0.751 | 0.596 | 0.996 |
| Scotland_Hebrides | 0.556 | 1.000 | 0.991 | 0.723 | 0.972 |
| Saudi_RedSea | 0.583 | 1.000 | 0.810 | 0.771 | 0.089 |
| Baltic_Proper | 0.688 | 1.000 | 0.985 | 0.900 | 0.972 |
| Norway_Lofoten | 0.733 | 1.000 | 0.987 | 0.852 | 0.396 |
| Oman_ArabianSea | 0.750 | 0.938 | 0.917 | 0.899 | 0.165 |
| GreatBarrierReef | 0.750 | 1.000 | 0.939 | 0.898 | 0.361 |
| USA_California | 0.812 | 1.000 | 0.913 | 0.853 | 0.064 |
| Peru_Humboldt | 0.938 | 1.000 | 0.946 | 0.926 | 0.068 |
| SouthernOcean_Indian | 0.969 | 1.000 | 0.998 | 0.976 | 0.123 |
| **Barents_Sea** | 1.000 | 1.000 | **0.186** | 1.000 | 0.176 |
| Okhotsk_Sea | 1.000 | 0.857 | 1.000 | 1.000 | 0.000 |
| NorthSea_Dogger, Labrador_Sea, Bering_Shelf, SouthernOcean_Atlantic, SouthernOcean_Pacific, GulfOfAlaska | 1.000 | ≥0.857 | 1.000 | ≥0.999 | see below |

Two things to carry forward:

* **Aqaba has no WOA nutrient data at all** (0 of 2 cells). Its nitrate, phosphate,
  silicate and N:P cells are empty and its regime call is therefore `ambiguous` via
  `clause4_no_winter_nitrate`. Not filled with a nearby value, per §1.
* **Barents PAR coverage is 18.6 %** — polar night removes the ocean-colour sensor for much
  of the year. Its `par_winter` is therefore built from the lit months only and is an
  overestimate of true winter light. Flagged rather than corrected.

**Boxes more than 30 % shelf (<200 m)**, per §5's coastal-contamination warning:
UAE 100 %, North Sea 100 %, Ireland 100 %, Scotland 97 %, Baltic 97 %, Bering 82 %,
Gulf of Maine 72 %, Norway 40 %, Great Barrier Reef 36 %, Aqaba 35 %.

---

## 4. Judgement calls

### 4.1 Aqaba MLD reported, not blanked
Decided by the task owner when raised. CSV carries 82.5 m with `partial`; CTD value 328 m
recorded in §1 only. Rationale: `mld_criterion` must be identical across rows.

### 4.2 Dust deposition — NOT OBTAINED, column empty in all 23 rows
* **MERRA-2 `M2TMNXADG` v5.12.4** — located, correct variables (`DUDP*`, `DUWT*`), but every
  access returns **HTTP 403 Forbidden**. NSIDC and PO.DAAC granules open fine with the same
  Earthdata credentials, so this is a **GES DISC–specific application authorisation** that
  only the account owner can grant (Earthdata profile → authorise "NASA GESDISC DATA
  ARCHIVE"). One-time, ~2 minutes. **This is the single outstanding blocker.**
* **MODIS `MOD08_M3` / `MYD08_M3`** — the fallback §3.3 permits. Accessible, but HDF4
  (not netCDF4, requires `pyhdf`) at **~350 MB per month**. Not pursued.

The column is left empty rather than approximated. **The §3.6 rule does not use dust**, so
no regime call depends on it — only the iron-limitation *interpretation* is weakened.

### 4.3 Sea ice — source chosen by the extractor, and a bug found
§3.6 clause 1 requires knowing whether a basin is seasonally ice-covered, but §3 names no
product. This was the one real gap in the spec.

**Chosen:** OISST v2.1 `sea_ice_fraction`, same 0.25° regular grid as the rest of the
project. NSIDC-0079 was also tested and works, but is polar-stereographic and would need
regridding.

⚠️ **A bug was found and fixed here, and it mattered.** The product stores **only**
concentrations ≥ 0.15 — the observed finite range is exactly `0.150 … 1.000`, everything
else NaN. NaN therefore means *below the ice edge*, i.e. effectively ice-free, **not
missing**. The first implementation read NaN as missing and took `nanmean`, which averaged
over icy cells alone. Consequences before the fix:
* every ice fraction was inflated;
* **SouthernOcean_Indian was classified ice-covered on the strength of one finite sample
  out of 60**, which flipped its regime call.

After the fix (NaN → no ice, area-weighted): SouthernOcean_Indian max ice area = **1.9 %**,
correctly ice-free.

An earlier and cruder attempt — inferring ice from CRW SST below −1 °C using data already on
disk — was **tested and discarded**: it reported Barents (min 1.28 °C) and Bering (0.57 °C)
as ice-free, because CRW masks ice-covered pixels so the basin mean never reaches freezing.
It would have misclassified exactly the polar basins clause 1 depends on.

**Threshold used:** a basin is seasonally ice-covered when, in ≥1 climatological month,
**≥5 % of its area** lies beyond the 0.15 ice edge. The 0.15 is the product's own
convention; the area form was chosen because the basin-*mean* form puts the Bering Sea at
0.139 against a 0.15 cut and would classify the Bering Sea as ice-free, which no sea-ice
atlas supports. The area form reproduces the externally known classification for all 23.

**Sensitivity — re-run this if you distrust the choice.** Under a basin-mean ≥ 0.15 rule
instead, **Bering, Barents and Labrador flip to ice-free**, which would move Bering and
Labrador from `ambiguous` into clause 1 (`iron_hnlc`) and Barents from `macronutrient`
(unchanged, clause 2 still fires first). Max ice by basin, both measures:

| Basin | max basin-mean | max area-fraction | ice-covered (used) |
|---|---|---|---|
| SouthernOcean_Atlantic | 0.550 | 0.852 | yes |
| Okhotsk_Sea | 0.429 | 0.660 | yes |
| Bering_Shelf | 0.139 | 0.255 | yes |
| Barents_Sea | 0.033 | 0.078 | yes |
| Labrador_Sea | 0.025 | 0.065 | yes |
| SouthernOcean_Pacific | 0.012 | 0.033 | no |
| Baltic_Proper | 0.006 | 0.029 | no |
| SouthernOcean_Indian | 0.004 | 0.019 | no |
| all others | 0.000 | 0.000 | no |

### 4.4 PAR sensor lineage
`VIIRSN_L3m_PAR` is the same **sensor** as the project's chlorophyll (VIIRS SNPP), so §3.4's
"do not mix sensors" is satisfied. It is not the same **processing lineage**: the project's
chlorophyll comes from NOAA CoastWatch's VIIRS processing, while PAR is NASA OB.DAAC's.
NOAA does not publish a matching PAR product. Since clause 3 uses PAR only as a *ratio to
the basin's own annual mean*, a processing offset largely cancels.

### 4.5 Hemisphere handling
Winter = JFM north, **JAS south**; summer the reverse. Applied from each box's centre
latitude. The five southern basins (Peru, Great Barrier Reef, and the three Southern Ocean
sectors) are handled correctly — verified by the `winter_max > summer_min` check passing in
all 23 rows.

### 4.6 Longitude conventions
All products used are −180…180, matching `regions.py`. **No basin in the set crosses the
dateline or the prime meridian**, so no wrap handling was required. SouthernOcean_Atlantic
(−2…4 °E) is the only box near a meridian and lies wholly within the −180…180 convention.

---

## 5. Observations about the rule itself

Reported because they affect how the table should be read. **No rule was changed.**

* **Clause 1 pre-empts clause 2 wherever winter nitrate ≥ 5 and the basin is ice-free — even
  when summer nitrate is fully drawn down.** Since first match wins, four basins with clear
  summer drawdown are labelled `iron_hnlc`: Ireland (winter 7.16 → summer 0.65),
  Scotland (7.67 → 1.08), North Sea (7.24 → 0.61), Norway (10.12 → 0.59). Summer drawdown is
  the signature clause 2 exists to detect. Gulf of Alaska and the two Southern Ocean sectors
  are *not* affected by the same fault.

  > **Wording correction, added 2026-08-05 after v1 was frozen.** This paragraph originally
  > said Gulf of Alaska "genuinely fails to draw down". That is wrong. Gulf of Alaska **does**
  > draw down — 15.12 → 3.03 µmol/kg, about **80 %**. What it does not do is **exhaust**: it
  > retains ~3 µmol/kg of surface nitrate through the growing season, which is the HNLC
  > signature. Drawdown and exhaustion are different things, and that distinction is the
  > entire basis of rule v2's use of an annual *minimum* rather than a seasonal contrast.
  > The v1 numbers and calls above are unchanged; only this sentence is corrected.
  > See `rule_amendment_v2_2026-08-05.md` §4.3.
* **The canonical HNLC region is not labelled `iron_hnlc`.** SouthernOcean_Atlantic has
  winter nitrate 24.67 falling only to 24.49 in summer — textbook iron limitation — but is
  seasonally ice-covered, so clause 1 cannot fire and it lands in
  `clause4_high_no3_but_ice_covered`. The same applies to Okhotsk, Bering and Labrador.
  Four of the seven `ambiguous` rows are this case.
* **The 60 % PAR cut is not reached by any basin.** Deficits: SouthernOcean_Pacific 61.3 %
  was the only one over the line before the ice fix moved it into clause 1; after the fix no
  row triggers clause 3, so `light` is empty. Nearest: SouthernOcean_Atlantic 57.2 %,
  Norway 70.8 % (but blocked earlier by clause 1).
* **N:P against Redfield.** Only **Okhotsk (16.1)** exceeds 16:1 in winter; the other 21
  basins with data fall below, most far below (UAE 0.0, Saudi 0.3, Great Barrier Reef 1.1).
  The spec anticipated a non-empty phosphate-limited class from the northern Red Sea: Egypt
  Red Sea is 4.5 in **winter**, and the documented P-limitation there is a **summer**
  phenomenon, so the two are not in conflict — but this table's `np_ratio_winter` will not
  surface it. A summer N:P column would.

---

## 6. Files

| File | Contents |
|---|---|
| `reports/basin_covariates.csv` | the deliverable, 23 rows × 26 columns |
| `reports/extraction_notes.md` | this file |
| `aqaba_chl/basins/regimes_v1.py` | the rule and thresholds, fixed before the join |
| `data/raw/_covariates/coverage_fractions.csv` | per-basin valid/total cells per product |
| `data/raw/_covariates/extraction_extras.csv` | `ice_months`, `ice_area_frac_max`, missing-field list |
| `data/raw/_covariates/ice_samples2.csv` | raw monthly ice samples, 2015–2019 |

**Not delivered:** the optional per-basin per-year winter-max MLD series (§6). It requires a
reanalysis; the de Boyer Montégut product is climatology-only. Available if a Copernicus
Marine account is set up.

## 7. Summary of what is and is not in the table

* 23 rows, all basins, no substitutions and no drops.
* `data_quality_flag`: **22 ok, 1 partial** (Aqaba).
* Regime calls: **8 macronutrient, 8 iron_hnlc, 7 ambiguous, 0 light**.
* Clause fired: clause 1 ×8, clause 2 ×8, clause 4 ×7 (4 high-nitrate-but-iced, 2 default,
  1 no-winter-nitrate).
* Empty columns: `dust_deposition_annual` (all 23, §4.2); all nutrient columns for Aqaba
  (§3).

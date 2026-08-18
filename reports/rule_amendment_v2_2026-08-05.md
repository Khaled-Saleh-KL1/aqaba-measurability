# Amendment: classification rule v1 → v2

**Written 2026-08-05, 22:5x +03, BEFORE any v2 classification was run.**
**No correlation values were consulted in deciding this revision.**

Status at time of writing:

* `reports/basin_covariates.csv` (v1) and `reports/extraction_notes.md` exist and are
  **frozen**. Nothing in this amendment modifies them.
* v2 outputs will be written to separate files. Both rules and both results are published
  side by side.
* The v2 rule is fixed below and will be transcribed into code before being applied.

This file exists because the revision was made **after** v1 results were seen. That is the
circumstance in which a rule change is least trustworthy, so the reasoning is recorded in
advance and in full rather than the working version being shipped quietly. Given that this
project's subject matter is the cost of choosing an analysis after seeing its output, doing
otherwise would be self-refuting.

---

## 1. What was wrong with v1

Diagnosed by the task owner on reading the v1 output. Both faults are in the rule, not in
the extraction.

### 1.1 Clause 1 tested the wrong season — the error is an inversion

v1 clause 1 was `no3_surface_winter >= 5 → iron_hnlc`.

High **winter** surface nitrate is the signature of a basin that **mixes nutrients up in
winter** — that is the supply-from-below case, the *opposite* of what the clause was meant
to identify. HNLC means **failure to draw down during the growing season**: macronutrients
remain high through summer because something other than macronutrients limits. That is a
**summer** quantity.

The v1 extraction notes recorded the symptom precisely — four basins with clear summer
drawdown labelled `iron_hnlc` because clause 1 pre-empted clause 2:

| Basin | winter NO₃ | summer NO₃ | v1 call |
|---|---|---|---|
| Ireland_CelticSea | 7.16 | 0.65 | iron_hnlc |
| Scotland_Hebrides | 7.67 | 1.08 | iron_hnlc |
| NorthSea_Dogger | 7.24 | 0.61 | iron_hnlc |
| Norway_Lofoten | 10.12 | 0.59 | iron_hnlc |

Every one of these exhausts its nitrate every summer. None is iron-limited. They are
textbook seasonally-stratified macronutrient systems.

### 1.2 The winter/summer framing itself inverts every upwelling system

Exposed by the Oman row: **NO₃ 0.692 in winter rising to 8.416 in summer**, because the
southwest monsoon drives coastal upwelling in JJA. Any rule keyed to a winter-versus-summer
contrast has the sign of the seasonal cycle backwards for every eastern-boundary and monsoon
upwelling system in the set — Oman, Peru, California.

The season framing is therefore removed entirely rather than patched.

---

## 2. Rule v2

One variable replaces both v1 clauses.

```
no3_surface_min = min( no3_surface ) over ALL twelve monthly WOA fields
```

Taking the annual **minimum** removes the seasonal framing: it asks only whether the basin
ever exhausts its macronutrients, regardless of which month that happens in. An upwelling
system and a stratified system are treated identically and correctly.

| # | Condition | Class | Directional prediction |
|---|---|---|---|
| 1 | `no3_surface_min ≥ 2.0` | **`supply_from_above`** | POSITIVE |
| 2 | `no3_surface_min < 1.0` | **`supply_from_below`** | NEGATIVE |
| 3 | `1.0 ≤ no3_surface_min < 2.0` | **`ambiguous`** | none |

Class 1: the basin never runs out of macronutrients, so something else — iron, or light —
sets production. Class 2: macronutrients run out, so resupply from depth is the constraint.

### 2.1 Sub-split within class 2

```
mixing_gap = mld_winter_max − nitracline_depth
nitracline_depth = shallowest WOA standard level at which the
                   ANNUAL-MEAN nitrate profile reaches 2.0 µmol/kg
```

| Condition | Expectation |
|---|---|
| `mixing_gap > 0` | winter mixing reaches the reservoir → **strong** negative |
| `mixing_gap ≤ 0` | mixing stays above it; resupply is episodic → **weak** negative |

The 2.0 µmol/kg used to locate the nitracline is **the same number as clause 1**, chosen
deliberately so that no new threshold enters the rule. `mld_winter_max` is the v1 column,
unchanged, from the same de Boyer Montégut product with the same criterion.

This definition was not specified in the amendment brief and was **queried rather than
guessed**; the task owner selected it from three candidates before any of them was computed.

### 2.2 Removed from v2

**The ice-free condition is dropped from classification entirely.** Sea-ice cover is an
*observability* property, not a limitation regime. In v1 it blocked clause 1 for
SouthernOcean_Atlantic — nitrate 24.67 falling only to 24.49 through summer, the canonical
HNLC signature in the entire basin set — and for Okhotsk, Bering and Labrador. Four of v1's
seven `ambiguous` rows were this artefact. Ice now appears only in `data_quality_flag`.

**The `light` class is dropped.** No basin came within reach of the 60 % PAR-deficit
threshold in v1, and the threshold was arbitrary. That nothing qualifies is itself a
reportable result: **the positive-sign class in this set is entirely iron/HNLC-driven, not
light-driven.**

---

## 3. Why this is defensible without reference to any correlation

The revision rests on two things only:

1. **The nutrient data itself.** Ireland, Scotland, North Sea and Norway draw nitrate down
   to 0.59–1.08 µmol/kg every summer. That is measured, and it is incompatible with
   iron/HNLC limitation under any definition. The v1 rule contradicted its own input.
2. **Published oceanography.** HNLC is defined by persistent surface macronutrients through
   the growing season — the Southern Ocean, subarctic North Pacific and equatorial Pacific.
   None of the four reclassified basins appears in that literature; the Southern Ocean and
   Gulf of Alaska, which v2 will place in class 1, are its standard examples.

No correlation value, sign, or p-value was used to reach this revision, and none appears in
this file.

### 3.1 Disclosure, restated

The extractor is **not blind** to the chlorophyll–SST correlation signs (see
`extraction_notes.md` §0). This amendment was authored by the task owner, not the extractor,
and the extractor's contribution was to report the v1 symptoms — which were reported in the
v1 notes *before* this revision was proposed, and are quoted from that file in §1.1 above.

---

## 4. Other changes accompanying v2

### 4.1 Aqaba leaves the 23-basin statistics
Retained in the table, flagged `unclassifiable`, and **excluded from all statistics**. It is
not a bug: the 1° grid cannot resolve a gulf 5–25 km wide. Evidence is in `extraction_notes.md`
§1 and §3 — MLD 82.5 m against a 328 m figure from 508 in-situ CTD casts, and **zero** WOA
nutrient cells inside the box. Nothing is substituted. Aqaba will be handled separately
against the NMP in-situ record.

### 4.2 New column `open_ocean`
Boolean, `shelf_fraction < 0.30`, where shelf fraction is the share of the box shallower
than 200 m (already computed in v1, `coverage_fractions.csv`). Supports a pre-specified
open-ocean-only sensitivity run. Ten of 23 boxes exceed 30 % shelf and four sit at ~100 %.

### 4.3 Correction to the v1 notes
The v1 notes stated Gulf of Alaska "genuinely fails to draw down". **That is wrong and is
corrected in v2.** Gulf of Alaska *does* draw down — 15.12 → 3.03 µmol/kg, about 80 %. What
it does not do is **exhaust**. That distinction is the entire basis of v2's use of an annual
minimum rather than a seasonal contrast, so the wording is corrected before it reaches a
draft. `extraction_notes.md` is amended at this one point only, marked as a post-hoc wording
correction, with the v1 numbers and calls untouched.

### 4.4 Dust
Still empty. GES DISC authorisation is in progress; the MODIS HDF4 fallback is explicitly
not to be used. No regime call in v1 or v2 depends on dust.

---

## 5. Files

| File | Status |
|---|---|
| `reports/basin_covariates.csv` | **v1, frozen** |
| `reports/extraction_notes.md` | **v1, frozen** except the §4.3 wording correction |
| `reports/rule_amendment_v2_2026-08-05.md` | this file |
| `reports/basin_covariates_v2.csv` | v2 output |
| `reports/rule_v1_v2_comparison.md` | per-basin diff of the two rules |
| `aqaba_chl/basins/regimes_v1.py` | v1 rule, retained unchanged |
| `aqaba_chl/basins/regimes_v2.py` | v2 rule |

No test, correlation or plot is run until the v1/v2 comparison has been reviewed.

# Rule v1 vs v2 — per-basin comparison

Classification only. **No correlations were computed, no tests run, no plots made.** The
revision and its justification were written to `rule_amendment_v2_2026-08-05.md` before this
re-run; v1 outputs are unmodified except for one wording correction, flagged in place.

---

## 1. Every basin, both rules

`no3_min` is v2's variable: the minimum surface nitrate across all twelve monthly WOA
fields, µmol/kg.

| Basin | no3_min | v1 call | v2 call | v2 prediction | open ocean |
|---|---|---|---|---|---|
| Aqaba | — | ambiguous | **unclassifiable** | *excluded* | no |
| Egypt_RedSea | 0.128 | macronutrient | supply_from_below | negative | yes |
| Saudi_RedSea | 0.005 | macronutrient | supply_from_below | negative | yes |
| Oman_ArabianSea | 0.256 | ambiguous | supply_from_below | negative | yes |
| UAE_ArabianGulf | 0.000 | macronutrient | supply_from_below | negative | no |
| Djibouti_GulfAden | 0.000 | macronutrient | supply_from_below | negative | yes |
| Ireland_CelticSea | 0.585 | **iron_hnlc** | supply_from_below | negative | no |
| Scotland_Hebrides | 0.772 | **iron_hnlc** | supply_from_below | negative | no |
| USA_California | 0.962 | ambiguous | supply_from_below | negative | yes |
| USA_GulfOfMaine | 0.074 | macronutrient | supply_from_below | negative | no |
| Peru_Humboldt | 1.423 | **iron_hnlc** | **ambiguous** | none | yes |
| Norway_Lofoten | 0.217 | **iron_hnlc** | supply_from_below | negative | no |
| Baltic_Proper | 0.101 | macronutrient | supply_from_below | negative | no |
| NorthSea_Dogger | 0.396 | **iron_hnlc** | supply_from_below | negative | no |
| Barents_Sea | 0.135 | macronutrient | supply_from_below | negative | yes |
| Labrador_Sea | 2.477 | ambiguous | **supply_from_above** | positive | yes |
| Bering_Shelf | 0.744 | ambiguous | supply_from_below | negative | no |
| SouthernOcean_Atlantic | 23.284 | ambiguous | **supply_from_above** | positive | yes |
| GreatBarrierReef | 0.055 | macronutrient | supply_from_below | negative | no |
| SouthernOcean_Indian | 21.381 | iron_hnlc | **supply_from_above** | positive | yes |
| SouthernOcean_Pacific | 19.269 | iron_hnlc | **supply_from_above** | positive | yes |
| Okhotsk_Sea | 0.653 | ambiguous | supply_from_below | negative | yes |
| GulfOfAlaska | 2.872 | iron_hnlc | **supply_from_above** | positive | yes |

## 2. Class counts

| | v1 | v2 |
|---|---|---|
| macronutrient / supply_from_below | 8 | **16** |
| iron_hnlc / supply_from_above | 8 | **5** |
| ambiguous | 7 | **1** |
| light | 0 | *class removed* |
| unclassifiable | — | 1 |

v2 leaves **22 basins in the statistics** (Aqaba excluded), of which **21 carry a directional
prediction**: 16 negative, 5 positive. v1 left 7 basins with no usable call; v2 leaves 1.

## 3. The four v1 misclassifications, corrected

All four drew nitrate to near zero every summer while v1 called them iron-limited, because
v1 clause 1 keyed on *winter* nitrate and pre-empted clause 2.

| Basin | winter | summer | **annual min** | v1 | v2 |
|---|---|---|---|---|---|
| Ireland_CelticSea | 7.16 | 0.65 | **0.585** | iron_hnlc | supply_from_below |
| Scotland_Hebrides | 7.67 | 1.08 | **0.772** | iron_hnlc | supply_from_below |
| NorthSea_Dogger | 7.24 | 0.61 | **0.396** | iron_hnlc | supply_from_below |
| Norway_Lofoten | 10.12 | 0.59 | **0.217** | iron_hnlc | supply_from_below |

The annual minimum is below the summer value in every case, because the true minimum falls
outside JAS — further evidence that a fixed seasonal window was the wrong instrument.

## 4. Dropping the ice condition recovers four basins

| Basin | no3_min | v1 (blocked by ice) | v2 |
|---|---|---|---|
| **SouthernOcean_Atlantic** | **23.284** | ambiguous | **supply_from_above** |
| Labrador_Sea | 2.477 | ambiguous | supply_from_above |
| Bering_Shelf | 0.744 | ambiguous | supply_from_below |
| Okhotsk_Sea | 0.653 | ambiguous | supply_from_below |

SouthernOcean_Atlantic is the decisive one: nitrate never falls below **23.28 µmol/kg** in any
month. It is the canonical HNLC basin in the set and v1 could not label it, purely because it
freezes.

## 5. The positive class is coherent

The five `supply_from_above` basins are **Labrador Sea, all three Southern Ocean sectors, and
the Gulf of Alaska** — the Southern Ocean and subarctic North Pacific, which are the standard
textbook HNLC regions, plus the Labrador Sea, whose 858 m winter convection keeps surface
nitrate replete year-round. No shelf sea and no tropical basin appears in this class.

The `light` class is empty, as anticipated: **the positive-sign class in this set is entirely
iron/HNLC-driven, not light-driven.**

## 6. Peru moves to ambiguous

`no3_min = 1.423` falls in v2's 1.0–2.0 no-prediction band. Peru upwells nitrate-rich water
(summer surface 8.42 under v1's framing) but does draw down at the annual minimum. v2 declines
to predict rather than forcing a class — the intended behaviour of the band.

## 7. `open_ocean` flag

**13 of 23 true** (shelf fraction < 30 %). Shelf-dominated, in descending order:

UAE_ArabianGulf 100 %, NorthSea_Dogger 100 %, Ireland_CelticSea 100 %, Scotland_Hebrides 97 %,
Baltic_Proper 97 %, Bering_Shelf 82 %, USA_GulfOfMaine 72 %, Norway_Lofoten 40 %,
GreatBarrierReef 36 %, Aqaba 35 %.

Note the interaction: **7 of the 10 shelf-dominated boxes fall in `supply_from_below`**, so the
open-ocean-only sensitivity will remove a large share of the negative class (16 → 9) while
leaving the positive class almost intact (5 → 5). Worth knowing before that run is
interpreted.

### On the Arabian Gulf — view requested

**It should not be in a test about supply from depth.** Mean depth **36.3 m**, maximum 175 m,
100 % shelf, and `no3_200m` is **NaN because the box never reaches 200 m**. There is no
sub-thermocline reservoir for winter mixing to tap; the water column is within the mixed layer
for much of the year, and its nutrient budget is dominated by tidal mixing, benthic
regeneration, evaporation and river/anthropogenic input. v2 assigns it `supply_from_below` on
`no3_min = 0.000`, which is arithmetically correct and mechanistically meaningless — the
nitrate is exhausted, but not because resupply from depth is the constraint.

The `open_ocean = false` flag already excludes it from the sensitivity run. My recommendation
is to go further and exclude it from the primary analysis as well, on the same grounds Aqaba
was excluded: the mechanism under test does not exist in that basin. Flagged rather than
actioned — that is a decision for the task owner.

## 8. Outstanding

**`mixing_gap` is not yet computed.** It requires an annual-mean nitrate *profile*, and the
NCEI OPeNDAP layer proved unreliable for multi-level requests — see §9. The download is in
progress by direct HTTP with resume. The class assignments above do **not** depend on it; it
only splits `supply_from_below` into strong/weak.

`dust_deposition_annual` remains empty pending GES DISC authorisation.

## 9. A data-integrity problem worth recording

While building the nitracline, the NCEI OPeNDAP endpoint was found to return **silently
corrupt arrays for multi-level depth requests**, non-deterministically:

* `woa23_all_n01_01.nc`, `depth=slice(0,300)` → 1,879,200 values, **all exactly 0.0, no land
  NaNs**.
* `woa23_all_n13_01.nc`, same request → correct (max 50.4) on one attempt, **all zeros** on a
  second attempt minutes later.
* `woa23_all_n14_01.nc` → maximum **3.4 × 10³⁸**, i.e. raw fill values returned unmasked.

Single-level requests were consistently correct. The corruption has no error and no missing
data — an all-zero field with no NaNs looks like a valid ocean, which is exactly the failure
mode that survives review.

**All 36 monthly nutrient files already used in v1 and v2 were therefore re-audited** against
maximum value, NaN fraction and range: **0 of 36 suspect.** Every nutrient number in both
tables is sound. The nitracline is being sourced by direct HTTP download instead of DAP, and
will be gated on the same checks before use.

---

## 10. Files

| File | Status |
|---|---|
| `reports/basin_covariates.csv` | v1, frozen |
| `reports/extraction_notes.md` | v1, frozen + one flagged wording correction (§5) |
| `reports/rule_amendment_v2_2026-08-05.md` | revision, written before the re-run |
| `reports/basin_covariates_v2.csv` | v2 output, 23 rows, 35 columns |
| `reports/rule_v1_v2_comparison.md` | this file |
| `aqaba_chl/basins/regimes_v1.py` | v1 rule, unchanged |
| `aqaba_chl/basins/regimes_v2.py` | v2 rule |

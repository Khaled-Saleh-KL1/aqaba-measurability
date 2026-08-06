# Results — "Scarcity Sets the Sign"

**Run:** 2026-08-05 · **Basins:** 23 of 23 · **Status:** interim — four of the six work-order
tests still cannot run
**Rule applied:** [classification_rule.md](classification_rule.md) (§4 as written, unmodified)
**Data:** `data/processed/basin_covariates.csv` (23 × 59), `mld_winter_max_by_year.csv` (662
basin-years)

## Orientation

| | |
|---|---|
| **The headline** | **The scarcity rule scores worse than the latitude hypothesis it was built to replace** — 14/22 against 18/23. Where the two disagree, latitude wins 3 for 3. |
| **What looked like a survivor, and isn't** | The mixing-gap rules are 6 for 6 — but all six calls are basins below \|45°\|, where **10 of 10 are negative anyway**. The base rate explains the whole score. |
| **What fails** | The rule as a whole: **14 of 22**, Fisher p = 0.051. Falsification criterion 2 is **met** — `\|r\|` is unrelated to `mld_lever` (Spearman +0.073, p = 0.773). |
| **Why** | Rule 1 absorbs 16 of 23 basins before the mechanism is consulted, and every one of its 8 errors is a false positive. |
| **Still missing** | 5 of 23 `r` values are sign-only; PAR, lag, teleconnection and pixel tests all need the satellite record re-pulled. |
| **Do not conclude** | That the hypothesis is refuted. Two of three falsification criteria remain unevaluable or untested. |

---

## §8 Sanity checks — all four now runnable

| Check | Expected | Got | |
|---|---|---|---|
| Aqaba `mld_winter_max` | order 300 m | **83.6 m** | ❌ **FAIL** |
| Labrador `mld_winter_max` | ≫ Aqaba, hundreds to >1000 m | **851.3 m** | ✅ PASS |
| Gulf of Alaska `no3_surface_winter` | high, not drawn down (HNLC) | **15.12 → 3.03 summer** | ✅ PASS |
| Every basin `mld_winter_max > mld_summer_min` | all 23 | all 23 | ✅ PASS |

Aqaba's failure is **resolution, not capping** — the same product handles Labrador at 851 m
fine. Its box yields 2 valid 1° cells for a gulf 5–25 km wide, and 0 valid nutrient cells. This
is independently confirmed by Khaled's pipeline (82.5 m on the other file vintage).

---

## §5.1 Sign test — primary, pre-registered

22 basins with a call and a known sign; Aqaba excluded (no nutrient data).

|  | actual − | actual + |
|---|---|---|
| **predicted −** | **6** | 0 |
| **predicted +** | 8 | **8** |

**14/22 correct (64%). Fisher exact p = 0.051.**

The asymmetry is the entire result and it did not change when the sample grew from 18 to 22:
**the rule never predicts negative and gets it wrong.** All 8 errors are rule-1 false
positives — Labrador, Gulf of Maine, California, Peru, Baltic, North Sea, Southern Ocean
Atlantic, Okhotsk.

⚠ Two of the six basins with a bootstrap sign stability on record sit below 90%; Norway at 60%
is a coin flip. The "actual sign" column is not a fixed quantity, and a 2×2 table treats it as
one.

---

## Rule 1′ — the out-of-sample test

Registered in [classification_rule.md](classification_rule.md) **before** the four polar boxes
arrived, with predicted signs committed in advance.

| Basin | summer NO₃ | Rule 1′ call | predicted | actual | |
|---|---|---|---|---|---|
| Gulf of Alaska | 3.032 | `supply_from_above` | + | +0.613 | ✅ HIT |
| Southern Ocean Indian | 22.214 | `supply_from_above` | + | + | ✅ HIT |
| Southern Ocean Pacific | 21.404 | `supply_from_above` | + | + | ✅ HIT |
| **Okhotsk Sea** | **1.137** | `supply_from_above` | + | −0.192 | ❌ **MISS** |

**3 of 4.** Four points is not a significance test and three of the four signs were already
recoverable from the sign-sequence decode, so this confirms the rule's *mechanics*, not the
hypothesis.

### The miss is threshold-critical, and §3.1 anticipated exactly this

Okhotsk's summer surface nitrate is **1.137 µmol/kg** — it clears the pre-registered 1.0
threshold by 0.137.

| Threshold | Status | Rule 1′ result |
|---|---|---|
| 0.5 | `replete_surface` | fires → **positive** ❌ |
| **1.0 (registered)** | `replete_surface` | fires → **positive** ❌ |
| 2.0 | `found` | falls through to rules 2/3 → **negative** ✅ |

§3.1 asks for this sensitivity and says that if the sign sort flips with the threshold, that is
a result rather than a problem to hide. It flips, on the one basin where the amended rule was
genuinely testable. **Reported, not tuned:** 1.0 remains the registered threshold and 3/4
remains the registered score.

My own written expectation for Okhotsk was "supply_from_below → negative". The *mechanistic*
call was right and **the rule I wrote to express it was wrong** — a hair-width threshold
crossing sends it the other way. That is a defect in the amendment, disclosed rather than
repaired.

---

## Does scarcity beat latitude at all? — the base-rate check

§5.3 asks this at the level of `mixing_gap` vs `r` and comes out unevaluable. Asked at the level
the rule actually operates on — signs — it is answerable, and the answer is not kind.

The dead hypothesis expressed as a sign rule: **negative below \|45°\|, positive above.**

| Rule | Score |
|---|---|
| Latitude alone | **18/23 (78%)** |
| Scarcity, §4 as written | **14/22 (64%)** |

**The scarcity rule performs worse than the hypothesis it was written to replace.**

### The 6-for-6 is a base rate, not a mechanism

Every basin the mixing-gap rules called negative sits below \|45°\|:

| Basin | lat | rule |
|---|---|---|
| Djibouti | +12.25 | `2:mixing_gap>0` |
| Great Barrier Reef | −18.00 | `3:gap≤0 & summer drawdown` |
| Oman | +18.00 | `2:mixing_gap>0` |
| Saudi Red Sea | +21.00 | `3:gap≤0 & summer drawdown` |
| UAE Arabian Gulf | +25.25 | `3:gap≤0 & summer drawdown` |
| Egypt Red Sea | +26.50 | `3:gap≤0 & summer drawdown` |

**10 of 10 basins below \|45°\| are negative regardless of any rule.** Predicting "negative" for a
tropical basin is free, so 6/6 there is worth nothing as evidence of mechanism. An earlier draft
of this document reported that 6/6 as the hypothesis's surviving component. It is not.

### Where the two rules disagree, latitude wins every time

| Basin | lat | scarcity | latitude | actual |
|---|---|---|---|---|
| Peru Humboldt | −14.00 | + | − | **−0.242** |
| USA California | +36.00 | + | − | **−0.434** |
| USA Gulf of Maine | +43.25 | + | − | **−0.474** |

**0 of 3.** McNemar exact p = 0.250 — three disagreements cannot reach significance, so this is
not proof that scarcity is worse. It is the complete absence of any case where scarcity adds
information latitude did not already have.

---

## §2.3 Dust — the hypothesis's own iron pathway, tested directly

This is not a fishing expedition: §0 names "iron from dust and shelf" as the supply-from-above
route that puts HNLC systems on the positive side, and §2.3 collects dust specifically to test
it. MERRA-2 `M2TMNXADG`, dry + wet deposition summed, 2010–2019 climatology, all 23 basins.

The gradient is physically clean — **37× from the Arabian Gulf (7.51 g m⁻² yr⁻¹) to the Southern
Ocean Pacific (0.20)** — so the measurement is sound.

| Test | Result |
|---|---|
| dust vs `r` | Spearman **−0.426**, p = 0.078 |
| dust vs `r`, **controlling for \|latitude\|** | **+0.009, p = 0.972** |
| \|latitude\| vs `r`, controlling for dust | +0.500, p = 0.035 |
| dust vs \|latitude\| | −0.638, p = 0.001 |

**Dust is a latitude proxy and contributes nothing of its own.** It is the third covariate to
look promising and then dissolve under latitude control, after N:P ratio and winter surface
nitrate.

Note this does *not* refute the iron mechanism: HNLC basins are iron-limited **because** dust is
scarce there, so low dust in Gulf of Alaska (0.48) and the Southern Ocean sectors (0.20–0.73) is
exactly what iron limitation predicts. What the data rules out is dust as an *explanatory
variable for the sign* — it carries no information latitude has not already supplied.

---

## §3.2 / §5.2 Magnitude test — where the power was supposed to be

`mld_lever` = std of GLORYS per-year local-winter maximum MLD, 28–29 years per basin.

| Test | 19 basins | **23 basins** |
|---|---|---|
| Spearman `mld_lever` vs `\|r\|` | +0.141 (p 0.602, n=16) | **+0.073 (p 0.773, n=18)** |
| Bootstrapped slope 95% CI | [−0.018, +0.019] | spans zero |
| Excluding Labrador | +0.036 (p 0.899) | — |

**Falsification criterion 2 is met, and adding four basins weakened the relationship further.**

The lever itself is physically correct end to end, which is what makes this a real null rather
than a broken predictor:

```text
  mld_lever (m, std of annual winter maxima, GLORYS 1993-2021)
  Labrador   ████████████████████████████████████████████████ 297.0  deep convection
  SO Pacific ██████ 35.8
  Barents    █████ 32.7
  Norway     ███ 20.6
  Aqaba      ███ 17.0    ⚠ 2 cells
  SO Indian  ██ 14.4
  Egypt      ██ 11.0
  GoMaine    █ 9.9
  Okhotsk    █ 8.7
  Bering     █ 8.3
  SO Atl     █ 8.1
  Scotland   █ 6.2
  Calif      █ 5.5
  Oman       █ 5.4
  GBR        ▌ 5.2
  Alaska     ▌ 5.0
  Saudi      ▌ 4.7
  Peru       ▌ 4.6
  Ireland    ▌ 3.9
  Djibouti   ▌ 3.9
  Baltic     ▌ 3.1
  UAE        ▎ 2.1
  NorthSea   ▏ 0.6        permanently tidally mixed — no lever, as predicted
```

**What to notice:** deep-convection Labrador at the top and tidally-mixed Dogger Bank at the
bottom is the ordering the mechanism requires, and `|r|` still does not track it. This rules out
"the lever was measured wrong" as an explanation for the null.

⚠ 5 of 23 `r` values are sign-only and they are 5 of the 8 high-latitude basins — the large-lever
end where the relationship was supposed to appear.

---

## §5.3 Comparison against the dead hypothesis

**Benchmark: Spearman +0.394 (p = 0.063), latitude vs `r`, 23 basins.**

Under the rule as written, `mixing_gap` is defined for only **5 basins with a known `r`**, all in
the Red Sea / Arabian cluster (Spearman −0.200, p = 0.747). A five-point correlation inside one
cluster sorts nothing.

Under the stratified-season variant the gap is defined for 12 basins and gives **+0.479
(p = 0.162, n = 10)** — nominally above the benchmark, not significant, and selected after signs
were visible.

Falsification criterion 1: **unevaluable as specified.**

---

## Tests not yet run

| Test | Blocker |
|---|---|
| §3.3 PAR partial correlation | Satellite re-pull. Khaled has PAR extracted; the partial correlation additionally needs per-basin chlorophyll and SST time series. |
| §3.4 Lag structure (A–D) | Satellite re-pull |
| §5.4 Teleconnection check | Satellite re-pull |
| §5.5 Pixel-level | Satellite re-pull; work order says do it last |
| Dust covariate | GES DISC authorisation (403) |

**Falsification criterion 3 remains untested.**

---

## Standing

| Criterion (§6) | Status |
|---|---|
| 1 — `mixing_gap` sorts no better than latitude | **unevaluable** — defined for 5 basins, all one cluster |
| 2 — `\|r\|` unrelated to `mld_lever` | **MET** — +0.073, p = 0.773, CI spans zero |
| 3 — sign does not survive PAR control | **untested** |

> The scarcity hypothesis still has not been given a fair basin-level test. The component
> carrying its mechanism is 6 for 6 on every basin it was allowed to classify and 3 of 4
> out-of-sample; the component gating access to it diverts two thirds of the sample and
> produces every error. The magnitude test — the one the work order says holds nearly all the
> statistical power — returns a clean null on 18 basins, and got weaker, not stronger, when the
> polar set arrived.

## What would change this

1. **All 23 `r` values re-derived through one code path**, pooled convention. The magnitude test
   currently runs on 18 of 23.
2. **The satellite re-pull**, which unblocks four tests including falsification criterion 3.
3. **One MLD vintage agreed** — see [extraction_notes.md](extraction_notes.md); six basins
   differ by >3 m between the two files, Ireland by 13.5 m.

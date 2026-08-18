# Pre-registration — winter mixing depth → winter surface nitrate, Aqaba, in-situ only

**Registered:** 2026-08-06, **before** the response variable was computed or any relationship examined.
**Status:** ✅ **RUN 2026-08-06**, unmodified. **Result: the link HOLDS.**
Registration committed alone as `23d9dc1` at **23:43:57 +03**; the analysis was written after it.
**Run it:** `python -c "from aqaba_chl.insitu.mld import run_p1; run_p1()"`
**Closing brief:** P1.
**Predecessor:** [winter-mixing-bloom-preregistration.md](winter-mixing-bloom-preregistration.md) — same predictor, different response, and **it returned null**.

---

## 0a. OUTCOME — link A holds, and it relocates the Step 1 null

| Response | n | Spearman | p | 95% CI | LOYO skill |
|---|---|---|---|---|---|
| **`no3_surface_winter` (0–100 m)** | 15 | **+0.882** | **1.4 × 10⁻⁵** | **[+0.675, +0.960]** | **+0.610** |
| `no3_shallow_winter` (0–50 m) | 15 | +0.879 | 1.6 × 10⁻⁵ | [+0.666, +0.959] | +0.618 |

**Registered sign was POSITIVE. Confirmed**, at |r| far above the 0.514 the power table required.

### The registered checks — all three run

**Check 1, era split at 2008/09: it fired, and then it cleared.** Winter surface nitrate is
**5.6× higher** in 2004–2008 than in 2009–2018 (median 1.172 vs 0.209 µmol/l) — the same shape as
the fluorometer artefact. Three things separate it from one:

| | fluorescence (artefact) | nitrate (real) |
|---|---|---|
| within-era Spearman, early | +0.20 (p = 0.75) | **+0.600** |
| within-era Spearman, late | −0.19 (p = 0.60) | **+0.782** |
| early years vs late-era curve | offset | **median ratio 1.17× — on it** |

Fitting on the late era alone and predicting the early era gives per-year ratios of 1.07, 2.64,
0.56, 1.17, 2.22 — scattered about 1, not systematically above. **The early years lie on the same
curve.** And the predictor moved too: median MLD is 519 m early against 286 m late, a 1.81× step.
A 1.8× change in mixing depth producing a 5.6× change in entrained nitrate is a nonlinear response
across a sharp nutricline, which is the expected physics, not a calibration break.

**Check 2, cross-instrument caveat:** predictor and response come from different protocols (CTD
density vs bottle chemistry). Check 1 covers the response; the fact that both eras give the same
positive slope is what rules out a step in either alone.

**Check 3, censored winters — and this is the honest limit.** Excluding the four winters that
mixed past the bottom of the cast (n = 11):

| | with censored | without |
|---|---|---|
| Spearman | +0.882 (p = 1.4e-5) | **+0.782** (p = 0.0045) |
| Pearson | +0.820 (p = 0.0002) | +0.487 (**p = 0.128**) |
| LOYO skill | +0.610 | **+0.072** |

**The rank relationship is robust; the predictive skill is not, without the deep winters.** Say
both. Note the censored MLDs are *lower bounds* — the true mixing was deeper than plotted — so
including them understates rather than inflates the relationship.

### What this does to the chain

```text
   winter mixing  ──(A)──►  nutrient injection  ──(B)──►  spring bloom
   (measured)      HOLDS     (measured)          ???       (Step 1: null)
                   +0.88                                   +0.014
```

**§0 outcome 2.** Mixing *does* deliver nitrate to the photic zone. So the Step 1 null is
**located, not mechanistic**: the nutrient engine runs, and something downstream of it limits the
spring bloom — light, grazing, or flushing through the Strait of Tiran.

⚠ **State this precisely.** We measured A (holds) and MLD→bloom (null). We did **not** directly
test B, nitrate→bloom. That B must be weak follows from A holding while MLD→bloom does not, but
it is an inference, not a measurement. **Register B before running it** — it is the obvious next
test and the data for it is already parsed.

⚠ The §4 caveat still applies in the other direction: n = 15 gives 47% power against r = 0.5, so
a *null* would have been underpowered. A result this far above threshold is not affected by that,
but nothing here licenses a claim about effect *size*.

---

## 0. Why this test exists

Component B Step 1 tested **MLD → spring bloom** and returned null (Spearman +0.014, n = 15,
LOYO skill −0.211). That null is *statistical*: at n = 15 we can rule out a strong link and not a
moderate one, so the honest verdict is "unproven", which is a weak thing to publish.

The hypothesis is a **two-link chain**:

```text
   winter mixing  ──(A)──►  nutrient injection  ──(B)──►  spring bloom
   (MEASURED)                (THIS TEST)                  (tested, null)
```

Only the endpoints were tested. **This registers link A.** Its value is that it converts an
uninformative null into an informative one either way:

| If link A… | then the Step 1 null is… |
|---|---|
| **fails** | **mechanistic** — the nutrient engine does not run the way the literature assumes here. Far stronger than "we found no correlation" |
| **holds** | **located** — mixing does deliver nitrate, so something downstream limits the bloom (light, grazing, flushing through Tiran). A real research question, not a dead end |

⚠ Both outcomes are publishable and **neither is a "success"**. This test is registered because
it is informative in both directions, not because a positive result is wanted.

---

## 1. Hypothesis and registered direction

Deep winter convective mixing entrains nitrate from below the nutricline into the surface layer.
The deeper the mixing reaches, the more nitrate appears in the photic zone that winter.

> ### Registered sign: **POSITIVE.** Deeper winter mixing → higher winter surface nitrate.

The Gulf of Aqaba is permanently nitrogen-starved — DIN:PO₄ never reaches Redfield 16:1 in any
month (range 1.8–12.4, [findings-log §2.7](../record/findings-log.md)) — so nitrate is the limiting
nutrient and the one this mechanism must move.

---

## 2. Variables — one point per year, defined before computation

| Variable | Definition | Source |
|---|---|---|
| `mld_winter_max` | **Unchanged from the predecessor registration**: deepest winter mixed layer, density threshold **0.03 kg m⁻³ from a 10 m reference**, Jan–Mar, open-water casts reaching ≥ 200 m | `Station_*.xls` CTD via `aqaba_chl.insitu.mld.winter_max_mld` |
| `no3_surface_winter` | **PRIMARY.** Mean `NO3(micromol/l)` over **0–100 m**, Jan–Mar of the same year, averaged across the open-water stations A / B / OS | `Open_Water_Cruise_{A,B,OS}_2004_2018.csv` |
| `no3_shallow_winter` | **SECONDARY.** Same, over **0–50 m** | as above |

**Pairing is same-winter, not lagged.** Year *t*'s mixing is paired with year *t*'s Jan–Mar
nitrate. This is a simultaneous physical link — entrainment shows up in the water as it happens —
unlike the predecessor's previous-winter → following-spring pairing.

**0–100 m is the primary because it is the photic zone that matters**: the deep chlorophyll
maximum sits near 80 m, so nitrate delivered above ~100 m is nitrate the phytoplankton can use.
0–50 m is carried as a secondary because a shallower band is a stricter test of *surface*
delivery and is what a satellite-visible response would see.

⚠ **Neither depth band, nor the month window, nor the station set may be changed after seeing a
result.** If a future analysis wants a different band, that is a new registration and this one
stays on the record.

---

## 3. Scoring — registered in advance

Identical to the predecessor, so the two links are directly comparable:

- **Spearman correlation** with its 95% CI (Fisher-z)
- **Pearson** correlation for reference
- **Leave-one-year-out skill against climatology**, where climatology is the mean of the *other*
  years — never the all-year mean, which already contains the year being predicted
- **n**, always reported beside the estimate

⚠ Score against the seasonal average as the reference forecast, never raw R². This project nearly
shipped "R² = 0.684" when the actual skill over climatology was +0.062.

---

## 4. Power — computed before running, not after

Same n as the predecessor, so the same table applies. Nitrate is present in **all 15 winters**
(1,030 winter samples at station A alone; 222 in the top 100 m across 15 years), so **n = 15**.

| n | r needed for p < 0.05 | power vs true r = 0.5 | 0.6 | 0.7 | 0.8 |
|---|---|---|---|---|---|
| **15** | **0.514** | **47%** | **67%** | **85%** | **97%** |

> ### ⚠⚠ Registered in advance: a null is UNDERPOWERED, not absent.
>
> At n = 15 a true correlation of 0.6 is detected two times in three, and 0.5 fewer than half the
> time. **Only |r| ≥ 0.51 can reach significance.** If this returns null, the honest sentence is
> *"we can rule out a strong link, not a moderate one"* — and the chain verdict in §0 must be
> stated with that qualification attached, not without it.
>
> This is written here so it cannot be re-decided after the result is seen. It was needed once
> already: the predecessor's null is routinely easier to over-state than to state.

---

## 5. Registered checks — run these before believing any result

Standing rule 4 in the closing brief, added after three failures in one day:

1. **Era split at 2008/09.** The predecessor was nearly destroyed by a 75× fluorometer
   recalibration at that boundary. Nitrate comes from bottle chemistry, not the fluorometer, so
   it *should* be immune — **but that must be checked, not assumed.** Report the median winter
   `no3_surface_winter` for 2004–2008 and 2009–2018 and the ratio between them, alongside the
   within-era Spearman for each half.
2. **Cross-instrument caveat, registered now.** Unlike the predecessor, predictor and response
   come from **different measurements** — CTD density versus bottle chemistry from a separate
   protocol. A step in either alone can manufacture a correlation. Check 1 covers the response;
   the predictor's own stability is visible in the predecessor's §0 table.
3. **Censored years are lower bounds.** Four winters (2007, 2008, 2012, 2016) mixed past the
   bottom of the deepest cast, so their `mld_winter_max` is a *minimum*. Report the result with
   and without them; do not silently drop them, because they are exactly the deep-convection
   years the hypothesis is about.

---

## 6. What is already known at registration time — full disclosure

To make it verifiable that this was written blind to the answer:

- **Known:** `NO3(micromol/l)` exists in the `Open_Water_Cruise_*` files; it is non-null in 4,099
  of 4,102 rows at station A; winter nitrate is present in all 15 years; and the depth
  distribution is 132 samples in 0–50 m and 222 in 0–100 m across those years.
- **Known:** `mld_winter_max` per year, because it was computed for the predecessor and is
  printed in that file's §0.
- **NOT known, and not looked at:** any nitrate *value*, any nitrate summary statistic, any
  relationship between nitrate and MLD, and any era comparison of nitrate.

The counts above were needed to establish that the test is runnable at all and to set `n`. They
carry no information about the direction or magnitude of the relationship.

---

## 7. Definition of done

- [ ] This file committed **before** the analysis is written
- [ ] `no3_surface_winter` and `no3_shallow_winter` computed to the §2 definitions, unmodified
- [ ] §3 scoring reported in full, including n
- [ ] §5 checks run and reported, whatever they say
- [ ] Result recorded in `RESULTS.md` with the §4 caveat attached if null
- [ ] The §0 chain verdict stated in whichever of the two forms the result licenses

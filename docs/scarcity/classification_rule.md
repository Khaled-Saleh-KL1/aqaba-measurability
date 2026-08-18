# Classification Rule — as applied

**Applied:** 2026-08-05T19:35:05Z · **Code:** [classify.py](../../aqaba_chl/scarcity/classify.py) ·
**Output:** `data/processed/basin_covariates.csv`, columns `regime_call` / `rule_triggered`
**Primary rule:** §4 of [the work order](../briefs/scarcity-hypothesis-workorder.md), **unmodified**
**Applies to:** 19 of 23 basins. Four have no bounding box in this repository — see
[basins.py::PENDING](../../aqaba_chl/scarcity/basins.py).

This file is deliverable 3. It records what rule was applied, to what, when, and what was found
to be wrong with it afterwards. It is append-only in spirit: the rule below is not edited to
match later results.

> **Blindness disclosure, up front.** §4 asks that the rule be applied without seeing the
> correlation signs. That was **not fully achievable** — the work order itself publishes 18 of
> the 23 `r` values in §1 and names both anchors in §0, so the signs were visible before any
> code ran. What was preserved instead: the rule is used **exactly as the work order specifies
> it**, no threshold was tuned, the correlations live in a module the classifier cannot import
> ([correlations.py](../../aqaba_chl/scarcity/correlations.py)), and every variant tried is
> disclosed in [results.md](results.md) rather than only the best one.

---

## The rule, verbatim

First match wins.

| # | Condition | Regime | Predicted sign |
|---|---|---|---|
| 1 | `nutricline_undefined` **OR** `no3_surface_winter ≥ 5 µmol/kg` | `supply_from_above` | **positive** |
| 2 | `mixing_gap > 0` | `supply_from_below` | **negative** |
| 3 | `mixing_gap ≤ 0` **AND** `no3_surface_summer < 1 µmol/kg` | `supply_from_below_weak` | **negative, small \|r\|** |
| 4 | otherwise | `ambiguous` | none |

Thresholds `5 µmol/kg` and `1 µmol/kg` are the work order's, **unchanged**. No threshold was
altered at any point.

```text
              ┌─────────────────────────────┐
  per basin → │ nutricline_undefined?        │──yes──┐
              │  OR no3_surface_winter ≥ 5   │       │
              └──────────────┬──────────────┘       ▼
                             no            supply_from_above  (+)
                             │                 12 of 19 basins
                             ▼
              ┌─────────────────────────────┐
              │ mixing_gap > 0 ?             │──yes──▶ supply_from_below  (−)   2 basins
              └──────────────┬──────────────┘
                             no
                             ▼
              ┌─────────────────────────────┐
              │ no3_surface_summer < 1 ?     │──yes──▶ supply_from_below_weak (−) 4 basins
              └──────────────┬──────────────┘
                             no
                             ▼
                         ambiguous  (no call)          1 basin (Aqaba, no data)
```

```mermaid
flowchart TD
    A[basin covariates] --> R1{"nutricline_undefined<br/>OR no3_surface_winter ≥ 5"}
    R1 -->|yes| SA["supply_from_above (+)<br/><b>12 basins</b>"]
    R1 -->|no| R2{"mixing_gap > 0"}
    R2 -->|yes| SB["supply_from_below (−)<br/><b>2 basins</b>"]
    R2 -->|no| R3{"no3_surface_summer < 1"}
    R3 -->|yes| SBW["supply_from_below_weak (−)<br/><b>4 basins</b>"]
    R3 -->|no| AMB["ambiguous<br/><b>1 basin</b>"]
    style SA fill:#c94,stroke:#333
    style SB fill:#69c,stroke:#333
    style SBW fill:#9bd,stroke:#333
```

**What to notice:** rule 1 absorbs 12 of 19 basins before either mixing-gap test is ever
reached. That is the whole story of this rule's behaviour, and it rules out the possibility
that the mixing-gap mechanism was given a fair test at basin level.

---

## Inputs the rule was fed

| Field | Source | Season | Notes |
|---|---|---|---|
| `nutricline_undefined` | WOA23 `n_an`, 1°, `all` decade | **local winter** | true when surface nitrate ≥ 1.0 µmol/kg, per §3.1 |
| `no3_surface_winter` | WOA23 `n_an` | local winter | period 13 (N) / 15 (S) |
| `no3_surface_summer` | WOA23 `n_an` | local summer | period 15 (N) / 13 (S) |
| `mixing_gap` | `mld_winter_max_clim − nutricline_depth` | — | MLD from de Boyer Montégut `mld_dr003_ref10m_v2023` |

Hemisphere mapping is a tested function, not a comment —
[basins.py::local_winter_period](../../aqaba_chl/scarcity/basins.py). This project has been bitten
twice by the Peru northern-months bug; §8's fourth sanity check passes for all 19 basins.

---

## ⚠ Defect found after application — rule 1 is structurally mis-specified

**This was found by inspecting the rule's own behaviour, not by fitting to signs.** It is
recorded here because §9 requires deviations and reasoning to be logged, and because the
finding is more interesting than the test it breaks.

Rule 1 treats "surface nitrate is high in winter" as evidence that nutrients arrive **from
above**. It is usually evidence of the opposite. Winter surface nitrate is high precisely in
basins where winter mixing lifts nutrients to the surface — that is the definition of supply
from below. The rule cannot distinguish:

- nitrate at the surface **because mixing put it there** → supply from below → negative `r`
- nitrate at the surface **because nothing ever draws it down** (HNLC) → positive `r`

Both produce `nutricline_undefined` in the local winter field, and rule 1 sends both to
`supply_from_above`. §3.1's own wording says "**permanently** nutrient-replete", and a basin
replete in winter alone is not permanently replete.

Consequence, from [results.md](results.md): the rule predicts positive for **Labrador
(r = −0.618)**, the work order's canonical negative anchor in §0, along with Gulf of Maine,
North Sea, Baltic, California and Peru. Rules 2 and 3 score 6/6; rule 1 scores 5/12.

**Decision (2026-08-05):** the rule stays as written and its result stands as the primary,
pre-registered outcome. It is not amended after the fact. Reason: this project already lost a
headline to post-hoc tuning, and a rule amended once signs are visible cannot be tested on the
same basins that motivated the amendment.

---

## [spec] Amended rule — pre-registered for the four out-of-sample basins

The four basins in [basins.py::PENDING](../../aqaba_chl/scarcity/basins.py) — Gulf of Alaska,
Okhotsk, Southern Ocean Indian, Southern Ocean Pacific — have **never been run through any
version of this rule**, because they have no bounding box here. They are genuinely unseen data,
and one of them (Gulf of Alaska, r = +0.613) is the hypothesis's strongest positive anchor.

This amendment is registered **now, before their boxes arrive**, so that applying it to them is
a real out-of-sample test rather than a second look:

> **Rule 1′.** `supply_from_above` requires repleteness in the **local summer** (stratified
> season) field: `nutricline_undefined_summer` OR `no3_surface_summer ≥ 5 µmol/kg`.
> Rules 2, 3 and 4 are unchanged. All thresholds unchanged.

Predictions committed in advance, from the mechanism rather than from the data:

| Basin | Expected regime under 1′ | Predicted sign |
|---|---|---|
| Gulf of Alaska | `supply_from_above` — classic HNLC, summer nitrate stays high | **positive** |
| Okhotsk | `supply_from_below` — strong seasonal drawdown, deep winter mixing | **negative** |
| Southern Ocean Indian | `supply_from_above` — HNLC | **positive** |
| Southern Ocean Pacific | `supply_from_above` — HNLC | **positive** |

Scoring on 4 basins is weak on its own. It is reported as a four-point out-of-sample check, not
as a significance test, and 3 of the 4 predicted signs are already known from the sign-sequence
decode — so this is **confirmatory of the rule's mechanics, not of the hypothesis**. The only
one that is genuinely informative is Okhotsk, where 1′ and the as-written rule disagree.

### Outcome — boxes arrived 2026-08-05, rule applied unchanged

**3 of 4.** Gulf of Alaska, Southern Ocean Indian and Southern Ocean Pacific all hit.
**Okhotsk missed**, and it was the one flagged above as the only informative case.

Okhotsk's local-summer surface nitrate is **1.137 µmol/kg** — it clears the registered 1.0
threshold by 0.137, so rule 1′ fires and calls it positive. The actual sign is negative. At the
2.0 threshold §3.1 also asks for, the same basin falls through to rules 2/3 and comes out
**negative, i.e. correct**.

My written expectation for Okhotsk was `supply_from_below → negative`. The mechanistic
reasoning was right; **the rule written to express it was wrong**, and a hair-width threshold
crossing is all it took. The registered threshold stays at 1.0 and the registered score stays
3/4. The sensitivity is reported in [results.md](results.md), not used to relabel the outcome.

---

## Change log

| Date | Change | Reason |
|---|---|---|
| 2026-08-05 | Rule applied as written to 19 basins | initial run |
| 2026-08-05 | No thresholds changed | — |
| 2026-08-05 | Rule 1′ registered for the 4 pending basins only | defect above; keeps the amendment testable |
| 2026-08-05 | 4 boxes received from Khaled's registry; rule applied to all 23 unchanged | boxes were data, not a rule change |
| 2026-08-05 | Rule 1′ scored 3/4 out-of-sample; **not** amended after the Okhotsk miss | amending on the basin that motivated it is the mistake this whole structure exists to prevent |

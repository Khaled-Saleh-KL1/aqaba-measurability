# An undisclosed fluorometer discontinuity in the Israel NMP Gulf of Eilat record, 2008–2012

> **Status:** measured 2026-08-06 · **Record examined:** 509 CTD casts, 4 stations, 2004–2018
> **Reproduce:** `python -c "from aqaba_chl.insitu.nmp import load_ctd_casts; ..."` — §7
> **Owns:** the quantified description of the break and what it does and does not invalidate.
> **Does not own:** the NMP record itself. We are a downstream user reporting an observation.

**In one sentence:** the Seapoint fluorescence channel in the downloadable `Station_*.xls` casts
contains **at least two undisclosed discontinuities** — a ~77× level change rolled out
station-by-station across **eleven months of 2008–09**, and a further drift-then-step through late
2011 into 2012 — with **no corresponding change in the bottle chlorophyll measured on the same
casts**. Any interannual statistic computed from raw fluorescence across these boundaries is
measuring the instrument.

⚠ **This nearly produced a false positive in our own work at p = 0.0026**, in the registered
direction of a pre-registered hypothesis. It is easy to miss, and pre-registration does not
protect against it.

---

## 1. The evidence in one table

Median fluorescence and median bottle chlorophyll, same casts, same water, same stations.

| Span | Fluorescence (raw units) | Bottle Chl_a (µg/L, 0–150 m) |
|---|---|---|
| 2004–2007 | **5.925** | 0.219 |
| 2009–2011 | **0.238** | 0.252 |
| 2012–2018 | **0.077** | 0.294 |
| **ratio, early ÷ late** | **76.9× decrease** | **0.75× — a slight *increase*** |

**The two series move in opposite directions.** Chlorophyll in this basin did not fall 77-fold
between 2007 and 2012; it rose slightly. The fluorescence change is instrumental.

---

## 2. Break 1 — a staggered rollout, not a clean cutover

This is the part that matters operationally, and the reason a date-based correction fails.
Per-station median fluorescence by month:

```text
  station     last HIGH cast        first LOW cast       switched
  ----------------------------------------------------------------------
  A           2008 Mar   11.14      2008 Jul   0.23      Apr–Jun 2008
  B           2008 Mar    9.22      2008 Aug   0.22      Apr–Jul 2008
  FF          2008 Apr   41.92      2008 Jul   0.44      May–Jun 2008
  OS          2009 Feb    8.67      2009 Mar   0.24      Feb–Mar 2009   ← 11 months later

  ⚠ STRAY OLD-SCALE CASTS AFTER THE SWITCH
     FF  2009 Feb  12.86   (neighbours: Jan 0.57, Mar 0.48)
     OS  2009 Feb   8.67   (neighbour:  Mar 0.24)
```

```mermaid
timeline
    title Fluorescence scale by station — break 1
    2008 Q1 : A high (11.1) : B high (9.2) : FF high (18.9) : OS high (14.2)
    2008 Q2 : FF high (41.9) : A switching : B switching
    2008 Q3 : A LOW (0.23) : B LOW (0.22) : FF LOW (0.44) : OS still high
    2009 Q1 : FF stray HIGH cast (12.9) : OS still high (8.7)
    2009 Q2 : OS LOW (0.24) — all four stations now on the new scale
```

**What to notice:** there is no single date at which the record changes scale. Station OS runs on
the old scale for eleven months after station A has switched, and isolated casts on the old scale
appear at two stations in February 2009. **A pooled multi-station series therefore shows a smeared
transition rather than a step**, which is far harder to spot than a clean break — and any
correction applied by date will misclassify casts.

## 3. Break 2 — a drift, then a floor, through late 2011 into 2012

Station A median fluorescence: `0.23` (Jan–Jul 2011) → `0.108` (Aug) → `0.120` (Sep) → `0.121`
(Oct) → **`0.000`** (Nov) → `0.074` (Dec 2011), settling at `0.073` from April 2012 onward.

Three separate problems in that sequence:

1. A **~3× level change** between 2011 and 2012 on top of break 1.
2. **Exact zeros** in November 2011 at stations A and OS — a failed channel recorded as a
   measurement, not as missing.
3. Further **stray high casts**: FF and OS both read ~2.73 in September 2012 against a
   neighbourhood of ~0.075, a 36× excursion.

⚠ Unlike break 1, this one is **gradual**, so it will not be caught by a change-point test tuned
for steps.

---

## 4. What this does and does not invalidate

We audited every use of NMP fluorescence in our own codebase. The result is a useful general
guide, because the split is not arbitrary — it follows from what a multiplicative gain change can
and cannot survive.

| Quantity | 2004–07 | 2012–18 | ratio | verdict |
|---|---|---|---|---|
| **raw fluorescence** | 5.925 | 0.077 | **76.9×** | ⚠ **unusable across the breaks** |
| DCM **depth** (`argmax`) | 84.0 m | 81.0 m | 1.04× | ✅ invariant |
| DCM **prominence** (peak ÷ surface) | 1.619 | 1.387 | 1.17× | ✅ invariant |

**The rule:** anything that is a **ratio within a single cast**, or the **position** of a feature,
survives a gain change. Anything that is a **level**, or compares levels **between** casts on
opposite sides of a break, does not.

⚠ Two quantities in our derived table shift across the same boundary but are **not** fluorescence
artefacts — mixed-layer depth (1.51×) and stratification (0.62×) are computed from **temperature**
and reflect a genuine difference: the 2004–2008 winters mixed materially deeper (median 519 m vs
286 m). That is independently corroborated by winter nitrate, which is bottle chemistry and tracks
the mixing depth at Spearman +0.88. **Do not "correct" a real signal because it sits near a known
instrument break.**

---

## 5. How it nearly cost us a result

Testing a pre-registered hypothesis — *deeper winter mixing → larger spring bloom, registered sign
positive* — against **spring fluorescence** gives:

```text
Spearman +0.718,  p = 0.0026,  n = 15,  CI [+0.33, +0.90]
```

A clean confirmation, in the registered direction, at p < 0.01. It is entirely the break. Winter
mixing was also deeper in 2004–2008, so two unrelated step changes aligned. Against **bottle
chlorophyll** over the identical years the same test gives **Spearman +0.014, p = 0.96**.

Three tells, any one sufficient:

1. The five largest "blooms" in the record are **exactly the five pre-break years**.
2. **No correlation survives within either era** (+0.20 and −0.19).
3. The bottle control shows **no step at all**.

> **Pre-registration fixes *what* you will test. It cannot notice that your instrument changed.**

---

## 6. What a user of this record should do

1. **Never use raw fluorescence for anything interannual** spanning 2008–2012 without correction.
2. **Do not correct by date.** The rollout is staggered across stations by up to eleven months and
   there are stray old-scale casts after the switch. Detect the scale **per cast** — the
   populations are separated by more than an order of magnitude, so a simple threshold on each
   cast's median works.
3. **Prefer the bottle `Chl_a`** in `Open_Water_Cruise_*.csv` for any magnitude question. It is
   calibrated against a standard, present in all 15 years, and shows no break.
4. **Treat exact zeros as missing**, not as measurements — November 2011 at A and OS.
5. If you need fluorescence specifically, use **within-cast ratios or feature positions**, which
   are invariant (§4).

---

## 7. Reproduction

```python
from aqaba_chl.insitu.nmp import load_ctd_casts

df = load_ctd_casts("data/raw/Aqaba/nmp")      # 509 casts, 2004-2018
df.attrs = {}
print(df.pivot_table(index="year", columns="station",
                     values="fluorescence", aggfunc="median"))
```

Guards: `tests/test_mld.py::test_an_instrument_step_change_is_detectable_by_era_split` and
`::test_a_real_step_is_distinguished_from_an_artefact_by_the_within_era_slope`.
Full context: [RESULTS.md §2.6](../../RESULTS.md), [decisions.md](../record/decisions.md).

---

## 8. Limits of this report — read before citing it

- We are **downstream users of a public download**, not the instrument operators. We observe a
  discontinuity in the distributed files; we do **not** know its cause. A recalibration, a sensor
  replacement, a change in the processing chain, or a units change would all look like this.
- We have **not** seen NMP calibration logs or metadata beyond the distributed spreadsheets. If a
  correction factor is documented somewhere we did not find, this report is a description of the
  uncorrected files, not a criticism of the programme.
- The station coverage is uneven — station B has 23 casts against station A's 178 — so per-station
  switch dates for B are bracketed more loosely than for A.
- **The underlying record is valuable and unusual**: monthly CTD profiles to >700 m over 15 years,
  with density and fluorescence on the same cast. Nothing here argues against using it. It argues
  for using it with the break known.

---

## 9. ⚠ DRAFT NOTIFICATION — NOT SENT

**Status: unsent. Sending is the project owner's decision, not an automated one.** Contacting the
data provider is an outward-facing act on behalf of the project and needs a human to approve the
wording and the sender.

> **Subject:** Possible undocumented discontinuity in NMP Gulf of Eilat CTD fluorescence, 2008–2012
>
> Dear NMP / IUI colleagues,
>
> We have been using the publicly downloadable Gulf of Eilat National Monitoring Program CTD casts
> (`Station_*.xls`, 2004–2018) and believe we have found a discontinuity in the fluorescence
> channel that may not be documented in the distributed files.
>
> Median fluorescence falls by roughly 77× between 2004–2007 and 2012–2018, while bottle
> chlorophyll measured on the same casts rises slightly over the same period (0.219 → 0.294 µg/L).
> The change appears to arrive station by station between March 2008 and March 2009 — station OS
> about eleven months after station A — with a small number of casts on the earlier scale
> appearing after the transition at FF and OS in February 2009. A second, more gradual change
> follows through late 2011 into 2012, including exact zero values in November 2011 at two
> stations.
>
> We would be grateful to know whether a calibration history or correction factor exists that we
> have missed, and whether the staggered timing matches a known instrument replacement schedule.
> If it would be useful we are happy to share the per-station, per-month tables we computed.
>
> We raise it because the discontinuity is easy to mistake for an ecological signal: in our own
> work it produced a spurious correlation at p = 0.003, in the direction of a pre-registered
> hypothesis, before the bottle chlorophyll showed it was instrumental.
>
> With thanks for making the record publicly available,

# Pre-registration — winter mixing depth → spring bloom, Aqaba, in-situ only

**Registered:** 2026-08-06, **before** any predictor or response was computed.
**Status:** ✅ **RUN 2026-08-06**, unmodified, on the full 509-cast record. **Result: NULL.**
**Run it:** `python -m aqaba_chl.insitu.mld` · code `aqaba_chl/insitu/mld.py` · guards `tests/test_mld.py`

---

## 0. OUTCOME — read before the registration below

The record arrived the same day this was written (a teammate's working copy carried
`data/raw/Aqaba/nmp`, 58 `Station_*.xls`, 509 usable casts, 2004–2018 — matching this document's
own inventory station for station). The test ran **exactly as registered**: same threshold, same
reference depth, same windows, same pairing, same sign.

### The registered result, on calibrated bottle chlorophyll

| Response | n | Spearman | p | 95% CI | LOYO skill vs climatology |
|---|---|---|---|---|---|
| integrated Chl_a, 0–150 m | 15 | **+0.014** | 0.96 | [−0.50, +0.52] | **−0.211** |
| peak Chl_a | 15 | +0.179 | 0.52 | [−0.37, +0.63] | −0.083 |

**Sign is as registered (positive) but the magnitude is indistinguishable from zero, and the
leave-one-year-out skill is NEGATIVE** — an MLD-based seasonal forecast would be worse than
quoting the seasonal average.

> ⚠ **The §4 caveat applies and was registered in advance, so it is not a retrofit.** At n = 15
> only |r| ≥ ~0.52 reaches p < 0.05. **We can rule out a strong link. We cannot rule out a
> moderate one.** The honest sentence is *"underpowered"*, not *"winter mixing does not drive the
> spring bloom"*.

### ⚠⚠ The finding that matters more: a false confirmation, caught

Run against **fluorescence** — this document's own primary response in §2 — the same test gives:

    Spearman +0.718, p = 0.0026, CI [+0.33, +0.90]

That is a textbook confirmation of the registered hypothesis, in the registered direction, at
p < 0.01. **It is entirely an instrument artefact.** The Seapoint fluorometer was recalibrated
between 2008 and 2009:

| | 2004–2008 | 2009–2018 | ratio |
|---|---|---|---|
| median integrated spring fluorescence | 1,753 | 23 | **75×** |

Three things give it away, and any one of them is sufficient:

1. The **five largest "blooms" in the record are exactly the five pre-2009 years.**
2. **No correlation survives within either era** — +0.20 (p = 0.75) and −0.19 (p = 0.60) for
   integrated; +0.60 (p = 0.29) and +0.47 (p = 0.17) for peak.
3. Bottle Chl_a over the identical years has **no step at all** (annual medians 0.12–0.24 µg/L),
   because each bottle is measured against a standard rather than against the instrument's history.

Winter mixing also ran deeper in those early years, so two unrelated step changes aligned and
manufactured a significant result in the direction we had registered. **A pre-registered sign
does not protect against a confounded response variable** — that is the lesson, and it is now a
test (`tests/test_mld.py::test_an_instrument_step_change_is_detectable_by_era_split`).

### Predictor sanity — checked before the null was accepted

Per-year deepest winter MLD, median **396 m** across 15 winters (documented typical winter value
is 280–320 m; a maximum over ~6 casts should sit above a typical value, so this is consistent).
Four years are **censored** — the column never crossed the threshold within the cast, so their
MLD is a lower bound (2007: ≥861 m, 2012: ≥860 m, 2008: ≥725 m, 2016: ≥406 m).

2010's shallow 88 m was checked specifically and is **real, not a parsing failure**: three winter
casts that reached 721–726 m all show 24–88 m, and both deep stations agree. 2010 was a genuinely
weak-mixing winter.

### What this means for Component B

Brief §12: *"Component B dies if winter MLD → spring bloom shows no skill over climatology in the
510-cast record."* **That criterion is met.** Ship Component A and say why.

⚠ But say it precisely: **the link is unproven at n = 15, not disproven.** And note the physics
chain has a second half never tested here — MLD → *nutrient injection* → bloom. Nitrate is in the
same bottle files (`NO3(micromol/l)`, present alongside Chl_a) and would test whether the mixing
even delivers the nutrients the hypothesis assumes. If that link is also absent, the null is
mechanistic rather than statistical, and *that* would be worth knowing. Not run; not registered.
**Why in-situ only:** the global products cannot resolve this gulf. WOA23 returns **0 valid
nutrient cells** in the Aqaba box and the MLD climatology returns **83.6 m from 2 grid cells**
against a measured ~328 m. A gridded answer here would be fiction.

## 1. Hypothesis and registered direction

Deep winter convective mixing injects nutrients into the photic zone; the following spring
bloom scales with how deep that mixing reached.

> **Registered sign: POSITIVE.** Deeper winter mixing → larger spring bloom.

## 2. Variables, one point per year

| Variable | Definition | Source |
|---|---|---|
| `mld_winter_max` | deepest mixed layer of the winter, density threshold **0.03 kg m⁻³ from a 10 m reference**, identical every year | `Station_*.xls` CTD, Sea-Bird SBE 19plus |
| `spring_bloom_magnitude` | integrated chlorophyll over the spring window (primary), peak chlorophyll (secondary) | same casts (Seapoint fluorescence) + `Open_Water_Cruise_*.csv` bottle Chl_a |
| `bloom_onset_date` | first date chlorophyll exceeds the record's 70th percentile | as above |

Pairing is **previous winter → following spring**, so year *t*'s mixing predicts year *t*'s
spring. The threshold is fixed in advance and must not be tuned after seeing results.

## 3. Scoring — registered in advance

⚠ **Score against the seasonal average as the reference forecast, not raw R².** The nowcast
result nearly shipped at "R² = 0.684" when its actual skill over climatology was **+0.062**.

Report all of: **skill score vs climatology**, **n**, **leave-one-year-out estimate**,
and the Spearman correlation with its CI.

## 4. Power — computed before running, not after

From the inventory: 510 CTD casts 2004–2018, 123 past 200 m. Assume **one usable winter
maximum per year → n ≈ 14**.

| n | r needed for p < 0.05 | power vs true r = 0.5 | 0.6 | 0.7 | 0.8 |
|---|---|---|---|---|---|
| 12 | 0.576 | 37% | 54% | 74% | 91% |
| **14** | **0.532** | **44%** | **63%** | **82%** | **95%** |
| 15 | 0.514 | 47% | 67% | 85% | 97% |

> **Registered in advance: a null result is NOT evidence of absence.** At n = 14 a true
> correlation of 0.6 is detected barely half the time. Only r ≥ 0.53 can reach significance.
> If the result is null, the honest statement is "underpowered", not "no relationship".

## 5. ⚠ Why this has not run

`data/raw/nmp/` **does not exist on this machine.** The 322 MB of CTD casts described in
[c1_data_inventory.md](../../reports/c1_data_inventory.md) are not present.

What *is* present are test fixtures — 3-depth bottle samples capped at **53 m** (station FF).
A ~300 m mixed layer cannot be measured with casts that stop at 53 m, so `mld_winter_max` is
not computable from them at any quality.

The record itself is well suited, which is why this is worth restoring:

| Station | Casts | Median depth | Deepest |
|---|---|---|---|
| A | 178 | 713 db | 762 db |
| B | 23 | 851 db | 860 db |
| OS | 152 | 403 db | 461 db |

The SBE 19plus carries **density and fluorescence on the same cast**, so predictor and response
come from one instrument with no cross-product calibration step. That is a better experimental
design than anything satellite-based in this project.

⚠ **Acquisition is manual.** Per [c1_nmp_access.md](../../reports/c1_nmp_access.md) the portal
returns 403 to every scripted client (curl, custom user-agents, headless Chromium) and the
download fires through a pop-up with no stable URL. A human with a normal browser must fetch it.

## 6. What was checked tonight, and one artifact caught

`bloom_onset_date` was computed from the bottle chlorophyll that *is* on disk (station FF
surface, 2004–2010, 5 usable years). It produced an apparently tight peak timing —
**sd = 11 days** — which is **an artifact of the cruise calendar, not a bloom signal**:

```
Feb-Apr cast dates, by year
  2004  02-22  03-21  04-18
  2005  02-14  03-20  04-17
  2006  02-20  03-04  03-21
  2007         03-09
  2008         03-18  04-14
  2009  02-23  03-16  04-20
  2010  02-15  03-24  04-27
```

One cast per month, near-fixed mid-month schedule, median sampling interval **28 days**. A
timing spread of 11 days is *shorter than the sampling interval* — the "peak" lands on whatever
day the March cruise sailed. **Bloom onset and peak timing are not measurable from the bottle
record.** ~~They may be measurable from the 510 CTD casts; that is untested.~~

> ⚠ **TESTED 2026-08-06 — they are not.** The CTD record carries the same monthly cruise
> calendar: station A's sampling interval is **median 29 days** (mean 30.9), only **2 of 176**
> intervals fall under 14 days, and there are **2–3 casts in the entire Feb–Apr window** in every
> year of the record. An onset date from this can take one of three values per spring and its
> spread would measure the ship's schedule. The escape hatch this sentence left open is closed by
> measurement, not by preference. See [RESULTS.md §2.9](../../RESULTS.md).

Separately: the pier record on disk is **2004 only** (245 of 247 usable values), not 2004–2018
as its filename suggests. Near-daily for that one year, which makes it useful for
characterising within-year structure and useless for anything interannual.

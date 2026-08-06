# Pre-registration — winter mixing depth → spring bloom, Aqaba, in-situ only

**Registered:** 2026-08-06, **before** any predictor or response was computed.
**Status:** NOT RUN — required data absent from this machine, see §5.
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
record.** They may be measurable from the 510 CTD casts; that is untested.

Separately: the pier record on disk is **2004 only** (245 of 247 usable values), not 2004–2018
as its filename suggests. Near-daily for that one year, which makes it useful for
characterising within-year structure and useless for anything interannual.

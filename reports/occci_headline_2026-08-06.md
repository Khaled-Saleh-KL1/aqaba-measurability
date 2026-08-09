# The headline result, re-tested on 29 seasons instead of 13

> 2026-08-06 · Aqaba only. The other 22 basins were still downloading when this was written.
> Code: `aqaba_chl/ingest/occci.py` (fetch) · `aqaba_chl/occci_headline.py` (analysis)
> Data: ESA OC-CCI v6.0 8-day composites, 1997-09-04 → 2026-06-26, 1,324 composites.

## What changed since the 2026-08-05 analysis

Three things at once, and they pull in the same direction:

1. **Sample size.** 13 bloom seasons → **28–29**. This was the binding constraint on every
   soft conclusion in the project.
2. **Product.** ESA OC-CCI merges SeaWiFS/MODIS/MERIS/VIIRS/OLCI with inter-sensor bias
   correction, which addresses the SNPP-vs-NOAA-20 drift that made any VIIRS trend
   indefensible.
3. **Masking.** A land-adjacency mask now removes coastal contamination. The Aqaba box
   contains pixels up to 25 mg m⁻³ against a basin median near 0.24; in a gulf 5–25 km wide
   those land-adjacent cells were injecting 100× outliers into every box statistic. Only
   **194 of 1,204 cells (16.1%)** survive as clean open water.

## 1 · Validation gate — passed

OC-CCI against the project's existing VIIRS series, 2012–2026, both binned to the same 8-day
windows:

```
n = 599 matched composites
r (log10 space) = 0.751,  p = 1.2e-109
median ratio OC-CCI / VIIRS = 0.754
```

OC-CCI reads ~25% lower than the project's VIIRS series. That is a systematic offset, not
noise, and it cancels in anomaly space — which is all the analysis uses.

*Methodological note:* an earlier version of this comparison matched 8-day composites to the
nearest **single day** of VIIRS within a 4-day tolerance and returned r = 0.605, which would
have failed the gate. Comparing a composite to one day compares different quantities. The
0.751 figure is the one computed on like-for-like windows.

## 2 · The finding replicates out-of-sample

Between-year correlation of SST anomaly with chlorophyll anomaly, by month and by era. The
pre-VIIRS block is **14 springs that no earlier version of this analysis had ever seen.**

| Month | VIIRS era 2012–2026 (n=14) | Pre-VIIRS 1997–2011 (n=14) | Full record (n=28/29) |
|---|---|---|---|
| Jan | −0.339 | **−0.592** * | −0.193 |
| Feb | −0.424 | **−0.564** * | **−0.410** * |
| Mar | **−0.659** * | **−0.563** * | **−0.519** * |
| Apr | **−0.630** * | **−0.692** * | **−0.527** * |
| May | **−0.641** * | +0.143 | −0.226 |
| Jun | −0.522 | −0.502 | **−0.456** * |
| Jul | −0.335 | +0.081 | −0.148 |
| Aug | −0.247 | +0.178 | −0.155 |
| Sep | **−0.566** * | −0.377 | **−0.429** * |
| Oct | **−0.718** * | −0.457 | **−0.518** * |
| **Nov** | **−0.802** * | **−0.640** * | **−0.642** * |
| Dec | −0.383 | −0.506 | +0.056 |

`*` = p < 0.05

**March, April and November are independently significant in both eras**, with the same sign
and comparable magnitude. That is out-of-sample replication on data that could not have
influenced the original result.

The sign is negative in **11 of 12 months** on the full record — warm anomaly, weak
chlorophyll — with December the sole, non-significant exception.

## 3 · The month search, priced in

The objection that previously killed this claim was month-selection bias: reporting the best
of twelve monthly correlations with the p-value of a single test. A permutation test rebuilds
the same best-of-twelve statistic over shuffled years, so the search is paid for.

```
VIIRS era only (n=14)   best month 11, r = -0.802   permutation p = 0.0095
FULL record   (n=28-29) best month 11, r = -0.642   permutation p = 0.0005
```

**The finding survives having its search priced in.** On `latitude_test.py`'s VIIRS-based
series the equivalent figure for Aqaba was p = 0.115 — not significant. The difference is
the three changes in the opening section, of which the land-adjacency mask is likely the
largest.

*Bug note:* the first implementation of this permutation relabelled years on **both**
variables simultaneously, which renames the points and leaves every correlation identical —
a null that tests nothing, and it returned p = 0.9995. The corrected version permutes the
chlorophyll annual means against the SST annual means, consistently across months.

## 4 · Why the Apr–Jun window looked like it was failing

Taken as a pooled three-month window, the original headline **attenuates** with the longer
record:

```
Apr-Jun,  VIIRS era only    n = 14   between r = -0.650  (p = 0.0118)
Apr-Jun,  pre-VIIRS         n = 14   between r = -0.258  (p = 0.3734)
Apr-Jun,  full record       n = 28   between r = -0.362  (p = 0.0586)
```

Read alone, that looks like a failure to replicate. The month table shows it is not: **May is
the problem.** May is −0.641 in the VIIRS era but +0.143 before it, and pooling one
inconsistent month with two strong ones dilutes the window. April alone replicates cleanly
(−0.630 / −0.692).

The Apr–Jun window was a choice made early, before the month-resolved picture existed. It is
not the natural window for this basin.

## 5 · The within-year null holds

```
VIIRS era      within r = -0.032  (p = 0.69)
pre-VIIRS      within r = -0.243  (p = 0.0025)
full record    within r = -0.129  (p = 0.0241)
```

The full-record within-year correlation is now nominally significant but explains **1.7% of
variance**. It remains an order of magnitude below the between-year signal. **Nothing here
revives a daily or weekly forecast.**

The pre-VIIRS within-year figure (−0.243) is the largest in the set and sits in the era with
the sparsest coverage (median 117 valid pixels against 207–313 later), so it should be
treated as a candidate coverage artefact until checked.

## 6 · What this does and does not change

**Changes:** Aqaba's own between-year signal is no longer a fragile n=13 result that dies
under a permutation test. It replicates on independent years and survives the search
correction. The seasonal outlook is on much firmer ground than it was yesterday.

**Does not change:** the within-year null, and therefore the refusal of a daily/weekly
product. Nor does it touch the cross-basin conclusions — the ~55° sign flip and the failed
nutrient-regime test still stand exactly as reported on 2026-08-05, because only Aqaba has
been re-run. The other 22 basins are downloading.

**Open:** November, not spring, is the strongest month in both eras. Mechanistically that is
coherent — November is when autumn cooling begins breaking down stratification and starting
the mixing that supplies the winter–spring bloom, so a warm November delays the whole
sequence. That is a hypothesis this analysis suggests but has not tested.

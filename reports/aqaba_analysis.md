# Gulf of Aqaba — what suppresses phytoplankton, and what can actually be predicted

> 2026-08-04 · Khaled · analysis of 816 MB assembled for this project
> **Method:** 8 independent analysts produced 114 findings. 94 were put through adversarial
> verification — **47 survived, 47 were refuted.** The load-bearing conclusions were then
> re-derived a third time by hand for this report. Verification stopped 12 agents short of
> complete when the run hit a billing cap; the unverified remainder are marked `[U]`.
> Data: [`c1_data_inventory.md`](c1_data_inventory.md) · Access: [`c1_nmp_access.md`](c1_nmp_access.md)

**Half the findings did not survive verification.** That is the most important thing to know
about this document. Everything below is marked: `[V]` re-derived by hand for this report ·
`[A]` survived adversarial verification · `[U]` computed once, unverified — treat as a lead.

---

## 1 · The headline: the signal is *between years*, not *within* them

This is the result that determines what you can build, and it reverses two earlier conclusions.

Regress chlorophyll anomaly on SST anomaly for April–June, then decompose it: `[V]`

```
                        r        R²        p            n
POOLED             −0.366     13.4%    2.5e-17      501 days
BETWEEN-YEAR       −0.683     46.7%    0.0100        13 years
WITHIN-YEAR        −0.073      0.5%    0.1017       501 days   ← not significant

APRIL alone:  pooled −0.520 | between-year −0.830 (p=0.0004) | within-year −0.046 (p=0.561)
```

**86 % of the covariance sits in 13 annual means.** `[A]` Within any given April, day-to-day SST
tells you essentially nothing (r = −0.046, p = 0.56). Across years, warm springs robustly track
weak spring chlorophyll (r = −0.83) — and that link survives dropping any single year, survives
detrending, and is not a sampling artefact.

Three consequences, and they are the whole project:

1. **A daily or weekly stressor→chlorophyll model is not supported.** Within-year out-of-sample
   skill is **≈ 0.00** — no better than quoting climatology. `[A]`
   > ⚠ **Corrected 2026-08-06.** This line read "**−11.4 %** — worse than simply quoting
   > climatology". That figure had no reproducible source, and its sign came from an estimator
   > that copies the predictor forward unshrunk, which scores `2r − 1` and is negative for any
   > `r < 0.5` regardless of whether information exists. Re-scored with the slope fitted
   > out-of-sample: **−0.008** at Aqaba over 648 weeks, and **0 of 12** basins below zero.
   > *Not supported* still holds; *worse than nothing* does not.
   > Regenerate: `python -m aqaba_chl.p0_weekly_rescore`
2. **A seasonal outlook may be** — "this spring will be weak because spring is warm" — but it
   rests on **13 effectively independent samples**, and the out-of-sample year-mean correlation
   is r = +0.49, **p = 0.088, not significant**. `[A]`
3. **Any analysis that pools days across years inflates the apparent signal ~5×** and reports
   499 degrees of freedom where it has 13. `[V]`

I originally reported April R² = 27.7 % as evidence the product was viable. That number is the
pooled figure and it is 86 % between-year. **The correction matters more than the original
finding.**

**The result survives every fix applied since.** `[V]` After quarantining the corrupted pier
years and re-deriving on the cleaned table:

```
Apr–Jun   pooled −0.372  |  between-year −0.669 (44.8%, p=0.0124, n=13)
                         |  within-year  −0.088 (0.8%,  p=0.096, ns)
excluding the 2022–23 archive gap:  between-year −0.655 (p=0.0151)
```

So the interannual link is robust to data cleaning and to dropping the archive hole, and the
day-to-day null is robust too. **This is the most stable conclusion in the analysis.**

---

## 2 · What suppresses phytoplankton here

**Stratification onset is the mechanism — on interannual, not daily, timescales.** `[V]`
Warm spring → earlier capping → nutrient supply cut. Real, robust between years, invisible
day-to-day.

**Deep mixing is a two-sided control.** `[A]` Winters mixing below ~350 m deliver a **9–34×
nitrate pulse** yet show *less* chlorophyll in the upper 100–200 m: nutrient supply below,
light stress above. Mixed-layer depth spans a **factor of ~21** seasonally and restratifies in
about 8 weeks. `[A]` Winter convection reaches **245–760 m**, varies threefold between years,
and shows **no trend** over 2004–2018. `[A]`

**Chronic nitrogen deficiency.** `[A]` DIN:PO₄ at 0–10 m never approaches Redfield in any month
and the deficit deepens under stratification. The system does not switch between N and P
limitation seasonally — it switches between weakly and severely N-deficient.

**The community degrades in winter, not summer.** `[A]` Phaeopigment — the marker of degrading
cells — peaks in **winter**, the opposite of the intuitive "summer heat kills plankton" story.

**Not supported — claims that failed verification.** Do not build on these:

| Refuted claim | Why |
| --- | --- |
| Winter SST predicts spring bloom strength | `[V]` satellite p=0.10 (n=13); in-situ r=−0.04, p=0.88 |
| Nutrient concentration has zero predictive value | over-stated; the seasonal contrast is real |
| Deeper winter mixing does *not* produce a bigger bloom | the null itself did not survive |
| The summer collapse is *mostly* redistribution | real but ~half, not "mostly" — see §3 |
| Pixel filtering *inverts* the physical signal | filtering matters, but the inversion claim failed |
| The N-vs-P verdict is not blank-robust | the objection itself did not survive |

**Anthropogenic signal — a genuine surprise.** `[A]` The **Phosphate Terminal station shows no
phosphate enrichment whatsoever** — only turbidity and chlorophyll. The obvious pollution
hypothesis is not supported by the data.

---

## 3 · What the satellite can and cannot see

**The deep chlorophyll maximum sits at 80–88 m in summer** `[A]`, confirmed independently by
fluorescence and bottle chlorophyll. **In summer the satellite understates upper-100 m
chlorophyll by ~1.8×; in winter it is unbiased.** `[A]`

So a summer drop in satellite chlorophyll is **partly** redistribution and **partly** real loss.
My own re-derivation across 420 CTD casts: `[V]`

```
surface (0–30 m)   6.41 → 2.44   −62 %
column  (0–150 m)  5.59 → 3.32   −41 %
fluorescence maximum descends 31 m → 46 m
```

Roughly half the satellite-visible decline is water moving. **A satellite-only "phytoplankton
decline" detector will over-fire every summer, systematically.**

**At daily resolution the satellite has *negative* skill against a monthly climatology.** `[A]`
**A weekly product is feasible; a daily one is not.** `[A]`

The mechanism is now nailed down `[A]`: same-day satellite and in-situ daily *increments* are
uncorrelated — **r = 0.027, p = 0.49, n = 628.** Day-to-day satellite change carries literally no
biological information. And the noise is a coverage artefact: mean |Δlog₁₀ chl| is **0.273 when
the box has ≤9 valid pixels vs 0.090 at ≥30.**

⚠ *Correction:* my earlier "use 8-day composites, 8 days is optimal" recommendation was
**refuted** `[A]`. Compositing does help and daily is unusable, but the specific optimal window
is not established. Choose the window from your own skill test, not from this report.

**The record is contaminated by sensor drift.** `[A]` SNPP-VIIRS and NOAA-20 diverge over the
same water. **No satellite chlorophyll trend for this basin is defensible.** *(The specific
"~60 % high in 2025-26" figure was refuted; the divergence itself survived.)*

**A 16-month hole in the archive: 2022-06 to 2023-10.** `[A]` `[V]` Independently confirmed —
517 missing granule-days out of 5,288, and observing days collapse to **2022 = 96, 2023 = 55**
against 191–263 in every other year. This is the source archive, not the download (all 174
monthly files are present). Any trend, epoch comparison or training split spanning 2022–23 is
built on a quarter of the usual sampling.

**Validation is thinner than it looks.** `[A]` 1,195 matchup days exist but **92 % are a single
shore pier**; only 97 include any open-water station. And there are only **13 independent bloom
seasons, 7 with in-situ validation.**

**But on the *correct* target the satellite validates cleanly.** `[V]` Against open-water
stations only (A/B/FF/OS), satellite vs in-situ in log₁₀ space gives **r = +0.545, p = 0.0001,
n = 48 matchups**. Small, but this is the honest validation number — and it is the first one
computed on a target that is actually the basin rather than a shore pier.

**The pier really is a different population — the structural concern was right.** `[V]` Even
after quarantining the corrupted 2010 year, pier chlorophyll still reaches **12.95 mg m⁻³
against an open-water maximum of 1.14** — an 11× difference in the tail, on medians that are
otherwise similar (0.303 vs 0.259). Use `openwater_*`, not `insitu_*`.

**The DINEOF gap-filled product has 36 % of the observed variance** `[A]` — it is smoothed
interpolation, and using it inflates apparent seasonal skill. Never count it as observation.

**ASCAT wind is 100 % unusable — every pixel over the Gulf is land-masked.** `[A]` The physical
driver of mixing has no observational proxy in this dataset.

---

## 4 · Heat stress: strong, real, and not a phytoplankton predictor

- **+0.27 °C/decade**, ~2–3× the global mean rate, robust across five methods and two
  independent datasets. `[A]`
- **Marine heatwaves between epochs: frequency ×3.8, duration ×2.1, cumulative intensity ×8.6.** `[A]`
- **2024 is the worst event on record by every metric, by a wide margin**; 2023, 2020, 2025 follow. `[A]`
- The gulf-wide mean runs **+0.66 °C warmer than the northern head** `[A]` — my own rebuild gives
  +0.72 °C and a **3× difference in DHW** (2.04 vs 0.70). Quote the right domain or be wrong
  threefold. `[V]`

**And yet:** `[A]`

> **DHW, HotSpot and BAA carry no information about chlorophyll anomalies at any lag 0–60 days.**
> DHW is *structurally zero* during the entire bloom season — it accumulates Jul–Oct when
> chlorophyll is at its annual minimum. Where it deviates from zero it points the *wrong way*.

**If your prediction system assumes heat stress kills phytoplankton, this dataset falsifies that
for this basin.** Heat acts through stratification timing, on interannual scales.

Two heat claims were refuted and should not be repeated: the "step change around 2008–09" `[A]`
and the specific event counts "20 DHW>4 / 17 DHW>8" `[A]` (the pixel mask included 37 % of pixels
outside the Gulf).

---

## 5 · Data defects you must fix before modelling

| Defect | Impact | Status |
| --- | --- | --- |
| `insitu_chlor_a` is **99.8 % one shore pier** — 4,250 of 4,258 values, 93.1 % bit-identical to the pier median, only 4.2 % of days touch an open-water station | still fix it, but the **magnitudes I quoted before were wrong**: the "4× mean / 25× spread / sign reversal" was largely an artefact of the corrupted 2010 year, not of the pier's location | structure `[A]`, magnitudes **refuted** |
| Pier **2010 scaled ~30×** | propagated into `daily_analysis.parquet`; **this is what produced the spurious pier-vs-open-water contrast above** | `[A]` **mask it first** |
| Pier **Jun–Oct 2008**: 5 negative values | drives the largest fake "collapse" in the record | `[A]` mask it |
| **16-month archive hole 2022-06→2023-10** | 517 missing granule-days; 2022–23 have ¼ the usual sampling | `[A]` `[V]` |
| Pixel census **depends on the box definition**, and the two boxes in this repo disagree | quote which box, always | `[A]` |
| **CTD fluorescence in three incomparable unit eras** | never usable as a biomass time series | `[A]` |
| **SNPP drift** after 2021 | phantom chlorophyll rise; nothing post-2018 can arbitrate | `[A]` |
| In-situ **frozen 2018-12-31** | validation cannot extend past 2018 | verified 3× |
| Named "open-water" matchups include a **coastal station 2.4 km off the pier** | supplies >half the matchups | `[A]` |

---

## 6 · Transferability to other basins

### Generic — expect these anywhere warm and oligotrophic
- Raw chlorophyll dominated by the annual cycle; **every skill claim must be scored against a
  day-of-year climatology** or it measures the calendar. `[A]`
- **SST is 91 % climatology, chlorophyll only 28 %** `[A]` — the predictor is far more seasonal
  than the predictand, so seasonal co-variation is nearly meaningless.
- A deep chlorophyll maximum below satellite view in the stratified season. `[A]`
- **Persistence beats climatology only out to ~3 days.** `[A]`
- **Best out-of-sample skill over climatology from the full thermal model: +1.3 %.** `[A]`
- Between-year vs within-year confounding — **decompose before believing any correlation.** `[V]`

### Aqaba-specific — do not assume these travel
Extreme narrowness (5–25 km); 1,800 m depth with convection to 700 m; near-zero river input;
an in-situ archive that stops in 2018.

### The screening test — run before downloading anything `[U]`
From **free global bathymetry alone**, basin width predicts which sensors work. It correctly
forecast both failures here:

| Sensor | Resolution | Result over the northern Gulf |
| --- | --- | --- |
| OISST | 0.25° | **1 valid pixel; zero at the head** |
| ASCAT | 0.33° | **zero valid pixels** |
| VIIRS | ~4 km | 40-pixel stable mask, ~24 retrieved per observing day ✅ |

**Rule of thumb: a sensor needs ≥3 clear pixels across the basin's narrow axis.**

### Minimum data package

| Need | Source | Global? |
| --- | --- | --- |
| Width screening | GEBCO 2020 | ✅ free |
| Heat stress / SST | NOAA CRW 5 km, 1985– | ✅ free |
| Ocean colour ≥5 yr | VIIRS via CoastWatch ERDDAP | ✅ free |
| **Subsurface fluorescence profiles** | local CTD programme | ❌ **the binding constraint** |
| Nutrient chemistry | local | ❌ **not required** |

**The scarce input is repeated subsurface profiles.** Without them you cannot separate
redistribution from mortality, and that is roughly half the summer signal.

**And the real constraint is sample size, not data volume.** 16,276 daily rows reduce to
**13 independent bloom seasons**. Plan a simple mechanistic model; a deep network here is fitting
a dozen examples.

---

## 7 · Next steps, in priority order

1. ~~Fix the target variable~~ — **DONE.** `nmp.py` now quarantines pier 2010 and Jun–Oct 2008
   (389 values, counted under `quarantined_*`, never silently), and `consolidate.py` emits
   `openwater_*`, `pier_*` and `coastal_*` separately instead of pooling 13 stations into one
   median. `daily_analysis.parquet` also carries a `chl_archive_gap` flag for 2022-06→2023-10.
   **Train on `openwater_*`.**
2. **Reframe the product as a seasonal outlook, not a daily forecast.** The evidence supports
   "will this spring be weak?" It does not support "will chlorophyll drop next week?"
3. **Always decompose within- vs between-year** before reporting any correlation. This single
   step is what separated a viable-looking product from an honest one.
4. **Composite before modelling — but pick the window from your own skill test.** Daily is
   unusable (increment r = 0.027); the specific "8 days" figure did not survive verification.
5. **Get ERA5** (free Copernicus CDS) — ASCAT is empty here and surface heat flux is the
   mechanism the product targets.
6. **Treat the warming result as its own deliverable.** +0.27 °C/decade with ×8.6 heatwave
   intensification and 2024 as the worst year on record is publishable and policy-relevant
   *independently* of the phytoplankton question.

---

## Appendix — provenance and honesty note

114 findings · 94 adversarially verified · **47 survived, 47 refuted** · load-bearing ones
re-derived by hand. The run stopped 12 agents short of complete on a billing cap.
Raw findings and verdicts: `.claude/projects/…/workflows/wf_388b6545-39b/journal.jsonl`.
A hand-verified earlier draft is preserved at `aqaba_analysis_handverified.md` — its April
headline is superseded by §1 here.

The refutations were more valuable than the confirmations. The single most important correction
was that the Apr–Jun signal is 86 % interannual: it is the difference between a product that
would have failed in deployment and one scoped to what the data supports.

**Citation obligation:** work using this data must acknowledge the Israel National Monitoring
Program in the Gulf of Eilat — תוכנית הניטור הלאומית של ישראל במפרץ אילת.

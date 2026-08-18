# Gulf of Aqaba — what suppresses phytoplankton, and what can be predicted

> Analysis of 816 MB assembled for this project · 2026-08-04 · Khaled
> Method: 8 independent analysts over the full dataset produced 114 findings; 23 were put
> through adversarial verification (14 survived, 9 were refuted); the three load-bearing
> conclusions were then re-derived independently a third time for this report.
> Data: [`c1_data_inventory.md`](../c1_data_inventory.md) · Access: [`c1_nmp_access.md`](../c1_nmp_access.md)

**Verification status is marked on every claim.** `[V]` = independently re-derived for this
report. `[A]` = adversarially verified by a second agent. `[U]` = computed once, unverified.
Treat `[U]` as a lead, not a result.

---

## 1 · Headline findings

**1. There IS a predictable stressor signal — but it is seasonally gated, and pooling the year
destroys it.** `[V]`

Regressing chlorophyll anomaly on SST anomaly across all months gives R² = **0.30 %** — a null,
and this is what the first pass concluded. Separated by month, the same data gives:

| Month | n | r | R² | p |
| --- | --- | --- | --- | --- |
| **April** | 115 | **−0.527** | **27.7 %** | 1.5 × 10⁻⁹ |
| **May** | 110 | **−0.482** | **23.2 %** | 1.0 × 10⁻⁷ |
| June | 136 | −0.321 | 10.3 % | 1.4 × 10⁻⁴ |
| November | 197 | −0.283 | 8.0 % | 5.8 × 10⁻⁵ |
| Jan, Mar, Aug | ~150 each | ≈ 0 | < 0.5 % | ns |

April is **93× stronger than the pooled estimate.** The sign is negative: a warm anomaly means
less chlorophyll. April–June is the stratification-onset window, so this is mechanistically
coherent — an early warm anomaly caps the water column sooner, cutting nutrient supply while
light is still adequate. November is the mirror image at breakdown.

*Method: leave-one-year-out K=2 harmonic day-of-year climatology; QC filter `chl_sat_n_valid ≥ 20`;
n = 1,902 days, 2012–2025.*

**This is the project's central result. The product is viable, but only as a seasonal-window
forecast — roughly April–June and November — not a year-round one.**

**2. Most of the summer chlorophyll "collapse" is water moving, not plankton dying.** `[V]`

From 420 CTD casts, mixed season → stratified season:

```
surface (0–30 m)   6.41 → 2.44   −62 %
column  (0–150 m)  5.59 → 3.32   −41 %
depth of fluorescence maximum   31 m → 46 m
```

The surface falls 2.62× while the column falls only 1.69×. In log terms **≈46 % of the
satellite-visible summer decline is vertical redistribution**, not loss. A satellite-only
decline detector will over-read the summer drop by roughly a factor of two, every single year.

*(An earlier pass claimed two-thirds; my re-derivation gives about half. The column decline of
41 % is real and should not be dismissed.)*

**3. The coral-bleaching stressor stack does not predict phytoplankton decline.** `[A]`

DHW, HotSpot and Bleaching Alert Area — the most globally available, most-cited ocean stressor
products — carry no detectable information about chlorophyll anomalies at any lag 0–60 days.
The reason is structural: **DHW is exactly zero during the entire bloom season.** It accumulates
July–October when chlorophyll is at its annual minimum. Feeding DHW into a chlorophyll model
fits phenology, not mechanism.

**If your prediction system assumes "heat stress kills phytoplankton", this dataset falsifies
that assumption for this basin.** Heat matters here through *stratification timing*, not through
thermal damage.

**4. The Gulf has warmed +0.268 °C/decade — 2–3× the global mean SST rate.** `[A]`

95 % CI [+0.186, +0.350], p = 8.7 × 10⁻⁸, R² = 0.53, n = 40 years, ≈ +1.05 °C over 1986–2025.
Reproduced across five methods including Theil–Sen and Mann–Kendall, and spatially uniform
across the basin. Bleaching-level heat stress (DHW > 4) occurred in **zero** of the 17 complete
years 1986–1997, and in nearly every year since 2007.

Crucially `[A]`: **~90 % of that escalation is the mean shift, not increased variability.** SST
variance is stationary. This is a mean state sliding through a fixed biological threshold — a
purely additive effect, and the most transferable result in the whole analysis.

**5. Satellite chlorophyll here is far noisier than it looks, and one sensor is drifting.** `[A]`

- SNPP-VIIRS and NOAA-20 view the same water on the same days and their ratio drifts
  monotonically from ~1.0 to ~2.1.
- SNPP shows +20 %/decade over 2012–2026; NOAA-20 shows **−46 %/decade** over 2021–2026.
- **No satellite chlorophyll trend for this basin is defensible.** A trend that reverses sign
  depending on which VIIRS you read is an instrument trend.
- A model trained through 2026 on SNPP will learn a phantom chlorophyll increase, and the
  in-situ record ends in 2018 so nothing can arbitrate it.

**6. At daily resolution the satellite has *negative* skill; at 8 days it becomes useful.** `[A]`

Raw log-space correlation with in-situ is r = 0.638, which looks respectable and is almost
entirely the annual cycle. Scored properly against a monthly climatology with leave-one-year-out
fitting, same-day satellite chlorophyll is **worse than quoting the climatological mean**.
Compositing over **8 days** removes the retrieval noise and flips the skill positive; 31 days
adds nothing further.

**Use 8-day composites. Never daily.**

**7. Sparse-pixel days are biased, not merely noisy.** `[A]`

Days retaining only 1–9 valid pixels report basin-mean chlorophyll **~35 % higher** than
same-month days with ≥ 30 pixels, and their error against in-situ is nearly double. This is the
land-adjacency and stray-light signature in a narrow basin: on a heavily flagged day, the
pixels that survive are the contaminated ones. **Filter at `n_valid ≥ 20`.** Leaving them in
does not just add noise — it flips the sign of the winter-mixing / spring-bloom relationship.

**8. A weekly product is feasible; a daily one is not.** `[A]`

97.9 % of ISO weeks contain at least one observing day; 95.7 % contain a day with ≥ 10 valid
pixels. Median gap between observing days is 1 day, p95 is 6 days. Gate `G1` passes at weekly
cadence with **real observations and no interpolation**.

---

## 2 · What actually suppresses phytoplankton here

Ranked by evidential support.

**Stratification onset (April–June) — the one demonstrated proximate control.** `[V]`
Warm SST anomaly → earlier/stronger capping → nutrient supply cut → 23–28 % of chlorophyll
anomaly variance explained. This is the mechanism the product should target.

**Light dilution under deep convection.** `[A]` Mixed-layer depth is a *two-sided* control:
winters mixing below ~350 m deliver a 9–34× nitrate pulse yet show **less** chlorophyll in the
upper 100–200 m. Deep mixing supplies nutrients below ~300 m and simultaneously acts as a light
stressor above it. Any detector trained on surface or upper-100 m chlorophyll will fire
spuriously on the deepest-mixing winters — which are actually the highest total-biomass ones.

**Chronic nitrogen deficiency.** `[A]` DIN:PO₄ at 0–10 m never approaches Redfield in any month
and the deficit *deepens* under summer stratification. The system does not switch between N and
P limitation seasonally; it switches between weakly and severely N-deficient. Caveat `[A]`: the
blank-immune test — the ratio of seasonal *drawdown* of N to P — is statistically
indistinguishable from Redfield 16:1, so the honest statement is **proximate N limitation close
to N/P co-limitation**.

**Not a driver: nutrient standing stock.** `[A]` Once seasonality is removed, nutrient
concentration has essentially zero predictive value, and within a season the sign is **negative**
— more nutrients means less chlorophyll, because biomass is what removed them. Standing stock is
a *response* variable at the timescale this data resolves. Do not build it in as a feature.

**Not demonstrated: winter SST → spring bloom strength.** `[V]` An earlier pass claimed this was
"the only heat variable with real predictive signal". It does not survive independent testing.
Satellite era: r = −0.474 but **p = 0.10, n = 13 years**. Open-water in-situ: r = −0.041,
p = 0.88 — a flat null. The direction is physically plausible and worth revisiting with a longer
record, but **it is not currently supported.**

---

## 3 · What is predictable, and what is not

**Predictable**
- Chlorophyll anomaly in **April–June and November**, from SST anomaly: R² 8–28 %. `[V]`
- Anything at **1–3 day lead** via persistence: ~26 % variance gain over climatology at 1 day. `[A]`
- **8-day composite** chlorophyll state. `[A]`

**Not predictable, on this evidence**
- Chlorophyll anomaly in **Jan, Mar, Jul, Aug, Sep, Dec** — R² < 0.5 % from any thermal
  predictor. `[V]`
- Anything beyond **~1 week**: the persistence gain collapses to ~8 % by day 7 and ~7 % by day
  14. `[A]`
- **Any trend** in surface chlorophyll — neither record supports one and they disagree in sign
  where they overlap. `[A]`
- Bloom magnitude from winter mixing depth: across 14 winters of paired CTD and bottle data, MLD
  explains **none** of the interannual variance in spring chlorophyll. `[U]`

**The honest framing for the product:** this is a *seasonal-window stress forecast*, not a
year-round chlorophyll forecast. Between roughly March and June it has real skill and a real
mechanism. Outside that window, climatology is the model, and any reported skill that isn't
benchmarked against a day-of-year climatology is measuring the calendar.

---

## 4 · The heat-stress signal

The most complete and most current dataset here — 40 years, 14,604 days, unbroken 1986–2025.

- Warming **+0.268 °C/decade**, +1.05 °C total, 2–3× global mean. `[A]`
- **20 bleaching-level (DHW > 4) and 17 severe (DHW > 8) episodes** in 40 years; zero before
  1998, one before 2003, near-annual since 2007. `[A]` — *caveat: one verifier found the
  original pixel mask included 37 % of pixels outside the Gulf proper, so treat the exact counts
  as approximate and recompute on a strict mask before publication.*
- **~90 % of bleaching-level days are attributable to the mean shift**, not to changed
  variability. Variance is stationary. `[A]`
- Whether the warming is better described as a **step change around 2008–09** than a linear
  trend is contested — one verifier found the step beats the line, another found the epoch
  contrast partly manufactured by a data hole. `[U]` **Unresolved.**

This is a strong, publishable environmental result **in its own right**. It is just not a
phytoplankton predictor.

---

## 5 · Data quality — defects you must handle

| Defect | Impact | Status |
| --- | --- | --- |
| `insitu_chlor_a` is **99.8 % the IUI shore pier**, not the basin | Differs from open water by 4× in mean, 25× in spread, and **reverses the sign** of the chl–SST relationship | `[A]` **critical** |
| Pier **year 2010 scaled ~30×** — calibration artifact | Propagated verbatim into `daily_analysis.parquet`; corrupts any trend or training run | `[U]` mask 2010 |
| Pier **Jun–Oct 2008**: 35 values < 0.05, 5 negative | Generates the largest apparent "collapse" in the 15-year record; corroborated by no other station | `[U]` artifact |
| **SNPP drift** 2025–26, ~60 % high | Phantom chlorophyll increase; nothing after 2018 can arbitrate it | `[A]` |
| Only **1,195 matchup days**, 91.8 % from the pier | Only 97 include any open-water station, 47 include station A. Treating 1,195 as independent overstates evidence ~10× | `[A]` |
| CTD **fluorescence in inconsistent units** across casts | Absolute values unreliable; use within-cast ratios | `[U]` |
| `daily_analysis.parquet` CRW columns are **northern-head only** (16 px) | `consolidate.py` `NORTH` box; gulf-wide heat stress must come from raw NetCDF | `[A]` |
| **ASCAT wind returns zero valid pixels** in the Gulf | The mixing driver has no observational proxy | `[A]` |
| In-situ archive **frozen 2018-12-31** | Validation cannot extend past 2018 | verified 3 ways |

---

## 6 · Transferability to other basins

You intend to test this on other countries. Here is the split, evidence-based.

### Generic to warm oligotrophic basins — expect these anywhere
- Strong annual cycle dominating raw chlorophyll; **any skill claim must be benchmarked against
  a day-of-year climatology** or it is measuring the calendar. `[A]`
- A deep chlorophyll maximum **below satellite view** in the stratified season. `[A]`
- Satellite summer "decline" that is **substantially redistribution**. `[V]`
- Sparse-pixel retrievals reading **biased high**, not merely noisy. `[A]`
- Heat-stress escalation driven by **mean shift, not variance**. `[A]`
- Nutrient standing stock behaving as a **response, not a driver**. `[A]`

### Specific to Aqaba — do not assume these transfer
- Extreme narrowness (5–25 km) killing coarse sensors — but this *is* testable in advance.
- 1,800 m depth and convection to 700 m+; most basins do not do this.
- Near-zero riverine input; most coasts have runoff as a first-order nutrient term.
- An in-situ archive that stops in 2018.

### The screening test — run this before downloading anything

The single most transferable piece of method. From **free global bathymetry (GEBCO) alone**,
basin width and distance-to-shore predict in advance which sensors will work. It correctly
forecasts both failures observed here `[U]`:

- **OISST (0.25°)** → 1 valid pixel over the northern Gulf, **zero at the head**. Point series,
  not a field.
- **ASCAT (0.33°)** → zero valid pixels. Wind driver unavailable.
- **VIIRS (4 km)** → 40-pixel stable water mask, 24 retrieved on a typical day. Works.

**Rule of thumb from this basin: a sensor needs roughly ≥ 3 clear pixels across the basin's
narrow axis. Below that it returns a point series or nothing.**

### Minimum data package for a new basin

| Need | Source | Global? | Cost |
| --- | --- | --- | --- |
| Bathymetry / width screening | GEBCO 2020 | ✅ | free |
| Heat stress + SST + anomaly | NOAA CRW 5 km, 1985– | ✅ | free |
| Ocean colour, ≥ 5 years | VIIRS / NOAA CoastWatch ERDDAP | ✅ | free |
| **Subsurface fluorescence profiles** | local CTD programme | ❌ **not global** | the binding constraint |
| Wind / upwelling | ASCAT | ✅ but fails in narrow basins | free |
| Nutrient chemistry | local | ❌ | **not required** — see §2 |

**The one genuinely scarce input is repeated subsurface profiles.** Without them you cannot tell
redistribution from mortality, and finding 2 shows that distinction is roughly half the summer
signal. Everything else is free and global.

**And the binding constraint is not data volume but labelled events.** `[U]` Despite 16,276
daily rows and 212,076 CTD rows, the number of independent decline events is in the dozens. Any
supervised model here is fitting tens of examples. That caps model complexity and makes
cross-basin generalisation claims fragile — plan for a simple, mechanistic model, not a deep one.

---

## 7 · Recommended next steps

1. **Rebuild the target variable.** Drop the pier from `insitu_chlor_a`; use open-water stations
   only, mask 2010, mask Jun–Oct 2008. Everything downstream inherits this defect today.
2. **Reframe the product as a seasonal-window forecast** — March–June stratification-onset
   stress, plus a November analogue. That is where the skill demonstrably is.
3. **Move to 8-day composites and enforce `n_valid ≥ 20`.** Both are single-line changes that
   convert negative skill into positive.
4. **Use NOAA-20, not SNPP, for anything after 2021**, or cross-calibrate. Otherwise the model
   learns the drift.
5. **Benchmark every result against a day-of-year climatology, always.** The raw-series
   correlations in this basin are inflated many-fold and are entirely spurious.
6. **Get ERA5** (free Copernicus CDS account) for wind and air–sea heat flux. ASCAT is empty
   here and the stratification mechanism the product targets is driven by surface heat flux.
7. **Resolve the step-change vs linear-trend question** for the warming result before publishing
   it — it is currently contested between two verifiers.

---

## Appendix — provenance

114 findings from 8 parallel analysts; 23 adversarially verified (14 survived, 9 refuted);
3 re-derived independently for this report. Raw findings and verdicts are preserved in the
workflow journal at
`.claude/projects/…/subagents/workflows/wf_388b6545-39b/journal.jsonl`.

The nine refutations were as valuable as the confirmations — the most important single
correction was that the pooled "no stressor predicts anything" null is an artifact of averaging
a sign-flipping seasonal relationship, which is what turned this project's conclusion from
*not viable* to *viable in a defined seasonal window*.

**Citation obligation:** work using this data must acknowledge the Israel National Monitoring
Program in the Gulf of Eilat — תוכנית הניטור הלאומית של ישראל במפרץ אילת.

# Forecasting Phytoplankton in the Gulf of Aqaba: A Feasibility Verdict and Buildable Alternative

## VERDICT: NO-GO on a skillful chlorophyll forecast — CONDITIONAL-GO on a mixing/bloom-onset + heat-stress product

A skillful, uncertainty-quantified 1–4 week **chlorophyll** forecast for the northern Gulf of Aqaba that beats seasonal climatology **cannot** be built and defended with open data today, and you should not try. The reason is not engineering; it is that the target is nearly unforecastable at that horizon in this basin: the annual mixing–stratification cycle explains the overwhelming majority of chlorophyll variance, interannual chlorophyll variability is small and observed to be nearly constant year-to-year, no ocean-colour sensor delivers reliable daily valid pixels over a 5–25 km reef-fringed basin, there is no independent in-situ stream dense enough to break the "train-on-satellite / validate-on-satellite" loop, and no manager holds a lever that a chlorophyll-anomaly forecast would trigger. The closest achievable and genuinely useful targets are (1) a **winter deep-mixing-depth / spring-bloom-onset outlook** driven by cumulative air–sea heat loss, and (2) a **localized coral heat-stress (Degree Heating Week) outlook** wrapping NOAA Coral Reef Watch — both wrapped in a **regulatory MRV dashboard** tied to the AAWDC desalination brine-monitoring obligations, which is where recurring revenue actually lives.

## TL;DR

- **Chlorophyll forecast = NO-GO.** Gulf of Aqaba surface chlorophyll is a strongly repeating annual cycle (0.1–0.6 µg/L, nearly constant between years); seasonal climatology is a very strong baseline that a 1–4 week model is highly unlikely to beat. In the community's own benchmark — Olsson et al. 2025, *Ecological Applications* 35:e70004 — only "34%–40% of submitted models were skillful" against a day-of-year climatology, and "the most skillful forecasts were for sites where observations were most divergent from historical conditions." Aqaba chlorophyll is the opposite of divergent. There is no preemptive management action a low-chlorophyll-anomaly forecast would trigger.
- **The forecastable thing is the physics, not the biomass.** Winter deep mixing (which sets bloom magnitude) occurred on only four dates in ~two decades (12 Feb 2007, 12 Feb 2008, 13 Mar 2012, 23 Mar 2022); its onset is driven by cumulative cold-dry-wind heat loss that is partially predictable at 1–4 weeks from S2S atmospheric forecasts. A mixing-depth / bloom-onset outlook and a coral Degree-Heating-Week outlook are the defensible products.
- **Build a monitoring + MRV dashboard, not a forecast, first.** The load-bearing asset is the Israel NMP Station A monthly in-situ record (2003–present, fluorometric chlorophyll + nutrients); the recurring-revenue hook is the AAWDC brine-discharge marine-monitoring obligation under the IFC/EBRD lender ESIA (~400 million m³ of brine/yr discharged to the Gulf). The 48-hour hackathon should demonstrate a heat-stress + mixing-onset nowcast with honest uncertainty, faking the operational scheduler.

---

## Key Findings

1. **Climatology dominates.** In-situ records show Gulf of Eilat/Aqaba chlorophyll is "less than 0.4 μg L−1" in all seasons, with "the variation between the years was small and the summer and winter patterns were constant" (Stambler 2006). This is the single most decisive fact: if the interannual anomaly is small relative to the seasonal signal, a climatology null already captures most of the variance and a 1–4 week model has very little residual signal to add.
2. **No published 1–8 week chlorophyll *forecast* exists for the Red Sea/Aqaba.** The nearest analogues are Park et al. 2019 (*Science*) — a global Earth-system model with seasonal-to-multiannual chlorophyll skill above persistence, at ~1° resolution, validated against satellite, never resolving a 5–25 km basin — and CMEMS Mediterranean biogeochemistry (MedBFM4), an operational 10-day chlorophyll forecast at 1/24° (~4 km) but outside the Red Sea domain.
3. **Ocean-colour pixel yield over the northern Gulf is the binding constraint.** With strict land-adjacency masking the narrow basin is nearly unusable for kilometre-scale sensors; only a modest strip survives even with a lenient empirical buffer. Cloud is *not* the problem here (Eilat/Aqaba is among the sunniest sites on Earth); land adjacency, basin width, and sun-glint are.
4. **The validation loop cannot be closed with satellite alone.** The only routine independent ground truth is the NMP Station A monthly cast — ~12 matchup opportunities per year, fluorometric not HPLC, at a single point — far too sparse to validate a per-pixel weekly forecast.
5. **The lever test fails for chlorophyll and passes for heat stress and brine.** No actor takes a preemptive action on a chlorophyll anomaly. Coral heat-stress and brine-plume excursions do have owners, thresholds, and actions.

---

## Details

### PART 1 — Is it forecastable, and how would we prove it?

**Q1 — Published chlorophyll forecasts at 1–8 week lead.** [Red Sea / analogue; not found for Aqaba]
No peer-reviewed *forecast* (as opposed to retrieval, hindcast, or reanalysis) of chlorophyll for the Gulf of Aqaba or Red Sea was found. The defensible analogues:
- **Park, Stock, Dunne et al. 2019, *Science* 365:284** [global]: a GFDL Earth-system-model marine prediction system produced "skillful chlorophyll predictions one season in advance in many ocean regions," with skill above persistence extending beyond a year in some regions, and fish-catch predictability 2–3 years ahead. Coarse (~1°) resolution, validated against 20 years of *satellite* chlorophyll (not in-situ), skill regional/seasonal — silent on a 5–25 km basin at a 1–4 week horizon.
- **Seasonal Forecast of Chlorophyll in the Global Pelagic Oceans (Remote Sensing 2021, 10.3390/rs13061051)** [global]: forecasts beat a MERRA-2-climatology-forced simulation in anomaly correlation; assimilating satellite chlorophyll improved initial conditions; skill limited by driver-forcing error. Pelagic, coarse.
- **CMEMS MedBFM4** [analogue]: operational, 1-day hindcast + 10-day forecast daily, 1/24° (~4 km), assimilating satellite surface chlorophyll and BGC-Argo; forecast skill assessed against satellite (T1–T3 RMSD/BIAS) and floats (Salon et al. 2019, *Ocean Science* 15:997). The closest operational precedent — but a full 3-D coupled physical-biogeochemical model with data assimilation, an order of magnitude beyond a 5-person build, and outside the Red Sea domain.
- Data-driven analogues (northern Indian Ocean XGBoost, ScienceDirect 2025; a lightweight neural chlorophyll approach in Biogeosciences 2026) exist but are monthly, basin-scale, and validated against satellite/GlobColour, not independent in-situ.

**What baseline did they beat?** In every credible case the baseline is persistence and/or climatology, and the reported "skill" is anomaly correlation against *satellite* chlorophyll — which does not establish skill against reality.

**Q2 — Variance explained by seasonal climatology.** [Aqaba-specific, documented]
Direct partitioning percentages for Aqaba surface chlorophyll were **not found**, but the evidence is unambiguous and one-directional: Stambler (2006, *JGR Oceans*) reports euphotic-zone chlorophyll of 0.1–0.6 µg/L, "less than 0.4 μg L−1" in all seasons, integrated column ~20 mg/m² when stratified rising to ~80 mg/m² during mixing, with the explicit statement that "the variation between the years was small and the summer and winter patterns were constant." Labiosa et al. (2003, *L&O* 48:2355) describe a strong spring bloom and weaker autumn bloom whose "length, intensity, and timing... vary from year to year." **Honest answer: climatology explains most of the variance.** The predictable inter-annual signal lives almost entirely in bloom *timing and magnitude*, downstream of mixing depth (Q4), not in a smoothly forecastable surface-chlorophyll anomaly.

**Q3 — Correct null-model set and skill scores.** [documented, methodological]
- **Null models:** (i) **day-of-year climatology** (mean seasonal cycle from the full satellite/NMP record) — the primary benchmark; (ii) **persistence** (last valid observation carried forward); (iii) **damped persistence** (persistence relaxing toward climatology at a fitted e-folding timescale) — the correct null for an autocorrelated, mean-reverting variable like oligotrophic chlorophyll, and the hardest to beat at 1–4 weeks.
- **Skill scores:** for probabilistic forecasts, **CRPS** and a **CRPS skill score** relative to each null (skill = 1 − CRPS_model/CRPS_null); for deterministic, RMSE-based skill and anomaly correlation. The NEON Ecological Forecasting Challenge synthesis (Olsson et al. 2025, *Ecological Applications* 35:e70004) is the essential precedent: across >100,000 forecasts, "a similar proportion of forecast models were skillful across both variables (34%–40%)... more individual models outperformed the baseline models in forecasting water temperature (10 models out of 29) than dissolved oxygen (6 models out of 15)," and "the most skillful forecasts were for sites where observations were most divergent from historical conditions (resulting in poor baseline model performance)." Aqaba chlorophyll is highly repeatable, so the prior is that a model will lose to climatology.

**Q4 — Is the mixing event more forecastable than the biomass? YES.** [Aqaba-specific, documented]
Complete deep-mixing events at Station A occurred on only four dates in two decades: **12 Feb 2007, 12 Feb 2008, 13 Mar 2012, 23 Mar 2022** (Sengupta, Gildor & Ashkenazy 2024, *Climatic Change*, arXiv:2312.08261). Typical convective mixing reaches ~300 m; deep years reach ~700 m (2022) and historically 860 m (cold winter of 1992, Genin et al. 1995). Mixing depth is set by **cumulative winter net surface heat loss**: Abir et al. 2024 (*Atmos. Chem. Phys.* 24:6177) found that "most of the year, there is a net cooling effect of surface water (−79 W m⁻²), primarily through evaporation," with measured mean evaporation of 3.22 m yr⁻¹ ("approximately double that previously estimated by bulk formulae"), and that "cold and dry synoptic-scale winds induce extreme heat loss through air–sea fluxes and are correlated with the destabilization of the water column during winter and initiation of vertical water-column mixing." Deeper mixing → larger, diatom-dominated blooms (Avrahami et al. 2025, MEPS v760).

This inverts the product. **Mixing-depth / bloom-onset is the forecastable quantity** because (a) it is physical, integrating a slowly-varying heat-budget precursor; (b) the precursor (cumulative heat loss, cold-wind events, autumn cooling rate) is partially known 1–4 weeks ahead from S2S atmospheric forecasts; and (c) it determines the downstream bloom. A mixed-layer-depth forecast — even a simple 1-D bulk mixed-layer model (Price-Weller-Pinkel or Kraus-Turner) forced by S2S surface fluxes — is a far better product than a chlorophyll forecast.

**Q5 — Per-sensor usable-pixel and usable-day estimate.** [inferred — arithmetic shown]
No published pixel-yield study for the Gulf of Aqaba was found, so this is constructed transparently. **Documented inputs:**
- **Basin geometry:** northern reef-adjacent target box ≈ 15 km (N–S) × 7 km (E–W, narrowing to ~5 km at the head) ≈ **~105 km² of water**.
- **Cloud:** Eilat/Aqaba cloud cover averages "1% to 15%" with least cloud June–August (Weather Atlas); ~3,360 sunshine hours/yr. Cloud removes only ~2–5 days/month in winter, near zero in summer. **Cloud is a minor loss here — this cuts in your favour.**
- **Land adjacency:** Bulgarelli & Zibordi 2018 (*RSE* 209:423) show adjacency effects remain above sensor noise out to **36 km offshore for MODIS/OLCI reduced resolution (20 km for MSI)** under a strict theoretical criterion; empirically, Feng & Hu 2017 found contamination exceeding path radiance only to **~1.5 km** from shore in clear MODIS water. A defensible practical buffer is **~2 km per shore** for kilometre-scale sensors, **~1 km** for finer sensors.
- **Bottom reflectance:** euphotic zone reaches 80–115 m (Stambler 2006), so bottom contamination is confined to the narrow shallow reef shelf (<30 m), a thin coastal ribbon largely removed by the land-adjacency buffer.
- **Sun glint:** at ~29.5°N, near-nadir glint contaminates a fraction of summer mid-day passes; treat as ~10–20% additional summer swath loss.

Arithmetic (2 km buffer on a 7 km basin leaves ~3 km usable width × 15 km = ~45 km²; 1 km buffer leaves ~5 km × 15 km = ~75 km²):

| Sensor | Nadir res. | Revisit at 29.5°N | Gross water pixels in box | After adjacency mask | Est. usable pixels/clear day | Usable days/month |
|---|---|---|---|---|---|---|
| MODIS-Aqua | ~1 km | daily (1×) | ~105 | ~45 km² @1 km² → ~45 | **~30–45** | ~24–28 |
| VIIRS (SNPP/NOAA-20) | 750 m (OC) | daily (1–2×) | ~185 | ~45 km² → ~80 | **~50–80** | ~24–28 |
| Sentinel-3 OLCI | 300 m | ~1–2 day (S3A+B) | ~1,160 | ~45 km² → ~500 | **~300–500** | ~22–26 |
| Sentinel-2 MSI | 10–60 m | ~5 day (S2A+B) | ~29,000 (@60 m) | ~75 km² (1 km buffer) → ~20,000 | **~10,000–20,000** | **~5–6 (revisit-limited)** |
| PACE OCI | ~1 km | ~1–2 day | ~105 | ~45 km² → ~45 | **~30–45** | ~24–28 |

**Interpretation:** For kilometre-scale sensors (MODIS, VIIRS, PACE) you get on the order of tens of valid ocean pixels over the whole northern basin per clear day — enough for a *basin-mean* time series, useless for spatial structure. OLCI 300 m is the sweet spot for daily basin coverage (~hundreds of pixels). MSI gives beautiful spatial detail but only every ~5 days and with no operational NRT chlorophyll product. **The single most important consequence: your effective observation is a basin-averaged chlorophyll index a few dozen pixels wide, once or twice a day — exactly the regime in which climatology is hardest to beat.**

**Q6 — Published satellite-vs-in-situ validation stats for Aqaba/Red Sea.** [Red Sea; Aqaba-specific mostly not found]
No Gulf of Aqaba-specific R²/RMSE/bias/MAPE matchup table against in-situ chlorophyll was found. Nearest published analogues:
- **Brewin et al. 2015, *RSE* 165:64 (Regional ocean-colour chlorophyll algorithms for the Red Sea)** [Red Sea]: standard NASA algorithms **systematically overestimate** Red Sea chlorophyll, attributed to "an excess of CDOM absorption per unit chlorophyll" relative to global average; a regionally tuned algorithm corrected the bias. The blue color index CI(412/443) has weak variability in the Red Sea.
- **Brewin et al. 2013, *RSE* 136:218** [Red Sea]: first MODIS-Aqua vs in-vivo-fluorescence chlorophyll comparison in the Red Sea; standard products broadly comparable to other regions at large scales.
- A machine-learning coastal ensemble (ISPRS J. 2026) reported R²=0.73–0.92 / RMSE≈2.5–2.9 mg/m³ — but for *eutrophic* coastal waters, an inappropriate error scale for oligotrophic Aqaba (whole signal <0.6 µg/L).

**Consequence:** the regional bias is large relative to the interannual signal you would try to forecast. Any Aqaba chlorophyll product must be built on a **regionally re-tuned** algorithm, and its retrieval error bar likely swamps the interannual anomaly.

**Q7 — Which atmospheric-correction / algorithm chain is realistically runnable.** [Red Sea / analogue, documented]
- **Color Index (Hu et al. 2012)** below ~0.2–0.25 mg/m³ is the right retrieval for clear oligotrophic water and the most robust choice; but Red Sea CI variability is weak (Brewin 2015), so expect low signal.
- **Atmospheric correction:** **POLYMER** (Steinmetz & Ramon) is the most defensible single choice for a short build — designed for open/coastal ocean, handles sun-glint (its original purpose), runs on MERIS/OLCI/MSI/MODIS/VIIRS, Python-runnable. **ACOLITE** (RBINS, Python, free) is best for Sentinel-2/3 high-resolution coastal work and easiest to stand up. **C2RCC** (in ESA SNAP, neural-net) is runnable but tuned to Case-2 waters and can misbehave in ultra-clear Case-1 reef water.
- **Realistic short-build chain (OLCI, end to end):** (1) pull L2 OLCI or L1 from Copernicus Data Space; (2) POLYMER or ACOLITE atmospheric correction → Rrs; (3) apply the **Red Sea-tuned** CI/OCx blend (Brewin 2015 coefficients); (4) mask with OLCI flags (land, land-adjacency, glint, cloud) + a manual 1–2 km coastal buffer; (5) compute basin-mean chlorophyll index + valid-pixel count per day; (6) archive. Published error bars specifically for clear shallow reef-adjacent Aqaba water were **not found** — a genuine gap.

### PART 2 — Uncertainty

**Q8 — Uncertainty methods, cost, data need, suitability (satellite-only).** [documented, methodological]

| Method | Compute cost | Min. data need | Suitability (satellite-only) |
|---|---|---|---|
| **Empirical/analogue ensembles** | Low | Moderate history | Good — resample historical analogues by season/mixing state |
| **Quantile regression / CQR** | Low | Moderate | Good — cheap conditional intervals on a point predictor |
| **Conformal prediction (split/adaptive)** | Very low | A calibration set | **Best fit** — distribution-free, finite-sample coverage, wraps any point model (Angelopoulos & Bates 2023; Romano et al. 2019 CQR; Gibbs & Candès 2021 ACI) |
| **Bayesian state-space / EnKF** | Medium | Time series + obs error | Strong — the FLARE approach; natural for a 1-D mixed-layer model with DA |
| **Deep ensembles / MC dropout** | High | Large training set | Poor here — data-hungry; you lack enough independent data |

**Recommendation:** conformal / conformalized-quantile-regression for a statistical product, and an ensemble Kalman filter for a 1-D mixed-layer physical product. Both lightweight and defensible.

**Q9 — Dominant uncertainty source.** [analogue, documented]
For a satellite-driven Aqaba product the dominant sources, in order, are likely: **(1) retrieval error** (regional CDOM bias + tiny signal + few valid pixels), then **(2) driver-forecast error** (S2S heat-flux/wind error propagating into the mixing forecast). Published partitioning support: the equatorial-Pacific chlorophyll forecast (PMC5747543) and the global seasonal forecast (rs13061051) both find that **driver/forcing error and inherent satellite biases (clouds, aerosols, high solar zenith)** are the leading skill limiters; FLARE's partitioning (Thomas et al. 2020; Woelmer et al. 2022) finds driver and process uncertainty dominate at longer horizons. For Aqaba the retrieval-error term is unusually large because the interannual signal is so small — an explicit Aqaba partitioning study was **not found**.

**Q10 — Probabilistic evaluation metrics + Python path.** [documented]
- **CRPS** (primary), **Ignorance/logarithmic score**, **reliability diagrams**, **PIT histograms** (calibration), plus **CRPS skill score** vs each null. Standard references: Gneiting & Raftery 2007 (JASA, proper scoring rules); Hersbach 2000 (CRPS for ensembles); Dietze 2017 (*Ecological Forecasting*, uncertainty partitioning).
- **Python:** `scoringrules` or `properscoring` (CRPS, log score); `xskillscore` (xarray-native CRPS, integrates with satellite netCDF); PIT/reliability via `scipy.stats` + `matplotlib`; conformal via `MAPIE` or `crepes`. Minimal path: build a daily basin-mean chlorophyll series → fit climatology + damped-persistence nulls → generate CQR/conformal intervals → score with `xskillscore.crps_ensemble` and plot PIT.

**Q11 — Is data assimilation meaningful when the only obs stream is the forecast variable?** [documented]
Assimilating satellite ocean colour into biogeochemical models is standard (CMEMS MedBFM 3DVAR-BIO assimilates surface chlorophyll; Arteaga et al. 2024 assimilate ocean colour and validate against BGC-Argo). But CMEMS shows the value comes precisely from assimilating **additional independent streams** (BGC-Argo profiles of chlorophyll, nitrate, oxygen) — not from assimilating the same surface variable you forecast. If satellite chlorophyll is your *only* stream, DA mainly re-initializes the state and cannot validate the forecast against reality. **Defensible lighter-weight alternative:** assimilate a *physical* observable independent of the biology — satellite/in-situ **SST and the NMP CTD mixed-layer depth** — into a 1-D mixed-layer model, and treat chlorophyll as a diagnostic. This breaks the circularity because SST/MLD are independent of the ocean-colour retrieval.

**Q12 — Is there enough independent ground truth to break the loop? NO (with numbers).** [Aqaba-specific, documented]
The only routine independent stream is **NMP Station A**, sampled **monthly** since 2003 → ~12 chlorophyll matchups/year, ~240 over the record, at a **single point (29°28′N, 34°55′E)**, by **fluorometry (not HPLC)**, in the **0–10 m** layer. The COPEPOD mirror of the biogeochemical subset spans only 2003–2012. Against a weekly per-pixel forecast, ~12 point-matchups/year is **two orders of magnitude too sparse** to validate spatial forecast skill; it can only validate a basin-mean seasonal climatology. **Therefore the train-on-satellite / validate-on-satellite loop cannot be broken for a per-pixel chlorophyll forecast** — a decisive strike against the chlorophyll product. (It *is* adequate to validate a mixed-layer-depth product, because the CTD casts directly measure MLD.)

### PART 3 — The Israel NMP dataset, made actionable

**Q13 — Variables, depths, station, cadence, coverage, gaps.** [Aqaba-specific, documented]
- **Station A:** 29°28′N, 34°55′E (per Sengupta et al. 2024; treat exact minutes with mild caution — the same paper contains a lat/lon transposition for the IUI dock), water depth ~700 m; NOAA COPEPOD/IGMETS host it as station **il-10101**.
- **Variables:** full-depth CTD (temperature, conductivity/salinity, PAR, in-vivo fluorescence) to ~700–750 m; discrete 0–10 m water chemistry/biology: temperature, salinity, oxygen (µM), pH, alkalinity, NH₄, NO₂, NO₃, SiO₄, PO₄, chlorophyll-a (µg/L), phaeophytin, POC.
- **Cadence:** **monthly** CTD casts (≈1/month); the IUI meteorological array is continuous (10-min).
- **Coverage:** oceanographic series ~2003–present (CTD analysed 2003–2022; biogeochemical COPEPOD subset 2003–2012); meteorology from Sept 2006. Gaps not individually enumerated; the COPEPOD data-review flags nutrient completeness (e.g. NO₃ present in ~94% of records, NH₄ fewer).

**Q14 — Fluorometric or HPLC? At what depths? Relation to satellite.** [Aqaba-specific, documented + inferred]
Discrete chlorophyll-a is measured by **extraction fluorometry** (inferred with high confidence from the paired chlorophyll-a + phaeophytin columns — the signature of the Holm-Hansen acetone-extraction method) in the **0–10 m** layer; full-column **in-vivo fluorescence** on the CTD. **No evidence of routine HPLC** was found. Relation to satellite: a satellite senses a weighted average over the first optical depth (~1/Kd; with Kd(PAR)≈0.04–0.065 m⁻¹, roughly the upper ~15–25 m). The NMP 0–10 m extracted value is therefore a reasonable — if not perfect — match to the satellite's sensed layer, favourable for matchups; but the summer **deep chlorophyll maximum at ~80 m** (Stambler 2006) is invisible to the satellite entirely.

**Q15 — Formats, download, licence, mirroring.** [Aqaba-specific, documented]
- **Formats:** `.asc` / `.cmv` (comma-delimited text, Excel-openable). **Manual web download only; no API.** CTD: `meteo-tech.co.il/EilatYam_data/ey_ctd_data_download.asp`; meteorology: `meteo-tech.co.il/eilat-yam/eilat_en.asp`; portal `iui-eilat.huji.ac.il` (blocks automated fetching). Coastal met data "free and available for public use"; open-water buoy "restricted to registered users."
- **Licence:** no formal CC licence; terms: "please acknowledge the program; if you make use of the data in scientific work, please cite the NMP... and refer to this website." Citation string: *Shaked, Y. & Genin, A. Israel National Monitoring Program at the Gulf of Eilat, Scientific Report [year]. Interuniversity Institute for Marine Sciences (IUI) Eilat.*
- **Mirroring:** NOAA COPEPOD/IGMETS (il-10101) is a genuine third-party mirror of the surface subset (2003–2012); IOLR/ISRAMAR is referenced as the national marine data centre but a live NMP download mirror there was **not confirmed**.

**Q16 — Studies using NMP for satellite validation + community matchup protocol.** [Red Sea / methodological]
NMP Station A data are heavily used for hydrography (Sengupta et al. 2024; the tidal/mixing literature). A paper using **NMP Station A discrete chlorophyll specifically as satellite matchups with a stated protocol was not found.** Red Sea satellite-chlorophyll validation (Brewin 2013/2015; Labiosa 2003; Iluz et al. 2003) relies on in-vivo fluorescence transects, Tara Oceans, or other in-situ, not the NMP monthly bottle chlorophyll. **Community-standard ocean-colour matchup protocol** (Bailey & Werdell 2006; OC-CCI/SeaBASS convention): time window ±3 h (up to ±12 h in data-poor regions); a **3×3 or 5×5 pixel box** centred on the station; require ≥50% valid (unflagged) pixels; coefficient of variation across the box <0.15–0.5 for homogeneity; use the filtered mean; standard L2 flags (land, cloud, glint, high sensor/solar zenith, stray light, atmospheric-correction failure).

**Q17 — Jordan's Station A: obtainable? Published? YES-published / NO-public.** [Aqaba-specific, documented]
The Jordanian **Marine Science Station (MSS) Aqaba** equivalent is **not publicly downloadable** — access is institutional/restricted, with no open portal comparable to the Israeli NMP. It **has been used in peer-reviewed work**: Badran & Foster 1998 (*Aquatic Ecosystem Health & Management* 1:75, 14-month weekly monitoring of T, DO, ammonia, nitrate, nitrite, phosphate, silicate, chlorophyll-a); Manasrah et al. (monthly monitoring since Jan 1999 at six coastal + one offshore station); a 2020 *Environmental Monitoring & Assessment* deep-profile study (2013–2015, 400 m column). A 2026 *Frontiers in Marine Science* Jordanian study explicitly notes that "discrete chlorophyll a measurements obtained by extracted fluorometry or HPLC were not available for calibration" — direct evidence that even Jordanian-side researchers find extracted chlorophyll not readily available. **Verdict: yes it exists and has been published by MSS-affiliated authors; no, it is not obtainable as an open dataset on defined terms.**

### PART 4 — The operational loop

**Q18 — NRT vs science-quality latency (a hard filter).** [documented]

| Product | NRT latency | Science-quality latency | Forecast-usable? |
|---|---|---|---|
| MODIS-Aqua / VIIRS ocean colour (OB.DAAC NRT/LANCE) | ~3 hours (quicklook) | reprocessed, weeks–months | Yes (NRT) |
| Sentinel-3 OLCI (Copernicus Data Space, NRT) | <3 h (NRT) / ~1 day | ~1 month (NTC) | Yes (NRT/NTC) |
| Sentinel-2 MSI | ~a few hours–1 day | — | Yes but 5-day revisit |
| PACE OCI NRT (LANCE) | quicklook, hours | full reprocessing (V3.1) | Yes (NRT since Jul 2025) |
| CMEMS ocean-colour L3/L4 | ~1 day NRT | multi-year REP | Yes |
| **ERA5** | **~5 days (ERA5T), months (final)** | reanalysis | **NO — training only** |
| S2S atmospheric forecasts (ECMWF/CDS) | 48 h–1 week delay | reforecast (no delay) | Marginal (research licence) |

**Consequence:** ERA5 is reanalysis and is **training-only** — it cannot drive an operational forecast. Any product used in the live cycle must be an NRT stream (OLCI NRT, VIIRS/MODIS NRT, PACE NRT) or an actual forecast (S2S, GFS, CMEMS forecast).

**Q19 — Forecast drivers vs reanalysis; does anything resolve the basin?** [documented]

| Product | Resolution | Members | Lead | Latency | Licence/cost |
|---|---|---|---|---|---|
| **GFS** (NOAA) | ~13–25 km | deterministic (GEFS 31 mbrs) | 16 days | ~4–6 h | Free/public |
| **ECMWF HRES** | ~9 km | deterministic | 10 days | operational (paid) or CDS | Paid / restricted |
| **ECMWF ENS** | ~18 km | 51 | 15 days | operational | Paid / restricted |
| **ECMWF S2S / extended** | ~36 km (Tco319) | 51 (100 reforecast) | 46 days | 48 h–1 wk delay | CC-BY / CC-BY-NC (research) |
| **CFSv2** (NOAA) | ~0.5° (~55 km) | 4/day → 16–28/wk | 9 months | ~1 day | Free/public |
| **CMEMS forecasts** (phys/BGC) | ~4 km (Med); Red Sea via KAUST | ensemble varies | up to 10 days | ~1 day | Free (Copernicus) — Med domain only |

**Nothing off-the-shelf resolves a 5–25 km basin.** Even the finest global forecast (~9 km HRES) barely spans the basin width with 1–2 grid cells; S2S (~36 km) treats the whole Gulf as sub-grid. **Downscaling is required** — either statistical (regress basin heat loss on S2S large-scale fields, legitimate because "the primary source of predictability in S2S forecasts originates from large-scale weather patterns") or dynamical (the KAUST **Red Sea Modelling and Forecasting System**, Hoteit group / iReds, runs 4-km-to-100-m nested configurations with ensemble DA — the only system that actually resolves the Gulf, but not a self-hostable product). For SST specifically, GHRSST/OSTIA and NOAA CoralTemp 5 km are usable.

**Q20 — What an automated weekly forecast actually requires + reference architectures + what breaks.** [documented]
Requirements: (1) **scheduled ingest** (cron/Airflow/GitHub Actions) of NRT ocean colour + S2S/GFS drivers; (2) **automated QA/QC** and flag masking; (3) **missing-data handling** — given Q5, most days will have partial or no valid pixels, so the pipeline must gap-fill (climatology fallback, damped persistence) rather than crash; (4) **model run** (ensemble); (5) **archiving every forecast** with its issue date so skill can be scored retrospectively (non-negotiable — you cannot claim skill you didn't archive); (6) **reruns** on late-arriving data; (7) **alerting**.
Reference architectures: **FLARE** (Forecasting Lake And Reservoir Ecosystems; open-source R, GLM 1-D model, EnKF data assimilation, 1–35 day horizon, Docker containers + OpenWhisk event triggers + S3 state + Git for time series, "no human-in-the-loop") is the closest transferable blueprint; **NOAA Coral Reef Watch** (operational CFSv2-based probabilistic outlook, 0.5°, weeks 2–20); **CMEMS MedBFM** (operational cron'd DA + forecast); **Pangeo** (xarray/Zarr/Dask on cloud) for the data layer. **What typically breaks** (per Carey 2025's cyberinfrastructure challenge and FLARE experience): upstream product outages / format changes; late or missing satellite days; silent flag-criteria changes; credential/token expiry on data portals; storage of the growing forecast archive; and the "unattended every cycle" requirement failing the first time a human is needed.

**Q21 — Realistic monthly cloud cost + free alternatives.** [inferred / documented]
A single weekly basin-mean pipeline (tens of MB/day of subsetted OLCI + a lightweight model) is small: on commercial cloud, a small always-on VM + object storage is roughly the low tens of USD/month; even a modest GPU touch for ML retraining is low hundreds/month. **Free/subsidised alternatives that make cost ≈ €0:** **Copernicus Data Space Ecosystem** (free OLCI/MSI access + hosted Jupyter + openEO processing), **NASA Earthdata Cloud / LANCE** (free NRT PACE/MODIS/VIIRS), **Google Earth Engine** (free for research/non-commercial; MODIS/VIIRS/S2/S3 hosted), and academic HPC/research allocations (via a Jordanian university or KAUST collaboration). **Recommendation: run entirely inside Copernicus Data Space + Earthdata Cloud + GEE and pay effectively nothing.**

### PART 5 — From six products to one

**Q22 — Decision inventory** (the "nothing" rows are the point). [Aqaba-specific / inferred]

| Actor | What they decide | Cadence | Info used today | Written threshold/reg | What they'd do differently given a forecast |
|---|---|---|---|---|---|
| **ASEZA / Aqaba Marine Reserve** | Reserve management, water-quality compliance | Annual/ongoing | Periodic monitoring, spot sampling | ASEZA marine water-quality by-laws; IUCN Green List | Little for chlorophyll; **would act on a bleaching (DHW) outlook** — issue advisories, prioritise surveys |
| **AAWDC concessionaire (NCPC/Meridiam-Suez) + regulator** | Brine discharge ops, monitoring compliance | Continuous / reporting cycle | ESIA baseline + committed monitoring | IFC PS, ESIA marine monitoring plan (IFC ESRS #47924) | **Would act on a brine-plume excursion forecast** — modulate discharge, pre-position sampling; chlorophyll forecast: nothing |
| **37 dive centres** | Daily dive site selection, guest comms | Daily | Visual water clarity, weather | Green Fins / Blue Flag evidence | Chlorophyll forecast: **nothing** (clarity varies little). Bleaching alert: some value for guest messaging |
| **Fisheries** | Effort allocation | Seasonal | Local knowledge | National fisheries rules | Chlorophyll forecast: **nothing** at this scale/oligotrophy |
| **ADC / Port** | Operations, dredging windows | Ongoing | Weather, ops schedule | Port EIA | Chlorophyll forecast: **nothing**; turbidity/plume nowcast: minor |
| **PERSGA** | Regional coordination, reporting | Periodic | Member-state reports | Regional MoUs | Value in a **regional monitoring/MRV** product, not a forecast |
| **Red Sea Global / NEOM** | Development/EIA compliance (Saudi coast) | Ongoing | Own monitoring, KAUST | Saudi EIA | Chlorophyll forecast: **nothing** directly; heat-stress/MRV: some |

**The honest reading:** most rows are "nothing" for a chlorophyll forecast. The rows with a real lever are **coral heat-stress (DHW)** and **brine-plume excursion** — plus a cross-cutting **MRV/monitoring** need driven by regulation.

**Q23 — Carey's lever test per candidate target.** [Aqaba-specific / analogue]

| Target | Preemptive action exists? | Who acts | Action cost | False-alarm vs missed-event cost | Worthwhile lead time |
|---|---|---|---|---|---|
| **Low-chlorophyll anomaly** | **No** | — | — | — | **No product justified** |
| **HAB** | Rarely relevant (oligotrophic; blooms are non-toxic pico/diatom) | ASEZA | Low | Low/low | Marginal |
| **Coral bleaching / DHW** | **Yes** — advisories, survey mobilisation, restoration triage, stressor reduction | ASEZA, reserve, dive/restoration NGOs | Low–moderate | False alarm: wasted survey effort (low); missed: unmonitored mortality (high) | **4–16 weeks (already provided by NOAA CRW)** |
| **Brine-plume excursion** | **Yes** — modulate/curtail discharge, dilution, targeted sampling | AAWDC operator + regulator | Moderate | False alarm: unnecessary curtailment cost; missed: reef exposure + compliance breach (high) | Days–2 weeks |
| **Hypoxia (deep water)** | Monitoring/reporting only | NMP/ASEZA | Low | Low | Seasonal |
| **Post-Diadema algal phase shift** | Herbivore management, restoration | Reserve/research | Moderate | Slow-onset; forecast not the bottleneck | Months (monitoring, not forecast) |

**Q24 — Regulatory hooks (where recurring revenue lives).** [Aqaba-specific, documented]
- **AAWDC ESIA (IFC ESRS #47924):** the Aqaba-Amman Water Desalination & Conveyance project is a 30-year DBFOMT concession (signed Jan 2025; total cost ~US$6 billion) — a PPP with equity split **Meridiam (90%) / Suez (10%)**; IFC is "considering an A loan of up to US$375 million," with lenders including EBRD, IFC, EIB, DFC, PROPARCO and GCF. It is designed for **300 MCM/yr** (250 to Amman, 50 to Aqaba), to meet ~40% of Jordan's municipal water supply by 2040, with construction from Q2 2026 and operations targeted for 2030. Critically, "operation of the desalination plant will generate approximately **400 million m³ of brine per year**," with discharge controls detailed in a dredging management plan and an environmental monitoring plan (ESAP #4), and brine discharge to the Gulf of Aqaba flagged as a key marine-ecosystem risk. **This is a legally-committed, lender-supervised, recurring marine-monitoring obligation** — the exact anchor for a paid MRV dashboard. (Parameter-level committed stations/frequency/reporting line should be extracted from the disclosed ESIA monitoring plan; the high-level obligation is documented, the parameter-level table was not fully extracted here.)
- **ASEZA marine water-quality standards & monitoring by-laws:** exist and govern reserve compliance (parameter-level thresholds not extracted here).
- **IUCN Green List:** the Aqaba Marine Reserve carries monitoring obligations tied to Green List status.
- **Blue Flag / Green Fins:** require documented water-quality / environmental-practice evidence from beaches and the 37 dive operators respectively.
**What must be measured, how often, to whom:** brine/marine parameters per the AAWDC ESIA → concessionaire → lenders (IFC/EBRD) + ASEZA; reserve water-quality per ASEZA by-laws → ASEZA/IUCN; bathing-water/dive evidence per Blue Flag/Green Fins → certification bodies. **A dashboard that ingests these streams and produces audit-ready reports is a recurring-revenue product; a chlorophyll forecast is not.**

**Q25 — How operational services present uncertainty to managers; documented misinterpretations; elicitation protocol.** [documented]
- **NOAA Coral Reef Watch** uses discrete **Alert tiers** (Watch → Warning → Alert Levels 1–5) with DHW thresholds: per the CRW 5 km DHW Product v3.1, "a DHW value of 4 °C-weeks indicates a risk of bleaching; at 8 °C-weeks, reef-wide bleaching with mortality among heat-sensitive corals is likely; if the DHW reaches 12 °C-weeks, multi-species mortality becomes likely" (≥16 °C-weeks = >50% mortality; ≥20 = >80%). Its 4-month Outlook is **probabilistic** (60%/90% probability maps). **NOAA HAB bulletins** use categorical risk + plain-language narrative. **CMEMS/FLARE** use ensemble spread / fan charts.
- **Documented misinterpretation:** Carey 2025 and the forecast-communication literature it cites (Gerst et al. 2020; Kamal et al. 2021) note that "best practices for developing useful forecast output are unknown" and that even weather-forecast uncertainty visualisations are widely misread — spaghetti/fan charts and probability-of-exceedance are frequently misinterpreted by non-technical users; discrete tiers are more robustly understood but hide magnitude.
- **Manager elicitation protocol (days, not months) for ASEZA:** (1) a 2-hour structured workshop; (2) present 3 mock products (a DHW alert tier, a bloom-onset probability, a brine-excursion flag) as concrete example bulletins; (3) for each, ask "what decision would you take, at what probability threshold, and what is the cost of acting when you shouldn't have vs. not acting when you should"; (4) elicit the **decision threshold** and preferred representation (tier vs. probability vs. number); (5) codify into an alert rubric. This is a direct application of Carey's lever test and takes ~2 days to run and write up.

**Q26 — Commit: ONE product first, with reasoning + 48-hour hackathon scope.**
**Build first: a "Gulf of Aqaba Reef Stress & Mixing Outlook" — a two-panel weekly bulletin combining (a) a localized coral heat-stress (DHW) nowcast+outlook and (b) a winter deep-mixing / bloom-onset outlook — with explicit uncertainty and a monitoring/MRV back-end.** Reasoning: it targets the two candidate targets that pass the lever test (heat stress, mixing/bloom-onset), it forecasts quantities that are *actually* forecastable (heat accumulation and mixing physics, not oligotrophic biomass), it can be validated against the NMP CTD (MLD) and CoralTemp (DHW) — breaking the circular loop — and it plugs directly into the AAWDC/ASEZA/IUCN regulatory reporting that pays.
**48-hour hackathon scope (defensible slice):**
- **Build:** (1) ingest NOAA CoralTemp 5 km SST + DHW for a Gulf-of-Aqaba virtual station → compute current DHW and alert tier; (2) ingest ERA5/NRT surface fluxes → compute cumulative autumn/winter heat loss vs the climatological threshold that historically preceded the 2007/2008/2012/2022 mixing events → a simple bloom-onset probability; (3) generate conformal/quantile uncertainty intervals around a climatology + damped-persistence baseline for basin-mean OLCI chlorophyll, scored with CRPS against the null — *explicitly to demonstrate that the model does not beat climatology* (honesty as a feature); (4) a one-page bulletin with alert tiers.
- **Fake/stub/exclude:** stub the automated scheduler (run manually); use ERA5 reanalysis as a driver stand-in (flag it as training-only, not operational); exclude any per-pixel spatial chlorophyll forecast; exclude live AAWDC data (use the ESIA parameter list as a mock schema); exclude the KAUST dynamical model; hard-code the mixing threshold from the four historical events rather than retraining.

---

## Recommendations

1. **Do not build a chlorophyll forecast.** State this to stakeholders plainly and show the climatology/lever/pixel reasoning. Reframe the mission as "reef-stress and mixing intelligence + regulatory MRV," not "phytoplankton forecasting."
2. **Stage 1 (0–3 months): Monitoring/MRV dashboard.** Ingest NMP Station A (manual `.asc`/`.cmv`), NOAA CoralTemp/DHW, and OLCI basin-mean chlorophyll index; produce ASEZA/IUCN/AAWDC-ready reports. Buildable now, needs no forecast skill, and is the revenue anchor.
3. **Stage 2 (3–9 months): Mixing / bloom-onset outlook.** A 1-D mixed-layer model forced by S2S/GFS surface fluxes, EnKF-assimilating SST and NMP MLD, validated against CTD casts. Report probability of a deep-mixing winter with CRPS-scored uncertainty vs damped persistence.
4. **Stage 3 (opportunistic): Localized DHW outlook** — statistically downscale NOAA CRW's CFSv2 outlook to the basin; wrap in local alert tiers co-designed with ASEZA via the elicitation protocol.
5. **Governance:** archive every forecast at issue time; publish skill scores openly against the nulls; never claim skill you haven't scored against climatology and damped persistence.

**Benchmarks that would change these recommendations:**
- If a **BGC-Argo float or an autonomous glider** were deployed in the Gulf (independent daily profiles), the validation loop could be broken → revisit a chlorophyll product.
- If the **KAUST Red Sea forecasting system** exposed a public Gulf-of-Aqaba biogeochemical forecast API, wrap it rather than build.
- If a retrospective test showed a downscaled model beating **both climatology and damped persistence in CRPS at 1–4 weeks** over ≥3 seasons, promote the mixing product to a genuine forecast.
- If PACE OCI hyperspectral retrievals demonstrably resolve phytoplankton functional types over the basin with usable daily pixels, reassess.

## Caveats

- The variance-partition percentage for Aqaba chlorophyll is **not published**; the "climatology dominates" conclusion is inferred (strongly) from the qualitative in-situ record, not a computed R². [inferred]
- The pixel-yield table is a transparent **[inferred]** construction from documented inputs (basin geometry, cloud climatology, adjacency distances, glint geometry), not a measured pixel census; treat the numbers as order-of-magnitude.
- Station A's exact longitude and the AAWDC ESIA parameter-level monitoring schedule were **not fully verified** from primary sources and should be confirmed against the NMP portal and the disclosed ESIA before operational use. [not found at parameter level]
- No Aqaba-specific satellite-vs-in-situ chlorophyll matchup statistics were found; regional (Red Sea) analogues are used and flagged. [Red Sea]
- S2S and ECMWF products carry research/non-commercial licence and delay constraints that may restrict a commercial operational service; confirm licensing before productizing.
- Some AAWDC figures (e.g. ~US$6 billion total cost, 2030 operations date) come from lender/project disclosures and may shift as the project proceeds through financial close and construction. [documented, subject to revision]
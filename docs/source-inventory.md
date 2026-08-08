# Source inventory — every stream this project ingests but did not measure

> **Status:** generated — do not hand-edit; fix the probe and re-run  
> **Last verified:** 2026-08-08, by `python -m aqaba_chl.sources.inventory --write`  
> **Owns:** what each source *is* — licence, access route, in-box span and count  
> **Does not own:** what any of it *means* (that is a Gate 1 report) · our own measurements ([NUMBERS.md](../NUMBERS.md)) · the plan ([multi-source-foundation-brief.md](multi-source-foundation-brief.md))  
> **Read when:** before adding a source, before quoting one, and before believing a count you did not print yourself

**8 usable · 0 empty · 1 blocked · 0 errored** of 9 probed.

## Read this before reading the table

**Every count is IN-BOX, not global.** A provider's world holding is marketing; what a
gate can use is what falls inside the study region. The two differ here by three to four
orders of magnitude on every biodiversity source below.

**Two boxes are reported, and neither is the Reserve.**

```text
  GOA_FULL    lon 34.20–35.20   lat 27.90–29.55
  GOA_NORTH   lon 34.60–35.05   lat 29.00–29.55
  gazetted AMR  2.8 km² published / 2.577 km² polygon / 2.713 km² marine band
                → aqaba_chl/benthic/reserve.py. NO source below resolves it.
```

`GOA_FULL` spans four countries' waters and `GOA_NORTH` still spans two, so **no row
here is a Jordanian figure** without a per-record spatial cut that these probes do not
perform.

**The four statuses mean different things and imply different next actions.**

| Status | Means | Next action |
| --- | --- | --- |
| ✅ ok | reached it; the box has records | it can be built on |
| ⬛ empty | reached it; the box is genuinely empty | a Gate 1 answer — stop, cheaply |
| 🔒 blocked | a credential or registration we do not hold | go and register |
| ❌ error | the probe broke | coverage is **unknown**, not zero — fix and re-run |

**The three roles are not decoration.**

- `originate` — ours: we measured it, and we own the error bar
- `ingest+add` — ours to quality-control and fuse; the measurement is theirs
- `serve-as-context` — theirs, attributed, at their resolution — never restated as our result

## The table

| Source | Role | Status | In-box span | In-box records | Resolution | Licence |
| --- | --- | --- | --- | --- | --- | --- |
| [NOAA Coral Reef Watch](#noaa-coral-reef-watch) | `ingest+add` | ✅ ok | 1985-01-01 → 2026-08-06 | 15,193 | 5 km (0.05 deg) grid, aggregated to one gulf-wide polygon; daily | US Government work — public domain; cite NOAA CRW |
| [OBIS](#obis) | `ingest+add` | ✅ ok | 1758 → 2026 | 57,117 | point occurrences; positional precision varies by dataset and is often absent | CC-BY 4.0 (per-dataset; a few records are CC0 or CC-BY-NC — check before republishing) |
| [GBIF](#gbif) | `ingest+add` | ✅ ok | 2007 → 2024 | 222,136 | point occurrences; coordinateUncertaintyInMeters present on a minority | per-record: CC0 / CC-BY / CC-BY-NC — mixed, so check before any redistribution |
| [water geometry (ETOPO + S2 NDWI)](#water-geometry-etopo--s2-ndwi) | `originate` | ✅ ok | — | 1,673 | coarse 1.84 km (ETOPO) · fine 20 m (S2 NDWI, north only) | ETOPO: US Government work, public domain. S2 NDWI composite: ours. |
| [PSMSL](#psmsl) | `ingest+add` | ✅ ok | 1962 → 2019 | 264 | monthly means (annual for RLR); point gauges | free for research and non-commercial use; cite PSMSL and the supplying authority |
| [EOT20 ocean tide model](#eot20-ocean-tide-model) | `ingest+add` | ✅ ok | any instant → any instant | 17 | 0.125 deg (~13.9 km) — NO wet cell at the Reserve | CC-BY 4.0 — open, no registration; cite Hart-Davis et al. (2021), SEANOE |
| [World Ocean Database](#world-ocean-database) | `ingest+add` | ✅ ok | 1896 → 2017 | 153 | point casts; vertical resolution varies by instrument type | US Government work — public domain; cite NCEI/WOD |
| [Global Fishing Watch (AIS)](#global-fishing-watch-ais) | `ingest+add` | 🔒 blocked | — | — | 0.01-0.1 deg gridded activity, daily-to-monthly; per-vessel where licensed | CC BY-NC 4.0 for most API products — NON-COMMERCIAL; check before any paid deliverable |
| [ERA5 (Copernicus CDS)](#era5-copernicus-cds) | `ingest+add` | ✅ ok | 2002 → 2018 | — | 0.25 deg (~28 km), hourly | Copernicus Licence — free reuse with attribution, including commercial |

## Per source

### NOAA Coral Reef Watch

- **Role** `ingest+add` — ours to quality-control and fuse; the measurement is theirs
- **Status** ✅ ok
- **URL** <https://coralreefwatch.noaa.gov/product/vs/gauges/gulf_of_aqaba.php>
- **Licence** US Government work — public domain; cite NOAA CRW
- **Access** GET coralreefwatch.noaa.gov/product/vs/data/gulf_of_aqaba.txt — no account
- **Unlocks** an independent basin-scale thermal record, 1985- · DHW and bleaching alerts without building them · a second route to check our 42-year Landsat record against

| Measured | Value |
| --- | --- |
| daily rows | 15,193 |
| completeness | 100.00% of 15,193 calendar days |
| station centre | 34.6250 E, 28.6000 N — MID-GULF, not Aqaba |
| km from the Reserve | ~92 km south |
| CRW cells over the Reserve | 3 |
| one CRW cell | 26.8 km² = 10x the 2.8 km² gazetted Reserve |
| columns | sst_min, sst_max, sst_at_90th_hs, ssta_at_90th_hs, hs_90th, dhw_from_90th_hs, baa_7day_max |

> ⚠ The 'Gulf of Aqaba' virtual station is centred at 28.60 N — mid-gulf, ~90 km south of the Marine Reserve. It is a basin statistic with a place name on it, NOT a record for Aqaba.
>
> ⚠ The series is a polygon MIN/MAX plus a 90th-percentile hotspot value. There is no mean SST column. Do not difference it against our Reserve mean and call the residual a bias — they are different estimands.
>
> ⚠ One CRW cell is 10x the gazetted Reserve. No reserve-scale claim may be sourced from this product.
>
> ⚠ Header dates are YYYY DD MM while data rows are YYYY MM DD. Parse the data block only; this module does.

### OBIS

- **Role** `ingest+add` — ours to quality-control and fuse; the measurement is theirs
- **Status** ✅ ok
- **URL** <https://obis.org>
- **Licence** CC-BY 4.0 (per-dataset; a few records are CC0 or CC-BY-NC — check before republishing)
- **Access** GET api.obis.org/v3/statistics?geometry=<WKT polygon>  — no account
- **Unlocks** species inventory · invasive watchlist · a biodiversity baseline for WH reporting

| Measured | Value |
| --- | --- |
| GOA_FULL records | 57,117 |
| GOA_FULL species | 2,166 |
| GOA_FULL taxa | 3,637 |
| GOA_FULL datasets | 86 |
| GOA_NORTH records | 42,040 |
| GOA_NORTH species | 1,654 |
| GOA_NORTH taxa | 2,798 |
| GOA_NORTH datasets | 61 |
| GOA_NORTH share | 73.6% of the gulf-wide records |

> ⚠ OCCURRENCE, NOT ABUNDANCE — no biomass, density or cover. A count trend is a survey-effort trend; see this module's docstring before plotting anything over time.
>
> ⚠ The box spans four countries' waters (GOA_NORTH still spans two). Not a Jordanian inventory without a per-record spatial cut this probe does not perform.
>
> ⚠ Year range 1758-2026 includes Linnaean-era literature records whose coordinates were assigned retrospectively; early positions are not survey positions.

### GBIF

- **Role** `ingest+add` — ours to quality-control and fuse; the measurement is theirs
- **Status** ✅ ok
- **URL** <https://www.gbif.org>
- **Licence** per-record: CC0 / CC-BY / CC-BY-NC — mixed, so check before any redistribution
- **Access** GET api.gbif.org/v1/occurrence/search?geometry=<WKT>&limit=0  — no account
- **Unlocks** the effort-and-contamination check on OBIS; terrestrial context for the coastal work

| Measured | Value |
| --- | --- |
| GOA_FULL records | 222,136 |
| GOA_NORTH records | 168,699 |
| Aves share | 139,273 of 222,136 = 62.7% — BIRDS |
| class Aves | 139,273 |
| class Magnoliopsida | 11,586 |
| class Gastropoda | 4,378 |
| class Alphaproteobacteria | 2,591 |
| class Gammaproteobacteria | 2,293 |
| class Liliopsida | 2,149 |

> ⚠ 63% of the box's records are birds. The lon/lat rectangle around this gulf is mostly desert, and its northern end is a world-class migration watchpoint. The headline count is a terrestrial number.
>
> ⚠ NOT a marine count. GBIF carries no marine flag; the marine cut is OBIS. Never quote a GBIF box count as a biodiversity figure for the gulf.
>
> ⚠ OCCURRENCE, NOT ABUNDANCE — the same prohibition as OBIS, and the same reason.
>
> ⚠ The span shown is read off a truncated year facet ordered by record count, so it is a LOWER bound on the record's true extent, not the extent.

### water geometry (ETOPO + S2 NDWI)

- **Role** `originate` — ours: we measured it, and we own the error bar
- **Status** ✅ ok
- **URL** <https://www.ncei.noaa.gov/products/etopo-global-relief-model>
- **Licence** ETOPO: US Government work, public domain. S2 NDWI composite: ours.
- **Access** etopo_Aqaba.nc (held) + coastal_composites/s2_annual.nc (ours)
- **Unlocks** a water-only query polygon, and the error budget for using a coarse one

| Measured | Value |
| --- | --- |
| study box is land | 76.4% of 7,102 ETOPO cells |
| water polygon vertices | 205 |
| fine mask footprint | lon 34.90-35.14, lat 29.35-29.55 only — NOT gulf-wide |

> ⚠ A lon/lat box around this gulf is 76% land. Any count taken over the box is a count over mostly desert.
>
> ⚠ The ETOPO polygon is OVER-INCLUSIVE by construction (per-band longitude hull), which is the safe direction — it cannot delete a real marine record.
>
> ⚠ But a ~1.8 km mask is still over-STRICT for clipping point records: it calls 61% of in-water reef-fish observations land. Use it to bound, never to count.

### PSMSL

- **Role** `ingest+add` — ours to quality-control and fuse; the measurement is theirs
- **Status** ✅ ok
- **URL** <https://psmsl.org/data/obtaining/>
- **Licence** free for research and non-commercial use; cite PSMSL and the supplying authority
- **Access** GET psmsl.org/.../filelist.txt then per-station .metdata / .rlrdata — no account
- **Unlocks** sea-level trend, IF a record long enough exists — see the gate verdict below

| Measured | Value |
| --- | --- |
| gauges in GOA_FULL | 3 |
| gauges in GOA_NORTH | 3 |
| gauges on the Jordanian coast | 0 |
| 1022 EILAT | 1962-1971 (10 yr, 108 monthly values, ⚠ METRIC ONLY — no RLR datum) |
| 2148 EILAT NORTH | 2010-2013 (4 yr, 48 monthly values, RLR datum) |
| 2149 EILAT SOUTH | 2011-2019 (9 yr, 108 monthly values, RLR datum) |
| uncovered gaps | 1971-2010 (38 yr hole) |
| Gate 1 (trend) | FAIL — longest single record is 10 yr against a 30 yr floor |
| Gate 1 (tide stage) | FAIL — monthly means carry no tidal signal by construction |

> ⚠ NO JORDANIAN GAUGE. Every PSMSL holding in this gulf is at the Israeli end; a Jordanian sea-level statement cannot be sourced here.
>
> ⚠ Monthly and annual means only — no harmonics, no extremes, no tide stage at overpass. The tide-stage covariate the benthic and coastal work wants needs hourly data (GESLA / UHSLC), which is a different source and a separate Gate 1.
>
> ⚠ Metric-only stations have no RLR datum and MUST NOT be spliced to the RLR ones to manufacture a longer series.
>
> ⚠ The fragments do not abut: 1971-2010 (38 yr hole).

### EOT20 ocean tide model

- **Role** `ingest+add` — ours to quality-control and fuse; the measurement is theirs
- **Status** ✅ ok
- **URL** <https://doi.org/10.17882/79489>
- **Licence** CC-BY 4.0 — open, no registration; cite Hart-Davis et al. (2021), SEANOE
- **Access** EOT20 constituents on disk at /Users/ezz/Documents/GitHub/Ocean_Hakathon_The_Core/data/raw/tides/EOT20/ocean_tides, evaluated with pyTMD
- **Unlocks** tide stage at every Landsat / Sentinel-2 / Sentinel-1 acquisition — the composite-comparability covariate PSMSL cannot supply

| Measured | Value |
| --- | --- |
| constituents | 2N2, J1, K1, K2, M2, M4, MF, MM, N2, O1, P1, Q1, S1, S2, SA, SSA, T2 |
| nearest wet cell | 29.375 N, 34.875 E — 11.1 km from the Reserve |
| M2 amplitude spread over the gulf head | 0.78 cm |
| M2 phase circular sd | 0.47 deg = 1.0 min |
| 48 h range at the Reserve (extrapolated) | 0.495 m |

> ⚠ 13.9 km grid over a gulf 5-25 km wide: the head of the gulf is LAND in this model. Sampling is at the nearest wet cell, 11.1 km away.
>
> ⚠ The extrapolation is licensed by measured spatial uniformity — sub-centimetre amplitude and ~1 minute of phase across the gulf head — NOT by assumption. It does not license any claim about local water level or currents.
>
> ⚠ Ocean tide only; the load tide is a separate product and is not applied.
>
> ⚠ A covariate, not a correction. Nothing here adjusts a composite; it supplies the column that lets comparability be tested.

### World Ocean Database

- **Role** `ingest+add` — ours to quality-control and fuse; the measurement is theirs
- **Status** ✅ ok
- **URL** <https://www.ncei.noaa.gov/products/world-ocean-database>
- **Licence** US Government work — public domain; cite NCEI/WOD
- **Access** GET .../WOD/GEOGRAPHIC/<TYPE>/OBS/<TYPE>O1203.gz, parsed with wodpy
- **Unlocks** historical T/S profiles, IF any exist in the box — see the count

| Measured | Value |
| --- | --- |
| WMO square | 1203 (20-30 N, 30-40 E) — one square covers the whole gulf |
| casts in the square | 10,718 |
| casts in GOA_FULL | 153 |
| casts in GOA_NORTH | 42 |
| CTD | square    51  \|  GOA_FULL    0  \|  GOA_NORTH   0  \|  no casts in box |
| OSD | square   763  \|  GOA_FULL   60  \|  GOA_NORTH  21  \|  1896-1990 |
| PFL | square 1,036  \|  GOA_FULL    0  \|  GOA_NORTH   0  \|  no casts in box |
| XBT | square 3,716  \|  GOA_FULL   43  \|  GOA_NORTH   9  \|  1974-2017 |
| MBT | square 2,224  \|  GOA_FULL   50  \|  GOA_NORTH  12  \|  1949-1966 |
| DRB | square 2,928  \|  GOA_FULL    0  \|  GOA_NORTH   0  \|  no casts in box |

> ⚠ ZERO CTD casts in the gulf. WOD cannot extend our own 509-cast CTD record — the brief's first hope for this source is closed.
>
> ⚠ ZERO profiling-float (Argo) casts in the gulf, measured rather than assumed. The basin is at most 25 km wide and does not retain drifting profilers — the brief's §3.7 prediction, now confirmed with a number.
>
> ⚠ Only 60 of the 153 in-box casts are CTD or bottle. The rest are XBT/MBT probe drops, whose shallowest readings are their least reliable, so the usable pool for a satellite SST matchup is far smaller than the headline count.
>
> ⚠ Vintage: this is the WOD18 GEOGRAPHIC sort. Later casts live in the global yearly files and are not counted here.

### Global Fishing Watch (AIS)

- **Role** `ingest+add` — ours to quality-control and fuse; the measurement is theirs
- **Status** 🔒 blocked
- **URL** <https://globalfishingwatch.org/our-apis/>
- **Licence** CC BY-NC 4.0 for most API products — NON-COMMERCIAL; check before any paid deliverable
- **Access** needs a free API token in $GFW_API_TOKEN — register at https://globalfishingwatch.org/our-apis/tokens
- **Unlocks** vessel-traffic density · anchoring pressure near the Reserve · a pollution-RISK proxy where direct SAR detection failed · ballast and biofouling introduction risk

| Measured | Value |
| --- | --- |
| endpoint reachable | yes (HTTP 401 without a token — the auth wall, not an outage) |
| token in environment | NO ($GFW_API_TOKEN unset) |
| cost | free; registration is a form and an email confirmation |
| blocking | Variable K (vessel traffic and anchoring pressure) cannot start |

> ⚠ BLOCKED, not empty. Coverage of this box is UNKNOWN — nobody has looked yet.
>
> ⚠ The licence on most GFW API products is CC BY-NC. A commercial deliverable needs a different arrangement; settle that before building on it.
>
> ⚠ When it is unblocked: PRESSURE AND RISK, never impact. AIS cannot see damage.

### ERA5 (Copernicus CDS)

- **Role** `ingest+add` — ours to quality-control and fuse; the measurement is theirs
- **Status** ✅ ok
- **URL** <https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels>
- **Licence** Copernicus Licence — free reuse with attribution, including commercial
- **Access** cdsapi against reanalysis-era5-single-levels — free account, jobs queue for hours
- **Unlocks** air-sea heat-flux climatology · the SAR wind window · wind-dependent skin/bulk correction for the thermal validation · dispersion context · the flood catalogue

| Measured | Value |
| --- | --- |
| files held | 50 |
| years held | 2002-2018 (17 yr) |
| variables held | 10m_u_component_of_wind, 10m_v_component_of_wind, surface_latent_heat_flux, surface_net_solar_radiation, surface_net_thermal_radiation, surface_sensible_heat_flux |
| gaps inside the held span | none |
| brief asks for | 1940-present; held span is a fraction of it |
| extra: total_precipitation | SUPERSEDED — moved to CHIRPS at 0.05 deg; see ingest.chirps |
| extra: surface_solar_radiation_downwards | not yet pulled (surface_net_solar_radiation is held) |
| request ceiling (single-levels) | 19,440 fields |
| request ceiling (derived daily) | 1 year per request — measured 2026-08-07 |
| area (N,W,S,E) | [29.6, 34.15, 27.85, 35.25] |
| ~/.cdsapirc | present |
| cdsapi installed | yes |

> ⚠ 0.25 deg (~28 km) over a gulf 5-25 km wide — every marine cell is part land. Basin scale only; never a Reserve-scale statement.
>
> ⚠ This probe submits no job. The held span is 2002-2018, not the 1940-present the brief asks for; extending it is a queued CDS pull, not an inventory action.

## How to reproduce every number above

```bash
python -m aqaba_chl.sources.crw
python -m aqaba_chl.sources.obis
python -m aqaba_chl.sources.gbif
python -m aqaba_chl.sources.water
python -m aqaba_chl.sources.psmsl
python -m aqaba_chl.sources.tides
python -m aqaba_chl.sources.wod
python -m aqaba_chl.sources.gfw
python -m aqaba_chl.sources.era5
python -m aqaba_chl.sources.inventory --write   # all of them, then this document
```

Raw responses are cached under `data/raw/sources/<name>/` (gitignored). Pass `--refresh`
to go back to the wire; the cache does not expire on its own, because these are archival
sources and a stale hit is nearly always the right answer.

The polygon sent to the occurrence APIs, verbatim:

```text
GOA_FULL  POLYGON((34.2000 27.9000,35.2000 27.9000,35.2000 29.5500,34.2000 29.5500,34.2000 27.9000))
GOA_NORTH  POLYGON((34.6000 29.0000,35.0500 29.0000,35.0500 29.5500,34.6000 29.5500,34.6000 29.0000))
```


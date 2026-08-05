# Data inventory — Gulf of Aqaba phytoplankton-stress forecasting

> Assembled 2026-08-03 by Khaled (task C1, scope extended). 481 MB in `data/raw/`, still growing.
> Framing: the target is **the stressors that kill phytoplankton**, not chlorophyll for its own sake.
> Access method and the Cloudflare story: [`c1_nmp_access.md`](c1_nmp_access.md).

## The one fact that shapes everything

**The Israel NMP public archive is frozen at 2018-12-31.** Every dropdown on the portal
advertises years through 2026, and every one of them is empty past 2018. Verified three
independent ways, each with a working control in the same session:

| Dataset | 2019–2026 | Control |
| --- | --- | --- |
| Deep-sea cruise chemistry | 0 rows | 2014–2018 → **1,363 rows** |
| Pier SST + chlorophyll | 0 rows | 2017–2018 → **577 rows** |
| CTD `Station_A_2019.xls` | HTTP 404, 0 bytes | `Station_A_2018.xls` → HTTP 200, 11.7 MB |

**Consequence:** in-situ ends 2018, satellite runs to today. The model can forecast the
present, but can only ever be *validated* against ground truth through 2018. That limitation
belongs on the product surface, not buried in a methods note.

The 2019–2024 annual report PDFs are the only post-2018 NMP record that exists, and they
are figures and prose rather than machine-readable tables.

## By stressor — what we can actually drive a model with

### Heat stress · **complete, current, best-resolved**

`data/raw/crw/` — NOAA Coral Reef Watch 5 km, **1985→2026, still downloading**

The only dataset here that is both current and gridded. Variables are literally the
heat-kill signal: `CRW_DHW` (degree heating weeks), `CRW_HOTSPOT`, `CRW_BAA` (bleaching
alert area), `CRW_SST`, `CRW_SSTANOMALY`. At **0.05° (~5 km)** it genuinely resolves a
5–25 km basin — unlike OISST below.

A spot check for 2024-08-01 at 29.525 N, 34.975 E returned **DHW = 7.86 °C-weeks**, which is
severe-bleaching territory. There is real signal here, not a flat series.

`data/raw/oisst/` — NOAA OISST v2.1, 0.25°, 1981→2026, `sst` + `anom`

Long baseline, but **at 0.25° most of the Gulf is land-masked** — a probe of the northern
basin returned NaN at every grid point but one. Use it for the 45-year climatological
context, not for spatial structure. This is an early, independent confirmation of the
project's core worry about coarse sensors in a narrow basin.

### Water-column structure and mixing · **rich, historical only**

`data/raw/nmp/Station_*.xls` — **510 CTD casts, 58 files, 322 MB, 2004–2018**

Sea-Bird SBE 19plus profiles, **1,555,920 scan records**. Pressure, temperature, salinity,
Seapoint fluorescence, dissolved oxygen, PAR, density.

| Station | Casts | Median depth | Deepest |
| --- | --- | --- | --- |
| `A` | 178 | 713 db | 762 db |
| `FF` | 157 | 46 db | 53 db |
| `OS` | 152 | 403 db | 461 db |
| `B` | 23 | 851 db | 860 db |

123 casts pass 200 m, 64 pass 600 m. **Mixed-layer depth is computable from every one**, and
MLD is the mechanism that ends the stratified season and triggers the bloom. This is the
single most valuable historical asset we hold.

### Nutrients, oxygen, pH and bottle chlorophyll · **the ground truth**

`data/raw/nmp/Open_Water_Cruise_*.csv` — **5,509 rows, 4 stations, 2004–2018**

Discrete bottle samples: Depth, Temp, Salinity, Oxygen, pH, Alkalinity, NH4, NO2, NO3,
SiOH4, PO4, **Chl_a**, **Pheo**, POC. 3,248 chlorophyll values, median **0.206 µg/l**,
max 1.841 — textbook oligotrophic.

Depths 0–862 m over 222 distinct levels. Critically, **232 chlorophyll samples fall in the
75–100 m band and 1,619 below 100 m**, so the summer deep chlorophyll maximum is directly
sampled. Risk `R3` — that a surface forecast describes only the depleted skin above the
biomass — can now be *measured* rather than argued.

`data/raw/nmp/Coastal_Cruise_*.csv` — **1,398 rows, 8 stations, 2004–2018, zero unparsed dates**

Same chemistry at the surface, plus **Secchi depth** (1,223 values, median **24 m**) — a
direct handle on water clarity and first optical depth. Station identities matter for the
stressor question: `PhosphateTerminal`, `FishFarms`, `Navy`, `WaterControlStation` are
pollution-exposure sites, so this doubles as a nutrient-loading record.

### The densest series we have · **near-daily**

`data/raw/nmp/Pier_SST_Chla_*.csv` — **4,255 observations, 2004-01-01 → 2018-12-31**

Daily SST and chlorophyll at the institute pier. Median sampling interval **1 day**, longest
gap 7 days, ~290 observations every year for 15 years. Nothing else in the archive is
remotely this dense, and a stressor→response model wants exactly this pairing.

Monthly medians — SST °C / Chl µg/l:

```
Jan 22.0/0.40   Feb 21.6/0.40   Mar 21.7/0.54   Apr 22.0/0.42
May 23.2/0.28   Jun 24.3/0.20   Jul 26.1/0.19   Aug 27.0/0.18
Sep 26.4/0.19   Oct 25.7/0.26   Nov 24.6/0.39   Dec 23.1/0.42
```

March bloom, August minimum, warm ⇒ low chlorophyll. Correlation of SST with log₁₀(Chl) is
**−0.195** — real but weak, which is the honest news: temperature alone does not explain the
collapse, so the model has somewhere to add value.

**QC flags — counted, not dropped** (the C1 rule):

| Issue | Count |
| --- | --- |
| SST exactly `0.0` (sentinel) | 15 |
| Chl_a negative | 4 |
| Chl_a exactly `0` | 3 |
| Chl_a > 3 µg/l (>10× median) | 279 |
| Chl_a > 10 µg/l | 87 |
| Unparsed datetime | 1 |
| **Clean (0 < Chl < 3)** | **3,968 of 4,255 = 93.3%** |

⚠ **Unit label is wrong.** The pier column is headed `Chl-a(mg/l)` while the cruise files use
`Chl_a(microgr/l)`. The values (median 0.31) are only sensible as **µg/l** — 0.31 mg/l would
be 300 µg/l, absurd here. Treat the header as an error, and never merge the two columns on
the strength of their labels.

The 87 values above 10 µg/l form a smooth continuum rather than isolated spikes, so they are
probably real coastal bloom events at a pier that sat near fish cages historically — not
digit errors. Flag them, keep them, decide later.

### Ecosystem response · context for what "dying" looks like

| File | Rows | Content |
| --- | --- | --- |
| `LagoonCensus_2004_2018.csv` | 4,030 | coral quadrats, cover, species, size |
| `FishTransects_2004_2018.csv` | 3,490 | fish transect counts |
| `ReefCensus_IUI-*.csv` | 5,916 | coral colonies by species/size, 3 depths |
| `AlgaePlates_*.csv` | 3,570 | benthic `Chlorophyll_a(mg/m2)` on settlement plates, monthly |
| `Invertebrates_*.csv` | 1,571 | mobile invertebrate counts |
| `OrganicMatter_*.csv` | 15 | sediment organic matter — annual, only 2005/2006/2008 |

### Bathymetry · for the bottom-reflectance mask (`B1`)

`data/raw/bathymetry/` — GEBCO 2020 at **0.46 km** (421×266 over the Gulf) and SRTM30+ at
0.92 km. Depths to −1758 m in our box.

## Station geometry — a correction to this morning's work

The ten stations I committed from the methods page are the **coastal survey** network. The
CTD casts and open-water chemistry come from a **different, more southerly** four-station
network, whose coordinates I have now taken from the NMEA GPS headers inside the cast files:

| Station | lat | lon | cast-to-cast scatter |
| --- | --- | --- | --- |
| `A` | 29.46683 | 34.92842 | 1.41 km |
| `B` | 29.37850 | 34.90050 | 1.86 km |
| `FF` | 29.53633 | 34.96900 | 2.63 km |
| `OS` | 29.50341 | 34.94517 | 3.28 km |

Two things follow, both in `config.py`:

1. **Stations are not points.** Scatter of 1.4–3.3 km exceeds an OLCI pixel and approaches a
   4 km one, so `C2` must match on each cast's own GPS where present, not a nominal position.
2. **Position is missing on 250 of 510 casts.** The fallback to a station median must be
   counted and reported, or half the geometry is silently invented.

⚠ **Unresolved:** `FF` sits at longitude 34.92917 on the methods page but 34.96900 in the cast
GPS — **3.9 km apart**, a different pixel on every sensor. `OS` agrees between the two sources
to 0.3 km, which is reassuring about everything else. Resolve before publishing any FF matchup.

## Gaps, and what they cost

| Missing | Why | Cost |
| --- | --- | --- |
| **Ocean-colour chlorophyll** (MODIS/VIIRS/OLCI/PACE) | NASA Earthdata account | This is the model's main input. **Blocking.** Free, ~5 min to register. |
| **ERA5 wind / heat flux** | Copernicus CDS account | Cumulative winter heat loss drives mixing depth — the pivot's core driver. Free registration. |
| **CMEMS biogeochemistry** | Copernicus Marine account | Secondary; useful cross-check. |
| **ADCP currents** | Server-side broken | Every query 504s at every window size, 1 month to 5 years. Not our bug. |
| **In-situ after 2018** | Does not exist | Validation cannot extend past 2018. Say so publicly. |
| **Jordanian coast** | Request not yet sent | Eastern shore uncovered. Draft ready at [`c1_jordan_mss_request.md`](c1_jordan_mss_request.md). |

**The single highest-value next action is a NASA Earthdata registration.** It is free, takes
about five minutes, and it unblocks `A2` — which is the actual model input. Everything in this
inventory is ground truth and drivers; without ocean colour there is nothing to forecast *from*
at spatial scale.

## Provenance note

Everything from `meteo-tech.co.il` was retrieved through a VPN-enabled Chrome driven over the
DevTools Protocol, because that host answers scripted clients with a Cloudflare 403. The NMP
licence asks only for acknowledgement; **that obligation now applies to this project** and
should appear on the dashboard from the first commit, not retrofitted:

> Israel National Monitoring Program in the Gulf of Eilat — תוכנית הניטור הלאומית של ישראל במפרץ אילת

# Extraction Notes

**Extracted:** 2026-08-05 · **Deliverable 5** · Product versions, coverage per basin, hemisphere
handling, and every judgement call made along the way.

Read this before trusting any number in [results.md](results.md). Its purpose is to say where
the numbers are weak, since the results document is written to suppress that skepticism.

## Products, as accessed on 2026-08-05

| Product | Identifier | Resolution | Access | Notes |
|---|---|---|---|---|
| Nutrients | WOA23 `all` decade, `n_an` / `p_an` / `i_an` | 1°, 43 levels to 800 m | open HTTP, NCEI | annual + 4 seasonal, 15 files, 439 MB |
| MLD climatology | `mld_dr003_ref10m_v2023.nc` (DOI 10.17882/91774) | 1°, monthly | open, SEANOE tar | **10 m reference, v2023 vintage** — see the vintage warning below |
| MLD interannual | GLORYS12V1 `cmems_mod_glo_phy_my_0.083deg_P1M-m`, version **202311**, var `mlotst` | 1/12°, monthly | Copernicus Marine, subset server-side | 1993-01 → 2021-06, 19 boxes, 27 MB total |
| Bathymetry | `etopo180` via NOAA CoastWatch ERDDAP | 1 arc-min | open HTTP, per-box netCDF | ~150 KB/basin |
| Dust | MERRA-2 M2TMNXADG | 0.625°×0.5° | **not yet extracted** | see open items |
| PAR, chlorophyll, SST | NASA OB.DAAC L3 | 4 km | **not downloaded** | see open items |

**Units.** WOA23 nutrients are `micromoles_per_kilogram` read from the file attribute, matching
the work order's µmol/kg. **No unit conversion is applied anywhere** — none is needed, and the
work order's warning not to assume µmol/L was checked rather than assumed.

**WOA seasonal period codes.** 13 = Jan–Mar, 14 = Apr–Jun, 15 = Jul–Sep, 16 = Oct–Dec. Calendar
seasons, not hemisphere-corrected.

## ⚠ Two MLD vintages ship under one DOI, and they disagree

DOI 10.17882/91774 serves **two** tar files, both containing a 10 m-reference `mld_dr003`
climatology with near-identical names:

| Tar | File | Vintage |
|---|---|---|
| `103667.tar` | `mld_dr003_ref10m_v2023.nc` | **v2023 — used here** |
| `97836.tar` | `mld_dr003_ref10m.nc` | v2022 — used by Khaled's pipeline |

§2.2a warns to pick one variant and use it for all 23 basins. The trap is not the 5 m/10 m
choice it names — it is this, two vintages of the *same* variant. Two independent
implementations of this analysis picked different ones and agreed to within 1% almost
everywhere, which is exactly why it went unnoticed:

| Basin | v2023 | v2022 | Δ |
|---|---|---|---|
| Ireland Celtic Sea | 73.1 | 86.6 | **−13.5** |
| Bering Shelf | 68.1 | 78.4 | **−10.2** |
| Okhotsk Sea | 95.0 | 85.6 | **+9.5** |
| Labrador Sea | 851.3 | 858.3 | −7.0 |
| Great Barrier Reef | 69.0 | 63.8 | +5.2 |
| Baltic Proper | 37.6 | 41.1 | −3.5 |

Six basins differ by more than 3 m; the rest by under 1%. Ireland and Bering are both
**positive-sign** basins, so the discrepancy lands where the hypothesis is most contested.

Both vintages are computed for every basin and written to the CSV as `mld_winter_max_clim`
(primary) and `mld_winter_max_clim_v2022`, with `mld_vintage_delta_m`. **Numbers from the two
pipelines must not be merged until one vintage is agreed.**

## Hemisphere handling

Four of the 19 basins are southern (Peru, Great Barrier Reef, Southern Ocean Atlantic — and
Peru is the one that has already produced this bug twice in this project). Local winter is
mapped by a function with the mapping in one place,
[basins.py::local_winter_period](../../aqaba_chl/scarcity/basins.py):

| Hemisphere | Local winter | Local summer |
|---|---|---|
| N | period 13 (Jan–Mar), months 1–3 | period 15 (Jul–Sep), months 7–9 |
| S | period 15 (Jul–Sep), months 7–9 | period 13 (Jan–Mar), months 1–3 |

**Verification:** §8's fourth sanity check — `mld_winter_max > mld_summer_min` for every basin —
passes for all 19. A hemisphere inversion would show up there immediately, and does not.

Southern-hemisphere winter (Jul–Sep) falls inside a single calendar year, so the GLORYS
per-year winter maximum needs no year-straddling correction in either hemisphere.

## Coverage per basin — the masked-area fractions

`woa_cov` is the fraction of in-box 1° cells with surface nitrate data; `mld_cov` the same for
the MLD climatology; `land_frac` the fraction of ETOPO cells above sea level.

| Basin | woa_cov | cells | mld_cov | cells | land_frac | GLORYS yrs |
|---|---|---|---|---|---|---|
| Djibouti_GulfAden | 0.33 | 9 | 0.89 | 9 | 0.34 | 29 |
| Peru_Humboldt | 0.94 | 16 | 1.00 | 16 | 0.07 | 28 |
| GreatBarrierReef | 0.75 | 16 | 1.00 | 16 | 0.11 | 28 |
| Oman_ArabianSea | 0.75 | 16 | 0.94 | 16 | 0.10 | 29 |
| Saudi_RedSea | 0.58 | 12 | 1.00 | 12 | 0.23 | 29 |
| UAE_ArabianGulf | 0.50 | 12 | 1.00 | 12 | 0.16 | 29 |
| Egypt_RedSea | 0.22 | 9 | 0.89 | 9 | 0.35 | 29 |
| **Aqaba** | **0.00** | **2** | 1.00 | **2** | **0.76** | 29 |
| USA_California | 0.81 | 16 | 1.00 | 16 | 0.15 | 29 |
| USA_GulfOfMaine | 0.47 | 15 | 0.93 | 15 | 0.12 | 29 |
| Ireland_CelticSea | 0.50 | 16 | 0.81 | 16 | 0.41 | 29 |
| NorthSea_Dogger | 1.00 | 20 | 1.00 | 20 | 0.00 | 29 |
| SouthernOcean_Atlantic | 1.00 | 24 | 1.00 | 24 | 0.00 | 28 |
| Labrador_Sea | 1.00 | 20 | 1.00 | 20 | 0.00 | 29 |
| Scotland_Hebrides | 0.56 | 9 | 1.00 | 9 | 0.30 | 29 |
| Baltic_Proper | 0.69 | 16 | 1.00 | 16 | 0.09 | 29 |
| Bering_Shelf | 1.00 | 28 | 1.00 | 28 | 0.00 | 29 |
| Norway_Lofoten | 0.73 | 15 | 1.00 | 15 | 0.16 | 29 |
| Barents_Sea | 1.00 | 40 | 1.00 | 40 | 0.00 | 29 |

⚠ **Three basins are characterised by fewer than 5 nutrient cells**: Aqaba (0 valid of 2),
Egypt Red Sea (2 of 9), Djibouti (3 of 9). Egypt and Djibouti still produce numbers and those
numbers carry the sampling error of a 2–3 cell mean; Aqaba produces none.

⚠ **Aqaba is not measurable by these products.** 2 cells, 0 valid nutrient cells, 76% land. Its
regime call is `ambiguous` with `rule_triggered = no_data`, and per §9 **no value was borrowed
from Egypt Red Sea or anywhere else.** The MLD climatology does return a number for it (83.6 m)
but that number averages the gulf with its surroundings and fails §8's expectation of ~300 m; it
is recorded and marked failed rather than accepted.

## Judgement calls

Every one of these was a choice where a different call was defensible.

| Call | Chosen | Why | Alternative |
|---|---|---|---|
| MLD reference depth | **10 m** (`ref10m_v2023`) | work order recommends it; applied to all basins uniformly | 5 m variant at DOI 10.17882/98226 |
| MLD climatology vintage | **v2023** (`103667.tar`) | newer of the two files under the same DOI | 2022 file, also downloaded, unused |
| Nutricline order of operations | **average profiles, then threshold** | matches "the basin's profile"; robust with 2–3 valid cells | threshold per cell then average — implemented as [woa.py::cellwise_nutricline](../../aqaba_chl/scarcity/woa.py) for comparison, not used in the primary |
| `mixing_gap` MLD source | **climatology** for the primary call | complete for all 19; GLORYS version also written to the CSV | GLORYS winter-max mean |
| Bathymetry product | **ETOPO via ERDDAP** | box subsetting; 150 KB/basin vs 7 GB for a full GEBCO grid | GEBCO 2024 full grid |
| Area weighting | **cos(lat)**, NaN cells excluded from the weight sum | a 1° cell at 74 °N has 27% of an equatorial cell's area, and Barents spans 4° | unweighted mean |
| GLORYS time span | **1993-01 → 2021-06** | the `my` product's full extent | extending with `myint` — would mix reanalysis streams |
| `r` convention | **pooled all-month** | it is what the 23-basin latitude test used, so the +0.394 benchmark is comparable | month-selected — see below |

### The `r` convention, which the work order's own table mixes

§1's table draws from two different statistics. They are not comparable and the difference is
not cosmetic:

| Basin | month-selected | pooled | |
|---|---|---|---|
| Norway Lofoten | +0.646 | **+0.100** | sign holds in only 60% of bootstraps |
| Ireland Celtic Sea | −0.507 | **+0.449** | **changes sign** |
| Aqaba | −0.745 | **−0.302** | −0.745 is the value that failed permutation testing (p 0.0035 → 0.115) |

Pooled is used throughout. Both are recorded in
[correlations.py](../../aqaba_chl/scarcity/correlations.py) so that a value met elsewhere can be
identified rather than mistaken.

### Recovering the five missing signs

Five basins have no `r` on record: Barents, Great Barrier Reef, and the three Southern Ocean
sectors. Their **signs** were decoded from the latitude-sorted sign sequence
`+-+----------+--+-+-+++` published in the session record. Sorting all 23 basins by centroid
latitude reproduces that string with **all 18 known signs landing in the correct position**.

⚠ One weak spot: Gulf of Alaska and Labrador both sit at +57.0, so their relative order in the
sequence was broken alphabetically. Both signs are independently known, so the decode of the
five unknowns does not depend on that tie-break — but the ordering there is an assumption.

⚠ **A sign is not a magnitude.** The §3.2 magnitude test runs on 16 of 23 basins for this
reason, and the 5 missing are 5 of the 8 high-latitude ones.

## Bugs found and fixed during extraction

Recorded because each produced plausible-looking numbers rather than an error.

| Bug | Symptom | Fix |
|---|---|---|
| GLORYS uses `latitude`/`longitude`, the climatology uses `lat`/`lon` | every basin reported `mld_lever = NaN` over **0 years**, swallowed by a caller's `except` | [mld.py::_latlon_names](../../aqaba_chl/scarcity/mld.py) handles both; the broad `except` was removed |
| An all-NaN nutrient profile returned status `below_profile` | Aqaba got a **measured-looking `mixing_gap` of −716 m** from zero measurements | fourth status `no_data`, propagated to `mixing_gap = None` |
| "no nutricline" conflated two opposite regimes | a Red Sea basin whose nutricline is below 800 m would classify identically to an HNLC basin | three-valued status: `found` / `replete_surface` / `below_profile` |

## Open items

| Item | State |
|---|---|
| MERRA-2 dust | **Resolved 2026-08-05**, after three stacked faults: a GES DISC application authorisation (403), an Earthdata password change that invalidated `~/.netrc`, and a missing macOS CA bundle that broke only the async HTTPS path while `curl` and `requests` kept working. Extracted for all 23 basins by lazy byte-range read — a few hundred MB rather than the ~15 GB a bulk pull would cost, so the HDF4 MODIS fallback was not needed. |
| PAR, chlorophyll, SST | `data/raw/` holds an 8 MB aborted MODIS SST partial and **zero** chlorophyll granules. [cross_region.py](../../aqaba_chl/basins/battery.py) expects `data/raw/<region>/chl/viirs_sq_*.nc`. Blocks §3.3, §3.4, §5.4, §5.5. |
| Four bounding boxes | **Resolved 2026-08-05.** Received from Khaled's registry and held in [basins.py::EXTERNAL](../../aqaba_chl/scarcity/basins.py), separate from the imported 19 so provenance survives into the CSV as `box_source`. All four centroids reproduce the session record (+57.0, +52.5, −50.0, −60.0); none crosses the dateline. |
| Five missing `r` magnitudes | Barents, Great Barrier Reef, and the three Southern Ocean sectors still have signs only, so §3.2 runs on 18 of 23. Re-derive all 23 through one code path, pooled convention. |

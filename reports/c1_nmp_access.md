# C1 — NMP in-situ record: access investigation

> Task: `C1` (task file never committed; the work landed as `aqaba_chl/insitu/nmp.py`) · Investigator: Khaled · 2026-08-03, 11:48–12:05 +03 (17 min of the 60 min timebox)
> Status: **access question ANSWERED. Acquisition since COMPLETED — see the update below.**

> ## ⚠ Update, 15:45 — acquisition succeeded; three findings here are now superseded
>
> The blocker below was cleared: a VPN-enabled Chrome, driven over the DevTools Protocol,
> reaches the host that answers `curl` with a Cloudflare 403. **481 MB acquired.** The full
> catalogue is [`c1_data_inventory.md`](c1_data_inventory.md); read that first.
>
> Corrections to what follows:
>
> 1. **The archive ends 2018-12-31**, not 2024. Every dropdown offers years to 2026 and every
>    one is empty past 2018 — proven on three datasets, each against a working control.
> 2. **There are 11 datasets, not one.** The menu page exposes CTD, deep-sea cruise chemistry,
>    coastal cruise, pier daily SST+chlorophyll, lagoon, reef, invertebrates, algae plates,
>    organic matter, fish transects and ADCP. Ten were harvested; ADCP is server-side broken.
> 3. **The ten stations recorded below are the coastal survey network.** The CTD and cruise
>    data come from a different, more southerly four-station network (`A`, `B`, `FF`, `OS`)
>    whose true coordinates are in the cast files' own GPS headers. Both are now in
>    `config.py`, and a 3.9 km conflict on `FF` is flagged there, unresolved.
>
> What stands unchanged: the format, the citation-only licence, the absence of any API, and
> the conclusion that acquisition is a manual browser operation producing a **static
> snapshot** — there is no refreshable feed, and the record will not grow.

## Verdict

**The `Claude:95` claim is CONFIRMED.** The Israel National Monitoring Program at the Gulf of
Eilat is live, active through 2024, and publishes its record as free comma-separated text under
a citation-only licence. Nobody on the team had opened the site. It is real, and it is richer
than the research report described.

**One blocker, and it is not a data problem.** The files are not served by the institute. They
are served by a contractor, `meteo-tech.co.il`, which sits behind Cloudflare bot protection and
returns `403` to every scripted client — `curl` with and without a browser user-agent, over
`http` and `https`, and a real headless Chromium via Playwright. **A human with a normal browser
is expected to pass; automation does not.** That single manual check is the only thing standing
between us and the dataset, and it is not something this report can do for itself.

## The seven properties

| Property | Answer | Confidence |
| --- | --- | --- |
| **Variables** | CTD (T, salinity, pressure, fluorescence); DO; pH; total alkalinity; NO₂, NO₃, SiO₂, PO₄; chlorophyll-a; flow-cytometry counts of *Synechococcus*, eukaryotic algae and bacteria | **confirmed** from the methods page |
| **Depths** | Bottom-dependent, not a fixed ladder. Bottles closed 2–3 m above the seabed; the deep station bottoms out **> 700 m**. Reef surveys at 5/10/15/20 m; ADCP 3–27 m | **confirmed**, but the discrete bottle-depth list is not published — it must come off the data files |
| **Station coordinates** | **10 stations, obtained from the portal's own table** — see below | **confirmed**, column order verified verbatim |
| **Date range** | Annual reports run **2003 → 2024**, plus one undated "first annual report". The *data* range is not stated and must be read off the files themselves — reports are not data | **partial** |
| **File format** | `.asc` and `.cmv` — both plain text, **comma-separated** | **confirmed, quoted** |
| **Licence** | Free use; acknowledgement required | **confirmed, quoted** |
| **API vs manual** | **Manual only.** No API. Scripted access actively blocked. Download fires via a pop-up, so there is no stable file URL | **confirmed** |

## Station geometry — the deliverable that unblocks C2

Header row, verbatim from the methods page:

```
שם תחנה | תיאור מיקום | קו רוחב | קו אורך
station | location    | LATITUDE | LONGITUDE
```

⚠ **The latitude column holds the 29° values and the longitude column holds the 34° values.**
This is worth stating explicitly because the obvious reading is backwards: the table lists
latitude *first* while the numerically larger value (34°) is the longitude. An automated first
pass through this page transcribed them swapped, which would have placed every station in the
eastern Mediterranean. Verified against three verbatim rows before conversion.

| Station | lat (N) | lon (E) | Location |
| --- | --- | --- | --- |
| `IUI` | 29.50117 | 34.91700 | Interuniversity Institute |
| `NR` | 29.50550 | 34.92100 | Nature reserve / Japanese Gardens |
| `KATZAA` | 29.52283 | 34.93400 | Katza'a |
| `FF` | 29.53750 | 34.92917 | Fish cages |
| `NB` | 29.54900 | 34.97050 | North beach, opposite Dan Hotel |
| `N` | 29.54250 | 34.95600 | Northern |
| `PT` | 29.52933 | 34.95150 | Phosphate terminal |
| `WPC` | 29.51450 | 34.94233 | Pollution-prevention station |
| `T` | 29.49017 | 34.90400 | Taba border |
| `OS` | 29.50183 | 34.94200 | **Open sea**, opposite the IUI |

Written to `aqaba_chl.config.NMP_STATIONS`. Sourced from portal metadata, not estimated.

## Three findings that change other people's tasks

### 1 · At 4 km, the entire station network is four pixels — Dev B

The ten stations fit inside a box of **6.44 km E–W × 6.55 km N–S**. Against nominal pixel sizes:

| Sensor | Pixel | Distinct pixels spanning the whole network |
| --- | --- | --- |
| MODIS-Aqua | 4 km | **4** |
| VIIRS-SNPP | 4 km | **4** |
| PACE-OCI | 1.2 km | 36 |
| Sentinel-3 OLCI | 300 m | 484 |

The two closest stations, `IUI` and `NR`, are **0.62 km apart** — the same pixel on every sensor
except OLCI. So a 4 km matchup cannot tell ten stations apart; it has four independent samples,
not ten, and treating them as ten would inflate every validation statistic through
pseudo-replication. This is independent corroboration, from station geometry rather than from
cloud statistics, that **OLCI is the only sensor that resolves this network** — which is what the
round-two research already expected on other grounds.

### 2 · Nine of the ten stations are the ones B1's mask is designed to delete — Dev B, Dev C

By their own descriptions: reef, nature reserve, fish cages, north beach, phosphate terminal,
Taba border, pollution-prevention station. **Only `OS` ("open sea") is not a coastal station.**
Task `B1` builds a dilated land-adjacency buffer precisely to remove land-contaminated pixels,
and it will remove almost this entire network.

**The realistic matchup count is therefore built on one station, not ten.** `C3` should be
planned on that basis now rather than discovering it after the matchup engine is written. This
does not kill validation — a single open-sea station with a 20-year monthly record is a
perfectly respectable validation series — but "10 stations" is not the number to plan against.

### 3 · `GOA_NORTH`'s northern edge has 110 m of margin — Dev A

`config.GOA_NORTH.lat_max` is `29.55`. Station `NB` sits at `29.54900`. That is **0.11 km inside
the boundary**, and `config.py` marks those bounds ⚠ UNVERIFIED, taken from research notes rather
than from a map. If the northern bound is even slightly too far south, `NB` silently falls out of
the study region and out of the pixel census. Worth confirming the box against a gazetteer before
`B2` runs.

## The measurement method — and why it is good news

**Chlorophyll-a is measured fluorometrically**, on a Turner Designs TD-700 (a 10-AU is also
named). It is **not HPLC**.

Practical consequences, which `C3` needs:

- Fluorometric chlorophyll carries a known phaeopigment interference and is not
  interchangeable with HPLC chlorophyll. Any comparison to satellite chlorophyll — itself an
  algorithm output, not a measurement — is a comparison of two proxies. Say so in the report
  rather than implying in-situ is truth and satellite is error.
- The CTD also logs **fluorescence** as a continuous profile alongside discrete bottle
  chlorophyll. Those are two different quantities and must not be merged into one `chlor_a`
  variable in the tidy table. Keep them as separate `variable` values.

**Sampling depth is bottom-dependent** — bottles are closed 2–3 m above the seabed, and the deep
station exceeds 700 m. So the record does span the summer deep chlorophyll maximum near 80 m
that satellites cannot see. `C3`'s season-split validation is therefore possible on real data,
and the depth-comparability question `R3` raises is answerable rather than merely assertable.

## Unexpected: this record also serves the pivot

The plan carries a **NO-GO banner** on the chlorophyll forecast, and names the pivot as a winter
**mixing-depth / bloom-onset** outlook driven by cumulative air–sea heat loss.

That pivot needs observed mixed-layer depth. Mixed-layer depth is computed from temperature
profiles. **This archive is monthly CTD casts to >700 m spanning 2003–2024, plus a pier
meteorological array logging the surface heat-flux drivers.** It is the only observational source
of mixing depth in this basin available to us.

**So `C1` is more valuable after the pivot than before it, and the acquisition should pull the
full CTD profiles, not only the discrete chlorophyll bottles.** If storage or download effort
forces a choice, take the CTD profiles first.

## Access mechanics — the blocker in detail

`iui-eilat.huji.ac.il/available-data` hands off to two query pages on the contractor's host:

- Meteorological — `http://www.meteo-tech.co.il/eilat-yam/eilat_en.asp`
- **Ecological and oceanographic** — `http://www.meteo-tech.co.il/EilatYam_data/ey_data.asp` ← the one C1 needs

Every automated request returns an identical 5 491-byte Cloudflare interstitial in ~29 ms:

```
HTTP/1.1 403 Forbidden
Server: cloudflare
CF-RAY: a25412e388dc8ac6-AMM
> Sorry, you have been blocked. You are unable to access meteo-tech.co.il
```

Tried and rejected: `curl` bare, `curl` with a desktop Chrome user-agent, `http` and `https`,
bare domain and both data paths, and headless Chromium under Playwright.

Read of it: `-AMM` is the Amman edge, so Cloudflare answered at the edge and never consulted the
origin — the rule fires on **client fingerprint, not country**. This is generic bot protection
that also catches `curl`, not a deliberate lockout, and the institute publishes these files for
public use with only a citation condition. A normal interactive browser is the access path the
site is built for.

Per the task's own constraint — *"if the site is unreachable or requires credentials we do not
have, stop after the timebox and report — do not spend hours scraping"* — no further
circumvention was attempted. **The next action is a human opening the URL in Chrome.**

## Alternative sources checked

| Source | Verdict |
| --- | --- |
| **ISRAMAR** (`isramar.ocean.org.il`) | ✗ **Not viable.** Its Gulf of Eilat page offers two PDF *reports*, not data, and states data use requires **written permission**. Strictly worse than the NMP. |
| `ocean.org.il` | ✗ Connection timed out after 25 s. |
| **Jordan MSS** (`mss.ju.edu.jo`) | Site returns "Request Rejected" (a WAF block, separate from Cloudflare). Contact established off-site — see below. |

## Jordan Station A — request status

- **Institution:** Marine Science Station, an inter-university institute of the University of
  Jordan and Yarmouk University, Aqaba. Founded mid-1970s.
- **Email:** `mssoffice@ju.edu.jo`
- **Post:** P.O. Box 195, Aqaba 77110, Jordan
- **Confirmed to run** monthly seawater-quality monitoring of the Jordanian coast with ASEZA,
  covering temperature, dissolved oxygen, inorganic nutrients (ammonia, nitrate, nitrite,
  phosphate, silicate) and chlorophyll-a — which independently corroborates
  [ChatGPT:72](../docs/research/ChatGPT-deep-research.md#L72).
- **Status: draft prepared at [`c1_jordan_mss_request.md`](c1_jordan_mss_request.md) — NOT YET SENT.**
  Must be sent by Khaled from a personal/institutional address. Log the send date here.

⚠ **Naming collision, unresolved.** The IUI methods page refers to a `תחנה A` ("Station A") with
bottom depth > 700 m, and Jordan's MSS record is also called "Station A". These are on opposite
sides of the gulf and are almost certainly different stations that share a label. **Do not merge
them on the name.** Whichever arrives, key it by coordinates, not by station string.

## Open questions

1. Does the browser download actually work from a normal Chrome session? *(the one blocking step)*
2. What is the true date range **of the data**, as opposed to of the annual reports?
3. What discrete bottle depths are used at the open-sea station?
4. Which of the ten stations appear in the downloadable file, versus being reef-survey-only?
5. Is `GOA_NORTH.lat_max = 29.55` correct? `NB` clears it by 110 m.

## Next actions

| # | Action | Owner | Blocking? |
| --- | --- | --- | --- |
| 1 | Open `ey_data.asp` in Chrome, disable pop-up blocking, export one file to `data/raw/nmp/` | Khaled | **yes — everything waits on this** |
| 2 | Send the Jordan MSS request, log the date here | Khaled | no, but slow — send today |
| 3 | Write `insitu/nmp.py` against the real file once #1 lands | Khaled | after #1 |
| 4 | Tell Dev B: plan the census on OLCI; 4 km cannot resolve the network | Khaled | no |
| 5 | Tell Dev A: verify `GOA_NORTH.lat_max`, 110 m of margin on `NB` | Khaled | no |

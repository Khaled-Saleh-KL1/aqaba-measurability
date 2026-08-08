# Gate 1 register — the beyond-the-nine variables

> **Status:** partial — 3 of 7 variables answered; the rest are NOT RUN and say so  
> **Last verified:** 2026-08-08, against `python -m aqaba_chl.sources.inventory`  
> **Owns:** the Gate 1 verdict for variables G–N, and the mechanism behind each  
> **Does not own:** what each source *is* ([source-inventory.md](source-inventory.md)) · Gates 2–4 ·
> the plan ([multi-source-foundation-brief.md](multi-source-foundation-brief.md) §5)  
> **Read when:** before building anything on G–N, and before quoting any of them

**Nothing below Gate 1 may be built until its Gate 1 reports.** Two variables in this project
cost days by building first. A verdict of NOT RUN is not permission.

## The verdicts

| Var | Variable | Gate 1 | Mechanism |
| --- | --- | --- | --- |
| **G** | Marine heatwave metrics | **NOT RUN** | blocked on cross-sensor calibration, which is a prerequisite, not a step |
| **H** | Thermal refugia mapping | **NOT RUN** | boundary correction landed 2026-08-08; the gate itself is unstarted |
| **I** | Sea level and tides | ❌ **FAIL, both halves** | see below — no usable record, and the wrong temporal resolution for the covariate |
| **J** | Biodiversity baseline | ✅ **PASS as an inventory, ❌ FAIL as a trend** | 57,117 OBIS records exist; effort dominates any time axis |
| **K** | Vessel traffic | 🔒 **BLOCKED** | free GFW token not held — coverage unknown, nobody has looked |
| **L** | Air–sea flux climatology | ⚠ **PARTIAL** | ERA5 held for 2002–2018 with 2014 missing; the brief wants 1940– |
| **M** | Larval connectivity | ✅ **PASS as context only** | NOAA publishes it; we cannot compute it and must not imply we did |
| **N** | Coral cover and reef fish | ❌ **FAIL for Jordan** | the only series is Eilat; the Atlas is a snapshot, not a series |

## I — sea level and tides: FAIL, and the two halves fail for different reasons

Both verdicts come from `python -m aqaba_chl.sources.psmsl`.

### Half one — the trend. No record long enough exists, and there is no Jordanian gauge at all.

```text
  PSMSL gauges inside GOA_FULL ................ 3      all Israeli
  PSMSL gauges on the Jordanian coast ......... 0      ← the finding
  1022  EILAT ........... 1962–1971   10 yr   ⚠ METRIC ONLY — no RLR datum
  2148  EILAT NORTH ..... 2010–2013    4 yr     RLR
  2149  EILAT SOUTH ..... 2011–2019    9 yr     RLR
                          └─ 1971–2010: a 38-year hole ─┘
```

Longest single record: **10 years**, against a conservative 30-year floor for a local sea-level
trend. The verdict does not depend on the exact floor — 20, 30 and 60 all give the same answer.

⚠ **The fragments cannot be spliced.** Station 1022 is in PSMSL's metric list and *not* in its
RLR list, meaning no established datum continuity. Joining it to 2148/2149 to manufacture a
57-year record is the obvious move, it would produce a plausible trend, and it would be
meaningless. This is the temptation the probe's `⚠ METRIC ONLY` label exists to interrupt.

### Half two — the tide-stage covariate. Right question, wrong source, by construction.

The brief wants tide stage *at acquisition time*, so that coastal and benthic composites built
from scenes at different points in the tidal cycle can be tested for comparability. **PSMSL
publishes monthly and annual means.** A monthly mean has had the entire tidal signal averaged out
of it — this is not a coverage problem that better gauges would fix, it is the wrong product.

**Next route, unstarted:** hourly water levels from GESLA or UHSLC, or a barotropic tide model
(FES2014) evaluated at each overpass. Either is a separate Gate 1.

## J — biodiversity: PASS as an inventory, FAIL as a trend

From `python -m aqaba_chl.sources.obis` and `...gbif`.

```text
  OBIS   GOA_FULL   57,117 records   2,166 species   3,637 taxa   86 datasets   1758–2026
         GOA_NORTH  42,040 records   1,654 species   ← 73.6% of the gulf-wide records
  GBIF   GOA_FULL  222,136 records   of which 139,273 (62.7%) are BIRDS
```

**What passes.** A species inventory and a taxonomic-breadth figure for the box. 2,166 species is
a real, citable baseline, and OBIS is the curated marine cut.

**What fails, and it is not close.** Any time series. Occurrence records say *a taxon was seen
here once*; they carry no biomass, density or cover, and the dominant signal in the count is when
a taxonomist visited. The foundation brief forbids the abundance trend by name and this gate
confirms there is no way around it with these data.

⚠ **The GBIF number is a worked example of why the box is not the ecosystem.** 63% of records in
a rectangle drawn around this gulf are birds — the northern end is one of the world's great
migration bottlenecks, and a lon/lat box around a 5–25 km-wide gulf is mostly desert. Quoting
222,136 as a marine biodiversity figure would be wrong by roughly a factor of four before any
ecology is discussed. **This is the spatial-clustering rule in a new costume: check what the
region contains before believing a count over it.**

⚠ **No row here is a Jordanian figure.** `GOA_FULL` spans four countries' waters and `GOA_NORTH`
still spans two.

## K — vessel traffic: BLOCKED, which is not the same as empty

`python -m aqaba_chl.sources.gfw` reports HTTP 401 against a reachable gateway with no token in
`$GFW_API_TOKEN`. **Coverage of this box is unknown — nobody has looked.** The registration is a
free form.

⚠ Two things to settle *before* building, not after. The licence on most GFW API products is
**CC BY-NC**, which a commercial deliverable cannot use as-is. And when it is unblocked the
framing is **pressure and risk, never impact** — AIS records where vessels were, not what they
damaged.

## L — air–sea flux: PARTIAL, with a hole in the middle

`python -m aqaba_chl.sources.era5`: 49 files, six variables, **2002–2018 with 2014 missing**. The
brief asks for 1940–present plus 2 m temperature, dewpoint, downwelling solar and evaporation.

⚠ A year missing from the middle of a span is invisible in a "2002–2018" label. It is reported as
its own row because that is the shape of failure an inventory exists to surface.

⚠ 0.25° is ~28 km over a gulf 5–25 km wide, so every marine cell is part land. Basin scale only.

## G and H — NOT RUN, and G has a hard prerequisite

**G (marine heatwaves) cannot start with a Gate 1 in the usual sense**, because the thing that
would be gated — a 42-year MHW climatology — is invalid until the record it runs on is
cross-calibrated. The 42 years span TM (120 m), ETM+ (60 m) and TIRS (100 m), and the overlaps
that make calibration possible are known: L5/L7 from 1999, L7/L8 from 2013, L8/L9 from 2021.

**Do the calibration first. It is not a step inside G; it is the condition for G existing.**

**H (thermal refugia)** is unstarted. Its denominator was corrected on 2026-08-08 — B1/B2/D1 were
scoped against an 84.9 km² stretch box against a 2.713 km² gazetted marine band — so the gate can
now be written against the right region, which it could not before.

## M and N — the two that are somebody else's

**M (larval connectivity): PASS, as context.** NOAA CRW publishes it, we cannot compute it, and
serving it attributed at its stated resolution is the honest use.

**N (coral cover and reef fish): FAIL for any Jordanian claim.** The long ecological series is
**Eilat, not Jordan**; the Allen Coral Atlas is a snapshot rather than a series. What may be said
is regional context, clearly attributed. What may not be said is anything about Jordanian coral
cover or reef-fish abundance.

⚠ This is the row where overclaiming is most tempting and most damaging. It becomes originate-able
only if reef imagery over time arrives — which is a real and honest reason to work with a sensor
team, and not a reason to soften the prohibition in the meantime.

## Reproduce

```bash
python -m aqaba_chl.sources.inventory          # every probe, printed
python -m aqaba_chl.sources.psmsl              # variable I
python -m aqaba_chl.sources.obis               # variable J, the marine cut
python -m aqaba_chl.sources.gbif               # variable J, the contamination check
python -m aqaba_chl.sources.gfw                # variable K, the blocked row
python -m aqaba_chl.sources.era5               # variable L
```

# Cross-sensor harmonisation — putting a 42-year Landsat thermal record on one scale

> **Scope** `GULF` · **Provenance** `ORIGINATE` (our own measurement) · **Generated** 2026-08-09  
> **Command** `python -m aqaba_chl.thermal.harmonisation --write` — every number below is what it printed on this run  
> **Audience** any user of the Landsat thermal archive; nothing here is specific to Aqaba

## The headline

**Anyone computing a thermal statistic from Landsat across the 2013 boundary without cross-sensor correction publishes a number wrong by roughly a factor of two, and it looks entirely reasonable.** Landsat 7 ETM+ / Landsat 4–5 TM and Landsat 8–9 TIRS are different instruments; the surface-temperature product does not tell you where one ends and the next begins, and a trend or a Degree-Heating-Week accumulation carried across the boundary inherits the step between them.

Measured over this record: **ETM+ sits -0.799 K [-1.050, -0.558] from TIRS** across their operating-period overlap (2013-03-21→2023-11-17), 3/24 blocks one-signed. **71% of the archive predates TIRS**, so this is not a corner case — it is most of the record.

## The offsets

Each is an **additive correction onto the later instrument's scale**, estimated inside month × path/row blocks so unequal seasonal or footprint sampling cannot fake it. The window named is the two instruments' **operating-period overlap, not shared calendar years** — at year granularity a within-era trend sat inside one era and flipped the verdict.

| Instrument pair | Offset (K) | 95% CI | Blocks | +ve share | Overlap period | Resolvable |
| --- | ---: | --- | ---: | ---: | --- | --- |
| etm+ − tirs | -0.799 | [-1.050, -0.558] | 24 | 3/24 | 2013-03-21→2023-11-17 | **yes — correct it** |
| etm+ − tm | -0.083 | [-0.706, +0.302] | 24 | 15/24 | 1999-08-07→2011-10-03 | spans zero |
| L8 − L9 (within TIRS) | +0.239 | [+0.110, +0.380] | 23 | 18/23 | 2021-11-10 onward (L9 operational) | **yes — correct it** |

**Chain status:** every instrument is linked; ETM+ is corrected by +0.799 K onto the TIRS scale.

## The correction changes the answer — exceedance, harmonised vs uncorrected

The fraction of observed scenes sitting above CRW's seasonally varying 90th percentile, over 1106 shared days:

- **harmonised: 37.1%**
- uncorrected: 21.2%
- **gap: +15.9 percentage points** — that gap IS the correction, and it is the difference between a defensible number and a plausible wrong one.

⚠ Exceedance is the honest ceiling of what an 8–16-day record supports; it is **not** a heatwave statistic and says nothing about duration.

## Method, and the two things it refuses to do

1. **An overlap is an operating period, not shared calendar years.** Every offset above names the window `[max(first_a, first_b), min(last_a, last_b)]` of the two instruments' operation; widening it to whole years puts a within-era trend inside one era and returns a step that is coverage, not calibration.
2. **The chain refuses at runtime rather than caveating.** When an instrument has no overlapping neighbour it cannot be placed on a common scale, so `aqaba_chl.thermal.heatwaves.chain` returns `closes=False` and stops — an accumulation across that boundary is not printed with a footnote; it is not printed at all.

   On the registered NON_WATER archive this fires live — an instrument is orphaned:

   > tirs is not linked to any other instrument in this series, so no offset onto a common scale exists and an accumulation across that boundary would sum two uncalibrated instruments

   The harmonisation therefore runs on the LAND variant, where the 2013 boundary is measurable.

## Reproduce

```bash
python -m aqaba_chl.thermal.harmonisation --write
python -m aqaba_chl.qc.cross_sensor --series data/processed/thermal_archive_land.csv
python -m aqaba_chl.figures --only f8_harmonisation
```


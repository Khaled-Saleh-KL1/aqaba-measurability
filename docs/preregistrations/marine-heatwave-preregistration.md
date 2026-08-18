# Pre-registration — Variable G, marine heatwaves

**Registered:** 2026-08-09, **before** any event was detected or any exceedance counted.
**Run it:** `python -m aqaba_chl.thermal.heatwaves --series data/processed/thermal_archive_land.csv`
**Implements:** foundation brief §5 G · [multi-source-foundation-brief.md](../briefs/multi-source-foundation-brief.md) §B5
**Owns:** the parameters, the refusals, and the kill conditions — fixed before the run.
**Does not own:** the result (RESULTS.md §2.30) · the cross-sensor offsets
([`aqaba_chl/qc/cross_sensor.py`](../../aqaba_chl/qc/cross_sensor.py)) · what may be claimed
([gate1-new-variables.md](../record/gate1-new-variables.md)).

---

## 0. Why this registration exists at all

Variable G is the one where a search over thresholds would be easiest to hide. A marine-heatwave
count depends on the percentile, the climatology base period, the smoothing width, the minimum
duration and the gap-joining rule — five knobs, each defensible at several settings, and the
literature contains published values for all of them. Choosing them **after** seeing the event
count is a search this project's standing rules require to be registered and priced.

So every parameter is fixed here, is a Hobday et al. (2016) default, and appears in code as
[`heatwaves.HOBDAY`](../../aqaba_chl/thermal/heatwaves.py). None was tuned.

---

## 1. The parameters, fixed

| Parameter | Value | Source |
| --- | --- | --- |
| threshold percentile | **90** | Hobday 2016 |
| climatology window half-width | **5 days** | Hobday 2016 |
| percentile smoothing width | **31 days** | Hobday 2016 |
| minimum duration | **5 days** | Hobday 2016 |
| max gap joined across | **2 days** | Hobday 2016 |
| climatology base | **1985–2014**, clipped to the record | 30-yr convention |
| implementation | `marineHeatWaves` (Oliver) | brief §5 G: *use them rather than reimplementing* |
| DHW window | **84 days**, HotSpot floor **1.0 K**, ÷7 | NOAA CRW convention |

⚠ **The base period is the one parameter the data can override, and it is stated on every output.**
The cached CRW grid for the Reserve cell starts in 2013, so on that series the base clips to
2013–2014 and `hobday()` **raises** rather than fitting a seasonally varying 90th percentile on
under ten years. The virtual station reaches 1985. Whichever base is used is printed.

---

## 2. The two prerequisites, and what happens if either fails

```text
  G1a  DOES THE INSTRUMENT CHAIN CLOSE?
       Every instrument must have a measured offset onto one radiometric scale.
       FAIL  -> refuse to accumulate across the open boundary. Exit 2. No DHW, no trend.

  G1b  CAN OUR RECORD CARRY THE HOBDAY DEFINITION?
       Duration, onset rate, decline rate and cumulative intensity are integrals over
       CONSECUTIVE DAYS.
       FAIL  -> report exceedance at observed times only. NEVER interpolate to daily.
```

**G1a is checked at runtime, not asserted.** [`heatwaves.chain()`](../../aqaba_chl/thermal/heatwaves.py)
reads the offsets out of `qc.cross_sensor` and returns `closes=False` when any instrument is
unlinked. Under the **registered `NON_WATER` buffer rule the chain does not close** — post-2003
Landsat 7 is excluded by the SLC-off wedges, so TIRS is linked to nothing. Under the `LAND` rule it
closes. That criterion change is not a no-op and travels with every figure from this variable.

**The registered refusal, stated before the run:** if G1b fails, this module reports **no duration,
no onset rate, no decline rate and no cumulative intensity from our own record**, and does not
fill the gaps by interpolation. A five-day event reconstructed from two observations eleven days
apart is a property of the interpolator.

---

## 3. The correction applied at the 2013 boundary

| Pair | Offset | CI | Applied? |
| --- | --- | --- | --- |
| `etm+ − tirs` | −0.811 K | [−1.081, −0.556] | **yes** — +0.811 K onto ETM+ |
| `etm+ − tm` | −0.078 K | [−0.701, +0.309] | **no** — the CI spans zero |

⚠ **A correction whose CI spans zero is not a correction, and not applying it is not "no error".**
The TM era therefore carries an unquantified term of up to ±0.7 K. Both choices are printed; the
TM-era numbers are the ones to distrust.

---

## 4. Kill conditions — decided now

| Condition | Consequence |
| --- | --- |
| the chain does not close on the series given | **exit 2**, no accumulated statistic is printed |
| our record observes < 5% of calendar days | **no Hobday metric from our record** — exceedance only |
| the CRW climatology base clips under 10 years | **raise** rather than fit |
| our DHW and CRW's disagree beyond the MMM-baseline difference | a finding, reported, not tuned away |

---

## 5. What this run may not be used to claim

- **Not** a Hobday event metric from the Landsat record, at any cadence, under any interpolation.
- **Not** a reserve-scale heatwave statement from CRW — one 0.05° cell is ~10× the gazetted area.
- **Not** a 42-year MHW climatology under the registered buffer rule; the chain is open there.
- **Not** an independent validation of CRW's DHW. Both routes start from CRW's own SST, so the
  comparison tests **our arithmetic**, and the module says so in its own output.
- **Not** the exceedance fraction as a heatwave frequency. Landsat's cloud-free mid-morning
  overpasses are not a random sample of days.

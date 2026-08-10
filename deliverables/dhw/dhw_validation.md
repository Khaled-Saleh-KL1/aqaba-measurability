# Degree Heating Weeks — validated, and the residual that was the baseline

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.dhw --write`  
> **Scope:** GULF  
> **Provenance tier:** INGEST+ADD — someone measured, we QC'd and fused  
> **Fitness:** FIT for a basin-scale thermal-stress series and for trusting our reading of NOAA's DHW; NOT FIT for reef-scale stress, and NOT FIT uncorrected across 2013  
> **Audience:** anyone who currently trusts a DHW number for this gulf  
> **Generated:** 2026-08-10

## Validation against NOAA's published product

| quantity | value | note |
|---|---|---|
| agreement with NOAA's published DHW | **−0.049 °C-weeks** | CI [−0.052, −0.047] |
| matched days | **15,096** | n |
| ⚠ earlier result, wrong MMM base | ~~−0.489 °C-weeks~~ | kept as the worked example |

**Agreement to −0.049 °C-weeks over 15,096 matched days**, with a CI that excludes zero but sits
two orders of magnitude below the scale at which DHW is acted on (4 °C-weeks is the bleaching-watch
threshold). The two products agree for practical purposes and the residual is characterised rather
than hidden.

## The worked example — how the earlier −0.489 was diagnosed

The first validation returned **−0.489 °C-weeks**. Two explanations were available: an accumulation
error in our implementation, or a **baseline** offset in the MMM climatology it accumulates over.
The module's own note predicted the second **before it could be tested**, because an accumulation
error would have grown with the length of the accumulation window and this residual did not.

Backfilling the climatology made it testable, and the residual fell to **−0.049**. ⚠ **A prediction
made before the test is worth more than the correction it produced**, and it is why this section
exists rather than only the final number.

## ⚠ The MMM baseline, stated

DHW accumulates above a **maximum monthly mean** climatology. Which MMM, over which window, is the
single largest lever on a DHW number — larger than the SST product itself — and two DHW series
built on different MMMs are not comparable no matter how well each is computed.

## ⚠⚠ Why a cross-sensor bias is fatal here specifically

**DHW is an integral.** A 0.3 K offset between instruments does not add noise to a DHW series, it
accumulates through it — the error grows with every week of hot water. Our own record's ETM+/TIRS
step is **−0.811 K**, and any DHW computed across 2013 without the harmonisation in
`deliverables/harmonisation/` is wrong by an amount that increases with the very events being
measured.

## What this is not

**Not a Reserve-scale DHW.** NOAA's 5 km cell is 26.8 km², **9.6×** the gazetted Reserve. This
validates our reading of a basin-scale product; it does not make that product reef-scale.

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.dhw --write`. Every figure above comes from that command; none is typed in here.

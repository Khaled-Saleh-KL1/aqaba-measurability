# Air–sea flux climatology — basin scale, and clean is not fit

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.flux --write`  
> **Scope:** GULF  
> **Provenance tier:** INGEST+ADD — someone measured, we QC'd and fused  
> **Fitness:** FIT for basin-scale forcing and thermal interpretation; NOT FIT for the Reserve or any fine coastal structure — every cell over this water is part land  
> **Audience:** the thermal, discharge-context and flood workstreams  
> **Generated:** 2026-08-10

Monthly climatology of the surface energy budget over the Aqaba box, from
**2002-01-01 to 2018-12-31** (149,016 hourly steps).

⚠⚠ **Read the fitness verdict before any number below.** ERA5's QARTOD table for this stream is
**CLEAN** and every one of its cells over this water is **part land** — 0.25° is ~28 km across a
gulf 5–25 km wide. These values describe the basin's atmosphere, not the Reserve's sea surface,
and no flag count will ever say so. That is a fitness statement, and it is a different object from
a flag statement.

## Monthly climatology — W/m², positive downward

| month | net shortwave | net longwave | latent heat | sensible heat | wind speed | net heat flux |
|---|---|---|---|---|---|---|
| 01 | +140.3 | -105.9 | -51.2 | -30.5 | 2.67 | -45.8 |
| 02 | +172.7 | -114.0 | -48.2 | -41.4 | 2.71 | -31.1 |
| 03 | +212.2 | -123.2 | -46.6 | -53.6 | 3.30 | -13.2 |
| 04 | +244.2 | -131.1 | -39.3 | -63.5 | 3.09 | +11.5 |
| 05 | +264.2 | -137.5 | -38.1 | -66.0 | 3.28 | +22.9 |
| 06 | +274.2 | -142.3 | -44.9 | -68.4 | 3.90 | +18.4 |
| 07 | +266.8 | -140.8 | -41.0 | -67.5 | 3.27 | +17.6 |
| 08 | +251.9 | -134.7 | -45.8 | -62.4 | 3.56 | +9.3 |
| 09 | +222.6 | -127.5 | -51.0 | -53.1 | 3.74 | -9.6 |
| 10 | +181.8 | -116.9 | -44.0 | -39.5 | 3.00 | -18.9 |
| 11 | +150.2 | -112.2 | -54.2 | -33.0 | 2.87 | -49.7 |
| 12 | +130.3 | -106.2 | -55.6 | -26.7 | 2.86 | -58.1 |

⚠ **Units.** ERA5 publishes these as hourly **accumulations in J/m²**; every figure above has been
divided by 3,600 s to give **W/m²**. The two differ by three and a half orders of
magnitude and both look plausible on a page.

## What the budget says

Net heat flux is most positive in **month 05** (+22.9
W/m², the sea gaining) and most negative in **month 12**
(-58.1 W/m², losing). Annual mean
**-12.1 W/m²**.

⚠ A non-zero annual mean over a basin that is not warming without limit is a reminder that this is
a **grid-cell budget over mostly land**, not a closed heat budget for the water.

## What it feeds, and what it must not

**Feeds:** thermal interpretation at basin scale, discharge-dispersion context, the flood
catalogue's forcing.

**Must not feed:** anything describing the Reserve, the 350 m coastal band, or a difference between
two points inside this gulf. For those the cell is the wrong object, not merely a coarse one.

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.flux --write`. Every figure above comes from that command; none is typed in here.

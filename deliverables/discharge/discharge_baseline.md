# ⚠ PROPOSED — desalination discharge monitoring, and why it cannot start yet

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.discharge --write`  
> **Scope:** GULF  
> **Provenance tier:** SERVE-AS-CONTEXT — someone else's number, attributed  
> **Fitness:** FIT for deciding whether to commission a pre-discharge baseline and when; NOT FIT as a baseline, and NOT a discharge measurement — none exists  
> **Audience:** the project company; IFC / EBRD / AIIB / EIB independent monitors  
> **Generated:** 2026-08-10

## ⚠⚠ Status: PROPOSED. Nothing here has been measured.

**No discharge analysis exists in this project.** There is no plume model, no brine work, no
outfall geometry, and no row in `NUMBERS.md` — a proposal does not get one. Everything below is a
design.

## Why it cannot start yet, and whose action that is

**The outfall location is not defined.** A baseline is a statement about a place; without one there
is no zone to freeze, no control to compare against, and no way to size the detection question.
⚠ **Defining it is an owner action**, not an analysis task.

## ⚠⚠ Why it is nonetheless urgent

**Once the plant discharges, the "before" is gone permanently.** No budget, instrument or method
recovers a pre-discharge baseline after the fact. Every month of delay is a month of baseline that
cannot be bought back, and this is the only time-critical item in the whole deliverable set.

## What the thermal record could detect, if pointed at a defined zone

| quantity | value | source |
| --- | --- | --- |
| per-pixel spatial precision | **0.112 K** | **A-1** — attributed there, not a discharge result |
| typical thermal plume, literature | 1–3 °C above ambient | external, for scale only |
| summer observability | ~100% of months carry usable scenes | A-1 coverage table |

⚠ A plume 1–3 °C above ambient sits an order of magnitude above the record's pixel-to-pixel noise,
so the **surface** signature is detectable in principle. That is a statement about the instrument,
not a finding about any discharge.

## ⚠⚠ The physics that decides the monitoring design

**Brine is denser than seawater and sinks.** The surface thermal signature is real and **partial**;
the impact is at depth, and **salinity at depth is in-water only — no satellite will ever provide
it.** A monitoring programme built on the thermal record alone measures the half that is easy.

See `deliverables/salinity/` — the CTD record is the depth half, and it is the reason that
artefact exists.

## Proposed protocol

| when | what | why |
|---|---|---|
| before any discharge | freeze a dated, versioned thermal baseline over the outfall zone | irreplaceable — cannot be produced later |
| monthly, ongoing | scene-mean and per-pixel anomaly against the frozen baseline | detects a surface signature at the record's own precision |
| each survey | in-water CTD at depth over and around the outfall | the only route to the brine signature; satellites cannot |
| annually | re-run the era checks — level AND boundary — across the baseline join | an instrument change mid-programme would otherwise read as a plume |

## What would make this a deliverable

1. **An outfall location.** Owner action.
2. A frozen, dated, versioned baseline over that zone, signed off as pre-discharge.
3. A monitoring cadence agreed with whoever will act on it.

Until (1), this page is a design and is labelled as one.

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.discharge --write`. Every figure above comes from that command; none is typed in here.

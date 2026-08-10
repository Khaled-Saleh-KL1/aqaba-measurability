# Jordan's nine monitoring priorities — verdict, number, and the instrument

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.scorecard --write`  
> **Scope:** GULF  
> **Provenance tier:** ORIGINATE — we measured it  
> **Fitness:** FIT for the 2027–2030 management plan and for deciding what to procure; NOT FIT as a verdict for any other basin — every limit is measured on this water  
> **Audience:** ASEZA; the 2027–2030 management plan  
> **Generated:** 2026-08-10

**3 delivered · 1 chronology · 5 closed with a measured mechanism.**

| priority | verdict | the number | instrument, if not from space | artefact |
|---|---|---|---|---|
| Sea temperature, reef scale | ✅ **DELIVERED** | 0.112 K per-pixel · 1,452 scenes · 1984–2026 | satellite — ours, 100 m | `deliverables/sst/` |
| Tide stage at overpass | ✅ **DELIVERED** | 3,372 acquisitions · −0.48 to +0.55 m | model (EOT20) — no gauge needed | `deliverables/tides/` |
| Biodiversity baseline | ✅ **DELIVERED** as a bounded inventory | 1,057–1,629 species, north stretch | archive (OBIS) — not a trend | `deliverables/biodiversity/` |
| Coastal change | 📈 **CHRONOLOGY** | 1.051 km² converted vs a 0.134 km² floor = 7.9× | satellite — 42 years, load-bearing | `deliverables/coastal/` |
| Oil and surface films | ⛔ **CLOSED — mechanism** | the 2022 spill was 700 m², **143× below the SAR floor** | drone survey · shore watch · vessel reporting | `deliverables/diagnostic/` |
| Turbidity | ⛔ **CLOSED — mechanism** | signal 1.16–1.60× noise · **August blind, 9.6 yr** | in-water turbidity meter, a few hundred dollars | `deliverables/diagnostic/` |
| Underwater light (Kd) | ⛔ **CLOSED — mechanism** | 0.023–0.050 m⁻¹ against ±30–40% error — **the error bar is the signal** | PAR sensors · or the existing Secchi programme | `deliverables/diagnostic/` |
| Benthic change | ⛔ **CLOSED — mechanism** | 11.2% per winter step · only 29.7% optically visible | higher-resolution imagery · in-water transects | `deliverables/diagnostic/` |
| Thermal refugia | ⛔ **CLOSED — mechanism** | land adjacency −0.578 K/100 m (p = 1.2e-22) over a 350 m reserve | **in-water loggers** — footprint must fit inside 350 m | `deliverables/diagnostic/` |

## ⚠⚠ How to read the CLOSED rows

**They are results, not gaps.** Each names a measured reason a satellite cannot answer that
question over *this* water, and the instrument that can. Five of nine is not a poor hit rate — it
is a monitoring plan with five dead ends already removed, and each was removed for a few days of
analysis rather than a procurement cycle.

⚠ **Two of the five are physical, not technical.** Sinking brine and hyperpycnal flood sediment
have no surface expression at all; no sensor improvement reaches them, ever.

## What this page does not say

**Not that these verdicts transfer.** Every limit is measured on this water — clear, narrow,
glint-prone, hemmed by hot desert. A turbidity verdict here says nothing about a turbid estuary.

**Not that the delivered three are reef-scale for every purpose.** Read each artefact's own fitness
line; two of them are basin-scale and say so.

**Not a forecast of what a bigger budget buys.** Where the mechanism is physical, it buys nothing.

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.scorecard --write`. Every figure above comes from that command; none is typed in here.

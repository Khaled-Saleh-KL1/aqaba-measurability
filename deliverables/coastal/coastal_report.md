# Coastal change 1984–2026 — and a control design Jordan is too short for

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.coastal --write`  
> **Scope:** BOX  
> **Provenance tier:** ORIGINATE — we measured it  
> **Fitness:** FIT for a 42-year conversion chronology and for the control-design feasibility bound; NOT FIT for causal attribution or for Reserve-scale claims unrestated  
> **Audience:** ASEZA planning; World Heritage state-of-conservation reporting  
> **Generated:** 2026-08-10

## The chronology

| quantity | value | command |
|---|---|---|
| converted area, 1984–2026 | **1.051 km²** | `python -m aqaba_chl.coastal.gate_d1` |
| flip-flop noise floor | **0.134 km²** | as above |
| signal over floor | **7.9×** | as above |
| coastal surface change | **23.3%** | as above |
| inland control | **2.9%** | as above |
| monotone since | **1988** | as above |
| before–after, three sites | **1.96× · 2.32× · 4.64×** | as above |

**1.051 km² of coast converted against a 0.134 km² flip-flop floor — 7.9× the noise.** The inland
control moves 2.9% against the coast's 23.3%, so the change is coastal rather than a processing
artefact affecting the whole scene.

## ⚠ Why the 42-year archive is load-bearing

| record | span | signal / floor |
| --- | --- | --- |
| Landsat | 43 years | **7.9×** |
| Sentinel-2 | 12 years | **1.4×** — fails the registered bar |

**The same coast, the same method, and only one of them supports the claim.** A 12-year record here
does not produce a weaker version of this finding; it produces no finding.

## The feasibility result — a separable section, and it is the transferable half

| quantity | value | note |
|---|---|---|
| coast required for ONE disjoint null draw | **33.00 km** | 2·k·r + 2·ΣR, k=3, ΣR=7.5, r=3.0 |
| coast Jordan has | **29.21 km** | measured |
| shortfall | **3.79 km** | the design cannot be run, at any budget |

⚠⚠ **A spatial-control design for this question needs 33.00 km of coastline and Jordan has 29.21.**
Not "we lack the data" — **the design cannot be constructed**, because the country is shorter than
the minimum separation the null draws require. No budget, sensor or method changes that.

**This generalises to every small-coastline state**, and it is worth more outside Jordan than the
chronology is: it tells anyone attempting a coastal control design how much coast they need before
they start.

## ⚠ What this is not

**Not a causal attribution.** Conversion is measured; what drove it is not in these data.

**Not a Reserve-scale statement** without restating the scope — the gazetted corridor is 3.03 km²
and the stretch box is 84.9 km², and a conversion figure over one is not a figure over the other.

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.coastal --write`. Every figure above comes from that command; none is typed in here.

# Detection limits and the 'no' answers — what cannot be measured here, and why

> **Status:** GENERATED — do not hand-edit; fix the command and re-run  
> **Regenerate with:** `python -m aqaba_chl.deliverables.measurability --write`  
> **Scope:** RESERVE  
> **Provenance tier:** ORIGINATE — we measured it  
> **Fitness:** FIT for writing a marine-monitoring procurement spec for this coast; NOT FIT as a statement about other basins — every limit here is measured on this water  
> **Audience:** anyone about to procure marine monitoring for the Gulf of Aqaba  
> **Generated:** 2026-08-10

**Five variables are closed with a measured mechanism, and two of those closures are physical
rather than technical.** This page exists so that somebody about to procure marine monitoring for
this coast does not spend the budget discovering them.

⚠ **This is an assembly artefact.** Every figure is quoted from `NUMBERS.md` and its own command;
nothing is computed here.

## Summary

| variable | the number that closes it | what would work instead |
|---|---|---|
| oil and surface films | 700 m² — 143× below the floor | drone survey on call |
| turbidity | 1.16–1.60× the noise floor · glint removes 67.3% of scenes · August has ZERO clear scenes in 9.6 years | an in-water turbidity meter at the stations that matter |
| underwater light (Kd) | Kd spans 0.023–0.050 m⁻¹ against ±30–40% retrieval error — the error bar is the entire signal | PAR sensors in water |
| benthic change | 11.2% of the visible area per winter step · only 29.7% of the Reserve is optically visible | higher-resolution imagery |
| thermal refugia | land adjacency −0.578 K per 100 m (ρ = −0.705, p = 1.2e-22) over a 350 m-wide reserve | an instrument whose footprint fits inside 350 m — **in-water loggers do** |

## One page per closed variable

### oil and surface films

**The question.** Can we detect oil spills on this coast from satellite SAR?

**What was tested.** the 2022 spill that oiled reef, against the measured SAR detection floor

**The number.** **700 m² — 143× below the floor**

**The mechanism.** SAR detects a slick by its damping of capillary waves. A 700 m² film in a sheltered gulf does not damp enough sea surface to register above speckle, and the floor is set by the sensor's resolution cell, not by processing.

**What would work instead.** drone survey on call · shore watch · mandatory vessel reporting — *low — a drone and a rota, not a satellite contract*

### turbidity

**The question.** Can we monitor turbidity optically over this water?

**What was tested.** signal against the scene-to-scene noise floor, and glint rejection per month

**The number.** **1.16–1.60× the noise floor · glint removes 67.3% of scenes · August has ZERO clear scenes in 9.6 years**

**The mechanism.** The water is exceptionally clear, so the turbidity signal is small; the sun geometry over a narrow N–S gulf puts specular glint in the sensor for most of the summer. The blind month is a geometry problem, not a cloud problem.

**What would work instead.** an in-water turbidity meter at the stations that matter — *a few hundred dollars per unit*

### underwater light (Kd)

**The question.** Can satellite Kd support a light-climate or clarity trend here?

**What was tested.** the retrieved Kd range against the published retrieval error

**The number.** **Kd spans 0.023–0.050 m⁻¹ against ±30–40% retrieval error — the error bar is the entire signal**

**The mechanism.** Not an implementation limit. The dynamic range of the quantity over this water is smaller than the uncertainty of the retrieval, so no processing chain separates signal from error. More effort cannot fix a ratio.

**What would work instead.** PAR sensors in water · or the existing Secchi programme, which already sees it — *near zero — the Secchi programme exists and runs*

### benthic change

**The question.** Can we detect year-on-year benthic change in the Reserve optically?

**What was tested.** the per-winter detection limit against the optically visible share of the Reserve

**The number.** **11.2% of the visible area per winter step · only 29.7% of the Reserve is optically visible**

**The mechanism.** Depth and the 20 m pixel between them limit what can be seen at all, and the winter-to-winter noise sets the smallest change that is distinguishable from it. A real 5% loss over the visible third is invisible.

**What would work instead.** higher-resolution imagery · or in-water survey transects — *moderate — commercial tasking, or diver time*

### thermal refugia

**The question.** Are there persistent cool refugia inside the Reserve?

**What was tested.** the spatial pattern, its reproducibility, and the pre-registered land-adjacency confound

**The number.** **land adjacency −0.578 K per 100 m (ρ = −0.705, p = 1.2e-22) over a 350 m-wide reserve**

**The mechanism.** A 100 m TIRS footprint a hundred metres from a desert coast carries land radiance in its point-spread function. The pattern is a gradient in MEASUREMENT QUALITY, not in the sea.

**What would work instead.** an instrument whose footprint fits inside 350 m — **in-water loggers do** — *low — loggers are cheap; the constraint is servicing them*

## ⚠⚠ The two physical impossibilities

These are not resolution problems and no sensor improvement addresses them.

| what | why | consequence |
|---|---|---|
| underwater sediment from flood events | **hyperpycnal flow** — sediment-laden water denser than seawater sinks and travels along the bed | there is no surface expression to observe, at any resolution |
| desalination brine at depth | **brine is denser than seawater and sinks** | the surface thermal plume is real and partial; the impact layer is in-water only |

**Both are the same physics:** a plume denser than the water it enters sinks. What a satellite sees
is the surface, and the surface is where these signals are not. ⚠ Reading either as "not yet
detectable" would be a category error — they are **not detectable in principle from orbit**, and a
monitoring design that waits for a better sensor waits forever.

## ⚠⚠ Methods — how each null was tested for implementation failure first

**A null indicts the implementation as well as the hypothesis.** Every closure above was put
through the same three questions before it was recorded:

1. **Does the test have the power to see the effect?** A detection limit is quoted against a
   measured noise floor, never against an assumed one.
2. **Would a known-positive have been caught?** Where a documented effect exists, the same code is
   pointed at it — a checker that finds nothing everywhere has told you nothing anywhere.
3. **Was the confound registered before the run?** A confound named after seeing the map is a
   choice; named before, it is a test.

### The worked example — thermal refugia, and why it is the one that matters

The refugia analysis produced **a textbook result**: spatial sd **0.620 K** against a 0.0048 K
noise floor, and odd-year against even-year maps correlating at **r = 0.999** over 142 cells. It
passed reproducibility, it passed noise, and it looked like a finding.

⚠⚠ **It was killed by a confound registered before any scene over the Reserve was read** — §6 of
the pre-registration required testing the pattern against distance-from-land. That test returned
**ρ = −0.705, p = 1.2e-22, −0.578 K per 100 m**: cool far from shore, warm near it. The pattern is
land radiance in the instrument's point-spread function.

**Nothing in the result itself would have caught this.** An r = 0.999 reproducibility is exactly
what a stable instrumental artefact produces — reproducibility measures *consistency*, and an
artefact is perfectly consistent. Only the registration caught it.

⚠ **And the registered fix could not be applied**: a 1 km land buffer would delete a 350 m-wide
reserve entirely. So the census reports cell counts at four distances rather than choosing one
after seeing the map — because choosing afterwards is the search this project prices into a
permutation test.

**Rejected: picking a distance threshold that removes the gradient.** That converts a
measurement-quality artefact into a result, and it is the single most available mistake here.

## What this report is for

**A closed variable is a result.** Each row above tells a procurement officer what not to buy, what
to buy instead, and roughly what it costs — which is worth more than a weak positive and very much
cheaper than finding out after the contract is signed.

---

Generated 2026-08-10 by `python -m aqaba_chl.deliverables.measurability --write`. Every figure above comes from that command; none is typed in here.

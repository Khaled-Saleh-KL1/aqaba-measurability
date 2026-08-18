# Standalone findings

Two measured findings written for an audience outside this project. Both concern **other people's
records and maps, not our own results** — one is a break in a national monitoring programme's
instrument series, the other is what the world's reference benthic product does and does not say
about the Jordanian coast. They live in their own folder because neither is a claim about
anything this project built, and neither should be read as one.

Both are reproducible from a command, and both were written to be handed to the organisation
concerned.

| File | What it is | Status |
| --- | --- | --- |
| [nmp-fluorometer-discontinuity.md](nmp-fluorometer-discontinuity.md) | The Seapoint fluorescence channel in the Israel NMP Gulf of Eilat `Station_*.xls` casts contains **at least two undisclosed discontinuities** — a ~77× level change rolled out station by station across eleven months of 2008–09, and a further drift-then-step through late 2011 into 2012 — with **no corresponding change in the bottle chlorophyll measured on the same casts**. Measured 2026-08-06 over 509 casts, 4 stations, 2004–2018. Any interannual statistic computed from raw fluorescence across these boundaries is measuring the instrument | current |
| [seagrass-mapping-gap.md](seagrass-mapping-gap.md) | The Allen Coral Atlas maps **two seagrass polygons totalling 800 m² across the entire Jordanian coast** — against the one ecosystem UNESCO's conservation-status assessment rated *Fair*. Measured 2026-08-08, `python -m aqaba_chl.benthic.gate_f1`. Addressed to ASEZA and to anyone planning monitoring for the Aqaba Marine Reserve | current |

## Why the fluorometer note matters to this repository

It is not only a finding about somebody else's data. **It nearly produced a false positive in our
own work, at p = 0.0026, in the registered direction of a pre-registered hypothesis** — a
recalibration step that happened to line up with genuinely deeper winter mixing in the same early
years. The tell was that bottle chlorophyll over the identical casts showed no step at all. A
pre-registered sign does not protect against a confounded response variable; that lesson is the
reason [`../preregistrations/README.md`](../preregistrations/README.md) carries a warning of its
own.

**We are downstream users reporting an observation.** Neither document owns the record it
describes. What this project itself measured is in [`../../NUMBERS.md`](../../NUMBERS.md), with
the derivations in [`../../RESULTS.md`](../../RESULTS.md); the per-stream reliability pages are in
[`../qc/`](../qc/).

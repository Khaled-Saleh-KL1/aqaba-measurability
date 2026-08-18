"""Variable F — benthic change over the Aqaba Marine Reserve.

Scoped in ``docs/briefs/benthic-change-brief.md``; pre-registered in
``docs/preregistrations/benthic-preregistration.md``. Module map::

    reserve.py   the gazetted Aqaba Marine Reserve boundary, and the 350 m marine band
    gate_f1.py   what already exists — Allen Coral Atlas coverage, classes, dates
    gate_f2.py   optical depth limit, and the fraction of the Reserve that is visible
    gate_f3.py   annual winter composites, the noise floor, and year-to-year variation
    gate_f4.py   the change field, cross-checked against the Atlas

⚠ **This is Layer 1 change detection, not habitat mapping.** No field data exist for this coast —
no drone surveys, no photo transects, no benthic cover records — so no pixel may be labelled with
a habitat class. "These pixels changed spectrally between 2016 and 2026" needs no labels; "this
pixel is coral" does. Every output says so.

⚠ **The Allen Coral Atlas already maps this coast at 5 m.** Nothing here may be described as
producing a benthic map. What is genuinely open is *change over time* — the Atlas is a handful of
epochs, not a series — and *local validation of a globally trained product*.
"""

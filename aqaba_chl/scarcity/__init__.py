"""Testing "scarcity sets the sign" — does the limiting resource come from below?

Implements ``docs/briefs/scarcity-hypothesis-workorder.md``. The claim under test is that the sign
of the between-year temperature-chlorophyll correlation is set by WHERE the limiting resource
comes from: if it arrives from below by mixing (nitrate, phosphate, silicate) stratification
cuts supply and the sign is negative; if it arrives from above or sideways (light, dust iron,
shelf iron) stratification only helps and the sign is positive.

⚠ **The correlation values live in** :mod:`aqaba_chl.scarcity.correlations` **and nothing in
the classification path may import them.** Section 4 of the work order requires the regime
rule to be written and applied blind, because a previous result in this project was killed by
a post-hoc threshold search. The separation is enforced by a test, not by discipline.
"""

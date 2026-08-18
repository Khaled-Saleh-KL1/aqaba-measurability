"""Aqaba-only analysis — the whole-gulf studies that no other basin can support.

These modules read ``data/processed/daily_analysis.parquet`` and the in-situ record, both of which
exist for this basin and nowhere else. Cross-basin work lives in :mod:`aqaba_chl.basins`.

    drivers.py     the all-parameter screen over every candidate driver of chlorophyll
    headline.py    the OC-CCI headline series and its validation gate
    subsurface.py  infer the deep chlorophyll maximum from surface-observable variables

⚠ ``subsurface.py`` has no ``__main__`` driver, so ``data/processed/subsurface_analysis.json``
cannot currently be regenerated from a command. That is a known defect, recorded in
``data/README.md`` and ``FINDINGS.md`` §7 — not an invitation to delete the module, which is the
only surviving description of how that result was produced.
"""
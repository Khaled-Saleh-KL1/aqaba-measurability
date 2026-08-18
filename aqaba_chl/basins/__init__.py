"""Cross-basin work — the same measurement repeated over 23 basins, not over Aqaba.

Everything here answers "does the Aqaba result generalise?", which is a different question from
anything in :mod:`aqaba_chl.gulf`. Keep the distinction: a module that reads
``data/processed/daily_analysis.parquet`` is Aqaba-only and belongs in ``gulf/``; a module that
iterates :data:`aqaba_chl.regions.REGIONS` belongs here.

    battery.py             the shared cross-basin battery — anomaly, daily and stack helpers
    latitude_signflip.py   does the sign of the SST-chlorophyll link flip with latitude?
    heatwaves.py           marine heatwaves across the 23 basins, from the CRW daily cell
    regimes_v1.py          the ORIGINAL limitation-regime classification (superseded, retained)
    regimes_v2.py          the amended rule, from the annual MINIMUM surface nitrate

⚠ **Three classification rules exist and only one is live.** ``regimes_v1`` is kept because it is
the pre-registered rule that was applied before its clause 1 was found inverted; ``regimes_v2``
records the amendment and was never applied at scale; :mod:`aqaba_chl.scarcity.classify` is the one
the current results use. They are deliberately NOT merged — the redundancy is the record.
"""
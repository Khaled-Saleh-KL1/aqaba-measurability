"""Satellite and driver ingest. **Owner: Dev A.**

Fill this in:

    gridded.py   L3/L4 chlorophyll + SST -> data/processed/goa_gridded.zarr    task A2
    l2.py        L2 swath per sensor -> data/interim/l2/<sensor>/YYYY/         task A3

Both must produce data satisfying :func:`aqaba_chl.schema.validate` (gridded) or preserve
``l2_flags`` untouched (swath). Never gap-fill, interpolate or smooth during ingest —
task B2 is measuring exactly how many observation days exist, and any filling here
corrupts that measurement invisibly.
"""

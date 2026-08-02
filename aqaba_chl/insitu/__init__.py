"""In-situ ground truth and validation. **Owner: Dev C.**

Fill this in:

    nmp.py        load_nmp(raw_dir) -> tidy long DataFrame           task C1
    matchup.py    build_matchups(sat, insitu, **protocol)           task C2
    validate.py   R2/RMSE/bias per sensor x algorithm x season      task C3

This is the project's **only independent ground truth**. Everything else is satellite
data, and a model trained on satellite chlorophyll and validated against satellite
chlorophyll has been shown to reproduce another algorithm's output, not reality.
"""

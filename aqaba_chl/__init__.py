"""Chlorophyll-a anomaly forecasting for the northern Gulf of Aqaba.

Plan: ``docs/plans/aqaba-chl-forecast.md``. Task files: ``docs/tasks/`` (gitignored —
ask the team lead for yours).

Module map — each stub names the task that fills it:

    config        region, sensors, seasons, paths                    A1  ✅ done
    schema        the gridded-data contract                          A1  ✅ done
    fixtures      synthetic data satisfying the contract             A1  ✅ done
    ingest/       satellite and driver ingest                        A2, A3
    masks/        quality flags, land buffer, depth                  B1
    census        the usable-pixel measurement (gate G1)             B2
    retrieval     OC3/OC4 vs Color Index chlorophyll                 B3
    insitu/       NMP in-situ, matchup, validation                   C1, C2, C3
    baselines     climatology, persistence (gate G2)                 D1
    features      the lookahead-safe feature matrix                  D2
    model         quantile forecast + CRPS scoring                   D3
    registry      append-only forecast archive                       E1
    app/          Streamlit dashboard                                E2
    run           the unattended operational loop                    E3
"""

__version__ = "0.1.0"

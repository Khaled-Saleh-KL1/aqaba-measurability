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
    demo          generated offline one-page measurement brief       D2  ✅ done
    registry      append-only forecast archive                       E1  ✅ done
    app/          Streamlit dashboard                                E2
    run           the unattended operational loop                    E3
    sources/      the multi-source inventory — every stream we
                  ingest but did not measure (Gate 1 probes)         ✅ done

⚠ The map above is the original A-E plan and does NOT list the per-variable gate packages
(``thermal/``, ``benthic/``, ``coastal/``, ``light/``, ``flood/``, ``sar/``, ``scarcity/``,
``turbidity/``), which arrived later and are indexed by variable in ``RESULTS.md`` rather than
by task. ``sources/`` is listed here because it is a layer, not a variable: it sits beside
``ingest/`` and answers *what exists* before any gate runs.
"""

__version__ = "0.1.0"

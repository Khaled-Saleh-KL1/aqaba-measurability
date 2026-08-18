"""Measurement and quality control for the northern Gulf of Aqaba.

Started as a chlorophyll-anomaly forecast; a 1-7 day nowcast shipped, and most of the work became
measuring what a satellite can and cannot resolve over this water. See ``../FINDINGS.md``.

Layout — three kinds of thing, and the distinction is worth keeping:

    LAYERS (what exists, and whether it can be trusted)
      config        regions, sensors, seasons, scope tags, every path
      schema        the gridded-data contract
      fixtures      synthetic data satisfying that contract - plausible, never reportable
      regions       the 23-basin register; its dotted path is published provenance
      planetary     Planetary Computer scene access, shared by four gate packages
      sources/      Gate 1 probes: every stream we ingest but did not measure
      ingest/       satellite and driver ingest into the gridded store
      insitu/       NMP CTD casts and pier records, 2004-2018, and what is derived from them
      qc/           QARTOD and known-answer tests; one reliability page per stream

    THE FORECAST (the one product that shipped)
      nowcast       climatology plus shrunk persistence
      verification  the forecast-vs-outcome log and its three leakage guards
      skill_estimand  what "skill" is defined to mean here, and the bootstrap around it
      registry      the append-only forecast archive
      olci          the second sensor, and whether adding it helps
      p0_weekly_rescore  the re-score that retired the project's own headline

    THE STUDIES (what was measured, and mostly what could not be)
      gulf/         Aqaba-only analysis - drivers, headline series, subsurface structure
      basins/       the same measurement over 23 basins: does Aqaba generalise?
      thermal/ benthic/ coastal/ light/ flood/ sar/ turbidity/ scarcity/
                    one package per variable, each gated before anything is built on it
      deliverables/ the artefact writer - refuses to emit without command, scope and fitness
      figures/ site/ demo   the presentation layer; no number is typed in, all are read

⚠ Every ``python -m`` entry point is listed in ``README.md`` beside this file.
"""

__version__ = "0.1.0"

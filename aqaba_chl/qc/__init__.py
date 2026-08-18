"""The quality-control layer — every stream, ours included, before it means anything.

    python -m aqaba_chl.qc.cross_sensor        # the first application: Landsat 8 vs 9
    python -m aqaba_chl.qc.report --write      # a measurement-reliability page per stream
    python -m aqaba_chl.qc.report --stream crw # ... or one of them

⚠ Every command above needs the ``qc`` extra (``pip install -e ".[qc]"``); without ``ioos_qc``
the run stops part-way with ``ModuleNotFoundError``.

THE PRODUCT IS ``docs/qc/``, ONE PAGE PER STREAM
-------------------------------------------------
:mod:`aqaba_chl.qc.report` is the foundation brief's §6 deliverable — *"a one-page
measurement-reliability report per stream. That artefact is the product."* It runs both families
of check below against every stream in :mod:`aqaba_chl.qc.streams` and writes
``docs/qc/<stream>.md``. Fifteen streams are registered; nine have a series on disk and the other
six each carry a page saying **which kind** of absent they are.

⚠ **Pointing this layer at data for the first time found three faults in the layer itself**, all
in the same week it was written and none of them visible until a page existed to print a flag
count. They are documented where they live rather than in a changelog: the
seconds-versus-observations conversion in :mod:`~aqaba_chl.qc.qartod`, the RLR-versus-metric datum
in :func:`~aqaba_chl.qc.qartod.sea_level_metric`, and the mean-versus-median statistic in
:func:`~aqaba_chl.qc.checks.era_step`. The last one reported *"no detectable step"* across the
77x fluorometer discontinuity this project documented itself.

WHY THIS RUNS ON OUR OWN DATA FIRST
-----------------------------------
The obvious use of a QC layer is to police what other people send us. It is deliberately not the
first use. **The Landsat cross-sensor problem is itself a quality-control problem** — a suspected
step at an instrument boundary, which the standing rule says to test with a within-era slope — so
running the layer on our own 100 m thermal record is both the strongest possible demonstration of
it and the prerequisite for the marine-heatwave variable. A tool that has only ever been pointed
outward is a tool nobody has tested.

It found a real one on first use: :mod:`aqaba_chl.qc.cross_sensor` measures **Landsat 8 running
warmer than Landsat 9 by about +0.28 K** over their common period, which is roughly 2.5x the
0.112 K per-pixel spatial noise floor and would propagate straight into any Degree Heating Week
accumulation that mixed the two.

TWO FAMILIES OF CHECK, AND THEY ARE NOT INTERCHANGEABLE
--------------------------------------------------------
```text
  QARTOD          community-standard, per-observation, stream-agnostic
  (qartod.py)     gross range · spike · rate of change · flat line · climatology
                  -> flags INDIVIDUAL VALUES.  Uses ioos_qc; we do not reimplement it.

  PROJECT         learned here, the hard way, per-series
  (checks.py)     era/step + within-era slope · two-routes · sentinel values ·
                  grid-vs-instrument resolution · declared-CRS · drift & biofouling
                  -> flags a SERIES, or a claim about one.  No library does these.
```

⚠ **A stream that passes QARTOD can still be unusable.** Every value in the NMP fluorometer record
was inside its gross range; the defect was a station-by-station discontinuity rolling out over
eleven months. Every value CRW publishes is a plausible temperature; the defect is that the header
and the data disagree on date order. **QARTOD tests values. The project checks test the story the
values are telling.** Running only the first family is the failure this module exists to prevent.

⚠ **A flag is not a deletion.** Nothing here drops data. Every check returns flags and a written
verdict, and the decision to exclude is taken by the gate that consumes the stream, in the open.
"""

from __future__ import annotations

from enum import IntEnum


class Flag(IntEnum):
    """QARTOD flag values, reused for the project checks so one vocabulary covers both.

    ⚠ ``SUSPECT`` and ``FAIL`` are different claims. ``SUSPECT`` says *a human should look*;
    ``FAIL`` says *this value is wrong*. Collapsing them into "bad" is how a conservative spike
    test ends up deleting a real bloom.
    """

    GOOD = 1
    NOT_EVALUATED = 2
    SUSPECT = 3
    FAIL = 4
    MISSING = 9


#: The six project-specific checks, in the order :mod:`aqaba_chl.qc.report` runs them, each with
#: the incident that put it here. The provenance is not decoration — it is why the check survives
#: review when someone asks whether it is worth the runtime.
PROJECT_CHECKS: dict[str, str] = {
    "era_step": "NMP fluorometer: two undisclosed breaks, one rolling out station by station "
                "over eleven months. A step alone is not an artefact; a step with no within-era "
                "slope is.",
    "two_routes": "Kd matchups projected at 54 from a proxy product, actually 12 on the real one.",
    "sentinel": "29 Secchi zeros, all-zero OPeNDAP arrays, exact zeros in the fluorometer record, "
                "and PSMSL's -99999 — all syntactically perfect measurements.",
    "grid_vs_instrument": "Landsat surface temperature delivered on a 30 m grid from a 100 m "
                          "instrument; a pixel count off by 12.8x.",
    "declared_crs": "The AMR Management Plan's boundary table, labelled UTM, is Jordan "
                    "Transverse Mercator. Three candidate CRSs each put the reserve in a "
                    "different country.",
    "drift": "The failure mode any in-water deployment will have, and the reason a sensor team "
             "needs this layer at all.",
    "era_boundary": "NMP Secchi: a series that climbs 2 m inside each era and RESETS 1.97 m "
                    "between them. era_step saw nothing because a sawtooth has equal era means "
                    "by construction. A second SHAPE of artefact, not a second statistic.",
}

__all__ = ["PROJECT_CHECKS", "Flag"]

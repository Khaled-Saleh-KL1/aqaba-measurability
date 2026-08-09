"""Guards for the cross-sensor harmonisation deliverable.

The three failure modes the note exists to prevent: an offset published without the overlap that
produced it (unusable by a reader), an accumulation carried across an open instrument boundary
(the −0.811 K step summed rather than corrected), and the two conflated with a heatwave statistic.
The archive variants are gitignored, so the archive-dependent tests skip where they are not held.
"""

from __future__ import annotations

import csv
import datetime as dt

import pytest

from aqaba_chl.qc import cross_sensor
from aqaba_chl.thermal import harmonisation, heatwaves


def _archive_held() -> bool:
    return harmonisation.LAND.exists() and cross_sensor.default_series().exists()


requires_archive = pytest.mark.skipif(
    not _archive_held(), reason="the thermal archive variants are gitignored and not on this machine")


@requires_archive
def test_offsets_are_one_row_per_pair_each_with_a_ci_and_an_overlap():
    rows = harmonisation.offset_rows(str(harmonisation.LAND))
    assert rows, "no instrument pairs — the archive has no measurable overlap"
    for o in rows:
        assert {"pair", "offset_K", "ci_lo_K", "ci_hi_K", "overlap_period"} <= o.keys()
        assert o["ci_lo_K"] < o["ci_hi_K"], f"{o['pair']} CI is not lo < hi"
        assert str(o["overlap_period"]).strip(), f"{o['pair']} names no overlap period"
    assert len({o["pair"] for o in rows}) == len(rows), "a pair appears twice"


@requires_archive
def test_the_note_names_an_overlap_period_for_every_offset():
    """An offset with no overlap named is unusable by a reader — the note must carry each one."""
    note = harmonisation.note_markdown(date=dt.date(2026, 8, 9))
    assert "operating period" in note.lower(), "the operating-period method point is missing"
    assert "factor of two" in note, "the headline sentence is missing"
    for o in harmonisation.offset_rows(str(harmonisation.LAND)):
        assert o["overlap_period"] in note, f"{o['pair']}'s overlap period is absent from the note"


@requires_archive
def test_the_land_variant_chain_closes_onto_the_tirs_scale():
    """The deliverable's basis: the LAND variant keeps the ETM+/TIRS overlap, so every instrument
    is placed on the TIRS scale and the harmonisation has a common scale to write."""
    land = heatwaves.chain(str(harmonisation.LAND))
    assert land.closes is True
    assert land.offsets.get("tirs") == 0.0        # TIRS is the datum every other era lands on


def test_chain_refuses_on_a_record_whose_instruments_never_co_operate(tmp_path):
    """The runtime refusal, proved independently of whatever the live archive currently holds — so
    the guarantee survives the archive being recovered or extended. Two instruments with
    non-intersecting operating periods have no offset onto a common scale; `chain()` must return
    closes=False and stop, not let an accumulation sum two uncalibrated instruments across the gap."""
    import pandas as pd

    rows = []
    for yr in range(2000, 2012):            # TM, 2000-2011
        for mth in (2, 5, 8, 11):
            rows.append({"id": f"LT05_L2SP_174040_{yr}{mth:02d}05_02_T1",
                         "date": f"{yr}-{mth:02d}-05", "platform": "landsat-5",
                         "instrument": "tm", "mean_C_common": 22.0, "mean_C_native": 22.0})
    for yr in range(2015, 2021):            # TIRS, 2015-2020 — never overlaps the TM years
        for mth in (2, 5, 8, 11):
            rows.append({"id": f"LC08_L2SP_174040_{yr}{mth:02d}05_02_T1",
                         "date": f"{yr}-{mth:02d}-05", "platform": "landsat-8",
                         "instrument": "tirs", "mean_C_common": 24.0, "mean_C_native": 24.0})
    p = tmp_path / "synthetic_open.csv"
    pd.DataFrame(rows).to_csv(p, index=False)

    c = heatwaves.chain(str(p))
    assert c.closes is False
    assert c.unlinked, "an instrument with no overlapping neighbour must be reported as unlinked"


@requires_archive
def test_write_produces_both_artefacts_and_the_csv_carries_the_overlaps(tmp_path):
    paths = harmonisation.write(tmp_path, date=dt.date(2026, 8, 9))
    assert {p.name for p in paths} == {"offsets.csv", "harmonisation_note.md"}
    with (tmp_path / "offsets.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert rows and all(r["overlap_period"] for r in rows)
    assert list(rows[0].keys()) == list(harmonisation.OFFSET_COLUMNS)

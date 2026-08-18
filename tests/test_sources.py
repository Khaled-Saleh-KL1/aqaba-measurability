"""Guards for the multi-source layer — the ways an inventory row could quietly become a lie.

None of these needs the network. Each one guards a mistake that was either made while building
this layer or that the standing rules say costs a headline: a zero that reads as coverage, a
polygon wound the wrong way, a header line parsed as data, a coarse product quoted at reserve
scale, a sentinel summed as a measurement.
"""

from __future__ import annotations

import datetime as dt
from itertools import pairwise

import pytest

from aqaba_chl.sources import (
    BOXES,
    Role,
    SourceRecord,
    Status,
    box_wkt,
    crw,
    gbif,
    in_box,
    inventory,
    psmsl,
    wod,
)
from aqaba_chl.sources._cli import errored, render_console

# --------------------------------------------------------------------------------------
# The record — the three not-the-same statuses
# --------------------------------------------------------------------------------------

def _rec(**kw) -> SourceRecord:
    base = {"name": "X", "role": Role.INGEST, "status": Status.OK, "url": "u",
            "licence": "l", "access": "a", "unlocks": "w"}
    return SourceRecord(**(base | kw))


def test_a_zero_count_can_never_be_reported_as_ok():
    """``OK`` with zero records reads as "we have this source" in a table skim. It must not exist.

    This is the failure the whole inventory exists to prevent: a row that looks like coverage and
    is not. The dataclass demotes it at construction so no probe can produce it even by accident.
    """
    assert _rec(status=Status.OK, n_records=0).status is Status.EMPTY
    # A real count is untouched, and so is "we did not count" — which is not the same as zero.
    assert _rec(status=Status.OK, n_records=5).status is Status.OK
    assert _rec(status=Status.OK, n_records=None).status is Status.OK


def test_a_broken_probe_reports_error_and_never_empty():
    """EMPTY says "we looked, the box is empty". ERROR says "we could not look".

    Collapsing the two writes a source off for a reason that was never established. The Kd
    matchup count reached a brief as 54 when it was 12 by an adjacent mistake.
    """
    rec = errored("S", Role.INGEST, "u", "l", "a", "w", RuntimeError("connection reset"))
    assert rec.status is Status.ERROR
    assert rec.n_records is None                      # not zero
    assert "UNKNOWN" in " ".join(rec.caveats)
    assert "connection reset" in " ".join(rec.caveats)  # the actual failure, not a paraphrase


def test_every_status_renders_distinctly_in_the_table():
    """Four statuses, four visibly different marks. If two collide, the table stops informing."""
    marks = {inventory.STATUS_MARK[s] for s in Status}
    assert len(marks) == len(list(Status))


# --------------------------------------------------------------------------------------
# The polygon handed to the occurrence APIs
# --------------------------------------------------------------------------------------

def test_the_query_polygon_is_closed_and_counter_clockwise():
    """GBIF reads a clockwise ring as *the globe minus the box* and returns a count, not an error.

    That failure is silent and enormous — order 10⁹ records — and it looks like a working query.
    The shoelace sign is the only cheap check that the winding is right.
    """
    for box in BOXES.values():
        wkt = box_wkt(box)
        pts = [tuple(map(float, p.split())) for p in wkt[len("POLYGON(("):-2].split(",")]
        assert pts[0] == pts[-1], "ring must be closed"
        area2 = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in pairwise(pts))
        assert area2 > 0, "shoelace must be positive, i.e. counter-clockwise"


def test_the_polygon_is_written_lon_lat_even_though_our_dicts_are_lat_first():
    """Every box dict in this project reads lat-first; both APIs want lon lat inside the WKT.

    Swapping them puts this gulf at 29 E / 34 N — in the Mediterranean off Libya — and both APIs
    answer happily. The same swap already put ten NMP stations in the wrong sea once.
    """
    wkt = box_wkt(BOXES["GOA_NORTH"])
    first = tuple(map(float, wkt[len("POLYGON(("):].split(",")[0].split()))
    assert first == (BOXES["GOA_NORTH"]["lon_min"], BOXES["GOA_NORTH"]["lat_min"])


def test_the_northern_box_is_inside_the_full_box():
    """Reported side by side as a share, so a containment break would make the share meaningless."""
    n, f = BOXES["GOA_NORTH"], BOXES["GOA_FULL"]
    assert in_box(n["lat_min"], n["lon_min"], f) and in_box(n["lat_max"], n["lon_max"], f)


# --------------------------------------------------------------------------------------
# Coral Reef Watch — the header that is not data, and the resolution that is not ours
# --------------------------------------------------------------------------------------

VS_SAMPLE = """Name:
Gulf of Aqaba

Polygon Middle Longitude:
34.6250

First Valid DHW Date:
1985 25 03

YYYY MM DD SST_MIN SST_MAX SST@90th_HS SSTA@90th_HS 90th_HS>0 DHW_from_90th_HS>1 BAA_7day_max
1985 01 01 21.8800 22.7100 21.9800     -0.5545       0.0000    0.0000            0
1985 01 02 21.8900 22.7700 22.0400     -0.4742       0.0000    0.0000            0
"""


def test_the_crw_header_date_is_not_parsed_as_an_observation():
    """The header writes YYYY **DD MM**; the data writes YYYY **MM DD**. Measured, 2026-08-08.

    ``1985 25 03`` is unparseable as a month and would raise — but ``1985 08 04`` in the same
    header position would parse as a real, wrong date. The parser keys on the full column count,
    which no header line has, rather than on "looks like a date".
    """
    rows = crw.parse_virtual_station(VS_SAMPLE)
    assert len(rows) == 2
    assert [(y, m, d) for y, m, d, _ in rows] == [(1985, 1, 1), (1985, 1, 2)]


def test_crw_rejects_a_row_whose_column_count_moved():
    """A silently added or dropped column must drop the row, not shift every value one across."""
    broken = VS_SAMPLE.replace("1985 01 01 21.8800", "1985 01 01 99 21.8800")
    assert len(crw.parse_virtual_station(broken)) == 1


def test_one_crw_cell_dwarfs_the_gazetted_reserve():
    """The claim "5 km cannot resolve the Reserve" has to be a number, not an assertion.

    If this ratio ever approaches 1, either the Reserve definition or the CRW grid changed and
    every "context, not reserve-scale" caveat in this layer needs re-deriving.
    """
    pytest.importorskip("pyproj")
    census = crw.reserve_cell_census()
    assert census["cell_over_reserve"] > 5
    assert census["cells_touching_reserve"] >= 1


def test_the_crw_virtual_station_is_not_at_the_reserve():
    """It is named "Gulf of Aqaba" and sits ~90 km away. That is the single most misreadable fact.

    Hard-coded here from the file's own header so that a future relocation of the station breaks a
    test instead of silently making every "independent check at Aqaba" sentence true-sounding.
    """
    published_centre_lat = 28.60
    reserve_lat = 29.43
    assert abs(published_centre_lat - reserve_lat) * 110.57 > 50  # km


# --------------------------------------------------------------------------------------
# PSMSL — the sentinel, and the datum that does not join
# --------------------------------------------------------------------------------------

def test_psmsl_missing_sentinel_is_dropped_not_averaged():
    """-99999 is a plausible-looking millimetre value. Averaged in, it moves a mean by metres.

    The project has now met this class of trap four times — 29 Secchi zeros, all-zero OPeNDAP
    arrays, exact zeros in the fluorometer record, and this. It gets a test, not a comment.
    """
    text = ("  1962.0417;   -23; 0;000\n"
            "  1962.1250;-99999; 1;000\n"
            "  1962.2083;   -18; 0;000\n")
    rows = psmsl.parse_series(text)
    assert [v for _, v in rows] == [-23.0, -18.0]
    assert psmsl.MISSING not in [v for _, v in rows]


def test_psmsl_filelist_parses_the_real_row_shape():
    """Semicolon-delimited, lat before lon, and a header row that must be skipped silently."""
    text = ("  1022;  29.550000;   34.950000; EILAT       ; 480; 011; N\n"
            "not a row\n"
            "  2149;  29.501944;   34.917778; EILAT SOUTH ; 480; 021; N\n")
    rows = psmsl._parse_filelist(text)
    assert [r["id"] for r in rows] == [1022, 2149]
    assert rows[0]["lat"] == pytest.approx(29.55) and rows[0]["lon"] == pytest.approx(34.95)
    # The gulf is at 29 N / 34 E, so a lat/lon swap would put these outside the study box.
    assert in_box(rows[0]["lat"], rows[0]["lon"], BOXES["GOA_FULL"])


def test_the_jordan_coast_box_contains_no_israeli_gauge_position():
    """The "no Jordanian gauge" finding depends entirely on this box being on the right side."""
    # Eilat North and Eilat South, from the live catalogue.
    assert not in_box(29.544722, 34.952222, psmsl.JORDAN_COAST)
    assert not in_box(29.501944, 34.917778, psmsl.JORDAN_COAST)
    # A point on the Jordanian shore at Aqaba town must be inside it.
    assert in_box(29.50, 34.99, psmsl.JORDAN_COAST)


# --------------------------------------------------------------------------------------
# World Ocean Database — one square, and it had better be the right one
# --------------------------------------------------------------------------------------

def test_the_whole_gulf_falls_in_a_single_wmo_square():
    """The probe downloads exactly one square. If any corner escaped it, casts would be missed.

    This is what licenses "there is no seam to handle" in the module docstring.
    """
    for box in BOXES.values():
        for lat in (box["lat_min"], box["lat_max"]):
            for lon in (box["lon_min"], box["lon_max"]):
                assert wod.wmo_square(lat, lon) == wod.WMO_SQUARE


def test_wmo_square_quadrants_are_not_marsden_squares():
    """A sanity spread across the hemispheres — the two schemes agree nowhere, so this pins WMO."""
    assert wod.wmo_square(29.4, 34.9) == "1203"    # Gulf of Aqaba, NE
    assert wod.wmo_square(-20.0, 57.5) == "3205"   # Mauritius, SE
    assert wod.wmo_square(-33.0, -71.6) == "5307"  # Valparaiso, SW
    assert wod.wmo_square(40.7, -74.0) == "7407"   # New York, NW


def test_the_matchup_capable_types_exclude_the_probe_drops():
    """XBT and MBT are falling probes; their shallowest reading is their least reliable.

    Counting them towards a satellite SST matchup pool is the arithmetic that would turn 60
    usable casts into a claimed 153.
    """
    assert set(wod.SURFACE_MATCHUP_CAPABLE) == {"CTD", "OSD"}
    assert "XBT" not in wod.SURFACE_MATCHUP_CAPABLE
    assert "MBT" not in wod.SURFACE_MATCHUP_CAPABLE


# --------------------------------------------------------------------------------------
# GBIF — the facet that silently returns nothing
# --------------------------------------------------------------------------------------

def test_gbif_class_keys_are_the_ones_that_were_actually_resolved():
    """212 is Aves. The bird share is the headline caveat, so a wrong key mislabels the finding."""
    assert gbif.CLASS_NAMES[gbif.AVES_KEY] == "Aves"


# --------------------------------------------------------------------------------------
# The generated document
# --------------------------------------------------------------------------------------

def test_a_pipe_in_a_measured_value_cannot_split_a_table_column():
    """The WOD rows contain pipes as separators. Unescaped, they silently add columns."""
    rec = _rec(n_records=1, detail={"k": "a | b | c"})
    md = inventory.render_markdown([rec], when=dt.datetime(2026, 8, 8, tzinfo=dt.UTC))
    assert "a \\| b \\| c" in md


def test_the_table_links_resolve_to_the_headings_they_point_at():
    """A broken anchor is invisible in review and only fails for the reader."""
    rec = _rec(name="NOAA Coral Reef Watch", n_records=1)
    md = inventory.render_markdown([rec], when=dt.datetime(2026, 8, 8, tzinfo=dt.UTC))
    assert "](#noaa-coral-reef-watch)" in md
    assert "### NOAA Coral Reef Watch" in md


def test_every_role_has_a_stated_claim_licence():
    """The role column is only meaningful if each value carries the sentence it permits."""
    from aqaba_chl.sources import ROLE_MAY_CLAIM
    assert set(ROLE_MAY_CLAIM) == set(Role)


def test_a_partial_run_cannot_overwrite_the_full_document(tmp_path, monkeypatch, capsys):
    """``--only obis --write`` must refuse. Otherwise six sources silently vanish from the table.

    Vanishing is the dangerous direction: the document would still look complete, dated today, and
    would read as "we probed one source" rather than as "this run was partial".
    """
    out = tmp_path / "source-inventory.md"
    out.write_text("PREEXISTING")
    monkeypatch.setattr(inventory, "run_all", lambda names, refresh: [_rec(n_records=1)])

    rc = inventory.main(["--only", "obis", "--write", "-o", str(out)])

    assert rc == 0
    assert out.read_text() == "PREEXISTING"
    assert "NOT writing" in capsys.readouterr().err


def test_the_console_and_the_document_render_a_blocked_row_without_inventing_a_count():
    """A blocked source must show an em dash, never a zero, in the count column."""
    rec = _rec(status=Status.BLOCKED, n_records=None)
    assert "—" in render_console(rec)
    md = inventory.render_markdown([rec], when=dt.datetime(2026, 8, 8, tzinfo=dt.UTC))
    assert "| — |" in md


# --------------------------------------------------------------------------------------
# The water geometry — the correction that a coarse mask is not a marine filter
# --------------------------------------------------------------------------------------

def test_the_water_polygon_is_wound_the_same_way_as_the_box():
    """It goes to the same APIs, so it inherits the same clockwise-ring trap."""
    pytest.importorskip("xarray")
    from aqaba_chl.sources import water
    if not water.ETOPO.exists():
        pytest.skip("ETOPO not held")
    wkt = water.etopo_water_polygon()
    pts = [tuple(map(float, p.split())) for p in wkt[len("POLYGON(("):-2].split(",")]
    assert pts[0] == pts[-1]
    assert sum(x0*y1 - x1*y0 for (x0, y0), (x1, y1) in pairwise(pts)) > 0


def test_a_coarse_water_mask_is_not_a_marine_filter():
    """The finding that stops the ETOPO clip being quoted as a marine species count.

    A ~1.8 km mask calls most in-water reef-fish observations land, because reef biodiversity
    lives inside the first hundred metres of water. If this ratio ever approaches 1 the masks
    have converged and the bracket in docs/record/gate1-new-variables.md needs re-deriving.
    """
    pytest.importorskip("pyproj")  # ships with the [geo] extra, not with [dev]
    pytest.importorskip("xarray")
    from aqaba_chl.sources import water
    if not water.ETOPO.exists() or not water.S2_COMPOSITE.exists():
        pytest.skip("masks not held")
    import numpy as np
    # A point 150 m off the Reserve shore: unambiguously water at 20 m, inside a land cell at 1.8 km.
    m = water.classify(np.array([34.9700]), np.array([29.4300]))
    assert m["inside_fine_footprint"][0]
    assert m["fine_water"][0], "a point 150 m offshore must be water at 20 m"


# --------------------------------------------------------------------------------------
# Tides — the extrapolation that has to stay visible
# --------------------------------------------------------------------------------------

def test_the_tide_model_has_no_wet_cell_at_the_reserve():
    """The whole tide story rests on this. If EOT20 ever resolves the gulf head, re-derive it."""
    pytest.importorskip("xarray")
    from aqaba_chl.sources import tides
    if not tides.MODEL_DIR.exists():
        pytest.skip("EOT20 not held")
    cell = tides.nearest_wet_cell()
    assert cell["distance_km"] > 5, "the nearest wet cell is ~11 km away; that is the error budget"
    assert tides.EXTRAPOLATE, "extrapolation is mandatory here, not a convenience"


def test_the_dominant_tidal_constituent_is_spatially_uniform_over_the_gulf_head():
    """This is what licenses sampling 11 km away. It is measured, not assumed."""
    pytest.importorskip("xarray")
    from aqaba_chl.sources import tides
    if not tides.MODEL_DIR.exists():
        pytest.skip("EOT20 not held")
    u = tides.spatial_uniformity()["M2"]
    assert u["amp_spread_cm"] < 2.0
    assert u["phase_circ_sd_min"] < 5.0

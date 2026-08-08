"""PSMSL tide gauges — Gate 1 for Variable I, sea level and tides.

    python -m aqaba_chl.sources.psmsl

Free, open, no account. The whole global station catalogue is two text files, so the gate is
cheap: find every gauge inside the box, then ask of each one *how long, how complete, does it
still report*.

⚠ **There is no Jordanian gauge.** The probe searches the catalogue by coordinate rather than by
name so that this is a measured result and not an assumption about what Aqaba is called in a
station list. Everything PSMSL holds for this gulf is at the Israeli end.

⚠⚠ **PSMSL PUBLISHES MONTHLY AND ANNUAL MEANS. IT CANNOT ANSWER THE QUESTION THIS VARIABLE WAS
ADDED FOR.** The foundation brief wants tide *stage at acquisition time* as a covariate — to test
whether coastal and benthic composites built from scenes at different points in the tidal cycle
are comparable at all. A monthly mean has had the entire tidal signal averaged out of it by
construction. Harmonic analysis needs hourly-or-better water levels, which live at GESLA or
UHSLC, not here. **Reporting a PSMSL record as "we have tides" would be a category error**, and
it is stated here because this module is where someone would make it.

THE DATUM PROBLEM, WHICH IS WHY THE FRAGMENTS DO NOT ADD UP
------------------------------------------------------------
PSMSL publishes two products per station and they are not interchangeable:

    metric (.metdata)   the values as supplied by the national authority
    RLR    (.rlrdata)   reduced to a Revised Local Reference datum, and ONLY RLR values are
                        comparable through time or between stations

A station present in the metric list but absent from the RLR list has **no established datum
continuity**, so its values cannot be joined to anything — including to a later record from a
gauge a few hundred metres away. Splicing metric fragments into one series to manufacture a
longer record is the obvious move here and it is wrong; the probe reports the two memberships
separately so the temptation is visible rather than buried.
"""

from __future__ import annotations

import sys
from itertools import pairwise

from . import BOXES, Role, SourceRecord, Status, in_box
from ._cli import errored, run
from ._http import cache_dir, download

NAME = "PSMSL"
URL = "https://psmsl.org/data/obtaining/"
LICENCE = ("⚠ UNVERIFIED — no licence text was found anywhere on psmsl.org (2026-08-08). "
           "Read the actual terms before any deliverable rests on this source")
UNLOCKS = "sea-level trend, IF a record long enough exists — see the gate verdict below"

RLR_LIST = "https://psmsl.org/data/obtaining/rlr.annual.data/filelist.txt"
MET_LIST = "https://psmsl.org/data/obtaining/met.monthly.data/filelist.txt"
RLR_DATA = "https://psmsl.org/data/obtaining/rlr.annual.data/{sid}.rlrdata"
MET_DATA = "https://psmsl.org/data/obtaining/met.monthly.data/{sid}.metdata"

#: PSMSL's missing-value sentinel. Present in the files as a real-looking number, so a parser
#: that sums without filtering gets an answer in the tens of thousands of millimetres.
MISSING = -99999

#: A conservative floor for "long enough to fit a sea-level trend", in years. Decadal variability
#: dominates shorter records, and the usual references put a robust local trend at 50-60 years.
#: ⚠ The verdict below does not hinge on the exact figure — the fragments here are so far under
#: any convention in use that 20, 30 or 60 all give the same answer.
MIN_YEARS_FOR_TREND = 30

#: Jordan's ~27 km of coast: the eastern shore of the gulf head, from the Israeli border down to
#: the Saudi border. Used only to answer "is any gauge in this catalogue Jordanian", so a coarse
#: box is adequate — but it is written down rather than expressed as an inline inequality, because
#: an unexplained `lon > 34.99` in a filter is indistinguishable from a typo six weeks later.
JORDAN_COAST = {"lon_min": 34.95, "lon_max": 35.05, "lat_min": 29.35, "lat_max": 29.54}


def _parse_filelist(text: str) -> list[dict]:
    """``id; lat; lon; name; coastline; stationcode; quality`` per line, semicolon-delimited."""
    out = []
    for line in text.splitlines():
        parts = [p.strip() for p in line.split(";")]
        if len(parts) < 4:
            continue
        try:
            out.append({"id": int(parts[0]), "lat": float(parts[1]), "lon": float(parts[2]),
                        "name": parts[3], "quality": parts[6] if len(parts) > 6 else ""})
        except ValueError:
            continue  # a header or a malformed row; the catalogue has a few
    return out


def parse_series(text: str) -> list[tuple[float, float]]:
    """``(time, value_mm)`` pairs with :data:`MISSING` dropped.

    Split out of :func:`_series` so the sentinel filter is testable without the network. That
    filter is the whole of the parser's judgement: ``-99999`` is a syntactically perfect
    millimetre reading, and a mean taken over a record that contains a few of them lands tens of
    metres below sea level while still looking like a number.
    """
    rows = []
    for line in text.splitlines():
        parts = [p.strip() for p in line.split(";")]
        if len(parts) < 2:
            continue
        try:
            t, v = float(parts[0]), float(parts[1])
        except ValueError:
            continue
        if v != MISSING:
            rows.append((t, v))
    return rows


def _series(sid: int, kind: str, *, refresh: bool) -> list[tuple[float, float]]:
    """:func:`parse_series` over one station's file. ``kind`` is ``rlr`` or ``met``."""
    url = (RLR_DATA if kind == "rlr" else MET_DATA).format(sid=sid)
    suffix = "rlrdata" if kind == "rlr" else "metdata"
    path = download(url, cache_dir("psmsl") / f"{sid}.{suffix}", refresh=refresh)
    return parse_series(path.read_text())


def probe(*, refresh: bool = False) -> SourceRecord:
    try:
        rlr_path = download(RLR_LIST, cache_dir("psmsl") / "rlr_annual_filelist.txt",
                            refresh=refresh)
        met_path = download(MET_LIST, cache_dir("psmsl") / "met_monthly_filelist.txt",
                            refresh=refresh)
        rlr_ids = {s["id"] for s in _parse_filelist(rlr_path.read_text())}
        catalogue = _parse_filelist(met_path.read_text())
    except Exception as exc:  # noqa: BLE001
        return errored(NAME, Role.INGEST, URL, LICENCE, "psmsl.org filelist.txt", UNLOCKS, exc)

    # Coordinate search, not a name search — see the module docstring.
    found = [s for s in catalogue if in_box(s["lat"], s["lon"], BOXES["GOA_FULL"])]
    found.sort(key=lambda s: s["id"])

    detail: dict[str, object] = {
        "gauges in GOA_FULL": len(found),
        "gauges in GOA_NORTH": sum(1 for s in found
                                   if in_box(s["lat"], s["lon"], BOXES["GOA_NORTH"])),
        "gauges on the Jordanian coast": sum(1 for s in found
                                             if in_box(s["lat"], s["lon"], JORDAN_COAST)),
    }

    spans, total_months, longest = [], 0, 0
    for s in found:
        try:
            met = _series(s["id"], "met", refresh=refresh)
        except Exception as exc:  # noqa: BLE001 — one dead station must not kill the row
            detail[f"{s['id']} {s['name']}"] = f"data fetch failed ({type(exc).__name__})"
            continue
        if not met:
            detail[f"{s['id']} {s['name']}"] = "listed, but the file holds no valid values"
            continue
        y0, y1 = int(min(t for t, _ in met)), int(max(t for t, _ in met))
        n_years = y1 - y0 + 1
        spans.append((y0, y1))
        total_months += len(met)
        longest = max(longest, n_years)
        detail[f"{s['id']} {s['name']}"] = (
            f"{y0}-{y1} ({n_years} yr, {len(met)} monthly values, "
            f"{'RLR datum' if s['id'] in rlr_ids else '⚠ METRIC ONLY — no RLR datum'})")

    gap_note = ""
    if len(spans) > 1:
        ordered = sorted(spans)
        holes = [(a[1], b[0]) for a, b in pairwise(ordered) if b[0] - a[1] > 1]
        if holes:
            gap_note = "; ".join(f"{a}-{b} ({b - a - 1} yr hole)" for a, b in holes)
            detail["uncovered gaps"] = gap_note

    verdict = ("PASS" if longest >= MIN_YEARS_FOR_TREND else
               f"FAIL — longest single record is {longest} yr against a {MIN_YEARS_FOR_TREND} yr floor")
    detail["Gate 1 (trend)"] = verdict
    detail["Gate 1 (tide stage)"] = "FAIL — monthly means carry no tidal signal by construction"

    caveats = [
        ("NO JORDANIAN GAUGE. Every PSMSL holding in this gulf is at the Israeli end; a "
        "Jordanian sea-level statement cannot be sourced here."),
        ("Monthly and annual means only — no harmonics, no extremes, no tide stage at overpass. "
        "The tide-stage covariate the benthic and coastal work wants needs hourly data "
        "(GESLA / UHSLC), which is a different source and a separate Gate 1."),
        ("Metric-only stations have no RLR datum and MUST NOT be spliced to the RLR ones to "
        "manufacture a longer series."),
    ]
    if gap_note:
        caveats.append(f"The fragments do not abut: {gap_note}.")

    return SourceRecord(
        name=NAME, role=Role.INGEST,
        status=Status.OK if found else Status.EMPTY,
        url=URL, licence=LICENCE,
        access="GET psmsl.org/.../filelist.txt then per-station .metdata / .rlrdata — no account",
        unlocks=UNLOCKS,
        span=(str(min(s[0] for s in spans)), str(max(s[1] for s in spans))) if spans else None,
        n_records=total_months or None,
        resolution="monthly means (annual for RLR); point gauges",
        detail=detail,
        caveats=caveats,
    )


if __name__ == "__main__":
    sys.exit(run(probe, __doc__))

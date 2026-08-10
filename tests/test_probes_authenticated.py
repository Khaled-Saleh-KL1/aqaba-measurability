"""The two credential-gated probes — GFW and CORA — and the traps their shapes invite.

Both were unwritten until 2026-08-10 and both are network- and credential-bound, so every test
here runs against **injected payloads**. A probe nobody can test without a token is a probe nobody
has tested.

What is guarded:

  * the 4wings response nests rows under the RESOLVED version, not the `:latest` alias asked for —
    keying on the request string returns nothing and looks exactly like an empty box;
  * a missing credential must still read BLOCKED / not-measured, never EMPTY;
  * `vesselIDs` must never be summed into a distinct-vessel count;
  * CORA's coverage is reported BESIDE the Argo GDAC count, never merged into it.
"""

from __future__ import annotations

import pytest

from aqaba_chl.sources import argo, gfw

# --------------------------------------------------------------------------- the version-key trap

def test_entries_unwrap_the_resolved_version_not_the_requested_alias():
    """⚠ The probe asks for `public-global-presence:latest` and the payload comes back keyed by
    `public-global-presence:v4.0`. A lookup on the requested string returns nothing, and an empty
    box and a mis-keyed parse are indistinguishable in a table."""
    payload = {"entries": [{"public-global-presence:v4.0": [
        {"flag": "JOR", "hours": 12.5, "lat": 29.5, "lon": 35.0, "vesselIDs": 2},
        {"flag": "SAU", "hours": 3.0, "lat": 28.0, "lon": 34.8, "vesselIDs": 1},
    ]}]}
    rows = gfw._entries(payload)
    assert len(rows) == 2, "the rows were not found under the resolved version key"
    assert sum(float(r["hours"]) for r in rows) == pytest.approx(15.5)


def test_entries_on_an_empty_report_is_empty_and_does_not_raise():
    assert gfw._entries({"entries": []}) == []
    assert gfw._entries({}) == []


# --------------------------------------------------------------------------- credential gating

def test_gfw_without_a_token_is_blocked_and_never_empty(monkeypatch):
    """BLOCKED says *go and register*; EMPTY says *this source does not cover us*. They are
    opposite claims and the inventory is worth nothing if they look alike."""
    monkeypatch.delenv(gfw.TOKEN_ENV, raising=False)
    monkeypatch.setattr(gfw, "head_ok", lambda url, **k: (False, 401))
    rec = gfw.probe()
    assert str(rec.status) == str(gfw.Status.BLOCKED)
    assert gfw.REGISTER_URL in rec.access
    assert rec.n_records is None


def test_gfw_reports_error_not_empty_when_the_authenticated_query_fails(monkeypatch):
    """A query that could not run is ERROR. Reporting it as EMPTY would turn a broken probe into
    a statement that no vessel has ever entered the Gulf of Aqaba."""
    monkeypatch.setenv(gfw.TOKEN_ENV, "test-token")
    monkeypatch.setattr(gfw, "head_ok", lambda url, **k: (False, 401))

    def boom(*a, **k):
        raise RuntimeError("gateway timeout")

    monkeypatch.setattr(gfw, "_report", boom)
    rec = gfw.probe()
    assert str(rec.status) == str(gfw.Status.ERROR)
    assert str(rec.status) != str(gfw.Status.EMPTY)


# --------------------------------------------------------------------------- the summable trap

def test_gfw_never_sums_vesselids_into_a_vessel_count(monkeypatch):
    """⚠ `vesselIDs` is per cell-and-flag. One ship crossing four cells appears in four rows, so a
    sum counts it four times. The probe reports HOURS, which are additive, and says so."""
    monkeypatch.setenv(gfw.TOKEN_ENV, "test-token")
    monkeypatch.setattr(gfw, "head_ok", lambda url, **k: (False, 401))
    rows = [{"flag": "JOR", "hours": 10.0, "lat": 29.5, "lon": 35.0, "vesselIDs": 7},
            {"flag": "JOR", "hours": 5.0, "lat": 29.4, "lon": 35.0, "vesselIDs": 7}]
    monkeypatch.setattr(gfw, "_report",
                        lambda *a, **k: {"entries": [{"public-global-presence:v4.0": rows}]})

    rec = gfw.probe()
    blob = " ".join(str(v) for v in rec.detail.values()) + " ".join(rec.caveats)
    assert "14" not in blob, "7 + 7 was reported — that is one vessel counted twice"
    assert "not summable" in blob.lower() or "NOT SUMMABLE" in blob
    assert rec.n_records is None, "an activity grid has no record count; hours are the measurement"


# --------------------------------------------------------------------------- CORA stays separate

def test_cora_failure_leaves_the_argo_count_untouched_and_says_it_was_not_measured(monkeypatch):
    """⚠ CORA ingests Argo, so it cannot contradict the GDAC zero — but a CORA outage must not
    change the Argo number either. The two rows are measured from different archives on purpose."""
    def boom(**k):
        raise RuntimeError("no credential configured")

    monkeypatch.setattr(argo, "_cora", boom)
    monkeypatch.setattr(argo, "_index", lambda **k: _fake_index())

    rec = argo.probe()
    assert rec.n_records == 0, "the Argo GDAC count moved when CORA failed"
    joined = " ".join(rec.caveats) + " ".join(str(v) for v in rec.detail.values())
    assert "NOT" in joined and "CORA" in joined
    assert "unmeasured" in joined.lower() or "not measured" in joined.lower()


def test_cora_coverage_is_reported_beside_the_gdac_count_not_merged_into_it(monkeypatch):
    """The whole module exists because a float count read off a different product is not a float
    count. CORA's cells must never be added to, or substituted for, the GDAC profiles."""
    monkeypatch.setattr(argo, "_index", lambda **k: _fake_index())
    monkeypatch.setattr(argo, "_cora", lambda **k: {
        "box": {"grid": "2 lon x 16 lat", "cells_with_analysis": 0, "cells": 32,
                "months": 786, "pctvar_median": 100.0},
        "controls": {
            "the Red Sea proper": {"grid": "25 lon x 180 lat", "cells_with_analysis": 648,
                                   "cells": 4500, "months": 786, "pctvar_median": 100.0},
            "the open Indian Ocean": {"grid": "21 lon x 100 lat", "cells_with_analysis": 2100,
                                      "cells": 2100, "months": 786, "pctvar_median": 90.0},
        }})

    rec = argo.probe()
    assert rec.n_records == 0, "CORA's cell count leaked into the Argo profile count"
    keys = " ".join(rec.detail)
    assert "CORA analysis over GOA_FULL" in keys
    assert "profiles in GOA_FULL" in keys, "the GDAC row must survive alongside CORA's"
    joined = " ".join(rec.caveats)
    # The control is what separates "no data here" from "the read is broken".
    assert "2100 of 2100" in joined or "2,100" in joined, "the open-ocean control is not reported"
    assert "177.39 GB" in joined or "177.39 GB" in " ".join(str(v) for v in rec.detail.values()), (
        "the discrete product's cost must be stated rather than silently skipped")


def _fake_index():
    """A GDAC index with profiles in the Red Sea and none in the gulf — the measured shape."""
    import pandas as pd

    return pd.DataFrame({
        "file": pd.Series(["aoml/1901234/profiles/D1901234_001.nc"] * 3, dtype="string"),
        "date": [20150101120000, 20160101120000, 20170101120000],
        "latitude": [20.0, 21.0, 22.0],      # Red Sea proper, outside both gulf boxes
        "longitude": [38.0, 39.0, 40.0],
    })

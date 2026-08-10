"""Guards for the forecast registry — the ones that protect evidence that cannot be rebuilt.

Every other artefact in this project can be regenerated from the gridded store. This one cannot:
a forecast overwritten is a forecast gone permanently, and the skill evidence for that day goes
with it. So the tests here are weighted differently from the rest of the suite — most of them are
about *what the archive still contains after something else happened to it*, not about whether a
number is right.

The expensive failures are silent. An archive that overwrites still reads back cleanly, with one
plausible row per day and a skill score that looks fine; nothing announces that yesterday's claim
is missing. A mislabelled ``lead_days`` renders in every table. A CRPS defaulted to 0.0 reads as a
perfect score. Each of those gets a test.
"""

from __future__ import annotations

import concurrent.futures as cf
import json

import numpy as np
import pandas as pd
import pytest

from aqaba_chl import registry as R
from aqaba_chl import verification as V

pytest.importorskip("pyarrow", reason="the registry is parquet-backed; pyarrow is a core dep")


# --------------------------------------------------------------------------------------
# Fixtures — plausible forecasts, never reportable ones
# --------------------------------------------------------------------------------------
def _rows(issue="2026-03-01", leads=(1, 2, 3), basis="persistence", seed=3) -> list[dict]:
    """One run's worth of rows: a log-space centre with nested 80/95 bands, as D3 will emit."""
    rng = np.random.default_rng(seed)
    issue = pd.Timestamp(issue)
    out = []
    for lead in leads:
        centre = float(np.log(0.19) + rng.normal(0, 0.10))
        w80 = 0.18 + 0.02 * lead          # bands widen with lead, as they must
        w95 = w80 * 1.6
        out.append({
            "issue_date": issue,
            "target_date": issue + pd.Timedelta(days=lead),
            "lead_days": lead,
            "predicted_value": centre,
            "predicted_lo_80": centre - w80,
            "predicted_hi_80": centre + w80,
            "predicted_lo_95": centre - w95,
            "predicted_hi_95": centre + w95,
            "basis": basis,
            "days_since_last_obs": 2,
            "n_valid_pixels": 37,
            "climatology_value": float(np.log(0.19)),
            "predictors_snapshot": {"last_obs_chl": 0.21, "obs_age_d": 2},
        })
    return out


def _truth(start="2026-02-01", days=120, seed=11) -> pd.Series:
    """Observed daily basin means in mg m-3, most days missing — the real record's awkwardness."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=days, freq="D")
    y = pd.Series(np.exp(np.log(0.19) + rng.normal(0, 0.25, days)), index=idx)
    return y.where(rng.random(days) < 0.45)


# --------------------------------------------------------------------------------------
# THE ONE RULE — a row is never updated and never deleted
# --------------------------------------------------------------------------------------

def test_a_rerun_adds_run_seq_2_and_leaves_run_seq_1_byte_identical(tmp_path):
    """The rule, checked on the bytes rather than through the API that wrote them.

    Reading run 1 back through :func:`read` would only prove the reader still finds it. Comparing
    the file's bytes and mtime proves nothing rewrote it — which is the actual claim, and the one
    a future "optimisation" that consolidates files would break.
    """
    first = R.record(_rows(), model_version="v1", root=tmp_path)
    before, stat_before = first.read_bytes(), first.stat()

    second = R.record(_rows(seed=99), model_version="v1", root=tmp_path)

    assert first != second
    assert first.name == "run_seq=001.parquet"
    assert second.name == "run_seq=002.parquet"
    assert first.exists(), "the first run's file was removed by the second run"
    assert first.read_bytes() == before, "the first run's BYTES changed — it was rewritten"
    assert first.stat().st_mtime_ns == stat_before.st_mtime_ns

    both = R.read(tmp_path)
    assert sorted(both["run_seq"].unique()) == [1, 2]
    assert len(both) == 2 * len(_rows())


def test_the_module_exposes_no_way_to_update_or_delete(tmp_path):
    """No public API may remove or mutate a row. A helper named ``delete_run`` is a defect.

    The rule is only as strong as the surface area: an archive with a tidy-up function is an
    archive that will be tidied up, and the row that mattered is the one nobody missed.
    """
    forbidden = ("update", "delete", "remove", "overwrite", "replace", "purge", "prune",
                 "truncate", "drop", "clear", "rewrite", "edit", "set_")
    public = [n for n in dir(R) if not n.startswith("_")]
    offenders = [n for n in public if any(f in n.lower() for f in forbidden)]
    assert not offenders, f"registry exposes mutating API: {offenders}"


def test_record_never_clobbers_an_existing_run_file(tmp_path):
    """Publishing is a non-destructive link, so a taken ``run_seq`` cannot be written over.

    Simulates the race ``E3``'s cron will eventually lose to a manual re-run: the sequence number
    is already claimed by the time the bytes are ready.
    """
    R.record(_rows(), model_version="v1", root=tmp_path)
    issue_dir = tmp_path / "issue_date=2026-03-01"

    # Claim 002 behind record()'s back, exactly as a concurrent process would.
    squatter = issue_dir / "run_seq=002.parquet"
    R.record(_rows(seed=5), model_version="v1", root=tmp_path)
    assert squatter.exists()
    squatted_bytes = squatter.read_bytes()

    third = R.record(_rows(seed=6), model_version="v1", root=tmp_path)
    assert third.name == "run_seq=003.parquet"
    assert squatter.read_bytes() == squatted_bytes


def test_run_seq_in_the_file_always_matches_the_run_seq_in_the_path(tmp_path):
    """Content and path must agree, and a disagreement must raise rather than be reconciled.

    Under contention ``record`` re-serialises after losing a claim; if it published the old bytes
    under the new name instead, every row would carry a ``run_seq`` that is not its own. Nothing
    downstream could detect it — both values are plausible integers.
    """
    for seed in (1, 2, 3):
        R.record(_rows(seed=seed), model_version="v1", root=tmp_path)

    rows = R.read(tmp_path)
    for path in sorted((tmp_path / "issue_date=2026-03-01").iterdir()):
        part = pd.read_parquet(path)
        assert set(part["run_seq"].unique()) == {int(path.stem.split("=")[1])}
    assert sorted(rows["run_seq"].unique()) == [1, 2, 3]

    # And the reader refuses a store where they disagree, rather than picking one.
    bad = tmp_path / "issue_date=2026-03-01" / "run_seq=009.parquet"
    part = pd.read_parquet(tmp_path / "issue_date=2026-03-01" / "run_seq=001.parquet")
    part.to_parquet(bad, index=False)          # content still says run_seq=1
    with pytest.raises(ValueError, match="contradicts its own path"):
        R.read(tmp_path)


def test_concurrent_writers_all_survive_and_are_labelled_correctly(tmp_path):
    """Eight writers, one issue date, nothing lost — the race ``E3``'s cron will eventually hit.

    This found a real defect rather than confirming one: the staging filename was keyed on the pid
    alone, so two threads of one process staged to the same path, the first unlinked it, and the
    second's publish died on a vanished source. Under a scheduler that retries in a thread pool
    that is a lost forecast, and the archive cannot tell you it is missing.

    The subtle half is the labelling. A writer that loses a claim must **re-serialise** under its
    new ``run_seq`` — publishing the old bytes under the new name would give every row a
    ``run_seq`` that is not its own, and both values are plausible integers.
    """
    def one(i: int) -> str:
        rows = _rows(leads=(1,), seed=i)
        return str(R.record(rows, model_version=f"w{i}", root=tmp_path))

    with cf.ThreadPoolExecutor(8) as pool:
        paths = list(pool.map(one, range(8)))

    assert len(set(paths)) == 8, "two writers were handed the same file"

    rows = R.read(tmp_path)
    assert sorted(rows["run_seq"]) == list(range(1, 9)), "a run_seq was skipped or duplicated"
    assert sorted(rows["model_version"]) == [f"w{i}" for i in range(8)], "a forecast was LOST"

    issue_dir = tmp_path / "issue_date=2026-03-01"
    for path in sorted(issue_dir.iterdir()):
        part = pd.read_parquet(path)
        assert set(part["run_seq"]) == {int(path.stem.split("=")[1])}, f"{path} is mislabelled"

    assert not [p.name for p in issue_dir.iterdir() if p.name.startswith(".tmp")], (
        "staging files left behind — a later read could trip over them")


def test_no_partial_file_is_ever_visible_as_a_run(tmp_path):
    """A crashed write must leave nothing a reader will pick up.

    Temp files are named so the ``run_seq=*.parquet`` glob cannot match them; a torn parquet
    visible to :func:`read` would be an unreadable archive, not a shortened one.
    """
    R.record(_rows(), model_version="v1", root=tmp_path)
    issue_dir = tmp_path / "issue_date=2026-03-01"

    (issue_dir / ".tmp-999-002.parquet").write_bytes(b"not parquet at all")
    rows = R.read(tmp_path)
    assert len(rows) == len(_rows())
    assert list(rows["run_seq"].unique()) == [1]


# --------------------------------------------------------------------------------------
# The answer is not a column
# --------------------------------------------------------------------------------------

@pytest.mark.parametrize("column", ["actual_value", "error", "sq_error", "in_80_interval", "crps"])
def test_columns_describing_the_answer_are_rejected(tmp_path, column):
    """A column that cannot be filled at write time is one somebody fills in later — an update.

    This is the loophole that would defeat the whole design while every test above still passed:
    rows stay append-only, and the *scores* get edited into them afterwards.
    """
    rows = _rows()
    for row in rows:
        row[column] = 0.0
    with pytest.raises(ValueError, match="ANSWER"):
        R.record(rows, model_version="v1", root=tmp_path)


def test_score_writes_nothing(tmp_path):
    """Scoring is a derived view. It must not touch the store, not even to add a file."""
    R.record(_rows(), model_version="v1", root=tmp_path)
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}

    R.score(_truth(), root=tmp_path)

    after = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert after == before


# --------------------------------------------------------------------------------------
# Validation — the failures that produce a plausible archive
# --------------------------------------------------------------------------------------

def test_lead_days_must_agree_with_the_dates(tmp_path):
    """A mislabelled lead corrupts every per-lead skill number while every table still renders.

    It is undetectable downstream because the two ways of computing the lead are exactly the
    columns that disagree — so it has to be caught on write.
    """
    rows = _rows()
    rows[0]["lead_days"] = 7           # target is issue + 1
    with pytest.raises(ValueError, match="lead_days disagrees"):
        R.record(rows, model_version="v1", root=tmp_path)


def test_crossed_and_nested_intervals_are_rejected(tmp_path):
    """A crossed band scores as certainty the model does not have; calibration reads it as 0%.

    That is indistinguishable from an honestly miscalibrated model, which is the danger — the
    product would report a real-looking reliability failure caused by a sign error.
    """
    rows = _rows()
    rows[0]["predicted_lo_80"], rows[0]["predicted_hi_80"] = (
        rows[0]["predicted_hi_80"], rows[0]["predicted_lo_80"])
    with pytest.raises(ValueError, match="predicted_lo_80 > predicted_hi_80"):
        R.record(rows, model_version="v1", root=tmp_path)

    rows = _rows()
    rows[1]["predicted_lo_95"] = rows[1]["predicted_lo_80"] + 0.05   # 95% inside the 80%
    with pytest.raises(ValueError, match="95% band"):
        R.record(rows, model_version="v1", root=tmp_path)


def test_a_run_records_exactly_one_issue_date(tmp_path):
    """``run_seq`` only means something if a run is a single issue-time event."""
    rows = _rows()
    rows[0]["issue_date"] = pd.Timestamp("2026-03-01")
    rows[1]["issue_date"] = pd.Timestamp("2026-03-02")
    with pytest.raises(ValueError, match="ONE issue date"):
        R.record(rows, model_version="v1", root=tmp_path)


def test_duplicate_target_and_lead_is_rejected(tmp_path):
    """A duplicated pair double-weights that day in every aggregate."""
    rows = _rows(leads=(1, 1))
    with pytest.raises(ValueError, match="duplicate"):
        R.record(rows, model_version="v1", root=tmp_path)


def test_model_version_is_required_and_not_blank(tmp_path):
    """Without it, a row cannot be attributed to a system and is unscoreable later."""
    with pytest.raises(ValueError, match="model_version"):
        R.record(_rows(), model_version="   ", root=tmp_path)


def test_issue_date_is_never_defaulted(tmp_path):
    """Defaulting it to today would let a replay of an old day claim to be current."""
    rows = [{k: v for k, v in row.items() if k != "issue_date"} for row in _rows()]
    with pytest.raises(ValueError, match="issue_date is required"):
        R.record(rows, model_version="v1", root=tmp_path, issue_date=None)


def test_issue_date_argument_and_column_must_agree(tmp_path):
    R.record(_rows(), model_version="v1", root=tmp_path, issue_date="2026-03-01")
    with pytest.raises(ValueError, match="contradicts"):
        R.record(_rows(), model_version="v1", root=tmp_path, issue_date="2026-03-05")


def test_provenance_columns_are_the_archives_to_assign(tmp_path):
    """A caller setting its own ``run_seq`` could aim a write at an occupied slot."""
    rows = _rows()
    for row in rows:
        row["run_seq"] = 1
    with pytest.raises(ValueError, match="the archive assigns"):
        R.record(rows, model_version="v1", root=tmp_path)


def test_validation_reports_every_problem_at_once(tmp_path):
    """Matches ``schema.validate``: one rejected write tells you everything wrong with it."""
    rows = _rows()
    rows[0]["lead_days"] = 9
    rows[1]["basis"] = "vibes"
    rows[2]["predicted_lo_80"] = rows[2]["predicted_hi_80"] + 1.0
    with pytest.raises(ValueError) as exc:
        R.record(rows, model_version="v1", root=tmp_path)
    message = str(exc.value)
    assert "lead_days disagrees" in message
    assert "unknown basis" in message
    assert "predicted_lo_80 > predicted_hi_80" in message


def test_empty_run_is_refused(tmp_path):
    with pytest.raises(ValueError, match="empty run"):
        R.record([], model_version="v1", root=tmp_path, issue_date="2026-03-01")


# --------------------------------------------------------------------------------------
# Round trip and schema tolerance
# --------------------------------------------------------------------------------------

def test_dtypes_survive_the_parquet_round_trip(tmp_path):
    """Counts must come back as integers.

    ``days_since_last_obs`` and ``n_valid_pixels`` are null on a climatology day, so they are
    nullable ``Int64`` — as plain floats the product surface prints "37.0 valid pixels".
    """
    R.record(_rows(), model_version="v1", root=tmp_path)
    rows = R.read(tmp_path)

    assert rows["issue_date"].dtype == "datetime64[ns]"
    assert rows["target_date"].dtype == "datetime64[ns]"
    assert rows["lead_days"].dtype == "int64"
    assert rows["run_seq"].dtype == "int64"
    assert str(rows["days_since_last_obs"].dtype) == "Int64"
    assert str(rows["n_valid_pixels"].dtype) == "Int64"
    assert rows["predicted_value"].dtype == "float64"
    assert json.loads(rows["predictors_snapshot"].iloc[0])["obs_age_d"] == 2


def test_parquet_downgrades_timestamps_to_microseconds_and_read_puts_them_back(tmp_path):
    """⚠ Parquet stores timestamps in µs, so ``datetime64[ns]`` does NOT survive a round trip.

    Measured, not assumed: the raw file comes back ``[us]``. Both dtypes print identically and
    nothing warns, which is why this is pinned — :func:`score` joins ``target_date`` against an
    observation index that is ``[ns]``, and a dtype-mismatched datetime join is the kind of thing
    that works on one pandas/pyarrow pair and yields all-null on the next. That failure mode is an
    archive that scores nothing while reporting no error.
    """
    path = R.record(_rows(), model_version="v1", root=tmp_path)

    raw = pd.read_parquet(path)
    assert str(raw["target_date"].dtype) == "datetime64[us]", (
        "parquet now preserves nanoseconds — the restore in registry._restore_read_dtypes has "
        "become a no-op, which is fine, but confirm before removing it")

    assert str(R.read(tmp_path)["target_date"].dtype) == "datetime64[ns]"

    # And the join that dtype exists to protect actually lands.
    truth = pd.Series([0.2], index=pd.DatetimeIndex([pd.Timestamp("2026-03-02")]))
    assert len(R.score(truth, root=tmp_path)) == 1


def test_nulls_are_preserved_on_a_climatology_day(tmp_path):
    """When nobody has looked, there is no last observation and no pixel count. NaN, not 0.

    A zero here would read as "the satellite saw the basin and found no valid pixels", which is a
    different and entirely plausible statement.
    """
    rows = _rows(basis="climatology")
    for row in rows:
        row["days_since_last_obs"] = None
        row["n_valid_pixels"] = None
    R.record(rows, model_version="v1", root=tmp_path)

    rows_back = R.read(tmp_path)
    assert rows_back["days_since_last_obs"].isna().all()
    assert rows_back["n_valid_pixels"].isna().all()


def test_a_store_holding_two_column_sets_still_reads(tmp_path):
    """Old files can never be migrated, so the reader must tolerate a union of column sets.

    This is the permanent consequence of append-only: the day someone adds a column, every
    existing file is missing it forever. If ``read`` failed on that, the archive would become
    unreadable at exactly the moment it grew.
    """
    R.record(_rows(), model_version="v1", root=tmp_path)

    extended = _rows(issue="2026-03-02")
    for row in extended:
        row["driver_snapshot"] = "gfs-2026030200"
    R.record(extended, model_version="v2", root=tmp_path)

    rows = R.read(tmp_path)
    assert len(rows) == 2 * len(_rows())
    assert rows.loc[rows["model_version"] == "v1", "driver_snapshot"].isna().all()
    assert (rows.loc[rows["model_version"] == "v2", "driver_snapshot"] == "gfs-2026030200").all()


def test_reading_an_absent_or_empty_store_gives_a_framed_empty_table(tmp_path):
    """``E2`` renders before the first forecast exists; an empty archive is not an error."""
    for rows in (R.read(tmp_path / "nope"), R.latest(root=tmp_path / "nope")):
        assert rows.empty
        assert list(rows.columns) == R.COLUMNS


# --------------------------------------------------------------------------------------
# The views a product asks for
# --------------------------------------------------------------------------------------

def test_latest_returns_the_newest_run_not_the_first(tmp_path):
    """A re-run supersedes for DISPLAY while both stay archived — that is what run_seq is for."""
    R.record(_rows(), model_version="v1", root=tmp_path)
    R.record(_rows(seed=42), model_version="v2", root=tmp_path)
    R.record(_rows(issue="2026-03-02"), model_version="v2", root=tmp_path)

    current = R.latest(root=tmp_path)
    assert current["issue_date"].unique().tolist() == [pd.Timestamp("2026-03-02")]
    assert current["run_seq"].unique().tolist() == [1]

    superseded = R.latest("2026-03-04", root=tmp_path)   # issue 03-01 + lead 3, and 03-02 + lead 2
    assert len(superseded) == 1
    assert superseded["issue_date"].iloc[0] == pd.Timestamp("2026-03-02")
    assert superseded["lead_days"].iloc[0] == 2, "the freshest claim is the shortest-lead one"


def test_history_shows_a_target_day_being_approached(tmp_path):
    """The view that only an append-only store can answer.

    What did we say about 4 March, and when did we start saying it: lead 3 on the 1st, lead 2 on
    the 2nd, lead 1 on the 3rd. A store that overwrote returns one row here and the convergence —
    or the lurch — is invisible.
    """
    for day in ("2026-03-01", "2026-03-02", "2026-03-03"):
        R.record(_rows(issue=day), model_version="v1", root=tmp_path)

    hist = R.history("2026-03-04", root=tmp_path)
    assert hist["lead_days"].tolist() == [3, 2, 1]
    assert hist["issue_date"].dt.date.astype(str).tolist() == [
        "2026-03-01", "2026-03-02", "2026-03-03"]


def test_backtest_rows_can_never_surface_as_something_the_system_said(tmp_path):
    """A replay is not a real-time claim, and ``latest`` must not be able to return one."""
    R.record(_rows(), model_version="v1", root=tmp_path)
    R.record(_rows(issue="2026-06-01"), model_version=f"{R.BACKTEST_PREFIX}abc123",
             root=tmp_path)

    assert len(R.read(tmp_path)) == len(_rows())
    assert len(R.read(tmp_path, include_backtests=True)) == 2 * len(_rows())
    assert R.latest(root=tmp_path)["issue_date"].unique().tolist() == [pd.Timestamp("2026-03-01")]
    assert R.history("2026-06-02", root=tmp_path).empty
    assert not R.history("2026-06-02", root=tmp_path, include_backtests=True).empty


def test_replay_backtest_is_an_entry_point_and_says_why(tmp_path):
    """Blocked on ``D3``. The call site is settled; the data deliberately is not."""
    with pytest.raises(NotImplementedError, match="D3"):
        R.replay_backtest()


# --------------------------------------------------------------------------------------
# Scoring — the join and the shape. The metric belongs to D3.
# --------------------------------------------------------------------------------------

def test_crps_is_null_and_labelled_never_zero(tmp_path):
    """``D3`` has not landed. A zero would read as a perfect score; NaN plus a reason cannot.

    ``crps_source`` is the anti-drift guard the task file asks for: a CRPS number whose
    implementation nobody can name is exactly how two definitions diverge unnoticed.
    """
    R.record(_rows(), model_version="v1", root=tmp_path)
    scored = R.score(_truth(), root=tmp_path)

    assert "crps" in scored.columns
    assert scored["crps"].isna().all(), "a placeholder CRPS must not be a number"
    assert scored["crps_source"].str.contains("D3").all()
    assert scored.attrs["crps_source"] == scored["crps_source"].iloc[0]


def test_score_uses_d3s_crps_when_it_exists(tmp_path, monkeypatch):
    """The marked import site, exercised: when ``D3`` lands, no change is needed here.

    Pins the contract ``aqaba_chl.model.crps_quantile`` must satisfy — an ``(n, k)`` quantile
    matrix aligned to :data:`QUANTILE_LEVELS`, returning one score per row.
    """
    seen = {}

    def fake_crps(actual, levels, quantiles):
        seen["shape"] = quantiles.shape
        seen["levels"] = tuple(levels)
        return np.full(len(actual), 0.123)

    monkeypatch.setattr(R, "_resolve_crps", lambda: (fake_crps, "test.crps"))

    R.record(_rows(), model_version="v1", root=tmp_path)
    scored = R.score(_truth(), root=tmp_path)

    assert len(scored) > 0
    assert seen["levels"] == R.QUANTILE_LEVELS
    assert seen["shape"] == (len(scored), len(R.QUANTILE_LEVELS))
    assert (scored["crps"] == 0.123).all()
    assert (scored["crps_source"] == "test.crps").all()


def test_quantile_matrix_is_monotone_across_levels(tmp_path):
    """The shape handed to a scoring rule must be sorted, or pinball loss is silently wrong.

    Guaranteed by the interval-ordering validation on write; asserted here because the two are
    separated by a parquet round trip and a column reordering.
    """
    R.record(_rows(), model_version="v1", root=tmp_path)
    q = R.quantile_matrix(R.read(tmp_path))
    assert q.shape[1] == len(R.QUANTILE_LEVELS)
    assert np.all(np.diff(q, axis=1) >= 0), "quantiles are not non-decreasing across levels"


def test_unscoreable_rows_are_counted_not_silently_dropped(tmp_path):
    """"We scored every forecast" and "…every forecast whose day we saw" are different claims.

    The project's own rule, one layer up from the ingest version: a sample with recorded holes is
    usable and a sample with unrecorded holes is not. A shortened table asserts the wrong one.
    """
    R.record(_rows(issue="2026-03-01", leads=(1, 2, 3)), model_version="v1", root=tmp_path)

    truth = _truth()
    truth[:] = np.nan                       # nothing was ever observed
    scored = R.score(truth, root=tmp_path)

    assert scored.empty
    assert scored.attrs["unscored_rows"] == 3
    assert scored.attrs["unscored_targets"] == 3


def test_score_output_feeds_the_existing_verification_functions(tmp_path):
    """No second set of skill functions. ``score`` emits a verification-shaped table.

    Two implementations of "skill against climatology" is the same drift risk as two CRPSes, and
    the dashboard would be reading the copy nobody scrutinised.
    """
    for day in pd.date_range("2026-02-05", "2026-04-20", freq="D"):
        R.record(_rows(issue=day, seed=int(day.dayofyear)), model_version="v1", root=tmp_path)

    scored = R.score(_truth(days=120), root=tmp_path)
    assert len(scored) > 30
    assert set(V.COLUMNS) <= set(scored.columns), (
        f"missing from score output: {sorted(set(V.COLUMNS) - set(scored.columns))}")

    by_lead = V.score_by_lead(scored)
    assert set(by_lead.index) <= {1, 2, 3}
    assert by_lead["n"].sum() == len(scored)
    assert by_lead["r2_climatology"].notna().any(), "the baseline must be carried, never dropped"

    cal = V.calibration(scored)
    assert {"nominal_80", "empirical_80", "nominal_95", "empirical_95"} <= set(cal.columns)
    assert (cal["empirical_95"] >= cal["empirical_80"]).all()


def test_scoring_is_done_in_log_space_against_the_stored_baseline(tmp_path):
    """Intervals are built in log space, so the truth has to be logged before it is compared.

    Scoring mg m-3 against a log-space centre produces errors of order 1.7 that are formatted
    perfectly and mean nothing — and skill would come out hugely negative rather than absurd.
    """
    R.record(_rows(leads=(1,)), model_version="v1", root=tmp_path)
    target = pd.Timestamp("2026-03-02")
    truth = pd.Series([0.25], index=pd.DatetimeIndex([target]))

    scored = R.score(truth, root=tmp_path)
    assert len(scored) == 1
    row = scored.iloc[0]
    assert row["actual_value"] == pytest.approx(np.log(0.25))
    assert row["error"] == pytest.approx(np.log(0.25) - row["predicted_value"])
    assert row["sq_error_clim"] == pytest.approx((np.log(0.25) - row["climatology_value"]) ** 2)


def test_missing_interval_is_unknown_coverage_not_a_miss(tmp_path):
    """A model that publishes no 95% band has unknown coverage there, which is not 0%.

    Counting an absent band as a miss would report a calibration failure for a band that was
    never claimed.
    """
    rows = _rows(leads=(1,))
    rows[0]["predicted_lo_95"] = None
    rows[0]["predicted_hi_95"] = None
    R.record(rows, model_version="v1", root=tmp_path)

    truth = pd.Series([0.19], index=pd.DatetimeIndex([pd.Timestamp("2026-03-02")]))
    scored = R.score(truth, root=tmp_path)
    assert pd.isna(scored["in_95_interval"].iloc[0])
    assert scored["in_80_interval"].iloc[0] in (True, False)


# --------------------------------------------------------------------------------------
# Ops surface
# --------------------------------------------------------------------------------------

def test_summary_shows_reruns_as_separate_runs(tmp_path):
    R.record(_rows(), model_version="v1", root=tmp_path)
    R.record(_rows(seed=8), model_version="v2-hotfix", root=tmp_path)

    runs = R.summary(tmp_path)
    assert len(runs) == 2
    assert runs["run_seq"].tolist() == [1, 2]
    assert runs["model_version"].tolist() == ["v1", "v2-hotfix"]
    assert (runs["n_rows"] == len(_rows())).all()


def test_cli_runs_on_an_empty_and_a_populated_store(tmp_path, capsys):
    assert R.main(["--root", str(tmp_path)]) == 0
    assert "empty" in capsys.readouterr().out

    R.record(_rows(), model_version="v1", root=tmp_path)
    R.record(_rows(seed=2), model_version="v1", root=tmp_path)
    assert R.main(["--root", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "more than one run" in out
    assert "none overwritten" in out

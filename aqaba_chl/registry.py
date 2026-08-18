"""The forecast registry — every forecast this system issues, kept exactly as it was issued.

Task ``E1`` of workstream ``E`` (``docs/archive/tasks/Hamzeh/README.md``). Built before the dashboard
(``E2``) and before the scheduled loop (``E3``), and that ordering is the whole reason it is a
separate task: **skill is only measurable after the fact.** What the system said on 1 March,
placed next to what actually happened on 15 March, is the only evidence that it forecasts *well*
rather than merely forecasts. A dashboard built first runs on unarchived forecasts and silently
loses its first days of that evidence, and no amount of later work recovers them.

THE ONE RULE
------------
**A registry row is never updated and never deleted, and this module exposes no API that can.**
A forecast is a claim made at a moment in time. A re-run does not replace the claim, it adds
another one: ``run_seq=2`` is written *alongside* ``run_seq=1``, and both stay readable forever.
A correction is a new row with a new ``model_version``, never an edit.

That rule is enforced by the storage layout rather than by discipline — see below — because a
convention that only a docstring defends is one refactor away from being gone.

WHY ONE IMMUTABLE FILE PER RUN
------------------------------
The store is a directory tree, one parquet file per (issue date, run)::

    data/processed/forecasts/
        issue_date=2026-03-01/run_seq=001.parquet
        issue_date=2026-03-01/run_seq=002.parquet     <- a re-run. 001 is untouched
        issue_date=2026-03-02/run_seq=001.parquet

**Rejected: one growing ``forecasts.parquet``.** Parquet cannot be appended to, so "append" would
mean read-all, concat, rewrite-all — which destroys and recreates every prior row on every write.
That is the exact opposite of append-only however carefully it is coded, and a crash or a full
disk halfway through takes the whole archive with it rather than one day of it. One file per run
inverts the risk: the file is written once and never opened for writing again, so parquet's
inability to append stops being a limitation and becomes the guarantee.

A run is published with :func:`os.link`, not :func:`os.replace`. ``os.replace`` silently
clobbers an existing destination — the one thing that must never happen here. ``os.link`` fails
with ``FileExistsError`` instead, so a collision is an error to handle rather than data loss, and
the publish is still atomic: readers glob ``run_seq=*.parquet`` and a half-written file is not
yet named that. If two processes record the same issue date at once (a manual re-run overlapping
``E3``'s cron), the loser re-serialises under the next free ``run_seq`` and both survive.

WHAT A ROW MAY CONTAIN, AND WHAT IT MAY NOT
-------------------------------------------
Only what was knowable at issue time. There is deliberately **no ``actual_value`` column and no
``error`` column**: the answer does not exist yet when the row is written, and a column that
cannot be filled at write time is a column somebody will fill in later — which is an update,
which is forbidden. :func:`record` rejects those names outright.

Scoring is therefore a *derived* view, never a mutation: :func:`score` joins the archive against
observations and returns a new table. Run it as often as you like; it writes nothing.

⚠ **A schema change here is permanent.** Old files cannot be migrated, because migrating them
would mean rewriting rows. So every row carries ``schema_version``, readers tolerate a union of
column sets across files, and adding a column is a decision with no undo — :func:`record` warns
by name when it sees one it does not know.

CRPS IS IMPORTED, NEVER REIMPLEMENTED
-------------------------------------
:func:`score` builds the join and the quantile matrix; the proper scoring rule itself comes from
``D3`` via :func:`_resolve_crps`. Two definitions of CRPS in one repository means the dashboard
and the model quietly disagree and nobody can tell which number is which. Until ``D3`` lands,
the ``crps`` column is NaN and ``crps_source`` says so on every row — a missing number that
announces itself, never a zero that reads as a good score.

Related but NOT the same table: :mod:`aqaba_chl.verification` is a *regenerable* backfill log,
a pure function of the gridded store that is rebuilt from scratch on every run. This registry is
the opposite — it cannot be regenerated at all, which is precisely why it has to exist. The two
share a column vocabulary on purpose, so :func:`score` output feeds
:func:`aqaba_chl.verification.score_by_lead` and :func:`~aqaba_chl.verification.calibration`
directly instead of growing a second set of skill functions.

    python -m aqaba_chl.registry            # what the archive holds
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import tempfile
from collections.abc import Iterable, Mapping
from pathlib import Path

import numpy as np
import pandas as pd

from . import config

log = logging.getLogger(__name__)

REGISTRY_ROOT = config.FORECAST_REGISTRY

#: Bumped only when :data:`COLUMNS` changes. Stored on every row because old files can never be
#: migrated — see the module docstring. A store may legitimately hold several versions at once.
SCHEMA_VERSION = 1

_ISSUE_DIR = "issue_date=%s"
_RUN_FILE = "run_seq=%03d.parquet"          # zero-padded so lexical sort == numeric sort
_ISSUE_DIR_RE = re.compile(r"^issue_date=(\d{4}-\d{2}-\d{2})$")
_RUN_FILE_RE = re.compile(r"^run_seq=(\d+)\.parquet$")

#: Provenance columns :func:`record` fills in. A caller supplying these is overreaching — the
#: archive decides when a forecast was issued and which attempt it was, not the model.
_PROVENANCE = ("schema_version", "issued_at_utc", "run_seq")

COLUMNS = [
    # --- provenance: who said this, when, and on which attempt -------------------------
    "schema_version", "issue_date", "issued_at_utc", "run_seq", "model_version",
    # --- the claim itself, in LOG space (see the units note below) ---------------------
    "target_date", "lead_days",
    "predicted_value", "predicted_lo_80", "predicted_hi_80",
    "predicted_lo_95", "predicted_hi_95",
    # --- the data situation that produced it ------------------------------------------
    "basis", "days_since_last_obs", "n_valid_pixels", "climatology_value",
    "predictors_snapshot",
]

#: Cannot be null on any row. Without ``model_version`` a row is unscoreable later, because
#: nobody can say which system made the claim.
_REQUIRED = (
    "issue_date", "target_date", "lead_days", "predicted_value", "basis", "model_version",
)

#: Names that describe the ANSWER, which does not exist at issue time. Rejected on write so the
#: registry can never acquire a column somebody would later come back and fill in.
_FORBIDDEN = (
    "actual_value", "actual_obs_date", "error", "sq_error", "sq_error_clim",
    "in_80_interval", "in_95_interval", "crps", "crps_source",
)

#: Same vocabulary as :data:`aqaba_chl.verification.COLUMNS`' ``basis`` field — it is the most
#: important column in either table, and two spellings of "climatology" would split every census.
BASES = ("observation", "olci", "persistence", "climatology")

#: Rows replayed from history rather than issued in real time. ``latest()`` and ``read()`` exclude
#: them by default: a backtest is not something the system ever *said*, and letting one surface as
#: the current forecast would be the archive lying about its own past.
BACKTEST_PREFIX = "backtest-"

#: The stored interval endpoints, as quantile levels — central 80% is the 10th/90th, central 95%
#: the 2.5th/97.5th. This is the shape ``D3``'s scoring rule consumes; see :func:`quantile_matrix`.
QUANTILE_LEVELS: tuple[float, ...] = (0.025, 0.10, 0.50, 0.90, 0.975)
QUANTILE_COLUMNS: tuple[str, ...] = (
    "predicted_lo_95", "predicted_lo_80", "predicted_value", "predicted_hi_80", "predicted_hi_95",
)


# ---------------------------------------------------------------------------------------
# Validation — every problem at once, like schema.validate
# ---------------------------------------------------------------------------------------
def validate_rows(frame: pd.DataFrame) -> None:
    """Raise ``ValueError`` listing **every** problem in a candidate run.

    Collects the whole set before raising rather than failing on the first, matching
    :func:`aqaba_chl.schema.validate`: one rejected write should tell you everything wrong with
    it. Returns ``None`` on success — never ``False``, because a boolean invites being ignored.

    The checks that matter are the ones whose failure produces a *plausible* archive:

    ``lead_days`` must equal ``(target_date - issue_date).days``
        A mislabelled lead corrupts every per-lead skill number in the product while every table
        still renders. Nothing downstream can detect it, because the two ways of computing the
        lead are exactly the columns that disagree.
    intervals must not cross
        A nominal 80% band whose low end sits above its high end scores as though the forecast
        were infinitely confident, and :func:`~aqaba_chl.verification.calibration` reports it as
        0% coverage — indistinguishable from a badly calibrated model.
    ``(target_date, lead_days)`` unique within the run
        A duplicated pair double-weights that day in every aggregate.
    one issue date per run
        A "run" is an issue-time event. Two issue dates in one file means the file is not the
        record of a single moment, and ``run_seq`` stops meaning anything.
    """
    problems: list[str] = []

    if frame.empty:
        raise ValueError("refusing to record an empty run — there is nothing to archive")

    for name in _FORBIDDEN:
        if name in frame.columns:
            problems.append(
                f"column {name!r} describes the ANSWER, which is not known at issue time; "
                "scoring is a derived view (registry.score), never a column filled in later"
            )

    for name in _REQUIRED:
        if name not in frame.columns:
            problems.append(f"missing required column {name!r}")
        elif frame[name].isna().any():
            n = int(frame[name].isna().sum())
            problems.append(f"required column {name!r} is null on {n} row(s)")

    if "model_version" in frame.columns:
        blank = frame["model_version"].fillna("").astype(str).str.strip() == ""
        if blank.any():
            problems.append(f"model_version is blank on {int(blank.sum())} row(s)")

    if "issue_date" in frame.columns and frame["issue_date"].notna().any():
        n_issue = frame["issue_date"].nunique(dropna=True)
        if n_issue > 1:
            problems.append(
                f"a run records ONE issue date, found {n_issue}: "
                f"{sorted(str(d.date()) for d in frame['issue_date'].dropna().unique())}"
            )

    if {"issue_date", "target_date", "lead_days"} <= set(frame.columns):
        ok = frame[["issue_date", "target_date", "lead_days"]].notna().all(axis=1)
        implied = (frame.loc[ok, "target_date"] - frame.loc[ok, "issue_date"]).dt.days
        bad = implied != frame.loc[ok, "lead_days"]
        if bad.any():
            first = frame.loc[ok][bad].iloc[0]
            problems.append(
                f"lead_days disagrees with target_date - issue_date on {int(bad.sum())} row(s), "
                f"first: issue {first['issue_date'].date()} target {first['target_date'].date()} "
                f"says lead {first['lead_days']}, implies {int(implied[bad].iloc[0])}"
            )

    if {"target_date", "lead_days"} <= set(frame.columns):
        dup = frame.duplicated(subset=["target_date", "lead_days"], keep=False)
        if dup.any():
            problems.append(
                f"{int(dup.sum())} row(s) duplicate a (target_date, lead_days) pair — "
                "a duplicate double-weights that day in every aggregate"
            )

    if "basis" in frame.columns:
        unknown = sorted(set(frame["basis"].dropna().unique()) - set(BASES))
        if unknown:
            problems.append(f"unknown basis value(s) {unknown}, expected one of {list(BASES)}")

    if "predicted_value" in frame.columns:
        vals = pd.to_numeric(frame["predicted_value"], errors="coerce")
        if not np.isfinite(vals.to_numpy(dtype="float64", na_value=np.nan)).all():
            problems.append("predicted_value must be finite on every row")

    problems.extend(_interval_problems(frame))

    if problems:
        raise ValueError(
            "forecast run violates the registry contract:\n  - " + "\n  - ".join(problems)
        )


def _interval_problems(frame: pd.DataFrame) -> list[str]:
    """Ordering checks on whichever interval columns are present.

    A model that emits only an 80% band is legitimate, so a missing pair is not an error — but a
    present pair that crosses, or a centre outside its own band, is.
    """
    # Numerified up front: a caller passing ``None`` for an unpublished band leaves an object
    # column, and comparing float to None raises rather than validating.
    def col(name: str) -> pd.Series | None:
        if name not in frame.columns:
            return None
        return pd.to_numeric(frame[name], errors="coerce")

    out: list[str] = []
    centre = col("predicted_value")

    for level in ("80", "95"):
        lo, hi = col(f"predicted_lo_{level}"), col(f"predicted_hi_{level}")
        if lo is None or hi is None:
            continue
        crossed = (lo > hi) & lo.notna() & hi.notna()
        if crossed.any():
            out.append(
                f"predicted_lo_{level} > predicted_hi_{level} on {int(crossed.sum())} row(s) — "
                "a crossed interval scores as certainty the model does not have"
            )
        if centre is not None:
            outside = ((centre < lo) | (centre > hi)) & lo.notna() & hi.notna() & centre.notna()
            if outside.any():
                out.append(
                    f"predicted_value falls outside its own {level}% interval on "
                    f"{int(outside.sum())} row(s)"
                )

    lo80, lo95 = col("predicted_lo_80"), col("predicted_lo_95")
    hi80, hi95 = col("predicted_hi_80"), col("predicted_hi_95")
    if lo80 is not None and lo95 is not None:
        bad = (lo95 > lo80) & lo95.notna() & lo80.notna()
        if bad.any():
            out.append(
                f"predicted_lo_95 > predicted_lo_80 on {int(bad.sum())} row(s) — the 95% band "
                "must contain the 80% band"
            )
    if hi80 is not None and hi95 is not None:
        bad = (hi95 < hi80) & hi95.notna() & hi80.notna()
        if bad.any():
            out.append(
                f"predicted_hi_95 < predicted_hi_80 on {int(bad.sum())} row(s) — the 95% band "
                "must contain the 80% band"
            )
    return out


# ---------------------------------------------------------------------------------------
# Write — the only mutating operation in this module, and it only ever creates
# ---------------------------------------------------------------------------------------
def record(
    rows: pd.DataFrame | Iterable[Mapping],
    *,
    model_version: str,
    issue_date: str | pd.Timestamp | None = None,
    root: str | Path | None = None,
    issued_at_utc: pd.Timestamp | None = None,
    max_claim_attempts: int = 64,
) -> Path:
    """Archive one run and return the path it was written to. Never touches an existing file.

    ``rows`` is one mapping (or DataFrame row) per (target date, lead) the run predicted, holding
    at minimum ``target_date``, ``lead_days``, ``predicted_value`` and ``basis``. Everything in
    :data:`_PROVENANCE` is filled in here and must not be supplied by the caller.

    ``issue_date`` may instead ride on the rows as a column; supplying both is fine if they agree.
    It is **the day the forecast was made**, which on a re-run of an old day is not today — pass
    it explicitly rather than letting it default, or a replay silently claims to be current.

    ``issued_at_utc`` defaults to now and exists to be injected by tests; it is the wall clock of
    the *write*, distinct from ``issue_date``, which is the forecast's own reference day.

    ⚠ Values are stored in **log space**, matching :mod:`aqaba_chl.verification` — chlorophyll is
    log-normal here and an interval built in mg m-3 is symmetric about the mean and wrong on both
    tails. Convert for display only, never for scoring.

    ⚠ A ``model_version`` beginning with ``backtest-`` marks a replayed row. Readers exclude those
    by default; see :data:`BACKTEST_PREFIX`.
    """
    root = Path(root or REGISTRY_ROOT)
    frame = _as_frame(rows)

    if extra_prov := [c for c in _PROVENANCE if c in frame.columns]:
        raise ValueError(
            f"the archive assigns {extra_prov}, not the caller — remove them from the rows"
        )
    if not str(model_version).strip():
        raise ValueError("model_version is required and cannot be blank")

    frame["issue_date"] = _resolve_issue_date(frame, issue_date)
    frame["target_date"] = pd.to_datetime(frame["target_date"])
    frame["model_version"] = str(model_version)
    frame["schema_version"] = SCHEMA_VERSION
    frame["issued_at_utc"] = pd.Timestamp.now(tz="UTC") if issued_at_utc is None else (
        pd.Timestamp(issued_at_utc)
    )
    if "predictors_snapshot" in frame.columns:
        frame["predictors_snapshot"] = frame["predictors_snapshot"].map(_as_json)

    validate_rows(frame)

    if unknown := [c for c in frame.columns if c not in COLUMNS]:
        # Not an error — but say it by name, because in an append-only store the column is now
        # permanent. Old files cannot be backfilled with it and new ones cannot drop it.
        log.warning(
            "recording column(s) not in the registry schema: %s. These are PERMANENT — existing "
            "files can never be migrated to carry them. Bump SCHEMA_VERSION if this is intended.",
            unknown,
        )

    frame = frame.reindex(columns=COLUMNS + [c for c in frame.columns if c not in COLUMNS])
    frame = _coerce_dtypes(frame).sort_values(["target_date", "lead_days"]).reset_index(drop=True)

    issue_dir = root / (_ISSUE_DIR % frame["issue_date"].iloc[0].date())
    issue_dir.mkdir(parents=True, exist_ok=True)

    # Claim a run_seq by CREATING the file, retrying on collision. run_seq is written into the
    # bytes as well as the path, so a collision means re-serialising under the new number rather
    # than shipping a file whose content disagrees with its own name.
    for _ in range(max_claim_attempts):
        seq = _next_run_seq(issue_dir)
        dest = issue_dir / (_RUN_FILE % seq)
        frame["run_seq"] = np.int64(seq)

        # ⚠ The staging name must be unique per WRITER, not per process. Keying it on the pid
        # alone collided between threads of one process: two workers staged to the same path, the
        # first unlinked it, and the second's publish died on a vanished source. mkstemp allocates
        # the name atomically, so threads, processes and pytest-xdist workers cannot share one.
        fd, tmp_name = tempfile.mkstemp(dir=issue_dir, prefix=".tmp-", suffix=".parquet")
        os.close(fd)
        tmp = Path(tmp_name)
        try:
            frame.to_parquet(tmp, index=False)
            # os.link, never os.replace: replace would silently clobber `dest`, which is the one
            # thing this module exists to prevent. A losing race is an error, not lost data.
            os.link(tmp, dest)
        except FileExistsError:
            # Someone claimed this seq while we were serialising. Re-serialise under the next one
            # rather than publishing bytes whose run_seq disagrees with their own filename.
            continue
        finally:
            tmp.unlink(missing_ok=True)
        log.info("recorded %d forecast row(s) -> %s", len(frame), dest)
        return dest

    raise RuntimeError(
        f"could not claim a run_seq under {issue_dir} in {max_claim_attempts} attempts"
    )


def _as_frame(rows: pd.DataFrame | Iterable[Mapping]) -> pd.DataFrame:
    if isinstance(rows, pd.DataFrame):
        return rows.copy()
    frame = pd.DataFrame(list(rows))
    if frame.empty:
        raise ValueError("refusing to record an empty run — there is nothing to archive")
    return frame


def _resolve_issue_date(frame: pd.DataFrame, issue_date) -> pd.Series:
    """Reconcile the ``issue_date`` argument with an ``issue_date`` column, if both are present."""
    from_col = None
    if "issue_date" in frame.columns and frame["issue_date"].notna().any():
        uniq = pd.to_datetime(frame["issue_date"]).dropna().unique()
        if len(uniq) > 1:
            raise ValueError(
                "a run records ONE issue date, the rows carry "
                f"{sorted(str(pd.Timestamp(d).date()) for d in uniq)}"
            )
        from_col = pd.Timestamp(uniq[0])

    if issue_date is None and from_col is None:
        raise ValueError(
            "issue_date is required — it is the day the forecast was MADE, and defaulting it "
            "would let a replay of an old day claim to be current"
        )
    resolved = from_col if issue_date is None else pd.Timestamp(issue_date)
    if from_col is not None and issue_date is not None and pd.Timestamp(issue_date) != from_col:
        raise ValueError(
            f"issue_date={pd.Timestamp(issue_date).date()} contradicts the rows' own "
            f"issue_date={from_col.date()}"
        )
    return pd.Series([resolved] * len(frame), index=frame.index)


def _as_json(value) -> str | None:
    """Normalise ``predictors_snapshot`` to a JSON string, matching the verification log."""
    if value is None or (np.isscalar(value) and pd.isna(value)):
        return None
    if isinstance(value, str):
        json.loads(value)          # fail loudly now rather than at read time
        return value
    return json.dumps(value, sort_keys=True, default=str)


def _coerce_dtypes(frame: pd.DataFrame) -> pd.DataFrame:
    """Pin the dtypes that must survive a parquet round trip.

    ``days_since_last_obs`` and ``n_valid_pixels`` are legitimately null on a climatology day, so
    they are nullable ``Int64`` rather than ``int64`` — a float column here would print counts as
    ``5.0`` on the product surface.
    """
    out = frame.copy()
    for col in ("issue_date", "target_date"):
        out[col] = pd.to_datetime(out[col])
    # ``run_seq`` is deliberately absent here: it is not known until the claim loop in
    # :func:`record` succeeds, and coercing an all-null placeholder to int64 would fail.
    for col in ("lead_days", "schema_version"):
        if col in out.columns:
            out[col] = pd.to_numeric(out[col]).astype("int64")
    for col in ("days_since_last_obs", "n_valid_pixels"):
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").astype("Int64")
    for col in ("predicted_value", "predicted_lo_80", "predicted_hi_80",
                "predicted_lo_95", "predicted_hi_95", "climatology_value"):
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").astype("float64")
    for col in ("basis", "model_version"):
        out[col] = out[col].astype("string")
    if "predictors_snapshot" in out.columns:
        out["predictors_snapshot"] = out["predictors_snapshot"].astype("string")
    return out


def _next_run_seq(issue_dir: Path) -> int:
    seqs = [
        int(m.group(1)) for p in issue_dir.iterdir()
        if (m := _RUN_FILE_RE.match(p.name))
    ] if issue_dir.exists() else []
    return max(seqs, default=0) + 1


# ---------------------------------------------------------------------------------------
# Read — the whole archive, or the views a product actually asks for
# ---------------------------------------------------------------------------------------
def read(
    root: str | Path | None = None,
    *,
    issue_date: str | pd.Timestamp | None = None,
    include_backtests: bool = False,
) -> pd.DataFrame:
    """Every archived row, oldest issue first. Returns an empty framed-correctly table if none.

    Files are read individually and unioned rather than handed to a dataset scanner, so a store
    holding two :data:`SCHEMA_VERSION`\\ s reads back with the missing columns as NaN instead of
    failing — which is the only tolerable behaviour when old files can never be migrated.

    Every file's path is checked against its own contents; a disagreement raises rather than being
    reconciled, because there is no way to know which of the two is the corrupted one.
    """
    root = Path(root or REGISTRY_ROOT)
    paths = _run_paths(root, issue_date=issue_date)
    if not paths:
        return pd.DataFrame(columns=COLUMNS)

    frames = []
    for path in paths:
        part = pd.read_parquet(path)
        _check_path_agrees(path, part)
        frames.append(part)

    out = pd.concat(frames, ignore_index=True)
    out = out.reindex(columns=COLUMNS + [c for c in out.columns if c not in COLUMNS])
    out = _restore_read_dtypes(out)
    if not include_backtests:
        out = _drop_backtests(out)
    return out.sort_values(["issue_date", "run_seq", "target_date", "lead_days"]).reset_index(
        drop=True
    )


def _restore_read_dtypes(frame: pd.DataFrame) -> pd.DataFrame:
    """Put back the dtypes parquet does not actually round-trip.

    ⚠ **Parquet stores timestamps in microseconds, so a ``datetime64[ns]`` column written by
    :func:`record` comes back as ``datetime64[us]``.** Nothing warns, and both dtypes print
    identically. It matters because :func:`score` joins ``target_date`` against an observation
    series whose index is ``[ns]``, and dtype-mismatched datetime joins are the kind of thing that
    works on one pandas/pyarrow pair and returns all-null on the next — a silently unscoreable
    archive rather than an error.

    Unions across :data:`SCHEMA_VERSION`\\ s leave genuinely absent columns all-null, so every
    cast here has to tolerate that; the counts are nullable ``Int64`` for the same reason.
    """
    out = frame.copy()
    for col in ("issue_date", "target_date"):
        if col in out.columns:
            out[col] = pd.to_datetime(out[col]).astype("datetime64[ns]")
    for col in ("lead_days", "run_seq", "schema_version", "days_since_last_obs", "n_valid_pixels"):
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").astype("Int64")
    # These two are non-null by contract on every row, so they narrow to plain int64 — a nullable
    # dtype here would leak into every groupby key downstream.
    for col in ("lead_days", "run_seq"):
        if col in out.columns and out[col].notna().all():
            out[col] = out[col].astype("int64")
    return out


def _run_paths(root: Path, *, issue_date=None) -> list[Path]:
    if not root.exists():
        return []
    dirs = sorted(d for d in root.iterdir() if _ISSUE_DIR_RE.match(d.name))
    if issue_date is not None:
        wanted = _ISSUE_DIR % pd.Timestamp(issue_date).date()
        dirs = [d for d in dirs if d.name == wanted]
    return [p for d in dirs for p in sorted(d.iterdir()) if _RUN_FILE_RE.match(p.name)]


def _check_path_agrees(path: Path, part: pd.DataFrame) -> None:
    want_issue = _ISSUE_DIR_RE.match(path.parent.name).group(1)
    want_seq = int(_RUN_FILE_RE.match(path.name).group(1))
    got_issue = sorted({str(pd.Timestamp(d).date()) for d in part["issue_date"].dropna().unique()})
    got_seq = sorted(set(part["run_seq"].dropna().unique()))
    if got_issue != [want_issue] or got_seq != [want_seq]:
        raise ValueError(
            f"{path} contradicts its own path: path says issue_date={want_issue} "
            f"run_seq={want_seq}, contents say issue_date={got_issue} run_seq={got_seq}. "
            "Registry files are written once and never edited, so one of the two is corrupt — "
            "this is not reconcilable automatically."
        )


def _drop_backtests(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty or "model_version" not in frame.columns:
        return frame
    is_bt = frame["model_version"].astype("string").str.startswith(BACKTEST_PREFIX).fillna(False)
    if is_bt.any():
        log.info("excluding %d replayed (backtest) row(s); pass include_backtests=True to keep",
                 int(is_bt.sum()))
    return frame[~is_bt]


def latest(
    target_date: str | pd.Timestamp | None = None,
    root: str | Path | None = None,
    *,
    include_backtests: bool = False,
) -> pd.DataFrame:
    """The forecast currently in force — what the product should be displaying.

    With no ``target_date``: every row of the most recent issue date's highest ``run_seq``. That
    is "the last thing the system said", and taking the highest ``run_seq`` rather than the first
    is the point of the column — a re-run supersedes for *display* while both stay archived.

    With a ``target_date``: the single freshest claim about that day, from the latest
    ``(issue_date, run_seq)`` that predicted it. Because ``lead_days`` is determined by
    ``target_date - issue_date``, the freshest claim is also the shortest-lead one.
    """
    rows = read(root, include_backtests=include_backtests)
    if rows.empty:
        return rows
    if target_date is not None:
        rows = rows[rows["target_date"] == pd.Timestamp(target_date)]
        if rows.empty:
            return rows
        return rows.sort_values(["issue_date", "run_seq"]).tail(1).reset_index(drop=True)

    newest_issue = rows["issue_date"].max()
    day = rows[rows["issue_date"] == newest_issue]
    return day[day["run_seq"] == day["run_seq"].max()].reset_index(drop=True)


def history(
    target_date: str | pd.Timestamp,
    root: str | Path | None = None,
    *,
    include_backtests: bool = False,
) -> pd.DataFrame:
    """Every forecast ever made for one target day, at decreasing lead.

    This is the view that answers *what did we say about 15 March, and when did we start saying
    it* — a forecast at lead 7, then 6, then 5, each a separate archived row. A store that
    overwrote would return one row here, and the convergence (or the lurch) would be invisible.
    """
    rows = read(root, include_backtests=include_backtests)
    if rows.empty:
        return rows
    out = rows[rows["target_date"] == pd.Timestamp(target_date)]
    return out.sort_values(["lead_days", "issue_date", "run_seq"], ascending=[False, True, True]
                           ).reset_index(drop=True)


# ---------------------------------------------------------------------------------------
# Scoring — a DERIVED view. Writes nothing, mutates nothing.
# ---------------------------------------------------------------------------------------
def quantile_matrix(rows: pd.DataFrame) -> np.ndarray:
    """The archived interval endpoints as an ``(n_rows, 5)`` array aligned to
    :data:`QUANTILE_LEVELS`.

    This is the *shape* a proper scoring rule consumes, deliberately separated from the rule
    itself so ``D3`` supplies the metric and this module never grows a second definition of it.
    """
    return np.column_stack([
        pd.to_numeric(rows[c], errors="coerce").to_numpy(dtype="float64")
        for c in QUANTILE_COLUMNS
    ])


def _resolve_crps():
    """Import ``D3``'s CRPS. **The marked import site — do not implement a metric here.**

    Two definitions of CRPS in one repository is the failure this indirection exists to prevent:
    the dashboard and the model report different numbers, both are formatted correctly, and
    nobody can tell which is which. ``aqaba_chl.model`` does not exist yet (task ``D3``).

    The contract ``D3`` must satisfy::

        crps_quantile(
            actual: np.ndarray,                  # (n,)   truth, log space
            levels: Sequence[float],             # (k,)   QUANTILE_LEVELS
            quantiles: np.ndarray,               # (n, k) quantile_matrix() output
        ) -> np.ndarray                          # (n,)   per-row score, lower is better

    Returns ``(callable, source)`` or ``(None, reason)``. A missing metric yields NaN with the
    reason recorded on every row — never a zero, which reads as a perfect score.
    """
    try:
        from .model import crps_quantile
    except ImportError as exc:
        return None, f"unavailable — task D3 has not landed ({exc.__class__.__name__}: {exc})"
    return crps_quantile, "aqaba_chl.model.crps_quantile"


def score(
    truth: pd.Series,
    root: str | Path | None = None,
    *,
    rows: pd.DataFrame | None = None,
    include_backtests: bool = False,
) -> pd.DataFrame:
    """Join the archive against what actually happened. Returns a new table; writes nothing.

    ``truth`` is the observed daily basin series in **mg m-3** with gaps left as NaN — the output
    of :func:`aqaba_chl.nowcast.basin_series`. It is logged internally, matching
    :func:`aqaba_chl.verification.backfill`, so scoring happens on the scale the intervals were
    built on.

    Output is a superset of :data:`aqaba_chl.verification.COLUMNS`, so the existing skill and
    calibration functions consume it directly::

        scored = registry.score(basin_series())
        verification.score_by_lead(scored)
        verification.calibration(scored)

    ⚠ ``crps`` is NaN until ``D3`` lands, and ``crps_source`` says why on every row. Read that
    column before quoting the metric — see :func:`_resolve_crps`.

    Rows whose target day was never observed cannot be scored and are dropped, but they are
    **counted**, in ``df.attrs["unscored_rows"]`` and ``df.attrs["unscored_targets"]``. "We scored
    every forecast" and "we scored every forecast whose day the satellite saw" are different
    statements and only one of them is true; a silently shortened table asserts the wrong one.
    """
    rows = read(root, include_backtests=include_backtests) if rows is None else rows.copy()
    scored = rows.reset_index(drop=True)
    if scored.empty:
        scored.attrs.update(unscored_rows=0, unscored_targets=0, crps_source=None)
        return scored

    obs = truth.dropna()
    obs = pd.Series(np.log(obs.to_numpy(dtype="float64")), index=pd.DatetimeIndex(obs.index))

    actual = scored["target_date"].map(obs)
    unscoreable = actual.isna()
    if unscoreable.any():
        log.info(
            "%d of %d archived row(s) have no observation on their target day and cannot be "
            "scored (%d distinct target dates)",
            int(unscoreable.sum()), len(scored),
            int(scored.loc[unscoreable, "target_date"].nunique()),
        )
    n_unscored = int(unscoreable.sum())
    n_unscored_targets = int(scored.loc[unscoreable, "target_date"].nunique())

    scored = scored[~unscoreable].reset_index(drop=True)
    actual = actual[~unscoreable].reset_index(drop=True)

    scored["actual_value"] = actual.astype("float64")
    scored["actual_obs_date"] = scored["target_date"]
    scored["error"] = scored["actual_value"] - scored["predicted_value"]
    scored["sq_error"] = scored["error"] ** 2
    scored["sq_error_clim"] = (scored["actual_value"] - scored["climatology_value"]) ** 2
    for level in ("80", "95"):
        lo, hi = scored[f"predicted_lo_{level}"], scored[f"predicted_hi_{level}"]
        inside = (lo <= scored["actual_value"]) & (scored["actual_value"] <= hi)
        # NaN endpoints mean the model published no such band — that is unknown coverage, not
        # a miss, so it stays null rather than being counted as a failure.
        scored[f"in_{level}_interval"] = inside.where(lo.notna() & hi.notna()).astype("boolean")

    crps_fn, crps_source = _resolve_crps()
    if crps_fn is None:
        log.warning("CRPS %s — the crps column is NaN, not zero. Do NOT quote it.", crps_source)
        scored["crps"] = np.nan
    else:
        scored["crps"] = np.asarray(
            crps_fn(scored["actual_value"].to_numpy(dtype="float64"),
                    QUANTILE_LEVELS, quantile_matrix(scored)),
            dtype="float64",
        )
    scored["crps_source"] = crps_source

    scored.attrs.update(
        unscored_rows=n_unscored,
        unscored_targets=n_unscored_targets,
        crps_source=crps_source,
    )
    return scored


def replay_backtest(*_args, **_kwargs):
    """Replay a historical backtest into the archive. **Blocked on task ``D3``.**

    The entry point exists so the call site is settled and discoverable; the data deliberately
    does not, because a backtest is only meaningful once there is a model to back-test. Writing
    replayed rows from today's estimator would fill the archive with claims the system never made.

    When ``D3`` lands, this becomes :func:`record` with two constraints already decided here:

    1. ``model_version="backtest-<hash>"``, so :data:`BACKTEST_PREFIX` keeps replayed rows out of
       :func:`latest` and out of every operational count. A replay must never be able to surface
       as something the system said in real time.
    2. ``issue_date`` is the *historical* issue day, never today — and every leakage guard in
       :func:`aqaba_chl.verification.backfill` applies unchanged. An archived backtest that saw
       its own target day is worse than no backtest, because it looks like measured skill.
    """
    raise NotImplementedError(
        "replay_backtest is blocked on task D3 (the quantile model and its CRPS). "
        "See the docstring for the two constraints already fixed: model_version must be "
        f"{BACKTEST_PREFIX!r}-prefixed, and issue_date must be the historical day."
    )


# ---------------------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------------------
def summary(root: str | Path | None = None) -> pd.DataFrame:
    """One row per archived run: what it claimed and what it rested on."""
    rows = read(root, include_backtests=True)
    if rows.empty:
        return pd.DataFrame()
    grouped = rows.groupby(["issue_date", "run_seq"], dropna=False)
    return pd.DataFrame({
        "model_version": grouped["model_version"].first(),
        "n_rows": grouped.size(),
        "leads": grouped["lead_days"].apply(lambda s: f"{s.min()}-{s.max()}"),
        "targets": grouped["target_date"].apply(
            lambda s: f"{s.min().date()}..{s.max().date()}"
        ),
        "bases": grouped["basis"].apply(lambda s: ",".join(sorted(set(s.dropna())))),
        "issued_at_utc": grouped["issued_at_utc"].first(),
    }).reset_index()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", default=None, help=f"registry root (default: {REGISTRY_ROOT})")
    args = p.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S")
    pd.set_option("display.width", 140, "display.max_columns", 40)

    root = Path(args.root or REGISTRY_ROOT)
    runs = summary(root)
    print(f"\n{'=' * 78}\nFORECAST REGISTRY — {root}\n{'=' * 78}")
    if runs.empty:
        print("empty: no forecast has been archived yet.")
        return 0

    all_rows = read(root, include_backtests=True)
    n_bt = int(all_rows["model_version"].astype("string")
               .str.startswith(BACKTEST_PREFIX).fillna(False).sum())
    print(f"{len(all_rows)} row(s) across {len(runs)} run(s), "
          f"{all_rows['issue_date'].nunique()} issue date(s), "
          f"{all_rows['target_date'].nunique()} target day(s)")
    print(f"schema version(s) present: {sorted(all_rows['schema_version'].dropna().unique())}")
    print(f"replayed (backtest) rows: {n_bt}")
    print(f"\n--- runs ---\n{runs.to_string(index=False)}")

    reruns = runs.groupby("issue_date").size()
    if (reruns > 1).any():
        print("\n--- issue dates with more than one run (all retained, none overwritten) ---")
        print(reruns[reruns > 1].to_string())
    return 0


if __name__ == "__main__":       # pragma: no cover
    raise SystemExit(main())

"""The nowcast tab's data — the real product, not a redraw of the archive.

    python -m aqaba_chl.site.nowcast --write     # -> site/nowcast.json

⚠⚠ **THE ANCHOR IS A REAL NOWCAST**, produced by :func:`aqaba_chl.nowcast.nowcast` from the
gridded store, using only data available up to its own day. Its ``basis`` field says which of four
things the reader is being told — observation, OLCI, persistence, or climatology — and that field
matters more than the value.

⚠⚠ **THE TRAJECTORY IS SHRUNK PERSISTENCE, AND THE SHRINKAGE IS READ, NOT INVENTED.** The anomaly
decays toward climatology at the rate this project has already measured and published: the
anomaly-memory row in `NUMBERS.md` (+0.755 at 1 day, +0.301 at 7 days). **That decay IS the
method** — copying the anomaly forward unshrunk scores worse than climatology from day 2 onward.

⚠ **The dates end where the satellite record ends.** The store's last day is the newest forecast
possible; there is no run loop bringing in new observations, because **A-6b is deferred**. Re-running
the build re-reads the same store and honestly produces the same day. The page says the issue date
so nobody has to guess how fresh it is.
"""

from __future__ import annotations

import json
import re
import sys

import numpy as np
import pandas as pd

from .. import config
from . import data

LOG = config.PROCESSED / "verification_log_full.parquet"
OUT = config.PROJECT_ROOT / "site" / "nowcast.json"

HORIZON = 7
#: ⚠ Days 1-3 carry roughly twice the skill of days 4-7. The boundary is where this system's
#: skill falls off, not a design choice — see the per-lead figures read from NUMBERS.md.
SOLID_THROUGH = 3

#: A day when something was actually happening, rendered beside the current one on the Nowcast tab.
#: ⚠ **A design that only reads well on a quiet day is a design nobody has tested.** The live panel
#: shows whatever the newest data supports — often, correctly, a dull day — so the tab also carries
#: the most extreme recent observed state in the record: 2025-03-16, 99.7th percentile, a real
#: observation rather than persistence. It is labelled as a past event and never as current.
WORKED_EXAMPLE = "2025-03-16"

#: ⚠ The last day MODIS Aqua published, measured against CMR on 2026-08-10 — not a guess about the
#: mission. Everything after it is absent from the archive, so no ingest can reach it.
LAST_GRANULE = "2026-05-30"


def _leads(value: str) -> list[float]:
    parts = re.findall(r"[-−+]?\d*\.\d+", value.replace("−", "-"))
    if len(parts) < HORIZON:
        raise data.Missing(f"expected {HORIZON} per-lead values, found {len(parts)} in {value!r}")
    return [float(p) for p in parts[:HORIZON]]


def _memory(value: str) -> tuple[float, float]:
    """Autocorrelation at 1 and 7 days out of the anomaly-memory row. This IS the shrinkage."""
    # ⚠ Keyed by DAY, not by value — `dict(findall(...))` maps group 1 to group 2, so the naive
    # form produced {"+0.755": "1"} and the lookup silently missed.
    at = {day: rho for rho, day in
          re.findall(r"([-−+]?[\d.]+)\s*@\s*(\d+)d", value.replace("−", "-"))}
    if "1" not in at or "7" not in at:
        raise data.Missing(f"anomaly memory row lacks @1d and @7d: {value!r}")
    return float(at["1"]), float(at["7"])


def build(when=None) -> dict:
    from .. import nowcast as engine

    rows = data.canonical_rows()
    if not LOG.exists():
        raise data.Missing(
            "NO DATA FILE — the verification log is not on this machine. "
            f"Expected {LOG.relative_to(config.PROJECT_ROOT)}. "
            "Fix: `python -m aqaba_chl.verification --report "
            "--zarr data/processed/goa_gridded_full.zarr`")
    log = pd.read_parquet(LOG)
    if log.empty:
        raise data.Missing("ARCHIVE EMPTY — the verification log holds no rows")

    try:
        # ⚠⚠ THE 24-YEAR STORE, EXPLICITLY. `basin_series()` defaults to the 10-year
        # `goa_gridded.zarr`, and NUMBERS.md states that every published figure is on
        # `goa_gridded_full.zarr` — the site was reading the shorter one, which changes the
        # climatology every percentile on this page is measured against.
        series = engine.basin_series(str(config.PROCESSED / "goa_gridded_full.zarr"))
        state = engine.nowcast(series, when=when)
    except FileNotFoundError as exc:
        raise data.Missing(
            f"NO GRIDDED STORE — {exc}. "
            "Fix: `python -m aqaba_chl.ingest.gridded`") from exc

    skill = _leads(data.figure(rows, r"Estimand B \(reported\), leads").value)
    copied = _leads(data.figure(rows, r"Copied-forward skill, leads").value)
    rho1, rho7 = _memory(data.figure(rows, r"Anomaly memory").value)

    # Empirical interval half-widths per lead — what "calibrated" means here.
    widths = {}
    for lead in range(1, HORIZON + 1):
        g = log[log.lead_days == lead]
        if not g.empty:
            widths[lead] = ((g.predicted_hi_80 - g.predicted_lo_80).median() / 2,
                            (g.predicted_hi_95 - g.predicted_lo_95).median() / 2)

    clim_log = float(np.log(state.climatology))
    anom = float(state.anomaly_log or 0.0)

    days = []
    for lead in range(1, HORIZON + 1):
        # ⚠ Exponential decay between the two PUBLISHED autocorrelations. The anomaly shrinks
        # toward climatology; it is not carried forward flat, which is the whole finding.
        frac = (lead - 1) / (HORIZON - 1)
        rho = float(np.exp(np.log(rho1) + frac * (np.log(rho7) - np.log(rho1))))
        value = clim_log + anom * rho
        w80, w95 = widths.get(lead, (None, None))
        # ⚠⚠ Interval bounds are emitted in mg m-3 as well as log space. The MODEL works in logs;
        # the DISPLAY must not — a reader who sees "-2.00" on a chlorophyll chart has no way to
        # connect it to the 0.242 in the headline or the table.
        def _chl(v):
            return float(np.exp(v))

        days.append({
            "lead": lead,
            "date": (state.date + pd.Timedelta(days=lead)).strftime("%Y-%m-%d"),
            "value": value,
            "chl": _chl(value),
            "rho": rho,
            "w80": float(w80) if w80 is not None else None,
            "w95": float(w95) if w95 is not None else None,
            "lo80_chl": _chl(value - w80) if w80 is not None else None,
            "hi80_chl": _chl(value + w80) if w80 is not None else None,
            "lo95_chl": _chl(value - w95) if w95 is not None else None,
            "hi95_chl": _chl(value + w95) if w95 is not None else None,
            "skill": skill[lead - 1],
            "copied": copied[lead - 1],
            "tier": "solid" if lead <= SOLID_THROUGH else "faded",
        })

    census = data.figure(rows, r"^Day census").value
    split = [{"basis": m.group(2).strip(), "share": float(m.group(1))}
             for m in re.finditer(r"([\d.]+)%\s*([a-z\- ]+)", census, re.IGNORECASE)]

    # ⚠⚠ Whether there is an anomaly AT ALL decides whether the shrinkage and skill columns mean
    # anything for THIS forecast. With nothing observed the anomaly is exactly zero, so the
    # forecast IS climatology: it retains 75.5% of nothing, and a climatology forecast has no
    # skill over climatology by construction. The published per-lead skill is the system's
    # long-run figure and must not be printed as if it described this run.
    has_anomaly = abs(anom) > 0.0

    return {
        "has_anomaly": has_anomaly,
        "issued": state.date.strftime("%Y-%m-%d"),
        "basis": state.basis,
        "obs_age_d": state.obs_age_d,
        "alarm": state.alarm,
        "chl": float(state.chl) if state.chl is not None else None,
        "climatology": float(state.climatology),
        "percentile": float(state.percentile) * 100 if state.percentile is not None else None,
        "envelope": {"lo": float(np.log(state.envelope[0])),
                     "hi": float(np.log(state.envelope[1])),
                     "median": clim_log,
                     "lo_chl": float(state.envelope[0]), "hi_chl": float(state.envelope[1])},
        "days": days,
        "basis_split": split,
        "calibration": data.figure(rows, r"^Interval calibration").value,
        "memory": data.figure(rows, r"Anomaly memory").value,
        "horizon": HORIZON,
        "solid_through": SOLID_THROUGH,
        "is_operational": False,
        # ⚠⚠ TWO SEPARATE GAPS, AND CONFLATING THEM WAS THE PREVIOUS TEXT'S ERROR. It blamed the
        # store's end date on A-6b; A-6b is the daily AUTOMATION, not the ingest, and automation
        # cannot fetch data that does not exist. State both, with the right cause on each.
        "gap_data": (
            f"MODIS Aqua's record ends {LAST_GRANULE}. The store is current to the run date and "
            f"holds every observation that exists; the {{age}}-day gap since the last one is the "
            "satellite's, not the pipeline's. Nothing can close it from orbit."),
        "gap_automation": (
            "A-6b — the daily run loop — is deferred, so the store advances only when the ingest "
            "is run by hand (`python -m aqaba_chl.ingest.gridded --years <start> <end>`). That is "
            "a scheduling gap and it is separate from the one above."),
        "why_not_operational": (
            f"MODIS Aqua's record ends {LAST_GRANULE} and this store is current to the run date, "
            "so the seasonal average is genuinely all there is right now — that gap is the "
            "satellite's, not the pipeline's. Separately, A-6b (the daily automation) is deferred, "
            "so advancing the store is a manual ingest rather than a scheduled one."),
    }


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    try:
        panel = build()
    except data.Missing as exc:
        print(f"nowcast unavailable: {exc}")
        return 2
    when = None
    for a in argv:
        if a.startswith("--when="):
            when = pd.Timestamp(a.split("=", 1)[1])
    if when is not None:
        panel = build(when=when)
    if "--write" in argv:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(panel, indent=2))
        print(f"wrote {OUT}")
    else:
        print(json.dumps(panel, indent=2)[:900])
    return 0


if __name__ == "__main__":
    sys.exit(main())

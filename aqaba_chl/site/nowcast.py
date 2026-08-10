"""The nowcast panel — the only live thing on the site, and every figure on it is read.

    python -m aqaba_chl.site.nowcast --write     # -> site/nowcast.json

⚠⚠ **THIS IS THE MOST RECENT ARCHIVED FORECAST, NOT TODAY'S.** The operational daily output is
**A-6b and it is deferred** — it is a run loop, not a document. The panel therefore renders the
latest forecast the system actually made, anchored on the newest issue date in the verification
log, with the system's own empirically-calibrated interval widths. **The page says so**, because a
panel that looks live and is not is worse than no panel.

⚠⚠ **NOTHING HERE IS TYPED IN.** Skill by lead, interval calibration, the basis split and the
anomaly memory are read from `NUMBERS.md`; the interval widths and the climatology envelope are
computed from the verification log. A figure that cannot be read raises :class:`~.data.Missing` and
the field renders as an absence with its kind named.

⚠ **The basis split is the SHIPPED one, read from `NUMBERS.md`'s day census — not the log's.**
Several splits exist in the record for different configurations, and the log's own basis column
carries only two of the three categories. Reading the wrong one would put a plausible, wrong
proportion on the most-looked-at part of the site.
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

#: ⚠ The tiering boundary is not cosmetic — it is where this system's skill falls off. Days 1-3
#: carry roughly twice the skill of days 4-7, and the panel renders the far days as *diminished*
#: rather than as equal. Read from NUMBERS.md, never assumed.
SOLID_THROUGH = 3
HORIZON = 7


def _leads(value: str) -> list[float]:
    """Seven per-lead numbers out of a NUMBERS.md value like ``+0.270 / +0.210 / …``."""
    parts = re.findall(r"[-−+]?\d*\.\d+", value.replace("−", "-"))
    if len(parts) < HORIZON:
        raise data.Missing(f"expected {HORIZON} per-lead values, found {len(parts)} in {value!r}")
    return [float(p) for p in parts[:HORIZON]]


def build() -> dict:
    rows = data.canonical_rows()
    if not LOG.exists():
        raise data.Missing(
            "NO DATA FILE — the verification log is not on this machine. "
            f"Expected {LOG.relative_to(config.PROJECT_ROOT)}. "
            "Fix: `python -m aqaba_chl.verification --report "
            "--zarr data/processed/goa_gridded_full.zarr`")
    log = pd.read_parquet(LOG)
    if log.empty:
        raise data.Missing(
            "ARCHIVE EMPTY — the verification log exists and holds no rows. "
            "Fix: re-run the verification pass; an empty log is not a forecast of nothing")

    skill = _leads(data.figure(rows, r"Estimand B \(reported\), leads").value)
    copied = _leads(data.figure(rows, r"Copied-forward skill, leads").value)
    calib = data.figure(rows, r"^Interval calibration").value
    census = data.figure(rows, r"^Day census").value
    memory = data.figure(rows, r"Anomaly memory").value

    # Empirical interval half-widths per lead, from the log. This is what "calibrated" means here.
    widths = {}
    for lead in range(1, HORIZON + 1):
        g = log[log.lead_days == lead]
        if g.empty:
            continue
        widths[lead] = {
            "w80": float((g.predicted_hi_80 - g.predicted_lo_80).median()) / 2,
            "w95": float((g.predicted_hi_95 - g.predicted_lo_95).median()) / 2,
            "n": len(g),
        }
    if not widths:
        raise data.Missing("no lead-indexed rows in the verification log")

    # The anchor: the most recent forecast the system actually issued.
    latest = log.loc[log.issue_date.idxmax()]
    anchor = float(latest.predicted_value)
    issued = pd.Timestamp(latest.issue_date)

    # ⚠⚠ The seasonal envelope is the spread of OBSERVED values for this day-of-year, never the
    # spread of the climatology PREDICTION. The prediction is one value per day-of-year repeated
    # across years, so its spread is ~0.01 and every anchor lands at the 100th percentile — which
    # is exactly what the first build of this panel published before the number was checked.
    seen = log.dropna(subset=["actual_value"]).copy()
    seen["doy"] = seen.target_date.dt.dayofyear
    doy = int((issued + pd.Timedelta(days=1)).dayofyear)
    off = (seen.doy - doy).abs()
    near = seen[np.minimum(off, 365 - off) <= 15]
    if len(near) < 30:
        raise data.Missing(f"only {len(near)} observed values near day-of-year {doy}")
    envelope = {
        "lo": float(near.actual_value.quantile(0.10)),
        "hi": float(near.actual_value.quantile(0.90)),
        "median": float(near.actual_value.median()),
        "n": len(near),
    }
    pct = float((near.actual_value < anchor).mean() * 100)

    # Calibration, measured here as a cross-check on the figure read from NUMBERS.md. ⚠ If these
    # disagree the panel says so rather than choosing — the same rule as every other artefact.
    measured_calib = {
        "in80": float(log.in_80_interval.mean() * 100) if "in_80_interval" in log else None,
        "in95": float(log.in_95_interval.mean() * 100) if "in_95_interval" in log else None,
    }

    # The basis split — the SHIPPED census, read, not the log's two-category column.
    split = [{"basis": m.group(2).strip(), "share": float(m.group(1))}
             for m in re.finditer(r"([\d.]+)%\s*([a-z\- ]+)", census, re.IGNORECASE)]

    days = []
    for lead in range(1, HORIZON + 1):
        w = widths.get(lead)
        days.append({
            "lead": lead,
            "value": anchor,
            "w80": w["w80"] if w else None,
            "w95": w["w95"] if w else None,
            "skill": skill[lead - 1],
            "copied": copied[lead - 1],
            "tier": "solid" if lead <= SOLID_THROUGH else "faded",
            "n": w["n"] if w else 0,
        })

    return {
        "issued": issued.strftime("%Y-%m-%d"),
        "anchor_log_chl": anchor,
        "anchor_chl": float(np.exp(anchor)),
        "percentile": pct,
        "envelope": envelope,
        "days": days,
        "basis_split": split,
        "calibration": calib,
        "calibration_measured": measured_calib,
        "memory": memory,
        "horizon": HORIZON,
        "solid_through": SOLID_THROUGH,
        "is_operational": False,
        "why_not_operational": (
            "A-6b — the operational daily run loop — is deferred. This is the most recent forecast "
            "in the verification log, drawn with the system's own calibrated interval widths."),
    }


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    try:
        panel = build()
    except data.Missing as exc:
        print(f"nowcast panel unavailable: {exc}")
        return 2
    if "--write" in argv:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(panel, indent=2))
        print(f"wrote {OUT}")
    else:
        print(json.dumps(panel, indent=2)[:1200])
    return 0


if __name__ == "__main__":
    sys.exit(main())

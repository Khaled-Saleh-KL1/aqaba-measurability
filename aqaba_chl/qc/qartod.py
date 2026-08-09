"""QARTOD tests via ``ioos_qc`` — the community implementation, deliberately not reimplemented.

    from aqaba_chl.qc import qartod
    flags = qartod.run(series, config=qartod.THERMAL)

⚠ **We do not write these tests.** NOAA IOOS maintains them, they are the reference implementation
that operational programmes are audited against, and a hand-rolled spike test that disagrees with
QARTOD by one flag is worse than useless in a report meant to be trusted. The value this module
adds is the **configuration** — the per-stream thresholds — and those are the part that is ours to
justify.

⚠⚠ **Passing QARTOD is not a clean bill of health.** Every one of the fifteen silent failures this
project has recorded would pass every test in this file: they were plausible values telling a
false story. QARTOD screens values; :mod:`aqaba_chl.qc.checks` screens the story. The report runs
both and a stream that skipped the second is marked as such.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import Flag


@dataclass(slots=True)
class Config:
    """Per-stream QARTOD thresholds. Every field is a judgement and carries its reason inline."""

    #: (fail_lo, fail_hi, suspect_lo, suspect_hi) in the stream's own units.
    gross_range: tuple[float, float, float, float] | None = None
    #: Threshold on |x[i] - (x[i-1]+x[i+1])/2|. Suspect then fail.
    spike: tuple[float, float] | None = None
    #: Max change per hour, suspect then fail.
    rate_of_change: tuple[float, float] | None = None
    #: (suspect_run, fail_run, tolerance) for the flat-line test.
    flat_line: tuple[int, int, float] | None = None
    notes: dict[str, str] = field(default_factory=dict)


#: Sea temperature over the northern Gulf of Aqaba, 100 m Landsat scene means.
#: ⚠ The gross range is set from the CRW virtual station's own 41-year envelope (20.4-31.0 C
#: observed) widened by 3 K, NOT from a textbook ocean range: a global -2..40 C window would pass
#: literally every value this basin can produce and screen nothing.
THERMAL = Config(
    gross_range=(15.0, 36.0, 19.0, 32.0),
    spike=(2.0, 4.0),
    # ⚠ Scene means are 8-16 days apart, so a per-hour rate is meaningless here and is left off
    # rather than set to a number that would never trigger. Turn it on for a moored stream.
    rate_of_change=None,
    flat_line=(3, 5, 1e-6),
    notes={
        "gross_range": "CRW 1985-2026 envelope over this basin, widened 3 K",
        "rate_of_change": "OFF — irregular 8-16 day sampling makes a per-hour rate undefined",
        "flat_line": "an exact repeat of a scene mean to 1e-6 K is a duplicate, not weather",
    },
)

#: Sea level in millimetres, monthly means. The sentinel is handled in checks.sentinel, not here.
SEA_LEVEL = Config(
    gross_range=(6000.0, 8000.0, 6500.0, 7500.0),
    spike=(200.0, 500.0),
    flat_line=(4, 8, 1e-6),
    notes={"gross_range": "PSMSL RLR values sit near 7000 mm by construction of the datum"},
)


def run(series: pd.Series, config: Config, *, time: pd.Series | None = None) -> pd.DataFrame:
    """Apply every configured test. Returns one column of flags per test, plus ``aggregate``.

    ``aggregate`` is the **worst** flag across tests, which is the QARTOD convention: a value that
    fails any test fails. NOT_EVALUATED never outvotes a real result.
    """
    from ioos_qc import qartod as q

    v = pd.to_numeric(series, errors="coerce").to_numpy(float)
    t = (pd.to_datetime(time).to_numpy() if time is not None
         else pd.to_datetime(series.index).to_numpy())
    out = pd.DataFrame(index=series.index)

    if config.gross_range:
        fl, fh, sl, sh = config.gross_range
        out["gross_range"] = q.gross_range_test(inp=v, fail_span=(fl, fh), suspect_span=(sl, sh))
    if config.spike:
        s, f = config.spike
        out["spike"] = q.spike_test(inp=v, suspect_threshold=s, fail_threshold=f)
    if config.rate_of_change:
        s, _f = config.rate_of_change
        out["rate_of_change"] = q.rate_of_change_test(inp=v, tinp=t, threshold=s)
    if config.flat_line:
        sr, fr, tol = config.flat_line
        out["flat_line"] = q.flat_line_test(inp=v, tinp=t, suspect_threshold=sr,
                                            fail_threshold=fr, tolerance=tol)

    cols = [c for c in out.columns]
    out["aggregate"] = (out[cols].replace(int(Flag.NOT_EVALUATED), np.nan).max(axis=1)
                        .fillna(int(Flag.NOT_EVALUATED)).astype(int)) if cols else int(Flag.NOT_EVALUATED)
    return out


def summarise(flags: pd.DataFrame) -> dict[str, dict[str, int]]:
    """Counts per flag value per test — what the reliability report tabulates."""
    names = {int(f): f.name for f in Flag}
    return {col: {names.get(int(k), str(k)): int(n)
                  for k, n in flags[col].value_counts().sort_index().items()}
            for col in flags.columns}

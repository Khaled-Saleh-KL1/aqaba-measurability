"""F3 — the 42-year thermal record, drawn without the trend line it is begging for.

    python -m aqaba_chl.figures --only f3_archive

THE TWO THINGS THIS FIGURE REFUSES TO DO
----------------------------------------
1. **No trend line.** The record crosses an uncorrected −0.811 K step where ETM+/TM give way to
   TIRS in 2013; a slope fitted across that boundary is an artefact with a p-value, and it would be
   the first thing a viewer's eye completes on a scatter through time. The scene means are drawn as
   points coloured by instrument, and nothing connects or fits them. A test
   (``tests/test_figures.py``) asserts no sloped line artist exists on the axes.
2. **2012 is left empty, not interpolated.** There is no usable scene in 2012; the gap is a finding
   about the archive, and filling it would manufacture data. It is shaded and labelled rather than
   bridged.

Instruments are coloured, never joined — TM (120 m), ETM+ (60 m) and TIRS (100 m) are different
measurements of the same water and this figure does not pretend otherwise.
"""

from __future__ import annotations

import numpy as np

from . import Figure, InputMissing
from ._style import INSTRUMENT_COLOURS, finish

_CAVEAT = ("13 years at 100 m processed from a 42-year archive; instruments differ by up to 0.8 K "
           "and are NOT joined here")
_COMMAND = "python -m aqaba_chl.thermal.archive"
_GAP_YEAR = 2012
_ORDER = ("tm", "etm+", "tirs")   # legend order = chronological instrument succession


def load():
    """Scene means with their instrument label, via the cross-sensor loader. No network."""
    from ..qc import cross_sensor as cs

    if not cs.default_series().exists():
        raise InputMissing(
            f"{cs.default_series()} — rebuild with `python -m aqaba_chl.thermal.archive` (~10 min)")
    return cs.load()[["date", "value", "sensor"]].copy()


def render(series=None):
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    d = load() if series is None else series.copy()
    d = d.dropna(subset=["date", "value"])

    import datetime as _dt

    fig, ax = plt.subplots(figsize=(12.0, 5.2))

    # Scene means, one instrument at a time, each its own fixed colour. Points only — never a line.
    for inst in _ORDER:
        g = d[d.sensor == inst]
        if g.empty:
            continue
        ax.scatter(g.date, g.value, s=10, color=INSTRUMENT_COLOURS[inst], alpha=0.65,
                   edgecolor="none", label=f"{inst.upper()}  ({len(g)})", zorder=2)

    # Scope the y-view to the physical SST range. The archive carries a few scenes that FAIL the
    # QARTOD gross-range test (e.g. an ~80 °C scene mean); they are NOT deleted here — that is the
    # QC page's call — but they must not compress the whole record into a thin band. The off-scale
    # count is stated so the scoping is visible, not silent.
    v = d.value.to_numpy(float)
    ylo, yhi = np.nanpercentile(v, [0.5, 99.5])
    pad = (yhi - ylo) * 0.18
    ax.set_ylim(ylo - pad, yhi + pad)
    off = int(((v < ylo - pad) | (v > yhi + pad)).sum())

    # Annotations are drawn AFTER the y-view is set, so they sit against the visible range.
    top = ax.get_ylim()[1]

    # The 2012 gap, shaded and labelled — visibly empty, never bridged. (A Polygon, not a line.)
    ax.axvspan(_dt.date(_GAP_YEAR, 1, 1), _dt.date(_GAP_YEAR, 12, 31),
               color="#cccccc", alpha=0.8, zorder=0)
    ax.text(_dt.date(_GAP_YEAR, 7, 1), top, f"{_GAP_YEAR}\nno scene", ha="right", va="top",
            fontsize=7, color="#666666")

    # The instrument boundary that carries the uncorrected step — a vertical marker (constant x),
    # never a fit. Drawn where TIRS takes over the record.
    tirs = d[d.sensor == "tirs"]
    if not tirs.empty:
        ax.axvline(tirs.date.min(), color="#333333", ls=":", lw=1.2, zorder=1)
        ax.text(tirs.date.min(), top, "  TIRS onset — uncorrected −0.8 K step",
                ha="left", va="top", fontsize=7.5, color="#333333")

    if off:
        ax.text(0.995, 0.02, f"{off} scene(s) off-scale — gross-range fail, see the QC page",
                transform=ax.transAxes, ha="right", va="bottom", fontsize=7, color="#7a1f1f")

    ax.set_ylabel("scene mean sea-surface temperature  (°C)")
    ax.set_xlabel("year")
    ax.xaxis.set_major_locator(mdates.YearLocator(5))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper left", fontsize=8, frameon=False, ncol=3, title="instrument (n scenes)")

    span = (d.date.min(), d.date.max())
    years = sorted(d.date.dt.year.unique())
    missing = [y for y in range(years[0], years[-1] + 1) if y not in years]
    gaps = ("every year but " + ", ".join(map(str, missing))) if missing else "no gaps"
    fig.suptitle(f"{len(d):,} scenes · {span[0].date()}→{span[1].date()} · {gaps} · not joined",
                 fontsize=11.5, weight="bold", y=0.98)
    return finish(fig, scope="GULF", caveat=_CAVEAT, command=_COMMAND)


FIGURE = Figure(
    name="f3_archive",
    claim="the 42-year Landsat thermal record drawn honestly — coloured by instrument, 2012 left "
          "empty, and no trend line across the uncorrected 2013 step",
    render=render,
)

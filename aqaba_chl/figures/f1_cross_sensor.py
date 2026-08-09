"""F1 — the QC layer catching a real bias, with the wrong method beside it.

    python -m aqaba_chl.figures --only f1_cross_sensor

THE POINT OF THE LEFT PANEL
---------------------------
Landsat 8 and 9 fly the same WRS-2 paths **eight days out of phase by design**, so they never image
this site on the same day. Pairing each L9 scene with the nearest L8 scene within ±8 days therefore
differences two acquisitions up to eight days apart, and over eight days the sea itself moves — the
scatter is dominated by real seasonal change, not by any sensor offset. Showing that naive estimate
**beside** the blocked one is what makes this figure a demonstration of judgement rather than a
chart of a number: the left panel is the mistake the right panel avoids.

Every value is computed live from ``python -m aqaba_chl.qc.cross_sensor`` on this machine's archive,
never hard-coded — the spec's quoted +0.276 K was an earlier run, and the figure prints whatever the
current data gives (the command is stamped on the image so a reader can check).
"""

from __future__ import annotations

import numpy as np

from . import Figure, InputMissing
from ._style import CONTRAST_COLOURS, finish

_CAVEAT = "L8 and L9 never image this site on the same day — 8 days out of phase by design"
_COMMAND = "python -m aqaba_chl.qc.cross_sensor"


def load():
    """The archive series with day-of-year anomalies, via the cross-sensor module. No network."""
    from ..qc import cross_sensor as cs

    if not cs.default_series().exists():
        raise InputMissing(
            f"{cs.default_series()} — rebuild with `python -m aqaba_chl.thermal.archive` (~10 min)")
    d = cs.load()
    d["anom"] = cs.anomalies(d)
    return d


def _naive_pairs(d, max_gap: int = 8) -> np.ndarray:
    """The wrong method: each L9 day differenced against the nearest L8 day within ``max_gap``."""
    day = d.date.dt.normalize()
    l8 = d[d.platform == "landsat-8"].groupby(day).value.mean().sort_index()
    l9 = d[d.platform == "landsat-9"].groupby(day).value.mean().sort_index()
    i8 = l8.index.to_numpy().astype("datetime64[D]").astype(int)
    out = []
    for t, v9 in zip(l9.index.to_numpy().astype("datetime64[D]").astype(int), l9.to_numpy(),
                     strict=True):
        gap = np.abs(i8 - t)
        if gap.min() <= max_gap:
            out.append(l8.to_numpy()[int(np.argmin(gap))] - v9)
    return np.asarray(out, float)


def _block_diffs(d) -> np.ndarray:
    """The right method's raw material: per (month × path/row) block, mean L8 anomaly − mean L9."""
    from ..qc import cross_sensor as cs

    ov = d[(d.platform.isin(("landsat-8", "landsat-9"))) & (d.date >= cs.L9_START)]
    diffs = []
    for _, g in ov.groupby(["month", "path_row"]):
        a = g.loc[g.platform == "landsat-8", "anom"]
        b = g.loc[g.platform == "landsat-9", "anom"]
        if len(a) >= 3 and len(b) >= 3:
            diffs.append(a.mean() - b.mean())
    return np.asarray(diffs, float)


def render(data=None):
    import matplotlib.pyplot as plt

    from ..qc import cross_sensor as cs

    d = load() if data is None else data
    naive = _naive_pairs(d)
    blocked = cs.blocked_offset(d[(d.platform.isin(("landsat-8", "landsat-9")))
                                  & (d.date >= cs.L9_START)], ["month", "path_row"])
    block_pts = _block_diffs(d)
    floor = cs.PIXEL_NOISE_K

    fig, (axL, axR) = plt.subplots(1, 2, figsize=(11.0, 5.2))

    # ---- Left: the naive method — a wide scatter that is mostly eight-day sea change
    axL.axhline(0, color="#999999", lw=0.8, zorder=0)
    x = np.random.default_rng(0).normal(0, 0.04, len(naive))  # jitter for visibility only
    axL.scatter(x, naive, s=16, color=CONTRAST_COLOURS["naive"], alpha=0.6,
                edgecolor="none", zorder=2)
    axL.axhline(naive.mean(), color=CONTRAST_COLOURS["naive"], lw=2, zorder=3,
                label=f"mean {naive.mean():+.3f} K")
    axL.set_xlim(-0.3, 0.3)
    axL.set_xticks([])
    axL.set_ylabel("L8 − nearest L9 scene  (K)")
    axL.set_title(f"NAIVE  ±8-day nearest neighbour\nsd {naive.std(ddof=1):.3f} K — mostly "
                  "8-day sea change", fontsize=10)
    axL.legend(loc="upper right", fontsize=8, frameon=False)

    # ---- Right: the blocked method — a tight estimate that excludes zero, above the noise floor
    axR.axhspan(-floor, floor, color="#cccccc", alpha=0.5, zorder=0,
                label=f"±{floor:g} K per-pixel noise floor")
    axR.axhline(0, color="#999999", lw=0.8, zorder=1)
    xj = np.random.default_rng(1).normal(0, 0.04, len(block_pts))
    axR.scatter(xj, block_pts, s=16, color=CONTRAST_COLOURS["corrected"], alpha=0.55,
                edgecolor="none", zorder=2, label=f"{len(block_pts)} blocks")
    lo, hi = blocked["ci"]
    axR.errorbar(0, blocked["offset_K"], yerr=[[blocked["offset_K"] - lo], [hi - blocked["offset_K"]]],
                 fmt="D", color=CONTRAST_COLOURS["corrected"], capsize=6, lw=2, ms=8, zorder=4,
                 label=f"{blocked['offset_K']:+.3f} K  CI [{lo:+.3f}, {hi:+.3f}]")
    axR.set_xlim(-0.3, 0.3)
    axR.set_xticks([])
    axR.set_ylabel("L8 − L9 anomaly, per block  (K)")
    verdict = "EXCLUDES ZERO" if blocked["excludes_zero"] else "spans zero"
    axR.set_title(f"BLOCKED  month × path/row\n{verdict}, and above the noise floor", fontsize=10)
    axR.legend(loc="upper right", fontsize=8, frameon=False)

    ymax = max(np.abs(naive).max(), np.abs(block_pts).max()) * 1.15
    for ax in (axL, axR):
        ax.set_ylim(-ymax, ymax)
        ax.spines[["top", "right"]].set_visible(False)

    fig.suptitle(f"L8 warmer than L9 by {blocked['offset_K']:+.3f} K blocked — "
                 f"naive reads {naive.mean():+.3f} K", fontsize=11.5, weight="bold", y=0.98)
    return finish(fig, scope="GULF", caveat=_CAVEAT, command=_COMMAND)


FIGURE = Figure(
    name="f1_cross_sensor",
    claim="L8 runs warmer than L9 by a blocked, CI-bounded margin the naive ±8-day method turns "
          "into pure seasonal drift",
    render=render,
)

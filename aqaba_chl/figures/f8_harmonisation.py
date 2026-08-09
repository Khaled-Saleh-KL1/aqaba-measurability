"""F8 — the cross-sensor offsets, each with the overlap that produced it.

    python -m aqaba_chl.figures --only f8_harmonisation

A forest plot of every measurable instrument offset onto the later instrument's scale, with its
95% CI and the ±0.112 K per-pixel noise floor marked. An offset whose CI excludes zero is a
correction that must be applied before a statistic crosses that boundary; one that spans zero is
below what this record can resolve. This is the visual half of the A-3 harmonisation deliverable
(`aqaba_chl/thermal/harmonisation.py`).

⚠ Registers by existing — `figures/__init__.py` and `_style.py` are untouched. `FIGURE.name`
equals the module name, which is what the registry checks.
"""

from __future__ import annotations

from . import Figure, InputMissing
from ._style import finish

_CAVEAT = ("offsets are onto the LATER instrument's scale; each overlap is an operating period, "
           "NOT shared calendar years")
_COMMAND = "python -m aqaba_chl.figures --only f8_harmonisation"
_NOISE_FLOOR_K = 0.112
_RESOLVABLE = "#0072B2"
_UNRESOLVED = "#999999"


def load() -> list[dict]:
    """The offset rows from the harmonisation module, computed on the LAND archive. No network."""
    from ..thermal.harmonisation import LAND, offset_rows

    if not LAND.exists():
        raise InputMissing(
            f"{LAND} — rebuild with `python -m aqaba_chl.thermal.archive --append "
            "--distance-from land --out data/processed/thermal_archive_land.csv`")
    return offset_rows(str(LAND))


def render(data=None):
    import matplotlib.pyplot as plt

    rows = load() if data is None else data
    # Top-to-bottom in the order given; invert the y so the first row sits at the top.
    y = list(range(len(rows)))[::-1]

    fig, ax = plt.subplots(figsize=(10.0, 0.9 * len(rows) + 2.6))

    ax.axvspan(-_NOISE_FLOOR_K, _NOISE_FLOOR_K, color="#dddddd", alpha=0.7, zorder=0,
               label=f"±{_NOISE_FLOOR_K:g} K per-pixel noise floor")
    ax.axvline(0, color="#666666", lw=1, zorder=1)

    for yi, o in zip(y, rows, strict=True):
        off, lo, hi = o["offset_K"], o["ci_lo_K"], o["ci_hi_K"]
        colour = _RESOLVABLE if o["excludes_zero"] else _UNRESOLVED
        ax.errorbar(off, yi, xerr=[[off - lo], [hi - off]], fmt="o", ms=8, lw=2, capsize=6,
                    color=colour, zorder=3)
        ax.annotate(f"{off:+.3f} K  [{lo:+.3f}, {hi:+.3f}]", (off, yi), textcoords="offset points",
                    xytext=(0, 12), ha="center", fontsize=8, color=colour)
        ax.annotate(o["overlap_period"], (off, yi), textcoords="offset points", xytext=(0, -16),
                    ha="center", fontsize=7, color="#666666", style="italic")

    ax.set_yticks(y)
    ax.set_yticklabels([o["pair"] for o in rows], fontsize=9)
    ax.set_ylim(-0.8, len(rows) - 0.2)
    xmax = max(abs(o["ci_lo_K"]) for o in rows) if rows else 1.0
    xmax = max(xmax, max(abs(o["ci_hi_K"]) for o in rows) if rows else 1.0) * 1.25
    ax.set_xlim(-xmax, xmax)
    ax.set_xlabel("offset onto the later instrument's scale  (K)")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(left=False)
    ax.legend(loc="lower right", fontsize=8, frameon=False)

    n_res = sum(1 for o in rows if o["excludes_zero"])
    fig.suptitle(f"Cross-sensor offsets — {n_res} of {len(rows)} resolvable and must be corrected",
                 fontsize=11.5, weight="bold", y=0.98)
    fig.subplots_adjust(left=0.2)   # room for the pair labels, which finish() leaves alone
    return finish(fig, scope="GULF", caveat=_CAVEAT, command=_COMMAND)


FIGURE = Figure(
    name="f8_harmonisation",
    claim="every measurable Landsat cross-sensor offset onto the later instrument's scale, with "
          "its CI, its operating-period overlap, and the noise floor",
    render=render,
)

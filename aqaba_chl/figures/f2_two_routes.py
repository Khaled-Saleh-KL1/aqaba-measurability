"""F2 — two independent routes to sea temperature, agreeing on anomalies.

    python -m aqaba_chl.figures --only f2_two_routes

WHY ANOMALIES, AND WHY NEVER ABSOLUTES
--------------------------------------
CoralTemp is a **night-only** daily analysis; our Landsat record is a ~08:11 UTC daytime overpass,
and this project measured a +2.161 K time-of-day artefact against the pier. Differencing the two
absolute temperatures therefore measures the diurnal cycle, not a product bias —
``qc.checks.two_routes`` refuses that comparison in code by its estimand guard, and this figure
refuses it too: it plots each product's **departure from its own climatology**, fitted on a shared
window, which is the quantity a heatwave or a trend actually rests on.

WHY THE SOURCE COMMAND IS THE FIGURE, NOT ``sources.crw``
--------------------------------------------------------
The figure spec names ``python -m aqaba_chl.sources.crw``, but that command runs the coverage
*probe* and never reaches ``crw.cross_check_against_landsat`` (which is defined below the module's
``__main__`` guard). This figure calls that function directly and is itself the command that prints
the number, so the figure command is what is stamped. The function fits **both** climatologies on
their shared overlap — the like-for-like comparison; fitting each on its own span turned a fuller
CRW cache into a spurious ~−0.46 K "disagreement" (``docs/record/decisions.md`` 2026-08-09).
"""

from __future__ import annotations

import numpy as np

from . import Figure, InputMissing
from ._style import finish

_CAVEAT = "ANOMALIES, not temperatures — CoralTemp is night-only, our overpass is 08:11 UTC"
_COMMAND = "python -m aqaba_chl.figures --only f2_two_routes"
_POINT = "#0072B2"


def load() -> dict:
    """The 100 m Landsat vs CoralTemp anomaly cross-check, shared-baseline. No network."""
    from ..sources import crw

    r = crw.cross_check_against_landsat()
    if r.get("status") != "ok":
        raise InputMissing(
            f"CRW cross-check unavailable ({r.get('status')}) — needs data/raw/sources/crw/gridded/ "
            "and data/processed/thermal_pixel_noise.csv")
    return r


def render(data=None):
    import matplotlib.pyplot as plt

    r = load() if data is None else data
    a = r["landsat_anom"].to_numpy(float)      # Landsat 100 m anomaly, one per shared day
    b = r["coraltemp_anom"].to_numpy(float)     # CoralTemp 5 km anomaly, same days
    two = r["anomaly"]                          # checks.two_routes verdict on the two series
    n, corr = r["n_pairs"], r["anomaly_correlation"]
    bias, (lo, hi) = two["bias"], two["ci"]
    agrees = lo * hi < 0
    resid = a - b

    fig, (axS, axH) = plt.subplots(1, 2, figsize=(11.0, 5.2))

    # ---- Left: anomaly vs anomaly, on the 1:1 line the two would share if they agreed exactly
    lim = float(np.nanmax(np.abs(np.r_[a, b]))) * 1.1
    axS.plot([-lim, lim], [-lim, lim], ls="--", color="#999999", lw=1, label="1:1")
    axS.scatter(a, b, s=18, color=_POINT, alpha=0.5, edgecolor="none")
    axS.set_xlim(-lim, lim)
    axS.set_ylim(-lim, lim)
    axS.set_aspect("equal", adjustable="box")
    axS.set_xlabel("Landsat 100 m anomaly  (K)")
    axS.set_ylabel("CoralTemp 5 km anomaly  (K)")
    axS.set_title(f"anomaly vs anomaly · n = {n} · r = {corr:.3f}", fontsize=10)
    axS.legend(loc="upper left", fontsize=8, frameon=False)
    axS.spines[["top", "right"]].set_visible(False)

    # ---- Right: the residual, with the bias and its CI marked — the CI spanning zero IS the result
    axH.hist(resid, bins=25, color=_POINT, alpha=0.6, edgecolor="white", lw=0.4)
    axH.axvline(0, color="#999999", lw=0.8)
    axH.axvline(bias, color="#D55E00", lw=2, label=f"bias {bias:+.3f} K")
    axH.axvspan(lo, hi, color="#D55E00", alpha=0.15, label=f"95% CI [{lo:+.3f}, {hi:+.3f}]")
    axH.set_xlabel("Landsat − CoralTemp anomaly  (K)")
    axH.set_ylabel("shared-day count")
    axH.set_title("residual — " + ("spans zero, AGREES" if agrees else "excludes zero, DISAGREES"),
                  fontsize=10)
    axH.legend(loc="upper right", fontsize=8, frameon=False)
    axH.spines[["top", "right"]].set_visible(False)

    verb = "agree" if agrees else "DISAGREE"
    fig.suptitle(f"Two routes to Reserve SST {verb}: {bias:+.3f} K, n = {n}, r = {corr:.2f}",
                 fontsize=11.5, weight="bold", y=0.98)
    return finish(fig, scope="RESERVE", caveat=_CAVEAT, command=_COMMAND)


FIGURE = Figure(
    name="f2_two_routes",
    claim="our 100 m Landsat record and NOAA's 5 km CoralTemp agree on sea-temperature anomalies "
          "at the Reserve, on a shared-window baseline",
    render=render,
)

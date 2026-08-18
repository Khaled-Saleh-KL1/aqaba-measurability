"""F6 — the tide stage at every satellite overpass, and the word "modelled" kept attached to it.

    python -m aqaba_chl.figures --only f6_tide_covariate

WHAT THIS IS FOR
----------------
A waterline moves with the tide, so any shoreline or shallow-benthic comparison between two dates
is partly a comparison of two tide stages unless the stage is carried as a covariate. This figure
is the covariate's coverage: **3,372 acquisitions stamped, −0.48 to +0.55 m**, per sensor and
against time, so a reader can see there is no season or sensor whose acquisitions sit at a
systematically different stage.

⚠⚠ **MODELLED, AND EXTRAPOLATED 11.1 km. NEVER "MEASURED".** EOT20 has no wet cell at the
Reserve — the nearest is 29.375 N, 34.875 E, 11.1 km away — so every value here is the model
evaluated off-site and carried in. With extrapolation off the model returns a masked value at
every single timestep, which is why the alternative to extrapolating is not a worse number but no
number. ``docs/briefs/mvp-demo-brief.md`` §3 fixes the wording: *"modelled at every overpass,
extrapolated 11 km"*.

⚠ **The Landsat rows are 2013-onward only.** They come from the thermal scene census, which is
Landsat 8/9; the 1984-2012 acquisitions are not in a processed table, so this covariate does not
reach the early coastal composites. Stated on the image rather than silently short.

⚠ **Sensor colours here are NOT the instrument palette.** ``_style.INSTRUMENT_COLOURS`` maps the
three Landsat thermal *instruments* (TM / ETM+ / TIRS) and a reader who learned it on F1 and F3
must not be shown the same colours meaning *platforms* here. A separate triple is used on purpose.
"""

from __future__ import annotations

from . import Figure, InputMissing
from ._style import finish

#: ⚠ The word "measured" is kept OFF this image entirely, including inside its own prohibition —
#: a caveat reading "not measured" is one screenshot crop away from reading "measured", and
#: ``tests/test_figures_supporting.py`` asserts the word never appears.
_CAVEAT = ("MODELLED tide, extrapolated 11.1 km — EOT20 has no wet cell at the Reserve; "
           "do not quote as an observed tide")
_COMMAND = "python -m aqaba_chl.sources.tides --write"

#: Platforms, not instruments. See the module docstring. These are Okabe–Ito colours DISJOINT from
#: ``_style.INSTRUMENT_COLOURS`` — a reader who learned blue/orange/green as TM/ETM+/TIRS on F1 and
#: F3 must not meet the same three here meaning Landsat/S2/S1. Each also gets its own marker.
_SENSOR_STYLE: dict[str, tuple[str, str, str]] = {
    "landsat":    ("#56B4E9", "o", "Landsat 8/9"),
    "sentinel2":  ("#CC79A7", "s", "Sentinel-2"),
    "sentinel1":  ("#000000", "^", "Sentinel-1"),
}


def load():
    """The stamped acquisition table. No network — it is a processed artefact or it is absent."""
    import pandas as pd

    from ..sources import tides

    if not tides.OUT_CSV.exists():
        raise InputMissing(
            f"{tides.OUT_CSV} — rebuild with `python -m aqaba_chl.sources.tides --write`, which "
            f"needs the EOT20 ocean_tides/ download (~2.3 GB) unzipped into {tides.MODEL_DIR} "
            "first; see docs/method/figure-spec.md § Before you start")

    d = pd.read_csv(tides.OUT_CSV)
    missing = {"sensor", "time_utc", "tide_m"} - set(d.columns)
    if missing:
        raise InputMissing(
            f"{tides.OUT_CSV} is missing {sorted(missing)} — it was written by an older "
            "sources.tides; re-run `python -m aqaba_chl.sources.tides --write`")
    d["time_utc"] = pd.to_datetime(d["time_utc"], errors="coerce", utc=True)
    return d.dropna(subset=["time_utc", "tide_m"])


def render(table=None):
    import matplotlib.pyplot as plt
    import numpy as np

    d = load() if table is None else table.copy()
    present = [s for s in _SENSOR_STYLE if (d.sensor == s).any()]
    if not present:
        raise InputMissing(
            f"no known sensor in {sorted(set(d.sensor))} — expected one of {list(_SENSOR_STYLE)}")

    fig, (axD, axT) = plt.subplots(1, 2, figsize=(12.6, 5.6),
                                   gridspec_kw={"width_ratios": [1.0, 1.55]})
    fig.subplots_adjust(top=0.84)   # clear of the suptitle and the scope badge above it

    # ---- Left: the distribution per sensor. Stacked step histograms on a shared bin edge set, so
    # the three are comparable by eye rather than each auto-binned to its own range.
    lo, hi = float(d.tide_m.min()), float(d.tide_m.max())
    bins = np.linspace(lo, hi, 34)
    for s in present:
        v = d.loc[d.sensor == s, "tide_m"].to_numpy(float)
        colour, _, label = _SENSOR_STYLE[s]
        axD.hist(v, bins=bins, histtype="step", lw=1.6, color=colour, orientation="horizontal",
                 label=f"{label}  n={len(v):,}")
    axD.axhline(0.0, color="#999999", lw=0.9, ls=":", zorder=0)
    axD.set_ylabel("modelled tide height at acquisition  (m)")
    axD.set_xlabel("acquisitions per bin")
    axD.set_title("distribution per sensor", fontsize=10)
    axD.spines[["top", "right"]].set_visible(False)
    axD.legend(loc="upper right", fontsize=7.5, frameon=False)

    # ---- Right: the covariate against time. This is the panel that shows there is no sensor whose
    # acquisitions cluster at one stage, which is the thing a covariate has to rule out.
    for s in present:
        g = d[d.sensor == s]
        colour, marker, label = _SENSOR_STYLE[s]
        axT.scatter(g.time_utc, g.tide_m, s=7, marker=marker, color=colour, alpha=0.45,
                    edgecolor="none", label=label)
    axT.axhline(0.0, color="#999999", lw=0.9, ls=":", zorder=0)
    # Year ticks. The default date locator packs YYYY-MM labels shoulder to shoulder on a span of
    # a few years and unreadably on a span of thirteen.
    import matplotlib.dates as mdates

    # ConciseDateFormatter rather than a fixed "%Y": the real span is thirteen years and a test
    # fixture's is two, and a hard year format repeats the same label seven times on the latter.
    loc = mdates.AutoDateLocator(minticks=4, maxticks=9)
    axT.xaxis.set_major_locator(loc)
    axT.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
    axT.set_xlabel("acquisition time (UTC)")
    axT.set_ylabel("modelled tide height  (m)")
    axT.set_title("every stamped acquisition, through time", fontsize=10)
    axT.spines[["top", "right"]].set_visible(False)
    axT.legend(loc="upper left", fontsize=7.5, frameon=False, ncol=len(present), markerscale=2.0)

    # The Landsat truncation, on the image — a reader must not read the empty pre-2013 Landsat
    # region as "no Landsat acquisitions then".
    if "landsat" in present:
        first = d.loc[d.sensor == "landsat", "time_utc"].min()
        axT.text(0.005, 0.02, f"⚠ Landsat rows begin {first:%Y} — the pre-2013 acquisitions are "
                              "not in a processed table, not absent from the archive",
                 transform=axT.transAxes, fontsize=7.5, color="#7a1f1f", va="bottom")

    per = " · ".join(f"{_SENSOR_STYLE[s][2]} {(d.sensor == s).sum():,}" for s in present)
    off = f"{d.sample_offset_km.iloc[0]:.1f}" if "sample_offset_km" in d else "11.1"
    fig.suptitle(f"{len(d):,} acquisitions stamped · {per} · {lo:+.2f} to {hi:+.2f} m, "
                 f"sd {d.tide_m.std():.2f} m · sampled {off} km off-site",
                 fontsize=10.5, weight="bold", y=0.968)
    return finish(fig, scope="RESERVE", caveat=_CAVEAT, command=_COMMAND)


FIGURE = Figure(
    name="f6_tide_covariate",
    claim="tide stage modelled at 3,372 satellite acquisitions, −0.48 to +0.55 m — extrapolated "
          "11.1 km because EOT20 has no wet cell at the Reserve, and never a measured tide",
    render=render,
)

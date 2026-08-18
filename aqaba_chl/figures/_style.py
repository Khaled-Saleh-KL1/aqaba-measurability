"""Shared figure furniture: the instrument palette, and the stamp every figure must carry.

    from aqaba_chl.figures._style import finish, INSTRUMENT_COLOURS
    fig, ax = plt.subplots()
    ...
    finish(fig, scope="GULF", caveat="…", command="python -m …")   # stamps, or raises

WHY ``finish`` RAISES RATHER THAN DEFAULTS
------------------------------------------
The rule this whole package exists to enforce is *a figure with no generating command is not a
deliverable* (`docs/method/figure-spec.md`). A caveat that lives in the slide notes does not travel — the
image is what gets screenshotted out of context — so the scope tag, the caveat and the source
command go **on the image**. ``finish`` is the single choke point that puts them there, and it
**raises** when any is missing rather than drawing a stampless figure, because a figure that
renders without its caveat is worse than one that fails: it looks finished.

WHY THE INSTRUMENT COLOURS LIVE HERE AND NOWHERE ELSE
----------------------------------------------------
TM, ETM+ and TIRS get one colour each, defined once and imported everywhere (F1, F3, and any later
figure). A reader who learns the mapping on one figure must not relearn it on the next. The palette
is Okabe–Ito: colour-blind safe, and pass/fail is never carried by red/green alone — callers pair
colour with shape or position.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # no display — these render to files in a headless CLI and in CI
import matplotlib.pyplot as plt

from .. import config

#: The three Landsat thermal instruments, one Okabe–Ito colour each. The platform (4/5, 7, 8/9)
#: never gets its own colour — the boundary that matters is the instrument, since that is where the
#: resolution and the calibration change. Defined ONCE; imported, never re-typed.
INSTRUMENT_COLOURS: dict[str, str] = {
    "tm":   "#0072B2",   # Landsat 4/5, 120 m  — blue
    "etm+": "#E69F00",   # Landsat 7, 60 m     — orange
    "tirs": "#009E73",   # Landsat 8/9, 100 m  — bluish green
}

#: A second, deliberately distinct pair for "the wrong method beside the right one" (F1) and any
#: naive/corrected contrast. Vermillion vs blue is colour-blind safe; callers add shape/position.
CONTRAST_COLOURS: dict[str, str] = {"naive": "#D55E00", "corrected": "#0072B2"}

#: The scope vocabulary from NUMBERS.md §0, re-exported so existing callers keep working. It is
#: defined in :mod:`aqaba_chl.config` because it is a rule about claims rather than about drawing,
#: and it must be importable without a plotting stack.
SCOPE_TAGS = config.SCOPE_TAGS


def finish(fig, *, scope: str, caveat: str, command: str):
    """Stamp the scope tag, the caveat and the source command onto ``fig``, or raise.

    Raises ``ValueError`` if any of the three is missing or empty — the whole point is that a
    figure cannot leave this function without them. ``scope`` must be one of :data:`SCOPE_TAGS`;
    a free-text scope is a mis-scope waiting to be quoted.

    Returns ``fig`` so callers can ``return finish(fig, …)``.
    """
    for label, value in (("scope", scope), ("caveat", caveat), ("command", command)):
        if value is None or not str(value).strip():
            raise ValueError(
                f"finish() requires a non-empty {label!s} — a figure without its {label} is a "
                "claim with the provenance stripped off (docs/method/figure-spec.md). Do not omit it.")
    if scope not in SCOPE_TAGS:
        raise ValueError(
            f"scope {scope!r} is not one of {sorted(SCOPE_TAGS)} — the NUMBERS.md §0 vocabulary. "
            "A figure scoped to a region that convention does not name is mis-scoped.")

    # Reserve room at the foot for the two stamped lines, whatever the caller's layout was.
    fig.subplots_adjust(bottom=max(0.20, fig.subplotpars.bottom))

    # Scope tag — a badge, top-left corner, so it is the first thing read and cannot be cropped with
    # a panel. Figures keep their suptitle short enough not to tuck under it.
    fig.text(0.008, 0.992, f" {scope} ", ha="left", va="top", fontsize=8.5, weight="bold",
             color="white", family="monospace",
             bbox={"boxstyle": "round,pad=0.25", "facecolor": "#333333", "edgecolor": "none"})

    # Caveat — the sentence without which the picture misleads. On the image, not beside it.
    fig.text(0.5, 0.075, f"⚠  {caveat}", ha="center", va="bottom", fontsize=8.5,
             style="italic", color="#7a1f1f", wrap=True)

    # Source command — so any reader can regenerate the number the picture rests on.
    fig.text(0.5, 0.022, f"$ {command}", ha="center", va="bottom", fontsize=8,
             family="monospace", color="#444444")
    return fig


def save(fig, name: str, out_dir) -> list:
    """Write ``fig`` as both ``.png`` (slides) and ``.svg`` (zoomable), return the paths written."""
    from pathlib import Path

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for ext in ("png", "svg"):
        p = out_dir / f"{name}.{ext}"
        fig.savefig(p, dpi=150, bbox_inches=None)   # bbox_inches=None keeps the stamped foot room
        written.append(p)
    plt.close(fig)
    return written

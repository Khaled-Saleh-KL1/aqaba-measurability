"""The figure package — where a picture becomes a command, and the registry TASK-2 extends.

    python -m aqaba_chl.figures --list                    # every figure and the claim it makes
    python -m aqaba_chl.figures --all                     # render all → reports/figs/ (.png + .svg)
    python -m aqaba_chl.figures --only f1_cross_sensor     # just one

THE RULE THIS PACKAGE EXISTS TO ENFORCE
---------------------------------------
*A number is real only if a command prints it.* That governed every value in ``NUMBERS.md`` and had
never been applied to the pictures — the three HTML dashboards were hand-made and cannot be
regenerated from anything. Every figure here is produced by this CLI, reads a named input, and
stamps its own source command onto the image via :func:`aqaba_chl.figures._style.finish`.

WHY A REGISTRY, AND WHY IT IS DISCOVERED NOT LISTED
---------------------------------------------------
``TASK-2`` adds F4–F7 to this same package in parallel. If the registry were a literal dict in this
file, both tasks would edit one file and collide. Instead every ``f<n>_<name>.py`` module exposes a
module-level :data:`FIGURE`, and :func:`registry` discovers them. **One module per figure means no
two people ever edit the same file**, and dropping a new ``f5_*.py`` in is all it takes to register
it — this file is never touched.

BLOCKED IS NOT BROKEN
---------------------
Every input is gitignored, so on a fresh clone the figures have nothing to read. A figure whose
input is absent raises :class:`InputMissing` and the CLI reports it as **blocked** — it never
renders half an archive, because a chart hides a missing half far better than a table does, and
that exact failure produced a false finding on 2026-08-08.
"""

from __future__ import annotations

import argparse
import importlib
import pkgutil
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass

from .. import config

__all__ = ["FIGURE_DIR", "Figure", "InputMissing", "main", "registry"]

#: Where every figure lands, as both .png and .svg. Gitignored like the rest of reports/.
FIGURE_DIR = config.PROJECT_ROOT / "reports" / "figs"

#: A figure module names its module `f<n>_<name>.py` and this pattern is what `registry` discovers.
_FIGURE_MODULE = re.compile(r"^f\d+_")


class InputMissing(FileNotFoundError):
    """The gitignored input a figure reads is not on this machine — blocked, not broken.

    Raised by a figure's loader, caught by the CLI, and reported with the rebuild command rather
    than allowed to render a partial figure. See ``docs/method/figure-spec.md`` § *Before you start*.
    """


@dataclass(frozen=True)
class Figure:
    """One figure's registry entry. ``render`` returns a finished (stamped) matplotlib Figure.

    ``render`` accepts an optional injected dataset so a test can exercise it without the gitignored
    input; called with no argument it reads the real file and raises :class:`InputMissing` if it is
    absent.
    """

    name: str            # the module stem, e.g. "f1_cross_sensor" — also the output filename
    claim: str           # the one sentence the figure asserts, shown by --list
    render: Callable[..., object]


def registry() -> dict[str, Figure]:
    """Discover every ``f<n>_*`` module and collect its ``FIGURE``. Sorted by name (f1, f2, …)."""
    reg: dict[str, Figure] = {}
    for mod in pkgutil.iter_modules(__path__):
        if not _FIGURE_MODULE.match(mod.name):
            continue
        m = importlib.import_module(f"{__name__}.{mod.name}")
        fig = getattr(m, "FIGURE", None)
        if not isinstance(fig, Figure):
            raise TypeError(f"{m.__name__} matches the figure-module pattern but exposes no "
                            "module-level FIGURE: Figure — every figure module must register one.")
        if fig.name != mod.name:
            raise ValueError(f"{m.__name__} registers FIGURE.name={fig.name!r}; it must equal the "
                             f"module name {mod.name!r} so the output file and the registry agree.")
        reg[fig.name] = fig
    return dict(sorted(reg.items()))


def _render_one(fig: Figure) -> list:
    from ._style import save

    figure = fig.render()
    return save(figure, fig.name, FIGURE_DIR)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--all", action="store_true", help="render every figure")
    g.add_argument("--only", metavar="NAME", help="render one figure by name")
    g.add_argument("--list", action="store_true", help="print each figure and its claim")
    args = ap.parse_args(argv)

    reg = registry()

    if args.list:
        width = max((len(n) for n in reg), default=0)
        for name, fig in reg.items():
            print(f"  {name:<{width}}  {fig.claim}")
        return 0

    names = list(reg) if args.all else [args.only]
    if args.only and args.only not in reg:
        ap.error(f"unknown figure {args.only!r}; known: {', '.join(reg) or '(none)'}")

    blocked, ok = [], []
    for name in names:
        try:
            written = _render_one(reg[name])
            ok.append(name)
            print(f"✅ {name}: " + ", ".join(str(p.relative_to(config.PROJECT_ROOT)) for p in written))
        except InputMissing as exc:
            blocked.append(name)
            print(f"⬛ {name}: BLOCKED — {exc}", file=sys.stderr)

    print(f"\n{len(ok)} rendered, {len(blocked)} blocked of {len(names)}.")
    return 1 if blocked else 0

"""Every figure the site displays, read from source at build time. Nothing here is typed in.

⚠⚠ **THE ONE RULE THIS MODULE EXISTS TO ENFORCE.** No number is hardcoded anywhere in the site.
Every displayed figure is read from `NUMBERS.md` or from the artefact that produces it, at build
time, and a figure that cannot be read **does not go on the page** — the field renders empty with
the kind of absence named, exactly as the stream pages do.

⚠ **This is not a style preference.** The A-1 discrepancy existed because a scene count was
hardcoded from a checklist while the canonical file said something else. A site is the single most
likely place in this project for a stale number to live, because **nobody re-derives what they can
already see on a page.**

⚠ Resolution is by **semantic row label**, not by row position: `NUMBERS.md` is edited constantly
and an index would silently point at a different quantity. A selector matching zero or many rows
raises rather than guessing.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

from .. import config

NUMBERS = config.PROJECT_ROOT / "NUMBERS.md"
DELIVERABLES = config.PROJECT_ROOT / "deliverables"


class Missing(Exception):
    """A figure could not be read from source. ⚠ The caller renders the ABSENCE, never a guess."""


@dataclass(frozen=True, slots=True)
class Figure:
    label: str
    value: str
    scope: str
    command: str


def _plain(cell: str) -> str:
    cell = re.sub(r"!?\[([^]]+)]\([^)]+\)", r"\1", cell)
    for marker in ("**", "~~", "`"):
        cell = cell.replace(marker, "")
    return cell.strip()


def canonical_rows(path: Path = NUMBERS) -> tuple[Figure, ...]:
    """Every data row of every table in ``NUMBERS.md``."""
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [_plain(c) for c in line.strip().strip("|").split("|")]
        if len(cells) < 3 or set(cells[0]) <= {"-", ":"}:
            continue
        if cells[0].casefold() in {"figure", "tag", "fault", "var", "variable", "quantity"}:
            continue
        rows.append(Figure(cells[0], cells[1], cells[2] if len(cells) > 3 else "—", cells[-1]))
    return tuple(rows)


def figure(rows: tuple[Figure, ...], pattern: str) -> Figure:
    """The single row whose label matches ``pattern``. Raises on zero or many — never guesses."""
    rx = re.compile(pattern, re.IGNORECASE)
    hits = [r for r in rows if rx.search(r.label)]
    if len(hits) != 1:
        raise Missing(f"selector {pattern!r} matched {len(hits)} rows in NUMBERS.md; "
                      "the site cannot safely choose a canonical value")
    return hits[0]


def first_number(text: str) -> float:
    """The first numeric token in a value string, as a float. Raises if there is none."""
    m = re.search(r"[-−+]?\d[\d,]*\.?\d*", text.replace("−", "-"))
    if not m:
        raise Missing(f"no numeric token in {text!r}")
    return float(m.group(0).replace(",", "").replace("−", "-"))


def scorecard() -> list[dict]:
    """The nine priorities, read from BUN-1's own generated CSV."""
    path = DELIVERABLES / "scorecard" / "nine_priorities.csv"
    if not path.exists():
        raise Missing(f"{path} — run `python -m aqaba_chl.deliverables.scorecard --write`")
    with path.open(newline="") as fh:
        return list(csv.DictReader(fh))


def artefact_pages() -> list[dict]:
    """Every generated artefact page, with the section it belongs to."""
    out = []
    for section, root in (("Deliverables", DELIVERABLES),
                          ("Reliability", config.PROJECT_ROOT / "docs" / "qc")):
        for p in sorted(root.rglob("*.md")):
            out.append({"section": section, "path": p,
                        "rel": p.relative_to(config.PROJECT_ROOT).as_posix()})
    for name, rel in (("Sources", "docs/method/source-inventory.md"),):
        p = config.PROJECT_ROOT / rel
        if p.exists():
            out.append({"section": name, "path": p, "rel": rel})
    return out

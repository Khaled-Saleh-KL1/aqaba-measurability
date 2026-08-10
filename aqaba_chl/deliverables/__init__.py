"""The deliverable writer — an artefact cannot leave this module without its four house fields.

    from aqaba_chl.deliverables import Artefact, write
    write(Artefact(slug="tides", file="tide_covariate_note.md", title="…",
                   command="python -m …", scope="GULF", tier=Role.INGEST,
                   fitness="FIT for …, NOT FIT for …"), body)

⚠⚠ **WHY THIS EXISTS AND WHY IT RAISES.** `docs/deliverables-checklist.md` §0 says every artefact
carries four things **on the artefact itself, not in a side note**: the command that regenerates
it, its scope, its provenance tier, and a **fitness verdict separate from any flag verdict**. That
rule was written after a clean flag table was read as a statement of fitness, and after a pixel
count computed over a box thirty times too large was published with no scope on it.

A rule that lives only in a checklist is a rule nobody enforces at three in the morning. This is
the same discipline `figures/_style.finish` applies to images, for the same reason: **the artefact
is what travels out of context.** A note whose scope is in the covering email is a note with no
scope.

```text
CORRECT:  write(...)  ->  header carries command · scope · tier · fitness, then the body
WRONG:    write(...)  ->  ValueError, because `fitness` was left empty
```

⚠ **`fitness` is not a quality score and must name a PURPOSE.** "Good data" is not a verdict;
"FIT for basin-scale flux, NOT FIT for anything describing the Reserve" is. The check here is
crude — it demands the word *for* — and crude is the point: it cannot be satisfied by an adjective.

⚠ **Nothing here computes a number.** Every value in a body comes from the command named in the
header. This module refuses to be the place a figure is typed in by hand.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from pathlib import Path

from .. import config
from ..figures._style import SCOPE_TAGS
from ..sources.record import Role

#: Where artefacts land. ⚠ Tracked, unlike ``data/`` — these are the things a person opens, and an
#: artefact nobody can find is not a deliverable. See `.gitignore`.
ROOT = config.PROJECT_ROOT / "deliverables"

#: Provenance tiers, from the checklist §0. The vocabulary is `sources.record.Role`'s, reused
#: rather than restated so a deliverable and its inventory row cannot drift apart.
TIERS = {Role.ORIGINATE: "ORIGINATE — we measured it",
         Role.INGEST: "INGEST+ADD — someone measured, we QC'd and fused",
         Role.CONTEXT: "SERVE-AS-CONTEXT — someone else's number, attributed"}


@dataclass(frozen=True, slots=True)
class Artefact:
    """One deliverable file and the four fields it may not ship without."""

    slug: str                #: folder under ``deliverables/``
    file: str                #: filename inside it
    title: str
    command: str             #: what regenerates this exact file
    scope: str               #: one of :data:`SCOPE_TAGS`, or an explicit measured footprint
    tier: Role
    fitness: str             #: fit FOR WHAT, and not fit for what
    audience: str = ""

    def __post_init__(self) -> None:
        for field_name in ("slug", "file", "title", "command", "scope", "fitness"):
            if not str(getattr(self, field_name)).strip():
                raise ValueError(
                    f"{self.file or '<unnamed>'}: {field_name} is empty. The checklist's §0 "
                    "house fields are not optional — an artefact travels out of context and "
                    "carries its own provenance or it carries none")
        if self.tier not in TIERS:
            raise ValueError(f"{self.file}: tier {self.tier!r} is not one of {list(TIERS)}")
        # ⚠ A scope may be a §0 tag OR an explicitly measured footprint (the 20 m mask's
        # lon/lat window has no tag and inventing one would be a mis-scope). What it may not be
        # is a vague word, so anything off-vocabulary must look like a measurement.
        if self.scope not in SCOPE_TAGS and not any(c.isdigit() for c in self.scope):
            raise ValueError(
                f"{self.file}: scope {self.scope!r} is neither one of {sorted(SCOPE_TAGS)} nor an "
                "explicit footprint with numbers in it")
        if " for " not in f" {self.fitness} ".lower():
            raise ValueError(
                f"{self.file}: fitness {self.fitness!r} names no purpose. 'Fit' is always fit FOR "
                "something; a verdict without a purpose is an adjective")


def header(a: Artefact, *, when: dt.datetime | None = None) -> str:
    """The four house fields, first thing on the artefact."""
    when = when or dt.datetime.now(dt.UTC)
    lines = [
        f"# {a.title}",
        "",
        "> **Status:** GENERATED — do not hand-edit; fix the command and re-run  ",
        f"> **Regenerate with:** `{a.command}`  ",
        f"> **Scope:** {a.scope}  ",
        f"> **Provenance tier:** {TIERS[a.tier]}  ",
        f"> **Fitness:** {a.fitness}  ",
    ]
    if a.audience:
        lines.append(f"> **Audience:** {a.audience}  ")
    lines += [f"> **Generated:** {when:%Y-%m-%d}", ""]
    return "\n".join(lines)


def write(a: Artefact, body: str, *, when: dt.datetime | None = None) -> Path:
    """Write ``deliverables/<slug>/<file>`` with the header, the body and the footer."""
    when = when or dt.datetime.now(dt.UTC)
    dest = ROOT / a.slug / a.file
    dest.parent.mkdir(parents=True, exist_ok=True)
    footer = (f"\n---\n\nGenerated {when:%Y-%m-%d} by `{a.command}`. Every figure above comes from "
              "that command; none is typed in here.\n")
    dest.write_text(header(a, when=when) + body.rstrip() + "\n" + footer, encoding="utf-8")
    return dest


def table(rows: list[tuple], headers: tuple[str, ...]) -> str:
    """A markdown table. Numbers are the caller's — this only lays them out."""
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def discrepancy(what: str, documented, printed, *, note: str = "") -> str:
    """A visible, unresolved disagreement between a documented figure and what the command prints.

    ⚠⚠ **AN UNRESOLVED DISCREPANCY THAT ANNOUNCES ITSELF IS SAFE TO SHIP; A SILENT ONE IS NOT.**
    This exists so a batch can be delivered under time pressure without any artefact quietly
    asserting a number its own command contradicts. It goes **on the artefact**, never in a note
    beside it, because the artefact is what travels.

    ⚠ It is not a resolution and must not read as one. Every use is a debt with a name on it.
    """
    line = (f"\n> ⚠ **DISCREPANCY — UNRESOLVED.** {what}: documented **{documented}**, "
            f"this command prints **{printed}**. Not investigated; flagged rather than chased "
            "under a delivery deadline. Do not quote either figure until it is resolved.")
    return line + (f" {note}" if note else "") + "\n"

"""The inventory row — what one source is, and what it is honestly allowed to support.

Every probe in :mod:`aqaba_chl.sources` returns one :class:`SourceRecord`. The dataclass exists
so that "we have this data" is never a sentence someone writes by hand: a row is only ever
produced by a function that hit the source, and the fields it cannot fill stay ``None``.

⚠ **``n_records`` is per BOX, not per source.** A source's global holding is marketing; what a
gate can use is the count inside the study region, and the two differ here by three to four
orders of magnitude on every biodiversity source tested. A row whose count came from the
provider's landing page rather than from a query is a lie with a citation.

⚠ **``role`` is load-bearing and is checked in review.** The foundation brief's whole argument is
that the three roles stay distinct in every output — we originate some measurements, we
quality-control and fuse others, and we merely re-serve a third group with attribution. Collapsing
them is how a project ends up claiming somebody else's 5 km product as its own reef-scale result.
:data:`ROLE_MAY_CLAIM` states, per role, the sentence the row is permitted to support.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from enum import StrEnum


class Role(StrEnum):
    """Which of the three roles this source plays. See the module docstring."""

    ORIGINATE = "originate"        # we produce the measurement ourselves
    INGEST = "ingest+add"          # someone else measures; we QC it and fuse it
    CONTEXT = "serve-as-context"   # somebody else's number, attributed, as context


#: The sentence each role is allowed to support, quoted verbatim into the inventory so the
#: distinction survives being copied into a slide by someone who did not read the brief.
ROLE_MAY_CLAIM: dict[Role, str] = {
    Role.ORIGINATE: "ours: we measured it, and we own the error bar",
    Role.INGEST: "ours to quality-control and fuse; the measurement is theirs",
    Role.CONTEXT: "theirs, attributed, at their resolution — never restated as our result",
}


class Status(StrEnum):
    """How the probe ended. ``OK`` is the only value that licenses building on the source.

    ⚠ ``EMPTY`` is a **result**, not a failure — it is the answer "this source does not cover
    this box", which is exactly what Gate 1 exists to find out cheaply. Keep it distinct from
    ``BLOCKED`` (a credential we do not have) and ``ERROR`` (the probe itself broke), because the
    three imply completely different next actions and merging them loses the finding.
    """

    OK = "ok"            # reached it, and there is something in the box
    EMPTY = "empty"      # reached it, and the box is empty — a Gate 1 answer
    BLOCKED = "blocked"  # needs a credential or a registration we do not hold
    ERROR = "error"      # the probe failed; the source's coverage is still unknown


@dataclass(slots=True)
class SourceRecord:
    """One row of ``docs/method/source-inventory.md``.

    ``span`` is the temporal extent **of what is in the box**, not of the product. A global
    product running 1985-present whose local coverage stops in 1990 has a span of 1985-1990 here,
    and writing the product's span instead is the mistake this field is shaped to prevent.
    """

    name: str
    role: Role
    status: Status
    url: str
    licence: str
    access: str                       # how it was actually fetched, not how the docs say to
    unlocks: str                      # what a gate could do with it, one line
    span: tuple[str, str] | None = None      # ISO dates, IN-BOX
    n_records: int | None = None             # count IN-BOX
    resolution: str | None = None
    #: Free-form measured facts — the numbers the probe printed. Rendered as a nested list.
    detail: dict[str, object] = field(default_factory=dict)
    #: Warnings a reader must carry with the number. Rendered with a ⚠ on every line.
    caveats: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        # A count of zero with status OK is the single most misleading combination available:
        # it reads as "we have this source" in a table skim. Force it to EMPTY at construction
        # so no probe can produce that row even by accident.
        if self.status is Status.OK and self.n_records == 0:
            self.status = Status.EMPTY

    @property
    def span_str(self) -> str:
        return "—" if self.span is None else f"{self.span[0]} → {self.span[1]}"

    @property
    def count_str(self) -> str:
        return "—" if self.n_records is None else f"{self.n_records:,}"

    def to_json(self) -> str:
        d = asdict(self)
        d["role"] = str(self.role)
        d["status"] = str(self.status)
        return json.dumps(d, indent=2, default=str)

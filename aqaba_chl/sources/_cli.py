"""One ``--refresh / --json`` command line, shared by all seven probes.

Every probe module ends with ``sys.exit(run(probe, __doc__))`` rather than its own argparse
block, so the flags cannot drift apart between sources and a reader who has run one probe has
run them all.
"""

from __future__ import annotations

import argparse
import logging
from collections.abc import Callable

from .record import SourceRecord, Status


def render_console(rec: SourceRecord) -> str:
    """The human-readable form a probe prints. Deliberately the same shape for every source."""
    mark = {Status.OK: "✅", Status.EMPTY: "⬛", Status.BLOCKED: "🔒", Status.ERROR: "❌"}[rec.status]
    out = [
        f"{mark} {rec.name}  [{rec.role}]  {rec.status.upper()}",
        f"   url        {rec.url}",
        f"   licence    {rec.licence}",
        f"   access     {rec.access}",
        f"   span       {rec.span_str}   (in-box)",
        f"   records    {rec.count_str}   (in-box)",
    ]
    if rec.resolution:
        out.append(f"   resolution {rec.resolution}")
    out.append(f"   unlocks    {rec.unlocks}")
    if rec.detail:
        out.append("   measured")
        width = max(len(str(k)) for k in rec.detail)
        out += [f"     {k:<{width}}  {v}" for k, v in rec.detail.items()]
    out += [f"   ⚠ {c}" for c in rec.caveats]
    return "\n".join(out)


def run(probe: Callable[..., SourceRecord], doc: str | None = None) -> int:
    """Parse the standard flags, run ``probe``, print it. Returns a shell exit code.

    ⚠ **A probe that finds an empty box still exits 0.** "This source does not cover the gulf" is
    a successful Gate 1 run and must not look like a broken pipeline to a caller or to CI. Only
    :attr:`~aqaba_chl.sources.record.Status.ERROR` — the probe itself failing, leaving coverage
    genuinely unknown — is a non-zero exit.
    """
    ap = argparse.ArgumentParser(description=(doc or "").strip().splitlines()[0] if doc else None)
    ap.add_argument("--refresh", action="store_true",
                    help="re-download instead of using data/raw/sources/ (these rarely change)")
    ap.add_argument("--json", action="store_true", help="emit the record as JSON")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        format="%(levelname)s %(name)s: %(message)s")

    rec = probe(refresh=args.refresh)
    print(rec.to_json() if args.json else render_console(rec))
    return 1 if rec.status is Status.ERROR else 0


def errored(name: str, role, url: str, licence: str, access: str, unlocks: str,
            exc: BaseException) -> SourceRecord:
    """The row a probe returns when the fetch broke — coverage unknown, explicitly not zero."""
    return SourceRecord(
        name=name, role=role, status=Status.ERROR, url=url, licence=licence,
        access=access, unlocks=unlocks,
        caveats=[f"probe failed ({type(exc).__name__}: {exc}) — coverage is UNKNOWN, not zero"],
    )

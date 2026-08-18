"""Run every probe and write ``docs/method/source-inventory.md``. The Day-1 deliverable, whole.

    python -m aqaba_chl.sources.inventory                 # run all, print the table
    python -m aqaba_chl.sources.inventory --write         # ... and write the doc
    python -m aqaba_chl.sources.inventory --only obis,wod # a subset, same output shape

⚠ **The document is generated, never hand-edited.** Every count in it came out of a probe that
hit the source in this run, and the header carries the timestamp of that run. A hand-written row
would be indistinguishable in the rendered table and would quietly outlive the fact it describes
— which is the failure mode the whole inventory exists to prevent. If a row is wrong, fix the
probe.

⚠ **A failed probe still gets a row.** ``ERROR`` means the fetch broke and coverage is therefore
*unknown*; ``EMPTY`` means the fetch worked and the box really is empty; ``BLOCKED`` means a
credential is missing and nobody has looked. Three different next actions, three visibly
different rows. Collapsing them into "no data" is how a source gets written off for the wrong
reason and never revisited.

⚠ **Nothing here is analysis.** The foundation brief gates Day 2 behind Day 1: no variable is
built before its Gate 1 reports. This module produces the report and stops.
"""

from __future__ import annotations

import argparse
import datetime as dt
import logging
import sys
from pathlib import Path

from .. import config
from . import BOXES, PROBES, ROLE_MAY_CLAIM, Role, SourceRecord, Status, box_wkt, load_probe

log = logging.getLogger(__name__)

DOC_PATH = config.PROJECT_ROOT / "docs" / "method" / "source-inventory.md"

STATUS_MARK = {Status.OK: "✅ ok", Status.EMPTY: "⬛ empty", Status.BLOCKED: "🔒 blocked",
               Status.ERROR: "❌ error"}


def run_all(names: list[str] | None = None, *, refresh: bool = False) -> list[SourceRecord]:
    """Probe each source in registry order. One source's failure never stops the others."""
    out = []
    for name in names or list(PROBES):
        log.info("probing %s", name)
        try:
            mod = load_probe(name)
            out.append(mod.probe(refresh=refresh))
        except Exception as exc:  # a broken probe is a row, not a crash
            log.exception("probe %s raised", name)
            out.append(SourceRecord(
                name=name, role=Role.INGEST, status=Status.ERROR,
                url="—", licence="—", access="—",
                unlocks="unknown — the probe itself failed to run",
                caveats=[f"{type(exc).__name__}: {exc}"]))
    return out


def render_markdown(records: list[SourceRecord], *, when: dt.datetime) -> str:
    """The whole document. House style: operational header, invariants, then the detail."""
    stamp = when.strftime("%Y-%m-%d")
    n_ok = sum(1 for r in records if r.status is Status.OK)
    n_empty = sum(1 for r in records if r.status is Status.EMPTY)
    n_blocked = sum(1 for r in records if r.status is Status.BLOCKED)
    n_error = sum(1 for r in records if r.status is Status.ERROR)

    L: list[str] = []
    add = L.append

    add("# Source inventory — every stream this project ingests but did not measure")
    add("")
    add("> **Status:** generated — do not hand-edit; fix the probe and re-run  ")
    add(f"> **Last verified:** {stamp}, by `python -m aqaba_chl.sources.inventory --write`  ")
    add("> **Owns:** what each source *is* — licence, access route, in-box span and count  ")
    add("> **Does not own:** what any of it *means* (that is a Gate 1 report) · our own "
        "measurements ([NUMBERS.md](../../NUMBERS.md)) · the plan "
        "([../briefs/multi-source-foundation-brief.md](../briefs/multi-source-foundation-brief.md))  ")
    add("> **Read when:** before adding a source, before quoting one, and before believing a "
        "count you did not print yourself")
    add("")
    add(f"**{n_ok} usable · {n_empty} empty · {n_blocked} blocked · {n_error} errored** "
        f"of {len(records)} probed.")
    add("")

    # ---- the invariants, before the walkthrough
    add("## Read this before reading the table")
    add("")
    add("**Every count is IN-BOX, not global.** A provider's world holding is marketing; what a")
    add("gate can use is what falls inside the study region. The two differ here by three to four")
    add("orders of magnitude on every biodiversity source below.")
    add("")
    add("**Two boxes are reported, and neither is the Reserve.**")
    add("")
    add("```text")
    for name, b in BOXES.items():
        add(f"  {name:<10}  lon {b['lon_min']:.2f}–{b['lon_max']:.2f}   "
            f"lat {b['lat_min']:.2f}–{b['lat_max']:.2f}")
    add("  gazetted AMR  2.8 km² published / 2.577 km² polygon / 2.713 km² marine band")
    add("                → aqaba_chl/benthic/reserve.py. NO source below resolves it.")
    add("```")
    add("")
    add("`GOA_FULL` spans four countries' waters and `GOA_NORTH` still spans two, so **no row")
    add("here is a Jordanian figure** without a per-record spatial cut that these probes do not")
    add("perform.")
    add("")
    add("**The four statuses mean different things and imply different next actions.**")
    add("")
    add("| Status | Means | Next action |")
    add("| --- | --- | --- |")
    add("| ✅ ok | reached it; the box has records | it can be built on |")
    add("| ⬛ empty | reached it; the box is genuinely empty | a Gate 1 answer — stop, cheaply |")
    add("| 🔒 blocked | a credential or registration we do not hold | go and register |")
    add("| ❌ error | the probe broke | coverage is **unknown**, not zero — fix and re-run |")
    add("")
    add("**The three roles are not decoration.**")
    add("")
    for role, claim in ROLE_MAY_CLAIM.items():
        add(f"- `{role}` — {claim}")
    add("")

    # ---- the table
    add("## The table")
    add("")
    add("| Source | Role | Status | In-box span | In-box records | Resolution | Licence |")
    add("| --- | --- | --- | --- | --- | --- | --- |")
    for r in records:
        add(f"| [{r.name}](#{_anchor(r.name)}) | `{r.role}` | {STATUS_MARK[r.status]} | "
            f"{r.span_str} | {r.count_str} | {r.resolution or '—'} | {r.licence} |")
    add("")

    # ---- per-source detail
    add("## Per source")
    add("")
    for r in records:
        add(f"### {r.name}")
        add("")
        add(f"- **Role** `{r.role}` — {ROLE_MAY_CLAIM[r.role]}")
        add(f"- **Status** {STATUS_MARK[r.status]}")
        add(f"- **URL** <{r.url}>")
        add(f"- **Licence** {r.licence}")
        add(f"- **Access** {r.access}")
        add(f"- **Unlocks** {r.unlocks}")
        if r.detail:
            add("")
            add("| Measured | Value |")
            add("| --- | --- |")
            for k, v in r.detail.items():
                add(f"| {k} | {_cell(v)} |")
        if r.caveats:
            add("")
            for c in r.caveats:
                add(f"> ⚠ {c}")
                add(">")
            L.pop()  # the trailing blockquote spacer
        add("")

    # ---- provenance
    add("## How to reproduce every number above")
    add("")
    add("```bash")
    for name in PROBES:
        add(f"python -m aqaba_chl.sources.{name}")
    add("python -m aqaba_chl.sources.inventory --write   # all of them, then this document")
    add("```")
    add("")
    add("Raw responses are cached under `data/raw/sources/<name>/` (gitignored). Pass `--refresh`")
    add("to go back to the wire; the cache does not expire on its own, because these are archival")
    add("sources and a stale hit is nearly always the right answer.")
    add("")
    add("The polygon sent to the occurrence APIs, verbatim:")
    add("")
    add("```text")
    for name, b in BOXES.items():
        add(f"{name}  {box_wkt(b)}")
    add("```")
    add("")
    return "\n".join(L) + "\n"


def _anchor(name: str) -> str:
    """GitHub's heading-anchor slug, so the table's links actually resolve."""
    keep = [c.lower() for c in name if c.isalnum() or c in " -"]
    return "".join(keep).strip().replace(" ", "-")


def _cell(v: object) -> str:
    """Markdown-table-safe: a pipe inside a cell silently splits the column."""
    return str(v).replace("|", "\\|").replace("\n", " ")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help=f"write {DOC_PATH.name}")
    ap.add_argument("--only", help="comma-separated subset of: " + ", ".join(PROBES))
    ap.add_argument("--refresh", action="store_true", help="re-download instead of using the cache")
    ap.add_argument("-o", "--out", type=Path, default=DOC_PATH)
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)

    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        format="%(levelname)s %(name)s: %(message)s")

    names = [n.strip() for n in args.only.split(",")] if args.only else None
    if names:
        unknown = [n for n in names if n not in PROBES]
        if unknown:
            ap.error(f"unknown source(s): {', '.join(unknown)}")

    records = run_all(names, refresh=args.refresh)
    when = dt.datetime.now(dt.UTC)

    from ._cli import render_console
    for r in records:
        print(render_console(r))
        print()

    if args.write:
        # ⚠ A partial run must never overwrite the full document — the missing sources would
        # silently vanish from the table rather than showing as errored.
        if names:
            print(f"NOT writing {args.out}: --only was given, so this run is partial.",
                  file=sys.stderr)
        else:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(render_markdown(records, when=when))
            print(f"wrote {args.out}")

    n_error = sum(1 for r in records if r.status is Status.ERROR)
    print(f"\n{len(records)} sources probed: "
          + ", ".join(f"{sum(1 for r in records if r.status is s)} {s}" for s in Status))
    return 1 if n_error else 0


if __name__ == "__main__":
    sys.exit(main())

"""F7 — the source inventory as a picture, coloured by what the licence actually permits.

    python -m aqaba_chl.figures --only f7_inventory_timeline

WHY COLOUR BY LICENCE AND NOT BY REACHABILITY
---------------------------------------------
A reachability colour answers *did the download work*, which nobody in the room is asking. A
licence colour answers *can this go in the thing we sell*, which is the question that arrives late
and expensively. Six of the ten audited sources cannot enter a paid deliverable unchanged, and
that constraint is invisible in every other view of this inventory.

⚠⚠ **UNVERIFIED IS ITS OWN COLOUR, AND IT IS NOT "OPEN".** PSMSL's terms were never located —
``/data/obtaining/``, ``/data/``, ``/about_us/`` and the site root were all searched. Our own
``docs/method/source-inventory.md`` claimed "free for research and non-commercial use" and the audit
marks that claim **UNSOURCED**. Colouring PSMSL open would be this project repeating its own
unevidenced sentence back to a viewer as though checking it had confirmed it.

⚠ **NOT AUDITED is a fifth colour, deliberately separate from UNVERIFIED.** Four inventory rows
have no licence finding at all. "We looked and found no terms" and "we never looked" are different
states and collapsing them is the same error the PSMSL row exists to prevent.

⚠ **A COUNT HERE IS OCCURRENCE RECORDS, NEVER SPECIES.** GBIF's in-box count is 222,136 and
``docs/briefs/mvp-demo-brief.md`` §3 lists that number on the never-say list — because quoted as
biodiversity it is wrong by two orders of magnitude. The honest species claim is the bracket
**1,057-1,629** over the north stretch, which this figure states on the image so the two cannot be
confused by a reader who only sees the picture.

⚠ **Rows with no bar are not padding.** A source that is blocked, empty or errored gets its status
word where its bar would be. An inventory that quietly dropped them would read as nine sources
rather than fourteen, and which nine were dropped would be the interesting part.
"""

from __future__ import annotations

import datetime as dt
import math

from . import Figure, InputMissing
from ._style import finish

_CAVEAT = "counts are IN-BOX occurrence records, not species — GOA_FULL spans four countries' waters"
_COMMAND = "python -m aqaba_chl.sources.inventory + python -m aqaba_chl.sources.licences"

#: The species bracket, stated on the image beside the record counts. NUMBERS.md §"Marine species".
_SPECIES_BRACKET = "marine species is the bracket 1,057–1,629 — never a record count"

#: One colour and one hatch per verdict. Colour alone never carries the pass/fail, per the house
#: style in docs/method/figure-spec.md — a viewer who cannot separate the oranges reads the hatch.
_VERDICT_STYLE: dict[str, tuple[str, str, str]] = {
    # verdict                  colour     hatch  legend label
    "VERIFIED_OPEN":       ("#009E73", "",     "VERIFIED_OPEN — usable as-is"),
    "VERIFIED_MIXED":      ("#E69F00", "///",  "VERIFIED_MIXED — parts restricted"),
    "VERIFIED_RESTRICTED": ("#D55E00", "xxx",  "VERIFIED_RESTRICTED — not in a paid deliverable"),
    "UNVERIFIED":          ("#CC79A7", "...",  "UNVERIFIED — terms never located; NOT 'open'"),
    "NOT_AUDITED":         ("#9a9a9a", "\\\\\\", "NOT AUDITED — never checked (≠ unverified)"),
}

#: The licence audit and the inventory name their sources independently. These three differ, and
#: an unmapped name would silently become NOT_AUDITED — which is exactly the mistake this figure
#: is about, so the mapping is explicit rather than fuzzy-matched.
_LICENCE_ALIAS: dict[str, str] = {
    "EOT20 ocean tide model": "EOT20 tide model",
    "Global Fishing Watch (AIS)": "Global Fishing Watch",
    "water geometry (ETOPO + S2 NDWI)": "ETOPO / bathymetry",
}


def _year(stamp: str) -> float | None:
    """A span endpoint as a fractional year, or ``None`` when the endpoint is not a date at all.

    The inventory emits ``YYYY`` and ``YYYY-MM-DD`` — and one source does neither. ``sources.tides``
    reports ``span=("any instant", "any instant")`` because a harmonic model has no observed period:
    it predicts, it does not record. Returning ``None`` is what stops that row being coerced into a
    year; the caller draws it as an unbounded band instead of a bar.

    ⚠ Do not "fix" a non-date endpoint by dropping the row. A source we hold and can evaluate at any
    instant is the opposite of a source we hold nothing from, and the two must not render alike.
    """
    parts = stamp.split("-")
    if not parts[0].isdigit():
        return None
    y = int(parts[0])
    if len(parts) == 1:
        return float(y)
    d = dt.date(y, int(parts[1]), int(parts[2]) if len(parts) > 2 else 1)
    return y + (d.timetuple().tm_yday - 1) / 366.0


def load() -> dict:
    """Probe every source and audit every licence, then join them. Network, but cache-backed.

    ⚠ Raises :class:`InputMissing` when the probes cannot run at all, so the CLI reports F7 as
    blocked rather than drawing an inventory of nothing. A single source failing is a ROW, not a
    failure — ``inventory.run_all`` already turns that into an ERROR record and this figure draws
    it as one.
    """
    from ..sources import inventory, licences

    try:
        records = inventory.run_all()
        findings = {f.source: f for f in licences.run_audit()}
    except Exception as exc:  # a dead inventory is BLOCKED, not a broken figure
        raise InputMissing(
            f"the source probes could not run ({type(exc).__name__}: {exc}) — F7 needs "
            "data/raw/sources/ or network; see docs/method/figure-spec.md § Before you start") from exc

    rows = []
    for r in records:
        f = findings.get(_LICENCE_ALIAS.get(r.name, r.name))
        a, b = (_year(r.span[0]), _year(r.span[1])) if r.span else (None, None)
        # A span that parsed to neither endpoint is a model, not a gap: it is unbounded in time.
        timeless = bool(r.span) and (a is None or b is None)
        rows.append({
            "name": r.name,
            "status": str(r.status),
            "verdict": str(f.verdict) if f else "NOT_AUDITED",
            "span": (a, b) if a is not None and b is not None else None,
            "timeless": timeless,
            "n": r.n_records,
        })
    # Longest span first, then the unbounded models, then the bar-less rows. A timeline sorted by
    # name would put the shape of the coverage — which is the thing to see — in alphabetical order.
    rows.sort(key=_sort_key)
    return {"rows": rows, "n_audited": len(findings)}


def _count_label(n: int | None, unit: str) -> str:
    """⚠ ``n_records`` is ``None`` for a source that cannot meaningfully be counted in records —
    ERA5 is gridded hourly reanalysis, not a record set — and ``None`` is not zero. Formatting it
    as a number raised ``TypeError``; formatting it as ``0`` would be worse, because a source we
    hold would be drawn as a source we hold nothing from."""
    return f"{n:,} {unit}" if n is not None else "count not reported"


def _sort_key(r: dict) -> tuple[int, float]:
    if r["span"]:
        return (0, -(r["span"][1] - r["span"][0]))
    return (1 if r.get("timeless") else 2, 0.0)


def render(data=None):
    import matplotlib.patches as mpatches
    import matplotlib.pyplot as plt

    d = load() if data is None else data
    rows = d["rows"]
    withbar = [r for r in rows if r["span"]]
    if not withbar:
        raise InputMissing("no source reported an in-box span — nothing to draw a timeline from")

    fig, ax = plt.subplots(figsize=(12.6, 0.42 * len(rows) + 2.6))
    # Source names are long ("FAO FishStatJ / Saudi GASTAT"); the default left margin clips them.
    fig.subplots_adjust(left=0.215, right=0.975, top=0.88)

    lo = min(r["span"][0] for r in withbar)
    hi = max(r["span"][1] for r in withbar)
    pad = (hi - lo) * 0.02
    # Bar-less rows need somewhere to put their status word: the left margin, outside the data.
    x_status = lo - (hi - lo) * 0.012

    for i, r in enumerate(rows):
        y = len(rows) - 1 - i
        colour, hatch, _ = _VERDICT_STYLE[r["verdict"]]
        if r["span"]:
            a, b = r["span"]
            ax.barh(y, max(b - a, (hi - lo) * 0.004), left=a, height=0.62, color=colour,
                    alpha=0.85, hatch=hatch, edgecolor="white", linewidth=0.6, zorder=2)
            ax.text(b + pad, y, _count_label(r["n"], "records"), va="center", ha="left",
                    fontsize=8, color="#333333", zorder=3)
            ax.text(a - pad, y, f"{a:.0f}", va="center", ha="right", fontsize=7.5,
                    color="#666666", zorder=3)
        elif r.get("timeless"):
            # Unbounded in time, and held: a harmonic model evaluates at any instant. Drawn hollow
            # and dashed so it cannot be misread as 42 years of observation — the band says the
            # model spans the axis, the empty fill says nothing here was measured.
            ax.barh(y, hi - lo, left=lo, height=0.62, facecolor="none", edgecolor=colour,
                    linewidth=1.1, linestyle=(0, (5, 3)), zorder=2)
            ax.text((lo + hi) / 2, y, "valid at any instant — modelled, never observed",
                    va="center", ha="center", fontsize=7.5, color=colour, style="italic", zorder=3)
            ax.text(hi + pad, y, _count_label(r["n"], "components"), va="center",
                    ha="left", fontsize=8, color="#333333", zorder=3)
        elif r["n"]:
            # Held, counted, but with no time dimension at all — a static benthic map or a coastline
            # geometry. ⚠ This is NOT the no-record case below: writing "no in-box record" over 763
            # Allen Coral Atlas polygons would be the figure stating a falsehood about its own data.
            ax.text(x_status, y, f"— {r['n']:,} records, no time dimension",
                    va="center", ha="left", fontsize=8, color=colour, style="italic", zorder=3)
        else:
            # No in-box span. The status word goes where the bar would be, in the verdict colour,
            # so the licence is still readable for a source we hold nothing from.
            ax.text(x_status, y, f"— {r['status'].upper()}, no in-box record", va="center",
                    ha="left", fontsize=8, color=colour, style="italic", zorder=3)

    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r["name"] for r in reversed(rows)], fontsize=8.5)
    # Right headroom carries the count labels, which sit outside the bars in data coordinates.
    ax.set_xlim(lo - (hi - lo) * 0.17, hi + (hi - lo) * 0.19)
    ax.set_ylim(-0.7, len(rows) - 0.3)
    ax.set_xlabel("in-box temporal span (year)")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color="#dddddd", lw=0.7, zorder=0)
    ax.set_axisbelow(True)

    present = [v for v in _VERDICT_STYLE if any(r["verdict"] == v for r in rows)]
    ax.legend(handles=[mpatches.Patch(facecolor=_VERDICT_STYLE[v][0], alpha=0.85,
                                      hatch=_VERDICT_STYLE[v][1], edgecolor="white",
                                      label=_VERDICT_STYLE[v][2]) for v in present],
              # Lower right: the bar-less rows put their status word at the far LEFT, so the
              # bottom-right quadrant is the one region of these axes that is always empty.
              loc="lower right", fontsize=7.5, frameon=False, ncol=2,
              title="licence verdict — `python -m aqaba_chl.sources.licences`",
              title_fontsize=7.5, alignment="left")

    # The ledger guard, on the image: a reader who only sees this picture must not walk away with
    # a record count as a species count. mvp-demo-brief.md §3.
    ax.text(0.995, 1.005, f"⚠ {_SPECIES_BRACKET}", transform=ax.transAxes, ha="right",
            va="bottom", fontsize=8, color="#7a1f1f", weight="bold")

    n_bar = len(withbar)
    # Only the rows that actually reported a count may enter the spread. An uncounted source is
    # excluded from the ratio and said so in the subtitle, rather than being folded in as a zero.
    counts = [r["n"] for r in withbar if r["n"] is not None]
    if counts:
        ratio = max(counts) / max(min(counts), 1)
        spread = (f"counts span {ratio:,.0f}× ({min(counts):,} → {max(counts):,}), "
                  f"{math.log10(ratio):.1f} orders of magnitude")
        if (uncounted := n_bar - len(counts)):
            spread += f", {uncounted} not counted in records"
    else:
        spread = "no source reported a record count"
    # Two lines: the one-line form ran off both edges once the uncounted clause was added, and a
    # clipped title is a title that silently drops whichever fact sits at its end.
    fig.suptitle(f"{len(rows)} sources · {n_bar} with an in-box record · "
                 f"{d['n_audited']} licences audited\n{spread}",
                 fontsize=10.5, weight="bold", y=0.995, va="top")
    return finish(fig, scope="GULF", caveat=_CAVEAT, command=_COMMAND)


FIGURE = Figure(
    name="f7_inventory_timeline",
    claim="every ingested source as a span and an in-box count, coloured by what its licence "
          "permits — UNVERIFIED and NOT AUDITED kept as separate colours from open",
    render=render,
)

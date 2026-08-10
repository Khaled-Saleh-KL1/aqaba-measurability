"""The display layer. ⚠⚠ THIS MODULE CONTAINS NO NUMBERS, AND A TEST ENFORCES THAT.

Every figure reaching a page arrives as an argument, read at build time from `NUMBERS.md` or from
the artefact that produced it. Nothing is typed in here, so a stale number cannot originate here.

⚠ **Why the guard is on this file specifically.** A site is the likeliest place in this project for
a stale figure to live, because nobody re-derives what they can already see on a page. The A-1
discrepancy existed because a scene count was hardcoded from a checklist while the canonical file
said something else — that is the failure this module is shaped to make impossible.

⚠ Layout geometry lives in ``theme.py`` and SVG geometry in ``panel.py``; both are exempt and both
are quarantined so a reviewer can see at a glance that neither carries a measurement.
"""

from __future__ import annotations

import html

from .theme import CSS


def _e(text: object) -> str:
    return html.escape(str(text), quote=False)


def fig(value: object, source: str) -> str:
    """A displayed figure, tagged with where it was read from.

    ⚠ The ``data-source`` attribute is not decoration — the build test scans for these and asserts
    each value traces to `NUMBERS.md` or the panel JSON.
    """
    return f'<span class="fig" data-source="{html.escape(source, quote=True)}">{_e(value)}</span>'


def page(*, title: str, body: str, nav: list[tuple[str, str]], subtitle: str,
         footer: str, depth: str = "") -> str:
    links = "".join(f'<a href="{depth}{href}">{_e(label)}</a>' for label, href in nav)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_e(title)}</title><style>{CSS}</style></head>
<body><header class="top"><div class="wrap">
<h1><a href="{depth}index.html" style="color:inherit;text-decoration:none">{_e(title)}</a></h1>
<p>{_e(subtitle)}</p><nav class="main">{links}</nav>
</div></header><div class="wrap">{body}</div>
<footer><div class="wrap">{footer}</div></footer></body></html>"""


def scorecard_table(rows: list[dict]) -> str:
    """The nine priorities. ⚠ Red rows are never sorted down and never softened to amber."""
    cells = []
    for r in rows:
        verdict = r["verdict"]
        cls = ("v-del" if "DELIVERED" in verdict else
               "v-chron" if "CHRONOLOGY" in verdict else "v-closed")
        cells.append(
            f'<tr><td>{_e(r["priority"])}</td>'
            f'<td class="verdict {cls}">{_e(verdict)}</td>'
            f'<td class="num">{fig(r["number"], r["artefact"])}</td>'
            f'<td>{_e(r["instrument"])}</td></tr>')
    return ('<table class="scorecard"><thead><tr>'
            "<th>priority</th><th>verdict</th><th>the number</th>"
            "<th>instrument, if not from space</th>"
            "</tr></thead><tbody>" + "".join(cells) + "</tbody></table>")


def card_grid(items: list[tuple[str, str, str]]) -> str:
    return '<div class="grid">' + "".join(
        f'<a class="card" href="{href}" style="text-decoration:none;color:inherit">'
        f"<h3>{_e(t)}</h3><p>{_e(sub)}</p></a>" for t, sub, href in items) + "</div>"


def absent(what: str, kind: str) -> str:
    """⚠ Absence is rendered with its KIND named, exactly as the stream pages do."""
    return f'<p class="absent">{_e(what)} — not shown: {_e(kind)}.</p>'


def warn(text: str) -> str:
    return f'<div class="warn">{text}</div>'


def hero(left: str, right: str) -> str:
    """The first screen: scorecard and nowcast panel side by side, stacking on narrow viewports.

    ⚠ The panel used to follow the whole nine-row scorecard, which put it below the fold and made
    the only live thing on the site read as missing. Adjacency is the fix, and it is structural
    rather than cosmetic.
    """
    return (f'<div class="hero"><div class="hero-main">{left}</div>'
            f'<div class="hero-side">{right}</div></div>')


def panel_absent(reason: str) -> str:
    """⚠⚠ A panel with no data RENDERS AS A LABELLED ABSENCE. It never vanishes.

    Same discipline as the stream pages: name which kind of absent it is and print the command
    that would fix it. A missing panel that silently disappears is the exact class of failure this
    project exists to catch — and it is worse here, because a home page with nothing on it reads
    as a design choice rather than as a fault.
    """
    kind, _, detail = reason.partition(" — ")
    return (f'<div class="panel absent-panel"><h2>Chlorophyll nowcast</h2>'
            f'<p class="absent-kind">{_e(kind)}</p>'
            f'<p class="absent">{_e(detail or reason)}</p></div>')

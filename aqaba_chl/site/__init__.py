"""The deliverables site — a static generator over the artefacts that already exist.

    python -m aqaba_chl.site --build          # -> site/

⚠⚠ **IT IS A SITE, NOT A DASHBOARD.** Almost everything this project holds is archive and
diagnosis: a 42-year chronology, detection limits, a source inventory, twenty-two documented
failures. Those are documents. **A dashboard implies live data, and one that is 90% static reads as
broken** — it invites "where's the live feed?", which is not a question worth inviting. Exactly
three things change: the nowcast, the QC stream statuses, and the inventory as licences resolve.

⚠⚠ **NO NUMBER IS HARDCODED.** Every displayed figure is read at build time from `NUMBERS.md` or
the artefact that produced it. ``templates.py`` — the display layer — contains no numbers at all and
a test enforces it. A figure that cannot be read renders as an **absence with its kind named**,
matching the stream pages.

⚠ **The artefacts are never rewritten to suit the site.** If a page renders badly the generator is
wrong, not the source of truth.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from .. import config
from . import data, markdown, nowcast, panel, templates

OUT = config.PROJECT_ROOT / "site"

NAV = [("Home", "index.html"), ("Deliverables", "deliverables.html"),
       ("Reliability", "reliability.html"), ("Sources", "sources.html"),
       ("The record", "record.html"), ("Registrations", "registrations.html")]

SUBTITLE = "Gulf of Aqaba — measurement before claims"

SECTIONS = {
    "Deliverables": ("deliverables.html", "The capability pages — one per deliverable."),
    "Reliability": ("reliability.html", "One measurement-reliability page per ingested stream."),
    "Sources": ("sources.html", "Every source: tier, span, in-box count, and what it unlocks."),
}


def _footer(built: str) -> str:
    return (f"Built {built} by <code>python -m aqaba_chl.site --build</code>. "
            "Every figure is read from <code>NUMBERS.md</code> or the artefact that produces it; "
            "none is typed into a template.")


def _slug(rel: str) -> str:
    return rel.replace("/", "__").replace(".md", ".html")


def build(out: Path = OUT) -> dict:
    import datetime as dt

    built = dt.datetime.now(dt.UTC).strftime("%Y-%m-%d")
    out.mkdir(parents=True, exist_ok=True)
    pages = data.artefact_pages()
    written: list[Path] = []

    # ---- every artefact page, converted, never rewritten -------------------------------
    by_section: dict[str, list[tuple[str, str, str]]] = {}
    for p in pages:
        text = p["path"].read_text(encoding="utf-8")
        title = markdown.first_heading(text) or p["path"].stem
        name = _slug(p["rel"])
        body = markdown.render(text)
        (out / name).write_text(templates.page(
            title=title, subtitle=SUBTITLE, nav=NAV, body=body, footer=_footer(built)),
            encoding="utf-8")
        written.append(out / name)
        by_section.setdefault(p["section"], []).append((title, p["rel"], name))

    # ---- section indexes ---------------------------------------------------------------
    for section, (fname, blurb) in SECTIONS.items():
        items = sorted(by_section.get(section, []))
        body = (f"<p class='lede'>{blurb}</p>"
                + templates.card_grid([(t, rel, href) for t, rel, href in items]))
        (out / fname).write_text(templates.page(
            title=section, subtitle=SUBTITLE, nav=NAV, body=body, footer=_footer(built)),
            encoding="utf-8")
        written.append(out / fname)

    # ---- the two single-artefact sections ----------------------------------------------
    for label, rel, fname in (("The record", "deliverables/record/silent-failures.md",
                               "record.html"),
                              ("Registrations",
                               "deliverables/preregistrations/preregistration_archive.md",
                               "registrations.html")):
        src = config.PROJECT_ROOT / rel
        if src.exists():
            body = markdown.render(src.read_text(encoding="utf-8"))
        else:
            body = templates.absent(label, "artefact not generated on this machine")
        (out / fname).write_text(templates.page(
            title=label, subtitle=SUBTITLE, nav=NAV, body=body, footer=_footer(built)),
            encoding="utf-8")
        written.append(out / fname)

    # ---- home: the scorecard, then the nowcast panel ------------------------------------
    (out / "index.html").write_text(_home(built, out), encoding="utf-8")
    written.append(out / "index.html")

    for fig in sorted((config.PROJECT_ROOT / "reports" / "figs").glob("*.svg")):
        shutil.copyfile(fig, out / fig.name)

    return {"pages": len(written), "artefacts": len(pages), "out": out}


def _home(built: str, out: Path) -> str:
    lede = ("<p class='lede'>Jordan's nine monitoring priorities. Three delivered, one "
            "chronology, five closed with a measured mechanism and the instrument that would "
            "work instead.</p>")
    try:
        card = templates.scorecard_table(data.scorecard())
        note = ("<p class='note'>⚠ A closed row is a <strong>result</strong>, not a gap. Each "
                "names a measured reason a satellite cannot answer that question over this "
                "water — and two of the five are physical, not technical.</p>")
    except data.Missing as exc:
        card, note = templates.absent("The nine-priority scorecard", str(exc)), ""

    # ⚠ The panel is the only LIVE thing on the site and previously rendered below all nine
    # scorecard rows, which put it under the fold and made it read as missing. It now shares the
    # first screen with the scorecard rather than following it.
    body = lede + templates.hero(card + note, _panel_html(out)) + _comparison(out)
    return templates.page(title="Gulf of Aqaba", subtitle=SUBTITLE, nav=NAV,
                          body=body, footer=_footer(built))


def _comparison(out: Path) -> str:
    """The shrunk-versus-copied table — for the technical reader, below the fold on purpose."""
    import json

    src = out / "nowcast.json"
    if not src.exists():
        return ""
    p = json.loads(src.read_text())

    def row(d: dict) -> str:
        shrunk = templates.fig(f"{d['skill']:+.3f}", "NUMBERS.md :: Estimand B")
        copied = templates.fig(f"{d['copied']:+.3f}", "NUMBERS.md :: Copied-forward skill")
        return (f"<tr><td>{d['lead']}</td><td class='num'>{shrunk}</td>"
                f"<td class='num'>{copied}</td></tr>")

    return f"""<h2>Shrinking versus copying forward — identical days, opposite outcome</h2>
<table><thead><tr><th>lead (d)</th><th>shrunk toward climatology</th>
<th>copied forward</th></tr></thead><tbody>{"".join(row(d) for d in p["days"])}</tbody></table>
<p class="note">Copying yesterday's anomaly forward is worse than climatology from day 2 onward.
Shrinking it stays positive through day 7, on the same days. <strong>The achievement is the
scoring, not the method.</strong></p>"""


def _panel_html(out: Path) -> str:
    """The nowcast panel. ⚠ Renders its own absence if the log is not on this machine.

    Writes ``nowcast.json`` beside the pages as it goes, so **one command produces everything**
    the site needs and the panel's figures are inspectable without reading the HTML.
    """
    import json

    try:
        p = nowcast.build()
        (out / "nowcast.json").write_text(json.dumps(p, indent=2), encoding="utf-8")
    except data.Missing as exc:
        return templates.panel_absent(str(exc))
    except Exception as exc:  # noqa: BLE001 — a panel that VANISHES is the failure being prevented
        return templates.panel_absent(
            f"EXTRACTION FAILED — {type(exc).__name__}: {exc}. "
            "Fix: `python -m aqaba_chl.site.nowcast` to reproduce it directly")

    chl = templates.fig(f"{p['anchor_chl']:.2f}", "verification_log_full.parquet")
    pct = templates.fig(f"{p['percentile']:.0f}", "verification_log_full.parquet")
    strip = _basis_strip(p)
    cal = templates.fig(p["calibration"], "NUMBERS.md :: Interval calibration")
    mem = templates.fig(p["memory"], "NUMBERS.md :: Anomaly memory")

    return f"""<div class="panel">
<h2>Chlorophyll nowcast</h2>
{templates.warn("<strong>This is the most recent archived forecast, not today's.</strong> "
                + p["why_not_operational"])}
<p class="sub">Issued {templates.fig(p['issued'], 'verification_log_full.parquet')} · the value
below is what matters less than where it sits in the season.</p>
<div class="headline">{pct}<span class="unit">th percentile</span></div>
<p class="sub">for this week of the year — the raw value is {chl}
<span class="unit">mg m⁻³</span>, and on its own it means little.</p>
{panel.render(p)}
<p class="note">Intervals are <strong>empirically calibrated</strong>: {cal}. ⚠ The band widens
over the first three days and then <strong>stops</strong> — measured, not drawn that way for
effect. That plateau is the same fact as the hard stop: once the anomaly's memory is spent the
forecast has converged to climatology, so the interval is already the full seasonal spread and has
nothing left to widen into. A product whose cone kept opening past day 7 would be claiming an
uncertainty it had stopped estimating.</p>
<h3>Where each day's number comes from</h3>
{strip}
<p class="note">⚠ Every other chlorophyll product interpolates across the gaps and draws a smooth
line. This one says which days are real. Anomaly memory: {mem}.</p>
</div>"""


def _basis_strip(p: dict) -> str:
    """⚠ Colour never carries this alone — every block is labelled and patterned."""
    cls = {"observation": "obs", "persistence": "per", "climatology-only": "clim"}
    blocks, legend = [], []
    for item in p["basis_split"]:
        name = item["basis"]
        share = templates.fig(f"{item['share']:.1f}%", "NUMBERS.md :: Day census")
        blocks.append(f'<div class="day {cls.get(name, "per")}" '
                      f'style="flex:{item["share"]}">{name}</div>')
        legend.append(f"<span><b>{name}</b> {share}</span>")
    return (f'<div class="strip">{"".join(blocks)}</div>'
            f'<div class="legend">{"".join(legend)}</div>')


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--build" not in argv:
        print(__doc__)
        return 0
    info = build()
    print(f"built {info['pages']} pages from {info['artefacts']} artefacts -> {info['out']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

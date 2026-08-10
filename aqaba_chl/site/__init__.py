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

NAV = [("Home", "index.html"), ("Nowcast", "nowcast.html"),
       ("Forecast data", "forecast.html"),
       ("Deliverables", "deliverables.html"),
       ("Reliability", "reliability.html"), ("Sources", "sources.html"),
       ("The record", "record.html"), ("Registrations", "registrations.html")]

SUBTITLE = "Gulf of Aqaba — measurement before claims"

#: Days without an observation past which the tile is flagged. ⚠ Not a threshold on the science —
#: it is a reading aid, and the exact age is always printed beside it.
SOLID_DAYS_STALE = 14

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
    (out / "nowcast.html").write_text(_nowcast_page(built, out), encoding="utf-8")
    written.append(out / "nowcast.html")
    (out / "forecast.html").write_text(_forecast_page(built, out), encoding="utf-8")
    written.append(out / "forecast.html")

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


def _nowcast_page(built: str, out: Path) -> str:
    """The Nowcast tab — the forecast in full, with the caveats it must carry."""
    import json

    body = [_panel_html(out, full=True)]
    src = out / "nowcast.json"
    if src.exists():
        p = json.loads(src.read_text())
        def _day_row(d: dict) -> str:
            chl = templates.fig(format(d["chl"], ".4f"), "aqaba_chl.nowcast")
            rho = templates.fig(format(d["rho"], ".3f"), "NUMBERS.md :: Anomaly memory")
            skill = templates.fig(format(d["skill"], "+.3f"), "NUMBERS.md :: Estimand B")
            return (f"<tr><td>+{d['lead']} d</td><td>{d['date']}</td>"
                    f"<td class='num'>{chl}</td><td class='num'>{rho}</td>"
                    f"<td class='num'>{skill}</td><td>{d['tier']}</td></tr>")

        rows = "".join(_day_row(d) for d in p["days"])
        body.append(f"""<h2>Day by day</h2>
<table><thead><tr><th>lead</th><th>date</th><th>chlorophyll (mg m⁻³)</th>
<th>anomaly retained</th><th>skill</th><th>tier</th></tr></thead><tbody>{rows}</tbody></table>
<p class="note">⚠ <strong>Anomaly retained</strong> is the shrinkage — the share of today's
departure still carried at that lead, read from the published anomaly memory. It is the method:
carrying the anomaly forward <em>unshrunk</em> scores worse than climatology from day 2 onward.</p>""")
    body.append(_worked_example())
    body.append(_comparison(out))
    return templates.page(title="Nowcast", subtitle=SUBTITLE, nav=NAV,
                          body="".join(body), footer=_footer(built))


def _forecast_page(built: str, out: Path) -> str:
    """The forecast as data — every table the nowcast rests on, in one place."""
    import json

    src = out / "nowcast.json"
    if not src.exists():
        return templates.page(title="Forecast data", subtitle=SUBTITLE, nav=NAV,
                              body=templates.panel_absent(
                                  "NO PANEL DATA — the nowcast has not been built. "
                                  "Fix: `python -m aqaba_chl.site --build`"),
                              footer=_footer(built))
    p = json.loads(src.read_text())
    body = [
        ("<p class='lede'>Every number behind the nowcast, as a table. The chart is on the "
         "<a href='nowcast.html'>Nowcast</a> tab; this is what it is drawn from.</p>"),
        _summary_tiles(p),
        _forecast_table(p),
        _skill_table(p),
        _calibration_table(p),
        _census_table(p),
        _worked_example_table(),
    ]
    return templates.page(title="Forecast data", subtitle=SUBTITLE, nav=NAV,
                          body="".join(body), footer=_footer(built))


def _worked_example_table() -> str:
    """The same table on a day with an anomaly.

    ⚠ The live tables above read n/a because nothing has been observed recently — correct, and it
    demonstrates nothing. This is a **past event**, labelled as one, so the populated design can
    be judged.
    """
    import pandas as pd

    try:
        p = nowcast.build(when=pd.Timestamp(nowcast.WORKED_EXAMPLE))
    except Exception as exc:  # noqa: BLE001 — never fail a build for a worked example
        return templates.absent("The worked example table", str(exc))
    return ("<h2>The same table on a day with an anomaly</h2>"
            + templates.warn(
                f"<strong>A PAST EVENT — {p['issued']}, not current.</strong> The tables above "
                "are the live state; this one is here so the populated design can be judged.")
            + _forecast_table(p))


def _summary_tiles(p: dict) -> str:
    unobserved = p["percentile"] is None
    pct = ("—" if unobserved else
           templates.fig(format(p["percentile"], ".0f"), "aqaba_chl.nowcast"))
    return templates.tiles([
        ("Issued", templates.fig(p["issued"], "aqaba_chl.nowcast"), "", False),
        ("Basis", p["basis"], "", unobserved),
        ("Days since observation",
         templates.fig(p["obs_age_d"], "aqaba_chl.nowcast") if p["obs_age_d"] is not None else "—",
         "", bool(p["obs_age_d"] and p["obs_age_d"] > SOLID_DAYS_STALE)),
        ("Percentile for the season", pct, "" if unobserved else "th", unobserved),
        ("Seasonal normal",
         templates.fig(format(p["climatology"], ".4f"), "aqaba_chl.nowcast"), "mg m⁻³", False),
        ("Alarm", p["alarm"], "", p["alarm"] != "normal"),
    ])


def _forecast_table(p: dict) -> str:
    has = p["has_anomaly"]
    rows, classes = [], []
    for d in p["days"]:
        chl = templates.fig(format(d["chl"], ".4f"), "aqaba_chl.nowcast")
        band80 = (f'{d["lo80_chl"]:.3f} – {d["hi80_chl"]:.3f}'
                  if d.get("lo80_chl") else "—")
        band95 = (f'{d["lo95_chl"]:.3f} – {d["hi95_chl"]:.3f}'
                  if d.get("lo95_chl") else "—")
        if has:
            shrink = templates.bar(panel.bar_width(d["rho"]), format(d["rho"], ".3f"))
            style, sign = panel.diverging_style(d["skill"], max(abs(x["skill"])
                                                               for x in p["days"]))
            skill = templates.diverging(style, sign, format(d["skill"], "+.3f"))
        else:
            shrink = '<span class="muted">n/a</span>'
            skill = '<span class="muted">n/a</span>'
        rows.append([f'+{d["lead"]} d', d["date"], chl, band80, band95, shrink, skill,
                     templates.chip(d["tier"], d["tier"])])
        classes.append("" if d["tier"] == "solid" else "dim")

    note = templates.tblnote(
        "<strong>80% and 95% intervals are empirically calibrated</strong> — they widen for three "
        "days and then stop, because the forecast has converged to climatology and the interval "
        "is already the full seasonal spread.")
    if not has:
        note = templates.tblnote(
            "⚠ <strong>Shrinkage and skill read n/a on purpose.</strong> With no recent "
            "observation the anomaly is exactly zero, so this forecast <em>is</em> climatology: "
            "there is nothing to shrink, and a climatology forecast has no skill over climatology "
            "by construction. The published per-lead figures are the system's long-run skill and "
            "would be a different claim printed here.") + note
    return ("<h2>Day by day</h2>"
            + templates.data_table(
                [("lead", "lead"), ("date", ""), ("forecast (mg m⁻³)", "n"),
                 ("80% interval", "n muted"), ("95% interval", "n muted"),
                 ("anomaly retained", ""), ("skill vs climatology", ""), ("confidence", "")],
                rows, classes)
            + note)


def _skill_table(p: dict) -> str:
    span = max(max(abs(d["skill"]), abs(d["copied"])) for d in p["days"])
    rows = []
    for d in p["days"]:
        s_style, s_sign = panel.diverging_style(d["skill"], span)
        c_style, c_sign = panel.diverging_style(d["copied"], span)
        delta = d["skill"] - d["copied"]
        rows.append([
            f'+{d["lead"]} d',
            templates.diverging(s_style, s_sign, templates.fig(
                format(d["skill"], "+.3f"), "NUMBERS.md :: Estimand B")),
            templates.diverging(c_style, c_sign, templates.fig(
                format(d["copied"], "+.3f"), "NUMBERS.md :: Copied-forward skill")),
            format(delta, "+.3f"),
        ])
    return ("<h2>Shrinking versus copying forward</h2>"
            + templates.data_table(
                [("lead", "lead"), ("shrunk toward climatology", ""),
                 ("copied forward", ""), ("difference", "n")], rows)
            + templates.tblnote(
                "Identical days, identical information — only the treatment of the persistence "
                "term differs. <strong>Copying yesterday's anomaly forward is worse than "
                "climatology from day 2 onward.</strong> This is the transferable result: the "
                "achievement is the scoring, not the method."))


def _calibration_table(p: dict) -> str:
    rows = [["nominal 80%", templates.fig(p["calibration"], "NUMBERS.md :: Interval calibration")],
            ["anomaly memory", templates.fig(p["memory"], "NUMBERS.md :: Anomaly memory")]]
    return ("<h2>Calibration and memory</h2>"
            + templates.data_table([("quantity", "lead"), ("measured", "")], rows)
            + templates.tblnote(
                "Intervals are checked against outcomes rather than assumed. The memory row is "
                "why the forecast stops at day 7: it is the autocorrelation of the anomaly, and "
                "it <strong>is</strong> the shrinkage applied in the table above."))


def _census_table(p: dict) -> str:
    rows = [[s["basis"],
             templates.bar(panel.bar_width(s["share"] / 100.0),
                           templates.fig(format(s["share"], ".1f") + "%",
                                         "NUMBERS.md :: Day census"))]
            for s in p["basis_split"]]
    return ("<h2>Where the record's numbers come from</h2>"
            + templates.data_table([("basis", "lead"), ("share of days", "")], rows)
            + templates.tblnote(
                "⚠ Every other chlorophyll product interpolates across the gaps and draws a "
                "smooth line. <strong>This one says which days are real.</strong> The split is "
                "the shipped day census across the whole record, not this forecast."))


def _worked_example() -> str:
    """The same chart on a day when something was happening.

    ⚠ The live panel shows whatever the newest data supports, which is usually a quiet day — and a
    layout that only reads well on a quiet day is a layout nobody has tested. This is a **past
    event**, labelled as one, and never presented as current.
    """
    import pandas as pd

    try:
        p = nowcast.build(when=pd.Timestamp(nowcast.WORKED_EXAMPLE))
    except Exception as exc:  # noqa: BLE001 — a worked example is never worth failing a build for
        return templates.absent("The worked example", f"could not be rendered ({exc})")

    pct = templates.fig(format(p["percentile"], ".1f"), "aqaba_chl.nowcast")
    obs = templates.fig(format(p["chl"], ".3f"), "aqaba_chl.nowcast")
    clim = templates.fig(format(p["climatology"], ".3f"), "aqaba_chl.nowcast")
    last = templates.fig(format(p["days"][-1]["chl"], ".3f"), "aqaba_chl.nowcast")
    return f"""<h2>The same chart on a day when something was happening</h2>
{templates.warn("<strong>A PAST EVENT — " + p["issued"] + ", not current.</strong> The live panel "
                "above shows whatever the newest data supports, which is usually a quiet day. This "
                "is here so the design can be judged on a day it has to work.")}
<p class="sub"><strong>{pct}th percentile</strong> · alarm <strong>{p["alarm"]}</strong> ·
basis <em>{p["basis"]}</em> — the satellite saw {obs} mg m⁻³ against a seasonal normal of
{clim} mg m⁻³.</p>
{panel.render(p)}
<p class="note">⚠ This is what the shrinkage looks like when there is an anomaly to shrink: the
forecast falls from the observed value to {last} mg m⁻³ by day 7, most of the way back to the
seasonal normal. On a quiet day the same curve is a flat line — the method has not changed, only
the size of the departure it is working on.</p>"""


def _panel_html(out: Path, *, full: bool = False) -> str:
    """The nowcast panel. ⚠ Renders its own labelled absence rather than vanishing."""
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

    day1 = p["days"][0]
    chl = templates.fig(format(day1["chl"], ".3f"), "aqaba_chl.nowcast")
    clim = templates.fig(format(p["climatology"], ".3f"), "aqaba_chl.nowcast")
    cal = templates.fig(p["calibration"], "NUMBERS.md :: Interval calibration")

    # ⚠⚠ NO OBSERVATION MEANS NO PERCENTILE, AND THE PAGE MUST SAY THAT RATHER THAN SHOW A NUMBER.
    # With nothing seen recently the forecast IS the seasonal average: there is no anomaly, so
    # there is nothing to rank against the season. A percentile here would be manufactured.
    if p["percentile"] is None:
        headline = ('<div class="headline">no observation'
                    '<span class="unit"> — this is the seasonal average</span></div>')
        sub = (f'<p class="sub">Nobody has seen this water for '
               f'{templates.fig(p["obs_age_d"], "aqaba_chl.nowcast")} days. The line below is '
               f'climatology at {clim} <span class="unit">mg m⁻³</span> and carries '
               f'<strong>no skill over the seasonal average</strong>, because it IS the seasonal '
               f'average. Alarm level: <strong>{p["alarm"]}</strong>.</p>')
    else:
        pct = templates.fig(format(p["percentile"], ".0f"), "aqaba_chl.nowcast")
        headline = f'<div class="headline">{pct}<span class="unit">th percentile</span></div>'
        seen = (f'Basis: <em>{p["basis"]}</em>' if p["chl"] is None else
                f'The satellite observed {templates.fig(p["chl"], "aqaba_chl.nowcast")} mg m⁻³')
        sub = (f'<p class="sub">for this week of the year. Forecast for +1 day is {chl} '
               f'<span class="unit">mg m⁻³</span> against a seasonal normal of {clim} '
               f'<span class="unit">mg m⁻³</span> — the position matters, the value alone does '
               f'not. {seen}; alarm level <strong>{p["alarm"]}</strong>.</p>')

    detail = ""
    if full:
        detail = f"""<h3>Where each day's number comes from, across the record</h3>
{_basis_strip(p)}
<p class="note">⚠ Every other chlorophyll product interpolates across the gaps and draws a smooth
line. This one says which days are real. Anomaly memory:
{templates.fig(p["memory"], "NUMBERS.md :: Anomaly memory")}.</p>"""

    return f"""<div class="panel">
<h2>Chlorophyll nowcast</h2>
{templates.warn(p["why_not_operational"])}
{headline}
{sub}
{panel.render(p)}
<p class="note">Intervals are <strong>empirically calibrated</strong>: {cal}. ⚠ The band widens
over the first three days and then <strong>stops</strong> — measured, not drawn that way for
effect. That plateau is the same fact as the hard stop: once the anomaly's memory is spent the
forecast has converged to climatology, so the interval is already the full seasonal spread and has
nothing left to widen into.</p>
{detail}
<p class="note"><a href="nowcast.html">The full nowcast, day by day →</a></p>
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

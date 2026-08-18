"""Generate the offline one-page project brief from canonical artefacts.

Every displayed measurement comes from ``NUMBERS.md``.  Never type a scientific value into this
module: a copied value has lost its provenance and will outlive the row it came from.  Figures
are embedded as data URLs so the result remains complete when opened with ``file://``.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import html
import mimetypes
import re
from dataclasses import dataclass
from pathlib import Path

from . import config

ROOT = config.PROJECT_ROOT
NUMBERS = ROOT / "NUMBERS.md"
FIGURES = ROOT / "reports" / "figs"
DEFAULT_OUT = ROOT / "docs" / "mvp-demo.html"


@dataclass(frozen=True)
class CanonicalRow:
    label: str
    value: str
    scope: str
    command: str


@dataclass(frozen=True)
class Demo:
    html: str
    rows: tuple[CanonicalRow, ...]
    figures: tuple[Path, ...]


ROW_SELECTORS = {
    "originate": (
        re.compile(r"^Usable scenes, registered criteria$", re.IGNORECASE),
        re.compile(r"^NMP / IUI Eilat CTD record held$", re.IGNORECASE),
        re.compile(r"^Landsat annual composites$", re.IGNORECASE),
    ),
    "cross-validate": (
        re.compile(r"^Landsat − CoralTemp, ANOMALIES", re.IGNORECASE),
    ),
    "the QC layer bites": (
        re.compile(r"^Landsat\s+\d\s+−\s+Landsat\s+\d$", re.IGNORECASE),
        re.compile(r"^ETM\+ − TIRS$", re.IGNORECASE),
    ),
    "the product": (
        re.compile(r"^Streams registered$", re.IGNORECASE),
        re.compile(r"^Marine species — the BRACKET$", re.IGNORECASE),
    ),
}

FIGURE_HINTS = {
    "originate": ("archive",),
    "cross-validate": ("two_routes", "coraltemp", "agreement"),
    "the QC layer bites": ("cross_sensor", "bias"),
    "the product": ("inventory", "reserve", "mask", "tide"),
}

STAGE_COPY = {
    "originate": (
        "Originate",
        (
            "We hold local records that global products do not: the thermal archive, the in-situ "
            "casts, and a coastal chronology tied to the study area."
        ),
    ),
    "cross-validate": (
        "Cross-validate",
        (
            "An independent global route is useful only after both products are reduced to the "
            "same estimand. Here the comparison is anomaly against anomaly."
        ),
    ),
    "the QC layer bites": (
        "The QC layer bites",
        (
            "The check is allowed to indict our own flagship record. The measured steps must be "
            "corrected before instrument eras are joined; they are measured, not explained."
        ),
    ),
    "the product": (
        "The product",
        (
            "Every stream passes the same reliability questions before it counts. Negative gates "
            "and blocked sources remain visible rather than becoming empty panels or invented "
            "results."
        ),
    ),
}


def _plain_markdown(value: str) -> str:
    value = re.sub(r"!?\[([^]]+)]\([^)]+\)", r"\1", value)
    for marker in ("**", "~~", "`"):
        value = value.replace(marker, "")
    return value.strip()


def read_canonical_rows(path: Path = NUMBERS) -> tuple[CanonicalRow, ...]:
    """Read data rows from Markdown tables without interpreting prose as a value."""
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [_plain_markdown(cell) for cell in line.strip().strip("|").split("|")]
        if len(cells) < 3 or set(cells[0]) <= {"-", ":"}:
            continue
        if cells[0].casefold() in {"figure", "tag", "fault"}:
            continue
        scope = cells[2] if len(cells) > 3 else "—"
        command = cells[-1]
        rows.append(CanonicalRow(cells[0], cells[1], scope, command))
    return tuple(rows)


def selected_rows(rows: tuple[CanonicalRow, ...]) -> dict[str, tuple[CanonicalRow, ...]]:
    """Resolve every displayed number by semantic row label, failing on drift or ambiguity."""
    selected = {}
    for stage, selectors in ROW_SELECTORS.items():
        stage_rows = []
        for selector in selectors:
            matches = [row for row in rows if selector.search(row.label)]
            if len(matches) != 1:
                raise ValueError(
                    f"NUMBERS.md selector {selector.pattern!r} matched {len(matches)} rows; "
                    "the demo cannot safely choose a canonical value"
                )
            stage_rows.append(matches[0])
        selected[stage] = tuple(stage_rows)
    return selected


def discover_figures(directory: Path = FIGURES) -> tuple[Path, ...]:
    """Prefer SVG over a same-stem raster and ignore the tracked directory placeholder."""
    supported = {".svg", ".png", ".jpg", ".jpeg", ".webp"}
    candidates = sorted(path for path in directory.glob("*") if path.suffix.lower() in supported)
    by_stem: dict[str, Path] = {}
    for path in candidates:
        previous = by_stem.get(path.stem)
        if previous is None or path.suffix.lower() == ".svg":
            by_stem[path.stem] = path
    return tuple(by_stem[stem] for stem in sorted(by_stem))


def _figure_for_stage(stage: str, figures: tuple[Path, ...]) -> Path | None:
    for hint in FIGURE_HINTS[stage]:
        for figure in figures:
            if hint in figure.stem.casefold():
                return figure
    return None


def _data_url(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _row_card(row: CanonicalRow) -> str:
    # Point of temptation: the value is rendered only from CanonicalRow.value, never copied here.
    return (
        '<article class="metric">'
        f'<p class="label">{html.escape(row.label)}</p>'
        f'<p class="value">{html.escape(row.value)}</p>'
        f'<p class="meta">Scope: {html.escape(row.scope)}<br>'
        f'Source: <code>{html.escape(row.command)}</code></p>'
        "</article>"
    )


def _stage_section(
    stage: str,
    rows: tuple[CanonicalRow, ...],
    figures: tuple[Path, ...],
) -> str:
    title, copy = STAGE_COPY[stage]
    figure = _figure_for_stage(stage, figures)
    if figure is None:
        visual = (
            '<div class="placeholder" role="img" aria-label="Figure pending">'
            "Figure pending — the page skeleton is complete, but reports/figs/ does not yet "
            "contain this generated visual.</div>"
        )
    else:
        visual = (
            '<figure class="visual">'
            f'<img src="{_data_url(figure)}" alt="Generated figure {html.escape(figure.stem)}">'
            f'<figcaption>Embedded from reports/figs/{html.escape(figure.name)}</figcaption>'
            "</figure>"
        )
    cards = "".join(_row_card(row) for row in rows)
    return (
        f'<section id="{html.escape(stage)}">'
        f'<p class="eyebrow">{html.escape(stage)}</p>'
        f"<h2>{html.escape(title)}</h2>"
        f"<p class=\"lede\">{html.escape(copy)}</p>"
        f'<div class="metrics">{cards}</div>{visual}</section>'
    )


def render(
    numbers_path: Path = NUMBERS,
    figures_dir: Path = FIGURES,
    *,
    generated_on: dt.date | None = None,
    command: str = "python -m aqaba_chl.demo --write",
) -> Demo:
    rows = read_canonical_rows(numbers_path)
    grouped = selected_rows(rows)
    figures = discover_figures(figures_dir)
    sections = "".join(_stage_section(stage, grouped[stage], figures) for stage in STAGE_COPY)
    pulled = tuple(row for stage in STAGE_COPY for row in grouped[stage])
    day = (generated_on or dt.datetime.now(dt.UTC).date()).isoformat()
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gulf of Aqaba — measurement before claims</title>
<style>
:root {{ color-scheme: dark; --ink:#eef4f7; --muted:#9bb0bb; --line:#29414b;
  --panel:#10242d; --deep:#06151c; --aqua:#5bd5c4; --amber:#ffc15c; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; color:var(--ink); background:var(--deep); font:medium/normal system-ui,sans-serif; }}
main {{ max-width:large; margin:auto; padding:8vw 5vw; }}
header {{ border-bottom:thin solid var(--line); padding-bottom:2rem; }}
.kicker,.eyebrow {{ color:var(--aqua); text-transform:uppercase; letter-spacing:.12em;
  font-size:small; font-weight:bold; }}
h1 {{ max-width:18ch; font:clamp(2.6rem,7vw,5.8rem)/.95 Georgia,serif; margin:.3em 0; }}
.summary,.lede {{ max-width:70ch; color:var(--muted); font-size:large; }}
section {{ padding:4rem 0; border-bottom:thin solid var(--line); }}
h2 {{ font:clamp(2rem,4vw,3.4rem)/normal Georgia,serif; margin:.2em 0; }}
.metrics {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(15rem,1fr)); gap:1rem;
  margin:2rem 0; }}
.metric,.visual,.placeholder {{ background:var(--panel); border:thin solid var(--line);
  border-radius:.8rem; padding:1.2rem; }}
.label,.meta,figcaption {{ color:var(--muted); }}
.value {{ font-size:x-large; color:var(--amber); font-weight:bold; }}
.meta {{ font-size:small; overflow-wrap:anywhere; }}
.visual {{ margin:2rem 0 0; }}
.visual img {{ display:block; width:100%; height:auto; }}
.placeholder {{ color:var(--muted); min-height:10rem; display:grid; place-items:center;
  text-align:center; border-style:dashed; }}
footer {{ padding-top:3rem; color:var(--muted); font-size:small; }}
code {{ color:var(--ink); }}
</style>
</head>
<body>
<main>
<header>
<p class="kicker">Gulf of Aqaba ocean observation</p>
<h1>Measurement before claims.</h1>
<p class="summary">We originate hard-to-replace local records, cross-check them against an
independent route, let quality control expose disagreement, and publish what remains trustworthy.
This page is the measurement layer, not the forecast: the 7-day chlorophyll nowcast that sits on
top of it is documented in <code>NUMBERS.md</code> &sect;1 and <code>FINDINGS.md</code> &sect;2.</p>
</header>
{sections}
<footer>
<p>Generated offline on {html.escape(day)} from <code>NUMBERS.md</code> and
<code>reports/figs/</code>.</p>
<p>Command: <code>{html.escape(command)}</code></p>
<p>This work uses data from the Israel National Monitoring Program in the Gulf of Eilat —
&#1514;&#1493;&#1499;&#1504;&#1497;&#1514; &#1492;&#1504;&#1497;&#1496;&#1493;&#1512;
&#1492;&#1500;&#1488;&#1493;&#1502;&#1497;&#1514; &#1513;&#1500; &#1497;&#1513;&#1512;&#1488;&#1500;
&#1489;&#1502;&#1508;&#1512;&#1509; &#1488;&#1497;&#1500;&#1514;. Terms and the full data-source
list are in <code>DATA-LICENSE.md</code>.</p>
</footer>
</main>
</body>
</html>
"""
    return Demo(page, pulled, figures)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="write the page instead of stdout")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output HTML path")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    command = "python -m aqaba_chl.demo --write"
    if args.out.resolve() != DEFAULT_OUT.resolve():
        command += f" --out {args.out}"
    demo = render(command=command)
    if not args.write:
        print(demo.html)
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(demo.html, encoding="utf-8")
    print(f"wrote {args.out}")
    if not demo.figures:
        print("reports/figs/ has no generated figures; wrote labelled placeholders")
    print("canonical values pulled from NUMBERS.md:")
    for row in demo.rows:
        print(f"- {row.label}: {row.value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

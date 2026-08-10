"""A deliberately small Markdown subset — exactly what this project's artefacts use, nothing more.

⚠⚠ **WHY NOT MKDOCS.** Two constraints in the brief rule it out: the site must build **with no
network access** and carry **no runtime CDN dependency**. Every mainstream theme fetches fonts or
JS from a CDN by default, and installing the toolchain needs the network this must not require.
The artefacts use a known, narrow subset of Markdown — this project wrote them — so a converter
over that subset is smaller than the config it would take to make a generator behave.

⚠ **It is not a general Markdown implementation and must not be sold as one.** It handles what
`deliverables/` and `docs/qc/` contain: ATX headings, pipe tables, fenced code, blockquotes,
lists, task boxes, rules, and inline bold/italic/code/strike/links. Anything else passes through
as a paragraph, which is the safe failure — text renders, it just renders plainly.
"""

from __future__ import annotations

import html
import re

_INLINE = (
    (re.compile(r"`([^`]+)`"), r"<code>\1</code>"),
    (re.compile(r"\*\*([^*]+)\*\*"), r"<strong>\1</strong>"),
    (re.compile(r"~~([^~]+)~~"), r"<del>\1</del>"),
    (re.compile(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])"), r"<em>\1</em>"),
)
_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def inline(text: str) -> str:
    """Escape, then apply inline marks. ⚠ Escaping first is what keeps artefact prose safe."""
    out = html.escape(text, quote=False)
    out = _LINK.sub(lambda m: f'<a href="{_href(m.group(2))}">{m.group(1)}</a>', out)
    for pattern, repl in _INLINE:
        out = pattern.sub(repl, out)
    return out


def _href(target: str) -> str:
    """Rewrite repo-relative markdown links to their built pages."""
    t = html.escape(target, quote=True)
    if t.endswith(".md"):
        t = t[:-3] + ".html"
    return t


def _table(rows: list[str]) -> str:
    def cells(line: str) -> list[str]:
        return [c.strip() for c in line.strip().strip("|").split("|")]

    head = cells(rows[0])
    body = [cells(r) for r in rows[2:]]
    out = ["<table>", "<thead><tr>"]
    out += [f"<th>{inline(c)}</th>" for c in head]
    out.append("</tr></thead><tbody>")
    for r in body:
        out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def render(text: str) -> str:
    """Markdown subset -> HTML fragment."""
    lines = text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    i, n = 0, len(lines)

    while i < n:
        line = lines[i]

        if line.strip().startswith("```"):                       # fenced code
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(html.escape(lines[i]))
                i += 1
            i += 1
            out.append("<pre><code>" + "\n".join(buf) + "</code></pre>")
            continue

        if re.match(r"^\s*(---|\*\*\*|___)\s*$", line):          # rule
            out.append("<hr>")
            i += 1
            continue

        m = re.match(r"^(#{1,6})\s+(.*)$", line)                 # heading
        if m:
            level = len(m.group(1))
            text_ = m.group(2).strip()
            slug = re.sub(r"[^a-z0-9]+", "-", text_.lower()).strip("-")
            out.append(f'<h{level} id="{slug}">{inline(text_)}</h{level}>')
            i += 1
            continue

        if "|" in line and i + 1 < n and re.match(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", lines[i + 1]):
            block = []
            while i < n and "|" in lines[i]:
                block.append(lines[i])
                i += 1
            if len(block) >= 2:
                out.append(_table(block))
                continue

        if line.lstrip().startswith(">"):                        # blockquote
            buf = []
            while i < n and lines[i].lstrip().startswith(">"):
                buf.append(lines[i].lstrip()[1:].lstrip())
                i += 1
            out.append("<blockquote>" + render("\n".join(buf)) + "</blockquote>")
            continue

        if re.match(r"^\s*[-*+]\s+", line):                      # list, incl. task boxes
            items = []
            while i < n and re.match(r"^\s*[-*+]\s+", lines[i]):
                item = re.sub(r"^\s*[-*+]\s+", "", lines[i])
                box = ""
                bm = re.match(r"^\[([ xX])\]\s*(.*)$", item)
                if bm:
                    done = bm.group(1).lower() == "x"
                    box = ('<span class="box done">✔</span>' if done
                           else '<span class="box">·</span>')
                    item = bm.group(2)
                items.append(f"<li>{box}{inline(item)}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        if not line.strip():                                     # blank
            i += 1
            continue

        buf = []                                                 # paragraph
        while i < n and lines[i].strip() and not re.match(
                r"^\s*(#{1,6}\s|[-*+]\s|>|```|---)", lines[i]) and "|" not in lines[i]:
            buf.append(lines[i].strip())
            i += 1
        if buf:
            out.append("<p>" + inline(" ".join(buf)) + "</p>")
        else:
            out.append("<p>" + inline(line.strip()) + "</p>")
            i += 1

    return "".join(out)


def first_heading(text: str) -> str:
    for line in text.split("\n"):
        m = re.match(r"^#\s+(.*)$", line)
        if m:
            return re.sub(r"[*`~]", "", m.group(1)).strip()
    return ""

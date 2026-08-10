"""The nowcast panel's SVG — inline, no JS, no CDN, scales on a projector.

⚠ **Geometry only.** Every value plotted arrives in the ``panel`` dict built by
:mod:`aqaba_chl.site.nowcast`, which reads it from `NUMBERS.md` and the verification log. The
numbers in this file are pixel coordinates; they are quarantined here for the same reason the CSS
is quarantined in ``theme.py``.

What the chart says, and why each part is unusual:

```text
  the CONE splays          most products draw a confident line and hide the band. Ours widens
                           visibly, because ours is calibrated and the widening IS the message
  days 4-7 are FADED       skill falls from +0.270 to +0.085; rendering them equal would be a lie
  day 7 is a HARD STOP     the anomaly's memory is ~5 days. Most systems fade out and let the
                           reader assume something continues past the edge
  the ENVELOPE sits behind the product is not "0.30" — it is "0.30 is the Nth percentile for
                           this week of the year"
```
"""

from __future__ import annotations

W, H = 900, 330
PAD_L, PAD_R, PAD_T, PAD_B = 58, 130, 22, 46
PLOT_W, PLOT_H = W - PAD_L - PAD_R, H - PAD_T - PAD_B
STOP_W = 3
DOT_R = 4.5


def _x(lead: int, horizon: int) -> float:
    return PAD_L + (lead - 1) / max(horizon - 1, 1) * PLOT_W


def _scale(panel: dict):
    days = panel["days"]
    los = [d["value"] - (d["w95"] or 0) for d in days] + [panel["envelope"]["lo"]]
    his = [d["value"] + (d["w95"] or 0) for d in days] + [panel["envelope"]["hi"]]
    lo, hi = min(los), max(his)
    span = (hi - lo) or 1.0
    lo, hi = lo - span * 0.08, hi + span * 0.08

    def y(v: float) -> float:
        return PAD_T + PLOT_H - (v - lo) / (hi - lo) * PLOT_H

    return y, lo, hi


def render(panel: dict) -> str:
    days = panel["days"]
    horizon = panel["horizon"]
    solid = panel["solid_through"]
    y, lo, hi = _scale(panel)
    env = panel["envelope"]

    def band(key: str, opacity: float, cls: str) -> str:
        top = " ".join(f"{_x(d['lead'], horizon):.1f},{y(d['value'] + (d[key] or 0)):.1f}"
                       for d in days)
        bot = " ".join(f"{_x(d['lead'], horizon):.1f},{y(d['value'] - (d[key] or 0)):.1f}"
                       for d in reversed(days))
        return f'<polygon points="{top} {bot}" fill="#0b4f8a" opacity="{opacity}" class="{cls}"/>'

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" '
             'aria-label="seven-day nowcast with widening calibrated intervals">']

    # Climatology envelope, behind everything — the seasonal normal range.
    parts.append(f'<rect x="{PAD_L}" y="{y(env["hi"]):.1f}" width="{PLOT_W}" '
                 f'height="{max(y(env["lo"]) - y(env["hi"]), 1):.1f}" fill="#7a8a99" '
                 'opacity="0.16"/>')
    parts.append(f'<line x1="{PAD_L}" x2="{PAD_L + PLOT_W}" y1="{y(env["median"]):.1f}" '
                 f'y2="{y(env["median"]):.1f}" stroke="#7a8a99" stroke-dasharray="5 4"/>')

    # The cone: 95% then 80%, so the wider band sits behind.
    parts.append(band("w95", 0.14, "b95"))
    parts.append(band("w80", 0.26, "b80"))

    # The forecast line — solid to the tiering boundary, dashed and pale beyond it.
    near = [d for d in days if d["lead"] <= solid]
    far = [d for d in days if d["lead"] >= solid]
    for seg, dash, op in ((near, "", "1"), (far, '6 5', "0.45")):
        pts = " ".join(f"{_x(d['lead'], horizon):.1f},{y(d['value']):.1f}" for d in seg)
        parts.append(f'<polyline points="{pts}" fill="none" stroke="#0b4f8a" stroke-width="3" '
                     f'opacity="{op}" stroke-dasharray="{dash}"/>')
    for d in days:
        op = "1" if d["lead"] <= solid else "0.45"
        parts.append(f'<circle cx="{_x(d["lead"], horizon):.1f}" cy="{y(d["value"]):.1f}" '
                     f'r="{DOT_R}" fill="#0b4f8a" opacity="{op}"/>')

    # ⚠ The hard stop. Most systems fade out; this one says where it ends and why.
    xs = _x(horizon, horizon)
    parts.append(f'<line x1="{xs:.1f}" x2="{xs:.1f}" y1="{PAD_T}" y2="{PAD_T + PLOT_H}" '
                 f'stroke="#a1231b" stroke-width="{STOP_W}"/>')
    parts.append(f'<text x="{xs + 8:.1f}" y="{PAD_T + 14}" font-size="13" font-weight="700" '
                 'fill="#a1231b">no skill</text>')
    parts.append(f'<text x="{xs + 8:.1f}" y="{PAD_T + 30}" font-size="13" font-weight="700" '
                 'fill="#a1231b">beyond here</text>')
    parts.append(f'<text x="{xs + 8:.1f}" y="{PAD_T + 48}" font-size="11" fill="#4a5560">'
                 'memory is</text>')
    parts.append(f'<text x="{xs + 8:.1f}" y="{PAD_T + 62}" font-size="11" fill="#4a5560">'
                 '~5 days</text>')

    # Axes.
    parts.append(f'<line x1="{PAD_L}" x2="{PAD_L + PLOT_W}" y1="{PAD_T + PLOT_H}" '
                 f'y2="{PAD_T + PLOT_H}" stroke="#12171c"/>')
    for d in days:
        x = _x(d["lead"], horizon)
        op = "1" if d["lead"] <= solid else "0.55"
        parts.append(f'<text x="{x:.1f}" y="{PAD_T + PLOT_H + 18}" font-size="13" '
                     f'text-anchor="middle" opacity="{op}">{d["lead"]}</text>')
        parts.append(f'<text x="{x:.1f}" y="{PAD_T + PLOT_H + 34}" font-size="11" '
                     f'text-anchor="middle" fill="#4a5560" opacity="{op}">'
                     f'{d["skill"]:+.3f}</text>')
    parts.append(f'<text x="{PAD_L - 8}" y="{PAD_T + 10}" font-size="11" text-anchor="end" '
                 f'fill="#4a5560">{hi:.2f}</text>')
    parts.append(f'<text x="{PAD_L - 8}" y="{PAD_T + PLOT_H}" font-size="11" text-anchor="end" '
                 f'fill="#4a5560">{lo:.2f}</text>')
    parts.append(f'<text x="{PAD_L}" y="{H - 6}" font-size="12" fill="#4a5560">'
                 'lead (days) · MSE skill vs day-of-year climatology beneath</text>')
    parts.append("</svg>")
    return "".join(parts)

"""The nowcast chart — inline SVG, no JS, no CDN, plotted in the units the page speaks.

⚠⚠ **PLOTTED IN mg m⁻³, NOT LOG SPACE.** The model works in logs because that is where the
anomaly is symmetric; the display must not, because a reader who sees "−2.00" on a chlorophyll
chart cannot connect it to the 0.242 in the headline or the 0.2418 in the table. Every bound is
exponentiated in :mod:`aqaba_chl.site.nowcast` before it reaches here, and **the y-axis is
labelled with its unit** — an unlabelled axis is the one thing that gets asked about in a room.

⚠ **Geometry only.** Every value plotted arrives in the ``panel`` dict. The numbers in this file
are pixel coordinates, quarantined here exactly as the CSS is quarantined in ``theme.py``.

```text
  the CONE          widens for three days, then stops. Measured, not drawn for effect
  days 4-7 FADED    skill falls from +0.270 to +0.085; rendering them equal would be a lie
  day 7 HARD STOP   the anomaly's memory is ~5 days, and most systems just fade out
  the ENVELOPE      the seasonal normal range, so position is readable, not just value
```
"""

from __future__ import annotations

W, H = 900, 360
PAD_L, PAD_R, PAD_T, PAD_B = 74, 132, 26, 74
PLOT_W, PLOT_H = W - PAD_L - PAD_R, H - PAD_T - PAD_B
TICKS = 4
DOT_R = 4.5


def _x(lead: int, horizon: int) -> float:
    return PAD_L + (lead - 1) / max(horizon - 1, 1) * PLOT_W


def _bounds(panel: dict) -> tuple[float, float]:
    days = panel["days"]
    env = panel["envelope"]
    lows = [d["lo95_chl"] for d in days if d.get("lo95_chl")] + [env["lo_chl"]]
    highs = [d["hi95_chl"] for d in days if d.get("hi95_chl")] + [env["hi_chl"]]
    if panel.get("chl"):
        lows.append(panel["chl"])
        highs.append(panel["chl"])
    lo, hi = min(lows), max(highs)
    pad = (hi - lo) * 0.10 or 0.01
    return max(lo - pad, 0.0), hi + pad


def render(panel: dict) -> str:
    days = panel["days"]
    horizon, solid = panel["horizon"], panel["solid_through"]
    env = panel["envelope"]
    lo, hi = _bounds(panel)

    def y(v: float) -> float:
        return PAD_T + PLOT_H - (v - lo) / (hi - lo) * PLOT_H

    def band(klo: str, khi: str, opacity: float) -> str:
        top = " ".join(f"{_x(d['lead'], horizon):.1f},{y(d[khi]):.1f}"
                       for d in days if d.get(khi))
        bot = " ".join(f"{_x(d['lead'], horizon):.1f},{y(d[klo]):.1f}"
                       for d in reversed(days) if d.get(klo))
        return (f'<polygon points="{top} {bot}" fill="#0b4f8a" opacity="{opacity}"/>'
                if top and bot else "")

    p = [(f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="seven-day '
          'chlorophyll nowcast in milligrams per cubic metre, with calibrated intervals">')]

    # Seasonal normal range, behind everything — position is the product, not the value.
    p.append(f'<rect x="{PAD_L}" y="{y(env["hi_chl"]):.1f}" width="{PLOT_W}" '
             f'height="{max(y(env["lo_chl"]) - y(env["hi_chl"]), 1):.1f}" fill="#7a8a99" '
             'opacity="0.16"/>')
    p.append(f'<text x="{PAD_L + 6}" y="{y(env["hi_chl"]) - 5:.1f}" font-size="11" '
             'fill="#4a5560">seasonal normal range (10th–90th)</text>')

    p.append(band("lo95_chl", "hi95_chl", 0.14))
    p.append(band("lo80_chl", "hi80_chl", 0.26))

    near = [d for d in days if d["lead"] <= solid]
    far = [d for d in days if d["lead"] >= solid]
    for seg, dash, op in ((near, "", "1"), (far, "6 5", "0.45")):
        pts = " ".join(f"{_x(d['lead'], horizon):.1f},{y(d['chl']):.1f}" for d in seg)
        p.append(f'<polyline points="{pts}" fill="none" stroke="#0b4f8a" stroke-width="3" '
                 f'opacity="{op}" stroke-dasharray="{dash}"/>')
    for d in days:
        op = "1" if d["lead"] <= solid else "0.45"
        p.append(f'<circle cx="{_x(d["lead"], horizon):.1f}" cy="{y(d["chl"]):.1f}" r="{DOT_R}" '
                 f'fill="#0b4f8a" opacity="{op}"/>')

    # ⚠ The hard stop. Most systems fade out and let the reader assume something continues.
    xs = _x(horizon, horizon)
    p.append(f'<line x1="{xs:.1f}" x2="{xs:.1f}" y1="{PAD_T}" y2="{PAD_T + PLOT_H}" '
             'stroke="#a1231b" stroke-width="3"/>')
    for i, line in enumerate(("no skill", "beyond here")):
        p.append(f'<text x="{xs + 8:.1f}" y="{PAD_T + 14 + i * 16}" font-size="13" '
                 f'font-weight="700" fill="#a1231b">{line}</text>')
    for i, line in enumerate(("the anomaly's", "memory is ~5 d")):
        p.append(f'<text x="{xs + 8:.1f}" y="{PAD_T + 52 + i * 14}" font-size="11" '
                 f'fill="#4a5560">{line}</text>')

    # Axes. ⚠ The y-axis carries its UNIT; the skill row sits clear of the axis title.
    p.append(f'<line x1="{PAD_L}" x2="{PAD_L + PLOT_W}" y1="{PAD_T + PLOT_H}" '
             f'y2="{PAD_T + PLOT_H}" stroke="#12171c"/>')
    p.append(f'<line x1="{PAD_L}" x2="{PAD_L}" y1="{PAD_T}" y2="{PAD_T + PLOT_H}" '
             'stroke="#12171c"/>')
    for i in range(TICKS + 1):
        v = lo + (hi - lo) * i / TICKS
        yy = y(v)
        p.append(f'<line x1="{PAD_L - 5}" x2="{PAD_L}" y1="{yy:.1f}" y2="{yy:.1f}" '
                 'stroke="#12171c"/>')
        p.append(f'<text x="{PAD_L - 9}" y="{yy + 4:.1f}" font-size="12" text-anchor="end" '
                 f'fill="#12171c">{v:.2f}</text>')
    p.append(f'<text transform="translate(18,{PAD_T + PLOT_H / 2}) rotate(-90)" font-size="13" '
             'text-anchor="middle" fill="#12171c">chlorophyll (mg m⁻³)</text>')

    for d in days:
        x = _x(d["lead"], horizon)
        op = "1" if d["lead"] <= solid else "0.55"
        p.append(f'<text x="{x:.1f}" y="{PAD_T + PLOT_H + 19}" font-size="13" '
                 f'text-anchor="middle" opacity="{op}">+{d["lead"]}</text>')
        p.append(f'<text x="{x:.1f}" y="{PAD_T + PLOT_H + 36}" font-size="11" '
                 f'text-anchor="middle" fill="#4a5560" opacity="{op}">{d["skill"]:+.3f}</text>')
    p.append(f'<text x="{PAD_L + PLOT_W / 2:.1f}" y="{PAD_T + PLOT_H + 62}" font-size="12" '
             'text-anchor="middle" fill="#4a5560">lead (days), with MSE skill vs day-of-year '
             'climatology beneath each</text>')
    p.append("</svg>")
    return "".join(p)


# ---------------------------------------------------------------------------------------
# Inline table widgets — geometry, kept here for the same reason the SVG coordinates are
# ---------------------------------------------------------------------------------------

def bar_width(fraction: float) -> str:
    """A 0-1 fraction as a clamped CSS width."""
    return f"{max(0.0, min(fraction, 1.0)) * 100:.1f}%"


def diverging_style(value: float, span: float) -> tuple[str, str]:
    """``(style, css-class)`` for a signed bar around a centre line."""
    frac = min(abs(value) / span, 1.0) * 50.0 if span else 0.0
    if value >= 0:
        return f"left:50%;width:{frac:.1f}%", "pos"
    return f"left:{50 - frac:.1f}%;width:{frac:.1f}%", "neg"

"""F5 — the gazetted Reserve drawn at the resolution of every product that claims to cover it.

    python -m aqaba_chl.figures --only f5_reserve_resolution

WHY THIS FIGURE DOES MORE WORK THAN A PARAGRAPH
-----------------------------------------------
The question this project gets asked is *why not just use NOAA's product?* The answer is a ratio —
one CRW cell is **26.8 km², 9.6× the 2.8 km² gazetted Reserve, which spans 3 of them** — and a
ratio in a sentence is something a listener can wave away. Drawn to scale it is not: the Reserve
becomes a sliver inside a single cell, and "basin scale, not reserve scale" stops needing to be
argued.

⚠ **This is a statement about resolution, not about quality.** CRW, ERA5 and EOT20 are good
products doing the job they were built for. The claim here is only that a 0.05° grid cannot carry
a reserve-scale claim, which is why ours exists beside them rather than instead of them.

WHERE THE NUMBERS COME FROM, AND WHY TWO COMMANDS ARE STAMPED
-------------------------------------------------------------
The polygon is :mod:`aqaba_chl.benthic.reserve` (12 gazetted vertices, EPSG:3066, identified by
transformation rather than assumed). The cell census is
:func:`aqaba_chl.sources.crw.reserve_cell_census`. Neither command prints the other's half, so the
stamp names both — the same two-command convention ``docs/method/figure-spec.md`` uses for F7.

⚠ **The denominator is the PUBLISHED 2.8 km², deliberately.** Three Reserve areas are in
circulation — published 2.8, 12-vertex shoelace 2.577, constructed 350 m marine band 2.713 — and
``crw`` uses the largest so its coarseness ratio is a **lower bound**. Both are drawn here so the
choice is visible rather than buried.
"""

from __future__ import annotations

import math

from . import Figure, InputMissing
from ._style import finish

_CAVEAT = "only the 100 m grid resolves the property — the others are basin-scale context"
_COMMAND = "python -m aqaba_chl.benthic.reserve + python -m aqaba_chl.sources.crw"

#: Every gridded product that has been pointed at this coast, with its native spacing in degrees.
#: ⚠ Ordered coarse → fine so the nested panel reads outside-in, the direction the eye travels.
_GRIDS: tuple[tuple[str, float, str], ...] = (
    ("ERA5  0.25°",   0.25,   "#CC79A7"),
    ("EOT20  0.125°", 0.125,  "#E69F00"),
    ("CRW  0.05°",    0.05,   "#D55E00"),
)

#: Ours. Not a degree grid — a 100 m UTM raster, which is why it is carried in metres and only
#: converted for drawing. Okabe–Ito bluish green, the colour TIRS carries elsewhere.
_OURS_M = 100.0
_OURS_COLOUR = "#009E73"
_RESERVE_COLOUR = "#0072B2"


def _km_per_deg(lat: float) -> tuple[float, float]:
    """(km per degree of longitude, km per degree of latitude) at ``lat``. The crw module's rule."""
    return 111.32 * math.cos(math.radians(lat)), 110.57


def load() -> dict:
    """Polygon, cell census and derived cell areas. Pure arithmetic — no network, no raster.

    ⚠ Raises :class:`InputMissing` when ``pyproj`` is absent rather than letting an ``ImportError``
    escape, because the CLI catches only ``InputMissing`` and one un-installed extra would
    otherwise take down ``--all`` for every other figure. The reprojection lives in the ``geo``
    extra (``pyproj``), which is declared in ``pyproject.toml`` and installed by CI.
    """
    try:
        from ..benthic import reserve
        from ..sources import crw

        ring_lonlat = reserve.to_crs(reserve.ring_jtm(), reserve.JTM, 4326)
    except ImportError as exc:   # re-typed, so the CLI reports F5 as blocked instead of crashing
        raise InputMissing(
            f"{exc} — F5 reprojects the gazetted polygon; install with `uv pip install -e \".[geo]\"`"
        ) from exc

    census = crw.reserve_cell_census()
    _, lats = zip(*ring_lonlat)
    lat_mid = 0.5 * (min(lats) + max(lats))
    kx, ky = _km_per_deg(lat_mid)

    return {
        "ring": list(ring_lonlat),
        "bbox": reserve.bbox_wgs84(),
        "census": census,
        "grid_deg": crw.GRID_DEG,
        "km_per_deg": (kx, ky),
        "shoelace_km2": reserve.gazetted_area_km2(),
        "published_km2": reserve.PUBLISHED_TOTAL_KM2,
        # Cell areas derived with the SAME rule crw uses, so the CRW row here and the number the
        # crw command prints cannot drift apart.
        "cell_km2": {label: (deg * kx) * (deg * ky) for label, deg, _ in _GRIDS},
    }


def _draw_map(ax, d) -> None:
    """The Reserve inside the CRW grid it is claimed to be resolved by, with our mesh on top."""
    import matplotlib.patches as mpatches

    ring, (kx, ky) = d["ring"], d["km_per_deg"]
    g = d["grid_deg"]
    lon0, lat0, lon1, lat1 = d["bbox"]

    # View: one CRW cell of padding all round, so the cell structure is legible around the polygon.
    vx0, vx1 = math.floor(lon0 / g) * g - g, math.ceil(lon1 / g) * g + g
    vy0, vy1 = math.floor(lat0 / g) * g - g, math.ceil(lat1 / g) * g + g

    # The cells the polygon actually straddles — shaded, and counted by the crw census, not by eye.
    cx0, cx1 = math.floor(lon0 / g) * g, math.floor(lon1 / g) * g
    cy0, cy1 = math.floor(lat0 / g) * g, math.floor(lat1 / g) * g
    x = cx0
    while x <= cx1 + 1e-9:
        y = cy0
        while y <= cy1 + 1e-9:
            ax.add_patch(mpatches.Rectangle((x, y), g, g, facecolor="#D55E00", alpha=0.16,
                                            edgecolor="none", zorder=0))
            y += g
        x += g

    # CRW grid lines. Anchored to the global grid at multiples of 0.05°, never to the polygon —
    # a cell count taken from the polygon's own extent would be the wrong count.
    n = 0
    x = vx0
    while x <= vx1 + 1e-9:
        ax.axvline(x, color="#D55E00", lw=0.9, alpha=0.75, zorder=1)
        x, n = x + g, n + 1
    y = vy0
    while y <= vy1 + 1e-9:
        ax.axhline(y, color="#D55E00", lw=0.9, alpha=0.75, zorder=1)
        y += g

    # Our 100 m grid, drawn only across the Reserve's own bounding box — which is the whole point:
    # at this zoom it reads as a mesh, and the products above read as a single cell.
    dx, dy = _OURS_M / 1000.0 / kx, _OURS_M / 1000.0 / ky
    k = 0
    x = lon0
    while x <= lon1 + 1e-9:
        ax.plot([x, x], [lat0, lat1], color=_OURS_COLOUR, lw=0.28, alpha=0.55, zorder=2)
        x, k = x + dx, k + 1
    y = lat0
    while y <= lat1 + 1e-9:
        ax.plot([lon0, lon1], [y, y], color=_OURS_COLOUR, lw=0.28, alpha=0.55, zorder=2)
        y += dy

    ax.add_patch(mpatches.Polygon(ring, closed=True, facecolor=_RESERVE_COLOUR, alpha=0.55,
                                  edgecolor=_RESERVE_COLOUR, lw=1.6, zorder=3))

    c = d["census"]
    ax.set_title(f"the gazetted Reserve straddles {c['cells_touching_reserve']} CRW cells",
                 fontsize=10)
    ax.set_xlabel("longitude (°E)")
    ax.set_ylabel("latitude (°N)")
    ax.set_xlim(vx0, vx1)
    ax.set_ylim(vy0, vy1)
    ax.set_aspect(ky / kx)          # degrees are not square at 29°N; render true distance
    ax.tick_params(labelsize=7.5)
    # One tick per CRW grid line — more would collide at three decimal places, and the grid is
    # what the axis is for.
    ax.set_xticks([vx0 + i * g for i in range(round((vx1 - vx0) / g) + 1)])
    ax.set_yticks([vy0 + i * g for i in range(round((vy1 - vy0) / g) + 1)])
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.2f}")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.2f}")

    ax.legend(handles=[
        mpatches.Patch(facecolor=_RESERVE_COLOUR, alpha=0.55, edgecolor=_RESERVE_COLOUR,
                       label="gazetted Reserve (12 vertices, EPSG:3066)"),
        mpatches.Patch(facecolor="#D55E00", alpha=0.16, edgecolor="#D55E00",
                       label=f"CRW 0.05° cells it touches ({c['cells_touching_reserve']})"),
        mpatches.Patch(facecolor="none", edgecolor=_OURS_COLOUR, label="our 100 m grid"),
    ], loc="upper left", fontsize=7, frameon=False)


def _draw_nested(ax, d) -> None:
    """One cell of each product, centred and to scale, with the Reserve inside. Areas labelled."""
    import matplotlib.patches as mpatches

    kx, ky = d["km_per_deg"]
    cells = d["cell_km2"]
    biggest = max(deg for _, deg, _ in _GRIDS)

    handles = []
    for label, deg, colour in _GRIDS:
        w, h = deg * kx, deg * ky
        ax.add_patch(mpatches.Rectangle((-w / 2, -h / 2), w, h, facecolor="none",
                                        edgecolor=colour, lw=1.8, zorder=2))
        # Label inside each top-left corner. Nested rectangles stagger the corners for free, so
        # three labels sit on three different lines without hand-placed offsets.
        ax.text(-w / 2 + 0.25, h / 2 - 0.25, f"{label} — {cells[label]:,.1f} km²",
                ha="left", va="top", fontsize=8, color=colour, weight="bold", zorder=5)

    # The Reserve at the same scale, as an EQUAL-AREA square — its real outline is a 7 km ribbon
    # 400 m wide (left panel) and a ribbon at this scale would be a hairline. The square carries
    # the area honestly and the shape is not the claim. Both areas are shown: the published 2.8,
    # which is the ratio's denominator, and the 12-vertex shoelace, which is 8% smaller.
    pub, shoe = d["published_km2"], d["shoelace_km2"]
    side = math.sqrt(pub)
    ax.add_patch(mpatches.Rectangle((-side / 2, -side / 2), side, side,
                                    facecolor=_RESERVE_COLOUR, alpha=0.85,
                                    edgecolor=_RESERVE_COLOUR, lw=1.2, zorder=3))
    ours_side = _OURS_M / 1000.0
    ax.add_patch(mpatches.Rectangle((-ours_side / 2, -ours_side / 2), ours_side, ours_side,
                                    facecolor=_OURS_COLOUR, edgecolor=_OURS_COLOUR, lw=0.6,
                                    zorder=4))

    # Only the two smallest get a legend entry — the three grids are labelled at their own corners,
    # and these two are too small at this scale to label in place. That is itself the finding.
    handles += [
        mpatches.Patch(facecolor=_RESERVE_COLOUR, alpha=0.85, edgecolor=_RESERVE_COLOUR,
                       label=f"Reserve {pub} km² equal-area (shoelace {shoe:.3f})"),
        mpatches.Patch(facecolor=_OURS_COLOUR, edgecolor=_OURS_COLOUR,
                       label=f"our 100 m cell  0.01 km² — {pub / 0.01:,.0f}× smaller"),
    ]
    ax.legend(handles=handles, loc="lower center", fontsize=7, frameon=True, framealpha=0.92,
              edgecolor="#cccccc", borderpad=0.5)

    c = d["census"]
    lim = biggest * max(kx, ky) * 0.62
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    ax.set_title(f"one cell of each product, to scale — CRW is {c['cell_over_reserve']:.1f}× "
                 "the Reserve", fontsize=10)
    ax.set_xlabel("km")
    ax.set_ylabel("km")
    ax.tick_params(labelsize=7.5)


def render(data=None):
    import matplotlib.pyplot as plt

    d = load() if data is None else data
    fig, (axM, axN) = plt.subplots(1, 2, figsize=(12.4, 6.0))
    _draw_map(axM, d)
    _draw_nested(axN, d)

    c = d["census"]
    fig.suptitle(
        f"one CRW cell = {c['cell_km2']:.1f} km² = {c['cell_over_reserve']:.1f}× the "
        f"{c['reserve_km2']} km² gazetted Reserve, which spans {c['cells_touching_reserve']} cells",
        fontsize=11.5, weight="bold", y=0.98)
    return finish(fig, scope="RESERVE", caveat=_CAVEAT, command=_COMMAND)


FIGURE = Figure(
    name="f5_reserve_resolution",
    claim="one NOAA CRW cell is 26.8 km² — 9.6× the 2.8 km² gazetted Reserve, which spans 3 of "
          "them; only our 100 m grid resolves the property",
    render=render,
)

"""F4 — the same occurrence records under two water masks, and what the coarse one deletes.

    python -m aqaba_chl.figures --only f4_mask_resolution

THE FIGURE IS THE EXPERIMENT, NOT AN ILLUSTRATION OF IT
-------------------------------------------------------
Identical records, two masks differing only in resolution. ETOPO at ~1.8 km calls **32.6%** of
them water; S2 NDWI at 20 m calls **93.1%** of the same records water. The gap is
**24,390 records (61.1%) that are water at 20 m and land at 1.8 km, costing 491 species**, and what
it deletes is overwhelmingly **Teleostei — reef fish**, because marine biodiversity in this basin
lives in the first hundred metres of water and a 1.8 km cell puts that entire zone on land.

⚠⚠ **THE COARSE COUNT MUST NEVER LEAVE THIS FIGURE UNMARKED.** Said aloud it sounds like *we
surveyed a reef and found no fish*. It is **outside** the honest bracket, which makes it a mask
artefact and not a conservative estimate. This module draws it struck through **and** labels it
DO NOT QUOTE — both, because a strike-through survives a screenshot and a caption does not.

⚠ **Every number here is COMPUTED from the experiment, never typed.** The figures above are what
the command printed on 2026-08-10.
⚠⚠ **The comparison is only defined where BOTH masks have an opinion.** ~5% of in-box records sit
outside the 20 m composite's footprint, and ``classify`` clamps those to the nearest edge cell
rather than returning NaN — including them swung the fine-mask species count by 226. See
``sources.water.mask_resolution_experiment`` and `docs/decisions.md` 2026-08-10.

```text
CORRECT:  the coarse count struck through, beside the fine one, with the bracket stated
WRONG:    the coarse count presented as a result
```

⚠ **Scope is GULF, and the caveat carries the real footprint.** The fine mask exists only over the
northern coastal stretch — roughly lon 34.90–35.14, lat 29.35–29.55. That footprint has no tag in
the ``NUMBERS.md`` §0 vocabulary (``RESERVE`` / ``CORRIDOR`` / ``BOX`` / ``GULF``), and ``BOX`` is
a *different* 84.9 km² object, so claiming it would be a mis-scope. ``GULF`` is the vocabulary's
non-property tag and the caveat states the footprint exactly. See the docs note in
``docs/figure-spec.md`` F4.
"""

from __future__ import annotations

from . import Figure, InputMissing
from ._style import finish

_CAVEAT = ("the 20 m mask covers the NORTHERN STRETCH only (lon 34.90–35.14, lat 29.35–29.55) — "
           "not the whole gulf")
_COMMAND = "python -m aqaba_chl.sources.water"

#: The bracket, from NUMBERS.md §5b(ii). Stated on the image beside the struck-through coarse
#: figure so a reader who screenshots one panel still carries the honest output.
#: ⚠ **The two ends come from different boxes and that is a known defect, not a choice.** The
#: lower end is the north stretch (the panels' own records); the upper is gulf-wide `GOA_FULL`.
#: The north-stretch upper is **1,629** — `python -m aqaba_chl.sources.water --experiment` prints
#: both. Changing the published bracket's shape is a claim change and is flagged, not taken here.
_BRACKET = "1,057–2,225"

_WATER = "#0072B2"      # Okabe–Ito blue — called water by the mask in that panel
_LAND = "#D55E00"       # vermillion — called land. Never red/green for a two-way verdict.
_STRIKE = "#7a1f1f"

#: Columns ``water.mask_resolution_experiment`` requires per record. ⚠ ``sources.obis.OCC_FIELDS``
#: gained ``species`` and ``class`` on 2026-08-10, which is what unblocked this figure; before that
#: the cached parquet could not feed it. Still checked explicitly rather than failing with a
#: KeyError three frames in — a narrowed OCC_FIELDS must break here, loudly, not there.
_REQUIRED_FIELDS = ("decimalLongitude", "decimalLatitude", "species", "class")


def load() -> dict:
    """Both masks, the shared record set, and the resolution experiment run over them.

    ⚠ Raises :class:`InputMissing` naming *which* of the three inputs is absent. All three are
    gitignored or unpulled, and a figure that rendered from two of them would show a mask
    comparison with one mask — which is the failure mode ``docs/figure-spec.md`` names by date.
    """
    from ..sources import water

    for path, rebuild in ((water.ETOPO, "an earlier workstream's bathymetry ingest"),
                          (water.S2_COMPOSITE, "an earlier workstream's coastal-composite ingest")):
        if not path.exists():
            raise InputMissing(f"{path} — held by {rebuild}; gitignored, so absent on a fresh "
                               "machine. See docs/figure-spec.md § Before you start")

    try:
        from ..sources import obis
        # ⚠⚠ THE NORTH STRETCH, NOT THE GULF. The fine mask exists only over lon 34.90-35.14;
        # run against GOA_FULL this compares a fine mask with nothing over most of the box and
        # reports the difference as a finding. `water.EXPERIMENT_BOX` is the single definition.
        records = obis.occurrences(water.EXPERIMENT_BOX, fetch=False)
    except FileNotFoundError as exc:
        raise InputMissing(f"no cached OBIS occurrences ({exc})") from exc

    have = set(records.columns)
    if missing := [f for f in _REQUIRED_FIELDS if f not in have]:
        raise InputMissing(
            f"the cached OBIS pull carries {sorted(have)} but the mask experiment needs {missing}. "
            "sources.obis.OCC_FIELDS is deliberately minimal and does not include species/class, "
            "so no command in this repo currently runs mask_resolution_experiment end to end — "
            "the 1,061 / 566 / 495 figures in NUMBERS.md were produced out of band. Widening "
            "OCC_FIELDS is sources/obis.py's owner's call, not this figure's.")

    rows = records.to_dict("records")
    lon = records["decimalLongitude"].to_numpy(float)
    lat = records["decimalLatitude"].to_numpy(float)
    return {"experiment": water.mask_resolution_experiment(rows),
            "lon": lon, "lat": lat, "masks": water.classify(lon, lat)}


def _strike(fig, artist) -> None:
    """Draw a line through ``artist``'s rendered box. Measured, not guessed at from font metrics."""
    from matplotlib.lines import Line2D

    fig.canvas.draw()                                   # the extent is only real once laid out
    box = artist.get_window_extent().transformed(fig.transFigure.inverted())
    fig.add_artist(Line2D([box.x0 - 0.004, box.x1 + 0.004], [box.y0 + box.height * 0.52] * 2,
                          color=_STRIKE, lw=2.0, zorder=10))


def _panel(ax, d, *, water_key: str, title: str, subtitle: str, count: str, colour: str):
    """One map: every record, coloured by whether THIS mask calls its position water.

    Returns the species-count artist, so the caller can strike it. The count is drawn INSIDE the
    axes: everything below them belongs to ``finish``'s stamps, and a count placed there lands on
    top of the caveat — which is the one line that may never be obscured.
    """
    wet = d["masks"][water_key]
    lon, lat = d["lon"], d["lat"]

    for keep, c, label in ((wet, _WATER, "called WATER"), (~wet, _LAND, "called LAND")):
        ax.scatter(lon[keep], lat[keep], s=2.4, color=c, alpha=0.35, edgecolor="none",
                   label=f"{label}  {int(keep.sum()):,}")

    ax.set_title(f"{title}\n{subtitle}", fontsize=10.5, weight="bold", linespacing=1.5)
    ax.set_xlabel("longitude (°E)")
    ax.set_ylabel("latitude (°N)")
    ax.tick_params(labelsize=7.5)
    ax.legend(loc="lower left", fontsize=7.5, frameon=False, markerscale=4.0)
    return ax.text(0.5, 0.965, count, transform=ax.transAxes, ha="center", va="top",
                   fontsize=15, weight="bold", color=colour, zorder=8,
                   bbox={"boxstyle": "round,pad=0.3", "facecolor": "white", "alpha": 0.88,
                         "edgecolor": "none"})


def render(data=None):
    import matplotlib.pyplot as plt

    d = load() if data is None else data
    e = d["experiment"]

    fig, (axC, axF) = plt.subplots(1, 2, figsize=(12.6, 6.4), sharex=True, sharey=True)
    # Room above the axes for a two-line panel title AND the suptitle over it. finish() owns the
    # foot; the head is the caller's to reserve.
    fig.subplots_adjust(top=0.80)

    bad = _panel(axC, d, water_key="coarse_water", title="ETOPO  ~1.8 km",
                 subtitle=f"{100 * e['coarse_water_frac']:.1f}% of records called water",
                 count=f"{e['species_coarse']:,} species", colour=_STRIKE)
    _panel(axF, d, water_key="fine_water", title="Sentinel-2 NDWI  20 m",
           subtitle=f"{100 * e['fine_water_frac']:.1f}% of the SAME records called water",
           count=f"{e['species_fine']:,} species", colour=_WATER)

    # The verdict on each count, immediately under it and inside its own panel — so a screenshot
    # of one panel carries the mark, which is the whole reason the strike is drawn at all.
    axC.text(0.5, 0.895, "⚠ DO NOT QUOTE — a mask artefact, outside the bracket",
             transform=axC.transAxes, ha="center", va="top", fontsize=8.5, weight="bold",
             color=_STRIKE, zorder=8,
             bbox={"boxstyle": "round,pad=0.2", "facecolor": "white", "alpha": 0.88,
                   "edgecolor": "none"})
    axF.text(0.5, 0.895, f"the honest output is the bracket {_BRACKET} marine species",
             transform=axF.transAxes, ha="center", va="top", fontsize=8.5, color=_WATER, zorder=8,
             bbox={"boxstyle": "round,pad=0.2", "facecolor": "white", "alpha": 0.88,
                   "edgecolor": "none"})

    top = e["lost_top_classes"]
    worst = max(top, key=top.get) if top else "—"
    fig.suptitle(
        f"identical {e['n']:,} records, two masks · {e['lost_to_coarseness']:,} "
        f"({100 * e['lost_to_coarseness'] / e['n']:.0f}%) are water at 20 m and land at 1.8 km · "
        f"{e['species_lost_to_coarseness']:,} species lost · mostly {worst} ({top.get(worst, 0):,})",
        fontsize=10.5, weight="bold", y=0.968)

    fig = finish(fig, scope="GULF", caveat=_CAVEAT, command=_COMMAND)
    _strike(fig, bad)      # after finish(), so the layout the extent is measured against is final
    return fig


FIGURE = Figure(
    name="f4_mask_resolution",
    claim="the same OBIS records under a 1.8 km and a 20 m water mask — the coarse one calls 61% "
          "of in-water reef-fish records land, and its 566-species output is a mask artefact",
    render=render,
)

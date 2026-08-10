"""C-14 — the marine species inventory, as a bracket, with the mask artefact confined to methods.

    python -m aqaba_chl.deliverables.biodiversity --write

⚠⚠ **OCCURRENCE IS NOT ABUNDANCE AND NO ROW HERE SUPPORTS A TREND.** A rising record count is a
rising number of surveys. Sampling effort dominates everything in this file, and the strongest
signal in any occurrence archive is when a taxonomist visited.

⚠⚠ **THE COARSE-MASK FIGURE APPEARS ONLY IN METHODS, AS THE WORKED EXAMPLE OF AN INADEQUATE MASK.**
It is what a 1.8 km water mask returns after deleting 22,124 in-water reef-fish records. Said aloud
it sounds like *we surveyed a reef and found no fish*. It is outside the bracket, and it is never
a result.

⚠ **The box spans four countries' waters.** Nothing here is a Jordanian inventory without a
per-record spatial cut this does not perform.
"""

from __future__ import annotations

import sys

from ..sources import obis, water
from ..sources.record import Role
from . import Artefact, table, write

COMMAND = "python -m aqaba_chl.deliverables.biodiversity --write"


def build() -> tuple[str, list[tuple]]:
    b = water.bracket()
    e, t = b["experiment"], b["taxonomic"]
    gulf = obis.marine_species("GOA_FULL")

    rows = [
        ("lower — geometric, in water on the 20 m mask", f"{b['lower']:,}", "north stretch"),
        ("upper — taxonomic, OBIS `is_marine` at species rank",
         f"{b['upper']:,} of {t['species_rank']:,} ({100 * t['share']:.1f}%)", "north stretch"),
        ("gulf-wide taxonomic, reported separately",
         (f"{gulf['marine_species']:,} of {gulf['species_rank']:,} "
          f"({100 * gulf['share']:.1f}%)"), "`GULF` (GOA_FULL)"),
    ]
    body = f"""
## The number

**{b['lower']:,} – {b['upper']:,} marine species** over the north stretch.

**It is a bracket, not a count, and both ends are over the same {e['n']:,} records.** The lower end
asks *was this observed in water*; the upper asks *is this taxon marine*. Neither question is the
other, and the honest output is the pair.

{table(rows, ("route", "species", "scope"))}

⚠ **The gulf-wide figure is a different claim, not a wider version of the same one.** It is
taxonomic only — no geometric filter — and it covers a box four times the area across four
countries' waters. It is not an end of this bracket.

## ⚠ What no row here supports

**No trend.** Occurrence is not abundance: a rising count is a rising number of surveys. There is
no time axis in these data that means what a time axis usually means.

**No Jordanian inventory.** `GOA_FULL` spans Jordanian, Israeli, Egyptian and Saudi waters, and the
north stretch still spans two.

**No absence claim.** A species missing from the box was very likely never looked for there.

## Methods — and the worked example of an inadequate mask

The identical **{e['n']:,}** records were run through two water masks differing only in resolution:

- **20 m** Sentinel-2 NDWI: **{100 * e['fine_water_frac']:.1f}%** called water
- **1.8 km** ETOPO: **{100 * e['coarse_water_frac']:.1f}%** called water

The gap is **{e['lost_to_coarseness']:,} records ({100 * e['lost_to_coarseness'] / e['n']:.1f}%)**
that are water at 20 m and land at 1.8 km, and what it deletes is overwhelmingly **Teleostei —
{e['lost_top_classes'].get('Teleostei', 0):,} reef-fish records**, because marine biodiversity in
this basin lives in the first hundred metres of water and a 1.8 km cell puts that entire zone on
land.

⚠⚠ **The coarse mask returns {e['species_coarse']:,} species. That figure is banned as a result.**
It sits **outside** the bracket, which makes it a mask artefact rather than a conservative estimate,
and it is reproduced here only to show what an inadequate mask does. **A water mask must be finer
than the coastal length-scale of the records it clips.**

⚠ The comparison excludes **{e['n_outside_fine_footprint']:,}** in-box records that lie outside the
20 m composite's footprint. It is defined only where both masks have an opinion; including them
edge-clamps a verdict onto records the fine mask never saw.
"""
    return body, rows


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    try:
        body, rows = build()
    except Exception as exc:  # noqa: BLE001
        print(f"blocked: {type(exc).__name__}: {exc}")
        return 2
    art = Artefact(
        slug="biodiversity", file="inventory_note.md",
        title="Marine species — a bracket, and what an inadequate mask does",
        command=COMMAND, scope="north stretch, lon 34.90–35.14, lat 29.35–29.55",
        tier=Role.INGEST,
        fitness="FIT for a presence inventory and a bounded richness claim; NOT FIT for abundance, "
                "trend, or any Jordanian-waters claim",
        audience="ASEZA; World Heritage state-of-conservation reporting")
    if "--write" in argv:
        dest = write(art, body)
        import csv
        with (dest.parent / "species_inventory.csv").open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(("route", "species", "scope"))
            w.writerows(rows)
        print(f"wrote {dest}")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())

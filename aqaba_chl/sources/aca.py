"""Allen Coral Atlas — held, licence UNVERIFIED, and the finding is about the Atlas.

    python -m aqaba_chl.sources.aca

The Atlas is the world's reference shallow-reef habitat map: benthic and geomorphic classes at
5 m, global. This project holds the Aqaba tile and has already published one result from it —
``docs/findings/seagrass-mapping-gap.md``.

⚠⚠ **THE SEAGRASS NUMBER IS A STATEMENT ABOUT THE ATLAS, NOT ABOUT JORDAN'S SEAGRASS.** Over the
Jordanian coast the Atlas's seagrass class is **two polygons totalling 800 m²**, against the one
ecosystem UNESCO rated *Fair*. We did not map seagrass, cannot map seagrass, and hold no field
data with which to try. The finding is that a global reference product has a gap sitting exactly
on Jordan's flagged weakness — and there are three independent reasons to read it as
under-representation rather than as absence, all of them in that document. Saying it any other
way is the single most correctable error available with this source.

⚠⚠ **THE LICENCE IS UNVERIFIED AND THAT IS THE BLOCKING FACT.** The tiles were pulled for an
earlier gate and nobody has read the Atlas's terms. UNVERIFIED is not "probably fine" — in a table
it looks exactly like a licence. **Check it before any republication of a polygon**, including
inside a figure.

⚠ **A snapshot, not a series.** There is no time axis in these files, so there is nothing for
QARTOD to screen and :mod:`aqaba_chl.qc.report` gives the stream a page that says so. What this
product needs instead is a coverage audit, which is the document above.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict

from .. import config
from . import Role, SourceRecord, Status
from ._cli import errored, run

NAME = "Allen Coral Atlas"
URL = "https://allencoralatlas.org"
LICENCE = ("❓ UNVERIFIED — held from an earlier gate and never licence-checked. CHECK BEFORE ANY "
           "REPUBLICATION, including inside a figure")
UNLOCKS = ("a shallow-reef habitat baseline at 5 m · the seagrass coverage finding · geomorphic "
           "zonation for the benthic work")

HELD = config.RAW / "aca"

#: Which held file is which product. The Atlas ships benthic and geomorphic as separate layers
#: with the same geometry schema, and merging their class counts would double-count the reef.
LAYERS = {"benthic": "benthic_data_verbose_*.geojson",
          "geomorphic": "geomorphic_data_verbose_*.geojson"}


def _summarise(path) -> tuple[int, dict[str, tuple[int, float]]]:
    j = json.loads(path.read_text())
    feats = j.get("features") or []
    n, area = defaultdict(int), defaultdict(float)
    for f in feats:
        p = f.get("properties") or {}
        cls = p.get("class_name", "—")
        n[cls] += 1
        area[cls] += float(p.get("area_sqkm") or 0.0)
    return len(feats), {k: (n[k], area[k]) for k in sorted(area, key=lambda k: -area[k])}


def probe(*, refresh: bool = False) -> SourceRecord:
    try:
        found = {name: sorted(HELD.glob(pat)) for name, pat in LAYERS.items()}
    except Exception as exc:  # noqa: BLE001
        return errored(NAME, Role.CONTEXT, URL, LICENCE, "held GeoJSON tiles", UNLOCKS, exc)

    if not any(found.values()):
        return SourceRecord(
            name=NAME, role=Role.CONTEXT, status=Status.BLOCKED, url=URL, licence=LICENCE,
            access="allencoralatlas.org anonymous GeoServer; full access needs an Earth Engine "
                   "account",
            unlocks=UNLOCKS,
            caveats=[f"no tiles held under {HELD} — nothing to report, and coverage is UNKNOWN"],
        )

    detail: dict[str, object] = {}
    total = 0
    seagrass = (0, 0.0)
    for layer, paths in found.items():
        for path in paths:
            n_feat, classes = _summarise(path)
            total += n_feat
            detail[f"{layer} polygons"] = f"{n_feat:,} in {path.name}"
            for cls, (n, a) in classes.items():
                detail[f"  {layer}: {cls}"] = f"{n:,} polygons, {a:.4f} km²"
                if cls == "Seagrass":
                    seagrass = (n, a)

    detail["tile bounds"] = "34.90-35.14 E, 29.355-29.545 N — BOTH coasts, Jordanian and Israeli"

    return SourceRecord(
        name=NAME, role=Role.CONTEXT, status=Status.OK, url=URL, licence=LICENCE,
        access="allencoralatlas.org anonymous GeoServer, held as GeoJSON in data/raw/aca/",
        unlocks=UNLOCKS,
        span=None,              # ⚠ deliberately None: a snapshot has no temporal extent
        n_records=total,
        resolution="5 m benthic and geomorphic classes; a single epoch, not a time series",
        detail=detail,
        caveats=[
            (f"SEAGRASS IS {seagrass[0]} POLYGONS, {seagrass[1] * 1e6:.0f} m² IN THE HELD TILE "
             "(800 m² over the Jordanian coast alone). THIS IS A FINDING ABOUT THE ATLAS, NOT A "
             "MEASUREMENT OF JORDAN'S SEAGRASS — see docs/findings/seagrass-mapping-gap.md, which gives "
             "three independent reasons to read it as under-representation."),
            ("LICENCE UNVERIFIED. Nobody has read the Atlas's terms. In a table that looks like "
             "a licence; it is not one. Check before republishing any polygon."),
            ("A SNAPSHOT, NOT A SERIES. No time axis, so no trend, no change detection and "
             "nothing for the QC layer's value tests to screen."),
            ("The tile spans both coasts. Any Jordanian figure needs a per-polygon spatial cut "
             "that this probe does not perform."),
        ],
    )


if __name__ == "__main__":
    sys.exit(run(probe, __doc__))

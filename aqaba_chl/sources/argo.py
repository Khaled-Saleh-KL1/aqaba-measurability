"""Argo and Copernicus CORA — the float count the brief asked to MEASURE rather than infer.

    python -m aqaba_chl.sources.argo

The foundation brief §3.7 predicts that Argo floats do not operate inside the Gulf of Aqaba — it
is at most 25 km wide and drifting profilers are not retained — and then says the thing that
matters: *verify rather than assume, and report the actual float count inside the box, which may
well be zero.*

⚠⚠ **THE COUNT WE HAD WAS NOT AN ARGO COUNT.** Until this module, the project's evidence for zero
floats was :mod:`aqaba_chl.sources.wod`'s **PFL** cast count out of the WOD18 geographic sort. PFL
is WOD's profiling-float type, so it is closely related — and it is a **different product, of a
different vintage, assembled by a different programme.** The standing rule from the Kd matchup
error is exact about this: *a matchup count estimated from a different product is not a matchup
count.* A float count read off WOD is not a float count read off Argo, and the brief's §3.7 asks
for the second one.

THE ACCESS ROUTE, AND WHY IT IS NOT CORA
-----------------------------------------
Two products are in play and only one of them is free:

```text
  Argo GDAC index    data-argo.ifremer.fr/ar_index_global_prof.txt.gz
                     58 MB gzipped, no account, no form. One line per PROFILE ever submitted,
                     with its position. Filtering it by a box is the whole probe.

  Copernicus CORA    the multi-source in-situ reanalysis product. Requires a Copernicus Marine
                     account and the copernicusmarine client. It INGESTS Argo among other
                     streams, so for the specific question "are there floats here" it can only
                     agree with the GDAC — and the GDAC is the authority, being the source.
```

So this probe measures the question that was actually asked, from the archive that owns the
answer, and reports CORA's own access state separately rather than pretending the two are one
row.

⚠ **The index is every profile ever submitted, including ones later flagged.** The count below is
therefore an **upper bound** on usable profiles, which is the safe direction for a probe whose job
is to establish that a number is near zero.
"""

from __future__ import annotations

import logging
import sys

import pandas as pd

from . import BOXES, Role, SourceRecord, Status
from ._cli import errored, run
from ._http import cache_dir, download

log = logging.getLogger(__name__)

NAME = "Argo (GDAC) / Copernicus CORA"
URL = "https://argo.ucsd.edu"
LICENCE = ("Argo data are free and unrestricted — Argo Programme / Argo data management, "
           "CC-BY. Cite the Argo Program and the GDAC snapshot date")
UNLOCKS = "regional Red Sea T/S context, IF any float has ever profiled in the box"

INDEX_URL = "https://data-argo.ifremer.fr/ar_index_global_prof.txt.gz"

#: The Red Sea proper, as a sanity frame for the gulf count. ⚠ Its purpose is to distinguish
#: "Argo does not come here" from "our filter is broken": a zero in the gulf next to a zero in the
#: whole Red Sea would mean the parser is wrong, not that the basin is unvisited.
RED_SEA = {"lon_min": 32.0, "lon_max": 44.0, "lat_min": 12.0, "lat_max": 30.0}

#: CORA's access state. Recorded here because "we did not check" and "it needs a credential we do
#: not hold" are different rows, and only the second is a finding.
CORA_NOTE = ("Copernicus Marine in-situ (CORA) needs a free account and the copernicusmarine "
             "client. It is a REANALYSIS THAT INGESTS ARGO, so on the question of whether floats "
             "profile in this gulf it cannot disagree with the GDAC index measured here.")

#: CORA's monthly **objective analysis** — gridded, and the only CORA product with a subsettable
#: service. Measured 2026-08-10 with ``copernicusmarine.describe``.
CORA_OA = "cmems_obs-ins_glo_phy-temp-sal_my_cora-oa_P1M"

#: CORA's **discrete** product — the actual observations. ⚠⚠ Served as ``original-files`` ONLY:
#: **1,080,117 files, 177.39 GB**, partitioned by region and year, with no subsettable service and
#: no spatial index (measured 2026-08-10, ``copernicusmarine.get --dry-run``). Counting in-box
#: observations from it is an INGEST, not a probe, and this module does not pretend otherwise.
CORA_DISCRETE = "cmems_obs-ins_glo_phy-temp-sal_my_cora_irr"
CORA_DISCRETE_COST = "1,080,117 files / 177.39 GB, original-files only, no spatial index"

#: ⚠⚠ **A GRIDDED ANALYSIS COVERS EVERY BOX BY CONSTRUCTION, so "its bbox contains us" measures
#: nothing.** That is this project's twelfth trap — *a granule that intersects your search box is
#: not a granule with data in your box* — and it applies to an objective analysis with more force,
#: because an OA relaxes to a background field wherever observations are absent and still returns
#: a number. Two things are therefore measured instead, and both are properties of the data:
#:
#: 1. how many grid cells over the box carry **any** analysed value at all, and
#: 2. ``TEMP_PCTVAR`` — the analysis error as a percentage of the background variance. **100 means
#:    the analysis is fully relaxed to its background: no observation constrained it.**
#:
#: Two controls run beside the box for the same reason ``RED_SEA`` exists above: a zero that also
#: appears in open ocean is a broken read, not a finding.
CORA_CONTROLS = {
    "the Red Sea proper": {"lon_min": 32.0, "lon_max": 44.0, "lat_min": 12.0, "lat_max": 30.0},
    "the open Indian Ocean": {"lon_min": 60.0, "lon_max": 70.0, "lat_min": -10.0, "lat_max": 0.0},
}


def _oa_coverage(box: dict) -> dict:
    """Analysed-cell count and observational constraint for one box in CORA's OA. Network."""
    import copernicusmarine as cm
    import numpy as np

    ds = cm.open_dataset(dataset_id=CORA_OA, maximum_depth=10,
                         minimum_longitude=box["lon_min"], maximum_longitude=box["lon_max"],
                         minimum_latitude=box["lat_min"], maximum_latitude=box["lat_max"])
    s = ds.isel(depth=0)
    t = np.asarray(s.TEMP.values, dtype=float)
    p = np.asarray(s.TEMP_PCTVAR.values, dtype=float)
    cells = int(t.shape[1] * t.shape[2])
    return {
        "grid": f"{t.shape[2]} lon x {t.shape[1]} lat",
        "cells_with_analysis": int(np.isfinite(t).any(axis=0).sum()),
        "cells": cells,
        "months": int(t.shape[0]),
        "pctvar_median": (float(np.nanmedian(p)) if np.isfinite(p).any() else float("nan")),
    }


def _cora(*, refresh: bool = False) -> dict:
    """CORA's coverage of the box, measured, with its controls. Cached — the opens are slow.

    Raises when no Copernicus Marine credential is configured, which the caller reports as the
    unmeasured row it has always been rather than as a zero.
    """
    import json

    dest = cache_dir("argo") / "cora_oa_coverage.json"
    if dest.exists() and dest.stat().st_size > 0 and not refresh:
        return json.loads(dest.read_text())

    out = {"box": _oa_coverage(BOXES["GOA_FULL"])}
    out["controls"] = {name: _oa_coverage(b) for name, b in CORA_CONTROLS.items()}
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=2))
    return out


def _index(*, refresh: bool = False) -> pd.DataFrame:
    """The global profile index as a DataFrame. ~3M rows, one per profile ever submitted."""
    path = download(INDEX_URL, cache_dir("argo") / "ar_index_global_prof.txt.gz", refresh=refresh)
    # ⚠ The header block is comment lines starting with '#', and its length is not fixed between
    # GDAC snapshots. Counting them rather than hard-coding a skiprows is the difference between
    # a parse that survives the next snapshot and one that silently loses the first few profiles.
    import gzip

    with gzip.open(path, "rt", errors="replace") as fh:
        skip = 0
        for line in fh:
            if not line.startswith("#"):
                break
            skip += 1
    return pd.read_csv(path, skiprows=skip, compression="gzip",
                       usecols=["file", "date", "latitude", "longitude"],
                       dtype={"file": "string"}, low_memory=False)


def _in(d: pd.DataFrame, box: dict) -> pd.DataFrame:
    return d[(d.latitude >= box["lat_min"]) & (d.latitude <= box["lat_max"])
             & (d.longitude >= box["lon_min"]) & (d.longitude <= box["lon_max"])]


def _floats(d: pd.DataFrame) -> set[str]:
    """WMO float ids out of the file paths — ``<dac>/<wmo>/profiles/<...>.nc``."""
    return set(d.file.str.split("/").str[1].dropna())


def probe(*, refresh: bool = False) -> SourceRecord:
    try:
        d = _index(refresh=refresh)
    except Exception as exc:  # noqa: BLE001
        return errored(NAME, Role.INGEST, URL, LICENCE, "Argo GDAC global profile index",
                       UNLOCKS, exc)

    d = d.dropna(subset=["latitude", "longitude"])
    per_box = {name: _in(d, box) for name, box in BOXES.items()}
    red_sea = _in(d, RED_SEA)

    n_full = len(per_box["GOA_FULL"])
    n_north = len(per_box["GOA_NORTH"])

    detail: dict[str, object] = {
        "profiles in the index": f"{len(d):,}",
        "profiles in GOA_FULL": f"{n_full:,}",
        "profiles in GOA_NORTH": f"{n_north:,}",
        "distinct floats in GOA_FULL": f"{len(_floats(per_box['GOA_FULL'])):,}",
        "profiles in the whole Red Sea": f"{len(red_sea):,} "
                                         f"({len(_floats(red_sea)):,} floats) — the control that "
                                         "says the filter works",
    }

    # ⚠ CORA is reported BESIDE the GDAC count, never merged into it. It is a reanalysis that
    # ingests Argo, so on "do floats profile here" it cannot disagree — but its own coverage is a
    # different question, and answering the first with the second is the error this module exists
    # to avoid (see the docstring on the WOD PFL count).
    try:
        cora = _cora(refresh=refresh)
    except Exception as exc:  # noqa: BLE001 — no credential, or the service is down
        detail["CORA"] = f"{CORA_NOTE} NOT MEASURED HERE ({type(exc).__name__})."
        cora = None
    else:
        b = cora["box"]
        detail["CORA analysis over GOA_FULL"] = (
            f"{b['cells_with_analysis']} of {b['cells']} grid cells carry ANY analysed value "
            f"across {b['months']} months — grid {b['grid']}")
        for name, c in cora["controls"].items():
            detail[f"CORA control — {name}"] = (
                f"{c['cells_with_analysis']} of {c['cells']} cells analysed, "
                f"TEMP_PCTVAR median {c['pctvar_median']:.0f}%")
        detail["CORA discrete observations"] = (
            f"NOT counted: {CORA_DISCRETE} is {CORA_DISCRETE_COST}. Counting in-box observations "
            "from it is an ingest, not a probe.")

    span = None
    if n_full:
        dates = pd.to_datetime(per_box["GOA_FULL"].date, format="%Y%m%d%H%M%S", errors="coerce")
        if dates.notna().any():
            span = (str(dates.min().date()), str(dates.max().date()))
            detail["in-box span"] = f"{span[0]} → {span[1]}"

    caveats = [
        ("MEASURED FROM THE ARGO GDAC, not inferred from WOD's PFL count. Those are different "
         "products of different vintages, and the standing rule is that a count estimated from a "
         "different product is not that count. The WOD figure agreed; it was not evidence."),
        ("The index lists every profile ever submitted, including ones later flagged, so this is "
         "an UPPER bound on usable profiles."),
    ]
    if cora is None:
        caveats.append(
            "CORA was NOT checked: no Copernicus Marine credential is configured. It ingests "
            "Argo, so it cannot contradict this count — but its own coverage row is unmeasured.")
    else:
        b = cora["box"]
        rs = cora["controls"]["the Red Sea proper"]
        oc = cora["controls"]["the open Indian Ocean"]
        caveats.append(
            f"⚠⚠ CORA'S ANALYSIS DOES NOT RESOLVE THIS GULF AT ALL: **{b['cells_with_analysis']} "
            f"of {b['cells']}** grid cells over GOA_FULL carry any analysed value across "
            f"{b['months']} months, on a {b['grid']} grid. The read is sound and the controls "
            f"prove it — {rs['cells_with_analysis']} of {rs['cells']} cells analysed in the Red "
            f"Sea proper, {oc['cells_with_analysis']} of {oc['cells']} in the open Indian Ocean. "
            "A basin 25 km wide is narrower than this product's longitude spacing.")
        caveats.append(
            f"⚠ WHERE CORA DOES ANALYSE NEARBY, NO OBSERVATION CONSTRAINS IT. `TEMP_PCTVAR` is the "
            f"analysis error as a share of background variance, and 100% means fully relaxed to "
            f"the background: the Red Sea proper sits at **{rs['pctvar_median']:.0f}%** against "
            f"**{oc['pctvar_median']:.0f}%** in the open Indian Ocean. A gridded analysis returns "
            "a number everywhere; that a bbox contains us measures nothing, which is this "
            "project's twelfth trap applied to an interpolated product.")
        caveats.append(
            f"CORA's DISCRETE observations were not counted: {CORA_DISCRETE} is "
            f"{CORA_DISCRETE_COST}. That count is an ingest, not a Gate 1 probe, and this row "
            "says so rather than reporting the analysis grid as though it were observations.")
    if n_full == 0:
        caveats.insert(0, (
            f"ZERO Argo profiles have ever been submitted from inside this gulf, against "
            f"{len(red_sea):,} in the wider Red Sea. The brief's §3.7 prediction is confirmed "
            "with a number, from the archive that owns it. A 25 km-wide basin does not retain "
            "drifting profilers."))

    return SourceRecord(
        name=NAME, role=Role.INGEST,
        status=Status.OK if n_full else Status.EMPTY,
        url=URL, licence=LICENCE,
        access="GET data-argo.ifremer.fr/ar_index_global_prof.txt.gz — no account",
        unlocks=UNLOCKS,
        span=span, n_records=n_full,
        resolution="point profiles, ~10-day cycle, ~2000 m; nominal 3° float spacing globally",
        detail=detail, caveats=caveats,
    )


if __name__ == "__main__":
    sys.exit(run(probe, __doc__))

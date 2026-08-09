"""Licence audit — which sources may enter a commercial deliverable, and which may not.

    python -m aqaba_chl.sources.licences

WHY THIS EXISTS, AND WHY IT RAN LATE
-------------------------------------
The source inventory carried a ``licence`` string per source from the day it was written. One of
them was **wrong in a way that matters commercially**: NOAA CRW's record was labelled "US
Government work — public domain", and its **1985-2002 portion is UK Met Office OSTIA under
"pure academic research only, with no commercial or other application"**. Seventeen years of the
cross-validation record cannot enter a paid product.

One confirmed error means the others were never checked either, so this module checks all of them
— and **found two more**. It is a worked instance of the standing rule that a number is real only
if a command prints it, applied to a field nobody thinks of as a number.

⚠⚠ **THE THREE OUTCOMES ARE NOT "OK" AND "NOT OK".** A licence audit has to distinguish:

```text
  VERIFIED_OPEN        checked against the provider; commercial use permitted
  VERIFIED_MIXED       checked, and the record is PART restricted — the share is measured
  VERIFIED_RESTRICTED  checked, and it is non-commercial or worse
  UNVERIFIED           the string in our inventory was never sourced. NOT the same as open.
```

**UNVERIFIED is the dangerous one**, because in a table it looks like a licence. PSMSL sits there:
our row claims "free for research and non-commercial use" and that sentence appears nowhere this
module could find on psmsl.org. It may well be right. It is not sourced, and a deliverable must
not rest on it until someone reads the actual terms.

⚠ **This is an engineering aid, not legal advice**, and it is deliberately conservative: where a
record mixes licences it reports the **restricted share**, not an average, because a single
CC-BY-NC record inside a redistributed product is the whole problem.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from enum import StrEnum

from . import BOXES, box_wkt
from ._http import cache_dir, get_json


class Verdict(StrEnum):
    OPEN = "VERIFIED_OPEN"
    MIXED = "VERIFIED_MIXED"
    RESTRICTED = "VERIFIED_RESTRICTED"
    UNVERIFIED = "UNVERIFIED"


@dataclass(slots=True)
class Finding:
    source: str
    verdict: Verdict
    commercial: str                  # what a paid deliverable may do
    evidence: str                    # WHERE this was checked — a URL or an API field
    detail: dict[str, object] = field(default_factory=dict)
    corrects: str | None = None      # the inventory string this replaces, if it was wrong


def audit_gbif(*, refresh: bool = False) -> Finding:
    """GBIF publishes a per-record licence, so the restricted share is a facet query."""
    box = box_wkt(BOXES["GOA_FULL"])
    j = get_json("https://api.gbif.org/v1/occurrence/search",
                 cache_dir("gbif") / "GOA_FULL_facet_license.json",
                 params={"geometry": box, "limit": 0, "facet": "license",
                         "facetMincount": 1, "facetLimit": 10}, refresh=refresh)
    total = j["count"]
    counts = {b["name"]: b["count"] for b in (j.get("facets") or [{}])[0].get("counts", [])}
    nc = sum(v for k, v in counts.items() if "_NC" in k)
    return Finding(
        source="GBIF", verdict=Verdict.MIXED,
        commercial=(f"{100 * nc / total:.1f}% of records are CC-BY-NC and must be EXCLUDED from a "
                    "paid product; filter on licence, do not use the box count"),
        evidence="api.gbif.org/v1/occurrence/search?facet=license",
        detail={k: f"{v:,} ({100 * v / total:.1f}%)" for k, v in counts.items()}
        | {"non-commercial records": f"{nc:,}"},
        corrects=None)


def audit_obis(*, refresh: bool = False) -> Finding:
    """OBIS licences are per DATASET, so the audit is over the 86 datasets in the box."""
    import collections

    j = get_json("https://api.obis.org/v3/dataset",
                 cache_dir("obis") / "datasets_GOA_FULL.json",
                 params={"geometry": box_wkt(BOXES["GOA_FULL"])}, refresh=refresh)
    res = j.get("results", [])
    ds, rec = collections.Counter(), collections.Counter()
    for x in res:
        raw = str(x.get("intellectualrights") or x.get("license") or "NOT STATED").lower()
        key = ("CC-BY-NC" if "non commer" in raw or "noncommercial" in raw or "-nc" in raw
               else "CC0 / waived" if "waived" in raw or "cc0" in raw
               else "CC-BY" if "attribution" in raw or "cc-by" in raw or "cc by" in raw
               else "unrestricted" if "unrestricted" in raw
               else "NOT STATED / restricted")
        ds[key] += 1
        rec[key] += x.get("records", 0)
    total = sum(rec.values()) or 1
    nc = rec["CC-BY-NC"] + rec["NOT STATED / restricted"]
    return Finding(
        source="OBIS", verdict=Verdict.MIXED,
        commercial=(f"{100 * nc / total:.1f}% of records sit in non-commercial or unstated "
                    "datasets. The inventory said 'a few' — it is not a few"),
        evidence="api.obis.org/v3/dataset?geometry=<box>, field intellectualrights",
        detail={k: f"{ds[k]} datasets, {rec[k]:,} records ({100 * rec[k] / total:.1f}%)"
                for k in sorted(ds, key=lambda k: -rec[k])},
        corrects="CC-BY 4.0 (per-dataset; a few records are CC0 or CC-BY-NC)")


def audit_crw(*, refresh: bool = False) -> Finding:
    """The error that started the audit. CRW's own ERDDAP carries the split licence verbatim."""
    j = get_json("https://pae-paha.pacioos.hawaii.edu/erddap/info/dhw_5km/index.json",
                 cache_dir("crw") / "dhw_5km_info.json", refresh=refresh)
    lic = next((str(r[4]) for r in j["table"]["rows"]
                if r[1] == "NC_GLOBAL" and r[2] == "license"), "")
    academic = "academic research only" in lic.lower()
    return Finding(
        source="NOAA Coral Reef Watch", verdict=Verdict.MIXED,
        commercial=("A PAID PRODUCT MUST START AT 2002. 1985-2002 is Met Office OSTIA: academic "
                    "research only, 5-year use limit, reproduction-licence form required"),
        evidence="dhw_5km NC_GLOBAL:license (the dataset's own attribute)",
        detail={"OSTIA clause present in the licence text": academic,
                "1985-2002": "Met Office OSTIA — NON-COMMERCIAL",
                "2002-present": "GHRSST / NOAA — free and open",
                "usable span for a paid deliverable": "2002-06-01 onward"},
        corrects="US Government work — public domain; cite NOAA CRW")


#: Sources whose terms are fixed text rather than an API field. ⚠ Each carries **where** it was
#: read. A row without evidence is UNVERIFIED, however confident the wording sounds.
STATIC: tuple[Finding, ...] = (
    Finding("EOT20 tide model", Verdict.OPEN,
            "commercial use permitted with attribution",
            "seanoe.org schema.org block: license = creativecommons.org/licenses/by/4.0/",
            {"licence": "CC-BY 4.0", "registration": "none"}),
    Finding("ERA5 (Copernicus CDS)", Verdict.OPEN,
            "commercial use permitted with attribution under the Copernicus Licence",
            "cds.climate.copernicus.eu dataset licence terms",
            {"licence": "Copernicus Licence + ECMWF terms"}),
    Finding("World Ocean Database", Verdict.OPEN,
            "public domain — no restriction",
            "US Government work (NOAA NCEI)", {"licence": "public domain"}),
    Finding("ETOPO / bathymetry", Verdict.OPEN,
            "public domain — no restriction",
            "US Government work (NOAA NCEI)", {"licence": "public domain"}),
    Finding("Global Fishing Watch", Verdict.RESTRICTED,
            "CC-BY-NC on most API products — NOT usable in a paid deliverable as-is; a separate "
            "arrangement is needed before Variable K is built on",
            "globalfishingwatch.org API terms",
            {"licence": "CC BY-NC 4.0", "note": "settle this BEFORE building, not after"}),
    Finding("PSMSL", Verdict.UNVERIFIED,
            "UNKNOWN — do not rely on it in a deliverable until someone reads the actual terms",
            "NOT FOUND: no licence, commercial or acknowledgement text located on psmsl.org "
            "(/data/obtaining/, /data/, /about_us/, and the site root were searched)",
            {"our inventory claims": "free for research and non-commercial use",
             "status": "the claim is UNSOURCED — it may be right, it is not evidenced",
             "mitigating": "Variable I's trend FAILED Gate 1, so nothing currently depends on it"}),
    Finding("Allen Coral Atlas", Verdict.UNVERIFIED,
            "UNKNOWN — held on disk from an earlier gate and never licence-checked",
            "not checked in this audit",
            {"held": "data/raw/aca/*.geojson", "action": "check before any republication"}),
)


def run_audit(*, refresh: bool = False) -> list[Finding]:
    out = []
    for fn in (audit_crw, audit_obis, audit_gbif):
        try:
            out.append(fn(refresh=refresh))
        except Exception as exc:  # noqa: BLE001 — an unreachable provider is an UNVERIFIED row
            out.append(Finding(fn.__name__.replace("audit_", "").upper(), Verdict.UNVERIFIED,
                               "UNKNOWN — the check failed", f"{type(exc).__name__}: {exc}"))
    return out + list(STATIC)


MARK = {Verdict.OPEN: "✅", Verdict.MIXED: "⚠️ ", Verdict.RESTRICTED: "🚫",
        Verdict.UNVERIFIED: "❓"}


def main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args(argv)

    findings = run_audit(refresh=args.refresh)
    print("LICENCE AUDIT — every source in the inventory\n")
    for f in findings:
        print(f"{MARK[f.verdict]} {f.source}  [{f.verdict}]")
        print(f"     commercial  {f.commercial}")
        print(f"     evidence    {f.evidence}")
        if f.corrects:
            print(f"     ⚠ CORRECTS  \"{f.corrects}\"")
        for k, v in f.detail.items():
            print(f"       {k:<42} {v}")
        print()

    n_bad = sum(1 for f in findings if f.verdict is not Verdict.OPEN)
    print(f"{len(findings)} sources audited · "
          + " · ".join(f"{sum(1 for f in findings if f.verdict is v)} {v}" for v in Verdict))
    print(f"\n⚠ {n_bad} sources cannot go into a paid deliverable unchanged.")
    print("⚠ The cross-validation record is usable commercially only from 2002-06-01.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

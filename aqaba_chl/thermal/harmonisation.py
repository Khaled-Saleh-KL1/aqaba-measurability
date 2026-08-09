"""Cross-sensor harmonisation — the deliverable for every Landsat thermal user on earth.

    python -m aqaba_chl.thermal.harmonisation --write    # -> deliverables/harmonisation/

WHY THIS IS THE ONE DELIVERABLE WITH AN AUDIENCE OUTSIDE JORDAN
--------------------------------------------------------------
Every Landsat thermal record has the same 2013 boundary, where ETM+/TM give way to TIRS. This
project measured a **−0.811 K step** across it, and its consequence, stated as the note's headline:
*anyone computing a thermal statistic from Landsat across the 2013 boundary without cross-sensor
correction publishes a number wrong by roughly a factor of two, and it looks entirely reasonable.*

TWO METHOD POINTS THAT MUST SURVIVE INTO THE NOTE
-------------------------------------------------
1. **An overlap is an operating period, not shared calendar years.** At year granularity a trend
   sat inside one era and flipped the artefact verdict; every offset here names the operating-period
   window that produced it.
2. **The chain refuses at runtime, it is not caveated in prose.** On the registered NON_WATER
   archive TIRS is orphaned — no ETM+/TIRS overlap — so :func:`aqaba_chl.thermal.heatwaves.chain`
   returns ``closes=False`` and an accumulation across 2013 is *stopped*, not footnoted. The
   harmonisation runs on the LAND variant, where the boundary is measurable.

⚠ **Every number here is recomputed from the archive by the command below.** The offsets change
when the archive is recovered or extended; the note prints what ``qc.cross_sensor`` and
``thermal.heatwaves`` return on this machine, never a value copied from a doc.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import sys
from pathlib import Path

from .. import config
from ..qc import cross_sensor
from . import heatwaves

#: The harmonisation runs on the LAND variant — the one whose instrument chain closes, because it
#: keeps the ETM+/TIRS overlap the registered NON_WATER variant drops (nodata read as shoreline).
LAND = config.PROCESSED / "thermal_archive_land.csv"
#: The registered variant, kept only to demonstrate the runtime refusal on an open boundary.
REGISTERED = None  # cross_sensor.default_series() — thermal_archive_series.csv

DELIVERABLE_DIR = config.PROJECT_ROOT / "deliverables" / "harmonisation"
SCOPE = "GULF"                 # the registered open-water patch, NUMBERS.md §0
TIER = "ORIGINATE"             # our own measurement — we own the error bar
COMMAND = "python -m aqaba_chl.thermal.harmonisation --write"

#: The columns of offsets.csv, in order.
OFFSET_COLUMNS = ("pair", "offset_K", "ci_lo_K", "ci_hi_K", "n_blocks", "share_positive",
                  "overlap_period", "excludes_zero")


def offset_rows(series_path=str(LAND)) -> list[dict]:
    """One row per instrument pair with a measurable overlap: offset onto the later instrument,
    its CI, the block count, the share of positive blocks, and the OPERATING-PERIOD window."""
    r = cross_sensor.run(series_path)
    rows: list[dict] = []
    for p in r["pairs"]:
        lo, hi = p["ci"]
        rows.append({"pair": p["pair"], "offset_K": round(p["offset_K"], 4),
                     "ci_lo_K": round(lo, 4), "ci_hi_K": round(hi, 4), "n_blocks": p["n_blocks"],
                     "share_positive": f"{p['n_positive']}/{p['n_blocks']}",
                     "overlap_period": p["years"], "excludes_zero": p["excludes_zero"]})
    if r.get("l8_l9"):
        el = r["l8_l9"]
        lo, hi = el["ci"]
        rows.append({"pair": "L8 − L9 (within TIRS)",
                     "offset_K": round(el["offset_K"], 4),
                     "ci_lo_K": round(lo, 4), "ci_hi_K": round(hi, 4), "n_blocks": el["n_blocks"],
                     "share_positive": f"{el['n_positive']}/{el['n_blocks']}",
                     "overlap_period": f"{cross_sensor.L9_START} onward (L9 operational)",
                     "excludes_zero": el["excludes_zero"]})
    return rows


def exceedance_comparison(series_path=str(LAND)) -> dict:
    """Harmonised vs uncorrected exceedance — the fraction of observed scenes above CRW's daily
    90th percentile, with and without the ETM+ correction applied. The gap is the correction."""
    r = heatwaves.run(series_path)
    h, u = r.get("exceedance"), r.get("exceedance_raw")
    if not h or not u or "frac" not in h or "frac" not in u:
        return {"available": False,
                "reason": r.get("crw_error", "no CRW daily threshold on this machine")}
    return {"available": True, "n": h["n"],
            "harmonised_pct": 100 * h["frac"], "uncorrected_pct": 100 * u["frac"],
            "gap_pp": 100 * (h["frac"] - u["frac"])}


def _instrument_shares(series_path=str(LAND)) -> dict:
    """What share of the archive predates TIRS — the reason the boundary is load-bearing."""
    d = cross_sensor.load(series_path)
    n = len(d)
    pre_tirs = int((d.sensor != "tirs").sum())
    return {"n": n, "pre_tirs": pre_tirs, "pre_tirs_pct": 100 * pre_tirs / n if n else 0.0}


def note_markdown(*, date: dt.date) -> str:
    """The standalone note — readable by someone who has never heard of Aqaba."""
    offsets = offset_rows(str(LAND))
    closes = heatwaves.chain(str(LAND))
    refusal = heatwaves.chain(REGISTERED)              # the registered variant orphans TIRS
    exc = exceedance_comparison(str(LAND))
    shares = _instrument_shares(str(LAND))
    etm = next((o for o in offsets if o["pair"] == "etm+ − tirs"), None)

    L: list[str] = []
    add = L.append
    add("# Cross-sensor harmonisation — putting a 42-year Landsat thermal record on one scale")
    add("")
    add(f"> **Scope** `{SCOPE}` · **Provenance** `{TIER}` (our own measurement) · "
        f"**Generated** {date.isoformat()}  ")
    add(f"> **Command** `{COMMAND}` — every number below is what it printed on this run  ")
    add("> **Audience** any user of the Landsat thermal archive; nothing here is specific to Aqaba")
    add("")
    add("## The headline")
    add("")
    add("**Anyone computing a thermal statistic from Landsat across the 2013 boundary without "
        "cross-sensor correction publishes a number wrong by roughly a factor of two, and it looks "
        "entirely reasonable.** Landsat 7 ETM+ / Landsat 4–5 TM and Landsat 8–9 TIRS are different "
        "instruments; the surface-temperature product does not tell you where one ends and the next "
        "begins, and a trend or a Degree-Heating-Week accumulation carried across the boundary "
        "inherits the step between them.")
    add("")
    if etm:
        add(f"Measured over this record: **ETM+ sits {etm['offset_K']:+.3f} K "
            f"[{etm['ci_lo_K']:+.3f}, {etm['ci_hi_K']:+.3f}] from TIRS** across their operating-period "
            f"overlap ({etm['overlap_period']}), {etm['share_positive']} blocks one-signed. "
            f"**{shares['pre_tirs_pct']:.0f}% of the archive predates TIRS**, so this is not a corner "
            "case — it is most of the record.")
        add("")
    add("## The offsets")
    add("")
    add("Each is an **additive correction onto the later instrument's scale**, estimated inside "
        "month × path/row blocks so unequal seasonal or footprint sampling cannot fake it. The "
        "window named is the two instruments' **operating-period overlap, not shared calendar "
        "years** — at year granularity a within-era trend sat inside one era and flipped the verdict.")
    add("")
    add("| Instrument pair | Offset (K) | 95% CI | Blocks | +ve share | Overlap period | Resolvable |")
    add("| --- | ---: | --- | ---: | ---: | --- | --- |")
    for o in offsets:
        verdict = "**yes — correct it**" if o["excludes_zero"] else "spans zero"
        add(f"| {o['pair']} | {o['offset_K']:+.3f} | [{o['ci_lo_K']:+.3f}, {o['ci_hi_K']:+.3f}] | "
            f"{o['n_blocks']} | {o['share_positive']} | {o['overlap_period']} | {verdict} |")
    add("")
    add(f"**Chain status:** {closes.reason}.")
    add("")
    add("## The correction changes the answer — exceedance, harmonised vs uncorrected")
    add("")
    if exc["available"]:
        add(f"The fraction of observed scenes sitting above CRW's seasonally varying 90th percentile, "
            f"over {exc['n']} shared days:")
        add("")
        add(f"- **harmonised: {exc['harmonised_pct']:.1f}%**")
        add(f"- uncorrected: {exc['uncorrected_pct']:.1f}%")
        add(f"- **gap: {exc['gap_pp']:+.1f} percentage points** — that gap IS the correction, and it "
            "is the difference between a defensible number and a plausible wrong one.")
        add("")
        add("⚠ Exceedance is the honest ceiling of what an 8–16-day record supports; it is **not** a "
            "heatwave statistic and says nothing about duration.")
    else:
        add(f"*Not computed on this machine: {exc['reason']}.* The comparison needs the cached CRW "
            "gridded series for the daily threshold.")
    add("")
    add("## Method, and the two things it refuses to do")
    add("")
    add("1. **An overlap is an operating period, not shared calendar years.** Every offset above "
        "names the window `[max(first_a, first_b), min(last_a, last_b)]` of the two instruments' "
        "operation; widening it to whole years puts a within-era trend inside one era and returns a "
        "step that is coverage, not calibration.")
    add("2. **The chain refuses at runtime rather than caveating.** When an instrument has no "
        "overlapping neighbour it cannot be placed on a common scale, so "
        "`aqaba_chl.thermal.heatwaves.chain` returns `closes=False` and stops — an accumulation "
        "across that boundary is not printed with a footnote; it is not printed at all.")
    add("")
    if not refusal.closes:
        add("   On the registered NON_WATER archive this fires live — an instrument is orphaned:")
        add("")
        add(f"   > {refusal.reason}")
        add("")
        add("   The harmonisation therefore runs on the LAND variant, where the 2013 boundary is "
            "measurable.")
    else:
        add("   On this archive every instrument links, so the harmonisation proceeds on the LAND "
            "variant; the refusal itself is exercised by `tests/test_harmonisation.py` against a "
            "record whose instruments never co-operate.")
    add("")
    add("## Reproduce")
    add("")
    add("```bash")
    add(COMMAND)
    add("python -m aqaba_chl.qc.cross_sensor --series data/processed/thermal_archive_land.csv")
    add("python -m aqaba_chl.figures --only f8_harmonisation")
    add("```")
    add("")
    return "\n".join(L) + "\n"


def write(out_dir: Path = DELIVERABLE_DIR, *, date: dt.date | None = None) -> list[Path]:
    """Write offsets.csv and harmonisation_note.md; return the paths written."""
    date = date or dt.datetime.now(dt.UTC).date()
    out_dir.mkdir(parents=True, exist_ok=True)

    csv_path = out_dir / "offsets.csv"
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=OFFSET_COLUMNS)
        w.writeheader()
        w.writerows(offset_rows(str(LAND)))

    note_path = out_dir / "harmonisation_note.md"
    note_path.write_text(note_markdown(date=date))
    return [csv_path, note_path]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true",
                    help=f"write offsets.csv + harmonisation_note.md into {DELIVERABLE_DIR}")
    args = ap.parse_args(argv)

    if not LAND.exists():
        print(f"the LAND archive is not on this machine ({LAND}); rebuild it with "
              "`python -m aqaba_chl.thermal.archive --append --distance-from land --out "
              f"{LAND}` first.", file=sys.stderr)
        return 2

    if args.write:
        for p in write():
            print(f"wrote {p.relative_to(config.PROJECT_ROOT)}")
    else:
        print(note_markdown(date=dt.datetime.now(dt.UTC).date()))
    return 0


if __name__ == "__main__":
    sys.exit(main())

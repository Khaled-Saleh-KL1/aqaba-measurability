# `scripts/` — four one-off acquisition and merge helpers

These are not part of the package's public surface. They were written to fetch or join a specific
body of data once, and they are kept because the artefacts they produce are the inputs several
published figures depend on. For the entry points you are probably looking for — the gates, the
deliverables, the QC layer, the site build — see [../aqaba_chl/README.md](../aqaba_chl/README.md).
Three of the four are Python and carry an `if __name__ == "__main__"` block; the fourth is bash.

| Script | Run it | What it does |
|---|---|---|
| `backfill_modis.sh` | `bash scripts/backfill_modis.sh` (or `… 2004 2008` for a range) | MODIS-Aqua chlorophyll backfill 2002–2015, **one zarr per year** into `data/interim/backfill/`, so a year that completes is banked and a year that fails is retried on the next run. Needs the `ingest` extra and NASA Earthdata credentials in `~/.netrc`. ⚠ It invokes `.venv/bin/python` directly — create that virtualenv or edit the `PY` variable. |
| `merge_backfill.py` | `python scripts/merge_backfill.py` (dry run) · `--write` | Merges the per-year backfill onto the 2016–2025 store to produce `data/processed/goa_gridded_full.zarr` — the record every [../NUMBERS.md](../NUMBERS.md) §1 command reads: 8,766 days when §1 was scored, 8,988 since commit `a324393` ran the ingest forward to the record's edge, with both columns disclosed in `NUMBERS.md` §1. It writes a **new** store and never overwrites `goa_gridded.zarr`. Five gates run first: grid alignment, no duplicate dates, no all-zero years, plausible median, continuous daily axis — each because something shaped like it has already gone wrong here ([../docs/record/findings-log.md](../docs/record/findings-log.md) §4). |
| `extract_pier_sat.py` | `python scripts/extract_pier_sat.py` | Landsat surface temperature at the NMP pier for every usable scene 2004–2018, into `data/processed/pier_sat_series.csv`. This is the satellite side of the **+2.161 K, n = 134** pier bias in [../NUMBERS.md](../NUMBERS.md) §3, which is a time-of-day artefact. ⚠ The pier is at the shoreline, so most of its neighbourhood is land: only water-flagged, cloud-clear pixels are used, a scene with fewer than four of them is dropped whole, and the surviving count — not the 4,239 in-situ readings — is the real sample size. |
| `fetch_kd.py` | `python scripts/fetch_kd.py --years 2004 2018` | MODIS Kd(490) pull over `GOA_NORTH` for Variable A, one year per store. ⚠ **Know the outcome before you re-run it hopefully:** Kd → Secchi skill against climatology is **−1.43** (box: −2.98), and Variable A is **Layer 1 only** ([../NUMBERS.md](../NUMBERS.md) §2). More Kd does not rescue it. |

**The invariant that governs all four.** Ingest never gap-fills, interpolates or smooths — missing
days are all-NaN slices with `n_valid == 0`, never absent rows — and no unregistered value cut is
applied during acquisition. `merge_backfill.py` counts implausibly high pixels and reports them;
it does not censor them, because inventing a threshold in a merge script is exactly the kind of
undocumented cut the scoring rules forbid. See
[../CONTRIBUTING.md](../CONTRIBUTING.md) § *Load-bearing invariants*.

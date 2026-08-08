"""The matchup-window ladder — does a wider window buy real matchups, or correlated ones?

    python -m aqaba_chl.thermal.matchup_ladder

REGISTERED BEFORE IT WAS RUN — 2026-08-08
------------------------------------------
Same-day matching gives **n = 18** against the CTD casts, and that n is why the cool-skin offset
is unresolved: the bias is −0.187 K with a CI of [−0.863, +0.403], which spans zero. SST is a slow
variable, so a ±1 or ±2 day window may recover usable pairs that same-day matching discards.

**The registration, in full, written before any wider window was computed:**

1. Report **n, bias, RMSE and the bias 95% CI** at ±0, ±1 and ±2 days.
2. **±0 remains the headline** unless degradation at a wider window is negligible — where
   "negligible" was fixed in advance as: RMSE grows by **less than the 0.112 K per-pixel spatial
   noise floor**, and the bias point estimate moves by less than that same floor.
3. ⚠⚠ **If the bias CI stops spanning zero at a wider window, that is NOT automatically a
   resolution of the cool-skin question.** Widening adds pairs that are *correlated* — the same
   cast matched to a second nearby scene, or two scenes of the same day-and-a-bit of water — and
   correlated observations shrink a naive CI without adding independent information. The report
   must state which of the two happened, and the discriminator is fixed here in advance:
   **compare the naive CI against one that resamples CASTS rather than PAIRS.** If the
   cast-resampled CI still spans zero, the narrowing was an artefact of pseudo-replication.

This is the same pseudo-replication that ``config.NMP_STATIONS`` already warns about for space —
ten stations inside four satellite pixels — applied to time.

⚠ The window is applied to the **satellite-minus-cast** date gap only. Nothing here re-derives a
temperature; it re-selects which existing rows count as a pair.
"""

from __future__ import annotations

import argparse
import sys

import numpy as np
import pandas as pd

from .. import config

#: The QA-screened matchup table — the one that yields the published n = 18.
MATCHUPS = config.PROCESSED / "thermal_matchups_qa.csv"

#: Registered in advance: the windows to report, and the tolerance that decides the headline.
WINDOWS_D = (0, 1, 2)
NEGLIGIBLE_K = 0.112  # the per-pixel spatial noise floor; see NUMBERS.md §3

#: Satellite temperature column. The water-emissivity retrieval is the project's own; the
#: delivered one is kept in the file for comparison and is NOT what the published bias uses.
SAT_COL = "st_water_emis_C"
INSITU_COL = "ctd_temp_C"


def load(path=MATCHUPS) -> pd.DataFrame:
    d = pd.read_csv(path, parse_dates=["date"])
    d["resid"] = d[SAT_COL] - d[INSITU_COL]
    return d


def _stats(resid: np.ndarray, groups: np.ndarray | None, *, n_boot: int, seed: int) -> dict:
    """Bias, RMSE, and TWO intervals: naive over pairs, and clustered over ``groups``.

    The clustered interval is the honest one whenever a wider window can attach more than one
    scene to the same cast — see the registration in the module docstring.
    """
    rng = np.random.default_rng(seed)
    n = len(resid)
    bias, rmse = float(resid.mean()), float(np.sqrt((resid**2).mean()))
    se = resid.std(ddof=1) / np.sqrt(n) if n > 1 else np.nan
    naive = (bias - 1.96 * se, bias + 1.96 * se)

    clustered = (np.nan, np.nan)
    if groups is not None and n > 1:
        uniq = np.unique(groups)
        draws = []
        for _ in range(n_boot):
            pick = rng.choice(uniq, len(uniq), replace=True)
            vals = np.concatenate([resid[groups == g] for g in pick])
            draws.append(vals.mean())
        clustered = tuple(float(v) for v in np.percentile(draws, [2.5, 97.5]))

    return {"n": int(n), "bias": bias, "rmse": rmse,
            "ci_naive": tuple(float(v) for v in naive), "ci_clustered": clustered,
            "n_clusters": len(np.unique(groups)) if groups is not None else int(n)}


def ladder(d: pd.DataFrame, windows=WINDOWS_D, *, n_boot: int = 10_000, seed: int = 20260808) -> dict:
    """One row per window. At ±0 the table is exactly the published matchup set.

    ⚠ The input table holds already-matched rows, so widening the window here can only *re-admit*
    rows the same-day rule excluded — it cannot invent pairs that were never formed upstream. If
    every row in the file is already same-day, the ladder is flat by construction and says so.
    """
    if "gap_d" in d.columns:
        gap = d.gap_d.abs().to_numpy()
    else:
        # No per-row gap column: the table was built same-day, so every row is gap 0.
        gap = np.zeros(len(d), dtype=int)

    # A cast is identified by station + in-situ date: the unit that must be resampled.
    cast = (d.station.astype(str) + "@" + d.date.dt.strftime("%Y-%m-%d")).to_numpy()

    rows = {}
    for w in windows:
        m = gap <= w
        rows[w] = _stats(d.resid.to_numpy()[m], cast[m], n_boot=n_boot, seed=seed)
    return {"rows": rows, "flat": bool((gap == 0).all()), "max_gap_in_file": int(gap.max())}


def verdict(rows: dict) -> str:
    """Apply the pre-registered rule. Returns the sentence the report prints."""
    base = rows[0]
    lines = []
    for w, r in rows.items():
        if w == 0:
            continue
        d_rmse = r["rmse"] - base["rmse"]
        d_bias = abs(r["bias"] - base["bias"])
        negligible = d_rmse < NEGLIGIBLE_K and d_bias < NEGLIGIBLE_K
        naive_excl = r["ci_naive"][0] * r["ci_naive"][1] > 0
        clus_excl = (r["ci_clustered"][0] * r["ci_clustered"][1] > 0
                     if np.isfinite(r["ci_clustered"][0]) else False)
        note = (f"±{w}d: n {base['n']}→{r['n']}, ΔRMSE {d_rmse:+.3f} K, Δbias {d_bias:.3f} K — "
                + ("degradation negligible" if negligible else "DEGRADES beyond the noise floor"))
        if naive_excl and not clus_excl:
            note += ("  ⚠ the naive CI excludes zero but the CAST-CLUSTERED one does not — "
                     "pseudo-replication, NOT a resolution of the cool-skin question")
        elif naive_excl and clus_excl:
            note += "  the bias CI excludes zero on both intervals — a real resolution"
        lines.append(note)
    return "\n".join("  " + line for line in lines) if lines else "  (no wider window computed)"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--matchups", default=MATCHUPS)
    args = ap.parse_args(argv)

    d = load(args.matchups)
    out = ladder(d)

    print("MATCHUP-WINDOW LADDER — registered 2026-08-08 before running")
    print(f"  source {args.matchups}")
    print(f"  satellite column {SAT_COL}  vs  in-situ {INSITU_COL}\n")
    print(f"  {'window':<8}{'n':>5}{'casts':>7}{'bias K':>10}{'RMSE K':>9}"
          f"{'naive 95% CI':>24}{'cast-clustered CI':>26}")
    for w, r in out["rows"].items():
        naive = f"[{r['ci_naive'][0]:+.3f}, {r['ci_naive'][1]:+.3f}]"
        clus = ("—" if not np.isfinite(r["ci_clustered"][0])
                else f"[{r['ci_clustered'][0]:+.3f}, {r['ci_clustered'][1]:+.3f}]")
        print(f"  ±{w}d{'':<5}{r['n']:>5}{r['n_clusters']:>7}{r['bias']:>+10.3f}{r['rmse']:>9.3f}"
              f"{naive:>24}{clus:>26}")
    print()
    if out["flat"]:
        print("  ⚠ EVERY ROW IN THIS FILE IS ALREADY SAME-DAY (max gap 0 d), so the ladder is flat")
        print("    by construction. The wider windows are NOT evidence that widening does not")
        print("    help — they are evidence that this table cannot answer the question. Rebuilding")
        print("    the matchup with a ±2 d search is upstream work in aqaba_chl.thermal.gate_b34.")
    else:
        print(verdict(out["rows"]))
    print(f"\n  headline stays ±0d unless degradation < {NEGLIGIBLE_K} K on both RMSE and bias")
    return 0


if __name__ == "__main__":
    sys.exit(main())

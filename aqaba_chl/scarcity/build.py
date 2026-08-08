"""Assemble ``basin_covariates.csv`` — one row per basin, every field sections 2-3 ask for.

⚠ Imports :mod:`classify` but never :mod:`correlations`. The regime call is written to disk
before anything joins it to ``r``.

Run it::

    python -m aqaba_chl.scarcity.build
"""

from __future__ import annotations

import os
from datetime import UTC, datetime

import pandas as pd

from . import basins as B
from . import bathy, dust, mld, woa
from . import classify as C

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "data", "processed", "basin_covariates.csv")
OUT_MLD_YEARS = os.path.join(ROOT, "data", "processed", "mld_winter_max_by_year.csv")


def covariates(basin: str) -> dict:
    """Every derived field for one basin, plus the provenance needed to distrust it."""
    row: dict = {
        "basin": basin,
        "resolved": B.is_resolved(basin),
        "centroid_lat": B.centroid_lat(basin),
        "hemisphere": B.hemisphere(basin),
        "box_source": B.box_source(basin),
    }
    if not B.is_resolved(basin):
        row["note"] = "no bounding box in either registry — see basins.EXTERNAL"
        return row

    bx = B.box(basin)
    row.update(bx)
    row["woa_winter_period"] = B.local_winter_period(basin)
    row["woa_summer_period"] = B.local_summer_period(basin)

    # --- nutrients, local winter and local summer
    pw = woa.basin_profile(basin, "nitrate", B.local_winter_period(basin))
    ps = woa.basin_profile(basin, "nitrate", B.local_summer_period(basin))
    pp = woa.basin_profile(basin, "phosphate", B.local_winter_period(basin))
    psi = woa.basin_profile(basin, "silicate", B.local_winter_period(basin))
    row["no3_surface_winter"] = pw.surface()
    row["no3_surface_summer"] = ps.surface()
    row["po4_surface_winter"] = pp.surface()
    row["si_surface_winter"] = psi.surface()
    row["np_ratio_winter"] = C.np_ratio(pw.surface(), pp.surface())
    row["np_vs_redfield"] = row["np_ratio_winter"] - C.REDFIELD_N_P
    row["woa_coverage_frac"] = pw.coverage_frac
    row["woa_n_cells"] = pw.n_cells

    # --- nutricline at all three thresholds (section 3.1 sensitivity)
    for thr in woa.THRESHOLDS:
        nc = woa.nutricline(pw.depth, pw.value, thr)
        tag = f"{thr:g}".replace(".", "p")
        row[f"nutricline_{tag}_m"] = nc.depth_m
        row[f"nutricline_{tag}_status"] = nc.status

    nc1 = woa.nutricline(pw.depth, pw.value, 1.0)
    row["nutricline_undefined"] = nc1.undefined

    # --- mixed layer
    cm = mld.clim_mld(basin)
    row["mld_winter_max_clim"] = cm["mld_winter_max_clim"]
    row["mld_summer_min_clim"] = cm["mld_summer_min_clim"]
    row["mld_range_clim"] = cm["mld_range_clim"]
    row["mld_coverage_frac"] = cm["mld_coverage_frac"]
    row["mld_n_cells"] = cm["mld_n_cells"]

    # The other vintage of the same file, so the 18%-on-Ireland discrepancy between the two
    # implementations is visible per basin instead of only in whichever one you ran.
    alt = "v2022" if mld.CLIM_PRIMARY == "v2023" else "v2023"
    cm_alt = mld.clim_mld(basin, vintage=alt)
    row[f"mld_winter_max_clim_{alt}"] = cm_alt["mld_winter_max_clim"]
    row["mld_vintage_delta_m"] = cm["mld_winter_max_clim"] - cm_alt["mld_winter_max_clim"]

    g = mld.glorys_winter_max_by_year(basin)
    row["mld_lever"] = g["mld_lever"]
    row["mld_winter_max_glorys_mean"] = g["mld_winter_max_mean"]
    row["mld_n_years"] = g["n_years"]

    # --- mixing gap, at all three thresholds, against BOTH MLD products
    for thr in woa.THRESHOLDS:
        nc = woa.nutricline(pw.depth, pw.value, thr)
        tag = f"{thr:g}".replace(".", "p")
        gc = mld.mixing_gap(cm["mld_winter_max_clim"], nc.depth_m, nc.status)
        gg = mld.mixing_gap(g["mld_winter_max_mean"], nc.depth_m, nc.status)
        row[f"mixing_gap_{tag}_clim"] = gc["mixing_gap"]
        row[f"mixing_gap_{tag}_glorys"] = gg["mixing_gap"]
        row[f"mixing_gap_{tag}_status"] = gc["mixing_gap_status"]

    # --- bathymetry
    row.update({k: v for k, v in bathy.stats(basin).items() if k != "basin"})

    # --- dust, if it has been extracted (MERRA-2 needs GES DISC authorisation)
    if os.path.exists(dust.OUT):
        dd = pd.read_csv(dust.OUT).set_index("basin")
        if basin in dd.index:
            row.update({k: v for k, v in dd.loc[basin].items()})

    # --- the regime call, both variants, applied blind
    for variant in (C.RULE_AS_WRITTEN, C.RULE_SEASON_FIXED):
        call = C.classify(
            nutricline_undefined=row["nutricline_undefined"],
            no3_surface_winter=row["no3_surface_winter"],
            no3_surface_summer=row["no3_surface_summer"],
            mixing_gap=row["mixing_gap_1_clim"],
            variant=variant,
        )
        suffix = "" if variant == C.RULE_AS_WRITTEN else "_seasonfix"
        row[f"regime_call{suffix}"] = call.regime
        row[f"rule_triggered{suffix}"] = call.rule_triggered
        row[f"predicted_sign{suffix}"] = call.predicted_sign
        if call.note:
            row[f"regime_note{suffix}"] = call.note
    return row


def main() -> int:
    rows = [covariates(n) for n in B.ALL]
    df = pd.DataFrame(rows)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"wrote {OUT}  ({len(df)} basins, {len(df.columns)} columns)")

    years = []
    for n in B.ALL:
        g = mld.glorys_winter_max_by_year(n)
        for y, v in g["by_year"].items():
            years.append({"basin": n, "year": int(y), "mld_winter_max_m": float(v)})
    ydf = pd.DataFrame(years)
    ydf.to_csv(OUT_MLD_YEARS, index=False)
    print(f"wrote {OUT_MLD_YEARS}  ({len(ydf)} basin-years)")

    stamp = datetime.now(UTC).isoformat(timespec="seconds")
    print(f"built {stamp}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

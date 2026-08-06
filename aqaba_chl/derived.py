"""Biogeochemical indicators derived from the raw layers.

The raw tables hold what was measured; this module holds what those measurements MEAN.
Several of these carry far more information about phytoplankton stress than chlorophyll
concentration does on its own, which matters because "how much chlorophyll is there" and
"is the community growing or dying" are different questions and only the second one is the
target of a mortality-prediction system.

    chl:pheo         phaeopigment is the DEGRADATION product of chlorophyll -- what is left
                     after a cell is grazed or senesces. The ratio chl/(chl+pheo) is a
                     direct physiological index: high means an actively growing community,
                     low means a degrading one. This is the closest thing in the archive to
                     a direct observation of phytoplankton dying, as opposed to merely being
                     scarce, and nothing in the satellite record can substitute for it.

    N:P vs Redfield  phytoplankton consume nitrogen and phosphorus at roughly 16:1. Ratios
                     far below 16 indicate nitrogen limitation, far above indicate
                     phosphorus limitation. Which one binds determines which nutrient
                     supply anomaly can cause a decline at all.

    AOU              apparent oxygen utilisation, saturation minus observed. Positive means
                     net respiration has outpaced photosynthesis in that water since it left
                     the surface: an integrated record of remineralisation.

    MLD / DCM        the mixed layer sets how much of the nutrient reservoir is reachable
                     and how much light a cell averages over a day; the deep chlorophyll
                     maximum is where the population actually lives for most of the year.
                     Surface chlorophyll can fall while total biomass is unchanged, simply
                     because the DCM deepened -- so a decline seen from space is not
                     necessarily a decline at all.

Unit hazards handled here, each of which silently produces plausible numbers if ignored:
ammonium is nmol/L while every other nutrient is umol/L, and oxygen is umol/L while the
Garcia & Gordon solubility polynomial is umol/kg.
"""

from __future__ import annotations

import os
import re

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(ROOT, "data", "processed")

#: Redfield N:P. Deviations identify which nutrient limits production.
REDFIELD_NP = 16.0

#: de Boyer Montegut mixed-layer criterion: the depth at which temperature has changed by
#: this much from a 10 m reference. 10 m rather than the surface avoids the diurnal warm
#: skin, which would otherwise make every midday cast look strongly stratified.
MLD_DELTA_C, MLD_REF_DEPTH = 0.2, 10.0

#: The DCM is searched below this depth. Shallower, the signal is dominated by non-
#: photochemical quenching (fluorescence is SUPPRESSED in bright surface light, so an
#: unfiltered argmax finds a spurious subsurface peak in essentially every daytime cast).
DCM_MIN_DEPTH, DCM_MIN_PROFILE = 20.0, 100.0

#: ...and ABOVE this depth. A deep chlorophyll maximum is a photosynthetic feature and sits
#: near the base of the euphotic zone. Aqaba's euphotic depth, from Secchi via Kd = 1.7/Zsd,
#: has a median of 65 m and a 90th percentile of 78 m. An unbounded argmax nevertheless
#: returned peaks as deep as 694 m -- 10.1% of casts placed the "DCM" below 150 m, where
#: photosynthesis is impossible and the fluorometer is reading its own noise floor. Those
#: are not deep chlorophyll maxima under any definition, and left in they are pure noise in
#: any target variable built from this field.
#:
#: 150 m is roughly twice the 90th-percentile euphotic depth: generous enough to keep the
#: genuinely deep winter maxima this basin is known for, strict enough to exclude peaks that
#: cannot be biological. Set from the light field, not tuned against any model's skill.
DCM_MAX_DEPTH = 150.0

_MONTHS = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}


def o2_saturation(temp_c, salinity_psu):
    """Oxygen solubility (umol/kg) — Garcia & Gordon (1992), combined fit."""
    t = np.asarray(temp_c, dtype=float)
    s = np.asarray(salinity_psu, dtype=float)
    ts = np.log((298.15 - t) / (273.15 + t))
    a = [5.80871, 3.20291, 4.17887, 5.10006, -9.86643e-2, 3.80369]
    b = [-7.01577e-3, -7.70028e-3, -1.13864e-2, -9.51519e-3]
    ln_c = sum(a[i] * ts ** i for i in range(6))
    ln_c += s * sum(b[i] * ts ** i for i in range(4)) - 2.75915e-7 * s ** 2
    return np.exp(ln_c)


def parse_cast_date(cast: str, file_year: int | None = None):
    """Recover a date from a Sea-Bird cast label such as ``05_OCT_16`` or ``11_08_13``.

    The labels are the only date the CTD archive carries -- the parsed profiles keep just a
    year -- so without this the 509 casts can only be aggregated annually and MLD/DCM can
    never join the daily table. Formats are inconsistent between operators and years:

        DD_MON_YY    05_OCT_16     DD_MON_YYYY  05_OCT_2016
        DD_MM_YY     11_08_13      MON_DD_YY    Jan_18_04    (2004 casts, month first)

    Both element orders occur, so the month is located by WHICH token is alphabetic rather
    than by position. Assuming day-first silently discarded all 153 casts from 2004.

    ``file_year`` is the year taken from the filename and is used to disambiguate and to
    reject a mis-parse, rather than trusting the label alone.
    """
    if not isinstance(cast, str):
        return None
    parts = re.split(r"[_\-. ]+", cast.strip())
    if len(parts) < 3:
        return None

    # Locate the month by finding the alphabetic token; fall back to numeric day-first.
    if parts[0].upper()[:3] in _MONTHS:               # MON_DD_YY
        month, day_tok = _MONTHS[parts[0].upper()[:3]], parts[1]
    elif parts[1].upper()[:3] in _MONTHS:             # DD_MON_YY
        month, day_tok = _MONTHS[parts[1].upper()[:3]], parts[0]
    else:                                             # all numeric: DD_MM_YY
        try:
            month, day_tok = int(parts[1]), parts[0]
        except ValueError:
            return None
    try:
        day = int(day_tok)
    except ValueError:
        return None
    try:
        yr = int(parts[2])
    except ValueError:
        return None
    if yr < 100:                                  # two-digit year
        yr += 2000 if yr < 70 else 1900
    if not (1 <= month <= 12 and 1 <= day <= 31):
        return None
    # A label that disagrees with the file it came from is a parse failure, not a discovery.
    if file_year is not None and abs(yr - int(file_year)) > 1:
        return None
    try:
        return pd.Timestamp(year=yr, month=month, day=day)
    except ValueError:
        return None


def profile_metrics(ctd: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per CTD cast: date, mixed-layer depth, DCM, stratification.

    Fluorescence is used only in scale-free ways. The raw values span 0-770 across casts
    because sensor gain and calibration changed over the 15 years, so an absolute DCM
    magnitude is not comparable between casts. Peak DEPTH is unaffected (argmax is
    scale-invariant) and peak PROMINENCE is normalised within each cast.
    """
    if ctd is None:
        ctd = pd.read_parquet(f"{PROC}/nmp_ctd_profiles.parquet")

    rows = []
    for (src, cast), g in ctd.groupby(["source_file", "cast"], sort=False):
        g = g.sort_values("depth_bin")
        d = g.depth_bin.values
        t = g.temp.values
        date = parse_cast_date(cast, g.year.iloc[0])
        rec = {"source_file": src, "cast": cast, "station": g.station.iloc[0],
               "year": int(g.year.iloc[0]), "date": date, "max_depth": float(d.max())}

        # --- mixed layer
        ref = np.interp(MLD_REF_DEPTH, d, t) if d.max() >= MLD_REF_DEPTH else np.nan
        if np.isfinite(ref):
            below = d >= MLD_REF_DEPTH
            dev = np.abs(t[below] - ref)
            hit = np.where(dev >= MLD_DELTA_C)[0]
            # No crossing means the cast is mixed to its own bottom: the MLD is at least the
            # cast depth but is not known, so it is recorded as missing rather than as the
            # cast depth, which would fabricate a shallow winter MLD from a shallow cast.
            rec["mld_m"] = float(d[below][hit[0]]) if len(hit) else np.nan
            rec["sst_ctd"] = float(np.interp(1.0, d, t))
            if d.max() >= 200:
                rec["strat_10_200"] = float(ref - np.interp(200.0, d, t))

        # --- deep chlorophyll maximum
        f = g.fluorescence.values
        ok = np.isfinite(f) & (d >= DCM_MIN_DEPTH) & (d <= DCM_MAX_DEPTH)
        if ok.sum() > 10 and d.max() >= DCM_MIN_PROFILE and np.nanmax(f[ok]) > 0:
            i = np.nanargmax(f[ok])
            rec["dcm_depth_m"] = float(d[ok][i])
            surf = np.nanmedian(f[(d >= DCM_MIN_DEPTH) & (d <= 40)])
            if surf and surf > 0:
                # scale-free: how many times the near-surface value the peak reaches
                rec["dcm_prominence"] = float(f[ok][i] / surf)
        if "salinity" in g and g.salinity.notna().any():
            rec["sss_ctd"] = float(np.interp(1.0, d, g.salinity.ffill().bfill().values))
        rows.append(rec)

    out = pd.DataFrame(rows)
    return out.sort_values(["date", "station"], na_position="last").reset_index(drop=True)


def bottle_derived(daily: pd.DataFrame, prefix: str = "insitu_") -> pd.DataFrame:
    """Add nutrient-ratio, physiological and light indicators to a consolidated daily table.

    ``prefix`` selects the station cohort: ``openwater_`` is the deep cruise network and the
    correct basin target, ``pier_`` is the near-daily shore pier, ``insitu_`` is everything
    pooled. Kept explicit because pooling silently made a single pier the ground truth once
    already.
    """
    d = daily
    p = prefix
    out = pd.DataFrame(index=d.index)

    def col(name):
        return d[p + name] if (p + name) in d else pd.Series(np.nan, index=d.index)

    no3, no2, nh4 = col("no3"), col("no2"), col("nh4")
    po4, sioh4 = col("po4"), col("sioh4")
    chl, pheo, poc = col("chlor_a"), col("pheo"), col("poc")
    o2, temp, sal = col("oxygen"), col("temp"), col("salinity")

    # Ammonium is nmol/L; every other nutrient here is umol/L. Adding them raw would
    # inflate DIN by ~1000x on exactly the days ammonium was measured.
    din = no3.add(no2, fill_value=0).add(nh4 / 1000.0, fill_value=0)
    out[p + "din"] = din
    out[p + "np_ratio"] = din / po4.replace(0, np.nan)
    out[p + "si_n_ratio"] = sioh4 / din.replace(0, np.nan)
    # Signed distance from Redfield: negative = N-limited, positive = P-limited.
    out[p + "np_vs_redfield"] = out[p + "np_ratio"] - REDFIELD_NP

    # Physiological state. chl/(chl+pheo) -> 1 is a growing community, -> 0 a degrading one.
    tot = chl.add(pheo, fill_value=np.nan)
    out[p + "chl_health"] = chl / tot.replace(0, np.nan)
    out[p + "poc_chl"] = poc / chl.replace(0, np.nan)

    # AOU. The polynomial is umol/kg and the measurements are umol/L; at this basin's
    # density (~1.028) that is a ~3% offset, which is a bias on the ABSOLUTE value and
    # negligible for the anomaly/correlation work this feeds. Not silently rescaled,
    # because a fake precision is worse than a documented 3%.
    sat = pd.Series(o2_saturation(temp, sal), index=d.index)
    out[p + "o2_sat"] = sat
    out[p + "aou"] = sat - o2
    out[p + "o2_pct_sat"] = 100.0 * o2 / sat

    # Light: Secchi depth converts to a diffuse attenuation coefficient, and the euphotic
    # depth is where ~1% of surface light remains.
    sd = col("secchi_depth")
    out[p + "kd"] = 1.7 / sd.replace(0, np.nan)
    out[p + "euphotic_m"] = 4.6 / (1.7 / sd.replace(0, np.nan))
    return out


if __name__ == "__main__":
    pm = profile_metrics()
    ok = pm.date.notna().sum()
    print(f"CTD casts: {len(pm)}  dated: {ok} ({100*ok/len(pm):.1f}%)")
    print(pm[["mld_m", "dcm_depth_m", "dcm_prominence", "strat_10_200", "sst_ctd"]]
          .describe().T.round(2).to_string())
    print("\nby station:")
    print(pm.groupby("station").agg(n=("cast", "size"), dated=("date", "count"),
                                    mld=("mld_m", "median"),
                                    dcm=("dcm_depth_m", "median")).to_string())

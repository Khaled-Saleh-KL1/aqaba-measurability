r"""Variable E — the flood-event catalogue, and whether floods leave an optical signature.

    python -m aqaba_chl.flood.catalogue --events-only     # the catalogue, seconds
    python -m aqaba_chl.flood.catalogue                   # + the optical test, hours

Registered in ``docs/preregistrations/three-variables-preregistration.md`` §3, §3.3a. Commits ``069c863`` (§3) and
the §3.3a amendment, both before any scene was opened.

⚠⚠ **THIS IS NOT A PRODUCT AND NO OUTCOME MAKES IT ONE.** Rainfall forecasting for Aqaba exists and
is the Jordan Meteorological Department's job. What this closes is a question the Gate B clarity
null left open, and the answer is a mechanism, not a forecast.

WHAT IS BEING TESTED
--------------------
Published work says desert flash floods entering the Gulf of Aqaba are sediment-laden enough to be
**negatively buoyant**, so they plunge and travel along the bottom as hyperpycnal gravity flows
rather than spreading at the surface::

    ordinary river plume            hyperpycnal flow  (what the literature says happens here)

    ~~~~~~~~~~~~~~~~~~~~~           ~~~~~~~~~~~~~~~~~~~~~
      ####  turbid surface            (surface stays clear — nothing for optics to see)
        ####  layer  ---->
    ~~~~~~~~~~~~~~~~~~~~~           ~~~~\
                                         \####
     visible to MODIS/S2/Landsat          \########  ---->  along the bottom
                                     ~~~~~~~~~~~~~~~~~~~~~

**What to notice:** the right-hand case is not a harder detection problem — it is the *absence* of
the thing optics measures. No resolution, no glint correction and no atmospheric correction changes
it. If that is what happens here, the Gate B null was never an instrument failure.

**Right now that is a citation applied to our null. This module asks our own data.**

TWO THINGS THAT MAKE THIS TEST HARD TO DO HONESTLY, BOTH REGISTERED
-------------------------------------------------------------------
1. **The threshold cannot come from the published rainfall intensities.** Those (34 mm 1953,
   65 mm 1975, 42.5 mm 1980) are *point gauge* 24-hour totals; ERA5's 0.25° cell is ~28 km against
   a far smaller convective cell, so a catchment mean understates peaks in one direction only.
   Applying point values to a catchment mean would return an empty catalogue that looked like "no
   floods happened". The criterion is therefore a **rank** — see :data:`TOP_N`.
2. **A "signature" count means nothing without a false-positive rate.** The identical test runs on
   :data:`N_CONTROL` random non-event dates, and the two numbers are always reported together.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd

from .. import config, planetary

log = logging.getLogger(__name__)

# --------------------------------------------------------------------------------------
# Registered §3.2 — the catalogue
# --------------------------------------------------------------------------------------

#: Registered §3.2. Fixes n in advance at the published base rate of roughly one event every two
#: years over 42 years. **A rank returns 20 events whether or not any is a flood** — which is why
#: :func:`events` also reports the mm value of each and how many clear :data:`ABS_MM`.
TOP_N = 20

#: Registered §3.2. A multi-day storm is one flood.
DECLUSTER_D = 7

#: Registered §3.2, secondary and descriptive only. Never used to select events.
ABS_MM = 10.0

# --------------------------------------------------------------------------------------
# Registered §3.3 / §3.3a — the optical test
# --------------------------------------------------------------------------------------

#: lon_min, lat_min, lon_max, lat_max. Water off the Wadi Yutum outlet at the head of the Gulf.
MOUTH = (34.98, 29.50, 35.02, 29.54)

#: Open water in the same basin, ~11 km south. The mouth statistic is differenced against this so
#: that anything acting on the whole basin — aerosol, sun angle, calibration — cancels.
REFERENCE = (34.94, 29.40, 34.98, 29.44)

WINDOW_D = 10
BASELINE_PER_MONTH = 10
N_CONTROL = 20
SEED = 20260807

#: Registered §3.3. A scene counts as showing a signature if its statistic exceeds this percentile
#: of the month-matched baseline.
SIGNATURE_PCTL = 95.0

#: NDWI cut used only to keep the statistic on water pixels. Same value as Gate D1's, from the
#: index's own zero crossing.
NDWI_WATER = 0.0

#: Minimum valid water pixels in a polygon for the scene to be scored at all. Below this a p95 is
#: three pixels and the "spatial excess" is noise.
MIN_PIXELS = 200

EVENTS_CSV = config.PROCESSED / "flood_events.csv"
STATS_CSV = config.PROCESSED / "flood_optical_stats.csv"


def events(precip: pd.Series, top_n: int = TOP_N, decluster_d: int = DECLUSTER_D) -> pd.DataFrame:
    """The dated event catalogue: the ``top_n`` catchment-mean daily totals, declustered.

    Greedy declustering — take the largest remaining day, claim ±``decluster_d``, repeat. That is
    the standard peaks-over-threshold declustering and it is deterministic, so the catalogue is
    reproducible from the rainfall series alone.
    """
    s = precip.dropna().sort_values(ascending=False)
    picked: list[pd.Timestamp] = []
    for day in s.index:
        if all(abs((day - p).days) > decluster_d for p in picked):
            picked.append(day)
        if len(picked) >= top_n:
            break
    out = pd.DataFrame({"date": picked, "precip_mm": [float(precip.loc[d]) for d in picked]})
    out = out.sort_values("precip_mm", ascending=False).reset_index(drop=True)
    out.index.name = "rank"
    out["month"] = out["date"].dt.month
    out["year"] = out["date"].dt.year
    out["clears_abs_mm"] = out["precip_mm"] >= ABS_MM
    return out


def control_dates(precip: pd.Series, ev: pd.DataFrame, n: int = N_CONTROL,
                  seed: int = SEED) -> pd.DatetimeIndex:
    """Registered §3.3 negative control: ``n`` random non-event dates from the events' own months.

    Drawn from the same calendar months as the events so that season cannot explain a difference
    in hit rate — the control has to fail for the same reasons the events would.
    """
    rng = np.random.default_rng(seed)
    far = precip.index[[all(abs((d - e).days) > WINDOW_D for e in ev["date"]) for d in precip.index]]
    pool = far[np.isin(far.month, ev["month"].unique())]
    return pd.DatetimeIndex(sorted(rng.choice(pool, size=min(n, len(pool)), replace=False)))


# --------------------------------------------------------------------------------------
# The detection statistic
# --------------------------------------------------------------------------------------

def _polygon_excess(sensor: str, assets: dict, box, baseline=None) -> tuple[float, int]:
    """Within-scene spatial excess of green reflectance over the water in ``box``: p95 − median.

    **This is the estimator Gate B needed two attempts to reach.** A polygon *median* dilutes a
    point-source plume across the whole polygon, which is the same class of error as unshrunk
    persistence. The within-scene spatial excess cancels glint offset, aerosol and the static
    bottom, because all three move the whole polygon together (``decisions.md`` 2026-08-07).
    """
    b = planetary.BANDS[sensor]
    if not all(k in assets for k in (b["green"], b["nir"], b["mask"])):
        return float("nan"), 0
    g = planetary.read_box(assets[b["green"]], box)
    n = planetary.read_box(assets[b["nir"]], box)
    m = planetary.read_box(assets[b["mask"]], box)
    if g is None or n is None or m is None:
        return float("nan"), 0
    try:
        n = n.interp_like(g, method="nearest")
        m = m.interp_like(g, method="nearest")
    except Exception:  # noqa: BLE001 — mismatched grids mean this asset cannot be scored
        return float("nan"), 0

    green = planetary.to_reflectance(sensor, g.values.astype("float32"), baseline)
    nir = planetary.to_reflectance(sensor, n.values.astype("float32"), baseline)
    ok = planetary.valid_mask(sensor, m.values)
    with np.errstate(divide="ignore", invalid="ignore"):
        ndwi = (green - nir) / (green + nir)
    water = ok & np.isfinite(ndwi) & (ndwi > NDWI_WATER) & (green > 0)
    vals = green[water]
    if vals.size < MIN_PIXELS:
        return float("nan"), int(vals.size)
    return float(np.percentile(vals, 95) - np.median(vals)), int(vals.size)


def scene_statistic(sensor: str, assets: dict, baseline=None) -> dict:
    """Mouth excess minus reference excess. NaN unless BOTH polygons have enough water pixels.

    ⚠ The difference against a reference polygon is what makes the statistic robust: aerosol, sun
    angle, calibration and the Sentinel-2 baseline offset all act on both polygons of the same
    scene, so they cancel. The mouth excess alone would carry all four.
    """
    em, nm = _polygon_excess(sensor, assets, MOUTH, baseline)
    er, nr = _polygon_excess(sensor, assets, REFERENCE, baseline)
    return {"mouth_excess": em, "ref_excess": er, "statistic": em - er,
            "n_mouth": nm, "n_ref": nr}


def _score_scenes(sensor: str, scenes: pd.DataFrame, label: str) -> pd.DataFrame:
    rows = []
    for i, (_, r) in enumerate(scenes.iterrows(), 1):
        try:
            st = scene_statistic(sensor, r["assets"], r.get("baseline"))
        except Exception as exc:  # noqa: BLE001 — one bad scene must not lose the pool
            log.warning("  %s unreadable: %s", r["id"], str(exc)[:80])
            continue
        rows.append({"sensor": sensor, "pool": label, "id": r["id"], "date": r["date"],
                     "cloud": r["cloud"], **st})
        if i % 20 == 0:
            log.info("  %s/%s %d/%d scored", sensor, label, i, len(scenes))
    return pd.DataFrame(rows)


def usable_tiles(sensor: str, scenes: pd.DataFrame, probe: int = 3) -> set:
    """Which tiles / WRS rows actually deliver BOTH polygons, decided by measurement.

    ⚠ **A scene's STAC ``bbox`` cannot answer this.** A Landsat bbox spans the whole product
    including its fill margin, so a row-039 scene claims to contain the reference polygon and
    delivers **9 valid water pixels** where a row-040 scene delivers **14,695**. The bbox test
    dropped 1 scene of 2,290; this test drops the row.

    It matters for more than speed. Unscorable scenes are drawn from the registered per-month
    baseline quota (§3.3a) and then return NaN, thinning the very distribution the p95 is taken
    from — a baseline that looks like 10 scenes a month and is not.

    Up to ``probe`` scenes per tile are scored; a tile qualifies if **any** of them clears
    :data:`MIN_PIXELS` in both polygons, so one cloudy probe cannot condemn a good tile.
    """
    good = set()
    for tile, g in scenes.groupby("tile"):
        for _, r in g.head(probe).iterrows():
            st = scene_statistic(sensor, r["assets"], r.get("baseline"))
            if st["n_mouth"] >= MIN_PIXELS and st["n_ref"] >= MIN_PIXELS:
                good.add(tile)
                break
        log.info("  tile %-10s %s", tile, "usable" if tile in good else "does NOT cover both polygons")
    return good


def build_stats(ev: pd.DataFrame, ctrl: pd.DatetimeIndex, sensors=("landsat", "s2")) -> pd.DataFrame:
    """Score every event scene, control scene and baseline scene. The expensive step."""
    rng = np.random.default_rng(SEED)
    bbox = (min(MOUTH[0], REFERENCE[0]), min(MOUTH[1], REFERENCE[1]),
            max(MOUTH[2], REFERENCE[2]), max(MOUTH[3], REFERENCE[3]))
    out = []
    for sensor in sensors:
        all_scenes = planetary.search(sensor, bbox, "1984-01-01T00:00:00Z",
                               f"{pd.Timestamp.now().year}-12-31T23:59:59Z")
        if all_scenes.empty:
            log.warning("%s: no scenes", sensor)
            continue
        raw = len(all_scenes)
        good = usable_tiles(sensor, all_scenes)
        if not good:
            log.warning("%s: no tile covers BOTH polygons", sensor)
            continue
        all_scenes = all_scenes[all_scenes["tile"].isin(good)].reset_index(drop=True)
        log.info("%s: tiles %s cover both polygons — %d of %d scenes kept",
                 sensor, sorted(good), len(all_scenes), raw)

        def near(dates, scenes=all_scenes, days=WINDOW_D):
            keep = np.zeros(len(scenes), dtype=bool)
            for t in pd.DatetimeIndex(dates):
                keep |= (scenes["date"] - t).abs() <= pd.Timedelta(days=days)
            return scenes[keep]

        ev_scenes = near(ev["date"])
        ct_scenes = near(ctrl)
        # Registered §3.3a: 10 per calendar month, at random, at least WINDOW_D from every event.
        far = all_scenes[~all_scenes.index.isin(ev_scenes.index)]
        picks = []
        for month in range(1, 13):
            g = far[far["date"].dt.month == month]
            if g.empty:
                log.info("  %s baseline month %02d: 0 scenes", sensor, month)
                continue
            take = min(BASELINE_PER_MONTH, len(g))
            if take < BASELINE_PER_MONTH:
                log.info("  %s baseline month %02d: only %d scenes (registered %d)",
                         sensor, month, take, BASELINE_PER_MONTH)
            picks.append(g.iloc[rng.choice(len(g), size=take, replace=False)])
        bl_scenes = pd.concat(picks) if picks else all_scenes.iloc[:0]

        log.info("%s: %d event, %d control, %d baseline scenes to score",
                 sensor, len(ev_scenes), len(ct_scenes), len(bl_scenes))
        for scenes, label in ((ev_scenes, "event"), (ct_scenes, "control"), (bl_scenes, "baseline")):
            if len(scenes):
                out.append(_score_scenes(sensor, scenes, label))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def _month_baseline(stats: pd.DataFrame, sensor: str, month: int) -> np.ndarray:
    """Baseline statistics for ``month`` ± 1, pooled across years. Registered §3.3a."""
    months = {(month - 2) % 12 + 1, month, month % 12 + 1}
    b = stats[(stats["sensor"] == sensor) & (stats["pool"] == "baseline")
              & stats["date"].dt.month.isin(months)]
    return b["statistic"].dropna().to_numpy()


def verdict_table(stats: pd.DataFrame, dates: pd.DatetimeIndex, label: str) -> pd.DataFrame:
    """For each date, the best-scoring scene within ±10 days and whether it clears the p95."""
    rows = []
    for t in pd.DatetimeIndex(dates):
        for sensor in sorted(stats["sensor"].unique()):
            near = stats[(stats["sensor"] == sensor) & (stats["pool"] == label)
                         & ((stats["date"] - t).abs() <= pd.Timedelta(days=WINDOW_D))
                         & stats["statistic"].notna()]
            base = _month_baseline(stats, sensor, t.month)
            thr = float(np.percentile(base, SIGNATURE_PCTL)) if base.size else np.nan
            if near.empty:
                rows.append({"date": t, "sensor": sensor, "n_scenes": 0, "best": np.nan,
                             "threshold_p95": thr, "n_baseline": int(base.size),
                             "signature": False, "no_look": True})
                continue
            best = float(near["statistic"].max())
            rows.append({"date": t, "sensor": sensor, "n_scenes": len(near), "best": best,
                         "threshold_p95": thr, "n_baseline": int(base.size),
                         "lag_d": int((near.loc[near["statistic"].idxmax(), "date"] - t).days),
                         "signature": bool(np.isfinite(thr) and best > thr), "no_look": False})
    return pd.DataFrame(rows)


def verdict(ev_tab: pd.DataFrame, ct_tab: pd.DataFrame) -> tuple[str, str]:
    """Registered §3.4, applied as written — the control rate decides which row of that table."""
    looked = ev_tab[~ev_tab["no_look"]]
    if looked.empty:
        return "UNDECIDABLE", "no event had a scorable optical look within +/-10 days"
    hit_ev = float(looked.groupby("date")["signature"].any().mean())
    ct_look = ct_tab[~ct_tab["no_look"]]
    hit_ct = float(ct_look.groupby("date")["signature"].any().mean()) if len(ct_look) else np.nan

    if hit_ev == 0.0:
        return ("HYPERPYCNAL CONFIRMED",
                (f"no signature at any of {looked['date'].nunique()} events with a look; "
                 f"control hit rate {hit_ct:.0%}"))
    if np.isfinite(hit_ct) and hit_ev <= hit_ct:
        return ("NOT SPECIFIC",
                (f"event hit rate {hit_ev:.0%} does not exceed the control's {hit_ct:.0%} — the "
                 "statistic is not specific, which indicts the implementation, not the hypothesis"))
    if hit_ev >= 0.5:
        return ("HYPERPYCNAL REFUTED",
                (f"signature at {hit_ev:.0%} of events against a {hit_ct:.0%} control — the "
                 "Gate B clarity null needs re-examining"))
    return ("PARTIAL",
            (f"signature at {hit_ev:.0%} of events against a {hit_ct:.0%} control — a magnitude "
             "threshold may exist; read the per-event table"))


def plausibility(ev_tab: pd.DataFrame, ev: pd.DataFrame) -> pd.Series:
    """Two physical checks on whatever the registered verdict returned. **Not thresholds.**

    ⚠ These are applied *after* the registered verdict and change it in no way. They are here
    because a reader would apply them without being told to, and because a "signature" that fails
    either one is not a plume whatever the hit rate says:

    ``lag``        a flood plume cannot appear **before** its flood. A signature at negative lag
                   is a false positive by physics, not by threshold.
    ``magnitude``  a plume should scale with the flood that made it. §3.4 registered "signature at
                   large events only" as the magnitude-threshold outcome; if the signatures sit at
                   the *small* events instead, that outcome is not merely absent, it is inverted.
    """
    from scipy import stats

    look = ev_tab[~ev_tab["no_look"]].merge(ev[["date", "precip_mm"]], on="date", how="left")
    hits = look[look["signature"]]
    by_ev = (look.groupby("date")
                 .agg(precip_mm=("precip_mm", "first"), sig=("signature", "any")))
    with_sig, without = by_ev[by_ev["sig"]], by_ev[~by_ev["sig"]]
    out = {
        "events_with_a_look": int(by_ev.shape[0]),
        "signatures": len(hits),
        "signatures_BEFORE_their_event": int((hits["lag_d"] < 0).sum()),
        "median_mm_with_signature": float(with_sig["precip_mm"].median()) if len(with_sig) else np.nan,
        "median_mm_without_signature": float(without["precip_mm"].median()) if len(without) else np.nan,
    }
    if len(with_sig) and len(without):
        u = stats.mannwhitneyu(with_sig["precip_mm"], without["precip_mm"], alternative="greater")
        out["p_signatures_at_LARGER_events"] = float(u.pvalue)
    return pd.Series(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--events-only", action="store_true")
    p.add_argument("--refresh-stats", action="store_true")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 180, "display.float_format", lambda v: f"{v:.4f}")

    # Registered §3.1a: CHIRPS at 0.05 deg replaces ERA5 at 0.25 deg. The event criterion is a
    # rank, so nothing about the selection depends on which source is behind it.
    from ..ingest.chirps import load as load_precip

    precip = load_precip()
    ev = events(precip)
    ev.to_csv(EVENTS_CSV)
    ctrl = control_dates(precip, ev)

    print("=" * 96)
    print("VARIABLE E — flood-event catalogue and the hyperpycnal test")
    print("=" * 96)
    print("⚠ NOT a product, NOT a flood forecast. Registered docs/preregistrations/three-variables-preregistration.md §3")
    print(f"CHIRPS v2.0 p05 catchment-mean rainfall (registered §3.1a), "
          f"{precip.index.min().date()} .. {precip.index.max().date()}, {len(precip):,} days")
    print(f"  mean {precip.mean():.3f} mm/d   max {precip.max():.2f} mm/d   "
          f"days > 0.1 mm {(precip > 0.1).sum():,}   days > {ABS_MM:.0f} mm {(precip >= ABS_MM).sum():,}")

    print(f"\n--- the catalogue: top {TOP_N}, declustered at {DECLUSTER_D} d ---")
    print(ev.to_string())
    print(f"\n  events clearing the descriptive {ABS_MM:.0f} mm absolute bar: "
          f"{int(ev['clears_abs_mm'].sum())} of {len(ev)}")
    print(f"  span {ev['year'].min()}–{ev['year'].max()}, "
          f"{(ev['year'] >= 2015).sum()} of {len(ev)} in the Sentinel-2 era")
    print("  by month:", dict(ev["month"].value_counts().sort_index()))
    print("\n  ⚠ A rank criterion returns 20 events whether or not any is a flood. The mm column")
    print("    is what tells you; this catalogue is NOT a flood climatology.")

    if args.events_only:
        print(f"\nwrote {EVENTS_CSV}")
        return 0

    if STATS_CSV.exists() and not args.refresh_stats:
        stats = pd.read_csv(STATS_CSV, parse_dates=["date"])
        log.info("statistics from %s (%d scenes)", STATS_CSV, len(stats))
    else:
        stats = build_stats(ev, ctrl)
        if stats.empty:
            print("no scenes scored")
            return 2
        stats.to_csv(STATS_CSV, index=False)

    print(f"\n--- scenes scored ({len(stats)}) ---")
    print(stats.groupby(["sensor", "pool"])["statistic"].agg(["count", "median", "max"]).to_string())

    ev_tab = verdict_table(stats, pd.DatetimeIndex(ev["date"]), "event")
    ct_tab = verdict_table(stats, ctrl, "control")

    print("\n--- per event ---")
    print(ev_tab.merge(ev[["date", "precip_mm"]], on="date", how="left").to_string(index=False))

    print(f"\n--- negative control, {len(ctrl)} random non-event dates from the same months ---")
    print(ct_tab.groupby("sensor").agg(dates=("date", "nunique"),
                                       looks=("no_look", lambda s: int((~s).sum())),
                                       hits=("signature", "sum")).to_string())

    tag, why = verdict(ev_tab, ct_tab)
    print(f"\n{'=' * 96}\nREGISTERED VERDICT: {tag}\n  {why}\n{'=' * 96}")

    pl = plausibility(ev_tab, ev)
    print("\n--- physical checks on that verdict (applied AFTER it; they change nothing) ---")
    print(pl.to_string())
    print("\n  A plume cannot precede its flood, and a plume should scale with the flood that")
    print("  made it. §3.4 registered 'signature at large events only' as the magnitude-threshold")
    print("  outcome — a p near 1 above means the signatures sit at the SMALL events instead,")
    print("  which does not weaken that outcome so much as invert it.")
    print(f"\n⚠ Registered power warning: {len(ev)} events over "
          f"{ev['year'].max() - ev['year'].min() + 1} years can confirm or refute a MECHANISM.")
    print("  It cannot support a predictive claim, and no outcome above turns it into one.")
    print(f"\nwrote {EVENTS_CSV}, {STATS_CSV}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Gate C2 — how often does Aqaba look like an oil slick when there is no oil?

    python -m aqaba_chl.sar.gate_c2
    python -m aqaba_chl.sar.gate_c2 --n-scenes 60

Registered in ``docs/preregistrations/three-variables-preregistration.md`` §1.2 as commit ``069c863``, before any
dark feature was counted.

**This is the number that decides whether Variable C is a capability or a curiosity.** SAR oil
detection is not hard because oil is faint — a slick is a 3-10 dB hole and trivially visible. It is
hard because *so are many other things*::

    low-wind cell        the sea never roughened          <-- acute here: Aqaba sits between two
    wind shadow          terrain blocked the wind             mountain ranges that channel wind
    biogenic slick       natural surfactant film
    rain cell            downdraught smooths, drops roughen
    ship wake            a dark ribbon behind a hull
    current front        convergence concentrates films

Every one of those produces a dark patch with the same physics as oil — damped capillary waves.
**The false-positive floor is therefore not a nuisance parameter, it is the result.**

THE DETECTOR, AND WHY EACH PIECE IS SHAPED THIS WAY
---------------------------------------------------
=========================  ==================================================================
7x7 boxcar, LINEAR power   IW GRDH is ~4.4-look. A per-pixel threshold on 4.4 looks counts
                           speckle, not slicks. Averaging in dB instead of linear power
                           biases the mean low — dB is a log, and the mean of a log is not
                           the log of the mean.
3 dB below the SCENE's     Scene-relative, so it cannot be confounded by absolute calibration
own water median           drift **or by the wind level of that day**. An absolute threshold
                           would flag every calm scene entirely and call it oil.
>= 0.1 km2 connected       1,000 pixels at 10 m. Below that a "feature" is a speckle cluster.
=========================  ==================================================================

⚠ **A dark feature that looks like oil may NOT be used to validate the detector that found it.**
Registered §1.3. This module counts features and never labels one.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd

from .. import config, planetary
from . import events, gate_c1

log = logging.getLogger(__name__)

#: Registered §1.2. lon_min, lat_min, lon_max, lat_max — the Jordanian coastal water.
AOI = (34.94, 29.34, 35.06, 29.56)

#: Registered §1.2. VV: surface-roughness contrast is strongest in co-polarisation.
POL = "vv"

COLLECTION = "sentinel-1-rtc"

#: Registered §1.2.
BOXCAR = 7
DARK_DB = 3.0
MIN_FEATURE_KM2 = 0.1
LAND_BUFFER_M = 200.0
MIN_SCENES = 50

#: Registered §2.1's rule, reused: the water mask comes from the 6 least-cloudy Sentinel-2 scenes
#: of each baseline year. 2015-2017 is contemporaneous with the start of the Sentinel-1 record.
#:
#: ⚠ **The mask is static across a 12-year SAR record.** A reclamation built after 2017 would leave
#: a stale water fringe — absorbed by the 200 m land buffer, which is 20 pixels wide and far larger
#: than any shoreline movement Gate D1 can find.
MASK_YEARS = (2015, 2016, 2017)

WATER_MASK = config.PROCESSED / "sar_water_mask.npz"
FEATURES_CSV = config.PROCESSED / "sar_dark_features.csv"


def build_water_mask(res_m: float = 20.0, *, refresh: bool = False) -> dict:
    """Static water mask over :data:`AOI`, eroded by :data:`LAND_BUFFER_M`, on a fixed UTM grid.

    Derived from Sentinel-2 NDWI, **not from the SAR itself** — deriving a water mask from
    backscatter would classify every calm patch and every slick as land, which is precisely the
    confusion this gate exists to measure.
    """
    import pyproj
    from scipy import ndimage

    if WATER_MASK.exists() and not refresh:
        z = np.load(WATER_MASK)
        return {"water": z["water"].astype(bool), "x": z["x"], "y": z["y"], "res_m": float(z["res"])}

    tr = pyproj.Transformer.from_crs("EPSG:4326", 32636, always_xy=True)
    xs, ys = zip(*[tr.transform(lon, lat) for lon in AOI[::2] for lat in AOI[1::2]])
    x = np.arange(np.floor(min(xs) / res_m) * res_m + res_m / 2, max(xs), res_m)
    y = np.arange(np.ceil(max(ys) / res_m) * res_m - res_m / 2, min(ys), -res_m)

    ndwis = []
    for year in MASK_YEARS:
        sc = planetary.search("s2", AOI, f"{year}-01-01T00:00:00Z", f"{year}-12-31T23:59:59Z")
        if sc.empty:
            continue
        keep = sc.groupby("date")["cloud"].mean().sort_values().index[:6]
        for _, r in sc[sc["date"].isin(keep)].iterrows():
            g = planetary.read_box(r["assets"]["B03"], AOI)
            n = planetary.read_box(r["assets"]["B08"], AOI)
            if g is None or n is None:
                continue
            gg = planetary.to_reflectance("s2", g.interp(x=x, y=y, method="nearest").values.astype("float32"),
                                   r.get("baseline"))
            nn = planetary.to_reflectance("s2", n.interp(x=x, y=y, method="nearest").values.astype("float32"),
                                   r.get("baseline"))
            with np.errstate(divide="ignore", invalid="ignore"):
                ndwis.append((gg - nn) / (gg + nn))
    if not ndwis:
        raise RuntimeError("no Sentinel-2 scenes to build the SAR water mask from")

    water = np.nanmedian(np.stack(ndwis), axis=0) > 0.0
    # Erode the water by the land buffer: terrain shadow and layover put land-like returns into
    # near-shore water, and a dark shadow behind a mountain is the look-alike this gate fears most.
    water = ndimage.binary_erosion(water, iterations=round(LAND_BUFFER_M / res_m))
    WATER_MASK.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(WATER_MASK, water=water, x=x, y=y, res=res_m)
    log.info("water mask %d px (%.1f km2) from %d Sentinel-2 scenes",
             int(water.sum()), water.sum() * (res_m / 1000) ** 2, len(ndwis))
    return {"water": water, "x": x, "y": y, "res_m": res_m}


def detect(gamma0: np.ndarray, water: np.ndarray, res_m: float) -> dict:
    """Count dark features in one scene, to the registered detector.

    ``gamma0`` is **linear power**, not dB — see the module docstring on why the boxcar must run
    before the log.
    """
    from scipy import ndimage

    g = np.where(water & np.isfinite(gamma0) & (gamma0 > 0), gamma0, np.nan)
    if np.isfinite(g).sum() < 1000:
        return {"n_features": np.nan, "water_px": int(np.isfinite(g).sum())}

    # Boxcar in linear power, NaN-aware: sum of valid / count of valid.
    filled = np.nan_to_num(g, nan=0.0)
    valid = np.isfinite(g).astype("float32")
    k = np.ones((BOXCAR, BOXCAR), dtype="float32")
    num = ndimage.uniform_filter(filled, size=BOXCAR, mode="nearest") * k.size
    den = ndimage.uniform_filter(valid, size=BOXCAR, mode="nearest") * k.size
    with np.errstate(divide="ignore", invalid="ignore"):
        smooth = np.where(den > 0.5 * k.size, num / den, np.nan)

    db = 10.0 * np.log10(smooth)
    med = float(np.nanmedian(db))
    dark = np.isfinite(db) & (db <= med - DARK_DB)

    lab, n = ndimage.label(dark)
    px_km2 = (res_m / 1000.0) ** 2
    min_px = round(MIN_FEATURE_KM2 / px_km2)
    sizes = np.bincount(lab.ravel())[1:] if n else np.array([], dtype=int)
    keep = sizes >= min_px
    return {
        "n_features": int(keep.sum()),
        "water_px": int(np.isfinite(db).sum()),
        "water_km2": float(np.isfinite(db).sum() * px_km2),
        "median_db": med,
        "dark_px_frac": float(dark.sum() / max(1, np.isfinite(db).sum())),
        "largest_feature_km2": float(sizes[keep].max() * px_km2) if keep.any() else 0.0,
        "total_feature_km2": float(sizes[keep].sum() * px_km2) if keep.any() else 0.0,
    }


def score_scene(item: dict, mask: dict) -> dict:
    """Read one RTC scene's VV onto the mask grid and run :func:`detect`."""
    href = item["assets"].get(POL)
    if href is None:
        return {"n_features": np.nan, "water_px": 0}
    da = planetary.read_box(href, AOI)
    if da is None:
        return {"n_features": np.nan, "water_px": 0}
    arr = da.interp(x=mask["x"], y=mask["y"], method="nearest").values.astype("float32")
    return detect(arr, mask["water"], mask["res_m"])


def sample_scenes(usable: pd.DataFrame, n: int, seed: int = 20260807) -> pd.DataFrame:
    """Registered §1.2: at least 50 scenes, at random, across all seasons and both passes.

    Stratified by (season, pass) so the draw cannot land on one orbit in one season, which is how a
    random sample of a 3-orbit repeat cycle quietly becomes a sample of one geometry.
    """
    rng = np.random.default_rng(seed)
    usable = usable.assign(season=((usable["acq"].dt.month % 12) // 3))
    groups = list(usable.groupby(["season", "orbit"]))
    per = max(1, int(np.ceil(n / max(1, len(groups)))))
    picks = [g.iloc[rng.choice(len(g), size=min(per, len(g)), replace=False)] for _, g in groups]
    return pd.concat(picks).sort_values("acq").reset_index(drop=True)


def verdict(feat: pd.DataFrame) -> tuple[str, str]:
    """§1.2's kill condition: dark features in more than half of scenes with no known cause."""
    ok = feat[feat["n_features"].notna()]
    if ok.empty:
        return "UNDECIDABLE", "no scene produced a scorable water area"
    share = float((ok["n_features"] >= 1).mean())
    rate = float(ok["n_features"].mean())
    if share > 0.5:
        return ("FAIL", (f"dark features in {share:.0%} of {len(ok)} scenes with no known "
                         f"spill (mean {rate:.2f}/scene) — the detector cannot separate oil "
                         "from wind"))
    return ("PASS", (f"dark features in {share:.0%} of {len(ok)} scenes with no known spill "
                     f"(mean {rate:.2f}/scene) — that rate IS the false-positive floor"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--n-scenes", type=int, default=MIN_SCENES)
    p.add_argument("--refresh-mask", action="store_true")
    p.add_argument("--refresh", action="store_true")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 175, "display.float_format", lambda v: f"{v:.3f}")

    from ..ingest.era5_aux import load_wind_speed

    cat = gate_c1.load_catalogue()
    cat["wind_ms"] = gate_c1.wind_at(cat["acq"], load_wind_speed())
    lo, hi = gate_c1.WIND_WINDOWS[gate_c1.PRIMARY]
    usable = cat[(cat["wind_ms"] >= lo) & (cat["wind_ms"] <= hi)].copy()
    log.info("%d of %d acquisitions inside the %s m/s window", len(usable), len(cat), gate_c1.PRIMARY)

    # Registered §1.2: a floor computed over a period containing a real spill is not a floor.
    # Gate C3 found two confirmed dated events; their windows are excluded here.
    bad = events.contaminated(usable["acq"])
    if bad.any():
        log.info("excluding %d scenes within +/-%d d of a confirmed spill (Gate C3): %s",
                 int(bad.sum()), events.WINDOW_D,
                 [str(d.date()) for d in events.CONFIRMED_EVENTS["date"]])
        usable = usable[~bad]

    mask = build_water_mask(refresh=args.refresh_mask)
    px_km2 = (mask["res_m"] / 1000.0) ** 2

    if FEATURES_CSV.exists() and not args.refresh:
        feat = pd.read_csv(FEATURES_CSV, parse_dates=["acq"])
    else:
        sel = sample_scenes(usable, args.n_scenes)
        log.info("scoring %d scenes", len(sel))
        rows = []
        # The Gate C1 catalogue is CDSE's; the pixels are Planetary Computer's. They are the same
        # acquisitions under different ids, so each is matched by a +/-5 minute window on the
        # acquisition time rather than by name — the two archives do not share a product id.
        import requests
        for i, (_, r) in enumerate(sel.iterrows(), 1):
            t = r["acq"]
            body = {"collections": [COLLECTION], "bbox": list(AOI), "limit": 5,
                    "datetime": f"{(t - pd.Timedelta(minutes=5)).isoformat()}Z/"
                                f"{(t + pd.Timedelta(minutes=5)).isoformat()}Z"}
            js = requests.post(planetary.STAC, json=body, timeout=180).json().get("features", [])
            if not js:
                log.warning("  %s: no RTC item", t)
                continue
            best = None
            for it in js:
                try:
                    got = score_scene(it, mask)
                except Exception as exc:  # noqa: BLE001 — one bad scene must not lose the sample
                    log.warning("  %s unreadable: %s", it["id"], str(exc)[:80])
                    continue
                if best is None or (got.get("water_px", 0) > best.get("water_px", 0)):
                    best = got | {"id": it["id"]}
            if best is None:
                continue
            rows.append({"acq": t, "orbit": r["orbit"], "wind_ms": r["wind_ms"], **best})
            if i % 10 == 0:
                log.info("  %d/%d scored", i, len(sel))
        feat = pd.DataFrame(rows)
        if feat.empty:
            print("no scenes scored")
            return 2
        feat.to_csv(FEATURES_CSV, index=False)

    ok = feat[feat["n_features"].notna()]
    print("\n" + "=" * 100)
    print("GATE C2 — the look-alike rate, and the false-positive floor for oil and surface films")
    print("=" * 100)
    print(f"AOI {AOI}   water mask {mask['water'].sum() * px_km2:.1f} km2 at {mask['res_m']:.0f} m, "
          f"{LAND_BUFFER_M:.0f} m land buffer")
    print(f"detector: {BOXCAR}x{BOXCAR} boxcar (linear power), dark <= scene water median "
          f"- {DARK_DB:.0f} dB, feature >= {MIN_FEATURE_KM2} km2")
    print(f"{len(ok)} scenes scored, all inside the Gate C1 {gate_c1.PRIMARY} m/s window")

    print("\n--- dark features per scene, NO KNOWN SPILL IN THE PERIOD ---")
    print(ok["n_features"].describe().to_string())
    print(f"\n  scenes with >= 1 feature : {(ok['n_features'] >= 1).mean():.1%}")
    print(f"  mean features per scene  : {ok['n_features'].mean():.2f}")
    print(f"  median dark-pixel share  : {ok['dark_px_frac'].median():.4f}")
    print(f"  largest feature seen     : {ok['largest_feature_km2'].max():.2f} km2")

    print("\n--- the floor against wind speed (the low-wind end is where look-alikes live) ---")
    bins = pd.cut(ok["wind_ms"], [3, 4, 5, 6, 8, 10])
    print(ok.groupby(bins, observed=True).agg(
        scenes=("n_features", "size"), mean_features=("n_features", "mean"),
        share_with_any=("n_features", lambda s: float((s >= 1).mean())),
        median_dark_frac=("dark_px_frac", "median")).to_string())

    print("\n--- by season and pass ---")
    ok2 = ok.assign(month=pd.to_datetime(ok["acq"]).dt.month)
    print(ok2.groupby([(ok2["month"] % 12) // 3, "orbit"]).agg(
        scenes=("n_features", "size"), mean_features=("n_features", "mean")).to_string())

    tag, why = verdict(feat)
    print(f"\n{'=' * 100}\nVERDICT: {tag}\n  {why}\n{'=' * 100}")
    print("\n⚠ Registered §1.3: no feature counted here is labelled as oil. A dark feature that")
    print("  looks like oil may not validate the detector that found it.")
    print(f"\nwrote {FEATURES_CSV}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

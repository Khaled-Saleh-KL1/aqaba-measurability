"""Gate B2 — how often does Landsat thermal actually see the Aqaba coast?

    python -m aqaba_chl.thermal.gate_b2

⚠ **RELABELLED 2026-08-08, not recounted, and the distinction is the point.** This gate used to
say "the Aqaba Reserve". It never measured the Reserve: it counts **scenes**, downloads no pixels,
and has no area-scoped quantity anywhere in it. A Landsat scene is ~180 km across, so whether the
target is the 84.9 km² stretch box, the 2.713 km² gazetted marine area or a single pixel makes
**no difference whatever** to how many scenes contain it — the census is boundary-invariant by
three orders of magnitude.

So every number here stands unchanged, and the label was the only thing wrong with it. **A
recount would have been theatre.** Where Gate B1 was genuinely overcounting area, this was
mislabelling scope, and the two need opposite fixes — which is why they are worth distinguishing
rather than sweeping together.

Brief §B3. A catalogue census, no pixels downloaded. Three questions:

    1. usable scenes per year, per platform (L7 / L8 / L9) and combined
    2. the gap distribution between usable looks
    3. **per month** — optical lost April-September to sun glint; does thermal have its own hole?

⚠ **Cloud is assumed negligible here and that assumption is verified, not inherited.** Median
Sentinel-2 scene cloud over this basin is 0.61%, but "Aqaba is cloud-free" has been wrong twice in
this project when checked, so the per-month table below reports it rather than asserting it.

⚠ **Thermal is immune to sun glint** — it measures emission, not reflection. The 67.3% loss that
blinded the optical record from April to September does not apply. That is the single strongest
argument for Variable B and the per-month table is where it gets tested.

⚠ **Overpass is mid-morning (~10:00 local), not the diurnal maximum.** Every temperature this
product could ever report is a mid-morning temperature. For a coral-thermal-stress use that is a
real limitation, not a detail: the daily peak is missed by construction.

ACCESS
------
⚠ Landsat Collection 2 on AWS sits in a **Requester-Pays** bucket and refuses anonymous reads.
**Microsoft Planetary Computer serves the same collection with anonymous SAS signing** and is used
here. No USGS or AWS account is required.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

PC_STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"

#: ⚠ **The stretch box, NOT the gazetted Reserve** — the search footprint handed to STAC.
#: Identical to Gate B1's search AOI and to ``coastal.composites.RESERVE``. A scene
#: either contains this box or it does not; nothing here is scoped to an area inside it.
AOI = (34.95, 29.38, 35.03, 29.48)

#: Landsat repeat cycle per platform, days. L8 and L9 are phased 8 days apart.
REPEAT_D = 16.0

#: Scene cloud ceiling. Thermal tolerates more cloud than optical for a *water* target only in
#: the sense that the target is large; a cloudy pixel is still unusable, so this stays strict.
CLOUD_MAX = 20.0

START = "1999-01-01"


def search(aoi=AOI, start: str = START, end: str | None = None) -> pd.DataFrame:
    """Every Landsat C2 L2 scene over the AOI, with platform, cloud and acquisition time."""
    import requests

    end = end or pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d")
    rows, token = [], None
    while True:
        body = {"collections": ["landsat-c2-l2"], "bbox": list(aoi),
                "datetime": f"{start}T00:00:00Z/{end}T00:00:00Z", "limit": 500}
        if token:
            body["token"] = token
        r = requests.post(PC_STAC, json=body, timeout=180)
        r.raise_for_status()
        j = r.json()
        for f in j.get("features", []):
            p = f["properties"]
            rows.append({
                "id": f["id"],
                "datetime": pd.to_datetime(p["datetime"]).tz_localize(None),
                "platform": p.get("platform"),
                "cloud": pd.to_numeric(p.get("eo:cloud_cover"), errors="coerce"),
                "sun_elevation": p.get("view:sun_elevation"),
                "has_thermal": "lwir11" in f["assets"] or "lwir" in f["assets"],
            })
        nxt = [ln for ln in j.get("links", []) if ln.get("rel") == "next"]
        if not nxt:
            break
        token = nxt[0].get("body", {}).get("token")
        if not token:
            break
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["date"] = df["datetime"].dt.normalize()
    return df.sort_values("datetime").reset_index(drop=True)


def usable(df: pd.DataFrame, cloud_max: float = CLOUD_MAX) -> pd.DataFrame:
    """Scenes with a thermal band and acceptable cloud."""
    return df[df["has_thermal"] & (df["cloud"] <= cloud_max)]


def per_year(df: pd.DataFrame, cloud_max: float = CLOUD_MAX) -> pd.DataFrame:
    u = usable(df, cloud_max)
    tab = u.pivot_table(index=u["datetime"].dt.year, columns="platform",
                        values="id", aggfunc="count").fillna(0).astype(int)
    tab["ALL (days)"] = u.groupby(u["datetime"].dt.year)["date"].nunique()
    return tab


def per_month(df: pd.DataFrame, cloud_max: float = CLOUD_MAX) -> pd.DataFrame:
    """The seasonal-hole check. Optical lost Apr-Sep entirely; thermal must be tested, not assumed."""
    all_m = df.groupby(df["datetime"].dt.month)["date"].nunique()
    u = usable(df, cloud_max)
    ok_m = u.groupby(u["datetime"].dt.month)["date"].nunique()
    cloud_m = df.groupby(df["datetime"].dt.month)["cloud"].median()
    out = pd.DataFrame({"all_scene_days": all_m, "usable_days": ok_m,
                        "median_cloud_pct": cloud_m}).fillna(0)
    out["usable_share"] = out["usable_days"] / out["all_scene_days"].replace(0, np.nan)
    return out


def gaps(df: pd.DataFrame, cloud_max: float = CLOUD_MAX) -> pd.Series:
    u = usable(df, cloud_max)
    days = pd.DatetimeIndex(sorted(u["date"].unique()))
    if len(days) < 2:
        return pd.Series({"n_days": len(days)})
    g = pd.Series(days).diff().dt.days.dropna()
    axis = pd.date_range(days.min(), days.max(), freq="D")
    return pd.Series({
        "n_usable_days": len(days), "day_share": len(days) / len(axis),
        "gap_median_d": float(g.median()), "gap_mean_d": float(g.mean()),
        "gap_p90_d": float(g.quantile(0.90)), "gap_max_d": float(g.max()),
    })


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--cloud-max", type=float, default=CLOUD_MAX)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    pd.set_option("display.width", 160, "display.float_format", lambda v: f"{v:.3f}")

    log.info("querying Planetary Computer (anonymous)...")
    df = search()
    if df.empty:
        print("no scenes returned")
        return 2

    print("=" * 78)
    print("GATE B2 — Landsat thermal SCENE coverage over the Aqaba coast")
    print("  ⚠ scene-level census over the stretch box; NOT scoped to the gazetted Reserve")
    print("=" * 78)
    print(f"{len(df)} scenes, {df['datetime'].min().date()} .. {df['datetime'].max().date()}")
    print(f"platforms: {dict(df['platform'].value_counts())}")
    print(f"with a thermal band: {int(df['has_thermal'].sum())} of {len(df)}")
    print(f"median scene cloud: {df['cloud'].median():.2f}%   "
          f"median sun elevation: {pd.to_numeric(df['sun_elevation'], errors='coerce').median():.1f} deg")

    print(f"\n--- usable scenes per year (cloud <= {args.cloud_max:.0f}%) ---")
    print(per_year(df, args.cloud_max).to_string())

    print("\n--- revisit ---")
    print(gaps(df, args.cloud_max).to_string())

    print("\n--- PER MONTH: does thermal have a seasonal hole like optical did? ---")
    print(per_month(df, args.cloud_max).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Gate A — can Sentinel-2 see the Aqaba reef band often enough to be worth building on?

    python -m aqaba_chl.turbidity.gate_a

**This is a scene census, not a download.** It answers one question before any imagery is
fetched: *how often is there a usable look at this water?* Per
``docs/briefs/variable-agnostic-scoping.md`` §3, nothing is built until this passes, and the same check
has been skipped twice in this project and bitten twice.

WHAT IT MEASURES
----------------
The CDSE catalogue is queried unauthenticated — search needs no account, only download does — for
every Sentinel-2 product intersecting the Jordanian reef band since 2016. For each scene the
catalogue carries an acquisition time, a tile id and a scene-level ``cloudCover``. From those::

    scenes per year          how many looks the orbit actually delivered
    usable scenes per year   after a scene-level cloud threshold
    gap distribution         median / mean / worst wait between usable looks
    share of days covered    the number comparable to MODIS's 31.0%

⚠ **``cloudCover`` is a whole-tile statistic and the reef band is a sliver of the tile.** A tile
that is 40% cloudy may be perfectly clear over the 6 km of coast we care about, and the reverse
happens too. This census therefore brackets the answer rather than pinning it: the strict
threshold is a **lower bound** on usable looks, the permissive one an **upper bound**. Narrowing
that bracket requires opening the imagery, which is Gate B's job, not this one's.

⚠ **Sun glint is not in the catalogue** and cannot be assessed without pixels. §3's fourth bullet
is therefore reported as *not measurable at this gate* rather than guessed at. The scoping brief
asks for it here; the honest answer is that it belongs to Gate B.

THE KILL CONDITION, AND HOW TO READ IT
--------------------------------------
§3: *"if usable revisit is worse than MODIS's effective coverage, turbidity is not a viable
product here."* MODIS delivers **31.0% of days** with a usable basin mean, median gap 2 days
(``RESULTS.md`` §1.1).

⚠ **Sentinel-2's orbit caps it at ~5-day revisit, i.e. ~20% of days, before a single cloud.** So
the literal comparison is close to decided by orbital mechanics rather than by this basin. That
is worth knowing and worth reporting plainly — but it also means the comparison may be the wrong
test, because MODIS's 31% buys *daily-scale forecasting* while turbidity is a *measurement*
product whose target persists. This module reports both numbers and does **not** decide which
test applies; that is a scoping decision for a human, and quietly substituting a friendlier
baseline is exactly the move this project's rules exist to prevent.
"""

from __future__ import annotations

import argparse
import logging
import sys
import time

import pandas as pd

log = logging.getLogger(__name__)

ODATA = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"

#: A point in the water off the Jordanian reef band, midway along the national coastline
#: (~29.35 N at the Saudi border to ~29.53 N at the Israeli border). A point rather than a polygon
#: because scene footprints are ~110 km across: any product covering this covers the whole band,
#: and a polygon would only add ambiguity about partial overlaps.
REEF_BAND_POINT = (34.98, 29.45)

#: Scene-level cloud thresholds, reported as a bracket rather than a single number — see the
#: module docstring on why a whole-tile statistic cannot settle a 6 km strip.
CLOUD_STRICT = 10.0
CLOUD_PERMISSIVE = 40.0

#: MODIS, from RESULTS.md §1.1 on the 24-year store. The comparison the kill condition names.
MODIS_DAY_SHARE = 0.310
MODIS_GAP_MEDIAN_D = 2.0

START = "2016-01-01"


def fetch_scenes(point=REEF_BAND_POINT, start: str = START, end: str | None = None,
                 page: int = 1000, pause: float = 0.4) -> pd.DataFrame:
    """Every Sentinel-2 product intersecting ``point``, with date, tile, level and cloud cover.

    Paginated through the OData ``$skip`` cursor. Unauthenticated: the CDSE catalogue serves
    search without credentials, which is what makes this gate a two-hour check rather than an
    account-provisioning exercise.
    """
    import requests

    end = end or pd.Timestamp.utcnow().strftime("%Y-%m-%d")
    lon, lat = point
    flt = (
        "Collection/Name eq 'SENTINEL-2' and "
        f"OData.CSC.Intersects(area=geography'SRID=4326;POINT({lon} {lat})') and "
        f"ContentDate/Start gt {start}T00:00:00.000Z and "
        f"ContentDate/Start lt {end}T00:00:00.000Z"
    )
    rows, skip = [], 0
    while True:
        r = requests.get(ODATA, params={"$filter": flt, "$expand": "Attributes",
                                        "$top": page, "$skip": skip}, timeout=180)
        r.raise_for_status()
        batch = r.json().get("value", [])
        if not batch:
            break
        for p in batch:
            attrs = {a["Name"]: a["Value"] for a in p.get("Attributes", [])}
            rows.append({
                "name": p["Name"],
                "datetime": pd.to_datetime(p["ContentDate"]["Start"]).tz_localize(None),
                "tile": attrs.get("tileId"),
                "level": attrs.get("processingLevel"),
                "cloud": pd.to_numeric(attrs.get("cloudCover"), errors="coerce"),
            })
        log.info("  fetched %d scenes", len(rows))
        skip += page
        if len(batch) < page:
            break
        time.sleep(pause)

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["date"] = df["datetime"].dt.normalize()
    return df.sort_values("datetime").reset_index(drop=True)


def usable_days(df: pd.DataFrame, cloud_max: float) -> pd.DatetimeIndex:
    """Distinct calendar days with at least one scene under ``cloud_max``.

    ⚠ Days, not scenes. Two tiles imaged in the same pass are one look at this water, and
    counting them twice would inflate revisit by the number of tiles the AOI happens to straddle.
    """
    ok = df[(df["cloud"].notna()) & (df["cloud"] <= cloud_max)]
    return pd.DatetimeIndex(sorted(ok["date"].unique()))


def gap_stats(days: pd.DatetimeIndex, start: str, end: pd.Timestamp) -> dict:
    """Revisit statistics on the same definitions RESULTS.md §1.1 uses for MODIS."""
    axis = pd.date_range(start, end, freq="D")
    if len(days) < 2:
        return {"n_days": len(days), "day_share": len(days) / len(axis)}
    gaps = pd.Series(days).diff().dt.days.dropna()
    return {
        "n_days": len(days),
        "day_share": len(days) / len(axis),
        "gap_median_d": float(gaps.median()),
        "gap_mean_d": float(gaps.mean()),
        "gap_p90_d": float(gaps.quantile(0.90)),
        "gap_max_d": float(gaps.max()),
        "share_gaps_ge_10d": float((gaps >= 10).mean()),
    }


def census(df: pd.DataFrame) -> pd.DataFrame:
    """Per-year scene and usable-day counts at both cloud thresholds."""
    out = []
    for year, g in df.groupby(df["datetime"].dt.year):
        out.append({
            "year": int(year),
            "scenes": len(g),
            "days_any": g["date"].nunique(),
            f"days_cloud_le_{CLOUD_STRICT:.0f}": g[g["cloud"] <= CLOUD_STRICT]["date"].nunique(),
            f"days_cloud_le_{CLOUD_PERMISSIVE:.0f}":
                g[g["cloud"] <= CLOUD_PERMISSIVE]["date"].nunique(),
            "median_cloud": float(g["cloud"].median()),
        })
    return pd.DataFrame(out).set_index("year")


def verdict(strict: dict, permissive: dict) -> tuple[str, str]:
    """The kill condition, applied literally and then qualified. Never softened silently."""
    lo, hi = strict.get("day_share", 0), permissive.get("day_share", 0)
    if hi < MODIS_DAY_SHARE:
        return ("FAIL (literal)",
                (f"usable share {lo:.1%}-{hi:.1%} of days is below MODIS's "
                 f"{MODIS_DAY_SHARE:.1%} at both thresholds"))
    if lo >= MODIS_DAY_SHARE:
        return ("PASS", f"usable share {lo:.1%}-{hi:.1%} clears MODIS's {MODIS_DAY_SHARE:.1%}")
    return ("AMBIGUOUS",
            (f"usable share {lo:.1%}-{hi:.1%} brackets MODIS's {MODIS_DAY_SHARE:.1%}; "
             "the whole-tile cloud statistic cannot settle it — needs Gate B pixels"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--start", default=START)
    p.add_argument("--out", default="data/processed/s2_scene_census.csv")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 150, "display.float_format", lambda v: f"{v:.3f}")

    log.info("querying CDSE catalogue (unauthenticated) for Sentinel-2 over the reef band...")
    df = fetch_scenes(start=args.start)
    if df.empty:
        print("no scenes returned — check connectivity or the AOI")
        return 2
    df.to_csv(args.out, index=False)
    end = df["date"].max()

    print("\n" + "=" * 78)
    print("GATE A — Sentinel-2 coverage of the Aqaba reef band")
    print("=" * 78)
    print(f"AOI point {REEF_BAND_POINT}   window {args.start} .. {end.date()}")
    print(f"{len(df)} products, tiles {sorted(df['tile'].dropna().unique())}, "
          f"levels {sorted(df['level'].dropna().unique())}")

    print("\n--- per year ---")
    print(census(df).to_string())

    axis_days = len(pd.date_range(args.start, end, freq="D"))
    print(f"\n--- revisit, on a {axis_days}-day axis ---")
    rows = {}
    for label, thr in (("any scene", 100.0), (f"cloud<={CLOUD_STRICT:.0f}%", CLOUD_STRICT),
                       (f"cloud<={CLOUD_PERMISSIVE:.0f}%", CLOUD_PERMISSIVE)):
        rows[label] = gap_stats(usable_days(df, thr), args.start, end)
    tab = pd.DataFrame(rows).T
    print(tab.to_string())

    print("\n--- MODIS, for the comparison the kill condition names ---")
    print(f"    day share {MODIS_DAY_SHARE:.1%}   median gap {MODIS_GAP_MEDIAN_D:.0f} d")

    tag, why = verdict(rows[f"cloud<={CLOUD_STRICT:.0f}%"],
                       rows[f"cloud<={CLOUD_PERMISSIVE:.0f}%"])
    print(f"\n{'=' * 78}\nVERDICT: {tag}\n  {why}\n{'=' * 78}")
    print("\n⚠ Sun-glint fraction is NOT measurable from catalogue metadata and is deferred to")
    print("  Gate B. Reported as unmeasured rather than estimated.")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Gate C1 — how often does the wind let Sentinel-1 see oil over Aqaba?

    python -m aqaba_chl.sar.gate_c1
    python -m aqaba_chl.sar.gate_c1 --refresh-catalogue

**The cheap kill-check for Variable C.** A catalogue census joined to ERA5 wind — no SAR pixels
are downloaded. Registered in ``docs/preregistrations/three-variables-preregistration.md`` §1.1 as commit
``069c863``, before any fraction was computed.

WHY A WIND WINDOW EXISTS AT ALL
-------------------------------
Oil damps short capillary waves, leaving a smooth patch that reflects radar away from the sensor.
The mechanism needs waves to damp and needs the oil to stay on the surface, so it fails at both
ends::

    wind < 3 m/s    the whole sea is already smooth — a slick has nothing to contrast against
    3-10 m/s        the working window
    wind > 10 m/s   breaking waves mix oil down and re-roughen the surface over it

Registered primary window **3.0-10.0 m/s** from Brekke & Solberg (2005), *Oil spill detection by
satellite remote sensing*, Remote Sensing of Environment **95**(1) 1-13. Two wider windows are
reported as a sensitivity band; **the verdict is taken from the primary only.**

⚠ **The by-month table is the load-bearing output, not the annual fraction.** Gate A's annual
Sentinel-2 share looked survivable and concealed a season with zero clear looks in August
(``decisions.md`` 2026-08-07). A wind window that closes every summer would be the same failure.

THREE TRAPS, EACH OF WHICH SILENTLY PRODUCES A PLAUSIBLE NUMBER
---------------------------------------------------------------
1. **CDSE lists the same acquisition twice.** ``IW_GRDH_1S`` and ``IW_GRDH_1S-COG`` are the
   original and the cloud-optimised reprocessing of one pass. Counting both doubles the apparent
   cadence. Deduplicated on the acquisition minute in :func:`fetch_acquisitions`.
2. **A daily mean wind answers a different question.** Sentinel-1 crosses at ~06:40 and ~18:40
   local, which sit on opposite sides of the afternoon sea-breeze peak. The wind is interpolated
   to the acquisition instant; see :func:`wind_at`.
3. **Scalar speed, not the speed of the mean vector.** ``mean(|U|) >= |mean(U)|``. Handled in
   :func:`aqaba_chl.ingest.era5_aux.load_wind_speed`, which is the only place either module is
   allowed to define "wind speed".
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config

log = logging.getLogger(__name__)

ODATA = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"

#: A point in the water off the Jordanian coast. A point rather than a polygon because IW scene
#: footprints are ~250 km across: anything covering this covers the whole national coastline, and a
#: polygon would only add ambiguity about partial overlaps. Matches ``turbidity.gate_a``'s choice.
AOI_POINT = (34.98, 29.45)

#: Registered §1.1. (low, high) in m/s at 10 m. The first is primary; the verdict uses only it.
WIND_WINDOWS = {
    "primary 3-10": (3.0, 10.0),
    "permissive 2-12": (2.0, 12.0),
    "wide 3-14": (3.0, 14.0),
}
PRIMARY = "primary 3-10"

#: Registered §1.1 kill condition: median usable scenes across complete calendar years.
MIN_USABLE_PER_YEAR = 20

START = "2014-01-01"

CATALOGUE = config.PROCESSED / "s1_acquisitions.csv"


def fetch_acquisitions(point=AOI_POINT, start: str = START, end: str | None = None,
                       page: int = 500, pause: float = 0.3) -> pd.DataFrame:
    """Every Sentinel-1 IW GRDH acquisition over ``point``, one row per pass.

    Unauthenticated — the CDSE catalogue serves search without credentials, which is what makes
    this gate an afternoon rather than an account-provisioning exercise.

    ⚠ Deduplicated on the acquisition **minute**, not on the product name. See trap 1 in the module
    docstring; the ``-COG`` reprocessing carries a start time differing by a few hundred
    milliseconds, so an exact-timestamp dedupe would keep both.
    """
    import requests

    end = end or pd.Timestamp.now().strftime("%Y-%m-%d")
    lon, lat = point
    flt = (
        "Collection/Name eq 'SENTINEL-1' and contains(Name,'GRDH') and "
        f"OData.CSC.Intersects(area=geography'SRID=4326;POINT({lon} {lat})') and "
        f"ContentDate/Start gt {start}T00:00:00.000Z and "
        f"ContentDate/Start lt {end}T00:00:00.000Z"
    )
    rows, skip = [], 0
    while True:
        # ⚠ CDSE returns a bare 400 on a deep $skip under load, not a 429, and it is transient —
        # the identical request succeeds seconds later. Without the retry this loop dies halfway
        # through the record and writes a truncated catalogue that looks like a short archive.
        for attempt in range(5):
            r = requests.get(ODATA, params={"$filter": flt, "$expand": "Attributes",
                                            "$top": page, "$skip": skip}, timeout=300)
            if r.ok:
                break
            log.warning("  CDSE %d at skip=%d, retry %d/5", r.status_code, skip, attempt + 1)
            time.sleep(5 * (attempt + 1))
        r.raise_for_status()
        batch = r.json().get("value", [])
        if not batch:
            break
        for p in batch:
            a = {x["Name"]: x["Value"] for x in p.get("Attributes", [])}
            rows.append({
                "name": p["Name"],
                "datetime": pd.to_datetime(p["ContentDate"]["Start"]).tz_localize(None),
                "product_type": a.get("productType"),
                "orbit": a.get("orbitDirection"),
                "rel_orbit": a.get("relativeOrbitNumber"),
                "polarisation": a.get("polarisationChannels"),
                "platform": p["Name"][:3],
            })
        log.info("  fetched %d products", len(rows))
        skip += page
        if len(batch) < page:
            break
        time.sleep(pause)

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["acq"] = df["datetime"].dt.floor("min")
    df = (df.sort_values("datetime")
            .drop_duplicates(subset=["acq"], keep="first")
            .reset_index(drop=True))
    df["date"] = df["acq"].dt.normalize()
    return df


def load_catalogue(path: Path = CATALOGUE, *, refresh: bool = False) -> pd.DataFrame:
    if path.exists() and not refresh:
        df = pd.read_csv(path, parse_dates=["datetime", "acq", "date"])
        log.info("catalogue from %s (%d acquisitions)", path, len(df))
        return df
    log.info("querying CDSE catalogue (unauthenticated) for Sentinel-1 IW GRDH...")
    df = fetch_acquisitions()
    if not df.empty:
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(path, index=False)
        log.info("wrote %s", path)
    return df


def wind_at(acq: pd.Series, wind: pd.Series) -> pd.Series:
    """ERA5 10 m wind speed **interpolated to each acquisition instant**, m/s.

    Linear in time between the bracketing hourly steps. Returns NaN where the store has no
    bracketing pair, and the caller reports that count rather than dropping it silently — an
    acquisition whose wind is unknown is not an acquisition outside the window.
    """
    w = wind.sort_index()
    w = w[~w.index.duplicated(keep="first")]
    targets = pd.DatetimeIndex(acq)
    union = w.index.union(targets)
    # limit_area="inside" refuses to extrapolate past the ends of the ERA5 store, and
    # limit=2 refuses to bridge a gap wider than the 4-hour blocks the store was fetched in.
    interp = w.reindex(union).interpolate(method="time", limit=2, limit_area="inside")
    return pd.Series(interp.reindex(targets).to_numpy(), index=acq.index, name="wind_ms")


def _in(w: pd.Series, lo: float, hi: float) -> pd.Series:
    return (w >= lo) & (w <= hi)


def per_year(df: pd.DataFrame, window: str = PRIMARY) -> pd.DataFrame:
    lo, hi = WIND_WINDOWS[window]
    y = df["acq"].dt.year
    ok = _in(df["wind_ms"], lo, hi)
    out = pd.DataFrame({
        "acquisitions": df.groupby(y).size(),
        "wind_known": df.groupby(y)["wind_ms"].count(),
        "usable": ok.groupby(y).sum(),
    })
    out["usable_share"] = out["usable"] / out["wind_known"].replace(0, np.nan)
    out["median_wind"] = df.groupby(y)["wind_ms"].median()
    return out


def per_month(df: pd.DataFrame, window: str = PRIMARY) -> pd.DataFrame:
    """The seasonal-hole check. §1.1 registers this as the load-bearing output."""
    lo, hi = WIND_WINDOWS[window]
    m = df["acq"].dt.month
    ok = _in(df["wind_ms"], lo, hi)
    out = pd.DataFrame({
        "acquisitions": df.groupby(m).size(),
        "usable": ok.groupby(m).sum(),
        "median_wind": df.groupby(m)["wind_ms"].median(),
        "share_below_lo": (df["wind_ms"] < lo).groupby(m).mean(),
        "share_above_hi": (df["wind_ms"] > hi).groupby(m).mean(),
    })
    out["usable_share"] = out["usable"] / df.groupby(m)["wind_ms"].count()
    # Usable scenes a year in this calendar month, which is the number a monitoring cadence needs.
    n_years = df["acq"].dt.year.nunique()
    out["usable_per_year"] = out["usable"] / n_years
    return out[["acquisitions", "usable", "usable_share", "usable_per_year",
                "median_wind", "share_below_lo", "share_above_hi"]]


def per_pass(df: pd.DataFrame, window: str = PRIMARY) -> pd.DataFrame:
    """Ascending (~18:40 local) against descending (~06:40 local) — opposite ends of the sea breeze."""
    lo, hi = WIND_WINDOWS[window]
    ok = _in(df["wind_ms"], lo, hi)
    g = df.groupby(df["orbit"])
    return pd.DataFrame({
        "acquisitions": g.size(),
        "usable": ok.groupby(df["orbit"]).sum(),
        "usable_share": ok.groupby(df["orbit"]).mean(),
        "median_wind": g["wind_ms"].median(),
        "local_hour": g["acq"].apply(lambda s: round(float(s.dt.hour.median()) + 3, 1)),
    })


def complete_years(df: pd.DataFrame) -> list[int]:
    """Calendar years fully inside the record. The kill condition is a median over these only.

    A part-year at either end would drag the median down for a reason that has nothing to do with
    wind — the same shape of error as counting a never-downloaded year as an observed zero.
    """
    first, last = df["acq"].min(), df["acq"].max()
    return [y for y in sorted(df["acq"].dt.year.unique())
            if pd.Timestamp(year=y, month=1, day=1) >= first.normalize()
            and pd.Timestamp(year=y, month=12, day=31) <= last.normalize()]


def verdict(df: pd.DataFrame, window: str = PRIMARY) -> tuple[str, str]:
    """§1.1's kill condition, applied literally: median usable scenes over complete years."""
    yrs = complete_years(df)
    tab = per_year(df, window)
    usable = tab.loc[tab.index.isin(yrs), "usable"]
    if usable.empty:
        return "UNDECIDABLE", "no complete calendar year in the record"
    med = float(usable.median())
    worst = int(usable.min())
    if med < MIN_USABLE_PER_YEAR:
        return ("FAIL", (f"median {med:.0f} usable scenes/yr over {len(yrs)} complete years "
                         f"is below the registered {MIN_USABLE_PER_YEAR}"))
    return ("PASS", (f"median {med:.0f} usable scenes/yr over {len(yrs)} complete years clears "
                     f"the registered {MIN_USABLE_PER_YEAR} (worst year {worst})"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--refresh-catalogue", action="store_true")
    p.add_argument("--out", default=str(config.PROCESSED / "s1_wind_window.csv"))
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 170, "display.float_format", lambda v: f"{v:.3f}")

    from ..ingest.era5_aux import load_wind_speed

    df = load_catalogue(refresh=args.refresh_catalogue)
    if df.empty:
        print("no Sentinel-1 acquisitions returned — check connectivity or the AOI")
        return 2
    wind = load_wind_speed()
    df["wind_ms"] = wind_at(df["acq"], wind)
    df.to_csv(args.out, index=False)

    known = int(df["wind_ms"].notna().sum())
    print("\n" + "=" * 96)
    print("GATE C1 — the Sentinel-1 wind window over the Jordanian coast")
    print("=" * 96)
    print(f"AOI point {AOI_POINT}   registered {Path('docs/preregistrations/three-variables-preregistration.md')} §1.1")
    print(f"{len(df)} distinct acquisitions, {df['acq'].min().date()} .. {df['acq'].max().date()}")
    print(f"platforms {dict(df['platform'].value_counts())}   "
          f"relative orbits {sorted(pd.to_numeric(df['rel_orbit'], errors='coerce').dropna().unique().astype(int))}")
    print(f"ERA5 wind resolved at {known} of {len(df)} acquisitions "
          f"({known / len(df):.1%}); {len(df) - known} unresolved and NOT counted as outside")
    print(f"ERA5 store spans {wind.index.min()} .. {wind.index.max()}")

    print(f"\n--- wind-speed distribution at the overpass instant (n = {known}) ---")
    q = df["wind_ms"].describe(percentiles=[0.05, 0.25, 0.5, 0.75, 0.95])
    print(q.to_string())

    print("\n--- the three registered windows (verdict uses the PRIMARY only) ---")
    rows = {}
    for label, (lo, hi) in WIND_WINDOWS.items():
        ok = _in(df["wind_ms"], lo, hi)
        yrs = complete_years(df)
        tab = per_year(df, label)
        u = tab.loc[tab.index.isin(yrs), "usable"]
        rows[label] = {"share_in_window": float(ok.sum() / known),
                       "usable_total": int(ok.sum()),
                       "median_usable_per_complete_year": float(u.median()),
                       "min_usable_per_complete_year": float(u.min())}
    print(pd.DataFrame(rows).T.to_string())

    print(f"\n--- per year, {PRIMARY} m/s ---")
    print(per_year(df).to_string())

    print(f"\n--- PER MONTH: does the wind window have a seasonal hole? ({PRIMARY} m/s) ---")
    print(per_month(df).to_string())

    print(f"\n--- ascending vs descending pass ({PRIMARY} m/s) ---")
    print(per_pass(df).to_string())

    tag, why = verdict(df)
    print(f"\n{'=' * 96}\nVERDICT: {tag}\n  {why}\n{'=' * 96}")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

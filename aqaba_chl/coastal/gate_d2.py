"""Gate D2 — does the change detection find coastal works, and can it be controlled at all?

    python -m aqaba_chl.coastal.gate_d2                 # feasibility + before-after
    python -m aqaba_chl.coastal.gate_d2 --sensor landsat

Registered in ``docs/preregistrations/three-variables-preregistration.md`` §2.3, amended §2.3a (``bf40181``),
§2.3b (``b8aefa8``) and **§2.3c (``9570da6``)**, each before the statistic it governs.

TWO PARTS, AND THE FIRST IS A RESULT RATHER THAN A METHOD
---------------------------------------------------------
::

    Part 1   CAN a spatial control exist on this coastline?      -> arithmetic. Answer: NO.
    Part 2   each site against ITS OWN HISTORY                   -> the test that replaces it

**Part 1 is the transferable finding.** A null box of radius *r* avoids a works site of radius
*R_i* only if its centre lies more than *r + R_i* away, so each site removes ``2(r + R_i)`` of
usable coastline and a single disjoint draw needs::

    L_coast  >  2·k·r + 2·Σ R_i

Jordan: **33.0 km required against 29.2 km of shoreline measured.** The spatial test was
*unavailable* before any statistic was computed — see :func:`null_feasibility`. That is a Layer 1
result about **every state whose coastline is not long relative to its developments**, not a fact
about Aqaba.

**Part 2 cannot be contaminated, by construction.** The control is the same pixels at an earlier
time, so there is no neighbouring stretch to borrow from and nothing to exclude. 42 years of
Landsat give decades of clean "before" for any recent project.

⚠ **The known-works list was committed before any change map was opened** (``71c358f``), and its
dates come from public sources, recorded in :data:`KNOWN_WORKS` and in the registration.

⚠ **This module has had three specifications and each move was a validity failure**, not an
unwelcome answer — see the registration's table. A bar that is demonstrably broken can be moved; a
bar that merely gave a result we disliked cannot.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd

from . import composites as C
from . import gate_d1

log = logging.getLogger(__name__)

#: Coastal works on the Jordanian shore. Assembled **before** any change map was inspected, and
#: re-dated in §2.3c from the sources below.
#:
#: ⚠ ``lon``/``lat`` are the published or gazetteer position of the works, never a position read
#: off a change map. ``radius_km`` is a generous footprint, because a port occupies kilometres and
#: a point coordinate for one is a label rather than a boundary.
#:
#: ⚠ **Marsa Zayed's start moved 2024 → 2025** on the primary source: the first-phase foundation
#: stone was laid in 2025. Al Maabar describes the project as under implementation since 2024, so
#: 2024 is carried as ``start_year_alt`` and both are reported. Getting this wrong by a year is
#: not cosmetic — it is the difference between a pre-window and a post-window.
KNOWN_WORKS = pd.DataFrame([
    {
        "name": "Aqaba New Port",
        "lon": 34.9750, "lat": 29.3900, "radius_km": 3.0,
        "start_year": 2013, "end_year": 2014, "start_year_alt": 2013,
        "what": "relocation to the southern industrial zone: four berths, 800 m of quay wall, "
                "breakwater, revetment, intake/outfall pipes; 800,000 m3 dredged and reclaimed",
        "source": "BAM International / MAG, completed June 2014 (BAM press release; "
                  "Dredging Today 2014-06-03; Construction Week Online site visit)",
    },
    {
        "name": "Aqaba Container Terminal berth expansion",
        "lon": 34.9950, "lat": 29.4750, "radius_km": 2.0,
        "start_year": 2011, "end_year": 2013, "start_year_alt": 2011,
        "what": "quay 540 -> 1,000 m (+460 m), six new cranes, capacity to ~1.2 M TEU",
        "source": "$140 m, BAM International / MAG; 200 m milestone 2013-03-11 (CGR Group); "
                  "completed end 2013 (Oxford Business Group, Jordan 2015)",
    },
    {
        "name": "Marsa Zayed",
        "lon": 35.0000, "lat": 29.5150, "radius_km": 2.5,
        "start_year": 2025, "end_year": 2026, "start_year_alt": 2024,
        "what": "old main port shut down and demolished; mixed-use waterfront development "
                "including ~300 marina berths",
        "source": "first-phase foundation stone laid 2025 by King Abdullah II (Royal Hashemite "
                  "Court; Jordan Times); Al Maabar describes implementation since 2024",
    },
])

#: Registered §2.3c.
WINDOW_L = 3

#: Registered §2.3a/b, retained for Part 1's measurement only.
N_NULL_BOXES = 200
NULL_PCTL = 95.0
SEED = 20260807
EXCLUSIONS = ("centre", "overlap")


def _grid_index(ds, lon: float, lat: float) -> tuple[int, int]:
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", C.EPSG, always_xy=True)
    x, y = tr.transform(lon, lat)
    return int(np.abs(ds["y"].values - y).argmin()), int(np.abs(ds["x"].values - x).argmin())


def _site_slice(ds, w) -> tuple[slice, slice]:
    res_km = float(ds.attrs["res_m"]) / 1000.0
    rr, cc = _grid_index(ds, w["lon"], w["lat"])
    rad = round(w["radius_km"] / res_km)
    return (slice(max(0, rr - rad), rr + rad), slice(max(0, cc - rad), cc + rad))


# --------------------------------------------------------------------------------------
# Part 1 — can a spatial control exist here at all?  Registered §2.3c Part 1
# --------------------------------------------------------------------------------------

def shoreline_km(ds, strips: dict) -> float:
    """Path length of the **eastern** shoreline, km, walked one image row at a time.

    ⚠ Resolution-dependent by a few per cent through staircasing, which is why it is reported per
    sensor and never as a single number. Both agree with the published ~27 km of Jordanian coast.
    """
    res_km = float(ds.attrs["res_m"]) / 1000.0
    gulf = strips["gulf"]
    cols = [np.flatnonzero(gulf[i]).max() for i in range(gulf.shape[0]) if gulf[i].any()]
    if len(cols) < 2:
        return 0.0
    dx = np.abs(np.diff(np.asarray(cols))) * res_km
    return float(np.sum(np.hypot(dx, np.full(len(dx), res_km))))


def null_feasibility(ds, strips: dict, works: pd.DataFrame = KNOWN_WORKS) -> pd.Series:
    """**The Layer 1 finding.** Is a disjoint spatial null geometrically possible on this coast?

    Registered §2.3c Part 1. This is arithmetic on the works footprint and the coastline length —
    it opens no change map and depends on no threshold, which is precisely why it generalises.
    """
    L = shoreline_km(ds, strips)
    r = float(works["radius_km"].max())
    sum_R = float(works["radius_km"].sum())
    k = len(works)
    required = 2.0 * k * r + 2.0 * sum_R
    out = {
        "shoreline_km": L,
        "n_works": k,
        "sum_works_radius_km": sum_R,
        "null_box_radius_km": r,
        "required_km_for_ONE_disjoint_draw": required,
        "shortfall_km": required - L,
        "feasible": bool(L > required),
    }
    for ex in EXCLUSIONS:
        shares = [null_centres(ds, strips, w["radius_km"], works, ex)[2]
                  for _, w in works.iterrows()]
        out[f"coast_removed_{ex}_min"] = float(min(shares))
        out[f"coast_removed_{ex}_max"] = float(max(shares))
    return pd.Series(out)


def null_centres(ds, strips: dict, radius_km: float, works: pd.DataFrame,
                 exclude: str) -> tuple[np.ndarray, np.ndarray, float]:
    """Candidate box centres on the baseline shoreline, and the share the rule removed.

    ``exclude="centre"``   §2.3a: drop centres inside a works radius. **Contaminated** — most
                           surviving boxes still OVERLAP a works site.
    ``exclude="overlap"``  §2.3b: drop centres within (box radius + works radius), so no box
                           touches a works site. Leaves only the least-developed coast.
    """
    from scipy import ndimage

    res_km = float(ds.attrs["res_m"]) / 1000.0
    shore = strips["gulf"] & ~ndimage.binary_erosion(strips["gulf"])
    ys, xs = np.nonzero(shore)
    if not len(ys):
        return ys, xs, 0.0
    rad = round(radius_km / res_km)
    keep = np.ones(len(ys), dtype=bool)
    for _, w in works.iterrows():
        wr, wc = _grid_index(ds, w["lon"], w["lat"])
        wrad = round(w["radius_km"] / res_km)
        reach = wrad if exclude == "centre" else wrad + rad
        keep &= ~((np.abs(ys - wr) <= reach) & (np.abs(xs - wc) <= reach))
    return ys[keep], xs[keep], float(1.0 - keep.mean())


# --------------------------------------------------------------------------------------
# Part 2 — each site against its own history.  Registered §2.3c Part 2
# --------------------------------------------------------------------------------------

def _majority_water(is_water: np.ndarray, idx: list[int]) -> np.ndarray:
    """Majority water class over the composites in one window."""
    return is_water[idx].mean(axis=0) > 0.5


def _metric1(is_water: np.ndarray, a: list[int], b: list[int], mask: np.ndarray) -> float:
    """Fraction of ``mask`` pixels whose majority water class differs between windows a and b."""
    if not mask.any():
        return float("nan")
    flip = _majority_water(is_water, a) != _majority_water(is_water, b)
    return float(flip[mask].mean())


def _metric2(ndbi: np.ndarray, a: list[int], b: list[int], mask: np.ndarray) -> float:
    """Fraction of ``mask`` pixels whose window-b mean NDBI departs > 3 window-a sd.

    ⚠ A pixel whose window-a sd is ~0 would flag on any change, so the sd is floored at the median
    window-a sd **over the site's own pixels** — the same construction Gate D1 registered, and
    applied identically to the treatment pair and to every placebo pair, so whatever it does it
    does equally to both.
    """
    if not mask.any():
        return float("nan")
    with np.errstate(invalid="ignore"):
        mu_a = np.nanmean(ndbi[a], axis=0)
        sd_a = np.nanstd(ndbi[a], axis=0, ddof=1) if len(a) > 1 else np.zeros_like(mu_a)
        mu_b = np.nanmean(ndbi[b], axis=0)
    floor = float(np.nanmedian(sd_a[mask]))
    if not np.isfinite(floor) or floor <= 0:
        floor = float(np.nanmedian(sd_a[np.isfinite(sd_a)])) if np.isfinite(sd_a).any() else 1e-4
    sd_eff = np.maximum(np.nan_to_num(sd_a, nan=floor), max(floor, 1e-6))
    with np.errstate(invalid="ignore"):
        dep = np.abs(mu_b - mu_a) > (gate_d1.NDBI_SIGMA * sd_eff)
    dep &= np.isfinite(mu_a) & np.isfinite(mu_b)
    return float(dep[mask].mean())


def _windows(years: np.ndarray, start_year: int, end_year: int, L: int
             ) -> tuple[list[int], list[int], int]:
    """Registered §2.3c: pre = L composites before ``start_year``; post = first L at/after end+1.

    Returns (pre_idx, post_idx, L_used). ``L_used`` shrinks only when the post-period is shorter
    than L, and the pre window is then matched to it — the registration requires equal lengths.
    """
    pre_all = [i for i, y in enumerate(years) if y < start_year]
    post_all = [i for i, y in enumerate(years) if y >= end_year + 1]
    if not post_all:                       # ongoing project: post starts at works_start
        post_all = [i for i, y in enumerate(years) if y >= start_year]
    if not pre_all or not post_all:
        return [], [], 0
    L_used = min(L, len(post_all), len(pre_all))
    return pre_all[-L_used:], post_all[:L_used], L_used


def _placebo_pairs(years: np.ndarray, start_year: int, L: int) -> list[tuple[list[int], list[int]]]:
    """Every adjacent non-overlapping (L, L) window pair lying entirely before ``start_year``."""
    pre = [i for i, y in enumerate(years) if y < start_year]
    return [(pre[s:s + L], pre[s + L:s + 2 * L])
            for s in range(len(pre) - 2 * L + 1)]


def before_after(ds, strips: dict, works: pd.DataFrame = KNOWN_WORKS,
                 use_alt_start: bool = False) -> pd.DataFrame:
    """Registered §2.3c Part 2: each site against its own history, placebo-calibrated."""
    years = ds["year"].values
    is_water = ds["ndwi"].values > gate_d1.NDWI_WATER
    ndbi = ds["ndbi"].values
    reserve = C.reserve_mask(ds)  # noqa: F841 — reported by Gate D1, not needed here

    rows = []
    for _, w in works.iterrows():
        s0 = int(w["start_year_alt"] if use_alt_start else w["start_year"])
        s1 = int(w["end_year"])
        sl = _site_slice(ds, w)

        site_water = np.zeros_like(strips["shore_zone"])
        site_water[sl] = True
        m1_mask = site_water & strips["shore_zone"]
        m2_mask = site_water & strips["coastal"]

        row = {"name": w["name"], "works": f"{s0}-{s1}",
               "site_shore_px": int(m1_mask.sum()), "site_land_px": int(m2_mask.sum())}

        pre, post, L = _windows(years, s0, s1, WINDOW_L)
        if not L:
            row["status"] = "NOT APPLICABLE — no pre-period in this sensor's record"
            rows.append(row)
            continue
        pairs = _placebo_pairs(years, s0, L)
        row |= {"L": L,
                "pre": f"{years[pre[0]]}-{years[pre[-1]]}",
                "post": f"{years[post[0]]}-{years[post[-1]]}",
                "n_placebo": len(pairs)}

        for tag, fn, mask in (("m1", _metric1, m1_mask), ("m2", _metric2, m2_mask)):
            arr = is_water if tag == "m1" else ndbi
            treat = fn(arr, pre, post, mask)
            plac = np.array([fn(arr, a, b, mask) for a, b in pairs], dtype="float64")
            plac = plac[np.isfinite(plac)]
            pmax = float(plac.max()) if plac.size else np.nan
            pmed = float(np.median(plac)) if plac.size else np.nan
            row |= {
                f"{tag}_treatment": treat,
                f"{tag}_placebo_max": pmax,
                f"{tag}_placebo_median": pmed,
                f"{tag}_over_max": treat / pmax if pmax and np.isfinite(pmax) and pmax > 0 else np.nan,
                f"{tag}_over_median": treat / pmed if pmed and np.isfinite(pmed) and pmed > 0 else np.nan,
                f"{tag}_detected": bool(np.isfinite(treat) and np.isfinite(pmax) and treat > pmax),
            }
        row["detected"] = bool(row.get("m1_detected") or row.get("m2_detected"))
        row["status"] = "DETECTED" if row["detected"] else "not detected"
        rows.append(row)
    return pd.DataFrame(rows)


def verdict(tab: pd.DataFrame) -> tuple[str, str]:
    """§2.3's kill condition, on a design §2.3c Part 2 makes impossible to contaminate."""
    testable = tab[tab["status"].isin(["DETECTED", "not detected"])]
    if testable.empty:
        return ("NOT APPLICABLE",
                "no site has a pre-period in this sensor's record")
    hit = testable[testable["detected"]]
    if len(hit) == len(testable):
        return ("PASS", (f"all {len(testable)} testable sites exceed every quiet-period change "
                         "their own footprint has ever shown"))
    if hit.empty:
        return ("FAIL", (f"none of {len(testable)} testable sites exceeds its own placebo maximum "
                         "— and this design cannot be contaminated, so the kill condition is met "
                         "on the merits"))
    return ("PARTIAL", (f"{len(hit)} of {len(testable)} sites detected: "
                        f"{', '.join(hit['name'])}. The rest bound what the method can attribute"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--sensor", choices=("s2", "landsat", "both"), default="both")
    p.add_argument("--alt-start", action="store_true",
                   help="use the registered sensitivity start dates (Marsa Zayed 2024)")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 210, "display.float_format", lambda v: f"{v:.4f}")

    print("=" * 104)
    print("GATE D2 — coastal works: can the change be controlled, and is it detected?")
    print("=" * 104)
    print("Registered docs/preregistrations/three-variables-preregistration.md §2.3c (9570da6), before any statistic")
    print("\n--- known works, dated from public sources BEFORE any change map was opened ---")
    for _, w in KNOWN_WORKS.iterrows():
        alt = "" if w["start_year_alt"] == w["start_year"] else f"  (sensitivity start {w['start_year_alt']})"
        print(f"\n  {w['name']}  {w['start_year']}-{w['end_year']}{alt}")
        print(f"      at      : {w['lat']:.4f} N, {w['lon']:.4f} E  (+/- {w['radius_km']:.1f} km)")
        print(f"      what    : {w['what']}")
        print(f"      source  : {w['source']}")

    for sensor in (("landsat", "s2") if args.sensor == "both" else (args.sensor,)):
        ds = C.build(sensor)
        strips = gate_d1.build_strips(ds)
        print(f"\n{'=' * 104}\n{sensor.upper()}  {int(ds['year'].min())}-{int(ds['year'].max())}, "
              f"{ds.sizes['year']} annual composites at {ds.attrs['res_m']:.0f} m")

        print("\n--- PART 1 · can a disjoint spatial null exist on this coastline? (§2.3c) ---")
        feas = null_feasibility(ds, strips)
        print(feas.to_string())
        print(f"\n    L_coast > 2*k*r + 2*sum(R_i)   ->   "
              f"{feas['shoreline_km']:.1f} km available vs "
              f"{feas['required_km_for_ONE_disjoint_draw']:.1f} km required   "
              f"==> {'FEASIBLE' if feas['feasible'] else 'NOT FEASIBLE'}")
        print("    ⚠ Layer 1 finding: spatial controls are unavailable for coastal change")
        print("      detection in a country whose coastline is not long relative to its")
        print("      developments. The inequality is the test any such state can apply first.")

        print("\n--- PART 2 · each site against its OWN history (§2.3c) ---")
        tab = before_after(ds, strips, use_alt_start=args.alt_start)
        cols = [c for c in ["name", "works", "L", "pre", "post", "n_placebo",
                            "m1_treatment", "m1_placebo_max", "m1_over_max",
                            "m2_treatment", "m2_placebo_max", "m2_over_max", "status"]
                if c in tab.columns]
        print(tab[cols].to_string(index=False))

        tag, why = verdict(tab)
        print(f"\n  VERDICT ({sensor}): {tag}\n    {why}")

    print("\n⚠ Part 2's control is the same pixels at an earlier time, so the contamination that")
    print("  killed §2.3a/b cannot arise. A negative here is a negative on the merits.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""The six project-specific checks — the ones no QC library ships, because we learned them here.

Each function takes a series (or a pair of them) and returns a verdict dict with a ``flag``, the
numbers behind it, and a one-line ``verdict`` string fit to print. **None of them deletes data.**

⚠ Read :data:`aqaba_chl.qc.PROJECT_CHECKS` for the incident behind each. A check whose provenance
has been forgotten is the first thing to get "simplified" away.
"""

from __future__ import annotations

from itertools import pairwise

import numpy as np
import pandas as pd

from . import Flag

# ---------------------------------------------------------------------------------------
# 1 · Era / step detection, with the within-era slope test that makes it mean something
# ---------------------------------------------------------------------------------------

def era_step(t: pd.Series, y: pd.Series, era: pd.Series, *,
             n_boot: int = 10_000, seed: int = 20260808, statistic: str = "mean") -> dict:
    """Is the jump between eras an artefact, or the continuation of a trend?

    ⚠⚠ **A CLEAN ANSWER HERE MEANS "NO LEVEL SHIFT", NEVER "NO ARTEFACT".** This function compares
    era *averages*. It is structurally unable to see a series that climbs inside each era and
    resets between them, because a sawtooth produces **equal era means by construction** — it
    returned "no detectable step" on both statistics for the NMP Secchi record while that record
    reset **-1.97 m** at its 2011 observer change. :func:`era_boundary` is the test for that shape
    and must be read beside this one. Every era verdict produced before 2026-08-10 carries this
    limitation, including the Landsat cross-sensor work.

    ⚠⚠ **A step by itself is not evidence of an artefact.** Two eras of a warming record will
    differ in mean simply because time passed. The discriminator, and the whole reason this
    function is not a two-sample t-test, is the **within-era slope**:

    ```text
      step present, within-era slope present   -> the series is trending; the step is the trend
      step present, within-era slope ABSENT    -> nothing inside either era explains the jump
                                                  => ARTEFACT. This is the fluorometer signature.
    ```

    ``era`` labels each observation. Returns the between-era difference with a bootstrap CI, the
    per-era slopes with CIs, and a verdict that names which of the two cases holds.

    ⚠⚠ **``statistic="mean"`` MISSED THE FLUOROMETER BREAK, WHICH IS THE INCIDENT THIS FUNCTION
    WAS WRITTEN FOR — measured 2026-08-09.** Surface fluorescence in the NMP record has a median
    of 9.68 before the break and 0.32 after it, a 30x drop; the 2009-2011 era also carries values
    up to 482 against a median of 0.32, giving it a **standard deviation of 43.9**. A bootstrap on
    the difference of *means* over that tail returns a CI three orders of magnitude wide, spans
    zero, and reports **"no detectable step"** on the exact record whose discontinuity this
    project documented. The standing rule applies to our own code: *a null indicts the
    implementation as well as the hypothesis.*

    ``statistic="median"`` bootstraps the difference of medians instead and finds it. Neither is
    the right default for every stream, so :mod:`aqaba_chl.qc.report` **runs both at every
    boundary and prints both**, and their disagreement is itself reported — a heavy tail that
    hides a step from the mean is a property of the record worth knowing about.
    """
    rng = np.random.default_rng(seed)
    if statistic not in ("mean", "median"):
        raise ValueError(f"statistic must be 'mean' or 'median', not {statistic!r}")
    stat = np.mean if statistic == "mean" else np.median
    df = pd.DataFrame({"t": pd.to_numeric(t), "y": y, "era": era}).dropna()
    labels = list(pd.unique(df.era))
    if len(labels) < 2:
        return {"flag": Flag.NOT_EVALUATED, "verdict": "only one era present — nothing to compare"}

    slopes = {}
    for lab in labels:
        g = df[df.era == lab]
        if len(g) < 10:
            slopes[lab] = None
            continue
        x = (g.t - g.t.min()).to_numpy(float)
        s, i = np.polyfit(x, g.y.to_numpy(float), 1)
        resid = g.y.to_numpy(float) - (s * x + i)
        se = np.sqrt((resid**2).sum() / (len(x) - 2) / ((x - x.mean())**2).sum())
        slopes[lab] = {"slope": float(s), "lo": float(s - 1.96*se), "hi": float(s + 1.96*se),
                       "n": len(x)}

    a, b = labels[0], labels[1]
    ya, yb = df[df.era == a].y.to_numpy(float), df[df.era == b].y.to_numpy(float)
    obs = float(stat(ya) - stat(yb))
    boot = np.array([stat(rng.choice(ya, len(ya), True)) - stat(rng.choice(yb, len(yb), True))
                     for _ in range(n_boot)])
    lo, hi = (float(v) for v in np.percentile(boot, [2.5, 97.5]))

    step_real = lo * hi > 0
    any_slope = any(s and s["lo"] * s["hi"] > 0 for s in slopes.values() if s)
    tag = f" ({statistic})"
    if not step_real:
        flag = Flag.GOOD
        verdict = (f"no LEVEL SHIFT detected{tag} between {a} and {b} — this test compares era "
                   "AVERAGES and cannot see a boundary reset; see checks.era_boundary")
    elif any_slope:
        flag = Flag.SUSPECT
        verdict = (f"step{tag} {obs:+.3f} between {a} and {b}, but a within-era slope exists — "
                   "consistent with a trend, NOT established as an artefact")
    else:
        flag = Flag.FAIL
        verdict = (f"step{tag} {obs:+.3f} between {a} and {b} with NO within-era slope in either "
                   "— the artefact signature")
    return {"flag": flag, "verdict": verdict, "step": obs, "ci": (lo, hi), "statistic": statistic,
            "slopes": slopes, "eras": (a, b)}


# ---------------------------------------------------------------------------------------
# 2 · Two routes to the same quantity
# ---------------------------------------------------------------------------------------

def two_routes(a: pd.Series, b: pd.Series, *, name_a: str = "route A", name_b: str = "route B",
               statistic_a: str | None = None, statistic_b: str | None = None,
               tol: float | None = None) -> dict:
    """Compute both, compare, and refuse the comparison when the two are not the same statistic.

    ⚠⚠ **The estimand guard comes first and it is not a formality.** The standing rule says
    compute both routes and compare; it does **not** license differencing a polygon maximum
    against a regional mean. NOAA CRW's virtual station publishes ``SST_MIN``/``SST_MAX`` and no
    mean at all, so subtracting our Reserve mean from it returns a finite, plausible number that
    is not a bias. Pass ``statistic_a``/``statistic_b`` and this function will **decline** rather
    than return that number.

    Added 2026-08-08 after the CRW product-choice error; before it, every two-route check in this
    project happened to compare like with like and the guard was never needed.
    """
    if statistic_a is not None and statistic_b is not None and statistic_a != statistic_b:
        return {"flag": Flag.FAIL,
                "verdict": f"REFUSED — {name_a} is a {statistic_a} and {name_b} is a "
                           f"{statistic_b}. Different estimands; the difference is not a bias.",
                "comparable": False}

    j = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
    if len(j) < 3:
        return {"flag": Flag.NOT_EVALUATED, "verdict": f"only {len(j)} overlapping values",
                "comparable": True, "n": len(j)}
    d = j.a - j.b
    se = d.std(ddof=1) / np.sqrt(len(d))
    lo, hi = float(d.mean() - 1.96*se), float(d.mean() + 1.96*se)
    agree = lo * hi < 0 if tol is None else abs(d.mean()) <= tol
    return {"flag": Flag.GOOD if agree else Flag.SUSPECT, "comparable": True, "n": len(d),
            "bias": float(d.mean()), "ci": (lo, hi), "rmse": float(np.sqrt((d**2).mean())),
            "verdict": (f"{name_a} − {name_b} = {d.mean():+.4f} [{lo:+.4f}, {hi:+.4f}], n={len(d)}"
                        + ("  — agrees" if agree else "  — DISAGREES, and the reason is a finding"))}


# ---------------------------------------------------------------------------------------
# 3 · Sentinel values masquerading as measurements
# ---------------------------------------------------------------------------------------

#: Values that are real numbers in the file and not measurements. Every one of these has been met
#: in this project or in a source it ingests.
SENTINELS: tuple[float, ...] = (-99999.0, -9999.0, -999.0, -32768.0, -327.68, 9999.0, 99999.0)


def sentinel(y: pd.Series, *, extra: tuple[float, ...] = (), zero_is_suspect: bool = True) -> dict:
    """Count known sentinels, and flag exact zeros as suspect when zero is not a real reading.

    ⚠ **Exact zero is the dangerous one**, because it is inside every plausible range. The 29
    Secchi zeros, the all-zero OPeNDAP arrays and the fluorometer's exact zeros all passed a
    gross-range test. Set ``zero_is_suspect=False`` only for a quantity that genuinely reaches
    zero — and say why where you set it.
    """
    v = pd.to_numeric(y, errors="coerce")
    hits = {float(s): int((v == s).sum()) for s in (*SENTINELS, *extra) if (v == s).any()}
    zeros = int((v == 0).sum()) if zero_is_suspect else 0
    runs = _longest_run(v.to_numpy())
    flag = Flag.FAIL if hits else Flag.SUSPECT if zeros else Flag.GOOD
    bits = [f"{n} x {s:g}" for s, n in hits.items()]
    if zeros:
        bits.append(f"{zeros} exact zeros")
    return {"flag": flag, "hits": hits, "n_zero": zeros, "longest_identical_run": runs,
            "verdict": ("no sentinel values found" if not bits
                        else "sentinel values present: " + ", ".join(bits))}


def _longest_run(a: np.ndarray) -> int:
    """Longest run of identical consecutive values — a flat line no range test would catch."""
    if len(a) == 0:
        return 0
    best = run = 1
    for i in range(1, len(a)):
        run = run + 1 if a[i] == a[i-1] else 1
        best = max(best, run)
    return int(best)


# ---------------------------------------------------------------------------------------
# 4 · Grid resolution versus instrument resolution
# ---------------------------------------------------------------------------------------

def grid_vs_instrument(grid_res_m: float, instrument_res_m: float, *,
                       area_km2: float | None = None) -> dict:
    """Is the product delivered finer than the instrument actually resolves?

    ⚠ **Nothing in the file says so.** Landsat surface temperature ships on the 30 m optical grid
    from a 100 m thermal instrument; counting "pixels" on the delivered grid overstated a Reserve
    census by 12.8x. The same trap sits in every resampled product, and the only defence is to
    carry the instrument's true footprint separately from the file's grid spacing.
    """
    ratio = (instrument_res_m / grid_res_m) ** 2
    out = {"grid_res_m": grid_res_m, "instrument_res_m": instrument_res_m,
           "independent_samples_per_grid_cell": 1.0 / ratio if ratio else float("nan"),
           "pixel_count_inflation": ratio}
    if area_km2 is not None:
        out["cells_on_grid"] = area_km2 * 1e6 / grid_res_m**2
        out["independent_cells"] = area_km2 * 1e6 / instrument_res_m**2
    if grid_res_m >= instrument_res_m:
        out |= {"flag": Flag.GOOD, "verdict": "grid is no finer than the instrument — counts are honest"}
    else:
        out |= {"flag": Flag.FAIL,
                "verdict": (f"grid {grid_res_m:g} m is finer than the {instrument_res_m:g} m "
                            f"instrument — a pixel count on this grid overstates by {ratio:.1f}x")}
    return out


# ---------------------------------------------------------------------------------------
# 5 · A declared CRS is metadata, and metadata lies
# ---------------------------------------------------------------------------------------

def declared_crs(points, declared: str | int, *, expect_lon: tuple[float, float],
                 expect_lat: tuple[float, float], candidates: tuple[str | int, ...] = ()) -> dict:
    """Transform the coordinates and check they land where the source says they land.

    ⚠ The AMR Management Plan labels its boundary table "UTM coordinates". It is EPSG:3066, Jordan
    Transverse Mercator. Read as UTM it lands ~3,000 km away, which at least fails loudly — the
    case worth fearing is two *plausible* projections a few hundred metres apart. Passing
    ``candidates`` re-runs the test against each so the identification is made by transformation
    rather than by reading the label.
    """
    import pyproj

    def where(crs):
        tr = pyproj.Transformer.from_crs(crs, 4326, always_xy=True)
        xs, ys = tr.transform(*zip(*points))
        xs, ys = np.atleast_1d(xs), np.atleast_1d(ys)
        inside = ((expect_lon[0] <= xs) & (xs <= expect_lon[1])
                  & (expect_lat[0] <= ys) & (ys <= expect_lat[1]))
        return {"crs": str(crs), "lon": (float(xs.min()), float(xs.max())),
                "lat": (float(ys.min()), float(ys.max())), "frac_inside": float(inside.mean())}

    got = where(declared)
    tried = [where(c) for c in candidates]
    ok = got["frac_inside"] > 0.9
    return {"flag": Flag.GOOD if ok else Flag.FAIL, "declared": got, "candidates": tried,
            "verdict": (f"declared CRS {declared} lands {100*got['frac_inside']:.0f}% inside the "
                        f"expected box" + ("" if ok else " — THE LABEL IS WRONG, see candidates"))}


# ---------------------------------------------------------------------------------------
# 6 · Sensor drift and biofouling
# ---------------------------------------------------------------------------------------

def drift(t: pd.Series, y: pd.Series, reference: pd.Series | None = None, *,
          window: int = 30) -> dict:
    """Monotone departure from a reference, or a monotone trend in a quantity that should not.

    Biofouling has a signature that a trend test alone misses: the departure is **one-signed and
    accelerating** until a cleaning event resets it. Without a reference this reduces to a slope
    on the raw series and is much weaker — say which of the two ran.

    [untested] against a real fouled deployment; there is no in-water sensor in this project yet.
    This is the check the sensor team's data will need on arrival, written now so the layer is not
    built in a hurry the week it is first required.
    """
    df = pd.DataFrame({"t": pd.to_numeric(t), "y": y}).dropna().sort_values("t")
    if reference is not None:
        df = df.join(reference.rename("ref"), how="inner").dropna()
        df["y"] = df.y - df.ref
        mode = "departure from reference"
    else:
        mode = "raw slope (no reference — weak)"
    if len(df) < window:
        return {"flag": Flag.NOT_EVALUATED, "mode": mode,
                "verdict": f"only {len(df)} points, need {window}"}
    x = (df.t - df.t.min()).to_numpy(float)
    s, i = np.polyfit(x, df.y.to_numpy(float), 1)
    resid = df.y.to_numpy(float) - (s*x + i)
    se = np.sqrt((resid**2).sum() / (len(x)-2) / ((x - x.mean())**2).sum())
    lo, hi = s - 1.96*se, s + 1.96*se
    return {"flag": Flag.SUSPECT if lo*hi > 0 else Flag.GOOD, "mode": mode,
            "slope": float(s), "ci": (float(lo), float(hi)), "n": len(df),
            "verdict": (f"{mode}: slope {s:+.5g}/unit-time, CI [{lo:+.5g}, {hi:+.5g}]"
                        + (" — one-signed, consistent with drift" if lo*hi > 0 else " — spans zero"))}


# ---------------------------------------------------------------------------------------
# 7 · Boundary discontinuity — the shape era_step is structurally unable to see
# ---------------------------------------------------------------------------------------

def era_boundary(t: pd.Series, y: pd.Series, era: pd.Series, *,
                 n_boot: int = 5_000, seed: int = 20260810, min_n: int = 10) -> dict:
    """Does the series JUMP at the boundary — fitted end of era N against fitted start of era N+1?

    ⚠⚠ **THIS IS A SECOND KIND OF TEST, NOT A SECOND STATISTIC.** :func:`era_step` compares era
    *levels*: two averages, however robustly estimated. That comparison is structurally incapable
    of seeing a series that climbs within each era and resets between them, because **a sawtooth
    produces equal levels by construction** — which is exactly what it did on the NMP Secchi
    record, returning "no detectable step" on both `mean` and `median` while the record reset
    **−1.97 m** at the 2011 observer change.

    ```text
      LEVEL SHIFT      era means differ            -> era_step sees it (on the right statistic)
      BOUNDARY RESET   era means AGREE, the fitted
                       endpoints do not            -> only this function sees it
    ```

    ⚠⚠ **The general rule, and it is sharper than the standing one.** *A null indicts the
    implementation* — and **an implementation that cannot represent a class of artefact returns a
    null for every instance of it.** That is not a bug to fix once; it is an incompleteness in the
    battery, and it will keep producing confident negatives until the battery covers the shape.
    Two shapes are now covered. There is no reason to believe two is all of them.

    Each era is fitted independently; the two fits are evaluated at the shared boundary and the
    difference bootstrapped by resampling **within** each era. A CI excluding zero is a reset.
    """
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({"t": pd.to_numeric(t), "y": y, "era": era}).dropna().sort_values("t")
    labels = list(pd.unique(df.era))
    if len(labels) < 2:
        return {"flag": Flag.NOT_EVALUATED, "verdict": "only one era present — no boundary"}

    out, worst = [], Flag.GOOD
    for a, b in pairwise(labels):
        ga, gb = df[df.era == a], df[df.era == b]
        if len(ga) < min_n or len(gb) < min_n:
            out.append({"eras": (a, b), "reset": None,
                        "verdict": f"{a}->{b}: too few points ({len(ga)}, {len(gb)})"})
            continue
        # The boundary is the midpoint between the last of era A and the first of era B.
        bound = (float(ga.t.max()) + float(gb.t.min())) / 2.0

        def at(g, x):
            s, i = np.polyfit(g.t.to_numpy(float), g.y.to_numpy(float), 1)
            return float(s * x + i)

        reset = at(gb, bound) - at(ga, bound)
        boot = np.array([
            at(gb.sample(len(gb), replace=True, random_state=int(rng.integers(1 << 31))), bound)
            - at(ga.sample(len(ga), replace=True, random_state=int(rng.integers(1 << 31))), bound)
            for _ in range(n_boot)])
        lo, hi = (float(v) for v in np.percentile(boot, [2.5, 97.5]))
        real = lo * hi > 0
        worst = max(worst, Flag.FAIL if real else Flag.GOOD, key=lambda f: (f == Flag.FAIL, f))
        out.append({
            "eras": (a, b), "reset": reset, "ci": (lo, hi),
            "verdict": (f"{a}->{b}: RESET {reset:+.3f} at the boundary, CI [{lo:+.3f}, {hi:+.3f}] "
                        "— the fitted eras do not meet" if real else
                        f"{a}->{b}: no boundary reset ({reset:+.3f}, CI spans zero)")})

    real = [o for o in out if o.get("reset") is not None and o.get("ci")
            and o["ci"][0] * o["ci"][1] > 0]
    return {
        "flag": worst, "boundaries": out,
        "verdict": (f"{len(real)} of {len(out)} boundaries show a RESET the era means cannot show"
                    if real else "no boundary reset at any era transition"),
    }

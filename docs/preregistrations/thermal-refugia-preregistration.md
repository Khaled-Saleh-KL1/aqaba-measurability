# Pre-registration — Variable H, thermal refugia inside the gazetted Reserve

**Registered:** 2026-08-09, **before** any scene was read over the Reserve.
**Run it:** `python -m aqaba_chl.thermal.refugia`
**Implements:** foundation brief §5 H · [multi-source-foundation-brief.md](../briefs/multi-source-foundation-brief.md) §B3
**Owns:** the region, the scale, the statistic, and the four kill conditions — all fixed here.
**Does not own:** the result (RESULTS.md) · the noise floor
([thermal-pixel-noise-preregistration.md](thermal-pixel-noise-preregistration.md)) · the Reserve
geometry ([`aqaba_chl/benthic/reserve.py`](../../aqaba_chl/benthic/reserve.py)).

---

## 0. The question, and the reason it is not obviously answerable

*Which parts of the Reserve run consistently cooler, and how stable is that pattern?*

The brief calls this "cheap, fully ours, and now unblocked". Two of those are true. The third
deserves a number before any map is drawn, because **the gazetted marine area is a 350 m-wide
band** and the instrument that would map it has a **100 m footprint**. Three cells across, at
best, and the outermost of those touches the shore.

That is not a reason to skip it. It is the reason Gate H1 is a **census**, and the census runs
before any temperature is averaged.

```text
  H1  IS THERE ANYTHING TO MAP?     how many independent cells fall inside the gazetted band,
                                    at each distance from land? Cheap. Runs first.
  H2  DOES THE PATTERN EXCEED       mean per-cell anomaly from the scene mean, bootstrapped
      THE NOISE FLOOR?              over scenes, against the 0.112 K per-pixel floor
  H3  IS IT STABLE?                 split by year parity, correlate the two maps
```

---

## 1. The region — the gazetted polygon, and nothing wider

⚠ **Every earlier thermal gate used an 84.9 km² stretch box; the gazetted marine area is
2.713 km².** Gates B1, B2 and D1 are scoped wrongly and the foundation brief lists the correction
as outstanding. This variable is scoped to the gazetted band from its first line:

- the marine band is built by [`reserve.marine_band()`](../../aqaba_chl/benthic/reserve.py), which
  already handles the two traps that region has produced — distance measured to the **eastern
  (Jordanian) land only**, and from the **largest connected water body only**, so the Tala Bay
  marina cannot act as shoreline;
- the water mask is the **Landsat QA water bit**, from the scenes themselves, requiring a pixel to
  be water in **≥ 50%** of usable scenes. Fixed here.

## 2. The scale — 120 m, and never finer

| | |
| --- | --- |
| delivered grid | 30 m |
| TIRS instrument footprint | 100 m |
| **aggregation used** | **120 m** (4 × 30 m) |

⚠ **90 m would be finer than the instrument resolves** and would manufacture correlated cells,
inflate the cell count, and understate the spatial spread — the `grid_vs_instrument` failure this
project already met at 11.1×. 120 m is the nearest whole multiple of the delivered grid that is
**not finer** than the footprint, and it matches the archive's common aggregation.

## 3. The statistic — a per-scene anomaly from that scene's own Reserve mean

For each usable scene, each 120 m cell's value minus the mean of all usable cells in the band
**in that scene**. Then the mean of that anomaly per cell across scenes.

**Why this and not an absolute mean.** Scene-to-scene variation in season, atmosphere and
calibration is common-mode across the Reserve at this size and cancels exactly in a within-scene
anomaly. It also means:

⚠ **A uniform cross-sensor offset cancels identically.** The measured L8 − L9 step of +0.276 K is
constant across the scene, so it leaves the within-scene anomaly untouched. **This variable does
not need the cross-sensor correction that Variable G is blocked on**, and that is a property of
the statistic, not luck. A *spatially varying* offset would not cancel, and nothing here can rule
one out.

## 4. Fixed parameters — none tuned after the fact

| Parameter | Value |
| --- | --- |
| platforms | Landsat 8 and 9 only (TIRS) |
| span | 2013-04-08 → present |
| scene cloud prefilter | `eo:cloud_cover < 20` (inherited, for comparability) |
| aggregation | 120 m, blocks ≥ 99% clean |
| water mask | QA water bit in ≥ 50% of usable scenes |
| minimum cells per scene | 20 in the band, else the scene is rejected |
| minimum scenes per cell | 30, else the cell is not mapped |
| bootstrap | 10,000 resamples **of scenes**, seed 20260809 |
| noise floor | 0.112 K per pixel (measured, registered separately) |
| stability split | **odd vs even year** — blocked by year, per `decisions.md` |

## 5. Kill conditions — decided now, before the run

| Condition | Consequence |
| --- | --- |
| fewer than **20 mapped cells** survive H1 | **H FAILS at Gate 1.** No refugia map. Report the census as the result |
| spatial sd of the mean anomaly **< 0.112 K / √n_scenes** | **H FAILS at H2** — the pattern is inside the noise floor |
| odd-year vs even-year map correlation **r < 0.5** | **H FAILS at H3** — a pattern that does not reproduce is not a refugium |
| the cool cells coincide with the land-adjacent cells | **REPORT AS CONFOUNDED, not as a refugium** — see §6 |

## 6. ⚠ The confound this variable is most likely to die of, named in advance

**Land adjacency.** A 100 m thermal footprint sitting a hundred metres from a desert shore
contains land radiance in its point-spread function, and Jordanian coastal land in summer is far
hotter than the sea. So the shore-side cells will read **warm** and the seaward cells **cool** for
a reason that has nothing to do with the water.

That is a spatial gradient in *measurement quality*, and the standing rule is explicit: *before
believing a spatially clustered result, test whether the clusters coincide with where measurement
quality is lowest.* The run therefore reports the mean anomaly **against distance from land**, and
if the pattern is monotone in that distance it is reported as **confounded with land adjacency**
and not as a refugium — whatever its amplitude or its stability.

⚠ The registered 1 km land buffer used by [`thermal.pixel_noise`](../../aqaba_chl/thermal/pixel_noise.py)
**cannot be applied here**: it would delete the entire Reserve, which is 350 m wide. The census in
H1 reports cell counts at 0 / 60 / 120 / 240 m from land so the trade-off is visible as numbers
rather than resolved by a threshold chosen after seeing the map.

## 7. What this run may not be used to claim

- **Not** a refugium from a pattern that is monotone in distance from land — §6.
- **Not** a Reserve-scale claim if fewer than 20 cells survive; the census is then the finding.
- **Not** an absolute temperature map. Every number here is an anomaly from a scene mean.
- **Not** a statement about depth. A cool cell may be deeper water, and no bathymetric control is
  applied in this run.
- **Not** a projection. This is where it has been cooler, not where it will be.

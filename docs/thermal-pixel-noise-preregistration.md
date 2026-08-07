# Pre-registration — per-pixel thermal noise, and re-deriving the mapping kill condition

**Registered:** 2026-08-07, **before** any patch variance was computed.
**Status:** NOT RUN at time of writing. Committed **alone**, so the commit timestamp is the proof.
**Task:** follow-up Task 1 to Gates B3/B4.

---

## 0. The error this exists to correct

Gate B4 concluded that typical reef-scale thermal structure "cannot be mapped" by comparing:

| | |
|---|---|
| within-Reserve **spatial** sd | 1.283 K |
| satellite-vs-CTD **validation RMSE** | 1.386 K |

**Those are not the same quantity, and the comparison was wrong.** The validation RMSE contains
error terms that are **common-mode across a single scene** and therefore cancel in any
pixel-to-pixel comparison within that scene:

| term in the validation RMSE | varies across a few km within one acquisition? |
|---|---|
| atmospheric-correction residual | no — one profile per scene |
| skin/bulk offset | no — same water mass, same conditions |
| overpass-versus-cast time mismatch | no — one overpass |
| geolocation error at the station | no — a fixed registration offset |
| **per-pixel radiometric noise** | **yes — this is the only relevant term** |

So the noise floor that governs whether *spatial structure* is resolvable is **per-pixel noise
within a scene**, which is necessarily **smaller** than the validation RMSE, possibly much
smaller. The previous verdict may therefore be wrong in the conservative direction.

---

## 1. What will be measured

Spatial standard deviation of surface temperature inside a **homogeneous deep-water patch**,
where the true SST field should be near-uniform. Whatever variance remains is dominated by
instrument and retrieval noise.

> ### ⚠ Registered in advance: this is an UPPER BOUND on pixel noise, not an estimate of it.
>
> Open water is not perfectly uniform. Real sub-kilometre SST structure — internal waves, slicks,
> mixing fronts — is inside the measured variance and cannot be separated from noise without an
> independent reference. **So the measurement can only overstate the noise, never understate it.**
> That means any detection limit derived from it is conservative, and a "can map" verdict derived
> from it is therefore *safe*, while a "cannot map" verdict derived from it would be *unsafe* and
> must not be stated without this caveat attached.

---

## 2. The patch — fixed here, before computation

| Parameter | Registered value |
|---|---|
| Region | Northern Gulf of Aqaba, mid-channel |
| Latitude band | **29.42 – 29.50 °N** |
| Longitude band | **34.93 – 35.00 °E** |
| Minimum distance from any land | **1,000 m** |
| Pixel classification | `qa_pixel` water bit set; cloud, dilated-cloud, cirrus and shadow bits all clear |
| Minimum valid pixels per scene | **200** at the 100 m instrument scale |
| Aggregation | statistics computed at **100 m**, the TIRS instrument resolution, never on the delivered 30 m grid |
| Platforms | Landsat 8 and 9 only (consistent TIRS instrument) |

**None of these may be changed after seeing a result.** The distance threshold matches
`DEEP_BAND_M` already used elsewhere in this project, so it is not a fresh choice made for this
test.

⚠ **Why mid-channel and not simply "far from shore":** the gulf is only ~7 km wide here, so a
1 km buffer from both shores leaves a ~5 km strip. That strip is deep (>500 m) and away from the
land-adjacency and bottom-reflectance effects that dominate the reef band.

---

## 3. What will be reported

1. **Distribution across scenes** — median, IQR, and the full range of the per-scene patch sd.
2. **Dependence on covariates**, because a noise floor that varies is a different object from one
   that does not: season, sun elevation, and platform (L8 vs L9).
3. **Both derivations of the kill condition, side by side** — against the validation RMSE and
   against the measured pixel noise — with an explicit statement of which is correct and why.

## 4. Registered in advance: how the verdict may move

| If measured pixel noise is… | then… |
|---|---|
| ≥ 1.283 K | the original verdict stands and was right for the wrong reason — say both |
| ~0.5 – 1.28 K | typical structure becomes **marginally** resolvable; report the ratio, not a binary |
| < 0.5 K | the original verdict was **wrong**; mapping is supported and every statement of "anomaly detection, not mapping" must be corrected wherever it appears |

⚠ **The conclusion may not change.** This is registered because the *reasoning* was wrong
regardless of whether the answer was, and a right answer reached by a wrong comparison is not a
result — it is a coincidence.

## 5. Definition of done

- [ ] This file committed before the analysis exists
- [ ] Patch sd measured across all qualifying L8/L9 scenes, to the §2 definitions unmodified
- [ ] Distribution and covariate dependence reported
- [ ] Both kill-condition derivations reported side by side, with the correct one named
- [ ] If the verdict moves, every downstream statement corrected — `RESULTS.md`, `NUMBERS.md`,
      the light/temperature brief, and the "anomaly detection rather than mapping" framing

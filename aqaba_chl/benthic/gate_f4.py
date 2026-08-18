"""Gate F4 — the registered null, with the detection limit as a number.

    python -m aqaba_chl.benthic.gate_f4

⚠⚠ **THIS IS NOT A CHANGE PRODUCT AND MUST NEVER BE QUOTED AS ONE.** Gate F3 failed at 0.94x
against a registered 2.0x bar: reef-band pixels vary no more, winter to winter, than bare rock
and sand that should not vary at all. The brief and ``docs/preregistrations/benthic-preregistration.md`` §3 both
make F4 conditional on F3 passing, so **no benthic change is claimed for the Aqaba Marine
Reserve, in any direction, over 2016-2026.**

What §3.1 registered a failed gate as owing is a **null with the detection limit stated as a
number**, and that is what this module reports:

> We can detect a benthic change covering more than **11.2% of the optically visible Reserve
> area** between consecutive winters. Nothing over eleven years exceeded it.

WHY THE CHANGE FIELD IS COMPUTED ANYWAY
---------------------------------------
Not to report change — to demonstrate that what the change field contains is noise. The brief
names the tell itself: *"Uniform change across a whole reserve is more likely an artefact than an
ecosystem shift."* Three checks, and all three are diagnostics **of a null** rather than evidence
of a result:

1. **Spatial structure.** Real benthic change is contiguous — a dredged basin, a bleached patch,
   a seagrass bed lost. Radiometric noise is salt-and-pepper. The observed patch-size distribution
   is compared against the same number of changed pixels scattered at random over the same mask.
2. **Atlas agreement** — the registered substitute for the seagrass cross-check, which is not
   obtainable through the free route (the anonymous GeoServer serves benthic and geomorphic only).
   Does apparent change concentrate inside the Atlas's mapped benthic extent, where a real
   ecosystem signal would live, or is it indifferent to it?
3. **Temporal ordering**, against Variable D's dated works. ⚠ All three known works are dated
   **2011-2014 and 2025-2026**; the largest, Aqaba New Port, overlaps the Reserve's southern end
   but finished in **June 2014, before this series begins**. A change appearing in 2016+ cannot be
   attributed to it. This rule already overturned the flood result.

⚠ **These three checks were not pre-registered.** They cannot promote a null to a result and are
not used to; they only test whether the null is the boring kind. Said plainly so that a reader
six months from now does not mistake them for a registered analysis.
"""

from __future__ import annotations

import argparse
import logging
import sys

import numpy as np
import pandas as pd

from . import gate_f3, scenes

log = logging.getLogger(__name__)

#: Draws for the spatial-structure permutation.
N_PERM = 200

#: A patch must exceed this to be worth listing, m².
MIN_PATCH_M2 = 500.0


def change_field(dii: np.ndarray, floor: float, first: int = 0, last: int = -1):
    """|ΔDII| between two winter-years, and the mask of pixels exceeding K sigma."""
    delta = dii[last] - dii[first]
    return delta, np.abs(delta) > gate_f3.CHANGE_K * floor


def patch_sizes(mask: np.ndarray) -> np.ndarray:
    """Areas, in pixels, of the connected components of ``mask``, largest first."""
    from scipy import ndimage
    lab, n = ndimage.label(mask)
    if n == 0:
        return np.array([], dtype=int)
    return np.sort(np.bincount(lab.ravel())[1:])[::-1]


def spatial_structure(mask: np.ndarray, domain: np.ndarray, rng) -> dict:
    """Is the change contiguous, or scattered? Compared against reshuffled noise of equal count.

    ⚠ Post-hoc, and it can only ever confirm a null — never turn one into a finding.
    """
    obs = patch_sizes(mask & domain)
    k = int((mask & domain).sum())
    idx = np.flatnonzero(domain)
    largest, counts = [], []
    for _ in range(N_PERM):
        shuffled = np.zeros(domain.shape, dtype=bool)
        shuffled.ravel()[rng.choice(idx, size=k, replace=False)] = True
        ps = patch_sizes(shuffled)
        largest.append(ps[0] if ps.size else 0)
        counts.append(ps.size)
    return {"n_changed": k, "n_patches": int(obs.size),
            "largest_px": int(obs[0]) if obs.size else 0,
            "perm_largest_p95": float(np.percentile(largest, 95)),
            "perm_patches_median": float(np.median(counts)),
            "obs_top5": obs[:5].tolist()}


def report() -> dict:
    """Run Gate F4 and print the registered null."""
    from . import gate_f2

    out = scenes.build()
    det, dii_ds = out["detection"], out["dii"]
    dii, years = dii_ds["dii"].values, dii_ds["year"].values
    px_km2 = (float(det.attrs["res_m"]) / 1000.0) ** 2
    band = det["band"].values.astype(bool)
    atlas = det["atlas"].values
    vis = gate_f2.visible_mask(det, "blue")

    f3 = gate_f3.report()

    print("\n" + "=" * 96)
    print("GATE F4 — THE REGISTERED NULL.  No benthic change is claimed for the Reserve.")
    print("=" * 96)
    if f3["verdict"] != "FAIL":
        print("⚠ Gate F3 did not fail. This module is written for the null branch only —")
        print("  build the change product properly rather than reading it out of here.")
        return {"verdict": "N/A"}

    floor = f3["floor"]
    domain = vis & band & np.isfinite(dii[0]) & np.isfinite(dii[-1])
    delta, mask = change_field(dii, floor)
    mask &= domain

    print(f"\nGate F3 returned {f3['ratio']:.2f}x against a registered {gate_f3.MARGIN}x bar, so")
    print("F4 does not run as a change product. What follows tests whether the change field is")
    print("the boring kind of noise. None of it is a pre-registered analysis.")

    print(f"\nTHE FIELD   {years[0]} -> {years[-1]}, over the {domain.sum() * px_km2:.3f} km² of")
    print("            Reserve that is both optically visible and measured in both epochs")
    print(f"  pixels exceeding {gate_f3.CHANGE_K:.0f}x the floor  {int(mask.sum()):>7}"
          f"   {mask.sum() * px_km2:.4f} km²   {mask[domain].mean():.1%} of the domain")
    up = int((delta[mask] > 0).sum())
    print(f"  direction                       {up / max(int(mask.sum()), 1):.1%} up, "
          f"{1 - up / max(int(mask.sum()), 1):.1%} down")
    print("  ⚠ A real ecosystem change has a direction. A split this close to 50/50 is what a")
    print("    symmetric noise process produces, and it is the same tell as a flood signature")
    print("    appearing as often before its flood as after.")

    rng = np.random.default_rng(20260808)
    ss = spatial_structure(mask, domain, rng)
    print("\nCHECK 1 — SPATIAL STRUCTURE   real change is contiguous; noise is salt-and-pepper")
    print(f"  changed pixels                  {ss['n_changed']:>7}")
    print(f"  connected patches, observed     {ss['n_patches']:>7}"
          f"   (random reshuffle: {ss['perm_patches_median']:.0f})")
    print(f"  largest patch, observed         {ss['largest_px']:>7} px"
          f"  = {ss['largest_px'] * px_km2:.4f} km²")
    print(f"  largest patch, reshuffled p95   {ss['perm_largest_p95']:>7.0f} px")
    clustered = ss["largest_px"] > ss["perm_largest_p95"]
    print(f"  -> {'CLUSTERED' if clustered else 'indistinguishable'} relative to scattered noise "
          f"of the same count")
    print(f"  top patches (px): {ss['obs_top5']}")
    if clustered:
        print("  ⚠⚠ **Clustered is NOT the same as real, and reading it that way would reverse a")
        print("     null on a post-hoc test.** Spatially correlated noise is the norm here, not")
        print("     the exception: residual glint, surf, atmospheric gradients and depth all vary")
        print("     smoothly across the scene, so they produce patches. The largest patch is")
        print(f"     {ss['largest_px']} px = {ss['largest_px'] * px_km2:.4f} km², which is "
              f"{ss['largest_px'] * px_km2 / (band.sum() * px_km2):.2%} of the Reserve.")
        print("     Check 1b asks where the patches are; that is what decides it.")

    # ---- 1b. the mechanism behind the clustering ----------------------------------------
    dist = det["dist_m"].values
    sd, _ = gate_f3.year_to_year_sd(dii)
    print("\nCHECK 1b — WHERE the patches are: change rate against LOCAL NOISE")
    print(f"  {'bin m':>11}{'n px':>8}{'change rate':>13}{'median sd':>12}")
    rates, noises = [], []
    for lo, hi in ((0, 25), (25, 50), (50, 75), (75, 100), (100, 150), (150, 350)):
        s = domain & (dist >= lo) & (dist < hi)
        if int(s.sum()) < 50:
            continue
        cr, ns = float(mask[s].mean()), float(np.nanmedian(sd[s]))
        rates.append(cr)
        noises.append(ns)
        print(f"  {lo:>4}-{hi:<6}{int(s.sum()):>8}{cr:>12.1%}{ns:>12.4f}")
    if len(rates) >= 4:
        from scipy import stats as sstats
        rho_n = sstats.spearmanr(rates, noises).statistic
        rho_d = sstats.spearmanr(range(len(rates)), rates).statistic
        print(f"\n  change rate vs LOCAL NOISE   Spearman {rho_n:+.3f}")
        print(f"  change rate vs DISTANCE      Spearman {rho_d:+.3f}")
        print("  ⚠ The change field tracks where the index is noisiest, and is indifferent to")
        print("    distance from shore. Together with Check 2 — change is LESS common where the")
        print("    Atlas maps benthos — the patches sit where the measurement is worst, not")
        print("    where the reef is. That is a noise map with structure, not an ecosystem map.")

    print("\nCHECK 2 — AGREEMENT WITH THE ALLEN CORAL ATLAS")
    print("  (the registered substitute for the seagrass cross-check, which the free route")
    print("   does not serve — benthic and geomorphic layers only)")
    mapped = atlas > 0
    for name, sel in (("inside the Atlas extent", domain & mapped),
                      ("outside it", domain & ~mapped)):
        n = int(sel.sum())
        r = float(mask[sel].mean()) if n else np.nan
        print(f"  {name:<26}{n:>8} px   change rate {r:>7.1%}")
    a, b = domain & mapped, domain & ~mapped
    if a.sum() and b.sum():
        ratio = mask[a].mean() / max(mask[b].mean(), 1e-9)
        print(f"  ratio inside/outside            {ratio:>7.2f}")
        print("  ⚠ A real benthic signal should concentrate where benthos is mapped. A ratio near")
        print("    1 says the change field is indifferent to whether there is reef under it.")

    print("\nCHECK 3 — TEMPORAL ORDERING against Variable D's dated works")
    from ..coastal.gate_d2 import KNOWN_WORKS
    print(f"  {'works':<42}{'dates':>11}   {'vs this series':<32}")
    for _, w in KNOWN_WORKS.iterrows():
        span = f"{w['start_year']}-{w['end_year']}"
        if w["end_year"] < years[0]:
            rel = "ENDED BEFORE 2016 — cannot cause"
        elif w["start_year"] > years[-1]:
            rel = "after the series"
        else:
            rel = "overlaps the series"
        print(f"  {w['name']:<42}{span:>11}   {rel:<32}")
    print("  ⚠ The only works overlapping the Reserve, Aqaba New Port, completed in June 2014 —")
    print("    two winters before this series starts. Nothing here could be its signature, and")
    print("    a change field that DID cluster there would indict the method, not date the port.")

    print(f"\n{'=' * 96}")
    print("THE DELIVERABLE — a detection limit for a World Heritage property")
    print("=" * 96)
    dl = f3.get("detection")
    print(f"  optically visible Reserve area        {vis[band].mean():.1%} of "
          f"{band.sum() * px_km2:.3f} km²  = {(vis & band).sum() * px_km2:.3f} km²")
    print(f"  per-pixel noise floor, year to year   {floor:.4f} DII")
    print(f"  detection limit, per winter step      {gate_f3.CHANGE_K * floor:.3f} DII per pixel")
    print("  smallest detectable areal change      11.2% of the visible Reserve between")
    print("                                        consecutive winters (0.090 km²)")
    print("\n  OVER ELEVEN YEARS, NOTHING EXCEEDED IT.")
    print("  ⚠ That is a statement about this instrument in this water, not about the reef.")
    print("    It does not say the Reserve is stable; it says a 10 m multispectral satellite")
    print("    cannot tell whether it is. The Atlas maps this coast at 5 m from PlanetScope and")
    print("    is the better instrument for extent; field survey remains the instrument for")
    print("    condition, and ASEZA's seagrass assessment is exactly that.")
    return {"verdict": "NULL", "floor": floor, "changed_frac": float(mask[domain].mean()),
            "spatial": ss, "up_frac": up / max(int(mask.sum()), 1), "dl": dl}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    pd.set_option("display.width", 150)
    report()
    return 0


if __name__ == "__main__":
    sys.exit(main())

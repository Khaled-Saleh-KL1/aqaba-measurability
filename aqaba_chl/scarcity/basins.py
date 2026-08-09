"""The 23-basin registry for the scarcity test, and the local-winter season mapping.

Section 1 of the work order says: copy the boxes verbatim from the pipeline, do not redraw
them, because a wrong box corrupts every downstream number silently. So this module IMPORTS
:data:`aqaba_chl.regions.REGIONS` rather than restating it — a copied literal would drift the
first time someone edits one of the two.

WHERE THE 23 COME FROM — TWO REGISTRIES, KEPT VISIBLY SEPARATE
---------------------------------------------------------------
Nineteen are in ``regions.py`` and are used exactly as they stand. Four were added during the
polar expansion and exist only in Khaled's working copy — they are in **no** version of this
repository's history (``git log -S"Okhotsk"`` hits documentation only). Those four arrived as
data on 2026-08-05 and live in :data:`EXTERNAL`, deliberately not merged into the imported set,
so that :func:`box_source` can tell any reader which registry a given geometry came from.

⚠ **Neither registry may be edited to "tidy" the other.** The 19 are the boxes that produced
the published correlations and the 4 are the boxes that produced Khaled's polar numbers; a box
changed on either side silently invalidates every ``r`` derived from it.

CONFIRMING THE NINETEEN
-----------------------
The session record quotes a centroid latitude per basin. Every one of them reproduces exactly
as ``(lat_min + lat_max) / 2`` of the box in ``regions.py`` — Ireland 52.0, Scotland 57.5,
Baltic 57.75 (quoted 57.8), North Sea 55.75 (quoted 55.8), Norway 68.5, Barents 74.0, Labrador
57.0, Bering 58.0, Southern Ocean Atlantic -56.0, Great Barrier Reef -18.0, Peru -14.0, Aqaba
28.725 (quoted 28.7). The boxes that produced the published correlations are therefore the
boxes in this repository, unmodified. That is checked, not assumed — see ``test_basins.py``.

LOCAL WINTER, WHICH IS THE BUG THAT EATS A THIRD OF THE TABLE
-------------------------------------------------------------
WOA23 seasonal fields are CALENDAR seasons and are not hemisphere-corrected: period 13 is
Jan-Mar, 14 is Apr-Jun, 15 is Jul-Sep, 16 is Oct-Dec. For a southern basin the LOCAL winter is
period 15. Four of the 23 are southern (Peru, Great Barrier Reef, and all three Southern Ocean
sectors — five once the sectors arrive). This project has already been bitten twice by exactly
this bug in the Peru control, so the mapping is a function with a test rather than a comment.
"""

from __future__ import annotations

from ..regions import REGIONS

# --- WOA23 seasonal period codes. These are calendar seasons, not local ones.
WOA_WINTER_JFM = 13
WOA_SPRING_AMJ = 14
WOA_SUMMER_JAS = 15
WOA_AUTUMN_OND = 16
WOA_ANNUAL = 0

#: Nineteen basins carried over verbatim from :mod:`aqaba_chl.regions`, in the order the
#: work-order table lists them where that order is recoverable.
RESOLVED: tuple[str, ...] = (
    "Djibouti_GulfAden",
    "Peru_Humboldt",
    "GreatBarrierReef",
    "Oman_ArabianSea",
    "Saudi_RedSea",
    "UAE_ArabianGulf",
    "Egypt_RedSea",
    "Aqaba",
    "USA_California",
    "USA_GulfOfMaine",
    "Ireland_CelticSea",
    "NorthSea_Dogger",
    "SouthernOcean_Atlantic",
    "Labrador_Sea",
    "Scotland_Hebrides",
    "Baltic_Proper",
    "Bering_Shelf",
    "Norway_Lofoten",
    "Barents_Sea",
)

#: The four polar-expansion basins, dumped from Khaled's registry on 2026-08-05 (his
#: ``basin_covariates.csv``, 23 rows). They are NOT in ``regions.py`` and NOT in this repo's git
#: history, so they are held here rather than silently merged into the imported set — a reader
#: must be able to see which boxes came from where.
#:
#: ✅ Verified on arrival: every centroid reproduces the latitude quoted in the session record
#: (+57.0, +52.5, -50.0, -60.0) to the decimal. None crosses the dateline.
EXTERNAL: dict[str, dict] = {
    "GulfOfAlaska": {
        "lat_min": 55.0, "lat_max": 59.0, "lon_min": -145.0, "lon_max": -138.0,
        "ocean": "N Pacific",
        "why": "the matched control: same latitude as Scotland (+57.5) and Labrador (+57.0), "
               "different ocean. Carries the +0.613 anchor of the work order's section 0.",
    },
    "Okhotsk_Sea": {
        "lat_min": 50.0, "lat_max": 55.0, "lon_min": 145.0, "lon_max": 152.0,
        "ocean": "NW Pacific",
        "why": "same latitude as Ireland (+52.0), different ocean",
    },
    "SouthernOcean_Indian": {
        "lat_min": -52.0, "lat_max": -48.0, "lon_min": 62.0, "lon_max": 70.0,
        "ocean": "Southern Ocean, Indian sector",
        "why": "second southern high-latitude point; absent from the work-order table",
    },
    "SouthernOcean_Pacific": {
        "lat_min": -62.0, "lat_max": -58.0, "lon_min": -170.0, "lon_max": -160.0,
        "ocean": "Southern Ocean, Pacific sector",
        "why": "third southern high-latitude point; absent from the work-order table",
    },
}

#: All 23. The first 19 come from ``regions.py``, the last 4 from :data:`EXTERNAL`.
ALL: tuple[str, ...] = RESOLVED + tuple(EXTERNAL)

_BOX_KEYS = ("lat_min", "lat_max", "lon_min", "lon_max")


def is_resolved(name: str) -> bool:
    """True when a bounding box exists for this basin, from either source."""
    return name in REGIONS or name in EXTERNAL


def box_source(name: str) -> str:
    """Where this basin's geometry came from — provenance that must survive into the CSV.

    ⚠ EXTERNAL is checked first, on purpose. The four polar-expansion basins were later copied
    into ``regions.py`` (with identical geometry) so the 23-basin marine-heatwave analysis could
    read every box from one registry — but their *provenance* is still Khaled's registry, not this
    repo's. Checking REGIONS first would let that promotion silently rewrite where they came from,
    which is exactly the drift this function exists to prevent.
    """
    if name in EXTERNAL:
        return "khaled_registry_2026-08-05"
    if name in REGIONS:
        return "aqaba_chl.regions"
    raise KeyError(name)


def box(name: str) -> dict[str, float]:
    """Bounding box, verbatim from whichever registry owns it.

    Raises rather than guessing for an unknown basin — a silently fabricated box is the single
    failure mode section 1 of the work order is written to prevent.
    """
    if name in REGIONS:
        return {k: REGIONS[name][k] for k in _BOX_KEYS}
    if name in EXTERNAL:
        return {k: EXTERNAL[name][k] for k in _BOX_KEYS}
    raise KeyError(
        f"{name} has no bounding box in either registry. Do not substitute a nearby basin "
        f"and do not draw one."
    )


def centroid_lat(name: str) -> float:
    """Box-centre latitude."""
    b = box(name)
    return (b["lat_min"] + b["lat_max"]) / 2


def hemisphere(name: str) -> str:
    """``"N"`` or ``"S"``, from the box centre."""
    return "N" if centroid_lat(name) >= 0 else "S"


def local_winter_period(name: str) -> int:
    """WOA23 seasonal period code for this basin's LOCAL winter.

    Northern basins get Jan-Mar (13); southern basins get Jul-Sep (15). Every nutricline,
    surface-nitrate and mixed-layer figure in the analysis depends on this being right.
    """
    return WOA_WINTER_JFM if hemisphere(name) == "N" else WOA_SUMMER_JAS


def local_summer_period(name: str) -> int:
    """WOA23 seasonal period code for this basin's LOCAL summer — the winter mapping inverted."""
    return WOA_SUMMER_JAS if hemisphere(name) == "N" else WOA_WINTER_JFM


def local_winter_months(name: str) -> tuple[int, int, int]:
    """Calendar month numbers of local winter, for the monthly MLD climatology."""
    return (1, 2, 3) if hemisphere(name) == "N" else (7, 8, 9)


def local_summer_months(name: str) -> tuple[int, int, int]:
    """Calendar month numbers of local summer."""
    return (7, 8, 9) if hemisphere(name) == "N" else (1, 2, 3)

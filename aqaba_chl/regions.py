"""Study regions, so the same pipeline runs on any basin.

Each region is a folder under ``data/raw/<name>/`` holding the identical set of global,
free, no-credential products: Coral Reef Watch heat stress, VIIRS chlorophyll, GEBCO
bathymetry. Only the in-situ record is Aqaba-specific and does not travel.

The comparison set is chosen to TEST the transferability claims from
``reports/aqaba_analysis.md`` rather than merely to add countries. Each region breaks a
different one of Aqaba's defining properties, so a result that survives all of them is
generic and one that does not is Aqaba-specific:

    Aqaba              baseline — very narrow (5-25 km), deep (1800 m), oligotrophic
    Egypt_RedSea       same sea, ~10x wider  -> tests "narrowness kills coarse sensors"
    Saudi_RedSea       wide, warmer, open    -> tests the oligotrophic seasonal cycle
    Oman_ArabianSea    monsoon upwelling     -> the OPPOSITE productivity regime
    UAE_ArabianGulf    shallow (<50 m), turbid, hypersaline -> tests the DCM argument,
                       which cannot exist where the water is shallower than the DCM depth
    Djibouti_GulfAden  monsoon-driven, high productivity, narrow strait

Boxes are deliberately generous: a basin mean taken over a box that clips the coast is
biased, and land pixels are masked by the products themselves anyway.
"""

from __future__ import annotations

REGIONS: dict[str, dict] = {
    "Aqaba": {
        "lat_min": 27.85, "lat_max": 29.60, "lon_min": 34.15, "lon_max": 35.25,
        "country": "Jordan / Israel / Egypt / Saudi Arabia",
        "note": "baseline: 5-25 km wide, ~1800 m deep, ultra-oligotrophic",},
    "Egypt_RedSea": {
        "lat_min": 25.00, "lat_max": 28.00, "lon_min": 33.50, "lon_max": 35.50,
        "country": "Egypt",
        "note": "northern Red Sea, ~200 km wide — same water mass, order of magnitude wider",},
    "Saudi_RedSea": {
        "lat_min": 19.50, "lat_max": 22.50, "lon_min": 37.50, "lon_max": 40.00,
        "country": "Saudi Arabia",
        "note": "central Red Sea, wide and warmer; the classic oligotrophic reference",},
    "Oman_ArabianSea": {
        "lat_min": 16.50, "lat_max": 19.50, "lon_min": 56.50, "lon_max": 59.50,
        "country": "Oman",
        "note": "monsoon upwelling — the opposite regime; productivity driven by wind, not mixing",},
    "UAE_ArabianGulf": {
        "lat_min": 24.00, "lat_max": 26.50, "lon_min": 52.00, "lon_max": 55.50,
        "country": "UAE / Qatar",
        "note": "shallow (<50 m), turbid, hypersaline — too shallow for a deep chlorophyll maximum",},
    "Djibouti_GulfAden": {
        "lat_min": 11.00, "lat_max": 13.50, "lon_min": 43.00, "lon_max": 45.50,
        "country": "Djibouti / Yemen",
        "note": "Bab el-Mandeb, monsoon-driven, high productivity, narrow strait",},

    # ---- Temperate and high-latitude, i.e. everything the Aqaba findings assumed away.
    # ⚠ Degree Heating Weeks is a CORAL-REEF metric built on a tropical climatology. Outside
    # the tropics it is not merely small, it is meaningless — do not compare DHW between
    # these regions and the Red Sea ones. CRW_SST and CRW_SSTANOMALY remain valid globally.
    # ⚠ Above ~60 deg N, winter ocean-colour coverage collapses toward polar night; the
    # Norway box is included partly to show where a satellite-only method stops working.
    "Ireland_CelticSea": {
        "lat_min": 50.50, "lat_max": 53.50, "lon_min": -11.00, "lon_max": -7.00,
        "country": "Ireland",
        "note": "temperate NE Atlantic shelf, strong spring bloom, tidally mixed",},
    "Scotland_Hebrides": {
        "lat_min": 56.00, "lat_max": 59.00, "lon_min": -8.00, "lon_max": -5.00,
        "country": "Scotland (UK)",
        "note": "high-latitude shelf, very strong seasonal bloom, deep winter mixing",},
    "USA_California": {
        "lat_min": 34.00, "lat_max": 38.00, "lon_min": -125.00, "lon_max": -121.00,
        "country": "USA (California)",
        "note": "eastern-boundary upwelling; wind-driven productivity, the textbook case",},
    "USA_GulfOfMaine": {
        "lat_min": 42.00, "lat_max": 44.50, "lon_min": -70.50, "lon_max": -66.50,
        "country": "USA (Maine) / Canada",
        "note": "temperate shelf, spring + autumn blooms, one of the fastest-warming seas",},
    "Peru_Humboldt": {
        "lat_min": -16.00, "lat_max": -12.00, "lon_min": -80.00, "lon_max": -76.00,
        "country": "Peru",
        "note": "Humboldt upwelling — SOUTHERN hemisphere, so the seasonal cycle is inverted",},
    "Norway_Lofoten": {
        "lat_min": 67.00, "lat_max": 70.00, "lon_min": 11.00, "lon_max": 16.00,
        "country": "Norway",
        "note": "subarctic; winter ocean colour fails to polar night — shows the method's limit",},
}


def box(name: str) -> dict[str, float]:
    """Return just the bounding box for a region."""
    r = REGIONS[name]
    return {k: r[k] for k in ("lat_min", "lat_max", "lon_min", "lon_max")}


def width_km(name: str) -> float:
    """Rough E-W extent of the box in km — the number the sensor-screening test needs."""
    import math
    r = REGIONS[name]
    mid = (r["lat_min"] + r["lat_max"]) / 2
    return (r["lon_max"] - r["lon_min"]) * 111.32 * math.cos(math.radians(mid))

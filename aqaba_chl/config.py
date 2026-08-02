"""Project-wide configuration: study region, sensor registry, filesystem paths.

Everything here is imported by every workstream, so changes are breaking changes —
raise them with the team rather than editing in place.
"""

from pathlib import Path

# --------------------------------------------------------------------------------------
# Region
# --------------------------------------------------------------------------------------
# The Gulf of Aqaba runs roughly NNE from the Strait of Tiran to Aqaba/Eilat at its head.
# It is ~160-180 km long and only ~5-25 km wide, which is the central technical constraint
# of this project: a 4 km satellite pixel gives very few clean pixels across the basin.
#
# ⚠ UNVERIFIED. These bounds were taken from project research notes, not from a map or a
# gazetteer. Check them before any published result depends on them. Task B2's pixel census
# is directly sensitive to the northern box.
GOA_NORTH = {
    "lon_min": 34.60,
    "lon_max": 35.05,
    "lat_min": 29.00,
    "lat_max": 29.55,
}

GOA_FULL = {
    "lon_min": 34.20,
    "lon_max": 35.20,
    "lat_min": 27.90,
    "lat_max": 29.55,
}

# --------------------------------------------------------------------------------------
# Sensors
# --------------------------------------------------------------------------------------
# Nominal ocean-colour pixel size, km. Used to convert mask buffers specified in
# kilometres into pixel counts (see task B1 — never express a buffer in pixels).
SENSOR_PIXEL_KM = {
    "modis_aqua": 4.0,
    "viirs_snpp": 4.0,
    "olci_s3a": 0.3,
    "olci_s3b": 0.3,
    "pace_oci": 1.2,
}

SENSORS = list(SENSOR_PIXEL_KM)

# --------------------------------------------------------------------------------------
# In-situ stations
# --------------------------------------------------------------------------------------
# ⚠ EMPTY ON PURPOSE. Task C1 fills this from the Israel NMP portal's own station
# metadata. Do not populate it with estimated coordinates: in a basin this narrow a 2 km
# error selects an entirely different satellite pixel, and every validation statistic
# downstream would be quietly wrong.
NMP_STATIONS: dict[str, dict[str, float]] = {}

# --------------------------------------------------------------------------------------
# Seasons — defined by physics, not calendar quarters
# --------------------------------------------------------------------------------------
# Winter convective mixing injects nutrients and drives the late-winter bloom; summer
# stratification depletes the surface and pushes biomass to a deep chlorophyll maximum
# near 80 m, which satellites cannot see. Tasks C3 and D1 both split results this way.
SEASON_MONTHS = {
    "mixed": (12, 1, 2, 3),
    "transition": (4, 11),
    "stratified": (5, 6, 7, 8, 9, 10),
}


def season_of(month: int) -> str:
    """Return 'mixed', 'transition' or 'stratified' for a calendar month (1-12)."""
    for name, months in SEASON_MONTHS.items():
        if month in months:
            return name
    raise ValueError(f"month must be 1-12, got {month!r}")


# --------------------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = PROJECT_ROOT / "data"
RAW = DATA_ROOT / "raw"
INTERIM = DATA_ROOT / "interim"
PROCESSED = DATA_ROOT / "processed"
FIXTURES = DATA_ROOT / "fixtures"

MODELS = PROJECT_ROOT / "models"
REPORTS = PROJECT_ROOT / "reports"
LOGS = PROJECT_ROOT / "logs"

GRIDDED_STORE = PROCESSED / "goa_gridded.zarr"
FORECAST_REGISTRY = PROCESSED / "forecasts"
INSITU_TABLE = PROCESSED / "nmp_insitu.parquet"

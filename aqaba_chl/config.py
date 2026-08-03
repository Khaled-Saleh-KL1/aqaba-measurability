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
# Filled by task C1 on 2026-08-03 from the NMP methods page's own station table
# (iui-eilat.huji.ac.il/nmp-methods), converted from degrees-decimal-minutes. Not estimated.
# Provenance and the verbatim source rows: reports/c1_nmp_access.md
#
# ⚠ The source table lists latitude BEFORE longitude while the longitude is numerically
# larger (34° E vs 29° N), so the obvious reading is backwards. A first automated pass
# transcribed them swapped, which put every station in the eastern Mediterranean. If you
# ever re-derive these, check the Hebrew header: קו רוחב = latitude, קו אורך = longitude.
NMP_STATIONS: dict[str, dict[str, float]] = {
    "IUI": {"lat": 29.50117, "lon": 34.91700},     # Interuniversity Institute
    "NR": {"lat": 29.50550, "lon": 34.92100},      # nature reserve / Japanese Gardens
    "KATZAA": {"lat": 29.52283, "lon": 34.93400},  # Katza'a
    "FF": {"lat": 29.53750, "lon": 34.92917},      # fish cages
    "NB": {"lat": 29.54900, "lon": 34.97050},      # north beach, opposite Dan Hotel
    "N": {"lat": 29.54250, "lon": 34.95600},       # northern
    "PT": {"lat": 29.52933, "lon": 34.95150},      # phosphate terminal
    "WPC": {"lat": 29.51450, "lon": 34.94233},     # pollution-prevention station
    "T": {"lat": 29.49017, "lon": 34.90400},       # Taba border
    "OS": {"lat": 29.50183, "lon": 34.94200},      # open sea, opposite the IUI
}

# The whole network fits in 6.4 x 6.6 km, so a 4 km sensor spans it in FOUR pixels and the
# closest pair (IUI-NR, 0.62 km) is unresolvable on anything but OLCI. Treating ten stations
# as ten independent matchups is pseudo-replication that inflates every validation statistic.
#
# Worse for C2/C3: nine of the ten are coastal by their own descriptions — reef, beach, fish
# cages, phosphate terminal — which is exactly what B1's land-adjacency buffer exists to
# delete. Plan the matchup count on the open-sea station and treat any coastal survivor as
# a bonus, not as a baseline assumption.
NMP_OPEN_SEA_STATIONS: tuple[str, ...] = ("OS",)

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

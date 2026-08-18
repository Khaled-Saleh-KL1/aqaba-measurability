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
# CTD / open-water cruise stations — a DIFFERENT network from NMP_STATIONS above
# --------------------------------------------------------------------------------------
# NMP_STATIONS comes from the methods page and describes the *coastal survey* network.
# The downloadable CTD casts and open-water cruise chemistry come from only four stations,
# and they sit further south. Coordinates below are the median of the NMEA GPS headers
# carried inside the cast files themselves — the most authoritative source we have.
#
# ⚠ Position is present on only 260 of 510 casts. A parser must fall back to these medians
# for the rest and COUNT how often it does; a silent fallback invents half the geometry.
#
# ⚠ These are not fixed points. Cast-to-cast scatter is 1.4-3.3 km (ship station-keeping),
# which exceeds a 300 m OLCI pixel and approaches a 4 km one. C2 must match on each cast's
# own coordinates where present, not on the station nominal.
NMP_CTD_STATIONS: dict[str, dict[str, float]] = {
    "A": {"lat": 29.46683, "lon": 34.92842},   # deep station, casts to ~760 m
    "B": {"lat": 29.37850, "lon": 34.90050},   # southernmost, deepest casts (~860 m)
    "FF": {"lat": 29.53633, "lon": 34.96900},  # fish cages, shallow (~46 m)
    "OS": {"lat": 29.50341, "lon": 34.94517},  # open sea (~400 m)
}

# Cast-to-cast scatter in km, so a matchup protocol can size its search box from measured
# spread rather than a guess.
NMP_CTD_STATION_SPREAD_KM: dict[str, float] = {
    "A": 1.41, "B": 1.86, "FF": 2.63, "OS": 3.28,
}

# ⚠ UNRESOLVED CONFLICT. "FF" appears in both networks at materially different longitudes:
# the methods page puts it at 34.92917, the cast GPS at 34.96900 — about 3.9 km apart, which
# is a different pixel on every sensor. Latitude agrees to ~130 m. Do not silently merge the
# two "FF"s. "OS" by contrast agrees between sources to ~0.3 km, which is reassuring about
# the rest. Resolve before any FF matchup is published.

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

def rel(path) -> str:
    """``path`` written relative to the project root, for anything a reader will see.

    ⚠ Paths reach **published** pages: the source inventory and the QC reliability reports both
    interpolate probe access strings straight into committed markdown. An absolute path there
    leaks the machine it was generated on into the repository — which is how
    ``/Users/<someone>/Documents/GitHub/...`` ended up in two tracked documents. Anything that
    goes into a message a person reads goes through here first.
    """
    from pathlib import Path

    try:
        return Path(path).resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return str(path)


#: The scope vocabulary from NUMBERS.md §0. Every spatial figure and every deliverable declares
#: which footprint it describes; one that does not is either mis-scoped or inventing a region.
#:
#: ⚠ This lives in ``config`` rather than beside the plotting helpers on purpose. It is a rule
#: about *claims*, not about drawing, and ``deliverables`` enforces it with no plotting stack
#: installed. Importing it from ``figures._style`` pulled matplotlib into the import graph of a
#: package that does not draw, which broke ``pytest`` collection on a core+dev install.
SCOPE_TAGS: frozenset[str] = frozenset({"RESERVE", "CORRIDOR", "BOX", "GULF"})

GRIDDED_STORE = PROCESSED / "goa_gridded.zarr"
FORECAST_REGISTRY = PROCESSED / "forecasts"
INSITU_TABLE = PROCESSED / "nmp_insitu.parquet"

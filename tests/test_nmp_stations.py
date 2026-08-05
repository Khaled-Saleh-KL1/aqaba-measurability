"""Guards on the NMP station geometry — task C1.

The parser tests live in ``test_nmp.py`` and wait on the raw files. These do not: they
guard the coordinates themselves, which are already committed and already load-bearing.

Why a coordinate has its own test. The NMP methods page lists latitude before longitude
while the longitude is numerically larger (34 E vs 29 N), so the natural reading is
backwards, and a first automated pass through that page did in fact transcribe them
swapped. A swap survives code review — the numbers look like coordinates and the dict
looks right — and then quietly relocates every station to the eastern Mediterranean,
where each one matches an empty ocean pixel and the validation statistics come out
confident and meaningless. That is the failure mode this file exists to make loud.
"""

import math

import pytest

from aqaba_chl.config import GOA_NORTH, NMP_OPEN_SEA_STATIONS, NMP_STATIONS


def test_stations_are_populated():
    """C1's deliverable. If this fails the task regressed to its starting state."""
    assert NMP_STATIONS, "NMP_STATIONS is empty — see task C1"


@pytest.mark.parametrize("name", sorted(NMP_STATIONS))
def test_station_lies_in_the_study_region(name):
    """Catches a lat/lon swap, a sign error, and a degrees/minutes conversion slip alike."""
    stn = NMP_STATIONS[name]
    assert GOA_NORTH["lat_min"] <= stn["lat"] <= GOA_NORTH["lat_max"], (
        f"{name} latitude {stn['lat']} is outside GOA_NORTH — lat/lon swapped?"
    )
    assert GOA_NORTH["lon_min"] <= stn["lon"] <= GOA_NORTH["lon_max"], (
        f"{name} longitude {stn['lon']} is outside GOA_NORTH — lat/lon swapped?"
    )


def test_latitude_is_never_greater_than_longitude():
    """A blunt, independent check on the swap.

    Every station here sits near 29.5 N, 34.9 E, so longitude exceeds latitude at all of
    them. This holds without reference to GOA_NORTH, whose bounds are themselves marked
    unverified in config.py — so it still fires if someone widens the region box.
    """
    for name, stn in NMP_STATIONS.items():
        assert stn["lat"] < stn["lon"], f"{name} looks swapped: {stn}"


def test_the_network_is_too_small_for_a_4km_sensor_to_resolve():
    """Encodes the finding, so nobody plans ten independent matchups at 4 km.

    Ten stations inside a box this size are four MODIS pixels, not ten samples. If a
    future edit adds a station far enough away to change that, this fails and the
    pseudo-replication note in config.py needs revisiting rather than silently going stale.
    """
    lats = [s["lat"] for s in NMP_STATIONS.values()]
    lons = [s["lon"] for s in NMP_STATIONS.values()]
    mean_lat = sum(lats) / len(lats)

    height_km = (max(lats) - min(lats)) * 111.32
    width_km = (max(lons) - min(lons)) * 111.32 * math.cos(math.radians(mean_lat))

    assert height_km < 10.0, f"network now spans {height_km:.1f} km N-S"
    assert width_km < 10.0, f"network now spans {width_km:.1f} km E-W"


def test_open_sea_stations_are_real_stations():
    """The masking-survivor list must not drift out of sync with the station table."""
    unknown = set(NMP_OPEN_SEA_STATIONS) - set(NMP_STATIONS)
    assert not unknown, f"NMP_OPEN_SEA_STATIONS names stations that do not exist: {unknown}"

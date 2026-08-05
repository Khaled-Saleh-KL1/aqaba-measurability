"""Tests for the L2 swath ingest (task A3).

The subsetting is the part most likely to be silently wrong — L2 geolocation is curvilinear, so a
coordinate-style selection returns plausible-looking wrong pixels rather than an error. It is
therefore tested directly against a synthetic swath with known geometry, not through an
integration run nobody can execute without a NASA account.
"""

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from aqaba_chl import config
from aqaba_chl.ingest import l2


def _swath(n_lines=20, n_pixels=16, lat_range=(29.8, 28.8), lon_range=(34.3, 35.3)):
    """A curvilinear swath: latitude and longitude are 2-D over (line, pixel), as in real L2."""
    lat1d = np.linspace(*lat_range, n_lines, dtype="float32")
    lon1d = np.linspace(*lon_range, n_pixels, dtype="float32")
    lon2d, lat2d = np.meshgrid(lon1d, lat1d)
    # A small skew so the arrays are genuinely 2-D and not a disguised regular grid.
    lon2d = lon2d + 0.01 * np.linspace(0, 1, n_lines)[:, None]

    rng = np.random.default_rng(0)
    shape = (n_lines, n_pixels)
    geo = xr.Dataset(
        {
            "chlor_a": (("line", "pixel"), rng.uniform(0.1, 0.6, shape).astype("float32")),
            "l2_flags": (("line", "pixel"), rng.integers(0, 2**20, shape, dtype="int32")),
            "Rrs_443": (("line", "pixel"), rng.uniform(0, 0.01, shape).astype("float32")),
            "Rrs_555": (("line", "pixel"), rng.uniform(0, 0.01, shape).astype("float32")),
            "aot_869": (("line", "pixel"), rng.uniform(0, 0.5, shape).astype("float32")),
        }
    )
    nav = xr.Dataset(
        {
            "latitude": (("line", "pixel"), lat2d.astype("float32")),
            "longitude": (("line", "pixel"), lon2d.astype("float32")),
        }
    )
    return geo, nav


class TestGeolocate:
    def test_finds_latitude_longitude(self):
        _, nav = _swath()
        lat, lon = l2.geolocate(nav)
        assert lat.ndim == 2 and lon.ndim == 2
        assert lat.shape == lon.shape

    def test_raises_with_a_useful_message_when_absent(self):
        with pytest.raises(KeyError, match="no geolocation"):
            l2.geolocate(xr.Dataset({"chlor_a": (("line", "pixel"), np.zeros((2, 2)))}))


class TestInboxMask:
    def test_selects_only_pixels_inside_the_box(self):
        _, nav = _swath()
        lat, lon = l2.geolocate(nav)
        mask = l2.inbox_mask(lat, lon, config.GOA_NORTH)
        assert mask.any(), "synthetic swath should overlap the study box"
        assert lat[mask].min() >= config.GOA_NORTH["lat_min"]
        assert lat[mask].max() <= config.GOA_NORTH["lat_max"]
        assert lon[mask].min() >= config.GOA_NORTH["lon_min"]
        assert lon[mask].max() <= config.GOA_NORTH["lon_max"]

    def test_swath_that_misses_the_basin_yields_nothing(self):
        """Most overpasses miss a 5-25 km basin; that must be detectable, not an error."""
        _, nav = _swath(lat_range=(10.0, 9.0), lon_range=(0.0, 1.0))
        lat, lon = l2.geolocate(nav)
        assert not l2.inbox_mask(lat, lon, config.GOA_NORTH).any()

    def test_coordinate_style_selection_would_have_been_wrong(self):
        """The trap this module exists to avoid: `line` index is not latitude.

        A .sel() on the swath dims would slice by scan-line number and silently return the wrong
        pixels. The boolean mask selects strictly fewer pixels than a naive index slice of the
        same nominal extent.
        """
        geo, nav = _swath()
        lat, lon = l2.geolocate(nav)
        mask = l2.inbox_mask(lat, lon, config.GOA_NORTH)
        naive = geo.chlor_a.isel(line=slice(0, mask.shape[0]), pixel=slice(0, mask.shape[1])).size
        assert int(mask.sum()) < naive


class TestCropToMask:
    def test_crops_to_the_bounding_rectangle_keeping_adjacency(self):
        geo, nav = _swath()
        lat, lon = l2.geolocate(nav)
        mask = l2.inbox_mask(lat, lon, config.GOA_NORTH)
        out = l2.crop_to_mask(geo, mask)
        assert out.chlor_a.ndim == 2, "must stay 2-D so B1 can dilate a land buffer"
        assert out.sizes["line"] <= geo.sizes["line"]
        assert out.sizes["line"] * out.sizes["pixel"] >= int(mask.sum())

    def test_empty_mask_gives_an_empty_result_not_a_crash(self):
        geo, nav = _swath(lat_range=(10.0, 9.0), lon_range=(0.0, 1.0))
        lat, lon = l2.geolocate(nav)
        mask = l2.inbox_mask(lat, lon, config.GOA_NORTH)
        assert l2.crop_to_mask(geo, mask).chlor_a.size == 0


class TestSelectVariables:
    def test_keeps_chlorophyll_flags_and_every_rrs_band(self):
        geo, _ = _swath()
        keep = l2.select_variables(geo)
        assert "chlor_a" in keep
        assert "l2_flags" in keep, "B2 decides which flags to apply; ingest must preserve them"
        assert "Rrs_443" in keep and "Rrs_555" in keep

    def test_drops_variables_no_downstream_task_uses(self):
        geo, _ = _swath()
        assert "aot_869" not in l2.select_variables(geo)


class TestProductRegistry:
    def test_olci_uses_full_resolution_not_reduced(self):
        """EFR is 300 m, ERR is ~1.2 km. In a 5-25 km basin that difference decides gate G1."""
        for sensor in ("olci_s3a", "olci_s3b"):
            assert "EFR" in l2.L2_PRODUCTS[sensor]["short_name"]
            assert l2.L2_PRODUCTS[sensor]["res_km"] == 0.3

    def test_olci_is_fetched_first(self):
        assert l2.FETCH_ORDER[0].startswith("olci")

    def test_every_product_records_its_verification_date(self):
        assert pd.Timestamp(l2.PRODUCTS_VERIFIED_ON)
        for spec in l2.L2_PRODUCTS.values():
            assert spec["short_name"] and spec["version"] and spec["res_km"] > 0


class TestInventory:
    def test_empty_tree_gives_an_empty_frame_not_an_error(self, tmp_path):
        assert l2.build_inventory(tmp_path).empty

    def test_counts_granules_and_pixels_per_sensor_month(self, tmp_path):
        geo, _nav = _swath()
        ds = geo[["chlor_a", "l2_flags"]].copy()
        ds.attrs["inbox_pixels"] = 42
        for name in ("AQUA_MODIS.20240115T104500.L2.OC.nc", "AQUA_MODIS.20240116T104500.L2.OC.nc"):
            path = tmp_path / "modis_aqua" / "2024" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            ds.to_netcdf(path)

        inv = l2.build_inventory(tmp_path)
        assert len(inv) == 1
        assert inv.iloc[0]["sensor"] == "modis_aqua"
        assert inv.iloc[0]["month"] == "2024-01"
        assert int(inv.iloc[0]["granules"]) == 2
        assert int(inv.iloc[0]["pixels"]) == 84


class TestRealGranuleNames:
    """Verbatim from a live CMR response on 2026-08-03 — these are the names the fetch sees."""

    def test_olci_l2_name_yields_a_date_and_a_stable_id(self):
        from aqaba_chl.ingest.gridded import granule_date

        name = "S3A_OLCI_EFRNT.20240103T080440.L2.OC.nc"
        assert granule_date(name) == pd.Timestamp("2024-01-03")
        assert l2.granule_path("olci_s3a", granule_date(name), name.removesuffix(".nc")).name == (
            "S3A_OLCI_EFRNT.20240103T080440.L2.OC.nc"
        )

    def test_filename_comes_from_data_links_not_the_repr(self):
        from aqaba_chl.ingest.gridded import granule_filename

        class FakeGranule:
            def data_links(self):
                return [
                    "https://obdaac-tea.earthdatacloud.nasa.gov/"
                    + "ob-cumulus-prod-public/S3A_OLCI_EFRNT.20240103T080440.L2.OC.nc"
                ]

            def __str__(self):
                return "Collection: {'ShortName': 'OLCIS3A_L2_EFR_OC'}\nSpatial coverage: {...}"

        assert granule_filename(FakeGranule()) == "S3A_OLCI_EFRNT.20240103T080440.L2.OC.nc"


def test_granule_path_is_partitioned_by_sensor_and_year():
    path = l2.granule_path("olci_s3a", pd.Timestamp("2024-03-15"), "S3A_OL_2_EFR_x")
    assert path.parent.name == "2024"
    assert path.parent.parent.name == "olci_s3a"
    assert path.suffix == ".nc"

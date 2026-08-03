"""Tests for the gridded ingest (task A2).

Network- and credential-free by design: the pure helpers carry the logic that is easy to get
silently wrong (latitude orientation, the daily axis, n_valid), so they are tested directly
rather than through an integration run nobody can execute without a NASA account.
"""

import os
import ssl
import sys

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from aqaba_chl import config, schema
from aqaba_chl.ingest import gridded


def _l3m_like(times, *, lat_descending=True):
    """A miniature stand-in for an L3m granule subset: global-ish grid, lat descending."""
    lat = np.linspace(30.0, 28.0, 9, dtype="float32")
    if not lat_descending:
        lat = lat[::-1]
    lon = np.linspace(34.0, 36.0, 9, dtype="float32")
    shape = (len(times), len(lat), len(lon))
    rng = np.random.default_rng(0)
    return xr.Dataset(
        {
            "chlor_a": (("time", "lat", "lon"), rng.uniform(0.1, 0.6, shape).astype("float32")),
            "sst": (("time", "lat", "lon"), rng.uniform(21, 27, shape).astype("float32")),
        },
        coords={"time": times, "lat": lat, "lon": lon},
    )


class TestGranuleDate:
    @pytest.mark.parametrize(
        "name,expected",
        [
            ("AQUA_MODIS.20030101.L3m.DAY.CHL.chlor_a.4km.nc", "2003-01-01"),
            ("SNPP_VIIRS.20220315.L3m.DAY.CHL.chlor_a.4km.nc", "2022-03-15"),
            ("PACE_OCI.20240401T120000.L3m.DAY.BGC.chlor_a.4km.nc", "2024-04-01"),
        ],
    )
    def test_parses(self, name, expected):
        assert gridded.granule_date(name) == pd.Timestamp(expected)

    def test_returns_none_when_absent(self):
        assert gridded.granule_date("no_date_here.nc") is None


class TestGranuleFilename:
    """Regression tests for two bugs found by querying CMR before the first real run.

    Both filenames below are verbatim from a live CMR response on 2026-08-03.
    """

    def test_uses_data_links_not_the_repr(self):
        class FakeGranule:
            def data_links(self):
                return [
                    "https://obdaac-tea.earthdatacloud.nasa.gov/"
                    + "ob-cumulus-prod-public/AQUA_MODIS.20030101.L3m.DAY.CHL.chlor_a.4km.nc"
                ]

            def __str__(self):
                # What earthaccess actually renders — no filename anywhere in it.
                return "Collection: {'ShortName': 'MODISA_L3m_CHL'}\nSpatial coverage: {...}"

        assert gridded.granule_filename(FakeGranule()) == (
            "AQUA_MODIS.20030101.L3m.DAY.CHL.chlor_a.4km.nc"
        )

    def test_falls_back_to_str_when_no_links(self):
        class NoLinks:
            def data_links(self):
                raise RuntimeError("no links")

            def __str__(self):
                return "fallback"

        assert gridded.granule_filename(NoLinks()) == "fallback"


class TestDailyCompositeFilter:
    def test_accepts_a_daily_file(self):
        assert gridded.is_daily_composite("AQUA_MODIS.20030101.L3m.DAY.CHL.chlor_a.4km.nc")

    def test_rejects_the_mission_long_cumulative_composite(self):
        """`.CU.` spans 2002-2025 in one file; concatenating it would smear the whole record."""
        assert not gridded.is_daily_composite(
            "AQUA_MODIS.20020704_20250228.L3m.CU.CHL.chlor_a.9km.nc"
        )

    @pytest.mark.parametrize("period", ["8D", "MO", "YR", "CU"])
    def test_rejects_every_other_composite_period(self, period):
        assert not gridded.is_daily_composite(
            f"AQUA_MODIS.20030101_20030108.L3m.{period}.CHL.chlor_a.4km.nc"
        )

    def test_resolution_is_matchable_on_the_filename(self):
        """The 9 km twin ships alongside the 4 km file; the filter must separate them."""
        name4 = "AQUA_MODIS.20030101.L3m.DAY.CHL.chlor_a.4km.nc"
        name9 = "AQUA_MODIS.20030101.L3m.DAY.CHL.chlor_a.9km.nc"
        assert "4km" in name4 and "4km" not in name9

    def test_date_parses_from_a_real_daily_filename(self):
        assert gridded.granule_date("AQUA_MODIS.20030101.L3m.DAY.CHL.chlor_a.4km.nc") == (
            pd.Timestamp("2003-01-01")
        )

    def test_date_does_not_parse_from_a_cumulative_range(self):
        """`20020704_20250228` must not be read as a single day."""
        assert gridded.granule_date("AQUA_MODIS.20020704_20250228.L3m.CU.CHL.chlor_a.9km.nc") is None


class TestBboxSubset:
    def test_descending_latitude(self):
        """L3m ships lat descending; an ascending slice would silently return nothing."""
        ds = _l3m_like(pd.date_range("2020-01-01", periods=2), lat_descending=True)
        out = gridded.bbox_subset(ds, config.GOA_NORTH)
        assert out.sizes["lat"] > 0 and out.sizes["lon"] > 0
        assert float(out.lat.max()) <= config.GOA_NORTH["lat_max"]
        assert float(out.lat.min()) >= config.GOA_NORTH["lat_min"]

    def test_ascending_latitude_also_works(self):
        ds = _l3m_like(pd.date_range("2020-01-01", periods=2), lat_descending=False)
        out = gridded.bbox_subset(ds, config.GOA_NORTH)
        assert out.sizes["lat"] > 0

    def test_longitude_bounds_respected(self):
        ds = _l3m_like(pd.date_range("2020-01-01", periods=1))
        out = gridded.bbox_subset(ds, config.GOA_NORTH)
        assert float(out.lon.min()) >= config.GOA_NORTH["lon_min"]
        assert float(out.lon.max()) <= config.GOA_NORTH["lon_max"]


class TestDailyAxis:
    def test_absent_days_become_all_nan_rows(self):
        """Compacting missing days would make a 5-week-old value look like 'yesterday'."""
        times = pd.to_datetime(["2020-01-01", "2020-01-05", "2020-01-09"])
        ds = gridded.to_daily_axis(_l3m_like(times), "2020-01-01", "2020-01-10")
        assert ds.sizes["time"] == 10
        assert bool(ds.chlor_a.sel(time="2020-01-02").isnull().all())
        assert not bool(ds.chlor_a.sel(time="2020-01-05").isnull().all())

    def test_axis_is_gap_free(self):
        ds = gridded.to_daily_axis(
            _l3m_like(pd.to_datetime(["2020-01-01"])), "2020-01-01", "2020-01-31"
        )
        assert (np.diff(ds.time.values) == np.timedelta64(1, "D")).all()


class TestFinalize:
    def test_output_satisfies_the_contract(self):
        ds = gridded.to_daily_axis(
            _l3m_like(pd.to_datetime(["2020-01-01", "2020-01-03"])), "2020-01-01", "2020-01-05"
        )
        out = gridded.finalize(ds, sensor="modis_aqua", algorithm="OCx", source_product="test")
        schema.validate(out)  # raises on any violation

    def test_n_valid_counts_real_pixels(self):
        ds = gridded.to_daily_axis(
            _l3m_like(pd.to_datetime(["2020-01-01", "2020-01-03"])), "2020-01-01", "2020-01-05"
        )
        out = gridded.finalize(ds, sensor="modis_aqua", algorithm="OCx", source_product="test")
        assert int(out.n_valid.sel(time="2020-01-02")) == 0
        assert int(out.n_valid.sel(time="2020-01-01")) == out.sizes["lat"] * out.sizes["lon"]

    def test_nothing_is_gap_filled(self):
        """B2's pixel census is only meaningful if ingest never invents an observation."""
        ds = gridded.to_daily_axis(
            _l3m_like(pd.to_datetime(["2020-01-01"])), "2020-01-01", "2020-01-05"
        )
        out = gridded.finalize(ds, sensor="modis_aqua", algorithm="OCx", source_product="test")
        assert int((out.n_valid == 0).sum()) == 4


class TestProductRegistry:
    def test_every_sensor_in_config_that_we_ingest_has_a_product(self):
        for sensor in ("modis_aqua", "viirs_snpp", "olci_s3a", "olci_s3b", "pace_oci"):
            assert sensor in gridded.CHL_PRODUCTS
            assert gridded.CHL_PRODUCTS[sensor]["short_name"]
            assert gridded.CHL_PRODUCTS[sensor]["version"]

    def test_verification_date_is_recorded(self):
        """A product id with no verification date is a guess that will fail silently later."""
        assert pd.Timestamp(gridded.PRODUCTS_VERIFIED_ON)


class TestEnsureCaBundle:
    """Verified against the live host on 2026-08-03: TLS to obdaac-tea.earthdatacloud.nasa.gov
    fails on a bare macOS python.org interpreter and succeeds once certifi is applied."""

    def test_sets_certifi_when_the_system_bundle_is_absent(self, monkeypatch):
        pytest.importorskip("certifi")  # ships with the [ingest] extra, not with [dev]
        monkeypatch.delenv("SSL_CERT_FILE", raising=False)
        monkeypatch.delenv("REQUESTS_CA_BUNDLE", raising=False)
        monkeypatch.setattr(
            gridded.ssl,
            "get_default_verify_paths",
            lambda: ssl.DefaultVerifyPaths(None, None, "", "/nonexistent/cert.pem", "", ""),
        )
        bundle = gridded.ensure_ca_bundle()
        assert bundle is not None
        assert os.environ["SSL_CERT_FILE"] == bundle

    def test_never_overrides_a_deliberate_choice(self, monkeypatch):
        """A corporate proxy root set by the user must win over ours."""
        monkeypatch.setenv("SSL_CERT_FILE", "/my/corporate/root.pem")
        assert gridded.ensure_ca_bundle() is None
        assert os.environ["SSL_CERT_FILE"] == "/my/corporate/root.pem"

    def test_no_op_when_the_system_bundle_exists(self, monkeypatch, tmp_path):
        real = tmp_path / "cert.pem"
        real.write_text("")
        monkeypatch.delenv("SSL_CERT_FILE", raising=False)
        monkeypatch.setattr(
            gridded.ssl,
            "get_default_verify_paths",
            lambda: ssl.DefaultVerifyPaths(None, None, "", str(real), "", ""),
        )
        assert gridded.ensure_ca_bundle() is None
        assert "SSL_CERT_FILE" not in os.environ


class TestSslTranslation:
    """The real failure shape from a macOS python.org build, 2026-08-03.

    earthaccess buries the cert error ~120 lines down and re-raises it as FileNotFoundError on
    the granule URL, so the user reads "the file is missing" when the truth is "your Python has
    no CA bundle". The translation is what makes that recoverable without help.
    """

    def _real_shape(self):
        inner = ssl.SSLCertVerificationError(
            1, "[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: "
               "unable to get local issuer certificate (_ssl.c:992)"
        )
        try:
            try:
                raise inner
            except Exception as e:
                raise FileNotFoundError(
                    "https://obdaac-tea.earthdatacloud.nasa.gov/ob-cumulus-prod-public/"
                    "AQUA_MODIS.20200101.L3m.DAY.CHL.chlor_a.4km.nc"
                ) from e
        except FileNotFoundError as outer:
            return outer

    def test_detects_a_cert_failure_through_the_cause_chain(self):
        hint = gridded.explain_if_ssl(self._real_shape())
        assert hint is not None
        assert isinstance(hint, gridded.SetupProblem)

    def test_names_the_fix_command(self):
        msg = str(gridded.explain_if_ssl(self._real_shape()))
        # The path is shell-escaped (`Python\ 3.11`), so match the unambiguous tail only.
        assert "Certificates.command" in msg
        assert "SSL_CERT_FILE" in msg

    def test_says_it_is_not_a_missing_file(self):
        """The whole point: contradict the misleading FileNotFoundError."""
        assert "not a missing file" in str(gridded.explain_if_ssl(self._real_shape()))

    def test_unrelated_errors_pass_through_untouched(self):
        assert gridded.explain_if_ssl(ValueError("something else")) is None
        assert gridded.explain_if_ssl(FileNotFoundError("genuinely missing")) is None


class TestCredentialErrors:
    """A dev without an account, or without the ingest extra, must get a next step — not a
    library traceback. Both paths are tested because both are the *normal* first experience."""

    def test_missing_extra_says_how_to_install_it(self, monkeypatch):
        monkeypatch.setitem(sys.modules, "earthaccess", None)
        with pytest.raises(gridded.CredentialsMissing, match=r"\[ingest\]"):
            gridded._login_earthaccess()

    def test_missing_credentials_point_at_registration(self, monkeypatch):
        earthaccess = pytest.importorskip("earthaccess")  # skipped unless the extra is installed
        monkeypatch.setattr(earthaccess, "login", lambda **_: None)
        with pytest.raises(gridded.CredentialsMissing, match="urs.earthdata.nasa.gov"):
            gridded._login_earthaccess()


def test_availability_summary_counts_days_with_data():
    ds = gridded.to_daily_axis(
        _l3m_like(pd.to_datetime(["2020-01-01", "2020-06-01"])), "2020-01-01", "2020-12-31"
    )
    out = gridded.finalize(ds, sensor="modis_aqua", algorithm="OCx", source_product="test")
    assert int(gridded.availability_summary(out).iloc[0]) == 2


class TestDedupeByDate:
    """CMR lists every granule twice from 2023 onward — verified live 2026-08-03.

    2016-06 and 2020-06 return 30 granules for 30 dates; 2023-06, 2024-06 and 2025-06 return
    60 for the same 30. Left unhandled this crashed a completed hour-long pull at the reindex,
    and would otherwise have double-weighted three years of any climatology fitted on it.
    """

    def test_collapses_identical_duplicate_listings(self):
        n = "AQUA_MODIS.20230601.L3m.DAY.CHL.chlor_a.4km.nc"
        assert len(gridded.dedupe_by_date([("g1", n), ("g2", n)])) == 1

    def test_keeps_one_per_distinct_date(self):
        pairs = [
            ("a", "AQUA_MODIS.20230601.L3m.DAY.CHL.chlor_a.4km.nc"),
            ("b", "AQUA_MODIS.20230601.L3m.DAY.CHL.chlor_a.4km.nc"),
            ("c", "AQUA_MODIS.20230602.L3m.DAY.CHL.chlor_a.4km.nc"),
        ]
        out = gridded.dedupe_by_date(pairs)
        assert len(out) == 2
        assert [gridded.granule_date(n) for _, n in out] == [
            pd.Timestamp("2023-06-01"), pd.Timestamp("2023-06-02")
        ]

    def test_prefers_science_quality_over_nrt(self):
        pairs = [
            ("nrt", "AQUA_MODIS.20230601.L3m.DAY.CHL.chlor_a.NRT.4km.nc"),
            ("sci", "AQUA_MODIS.20230601.L3m.DAY.CHL.chlor_a.4km.nc"),
        ]
        assert gridded.dedupe_by_date(pairs)[0][0] == "sci"

    def test_output_is_date_ordered(self):
        pairs = [
            ("c", "AQUA_MODIS.20230603.L3m.DAY.CHL.chlor_a.4km.nc"),
            ("a", "AQUA_MODIS.20230601.L3m.DAY.CHL.chlor_a.4km.nc"),
        ]
        assert [g for g, _ in gridded.dedupe_by_date(pairs)] == ["a", "c"]

    def test_undated_names_are_dropped_not_crashed_on(self):
        assert gridded.dedupe_by_date([("x", "garbage.nc")]) == []


def test_daily_axis_survives_duplicate_timestamps():
    """The guard that stops an hour of downloads dying at the final reindex."""
    times = pd.to_datetime(["2020-01-01", "2020-01-01", "2020-01-03"])
    ds = _l3m_like(times)
    out = gridded.to_daily_axis(ds, "2020-01-01", "2020-01-05")
    assert out.sizes["time"] == 5
    assert not out.indexes["time"].has_duplicates

"""Level-3/Level-4 gridded chlorophyll and SST ingest for the northern Gulf of Aqaba.

Task A2. The fast path: L3m products are already mapped to a regular lat/lon grid, one file
per day, so this unblocks the baseline and dashboard workstreams without the L2 swath work.

Run it::

    python -m aqaba_chl.ingest.gridded --years 2003 2025
    python -m aqaba_chl.ingest.gridded --years 2003 2025 --source cmems

**Never gap-fill, interpolate or smooth here.** Task B2 measures how many observation days
actually exist; any filling in ingest corrupts that measurement and the corruption is not
detectable downstream. Missing days are kept as all-NaN slices with ``n_valid == 0``.

Coarse output is expected. The basin is 5-25 km wide and these products are 4 km, so a handful
of pixels per day is the honest result — see ``docs/tasks/B2-pixel-census-gate-g1.md``.
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import ssl
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from .. import config, schema

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------------------
# Product registry
# ---------------------------------------------------------------------------------------
# Verified 2026-08-03 by querying NASA CMR through earthaccess.search_datasets().
#
# ⚠ Two things here cost an afternoon to discover and are easy to get wrong again:
#
#   1. Ocean-colour chlorophyll lives under provider **OB_CLOUD**, not OB_DAAC. Searching
#      OB_DAAC returns SST products only and no chlorophyll at all, which looks like the
#      product was withdrawn rather than moved.
#   2. PACE chlorophyll is inside **PACE_OCI_L3M_BGC** (ocean biogeochemical properties).
#      There is no PACE_OCI_L3M_CHL collection.
#
# Re-verify with:
#   python -c "import earthaccess as e; [print(d['umm']['ShortName']) for d in
#              e.search_datasets(keyword='ocean color chlorophyll concentration level 3', count=120)]"
PRODUCTS_VERIFIED_ON = "2026-08-03"

CHL_PRODUCTS = {
    "modis_aqua": {"short_name": "MODISA_L3m_CHL", "version": "2022.0", "var": "chlor_a"},
    "viirs_snpp": {"short_name": "VIIRSN_L3m_CHL", "version": "2022.0", "var": "chlor_a"},
    "viirs_j1": {"short_name": "VIIRSJ1_L3m_CHL", "version": "2022.0", "var": "chlor_a"},
    "olci_s3a": {"short_name": "OLCIS3A_L3m_ERR_CHL", "version": "2022.0", "var": "chlor_a"},
    "olci_s3b": {"short_name": "OLCIS3B_L3m_ERR_CHL", "version": "2022.0", "var": "chlor_a"},
    "pace_oci": {"short_name": "PACE_OCI_L3M_BGC", "version": "3.2", "var": "chlor_a"},
    "seawifs": {"short_name": "SeaWiFS_L3m_CHL", "version": "2022.0", "var": "chlor_a"},
}

#: Diffuse attenuation coefficient at 490 nm — the underwater-light product, added 2026-08-07
#: for Variable A of the light/temperature brief. Same collection family, same processing version
#: and same OB_CLOUD provider as chlorophyll, so it rides the identical ingest path.
KD_PRODUCTS = {
    "modis_aqua": {"short_name": "MODISA_L3m_KD", "version": "2022.0", "var": "Kd_490"},
}

SST_PRODUCTS = {
    # streamable=False is a verified fact, not a default: oceandata.sci.gsfc.nasa.gov does not
    # serve HTTP range requests. Probing for it costs a batch and, at scale, hung a run
    # indefinitely — ea.open() opened ~120 sockets at 0% CPU with no timeout. Declared here so
    # the download path is taken from the first granule.
    "modis_aqua": {"short_name": "MODISA_L3m_SST", "version": "R2019.0", "var": "sst",
                   "streamable": False},
}

# CMEMS multi-sensor gap-free L4. ⚠ NOT verified against `copernicusmarine describe` — no
# account was available when this was written. Run `copernicusmarine describe --contains
# chlorophyll` and correct this before trusting the --source cmems path.
CMEMS_DATASETS = {
    "chl": "cmems_obs-oc_glo_bgc-plankton_my_l4-gapfree-multi-4km_P1D",
}

_GRANULE_DATE = re.compile(r"\.(\d{8})(?:T\d{6})?\.")


class CredentialsMissing(RuntimeError):
    """Raised with an actionable message rather than a library traceback."""


class SetupProblem(RuntimeError):
    """A local environment fault — not a credential fault and not our bug."""


def ensure_ca_bundle() -> str | None:
    """Point OpenSSL at certifi's CA bundle when the interpreter has none. Idempotent.

    macOS python.org builds ship *without* a usable CA bundle —
    ``ssl.get_default_verify_paths().openssl_cafile`` names a path that does not exist — so every
    HTTPS fetch from NASA dies with ``CERTIFICATE_VERIFY_FAILED``. The documented cure is to run
    ``/Applications/Python 3.11/Install Certificates.command``, but that is a manual step on a
    system directory, and every dev on this team would hit it independently.

    ``certifi`` is already installed as a transitive dependency, and OpenSSL honours
    ``SSL_CERT_FILE``, so we can repair the process in-place. Called before any network access.
    Returns the bundle path if it set one, else ``None``.

    An explicit ``SSL_CERT_FILE`` in the environment always wins — never override a deliberate
    choice, e.g. a corporate proxy's own root.
    """
    if os.environ.get("SSL_CERT_FILE"):
        return None

    default = ssl.get_default_verify_paths().openssl_cafile
    if default and Path(default).exists():
        return None

    try:
        import certifi
    except ImportError:
        return None

    bundle = certifi.where()
    os.environ["SSL_CERT_FILE"] = bundle
    os.environ.setdefault("REQUESTS_CA_BUNDLE", bundle)
    log.info("no system CA bundle at %s — using certifi (%s)", default, bundle)
    return bundle


def explain_if_ssl(exc: BaseException) -> SetupProblem | None:
    """Turn an SSL trust failure into the one command that fixes it.

    macOS python.org builds ship *without* a CA bundle: ``ssl.get_default_verify_paths()``
    points at ``.../etc/openssl/cert.pem``, which does not exist, so every HTTPS fetch from
    NASA fails with ``CERTIFICATE_VERIFY_FAILED``. The traceback surfaces ~120 lines down as a
    ``FileNotFoundError`` on the granule URL, which reads as "the file is missing" rather than
    "your Python cannot verify certificates". Hence this translation.
    """
    chain, seen = [], set()
    cur: BaseException | None = exc
    while cur is not None and id(cur) not in seen:
        seen.add(id(cur))
        chain.append(cur)
        cur = cur.__cause__ or cur.__context__
    if not any(
        isinstance(e, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(e)
        for e in chain
    ):
        return None

    paths = ssl.get_default_verify_paths()
    return SetupProblem(
        "SSL certificate verification failed talking to NASA — this is a local Python setup "
        "fault, not a credential problem and not a missing file.\n"
        f"  Python is looking for a CA bundle at: {paths.openssl_cafile}\n"
        f"  It exists: {Path(paths.openssl_cafile).exists() if paths.openssl_cafile else False}\n"
        "  Fix (macOS, python.org build), once and permanently:\n"
        "      /Applications/Python\\ 3.11/Install\\ Certificates.command\n"
        "  Or for this shell only:\n"
        '      export SSL_CERT_FILE=$(python -c "import certifi; print(certifi.where())")'
    )


# ---------------------------------------------------------------------------------------
# Pure helpers — unit-tested without network
# ---------------------------------------------------------------------------------------
def granule_date(name: str) -> pd.Timestamp | None:
    """Pull the date out of an L3m filename, e.g. ``AQUA_MODIS.20030101.L3m.DAY...``."""
    m = _GRANULE_DATE.search(name)
    return pd.Timestamp(m.group(1)) if m else None


def granule_filename(granule) -> str:
    """The granule's actual filename.

    ⚠ ``str(granule)`` is **not** the filename — earthaccess renders a multi-line summary
    starting ``Collection: {...}``. Matching a resolution or parsing a date out of that finds
    nothing (or something wrong), and the failure looks like "the archive has no data for this
    period". Verified against CMR 2026-08-03.
    """
    try:
        links = granule.data_links()
    except Exception:  # noqa: BLE001 — fall back rather than lose the granule
        links = []
    return links[0].rsplit("/", 1)[-1] if links else str(granule)


def is_daily_composite(filename: str) -> bool:
    """True for a single-day L3m file.

    A CMR search returns every temporal composite in the collection, mixed together: ``DAY``,
    ``8D``, ``MO``, ``YR`` and ``CU``. That last one is a *cumulative* mission-long mean —
    ``AQUA_MODIS.20020704_20250228.L3m.CU.CHL...`` spans 23 years in a single file. Concatenating
    it into a daily time series would silently smear the entire record into one timestep.
    """
    return ".DAY." in filename


def dedupe_by_date(pairs: list[tuple]) -> list[tuple]:
    """One granule per date, preferring science-quality over near-real-time.

    ⚠ CMR lists the same granule twice from 2023 onward — identical filenames, duplicated
    entries. 2016-2022 return one per date, 2023-2025 return two, which is why a 10-year
    window yielded 5,239 granules for 3,653 days. Concatenating both put duplicate timestamps
    on the time axis and made the whole dataset unreindexable; it would also have silently
    double-weighted three years of a climatology had it not crashed.
    """
    chosen: dict = {}
    for granule, name in pairs:
        stamp = granule_date(name)
        if stamp is None:
            continue
        if stamp in chosen:
            # NRT is provisional; prefer the science-quality twin when both are listed.
            if "NRT" in chosen[stamp][1] and "NRT" not in name:
                chosen[stamp] = (granule, name)
            continue
        chosen[stamp] = (granule, name)
    return [chosen[k] for k in sorted(chosen)]


def bbox_subset(ds: xr.Dataset, box: dict[str, float]) -> xr.Dataset:
    """Subset to a lon/lat box, tolerating either latitude ordering.

    L3m products ship latitude descending. Slicing a descending axis with an ascending
    slice silently returns an empty selection, which downstream looks like "no data that
    day" rather than a bug — hence the explicit orientation check.
    """
    lat_desc = bool(ds.lat.size > 1 and ds.lat[0] > ds.lat[-1])
    lat_slice = (
        slice(box["lat_max"], box["lat_min"]) if lat_desc else slice(box["lat_min"], box["lat_max"])
    )
    return ds.sel(lat=lat_slice, lon=slice(box["lon_min"], box["lon_max"]))


def to_daily_axis(ds: xr.Dataset, start: str, end: str) -> xr.Dataset:
    """Reindex onto a complete daily axis; absent days become all-NaN slices.

    The schema requires a gap-free daily axis. Absent *rows* and all-NaN *rows* mean
    different things: a baseline model computing "yesterday's value" over compacted rows
    would silently treat a day five weeks back as adjacent.
    """
    if ds.indexes["time"].has_duplicates:
        # Should be unreachable once dedupe_by_date has run; keeping the first occurrence
        # beats crashing after an hour of downloads.
        log.warning("dropping %d duplicate timestamps before reindex",
                    len(ds.time) - len(ds.indexes["time"].unique()))
        ds = ds.isel(time=np.unique(ds.indexes["time"].values, return_index=True)[1])
    full = pd.date_range(start, end, freq="D")
    return ds.reindex(time=full)


def finalize(
    ds: xr.Dataset,
    *,
    sensor: str,
    algorithm: str,
    source_product: str,
    region: str = "GOA_NORTH",
) -> xr.Dataset:
    """Apply dtypes, compute ``n_valid``, attach required attrs, and validate."""
    out = xr.Dataset(
        {
            "chlor_a": ds["chlor_a"].astype("float32"),
            "sst": ds["sst"].astype("float32"),
        },
        coords={
            "time": ds["time"],
            "lat": ds["lat"].astype("float32"),
            "lon": ds["lon"].astype("float32"),
        },
    )
    out["chlor_a"].attrs["units"] = "mg m-3"
    out["sst"].attrs["units"] = "degree_Celsius"

    n_valid = np.isfinite(out["chlor_a"].values).sum(axis=(1, 2)).astype("int32")
    out["n_valid"] = xr.DataArray(n_valid, dims=("time",), attrs={"units": "count"})

    out.attrs.update(
        sensor=sensor,
        algorithm=algorithm,
        source_product=source_product,
        region=region,
        created_utc=datetime.now(UTC).isoformat(timespec="seconds"),
        pipeline_version="0.1.0",
        products_verified_on=PRODUCTS_VERIFIED_ON,
    )
    schema.validate(out)
    return out


def availability_summary(ds: xr.Dataset) -> pd.Series:
    """Days with at least one valid pixel, per year. The number B2 and D1 both need first."""
    s = ds["n_valid"].to_pandas()
    return s.resample("YE").apply(lambda x: int((x > 0).sum()))


# ---------------------------------------------------------------------------------------
# NASA path
# ---------------------------------------------------------------------------------------
def _login_earthaccess():
    ensure_ca_bundle()  # before anything opens a socket

    try:
        import earthaccess
    except ImportError as exc:
        raise CredentialsMissing(
            'earthaccess is not installed. Run `pip install -e ".[ingest]"` — the ingest '
            "dependencies are an extra so CI and the other workstreams stay light."
        ) from exc

    try:
        auth = earthaccess.login(persist=True)
    except Exception as exc:
        raise CredentialsMissing(
            "NASA Earthdata login failed. Register free at https://urs.earthdata.nasa.gov "
            "then run `python -c \"import earthaccess; earthaccess.login(persist=True)\"` once. "
            f"Underlying error: {exc}"
        ) from exc
    if auth is None or not getattr(auth, "authenticated", False):
        raise CredentialsMissing(
            "NASA Earthdata credentials not found. Register at https://urs.earthdata.nasa.gov "
            'then run `python -c "import earthaccess; earthaccess.login(persist=True)"` once.'
        )
    return earthaccess


#: Products whose granules cannot be streamed and must be downloaded first. Populated at
#: runtime the first time a stream turns out to be non-seekable, so the cost is one granule.
_NEEDS_DOWNLOAD: set[str] = {
    spec["short_name"] for spec in SST_PRODUCTS.values() if not spec.get("streamable", True)
}


def _open_granule(ea, granule, handle, name: str, spec: dict):
    """Open a granule, falling back to a cached local download when streaming can't seek.

    Chlorophyll (provider ``OB_CLOUD``, host ``obdaac-tea.earthdatacloud.nasa.gov``) supports
    HTTP range requests, so it streams and only the study box crosses the network. SST
    (provider ``OB_DAAC``, host ``oceandata.sci.gsfc.nasa.gov``) does not: fsspec hands back a
    non-seekable stream and HDF5 fails with ``Cannot seek streaming HTTP file``. Verified on
    2026-08-03 — the first credentialed run lost 20/20 SST granules to exactly this.

    Returns ``(dataset, downloaded_path_or_None)``. The caller deletes the file after
    subsetting unless ``--keep-cache`` is given: these are *global* granules (~12 MB each) and
    we keep 143 pixels from each, so a decade of SST would otherwise leave ~45 GB on disk to
    show for ~40 MB of wanted data.
    """
    short = spec["short_name"]
    if short not in _NEEDS_DOWNLOAD and handle is not None:
        try:
            return xr.open_dataset(handle, engine="h5netcdf"), None
        except Exception as exc:
            if "seek" not in str(exc).lower():
                raise
            log.info("%s cannot be streamed — switching to cached download", short)
            _NEEDS_DOWNLOAD.add(short)

    cache = config.RAW / "l3" / short
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / name
    if not path.exists():
        ea.download([granule], str(cache))
    return xr.open_dataset(path), path



def _read_one(ea, granule, handle, name: str, spec: dict, box: dict, keep_cache: bool):
    """Subset one granule to the box.

    Returns ``(slice_or_None, retryable)``. ``retryable`` marks a failure worth another
    attempt — under concurrency the archive intermittently refuses a request, and earthaccess
    surfaces that by returning the *exception object* in place of a file handle rather than
    raising, which is why such failures used to log a blank reason.
    """
    stamp = granule_date(name)
    if stamp is None:
        log.warning("no parseable date in %s — skipping", name)
        return None, False
    if isinstance(handle, BaseException):
        handle = None  # fall through to the download path below
    try:
        g, downloaded = _open_granule(ea, granule, handle, name, spec)
        try:
            sub = bbox_subset(g[[spec["var"]]], box).load()
        finally:
            g.close()
            if downloaded and not keep_cache:
                downloaded.unlink(missing_ok=True)
    except Exception as exc:
        if hint := explain_if_ssl(exc):
            raise hint from exc
        log.debug("granule %s failed (%s): %s", stamp.date(), type(exc).__name__, exc)
        return None, True
    return sub.expand_dims(time=[stamp]), False


def _fetch_variable(
    ea, spec: dict, start: str, end: str, box: dict, resolution: str,
    *, limit: int | None = None, batch_size: int = 40, keep_cache: bool = False, workers: int = 8,
) -> xr.Dataset:
    """Search, stream and concatenate one L3m variable over the box."""
    results = ea.search_data(
        short_name=spec["short_name"],
        version=spec["version"],
        temporal=(start, end),
        bounding_box=(box["lon_min"], box["lat_min"], box["lon_max"], box["lat_max"]),
    )
    # Filter on the real filename, and to single-day composites only. Both matter — see
    # granule_filename() and is_daily_composite() for what goes wrong otherwise.
    named = [(g, granule_filename(g)) for g in results]
    kept = [(g, n) for g, n in named if is_daily_composite(n) and resolution in n]
    log.info(
        "%s: %d granules from CMR, %d daily @%s",
        spec["short_name"],
        len(named),
        len(kept),
        resolution,
    )
    before = len(kept)
    kept = dedupe_by_date(kept)
    if before != len(kept):
        log.info("  deduped %d duplicate CMR listings -> %d unique dates", before - len(kept),
                 len(kept))

    if limit:
        kept = kept[:limit]
        log.info("  --limit %d applied", limit)

    if not kept:
        log.warning(
            "no %s granules matched .DAY. + %s — sample names: %s",
            spec["short_name"],
            resolution,
            [n for _, n in named[:3]],
        )
        return xr.Dataset()

    # Open in batches. earthaccess.open() HEADs every URL up front, so opening 367 granules at
    # once means one transient failure discards the whole pull before a single byte is written.
    slices = []
    for start_i in range(0, len(kept), batch_size):
        batch = kept[start_i : start_i + batch_size]
        # Products flagged non-streamable must NOT go through ea.open(): it issues a range
        # request per granule to a host that does not serve them, opens ~120 sockets and hangs
        # with no timeout. That stalled a decade-scale run indefinitely at 0% CPU.
        if spec["short_name"] in _NEEDS_DOWNLOAD:
            handles = [None] * len(batch)
        else:
          try:
            handles = ea.open([g for g, _ in batch])
          except Exception as exc:
            if hint := explain_if_ssl(exc):
                raise hint from exc
            log.warning("batch %d-%d failed to open: %s", start_i, start_i + len(batch), exc)
            continue

        # Pre-download the whole batch when this product cannot stream: one bulk call is
        # far faster than N sequential ones, and earthaccess parallelises internally.
        if spec["short_name"] in _NEEDS_DOWNLOAD:
            cache = config.RAW / "l3" / spec["short_name"]
            cache.mkdir(parents=True, exist_ok=True)
            missing = [g for g, n in batch if not (cache / n).exists()]
            if missing:
                ea.download(missing, str(cache))

        # Reads are network-bound, so threads help even under the GIL.
        def run(pairs, handles_, n_workers):
            # ⚠ earthaccess.open() can return FEWER handles than granules requested — under
            # sustained load it drops failures instead of raising. zip() would then silently
            # truncate, so those granules are never attempted, never logged and never retried.
            # That cost ~a third of a decade-scale pull before it was caught: the only visible
            # symptom was the progress counter advancing by 20 per batch of 40.
            handles_ = list(handles_)
            if len(handles_) < len(pairs):
                log.warning(
                    "open() returned %d handles for %d granules — downloading the other %d",
                    len(handles_), len(pairs), len(pairs) - len(handles_),
                )
                handles_ += [None] * (len(pairs) - len(handles_))
            out, retry = [], []
            with ThreadPoolExecutor(max_workers=n_workers) as pool:
                futures = {
                    pool.submit(_read_one, ea, g, h, n, spec, box, keep_cache): (g, n)
                    for h, (g, n) in zip(handles_, pairs)
                }
                for fut, (g, n) in futures.items():
                    got, retryable = fut.result()  # a SetupProblem propagates and aborts
                    if got is not None:
                        out.append(got)
                    elif retryable:
                        retry.append((g, n))
            return out, retry

        got, retry = run(batch, handles, workers)
        slices.extend(got)

        # One retry at reduced concurrency. The archive throttles under load and drops
        # requests; without this ~10% of an otherwise-good decade is lost silently.
        if retry:
            log.info("  retrying %d granules at lower concurrency", len(retry))
            try:
                got2, still_failing = run(retry, ea.open([g for g, _ in retry]),
                                          max(2, workers // 4))
                slices.extend(got2)
            except Exception as exc:
                if hint := explain_if_ssl(exc):
                    raise hint from exc
                still_failing = retry
            for _, n in still_failing:
                log.warning("gave up on %s after retry", n)

        log.info("  %d/%d granules read", len(slices), len(kept))

    if not slices:
        return xr.Dataset()
    return xr.concat(slices, dim="time").sortby("time")


def fetch_nasa(
    start: str, end: str, *, sensor: str, box: dict, resolution: str = "4km",
    limit: int | None = None, keep_cache: bool = False, workers: int = 8,
    skip_sst: bool = False, checkpoint=None,
) -> xr.Dataset:
    """Build the gridded store from NASA L3m chlorophyll + MODIS-Aqua SST."""
    ea = _login_earthaccess()

    chl = _fetch_variable(ea, CHL_PRODUCTS[sensor], start, end, box, resolution, limit=limit, keep_cache=keep_cache, workers=workers)
    if not chl:
        raise RuntimeError(f"no chlorophyll granules returned for {sensor} over {start}..{end}")

    # Bank chlorophyll before SST is attempted. Nothing is written until the whole pull
    # finishes, so a stall in the second variable used to destroy an hour of work in the
    # first — twice. The checkpoint makes that unlosable.
    if checkpoint is not None:
        checkpoint(finalize(
            to_daily_axis(
                xr.Dataset({"chlor_a": chl["chlor_a"],
                            "sst": xr.full_like(chl["chlor_a"], np.nan)}),
                start, end),
            sensor=sensor, algorithm="OCx/OCI (product default)",
            source_product=f"{CHL_PRODUCTS[sensor]['short_name']} (chlorophyll only, checkpoint)",
        ))

    if skip_sst:
        log.info("--skip-sst given: writing an all-NaN sst field")
        sst = xr.Dataset()
    else:
        sst = _fetch_variable(ea, SST_PRODUCTS["modis_aqua"], start, end, box, resolution,
                              limit=limit, keep_cache=keep_cache, workers=workers)
    if sst:
        # Both are standard L3m grids and should align exactly; nearest-reindex is a guard,
        # not a resampling step, and it never invents a value where none exists.
        sst = sst.reindex_like(chl, method="nearest", tolerance=1e-6)
    else:
        log.warning("no SST granules — writing an all-NaN sst field")
        sst = xr.Dataset({"sst": xr.full_like(chl["chlor_a"], np.nan)})

    merged = xr.Dataset({"chlor_a": chl["chlor_a"], "sst": sst["sst"]})
    merged = to_daily_axis(merged, start, end)
    return finalize(
        merged,
        sensor=sensor,
        algorithm="OCx/OCI (product default)",
        source_product=(
            f"{CHL_PRODUCTS[sensor]['short_name']} v{CHL_PRODUCTS[sensor]['version']} + "
            f"{SST_PRODUCTS['modis_aqua']['short_name']} v{SST_PRODUCTS['modis_aqua']['version']}"
        ),
    )


# ---------------------------------------------------------------------------------------
# CMEMS path
# ---------------------------------------------------------------------------------------
def fetch_cmems(start: str, end: str, *, box: dict) -> xr.Dataset:
    """Build the store from the CMEMS multi-sensor gap-free L4 product.

    A deliberate second opinion on the same variable: NASA and CMEMS disagreeing is the
    cheapest available check that neither is systematically wrong. Note the product is
    *gap-filled by the provider*, so its ``n_valid`` is not comparable to the NASA path's —
    task B2 must use the NASA/L2 numbers for the pixel census.
    """
    try:
        import copernicusmarine
    except ImportError as exc:
        raise CredentialsMissing(
            "copernicusmarine is not installed. `pip install -e \".[ingest]\"`"
        ) from exc

    try:
        ds = copernicusmarine.open_dataset(
            dataset_id=CMEMS_DATASETS["chl"],
            variables=["CHL"],
            minimum_longitude=box["lon_min"],
            maximum_longitude=box["lon_max"],
            minimum_latitude=box["lat_min"],
            maximum_latitude=box["lat_max"],
            start_datetime=start,
            end_datetime=end,
        )
    except Exception as exc:
        raise CredentialsMissing(
            "Copernicus Marine access failed. Register free at https://marine.copernicus.eu "
            "then run `copernicusmarine login` once. Also re-check CMEMS_DATASETS against "
            "`copernicusmarine describe --contains chlorophyll` — the id in this module is "
            f"UNVERIFIED. Underlying error: {exc}"
        ) from exc

    ds = ds.rename({"CHL": "chlor_a", "latitude": "lat", "longitude": "lon"})
    if ds.lat.size > 1 and ds.lat[0] < ds.lat[-1]:
        ds = ds.isel(lat=slice(None, None, -1))
    ds["sst"] = xr.full_like(ds["chlor_a"], np.nan)
    ds = to_daily_axis(ds, start, end)
    return finalize(
        ds,
        sensor="cmems_multi",
        algorithm="CMEMS gap-free L4 multi-sensor",
        source_product=CMEMS_DATASETS["chl"],
    )


# ---------------------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--years", nargs=2, type=int, metavar=("START", "END"), required=True)
    p.add_argument("--sensor", default="modis_aqua", choices=sorted(CHL_PRODUCTS))
    p.add_argument("--source", default="nasa", choices=["nasa", "cmems"])
    p.add_argument("--resolution", default="4km", choices=["4km", "9km"])
    p.add_argument("--region", default="GOA_NORTH", choices=["GOA_NORTH", "GOA_FULL"])
    p.add_argument("--out", default=None)
    p.add_argument("--skip-sst", action="store_true",
                   help="chlorophyll only — bank it without risking it on the SST pull")
    p.add_argument("--workers", type=int, default=8,
                   help="concurrent granule reads (network-bound; 8 is a good default)")
    p.add_argument("--keep-cache", action="store_true",
                   help="keep downloaded granules under data/raw/l3 (debugging; ~12 MB each)")
    p.add_argument("--limit", type=int, default=None,
                   help="stop after N granules — use for a fast smoke test")
    args = p.parse_args(argv)

    # Root handler at INFO so our progress actually prints, then silence the one library
    # that is genuinely noisy: fsspec logs "BlockCache fetching block" for every byte-range
    # read — two per granule, ~7,000 lines for a decade.
    #
    # Setting the *logger* to INFO while leaving the *handler* at WARNING does not work:
    # records propagate to the root handler and are dropped there. That mistake made a
    # decade-scale run completely silent.
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S")
    # earthaccess emits a DataGranule.size deprecation via `warnings`, not `logging`, once per
    # batch — ~130 lines of noise in a decade-scale log that no logger config can suppress.
    warnings.filterwarnings("ignore", category=FutureWarning, module="earthaccess")
    for noisy in ("fsspec", "fsspec.implementations.http", "urllib3", "botocore", "s3fs"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    box = getattr(config, args.region)
    start, end = f"{args.years[0]}-01-01", f"{args.years[1]}-12-31"
    out = args.out or config.GRIDDED_STORE

    config.PROCESSED.mkdir(parents=True, exist_ok=True)

    def _checkpoint(ds_partial):
        ds_partial.chunk({"time": 365}).to_zarr(out, mode="w")
        log.info("checkpoint: chlorophyll written to %s (%d days with data)",
                 out, int((ds_partial.n_valid > 0).sum()))

    try:
        if args.source == "nasa":
            ds = fetch_nasa(
                start, end, sensor=args.sensor, box=box,
                resolution=args.resolution, limit=args.limit,
                keep_cache=args.keep_cache, workers=args.workers,
                skip_sst=args.skip_sst, checkpoint=_checkpoint,
            )
        else:
            ds = fetch_cmems(start, end, box=box)
    except (CredentialsMissing, SetupProblem) as exc:
        log.error("%s", exc)
        return 2

    config.PROCESSED.mkdir(parents=True, exist_ok=True)
    ds.chunk({"time": 365}).to_zarr(out, mode="w")
    log.info("wrote %s  dims=%s", out, dict(ds.sizes))

    print("\nDays with at least one valid pixel, per year:")
    print(availability_summary(ds).to_string())
    print(
        "\nHand this table to whoever owns B2 (pixel census) and D1 (baselines) — "
        "both need it before their own work means anything."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

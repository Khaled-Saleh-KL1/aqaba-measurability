"""ERA5 surface fluxes over the Gulf of Aqaba — the forcing for Component B.

    python -m aqaba_chl.ingest.era5 --years 2002 2026     # one request per year
    python -m aqaba_chl.ingest.era5 --years 2004 2004 --dry-run

Component B's chain is::

    cumulative winter     winter mixed      nutrient        spring bloom
    air-sea heat loss --> layer depth  -->  injection  -->  magnitude + onset
    (THIS MODULE)         (CTD)             (nitrate)       (the deliverable)

**Why this can work where temperature failed.** Brief §3 closes SST -> chlorophyll at three
independent scales, and this module does not reopen it. Mixing depth is not set by temperature;
it is set by heat loss *integrated over weeks*. A quantity built from an integral does not forget
itself in three days, which is exactly why the 2-3 day memory that bounds Component A need not
bound Component B.

WHICH VARIABLES, AND WHY ONLY THESE
-----------------------------------
The CDS web form will happily hand you ~250 variables for 87 years of global hourly data. That
request is petabytes and will never complete. Nine variables over one box is what the physics
needs::

    surface_net_solar_radiation       ┐
    surface_net_thermal_radiation     │ these four SUM to net surface heat flux, whose
    surface_sensible_heat_flux        │ negative integral over the cooling season IS the
    surface_latent_heat_flux          ┘ primary Component B predictor
    10m_u_component_of_wind           ┐ wind stress — the other half of the mixing energy
    10m_v_component_of_wind           ┘ budget; convection alone does not set MLD
    2m_temperature                    ┐ the bulk-formula inputs, kept so a 1-D mixed-layer
    2m_dewpoint_temperature           │ model (brief §6 step 2) can be forced directly from
    evaporation                       ┘ this store without a second download

Everything else in that list — wave spectra, lake variables, vegetation, ozone — is irrelevant to
a mixed-layer budget in a desert gulf.

⚠ **SIGN CONVENTION IS CHECKED AT RUNTIME, NOT ASSUMED.** ERA5 surface fluxes are accumulations in
J m-2 over the hour, positive **downward** (into the surface). So a *negative* net flux is the
ocean losing heat, and cumulative winter heat loss is the negative integral. Getting this backwards
inverts the entire Component B predictor while leaving every array finite and plausible — the
exact shape of failure ``docs/record/findings-log.md`` §4 says is the expensive kind. :func:`net_heat_flux`
therefore asserts the seasonal cycle comes out the right way round and refuses to return a series
that says the northern Red Sea gains heat in January.

⚠ ERA5 has ~5 day latency. Fine for training; check before designing operational use.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from .. import config

log = logging.getLogger(__name__)

#: N, W, S, E — the CDS "area" ordering, which is NOT the bounding-box ordering used elsewhere
#: in this package. Copied verbatim from brief §9 so the two cannot drift apart silently.
AQABA_AREA = [29.6, 34.15, 27.85, 35.25]

DATASET = "reanalysis-era5-single-levels"

#: The four components whose sum is the net surface heat flux.
FLUX_VARS = (
    "surface_net_solar_radiation",
    "surface_net_thermal_radiation",
    "surface_sensible_heat_flux",
    "surface_latent_heat_flux",
)

#: 10 m wind, for the skin/bulk question. ⚠ **This is now the ONLY live purpose of the ERA5
#: pull.** The flux components were fetched to drive Component B's mixed-layer chain, and that
#: chain died with the Step 1 null (RESULTS.md §2.6) — nothing downstream needs them. The wind
#: has a live use the fluxes never had: the cool-skin offset is wind-dependent, and ERA5 covers
#: every thermal matchup date back to 1940.
WIND_VARS = ("10m_u_component_of_wind", "10m_v_component_of_wind")

VARIABLES = (*FLUX_VARS, *WIND_VARS,
             "2m_temperature", "2m_dewpoint_temperature", "evaporation")

RAW_DIR = config.RAW / "era5"

#: ERA5 accumulations are per hour, in J m-2. Divide by this for W m-2.
SECONDS_PER_ACCUMULATION = 3600.0

#: Months when the northern Gulf of Aqaba is losing heat and convecting. Deliberately wider than
#: `config.SEASON_MONTHS["mixed"]` because the *integral* starts when the flux turns negative,
#: which is before the mixed layer is deep.
COOLING_MONTHS = (10, 11, 12, 1, 2, 3)


def _client():
    try:
        import cdsapi
    except ImportError as exc:
        raise RuntimeError(
            'cdsapi is not installed. Run `pip install -e ".[ingest]"`.'
        ) from exc
    if not (Path.home() / ".cdsapirc").exists():
        raise RuntimeError(
            "~/.cdsapirc not found. Create it with two lines:\n"
            "  url: https://cds.climate.copernicus.eu/api\n"
            "  key: <your CDS personal access token>\n"
            "⚠ That file is a credential — never commit it."
        )
    return cdsapi.Client()


#: Field count above which CDS answers ``403 cost limits exceeded``. **Measured, not guessed** —
#: probed against the live API on 2026-08-06::
#:
#:     9 vars x  1 month   =  6,696 fields   ACCEPTED   (734 kB)
#:     9 vars x  3 months  = 19,440 fields   ACCEPTED   (1.85 MB)
#:     9 vars x  6 months  = 39,096 fields   REJECTED
#:     9 vars x 12 months  = 78,840 fields   REJECTED
#:
#: So the true ceiling is somewhere in (19_440, 39_096]. One year of ONE hourly variable is
#: 365 x 24 = 8,760, comfortably inside it.
#:
#: ⚠ **The split is per variable-year, not per quarter, and the reason is not request count.**
#: Quarterly would be 4 requests a year instead of 9. But a multi-variable request returns a
#: **zip** — ERA5 splits instantaneous and accumulated variables into separate streams — so every
#: download would need unpacking and merging, and a partial year would be a hole *inside* a file.
#: One variable per file means a missing year is a missing filename, which is visible.
CDS_MAX_FIELDS_ACCEPTED = 19_440
CDS_MAX_FIELDS_REJECTED = 39_096


def request_for(year: int, variable: str) -> dict:
    """The CDS request for one variable-year. See :data:`CDS_MAX_FIELDS_ACCEPTED` for why it is split."""
    return {
        "product_type": ["reanalysis"],
        "variable": [variable],
        "year": [str(year)],
        "month": [f"{m:02d}" for m in range(1, 13)],
        "day": [f"{d:02d}" for d in range(1, 32)],
        "time": [f"{h:02d}:00" for h in range(24)],
        "area": AQABA_AREA,
        # netCDF, not GRIB: the rest of this package reads netCDF through xarray, and GRIB would
        # add an eccodes/cfgrib system dependency for no gain on a dataset this small.
        "data_format": "netcdf",
        "download_format": "unarchived",
    }


def fetch_year(year: int, out_dir: Path = RAW_DIR, *, dry_run: bool = False,
               variables: tuple[str, ...] = VARIABLES) -> list[Path]:
    """Download one year as one file per variable, skipping files already on disk.

    Per-variable-per-year files for the same reason the MODIS backfill uses per-year stores: what
    lands is banked, and a failure is retried without re-fetching the rest (findings-log §4
    trap 9). CDS queues each request server-side, so this is slow but unattended.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    got = []
    for var in variables:
        path = out_dir / f"era5_aqaba_{year}_{var}.nc"
        if path.exists():
            log.info("%d %s already on disk", year, var)
            got.append(path)
            continue
        if dry_run:
            log.info("[dry-run] %d %s -> %s", year, var, path.name)
            continue
        try:
            _client().retrieve(DATASET, request_for(year, var), str(path))
            log.info("%d %s -> %.2f MB", year, var, path.stat().st_size / 1e6)
            got.append(path)
        except Exception as exc:  # noqa: BLE001 — one variable must not lose the year
            log.error("%d %s failed: %s", year, var, str(exc).splitlines()[-1][:120])
    return got


def load(out_dir: Path = RAW_DIR) -> xr.Dataset:
    """Every downloaded year, concatenated on time."""
    files = sorted(out_dir.glob("era5_aqaba_*.nc"))
    if not files:
        raise FileNotFoundError(f"no ERA5 files under {out_dir} — run this module's CLI first")
    # by_coords merges the per-variable files on their shared time/lat/lon axes.
    ds = xr.open_mfdataset(files, combine="by_coords", compat="override", coords="minimal")
    return ds.rename({"valid_time": "time"}) if "valid_time" in ds.dims else ds


def net_heat_flux(ds: xr.Dataset) -> pd.Series:
    """Basin-mean net surface heat flux, W m-2, positive INTO the ocean.

    The sum of the four components, converted from hourly J m-2 accumulations. Averaged over the
    box, so it is a series in time only.

    ⚠ Raises if the sign convention does not come out as documented. The northern Red Sea must
    lose heat in winter and gain it in summer; if this assertion fires, either ERA5 changed its
    convention or a variable was renamed, and every Component B number downstream would otherwise
    be silently inverted.
    """
    short = {"surface_net_solar_radiation": "ssr", "surface_net_thermal_radiation": "str",
             "surface_sensible_heat_flux": "sshf", "surface_latent_heat_flux": "slhf"}
    total = None
    for long_name, code in short.items():
        name = code if code in ds else long_name
        if name not in ds:
            raise KeyError(f"{long_name} ({code}) missing from the ERA5 store")
        da = ds[name]
        total = da if total is None else total + da

    dims = [d for d in total.dims if d != "time"]
    q = (total.mean(dims) / SECONDS_PER_ACCUMULATION).to_series().sort_index()

    monthly = q.groupby(q.index.month).mean()
    if not (monthly.loc[list(set(COOLING_MONTHS) & {1, 2, 12})].mean() < 0 < monthly.loc[[6, 7, 8]].mean()):
        raise ValueError(
            "ERA5 net heat flux failed its sign check: this basin must LOSE heat in winter "
            f"and GAIN it in summer. Got winter {monthly.loc[[1, 2, 12]].mean():.1f} W m-2, "
            f"summer {monthly.loc[[6, 7, 8]].mean():.1f} W m-2. Do not use this series — the "
            "Component B predictor would be inverted while looking entirely plausible."
        )
    return q


def cumulative_winter_heat_loss(q: pd.Series) -> pd.Series:
    """Heat lost per cooling season, J m-2, one value per season. **The Component B predictor.**

    Integrates the negative part of the net flux from 1 October through 31 March and labels the
    season by the year it *ends* in — so season 2012 means Oct 2011 to Mar 2012, and pairs with
    the winter mixing and the spring bloom of 2012. Pairing it with the wrong year shifts the whole
    analysis by twelve months and still produces a correlation.
    """
    loss = (-q.clip(upper=0)) * SECONDS_PER_ACCUMULATION  # W m-2 back to J m-2 per hour
    in_season = loss[loss.index.month.isin(COOLING_MONTHS)]
    season = np.where(in_season.index.month >= 10,
                      in_season.index.year + 1, in_season.index.year)
    out = in_season.groupby(season).sum()
    out.index.name = "season_ending"
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--years", nargs=2, type=int, metavar=("START", "END"), default=[2002, 2026])
    p.add_argument("--out", default=str(RAW_DIR))
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--wind-only", action="store_true",
                   help="10 m u/v wind only — the only variables with a live purpose since the "
                        "Component B null retired the mixed-layer chain the fluxes were for")
    p.add_argument("--fluxes-only", action="store_true",
                   help="the four heat-flux components only — the Component B critical path. "
                        "The other five are only needed to force a 1-D mixed-layer model, which "
                        "brief §6 forbids building until the MLD -> bloom link is verified.")
    args = p.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S")
    out = Path(args.out)
    variables = (WIND_VARS if args.wind_only
                 else FLUX_VARS if args.fluxes_only else VARIABLES)
    years = range(args.years[0], args.years[1] + 1)
    log.info("%d years x %d variables = %d CDS requests, each queued server-side",
             len(years), len(variables), len(years) * len(variables))
    for year in years:
        try:
            fetch_year(year, out, dry_run=args.dry_run, variables=variables)
        except Exception as exc:  # noqa: BLE001 — one bad year must not lose the rest
            log.error("%d failed: %s", year, exc)
    return 0


if __name__ == "__main__":
    sys.exit(main())

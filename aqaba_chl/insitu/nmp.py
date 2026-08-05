"""Parse the Israel NMP in-situ record into one tidy long table. **Task C1.**

    load_nmp(raw_dir) -> DataFrame[datetime, station, lat, lon, depth_m,
                                   variable, value, units, source_file]

Three source families, all harvested from the NMP portal (see
``reports/c1_data_inventory.md`` for how, and ``reports/c1_nmp_access.md`` for why it
took a browser):

    Open_Water_Cruise_*.csv   depth-resolved bottle chemistry, 4 stations, 0-862 m
    Coastal_Cruise_*.csv      surface chemistry + Secchi depth, 8 stations
    Pier_SST_Chla_*.csv       near-daily SST and chlorophyll at the institute pier

CTD profiles live in .xls and are handled separately by :func:`load_ctd_casts` — a
million-and-a-half scan records do not belong in the same table as monthly bottles.

**The rule this module exists to honour:** nothing is dropped silently. Every value that
fails to parse, every sentinel, every impossible number and every row that could not be
given a position is counted, and a sample of each is retained on the returned frame at
``df.attrs["report"]``. A validation dataset that quietly lost half its records produces
confident, wrong statistics, and nothing downstream can detect it.
"""

from __future__ import annotations

import glob
import os
import re
from collections import defaultdict
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from aqaba_chl.config import NMP_CTD_STATIONS, NMP_STATIONS

TIDY_COLUMNS = ["datetime", "station", "lat", "lon", "depth_m",
                "variable", "value", "units", "source_file"]

#: Source column -> (canonical variable, units). ``chlor_a`` matches ``schema.py``:
#: mg m-3 is numerically identical to ug/l, and the project uses one unit string.
COLUMN_MAP = {
    "Temp(deg C)": ("temp", "degree_Celsius"),
    "Temperature(deg C)": ("temp", "degree_Celsius"),
    "Salinity(ppt)": ("salinity", "PSU"),
    "Oxygen(micromol/l)": ("oxygen", "umol L-1"),
    "pH": ("ph", "1"),
    "Alkalinity(meq/kg)": ("alkalinity", "meq kg-1"),
    "NH4(nmol/l)": ("nh4", "nmol L-1"),
    "NO2(micromol/l)": ("no2", "umol L-1"),
    "NO3(micromol/l)": ("no3", "umol L-1"),
    "SiOH4(micromol/l)": ("sioh4", "umol L-1"),
    "PO4(micromol/l)": ("po4", "umol L-1"),
    "Chl_a(microgr/l)": ("chlor_a", "mg m-3"),
    # ⚠ The pier file heads this column "mg/l". Its values (median 0.31) are only
    # sensible as ug/l -- 0.31 mg/l would be 310 mg m-3 in a basin where 0.2 is normal.
    # The label is wrong; the data is fine. Never merge these two on their headers.
    "Chl-a(mg/l)": ("chlor_a", "mg m-3"),
    "Pheo(microgr/l)": ("pheo", "mg m-3"),
    "POC(microgr/l)": ("poc", "ug L-1"),
    "Sechi_depth(m)": ("secchi_depth", "m"),
}

#: Coastal files spell stations out; the methods-page table keys them by code. Only
#: mappings supported by the portal's own location descriptions are listed. "Navy" has
#: no defensible match in that table, so it is deliberately absent and its rows get no
#: coordinates -- counted as ``station_not_located`` rather than guessed.
COASTAL_NAME_TO_CODE = {
    "Fish Farms": "FF",
    "North Beach": "NB",
    "Phosphate Terminal": "PT",
    "Taba": "T",
    "Open Sea": "OS",
    "Jap. Gardens": "NR",
    "Water control station": "WPC",
}

#: Sea-Bird writes this for missing data. It is not -999, and it is not NaN.
CTD_BAD_FLAG = -9.99e-29

#: Windows of the raw record that are instrument artifacts rather than ocean, established by
#: adversarial verification and re-checked here. Values inside a window are dropped and
#: COUNTED under ``quarantined_<reason>`` -- never removed silently, and never edited in the
#: raw file, so the exclusion stays visible and reversible.
#:
#: (source-file substring, variable or None for all, start, end-inclusive, reason)
QUARANTINE = [
    # Pier chlorophyll 2010 sits at median 7.737 mg m-3 against 0.301 in every other year of
    # the same series -- a 25.7x step that preserves the seasonal phase, i.e. a units or
    # calibration change, not a bloom. Keeping it corrupts any trend or training run.
    ("Pier_SST_Chla", "chlor_a", "2010-01-01", "2010-12-31", "pier_2010_calibration"),
    # Jun-Oct 2008: 35 of 115 pier values below 0.05 and 5 at or below zero (min -0.041).
    # Negative chlorophyll is physically impossible; this is a blank/baseline failure, and it
    # generates the largest apparent "collapse" in the whole 15-year daily record.
    ("Pier_SST_Chla", "chlor_a", "2008-06-01", "2008-10-31", "pier_2008_blank"),
]


def _quarantined(source: str, var: str, when) -> str | None:
    """Return the quarantine reason if this value falls in a known-bad window."""
    for pat, v, lo, hi, reason in QUARANTINE:
        if pat in source and (v is None or v == var) and pd.Timestamp(lo) <= when <= pd.Timestamp(hi):
            return reason
    return None

#: Physically impossible or sentinel values, per canonical variable. Values outside the
#: range are set to NaN and counted -- never silently kept, never silently dropped.
PLAUSIBLE = {
    "temp": (15.0, 35.0),        # Gulf of Aqaba spans ~20-28 C; 0.0 is the pier sentinel
    "salinity": (35.0, 45.0),
    "chlor_a": (0.0, 50.0),      # negatives are instrument noise; the cap catches decimals
    "pheo": (0.0, 50.0),
    "oxygen": (0.0, 400.0),
    "ph": (7.0, 9.0),
    "secchi_depth": (0.0, 100.0),
}


@dataclass
class ParseReport:
    """Counts of everything that went wrong, plus a sample of each."""

    files_read: int = 0
    rows_in: int = 0
    values_out: int = 0
    counts: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    samples: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))

    def fail(self, kind: str, sample: str = "") -> None:
        self.counts[kind] += 1
        if sample and len(self.samples[kind]) < 5:
            self.samples[kind].append(str(sample)[:120])

    def summary(self) -> str:
        out = [
            f"files read      : {self.files_read}",
            f"source rows     : {self.rows_in:,}",
            f"values emitted  : {self.values_out:,}",
        ]
        if not self.counts:
            out.append("no parse failures")
            return "\n".join(out)
        out.append("failures (counted, not dropped silently):")
        for kind, n in sorted(self.counts.items(), key=lambda kv: -kv[1]):
            out.append(f"  {kind:26} {n:7,}")
            for s in self.samples.get(kind, []):
                out.append(f"      e.g. {s}")
        return "\n".join(out)


def _parse_datetime(date_str: str, time_str: str | None, report: ParseReport):
    """Parse ``dd/mm/yy`` plus ``HH:MM``. Returns (Timestamp|NaT, time_was_sentinel)."""
    # Empty cells arrive as NaN floats even with dtype=str, so normalise before stripping.
    def _text(v):
        if v is None or (isinstance(v, float) and np.isnan(v)):
            return ""
        return str(v).strip()

    date_str = _text(date_str)
    if not date_str:
        report.fail("datetime_empty")
        return pd.NaT, False

    sentinel_time = False
    if time_str is not None:
        time_str = _text(time_str)
        # "99:99" means the date is good but the hour was never recorded. Keeping the
        # date and flagging the time preserves 17 rows that a strict parse throws away.
        if time_str.startswith("99:"):
            sentinel_time = True
            time_str = "00:00"
        stamp = f"{date_str} {time_str}" if time_str else date_str
        fmt = "%d/%m/%y %H:%M" if time_str else "%d/%m/%y"
    else:
        stamp, fmt = date_str, "%d/%m/%y"

    try:
        return pd.to_datetime(stamp, format=fmt), sentinel_time
    except (ValueError, TypeError):
        report.fail("datetime_unparseable", stamp)
        return pd.NaT, sentinel_time


def _coords(station: str, kind: str, report: ParseReport):
    """Look up a station position. Never invents one."""
    if kind == "open_water":
        s = NMP_CTD_STATIONS.get(station)
        if s:
            return s["lat"], s["lon"]
    elif kind == "coastal":
        code = COASTAL_NAME_TO_CODE.get(station)
        if code and code in NMP_STATIONS:
            return NMP_STATIONS[code]["lat"], NMP_STATIONS[code]["lon"]
    elif kind == "pier":
        s = NMP_STATIONS.get("IUI")
        if s:
            return s["lat"], s["lon"]
    report.fail("station_not_located", station)
    return np.nan, np.nan


def _clean(var: str, value, report: ParseReport, source: str):
    """Coerce to float, applying the plausibility gate. Returns float or None."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    text = str(value).strip()
    if not text or text in {"-", "NA", "NaN"}:
        return None
    try:
        v = float(text)
    except ValueError:
        report.fail(f"nonnumeric_{var}", f"{source}: {text!r}")
        return None
    if not np.isfinite(v):
        report.fail(f"nonfinite_{var}", f"{source}: {text!r}")
        return None
    if v == CTD_BAD_FLAG or abs(v - CTD_BAD_FLAG) < 1e-30:
        report.fail(f"sentinel_{var}", f"{source}: {v}")
        return None
    lo, hi = PLAUSIBLE.get(var, (-np.inf, np.inf))
    if not (lo <= v <= hi):
        report.fail(f"implausible_{var}", f"{source}: {v}")
        return None
    return v


def _melt(df: pd.DataFrame, kind: str, source: str, report: ParseReport) -> list[dict]:
    """Turn one wide source frame into tidy long records."""
    records: list[dict] = []
    has_time = "Time" in df.columns
    date_col = "Date" if "Date" in df.columns else "Date_Time(GMT)"

    for _, row in df.iterrows():
        report.rows_in += 1

        if has_time:
            dt, sentinel_time = _parse_datetime(row.get("Date"), row.get("Time"), report)
        else:
            raw = str(row.get(date_col, "")).strip()
            date_part, _, time_part = raw.partition(" ")
            dt, sentinel_time = _parse_datetime(date_part, time_part or None, report)
        if pd.isna(dt):
            continue
        if sentinel_time:
            report.fail("time_sentinel_9999", str(row.get(date_col, ""))[:40])

        station = str(row.get("Station_ID", "IUI_pier")).strip() or "IUI_pier"
        lat, lon = _coords(station, kind, report)

        depth = None
        if "Depth(m)" in df.columns:
            depth = _clean("depth_m", row.get("Depth(m)"), report, source)
        elif kind in ("coastal", "pier"):
            depth = 0.0  # surface sample by definition of the programme

        for col, (var, units) in COLUMN_MAP.items():
            if col not in df.columns:
                continue
            v = _clean(var, row.get(col), report, f"{source}@{dt:%Y-%m-%d}")
            if v is None:
                continue
            bad = _quarantined(source, var, dt)
            if bad:
                report.fail(f"quarantined_{bad}", f"{source}@{dt:%Y-%m-%d}: {v}")
                continue
            records.append({"datetime": dt, "station": station, "lat": lat, "lon": lon,
                            "depth_m": depth, "variable": var, "value": v,
                            "units": units, "source_file": source})
            report.values_out += 1
    return records


def load_nmp(raw_dir: str | os.PathLike = "data/raw/Aqaba/nmp") -> pd.DataFrame:
    """Read every NMP tabular source under ``raw_dir`` into one tidy long frame.

    The parse report is attached at ``df.attrs["report"]``; print
    ``df.attrs["report"].summary()`` to see what failed and why.
    """
    raw_dir = str(raw_dir)
    report = ParseReport()
    records: list[dict] = []

    families = [
        ("open_water", sorted(glob.glob(f"{raw_dir}/Open_Water_Cruise_*.csv"))),
        ("coastal", sorted(glob.glob(f"{raw_dir}/Coastal_Cruise_*.csv"))),
        ("pier", sorted(glob.glob(f"{raw_dir}/Pier_SST_Chla_*.csv"))),
    ]
    for kind, paths in families:
        for path in paths:
            source = os.path.basename(path)
            # Portal exports are ASCII, but the wider NMP archive is cp1255 Hebrew.
            # Try in order and record which worked rather than assuming.
            for enc in ("utf-8", "cp1255", "latin-1"):
                try:
                    df = pd.read_csv(path, encoding=enc, dtype=str)
                    if enc != "utf-8":
                        report.fail(f"encoding_fallback_{enc}", source)
                    break
                except UnicodeDecodeError:
                    continue
                except pd.errors.ParserError as exc:
                    report.fail("csv_malformed", f"{source}: {exc}")
                    df = None
                    break
            else:
                report.fail("encoding_undecodable", source)
                continue
            if df is None:
                continue
            report.files_read += 1
            records.extend(_melt(df, kind, source, report))

    out = (pd.DataFrame(records, columns=TIDY_COLUMNS) if records
           else pd.DataFrame(columns=TIDY_COLUMNS))
    if not out.empty:
        out = out.sort_values(["datetime", "station", "depth_m", "variable"])
        out = out.reset_index(drop=True)
    out.attrs["report"] = report
    return out


def write_table(df: pd.DataFrame, path: str | os.PathLike,
                report_path: str | os.PathLike | None = None) -> str:
    """Write ``df`` to parquet and its parse report beside it.

    ``df.attrs["report"]`` holds a ``ParseReport``, which parquet cannot serialise, so it
    is stripped here and written as text instead. That is deliberate rather than merely
    convenient: a table whose failure counts live only in the process that built it is a
    table nobody can audit later, and C1's whole point is that the losses stay visible.
    """
    path = str(path)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    report = df.attrs.get("report")

    out = df.copy()
    out.attrs = {}
    out.to_parquet(path, index=False)

    if report is not None:
        report_path = str(report_path or (os.path.splitext(path)[0] + "_parse_report.txt"))
        with open(report_path, "w", encoding="utf-8") as fh:
            fh.write(f"# parse report for {os.path.basename(path)}\n\n")
            fh.write(report.summary())
            fh.write("\n")
    return path


def _cell(sheet, row: int, col: int | None, offset: int) -> float | None:
    """Read one CTD scan cell, with the sheet's own column offset applied."""
    if col is None:
        return None
    c = col + offset
    if c < 0 or c >= sheet.ncols:
        return None
    v = sheet.cell_value(row, c)
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        return None
    if v == CTD_BAD_FLAG or abs(v - CTD_BAD_FLAG) < 1e-30:
        return None
    return float(v)


def _data_offset(sheet, first_row: int, n_names: int) -> int:
    """How far right the data columns sit relative to the header's own indexing.

    Most exports leave one blank leading cell, so column 0 of the header is column 1 of
    the data; the 2004-era files do not. Assuming a fixed offset either mis-reads every
    value by one column or runs off the end of the row, so measure it: take the first
    data row and find its first numeric cell.
    """
    for r in range(first_row, min(first_row + 8, sheet.nrows)):
        vals = [sheet.cell_value(r, c) for c in range(sheet.ncols)]
        numeric = [i for i, v in enumerate(vals)
                   if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if len(numeric) >= min(4, n_names):
            return numeric[0]
    return 0


def load_ctd_casts(raw_dir: str | os.PathLike = "data/raw/Aqaba/nmp",
                   bin_m: float = 1.0) -> pd.DataFrame:
    """Read the Sea-Bird .xls casts, binned to ``bin_m`` metres.

    Kept separate from :func:`load_nmp` because the raw casts hold ~1.56 million scan
    records; binning to 1 m makes a table the rest of the project can actually hold in
    memory while preserving the vertical structure that mixed-layer depth needs.

    Position comes from each cast's own NMEA header where present. It is absent on
    roughly half the casts; those fall back to the station median and are counted as
    ``position_from_station_median`` -- never silently.
    """
    import xlrd  # optional dependency; only the CTD path needs it

    raw_dir = str(raw_dir)
    report = ParseReport()
    frames: list[pd.DataFrame] = []

    for path in sorted(glob.glob(f"{raw_dir}/Station_*.xls")):
        source = os.path.basename(path)
        m = re.match(r"Station_(.+)_(\d{4})\.xls", source)
        if not m:
            report.fail("filename_unrecognised", source)
            continue
        station, year = m.group(1), int(m.group(2))
        try:
            book = xlrd.open_workbook(path, on_demand=True)
        except Exception as exc:                      # noqa: BLE001 - recorded, not hidden
            report.fail("xls_unreadable", f"{source}: {exc}")
            continue
        report.files_read += 1

        for sheet_name in book.sheet_names():
            sheet = book.sheet_by_name(sheet_name)
            if sheet.nrows < 50:
                # Empty default sheets: "Sheet1", and the Hebrew "גיליון2"/"גיליון3".
                report.fail("sheet_empty_skipped", f"{source}:{sheet_name}")
                continue

            names: list[str] = []
            end = None
            lat = lon = None
            for r in range(min(400, sheet.nrows)):
                text = " ".join(str(sheet.cell_value(r, c)).strip()
                                for c in range(sheet.ncols))
                if "NMEA Latitude" in text:
                    g = re.search(r"=\s*([\d.]+)\s+([\d.]+)\s*([NS])", text)
                    if g:
                        lat = float(g.group(1)) + float(g.group(2)) / 60.0
                        if g.group(3) == "S":
                            lat = -lat
                elif "NMEA Longitude" in text:
                    g = re.search(r"=\s*([\d.]+)\s+([\d.]+)\s*([EW])", text)
                    if g:
                        lon = float(g.group(1)) + float(g.group(2)) / 60.0
                        if g.group(3) == "W":
                            lon = -lon
                elif "# name" in text:
                    g = re.search(r"=\s*(\S+):", text)
                    if g:
                        names.append(g.group(1))
                if "*END*" in text:
                    end = r
                    break

            if end is None or not names:
                report.fail("cast_header_incomplete", f"{source}:{sheet_name}")
                continue
            if lat is None or lon is None:
                fallback = NMP_CTD_STATIONS.get(station)
                if not fallback:
                    report.fail("station_not_located", f"{source}:{sheet_name}")
                    continue
                lat, lon = fallback["lat"], fallback["lon"]
                report.fail("position_from_station_median", f"{source}:{sheet_name}")

            # Sea-Bird column names are not stable across the archive: the 2004-era files
            # write "pr"/"t068"/"flS" where later ones write "prdM"/"tv268C"/"flSP".
            # Matching only the long forms silently rejected 48 casts, nearly all of 2004.
            idx = {n: i for i, n in enumerate(names)}
            press = next((idx[n] for n in names if n.startswith("pr")), None)
            temp = next((idx[n] for n in names
                         if n.startswith(("tv290", "tv268", "t068", "t090"))), None)
            if press is None or temp is None:
                report.fail("cast_missing_core_column", f"{source}:{sheet_name}:{names}")
                continue
            sal = next((idx[n] for n in names if n.startswith("sal")), None)
            flu = next((idx[n] for n in names if n.startswith("flS")), None)

            offset = _data_offset(sheet, end + 1, len(names))
            rows = []
            for r in range(end + 1, sheet.nrows):
                report.rows_in += 1
                p = _cell(sheet, r, press, offset)
                t = _cell(sheet, r, temp, offset)
                if p is None or t is None or not (0 <= p <= 2000):
                    continue
                rows.append((p, t, _cell(sheet, r, sal, offset), _cell(sheet, r, flu, offset)))

            if not rows:
                report.fail("cast_no_valid_scans", f"{source}:{sheet_name}")
                continue

            cast = pd.DataFrame(rows, columns=["pressure_db", "temp", "salinity", "fluorescence"])
            cast["depth_bin"] = (cast.pressure_db / bin_m).round() * bin_m
            binned = cast.groupby("depth_bin", as_index=False).mean(numeric_only=True)
            binned["station"] = station
            binned["year"] = year
            binned["cast"] = sheet_name
            binned["lat"] = lat
            binned["lon"] = lon
            binned["source_file"] = source
            frames.append(binned)
            report.values_out += len(binned)

    out = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    out.attrs["report"] = report
    return out

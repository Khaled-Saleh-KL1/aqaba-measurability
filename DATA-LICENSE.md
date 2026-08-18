# Data licence

The code and the writing in this repository are MIT — see [`LICENSE`](LICENSE). The **data files
tracked here, and the figures derived from third-party sources, are not ours to relicense**; they
carry the terms below. Every row cites the file and line where the term was read. Where two of our
own records disagree, both are printed and the disagreement is named rather than resolved by
picking the convenient one.

This is an engineering record, not legal advice —
[`aqaba_chl/sources/licences.py`](aqaba_chl/sources/licences.py) says the same thing at line 31 and
is deliberately conservative for the same reason.

---

## 1. The one obligation this repository owes

Seven tracked files are derived from the **Israel National Monitoring Program in the Gulf of
Eilat** — two processed parquets, and the five raw files kept as test fixtures:

| Tracked file | Size |
| --- | --- |
| `data/processed/nmp_ctd_profiles.parquet` | 5,533,588 B (5.5 MB) |
| `data/processed/nmp_insitu.parquet` | 385,820 B (386 KB) |
| `tests/fixtures/nmp/Station_OS_2008.xls` | 199,168 B (199 KB) |
| `tests/fixtures/nmp/Open_Water_Cruise_FF_2004_2018.csv` | 16,287 B |
| `tests/fixtures/nmp/Coastal_Cruise_Navy_2004_2018.csv` | 9,054 B |
| `tests/fixtures/nmp/Coastal_Cruise_Taba_2004_2018.csv` | 8,937 B |
| `tests/fixtures/nmp/Pier_SST_Chla_2004_2018.csv` | 6,201 B |

Sizes measured with `ls -l` on the tracked working tree. The two `data/processed/nmp_*_parse_report.txt`
files are our own parser output about that record, not the record itself.

**The terms, as recorded.** [`reports/c1_nmp_access.md:51`](reports/c1_nmp_access.md) states the
licence as **"Free use; acknowledgement required"** with confidence **"confirmed, quoted"**.
[`reports/aqaba_analysis.md:290`](reports/aqaba_analysis.md) states the consequence:

> **Citation obligation:** work using this data must acknowledge the Israel National Monitoring
> Program in the Gulf of Eilat — תוכנית הניטור הלאומית של ישראל במפרץ אילת.

**The sentence to copy.** Use this wherever a number, table, figure or page in this project is
derived from that record:

```text
This work uses data from the Israel National Monitoring Program in the Gulf of Eilat —
תוכנית הניטור הלאומית של ישראל במפרץ אילת.
```

[`reports/c1_data_inventory.md:186`](reports/c1_data_inventory.md) records that the obligation
"**now applies to this project**" and "should appear on the dashboard from the first commit, not
retrofitted". It is owed on [`README.md`](README.md), on the demo page, and beside any published
figure built on those files — and it has not yet been placed everywhere it is owed. Placing it is
the first job of anyone publishing from this repository.

### ⚠ Two of our own records disagree about this licence

| Record | Verdict |
| --- | --- |
| [`reports/c1_nmp_access.md:51`](reports/c1_nmp_access.md) | "Free use; acknowledgement required" — **confirmed, quoted** from the portal's methods page |
| [`docs/method/source-inventory.md:360`](docs/method/source-inventory.md) | **❓ UNVERIFIED** — "openly published and openly downloaded; **no terms were located**. Cite as OPEN REGIONAL SCIENTIFIC DATA and imply no relationship with its operators" |
| [`docs/qc/nmp_ctd.md:16`](docs/qc/nmp_ctd.md) | **❓ UNVERIFIED** — "open published data, downloaded openly" |

[`aqaba_chl/sources/licences.py`](aqaba_chl/sources/licences.py) carries **no NMP row at all**; the
audit never reached this source. The two readings differ on whether the terms are sourced, not on
what is owed: under the confirmed reading the acknowledgement is required, and under the
conservative reading it is the minimum. **Give the acknowledgement either way, and settle the
question by asking the provider.**

### ⚠ Provenance caveat, stated because it matters

[`RESULTS.md:623`](RESULTS.md) records that the 509-cast CTD record **arrived in a teammate's
handed-over working copy** (`data/Ocean_Hackathon/data/raw/Aqaba/nmp`, 58 `Station_*.xls`,
2004–2018), not through a download this project performed and logged. The terms above are the
published portal terms; nobody here has an agreement with the provider.

Related, and unfinished: `RESULTS.md` §2.11 and
[`docs/findings/nmp-fluorometer-discontinuity.md:185`](docs/findings/nmp-fluorometer-discontinuity.md)
hold a **drafted, unsent** notification to the IUI about an undocumented fluorometer discontinuity
in the distributed files. `RESULTS.md:897` records it as unsent and says sending it is "the owner's
call, not an automated one". It is still unsent.

---

## 2. Ingested sources, one row each

Sourced from [`aqaba_chl/sources/licences.py`](aqaba_chl/sources/licences.py) and
[`docs/method/source-inventory.md`](docs/method/source-inventory.md). The four verdicts are the
module's own (`licences.py:46-50`), and **`UNVERIFIED` is not `OPEN`** — `licences.py:26` says it is
the dangerous one, "because in a table it looks like a licence".

| Source | Verdict | Constraint, and where it was read |
| --- | --- | --- |
| NOAA Coral Reef Watch | ⚠️ **MIXED** | 1985–2002 is UK Met Office OSTIA: academic research only, 5-year use limit, reproduction-licence form required. `licences.py:122` — "**A PAID PRODUCT MUST START AT 2002**"; usable span for a paid deliverable is 2002-06-01 onward (`licences.py:128`, [`source-inventory.md:71`](docs/method/source-inventory.md), [`docs/qc/crw_gridded.md:16`](docs/qc/crw_gridded.md)) |
| OBIS | ⚠️ **MIXED** | **42.8% of in-box records are CC-BY-NC** — 24,446 of 57,117, in 23 of 86 datasets. A further **0.3%** (183 records, 2 datasets) state no licence at all, and `licences.py:102` sums the two into one headline: **43.1% "sit in non-commercial or unstated datasets"**. Both figures are the same 2026-08-08 measurement; the inventory previously said "a few", and `licences.py:110` records the correction. [`source-inventory.md:50`](docs/method/source-inventory.md) |
| GBIF | ⚠️ **MIXED** | Per record, measured over the box: **CC-BY 74.8%, CC-BY-NC 18.7%, CC0 6.5%**. Filter on licence; the box count is not redistributable as one object. [`source-inventory.md:51`](docs/method/source-inventory.md), [`docs/qc/gbif.md:18`](docs/qc/gbif.md) |
| Global Fishing Watch | 🚫 **RESTRICTED** | **CC BY-NC 4.0** on most API products — not usable in a paid deliverable as-is. `licences.py:149-153`, "settle this BEFORE building, not after". [`docs/qc/gfw.md:18`](docs/qc/gfw.md) |
| FAO FishStatJ | 🚫 **RESTRICTED** | **CC BY-NC-SA 3.0 IGO** for FAO statistical databases — non-commercial. [`source-inventory.md:430`](docs/method/source-inventory.md). ⚠ [`docs/qc/fao_fishstat.md:18`](docs/qc/fao_fishstat.md) contradicts this with "VERIFIED_OPEN — FAO open data, attribution required", and `licences.py` has no FAO row. Take the restrictive reading until someone reads the actual terms; nothing depends on it, because the inventory records the decision **NOT INGESTED** |
| PSMSL | ❓ **UNVERIFIED** | **No licence text was found anywhere on psmsl.org** (`/data/obtaining/`, `/data/`, `/about_us/` and the site root were searched, 2026-08-08). Our inventory's claim of "free for research and non-commercial use" is **unsourced**. `licences.py:154-160`, [`docs/qc/psmsl.md:16`](docs/qc/psmsl.md) |
| Allen Coral Atlas | ❓ **UNVERIFIED** | Held on disk from an earlier gate and **never licence-checked**. "CHECK BEFORE ANY REPUBLICATION, including inside a figure" — [`source-inventory.md:394`](docs/method/source-inventory.md), `licences.py:161-164`, [`docs/qc/allen_coral_atlas.md:18`](docs/qc/allen_coral_atlas.md) |
| EOT20 tide model | ✅ **OPEN** | **CC-BY 4.0** (SEANOE), commercial use permitted with attribution, no registration; cite Hart-Davis et al. (2021). `licences.py:135-138`, [`source-inventory.md:204`](docs/method/source-inventory.md) |
| ERA5 (Copernicus CDS) | ✅ **OPEN** | **Copernicus Licence** + ECMWF terms — free reuse with attribution, including commercial. `licences.py:139-142`, [`source-inventory.md:281`](docs/method/source-inventory.md) |
| GLORYS / Copernicus Marine | ✅ **OPEN** | **Copernicus Marine Service** — free reuse with attribution, including commercial. [`source-inventory.md:335`](docs/method/source-inventory.md), [`docs/qc/glorys.md:18`](docs/qc/glorys.md) |
| Argo (GDAC) / Copernicus CORA | ✅ **OPEN** | Argo data are free and unrestricted (Argo Programme / Argo data management, **CC-BY**). Cite the Argo Program and the GDAC snapshot date. [`source-inventory.md:309`](docs/method/source-inventory.md), [`docs/qc/cora_argo.md:18`](docs/qc/cora_argo.md) |
| World Ocean Database | ✅ **OPEN** | US Government work (NOAA NCEI) — **public domain**; cite NCEI/WOD. `licences.py:143-145`, [`source-inventory.md:229`](docs/method/source-inventory.md) |
| ETOPO / bathymetry | ✅ **OPEN** | US Government work (NOAA NCEI) — **public domain**. `licences.py:146-148`, [`source-inventory.md:154`](docs/method/source-inventory.md) |
| Landsat scenes (USGS) | ✅ **OPEN** | The scenes are **USGS public domain**; the derived series is this project's. [`docs/qc/thermal_landsat.md:16`](docs/qc/thermal_landsat.md) |

Three of those rows — CRW, OBIS and GBIF — are **measured live** by
`python -m aqaba_chl.sources.licences`, not typed in. The percentages above are the 2026-08-08
measurement recorded in the inventory; re-run the module before quoting them in anything new, and
read the next note before quoting the OBIS share from a QC page.

### ⚠ Two of our own records disagree about the OBIS share

| Record | Figure |
| --- | --- |
| `python -m aqaba_chl.sources.licences`, detail rows | CC-BY-NC alone: **42.8%**, 24,446 records, 23 datasets. Unstated: **0.3%**, 183 records, 2 datasets. Headline sum (`licences.py:102`, `:105-106`): **43.1%** "sit in non-commercial or unstated datasets" |
| [`docs/qc/obis.md:16`](docs/qc/obis.md) | **42.8%** "sit in non-commercial or unstated datasets" — the combined wording carrying the CC-BY-NC-only number |

The QC page is generated and must not be hand-edited; the string is typed at
`aqaba_chl/qc/streams.py:922` and is where the fix belongs. Until it is re-run, quote **42.8% for
CC-BY-NC** and **43.1% for CC-BY-NC plus unstated**, and quote neither from the QC page.

---

## 3. What is and is not redistributed

**No per-record occurrence rows are redistributed.** Verified with:

```bash
git grep -lE 'occurrenceID|gbifID|scientificName|datasetKey' -- data/ deliverables/
```

which returns **no match**. What is tracked from the biodiversity sources is aggregate statistics
only — `data/processed/rarefaction.json`, `data/processed/cross_region.json`,
`data/processed/occci_headline.json` — and
[`deliverables/biodiversity/species_inventory.csv`](deliverables/biodiversity/species_inventory.csv),
which is three summary rows and a header, not a species list. The CC-BY-NC share measured in §2
therefore constrains **what you may pull next**, not what this repository ships.

**The tracked `data/processed/thermal_*.csv` are ours, from Landsat.** Every row keys on a USGS
scene id (`LT05_L2SP_174040_19840415_02_T1` is the first row of `thermal_archive_series.csv`), and
the scenes are public domain — see [`docs/qc/thermal_landsat.md:16`](docs/qc/thermal_landsat.md).

**The seven NMP files in §1 are the exception**, and the only tracked data files that carry a
third-party obligation this repository has to discharge. Two of them are our processed parquets;
the five under `tests/fixtures/nmp/` are **third-party files shipped verbatim** — the one place
this repository redistributes somebody else's data unaltered. [`LICENSE`](LICENSE) states the same
exception in its scope note.

---

## 4. Vendored third-party text

[`docs/research/phytoplankton-forecasting-system.md`](docs/research/phytoplankton-forecasting-system.md)
and its companion `.pdf` are a verbatim reproduction of:

> Carey, C.C., R.S.D. Calder, R.J. Figueiredo, R.B. Gramacy, M.E. Lofton, M.E. Schreiber, and
> R.Q. Thomas. 2025. *Ambio* **54**: 475–487. DOI <https://doi.org/10.1007/s13280-024-02076-7>

The licence is **CC BY 4.0**, stated at line 14 of that file and reproduced verbatim from the
paper's own Open Access section at lines 623–631.

[`docs/assets/fig1-five-challenges.jpg`](docs/assets/fig1-five-challenges.jpg) is Figure 1,
extracted as a raster from page 4 of that PDF (recorded at line 34 of the Markdown conversion).

⚠ **The CC-BY grant does not automatically cover that figure.** The paper's own Open Access clause
(lines 626–629) reads: "The images or other third party material in this article are included in
the article's Creative Commons licence, **unless indicated otherwise in a credit line to the
material**." Confirm the figure against that clause before treating it as freely redistributable
outside this repository.

The ASCII and Mermaid charts printed beside the figure are a redraw by this project's conversion,
not part of the paper.

---

If you find an error in this file, that is a defect. Open an issue.

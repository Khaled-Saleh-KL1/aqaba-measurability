# Ezz — assigned tasks

| | |
| --- | --- |
| **Workstream** | **A — data spine** ([segmentation table](../../plans/aqaba-chl-forecast.md#segmentation)) |
| `A1` | ✅ **done**, archived to [2026-08-02](../../archive/2026-08-02/) — schema, fixture, scaffold |
| `A2` | ⚙ [code complete, pull blocked on your accounts](A2-gridded-chl-sst-ingest.md) |
| `A3` | ⚙ [code complete, pull blocked on your accounts](A3-l2-swath-ingest.md) |

⚠ **Workstream A is everyone else's blocker.** B's masks, D's baselines and E's dashboard all read
what this produces. `A1` unblocked them against the synthetic fixture, but nobody gets a *real*
number until the two pulls below run.

## The one thing left, and only you can do it

Both modules are written and tested. Neither has ever fetched a byte, because the pulls need
accounts nobody on the build side had.

1. **Register** — [NASA Earthdata](https://urs.earthdata.nasa.gov) and
   [Copernicus Marine](https://marine.copernicus.eu). Both free, both a few minutes.
2. **Authenticate once.** Credentials land in `$HOME`, never in the repo:

   ```bash
   pip install -e ".[ingest]"
   python -c "import earthaccess; earthaccess.login(persist=True)"
   copernicusmarine login
   ```

3. **Run the pulls:**

   ```bash
   python -m aqaba_chl.ingest.gridded --years 2003 2025          # ~20-60 min
   python -m aqaba_chl.ingest.l2 --sensor olci_s3a --start 2023-11-01 --end 2024-10-31
   python -m aqaba_chl.ingest.l2 --inventory
   ```

4. **Post two tables to the team channel** — the per-year availability table from the first
   command, and the sensor × month inventory from the third. **Dev B cannot start `B2` and Dev D
   cannot interpret `D1` without them.** These are the numbers, not a status update.

## Known gaps you inherit

- **The CMEMS dataset id in `gridded.py::CMEMS_DATASETS` is a guess**, marked as such in the code.
  Verify with `copernicusmarine describe --contains chlorophyll` before trusting `--source cmems`.
  The NASA ids *are* verified against CMR.
- **Fetch OLCI before the 4 km sensors** in `A3`. At 300 m it is the sensor most likely to survive
  the pixel census — three sensors including OLCI beats four without it.
- Product ids carry `PRODUCTS_VERIFIED_ON`. Two traps are documented in code and in
  [decisions.md](../../decisions.md): chlorophyll lives under CMR provider **`OB_CLOUD`**, not
  `OB_DAAC`, and PACE chlorophyll is inside `PACE_OCI_L3M_BGC` — there is no `PACE_OCI_L3M_CHL`.

## Where things go

| Kind | Goes to |
| --- | --- |
| A finished task | [../../archive/](../../archive/) + a row in its index |
| A finding others act on | `reports/` at the repo root |
| An approach you abandoned | [../../decisions.md](../../decisions.md) — one line, so nobody re-proposes it |

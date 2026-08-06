#!/usr/bin/env bash
# MODIS-Aqua chlorophyll backfill, 2002-2015, one zarr per year.
#
# Why per-year rather than one 14-year call: findings-log §4 trap 9 — "nothing written until
# the end" cost an hour twice. A year that completes is banked; a year that fails is retried on
# the next run and nothing already downloaded is re-fetched.
#
# Why --skip-sst: SST is not a predictor in this project (brief §3 closes SST -> chlorophyll at
# three independent scales) and its granules cannot be streamed, so pulling it means downloading
# ~12 MB global files for 5,000 days to keep 143 pixels each. The backfill exists to give the
# in-situ record (2004-2018) a satellite counterpart, and that is chlorophyll.
#
#   bash scripts/backfill_modis.sh          # 2002-2015
#   bash scripts/backfill_modis.sh 2004 2008
set -uo pipefail
cd "$(dirname "$0")/.."

PY=.venv/bin/python
FROM=${1:-2002}
TO=${2:-2015}
OUTDIR=data/interim/backfill
mkdir -p "$OUTDIR" logs

for y in $(seq "$FROM" "$TO"); do
  out="$OUTDIR/goa_${y}.zarr"
  if [ -d "$out" ]; then
    echo "$(date +%T) $y already present at $out — skipping"
    continue
  fi
  echo "$(date +%T) === $y ==="
  $PY -m aqaba_chl.ingest.gridded \
      --years "$y" "$y" --sensor modis_aqua --resolution 4km \
      --region GOA_NORTH --skip-sst --workers 8 \
      --out "$out" > "logs/backfill_${y}.log" 2>&1
  tail -3 "logs/backfill_${y}.log"
  if [ ! -d "$out" ]; then
    echo "$(date +%T) !! $y produced no store — will retry on the next run"
  fi
done
echo "$(date +%T) backfill loop finished"
ls -d "$OUTDIR"/*.zarr 2>/dev/null | wc -l | xargs echo "years on disk:"

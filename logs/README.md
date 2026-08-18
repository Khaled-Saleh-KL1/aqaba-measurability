# `logs/`

This folder holds run output and is gitignored ([`.gitignore:39`](../.gitignore) is `logs/**`,
with `!logs/.gitkeep` holding the directory open), so a fresh clone is meant to find it empty —
that is correct, not incomplete. Writers put things here: `scripts/backfill_modis.sh` sends each
year's ingest output to `logs/backfill_<year>.log`.

Nothing in this repository's published results is read from here. Every canonical figure lives in
[../NUMBERS.md](../NUMBERS.md), and every one of them names the command that prints it.

# TASK — Draw the four supporting figures

> ## 🟡 F5–F7 DONE 2026-08-09 · F4 held open on a decision, not on work
> **F5, F6 and F7 render and are committed.** F6 renders wherever the EOT20 download has landed —
> it had not on the authoring machine, which is why the spec briefly said it was blocked.
>
> ⚠ **F7 shipped crashing and it took `--all` down with it.** `sources.tides` reports
> `span=("any instant", "any instant")` unconditionally; F7 parsed both endpoints as years and
> raised `ValueError`, which the CLI does not catch — so the whole run exited 1 and F7 never wrote
> a file. Two siblings of the same assumption sat behind it: `n_records=None` (ERA5 is gridded)
> formatted as a number, and sources with a count but **no time dimension** captioned *"no in-box
> record"* over 763 Allen Coral Atlas polygons and 1,673 water geometries — the figure stating a
> falsehood about its own data. All three fixed; guarded by
> `test_f7_survives_a_span_that_is_not_a_date_and_draws_it_as_unbounded`.
>
> ⛔ **F4 is NOT done and is deliberately not being finished here.** It is blocked on restating the
> `566`, which no command can reproduce — the record set it came from was never cached. Widening
> `OCC_FIELDS` is confirmed safe (delta 0 records) but yields **680, not 566**, and that number is
> load-bearing in `mvp-demo-brief.md` §3, `tests/test_claims.py`, F4's own strike-through and the
> `1,061–2,225` bracket on F7's image. Measured in full in [figure-spec.md](../../method/figure-spec.md) Tier 2
> and [decisions.md](../../record/decisions.md) 2026-08-09. **Deciding it is the lead's call.**
>
> **DoD status:** 6 of 7 boxes met — `__init__.py`/`_style.py` untouched, every figure stamped,
> F7 colours by licence with `UNVERIFIED` separate, `make lint && make test` green (390 passed,
> 1 skipped = F4), spec off `[spec]`. **Unmet:** `--all` does not write F4.

> Cut from: [docs/method/figure-spec.md](../../method/figure-spec.md) F4–F7
> Assignee: open · Priority: normal · Created: 2026-08-09
> Done when: `python -m aqaba_chl.figures --all` additionally writes F4, F5, F6, F7, each stamped with its scope tag, caveat and source command.

**Never publish the figure "566 marine species" without striking it through or marking it
do-not-quote**, because 566 is what a 1.8 km water mask returns after deleting 22,145 reef-fish
records — said aloud it sounds like *we surveyed a reef and found no fish*. The honest output is
the bracket **1,061–2,225**.

**Never draw an empty or near-empty panel for a variable whose Gate 1 failed.** A stated negative
with a number reads as rigour; a blank chart reads as a missing feature.

## Context — why this exists

[TASK-1](Khaled/TASK-1-figure-engine.md) builds `aqaba_chl/figures/` and the three demo-spine figures.
These four are the supporting cast: they answer the questions a viewer asks *after* the spine
lands — why not just use NOAA's product, how do you know the box isn't mostly desert, what does
"tide stage" mean here, and what have you actually ingested.

F5 does more work than any paragraph in the deck: it draws the gazetted Reserve with the CRW 5 km,
ERA5 0.25°, EOT20 0.125° and our 100 m grids on top, and makes "basin scale, not reserve scale"
self-evident.

⚠ **You depend on TASK-1's `_style.py` and registry.** Do not start until they exist, or agree the
interface with TASK-1's owner first and stub it. **One module per figure** — you must not edit
`figures/__init__.py` or `_style.py`; register through whatever mechanism TASK-1 exposes.

## Exactly what to do

1. `git status`. If `aqaba_chl/qc/qartod.py`, `sources/obis.py` or `sources/gbif.py` show as
   modified, **stop and ask the lead** — a parallel session has uncommitted work there.
2. `uv pip install -e ".[app]"` if you have not already. matplotlib is in the `app` extra.
3. Confirm TASK-1 has landed: `python -m aqaba_chl.figures --list` must run and show F1–F3.
4. Write `f4_mask_resolution.py`. Two maps, **same OBIS points**, coloured water/land under the
   1.8 km ETOPO mask and the 20 m S2 NDWI mask. Label the species counts **1,061 (20 m)** and
   **566 (1.8 km)**, the 566 struck through. Source: `python -m aqaba_chl.sources.water`.
   Scope: north stretch only — the fine mask does not cover the gulf.
5. Write `f5_reserve_resolution.py`. The gazetted polygon from
   `aqaba_chl.benthic.reserve.bbox_wgs84()` with the CRW 0.05°, ERA5 0.25°, EOT20 0.125° and our
   100 m grids overlaid. Annotate: **one CRW cell = 26.8 km² = 9.6× the 2.8 km² Reserve, which
   spans 3 cells**. Scope: `RESERVE`.
6. Write `f6_tide_covariate.py`. Tide height distribution per sensor and against acquisition time,
   from `data/processed/overpass_tide.csv` (**3,372 acquisitions, −0.48 to +0.55 m**). Caveat on
   the image: *modelled and extrapolated 11.1 km — EOT20 has no wet cell at the Reserve.*
7. Write `f7_inventory_timeline.py`. One bar per source showing its in-box span, annotated with
   the in-box count, **coloured by licence verdict** from `python -m aqaba_chl.sources.licences`
   (VERIFIED_OPEN / VERIFIED_MIXED / VERIFIED_RESTRICTED / UNVERIFIED). Colouring by licence
   rather than status turns the commercial constraint into something a viewer sees.
8. Run `python -m aqaba_chl.figures --all`, then `make lint && make test`.
9. Update [docs/method/figure-spec.md](../../method/figure-spec.md) in the same commit — move F4–F7 off `[spec]`.

The temptation this task exists to resist:

```text
CORRECT:  F7 colours PSMSL as UNVERIFIED and says so in the legend
WRONG:    F7 colours PSMSL as open — its terms were never found on psmsl.org

CORRECT:  F4 shows 566 struck through beside 1,061 and the bracket
WRONG:    F4 shows "566 marine species" as a result
```

## Definition of done

- [ ] `python -m aqaba_chl.figures --all` writes F4–F7 as `.png` and `.svg`
- [ ] `figures/__init__.py` and `_style.py` are **unmodified** by this task (`git diff --stat` proves it)
- [ ] Every figure carries scope tag, caveat and source command on the image
- [ ] F4's 566 is struck through or explicitly marked do-not-quote
- [ ] F7 colours by licence verdict and includes UNVERIFIED as its own colour
- [ ] `make lint && make test` pass
- [ ] [docs/method/figure-spec.md](../../method/figure-spec.md) F4–F7 no longer marked `[spec]`

## 🤖 Prompt for your AI

Paste this to your agent as-is:

```text
You are working in the Ocean_Hakathon_The_Core repo (Gulf of Aqaba ocean observation).

GOAL: add figures F4, F5, F6, F7 to the existing aqaba_chl/figures/ package, exactly as
docs/method/figure-spec.md specifies them.

CONTEXT: aqaba_chl/figures/ was created by a parallel task and already contains _style.py (a
finish() helper that stamps scope tag, caveat and source command onto every image) and a registry
in __init__.py. You add one module per figure and register through the existing mechanism. Read
docs/method/figure-spec.md and docs/briefs/mvp-demo-brief.md before writing code — §3 of the demo brief is a
claim ledger and it governs every caption. Then read CONTRIBUTING.md; house style is strict and
reviewed.

DO:
1. Run `git status`. If aqaba_chl/qc/qartod.py, sources/obis.py or sources/gbif.py are modified,
   STOP and report — a parallel session has uncommitted work there.
2. Run `uv pip install -e ".[app]"` and confirm `python -m aqaba_chl.figures --list` works.
3. Write f4_mask_resolution.py, f5_reserve_resolution.py, f6_tide_covariate.py and
   f7_inventory_timeline.py per docs/method/figure-spec.md F4-F7.
4. Update docs/method/figure-spec.md in the same commit: F4-F7 are no longer [spec].

CONSTRAINTS:
- Do NOT edit figures/__init__.py or figures/_style.py. Another task owns them and is working in
  parallel; register your figures through the mechanism already exposed there.
- F4 must show "566 species" struck through or marked do-not-quote, because 566 is what a 1.8 km
  water mask returns after deleting 22,145 in-water reef-fish records, and quoted bare it sounds
  like we surveyed a reef and found no fish. The honest output is the bracket 1,061-2,225.
- F7 must colour by LICENCE verdict, not by reachability, and must show UNVERIFIED as its own
  colour, because PSMSL's terms were never located on psmsl.org and "unverified" is not "open".
- Every figure stamps scope tag, caveat and source command ON the image via finish(), because the
  image is what gets screenshotted out of context.
- F6 must state on the image that the tide is modelled and extrapolated 11.1 km, because EOT20 has
  no wet cell at the Reserve and with extrapolation off it returns a masked value at every
  timestep.
- Do not invent numbers. Every value comes from NUMBERS.md or the command named in the spec row.
- If an input file is missing, stop and report rather than rendering a partial figure.

VERIFY: run `python -m aqaba_chl.figures --all`, then `git diff --stat aqaba_chl/figures/` to show
__init__.py and _style.py are untouched, then `make lint && make test`. Report what changed and
paste each new figure's caption text.
```

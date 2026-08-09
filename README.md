# Gulf of Aqaba chlorophyll forecasting

Probabilistic 1–4 week forecasts of chlorophyll-a **anomaly** for the northern Gulf of
Aqaba, from satellite ocean colour.

> ⚠⚠ **THE TITLE AND THE NEXT THREE SECTIONS DESCRIBE A SUPERSEDED TARGET. Read this box first.**
> Round-two research returned **NO-GO on the chlorophyll forecast** and the plan carries a
> PREMISE CHALLENGED banner. The project is now a **multi-source measurement and
> quality-control layer** for the Gulf of Aqaba: 9 ingested sources, a 42-year Landsat thermal
> archive, and a QC layer whose first run found a **+0.276 K bias between Landsat 8 and 9** in
> our own flagship record.
>
> **Start at [docs/multi-source-foundation-brief.md](docs/multi-source-foundation-brief.md) §A** —
> current status, canonical numbers and what remains. The chlorophyll sections below are kept
> because the superseded premise stays on the record; they are not the current product.
>
> **Status:** Days 1–2 of the foundation brief executed; the QC layer is the largest thing left.
> **Last verified:** 2026-08-08, `make lint && make test` (338 tests pass).
>
> ⚠ The three HTML dashboards and the PDF in `docs/` are **hand-made artefacts of the chlorophyll
> era** and cannot be regenerated. See [docs/mvp-demo-brief.md](docs/mvp-demo-brief.md) §1.
>
> ⚠ **Everyone reads [CONTRIBUTING.md](CONTRIBUTING.md) before their first change — human or AI.**
> It is the standard this work is reviewed against: docs track code in the *same* change, five
> workstreams talk through artifacts rather than imports, and a short list of invariants that fail
> **silently** if you break them (gap-filling during ingest, a mask whose `True` means drop, a
> score reported without its baseline). Ten minutes there saves a workstream.

## Start here (2 minutes)

```bash
git clone https://github.com/Khaled-Saleh-KL1/Ocean_Hakathon_The_Core.git
cd Ocean_Hakathon_The_Core
make install     # core + dev deps only, ~20 s
make test        # 40 tests, all should pass
make fixture     # prints a summary of the synthetic dataset
```

Then read [CONTRIBUTING.md](CONTRIBUTING.md) once, end to end. It is the only prerequisite that
is not a command.

No credentials needed for any of that. You are now able to write and test code for your
workstream against realistic data. Add heavier deps only when your task needs them:

```bash
pip install -e ".[ingest]"   # Dev A, and Dev B for GEBCO
pip install -e ".[model]"    # Dev D
pip install -e ".[app]"      # Dev E
```

## What this forecasts, and what it does not

**Target: the log₁₀ chlorophyll *anomaly*, not the absolute level.** This basin's
chlorophyll is dominated by its annual cycle — winter convective mixing injects nutrients
and drives a late-winter bloom; summer stratification depletes the surface. That cycle is
predictable from a calendar with zero modelling, so a model scored on the raw series looks
excellent while having learned nothing. Removing the cycle from the target makes the skill
score honest by construction.

**Every output carries uncertainty.** A prediction without quantified uncertainty is not a
forecast (Carey et al. 2025, *Ambio* 54:475–487). Scoring is CRPS against climatology,
persistence and damped persistence — never a bare correlation.

⚠ **Known limitation, stated up front.** In the stratified season (~May–Oct) the surface
depletes to ~0.1 mg m⁻³ while biomass moves to a deep chlorophyll maximum near 80 m at
~1.1 mg m⁻³. Satellites see only the first optical depth. **A summer surface-chlorophyll
forecast describes the depleted surface layer, not total biomass.**

## Two gates decide whether this ships

Neither is a meeting; both are tasks that end in a written PASS/FAIL.

| Gate | Question | Task | Fails when |
| --- | --- | --- | --- |
| **G1** | How many valid ocean-colour pixels/day survive over a 5–25 km basin? | `B2` | No sensor clears one usable day per ~5 |
| **G2** | How much variance does climatology alone explain? | `D1` | Baselines leave no headroom |

If either fails, the named fallback is a coral-bleaching / Degree-Heating-Weeks product,
which needs only SST. That is recorded in [docs/decisions.md](docs/decisions.md), not
improvised later.

## Layout

| Path | What |
| --- | --- |
| [CONTRIBUTING.md](CONTRIBUTING.md) | **The standard — read before your first change.** Directives, invariants, layering, checks |
| `aqaba_chl/` | The package. Each stub module's docstring names the task that fills it |
| `tests/` | Contract tests. Add yours alongside |
| `data/` | Gitignored. Structure tracked via `.gitkeep` |
| `reports/` | Findings — `g1_pixel_census.md`, `c3_validation.md`, `d3_forecast_skill.md` |
| [docs/plans/aqaba-chl-forecast.md](docs/plans/aqaba-chl-forecast.md) | The plan: topology, gates, risks, segmentation |
| [docs/decisions.md](docs/decisions.md) | Non-goals and rejected approaches — **read before proposing an alternative** |
| [docs/follow-up/](docs/follow-up/) | Round-two research briefs (the market/decision question) |
| [docs/source-inventory.md](docs/source-inventory.md) | **Generated.** Every ingested stream: licence, access route, in-box span and count. `python -m aqaba_chl.sources.inventory --write` |
| [docs/gate1-new-variables.md](docs/gate1-new-variables.md) | Gate 1 verdicts for the beyond-the-nine variables — **read before building any of them** |
| [docs/rebuild-log.md](docs/rebuild-log.md) | What each new variable needed that nothing before it anticipated |
| [docs/multi-source-foundation-brief.md](docs/multi-source-foundation-brief.md) | **The live work order.** §A is the handoff status, §B is what remains — start there |
| [docs/mvp-demo-brief.md](docs/mvp-demo-brief.md) | The demo narrative and **the claim ledger** — read before any slide or front-end line |
| [docs/figure-spec.md](docs/figure-spec.md) | Every visual, its generating command, and the caveat it must carry |

Task files live in `docs/tasks/` and are **gitignored until assigned** — the lead hands yours over
chat. Once it's yours, drop it in `docs/tasks/<YourName>/` and it becomes tracked, so the team can
see who holds what without the unassigned backlog cluttering the repo.

## Who owns what

| Dev | Workstream | Tasks |
| --- | --- | --- |
| A | Data spine — **everyone else depends on this** | `A1` ✅ · `A2` · `A3` |
| B | Masking, pixel census (**gate G1**) | `B1` · `B2` · `B3` |
| C | In-situ ground truth and validation | `C1` · `C2` · `C3` |
| D | Baselines (**gate G2**), features, model | `D1` · `D2` · `D3` |
| E | Registry, dashboard, operational loop | `E1` · `E2` · `E3` |

`A1` is done, so **`A2`, `C1` and `E1` are all unblocked right now** — three people can
start without waiting on anyone.

## House rules

Three prohibitions that cost the most if broken. Each is repeated at the point of
temptation in the relevant module.

- **Never ship a point prediction as a forecast.** Intervals or nothing.
- **Never report a score without its baseline on the same line.** `CRPS 0.164` means
  nothing; `0.164 vs 0.191 for damped persistence` is a result.
- **Never gap-fill during ingest.** Missing days are the measurement `B2` depends on.

The full set — including the ones about masks, buffers, sentinels and grid orientation — is
[CONTRIBUTING.md § Load-bearing invariants](CONTRIBUTING.md#load-bearing-invariants-never-break-these).

## Source material

- [docs/phytoplankton-forecasting-system.md](docs/phytoplankton-forecasting-system.md) — Carey et al. 2025, the framework this is scored against (CC BY 4.0)
- [docs/Claude-deep-research.md](docs/Claude-deep-research.md) · [docs/ChatGPT-deep-research.md](docs/ChatGPT-deep-research.md) — the two research reports. **They contradict each other on three points**; see [docs/follow-up/README.md](docs/follow-up/README.md)

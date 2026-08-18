"""One measurement-reliability page per stream. The foundation brief's §6 product, generated.

    python -m aqaba_chl.qc.report                    # every stream, to the console
    python -m aqaba_chl.qc.report --stream crw       # one stream, or any key prefix
    python -m aqaba_chl.qc.report --write            # ... and write docs/qc/*.md

⚠ All three need the ``qc`` extra (``pip install -e ".[qc]"``). ``ioos_qc`` is imported lazily
inside :func:`qartod.run`, so a base install does not fail at import — it fails part-way through
the first stream with ``ModuleNotFoundError: No module named 'ioos_qc'``, after the run has
already looked like it started.

WHY A PAGE PER STREAM IS THE PRODUCT AND THE NUMBERS ARE NOT
--------------------------------------------------------------
The foundation brief calls this artefact "the product" and it means it commercially. Anyone can
sell a temperature. What nobody in this basin currently sells is **a statement of whether a
temperature can be trusted, with the tests named, the thresholds published, and the tests that
were not run listed alongside the ones that were.** That last clause is the whole thing: a report
listing only what passed is marketing, and an operational forecaster can tell the difference in
about ten seconds.

So every page carries four blocks and none of them is optional:

```text
  1  WHAT IT IS        role, provenance, licence verdict, span, count
  2  QARTOD            per-variable flag counts, AND the tests deliberately not configured
                       with the reason each one is off
  3  PROJECT CHECKS    the six from aqaba_chl.qc.PROJECT_CHECKS, each either a verdict or an
                       explicit NOT APPLICABLE with its reason
  4  WHAT THIS DOES    the sentences the page does not support, quoted from the source's own
     NOT SAY           caveats. Every stream has some.
```

⚠⚠ **A GREEN PAGE IS NOT A GOOD STREAM.** Three of the streams here would score a clean QARTOD
table and are still unusable for what someone would reach for them for: CRW's virtual station is
92 km from the Reserve, EOT20 is a model that cannot drift, and the NMP fluorometer's every value
sits inside its gross range while the record contains at least two undisclosed discontinuities.
The flag table is block 2 of four for that reason, and blocks 3 and 4 are where those three are
caught.

⚠ **Generated, never hand-edited.** Same rule as ``docs/method/source-inventory.md``: if a page is wrong,
the stream loader or the config is wrong. A hand-written verdict would outlive the fact it
describes and would be indistinguishable in the rendered page.

⚠ **NOT HELD, NOT APPLICABLE and CLEAN are three different outcomes** and the report never merges
them. Five streams in the registry cannot produce a series at all — GFW has no token, the Atlas
has no time axis, FAO was never ingested by decision — and each gets a page saying which of those
it is. A missing stream that rendered as an empty flag table would read as a pass.
"""

from __future__ import annotations

import argparse
import datetime as dt
import logging
import sys
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path

import pandas as pd

from .. import config
from . import PROJECT_CHECKS, Flag, checks, qartod, streams

log = logging.getLogger(__name__)

DOC_DIR = config.PROJECT_ROOT / "docs" / "qc"

FLAG_MARK = {Flag.GOOD: "✅", Flag.NOT_EVALUATED: "·", Flag.SUSPECT: "⚠️",
             Flag.FAIL: "❌", Flag.MISSING: "␀"}

#: The worst flag a page can carry, rendered as its headline. ⚠ ``NOT_EVALUATED`` deliberately
#: does not appear here: a stream whose every test was unconfigured has a headline of "nothing
#: ran", which is a different sentence from "clean".
HEADLINE = {
    Flag.GOOD: "✅ CLEAN — every configured test passed on every value",
    Flag.SUSPECT: "⚠️ SUSPECT VALUES PRESENT — a human should look at the flagged rows",
    Flag.FAIL: "❌ FAILING VALUES PRESENT — do not consume this stream without excluding them",
}

#: The FITNESS verdict's marks, deliberately a different vocabulary from :data:`FLAG_MARK`. The
#: two verdicts are separate answers that are allowed to disagree — ERA5's do — and a reader who
#: sees the same ✅ twice on one page has been told one thing where the page says two.
FITNESS_MARK = {streams.FIT: "✅", streams.NOT_FIT: "⚠️", streams.UNKNOWN: "❓"}

#: Stamped under every ``Reproduce`` block this module writes. ``ioos_qc`` is imported lazily
#: inside :func:`qartod.run`, so a base install does not fail at import — it fails part-way
#: through the first stream, after the run has already looked like it started. The reader is told
#: how to install it beside the command that needs it, not three documents away.
_QC_EXTRA_NOTE = (
    "⚠ `ioos_qc` is an optional extra. Install it first — `pip install -e \".[qc]\"` — or the "
    "run stops part-way with `ModuleNotFoundError: No module named 'ioos_qc'`."
)


@dataclass(slots=True)
class CheckResult:
    """One project check on one stream: a verdict, or the reason it could not run."""

    name: str
    applicable: bool
    flag: Flag | None = None
    verdict: str = ""
    detail: dict = field(default_factory=dict)


@dataclass(slots=True)
class StreamReport:
    """Everything one page needs. Computed once, rendered to markdown and to the console."""

    stream: streams.Stream
    held: bool
    reason: str = ""                                   # why not held
    flags: dict[str, pd.DataFrame] = field(default_factory=dict)
    summaries: dict[str, dict] = field(default_factory=dict)
    variables: dict[str, streams.Variable] = field(default_factory=dict)
    project: list[CheckResult] = field(default_factory=list)
    facts: dict[str, object] = field(default_factory=dict)
    caveats: list[str] = field(default_factory=list)
    climatology: dict[str, dict] = field(default_factory=dict)
    multi_variate: dict | None = None

    @property
    def worst(self) -> Flag | None:
        """Worst QARTOD verdict across variables, or None when nothing ran.

        ⚠ **The flag values are not a severity scale and taking a numeric max is wrong.**
        ``MISSING`` is 9 and ``FAIL`` is 4, so a stream with eight NaNs and twenty-six failing
        salinities reported a headline of MISSING and then dropped out of the "carrying flagged
        values" count entirely, because MISSING is not one of the flags that count. Only
        ``GOOD < SUSPECT < FAIL`` is a severity ordering; ``NOT_EVALUATED`` and ``MISSING`` are
        statements about coverage and are reported in the per-variable tables instead.
        """
        rank = {Flag.GOOD: 0, Flag.SUSPECT: 1, Flag.FAIL: 2}
        seen = [fl for f in self.flags.values() if len(f)
                for fl in (Flag(int(v)) for v in f["aggregate"].unique()) if fl in rank]
        return max(seen, key=lambda f: rank[f]) if seen else None

    @property
    def span(self) -> str:
        idx = [v.values.index for v in self.variables.values() if len(v.values)]
        if not idx:
            return "—"
        lo = min(i.min() for i in idx)
        hi = max(i.max() for i in idx)
        return f"{pd.Timestamp(lo).date()} → {pd.Timestamp(hi).date()}"

    @property
    def n_values(self) -> int:
        return sum(len(v.values) for v in self.variables.values())


# =======================================================================================
# Running one stream
# =======================================================================================

def analyse(stream: streams.Stream) -> StreamReport:
    """Load, run QARTOD on every variable, run every project check. Never raises for a stream."""
    try:
        data = stream.load()
    except streams.NotHeld as exc:
        return StreamReport(stream=stream, held=False, reason=str(exc))
    except Exception as exc:
        log.exception("loader for %s raised", stream.key)
        return StreamReport(stream=stream, held=False,
                            reason=f"THE LOADER ITSELF FAILED ({type(exc).__name__}: {exc}). "
                                   "The stream's reliability is UNKNOWN, not clean.")

    rep = StreamReport(stream=stream, held=True, variables=data.variables,
                       facts=dict(data.facts), caveats=list(data.caveats))

    for name, var in data.variables.items():
        rep.flags[name] = qartod.run(var.values, var.cfg, time=pd.Series(var.values.index),
                                     lon=var.lon, lat=var.lat)
        rep.summaries[name] = qartod.summarise(rep.flags[name])
        if var.cfg.climatology is not None:
            _cc, prov = qartod.climatology_from_series(pd.Series(var.values.index), var.values,
                                                       var.cfg.climatology)
            rep.climatology[name] = prov

    rep.project = _project_checks(stream, data)
    rep.multi_variate = _multi_variate(stream, data)
    return rep


def _project_checks(stream: streams.Stream, data: streams.StreamData) -> list[CheckResult]:
    """The six from :data:`aqaba_chl.qc.PROJECT_CHECKS`, in that order, each with an outcome."""
    out: list[CheckResult] = []

    for name in PROJECT_CHECKS:
        if name in stream.not_applicable:
            out.append(CheckResult(name, applicable=False, verdict=stream.not_applicable[name]))
            continue

        if name == "era_step":
            if data.era is None:
                out.append(CheckResult(name, False,
                                       verdict="no era boundary is defined for this stream"))
                continue
            out.append(_era_boundaries(data))

        elif name == "two_routes":
            if stream.two_routes is None:
                out.append(CheckResult(name, False,
                                       verdict="no independent second route to this quantity "
                                               "exists — see the stream's caveats"))
                continue
            try:
                a, b, na, nb, sa, sb = stream.two_routes()
                r = checks.two_routes(a, b, name_a=na, name_b=nb, statistic_a=sa, statistic_b=sb)
                out.append(CheckResult(name, True, r.get("flag"), r["verdict"],
                                       {k: v for k, v in r.items()
                                        if k in ("n", "bias", "ci", "rmse")}))
            except Exception as exc:  # noqa: BLE001
                out.append(CheckResult(name, False,
                                       verdict=f"the second route is not held ({exc})"))

        elif name == "sentinel":
            worst, lines, det = Flag.GOOD, [], {}
            for vn, var in data.variables.items():
                r = checks.sentinel(var.values, zero_is_suspect=not var.zero_is_real)
                worst = Flag(max(int(worst), int(r["flag"])))
                lines.append(f"{vn}: {r['verdict']}")
                det[vn] = (f"{r['verdict']}; longest identical run "
                           f"{r['longest_identical_run']}"
                           + ("  (zero is a real reading here, so zeros are not counted)"
                              if var.zero_is_real else ""))
            out.append(CheckResult(name, True, worst, " · ".join(lines), det))

        elif name == "grid_vs_instrument":
            if stream.grid_vs_instrument is None:
                out.append(CheckResult(name, False,
                                       verdict="this stream is not delivered on a grid"))
                continue
            g, i = stream.grid_vs_instrument
            r = checks.grid_vs_instrument(g, i)
            out.append(CheckResult(name, True, r["flag"], r["verdict"],
                                   {"delivered grid": f"{g:g} m",
                                    "instrument footprint": f"{i:g} m",
                                    "pixel-count inflation": f"{r['pixel_count_inflation']:.1f}x"}))

        elif name == "declared_crs":
            out.append(CheckResult(name, False,
                                   verdict="no projected CRS is declared for this stream; see "
                                           "aqaba_chl.benthic.reserve for the one place in this "
                                           "project where a declared CRS was wrong"))

        elif name == "drift":
            out.append(CheckResult(name, False,
                                   verdict="[untested] — checks.drift has no fouled deployment to "
                                           "run against and no in-water reference for this "
                                           "stream. It is the check the sensor team's data will "
                                           "need on arrival"))
    return out


def _era_boundaries(data: streams.StreamData) -> CheckResult:
    """``checks.era_step`` at **every** boundary, not just the first pair it happens to find.

    ⚠⚠ **The single-pair version reported the wrong answer on the first stream it was pointed at.**
    ``checks.era_step`` compares ``labels[0]`` against ``labels[1]``, which for a three-instrument
    archive is TM against ETM+ — and it correctly reported no step there while the boundary that
    matters, ETM+ against TIRS, carries the **-0.811 K** step this project already measured. A
    page headed "no detectable step" over a record containing a 0.8 K one is worse than no page.
    Every adjacent boundary is now walked and the **worst** flag becomes the check's verdict.
    """
    var = data.variables[data.era_var]
    values = data.era_values if data.era_values is not None else var.values
    era = data.era.reindex(values.index)

    # Time order, not label order: the boundary between two eras is a moment, and the eras either
    # side of it are the two whose observations abut in time.
    order = (pd.DataFrame({"era": era, "t": values.index}).dropna()
             .groupby("era").t.min().sort_values().index.tolist())
    if len(order) < 2:
        return CheckResult("era_step", False,
                           verdict=f"only one era ({order[0] if order else 'none'}) is present "
                                   "in the held record — nothing to compare across")

    rank = {Flag.GOOD: 0, Flag.SUSPECT: 1, Flag.FAIL: 2}
    worst, lines = Flag.GOOD, []
    detail = {"eras": data.era_what, "variable": data.era_var,
              "scored on": "anomalies" if data.era_values is not None else "raw values"}
    for a, b in pairwise(order):
        m = era.isin((a, b))
        t = pd.Series(values.index.astype("int64"), index=values.index)[m]
        # ⚠ BOTH statistics, always. A heavy-tailed era hides a real step from the mean — see
        # checks.era_step's docstring for the fluorometer case, where the mean-based test
        # reported "no step" across a 30x median drop.
        by = {st: checks.era_step(t, values[m], era[m], statistic=st)
              for st in ("mean", "median")}
        for st, r in by.items():
            fl = r.get("flag") or Flag.NOT_EVALUATED
            if fl in rank and rank[fl] > rank[worst]:
                worst = fl
            detail[f"{a} → {b} [{st}]"] = (
                f"{FLAG_MARK.get(fl, '·')} {r['verdict']}"
                + (f"  ·  95% CI [{r['ci'][0]:+.4g}, {r['ci'][1]:+.4g}]" if "ci" in r else ""))
        # ⚠⚠ A SECOND SHAPE, NOT A THIRD STATISTIC. Both tests above compare era AVERAGES and are
        # structurally blind to a series that climbs inside each era and resets between them — a
        # sawtooth has equal era means by construction. `era_boundary` compares the fitted END of
        # one era against the fitted START of the next. Added 2026-08-10 after both statistics
        # returned a confident null on the NMP Secchi record's -1.97 m reset.
        bnd = checks.era_boundary(t, values[m], era[m])
        fl = bnd.get("flag") or Flag.NOT_EVALUATED
        if fl in rank and rank[fl] > rank[worst]:
            worst = fl
        detail[f"{a} → {b} [boundary]"] = f"{FLAG_MARK.get(fl, '·')} {bnd['verdict']}"

        flags = {st: (r.get("flag") or Flag.NOT_EVALUATED) for st, r in by.items()}
        if all(f is Flag.GOOD for f in flags.values()) and fl is Flag.FAIL:
            detail[f"{a} → {b} ⚠⚠ LEVEL-BLIND"] = (
                "both level tests are clean and the BOUNDARY test fails. The eras have the same "
                "average and do not meet — a reset, which no comparison of era means can see. "
                "This is the NMP Secchi shape; read the boundary row, not the level rows.")
        if flags["mean"] is Flag.GOOD and flags["median"] is not Flag.GOOD:
            detail[f"{a} → {b} ⚠ DISAGREEMENT"] = (
                "the mean-based test finds no step and the median-based test does. That is a "
                "heavy tail in one era, not an absence of a step — read the median row.")
        lines.append(f"{a} → {b}: " + by["median"]["verdict"])
    return CheckResult("era_step", True, worst,
                       f"{len(order) - 1} boundary/ies × 2 statistics — " + " ‖ ".join(lines),
                       detail)


def _multi_variate(stream: streams.Stream, data: streams.StreamData) -> dict | None:
    """QARTOD test 12. Ours, and refused wherever the companion is a function of the primary."""
    if stream.multi_variate is None:
        return None
    primary, companion_fn, roc_p, roc_c, companion_name = stream.multi_variate
    if primary not in data.variables:
        return None

    # The refusal case: the companion lives in the same product and is derived from the primary.
    if companion_fn is None:
        derived = {
            "crw_virtual_station": "HotSpot is SST minus the maximum monthly mean climatology",
             "crw_gridded": "HotSpot is SST minus the maximum monthly mean climatology",
        }.get(stream.key, "the companion is computed from the primary")
        return qartod.multi_variate(data.variables[primary].values,
                                    data.variables[primary].values,
                                    primary_roc=roc_p, companion_roc=roc_c,
                                    name_primary=primary, name_companion=companion_name,
                                    companion_derived_from_primary=derived)
    try:
        companion = companion_fn()
    except Exception as exc:  # noqa: BLE001
        return {"flag": Flag.NOT_EVALUATED, "applicable": True, "counts": {},
                "verdict": f"the companion series is not held ({exc})"}

    p = data.variables[primary].values
    # Both onto a daily axis, because a companion sampled daily and a primary sampled every 8-16
    # days share no timestamps at all otherwise, and an empty join would render as "nothing to
    # corroborate" rather than as the real answer.
    p = p.groupby(pd.DatetimeIndex(p.index).normalize()).mean()
    companion = companion.groupby(pd.DatetimeIndex(companion.index).normalize()).mean()
    return qartod.multi_variate(p, companion, primary_roc=roc_p, companion_roc=roc_c,
                                name_primary=primary, name_companion=companion_name)


# =======================================================================================
# Rendering
# =======================================================================================

def render_page(rep: StreamReport, *, when: dt.datetime) -> str:
    """One stream's markdown page, whole."""
    s = rep.stream
    L: list[str] = []
    add = L.append

    add(f"# Measurement reliability — {s.name}")
    add("")
    add("> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  ")
    add(f"> **Last verified:** {when:%Y-%m-%d}, by `python -m aqaba_chl.qc.report --write`  ")
    add("> **Owns:** whether this stream's values can be trusted, and which tests were not run  ")
    add("> **Does not own:** what the stream *is* "
        "([../method/source-inventory.md](../method/source-inventory.md)) · what may be claimed from it "
        "([../record/gate1-new-variables.md](../record/gate1-new-variables.md)) · our own results "
        "([../../RESULTS.md](../../RESULTS.md))  ")
    add("> **Read when:** before consuming this stream in any gate, and before quoting a number "
        "derived from it")
    add("")

    if not rep.held:
        add("## ⬛ NO SERIES — and that is the finding, not a gap in this report")
        add("")
        add(f"> {rep.reason}")
        add("")
        add(_what_it_is(s, rep))
        add("**Nothing below this line ran.** A flag table is not printed, because an empty flag")
        add("table and a clean flag table are indistinguishable at a glance and only one of them")
        add("is true here.")
        add("")
        return "\n".join(L) + "\n"

    worst = rep.worst
    add(f"## {HEADLINE.get(worst, '· NOTHING RAN — no QARTOD test is configured for this stream')}")
    add("")
    add(_what_it_is(s, rep))

    # ---- measured facts
    if rep.facts:
        add("## What is actually held")
        add("")
        add("| Measured | Value |")
        add("| --- | --- |")
        for k, v in rep.facts.items():
            add(f"| {k} | {_cell(v)} |")
        add("")

    # ---- QARTOD
    add("## 1 · QARTOD — the community tests, per value")
    add("")
    add("Implementation is `ioos_qc` 2.3 except where marked. **The thresholds are ours** and are")
    add("in [`aqaba_chl/qc/qartod.py`](../../aqaba_chl/qc/qartod.py); they are the part of this")
    add("page worth arguing with.")
    add("")

    for vn, var in rep.variables.items():
        add(f"### `{vn}` — {var.what or 'measured value'}  ({var.units})")
        add("")
        f = rep.flags[vn]
        ran = [c for c in f.columns if c != "aggregate"]
        if ran:
            add("| Test | " + " | ".join(f"{FLAG_MARK[fl]} {fl.name}" for fl in Flag) + " | ")
            add("| --- | " + " | ".join(["---:"] * len(Flag)) + " |")
            for col in [*ran, "aggregate"]:
                counts = rep.summaries[vn][col]
                cells = [f"{counts.get(fl.name, 0):,}" if counts.get(fl.name) else "·"
                         for fl in Flag]
                label = f"**{col}**" if col == "aggregate" else col
                add(f"| {label} | " + " | ".join(cells) + " |")
            add("")
            n = len(var.values)
            bad = int((f["aggregate"] >= int(Flag.SUSPECT)).sum())
            add(f"{bad:,} of {n:,} values ({100 * bad / n:.2f}%) carry a SUSPECT or worse "
                f"aggregate flag.")
            add("")
        else:
            add("**No QARTOD value test is configured for this variable**, and that is a")
            add("judgement rather than an omission — see the configuration table below.")
            add("")

        # the configuration, including what is OFF
        skipped = rep.flags[vn].attrs.get("skipped", {})
        add("| Test | Configured | Reason |")
        add("| --- | --- | --- |")
        for test in qartod.ALL_TESTS:
            if test == "multi_variate":
                continue
            cfg = getattr(var.cfg, test if test != "climatology" else "climatology", None)
            state = "—" if cfg is None else f"`{_fmt_cfg(test, cfg)}`"
            reason = var.cfg.notes.get(test, "" if cfg is not None else "not configured")
            if test in skipped:
                # ⚠ Configured and did not run. A hole, not a judgement, and the two must not
                # render the same way.
                state = f"⚠️ **CONFIGURED BUT COULD NOT RUN** — {state}"
                reason = skipped[test]
            add(f"| {test} | {state} | {_cell(reason)} |")
        for k, v in var.cfg.notes.items():
            if k not in qartod.ALL_TESTS:
                add(f"| {k} | — | {_cell(v)} |")
        add("")

        if vn in rep.climatology:
            add("**How the climatological envelope was built**")
            add("")
            for k, v in rep.climatology[vn].items():
                add(f"- **{k}** — {v}")
            add("")

    # multi-variate
    add("### `multi_variate` — QARTOD test 12")
    add("")
    add("⚠ **`ioos_qc` does not ship this test.** The implementation is ours, written to the")
    add("QARTOD manual's description, and it is labelled as ours everywhere it appears.")
    add("")
    if rep.multi_variate is None:
        add("Not configured for this stream: no second, *independent* variable is available on a")
        add("shared time axis.")
    else:
        mv = rep.multi_variate
        add(f"**{mv['verdict']}**")
        if mv.get("counts"):
            add("")
            add("| Flag | Values |")
            add("| --- | ---: |")
            for k, v in mv["counts"].items():
                add(f"| {k} | {v:,} |")
    add("")

    # ---- project checks
    add("## 2 · The project checks — the ones no library ships")
    add("")
    add("Each carries the incident that put it in the layer. A check that cannot run says so and")
    add("says why; **`NOT APPLICABLE` is not a pass.**")
    add("")
    add("| Check | Outcome | Verdict |")
    add("| --- | --- | --- |")
    for c in rep.project:
        mark = "n/a" if not c.applicable else f"{FLAG_MARK.get(c.flag, '·')} {c.flag.name if c.flag else '—'}"
        add(f"| [`{c.name}`](#{c.name.replace('_', '-')}) | {mark} | {_cell(c.verdict)} |")
    add("")
    for c in rep.project:
        add(f"#### {c.name}")
        add("")
        add(f"*Why this check exists:* {PROJECT_CHECKS[c.name]}")
        add("")
        if c.applicable:
            add(f"**{FLAG_MARK.get(c.flag, '·')} {c.flag.name if c.flag else '—'}** — {c.verdict}")
        else:
            add(f"**NOT APPLICABLE** — {c.verdict}")
        if c.detail:
            add("")
            for k, v in c.detail.items():
                add(f"- **{k}** — {_cell(v)}")
        add("")

    # ---- what it does not say
    add("## 3 · What this page does NOT say")
    add("")
    add("⚠⚠ **A clean flag table is a statement about values, not about fitness for a purpose.**")
    add("Every sentence below survives a perfect QARTOD score.")
    add("")
    add("The **verdict** is the `Fitness` row at the top of this page. This section is the")
    add("evidence behind it, and it does not carry the verdict — a reader choosing a stream has")
    add("to see the answer without reading this far.")
    add("")
    for c in rep.caveats:
        add(f"- {c}")
    add("")
    add("---")
    add("")
    add("## Reproduce this page")
    add("")
    add("```bash")
    add(f"{s.provenance}")
    add(f"python -m aqaba_chl.qc.report --stream {s.key} --write")
    add("```")
    add("")
    add(_QC_EXTRA_NOTE)
    add("")
    return "\n".join(L) + "\n"


def _fitness_cell(f: streams.Fitness) -> str:
    """The fitness verdict as one scannable cell. ⚠ Never blank — see :class:`streams.Fitness`."""
    return (f"{FITNESS_MARK[f.grade]} **{f.grade}** for {_cell(f.purpose)} — {_cell(f.because)}"
            + (f"  ·  *kind of absence:* **{f.absence}**" if f.absence else ""))


def _what_it_is(s: streams.Stream, rep: StreamReport) -> str:
    from ..sources.record import ROLE_MAY_CLAIM

    # ⚠ FITNESS FIRST, and rendered from BOTH branches of render_page — the held one and the
    # ⬛ no-series one. This table opens immediately under the flag headline, which is the whole
    # requirement: the two verdicts have to be readable side by side without reading prose. A page
    # that carried the flag headline and no fitness verdict would read as a pass.
    lines = [
        "| | |",
        "| --- | --- |",
        f"| **Fitness** | {_fitness_cell(s.fitness)} |",
        f"| **Role** | `{s.role}` — {ROLE_MAY_CLAIM[s.role]} |",
        f"| **What it is** | {_cell(s.what)} |",
        f"| **Licence** | {_cell(s.licence)} |",
        f"| **Provenance** | `{s.provenance}` |",
    ]
    if rep.held:
        lines += [f"| **Span** | {rep.span} |",
                  (f"| **Values screened** | {rep.n_values:,} across "
                   f"{len(rep.variables)} variable(s) |")]
    if s.inventory_row:
        lines.append(f"| **Inventory row** | "
                     f"[`{s.inventory_row}`](../method/source-inventory.md) |")
    return "\n".join(lines) + "\n"


def _fmt_cfg(test: str, cfg) -> str:
    if test == "gross_range":
        fl, fh, sl, sh = cfg
        return f"fail <{fl:g} or >{fh:g}, suspect <{sl:g} or >{sh:g}"
    if test == "spike":
        return f"suspect >{cfg[0]:g}, fail >{cfg[1]:g}"
    if test == "rate_of_change":
        return f"suspect >{cfg[0]:g}/h, fail >{cfg[1]:g}/h"
    if test == "flat_line":
        return f"suspect {cfg[0]} obs, fail {cfg[1]} obs, tolerance {cfg[2]:g}"
    if test == "climatology":
        return (f"±{cfg.window_days} d window, median ± {cfg.k_suspect}/{cfg.k_fail} σ_robust, "
                f"min n={cfg.min_n}")
    if test == "location":
        return f"bbox {cfg}"
    return str(cfg)


def _cell(v: object) -> str:
    return str(v).replace("|", "\\|").replace("\n", " ")


def _flag_cell(rep: StreamReport) -> str:
    """The FLAG verdict, short. ⚠ Three outcomes, never merged — see the module docstring."""
    if not rep.held:
        return "⬛ no series"
    return HEADLINE.get(rep.worst, "· nothing ran").split(" — ")[0]


def render_index(reps: list[StreamReport], *, when: dt.datetime) -> str:
    """``docs/qc/README.md`` — every stream, its headline, and its licence, on one screen."""
    L: list[str] = []
    add = L.append
    held = [r for r in reps if r.held]

    add("# Measurement-reliability reports — one page per stream")
    add("")
    add("> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  ")
    add(f"> **Last verified:** {when:%Y-%m-%d}, by `python -m aqaba_chl.qc.report --write`  ")
    add("> **Owns:** the index of every stream this project quality-controls, and its headline  ")
    add("> **Does not own:** what each source *is* ([../method/source-inventory.md]"
        "(../method/source-inventory.md)) · the QC layer's design "
        "([`aqaba_chl/qc/__init__.py`](../../aqaba_chl/qc/__init__.py))  ")
    add("> **Read when:** choosing a stream to build on, or asked whether one can be trusted")
    add("")
    add(f"**{len(held)} of {len(reps)} registered streams have a series on this machine.** The "
        "other")
    add(f"{len(reps) - len(held)} each carry a page saying *which kind* of absent they are — no "
        "credential, no")
    add("time axis, never ingested by decision, or genuinely empty. None of them renders as a")
    add("clean table.")
    add("")

    # ⚠ The layer's own verdict on itself, on the artefact rather than in a commit message. A
    # reliability report that never states whether its instrument has been tested is asking to be
    # believed on exactly the grounds it refuses everyone else.
    from .known_answers import summary as _ka_summary

    ka = _ka_summary()
    add("## Has the instrument itself been tested?")
    add("")
    add(f"**Yes — {ka['cases']} known-answer cases, run by `python -m pytest "
        "tests/test_known_answers.py`.**")
    add(f"Every documented failure this project has met is replayed against the live checkers, and "
        f"**{ka['own_code_defects']} of the {ka['cases']} are defects found in this QC layer "
        "itself** — the flat-line")
    add("units, the rate-of-change units, an RLR datum range on metric files, and `era_step` on "
        "means")
    add("across a heavy tail. Each case asserts **both** that the planted defect is caught and "
        "that")
    add("clean values are not, because a checker that flags everything and one that flags nothing")
    add("score identically on a one-sided test.")
    add("")
    add(f"⚠ **{ka['guarding_repo_code']} of {ka['cases']} cases reach repo code; "
        f"{ka['invariants_only']} encode an invariant whose enforcement point did not**")
    add(f"**survive as a callable.** Those {ka['invariants_only']} are executable documentation and "
        "will not catch a regression")
    add(f"in code they cannot reach. A green suite is not {ka['guarding_repo_code']} guarded call "
        "sites, and the count is published")
    add("here rather than left to be assumed.")
    add("")
    add("⚠ The suite carries its own negative control: each case reintroduces the *specific* "
        "historical")
    add("defect and asserts the case then fails. A regression suite nobody has watched go red is a")
    add("regression suite nobody has tested — which is how four defects lived here in the first "
        "place.")
    add("")

    add("## The streams")
    add("")
    add("⚠ **Two verdicts, and they are allowed to disagree.** *Flags* is a statement about "
        "values;")
    add("*Fitness* is a statement about what the stream can be used for. Read "
        "[reliability_summary.md](reliability_summary.md)")
    add("for the counts across all of them.")
    add("")
    add("| Stream | Role | Flags | Fitness — *fit for what* | Span | Values | Licence |")
    add("| --- | --- | --- | --- | --- | ---: | --- |")
    for r in reps:
        head = _flag_cell(r)
        f = r.stream.fitness
        fit = f"{FITNESS_MARK[f.grade]} **{f.grade}** for {_cell(f.purpose)}"
        add(f"| [{r.stream.name}]({r.stream.key}.md) | `{r.stream.role}` | {head} | {fit} | "
            f"{r.span if r.held else '—'} | {r.n_values:,} | {_cell(r.stream.licence[:60])} |")
    add("")

    add("## Read this before reading a page")
    add("")
    add("**A green page is not a good stream.** The flag table is one block of four. CRW's")
    add("virtual station scores well and sits 92 km from the Reserve; EOT20 scores well and is a")
    add("model that cannot drift; every value in the NMP fluorometer record is inside its gross")
    add("range and the record contains at least two undisclosed discontinuities. Blocks 2 and 3")
    add("of each page are where those are caught.")
    add("")
    add("**Three outcomes, and they are never merged.**")
    add("")
    add("| Outcome | Means | Next action |")
    add("| --- | --- | --- |")
    add("| ✅ clean | every configured test passed | consume it, carrying block 3's sentences |")
    add("| ⚠️ / ❌ flagged | some values are suspect or failing | exclude them **in the open**, "
        "in the gate that consumes the stream |")
    add("| ⬛ no series | there is nothing to flag | read the page: the *kind* of absence is the "
        "finding |")
    add("| n/a on a check | the check cannot apply here | **not a pass** — the reason is printed |")
    add("")
    add("**A flag is not a deletion.** Nothing in this layer drops data. Every check returns")
    add("flags and a written verdict, and the decision to exclude is taken by the gate that")
    add("consumes the stream.")
    add("")
    add("## Reproduce every page")
    add("")
    add("```bash")
    add("python -m aqaba_chl.qc.report --write")
    add("```")
    add("")
    add(_QC_EXTRA_NOTE)
    add("")
    return "\n".join(L) + "\n"


def render_summary(reps: list[StreamReport], *, when: dt.datetime) -> str:
    """``docs/qc/reliability_summary.md`` — the layer's own verdict across every stream.

    ⚠⚠ **The flag-clean-but-unfit count is the number this deliverable exists to publish.** The
    index already says how many streams score a clean flag table. What nobody currently sells in
    this basin is the *next* sentence: how many of those clean tables sit on a stream that cannot
    answer the question a reader would reach for it with. ERA5 is the worked example — a perfect
    QARTOD score over cells that are each part land.

    ⚠ **Every count here is derived from ``reps``**, which is what the command just produced:
    the flag verdict from :attr:`StreamReport.worst`, the fitness verdict from the registry. None
    of them is written down anywhere else, so none of them can go stale against the pages.

    ⚠ A partial run must never write this file — see :func:`main`. The streams it did not analyse
    would silently leave the counts, and a summary that quietly covers ten of fifteen streams
    while reading as fifteen is the same trap the index guard exists for.
    """
    L: list[str] = []
    add = L.append

    fit = [r for r in reps if r.stream.fitness.grade == streams.FIT]
    unfit = [r for r in reps if r.stream.fitness.grade == streams.NOT_FIT]
    unknown = [r for r in reps if r.stream.fitness.grade == streams.UNKNOWN]
    flag_clean = [r for r in reps if r.held and r.worst is Flag.GOOD]
    clean_but_unfit = [r for r in flag_clean if r.stream.fitness.grade != streams.FIT]

    add("# Reliability summary — the layer's verdict across every stream")
    add("")
    add("> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  ")
    add(f"> **Last verified:** {when:%Y-%m-%d}, by `python -m aqaba_chl.qc.report --write`  ")
    add("> **Owns:** how many streams are fit for the purpose they are scoped to, and how many "
        "are clean and still unusable  ")
    add("> **Does not own:** any single stream's evidence (its own page) · what each source *is* "
        "([../method/source-inventory.md](../method/source-inventory.md))  ")
    add("> **Read when:** deciding what this project can claim, or auditing whether its QC layer "
        "says anything a flag table does not")
    add("")

    # ---- the headline
    add("## The number this page exists to publish")
    add("")
    add(f"**{len(clean_but_unfit)} of {len(reps)} registered streams score a CLEAN flag table and "
        f"are still NOT FIT**")
    add("**for the purpose they are scoped to.**")
    add("")
    add("A clean flag table is a statement about *values*. It says every configured test passed;")
    add("it says nothing about whether the stream can answer the question a reader would reach "
        "for")
    add("it with. These are the streams where those two answers disagree.")
    add("")
    if clean_but_unfit:
        add("| Stream | Flags | Fitness | Because |")
        add("| --- | --- | --- | --- |")
        for r in clean_but_unfit:
            f = r.stream.fitness
            add(f"| [{r.stream.name}]({r.stream.key}.md) | {_flag_cell(r)} | "
                f"{FITNESS_MARK[f.grade]} **{f.grade}** for {_cell(f.purpose)} | "
                f"{_cell(f.because)} |")
    else:
        add("*None on this run.* ⚠ That is a claim worth checking rather than celebrating — the "
            "count")
        add("is zero either because every clean stream is genuinely fit, or because the streams "
            "that")
        add("would have shown the disagreement have no series on this machine.")
    add("")

    # ---- fitness across the registry
    add("## Fit for the purpose they are scoped to")
    add("")
    add(f"**{len(fit)} of {len(reps)}.** Fitness is declared once, on the stream, and rendered on")
    add("its page, in the index and here — so a page and this summary cannot disagree about the")
    add("same stream.")
    add("")
    add("| Fitness verdict | Streams | Which |")
    add("| --- | ---: | --- |")
    for grade, group in ((streams.FIT, fit), (streams.NOT_FIT, unfit),
                         (streams.UNKNOWN, unknown)):
        which = ", ".join(f"[{r.stream.key}]({r.stream.key}.md)" for r in group) or "—"
        add(f"| {FITNESS_MARK[grade]} **{grade}** | {len(group)} | {which} |")
    add("")

    # ---- the flag verdicts, for contrast
    add("## The flag verdicts, for contrast")
    add("")
    add("| Flag verdict | Streams |")
    add("| --- | ---: |")
    add(f"| ✅ CLEAN | {len(flag_clean)} |")
    add(f"| ⚠️ / ❌ carrying flagged values | "
        f"{sum(1 for r in reps if r.held and r.worst in (Flag.SUSPECT, Flag.FAIL))} |")
    add(f"| · nothing ran — no test configured | "
        f"{sum(1 for r in reps if r.held and r.worst is None)} |")
    add(f"| ⬛ no series | {sum(1 for r in reps if not r.held)} |")
    add("")

    # ---- the kinds of absence
    add("## No absence without its kind")
    add("")
    add("⚠ **A stream with no fitness answer names which kind of unknown it is.** *No credential* "
        "and")
    add("*genuinely empty* are both \"no data\", and they imply opposite next actions — one is an")
    add("owner action, the other is a Gate 1 answer that is already finished.")
    add("")
    add("| Kind of absence | Streams | Which | Next action |")
    add("| --- | ---: | --- | --- |")
    for kind in streams.ABSENCE_KINDS:
        group = [r for r in unknown if r.stream.fitness.absence == kind]
        which = ", ".join(f"[{r.stream.key}]({r.stream.key}.md)" for r in group) or "—"
        add(f"| **{kind}** | {len(group)} | {which} | {_ABSENCE_ACTION[kind]} |")
    add("")

    # ---- everything, both verdicts, one table
    add("## Every stream, both verdicts")
    add("")
    add("| Stream | Flags | Fitness | Fit for what |")
    add("| --- | --- | --- | --- |")
    for r in reps:
        f = r.stream.fitness
        add(f"| [{r.stream.name}]({r.stream.key}.md) | {_flag_cell(r)} | "
            f"{FITNESS_MARK[f.grade]} **{f.grade}** | {_cell(f.purpose)} |")
    add("")
    add("## Reproduce this page")
    add("")
    add("```bash")
    add("python -m aqaba_chl.qc.report --write")
    add("```")
    add("")
    add(_QC_EXTRA_NOTE)
    add("")
    return "\n".join(L) + "\n"


#: What each kind of absence tells the reader to do next. The whole reason the kinds are not
#: collapsed into one "no data" is that these four columns are different.
_ABSENCE_ACTION = {
    "no credential": "an owner action — register for the token, then the stream gets a real page",
    "no time axis": "there is nothing for QARTOD to screen. The product needs a coverage audit, "
                    "not a flag table",
    "never ingested by decision": "nothing to do — the decision is recorded and the reason is on "
                                  "the page",
    "genuinely empty": "nothing to do. ⚠ This is a measured ANSWER, not a gap; do not read it as "
                       "'not yet fetched'",
}


# =======================================================================================
# Console + CLI
# =======================================================================================

def render_console(rep: StreamReport) -> str:
    s = rep.stream
    out = [f"{'⬛' if not rep.held else FLAG_MARK.get(rep.worst, '·')} {s.name}  [{s.role}]"]
    # ⚠ On the console too, and on the same line height as the flag mark. A dev reading this
    # output must not have to open a page to learn that a clean stream is unusable.
    out.append(f"   fitness    {FITNESS_MARK[s.fitness.grade]} {s.fitness}")
    if not rep.held:
        out.append(f"   NO SERIES  {rep.reason}")
        return "\n".join(out)
    out.append(f"   span       {rep.span}   {rep.n_values:,} values, "
               f"{len(rep.variables)} variable(s)")
    out.append(f"   licence    {s.licence}")
    for vn in rep.variables:
        f = rep.flags[vn]
        ran = [c for c in f.columns if c != "aggregate"]
        if not ran:
            out.append(f"   {vn:<28} no value test configured — see the page")
            continue
        counts = rep.summaries[vn]["aggregate"]
        bits = " ".join(f"{FLAG_MARK[fl]}{counts.get(fl.name, 0):,}" for fl in Flag
                        if counts.get(fl.name))
        out.append(f"   {vn:<28} {bits}   ({', '.join(ran)})")
    for c in rep.project:
        mark = "n/a" if not c.applicable else f"{FLAG_MARK.get(c.flag, '·')}"
        out.append(f"   {mark:<3} {c.name:<20} {c.verdict[:110]}")
    if rep.multi_variate:
        out.append(f"   {FLAG_MARK.get(rep.multi_variate.get('flag'), '·'):<3} "
                   f"{'multi_variate':<20} {rep.multi_variate['verdict'][:110]}")
    return "\n".join(out)


def _rel(p: Path) -> str:
    """A path for printing. ⚠ ``--out`` is allowed to point outside the repo — and did.

    ``Path.relative_to`` RAISES rather than returning the absolute path, so ``--out`` to anywhere
    outside ``PROJECT_ROOT`` crashed the run **after writing the first page** and before the index.
    A partial, silent write is the worst outcome this command has: it leaves a directory that looks
    like a report. Found by pointing ``--out`` at a scratch directory to prove the renderer without
    overwriting the published pages, which is exactly what that flag is for.
    """
    try:
        return str(p.relative_to(config.PROJECT_ROOT))
    except ValueError:
        return str(p)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stream", help="one stream key, or a prefix matching several "
                                     f"({', '.join(streams.STREAMS)})")
    ap.add_argument("--write", action="store_true", help=f"write {DOC_DIR}")
    ap.add_argument("-o", "--out", type=Path, default=DOC_DIR)
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)

    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        format="%(levelname)s %(name)s: %(message)s")

    keys = list(streams.STREAMS)
    if args.stream:
        keys = [k for k in keys if k.startswith(args.stream) or args.stream in k]
        if not keys:
            ap.error(f"no stream matches {args.stream!r}; known: {', '.join(streams.STREAMS)}")

    when = dt.datetime.now(dt.UTC)
    reps = []
    for k in keys:
        log.info("analysing %s", k)
        rep = analyse(streams.STREAMS[k])
        reps.append(rep)
        print(render_console(rep))
        print()

    if args.write:
        args.out.mkdir(parents=True, exist_ok=True)
        for rep in reps:
            p = args.out / f"{rep.stream.key}.md"
            p.write_text(render_page(rep, when=when))
            print(f"wrote {_rel(p)}")
        # ⚠ A partial run must not rewrite the index OR the summary — the streams it did not
        # analyse would silently vanish from both, which is the same trap sources.inventory guards
        # against. The summary is the more dangerous of the two: it publishes counts, and a count
        # over ten of fifteen streams that reads as fifteen is a manufactured finding.
        if args.stream:
            print("NOT writing the index or the reliability summary: --stream was given, so this "
                  "run is partial.", file=sys.stderr)
        else:
            for name, text in (("README.md", render_index(reps, when=when)),
                               ("reliability_summary.md", render_summary(reps, when=when))):
                p = args.out / name
                p.write_text(text)
                print(f"wrote {_rel(p)}")

    n_held = sum(1 for r in reps if r.held)
    n_bad = sum(1 for r in reps if r.held and r.worst in (Flag.SUSPECT, Flag.FAIL))
    n_clean_unfit = sum(1 for r in reps if r.held and r.worst is Flag.GOOD
                        and r.stream.fitness.grade != streams.FIT)
    print(f"\n{len(reps)} streams · {n_held} with a series · {n_bad} carrying flagged values")
    print(f"⚠ {n_clean_unfit} of them flag CLEAN and are NOT FIT for the purpose they are scoped "
          "to. A clean flag table")
    print("  is a statement about values, not about fitness for a purpose.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

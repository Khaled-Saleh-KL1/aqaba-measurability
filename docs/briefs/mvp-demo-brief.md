# MVP demo brief — what this project can show, and what it must never show

> **Status:** current — D2 and D4 are built; D1 and D3 remain `[planned]`
> **Last verified:** 2026-08-08, against the repo's actual state (see §1)
> **Owns:** the demonstration narrative, the claim ledger, and the front-end build order
> **Does not own:** the figures themselves ([figure-spec.md](../method/figure-spec.md)) · the numbers
> ([../NUMBERS.md](../../NUMBERS.md)) · what remains scientifically
> ([multi-source-foundation-brief.md](multi-source-foundation-brief.md) §B)
> **Read when:** before writing a single line of front-end, and before any slide is drafted

---

## 1. Where the front end actually is — read this before planning anything

⚠⚠ **There is no front end, and the visuals that exist describe an abandoned product.**

```text
  aqaba_chl/app/          ONE __init__.py stub, 437 bytes. Task E2 never started.
  reports/figs/           empty, and gitignored
  figure-generating code  NONE — grep for matplotlib/savefig across the package returns nothing
  docs/archive/chlorophyll-era-pages/dashboard.html     hand-made, 96 KB, and it is about CHLOROPHYLL
  docs/*.html (2 more)    hand-made, same era
  docs/*.pdf              hand-made, same era
```

**The chlorophyll target carries a PREMISE CHALLENGED banner and round-two research returned
NO-GO on it.** So the three HTML dashboards and the PDF demonstrate a product the project no
longer claims. They are historical artefacts. ⚠ **Do not open them in front of anyone** without
saying so, and do not extend them — they would have to be rebuilt around a different story
anyway.

⚠ **Every existing visual was hand-made and none can be regenerated.** This project enforces *a
number is real only if a command prints it*, and the figures are the one place that rule was
never applied. [figure-spec.md](../method/figure-spec.md) exists to close that: **a figure with no
generating command is not a deliverable.**

---

## 2. The narrative — and it is not "we forecast chlorophyll"

The honest, and much stronger, story the work now supports:

```text
  1  WE MEASURE WHAT NOBODY ELSE DOES     42 years of Landsat thermal at reef resolution,
                                          509 CTD casts, a gazetted-boundary benthic record
                            ↓
  2  WE CHECKED IT AGAINST THE WORLD      NOAA's independent 5 km record agrees with ours
                                          on anomalies to 0.043 K, CI spanning zero
                            ↓
  3  AND THE CHECKING FOUND REAL BIAS     Landsat 8 runs +0.276 K warmer than Landsat 9.
                                          ETM+ and TIRS differ by -0.811 K. Nobody would
                                          have seen either by looking at the data.
                            ↓
  4  THAT CAPABILITY IS THE PRODUCT       every stream — ours, NOAA's, a sensor team's —
                                          passes the same checks before it means anything
```

```mermaid
flowchart TD
    A["<b>1 · Originate</b><br/>42 yr thermal · CTD · benthic<br/><i>nobody else holds this</i>"]
    B["<b>2 · Cross-validate</b><br/>vs NOAA 5 km: −0.043 K<br/>CI spans zero — <i>agrees</i>"]
    C["<b>3 · The QC layer bites</b><br/>L8−L9 +0.276 K · ETM+−TIRS −0.811 K<br/><i>invisible without the check</i>"]
    D["<b>4 · The product</b><br/>every stream QC'd before it counts<br/><i>including a sensor team's</i>"]
    A --> B --> C --> D
    C -. "the demo lives here" .-> C
```

**What to notice in the diagram:** step 3 is the only one a competitor cannot copy by buying the
same satellite data. It rules out the reading that this is a data-aggregation project — the
aggregation is step 1, and step 1 is the *cheap* part.

⚠ **Lead with step 3, not step 1.** A 0.8 K instrument step found in the project's own flagship
record, with the naive method shown giving +0.424 K of pure seasonal drift instead, is a
demonstration of judgement. A list of ingested sources is a demonstration of effort.

---

## 3. The claim ledger — what may be said, and the exact wording

⚠ **This section is a prohibition list and it is stated twice**: once here, and once at the point
of temptation in the module that could break it. Rehearse the wording; these are the sentences
that get repeated back wrongly.

| May be shown | Must be said as | Never as |
| --- | --- | --- |
| The thermal record | "42 years available in archive, **13 processed at 100 m** — 1,435 scenes now ingested" | ~~"we hold a 42-year daily thermal record"~~ |
| The coastal chronology | "42 years, 1984–2026" — **this one is real and unqualified** | — |
| Marine biodiversity | "**between 1,057 and 2,225** marine species — a bracket, not a count" | ~~"566 species"~~ · ~~"222,136 records"~~ |
| CRW agreement | "two independent routes agree on **anomalies**" | ~~"agrees on temperature"~~ (day vs night) |
| Sea level | "**no Jordanian gauge exists**; the trend fails on coverage" | ~~"we have sea level"~~ |
| Tide stage | "modelled at every overpass, **extrapolated 11 km**" | ~~"measured"~~ |
| Coral / reef fish | "**Eilat**, regional context, attributed" | ~~anything about Jordanian coral cover~~ |
| Vessel traffic | *nothing yet — blocked on a token* | ~~any traffic figure~~ |
| CRW at the Reserve | basin-scale context | ~~a reserve-scale claim~~ (one cell = 9.6× the Reserve) |

### The three that would be most damaging in the room

1. ⚠⚠ **Never let the 566 out.** "566 marine species" is what a 1.8 km water mask returns after it
   deletes 22,124 reef-fish records. Said aloud it sounds like *we surveyed a reef and found no
   fish*. The bracket **1,057–1,629** over the north stretch is the honest output and the coarse figure is outside it.
2. ⚠⚠ **Never say "42-year thermal record" unqualified.** It will be checked, and the correct
   version is more impressive anyway because it comes with the reason.
3. ⚠⚠ **Never present the −0.811 K as a published sensor bias.** It is *measured, not explained*.
   Say: "a 0.8 K step we can measure and must correct before crossing it."

### The commercial constraint nobody will ask about until it matters

⚠ **CRW's 1985–2002 portion is Met Office OSTIA — academic research only, no commercial
application, five-year use limit, reproduction form.** If a demo mentions cross-validation in a
commercial frame, **scope it to 2002 onward**. `python -m aqaba_chl.sources.licences` prints the
full ledger: **6 of 10 sources cannot enter a paid deliverable unchanged**, and PSMSL's terms are
`UNVERIFIED` — not "open".

---

## 4. Build order for the front end

Ordered so that each step is demonstrable on its own, because a half-built dashboard shows worse
than three good figures.

### D1 · A figure module, before any app `[planned]`

`aqaba_chl/figures.py` — one function per figure in [figure-spec.md](../method/figure-spec.md), each
returning a matplotlib figure and each callable from a CLI that writes to `reports/figs/`.

**Why first:** figures are usable in a slide deck, a README, a PDF and an app. An app is usable
in an app. ⚠ And it is the step that makes the visuals **regenerable**, which is the rule the
current HTML violates.

**Done when:** `python -m aqaba_chl.figures --all` writes every figure the spec lists, and each
one carries its scope tag and caveat in the caption.

### D2 · A one-page static HTML brief — ✅ DONE

Generated from the figures plus `NUMBERS.md`, not hand-written. Replaces `docs/archive/chlorophyll-era-pages/dashboard.html`
as the thing to open in front of someone.

**Shipped 2026-08-09:** `python -m aqaba_chl.demo --write` generates
[`docs/mvp-demo.html`](../mvp-demo.html), embeds every available file from `reports/figs/`, and shows
labelled placeholders when that directory is empty. `tests/test_demo.py` pins the canonical-value
and offline-embedding rules; `tests/test_claims.py` makes the §3 ledger executable.

⚠ **State the supersession** rather than deleting the old dashboards — the repo's habit is to keep
a superseded artefact on the record with a banner.

### D3 · The Streamlit app — only if D1 and D2 land `[planned]`

`aqaba_chl/app/dashboard.py`, task E2's slot. Four panels: the thermal record with its instrument
eras coloured, the QC flag summary, the source inventory, the Reserve map.

⚠⚠ **The prohibition already written into `aqaba_chl/app/__init__.py` governs everything here and
is repeated because this is the point of temptation: never draw a single forecast line.** Every
forecast is a fan or an interval and the median is dashed. A solid line reads as certainty the
model does not have, and it is what a viewer remembers after everything upstream carefully
measured its own limits.

### D4 · The measurement-reliability page — ✅ DONE (unlike the rest of §4)

Not a front-end task — it is [multi-source-foundation-brief.md](multi-source-foundation-brief.md)
§B1, `aqaba_chl/qc/report.py`. Listed here because **it is the single most demo-worthy artefact
the project can produce** and the brief calls it "the product". One page per stream, showing that
we can say what is trustworthy about somebody else's data.

**Shipped 2026-08-09** (§B1 CLOSED): `python -m aqaba_chl.qc.report --write` generates one page
per stream into [`docs/qc/`](../qc/README.md) — 15 streams, 9 with a series, the other 6 each stating
*which kind* of absent they are. The `[planned]` on §4 above is the front-end (D1–D3); this row is
not waiting on it.

---

## 5. What the demo needs that does not exist yet

| Gap | Blocks | Cost |
| --- | --- | --- |
| Any figure-generating code | every visual | D1 |
| `qc/report.py` | the strongest artefact | small — the checks exist |
| A Reserve map with the gazetted polygon | the "we know exactly where" claim | small — geometry is in `benthic/reserve.py` |
| Variable H, thermal refugia | a genuinely visual result | medium, and unblocked |
| Vessel traffic | one panel | a free token, owner action |

⚠ **Do not build a panel for a variable whose Gate 1 failed.** Sea-level trend, Jordanian coral
cover and vessel traffic have no panel because they have no result — and saying so on the slide
is stronger than an empty chart.

---

## 6. The one-sentence version

> We hold measurements of this gulf nobody else has, we checked them against the world's
> reference product and they agree, and the checking found a 0.8 K instrument error in our own
> flagship record that nobody would have seen otherwise — which is the capability we are
> actually selling.

# Deep-research follow-ups

> **Status:** current
> **Last verified:** 2026-08-02 against the two reports and the Carey conversion in `docs/`
> **Owns:** the second-round research briefs, the gap map that justifies them, and the
> contradictions between the two first-round reports.
> **Does not own:** the reports themselves ([ChatGPT](../ChatGPT-deep-research.md),
> [Claude](../Claude-deep-research.md)) or the forecasting-framework paper
> ([conversion](../phytoplankton-forecasting-system.md)).

Two first-round deep-research reports exist on Gulf of Aqaba phytoplankton. Both establish the
ecology adequately. **Neither is sufficient to build a forecasting system**, and they fail
differently — so the follow-ups are not interchangeable.

| If you need to… | Open |
| --- | --- |
| Send ChatGPT its round-two brief | [chatgpt.md](chatgpt.md) — corrections, missed events, rebuilt recommendation |
| Send Claude its round-two brief | [claude.md](claude.md) — depth on forecastability, uncertainty, the operational loop |
| Know what is wrong with each report | [Gap map](#gap-map) below |
| Know where the reports contradict each other | [Contradictions](#contradictions-both-briefs-must-adjudicate) below |

**The yardstick** is Carey et al. 2025 (*Ambio* 54:475–487), converted at
[phytoplankton-forecasting-system.md](../phytoplankton-forecasting-system.md). Its five challenges —
models, cyberinfrastructure, uncertainty, co-production, training — are the axes the gap map scores
against. Its definitional claim does the most work here: *a prediction without quantified uncertainty
is not a forecast* ([paper:441-442](../phytoplankton-forecasting-system.md#L441-L442)).

**Project constraint carried into both briefs:** we are building a phytoplankton forecasting system
for the Gulf of Aqaba. Every ranking and recommendation is to be optimised for that, not for general
interest.

## The loop these briefs sit in

Both briefs end with the **same** GO / CONDITIONAL-GO / NO-GO question, worded identically on
purpose. That is the point of running two: the verdicts are directly comparable.

```text
  ChatGPT-deep-research.md ─┐
                            │
  Claude-deep-research.md ──┤                         ┌──▶ follow-up/chatgpt.md ──┐
                            ├──▶  cross-check   ──────┤                           │
  phytoplankton-            │     (gap map +          └──▶ follow-up/claude.md ───┤
  forecasting-system.md ────┘      contradictions)                                │
  (Carey — the yardstick)                                                         │
                                                                                  ▼
                                                            ┌─────────────────────────────────┐
                                                            │  two GO / NO-GO verdicts        │
                                                            │                                 │
                                                            │  agree     → build it, or kill  │
                                                            │              it and take the    │
                                                            │              named fallback     │
                                                            │  disagree  → the disagreement   │
                                                            │              IS the finding —   │
                                                            │              resolve before any │
                                                            │              code is written    │
                                                            └─────────────────────────────────┘
```

```mermaid
%%{init: {'themeVariables': {'fontFamily': 'ui-monospace, SFMono-Regular, Menlo, monospace', 'lineColor': '#8b949e'}}}%%
flowchart TB
  R1(["ChatGPT-deep-research.md"])
  R2(["Claude-deep-research.md"])
  P["phytoplankton-forecasting-system.md<br/>Carey et al. 2025 — the yardstick"]
  X{{"cross-check<br/>gap map + contradictions"}}
  F1["follow-up/chatgpt.md<br/>correct · absorb · rebuild"]
  F2["follow-up/claude.md<br/>quantify · uncertainty · operate"]
  V{{"two GO / NO-GO verdicts<br/>same question, worded identically"}}
  D["build decision"]

  R1 --> X
  R2 --> X
  P --> X
  X --> F1
  X --> F2
  F1 --> V
  F2 --> V
  V -->|"agree"| D
  V -->|"disagree — resolve first"| X

  classDef src fill:#e8f0fe,stroke:#3367d6,color:#111
  classDef out fill:#fdf1e3,stroke:#d67d33,color:#111
  class R1,R2,P src
  class F1,F2,D out
```

Read it as: nothing downstream of the verdict is decided yet, and the loop back into `cross-check`
is live — a split verdict sends work backwards, not forwards. Note what has no arrow into it: no
path runs from a report straight to `build decision`. Neither report on its own authorises code.

> Required: both briefs answer the same verdict question. Optional: running each brief on *both*
> tools for a four-way diff. Prohibited: starting the build on a single report's recommendation —
> the two reports currently recommend different products (see
> [D3](#d3--what-should-we-actually-build)).

## Gap map

Scored against Carey's five challenges plus factual accuracy. **The pattern: ChatGPT's report has
errors and holes; Claude's report is accurate but stops short of buildable.** That is why the briefs
diverge — one is a correction pass, one is a depth pass.

| Gap | ChatGPT report | Claude report | Brief that covers it |
| --- | --- | --- | --- |
| **C1** — forecast skill vs a null model (climatology, persistence) | absent | absent | both |
| **C2** — cyberinfrastructure, product latency, the automated loop | absent | absent | both |
| **C3** — quantified forecast uncertainty | absent | one clause, and it concerns *retrieval*, not forecast, uncertainty ([Claude:102](../Claude-deep-research.md#L102)) | both |
| **C4** — decision inventory: what each actor does differently | business-model table only ([ChatGPT:134-141](../ChatGPT-deep-research.md#L134-L141)) | buyers named, decisions not established | both |
| **C5** — forecaster/manager training | absent | absent | **neither — deliberate non-goal**, see below |
| Satellite viability in a 5–25 km basin | absent; rated *"Feasibility: High"* ([ChatGPT:108](../ChatGPT-deep-research.md#L108)) | covered well but **unquantified** ([Claude:98-102](../Claude-deep-research.md#L98-L102)) | both — *establish* for ChatGPT, *quantify* for Claude |
| Israel NMP in-situ dataset | missed entirely; concluded in-situ data unobtainable | found, described in one line ([Claude:95](../Claude-deep-research.md#L95)) | both — *absorb* for ChatGPT, *specify* for Claude |
| Net-oxygen claim | **wrong** — "half of Earth's oxygen", decline threatens O₂ ([ChatGPT:13](../ChatGPT-deep-research.md#L13), [:17](../ChatGPT-deep-research.md#L17)) | correct, and corrects it ([Claude:49](../Claude-deep-research.md#L49)) | ChatGPT only |
| PACE launch date | **wrong** — "~2022", filed as future data ([ChatGPT:130](../ChatGPT-deep-research.md#L130)) | correct — 2024, listed as available ([Claude:89](../Claude-deep-research.md#L89)) | ChatGPT only |
| Dust as a bloom predictor | **contradicted** — used as a model input feature ([ChatGPT:152](../ChatGPT-deep-research.md#L152)) | Torfstein & Kienast 2018: no daily dust–Chl correlation ([Claude:41](../Claude-deep-research.md#L41)) | ChatGPT only |
| Post-2020 events — 2024 MHW, *Diadema* die-off, AAWDC desalination | **missed all three**; evidence base is effectively pre-2020 | covered ([Claude:16](../Claude-deep-research.md#L16), [:63](../Claude-deep-research.md#L63), [:80](../Claude-deep-research.md#L80)) | ChatGPT only |
| Reference list | **none** — cites "[6]" with no bibliography ([ChatGPT:152](../ChatGPT-deep-research.md#L152)) | inline attribution throughout | ChatGPT only |
| Scope discipline | one product, over-committed | six products across three stages — a menu, not a decision | Claude only |

**C5 (training) is a deliberate non-goal for round two.** It is a real bottleneck for a system that
must outlive its builders, and it is the correct thing to cut from a hackathon-horizon brief. Revisit
it if this becomes a funded deployment rather than a prototype.

## Contradictions both briefs must adjudicate

Three, and they only surfaced because two independent reports exist. Each brief is asked to resolve
them from its own side.

### D1 — Is satellite chlorophyll viable in this basin?

- **ChatGPT:** *"Feasibility: High – plenty of satellite data"* ([ChatGPT:108](../ChatGPT-deep-research.md#L108))
- **Claude:** *"satellite reliability is genuinely poor in this narrow, clear, coastal setting — the single biggest technical risk"* ([Claude:160](../Claude-deep-research.md#L160))

⚠ This one decides whether the project exists. The Gulf is ~5–25 km wide; land adjacency, bottom
reflectance over reef, and near-infrared atmospheric-correction failure all bite. Both briefs demand
the same resolution: a **usable-pixels-per-day and usable-days-per-month table, per sensor**. Neither
report contains a number.

### D2 — Does dust fertilise blooms here?

- **ChatGPT:** dust is a nutrient driver and a **model input feature** ([ChatGPT:7](../ChatGPT-deep-research.md#L7), [:152](../ChatGPT-deep-research.md#L152))
- **Claude:** Torfstein & Kienast (2018) found no daily dust–chlorophyll correlation in the Gulf of Aqaba, 2012–2016; the system is phosphorus- not iron-limited despite ~4× the Sargasso's Fe deposition ([Claude:41](../Claude-deep-research.md#L41))

If Claude is right, a feature in ChatGPT's proposed model is noise.

### D3 — What should we actually build?

- **ChatGPT:** ranks Chl-a forecasting first, explicitly on tractability ([ChatGPT:178](../ChatGPT-deep-research.md#L178))
- **Claude:** never proposes a phytoplankton forecasting product at all — Stage 1 is a reef/water dashboard, Stage 2 is brine-plume and urchin tracking ([Claude:141-151](../Claude-deep-research.md#L141-L151))

**Your second researcher does not recommend the thing you said you plan to build.** Note also that
ChatGPT's own indicator table scores Coral Bleaching Index (DHW) strictly better than chlorophyll on
lead time *and* intervention value ([ChatGPT:93](../ChatGPT-deep-research.md#L93)) — its
recommendation contradicts its own ranking. Both briefs are asked to re-rank on decision value
rather than model tractability.

## How to run these

1. Paste [chatgpt.md](chatgpt.md) into the ChatGPT thread holding its report; same for
   [claude.md](claude.md).
2. Optional, and worth it: run **each** brief on **both** tools. Four outputs, and the disagreements
   are the signal — that is exactly how the three contradictions above were found.
3. Diff the two verdicts before writing any code.

**What a NO-GO buys you.** Both briefs require a named fallback target if chlorophyll forecasting
fails its skill test. A NO-GO that arrives before the build is the cheapest possible outcome — it is
worth more than a hedged GO, and the briefs are written to make hedging awkward.

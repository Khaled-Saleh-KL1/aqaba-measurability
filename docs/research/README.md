# The research this project started from

Two independent deep-research reports were commissioned on Gulf of Aqaba phytoplankton before any
code was written, plus one peer-reviewed paper used as the yardstick. They are kept here because
the project's direction was set by reading them **against each other** rather than averaging them.

**The two round-one reports contradict each other on three points**, and the contradictions only
surfaced because two reports existed:

- **D1 — is satellite chlorophyll viable in this basin?** ChatGPT rates feasibility *"High –
  plenty of satellite data"*; Claude calls satellite reliability *"genuinely poor in this narrow,
  clear, coastal setting — the single biggest technical risk"*. This one decides whether the
  project exists, and neither report contains a number.
- **D2 — does dust fertilise blooms here?** ChatGPT uses dust as a model input feature; Claude
  cites Torfstein & Kienast (2018) finding no daily dust–chlorophyll correlation in this gulf,
  2012–2016. If Claude is right, a feature in ChatGPT's proposed model is noise.
- **D3 — what should we build?** ChatGPT ranks chlorophyll forecasting first, on tractability;
  Claude never proposes a phytoplankton forecasting product at all.

**Round two returned NO-GO**, and that verdict is the hinge of the whole repository.
[`follow-up/Claude-followup.md`](follow-up/Claude-followup.md) states it in its first line: a
skillful, uncertainty-quantified **1–4 week chlorophyll forecast** for the northern Gulf of Aqaba
that beats seasonal climatology *"cannot be built and defended with open data today, and you
should not try"*. Every brief, plan and deliverable written afterwards is written around that
verdict. The team then measured it themselves and found the *reason* everyone had been repeating
was wrong — see [`../record/findings-log.md`](../record/findings-log.md).

| File | What it is | Status |
| --- | --- | --- |
| [ChatGPT-deep-research.md](ChatGPT-deep-research.md) | Round-one report on the basin's biology, drivers, economics and datasets. The follow-up brief documents three verifiable factual errors in it, notes it missed every major post-2020 event and the one publicly downloadable in-situ dataset, and ships no bibliography | historical — superseded by round two |
| [Claude-deep-research.md](Claude-deep-research.md) | Round-one briefing. Its facts held up under cross-checking — the net-oxygen correction, the dust decoupling, its refusal to assert an undocumented Aqaba decline — but it never proposes the product the team was scoping | historical — superseded by round two |
| [follow-up/README.md](follow-up/README.md) | The round-two index: the gap map scoring both reports against Carey et al. 2025, and the three contradictions above | current |
| [follow-up/chatgpt.md](follow-up/chatgpt.md) | The round-two brief sent back to ChatGPT — a correction pass listing its errors, the events it missed and the dataset it overlooked | current |
| [follow-up/claude.md](follow-up/claude.md) | The round-two brief sent back to Claude — a depth pass on forecastability, uncertainty and the operational loop, since its facts held but it proposed no product | current |
| [follow-up/ChatGPT-followup.md](follow-up/ChatGPT-followup.md) | ChatGPT's round-two answer: ecology, dataset inventory, AI feasibility, prioritised targets and business models — still recommending a phytoplankton-anomaly forecast | historical |
| [follow-up/Claude-followup.md](follow-up/Claude-followup.md) | Claude's round-two answer, and the single most consequential document in `docs/`: **NO-GO** on the chlorophyll forecast, with the named fallback | current |
| [phytoplankton-forecasting-system.md](phytoplankton-forecasting-system.md) | Verbatim Markdown conversion of Carey et al. 2025, *Ambio* 54:475–487, CC BY 4.0 — the peer-reviewed lake-forecasting framework this project scores itself against. Its header documents every glyph and hyphen repair made in conversion | current — third-party text |
| [phytoplankton-forecasting-system.pdf](phytoplankton-forecasting-system.pdf) | The original CC BY 4.0 PDF the Markdown was converted from | current — third-party text |

⚠ The two Carey files and the figure they embed are somebody else's work, reproduced under CC BY
4.0. The paper's own Open Access clause excludes third-party material *inside* the article from
that grant, so check before reusing the extracted figure.

**Read these as history, not as instruction.** Where a report's science disagrees with something
this project measured, the measurement wins: canonical values are in
[`../../NUMBERS.md`](../../NUMBERS.md), derivations in [`../../RESULTS.md`](../../RESULTS.md).

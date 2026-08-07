# Pre-registration — does satellite Kd(490) show a declining trend, 2004–2018?

**Registered:** 2026-08-07, **before** any trend, slope or annual mean was computed.
**Status:** NOT RUN at time of writing. Committed **alone**, so the commit timestamp is the proof.

---

## 0. ⚠ THIS IS NOT A RE-RUN OF GATE A3, AND MUST NEVER BE READ AS ONE

Gate A3 failed and **that failure stands and is not being revisited.** It asked whether Kd(490)
can be converted into a Secchi *depth* — an **absolute accuracy** question — and the answer was
no: skill against a Secchi climatology was **−1.43** (clean pixel) and **−2.98** (box), because
±30–40% retrieval uncertainty is comparable to the entire observed 0.023–0.050 m⁻¹ dynamic range.

**This registration asks a different question, with a weaker requirement:**

| | Gate A3 (failed, closed) | This test |
|---|---|---|
| Question | what is the clarity *today*? | is clarity *changing*? |
| Requires | retrieval error small **per observation** | retrieval error **random, not systematic** |
| Why the difference matters | precision cannot be averaged into existence for a single day | random error averages down over many observations; **a real trend does not** |
| n available | 12 same-day Secchi coincidences | **1,751 basin-days / 306 clean-pixel days** |

**There was never enough precision for a per-day conversion. There may be enough n for a trend.**
Those are compatible statements, and §6 registers what a null here does and does not mean.

## 0a. Why it is worth running at all

The **+0.25 m/yr clearing trend** from Gate A1 currently rests **entirely on a hand-read Secchi
disk** with no independent check. Consistent within-era slopes (+0.287 and +0.239 m/yr across the
2011 split) rule out a *step* artefact, but they do not rule out a **gradual observer drift** — a
slow change in who reads the disk, or how, would produce exactly that signature.

**Satellite Kd is the only independent corroboration available.** No other instrument in this
project measures water clarity.

---

## 1. Registered direction

> ### Sign: **NEGATIVE.** If the water is clearing, attenuation must fall.
>
> A positive Kd trend would *contradict* the Secchi record, not merely fail to confirm it, and
> would be the more interesting result.

## 2. Registered magnitude, and what counts as agreement

From Gate A3's already-published output: fitted **C = 0.820** (mean of Secchi × Kd), median
Kd = 0.0307 m⁻¹. Under the primary A3 relation `Zsd = C / Kd`:

```text
   dKd/dt = − (dZsd/dt) · Kd² / C
          = − 0.25 × 0.0307² / 0.820
          = −2.87 × 10⁻⁴ m⁻¹ per year
```

**That is −14.0% of the median Kd across the 15-year record.**

| Outcome | Registered interpretation |
|---|---|
| slope negative **and** within a factor of 3 of −2.87e−04 (i.e. −0.96e−04 to −8.6e−04) | **agreement in sign and rough magnitude** — the clearing trend is independently corroborated |
| slope negative but outside that band | sign agreement only; report the discrepancy, do not claim corroboration of magnitude |
| slope positive and significant | **contradiction** — the twelfth silent failure, and the more valuable result |
| CI spans zero | see §5 — underpowered or absent, decided by the power calculation, not by preference |

## 3. Two samplings — and the primary is registered here

| | clean OpenSea pixel | **basin aggregate (≥5 valid px)** |
|---|---|---|
| valid days | 306 (median 19/yr) | **1,751 (median 117/yr)** |
| detectable slope @80% power | 3.36e−04 | **1.37e−04** |
| expected ÷ detectable | **0.86 — UNDERPOWERED** | **2.09 — adequately powered** |

> ### PRIMARY: the **basin aggregate**. Secondary: the clean pixel.
>
> ⚠ **This deliberately inverts Gate A2/A3's choice, and the reason is the difference between the
> two questions.** A3 needed the clean pixel because land contamination is a direct *bias* on an
> absolute value. A **trend** tolerates a constant contamination offset, because a constant
> differences out of a slope. The basin also carries **5.7× the observations**, and at the clean
> pixel the expected effect is *below* the detection threshold — so a null there would be
> uninformative by construction.
>
> ⚠ **Registered caveat: a constant offset differences out, a *trending* one does not.** Coastal
> development or changing land use could impose its own trend on land-adjacent pixels. **If the
> two samplings disagree in sign, that is evidence the basin trend is contaminated — not evidence
> that a trend exists.** Both are reported whatever they say.

## 4. Method — fixed before running

- Annual means, then **OLS slope on the annual means**, blocked by year by construction.
- **Confidence interval from a year-block bootstrap** (resample whole years with replacement,
  5,000 draws), not from OLS standard errors, which assume independence the data does not have.
- Report n, slope, CI, and the slope as a percentage of median Kd per decade.
- **Era check.** Report within-era slopes either side of the 2011 split **as well as** any step.
  ⚠ **MODIS has been reprocessed across this record. A step at a processing-version boundary is a
  SUSPECTED ARTEFACT, not a finding**, and must be reported as such — the fluorometer break is the
  precedent and it nearly cost this project a headline.

## 5. Power — computed before running, not after

Residual scatter is taken from Gate A3's published sample: daily Kd sd = **0.00897 m⁻¹**.

| sampling | obs/yr | σ of annual mean | SE(slope) | detectable @80% | expected | ratio |
|---|---|---|---|---|---|---|
| clean pixel | 19 | 0.00201 | 1.20e−04 | **3.36e−04** | 2.87e−04 | **0.86** |
| **basin** | 117 | 0.00082 | 4.89e−05 | **1.37e−04** | 2.87e−04 | **2.09** |

> ⚠ **Registered in advance: σ of the annual mean is estimated as σ_daily/√n and this is
> optimistic.** Real interannual variability adds to it, so the true SE will be larger and the
> true power lower than the table states. **The measured residual scatter must be reported, and
> the power recomputed from it**, before any null is interpreted.
>
> ⚠ **A null at the clean pixel is uninformative by construction** (ratio 0.86) and must be
> labelled underpowered, never absent.

## 6. ⚠ Registered: what a null does and does not mean

**A null here does not resurrect Gate A3, and does not contradict it.** The two tests answer
different questions (§0), and neither outcome of this one changes A3's verdict that Kd cannot be
converted to a Secchi depth in this water. Specifically:

- **Trend detected** → the Secchi clearing trend gains independent corroboration. **Gate A3 is
  still failed.** Variable A remains Layer 1 only; what changes is that one Layer 1 *finding* is
  now backed by two instruments instead of one.
- **No trend detected** → report against the §5 power. It does **not** mean the water is not
  clearing, and it does **not** mean the Secchi trend is an artefact. It means the satellite could
  not see it, which given A3 is unsurprising.
- **Trend detected with the wrong sign** → a genuine contradiction between two instruments, and
  the most informative outcome of the three. Investigate before publishing either.

## 7. Definition of done

- [ ] This file committed before the analysis exists
- [ ] Both samplings run to the §3/§4 definitions, unmodified
- [ ] Measured residual scatter reported and power recomputed from it
- [ ] Era check reported, with any processing-boundary step flagged as suspected artefact
- [ ] Result stated against §2's agreement bands and §6's interpretation rules

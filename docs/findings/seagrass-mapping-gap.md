# The seagrass mapping gap on the Jordanian coast

> **Status:** measured, 2026-08-08 · **Audience:** ASEZA, and anyone planning marine monitoring
> for the Aqaba Marine Reserve.
> **Owns:** one finding — what the world's reference benthic product currently says about
> Jordanian seagrass, and what it does not.
> **Does not own:** anything we built. See [RESULTS.md §2.25](../../RESULTS.md) for Variable F.
> **Reproduce:** `python -m aqaba_chl.benthic.gate_f1`

---

## 1. The finding, in one line

**The Allen Coral Atlas maps two seagrass polygons totalling 800 m² across the entire Jordanian
coast — against the one ecosystem UNESCO's conservation-status assessment rated *Fair*.**

⚠ **This is a statement about what exists, not about what we produced.** We did not map seagrass,
cannot map seagrass, and have no field data with which to try. The finding is that the global
reference product is close to silent here, and that this silence is undocumented at the point of
use.

---

## 2. The numbers

Measured over the Jordanian coast AOI `(34.90, 29.355, 35.14, 29.545)`, from the Atlas's own
anonymous WFS, with every area computed twice — the Atlas's `area_sqkm` attribute against our
rasterisation onto a 10 m UTM grid.

| Benthic class | polygons | area, km² | share of mapped benthic |
|---|---|---|---|
| Coral/Algae | 189 | 1.7924 | 80.5% |
| Rock | 295 | 0.4020 | 18.1% |
| Sand | 25 | 0.0281 | 1.3% |
| Rubble | 22 | 0.0020 | 0.1% |
| **Seagrass** | **2** | **0.0008** | **0.04%** |
| **total** | **533** | **2.2253** | |

**Seagrass is 0.04% of the mapped benthic area, on 2 polygons, over 27 km of coastline.**

Inside the gazetted Aqaba Marine Reserve marine band (2.713 km²), seagrass is **0.0005 km² —
500 m², 0.02% of the property.**

```mermaid
pie showData
    title Allen Coral Atlas benthic classes, Jordanian coast (km²)
    "Coral/Algae" : 1.7924
    "Rock" : 0.4020
    "Sand" : 0.0281
    "Rubble" : 0.0020
    "Seagrass" : 0.0008
```

---

## 3. Why this is a gap and not a measurement

**Three independent reasons to read 800 m² as under-representation rather than as absence.**

### 3.1 The Atlas says so itself

The Atlas's benthic product includes seagrass **only where it forms part of a coral reef
complex**. Standalone seagrass beds — the kind that grow on sandy substrate away from reef — are
outside what that product is built to find. The Atlas's *separate* global seagrass release, from
Sentinel-2 at 10 m for 2019–2020 and 2023–2024, exists precisely because the reef-habitat product
does not cover them.

⚠ **That separate seagrass layer is not served on the anonymous endpoint.** The public GeoServer
publishes exactly two layers, `benthic_data_verbose` and `geomorphic_data_verbose`. So the
product most likely to close this gap is the one a free user cannot reach — a data-access limit,
not a scientific one, and resolvable with an Atlas account or an Earth Engine project.

### 3.2 The reef-habitat product stops at ~10 m depth

The Atlas maps benthic composition to about 10 m and geomorphic zonation to about 15 m. Seagrass
in the Gulf of Aqaba is documented growing deeper than the coral it is classified alongside. Any
bed below the product's depth cut is absent by construction.

### 3.3 The field record disagrees with 800 m²

Jordan has an active seagrass programme. The **UNDP / ASEZA seagrass assessment under the Global
Fund for Coral Reefs** surveyed the *"majority of seagrass-dominated coastal areas"* on the
Jordanian coast — a phrase that is incompatible with 800 m² of national extent. Published
ecological work on Jordanian seagrass communities long predates the Atlas.

**When a global product and a national field programme disagree by orders of magnitude, the
global product is the one being tested.** That is the whole premise of local validation.

---

## 4. Why it matters now

```mermaid
flowchart TB
    U["UNESCO conservation-status assessment"] --> G["Coral reefs: Good"]
    U --> G2["Terrestrial ecosystems: Good"]
    U --> G3["Open-sea ecosystems: Good"]
    U --> F["Seagrasses: FAIR<br/>the only class below Good"]
    F --> Q{"What does the global<br/>reference product say?"}
    Q --> A["Allen Coral Atlas:<br/>2 polygons, 800 m²<br/>0.04% of mapped benthic"]
    A --> R["The ecosystem with the worst<br/>rating is the one with the<br/>least satellite coverage"]
    style F fill:#fde68a,stroke:#b45309,color:#000
    style A fill:#fecaca,stroke:#b91c1c,color:#000
    style R fill:#e0e7ff,stroke:#4338ca,color:#000
```

The ecosystem carrying the property's only sub-Good rating is the one the world's reference
benthic map represents least. **Anyone using the Atlas as a baseline for Jordanian seagrass would
conclude there is almost none, and would be wrong.**

---

## 5. What we can and cannot say

| | |
|---|---|
| ✅ | The Atlas maps **2 seagrass polygons, 800 m²**, on the Jordanian coast — a count, reproducible from a command |
| ✅ | That is **0.04%** of its mapped benthic area here, and **0.02%** of the gazetted Reserve |
| ✅ | The Atlas's own documented scope explains why: reef-associated only, ~10 m depth limit |
| ✅ | A separate Atlas seagrass product exists for 2019–2020 and 2023–2024 and is **not reachable free** |
| ❌ | **How much seagrass Jordan actually has.** We have no field data and did not measure it |
| ❌ | Whether it is increasing or declining. Variable F's Gate F3 failed at 0.94×, so our own change detection cannot resolve **any** benthic class, seagrass included |
| ❌ | That the Atlas is *wrong*. It is being used outside its documented scope, which is a different criticism and a fairer one |

---

## 6. The recommendation

**For ASEZA, in priority order:**

1. **Do not use the Allen Coral Atlas reef-habitat product as a seagrass baseline.** It is not
   built for standalone beds and reports 800 m² nationally. Use it for coral and geomorphic
   zonation, which is what it is for and where it is strong.
2. **Obtain the Atlas's dedicated seagrass layers** (2019–2020 and 2023–2024, Sentinel-2, 10 m).
   Free, but behind an account. Two epochs eight years apart is the closest thing to a national
   seagrass change record that exists without new fieldwork.
3. **The UNDP/ASEZA field assessment is the authoritative national record.** Publishing its extent
   as a polygon layer would let every future satellite product be validated against it — including
   the Atlas's, and including anyone repeating our Variable F.
4. ⚠ **Do not expect a 10 m satellite to resolve seagrass change here.** Gate F3 measured the
   year-to-year noise floor at **0.94×** the reef-band signal: benthic change of any class is
   below the detection limit in this water. **Field survey is the instrument for condition.**

---

## 7. Provenance

| Claim | Source |
|---|---|
| 2 polygons, 800 m², class areas | `python -m aqaba_chl.benthic.gate_f1` — Atlas WFS, `allencoralatlas.org/geoserver/ows` |
| Reserve-scoped 500 m² | same, masked by the gazetted marine band (`aqaba_chl/benthic/reserve.py`) |
| Reef-associated-only scope, ~10 m / ~15 m depth limits, separate seagrass epochs | [allencoralatlas.org/methods](https://allencoralatlas.org/methods/), read 2026-08-08 |
| Seagrasses rated *Fair* | UNESCO conservation-status assessment, via `docs/briefs/benthic-change-brief.md` §1 |
| UNDP/ASEZA seagrass assessment | Global Fund for Coral Reefs / REEF+ programme reporting |
| Detection limit 0.94× | `python -m aqaba_chl.benthic.gate_f3` |

⚠ **The Atlas carries no date or version field of its own** — `DescribeFeatureType` returns
`class_name`, `geom`, `area_sqkm` and nothing else. Every date above is quoted from the Atlas's
documentation, not read from the data.

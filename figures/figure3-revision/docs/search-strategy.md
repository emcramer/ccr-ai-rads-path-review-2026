# Search strategy (Figure 3 revision)

> **Panel letters.** This document predates the final panel order. "Panel C" here is the
> modality-combination panel (now A, with the digital-twin panel B), and "Panel D" is papers
> per year (now C, with the article-type panel D).

**Retrieval date 2026-11-24. Publication window 2015-01-01 to 2026-09-01** (`pdat`). The window
is identical to the submitted figure, so every difference from v1 comes from the search and
the criteria, not from elapsed time. The queries are in [`config/search.yaml`](../config/search.yaml) (v1).

## Why the v1 search was not enough

The v1 corpus was one query: AI METHOD ∧ radiology/pathology DOMAIN ∧ CANCER (`../trends-figure/config/corpus.yaml`). A
recall check against hand-picked anchor papers found three distinct failure modes:

| Paper | Why v1 missed it |
|---|---|
| CONCH, Lu 2024 (38504017); PathChat (38866050) | The abstract never names cancer, and the paper has no Neoplasms MeSH, so it fails CANCER. |
| Ahmadian 2022 vertebroplasty twin (35347880) | No imaging or pathology term and no imaging MeSH, so it fails DOMAIN. |
| Wu 2025 (40195521), Chaudhuri 2023 (37886348), TumorTwin 2026 (42116079) | Mechanistic twins with no AI-method term fail METHOD. |
| Patel 2025 (40857110), Hormuth 2025 (40716653) | Patient-specific biology-based models that use neither AI nor twin vocabulary. |

## Arms

The corpus is the union of four arms, deduplicated by PMID. Each record keeps the list of arms
that returned it.

| Arm | Query (blocks defined in `search.yaml`) | Records (probe) | Feeds |
|---|---|---|---|
| `core` | METHOD ∧ DOMAIN ∧ CANCER, the submitted query unchanged | 45,463 | C, D |
| `theme_no_cancer` | FM / agent / virtual-staining vocabulary ∧ radiology-or-pathology scope, **without** CANCER, excluding `core` | 4,730 | C only; cancer relevance (G2) checked in triage |
| `twin` | Twin vocabulary ∧ CANCER, with no METHOD or DOMAIN requirement | 400 | C, D |
| `patient_model` | Patient-specific mathematical, mechanistic or computational model ∧ DOMAIN ∧ CANCER, excluding `twin` | 360 | C only (Route B candidates) |

`theme_no_cancer` is kept out of Panel D. Panel D counts attention by term matching, and
admitting about 4,700 records without a cancer term would require a cancer screen of each one
just to count them. `patient_model` is kept out of Panel D because Panel D measures attention to the
digital-twin *vocabulary*, which those papers do not use.

## Recall anchors

All 17 anchors are retrieved by the union of arms (probe of 2026-11-24). This is enforced
by `tests/test_search_and_criteria.py::test_all_recall_anchors_retrieved`.

| Theme | Anchors | Arms that retrieve them |
|---|---|---|
| Foundation models | CONCH, UNI, PathChat | theme_no_cancer, core, theme_no_cancer |
| Multimodal integration | Boehm 2022, Chen 2022 | core |
| Digital twins | Ahmadian 2022, Wu 2025, Chang 2025, Patel 2025, Stowers 2025, Hormuth 2025, Chaudhuri 2023, TumorTwin 2026 | twin ×4, core+twin, patient_model ×2, core+patient_model |
| Clinical evidence | MASAI (Lång 2023), Ataraxis (41975736) | core |
| Virtual staining | ST-Net (He 2020) | core |
| Agentic AI | Ferber 2025 | core |

## Known limits (for the methods section)

1. **PubMed only.** Computer-science venues (MICCAI, NeurIPS, arXiv) are largely unindexed, so
   foundation-model and agent work published only there is out of scope.
2. **MeSH lag.** About 40% of 2026 records are not yet MEDLINE-indexed. Every block keeps `[tiab]`
   terms so recent years are not undercounted.
3. **Anchor recall is not population recall.** The anchors were chosen to expose failure modes.
   Population recall would need a sample of records that no arm retrieved; it is not reported here.
4. **No AI-method term in `twin` and `patient_model`.** These arms admit purely mechanistic models.
   That is deliberate, because the manuscript's digital-twin definition allows mechanistic, data-driven or
   hybrid computation.

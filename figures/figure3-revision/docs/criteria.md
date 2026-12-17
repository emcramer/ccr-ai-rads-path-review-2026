# Figure 3 v2: inclusion criteria by theme

> **Panel letters.** This document predates the final panel order. "Panel C" here is the
> modality-combination panel (now A, with the digital-twin panel B), and "Panel D" is papers
> per year (now C, with the article-type panel D).

**Status: APPROVED v1.5 (2026-12-16). All decisions in section 9 are resolved by the author.**
v1.5 adds D-12 (digital twins must also call their own model a digital twin). v1.4 adds D-11 (digital twins must meet all four National Academies elements). v1.3 adds D-10 (digital twins demonstrated on simulated patients count). v1.2 reverses D-2 (imaging plus structured clinical variables is no longer multimodal) and renames the clinical row to "Other structured clinical data". v1.1 adds D-8 (modality groups) and D-9 (virtual staining outputs), and records that the
manuscript now covers the LDT route (section 6).
Machine-readable twin: [`config/criteria.yaml`](../config/criteria.yaml). The two files must
agree; the YAML carries the IDs the grading agents report against.

## 1. What the criteria are for

Figure 3 has two literature panels, and they ask different questions.

| Panel | Question | Population | How papers are labeled |
|---|---|---|---|
| **C** | What data does primary research in each theme actually **use**? | Primary research only | Graded per paper against the characteristics below |
| **D** | How much **attention** does each theme receive? | All article types | Term matching (regex), as in the submitted figure |

The characteristics below are written for **Panel C**. A paper enters a Panel C block only if
it meets **all** shared requirements (§2) and **all** required characteristics of that theme.
Supporting characteristics are recorded, but they never admit a paper on their own. Panel D
keeps lexical matching because "attention" includes reviews and passing mentions by design.

This answers Reviewer 1 (R1.3), who said the labels capture modalities *mentioned* rather than *used*.
It also answers Reviewer 2 (R2.1), who asked for explicit selection criteria.

## 2. Shared requirements (every theme)

| ID | Requirement | Fails when… |
|---|---|---|
| **G1 Primary research** | The paper reports its own data, model, experiment or system, with analysis of real data. | Review, systematic review, meta-analysis, perspective, editorial, letter, a protocol with no results, or a framework proposal with no patient-level analysis (Q-2). These count toward Panel D only. |
| **G2 Cancer** | Oncology is a substantive subject: cancer patients, tumors, cancer tissue, or cancer screening/treatment. | Cancer appears only as one example among many diseases, or only in the Background. |
| **G3 Radiology or pathology data** | At least one radiology or pathology modality is **used** (see G4). | The work is EHR-only, omics-only, or a text exam with no imaging, slides or reports. |
| **G4 Modality used, not mentioned** | A modality counts when the paper's own model or analysis **consumes it as data**, in either of two ways. (a) It is an **input**. (b) It is a **paired data modality used as a training signal**: an alignment partner in contrastive learning (for example, slides paired with reports or captions) or a generation target (an IHC image, a spatial-transcriptomics map). **Scalar or categorical labels are not modalities**: survival, stage, mutation or HER2 status, a segmentation mask. Datasets that are cited, compared against, or named only in Background or Discussion do not count. | This is the rule the reviewer's "H&E+IHC+ST+MRI+CT" digital-twin combination violated. Clause (b) follows D-7. |

**Modality groups (D-8).** Each used modality is assigned to one Panel C row, and each row to a group:

| Group | What belongs here | Rows |
|---|---|---|
| **Pathology** | Anything performed on a tissue or cytology sample that is **spatially resolved**: stained slides and spatial omics. | H&E histology, IHC, spatial proteomics (multiplex immunofluorescence, imaging mass cytometry), spatial transcriptomics, spatial metabolomics (e.g., MALDI imaging), pathology report |
| **Radiology** | In vivo imaging and its reports. | MRI, CT, PET, ultrasound, mammography, radiography, radiology report |
| **Molecular** | **Bulk** assays of tissue or blood with no spatial resolution. | DNA or RNA sequencing, bulk proteomic or metabolomic profiling, circulating tumor DNA |
| **Other structured clinical data** | Structured clinical variables other than radiology and pathology reports, which have their own rows. Includes **routine laboratory values** such as a blood metabolic panel (D-2). | Demographics, stage, labs, vital signs |

Where the characteristics are judged: title, abstract Objective/Methods/Results, and the full-text
**Methods** section when the abstract cannot settle a call. Discussion sections are never used
as evidence of use.

## 3. Foundation models (`foundation_models`)

**Definition.** The paper develops, adapts or evaluates a **foundation model**: a model
pretrained on large, broad data with a task-agnostic objective (self-supervised,
image–text contrastive or generative pretraining), and intended to transfer to many
downstream tasks.

| ID | Required | Notes |
|---|---|---|
| FM-R1 | The central model was pretrained at scale with a task-agnostic objective, either by the authors or as an off-the-shelf FM (UNI, CONCH, Virchow, Prov-GigaPath, CT-FM, Merlin, MedSAM, GPT-4/4o, Gemini, LLaMA, etc.). | ImageNet-supervised CNNs and ViTs do **not** qualify. |
| FM-R2 | The paper **develops, adapts, or evaluates** that FM: pretraining, fine-tuning, linear probing, prompting or zero-shot use on the paper's own tasks. | Benchmarking an FM against task-specific models qualifies. |

| ID | Supporting (recorded) |
|---|---|
| FM-S1 | Evaluated on several downstream tasks, or zero-/few-shot. |
| FM-S2 | Vision–language or multimodal pretraining. |
| FM-S3 | Pretraining-scale is reported (images, slides, tokens). |

**Excluded:**
- ImageNet transfer learning fine-tuned for one task.
- Self-supervised pretraining on a small in-house set for one task.
- An FM named only as future work.
- LLM studies with no radiology or pathology data (fails G3).

**Anchors.**
- ✓ CONCH, Lu 2024 *Nat Med* (PMID 38504017). Missing from the current corpus.
- ✓ UNI, Chen 2024 *Nat Med* (38504018).
- ✗ Thyroid ultrasound transfer-learning classifier (41750702).
- ✗ Hybrid CNN for breast MRI (42163216).
- ? GPT-4o deciding follow-up exams from radiology reports (41991937). This depends on **D-3**.

## 4. Multimodal integration (`multimodal_integration`)

**Definition.** The paper's own model **uses two or more distinct data modalities, measured on the same patients or samples**. It does so in one of two ways:
- by **fusing them as inputs** (early, intermediate or late fusion);
- by **learning a mapping between them**: contrastive alignment, or generating one modality from another, as in virtual staining.

This matches the manuscript's framing of contrastive alignment and cross-modal generation as multi-modal methods (§3.3–3.4).

| ID | Required | Notes |
|---|---|---|
| MM-R1 | At least two **different Panel C rows** are used, as defined by G4. PET + CT counts (D-1). **Other structured clinical data does not count toward the two** (D-2, reversed 2026-12-03): CT + age/stage/labs is not multimodal. When a paper qualifies on two other rows, its clinical variables are still recorded and shown as a used modality. | Sequences or phases within one row never count. |
| MM-R2 | The modalities are **jointly modeled**, either fused for a shared prediction or linked through alignment or generation. | Two separate single-modality models compared side by side do not count. Predicting a scalar label from one modality (EGFR status from CT) does not count. |

| ID | Supporting (recorded) |
|---|---|
| MM-S1 | Fusion stage (early, intermediate or late). |
| MM-S2 | An ablation shows that each modality adds value. |
| MM-S3 | Missing-modality handling. |

**Excluded:**
- Multiparametric or multi-sequence MRI.
- Multi-phase CT.
- "Multimodal therapy".
- Model-internal "feature fusion" within one modality.
- Combinations of clinical variables only.
- One imaging or pathology modality plus structured clinical variables (the radiomics + clinical nomogram), per D-2.
- Scalar-label prediction from a single modality.

**Anchors.**
- ✓ Boehm 2022 *Nat Cancer* (35764743): CT + H&E + genomics + clinical data, fused.
- ✓ Chen 2022 *Cancer Cell* (35944502): WSI + genomics, fused.
- ✓ ST-Net, He 2020 (32572199): H&E → spatial transcriptomics, by generation.
- ✓ CONCH (38504017): histology images aligned with text captions, by contrastive learning.
- ✗ Ultrasound radiomics + clinical nomogram (41702357): imaging + structured clinical variables only (D-2).
- ✗ Multiparametric MRI radiomics (41684966).

**Note for the response letter.** R1.3 objected that the multimodal block is "dominated by imaging plus clinical variables", which the review text does not treat as multimodal integration. D-2 now excludes those papers, so the panel matches the text.

## 5. Digital twins (`digital_twins`)

**Definition (Panel C), v1.5.** After passing G1–G4, a paper qualifies **only if it calls its own model a digital twin (Route A) and demonstrates all four National Academies elements** (DT-B1 to DT-B4; decisions D-11, 2026-12-04, and D-12, 2026-12-16). Calling the work a digital twin is required but not sufficient. Models that meet all four elements without the term are not counted, so the count is a lower bound. Static models that render scans or replicate morphology, with no prediction and no updating, are excluded. DT-B2 is met when the model assimilates at least one measurement acquired after initialization. The either-route rule below is kept for the record; it is superseded. *Superseded text:* a paper qualifies by **either route** (D-4). The route is recorded, so the figure can report both the total and the stricter NASEM-route subset.

**Route A: self-identified.** The paper presents **its own contribution** as a digital twin, in the title, objective or methods. A twin named in the Background, Discussion or future work does not count.

| ID | Route A required |
|---|---|
| DT-A1 | The paper's own model, system or framework is called a digital twin (or "virtual twin", or "patient twin"). |
| DT-A2 | The twin represents a **patient, or that patient's organ or tumor**. Twins of clinicians or devices fail (Q-1). |

**Route B: meets the NASEM definition.** The National Academies (2024, *Foundational Research Gaps and Future Directions for Digital Twins*, Summary, "Definition of a digital twin") defines a digital twin as a set of virtual information constructs with four properties:
- it mimics the structure, context and behavior of a system;
- it "is dynamically updated with data from its physical twin";
- it "has a predictive capability";
- it "informs decisions that realize value".

The report adds that "the bidirectional interaction between the virtual and the physical is central to the digital twin." That interaction can be automatic or have humans in the loop.

| ID | Route B required (NASEM element) |
|---|---|
| DT-B1 | A **patient-specific** virtual representation (the patient, organ or tumor), initialized from that patient's data with at least one radiology or pathology modality. |
| DT-B2 | **Dynamically updated** with new measurements from that patient (re-calibration at a later time point counts). |
| DT-B3 | **Predictive**: it simulates beyond the available data (a future state, a trajectory, or a treatment effect). |
| DT-B4 | **Informs a decision**: its outputs are tied to a defined clinical choice (dose, regimen, schedule, procedure), which closes the virtual-to-physical loop. |

| ID | Recorded for both routes |
|---|---|
| DT-S1 | Quantifies uncertainty (NASEM VVUQ, outside the definition). |
| DT-S2 | Mechanistic, data-driven or hybrid computation. |
| DT-S3 | Data basis: real patient data, simulated patients, or both (D-10). |
| DT-S4 | Which route(s) the paper qualifies by: A, B, or both. |

**Simulated patients (D-10).** A twin framework that is implemented and run end to end on simulated (in silico, synthetic) patients passes G1, and the simulated radiology or pathology measurement it consumes passes G3. Each National Academies element, including updating (DT-B2), can be demonstrated on simulated data. The reason: the rule tests whether the framework's core components are demonstrated, and a missing longitudinal data set is a limit of the available data, not of the framework. DT-S3 records the data basis so the manuscript can report how many twins were demonstrated only on simulated patients. A proposal with no implementation still fails (Q-2).

**Excluded under both routes:**
- Closing-sentence or future-work mentions.
- Term collisions.
- Authors who disclaim the twin sense (42172162).
- A Route B candidate with no updating or no decision link. A static patient-specific simulation never named a twin fails both routes.

**What Route A admits.** These papers were classified in the round-1 review (`papers/digital-twins-r1/`). Route A admits three papers the round-1 review judged weak:
- a segmentation pipeline called a twin (34305523);
- a risk score proposed as a twin framework (41909290), if it passes G1;
- a static 3D kidney "geometric digital twin" used for registration (40676342).

DT-S3 and DT-S4 record this, so they can be shown or dropped in a strict subset.

**Anchors.**
- ✓ Ahmadian 2022 *Int J Numer Method Biomed Eng* (35347880): Route A. A CT-based vertebra with a lytic metastasis, simulating vertebroplasty. Missing from the corpus.
- ✓ Wu 2025 *npj Digit Med* (40195521): Route A, likely also Route B. An MRI-calibrated breast twin that optimizes neoadjuvant therapy; cited by R1. Missing from the corpus.
- ✓ Chang 2025 *Phys Med Biol* (39761649): Routes A and B. Adaptive proton therapy updated with daily CBCT.
- ✗ Kidney CT ViT classifier (35794172): the twin appears only as future work.
- ✗ "Digital Twin-Inspired" breast cancer framework whose authors disclaim the twin sense (42172162).
- ✗ AI as a "digital twin of pathologists" (38438436): it fails DT-A2 (Q-1).
- ✗ Pilli Kai Score (41909290): a framework proposal with no patient-level analysis, so it fails G1 (Q-2).
- ? Stowers 2025 *Radiol Artif Intell* (39503605): Route B only. It never says "twin"; grading decides whether it updates and informs a decision.

## 6. Clinical evidence and authorization (`clinical_fda`; display label changes)

**Definition.** The paper evaluates an AI system for radiology or pathology in cancer at a
level of **clinical evidence beyond retrospective development**, or reports its regulatory
authorization or clinical deployment. The tiers adapt the evidence coding of Litt et al.
(*J Cancer Policy* 2026; PMID 42025919), which separates clinical testing, clinician-in-the-loop testing and prospective testing.
Tier 6 adds the deployment routes that Litt's FDA-only scope omits.

| Tier | Evidence | Example signals |
|---|---|---|
| T1 | Retrospective testing on patient data, single source | Internal test split, cross-validation |
| T2 | External validation on independent data | Another institution, a public cohort, multicenter |
| T3 | **Clinician-in-the-loop** | Reader study comparing clinicians with and without the AI |
| T4 | **Prospective** evaluation | Silent-mode or interventional deployment, consecutive patients |
| T5 | **Randomized** trial | AI arm versus standard-of-care arm |
| T6 | **Authorization or deployment** | FDA 510(k)/De Novo/PMA, CE-IVDR/MDR, NMPA/PMDA/MHRA, or **offered clinically as a laboratory-developed test (LDT) under CLIA/CAP**, or reimbursement |

| ID | Required |
|---|---|
| CE-R1 | The paper's own AI system (or a named commercial one) is evaluated or reported at **tier ≥ the threshold set by D-5**. |
| CE-R2 | The evaluation uses the system's actual output on patients. Regulatory *commentary* is a review (G1). |

| ID | Recorded |
|---|---|
| CE-S1 | Highest tier reached. |
| CE-S2 | Device or product name. |
| CE-S3 | Regulatory pathway or LDT status. |
| CE-S4 | Clinical task category (screening, diagnosis, triage, treatment planning), following Litt's CAD taxonomy. |

**The LDT route.** Much pathology AI reaches US patients as an LDT run in a CLIA-certified
laboratory without FDA review. FDA's 2024 LDT rule was vacated in 2025, so no registry lists
these products. Panels A and B therefore cannot count them. As of 2026-12-01 the manuscript says
so in three places: section 5 of the text (citing Aggarwal et al., *Nat Rev Clin Oncol* 2025), a
glossary entry, and the Figure 3 legend for Panels A–B. In Panel C, a paper reporting clinical
availability as an LDT reaches T6.

**Excluded:**
- Drug or radiotracer approvals.
- "FDA" mentioned in the Discussion.
- Retrospective development without external validation (T1, under any D-5 setting).

**Anchors.**
- ✓ Lång 2023 *Lancet Oncol*, the MASAI RCT (37541274): T5. It is in the corpus but **not labeled** by the current theme, which is the narrowness R1 described.
- ✓ Ataraxis Breast RISK analytical validation (41975736). The test was validated in CLIA-certified laboratories, with a bridging study comparing the CLIA version against the earlier clinical-validation version. This is a T6 candidate via the LDT route. Confirm that the test is offered clinically.
- ✓ AI for endosonographers detecting solid pancreatic tumors (42617651): a randomized tandem reader study on 38 curated videos, so T3.
- ✗ Single-center retrospective MRI classifier (42163216): T1.

## 7. Virtual staining (`virtual_staining`; Panel D only)

**Definition (D-9).** The model converts a routine H&E slide, or a label-free image of unstained
tissue (D-6), into a **spatially resolved** image of another modality: a stain (virtual IHC,
multiplex immunofluorescence (mIF)) or a spatial omics map (spatial proteomics, spatial
transcriptomics, spatial metabolomics).

| ID | Required |
|---|---|
| VS-R1 | The output is an **image or spatial map** of a stain or a spatial omics channel (proteomic, transcriptomic or metabolomic). |
| VS-R2 | The input is H&E, or a label-free image of unstained tissue (**D-6**: molecular outputs only, not virtual H&E). |

**Excluded:**
- Predicting a slide-level status or score (HER2, PD-L1, Ki-67) with no spatial map.
- Stain normalization or color transfer.

**Anchors.**
- ✓ ST-Net, He 2020 *Nat Biomed Eng* (32572199). In the corpus but **missed** by the current theme.
- ✓ Fischer 2026 *J Pathol* (41188199).
- ✗ HER2-low prediction from H&E (42989275).
- ✗ Ki-67/ER/PR/HER2 status from H&E (40143808).

## 8. Agentic AI (`agentic_ai`; Panel D only)

**Definition.** The paper builds or evaluates an **AI agent**: a language- or vision-language-model
system that plans multi-step work and **invokes tools** (other models, retrieval, code, databases)
or takes actions, with limited human direction.

| ID | Required |
|---|---|
| AG-R1 | Planning or decomposition across multiple steps. |
| AG-R2 | Tool invocation or action-taking by the model. |

**Excluded:**
- Single-turn chat.
- Chain-of-thought prompting.
- Single-step retrieval-augmented generation.
- Classical reinforcement-learning "agents".
- "Agent" meaning a drug or contrast agent.
- Agent-based simulation.

**Anchors.**
- ✓ Ferber 2025 *Nat Cancer* (40481323): a GPT-4 agent calling vision, retrieval and calculator tools.
- ✗ LLM FIGO staging with chain-of-thought (41644326).

## 9. Decisions

### Resolved by the author (2026-11-24)

| # | Question | Ruling |
|---|---|---|
| **D-1** | Do PET + CT and other different rows within one group count as multimodal? | **Yes.** Sequences or phases within one row do not. |
| **D-2** | How do structured clinical variables count? | **Reversed 2026-12-03.** They do **not** count toward the two modalities, because the review text does not treat imaging + clinical variables as multimodal integration. They are still recorded when used. The row is labeled "Other structured clinical data". (The 2026-11-24 ruling counted them as one modality.) |
| **D-3** | Are general LLMs applied to radiology or pathology reports foundation-model papers? | **Yes.** |
| **D-4** | How does a digital twin qualify? | Either the paper **calls its contribution a digital twin** (Route A) or it **meets the NASEM definition** (Route B). The vocabulary is ideal but not required. |
| **D-5** | What is the clinical-evidence threshold? | **T3 or higher.** T2 is recorded. |
| **D-6** | Does virtual staining from label-free images count? | **Yes** for molecular outputs; **no** for virtual H&E. |
| **D-7** | Does cross-modal learning (contrastive alignment, virtual staining) count as multimodal integration? | **Yes.** This is consistent with the manuscript (§3.3–3.4). A paired modality used as an alignment partner or generation target counts as *used* (G4b); scalar labels do not. The author asked whether I agree, and I do. The author may still overrule. |

### Resolved by the author (2026-12-01)

| # | Question | Ruling |
|---|---|---|
| **D-8** | Which group do spatial omics and laboratory values belong to? | Anything **spatially resolved on a tissue sample** is **pathology**, including spatial proteomics, spatial transcriptomics and spatial metabolomics. **Molecular** means bulk assays of tissue or blood (RNA sequencing and similar). **Routine blood labs**, such as a metabolic panel, stay **clinical** (D-2). |
| **D-9** | What does virtual staining cover? | Converting H&E into **any other spatially resolved modality**: IHC or mIF stains, or spatial proteomic, transcriptomic or metabolomic maps. **D-6 stands**, so label-free input still counts for molecular outputs. |

| **D-10** | Does a digital twin demonstrated only on simulated patients count? | **Yes** (2026-12-03). An implemented framework run on simulated patients passes G1 and G3, and the National Academies elements may be shown on simulated data. The data basis is recorded (DT-S3). A proposal with no implementation still fails (Q-2). |

| **D-11** | Is calling the work a digital twin enough? | **No** (2026-12-04). Only papers that demonstrate all four National Academies elements are included. Supersedes the either-route rule of D-4. |
| **D-12** | Must the paper also call its own model a digital twin? | **Yes** (2026-12-16). Only Route A papers that meet all four elements are counted. A paper that meets the elements without the term (Le 2016, 28113925) was previously counted; it is now excluded, because no systematic search was made for such papers and a single exception made the set hand-picked. The count is a lower bound. |

### Resolved follow-ups (2026-11-24)

| # | Question | Ruling |
|---|---|---|
| **Q-1** | Must a Route A twin represent a patient, organ or tumor? | **Yes.** Clinician and device twins are excluded. |
| **Q-2** | Does a framework proposal with no patient-level analysis count as primary research? | **No.** It counts in Panel D only. |
| **Q-3** | Re-measure Tier 0 under D-2 and D-7 before grading? | **Yes.** |

## 10. Recall findings so far (they motivate the new search)

| Paper | Role | Current corpus |
|---|---|---|
| CONCH (38504017) | FM anchor | **Missing**: no cancer term and no Neoplasms MeSH |
| Ahmadian 2022 (35347880) | DT anchor | **Missing**: no imaging or pathology term or MeSH |
| Wu 2025 (40195521) | DT, cited by R1 | **Missing** |
| Christenson 2024/2025 (40303598, 40410237) | DT-adjacent | **Missing** |
| MASAI (37541274) | Clinical evidence | In the corpus, not labeled |
| ST-Net (32572199) | Virtual staining | In the corpus, labeled MMI only |

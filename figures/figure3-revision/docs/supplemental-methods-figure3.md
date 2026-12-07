# Supplemental Methods: Figure 3

Draft for author review. Items marked **[CONFIRM]** describe steps that need an author's
check before submission.

## 1. Data sources

**Publications.** PubMed was searched on 24 November 2026 for records published from
1 January 2015 to 1 September 2026. Four queries were run and their results combined,
with duplicates removed by PubMed identifier (50,815 records):

1. an artificial intelligence method term, a radiology or pathology term, and a cancer term
   (45,463 records);
2. foundation model, agent, or virtual staining terms with a radiology or pathology term
   and no cancer term (4,730 additional records);
3. digital twin terms with a cancer term (400 records);
4. patient-specific mathematical, mechanistic, or computational model terms with a
   radiology or pathology term and a cancer term (360 additional records).

Queries 2 and 4 were added because the first query missed known papers that do not name
cancer in the abstract or do not use artificial intelligence vocabulary. Records from
queries 2 and 4 were used only for panels A and B. The full query text is in
`config/search.yaml`.

**Devices.** The FDA list of Artificial Intelligence-Enabled Medical Devices was downloaded
on 30 March 2026 (1,524 devices). The FDA product code of each device was matched to its
device type name and regulation number through the openFDA device classification endpoint.

## 2. Terminology used in the figure

**Themes.** Six themes follow the section structure of the review: foundation models,
multi-modal integration, digital twins, clinical evidence and authorization, virtual
staining, and agentic systems. The clinical theme was named "clinical evidence /
authorization" because it covers reader studies, prospective evaluations, randomized
trials, and regulatory authorization or use as a laboratory-developed test, and is not
limited to FDA approval.

**Modalities (panel A rows).** Rows are the data types discussed in the review, in three
groups. Pathology rows are data resolved in space on a tissue sample (H&E histology,
immunohistochemistry, spatial proteomics, spatial transcriptomics) and the pathology
report. Radiology rows are MRI, CT, PET, ultrasound, mammography, radiography, and the
radiology report. "Molecular (bulk)" is any sequencing or omics assay of tissue or blood
that is not resolved in space. "Other structured clinical data" is demographics, stage,
routine laboratory values, and vital signs; it is named "other" because radiology and
pathology reports have their own rows.

**Modality used.** A modality was counted for a paper only when the paper's own model
takes it as an input, or uses it as a paired training signal (for example the
immunohistochemistry image that a virtual staining model is trained to generate). Outcome
labels such as survival, stage, or mutation status were not counted. Datasets that a paper
only cites or discusses were not counted.

**Multi-modal integration.** A paper qualified when its model jointly uses two or more
different modality rows. PET with CT counts. Several MRI sequences or CT phases count as
one modality. Imaging combined only with other structured clinical data does not count,
which matches the definition used in the review text.

## 3. Panel A: modality combinations in primary research

For each of the four themes in the panel, candidate papers were primary research records
in which a theme term appeared in the title or in the objective, methods, or results part
of the abstract. Theme terms are listed in `config/themes.yaml`. For multi-modal
integration, the same text also had to name two or more modality rows other than
structured clinical data.

For foundation models, multi-modal integration, and clinical evidence, 600 candidates per
theme were drawn at random (seed 20261203) from 2,734, 1,829, and 1,429 candidates. Each
sampled paper was graded from its title and abstract against written criteria
(`docs/criteria.md`, version 1.4) by a large language model (Claude Sonnet 5.5,
Anthropic), which recorded whether the paper is primary research, whether it concerns
cancer, whether it meets the theme's criteria, and which modalities it uses. A paper was
included when it is primary research, concerns cancer, and meets the theme's criteria:
175, 241, and 261 papers. **[CONFIRM: a human audit of a sample of these grades has not
yet been done; report agreement here.]**

The clinical evidence theme required evaluation of an artificial intelligence system by a
reader study, prospective evaluation, or randomized trial, or a report of its
authorization or clinical deployment. These tiers were adapted from Litt et al. (J Cancer
Policy 2026).

Bars show each modality combination as a share of the included papers in that theme. Up to
12 combinations are drawn per theme, and the remainder are pooled in the hatched bar.

## 4. Panels A and B: digital twins

All 452 digital twin candidates were assessed (the 400 records from query 3 that are
primary research, plus query 4 records). Two pairs of preprint and journal versions were
counted once, leaving 450.

The National Academies of Sciences, Engineering, and Medicine (2024) definition was
divided into four elements, and a paper had to demonstrate all four in its own analysis:

1. **Patient-specific:** the model is initialized or calibrated from one patient's data,
   including at least one radiology or pathology modality.
2. **Updated:** the model takes in at least one measurement from the same patient acquired
   after initialization.
3. **Predictive:** the model predicts beyond the data used to calibrate it.
4. **Informs a decision:** the paper compares or optimizes treatment options (dose,
   regimen, schedule, or plan) for the patient. A statement that the model could guide
   treatment did not count.

Calling a model a digital twin was recorded but was neither required nor sufficient.
Papers that demonstrated the elements on simulated patients were eligible. Static
anatomical models, studies validated only in animals, and models trained on a population
without calibration to the individual were excluded.

Candidates were first graded from the abstract by the language model. Every paper that
called its model a digital twin and every paper that appeared to meet all four elements
was then graded from the full-text methods and results where the text was available.
**[CONFIRM: the seven included papers were read in full; the element grades for the other
self-named twins rest partly on abstract-level grading.]**

Of the primary cancer research papers that call their own model a digital twin (81), 33
use radiology or pathology data and 6 of those demonstrate all four elements. Panel B
shows the number of the 33 demonstrating each element. One further
paper demonstrates all four elements without using the term, so the digital twin block of
panel A contains seven papers.

## 5. Panels C and D: papers per year and article types

Panel C counts, per publication year, records from queries 1 and 3 whose title or abstract
contains a theme term, for all article types. Foundation models, multi-modal integration,
and clinical evidence are split by whether the record concerns radiology, pathology, or
both. The year 2026 is incomplete.

Panel D classifies the same records by PubMed publication type. "Review" is any record
tagged Review, Systematic Review, or Meta-Analysis. "Editorial, comment, letter" is any
record tagged Editorial, Comment, Letter, or News. "Primary research" is a record with
none of these tags and an abstract. All remaining records are "Other".

## 6. Panels E and F: FDA-authorized devices

**Cancer-directed devices.** The FDA list has no field for clinical indication. Each
radiology and pathology device was therefore classified as cancer-directed or not from its
product code definition and, where the code is not specific to cancer, from the device's
cleared indication. This gave 201 cancer-directed devices: 193 reviewed by the radiology
panel and 8 by the pathology panel.

**Rows of panel F.** Rows group devices by function. The FDA product code was used as the
starting point because it is the FDA's own designation of device type and is assigned to
every device on the list. Product codes with the same function were combined into one row.
The same rule was applied to radiology and pathology.

| Row | Devices | FDA product codes (device type name) |
|---|---|---|
| Radiology: detection and diagnosis aids | 69 | QDQ (Radiological Computer Assisted Detection/Diagnosis Software For Lesions Suspicious For Cancer), POK (Computer-Assisted Diagnostic Software For Lesions Suspicious For Cancer), OEB (Lung Computed Tomography System, Computer-Aided Detection), MYN (Analyzer, Medical Image); 13 devices under generic codes |
| Radiology: triage and prioritization | 6 | QFM (Radiological Computer-Assisted Prioritization Software For Lesions) |
| Radiology: lesion quantification and response assessment | 19 | Generic codes only: LLZ (System, Image Processing, Radiological), QIH (Automated Radiological Image Processing Software), JAK (System, X-Ray, Tomography, Computed) |
| Radiology: procedure guidance and planning | 13 | QTZ (Radiological Image Processing Software For Ablation Therapy Planning And Evaluation); 9 devices under generic codes and 1 under POK |
| Radiology: radiotherapy contouring and planning | 82 | QKB (Radiological Image Processing Software For Radiation Therapy), MUJ (System, Planning, Radiation Therapy Treatment), IYE (Accelerator, Linear, Medical); 3 devices under generic codes |
| Radiology: other | 4 | NQQ (System, Imaging, Optical Coherence Tomography), QNK (Optoacoustic Imaging System), SEZ (Radiological Software Device To Predict Future Breast Cancer Risk) |
| Pathology: slide image analysis aids | 3 | QPN (Software Algorithm Device To Assist Users In Digital Pathology), SFH (Pathology Software Algorithm Device Analyzing Digital Images For Cancer Prognosis) |
| Pathology: cytology screening systems | 3 | MNM (Reader, Cervical Cytology Slide, Automated), QYV (Digital Cervical Cytology Slide Imaging System With Artificial Intelligence Algorithm), NMN |
| Pathology: sequencing assays | 2 | PQP (Next Generation Sequencing Oncology Panel, Somatic Or Germline Variant Detection System), PZM (Next Generation Sequencing Based Tumor Profiling Test) |

Three product codes (LLZ, QIH, JAK) are generic image processing or imaging system codes
that hold devices with different functions. Devices under these codes were assigned to a
row individually from the cleared indication (44 devices). One device under POK that plans
focal therapy was assigned to procedure guidance. The code NMN, under which one 1995
cytology screener is listed, has since been reassigned by the FDA to an unrelated device
type, so that device was assigned from its approval record. The assignment of every device
is listed in `config/device_function_rows.csv`. **[CONFIRM: the per-device assignments
were made from the project's indication notes and should be checked against the FDA
summaries.]**

Panel E groups radiology devices by clinical task (107 detection and assessment, 86
treatment planning). Panel F groups by device function, so four ablation and embolization
planning devices counted under treatment planning in panel E appear under procedure
guidance in panel F.

Panel F shows, for each row, the share of authorizations by pathway: 510(k), De Novo, or
premarket approval. Laboratory-developed tests are not on the FDA list and are not
counted.

## 7. Code and data

The figure is built by `python -m fig3v2.build`. The tables behind each panel are in
`data/processed/figure/`.

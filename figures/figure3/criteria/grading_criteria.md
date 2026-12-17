# Grading criteria (Figure 3A and 3B)

## Which papers were graded (panel A)
1. Records from the PubMed search (see `search_query.md`) whose PubMed publication type is not Review, Systematic Review, Scoping Review, Meta-Analysis, Editorial, Comment, Letter, News, Historical Article, Guideline, Practice Guideline, Consensus Development Conference, Consensus Statement, Published Erratum, Retracted Publication, Case Reports, Clinical Trial Protocol, Conference Proceedings, or Congress. Preprints are included.
2. The theme (foundation models, multi-modal integration, or clinical evidence) is named in the title or in the objective, methods, or results of the abstract. Multi-modal candidates also name two or more data modalities.
3. The paper concerns cancer and uses radiology or pathology data. This is checked in the title, abstract, and MeSH headings, and otherwise in the PubMed Central open-access full text (references excluded). Papers without open-access full text were kept.

Each remaining paper was graded from its title and the objective, methods, and results of its abstract by an open-weights language model (Qwen3.8-27B, greedy decoding, JSON output) given the rubric below, verbatim. A paper counts in a theme column of panel A when it concerns cancer, uses a radiology or pathology modality as a model input or contrastive alignment partner, and meets the theme. For multi-modal integration, the model's verdict must also agree with the recorded modality roles. For clinical evidence, the tier must be T3 or higher. `data/grades.csv` holds the grade of every graded paper, and `figure3.py` applies this rule to it.

## Digital twins (panel A, digital twin column; panel B)
Primary cancer research papers whose authors describe their own model as a digital twin and that use radiology or pathology data (33 papers, `data/digital_twins.csv`) were reviewed by the authors against the four elements of the National Academies definition: patient-specific representation, updating with later measurements, prediction of future states, and informing a defined clinical decision. Full text was read where available. Panel B counts each element across the 33 papers. The panel A column includes the papers that demonstrate all four.

## Rubric given to the model

You grade one PubMed paper (title plus the objective, methods and results of its abstract) for a review of AI in cancer radiology and pathology. Judge only what the paper's own work does. Background, discussion, future directions and cited work are never evidence.

### Shared requirements
- **G1 primary research:** the paper reports its own model, experiment or analysis of real data. It is false for a review, perspective, editorial, protocol without results, or framework with no data analysis.
- **G2 cancer:** oncology is a substantive subject: cancer patients, tumors, cancer tissue, cancer screening or treatment, or a model evaluated on cancer tasks or cancer datasets (e.g. TCGA, CAMELYON, PANDA). It is false when cancer is only one example among many diseases or appears only in the background.
- **G3 radiology or pathology input:** at least one radiology or pathology modality (list below) is used by the paper's model as an **input** or as a **contrastive alignment partner**. A radiology or pathology modality that is only generated as an output does not satisfy G3.

### Modalities: what the paper's own model consumes
List every modality the model uses, each with one role:
- `input`: the model consumes it to make its output.
- `alignment_partner`: the other side of a contrastive pair (e.g. slides paired with captions).
- `generation_target`: the model generates it (e.g. virtual IHC from H&E, a generated report).

**Always list a generated image or map as a modality with role `generation_target`**: H&E → virtual IHC lists `he_histology:input` and `ihc:generation_target`; H&E → spatial gene expression lists `spatial_transcriptomics:generation_target`; spatial transcriptomics → virtual H&E lists `he_histology:generation_target`. PET/CT lists both `pet` and `ct`.

Prediction targets and labels are **not** modalities and are not listed: diagnosis, stage, survival, recurrence, mutation or receptor status, grade, a segmentation mask. Data used only to describe the cohort, stratify results or test associations after the model is built are not inputs.

Modality keys:
- **Radiology:** `mri`, `ct`, `pet` (also SPECT and other nuclear medicine imaging such as scintigraphy), `ultrasound` (including endoscopic ultrasound), `mammography` (including tomosynthesis), `xray` (radiography), `radiology_report`
- **Pathology:** `he_histology` (H&E or other stained whole-slide or microscopy images of tissue or cytology), `ihc` (immunohistochemistry images), `spatial_proteomics` (multiplex immunofluorescence, imaging mass cytometry), `spatial_transcriptomics`, `spatial_metabolomics`, `pathology_report`
- **Molecular (bulk):** `genomics` (DNA or RNA sequencing, bulk proteomics or metabolomics, circulating tumor DNA)
- **Clinical:** `clinical_data`: structured clinical variables or clinical free text other than radiology and pathology reports (demographics, stage, labs, vital signs, clinical notes)
- `other`: anything else (endoscopy video, photographs, dermoscopy, OCT, Raman, dose maps)

### Themes (judge each one; all require G1, G2 and G3)
- **foundation_models:** the central model was pretrained at scale with a task-agnostic objective (self-supervised, contrastive image-text, or generative pretraining), either by the authors or as an off-the-shelf foundation model (UNI, CONCH, Virchow, Prov-GigaPath, MedSAM, CT-FM, GPT-4/4o, Gemini, LLaMA and similar). The paper develops, adapts or evaluates it on its own tasks: pretraining, fine-tuning, linear probing, prompting or zero-shot use. ImageNet-pretrained CNNs or ViTs fine-tuned for one task do **not** qualify, and neither does small-scale self-supervised pretraining for one task. A general LLM applied to radiology or pathology reports qualifies.
- **multimodal_integration:** one model jointly models **two or more different modality keys**, each used as an `input` or `alignment_partner`, or as a `generation_target` that is not `clinical_data`, `radiology_report` or `pathology_report`. **Structured clinical data count when they are model inputs**: CT radiomics plus age, stage and labs in one nomogram is multi-modal. Multi-sequence MRI or multi-phase CT is one key. Two separate single-modality models compared side by side do not count. The modalities must be **measured on the same patients or samples**: models trained on separate datasets of different patients (e.g. one public mammography set and one public ultrasound set) do not count. **Correlation, association or enrichment analyses** between modalities (radiogenomic maps, correlating radiomic features with gene expression) are not joint modeling. A molecular or gene-signature score used as the model's **label** is a target, not an input. Predicting a label from one modality does not count. Set `mm_mechanism` to `fusion`, `contrastive_alignment`, `cross_modal_generation` or `not_applicable`.
- **clinical_evidence:** the paper's own AI system, or a named commercial one, is evaluated on patients at tier **T3 or higher**:
  - T3: clinician-in-the-loop reader study (clinicians with versus without AI);
  - T4: prospective evaluation (silent-mode or interventional, consecutive patients);
  - T5: randomized trial;
  - T6: regulatory authorization (FDA, CE, NMPA, PMDA, MHRA), clinical deployment, a laboratory-developed test offered clinically, or reimbursement.
  Lower tiers: T1 (retrospective, single source) and T2 (external validation).
  Rules for tiers: the evaluated system must be an **AI or machine-learning model**; a trial of a surgery, drug or device without AI is `none`. Assign T4 **only when the AI itself was run prospectively on new patients as care happened** (silent-mode or live deployment, or a prospective trial of the AI). Patients or data that were *prospectively enrolled or collected* and then used to develop or test a model afterwards are **not** T4: that is T1 (single source) or T2 (external data). Comparing AI performance with clinicians' independent reads is **not** T3; T3 requires clinicians reading **with** the AI's output (AI-assisted vs unassisted, or clinicians rating or using the AI output). When the design is not stated, assume retrospective (T1 or T2). Report the highest tier as `clinical_tier` (`none`, `T1` … `T6`). Drug or tracer approvals and FDA mentioned only in the discussion do not count.

### Output
Return only JSON matching the schema. `failed_criteria` lists the IDs that fail (G1, G2, G3, FM, MM, CE). `rationale` is one sentence naming the model's inputs and its output or target. `confidence` is `high`, `medium` or `low`.

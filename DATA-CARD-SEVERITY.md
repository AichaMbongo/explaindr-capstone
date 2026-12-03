# ExplainDR severity-grading data card

Version 0.4, 2 December 2026. Original APTOS acquisition/audit completed; split blocked for review. This revision distinguishes the fresh preparation pipeline from the historical demonstration model and records the functional offline test. Not a claim of a cleaned or approved training dataset.

## Purpose, task and people

Research on image-level diabetic retinopathy severity grading with visual explanations, for a proposed offline screening-support prototype. Five ordered working labels: 0 no apparent DR, 1 mild NPDR, 2 moderate NPDR, 3 severe NPDR, 4 proliferative DR. Confirm terminology/mapping with the clinical adviser. Unreadable/unassessable images are a separate status, not grade 0. No new clinical labels are inferred from directory names or heatmaps.

Project partners: Aicha Zindamoyen and Dr. Vincent Mbandu. Clinical terminology/interpretation review is to be arranged with Dr. Alain Mbongo; no new review is claimed here. Data do not establish performance on Kenyan patients.

An exploratory ophthalmologist interview was held on 20 October 2026 and informed early user/workflow requirements. The further terminology, data-label and prototype review mentioned above remains separate and outstanding; the initial interview did not validate the dataset or model.

## Sources and roles

| Source | Current status and intended role |
|---|---|
| Original [APTOS 2019 competition data](https://www.kaggle.com/competitions/aptos2019-blindness-detection/data) | Downloaded in Colab after account verification and authorised terms acceptance. All 3,662 labelled images audited. Identical-image grade conflicts block splitting. Original `train.csv`/`train_images` retained temporarily; unlabelled competition test images were not extracted or assigned grades. See [the completed audit findings](APTOS-AUDIT-FINDINGS.md). |
| Existing local IDRiD-labelled copy | Read-only inventory completed. Source authenticity remains unverified. Filename collisions, duplicates and conflicting labels require review; do not use the legacy sorted folders as training truth. |
| APTOS community re-upload and IDRiD mirror used in older notebooks | Historical experiments only. Their provenance, identity overlaps and test exposure need reconciliation before any checkpoint/metric reuse. |

The official IDRiD data-page search result identifies the 516-image Indian clinical dataset and displays CC BY 4.0. Direct page access returned an error in this session; local-copy provenance and the authoritative download's conditions remain to be verified. Do not infer APTOS's terms from a third-party mirror or IDRiD's terms. No redistribution of image files was performed.

## Observed APTOS distribution and integrity

Grades 0–4 contain 1,805 / 370 / 999 / 193 / 295 images respectively. All 3,662 decode successfully. There are 123 exact decoded-image duplicate groups containing 251 records; 30 groups contain conflicting grades across 62 records. Another 2,420 perceptual-similarity pairs remain unreviewed. Zero limited heuristic flags does not establish clinical suitability. No labels or original image files were changed, and no split was accepted. The manifest and reports were preserved locally with verified checksums. The new download was held only in temporary Colab storage; its availability after that session ended is not assumed. See [APTOS-AUDIT-FINDINGS.md](APTOS-AUDIT-FINDINGS.md) for evidence, source hashes and proposed review steps.

## Relationship to the submission model

The demonstration includes an existing `weighted_best_model.pth` checkpoint. It predates this fresh official-APTOS audit. The historical notebook used a community APTOS mirror and earlier IDRiD experiments; the final training partitions, exact checkpoint lineage and prior evaluation exposure still need reconciliation. The October preparation notebook did not create a clean split or train this checkpoint. Do not attribute the historical model's saved scores to the fresh audit or call them a new independent evaluation.

The submission includes small audit CSV/JSON files, selected research code and sanitised notebooks. Raw retinal datasets are excluded. One existing local image was supplied without public redistribution for December functional verification. The first startup was blocked by a Windows native-library control; a subsequent clean Python 3.12 environment completed the real grading/explanation/assistant/persistence workflow with external application connections blocked. This is a single-image functionality check, not a grading-performance result or independent dataset evaluation. See the submission verification record for scope and the unverified browser-print action.

## Observed local IDRiD-labelled distribution

The columns below reflect the existing source CSVs, not new clinician grading or confirmation of publisher authenticity.

| Grade | Source training namespace | Source test namespace | Total |
|---|---:|---:|---:|
| 0 | 134 | 34 | 168 |
| 1 | 20 | 5 | 25 |
| 2 | 136 | 32 | 168 |
| 3 | 74 | 19 | 93 |
| 4 | 49 | 13 | 62 |
| Total | 413 | 103 | 516 |

All 516 files decode. There are six identical-pixel duplicate groups; three contain conflicting labels and one crosses the source splits. There are 103 repeated basenames across training/test, which must remain namespaced. Perceptual hashing produced 357 unreviewed similarity candidates. Zero flags from the limited dark/constant/dimension heuristics does not establish clinical gradability. See [the full preparation record](SEVERITY-DATA-PREPARATION.md).

## Preparation, splitting and missing information

Original files were not modified. The audit records label-file SHA-256, image-byte and decoded-RGB hashes, dimensions, limited quality flags, split-qualified identities and duplicate candidates. Source patient identifiers are not present in the inspected label CSVs; this is not proof that none can be obtained elsewhere. No patient-disjointness claim is made.

The fresh APTOS notebook proposes a deterministic 70/15/15 train/validation/test allocation grouped by exact decoded-image identity within grade. Actual image ratios can differ because groups stay together. Near duplicates and patient-group limitations require explicit review before the split is frozen. No augmentation, balancing, resizing or clinical exclusions have been applied in this step.

Keep a decision log for authenticity, duplicate identity, conflicts, exclusions, grouping and partition roles. Never relabel an image using the model prediction, convenient class balance or filename. Reproduce the split from retained metadata rather than choose a new seed based on test performance.

## Storage and exposure

User preference: large APTOS files live only in temporary Colab `/content` storage. Do not mount or copy the dataset to Google Drive. Download only small code/manifests/reports for persistence. No new retinal-image copies were created locally. Existing local IDRiD and legacy files were retained unchanged.

Earlier notebook cells with recorded execution include IDRiD training/adaptation and test evaluation on multiple versions. A new pipeline does not erase this exposure. An appropriate independent-evaluation claim depends on the specific model's history and selection process; a fresh source download alone cannot establish it.

## Limitations and next completion steps

Confirmed on 26 October: no facility-based evaluation will occur. Public-data grading results will not be reported as Kenyan facility/patient performance. Any expert feedback is a separate exploratory activity and does not replace that missing validation.

APTOS acquisition/audit and metadata preservation are complete. Duplicate adjudication, grouping, original IDRiD source verification, final split freeze and image preprocessing choices remain unfinished. APTOS access/use conditions were reviewed and accepted for this account, but no unrestricted redistribution right is claimed. No clinical validation, disease-negative clearance, patient-level referral decision or Kenyan population performance is established. Attach reviewer decisions and the eventual final split hash before training claims are made.

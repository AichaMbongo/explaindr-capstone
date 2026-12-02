# APTOS preparation: what the completed audit found

26 October 2026. The original [APTOS 2019 competition data](https://www.kaggle.com/competitions/aptos2019-blindness-detection/data) were downloaded and audited in [the preparation notebook](notebooks/ExplainDR_Severity_Data_Preparation.ipynb). The download followed account verification and the authorised agreement step. Only the labelled image folder and its label CSV were extracted. The download used temporary Colab storage; continued availability of that runtime is not assumed. Google Drive was not mounted.

The acquisition and audit are complete. **A training/validation/test split has not been accepted because some identical images have different severity labels.** This is a data-quality finding, not a model result.

## Images and class balance

All 3,662 labelled images could be decoded. The source CSV contains these grades:

| Severity label | Images |
|---|---:|
| 0 — No apparent DR | 1,805 |
| 1 — Mild | 370 |
| 2 — Moderate | 999 |
| 3 — Severe | 193 |
| 4 — Proliferative | 295 |
| **Total** | **3,662** |

The classes are uneven: almost half the images have grade 0, while grade 3 has the fewest examples. We will need to report performance by grade and avoid treating overall accuracy as sufficient evidence. Any balancing or random augmentation belongs only in the training subset after the split is settled. Clinical terminology/mapping still needs adviser confirmation.

## Duplicate and review findings

| Check | What it means for ExplainDR |
|---|---|
| 123 groups of images with identical decoded RGB content | These groups contain 251 image records. The full collection has 3,534 distinct decoded-image hashes. Copies must not fall into different evaluation partitions. |
| 30 identical-image groups have conflicting grades | These involve 62 image records. We cannot select a grade by guessing or by asking the classifier. The splitter stopped, and no labels were changed. |
| 2,420 similar-image pairs flagged | These are perceptual-hash candidates for review, not 2,420 proven duplicates or patients. They can include visually similar but different images. |
| No unreadable files, unmatched extra images or repeated label IDs in this audit | This checks file/label integrity, not whether each photograph is clinically suitable for grading. |
| Zero flags from the limited size/darkness/constant-image checks | This does not establish clinical gradability. No images were automatically excluded. |
| Patient separation not established | The label CSV does not supply a reliable patient mapping. Do not describe a later image-grouped split as patient-disjoint. |

Image widths range from 474 to 4,288 pixels and heights from 358 to 2,848 pixels. The original files were not resized, overwritten, relabelled or reorganised.

## What should happen before training

1. Keep the 30 conflicting groups in a clearly marked review queue. A defensible option for an initial baseline is to withhold all 62 affected records pending review; this is a recommendation, not an exclusion already applied.
2. Review similarity candidates and decide which images should stay in the same group. Record the method and unresolved uncertainty. Do not automatically call every similar pair the same patient.
3. Document image-suitability decisions and any exclusions. Preserve original labels and give a reason for every change in the development manifest.
4. Generate and freeze the reproducible split only after those decisions. Keep the seed, group identities and split checksum, and disclose earlier experiment exposure.

No training, final split or Kenyan clinical-performance claim is made. These international data support a bounded prototype experiment; no facility-based evaluation is planned.

## Evidence preserved

Small records are saved under `evidence/aptos_audit/` (selected records in this submission): the image manifest, exact-duplicate groups, similarity candidates, review flags, summary, original-source receipt, library versions and audit code. This folder contains no retinal images. The 435,906-byte metadata ZIP was recovered through a visible notebook output after the normal browser download stalled. Its SHA-256 matched the Colab package, and every CSV checksum in the summary was verified locally. Counts were independently cross-checked against the preserved manifest and duplicate-group CSV.

- Original competition archive SHA-256: `18036845ab76b68d305d6e2dbbaaaf5cd23926be740e1297a8972ac1c6360976`.
- Original training-label CSV SHA-256: `b2a3479695922e62c83c94a1a9ef669b4b6d68cc26a1d7090ebedecdd7dd79a5`.
- Preserved metadata ZIP SHA-256: `bacd2b563236d305733b2dd0c73b9e859c40174d26d78c33071e57cce1ab1b4e`.
- Audit runtime: Python 3.13.16, Pillow 11.3.0, NumPy 2.1.3; Kaggle client updated to 2.2.5.

The source receipt is evidence of this download, not an independent publisher-provided checksum certification. Source-use restrictions remain applicable; do not publish the image dataset in the repository.

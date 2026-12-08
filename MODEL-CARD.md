# ExplainDR model card

Submission snapshot: 2 December 2026. Authors: Aicha Zindamoyen and Dr. Vincent Mbandu. Research prototype; no clinical validation or approval for patient care.

## What this system does

ExplainDR runs a retinal-image classifier and visual explanation methods locally. A clinician can review a suggested diabetic retinopathy (DR) severity grade, inspect Grad-CAM and LIME highlights, save a separate assessment and ask a bounded knowledge assistant questions. Patients have records, not login accounts. Administrators manage application users.

The intended research setting is screening support in Kenyan clinics with unreliable connectivity. The development datasets are from outside Kenya. Neither dataset scores nor a successful local demonstration establish performance in Kenyan clinics. Macular oedema assessment, treatment selection and autonomous diagnosis or referral are outside scope.

Early requirements were informed by an exploratory ophthalmologist interview on 20 October 2026, covering the assessment workflow, trained-staff users and communication of AI limitations. This was input into the design, not validation of the completed classifier, explanations or assistant. The [README](README.md#clinical-input-into-the-design) summarises how the interview informed the project.

## Retinal model and inference

| Item | Packaged implementation |
| --- | --- |
| Architecture | torchvision EfficientNet-B0 with a five-output classification layer |
| Checkpoint | `app/backend/models/weighted_best_model.pth`; exact SHA-256 is recorded in `FILE-MANIFEST.json` and each stored assessment |
| Input | One JPEG/PNG fundus image, with eye laterality selected by the user |
| Grades | 0 No DR; 1 Mild NPDR; 2 Moderate NPDR; 3 Severe NPDR; 4 Proliferative DR |
| Preprocessing | RGB conversion, 380 × 380 resize, CLAHE on the LAB luminance channel (clip limit 2, tiles 8 × 8), ImageNet channel normalisation |
| Decision | Add `[0, 0, 0, 0.5, 1.2]` to logits, then softmax and argmax |
| Explanations | Grad-CAM on the final convolution; LIME image explanation using 200 perturbations and up to eight regions |
| Runtime | PyTorch on CPU, or CUDA if available; no model download during normal launch |

The bias vector is part of the deployed decision rule and is included in the assessment fingerprint. Its tuning history is not fully reconstructed. Softmax values after this adjustment are **uncalibrated scores**, not a measured probability that a diagnosis is correct. No validated confidence threshold is provided. The current clinician results view prioritises the suggested grade and review information.

The input colour heuristic rejects some obvious non-fundus images. It is not a validated clinical gradability model. Upload validation checks format, decoding and size; these checks cannot establish whether the retina is adequately photographed.

Heatmaps and superpixels show model influence. They do not prove that a particular lesion is present, show every computational step or establish a causal clinical explanation. LIME sampling can vary between runs. Lesion detection, explanation localisation accuracy and explanation usefulness to clinicians have not been validated.

## Training history and retinal evidence

The included historical notebook describes ImageNet transfer learning, class-weighted cross-entropy, Adam at learning rate 0.0001, batch size 16 and ten epochs, with best validation checkpoint at epoch seven. It uses an APTOS community mirror and legacy IDRiD experiments. The exact lineage connecting every training run, partition and the packaged checkpoint remains unresolved.

`evidence/historical_retinal_baseline.json` preserves previously recorded results: accuracy 0.8388, quadratic weighted kappa 0.9057 and stage 3–4 sensitivity 0.70 on 366 examples. These are **historical file contents**, not a fresh evaluation of this assembled package. They must not be presented as independently reproduced performance of its checkpoint and bias rule. Prior test exposure and duplicate identity issues limit interpretation.

The separate official APTOS preparation audit found 30 identical-image groups with conflicting grades. That fresh pipeline stopped before a final split or new training. It did not produce the packaged checkpoint. See [the retinal data card](DATA-CARD-SEVERITY.md).

## Assistant and trained NLP experiments

The live research assistant uses conservative question rules, exact supported variants, fixed source-backed answers and authorised record adapters. It can return a stored grade or recorded processing status for the selected eye/revision, explain supported terminology and method limitations, provide general cited references, or clarify/refuse a request. It does not run diagnostic inference, inspect retinal pixels to identify lesions, invent the cause of an individual score, change records or make patient-specific care decisions.

The active answer library is `research-library-v3-20261107`, with 51 research-enabled entries. Source/version and implementation-hash checks gate answers. General reference information and stored record fields have different provenance. User approval of question labels and software source checks do not constitute clinical expert validation of answers.

A separate Gemma 3 1B instruction-model LoRA study trained an eight-category question router. Base: `google/gemma-3-1b-it`, revision `dcc83ea841ab6100d6b47a070329e1ba4cf78752`. LoRA rank 8, alpha 16, dropout 0.05, targets `q_proj`/`v_proj`. The matched November continuation experiment used three epochs/63 steps, learning rate 0.0002, batch size one and gradient accumulation four, on a Colab Tesla T4.

| Router, same November 6 run | Training correct / 81 | Exposed development correct / 19 | Development macro-F1 |
| --- | ---: | ---: | ---: |
| Original pilot | 43 | 7 | 0.334325 |
| Eight-way control | 60 | 9 | 0.390476 |
| Balanced eight-way | 56 | 8 | 0.354762 |

The 19 questions are family-disjoint from training but have been repeatedly inspected during development. They are not an independent final test. All three routers miss the development assessment-status, referral-reference and unsupported examples. Cross-session baseline prediction drift is unresolved. Neither candidate was selected for deployment; the live assistant does not import the trained router. Saved predictions, experiment plans, adapter files and limitations are in `experiments/gemma/`. The Gemma base weights are not included.

## Verification and remaining limits

The assembled application's 41 automated checks passed on 2 December 2026, including synthetic screening histories, account restrictions, eye/revision binding, source gates, equivalent left/right grade questions and assistant refusal behaviour. One regression check covers the 100 approved development questions (89 supported responses and 11 refusals with supplied fixtures). This is development coverage, not an independent accuracy or clinician usability result.

The frontend production build passed. The core real local workflow also passed in a clean Python 3.12.14 environment with external application sockets/DNS blocked: local checkpoint loading, one actual image assessment, Grad-CAM/LIME generation, sourced/stored assistant responses and refusal, saved review/history and cold-restart persistence. One CPU assessment including explanations took 25.83 seconds at the API client. These are functional observations on one image, not an accuracy or speed benchmark. The browser report displayed correctly; browser Print / save PDF remains unverified. See [VERIFICATION.md](VERIFICATION.md) and `evidence/offline-verification.json` for the exact scope. The computer/browser was not physically disconnected. Installation dependencies must already be present; first installation and Colab training need connectivity.

Outstanding research work includes checkpoint lineage reconciliation, duplicate adjudication and partition freeze, independent grading evaluation with per-grade metrics and uncertainty, independent assistant questions, target-hardware testing and structured expert review of explanation usefulness. No facility-based evaluation is claimed. Security checks in this package are functional checks, not a security audit or approval to retain real clinical data.

The Windows portable release subsequently bundled the same model and fixed-answer workflow with its Python runtime. Desktop startup, persisted history and native PDF saving were checked separately on 8 December 2026; see [Windows verification](desktop/VERIFICATION.md). This changes distribution and report saving, not the retinal model or its clinical-evidence status.

## Hosted application

The [online application](https://explaindr-app.vercel.app) uses the same historical EfficientNet-B0 checkpoint, bias vector, preprocessing and Grad-CAM/LIME pipeline. The checkpoint SHA-256 remains `02545eb8b106b3b1770f385e984b6b0262e14b4a79dae6fc5319cbc9ef06b5a3`. It runs on a hosted CPU and saves fictional research records in separate private browser workspaces. The working assistant uses fixed answers and authorised stored-result retrieval; experimental Gemma/LoRA routing does not control its responses.

Hosting changes how users access the prototype and where their research data are stored. It does not add independent grading evidence, resolve checkpoint lineage, establish calibration or demonstrate Kenyan clinical performance. The online upload limit is 3 MiB; no silent image resizing or model substitution is used to meet that limit. See the [online guide](online/README.md) and [functional verification](VERIFICATION.md) for deployment-specific checks and limits.

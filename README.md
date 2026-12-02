# ExplainDR

**An Offline Explainable AI Prototype for Diabetic Retinopathy Severity Grading with a Clinical Knowledge Assistant**

**Team:** Aicha Zindamoyen and Dr. Vincent Mbandu  
**Programme:** AI Research Foundations — Kenya Cohort 1  
**Implementation and verification snapshot:** 2 December 2026 · **README updated:** 3 December 2026

ExplainDR combines local retinal-image analysis, visual explanations and a bounded screening knowledge assistant. It is designed to support human review in settings with unreliable internet connectivity.

**Research prototype — not for clinical use.**

![ExplainDR overview showing the screening challenge, intended users, local severity grading, visual explanations, fixed-answer assistant and separate research activities](figures/explaindr-overview.png)

*The infographic presents the design and research plan. Its interface examples are illustrative, and its evaluation icons include work still to be completed. The verified implementation and evidence are described below.*

## Guide for hackathon examiners

[Download the complete submission package](https://github.com/AichaMbongo/explaindr-capstone/releases/latest), or follow the guide below to inspect individual files.

| To understand or assess… | Open… |
| --- | --- |
| The problem and proposed contribution | [Why this project](#why-this-project) |
| What the prototype actually does | [Working prototype](#working-prototype) and [review workflow](#review-workflow) |
| Models, training history, NLP experiments and limitations | [Model card](MODEL-CARD.md) |
| Retinal datasets, provenance and preparation findings | [Retinal data card](DATA-CARD-SEVERITY.md) |
| Question labels, development split, answers and sources | [Assistant data card](DATA-CARD-ASSISTANT.md) |
| What passed and what remains unverified | [Verification report](VERIFICATION.md) |
| Implementation code and notebooks | [Repository contents](#repository-contents) |
| How to run the submitted version | [Run the demonstration](#run-the-demonstration) |

## Why this project

The project addresses three connected challenges in the intended Kenyan screening setting: limited access to specialist eye care, unreliable connectivity and difficulty critically assessing an AI prediction without supporting information.

ExplainDR's contribution is an integrated research prototype: a local severity-grading model, two visual explanation methods, an assistant that can explain supported concepts or read authorised stored results, and a workflow that preserves the clinician's separate assessment. The intended beneficiaries are people with diabetes; the application users are authorised healthcare workers and administrators. Patient outcomes and clinical benefits have not been measured.

## Working prototype

| Capability | Implemented behaviour |
| --- | --- |
| **Five-grade severity prediction** | An EfficientNet-B0 checkpoint suggests No DR, Mild NPDR, Moderate NPDR, Severe NPDR or Proliferative DR from a fundus photograph. |
| **Visual explanations** | Grad-CAM and LIME highlight regions influencing the model output. Highlights do not confirm lesions or prove the prediction is correct. |
| **Screening knowledge assistant** | Conservative question matching returns fixed source-backed information or authorised stored fields. The current answer library contains 51 research-enabled entries. |
| **Context and provenance** | Stored-result answers are bound to the selected screening, eye, assessment and revision, with record details showing what was used. |
| **Local records and human review** | Clinicians retain patient/eye screening history and save their own assessment and notes separately from the model suggestion. Patients do not need accounts. |
| **Account roles** | Clinicians access the screening workflow; administrators manage application users. |
| **Reports** | A local report view shows the stored result, review and model identity. Browser Print / save PDF remains unverified; the separate legacy PDF endpoint generated a file during testing. |

**The working assistant does not use Gemma to control answers.** Gemma/LoRA routing is a separate research experiment. The assistant does not perform diagnostic inference, interpret heatmaps as lesions, prescribe treatment or make patient-specific referral decisions.

The tested version is a **locally served web application** on a Windows laptop. The older desktop installer is outside this verified snapshot. After dependency installation, the normal application loads the included retinal checkpoint and answer collection locally; the Gemma base model is not needed to run it.

## Review workflow

1. Sign in as a clinician and select or create a fictional research patient record.
2. Start a screening session, select the eye and choose a permitted local JPEG/PNG fundus image.
3. Run analysis and review the suggested severity grade alongside the original image, Grad-CAM and LIME views.
4. Ask a supported question. For example, ask for the right eye's stored prediction, a grade definition or an explanation-method description.
5. Record a separate human assessment, notes and next steps.
6. Reopen the saved history and report. The stored assessment retains its revision and model/checkpoint identity.

The assistant returns a supported answer, asks for clarification or declines an unsupported request. For example, a request to prescribe treatment is refused.

## Verification results

The core local workflow passed on **2 December 2026** using a clean **Python 3.12.14** environment on Windows 11.

| Check | Evidence |
| --- | --- |
| Real image analysis and explanations | One existing local fundus image ran through the actual checkpoint, Grad-CAM and LIME. The outputs were decoded and stored; predictions were not seeded or mocked. |
| Assistant behaviour | A stored-result answer matched the selected eye's result, a supported definition returned sources, and a prescribing request was refused. |
| Persistence | The exact result, checkpoint identity and fictional review notes survived stopping and restarting the service. |
| Invalid input handling | An all-black image produced a failed assessment with no suggested grade, rather than “No DR.” |
| Browser review | Sign-in, persisted dashboard counts, both explanation controls, stored-result Q&A and the report view were checked. |
| Software regression checks | **41 tests passed**, including eye/revision binding, source checks, refusal behaviour and equivalent left/right-eye questions. |
| Frontend build | The production build passed; the prebuilt local assets are included. |

The test image took **25.83 seconds** at the API client, including explanation generation. This is one CPU observation, not a speed benchmark or a clinical-correctness result.

**Connectivity scope:** external application socket connections and DNS were blocked, while loopback HTTP remained available. The computer's Wi-Fi and the browser were not physically disconnected. Installation still requires internet access. The browser's Print / save PDF action timed out and remains unverified.

See [VERIFICATION.md](VERIFICATION.md), [the structured workflow result](evidence/offline-verification.json) and [the regression log](evidence/application-tests.txt) for details.

## NLP research findings

The eight-category Gemma 3 1B + LoRA routing study used **81 training questions**, **19 family-disjoint development questions** and **eight separate unscored controls**. A TF-IDF/logistic-regression baseline is also preserved in the pilot materials.

| Router, same November 6 run | Development correct / 19 | Development macro-F1 |
| --- | ---: | ---: |
| Original pilot | 7 | 0.334325 |
| Eight-way control | 9 | 0.390476 |
| Balanced eight-way | 8 | 0.354762 |

The development questions were repeatedly inspected during research and are **not an independent final test**. Neither trained candidate was selected to control live answers. The prototype therefore retains its fixed-answer and authorised-record service. This separates routing experiments from the evidence and permissions needed to provide an answer.

Experiment plans, saved predictions, candidate adapters and error analysis are retained in [the Gemma research folder](experiments/gemma/). Read [the model card](MODEL-CARD.md) for configuration and interpretation.

## Data and evaluation boundaries

- **Fresh APTOS preparation:** the official 3,662-image audit completed, but identical-image grade conflicts prevented acceptance of a final split. This pipeline did not train the packaged checkpoint. See [the audit findings](APTOS-AUDIT-FINDINGS.md).
- **Historical retinal model:** the included notebook and saved scores are historical evidence. Checkpoint/partition lineage and prior test exposure remain unresolved; a fresh independent grading benchmark is not claimed.
- **IDRiD:** the existing local copy and earlier experiments have provenance and overlap limitations. They do not establish completed independent external validation of this submission.
- **Intended Kenyan setting:** the public development datasets were collected outside Kenya. Kenyan clinical performance, explanation usefulness and patient outcomes have not been established.
- **Scope:** macular oedema assessment, autonomous diagnosis, treatment selection and patient-specific referral decisions are outside the prototype's remit. Heatmaps are not validated lesion annotations.

These limitations are documented in the [model card](MODEL-CARD.md), [retinal data card](DATA-CARD-SEVERITY.md) and [assistant data card](DATA-CARD-ASSISTANT.md). Software verification is separate from clinical validation.

## Run the demonstration

Use **Python 3.12** and the tested dependency list. From this repository's root, run these Windows PowerShell commands:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-offline-tested.txt
.venv/Scripts/python.exe scripts/start_demo.py
```

Open **http://127.0.0.1:8000**. The prebuilt frontend and retinal checkpoint are included.

| Fictional demo role | Username | Password |
| --- | --- | --- |
| Clinician | `clinician` | `DemoClinician123!` |
| Administrator | `admin` | `DemoAdmin123!` |

These public demonstration credentials are created only for a new demo database. One empty fictional patient record is created, with **no seeded predictions**. Use fictional research records and a fundus image you have permission to use. Raw retinal datasets are not distributed in this repository.

Try the following supported questions during review:

- “What did the model predict for the right eye?”
- “What does mild NPDR mean?”
- “What does Grad-CAM show?”

After a stored-result answer, ask “Which information from the screening result did you use to formulate your answer?” to inspect its record provenance.

The service binds to the local computer. Demonstration records live under `.runtime/`, which is excluded from version control. Use `--data-dir` for another demonstration folder or `--port` for another local port. The earlier Python 3.14 library-loading failure was resolved for testing through a separate clean environment; the original environment and older installer were not repaired.

## Reproduce the checks

With the environment above installed:

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s app/tests -v
.venv/Scripts/python.exe -B scripts/verify_saved_experiments.py
.venv/Scripts/python.exe -B scripts/verify_offline.py --image "C:/path/to/permitted-fundus-image.jpg"
```

The final command starts the real application with external networking guarded, uses temporary fictional records and removes them afterwards. The image and generated image-containing PDF are not added to the submission. Saved-experiment verification recalculates retained predictions and checks hashes; it does not run new Gemma inference.

To rebuild the frontend, use a Node.js version supported by Vite 8, then run `npm ci` and `npm run build` inside `app/frontend/`. Optional Gemma research requires separately authorised base-model access and additional dependencies; historical Colab scripts are not a one-command reproduction of every previous session.

## Repository contents

| Location | Contents |
| --- | --- |
| [Model card](MODEL-CARD.md) · [Retinal data card](DATA-CARD-SEVERITY.md) · [Assistant data card](DATA-CARD-ASSISTANT.md) | Required submission documentation |
| [Backend](app/backend/) · [Frontend](app/frontend/) | Selected current implementation |
| [Model checkpoint](app/backend/models/weighted_best_model.pth) | Packaged historical EfficientNet-B0 weights |
| [Notebooks](notebooks/) | Sanitised historical retinal training, fresh severity-data preparation and grouped Gemma pilot notebooks |
| [Gemma experiments](experiments/gemma/) | Approved labels, frozen development partitions, saved results and candidate adapters |
| [Evidence](evidence/) | Metadata-only audits, environment receipts, verification results and logs |
| [Tests](app/tests/) · [Scripts](scripts/) | Regression checks, local launcher and verification routines |
| [Figures](figures/) | User-supplied project overview and earlier development illustrations |
| [Assembly notes](ASSEMBLY-NOTES.md) · [File manifest](FILE-MANIFEST.json) | Submission-specific changes and final file checksums |

Raw datasets, patient databases, private interviews, credentials, installed dependency folders, the older installer and Gemma base weights are excluded. [Third-party notices](NOTICE.txt) accompany the research adapters. [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) records imported source hashes; [FILE-MANIFEST.json](FILE-MANIFEST.json) records the final distributable files.

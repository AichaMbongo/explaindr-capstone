# ExplainDR

**Offline diabetic retinopathy severity grading with visual explanations and a screening knowledge assistant.**

By **Aicha Zindamoyen and Dr. Vincent Mbandu** · AI Research Foundations, Kenya Cohort 1

ExplainDR analyses retinal photographs, suggests a severity grade and shows the image regions that influenced the prediction. A built-in assistant helps users explore supported concepts and retrieve information from the selected screening record. The Windows application runs locally without internet after installation; the online application offers the same core workflow through a hosted model and private research workspace.

**Research prototype — not for clinical use.**

[Open the application](https://explaindr-app.vercel.app) · [Interactive project demo](https://explaindr.vercel.app) · [Download for Windows](https://github.com/AichaMbongo/explaindr-capstone/releases/download/windows-v1.1.0/ExplainDR-Windows-1.1.0-x64.zip) · [Responsible development](RESPONSIBLE-INNOVATION.md)

![ExplainDR overview showing the screening challenge, local image analysis, visual explanations, knowledge assistant and separate research activities](figures/explaindr-overview.png)

*The infographic shows the project and its research plan. Completed checks and remaining evaluation are described below.*

[Source code and research files](https://github.com/AichaMbongo/explaindr-capstone/archive/refs/heads/main.zip) · [Model card](MODEL-CARD.md) · [Retinal data card](DATA-CARD-SEVERITY.md) · [Assistant data card](DATA-CARD-ASSISTANT.md)

## Try ExplainDR

| Option | What to expect |
| --- | --- |
| [Online application](https://explaindr-app.vercel.app) | Upload a permitted fundus image for actual model analysis, compare Grad-CAM and LIME, ask supported questions, record a fictional review, reopen history and download a report. No installation is needed; an internet connection is required. |
| [Windows application](https://github.com/AichaMbongo/explaindr-capstone/releases/tag/windows-v1.1.0) | Extract the ZIP and open ExplainDR.exe. The model, answers, history and reports run on the computer without Python setup or commands. Core use works offline after installation. |
| [Interactive project demo](https://explaindr.vercel.app) | A quick guided introduction with illustrative grades and graphics, a fictional walkthrough and two assistant examples. |

For the online application, confirm that you will use fictional identities and permitted research images, then choose **Open research workspace**. It opens a fictional clinician account. **Workspace and research accounts** lets you switch to the administrator account. Patients have records, not login accounts.

Each browser has its own private online workspace. Keep its cookies to reopen saved work; clearing them or using another browser loses access. Records expire 30 days after their last saved change. Online limits are 3 MiB per image, eight images and twelve analyses per workspace. The Windows application retains its 10 MiB image limit. Online and Windows records do not automatically synchronise. See the [online application guide](online/README.md) for accounts, storage and limits.

## Why ExplainDR?

**An AI tool is only useful if people can actually access and use it.** In under-resourced settings in Kenya and across Africa, a model available online may still be out of reach when internet access is unreliable, data is costly, suitable devices are limited or installation requires specialist support. The ITU’s [Global Connectivity Report 2025](https://www.itu.int/itu-d/reports/statistics/global-connectivity-report-2025/) describes connectivity as a combination of availability, quality, affordability, devices and skills. A cloud-only service assumes several of these conditions are already in place.

ExplainDR addresses one practical part of this access problem: **its core workflow runs on the user’s computer after installation, without sending each retinal image to a cloud model or depending on a live internet connection.** Image grading, Grad-CAM and LIME, supported assistant answers, fictional patient history and report preparation can therefore remain available when the connection drops. Records are stored locally so a previous assessment can be reopened during a later visit.

The Windows download removes another barrier: users can extract the application folder and open ExplainDR without writing code or setting up Python themselves. Initial download and later updates still need a way to obtain the package, and local use still requires a compatible computer, electricity and retinal images. The online application allows access without installation where a connection is available; the downloadable application keeps the core workflow available when connectivity is unreliable.

The project is shaped around Kenyan screening-support needs, with early input from an ophthalmologist. Making AI accessible also means making it appropriate for the people using it. The present retinal data were collected outside Kenya, the assistant is English-only, and local clinical suitability has not been established. Offline access is a concrete deployment capability; claims of better care, lower costs or wider adoption require further evaluation.

## Clinical input into the design

An exploratory interview with an ophthalmologist on 20 October 2026 helped guide the project's early requirements. We discussed the existing assessment process, potential users, specialist access and what staff would need to understand before using AI outputs.

| What we learned | How it informed ExplainDR |
| --- | --- |
| Trained technicians and support healthcare workers could use image-based screening support where a specialist is unavailable. | We designed a workflow for trained staff to review fundus-image results, with clinical oversight. |
| A retinal photograph is one part of a broader clinical assessment. | The application keeps the suggested AI grade separate from the user's recorded assessment and notes. |
| Staff need to understand that AI can make mistakes and that its limitations must be communicated clearly. | The interface and documentation explain the prototype's boundaries and retain human responsibility for clinical decisions. |

This was early input from one specialist, rather than a review of the finished application. It does not establish grading accuracy, explanation usefulness or clinical approval. The chatbot was added later; its answers and trained routing experiments were not validated through this interview. The private transcript is not included in the public repository.

## Responsible development

The [responsible innovation plan](RESPONSIBLE-INNOVATION.md) explains who could benefit or bear risks, how stakeholders can influence the design, and how the project should handle model errors, privacy, accountability and computing resources. It brings together the safeguards already in the prototype and the engagement, evaluation and oversight still needed. The plan includes a fictional use scenario, a governance brief and a sustainability plan; it does not imply completed user consultation or approval for clinical use.

## What it does

| Feature | How it works |
| --- | --- |
| **Severity grading** | EfficientNet-B0 suggests one of five grades: No DR, Mild NPDR, Moderate NPDR, Severe NPDR or Proliferative DR. |
| **Visual explanations** | Grad-CAM and LIME highlight regions that influenced the prediction. These highlights do not confirm lesions or prove that the grade is correct. |
| **Screening knowledge assistant** | Supported questions are matched to fixed source-backed answers or authorised stored results. The answer library contains 51 research-enabled entries. |
| **Traceable answers** | Stored-result answers identify the relevant screening, eye, assessment and revision, showing which information was used. |
| **Screening history** | Patient and eye records, model results and clinician notes can be saved and reopened, locally on Windows or in the browser's private online workspace. Patients do not need login accounts. |
| **User roles** | Clinicians use the screening workflow; administrators manage application users. |
| **Reports** | A report brings together the stored result, clinician assessment and model identity. Windows provides native PDF saving; the online application downloads a PDF from the authorised stored assessment. |

The Windows application opens a desktop window connected to a bundled local Python service. The source version opens in a browser. The online adapter reuses the same checkpoint, image pipeline and fixed-answer collection on the hosted server. The experimental Gemma router does not control answers in either version.

## Understanding the visual explanations

The original photograph stays available for comparison. Grad-CAM provides a heatmap, while LIME highlights small image regions called superpixels. The two methods offer independent views of model influence to support human review.

![Illustrative comparison of the original fundus image, a Grad-CAM heatmap and LIME superpixel highlights, with guidance on interpreting model influence](figures/visual-explanations.png)

*Illustrative comparison of the three views. Highlighted regions show model influence, not confirmed lesions or a diagnosis.*

## How it works

1. Sign in as a clinician and select or create a fictional patient record for the demonstration.
2. Start a screening, select the eye and choose a local JPEG or PNG fundus image.
3. Review the suggested grade alongside the original photograph, Grad-CAM and LIME views.
4. Ask a supported question about a concept, explanation method or stored result.
5. Record a separate assessment, notes and next steps.
6. Reopen the screening history and report when needed.

The assistant can provide supported information, ask for clarification or decline a request. It does not diagnose the image, identify lesions from a heatmap, prescribe treatment or decide whether an individual patient should be referred.

## The assistant and NLP research

The working assistant uses conservative question matching, fixed answers and authorised record retrieval. It shows supporting sources or record details rather than generating new clinical advice.

<details>
<summary>See how the assistant answers</summary>

![The screening assistant matches a supported question, retrieves a fixed answer or authorised stored result, and answers, asks for clarification or declines the request](figures/assistant-answers.png)

*An illustration of the implemented flow. The Grad-CAM answer and its selected implementation source were checked against the answer library; the clarification and refusal examples match the current responses.*

</details>

We also explored **Gemma 3 1B with LoRA** for routing questions into eight categories, alongside a TF-IDF/logistic-regression baseline. Those models were studied separately from the working assistant.

| Router | Development questions correct / 19 | Macro-F1 |
| --- | ---: | ---: |
| Original pilot | 7 | 0.334325 |
| Eight-way control | 9 | 0.390476 |
| Balanced eight-way | 8 | 0.354762 |

The study used 81 training questions, 19 development questions grouped separately by semantic family, and eight additional unscored controls. The development questions were repeatedly inspected, so these results are not an independent final evaluation. Neither trained candidate was selected to control live answers.

The [model card](MODEL-CARD.md) explains the configurations and findings. [Experiment files](experiments/gemma/) include the plans, saved predictions, adapters and error analysis. Gemma base weights are not required to run the application and are not included.

## What we have tested

The core workflow ran successfully on Windows 11 in a clean Python 3.12.14 environment, with the application's external network connections and DNS requests blocked.

<details>
<summary>View the testing overview</summary>

![ExplainDR functional testing overview covering local inference, Grad-CAM and LIME, assistant behaviour, saved records and restart recovery, with 41 software checks and one 25.83-second CPU observation](figures/testing-overview.png)

*A summary of functional checks. The timing comes from one image with explanations included; application networking was restricted while local HTTP remained available.*

</details>

| Check | Result |
| --- | --- |
| Real image analysis | A local fundus image ran through the checkpoint and both explanation methods; the outputs were decoded and stored. |
| Assistant responses | A stored answer matched the selected eye's result, a definition returned sources and a prescribing request was refused. |
| Saved records | The exact result, checkpoint identity and fictional review notes survived restarting the service. |
| Invalid input | An all-black image produced a failed assessment with no suggested grade. |
| Browser workflow | Sign-in, dashboard counts, explanation controls, stored-result questions and the report view were checked. |
| Software checks | **41 tests passed**, covering record binding, sources, refusals and left/right-eye question handling. |
| Frontend build | The production build passed; local frontend assets are included. |

The test image took **25.83 seconds**, including explanation generation. This is one CPU observation, not a speed benchmark or evidence that the predicted grade was clinically correct.

The test restricted application networking while allowing local HTTP; the computer and browser were not physically disconnected. The original browser's **Print / save PDF** action timed out. The Windows application now uses a native Save PDF dialog, which passed a separate desktop check.

The later [Windows download checks](desktop/VERIFICATION.md) also verified the bundled runtime, assistant, history after restart and native PDF saving. These are functional checks on the development computer, rather than a clean-machine or clinical evaluation.

See the [verification report](VERIFICATION.md), [workflow results](evidence/offline-verification.json) and [test log](evidence/application-tests.txt) for the methods and evidence.

## Data and limitations

The official **APTOS 2019** audit covered 3,662 images. Some identical images had conflicting grades, so a final split was not accepted. This fresh preparation work did not train the included checkpoint; see the [audit findings](APTOS-AUDIT-FINDINGS.md).

<details>
<summary>Explore the dataset audit</summary>

![APTOS 2019 audit showing the five severity-class counts, identical-image groups, conflicting grades and preparation needed before a fresh split](figures/dataset-audit.png)

*Counts come from the retained audit of all 3,662 labelled images. The 30 groups with conflicting grades are included within the 123 duplicate-image groups.*

</details>

The retinal checkpoint and earlier notebook results are historical work. Their training partitions, checkpoint lineage and prior test exposure still need reconciliation. The existing IDRiD copy also has provenance and overlap limitations. A new independent grading benchmark or completed external validation is not claimed.

The development datasets were collected outside Kenya. Kenyan clinical performance, explanation usefulness and patient outcomes have not been established. Macular oedema assessment, autonomous diagnosis, treatment selection and patient-specific referral decisions remain outside scope.

Further details are in the [model card](MODEL-CARD.md), [retinal data card](DATA-CARD-SEVERITY.md) and [assistant data card](DATA-CARD-ASSISTANT.md). Software checks do not replace clinical validation.

## Getting started

### Windows application

1. [Download ExplainDR for Windows](https://github.com/AichaMbongo/explaindr-capstone/releases/download/windows-v1.1.0/ExplainDR-Windows-1.1.0-x64.zip) (64-bit ZIP).
2. Choose **Extract all** and keep the whole extracted folder together. Use a short local folder such as `C:\ExplainDR` to avoid Windows path-length limits; do not run the app inside the ZIP preview.
3. Open **ExplainDR.exe**. No separate Python installation or commands are needed.
4. Sign in using a fictional account below, then select a permitted fundus image.

The first download needs connectivity; the core workflow then runs locally. Records are kept in `%LOCALAPPDATA%\ExplainDR` and remain available after the app closes. The package does not include retinal datasets or existing patient records. Use fictional identities for the demonstration.

This is a portable research build, rather than a Windows installer. It has no project code-signing certificate; follow your organisation's device policy. See the [Windows guide](desktop/README.md) for checksums, record storage, reports and updates.

### Run from source

Use **Python 3.12**. From the project root, run these Windows PowerShell commands:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-offline-tested.txt
.venv/Scripts/python.exe scripts/start_demo.py
```

Installation requires internet access. The prebuilt frontend and retinal checkpoint are included. Open **http://127.0.0.1:8000** after starting the service.

| Demo account | Username | Password |
| --- | --- | --- |
| Clinician | `clinician` | `DemoClinician123!` |
| Administrator | `admin` | `DemoAdmin123!` |

A new demo database contains these fictional accounts and one empty patient record, with no seeded predictions. Use fictional records and a fundus image you have permission to use. Raw retinal datasets are not included.

Try asking:

- “What did the model predict for the right eye?”
- “What does mild NPDR mean?”
- “What does Grad-CAM show?”

After a stored-result answer, ask “Which information from the screening result did you use to formulate your answer?” to see what it used.

Local records are stored under `.runtime/`, which is excluded from version control. Use `--data-dir` to choose another demonstration folder or `--port` to change the local port. This paragraph describes the source launcher. The downloadable Windows build keeps its records in the separate per-user folder described above. The older 1.0.0 installer is not the current download.

## Running the checks

With the environment installed:

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s app/tests -v
.venv/Scripts/python.exe -B scripts/verify_saved_experiments.py
.venv/Scripts/python.exe -B scripts/verify_offline.py --image "C:/path/to/permitted-fundus-image.jpg"
```

The last command starts the application with external networking guarded, uses temporary fictional records and removes them afterwards. It does not add the image or generated image-containing PDF to the project. Saved-experiment verification checks existing predictions and hashes; it does not run new Gemma inference.

To rebuild the frontend, use a Node.js version supported by Vite 8, then run `npm ci` and `npm run build` inside `app/frontend/`. Gemma research requires separate base-model access and additional dependencies; see the experiment documentation.

## Project files

| Folder or file | Contents |
| --- | --- |
| [Backend](app/backend/) · [Frontend](app/frontend/) | Application code |
| [Retinal checkpoint](app/backend/models/weighted_best_model.pth) | Historical EfficientNet-B0 weights used by the prototype |
| [Notebooks](notebooks/) | Historical training, fresh data preparation and Gemma pilot work |
| [NLP experiments](experiments/gemma/) | Labels, development partitions, results and candidate adapters |
| [Evidence](evidence/) | Audits, environment details, verification results and logs |
| [Tests](app/tests/) · [Scripts](scripts/) | Software checks, launcher and verification routines |
| [Figures](figures/) | Project overview and development illustrations |
| [Windows application](desktop/) | Desktop launcher, packaging and download verification |
| [Online showcase source](showcase/) | Static website and illustrative browser walkthrough |
| [Model card](MODEL-CARD.md) · [Retinal data card](DATA-CARD-SEVERITY.md) · [Assistant data card](DATA-CARD-ASSISTANT.md) | Methods, data and limitations |
| [Responsible innovation plan](RESPONSIBLE-INNOVATION.md) | Stakeholders, benefits and risks, governance, privacy and sustainability |
| [Assembly notes](ASSEMBLY-NOTES.md) · [File manifest](FILE-MANIFEST.json) | Package history and file checksums |

Raw datasets, patient databases, private interviews, credentials, installed dependencies, the older installer and Gemma base weights are excluded. [Third-party notices](NOTICE.txt) accompany the research adapters. [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) records imported files; [FILE-MANIFEST.json](FILE-MANIFEST.json) records the packaged files.

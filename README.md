# ExplainDR

**An Offline Explainable AI Prototype for Diabetic Retinopathy Severity Grading with a Clinical Knowledge Assistant**

AI Research Foundations capstone — Kenya Cohort 1. Submission snapshot: 2 December 2026.

**Team:** Aicha Zindamoyen and Paul Kweyu, Teaching Assistant, Strathmore University.

ExplainDR explores local retinal-image analysis for settings with unreliable internet. Clinicians can review a suggested DR severity grade, inspect Grad-CAM and LIME explanations, save their own assessment and ask a bounded assistant about supported concepts or stored outputs. The prototype is for research evaluation; clinical validation has not been conducted.

## Start here

| Material | Contents |
| --- | --- |
| [Model card](MODEL-CARD.md) | Actual inference configuration, training evidence, NLP experiments, results and limitations |
| [Retinal data card](DATA-CARD-SEVERITY.md) | APTOS/IDRiD roles, duplicate conflicts and unfinished split decisions |
| [Assistant data card](DATA-CARD-ASSISTANT.md) | 100 approved labels, 81/19 pilot split, eight controls and 51 fixed answer entries |
| [Verification](VERIFICATION.md) | Checks performed on this assembled package and their scope |
| `notebooks/` | Sanitised historical training, fresh data preparation and Gemma pilot notebooks |
| `experiments/gemma/` | Frozen labels, saved experiments, candidate adapters and error analysis |
| `app/` | Selected backend/frontend source and retinal checkpoint |
| `figures/` | Proposed workflow illustration and earlier integrated-assistant development screenshot |

The image classifier is implemented. The working assistant uses fixed, source-backed answers and authorised record retrieval. Gemma/LoRA routing was trained and evaluated separately; its performance did not justify putting it in control of live answers. This distinction is part of the research findings.

## Run the local demonstration

**Verified environment:** the core local workflow passed on 2 December using a clean Python 3.12.14 environment, with the application's external connections blocked. The earlier Python 3.14 library-loading blocker was resolved for this run through a clean installation; Windows security settings were not changed. Browser Print / save PDF remains unverified. See [the verification record](VERIFICATION.md).

Internet is needed to install dependencies. Afterwards the normal demo loads the included retinal checkpoint and assistant files locally. The Gemma base model is optional research material and is not required to run this demo.

With Python 3.12 selected, create a separate environment and run these commands from this folder:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-offline-tested.txt
.venv/Scripts/python.exe scripts/start_demo.py
```

Open **http://127.0.0.1:8000**. The prebuilt frontend is included. Use `clinician` / `DemoClinician123!` or `admin` / `DemoAdmin123!`. These are public **fictional demo accounts**, created only for a new demo database; change them before any other use. One empty fictional patient record is created, with no seeded predictions. Patients do not log in.

Sign in as the clinician, select the fictional record, start a screening session, choose the eye, select a locally available fundus image you have permission to use, and run analysis. Review the suggested grade and visual explanations, try a supported assistant question, then record a fictional assessment and open the report. The report screen includes **Print / save PDF**; the report view was verified, but the print action timed out in the in-app browser.

Local demonstration data are stored under `.runtime/`. Do not commit this folder. Use `--data-dir` to select another new demonstration folder and `--port` to change the local port. The service binds only to this computer. It is not configured as a public clinical service.

To rebuild the frontend, install a Node.js version supported by the included Vite version, then run `npm ci` and `npm run build` inside `app/frontend/`. React 19/Vite 8 are used. See the verification record for the exact environment used here. Optional Gemma experiments require the separately authorised base model and additional packages in `requirements-chatbot.txt`; they are not a one-command reproduction of every historical Colab session.

## Check the package

```powershell
python -B -m unittest discover -s app/tests -v
python -B scripts/verify_saved_experiments.py
python -B scripts/verify_offline.py --image "C:/path/to/permitted-fundus-image.jpg"
```

The final command creates and removes temporary fictional records, exercises the local service and writes evidence under `evidence/`. It blocks external socket connections in the application process while allowing local HTTP. It does not disconnect your computer from the internet. Raw retinal images and the generated image-containing PDF are not added to the submission.

## Evidence boundaries

Historical retinal scores are preserved with their provenance limitations; no new independent grading benchmark is claimed. The fresh official APTOS audit stopped on identical-image label conflicts before training. The NLP development set was repeatedly inspected; its scores are not a final independent test. Source-backed answer checks are not a clinician usability study. No Kenyan patient performance, lesion localisation validation or facility evaluation is claimed.

`SOURCE_MANIFEST.json` records selected imported file hashes. `FILE-MANIFEST.json` records the final assembled files. [Assembly notes](ASSEMBLY-NOTES.md) identify submission-specific changes. Raw datasets, patient databases, private interviews, credentials, dependency folders, the old installer and Gemma base weights are excluded.

# Submission assembly notes

Prepared 2 December 2026 from the existing local ExplainDR application, saved Gemma experiments and capstone preparation records. The original development application and research evidence were left unchanged.

## Selection and changes

- Selected application source, tests and retinal checkpoint were copied into `app/`. The source manifest records their imported hashes.
- `app/backend/runtime_paths.py` gained an `EXPLAINDR_DATA_DIR` override so the demo and verification can use isolated writable folders. Its original default behaviour remains available. No inference, answer-library or source-hashed implementation file was changed.
- `scripts/start_demo.py` launches the normal FastAPI app on loopback, enables its research assistant and creates public fictional accounts plus one empty fictional patient record only for a new demo database. No fake predictions are seeded.
- `scripts/verify_offline.py` adds a bounded local verification exercise; the actual failure is documented rather than replaced with synthetic predictions.
- `scripts/verify_saved_experiments.py` checks selected saved research results without loading Gemma. Historical experiment scripts are preserved; some refer to their original research workspace or Colab restoration paths and are not advertised as self-contained launchers.
- The frontend was rebuilt from the copied current source. Installed development dependencies were reused temporarily; dependency folders are excluded from the distributable.
- Notebook outputs, execution counters, widget metadata and attachments were removed. Notebook code is historical/research material; installing or executing it is a separate action. No claim is made that every historical cell runs unchanged today.
- New model/data cards and README distinguish implemented functionality, experimental candidates, historical scores and missing validation. Retinal data audit notes are retained with small metadata-only reports.

## Exclusions and review

Raw retinal datasets, local patient databases, private interviews, email records, tokens, virtual environments, dependency folders, the old installer and Gemma base weights are excluded. The two figures are labelled as proposed workflow and historical development evidence, respectively; they are not evidence of a successful 2 December full-flow run.

The final file manifest records hashes of distributable files. The imported source manifest is historical provenance and will differ for intentionally edited/additional files. It should not be mistaken for the final archive manifest.

The existing application repository is private. This clean package is prepared separately so public submission need not expose its private planning history. Public availability must be checked after upload; a local ZIP alone does not satisfy the submission form's public-link requirement. No form submission has been made by this preparation step.

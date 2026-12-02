# Reproducing severity-data preparation

The October 2026 preparation notebook downloads the original labelled APTOS competition data into temporary Colab storage, audits labels/files, groups identical decoded images and blocks splitting when conflicts are unresolved. Large datasets are not stored in Google Drive. Credentials belong in Colab Secrets, not notebook code or shared output. Follow the dataset publisher's own access and use conditions.

Run [the preparation notebook](notebooks/ExplainDR_Severity_Data_Preparation.ipynb) in your own authorised Colab session. The portable audit routine is [prepare_severity_data.py](research_scripts/prepare_severity_data.py). Original files are retained unchanged. Do not skip the conflict gate or choose labels using model predictions.

The retained APTOS audit in `evidence/aptos_audit/` contains metadata only. [The findings](APTOS-AUDIT-FINDINGS.md) explain why a final split was not accepted. The retained local IDRiD-labelled inventory is under `evidence/idrid_audit/`; its publisher provenance is not independently confirmed. Dataset identity, namespaced filenames, duplicate conflicts, near duplicates and patient overlap require review before training claims are made.

No fresh cleaned training split or new retinal checkpoint resulted from this pipeline. `notebooks/Historical_ExplainDR_Training.ipynb` is separate historical work, not the execution record of the fresh audit. See [the data card](DATA-CARD-SEVERITY.md) and [model card](MODEL-CARD.md) for that distinction.

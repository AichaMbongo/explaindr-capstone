# ExplainDR assistant data card

Version 1.1, 2 December 2026. This card covers the approved question inventory, frozen development pilot and implemented answer collection. It supersedes the October starter description for this submission.

## Purpose and provenance

The question collection supports research on routing clinician questions to eight categories: grade information, explanation information, recorded results, assessment status, workflow help, system scope, referral references and unsupported requests. Questions were project-authored with AI assistance. They are not observed clinician questions, interview quotations or real patient conversations. The collection is English only and is too small to establish coverage of Kenyan clinical language.

Aicha Zindamoyen approved 100 question/category labels on 2 November. The inventory and its review fields are retained in `experiments/gemma/approved_100_question_labels_20261102.jsonl`. Approval concerns category labels, not medical correctness of every possible answer or clinical deployment.

## Question partitions and exposure

The frozen pilot CSV contains 81 training questions, 19 validation/development questions and eight separate ambiguous or combined challenge controls. Controls have no invented single-category truth. Related semantic families remain together across training and development. The split manifest and source SHA-256 checks are in `experiments/gemma/initial_pilot/`.

The 19 development questions have been used in repeated comparisons and error analysis. They cannot serve as a genuinely independent final test. Family grouping reduces one form of leakage but cannot make this author-created collection representative. Final independent question collection and clinical language review remain unfinished.

The approved JSONL's original `split` and `training_enabled` fields describe its approval-stage state. The later frozen CSV and manifest describe the actual pilot allocation; these distinct stages are preserved rather than rewriting historical files.

## Answer collection and record context

`app/backend/chatbot/data/answer_library.json` contains 51 fixed, research-enabled entries in release `research-library-v3-20261107`. Each entry carries answer text, supported question variants, category, claim/source references and verification metadata. Source checks include publication/version metadata and hashes for relevant implementation files. Full external articles are not redistributed.

Clinical references, research-method explanations and system documentation have different evidence roles. Automated source checks are not a clinical expert endorsement. The library declares `clinical_validation_status=not_conducted` and `clinical_use_enabled=false`. Earlier October draft answers remain historical working material and are not silently relabelled as approved.

Authorised stored-result answers are produced separately from the saved screening context. The application supplies user identity, encounter, assessment, selected eye and revision. A question cannot grant access or replace those fields. Source follow-ups require an appropriate preceding reference answer. Missing evidence/context, unsupported commands and patient-specific diagnosis/treatment requests are clarified or refused. The assistant does not identify lesions from an uploaded image or infer why a score is low without recorded supporting evidence.

## What has been measured

Saved Gemma experiments report development routing accuracy, macro-F1, category errors and guarded answer coverage. These measure distinct things and do not establish clinical answer accuracy. Neither trained candidate controls the live assistant.

The current 41-test software regression suite checks all 100 approved development questions against intended supported responses/refusals with synthetic context: 89 supported and 11 refused. It also checks follow-up scope, multipart boundaries, stale selections and source drift. These checks reuse development examples and explicit fixtures; they are not an independent evaluation or a user study.

During the real network-restricted workflow test, a symmetric wording gap was found in stored-grade queries. Mirrored left/right-eye variants of existing bounded queries are now accepted in the software and marked `eye-variant:` in provenance. The frozen approved inventory, pilot split and training labels were not expanded or changed. The actual right-eye stored answer, a sourced definition and a treatment refusal passed the local API test; the stored answer was also checked in the browser. This is a functional check, not new independent NLP accuracy or clinical validation.

## Privacy, access and limitations

The submission includes question text, annotations, fixed answer summaries, experiment metadata and synthetic software tests. No real patient records, clinical chat logs, interview recordings or access credentials are included. The application creates local records during a demonstration; these are excluded from the archive. Sensitive data should not be typed into a public demonstration.

Project-authored material and external references retain their applicable rights. No blanket licence is assigned to the reference articles or datasets. Gemma-derived adapter use is subject to the accompanying Gemma notices and terms. Review [the model card](MODEL-CARD.md) for saved results, runtime boundaries and unfinished evaluation.

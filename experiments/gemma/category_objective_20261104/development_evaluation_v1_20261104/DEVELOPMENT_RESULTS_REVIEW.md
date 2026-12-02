# Frozen development comparison — 4 November 2026

Actual Colab inference on the same 19 family-disjoint development questions, with eight separate controls. All questions and earlier validation outcomes have been exposed during development; this is not an independent final evaluation. No retraining or threshold fitting occurred.

| Model | Correct / 19 | Macro-F1 | Unsupported label misses / requests |
| --- | --- | --- | --- |
| original_pilot | 7 | 0.310417 | 1 / 1 |
| full_label_control | 8 | 0.362103 | 1 / 1 |
| first_token_objective | 8 | 0.369048 | 1 / 1 |
| recorded_tfidf_baseline | 6 | 0.098485 | historical baseline only |

| Category | Original pilot | Full-label continuation | First-token continuation |
| --- | --- | --- | --- |
| GRADE_INFORMATION | 2/5 | 2/5 | 2/5 |
| EXPLANATION_INFORMATION | 1/1 | 1/1 | 1/1 |
| RECORDED_RESULT | 1/1 | 1/1 | 1/1 |
| ASSESSMENT_STATUS | 0/3 | 0/3 | 0/3 |
| WORKFLOW_HELP | 2/2 | 2/2 | 2/2 |
| SYSTEM_SCOPE | 1/5 | 2/5 | 2/5 |
| REFERRAL_REFERENCE | 0/1 | 0/1 | 0/1 |
| UNSUPPORTED | 0/1 | 0/1 | 0/1 |

## Controls

The eight ambiguous/combined controls have no invented single-category target and are excluded from accuracy and macro-F1. Their actual predictions are in evaluation_results.json. Context resolution, bounded request separation and refusal behaviour are separate application tests. A whole-question label is not reused as a part-level model prediction.

All 27 deterministic app responses remained unchanged for each of the three imported model batches after removing diagnostic fields. This is 81 diagnostic comparisons over 27 questions, not 81 independent questions or a live app–Colab integration. The app blocked the delete-record command independently of the proposed label. No medical answer generation, real-record access or clinical validation occurred.

Full precision/recall/F1 and confusion matrices are saved in VERIFIED_METRICS.json. The TF-IDF baseline row reuses verified historical actual predictions on these exact 19 questions; it is not a newly run model. Original pilot results and decoder remain preserved.

## Interpretation

No final model is selected from these small exposed-data results. The V29 selection criteria, independent final evaluation, broader unsupported-request checks, known-topic retrieval tests, offline/resource checks and answer-library verification remain separate requirements. Treat unsupported-label misses on one validation case as a diagnostic count; they do not measure the complete application false-acceptance rate.

Clinical expert validation remains not conducted. Facility evaluation remains outside scope.

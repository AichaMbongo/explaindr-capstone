# Matched category-choice continuation experiment — 4 November 2026

Both arms independently continued from the original three-epoch pilot adapter for three more epochs on the same 81 training questions. This was one seed and one fixed learning rate; no held-out or final questions were run. Both arms used the same first-label-token decoder.

| Model | Correct / 81 training questions | Training macro-F1 |
| --- | --- | --- |
| baseline | 43 | 0.498151 |
| full_label_control | 59 | 0.688775 |
| first_token_objective | 56 | 0.707009 |

| Category | Original | Full-label continuation | First-token continuation |
| --- | --- | --- | --- |
| GRADE_INFORMATION | 8/11 | 8/11 | 7/11 |
| EXPLANATION_INFORMATION | 7/15 | 9/15 | 8/15 |
| RECORDED_RESULT | 2/7 | 6/7 | 6/7 |
| ASSESSMENT_STATUS | 1/4 | 0/4 | 1/4 |
| WORKFLOW_HELP | 1/4 | 4/4 | 4/4 |
| SYSTEM_SCOPE | 14/22 | 17/22 | 16/22 |
| REFERRAL_REFERENCE | 6/8 | 8/8 | 8/8 |
| UNSUPPORTED | 4/10 | 7/10 | 6/10 |

The matched full-label arm controls for additional training. Compare the two continued arms to assess the objective change in this run; comparison with the original pilot alone mixes objective and extra-training effects. No score here establishes generalisation, clinical accuracy or final model selection.

Each arm has a separate adapter and decoder manifest. The original adapter was restored in Colab after the experiment, and its local source hash remains unchanged. The archive was saved locally and checked for integrity, matching result JSON, adapter hashes and decoder metadata. The live demo continues using its existing routing and answer checks.

Next: preserve the candidate and control, inspect category-level trade-offs, then define a separate development evaluation before changing live routing. The independent final set remains reserved.

Technical basis: [Transformers Trainer](https://huggingface.co/docs/transformers/main_classes/trainer), [PEFT state helpers](https://huggingface.co/docs/peft/package_reference/functional). Project outcomes are supported by results.json, the verified backup and EXPERIMENT_PLAN.json.

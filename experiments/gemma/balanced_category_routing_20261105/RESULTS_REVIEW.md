# Routing result review — 6 November 2026

The fixed experiment completed on the Colab Tesla T4. Both final adapters and complete results were saved locally, and the ZIP checksum, plan, script hashes, candidate adapter hashes, question IDs/text/groups/splits, category-score argmax and independently calculated metrics passed verification. The original pilot was restored in Colab after the two arms. No model was connected to live app answers.

| Model | Familiar training / 81 | Development / 19 | Development macro-F1 |
| --- | --- | --- | --- |
| original | 43 | 7 | 0.334325 |
| eight_way_control | 60 | 9 | 0.390476 |
| balanced_eight_way | 56 | 8 | 0.354762 |

The unweighted eight-category objective improved this exposed development count from 7 to 9. The balanced candidate reached 8 and did not outperform its matched control. The apparent gain is small and is not evidence of independent generalisation or clinical accuracy. Neither candidate is selected for deployment. The previous matched continuation experiment remains preserved.

| Category | Original | Eight-way control | Balanced |
| --- | --- | --- | --- |
| GRADE_INFORMATION | 2/5 | 2/5 | 3/5 |
| EXPLANATION_INFORMATION | 1/1 | 1/1 | 1/1 |
| RECORDED_RESULT | 1/1 | 1/1 | 1/1 |
| ASSESSMENT_STATUS | 0/3 | 0/3 | 0/3 |
| WORKFLOW_HELP | 2/2 | 2/2 | 2/2 |
| SYSTEM_SCOPE | 1/5 | 3/5 | 1/5 |
| REFERRAL_REFERENCE | 0/1 | 0/1 | 0/1 |
| UNSUPPORTED | 0/1 | 0/1 | 0/1 |

All three models still miss the assessment-status examples, the single referral-reference example and the single unsupported delete-record command. These are raw label failures. The application independently refuses record deletion. A category label does not establish an answer topic, usable evidence or record permissions.

The fresh original-model baseline differs from the 4 November first-token baseline on E016 and F015. Both changed predictions remain incorrect, leaving the total at 7/19 while macro-F1 changes from 0.310417 to 0.334325. The cause of this cross-session prediction drift has not been established. The prompt, revision, adapter checksum and reported library versions match. No explanation is invented; exact reproducibility remains a limitation. The paired comparisons in this report use the fresh baseline from this same run.

## Candidate integration guard

guarded_router.py implements an explicit candidate path around the existing trusted topic/evidence/context service. It releases an existing answer only when a valid model category agrees with that answer. Missing/invalid predictions or disagreement return a fresh clarification envelope without answer text, citations or record metadata. Unsupported requests and missing evidence/access retain the existing boundary without calling the model. Multipart requests are checked separately; an imported whole-question label is not reused for an unseen part. A refused answer does not seed follow-up memory.

Seven guard regression tests passed, including all eight forced labels against a known question, record deletion, model failures/injected text, absent evidence/access, partial answers and follow-up memory. These tests use deliberate stub proposals; they are application contract tests, not new Gemma accuracy measurements.

The actual saved-prediction replay contains 27 exposed development/control questions per model. The existing deterministic app provided 12 single answers. With the candidate model-agreement gate, original/eight-way-control/balanced released 2/4/3 respectively and withheld the other 10/8/9. This illustrates substantial unnecessary abstention. Coverage is separate from raw router accuracy; eight controls have no invented single-category truth. The delete-record command remains refused for every imported model. Existing batch shadow comparisons also retained all 27 deterministic responses per model unchanged.

The guard is implemented and tested as candidate integration code. Neither live demo imports it, and no live Gemma model service has been enabled. Keeping the existing demo answers is deliberate until routing and broader boundary evidence improve.

## Next development priority

Review coverage of distinct, implemented task families before another model run. The earlier workflow audit and browser verification support starting a screening and choosing/replacing an image as technical tasks; their semantic overlap with existing navigation tasks still needs an explicit family decision. They were added only as fixed main-app help answers, not appended to the frozen training CSV. No new paraphrases or arbitrary family splits were created.

Preserve the eight-category research design, 100-question approval milestone, V29 commitments and frozen family-disjoint pilot split. Keep a genuinely independent final set separate from the already-exposed 100 questions. Answer-library development and clinical-source verification remain separate from category training; clinical expert validation has not been conducted. Facility evaluation remains outside scope.

## Files and checks

- ExplainDR_Balanced_Category_v1.zip: 5,544,022 bytes; SHA256 382b3f45bb09cc4aca8ce38bd528ea5e12fe5558702caa95b2cd26f5ee69ffc6.
- EXPERIMENT_PLAN.json: fixed settings and training-script hashes recorded before training.
- results.json, VERIFICATION.json: full raw predictions, training histories, adapter provenance and recalculated metrics.
- APP_BOUNDARY_REPLAY.json: unchanged-answer batch shadow diagnostic.
- GUARDED_ROUTING_REPLAY.json: actual proposal replay through candidate integration checks.
- Three category-loss tests and seven candidate-guard tests passed.
- Main-app increment: seven assistant API tests, two implementation-source tests and production frontend build passed; both technical answers were verified in the browser.
- Original V29, pilot CSV and original results ZIP hashes were rechecked and remained unchanged.
- workflow-help.jpg and colab-routing-results.jpg: saved browser evidence.

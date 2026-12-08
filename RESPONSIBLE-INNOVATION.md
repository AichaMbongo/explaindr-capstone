# Responsible innovation plan

ExplainDR explores how trained healthcare workers could review diabetic retinopathy predictions where specialist access and internet connectivity are limited. Its value depends on more than producing a grade: users must understand the limitations, the correct record must be used, and people affected by future use must have a say in its design.

This plan covers the current research prototype and the work needed before any wider study. Existing safeguards are identified separately from planned reviews and procedures. It does not authorise clinical use or claim that the proposed engagement has already taken place.

## Purpose and intended impact

### Online and offline access

The Windows package provides the core workflow without internet after installation. The separate online application makes the same model and screening workflow available without installation where connectivity is available. Offering both does not remove hardware, electricity, language or local model-validity barriers. Neither route has been approved for patient care.

Online visitors confirm that they will use fictional identities and permitted research images. Each browser receives a separate workspace with signed HTTP-only cookies and account roles; private snapshots are stored in Cape Town, South Africa, and expire 30 days after their last saved change. Images and records are not public website assets. Clearing cookies or switching browsers loses workspace access. This bounded research mechanism is not a production patient-record identity service, and online records do not automatically synchronise with Windows records.

The team remains responsible for keeping credentials out of source and logs, checking release behaviour and explaining limits. Conditional storage writes reject stale updates rather than silently replacing acknowledged records; storage failures return an error. Research limits bound image size, analysis count and stored data. The plan has not been upgraded. Future institutional use would require a separate review of cross-border storage, identity, retention, security, support and costs with the relevant local stakeholders. The present permission covers fictional research workspaces, not real patient records.

ExplainDR combines local image grading, Grad-CAM and LIME views, a bounded screening knowledge assistant, and a separate human assessment. The intended contribution is to make model outputs and their limitations easier to examine when connectivity is unreliable. Possible later benefits include more accessible screening support and better-informed review, but neither improved patient outcomes nor faster clinical referral has been demonstrated.

The present evidence supports a narrower claim: the application can load its model locally, process a permitted image, show explanations, return supported information and retain a fictional assessment. The [verification report](VERIFICATION.md) records those functional checks. Independent grading performance, explanation usefulness and performance in Kenyan clinics remain open research questions.

The retinal model uses data collected outside Kenya. Local relevance comes from the problem and intended users; it does not make the model representative of Kenyan patients, cameras or working conditions. The small, English-only question collection also needs broader language and task coverage. Future work should measure errors and burdens as carefully as intended benefits.

## People affected and how they can influence the project

Power ratings below are planning judgements about influence over the proposed system, not findings from a completed stakeholder study. They help identify whose views could otherwise be overlooked.

| Stakeholder group | What matters to them | Possible risks or burdens | Influence over decisions | Engagement and current status |
| --- | --- | --- | --- | --- |
| People living with diabetes and their representatives | Clear information, privacy, affordable access and an opportunity to question results. | False reassurance, unnecessary worry, additional visits or costs, and exclusion because of language, disability or device availability. | Usually low influence over technical choices, despite bearing the consequences of errors. | Plan a plain-language review with patient representatives before any patient-facing study. Ask what explanations and limits they understand and what burdens they anticipate. No direct patient engagement is claimed. |
| Nurses, trained screening staff and ophthalmologists | Useful information, manageable workload, clear responsibility and a reliable way to question a result. | Automation bias, confusing heatmaps, wrong-eye information, added documentation and unrealistic expectations of non-specialist staff. | Medium influence over daily use; specialists may have higher clinical authority. | One exploratory ophthalmologist interview informed early requirements. Plan a structured review of the finished prototype with trained staff, including deliberately incorrect and incomplete examples. The initial interview did not validate the assistant or model. |
| Clinic leadership, IT staff and institutional oversight teams | Affordable equipment, maintainable software, accountable data handling and a workflow they can support. | Security incidents, maintenance costs, power interruptions, unsupported hardware and responsibility without sufficient resources. | High influence over procurement, access and any future study or deployment. | Plan an infrastructure and governance discussion before choosing a clinical site or collecting clinical records. No clinic deployment agreement, institutional approval or maintenance commitment is claimed. |
| Developers, dataset providers and computing-service providers | Reproducible research, appropriate attribution, permitted data use and feasible computing demands. | Unclear licensing, misleading claims, repeated training costs and reliance on services or hardware that others cannot access. | High influence over models, data selection and releases. | The project team maintains source, model and data records. Dataset authenticity and permissions require continued review; providers have not endorsed this prototype. Record concerns and resulting decisions alongside each version. |

An engagement record should state who took part, what they were asked, what concerns they raised, what changed and what remained unresolved. Proposed engagement is voluntary and must follow the relevant institutional process. Participation should be accessible and should not depend on accepting the tool. Patient representatives and frontline staff should be able to challenge the project’s assumptions before technical choices become fixed.

## A possible future use scenario

*The following is a fictional scenario for examining benefits, risks and power. It is not a report of deployment or a description of an approved clinical workflow.*

At a diabetes clinic in a Kenyan county town, a trained nurse prepares for a research demonstration of ExplainDR. The internet connection has been unreliable that morning, so the application and its model have already been installed on a clinic laptop. An ophthalmologist joins the review later. The demonstration uses a fictional record and an image whose use is permitted.

The nurse chooses the right eye and opens a suggested severity grade beside the original photograph. A bright area on the heatmap catches her attention. She asks the assistant what Grad-CAM shows. It returns fixed information explaining model influence and its limits, rather than naming a lesion. The nurse records that the highlighted area does not, by itself, justify accepting the grade.

The ophthalmologist notices that another example has a poor photograph and discusses why an apparently confident result could still be wrong. They keep their own assessment separate from the model output. A patient representative asks whether people might mistake the display for a confirmed diagnosis, and whether another appointment would impose transport costs. Those questions change the wording and the evaluation plan.

The clinic manager asks who would maintain the laptop and handle a lost device. The team records these as unresolved conditions for future work. The demonstration ends with a review of errors, workload and access, rather than a decision to use the prototype for patient care. The nurse’s practical concerns and the representative’s questions carry weight alongside the developers’ technical results.

## Benefits, risks and governance responses

The priorities below reflect possible consequences, not measured incidence or a quantified clinical risk assessment. The project team is responsible for current research releases. Clinical and institutional roles apply only if a future study is formally arranged.

| Potential benefit or risk | Who gains or bears the burden | Current protection or evidence | Further response and responsible role |
| --- | --- | --- | --- |
| Local analysis could reduce dependence on an available internet connection. | Staff and communities with unreliable connectivity could benefit; a clinic would bear equipment and power costs. | Model loading and the core workflow passed an application-network-restricted test with local HTTP available. | The project team should test intended laptops, installation/recovery needs and realistic power conditions. A future clinic and its IT team would decide whether the resource burden is acceptable. |
| Explanations and sourced information could make outputs easier to examine. | Staff could gain context; people with diabetes could benefit from better review. | Original images, explanation limits, fixed sources and separate human assessments are available. | The project team should arrange a structured review that tests whether users recognise questionable outputs. Count misunderstanding and added workload, not just positive feedback. |
| A wrong grade or misleading highlight could create false reassurance or unnecessary concern. | People with diabetes would bear possible harm; staff could face difficult decisions or extra work. | The prototype labels outputs as suggestions. Heatmaps do not confirm lesions; the input heuristic is not a validated gradability assessment. | Keep current use within research demonstrations. Before broader study, resolve checkpoint/data issues, evaluate per-grade errors and image quality, and agree review and escalation procedures with qualified clinical reviewers. |
| Data or model differences could make performance unequal across patients, cameras or clinics. | Underrepresented groups and low-resource clinics could bear more errors. | Data cards disclose international data, unresolved duplicate conflicts and the absence of Kenyan validation. | The research team should document available population/device information and missing attributes, assess meaningful subgroups where supported, and avoid claiming fairness when suitable data are unavailable. |
| An assistant could return an unsupported answer or the wrong eye’s result. | Staff and people whose records are being reviewed could be misled. | The live assistant uses bounded matching, fixed answers, source checks and selected record/eye/revision context. Unsupported requests can be refused or clarified. Gemma experiments do not control live answers. | Developers should preserve these boundaries, test new phrasings and mismatched or stale selections, and withhold answers when supporting context is missing. A trained router needs separate evidence before integration. |
| Local records or screenshots could expose personal information. | People whose data are recorded bear the privacy risk; device operators and institutions would bear response duties. | The public package excludes patient databases and private interviews. Demonstrations use fictional identities; runtime records are excluded from Git. | Demo operators should control physical access and avoid identifiable material. The team should review privacy, retention, access and recovery before any real-data proposal. Local storage alone is not encryption or a privacy guarantee. |
| Computing and maintenance demands could shift costs to clinics or communities. | Users pay for electricity and equipment; computing infrastructure and equipment supply chains also carry burdens. | A small image architecture, a LoRA research approach and one CPU timing are documented. | The team should record resource use, reuse compatible equipment, limit unnecessary reruns and include affected users in resource decisions. No carbon, water or cost saving is claimed. |

## Governance brief

ExplainDR is a research prototype for exploring local retinal-image review and bounded information support. The fictional scenario shows that a nurse, a specialist, a patient representative and a clinic manager may judge the same output differently. Their concerns must shape the project alongside model scores.

Potential benefits include access to analysis when internet service is unreliable and clearer discussion of model outputs. Patients and staff could benefit, while clinics would bear equipment, training and maintenance costs. Important risks include a misleading grade, overinterpretation of a heatmap, an unsupported answer and exposure of locally stored information. People with diabetes may bear these harms despite having little influence over technical design.

The present boundary is research use. The assistant does not diagnose images, prescribe treatment or make individual referral decisions. Existing controls include active user roles, separate recorded human assessment, fixed source-backed answers and binding stored-result questions to the selected eye and revision. The project team must preserve these controls when changing the software and describe known limitations with each release.

Further safeguards require work rather than a disclaimer. Before a broader study, the team should resolve dataset and checkpoint provenance, establish independent performance, review explanation usefulness and agree a practical incident process. A future institution would need to assign clinical oversight, information stewardship, retention, access and maintenance responsibilities before real records were introduced. These appointments and approvals have not been made.

Concerns should lead to a documented response: pause the affected feature, preserve non-identifying technical evidence, investigate, correct and repeat the relevant checks. Publication should distinguish an intended benefit from a measured result. A defect affecting trust or record association should be communicated clearly, with an identified version and corrective action.

## Data handling and accountability

### Current research boundaries

- Use fictional identities for demonstrations and only images whose use is permitted. Do not upload clinical records, private transcripts or identifying screenshots to the public repository or showcase.
- The public website uses an illustrative record and graphics. It does not process uploaded fundus images, connect to the local database or provide patient-specific care.
- The local launcher binds to `127.0.0.1`. Its published demo credentials and local HTTP setup are for an isolated demonstration, not a clinical or shared-network service.
- Existing role checks and record-context checks are functional safeguards. They do not establish patient-by-patient access isolation, a security audit, encryption of stored data or legal compliance.
- Respect each dataset’s own conditions. Retinal images are not redistributed in this package. The historical checkpoint’s lineage and some local-copy provenance remain unresolved; the [retinal data card](DATA-CARD-SEVERITY.md) describes these limits. Gemma adapters retain their accompanying terms and modification notices.

### Retention, corrections and problems

The operating plan is to keep synthetic demonstration records only for the active demonstration or verification task. The demo operator should review the chosen data directory and clear disposable records through a controlled manual process when that task ends, including any exports and backups. The application does not currently enforce an automatic retention schedule or a verified secure-erasure procedure. This plan does not delete any existing files.

Preserve public source code, non-identifying audit metadata, experiment plans, saved metrics and version history so results can be traced. Keep original dataset labels intact; record adjudication and exclusions separately. Do not silently replace a questionable grade with a model prediction or alter earlier metrics to make results appear stronger.

If a wrong-eye answer, source mismatch, misleading output or privacy concern is reported, the project team should stop demonstrating the affected function and record the software/model version, steps and expected behaviour without copying sensitive material into a public issue. The team should investigate, document the correction and repeat relevant checks before resuming that function. A suspected exposure of real information requires confidential handling through the responsible institution rather than a public issue thread.

### Responsibilities to confirm

The current project authors are Aicha Zindamoyen and Dr. Vincent Mbandu. The allocation below is proposed for agreement; it does not assign either person an unconfirmed commitment or make the interviewed ophthalmologist responsible for the system.

| Responsibility | Proposed accountable role | Evidence needed |
| --- | --- | --- |
| Maintain the plan, stakeholder feedback and accurate public claims. | Documentation lead, proposed: Aicha Zindamoyen. | Decision log, release notes and engagement records. |
| Review model/data changes, source gates and verification results. | Technical review lead, proposed: Dr. Vincent Mbandu, with the developer making the change. | Review record, dataset/model identities, results and unresolved issues. |
| Protect a demonstration device and manage disposable local records. | The person operating that demonstration. | Chosen data location, permitted inputs and a record of any cleanup or incident. |
| Approve and oversee any future clinical study or service. | An institution-appointed clinical lead, information steward and IT owner; none appointed by this project. | Applicable institutional review, study permissions, oversight and maintenance arrangements. |

Public project issues can collect non-identifying reproducible defects. They are not a channel for medical advice, patient data or private incident evidence. A confidential institutional reporting route must be established before any real-data study.

## Sustainability and environmental justice plan

ExplainDR should be developed within the resources available to its intended users. Local inference may reduce reliance on a continuous connection, but it still needs electricity, functioning equipment and installation support. Cloud-based training also consumes resources elsewhere. This project has not measured energy, water use or emissions, so offline operation is not presented as an environmental saving.

At the project level, reuse the existing image architecture and equipment where they remain suitable. Keep a question-routing experiment only when it answers a defined research question, preserve its results and avoid repeating runs without a reason. Compare simpler methods before increasing model size. For each substantial run, record hardware, duration, available memory measurements and the resulting change in performance. For inference, measure representative workloads rather than extrapolating from the single recorded CPU example.

At the stakeholder level, clinic staff and IT teams should help judge electricity demands, waiting time, repairability and training burden. People using the service should be able to raise concerns about costs or exclusion. Computing providers and equipment supply chains affect communities beyond the clinic, including people involved in mineral extraction, data-centre operation and e-waste handling. Their burdens belong in procurement and equipment-reuse decisions, even when the research team cannot measure them directly.

Possible risks are unnecessary GPU use, replacement of usable devices and poorly managed electronic waste. Possible benefits are longer use of compatible laptops, fewer repeated downloads and access without a constant connection; these remain possibilities to test. The project team should document trade-offs. A future host institution, with user and community input, should decide acceptable resource demands and assign a maintenance budget and responsible owner before adoption.

### Resource evidence and next measurements

| Item | Recorded evidence | What remains to measure or decide |
| --- | --- | --- |
| Local image processing | One CPU assessment with explanations took 25.83 seconds. | Repeated timings, memory use, energy where practical, and performance on intended laptops. No per-clinic throughput estimate follows from one image. |
| NLP training | The initial Gemma 3 1B LoRA pilot records a Tesla T4, about 94 seconds of training and 2.42 GiB peak allocated GPU memory. | Whole-session and later-experiment costs, including loading, evaluation and unsuccessful runs. Training time and allocated memory are not electricity or emissions measurements. |
| Data storage | Large fresh APTOS files were held in temporary Colab storage; small audits and experiment records were retained. | Plan authorised reacquisition when needed and avoid unnecessary repeated downloads. Temporary storage reduces persistence but can create repeat-download costs. |
| Maintenance and access | The application needs dependencies installed before offline operation; the website is a separate online showcase. | Agree a support owner, update process, replacement/repair approach and resource budget before any institutional use. |

## Reviews before the next stage

| Review | Evidence or decision required | Current position |
| --- | --- | --- |
| Data and model validity | Resolve duplicate/label conflicts and checkpoint lineage; freeze appropriate partitions; report independent per-grade evaluation and limits. | Outstanding. The fresh audit did not train the packaged checkpoint. |
| Assistant reliability | Broaden distinct question families; reserve independent questions; assess category errors, final answers, sources, unsupported requests and record binding separately. | Development experiments and functional tests exist; independent evaluation is outstanding. |
| User understanding | Agree a structured review of correct, incorrect, unsuitable and explanation-failure examples. Record misunderstandings, disagreement and workload. | Early specialist interview completed; finished-prototype review not conducted. |
| Governance and resources | Agree the proposed team responsibilities, engagement methods, issue handling and resource measurements. | This plan supplies the proposed process; implementation and review must be recorded. |
| Any real-data or clinical study | Establish appropriate institutional review, permissions, data protection, security, local performance evidence and named clinical/IT ownership. | Outside the present demonstration; no facility evaluation or approval is claimed. |

Completing this plan documents how decisions should be made. It does not complete the reviews listed above. Record each material change with its rationale, the people involved, supporting evidence and unresolved concerns.

## Reflection on the developer’s role

The initial interview helped connect the software to an actual clinical workflow, but it cannot represent everyone affected. Developers also decide what appears credible: a prominent grade, a colourful heatmap or an answer with a citation can invite more trust than the evidence supports. Responsible development therefore includes choosing what to withhold, recognising when a simpler method is sufficient, and making it possible for users to question the result. Keeping weak routing models out of live answers is one example of allowing evaluation to change a technical decision. Future work should give frontline staff and patient representatives similar influence over the design.

## Guidance and project evidence

The structure follows [Course 8’s planning review](https://www.skills.google/course_templates/1557/html_bundles/642728) and [stakeholder, governance and environmental-justice activities](https://www.skills.google/course_templates/1557/html_bundles/642734). The distinction between existing safeguards and future responsibilities is also consistent with WHO’s emphasis on accountability to healthcare workers and affected communities in [Ethics and governance of artificial intelligence for health](https://www.who.int/publications/i/item/9789240029200). These references do not endorse or certify ExplainDR.

Project evidence: [model card](MODEL-CARD.md), [retinal data card](DATA-CARD-SEVERITY.md), [assistant data card](DATA-CARD-ASSISTANT.md), [verification report](VERIFICATION.md), [APTOS findings](APTOS-AUDIT-FINDINGS.md), [saved routing research](experiments/gemma/balanced_category_routing_20261105/RESULTS_REVIEW.md), [initial pilot resource record](experiments/gemma/initial_pilot/COLAB_PILOT_RESULTS_20261102.json), [role checks](app/backend/access_control.py), [screening history](app/backend/session_store.py) and [local launcher](scripts/start_demo.py).

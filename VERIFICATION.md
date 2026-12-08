# Application verification

This record preserves the original offline checks and the separate [hosted application checks](#hosted-application-checks). The Windows download has its own [desktop verification](desktop/VERIFICATION.md).

**Result: the core local workflow passed on 2 December 2026 in a clean Python 3.12.14 environment on Windows 11.** The application's external socket connections and DNS lookups were blocked during the run; loopback HTTP remained available for the local interface. Wi-Fi was not physically disconnected, and the browser itself was not placed into network-offline mode.

This verifies local functionality on one supplied image and fictional test records. It does not establish grading accuracy, explanation validity, clinical usefulness, clinical safety or performance in Kenyan clinics. Gemma routing was not enabled or tested as a live offline service.

A later [Windows desktop verification](desktop/VERIFICATION.md) checked the bundled runtime and native PDF-save path on 8 December. The original browser observations below remain the record of the earlier test.

## What passed

| Check | Observed result |
| --- | --- |
| Fresh startup | Included retinal checkpoint loaded locally on CPU, without a model or knowledge-library download. |
| Interface assets and sign-in | Production frontend assets served locally; the fictional clinician signed in successfully. |
| Real image analysis | An existing local fundus image produced a five-class model result through the normal assessment API. It was not a seeded or mocked prediction. |
| Visual explanations | Grad-CAM and LIME were generated, returned, decoded and stored. Browser controls displayed both methods; the LIME image decoded to 380 × 380 pixels. |
| Assistant: stored result | The right-eye answer read the stored grade for the selected assessment and agreed with the result view. |
| Assistant: reference and refusal | A supported definition returned sources. A treatment-prescription request was refused without citations or a patient-care recommendation. |
| Review/history | A fictional assessment and notes were saved and read back. |
| Cold restart | With networking still blocked, the service restarted and retained the exact result payload, checkpoint hash and review. The assistant still read the stored grade. |
| Obvious invalid image | An all-black image produced a failed assessment with no grade, rather than “No DR.” This is not clinical gradability validation. |
| Separate legacy PDF service | Generated a 1,038,174-byte PDF in memory through its existing endpoint. The image-containing PDF was not redistributed. File generation is not a clinical-content review. |
| Browser report view | Displayed the stored grade, fictional notes, assessment/revision, model fingerprint and checkpoint hash after restart. |
| Regression suite | **41 tests passed**, including equivalent left/right-eye queries and answer provenance. |
| Saved research evidence | Previously checked saved NLP predictions/metrics and candidate hashes remain separate from new inference or independent evaluation. |

The single-image analysis took **25.83 seconds** at the API client. Internal timing was 25.67 seconds: preprocessing 0.27, classification 0.13, Grad-CAM 0.55 and LIME 24.73 seconds. This is one CPU observation, not a latency benchmark or guarantee. The predicted grade is an output for functional verification, not a correctness claim.

## What remains unverified

The browser's **Print / save PDF** control was present, but clicking it timed out in the in-app browser. The report view and separate PDF endpoint passed; a browser-saved PDF and physical printing are **not verified**. The browser was not placed into offline mode, although the reviewed image was local/embedded and the backend was network-restricted.

There was no independent grading benchmark, clinical explanation evaluation, formal security audit, user study or facility evaluation. The original Python 3.14 environment and older desktop installer were not repaired or retested. Use the successful clean-environment instructions for this submission snapshot.

## Repair and implementation change

The earlier Python 3.14 startup attempt failed when Windows Application Control rejected a native scikit-image library. A separate Python 3.12.14 environment was created with official registry packages, retaining the main model/library version pins. Native loading and the real workflow then succeeded. No Windows security settings were disabled, and the original development application was left unchanged.

The first successful analysis exposed a wording gap: “What did the model predict for the right eye?” was not recognised, while its approved left-eye wording and a differently worded right-eye query were supported. The submission copy now accepts mirrored left/right variants of existing bounded grade queries. These variants are marked `eye-variant:` in answer provenance. Frozen training questions, labels, source-backed answer text, record permissions and the model/inference rule were not changed.

## Evidence and reproduction

`evidence/offline-verification.json` contains the successful checks, package versions, timings, input hash and browser-review scope. `evidence/offline-server-log.txt` records the local requests and two startups. `evidence/environment.json` records the successful environment; `evidence/initial-environment-python314.json` preserves the earlier receipt. Earlier failed-attempt details also remain in the repository history and original dated release. No retinal image or runtime patient database is included.

With Python 3.12 selected, create a separate environment and install the tested packages while connected:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-offline-tested.txt
.venv/Scripts/python.exe -B -m unittest discover -s app/tests -v
.venv/Scripts/python.exe -B scripts/verify_offline.py --image "C:/path/to/permitted-fundus-image.jpg"
```

The final command starts the real application with external `connect`, `connect_ex`, UDP `sendto` and DNS requests guarded, and runs blocked-network probes before loading it. It then exercises local HTTP against temporary fictional records and removes them afterwards. It does not turn off the computer's internet connection. `--browser-review` holds the service for a separate UI review using a local completion file; it is not required for the automatic API test.

## Hosted application checks

On 8 December 2026, the deployed Vercel Python application passed an end-to-end HTTP check with one permitted research fundus image and fictional identities. It used the actual historical checkpoint and connected private Cape Town Blob storage. The test did not substitute a fixture model or a local storage double. The [sanitised receipt](evidence/hosted-verification.json) identifies the tested preview and exact checkpoint.

| Check | Observed result |
| --- | --- |
| Application entry and assets | React page, JavaScript and styles returned correctly; hosted CPU model loaded. |
| Workspace and sign-in | Explicit research confirmation created a separate workspace; its cookie was Secure, HTTP-only and SameSite=Lax. The fictional clinician could sign in. |
| Model and explanations | Actual image analysis completed; the Grad-CAM and LIME outputs decoded as images. One assessment request took 55.437 seconds, including the hosted workflow and save. This is not a speed or accuracy benchmark. |
| Assistant | Retrieved the selected right-eye result, declined prescribing and correctly distinguished online connectivity from the Windows offline option. |
| Review, history and PDF | Saved a separate fictional review, downloaded a PDF and reopened the identical stored result and review using a new HTTP client with the workspace cookies. The one-page PDF was rendered and inspected. |
| Visitor and role boundaries | A different workspace could not read the first workspace's result or report. The administrator could list workspace users and was denied clinician-only patient access. |
| Cloud update safety | A separate [connected-store probe](evidence/cloud-storage-verification.json) checked current writes, strong version tags for a compressible binary snapshot, stale-write rejection and preservation of the latest version. Its disposable object was deleted. |

Eleven additional adapter/protocol tests passed, covering isolated records, new-worker recovery, concurrent writes, failed storage, cross-site mutation, upload bounds, report binding and assistant follow-ups. Production does not fall back to a test store when private storage is unavailable.

Two deployment-specific defects were found and repaired before this successful check: missing scikit-image runtime stubs and compressed storage responses returning weak ETags. The package retains the exact licensed support files, and private origin reads request an uncompressed representation so conditional saves use the original strong version tag. Weak tags fail closed; unconditional overwrites are not used.

The online application needs internet, has research resource limits and does not synchronise automatically with Windows records. These checks do not establish clinical validation, explanation usefulness, independent grading performance, security-audit approval or suitability for real patient data. The original offline and Windows observations above remain separate evidence.

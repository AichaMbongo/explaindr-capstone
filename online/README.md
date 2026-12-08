# ExplainDR online application

[Open ExplainDR](https://explaindr-app.vercel.app)

This application reuses the Windows prototype's retinal checkpoint, grading pipeline, Grad-CAM and LIME, fixed-answer assistant, screening history, clinician review and administrator functions. Images are actually processed by the model. A fictional name identifies the research record; its grade is not a prewritten demonstration result.

The [interactive project demo](https://explaindr.vercel.app) is a separate introduction and fictional walkthrough. The [Windows download](https://github.com/AichaMbongo/explaindr-capstone/releases/tag/windows-v1.1.0) provides local offline processing.

**Research prototype — not for clinical use. Use fictional identities and permitted research images only.**

## Workspaces and records

Each browser receives a separate research workspace after the user confirms the demonstration's data limits. Its records are stored in a private Vercel Blob store in Cape Town, South Africa. Other visitors do not share its patient list. Clinician and administrator accounts operate within that workspace.

The workspace uses a signed, HTTP-only cookie to identify its data, plus the existing signed account session. Saved records survive page refreshes and application restarts. Keep the browser's cookies: clearing them, switching browsers or using another device loses access to that workspace. This is a research access mechanism, not a production identity or patient-record service.

| Research account | Username | Password |
| --- | --- | --- |
| Clinician | `clinician` | `DemoClinician123!` |
| Administrator | `admin` | `DemoAdmin123!` |

These are fictional, workspace-specific demonstration accounts. Do not reuse a personal password. New clinician accounts can be registered and approved through that workspace's administrator.

Snapshots expire 30 days after their last saved change. The workspace cookie also expires after 30 days. Download any fictional reports you want to retain. This service is not an archival record system, and it does not synchronise with a Windows installation.

## Connectivity, storage and offline access

The online application requires internet access. The model runs on the hosted server; the browser uploads the selected image and requests stored results and assistant responses. There are no external language-model calls: the assistant returns the existing fixed answers and authorised record fields.

The Windows application remains the option for unreliable connectivity. It includes Python, the model and local answers, and stores history on the user's computer. Downloading it initially requires a way to obtain the ZIP; opening it does not require Python setup or commands.

The online research deployment accepts JPEG/PNG images up to **3 MiB**, with **eight images and twelve analyses per workspace**. A workspace snapshot is capped at 40 MiB. These limits bound resource use under the hosting plan; they are not clinical criteria. The Windows application retains its existing 10 MiB image limit. Very large images are not silently resized by the online uploader.

## How persistence works

For each API request, the server reads the workspace's latest private snapshot directly from origin storage into a unique temporary SQLite database. A request-scoped context selects that database for all existing record-access functions, including background worker threads. No shared module variable is changed to select a visitor's records.

A changed database is acknowledged only after an atomic, ETag-checked upload succeeds. Concurrent changes to the same version return a conflict rather than overwriting an acknowledged save. Storage outages return an error and leave the previously saved snapshot in place. Read-only responses do not rewrite the snapshot. This deliberately bounded snapshot approach preserves the existing relational workflow; it is intended for a small research demonstration, not high-volume clinical storage.

The official Python Blob SDK handles authentication and object validation. Its documented custom HTTP-client extension applies the conditional-write and origin-read controls from Vercel's [upload implementation](https://github.com/vercel/storage/blob/main/packages/blob/src/put-helpers.ts) and [download implementation](https://github.com/vercel/storage/blob/main/packages/blob/src/get.ts). The connected-store probe must confirm both controls before release. There is no unconditional-write fallback.

Assistant follow-up state is stored within the same workspace. A new worker replays a bounded set of prior supported questions against the current authorised selection; record, revision and source checks still run. It does not trust a cached diagnosis or generate new clinical reasoning.

## Reports

Open a stored screening result, record a fictional assessment and select **Print / save PDF**. In the online application this downloads a PDF from the authorised stored assessment, review notes and model identity. The client cannot supply a replacement grade or report identity. The desktop version keeps its native Windows Save dialog.

## Deployment

The Vercel project root is `online`. `build.mjs` builds the existing React interface in hosted mode and copies backend/model resources and the exact implementation source into a private function bundle. Only `public/` is served as static content. Model weights, answer-library source, database snapshots and credentials are not public web assets.

Required project configuration:

- A private Blob store connected only to this application; its project-scoped storage credential is injected by Vercel.
- A stable encrypted `EXPLAINDR_SESSION_SECRET`, used for signed session and workspace cookies.
- `VERCEL_SUPPORT_LARGE_FUNCTIONS=1` for the Python model bundle; Fluid Compute with a 300-second function duration.
- Python 3.12 and the CPU dependency pins in `requirements.txt`.

The setup does not require a plan upgrade or a team-wide OIDC configuration change. Usage remains subject to the account's hosting and storage plan.

The Python bundler strips dependency `.pyi` files, but scikit-image 0.26.0 uses fifteen of them at runtime through `lazy_loader.attach_stub`. The build restores those exact files into the private vendor bundle. Their licence, version and hashes are retained in `runtime-support/skimage-stubs`; the build rejects a version or hash mismatch. No scikit-image implementation or model behaviour is replaced by this packaging repair.

## Verification

Run `python -B -m unittest discover -s online/tests -v` from the repository root for workspace isolation, restart recovery, concurrent writes, failed-storage behaviour, report binding, assistant follow-ups and Blob protocol controls.

`verify_online.py` checks real local inference through the online adapter using an explicitly selected filesystem verification store. `verify_cloud_storage.py` separately checks the connected private Blob service with a disposable compressible binary object, including strong version tags and stale-write rejection. `verify_hosted.py` exercises the deployed model, explanations, assistant, saved review/history, PDF and visitor boundaries. `dev_server.py` serves a local browser review with isolated fictional records. **Production never falls back to either local test store when cloud storage is missing.**

The connected storage, local adapter and deployed end-to-end HTTP checks passed. The hosted check exercised real inference, decoded Grad-CAM/LIME, sourced/stored assistant behaviour, saved review/history, PDF download, new-client recovery and separate-visitor access boundaries. One hosted assessment request took 55.437 seconds for one image, including its save. The downloaded report was rendered and inspected. See the [verification record](../VERIFICATION.md#hosted-application-checks) and its receipts for scope. No clinical validation, independent grading benchmark or Kenyan clinical performance claim follows from these functional checks. The [model card](../MODEL-CARD.md) applies to both deployment modes.

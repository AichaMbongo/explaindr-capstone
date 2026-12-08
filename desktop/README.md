# ExplainDR for Windows

The Windows application packages the same local research workflow: fictional patient records and history, image grading, Grad-CAM and LIME, supported assistant answers, a separate assessment, and report saving. Python, the retinal checkpoint, interface assets and fixed answers are included. Users do not need a terminal or a separate Python installation.

## Download and open

1. [Download the Windows x64 ZIP](https://github.com/AichaMbongo/explaindr-capstone/releases/download/windows-v1.1.0/ExplainDR-Windows-1.1.0-x64.zip).
2. In File Explorer choose **Extract all**. Keep the entire folder together, preferably in a short local location such as `C:\ExplainDR`. Do not open the executable inside the ZIP preview.
3. Open **ExplainDR.exe** in the extracted folder. The first launch may take a little time while the local model loads.
4. On a fresh database, use the fictional clinician account `clinician` / `DemoClinician123!`, or the administrator account `admin` / `DemoAdmin123!`.

This release is a **portable application**, not an installer: it does not add Start-menu shortcuts or require Python setup. There is no project code-signing certificate. The release page provides `SHA256SUMS.txt`; follow your organisation's device policy and do not bypass a security block. A separate installer could not complete validation under the build computer's Windows policy and is not published.

The initial download and updates require access to the ZIP file. Once extracted, the core application runs locally without cloud inference. External reference links still need internet access. Windows 11 x64 was tested; a clean Windows virtual machine and other operating systems were not tested. Check that your chosen extraction folder has room for both the ZIP and the extracted application, and allow additional space for local images/history.

## Records and reports

The application keeps records under `%LOCALAPPDATA%\ExplainDR`, outside the extracted application folder. Closing and reopening it preserves patient history and saved assessments. For an update, close ExplainDR, extract the new version into a different folder, and open it. Do not delete the data directory when replacing application files. Back up disposable demonstration records before an update; automatic cloud backup is not included. Use fictional identities and images whose use is permitted.

The first transition from an older database adds the screening-session schema with a SQLite backup; existing records are not silently deleted or imported into a different workflow. Earlier legacy screenings and the current session-based history may have different representations. Do not assume that rebuilding the app converts all historical records into the latest workflow.

Select **Print / save PDF** in the report view to choose where to save a PDF through the Windows file dialog. The report contains the selected assessment and recorded human review. Records created offline remain on that computer; automatic synchronisation with a hosted application is not included.

## Build from source

Build on Windows using the official Python 3.12 runtime with `requirements-offline-tested.txt`, plus Node.js and the exact development dependencies in this directory's `package.json`.

1. Build the interface with `npm ci` and `npm run build` in `app/frontend/`.
2. Run `python desktop/build_runtime.py --output <build-folder>/runtime` from the repository root.
3. Install this directory's pinned Electron/build tools. Run Electron Builder with `--win dir --x64` and a configuration that copies `<build-folder>/runtime` to the packaged `runtime` resources folder, along with dependency licence notices. Keep build output outside the source repository.
4. Run `python desktop/package_portable.py --app-directory <build-folder>/win-unpacked --output <release-folder>/ExplainDR-Windows-1.1.0-x64.zip`. This checks for excluded records, verifies ZIP integrity and writes a checksum. The archive also includes this opening guide.

`build_runtime.py` copies the Python interpreter and standard library, the pinned runtime dependencies, application source, model, knowledge, migrations and prebuilt interface. Keeping the source layout preserves the assistant's implementation-file checks. It excludes retinal datasets, patient databases, credentials, Gemma base weights and development virtual environments. The trained Gemma routing candidates remain separate research artifacts; they do not control live answers.

## Verification

`verify_bundle.py` exercises the bundled backend with a minimal PATH and external application sockets/DNS blocked, while allowing local HTTP. Set `--backend-executable` to the bundled `python.exe` and `--runtime-directory` to its folder. It checks real inference and explanations, stored-result and sourced answers, refusal behaviour, report generation and records after a restart. Supply a permitted fundus image, a fresh isolated data directory and an output directory outside the public repository. Do not commit the resulting test database or image-containing reports.

Native desktop startup, report saving and reopening are checked separately from API tests. See [the Windows verification record](VERIFICATION.md). Installer validation did not finish, and installation is not claimed as tested. A successful test on the development computer is not a clean Windows virtual-machine test, a clinical validation or proof of support for every device. The release verification report records the actual checks and limitations.

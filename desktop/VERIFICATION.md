# Windows download verification

The 1.1.0 Windows x64 portable build packages the current local application with Electron 39.8.10, Python 3.12.14, the pinned runtime dependencies, historical retinal checkpoint, prebuilt interface and fixed-answer library. It does not require users to install Python or run commands.

## Functional checks

Checks on 8 December 2026 used Windows 11, a permitted existing research image and isolated fictional records. The bundled backend ran with external application sockets/DNS blocked and a minimal executable PATH containing Windows system tools, while loopback HTTP remained available.

| Check | Observed result |
| --- | --- |
| Bundled runtime | Loaded the local checkpoint on CPU and served the included interface without obtaining models or packages online. |
| Real image assessment | Generated a stored severity suggestion, Grad-CAM and LIME; returned explanation images were decoded. |
| Assistant | Returned the selected right-eye stored result, a source-backed definition and a refusal to prescribe. |
| Records after restart | Retained the exact result, model/checkpoint identity and separately recorded fictional review. |
| Invalid image | An all-black image failed assessment without receiving a No DR grade. |
| PDF service | Generated a PDF through the existing backend endpoint. |
| Desktop window | Opened the local interface, signed in with the fictional account and displayed saved history and the recorded assessment. |
| Native report saving | The report button opened a Windows Save dialog and saved a 56,997-byte PDF. The file was reopened for text checks and rendered for visual inspection; fictional identity, eye, review notes and model identity were present. |
| Regression checks | All 41 application tests passed after the report-button change and corresponding implementation-source checks were updated. |
| Distribution | The final ZIP passed CRC integrity checks and extraction checks. It contains no existing patient database or retinal dataset. |

One bundled CPU assessment, including both explanations, took **32.438 seconds** at the API client. This is one functional observation, rather than a performance benchmark or evidence of correct clinical grading.

The native PDF path is specific to the desktop wrapper. The earlier 2 December browser-print timeout remains part of the historical [source-application verification](../VERIFICATION.md); it is not being reclassified as a successful browser print test.

## Download identity

The [release page](https://github.com/AichaMbongo/explaindr-capstone/releases/tag/windows-v1.1.0) provides the ZIP and `SHA256SUMS.txt`. The machine-readable [package and verification record](../evidence/windows-release-verification.json) records its size, hash and checks. The ZIP is approximately 448 MB and expands to approximately 1.32 GB, before adding local history. Allow room for both during extraction.

Users should extract the entire folder to a short path such as `C:\ExplainDR`, then open `ExplainDR.exe`. Windows path-length limits can affect extraction into deeply nested folders. The application keeps its data in a separate per-user folder, as described in [the Windows guide](README.md).

## Scope and limits

This is a portable research distribution, not an installer. Installer build attempts could not complete under the build computer's Windows application/installer policies; no incomplete installer is published and no security settings were disabled. The portable build uses the official Python runtime rather than a newly compiled backend executable.

These checks were conducted on the development computer. A clean Windows virtual machine, physical network disconnection, other hardware/operating systems, installer installation/uninstallation and enterprise policy compatibility were **not verified**. The package has no project code-signing certificate; users must follow their organisation's device policy.

No new retinal training, independent grading evaluation, clinical validation, clinician usability evaluation or security audit resulted from packaging. The source [model card](../MODEL-CARD.md) still applies. Online and offline record synchronisation is not included; the website remains an illustrative showcase with a download link.

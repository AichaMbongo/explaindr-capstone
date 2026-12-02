# Assembled package verification

Checked 2 December 2026 on Windows 11. These findings apply to this submission snapshot, not to the older installer.

| Check | Result | Meaning |
| --- | --- | --- |
| Application regression suite | **PASS — 40 tests** | Synthetic account/access, screening-session persistence, revision/eye binding, source and assistant boundary checks. No real model inference in these tests. |
| Frontend production build | **PASS** | React/Vite source builds to the included local assets. The build reports a bundle-size warning. |
| Saved NLP experiment verification | See `evidence/saved-experiment-verification.json` | Independent arithmetic/hash check of retained predictions, split and candidate files; no new Gemma inference. |
| Full local service and retinal inference | **BLOCKED during startup** | Windows Application Control rejected the installed scikit-image `_slic` native dependency. No grading or explanation result was produced in this verification. |
| Full assembled offline workflow | **NOT VERIFIED** | The startup block prevented the intended grading → explanations → stored result → assistant → review/report exercise. |
| Clinical or facility evaluation | **NOT CONDUCTED** | No clinical safety, usefulness, accuracy or Kenyan-population conclusion follows from software checks. |

## Environment and evidence

The application checks used the existing Python 3.14.4 development environment. Its installed package versions are recorded in `evidence/environment.json`. This is an environment receipt, not a recommended reproducible installation lock. A clean installation on another environment has not been tested. The frontend build used the installed Node and existing package-lock/dependencies; see `evidence/frontend-build.txt`.

The first restricted run stalled during native scientific-library loading. A normal-permission retry reached an explicit Windows Application Control rejection while importing scikit-image's `_slic` dependency. No operating-system security settings were changed. The failure record is retained in `evidence/offline-verification.json` and `evidence/offline-server-log.txt`.

The verification launcher restricts external socket connections in its application process and permits loopback HTTP. Its explicit probe confirms that guard before startup. The operating system was not physically disconnected. Because startup failed, this is **not** evidence of a successful complete offline run or of a working offline Gemma service.

The attempted image was supplied from an existing local IDRiD-labelled collection. It was not copied into the submission. Temporary fictional accounts/records were created, then removed with the verification workspace. No prediction, heatmap or report from that unsuccessful run is presented as a result.

## Reproduce the available checks

From this package's root, after installing dependencies:

```powershell
python -B -m unittest discover -s app/tests -v
python -B scripts/verify_saved_experiments.py
```

To retry the full workflow with a permitted local retinal image:

```powershell
python -B scripts/verify_offline.py --image "C:/path/to/image.jpg"
```

Resolve the native-library installation/control issue through the normal supported installation or organisational approval process before retrying. Do not disable security controls to obtain a passing result. A successful retry must still distinguish local functionality from predictive performance, explanation validity and clinical usefulness.

The report currently exposed in the clinician workflow uses browser Print / save PDF. The separate legacy PDF endpoint is included in the planned API exercise, but a successful endpoint check would not by itself verify the browser's report printing.

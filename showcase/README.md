# ExplainDR public showcase

[Interactive project demo](https://explaindr.vercel.app)

[Working online application](https://explaindr-app.vercel.app) · [Online application guide](../online/README.md)

A static, browser-based introduction to the ExplainDR research prototype. The showcase explains the project, provides a six-step fictional walkthrough, displays the project infographics and links to implementation evidence and setup instructions.

The medical-product layout uses consistent sans-serif typography, labelled workflow navigation and a compact resource list. [Design notes](DESIGN-NOTES.md) record the reference websites, choices and visual checks.

Choose **Guide me** in the demo for optional hints. A small hand points to the invitation, then highlights the next relevant control as you explore. The guide follows your actions, supports pause/resume and ending, and never clicks or advances for you. Each new cue nudges twice and then rests; reduced-motion preferences disable the animation. The hand hides when its control is off-screen or an infographic is open.

The preview does not run retinal inference or connect to the local application's database. Retinal graphics, the Moderate DR suggestion and the sample record are illustrative. Sample history stays in memory until refresh. There are no uploads, patient registration, tracking scripts or third-party model calls.

Two technical answers are copied at build time from the existing answer library: R013 (Grad-CAM) and R014 (LIME), with their source references. Other questions receive an explicit preview fallback. This small preview matcher is separate from the local application's 51-entry assistant and authorised record retrieval.

## Build and preview

From this directory, with Node.js installed:

```powershell
node build.mjs
python -m http.server 4174 --directory dist
```

Open http://localhost:4174. The build uses Node's standard library and has no installed dependencies. It copies five existing figures and extracts the two fixed answers from the adjacent application source. The build output is ignored by Git.

## Vercel configuration

- Project root: `showcase`
- Framework preset: Other
- Build command: `node build.mjs`
- Install command: empty (no dependencies)
- Output directory: `dist`
- Include source files outside the root directory: enabled, for the existing figures and answer library.

Only the generated static output is served. Python code, model weights, private notes, patient databases and credentials are not web assets.

## Verification

Built successfully and checked through the browser on 8 December 2026: desktop and narrow layouts, eye selection, the sample-image continuation gate, all three illustrative views, both fixed answers and their sources, unsupported-question fallback, save/reopen/reset, and the infographic dialog. The narrow layout had no horizontal overflow and the browser reported no console errors. These checks concern the showcase, not new model or clinical evaluation.

The optional guide was also checked from invitation through completion, including alternate eye selection, pause/resume, an unsupported question that does not advance the guide, save/reopen, reset, ending and focus return, off-screen hiding, and hiding behind the infographic dialog. The invitation and history cues were checked at a narrow viewport without horizontal overflow. Reduced-motion behaviour is provided by the stylesheet; changing the operating system's motion setting was not part of the browser check.

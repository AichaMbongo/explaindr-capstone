# Showcase design

The public page uses a restrained medical-product layout: one sans-serif family, clear product descriptions, readable controls, simple section boundaries and a compact document list. The interactive demonstration and research evidence have distinct sections.

## References reviewed

- [Digital Diagnostics — LumineticsCore](https://www.digitaldiagnostics.com/products/eye-disease/lumineticscore/): a clear product introduction, workflow explanation and separate research information.
- [Eyenuk — Solutions](https://www.eyenuk.com/en/solutions): direct product headings, consistent sans-serif typography and clear navigation to clinical evidence.
- [Heidelberg Engineering — AI Analytics](https://www.heidelbergengineering.com/en-SB/products/heidelberg-eye-explorer/ai-analytics): product-oriented navigation, readable explanation of the workflow and a dedicated resources area.
- [NHS digital service manual — Typography](https://service-manual.nhs.uk/design-system/styles/typography): consistent heading hierarchy, left-aligned readable text and Arial as a fallback font. No NHS font licence, branding or affiliation is implied.

The reference sites were inspected for presentation principles. Their photographs, logos, copy, clinical claims and regulatory status were not copied. These organisations do not endorse ExplainDR.

## Decisions

- Use Arial/Helvetica for headings, labels and body copy. Keep most reading text at 16–20px and reserve smaller type for secondary metadata.
- Replace the large two-colour serif headline with a direct description of the screening-support task.
- Use the existing project eye-examination photograph in the introduction, with an illustrative caption. The build copies it unchanged from `app/frontend/public/hero-eye.png`; it is not presented as a project participant or interview photograph.
- Remove the promotional number strip, oversized metric tiles, floating mock window, decorative icons and repeated rounded-card layouts.
- Present functional results in a table, and the supplied infographics as a compact resource list with an accessible image dialog.
- Use a labelled horizontal workflow navigation on larger screens and a labelled three-column navigation on narrow screens.
- Preserve the distinction between the illustrative web demo, working offline application and unvalidated research claims.
- Offer an optional guided walkthrough. A small gold hand with a thick navy outline and subtle shadow draws attention to **Guide me** and, once started, the next relevant control. Keep instructions in the page layout, preserve normal navigation, provide pause/resume and end controls, and never automate visitor actions. Use two gentle nudges per new cue, hide off-screen cues and disable motion for reduced-motion preferences.

## Checks

Browser review covered the introduction, workflow and resource sections on desktop; the introduction and assistant on a narrow viewport; image selection gate; eye selection; explanation tabs; exact fixed answer/source display; unsupported-question fallback; sample save/reopen; and opening/closing an infographic. The tested narrow viewport reported a 400px viewport and 381px document width, with no page-level horizontal overflow. Browser console errors were absent. No inference or clinical behaviour was changed by this design work.

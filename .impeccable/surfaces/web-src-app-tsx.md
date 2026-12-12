---
version: 1
slug: "web-src-app-tsx"
primary_target: "web/src/App.tsx"
related_targets: []
---

Scope: the Graft app (one page: input by pull request link or two lockfiles, the review of every changed package, an inspector, the Gemini review comment). Mode: Operate.
Audience: engineers reviewing dependency pull requests (often bot-opened), platform and security engineers. Task: paste a PR link or drop two lockfiles, see what the change brings in and why, find the one version that deserves a look, copy a review comment.
Constraints: light theme (daylight desk, PR open beside it); WCAG 2.2 AA; severity never colour-only; keyboard-first; routine changes stay quiet.
Decision: owner said "use the default choices"; the assigned roll was taken without a decision page, as on the earlier projects. Challengers judged in-thread, all declined on audience identification and product clarity; each lent one discipline (raises below).
First load: a bundled example review (real registry data computed when the site was built, labelled with its date) so the first viewport shows the product working while the free API host wakes up; "Run again live" re-runs it.

## Direction contract

THESIS: Each version a change brings in is dispensed like a prescription: a dispensing label (name, strength as version, the version it replaces, who supplied it, when) with auxiliary warning stickers for every signal. A routine bump is a clean label. Refuses the security dashboard's wall of red/green badges and score gauges.

OWN-WORLD: White label stock on a cool counter-grey ground, deep pharmacy-green rail. Auxiliary sticker colours carry signal families and nothing else: yellow for age, orange for install scripts, magenta for publisher and provenance changes, sky blue for advisories and deprecation, red only for a block. Each sticker carries a pictogram and its words. Archivo across widths: condensed bold for stickers and the verdict, normal width for interface text, tabular figures for versions and dates.

STORY: The reviewer pastes the PR link, reads one verdict line, scans the labels for stickers, opens the stickered one, sees the evidence side by side with the version it replaces (publisher, provenance, script text, age), and copies a review comment.

FIRST VIEWPORT: Green rail: wordmark, PR link field with Review primary, Compare files, Examples menu. Verdict strip: verdict word, one sentence, counts of added, upgraded, removed. Left ~58%: label list sorted by severity, each row name, from and to versions, the path that pulls it in, and a fixed sticker column. Right ~42%: inspector for the selected label, tabs Evidence and Review comment.

FORM: assigned direction, position 7 of 7 on my grounded list (pharmacy dispensing label with auxiliary warning stickers). seed:e240fe415353fbe3. Signature move: the sticker column, one fixed cell per signal in a fixed order, a filled sticker when it fires and a hollow outline when checked and clear. Raise from timetable rack: state is a mark in a fixed cell, filled fires, hollow is clear. Raise from botanical folio: old and new values sit in the same registration, the replaced value struck beside the new one. Raise from catalog sleeve: only the selected or stickered label is in full colour; routine labels stay ink-on-white. Raise from exposure record: severity also reads without colour, through sticker shape and fill. Raise from zoo map: flat colour only, no gradients or shadows on stickers. Raise from bitmap specimen: one family at many widths and sizes, no second face.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

---
name: Graft
description: A lockfile change dispensed like a prescription, one label per version with a warning sticker for every signal.
colors:
  counter: "#e6ecea"
  label: "#ffffff"
  ink: "#17201d"
  ink-2: "#4b5753"
  ink-3: "#6c7975"
  rule: "#c5d0cc"
  rule-strong: "#93a29d"
  tint: "#f3f6f5"
  selected: "#eef5f2"
  drop: "#e4f0ec"
  stock: "#f1f5f3"
  blank: "#7f8c88"
  rail: "#0b5a46"
  rail-deep: "#084535"
  rail-ink: "#f1f7f4"
  rail-ink-2: "#b9d6cc"
  rail-line: "#2c7764"
  age: "#ffd23f"
  age-ink: "#2b2300"
  age-print: "#6b5400"
  age-edge: "#d9ac10"
  script: "#f5902b"
  script-ink: "#2d1700"
  script-print: "#9a4d00"
  publisher: "#a8177e"
  advisory: "#1f6fb2"
  origin: "#17201d"
  block: "#c42b21"
  hold-fill: "#fdf3f2"
  warn-fill: "#fff6ec"
typography:
  display:
    fontFamily: "'Archivo Variable', 'Archivo', system-ui, sans-serif"
    fontSize: "1.875rem"
    fontWeight: 800
    lineHeight: 1
    letterSpacing: "-0.01em"
    fontVariation: "'wdth' 62"
  headline:
    fontFamily: "'Archivo Variable', 'Archivo', system-ui, sans-serif"
    fontSize: "1.875rem"
    fontWeight: 800
    lineHeight: 1.2
    letterSpacing: "-0.015em"
    fontVariation: "'wdth' 72"
  title:
    fontFamily: "'Archivo Variable', 'Archivo', system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 600
    lineHeight: 1.5
  body:
    fontFamily: "'Archivo Variable', 'Archivo', system-ui, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
    lineHeight: 1.5
    fontVariation: "'wdth' 100"
  figure:
    fontFamily: "'Archivo Variable', 'Archivo', system-ui, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 600
    fontFeature: "'tnum'"
    fontVariation: "'wdth' 72"
  sticker:
    fontFamily: "'Archivo Variable', 'Archivo', system-ui, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 750
    lineHeight: 1.35
    fontVariation: "'wdth' 72"
  label:
    fontFamily: "'Archivo Variable', 'Archivo', system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 650
    lineHeight: 1.1
    fontVariation: "'wdth' 72"
rounded:
  sticker: "3px"
  segment: "4px"
  control: "6px"
spacing:
  hair: "4px"
  sm: "8px"
  md: "12px"
  row: "14px"
  lg: "16px"
  xl: "20px"
components:
  panel:
    backgroundColor: "{colors.label}"
    rounded: "{rounded.control}"
  rail:
    backgroundColor: "{colors.rail}"
    textColor: "{colors.rail-ink}"
    padding: "10px 20px"
  rail-field:
    backgroundColor: "{colors.rail-deep}"
    textColor: "{colors.rail-ink}"
    rounded: "{rounded.control}"
    padding: "0 12px"
    height: "40px"
  button-rail:
    backgroundColor: "{colors.rail-ink}"
    textColor: "{colors.rail}"
    rounded: "{rounded.control}"
    padding: "0 16px"
    height: "40px"
  button-rail-hover:
    backgroundColor: "{colors.label}"
  button-rail-quiet:
    textColor: "{colors.rail-ink}"
    rounded: "{rounded.control}"
    padding: "0 16px"
    height: "40px"
  button-rail-quiet-hover:
    backgroundColor: "{colors.rail-deep}"
  button-primary:
    backgroundColor: "{colors.rail}"
    textColor: "{colors.rail-ink}"
    rounded: "{rounded.control}"
    padding: "0 14px"
    height: "38px"
  button-primary-hover:
    backgroundColor: "{colors.rail-deep}"
  button:
    backgroundColor: "{colors.label}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "0 14px"
    height: "38px"
  button-hover:
    backgroundColor: "{colors.tint}"
  segmented-on:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.label}"
    rounded: "{rounded.segment}"
    padding: "5px 12px"
    height: "32px"
  input:
    backgroundColor: "{colors.label}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "0 10px"
    height: "38px"
  label-band:
    backgroundColor: "{colors.rail}"
    textColor: "{colors.rail-ink}"
    typography: "{typography.label}"
    padding: "6px 20px"
  label-band-hold:
    backgroundColor: "{colors.block}"
    textColor: "{colors.label}"
  sticker-cell-empty:
    backgroundColor: "{colors.stock}"
    rounded: "{rounded.sticker}"
    width: "30px"
    height: "21px"
  sticker-cell-age:
    backgroundColor: "{colors.age}"
    textColor: "{colors.age-ink}"
    rounded: "{rounded.sticker}"
    width: "30px"
    height: "21px"
  sticker-cell-script:
    backgroundColor: "{colors.script}"
    textColor: "{colors.script-ink}"
    rounded: "{rounded.sticker}"
    width: "30px"
    height: "21px"
  sticker-cell-publisher:
    backgroundColor: "{colors.publisher}"
    textColor: "{colors.label}"
    rounded: "{rounded.sticker}"
    width: "30px"
    height: "21px"
  sticker-cell-advisory:
    backgroundColor: "{colors.advisory}"
    textColor: "{colors.label}"
    rounded: "{rounded.sticker}"
    width: "30px"
    height: "21px"
  sticker-cell-origin:
    backgroundColor: "{colors.origin}"
    textColor: "{colors.label}"
    rounded: "{rounded.sticker}"
    width: "30px"
    height: "21px"
  sticker-cell-blocking:
    backgroundColor: "{colors.block}"
    textColor: "{colors.label}"
    width: "30px"
    height: "21px"
  sticker-label-publisher:
    backgroundColor: "{colors.publisher}"
    textColor: "{colors.label}"
    typography: "{typography.sticker}"
    rounded: "{rounded.sticker}"
    padding: "3px 10px 3px 8px"
  sticker-label-blocking:
    backgroundColor: "{colors.block}"
    textColor: "{colors.label}"
    typography: "{typography.sticker}"
    padding: "3px 10px 3px 8px"
  sticker-label-note:
    backgroundColor: "{colors.label}"
    textColor: "{colors.advisory}"
    typography: "{typography.sticker}"
    rounded: "{rounded.sticker}"
    padding: "3px 10px 3px 8px"
---

# Design System: Graft

## Overview

**Creative North Star: "The Dispensing Counter"**

Every version a lockfile change brings in is handled like a prescription at a pharmacy counter. Each changed package is a white label on a cool grey counter, printed with its name, its strength (the new version), the version it replaces, who supplied it and when. Signals are auxiliary warning stickers fixed to that label, one family of signal per sticker colour. A deep pharmacy-green rail runs across the top like the dispensary's shelf edge, and the same green prints the band at the head of the label being inspected.

The system is dense and quiet. Most labels in a real change are routine, and routine labels are ink on white with empty sticker cells, so the few stickered labels carry the colour on the screen. Depth is one soft panel shadow; stickers are flat stock. A single variable family, Archivo, does all the work by changing width: condensed for the verdict word, narrow for stickers, versions and package names in the inspector, normal width for interface text.

The build refuses the security dashboard's wall of red and green badges and score gauges. There is no green "pass" badge, no score, no gradient fill on any mark.

**Key Characteristics:**
- White label stock on a cool counter grey, under a deep green rail.
- A fixed sticker column: six cells in a fixed order, a filled sticker when a check fires, unprinted stock when it ran clean, a dash when it could not run.
- Sticker colours belong to signal families and to nothing else; red belongs to holding a version back.
- Severity also reads through shape: octagon, triangle, dot, nothing.
- One typeface across widths, tabular figures for versions and dates.
- Old values sit struck through beside new ones in the same registration.

## Colors

A neutral counter-and-stock base with one structural green and five sticker inks that each mean exactly one thing.

### Primary
- **Pharmacy Rail Green** (rail): the top rail, the primary button on the counter, the selected row outline, the progress meter, the label band on the inspector head, and the routine verdict word. It is the shop, not a signal: green never means "safe" on a sticker.
- **Rail Deep** (rail-deep): the pull request field set into the rail, the rail's bottom edge, and hover on green buttons.
- **Rail Ink** and **Rail Ink Muted** (rail-ink, rail-ink-2): text and placeholder on the rail. Rail Ink is also the fill of the Review button, a pale label sitting on the green.
- **Rail Line** (rail-line): 1px strokes of quiet controls on the rail.

### Secondary: the sticker stock
- **Age Yellow** (age, printed with age-ink): how old the version is. On white stickers the yellow cannot carry text, so the pictogram and words print in **Age Print** (age-print) inside an **Age Edge** (age-edge) stroke. Age Yellow also colours text selection.
- **Script Orange** (script, printed with script-ink): the version runs code on install. On white it prints in **Script Print** (script-print). The same orange strokes the warning box in the review comment tab, which sits on **Warning Fill** (warn-fill). Script Print is also the colour of error messages, such as a failed review or a failed comment draft, so that errors never borrow red.
- **Publisher Magenta** (publisher, printed white): who published the version and how, covering publisher changes and provenance or trusted publishing that went missing.
- **Advisory Blue** (advisory, printed white): known advisories and deprecation. It is also the link colour.
- **Origin Black** (origin, printed white): where the package came from, such as a git or tarball source. It matches ink by value.

### Tertiary
- **Hold Red** (block, printed white): the decision to hold a version back. It fills blocking cells and block-level inspector stickers, and it marks the hold band on the inspector head, the hold verdict word, the octagon severity mark and the bordered hold notice. The hold notice sits on **Hold Fill** (hold-fill), the one pale tint of red.

### Neutral
- **Counter Grey** (counter): the page ground the panels sit on.
- **Label White** (label): every panel, the verdict strip, and the white pictogram panel of a sticker.
- **Ink, Ink 2, Ink 3** (ink, ink-2, ink-3): primary text; secondary text such as the dependency path, field captions and struck values in the label head; tertiary marks such as the note dot and struck values in the registration table.
- **Rule and Rule Strong** (rule, rule-strong): section dividers, and the strokes of controls and label field dividers.
- **Tint** (tint): hover fill, code and markdown wells, and the faint line between label rows.
- **Selected Tint** (selected): the fill of the selected label row, under its green outline.
- **Drop Tint** (drop): a drop zone while a file is dragged over it.
- **Unprinted Stock** (stock) with a **Blank Stroke** (blank): an empty sticker cell. The stroke is set at 3.5:1 on white so a cleared check is visible without competing with a fired one.

### Named Rules
**The One Meaning Rule.** Each sticker colour belongs to one family of signal. Never use yellow, orange, magenta or blue as decoration, as a category colour or as a status for something that is not that signal.

**The Red Is a Decision Rule.** Hold Red marks holding a version back and nothing else: not errors, not warnings, not decoration, and never a step on a severity scale. Errors print in Script Print.

**The Quiet Routine Rule.** A routine label is ink on white with empty stock in every cell. Full colour appears only where a check fired at review or block level; a note prints on white with a coloured edge.

## Typography

**Display Font:** Archivo Variable (with Archivo, then system-ui)
**Body Font:** Archivo Variable at normal width
**Label/Mono Font:** Archivo at 72% width for labels and figures; the platform monospace stack only inside code, install script text and the markdown well.

**Character:** One grotesque stretched and squeezed like label printing. The condensed heavy verdict reads like the large print on a pharmacy label; the narrow bold reads like sticker copy.

### Hierarchy
- **Display** (800, 1.875rem, line-height 1, 62% width): the verdict word only. Drops to 1.375rem below 560px.
- **Headline** (800, 1.875rem, 72% width): the package name printed on the inspector's dispensing label.
- **Title** (600 to 750, 1.0625rem): the verdict sentence and panel titles such as Compare lockfiles.
- **Body** (400, 0.9375rem, line-height 1.5): interface and evidence text, held to about 66 to 70ch in the inspector.
- **Figure** (600, 72% width, tabular figures): versions, dates, counts and file sizes, so columns of numbers align.
- **Sticker** (750, 0.8125rem, 72% width): the words on an auxiliary sticker.
- **Label** (650, 0.75rem, 72% width): column heads, field captions on the label and the label band.

### Named Rules
**The One Family Rule.** Hierarchy comes from width, weight and size inside Archivo. Do not add a second display or text face; monospace is reserved for literal code.

**The Tabular Figures Rule.** Any version, date or count that may sit above another uses tabular figures.

## Layout

Two panels side by side under a full-width rail and verdict strip. On wide screens the page is exactly one viewport tall and each panel scrolls inside itself: the label list takes 58 parts and the inspector 42, with a 16px gutter and 20px page padding. Inside panels, rows and fields use a 14px inset in the list and 20px in the inspector.

Each label row is a four-column grid: a 22px severity mark, the package name over its dependency path, the change (from and to versions over the change kind), and the sticker column. Rows are at least 58px tall. The sticker column is six fixed 54px cells in the order advisory, script, publisher, provenance, age, origin. Routine labels stay in the same list, after a divider row that counts them ("69 other changes: nothing needs a look").

Responsive behaviour, as built:
- At 1100px and below, cells narrow to 42px, column words switch to short forms (Adv., Publ., Prov.), and the four label fields in the inspector fold into two by two.
- At 900px and below, the rail wraps with the pull request field on its own line, the verdict strip stacks, the two panels stack, and the list scrolls within 62% of the viewport height.
- At 560px and below, the change column is dropped and the versions print under the package name, cells shrink to 28px with 24 by 18px stickers, column words are replaced by a single legend line under the head, the wordmark hides its name, and Compare files becomes Compare.

**The Fixed Cell Rule.** A sticker always sits in its own column, in the same position on every row, whether or not it fired. Never collapse empty cells or reorder them by what fired.

## Elevation & Depth

Nearly flat. The two work panels sit on the counter with one soft two-layer shadow, enough to read as stock lying on a surface; everything inside them is flat and separated by 1px rules. Stickers, marks, the rail and the verdict strip carry no shadow and no gradient.

### Shadow Vocabulary
- **Stock on counter** (`box-shadow: 0 1px 2px rgb(23 32 29 / 0.08), 0 4px 12px rgb(23 32 29 / 0.06)`): the label list and inspector panels only.

### Named Rules
**The Flat Stock Rule.** Stickers are flat printed colour. No shadow, glow, gradient or bevel on a sticker or severity mark.

## Shapes

Small, near-square corners throughout, as on cut label stock. Controls and panels use a 6px radius, segmented options 4px, and stickers 3px. Every sticker is a rectangle, never a pill or a circle.

Shape carries severity alongside colour. Severity marks are an octagon for hold, a triangle for needs a look, a small dot for a note and nothing for routine. Anything that turns Hold Red changes silhouette as well as colour: a blocking sticker cell and a block-level inspector sticker both have their corners clipped by 5px into an octagon-like plate.

The inspector head is ruled like a printed label: a 1.5px ink rule closes it, an ink hairline sits above the fields, and 1px strong rules divide the four fields.

**The Rectangular Stock Rule.** Stickers are rectangles with small corners (3px in the interface, 1.5 units on the 10 by 7 sticker in the logo). Only a blocking sticker departs from that, by clipping its corners.

## Components

### Buttons
- **Shape:** gently squared corners (6px), 38px tall on the counter and 40px on the rail, weight 650.
- **On the rail:** Review is a pale Rail Ink plate with green text that brightens to white on hover. Compare files and the examples menu are transparent with a Rail Line stroke and darken to Rail Deep on hover or while open.
- **On the counter:** the primary button is rail green with Rail Ink text, deepening on hover; the default button is white with a Rule Strong stroke and a Tint hover; the quiet button has no stroke and grey text that darkens on hover. Disabled buttons drop to 55% opacity.
- **Focus:** a 2px ink outline offset 2px everywhere, switched to Rail Ink on the rail.

### Segmented filter
- **Style:** a Rule Strong outlined tray with 2px padding. The chosen option is solid ink with white text; counts inside sit in tabular figures at reduced weight.

### Inputs / Fields
- **Rail field:** the pull request link field is set into the rail in Rail Deep with a Rail Line stroke that turns Rail Ink on focus.
- **Counter fields:** white with a Rule Strong stroke and 6px corners; the filter field's stroke turns ink on focus.
- **Drop zones:** a 1.5px dashed Rule Strong stroke on Tint, which turns solid green when filled.

### Navigation
- **Rail:** wordmark, link field and Review on the left, Compare files and the examples menu on the right.
- **Inspector tabs:** text tabs with a 2.5px ink underline on the selected tab and grey text otherwise.

### Label row (signature)
A row in the list is one dispensing label. The selected row takes a pale green tint and a 1.5px green inset outline. Package names in flagged rows are 750 weight; routine and note rows drop to 550. Versions read old, arrow, new in narrow tabular figures, with the change kind under them.

### Sticker cell (signature)
One cell per signal in the fixed column. Fired: a 30 by 21px rectangle in the family colour with a 14px stroke pictogram. Clear: unprinted stock with a 1px Blank stroke. Could not run, or the package was removed: an 8px dash. Blocking: Hold Red with clipped corners. On each new report the fired stickers stamp in once, dropping 5px and settling from a 6 degree tilt and 115% scale over 420ms with a 28ms stagger per row, capped at the fifteenth row. Opacity does not change, so a sticker is never invisible. Reduced motion removes the stamp.

### Auxiliary sticker (signature)
The full sticker in the inspector: a white pictogram panel joined to a coloured word panel, 3px corners and a 1.5px stroke in the family colour. Review signals print full colour; a note prints its words on white in the family's print colour, so routine evidence stays quiet. A block-level signal prints Hold Red with the same 5px clipped corners as a blocking cell. Signals outside the six families print on Tint with an ink stroke.

A signal that is only blocking as part of a combination is red with clipped corners in its list cell, but keeps its family colour in the inspector. This is intended: the red hold notice above the stickers names the combination, so each sticker below it still says which family it belongs to.

### Dispensing label head (signature)
The top of the inspector. A green band carries the severity mark and words on the left and the change kind on the right; on a hold the band turns Hold Red. Below it the package name in the headline style, then four ruled fields: Strength (the new version), Replaces (the old version, struck), Supplied by (the publisher) and Dated. A line under the fields traces why the package is installed.

### Registration table
Old and new facts in the same rows, side by side: publisher, publish time, build record, install scripts, deprecation. Values that changed print struck in Ink 3 on the old side and at 750 weight on the new side.

### Verdict strip
White strip under the rail. The verdict word in the display style with its severity mark, then one sentence and the added, upgraded and removed counts. The right side holds the report source, or a 4px progress meter in rail green while a review runs. While it waits for the server it sweeps between 8% and 35% width; under reduced motion it holds still at half width.

## Do's and Don'ts

### Do:
- **Do** give every signal a fixed cell in the order advisory, script, publisher, provenance, age, origin.
- **Do** show a cleared check as unprinted stock with a 1px Blank stroke, and a check that could not run as a dash.
- **Do** pair every severity colour with a shape: octagon, triangle, dot, or clipped corners on a blocking sticker.
- **Do** print old values struck through beside new ones, in the same row or field.
- **Do** set versions, dates and counts in narrow tabular figures.
- **Do** keep routine labels in the list under a divider row that counts them.

### Don't:
- **Don't** use a sticker colour for anything other than its signal family (Script Print for error text is the one exception), or Hold Red for anything other than holding a version back.
- **Don't** add shadows, gradients or glows to stickers, marks or the rail.
- **Don't** round stickers into pills or circles.
- **Don't** add pass or fail badges, score gauges or green "safe" marks; a routine label is simply clean.
- **Don't** add a second typeface outside literal code.
- **Don't** fade stickers in or out; motion is a single stamp per report and nothing under reduced motion.
- **Don't** print error messages in red; errors use Script Print.

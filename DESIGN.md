# DESIGN

The visual and behavioural contract for the SYNOVA shell and its three apps.
It is derived from the approved prototype in `docs/design/prototype/`
(`Main`, `Engine1`, `Engine2`, `Strains`). Those files are references written
in a canvas format, not app code. Product context is in [PRODUCT.md](PRODUCT.md).
Rationale and history are in
[docs/specs/spec-shared-frontend-layer-one.md](docs/specs/spec-shared-frontend-layer-one.md)
and [docs/specs/spec-ui-redesign.md](docs/specs/spec-ui-redesign.md).

The identity is **the team wiki's two-theme palette set as a printed
reference work** (ui-redesign, 2026-10-20): parchment and navy ink by day,
night navy and cream by night, chosen by the reader's system setting. Two
bands carry it. The **project band** holds the shell header. The **claim band**
holds what a tool says about how far it can be trusted (the Engine 1 notice).
Heavy ink **frame rules** open each section and close each table. A
**highlighter** fill marks whatever is flagged, refused or not verified.

## 1. Non-negotiables

A change that breaks any of these is rejected, however good it looks.

1. **Disclosure panels and the Engine 1 notice are always visible and cannot
   be dismissed.** This covers evidence labels, layer notes, provenance,
   standing limitations, run notes and the Engine 1 notice. They have no close
   control, are never collapsed by default, and are never hidden at any
   breakpoint. Native `<details>` is allowed only for *supplementary* detail,
   such as a catalogue hit's full citation. Its *presence* must still show in
   the collapsed row. Motion never applies to these panels beyond a fade of the
   Engine 1 notice on arrival.
2. **Status = text + colour + shape, never colour alone** (WCAG 1.4.1). Use the
   `status_label` macro. The accent (rust by day, gold by night) and a
   diamond mark *predicted* (and *positive / in-catalogue* inside a table);
   the support blue and a square mark *measured*; ink words on the highlighter
   with a triangle mark *flagged / refused / stalled*. Every mark has a word
   beside it.
3. **Evidence labels and citations stay beside their numbers.** They sit in
   the same row or cell, or directly under the value. Never move them to a
   footnote, tooltip, hover or another section. Every figure carries its
   evidence label and says so again in its caption.
4. **No decorative or unsupported numbers or claims.** Every figure on screen
   comes from an engine response or a cited source. No hero stats, invented
   metrics, placeholder counts or confident restatements ("best", "optimal",
   "recommended", "predicts yield"). A count shown on a card is computed from
   the data it describes.
5. **Templates keep `StrictUndefined` and the shared `results_table` macro.**
   There are no bespoke tables. If the macro cannot serve a case, record that
   as a finding.
6. **All existing HTTP tests keep passing.** Assertions use element IDs and
   content, so keep both stable.
7. **Brand palette and typography come from the team wiki and are used
   exactly as given (section 2).** The palette, both themes and the
   high-contrast overrides were supplied by the team on 2026-10-20. Never
   re-tune a colour. Raise problems with the wiki team.

## 2. Tokens

The source of truth is the single `:root` block in `shell/static/styles.css`.
It is the only place a colour value may be written. Both themes live in it as
`light-dark(day, night)` pairs (`color-scheme: light dark`), and the
high-contrast values are declared there too and only pointed at by a
`prefers-contrast: more` block. Components read semantic aliases, never a
palette token.

| Wiki token | Day | Night | Role |
|---|---|---|---|
| `--ground` | #f5e1b6 parchment | #061730 night navy | page |
| `--ground-2` | #eac78c | #142d53 | wells: panels, asides, key, footer |
| `--ink` | #07183a navy | #efe6cc cream | text, frame rules, primary button |
| `--ink-2` | #37496a | #bbb095 | secondary text, control borders |
| `--rule-soft` | navy at 18% | cream at 18% | hairlines |
| `--accent` / `--accent-text` | #af2e0f / #9c2405 rust | #f0b13f gold | predicted evidence, links, focus ring |
| `--accent-band` | #f4b93c gold | #ab331c red | the highlighter (flagged), selection |
| `--support` | #2550a4 blue | #70b0f1 light blue | measured evidence and its actions |
| `--band-project` | #174194 blue, text #f5e1b6 | #f0b13f gold, text #061730 | shell header |
| `--band-claim` | #8d1d05 red, text #f5e1b6, emphasis #f4b93c | #11458c blue, text #efe6cc, emphasis #f0b13f | Engine 1 notice |
| `--clay`, `--clay-sheen` | #a8744b, #c58f60 | #b88a64, #f0b13f | illustration only; declared, unused |

High contrast (`prefers-contrast: more`): ink #020b1f by day and #fffbea by
night, accent text #7a1c04 and #ffc95c, hairlines at 55%. The orbit-scene
tokens of the wiki are not declared: no page here carries that scene.

Every text and surface pairing holds 4.5:1 in all four variants (day, night,
and each in high contrast), checked at the source by
`tests/shell/test_shell.py` and in the rendered page by
`tests/visual/geometry.py`. The heatmap ramp has five steps from the ground to
the project blue (day) or the gold (night); steps 0 to 2 take ink and steps 3
and 4 take the ground colour, every step at 4.77:1 or more.

**Type.** Three OFL families, bundled locally as subsetted woff2 (no CDN):
Fraunces for headings, Source Serif 4 for body and captions, IBM Plex Sans for
labels, navigation, buttons, tables and every number in a table or chart. None
has glyphs for ◆ ■ ▲ ● or →, so those marks are drawn with CSS or inline SVG.
A fixed scale of about 1.2: 13, 15, 18, 22, 28, 36 and 46 px (`--step--1` to
`--step-5`); h1 is 46 px (36 px on a phone), a section title 28 px (24 px).

**Typography rules** (Butterick's *Practical Typography*, binding):

- Body 18 px on a 1.45 line height. Prose measure 60ch, lead measure 45ch.
- Kerning, ligatures and optical sizing on.
- Curly quotes and apostrophes, real dashes, the ellipsis character. The
  `typeset` template filter applies these to engine text at render time.
- Bold or italic sparingly, never both together. No underline except links
  and the dotted underline of a glossary term.
- All caps only for labels under one line, letterspaced 8%.
- Tabular, lining figures in tables and charts; old-style figures in prose. A
  non-breaking space between a number and its unit; a percent sign stays tight.

**Space.** A 4 px base step: 0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4.5 rem. Content
is held to a 1200 px column with a `clamp(16px, 4vw, 56px)` gutter.

**Surfaces and rules.** Ground for the page; a well (`--ground-2`) for what
the reader works with or reads aside (panels, the key, choices, the strain
form, the footer). A section opens on a 3 px ink frame rule with its title
under it; a table sits between two 3 px ink rules with a 1.5 px rule under its
header and hairlines between rows (a printed table). Square corners. No
gradients, glass, imagery or texture. The only colour fields are the two
bands, the highlighter and the heatmap.

## 3. Components

- **Shell chrome:** the project band holds the SYNOVA wordmark, the team line
  and the navigation naming the apps; the current app has `aria-current="page"`
  and a 4 px rule in the band's own text colour. The footer is a well under a
  frame rule. The landing page has a highlighter rule under the header.
- **Evidence label:** a text chip with a 1.5 px border in its evidence colour,
  a tint of it behind, and a shape mark (diamond = predicted, square =
  measured). It sits above each page's heading, on each landing column and on
  every figure. As a glossary button it keeps a 44 px target and its own type.
- **Engine 1 notice:** the claim band, a permanent panel on every Engine 1
  page, visible without scrolling at 1280×800, under a 3 px rule in the band's
  emphasis colour. It is not a toast or banner, has no close control, and only
  fades in.
- **Landing apps:** an index of four ruled columns under a frame rule, not
  floating cards.
- **Disclosure panel:** a well with a caps heading, always expanded.
- **Figure:** a numbered figure with a text alternative (`<title>` and
  `<desc>`), axis labels with units, a caption that restates the evidence
  type, and a data twin. Series differ by line style, marker shape and direct
  label as well as colour.
- **Heatmap:** each cell prints its value; colour only repeats it. A stalled or
  no-growth cell says so in words, and a no-growth cell is on the highlighter.
- **Results table:** the shared macro only, framed as above. It scrolls
  horizontally inside its own wrapper and never scrolls the page.
- **Status label:** the `status_label` macro only. A flagged label is ink on
  the highlighter with a triangle.
- **Glossary term:** the word stays in its sentence with a dotted underline
  and a small ring; its button is at least 24 px tall.
- **Forms:** labels above controls; cited bounds as visible text beside the
  input (never a placeholder); a refusal appears beside the field in words.
  Text controls are at least 44 px tall; checkboxes and radios are 24 px
  inside 44 px labels. A refused field takes a 2 px ink border and the
  predicted tint.

## 4. Motion

Motion explains; it does not decorate.

- **Web Animations API, no animation library.** Motion uses
  `element.animate` and `IntersectionObserver`, which the browser provides.
  There is no animation library and no npm dependency for motion. Scripts are
  same-origin files in `shell/static/`; there is no inline script and no CDN.
- **Reduced motion shows the final state instantly.** All JavaScript motion
  runs only when `(prefers-reduced-motion: no-preference)` matches. A reader
  who has asked for reduced motion gets every element in its final state at
  once, because nothing hides anything for them. If the preference changes
  while a page is open, every running animation is finished at once.
- **Allowed:** reading-order reveals on arrival, a chart's lines drawing in
  along the time axis, a state change (form to result, a refusal opening beside
  its field), a replay of the time course, and hover or focus feedback.
- **Never:** counting a number up (final values are in the DOM from the start),
  parallax, looping animation, motion on any disclosure panel (the Engine 1
  notice only fades), or motion that delays a number appearing.
- **The time-course readout shows only computed sample points.** While the
  chart plays, the readout steps through the engine's sample points; it never
  shows an interpolated value.
- **CSS.** Every `transition`, `animation` or `transform` in the stylesheet
  sits inside `@media (prefers-reduced-motion: no-preference)`. A test fails on
  anything outside it, or in an inline style.

## 5. Accessibility floor

Visible focus ring (2 px, offset 3 px) in the accent, and in each band's own
text or emphasis colour on the bands; a browser test tabs through every page
in both themes and requires 3:1 for the ring. Keyboard reachable throughout.
Every control is at least 24×24 px (WCAG 2.5.8) and text controls and chips
44 px; a link inside a sentence is exempt, as the rule allows. AA contrast for
all text, checked at the source and in the rendered page in both themes. Text
resizes to 200% without loss of content. 360 px works with no horizontal page
scroll and no clipped text. Charts have text alternatives and data twins.
Colour is never the only encoding. The theme follows the system setting; there
is no toggle.

## 6. Visual tests

Six pixel references remain, all lossless WebP in light theme: the landing
page at 1280 and 360 px, the opening of Engine 1 at both widths, Engine 2 and
Strain comparison at 1280 px (`tests/visual/test_visual.py`). Everything else
is checked by geometry and accessibility assertions on every page, at 360 and
1280 px, in both themes (`tests/visual/geometry.py`): no sideways overflow, no
clipped text, 24 px targets, visible focus at 3:1 and AA text contrast.

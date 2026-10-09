# DESIGN

The visual and behavioural contract for the SYNOVA shell and its three apps.
It is derived from the approved prototype in `docs/design/prototype/`
(`Main`, `Engine1`, `Engine2`, `Strains`). Those files are references written
in a canvas format, not app code. Product context is in [PRODUCT.md](PRODUCT.md).
Rationale and history are in
[docs/specs/spec-shared-frontend-layer-one.md](docs/specs/spec-shared-frontend-layer-one.md)
and [docs/specs/spec-ui-redesign.md](docs/specs/spec-ui-redesign.md).

The identity is **a dark lapis instrument panel**: a deep blue ground, cream
text, gold for what is predicted and pale blue for what is measured. A single
gold rule is the only decoration.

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
   `status_label` macro. Gold marks *predicted* (and *positive / in-catalogue*
   inside a table), pale blue marks *measured*, ember marks *flagged /
   refused / stalled*. Every mark has a word beside it.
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
7. **Brand palette and typography come from the wiki and the approved
   prototype, and are used exactly as given (section 2).** Never re-tune a
   colour. Raise problems with the wiki team.

## 2. Tokens

The source of truth is the single `:root` block in `shell/static/styles.css`.
It is the only place a colour value may be written; components read semantic
aliases and never a raw value. Tints are tokens, not ad-hoc `rgba()` values.

| Role | Token | Value |
|---|---|---|
| Ground | `--page-background` (`--color-lapis-deep`) | #0F2E5C |
| Panels, table headers, inputs | `--dense-surface` (`--color-panel`) | #0B2448 |
| Text | `--page-text` (`--color-cream`) | #F2E6C9 |
| Secondary text (86%) | `--page-text-secondary` | #D2CCBA |
| Muted text (72%) | `--text-muted` | #B2B2AA |
| Links, predicted evidence, primary action | `--color-gold` | #D4A845 |
| Gold hover | `--color-gold-bright` | #E9C66B |
| Measured evidence, Engine 2 and Strain action | `--color-mist` | #9DB8E3 |
| Measured hover | `--color-mist-bright` | #BCD0EE |
| Flagged, refused, stalled (text) | `--color-ember-light` | #F0A35E |
| Flagged (rule, border) | `--color-ember` | #E08A3C |

Hairlines, chip fills and cell borders are cream, gold or pale-blue tints
declared in the same block (`--rule`, `--rule-strong`, `--fill-predicted`,
`--fill-measured`, `--fill-flagged`). A heatmap ramp has five discrete steps
(`--ramp-0` to `--ramp-4`) with a text colour chosen per step so that every
printed value holds 4.5:1. The mid-lightness steps that fail contrast in
both cream and lapis ink are skipped.

**Type.** Three OFL families, bundled locally as subsetted woff2 (no CDN):

- **Fraunces**: headings and the display numerals on cards.
- **Source Serif 4**: body text and captions.
- **IBM Plex Sans**: labels, navigation, buttons, table headers and every
  number in a table or chart.

None of the three has the glyphs for the shape marks ◆ ■ ▲ ● or the arrow →,
and the fallback would be a system font. Those marks are drawn with CSS or
inline SVG, never typed as characters.

**Typography rules** (Butterick's *Practical Typography*, binding):

- Body 18 px on a 1.45 line height (allowed range 17–20 px, 120–145%). Prose
  measure 60ch, lead measure 45ch (allowed 45–90 characters).
- Kerning on (`font-kerning: normal`, `kern` and `liga`), optical sizing on.
- Curly quotes and apostrophes, real en and em dashes, the ellipsis character,
  one space between sentences. The `typeset` template filter applies these to
  engine text at render time; the engine data is never altered.
- Bold or italic sparingly, never both together. No underline except links.
- All caps only for labels under one line, with 5–12% letterspacing (`.caps`
  is 9%). No fake small caps.
- Paragraph spacing, never first-line indents. Centred text sparingly.
- Tabular, lining figures in tables and charts. A non-breaking space between a
  number and its unit (30 °C, 72 h, 5 g/L); a percent sign stays tight (30%).
- Fonts that have a design reason (Fraunces display) are not used below 22 px.

**Space.** A 4 px base step (0.25 rem): 0.25, 0.5, 0.75, 1, 1.5, 2, 3 rem.
Content is held to a 1200 px column with a `clamp(16px, 4vw, 56px)` gutter.

**Surfaces follow density.** Ground for the page, panel for anything the reader
works with (forms, notices, tables, cards). Panels separate by hairline, not
by shadow. No gradients, glass or imagery. **A single gold rule under the
landing header is the only decoration**; there is no pattern, brick or motif.

## 3. Components

- **Shell chrome:** the SYNOVA wordmark with the team line, a navigation
  naming the three apps, and a footer. The current app is marked with
  `aria-current="page"` and an underline in the app's evidence colour.
- **Evidence label:** a text chip with a shape mark (gold diamond =
  predicted, pale-blue square = measured). It sits above each page's heading,
  on each landing card and on every figure.
- **Engine 1 notice:** a permanent gold-bordered panel on every Engine 1 page,
  visible without scrolling at 1280×800. It is not a toast or banner, has no
  close control, and only fades in.
- **Disclosure panel:** a panel with a caps heading, always expanded.
- **Figure:** a numbered figure with a text alternative (`<title>` and
  `<desc>`), axis labels with units, a caption that restates the evidence
  type, and a data twin (the table stays). Series differ by line style, marker
  shape and direct label as well as colour.
- **Heatmap:** each cell prints its value; colour only repeats it. A stalled
  or no-growth cell says so in words.
- **Results table:** the shared macro only. It scrolls horizontally inside its
  own wrapper and never scrolls the page. Numbers align by tabular figures.
- **Status label:** the `status_label` macro only.
- **Forms:** labels above controls; cited bounds as visible text beside the
  input (never a placeholder); a refusal appears beside the field in words,
  with the variable and permitted range. Controls are at least 44 px tall.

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

Visible focus ring (2 px gold, offset). Keyboard reachable throughout. AA
contrast is checked at the source and in a browser test for status labels.
Targets are 44 px. Text resizes to 200% without loss of content. Phone width
(360 px) works with no horizontal page scroll. Charts have text alternatives
and data twins. Colour is never the only encoding.

# DESIGN

The visual and behavioural contract for the SYNOVA shell and its four tools
(Engine 1, Engine 2, Strain comparison, Lab data). Product context is in
[PRODUCT.md](PRODUCT.md). The code and typography rules in
[CLAUDE.md](CLAUDE.md) bind this file too.

The identity is **the datasheet** (redesign of 2026-12-18): a manufacturer's
specification sheet. White paper and black ink by default; near-black paper and off-white ink
only when the reader presses the Dark mode toggle in the header. One centred
1080 px column. Heavy rules open each section and close each table; hairlines separate
rows. One green marks predicted evidence and one blue marks measured evidence.
Numbers are set in a monospaced figure face, so a column of values lines up
like a printed specification. The earlier look (the team wiki's parchment
and navy palette, three typefaces, the project and claim bands) is retired.

The direction was chosen from three static mockups in
[design-directions/](design-directions/) (direction B, with direction C's
four distinct chart colours).

## 1. Non-negotiables

A change that breaks any of these is rejected, however good it looks.

1. **A page is a title, one sentence, then the tool.** At most about 40
   words of prose above the first input. Each input is a label with its
   unit, the box, and at most one short line (its range). Each fact is said
   once per page: measured against predicted is explained on the landing
   page only, and Engine 1's failed validation is one sentence beside its
   result. Everything else that has value (method notes, where values come
   from, long caveats, the page's one **Sources** list) sits in one
   collapsed **About this tool** section at the bottom of the page. It is
   held there, never deleted. No author-year citation, DOI or table
   reference appears in page text, captions or input notes.
2. **Status = text + colour + shape, never colour alone** (WCAG 1.4.1). Use the
   `status_label` macro. Green and a diamond mark *predicted* (and *positive /
   in-catalogue* inside a table); blue and a square mark *measured*; ink words
   on the highlighter with a triangle mark *flagged / refused / stalled*.
   Every mark has a word beside it.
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
   There are no bespoke tables.
6. **All existing HTTP tests keep passing.** Assertions use element IDs and
   content, so keep both stable.
7. **Colour values are written once.** Every colour lives in the single
   `:root` block of `shell/static/styles.css`, as a `light-dark(day, night)`
   pair, and components read semantic aliases. A new colour is added there,
   checked for 4.5:1 against the surfaces it sits on, and given an alias.

## 2. Tokens

| Token | Day | Night | Role |
|---|---|---|---|
| `--ground` | #ffffff | #131416 | page |
| `--ground-2` | #f3f3f0 | #1e2023 | wells: the Engine 1 notice, the strain limits panel, the example note |
| `--ink` | #111111 | #f1f1ee | text, heavy rules, primary button |
| `--ink-2` | #555555 | #a9aaa5 | secondary text, control borders |
| `--rule-soft` | #dcdcd8 | #34363a | hairlines |
| `--accent` | #0b6e4f green | #5fcf9f | predicted evidence |
| `--support` | #1d4ea0 blue | #8fb4ff | measured evidence and its actions, focus ring |
| `--accent-band` | #f6e27a | #5b4c00 | the highlighter (flagged, refused, no growth), selection |
| `--ramp-0` to `--ramp-4` | white to #1b3a78 | #1e2023 to #d4e1fb | heatmap |

High contrast (`prefers-contrast: more`): ink #000000 by day and #ffffff by
night, secondary text #2b2b2b and #d6d6d2, hairlines darker.

The project and claim band tokens (`--band-project`, `--band-claim` and their
text) are kept as names because tests and components read them; the header
now sits on the ground with an ink rule under it, and the Engine 1 notice on
a well under a green rule.

Every text and surface pairing holds 4.5:1 in all four variants (day, night,
and each in high contrast), checked at the source by
`tests/shell/test_shell.py` and in the rendered page by
`tests/visual/geometry.py`. Heatmap steps 0 to 2 take ink and steps 3 and 4
take the ground colour.

**Type.** Two OFL typefaces, self-hosted as subsetted Latin woff2 from the
pinned `@fontsource-variable` packages (`npm run vendor`): **Chivo** for every
word (headings, body, labels, navigation, buttons, table text), **Source Code
Pro** for figures (number inputs, numeric table cells, chart ticks and
readouts, heatmap values). Glyphs neither face has (◆ ■ ▲ ● →) are drawn with
CSS or inline SVG.

| Role | Desktop | Phone (≤ 640 px) | Presentation |
|---|---|---|---|
| Body | 18 px / 1.4 | 16 px / 1.4 | 24 px |
| h1 | 56 px / 1.08 | 36 px | 72 px |
| h2 (section title) | 32 px / 1.15 | 26 px | 42 px |
| h3 | 24 px / 1.15 | 21 px | 32 px |
| Lead | 20 px | 18 px | 30 px |
| Small text, captions | 16 px | 16 px | 22 px |
| Caps label | 14 px, +0.08em | 14 px | 18 px |

Four heading sizes, on a 4:3 ratio from the body (18, 24, 32, 42, 56; h1
takes two steps). h4 is body size in bold.

**Typography rules** (Butterick's *Practical Typography*, binding):

- Body 18 px (16 px minimum on a phone) on a 1.4 line height; headings
  1.1 to 1.2. Line length 60 to 75 characters (max-width about 65ch).
- Kerning and ligatures on. Tabular, lining figures in tables, readouts and
  charts.
- Curly quotes and apostrophes, en dashes for ranges, the ellipsis
  character. The `typeset` template filter applies these to engine text at
  render time. A non-breaking space between a number and its unit.
- Bold or italic for emphasis, never both. No underline except links.
- All caps only for short labels, letter-spaced 0.08em.

**Space.** An 8 px rhythm: 0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4 rem. Content is
held to a 1280 px column (1600 px in presentation mode) with a
`clamp(16px, 4vw, 40px)` gutter. More space above a section than inside it.

**Surfaces and rules.** White ground. A section opens on a 2 px ink rule with
its title under it. A table sits between two 2 px ink rules with a 1 px ink
rule under its header and hairlines between rows. Square corners. No
gradients, glass, imagery or texture. The only colour fields are the wells,
the highlighter and the heatmap.

## 3. Components

- **Shell header:** SYNOVA, the team line (Al-Nahrain-IRAQ · iGEM 2026) and
  the four tools, on the ground, closed by a 1 px ink rule. The current tool
  has `aria-current="page"`, ink text and a 3 px ink rule under it.
- **Title block:** h1 in columns 1–7, lead in columns 8–12 (stacked under
  1000 px). The landing page has no eyebrow: the subject line sits above
  the lead as plain text.
- **Evidence label:** capitals in the evidence colour with a shape mark
  (diamond = predicted, square = measured). No box. As a glossary button it
  keeps a 44 px target.
- **Landing tools:** four ruled rows: name (a link), one sentence, evidence tag.
- **About this tool:** the `about` macro, a native `<details>` closed by
  default, ending in the Sources list. Secondary tools on a page (Engine 1's
  optimizer and strain simulation) and optional settings are closed
  `<details>` rows too.
- **Validation sentence:** Engine 1's failed validation, once, under its
  chart (or under the form before a run), marked by a flag-coloured rule.
- **Batch form:** the four conditions in one row; each value set large in
  Source Code Pro over a single ink rule, unit beside the name, bounds under
  it. A refused field takes the highlighter.
- **Figure:** chart in columns 1–8 and caption in 9–12 (stacked under
  1000 px), each opened by a 2 px ink rule. A numbered caption that restates
  the evidence type, a text alternative (`<title>`, `<desc>`) and a data twin.
- **Chart style:** hairline gridlines, ticks in Source Code Pro, axis titles
  in Chivo. Each series has its own colour, line style, marker and direct end
  label:

  | Series | Day | Night | Line | Marker |
  |---|---|---|---|---|
  | Sugar | #b45c00 | #cf6f12 | solid | circle |
  | Ethanol | #0d5f44 | #3cb98a | dashed 9/5 | square |
  | Glycerol | #5c2479 | #d6bdf0 | dash-dot | cross |
  | Biomass | #0e1a3f | #f3f5fb | dotted | triangle |

  Uncertainty bands take the series colour at 16% opacity. The four colours
  were checked for at least 8.9 L* between neighbours in greyscale and at
  least 18 ΔE under simulated protan, deutan and tritan vision, and each holds
  4.5:1 on the ground because the end labels use it. Engine 2's fold-change
  bars use measured blue for up and the sugar orange for down; an unresolved
  bar is a dashed outline. On a phone a chart keeps a 600 px minimum width and
  scrolls sideways inside its own box.
- **Heatmap:** each cell prints its value in Source Code Pro; colour only
  repeats it. A no-growth cell says NG on the highlighter.
- **Results table:** the shared macro only, framed as above. It scrolls
  sideways inside its own wrapper and never scrolls the page.
- **Status label:** the `status_label` macro only.
- **Glossary term:** the word stays in its sentence, marked by a small ring
  and not by an underline; its button is at least 24 px tall.
- **Buttons:** primary is ink fill with ground text, 48 px tall, green on
  hover; measured actions are blue. Secondary is a 1.5 px ink outline.
- **Forms:** labels above controls; cited bounds as visible text beside the
  input (never a placeholder); a refusal appears beside the field in words.
  Text controls are at least 44 px tall; checkboxes and radios are 24 px
  inside 44 px labels.

## 4. Motion

Motion explains; it does not decorate.

- **Web Animations API on normal pages; GSAP in presentation mode only.**
  GSAP 3.15.1 is vendored to `shell/static/vendor/gsap.min.js` and loaded only
  when presenting; `present.js` is the one script that uses it. Scripts are
  same-origin files in `shell/static/`; there is no inline script and no CDN.
- **Reduced motion shows the final state at once.** All JavaScript motion
  runs only when `(prefers-reduced-motion: no-preference)` matches.
- **Allowed:** reading-order reveals on arrival, a chart's lines drawing in
  along the time axis, a state change, a replay of the time course, and hover
  or focus feedback.
- **Never:** counting a number up, parallax, looping animation, motion on any
  disclosure panel (the Engine 1 notice only fades), or motion that delays a
  number appearing.
- **The time-course readout shows only computed sample points.**
- **CSS.** Every `transition`, `animation` or `transform` sits inside
  `@media (prefers-reduced-motion: no-preference)`. A test fails on anything
  outside it, or in an inline style.

## 5. Accessibility floor

Visible focus ring (2 px, offset 3 px) in the measured blue; a browser test
tabs through every page in both themes and requires 3:1 for the ring.
Keyboard reachable throughout. Every control at least 24×24 px (WCAG 2.5.8),
text controls and chips 44 px; a link inside a sentence is exempt. AA
contrast for all text in both themes. Text resizes to 200% without loss.
360 and 375 px work with no horizontal page scroll and no clipped text. Charts
have text alternatives and data twins. Colour is never the only encoding. The
theme is light by default; dark mode is behind the header's toggle.

## 6. Presentation mode

A guided demo for a projector: five screens in a fixed order, Overview,
Engine 1, Engine 2, Strain comparison, Lab data.

- **Keys:** P or `?present=1` starts it; the right arrow and Space go to the
  next screen, the left arrow to the previous one; Esc leaves. A small
  "2 / 5" counter sits in the top right corner. There are no other controls.
- **Each screen:** the tool's name, its one sentence, and its main result
  filling the rest of the screen: the Overview's four tools one line each,
  Engine 1's chart of its example run (30 °C, 100 g/L sugar, 0.1 g/L yeast,
  72 h) with its validation sentence, Engine 2's top ranked genes for the
  built-in example (labelled "Example data"), the strain heatmap, and Lab
  data's list of what can be uploaded. Header, footer, forms and About are
  hidden; nothing scrolls at 1920×1080 or 1280×720.
- **Type:** body 30 px, titles 64 px, always light.

## 7. Visual tests

Pixel references (lossless WebP, light theme) are in `tests/visual/references/`
and are regenerated when a page legitimately changes. Everything else is
checked by geometry and accessibility assertions on every page, at 360 and
1280 px, in both themes (`tests/visual/geometry.py`): no sideways overflow, no
clipped text, 24 px targets, visible focus at 3:1 and AA text contrast.

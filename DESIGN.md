# DESIGN

The visual and behavioural contract for the SYNOVA shell and its three apps.
This is a **refinement within the existing Ishtar Gate identity**, not a new
visual world. Product context is in [PRODUCT.md](PRODUCT.md). Rationale and
history are in [docs/specs/spec-shared-frontend-layer-one.md](docs/specs/spec-shared-frontend-layer-one.md)
and [docs/specs/spec-ui-redesign.md](docs/specs/spec-ui-redesign.md).

## 1. Non-negotiables

A change that breaks any of these is rejected, however good it looks.

1. **Disclosure panels and the Engine 1 notice are always visible and cannot
   be dismissed.** This covers evidence labels, layer notes, provenance,
   standing limitations, run notes and the Engine 1 notice. They have no close
   control, are never collapsed by default, and are never hidden at any
   breakpoint. Native `<details>` is allowed only for *supplementary* detail,
   such as a catalogue hit's full citation. Its *presence* must still show in
   the collapsed row.
2. **Status = text + colour, never colour alone** (WCAG 1.4.1). Use the
   `status_label` macro. Gold marks *positive / significant / in-catalogue*,
   ochre marks *flagged / caveated*. Gold never colours text, because it has no
   AA-verified text variant.
3. **Evidence labels and citations stay beside their numbers.** They sit in
   the same row or cell, or directly under the value. Never move them to a
   footnote, tooltip, hover or another section.
4. **No decorative or unsupported numbers or claims.** Every figure on screen
   comes from an engine response or a cited source. No hero stats, invented
   metrics, placeholder counts or confident restatements ("best", "optimal",
   "predicts yield").
5. **Templates keep `StrictUndefined` and the shared `results_table` macro.**
   There are no bespoke tables. If the macro cannot serve a case, record that
   as a finding.
6. **All existing HTTP tests keep passing.** Assertions use element IDs and
   content, so keep both stable.
7. **Brand palette and typography come from the wiki** and are used exactly as
   given (section 2). Never re-tune a colour. Raise problems with the wiki team.

## 2. Tokens

The source of truth is the `:root` block in `shell/static/styles.css`.

| Role | Token | Value |
|---|---|---|
| Page | `--color-cream` | #F2E6C9 |
| Text | `--color-lapis-deep` | #0F2E5C |
| Secondary text / links / measured mark | `--color-lapis` | #1E4B8F |
| Dense surface (tables) | `--color-lapis-pale` | #DCE4F0 |
| Notes / disclosure panels | `--color-surface-muted` | #E7D8B4 |
| Hairlines | `--color-border-subtle` | #DCC9A0 |
| Positive mark (non-text only) | `--color-gold` | #D4A845 |
| Flagged mark | `--color-ochre` | #B8722C |
| Flagged text / predicted mark | `--color-ochre-deep` | #8F5620 |

Components read **semantic aliases** only (`--page-text`, `--dense-surface`,
`--status-flagged`…). Never use a raw hex value in a component rule.

**Type:** Inter (headings, labels, nav, buttons, table headers) and Source
Serif 4 (prose). Both are self-hosted and subsetted. Body is 17px / 1.45,
prose measure is 60ch and lead measure is 45ch. Numbers in tables use
`font-variant-numeric: tabular-nums`. No CDN, no new font families.

**Space:** a 4px base step (0.25rem). Use the scale 0.25, 0.5, 0.75, 1, 1.5,
2, 3 rem, and no off-scale values.

**Surfaces follow density:** cream for the shell, lapis-pale under dense grids,
the muted surface for notes and provenance, the subtle border for hairlines.
Panels separate by surface and hairline, not by shadow. No gradients,
glassmorphism or decorative imagery.

## 3. Components

- **Shell chrome:** header with brand and navigation naming all three apps,
  plus a footer. The current page is marked with `aria-current="page"` and a
  visible non-colour cue.
- **Evidence label:** a text label with a left mark (lapis = measured,
  ochre-deep = predicted). It is permanent chrome placed above the result.
- **Engine 1 notice:** a permanent panel on every Engine 1 page that is
  visible without scrolling at 1280×800. It is not a toast or banner and has
  no close control.
- **Disclosure panel:** a muted surface with a hairline border and an Inter
  heading. It is always expanded.
- **Results table:** the shared macro only, on the lapis-pale surface. It
  scrolls horizontally inside its own wrapper and never scrolls the page. The
  empty state is written in words. Number columns use tabular figures.
- **Status label:** the `status_label` macro only.
- **Forms:** Inter labels with cited bounds shown as visible text next to the
  input, not as placeholder text. Errors appear inline next to the field, in
  words.

## 4. Motion (layer two, motion only)

Layer two is opened **for motion only**. The genome map, response surface and
time-course chart stay deferred.

- Allowed: `transition` on colour, background, border, opacity and outline for
  hover and focus, and a short reveal on native `<details>` supplementary
  content. Durations are 120–200ms with ease-out.
- Not allowed: motion on load, scroll effects, parallax, looping animation,
  motion on any non-dismissable panel, motion that delays a number appearing,
  or layout-shifting transforms.
- **Every motion rule is inside `@media (prefers-reduced-motion: no-preference)`.**
  The no-motion test in `tests/shell/test_shell.py` is replaced, deliberately,
  by a test asserting that every motion declaration sits inside that query.
- No JavaScript for motion.

## 5. Accessibility floor

Visible focus rings (2px lapis outline, offset). Keyboard reachable
throughout. AA contrast is checked at the source. Text resizes to 200%
without loss of content. Phone width (360px) works with no horizontal page
scroll.

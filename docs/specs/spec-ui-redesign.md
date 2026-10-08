## Problem Statement

Layer one gave the **shell** and its three apps (Engine 1, Engine 2, Strain
comparison) a correct, branded, motionless interface. It still reads as a set
of separate pages. Hierarchy, spacing, density and form treatment differ
between apps. Content hugs the left edge of a wide screen. The navigation does
not say where you are. Controls and fieldsets fall back to browser defaults,
and nothing answers hover or focus beyond what the browser draws.

Researchers using the tool have to re-learn each app's layout. iGEM judges
reviewing it see inconsistency where the science is careful. The interface
undersells the discipline the engines practise: the **evidence label**, the
**status semantics** and the refusals.

## Solution

A refinement of the whole interface **inside the existing Ishtar Gate
identity**. The wiki palette and fonts are unchanged, the information
architecture is unchanged, and nothing an engine claims changes.

- One shared visual language from the shell: a centred page frame, a spacing
  scale, a current-page cue in the navigation, themed browser surfaces (focus,
  selection, caret), shared form controls, tabular figures in the shared
  results table, and two shared components. These are the always-open
  **disclosure panel** and the **Engine 1 notice**.
- Each app adopts that language in its own ticket.
- Layer two opens **for motion only**: subtle hover and focus feedback on
  controls, given only to readers who have not asked for reduced motion.
- A binding contract, `DESIGN.md`, records the non-negotiables. Any design
  suggestion that conflicts with it loses.

## User Stories

### Orientation and navigation

1. As a researcher, I want the navigation to show which app I am in, so that I
   never lose my place when moving between engines.
2. As a screen-reader user, I want the current app announced as the current
   page, so that the location cue does not depend on sight.
3. As a colour-blind reader, I want the current-page cue to be a shape (an
   underline), not just a hue, so that I can see it.
4. As a researcher on a wide monitor, I want content held to a centred column,
   so that I do not read along the left edge of an empty screen.
5. As a researcher on a phone, I want the page to keep a fixed side gutter and
   never scroll sideways, so that I can review results away from my desk.
6. As a judge, I want the landing page to present the three apps side by side
   as peers on a wide screen, so that I grasp the tool's shape at a glance.
7. As a judge, I want the measured-versus-predicted explanation kept on the
   landing page, so that the project's central claim is taught before any
   result.

### Consistency

8. As a researcher, I want every app to use the same spacing, type scale and
   control styling, so that learning one app teaches me the others.
9. As a researcher, I want every form control (inputs, selects, checkboxes in
   fieldsets, buttons) styled the same way in every app, so that what is
   interactive is obvious.
10. As a researcher, I want fieldsets and their legends styled from the
    palette, so that grouped choices read as one designed form and not as
    browser defaults.
11. As a keyboard user, I want a visible focus ring in the palette on every
    focusable element, so that I always know where I am.
12. As a reader, I want selected text and the text caret themed from the
    palette, so that the browser's own surfaces do not break the brand.
13. As a researcher scanning a results table, I want numbers aligned digit for
    digit, so that I can compare magnitudes down a column.
14. As a researcher, I want table headers clearly separated from the data, so
    that I can find a column quickly on a dense grid.

### Evidence integrity (non-negotiables)

15. As a judge, I want disclosure panels (limits, layer notes, provenance, run
    notes, standing limitations) always visible and impossible to dismiss, so
    that no reader can hide the caveats that travel with a result.
16. As a researcher using Engine 1, I want the Engine 1 notice permanently
    visible without scrolling on a desktop screen, so that I cannot miss that
    its ranking fails validation.
17. As a colour-blind reader, I want every status shown as text plus colour,
    so that a flag is never carried by hue alone.
18. As a judge, I want each evidence label and citation kept beside the number
    it qualifies, so that I never have to hunt for a source.
19. As a judge, I want no decorative, invented or unsourced number or claim
    anywhere, so that everything on screen can be traced to an engine response
    or a cited source.
20. As a team member, I want every template to fail loudly on a missing
    variable, so that a blank cell never silently stands in for data.
21. As a team member, I want every table to keep coming from the one shared
    results-table component, so that status conventions and empty states
    cannot drift between apps.

### Motion

22. As a reader who has asked for reduced motion, I want nothing on the page
    to move, so that the tool is comfortable for me.
23. As any other reader, I want brief, subtle hover and focus feedback on
    links and controls, so that the interface feels responsive without being
    distracting.
24. As a reader, I want no motion on load, on scroll or on any disclosure
    panel, so that motion never delays or competes with a result or a caveat.
25. As the project lead, I want the motion boundary enforced by a test, so
    that it cannot erode one small addition at a time.

### Per-app adoption

26. As a researcher using Engine 1, I want each decision variable's cited
    bounds shown as visible text next to its input, so that I learn the
    permitted range before I submit.
27. As a researcher using Engine 1, I want refusals and validation errors
    shown inline in words next to the field, so that I can correct a request
    without reading a trace.
28. As a researcher using Engine 2, I want the upload, checklist, contrast and
    reference-confirmation screens to look continuous with the result, so that
    the flow reads as one tool.
29. As a researcher using Engine 2, I want a catalogue hit's presence visible
    in the collapsed gene row, with its full citation in the same row, so that
    the strongest evidence never needs a click to discover.
30. As a team member, I want Engine 2's role checklist to still start blank and
    contrast selection to still offer no default, so that the redesign does not
    reintroduce a choice made on my behalf (ADR-0001, ADR-0003).
31. As a researcher using Strain comparison, I want "no growth" and "no data"
    to stay visibly different in more than colour, so that a measured failure
    is never read as missing data.
32. As a judge, I want Strain comparison's dataset limits rendered in the
    shared disclosure-panel treatment, so that its caveats look like every
    other app's caveats.

### Review process

33. As the project lead, I want before-and-after screenshots at desktop and
    phone widths for every UI ticket, so that I can review design changes
    without running the app.
34. As the project lead, I want every existing test to pass unchanged, except
    the one agreed motion test, so that the redesign is provably
    presentational.
35. As the project lead, I want no new text claim added without a source, so
    that the redesign cannot quietly overstate the science.

## Implementation Decisions

- **Refine, don't replace.** The Ishtar Gate palette and the wiki's fonts are
  used exactly as given. Component rules read semantic aliases, never raw
  colour values. Colours are never re-tuned; problems go to the wiki team.
- **DESIGN.md is the binding contract.** Its section 1 (non-negotiables)
  overrides any design suggestion, including Impeccable's defaults. Two
  detector warnings are knowingly accepted because the brief pins them: the
  Inter face, and the evidence label's thick left mark.
- **Mode: Operate** on every surface, the landing page included. Researchers
  are the primary audience and judges the secondary one (PRODUCT.md).
- **Page frame.** One centred column with a maximum width and a fixed minimum
  gutter, applied to the header, the evidence-label slot, the main content and
  the footer through a shared inline padding value. No wrapper markup is added.
- **Current-page cue.** Each app's layout declares which app it is. The shared
  base layout marks that navigation link as the current page for assistive
  technology and underlines it. The landing and error pages mark nothing.
  Engine 2 renders without a request object, which is why the cue comes from a
  declared value and not from the URL.
- **Strict templates everywhere.** The shell and Engine 1 adopt strict
  undefined handling, which Engine 2 and Strain comparison already use, so all
  four template environments match.
- **Shared components live in the shell's stylesheet**: the spacing scale,
  form controls, fieldsets, the disclosure panel, the Engine 1 notice
  (distinguished by a heavier flagged-mark rule and a flagged-colour heading),
  and the results-table refinements (tabular figures, a stronger header rule).
  The results-table macro's markup contract is unchanged.
- **Motion (layer two, motion only).** Colour, background, border, underline
  thickness and focus-offset transitions on links and controls, 120–150 ms,
  exponential ease-out, all inside one reduced-motion query. No load, scroll,
  looping or panel motion, and no scripting. The genome map, response surface
  and time-course chart remain deferred.
- **Ticket order.** The shared layer (#45) lands first. Engine 1 (#46),
  Engine 2 (#47) and Strain comparison (#48) each depend only on it and are
  independent of each other.
- **Per-ticket workflow.** Impeccable shape, then build, then polish, then
  audit, then code review. The Impeccable detector runs once over the changed
  files.
- **No AI model is used in the tool**, so no README AI disclosure change is
  needed.

## Testing Decisions

- **A good test asserts only on what a user can observe**: rendered content
  and stable element IDs, through HTTP. Tests never name a template, macro or
  CSS class. This is the discipline that lets a redesign leave the suite
  untouched.
- **Seam: the shell's HTTP surface** (the existing shell suite), which reaches
  every route. The engine-level suites stay where they are, unchanged. No new
  seam is introduced. This reuses the seam chosen in the layer-one spec.
- **All existing tests pass unchanged**, with one agreed exception. Layer one's
  no-motion assertion is replaced by an assertion that every motion
  declaration in every served stylesheet sits inside the reduced-motion query,
  and that no inline style carries motion. It is checked by mutation: adding
  motion outside the query must fail it.
- **New assertions in #45**: the current app's navigation link is marked as
  the current page on each app, and not on the landing page.
- **Per-app tickets add assertions only for new observable content**, such as
  a panel's presence by its ID or an inline error's text. They never assert on
  styling.
- **Visual verification is manual and required.** Before and after
  screenshots at 1280 and 360 px for every page a ticket touches, plus one
  check with reduced motion on. A test client cannot see layout, contrast or
  motion.
- Type checking runs over the configured packages. Engine 1 is currently
  outside that configuration, which is recorded as a known gap and not fixed
  in this work.
- **Prior art**: the layer-one shell suite (palette, measure and no-script
  assertions) and the Engine 1 form tests.

## Out of Scope

- Visualisations: the genome map, Engine 1's response surface and the
  time-course chart (layer two beyond motion).
- Client-side sorting, filtering, searching or paginating.
- Any change to what an engine computes or claims, and any new copy that makes
  a claim.
- Dark mode.
- New fonts, new colours or a re-tuned palette.
- Adding Engine 1 to the type-checking configuration (a separate small fix).

## Further Notes

- Decisions were taken in a grilling session on 2026-10-08: refine within the
  identity; researchers then judges; motion only; tickets on GitLab.
- Opening layer two confirms the layer-one checkpoint required by
  `spec-shared-frontend-layer-one.md`.
- GitLab Free has no "blocks" link type, so the blocking edges are written in
  each issue's "Blocked by" section and the issues are linked as related.
- The spec is not published as its own issue (no new issues by instruction).
  The committed spec file is the tickets' parent.
- Tickets: #45 shared layer · #46 Engine 1 · #47 Engine 2 · #48 Strain
  comparison.

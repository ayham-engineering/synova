> **Historical note (2026-10-21).** This spec records the layer-one design. Since then the shell ships Fraunces, Source Serif 4 and IBM Plex Sans (not Inter) and a two-theme palette in one `:root` block; [DESIGN.md](../../DESIGN.md) is the current visual contract.

## Problem Statement

Both engines work through HTTP seams and neither has a usable face. Engine 2 renders a handful of small unstyled forms and a bare table of gene IDs, fold changes and adjusted p-values — the *input* to the layers, not their product. The ranked, translated, GO-matched, catalogue-annotated table the layers actually produce, which is the reason Engine 2 exists, renders to nothing at all. Engine 1 renders nothing whatsoever; it accepts a grid specification as JSON and returns JSON, and its own spec declared a browser interface out of scope.

So the project's two most careful pieces of work are, in practice, invisible to anyone unwilling to drive an HTTP client by hand. A judge, a teammate outside the software side, or an advisor cannot see the literature catalogue's quoted effect sizes, cannot see that Engine 1 refuses out-of-bounds requests on principle rather than answering them with a warning, and cannot see the measured-versus-predicted distinction the whole architecture rests on — because nothing in the tool ever shows it to them.

There is a second, sharper risk. The visual treatment this project wants — a genome map, animated result reveals, a simulation feel — is open-ended work with no natural stopping point, and it is exactly the kind of work that consumes all remaining time and leaves nothing shippable behind. A polished half-built interface is worth less than a plain complete one.

This spec is therefore scoped to **layer one only**: a complete, correct, fully branded, entirely motionless interface for both engines, shippable exactly as it stands. Layer two — animation, the genome map, the response-surface visualisation, the simulation feel — is separate work that builds on this and must never block it.

## Solution

A **shell**: a third application that owns the landing page, the shared templates, the stylesheet and the self-hosted fonts, and mounts the two existing engine applications beneath it. Neither engine imports the other and neither imports the shell. A mount is composition, not fusion — see ADR-0005.

Three things are shared across both engines, and nothing else is:

1. **The shell layout** — header, navigation naming both engines, footer, the Ishtar Gate palette as named custom properties, the two self-hosted variable fonts.
2. **One results table component** — used for Engine 2's ranked genes, Engine 1's condition ranking, and every error and rejection state in both engines. There is no bespoke per-page table.
3. **One status treatment** — a text label and a colour together, never a colour alone.

Every engine result carries a permanent **evidence label**: Engine 2's results are measured, Engine 1's are predicted. The label is layout chrome, not a dismissable banner, and the landing page teaches the distinction before a user reaches either engine.

Layer one has **zero motion**. No transitions, no animations, no transforms, no scripted reveals. Progressive disclosure uses the browser's native disclosure element. This is not a placeholder for animation; it is a complete interface that happens not to move.

## User Stories

### The shell

1. As a visitor, I want one address serving both engines, so that I do not have to know which port a given half of the project runs on.
2. As a visitor, I want a landing page naming both engines with one sentence each, so that I learn what the tool does before choosing a path into it.
3. As a visitor, I want the measured-versus-predicted distinction stated on the landing page, so that I understand the project's central claim before I see any result.
4. As a visitor, I want persistent navigation to both engines, so that I can move between them without returning to the start.
5. As a visitor, I want every page to carry the project's branding, so that a screenshot of any screen is recognisably ours.
6. As a developer, I want the shell to mount the engine applications rather than absorb their routes, so that each engine keeps its own exception handlers and its own test seam.
7. As a developer, I want neither engine to import the shell, so that both remain runnable and testable standalone exactly as they are today.
8. As a developer, I want neither engine to become the structural parent of the other, so that the module graph reflects that they are peers.

### Branding and typography

9. As a team member, I want the Ishtar Gate palette applied as named custom properties, so that a revision from the wiki team is a change to one block rather than a repaint.
10. As a team member, I want the palette's own variable names preserved from the wiki's stylesheet, so that a colour can be traced between the two without a translation table.
11. As a team member, I want cream as the page shell and lapis-pale as the surface beneath dense tables, so that tabular content reads on a cooler, lower-saturation ground than narrative content.
12. As a team member, I want muted surface and subtle border tokens used for notes and hairlines, so that supporting panels recede from the results they surround.
13. As a team member, I want Inter for headings, labels and buttons and Source Serif 4 for body prose, so that the interface matches the wiki's typographic system.
14. As a team member, I want both fonts self-hosted as subsetted woff2 assets served by the shell, so that the tool works offline and makes no third-party request under any circumstance.
15. As a team member, I want body text at 17px with 1.45 line-height and prose held to a 60ch measure, so that reading settings match the wiki's.
16. As a team member, I want lead text held to a 45ch measure, so that introductory copy matches the wiki's rhythm.
17. As a team member, I want real curly quotes, em and en dashes and kerning in rendered prose, so that typography is not visibly degraded relative to the wiki.
18. As a team member, I want each font declared with a real fallback stack, so that a font that fails to load degrades to something deliberate.
19. As a reader, I want every text and non-text contrast pair to meet WCAG AA, so that the palette's verified contrast survives its application here.

### The shared table

20. As a reader, I want one table component used everywhere, so that columns, status conventions and empty states mean the same thing on every page.
21. As a reader, I want each status shown as a text label alongside its colour, so that a status remains legible to me if I cannot distinguish gold from ochre.
22. As a reader, I want gold to mean positive, significant or in-catalogue, so that the strongest evidence is recognisable at a glance.
23. As a reader, I want ochre to mean flagged, caveated or needing attention, so that a caveat is visible without reading every cell.
24. As a reader, I want an ochre status rendered in its contrast-corrected deep variant wherever it appears as text, so that it stays legible at body weight.
25. As a reader, I want a table to remain readable on a narrow screen, so that I can review results on a phone.
26. As a reader, I want a table with no rows to say so in words, so that an empty result is distinguishable from a page that failed to load.
27. As a developer, I want error and rejection states rendered with the same table component as successful results, so that there is one pattern to maintain and one to learn.

### Engine 2's results

28. As a team member, I want the ranked gene table rendered in the browser, so that the layers' actual output is visible without reading JSON.
29. As a team member, I want each gene's systematic name, common name and functional description shown, so that the translation layer's work is visible rather than implied.
30. As a team member, I want the rank and the fold change with its direction shown, so that the ranking layer's ordering is legible.
31. As a team member, I want an unresolved gene shown as unresolved, so that a failed annotation lookup is not mistaken for a gene with no name.
32. As a team member, I want matched GO term names visible in the collapsed row, so that the broad-annotation layer's evidence does not require opening anything.
33. As a team member, I want a GO term's caveat shown wherever that term is the basis of a match, so that the osmotic-stress ambiguity travels with every match relying on it.
34. As a team member, I want a gene with no GO match shown as having no match among the terms checked, so that it is never read as a claim the gene is irrelevant.
35. As a team member, I want the presence of a literature-catalogue hit visible in the collapsed row, so that the highest-confidence evidence is never hidden behind a disclosure.
36. As a team member, I want a catalogue hit's intervention, quantified effect, stress condition, source paper and DOI available on expansion, so that a claim can be traced to its paper from within the interface.
37. As a team member, I want a secondary catalogue entry marked as not independently verified, in words, so that its lower confidence is as visible as the number it carries.
38. As a team member, I want the layer notes shown with the result — significance thresholds, the stated rationale, the GO terms checked, the catalogue's size and its inclusion bar — so that the rule that produced the table sits beside the table.
39. As a team member, I want the tested, not-testable and passed counts shown separately, so that a gene that could not be tested is never conflated with one tested and rejected.
40. As a team member, I want the provenance record shown — input path, reference and test group, contrast label, exclusions, and which filters we applied versus which are unknown upstream — so that any claim traces back to how the run was produced.
41. As a team member, I want each gene's chromosome and coordinates shown as a locus, so that position is available in the plain table and the later genome map needs no further backend change.
42. As a team member, I want the existing upload, role-checklist, contrast-selection and reference-confirmation screens restyled into the shell, so that the flow is visually continuous from upload to result.
43. As a team member, I want the role checklist to still start blank, so that restyling does not quietly reintroduce a pre-filled default (ADR-0001).
44. As a team member, I want contrast selection to still enumerate without choosing, so that restyling does not quietly turn a list into a default (ADR-0003).

### Engine 1's results

45. As a team member, I want a form for the grid specification, so that I can run a sweep without composing JSON by hand.
46. As a team member, I want each decision variable's cited bounds shown as visible labels with their citations, so that I learn the permitted range from the interface rather than from a rejection.
47. As a team member, I want the form pre-filled with the cited bounds and clamped to them, so that the common case needs no typing and an accidental over-reach is caught early.
48. As a team member, I want the server's bounds check to remain authoritative regardless of what the form permits, so that client-side convenience never becomes the real gate.
49. As a team member, I want to set the grid step per variable and the fixed horizon per run, so that the form exposes the full request the engine accepts.
50. As a team member, I want the condition ranking rendered in the shared table, so that Engine 1's answer is readable in the browser.
51. As a team member, I want titer, yield and productivity shown as three separate columns, so that no composite hides the trade-off I am supposed to be making (ADR-0004).
52. As a team member, I want a stalled condition labelled as stalled in words with its residual sugar shown, so that a failed high-sugar run is never read as merely lower-titer.
53. As a team member, I want the ranking framed as relative ordering rather than absolute prediction, in the page's own words, so that the interface never asserts more than the model can support.
54. As a team member, I want the run notes shown — every kinetic parameter with its value, unit, citation, source location, strain and substrate — so that the science is reviewable without reading code.
55. As a team member, I want a parameter recorded as a gap shown as a gap, so that an honest absence is visible rather than rendered blank.
56. As a team member, I want all three standing limitations shown in full with every result, so that strain mismatch, temperature-independent inhibition and lumped sugar travel with the answer.
57. As a team member, I want the enforced bounds shown with a successful run too, so that I can see what the search was allowed to consider.
58. As a team member, I want Engine 1's results labelled as predicted evidence from the engine's own response rather than from a template constant, so that the label cannot drift from what the engine actually claims.

### Errors and refusals

59. As a team member, I want a request outside the cited measurement range refused in readable prose naming the variable and its permitted range, so that Engine 1's most characteristic behaviour is visible in the interface rather than buried in a response body.
60. As a team member, I want a malformed grid specification rejected with a readable message naming the problem, so that a bad request is correctable without reading a validation trace.
61. As a team member, I want a rejected upload — non-integer counts, duplicate sample IDs, too few samples in a group, an incomplete checklist — explained in the same visual language as a successful page, so that a refusal reads as a considered decision rather than a crash.
62. As a team member, I want a refusal to preserve what I already entered where possible, so that correcting one field does not mean restarting the flow.
63. As a visitor, I want an unknown address to return a branded page with navigation, so that a mistyped URL leaves me inside the tool.
64. As a team member, I want a server-side configuration fault to stay distinguishable from a bad request I made, so that I can tell whether to fix my input or report a problem.

### The layering guarantee

65. As the project lead, I want layer one complete and shippable on its own, so that I can release it unchanged if time runs out.
66. As the project lead, I want to be told explicitly when layer one is done and verified in a browser, so that I have a known-good checkpoint before any further work begins.
67. As the project lead, I want no layer-two work started before that checkpoint is confirmed, so that the fallback is never left in a half-migrated state.
68. As the project lead, I want layer one to contain no motion at all, so that the boundary between the layers is unambiguous rather than a matter of degree.
69. As the project lead, I want that boundary enforced automatically rather than by promise, so that it cannot erode one small addition at a time.
70. As a developer, I want layer two to be purely presentational where possible, so that adding animation cannot destabilise a working backend.

## Implementation Decisions

- **A new shell application mounts both engines; it does not absorb them.** Each engine keeps its own application object, its own exception handlers and its own tests. Engine 2 does not become the host: making one engine structurally the parent of the other is the asymmetry the architecture avoids. Recorded as ADR-0005.

- **This spec supersedes two out-of-scope items in the Engine 1 conditions-optimizer spec**: a browser interface for Engine 1, and wiring Engine 1's output next to Engine 2's in the UI. Both were correct when Engine 1 had no computation behind its seam. They are deliberately reversed here, under the constraint that no view shows both engines' results together and every result carries its evidence label, so ADR-0004's prohibition on fusing them into one number is untouched. The superseded spec has been updated to point here.

- **Templating replaces hand-built string HTML.** Engine 2's current renderers escape every field by hand; that is survivable for a few small forms and not survivable for a branded shell, a nested gene table and run notes. Gene descriptions are third-party text from the reference annotation, so an angle bracket in a description is a live injection vector under the current approach. A template engine with autoescaping on by default removes the whole class. The existing renderers port across with their tests unchanged, since those tests assert on element IDs and content rather than on string construction. The pinned lockfile is updated in the same change, per the repo's hard constraints.

- **Server-rendered only.** No client-side rendering framework, no CDN, no scripting for layout or content. The engines already render server-side and this remains a single-user local tool. Client rendering would duplicate the palette outside the stylesheet and let the server-rendered forms drift from the client-rendered results.

- **Fonts are self-hosted subsetted woff2 assets served by the shell. No CDN under any circumstance.** Subset to the Latin range, the two variable fonts are a few hundred kilobytes together — far inside the repo size cap, and not a data artifact, so they belong in version control rather than on Zenodo.

- **The palette is declared once as custom properties, preserving the wiki's own variable names**, with semantic aliases layered on top so that component styles read in terms of meaning rather than hue. No component hard-codes a colour value, so a revision from the wiki team is one block.

- **Surface assignment follows data density**: cream for the page shell, lapis-pale for the surface under the gene table and any dense grid, the muted surface token for notes and provenance panels, the subtle border token for hairlines.

- **Status is always a text label plus a colour, never a colour alone.** Colour as the sole carrier of meaning fails WCAG 1.4.1 regardless of each colour's own contrast ratio, and a stalled fermentation and a catalogue entry that still needs primary verification are precisely the flags a reader must not miss. The label is one field in the shared component, not a separate pattern.

- **One results-table component serves both engines, every result page, and every error and rejection state.** Columns, status rendering, the empty state and narrow-screen behaviour are defined once.

- **Progressive disclosure uses the browser's native disclosure element** — no scripting, no animation, keyboard-accessible and correct without CSS. A gene's collapsed row always shows the matched GO term names and the *presence* of a catalogue hit; only the full quoted effect, condition, source and DOI sit behind the disclosure. The literature catalogue is the strongest evidence in the project and must not require a click to discover.

- **Genomic coordinates are plumbed from the reference annotation through into the ranked-gene row as a locus, in layer one.** The annotation data already carries chromosome, start, end and strand, and the loader currently discards them. Doing this now yields a locus column useful in the plain table on its own, and it means the later genome map is purely presentational rather than a visual feature reaching back into a backend schema. An unresolved gene carries no locus.

- **Engine 1's form pre-fills and clamps to the cited bounds, with citations shown as labels, while the server's refusal remains authoritative.** This does not conflict with ADR-0001 or ADR-0003: those forbid inferring the *user's choice* from their data. Displaying a variable's cited measurement range and defaulting the search to it states a published fact about the model rather than deciding anything on the user's behalf. The user still chooses the grid.

- **Errors and refusals use the same templates, palette and table component as successful pages.** Engine 1's out-of-bounds refusal already names the variable and its permitted range in its payload; the interface renders those fields as prose. A refusal is a considered output of this project, not an exception path, and it should look like one.

- **Every engine result page carries a permanent evidence label**, read from the engine's own response where the engine states it rather than hard-coded in a template, so the label cannot drift from the claim. It is structural chrome and cannot be dismissed.

- **Layer one contains no transition, animation, transform, scroll effect, or script that alters content.** The boundary between the layers is a mechanical rule rather than a judgement call, so that "is this layer one or layer two?" never needs arbitrating.

- **No AI model is used anywhere in this work**, so no README AI disclosure is required, for the same reason the optimizer needed none.

## Testing Decisions

- **A good test here asserts only on what a user of the interface can observe**: the rendered content and stable element IDs. No test names a template, a macro, a CSS class, or a rendering function. This is the same discipline that has kept the layers, the solver and the sweep free to restructure, and it is what will let layer two rewrite the entire presentation without touching a test.

- **One new seam: the shell's HTTP surface**, driven with the same test client the existing suites use. Because the shell mounts both engines, this is the highest seam in the codebase and it reaches every route in the project. All new tests for this feature go through it and nothing new is introduced below it.

- **The existing engine-level suites stay where they are, permanently.** They drive each engine's own application directly. Standalone testability of each engine is an ADR-0005 guarantee rather than a transitional state, so these are not migrated up to the shell.

- **The existing rendering tests must pass unchanged through the templating port.** They assert on element IDs and content, which is exactly the property that makes the port safe. If a test has to change to accommodate a template, that test was asserting on the wrong thing, and the change should be examined rather than waved through.

- **Every error and refusal path gets a test asserting the *reason* is rendered as readable text**, not merely that a rejection status was returned. The entire value of this work is that a refusal becomes legible; a test checking only the status code would pass against a blank page.

- **The layering guarantee is itself a test**: an assertion that no stylesheet served by the shell contains a transition, animation, keyframes or transform declaration. This makes the boundary mechanically checkable rather than a promise, and it will fail loudly the moment layer two begins — which is the intent, not a defect.

- Coverage should include, at minimum: the landing page naming both engines and stating measured versus predicted; both engines reachable from the shell's navigation; each engine still importable and testable standalone; Engine 2's full upload through checklist to result path rendering a ranked table carrying names, descriptions, GO matches, GO caveats, catalogue hits and layer notes; a secondary catalogue entry rendered with its unverified text label; a gene with no GO match rendered as no-match-among-terms-checked rather than as irrelevant; an unresolved gene rendered as unresolved; a locus rendered for a resolved gene; the provenance record rendered; the role checklist still rendering blank; contrast selection still rendering without a default; Engine 1's form rendering the cited bounds with citations; a successful sweep rendering the ranking with titer, yield and productivity as separate columns; a stalled condition rendered with the word "stalled" and its residual sugar; all three standing limitations and every parameter citation rendered; an out-of-bounds request rendering the variable and its permitted range as prose; a malformed grid rendering a readable reason; a rejected upload rendering a readable reason; an unknown address rendering a branded page with navigation; an empty table rendering an in-words empty state; and the no-motion stylesheet assertion.

- **Prior art is the existing layers and rendering suites** — one HTTP seam, assertions phrased in the user's vocabulary rather than the code's, and run-level notes asserted as first-class output rather than treated as cosmetic.

## Out of Scope

Everything below is **layer two**, deferred by design rather than by oversight. None of it may begin before the layer-one checkpoint is confirmed.

- **All motion**: transitions, animated reveals of the results tables, the simulation feel, any scroll or hover effect.
- **The genome map.** Layer one plumbs the coordinates and shows them as text; drawing the map is layer two.
- **Engine 1's response-surface visualisation**, including heatmaps, small multiples and any three-dimensional rendering. Layer one shows the ranking table. This is a deliberate reversal of a recommendation made during design: the surface's shape is genuinely informative, but drawing it is new work beyond the confirmed layer-one scope.
- **The time-course chart.** The data is returned; plotting it is layer two.
- **Any charting or plotting code, and any new dependency for it.** When layer two arrives, hand-written inline vector graphics are the intended approach — shapes inheriting the palette's custom properties directly — not a charting library.
- **Client-side interactivity**: sorting, filtering, searching or paginating a table in the browser.
- **Cross-experiment convergence, gene lookup mode, and the direction sanity check** — outstanding Engine 2 features, unrelated to this work.
- **yeast-GEM and Engine 1's entire genotype side.**
- **Showing both engines' results on one screen**, and any comparison view between them. Two routes, two result pages.
- **Persistence, export, saved runs and downloadable results.**
- **Authentication, multi-user support and deployment.** This remains a single-user local tool.
- **Any change to what either engine computes.** The only backend change in this spec is carrying the reference annotation's coordinate columns through into the ranked-gene row.

## Further Notes

- Required reading: `docs/ARCHITECTURE.md` for both engines' behaviour and the reasoning behind the refusals this interface must render; `docs/CONTEXT.md` for vocabulary, including the **shell**, **evidence label**, **status semantics** and **locus** entries added for this work; ADR-0001 and ADR-0003 for why nothing on Engine 2's input path is pre-filled or inferred; ADR-0004 for why the two engines' numbers are never fused; ADR-0005 for the mounted-shell decision. The input-stage and layers specs describe the Engine 2 flows and output this interface renders.

- **The palette and fonts belong to the wiki team and remain open to revision.** Values were taken from the wiki's stylesheet with WCAG AA verified at source and documented inline there. They are declared in one block precisely so a revision is cheap. Do not re-derive, re-tune or "improve" a colour; if one appears wrong, raise it with the wiki team.

- **The semantic status assignment — gold for positive, significant or in-catalogue; ochre for flagged or caveated — is new to this work** and was not defined anywhere previously. It is recorded in the glossary so the meaning does not drift as further status kinds appear.

- **The strongest temptation in this feature is to start layer two early**, one transition at a time, because each individual addition is small and defensible on its own. The no-motion stylesheet assertion exists specifically to make that visible. The checkpoint is a hard gate: layer one complete, verified in a browser, and explicitly confirmed before any motion is added.

- **The second temptation is a bespoke table** for whichever page the shared component fits least comfortably. The moment two table implementations exist, status conventions drift and error states stop matching the happy path. If the shared component genuinely cannot serve a case, that is a finding to record, not a reason to fork it quietly.

- **The third temptation is to let the interface restate a claim more confidently than the engine did.** Engine 1 reports rankings, not predictions; Engine 2 reports candidates, not yields; a missing GO match means only that no match was found among six named terms. A heading, a column title or a hint can undo that restraint in three words. Every label in this interface inherits the engines' discipline.

- **Verifying the layer-one checkpoint means driving both engines' full flows in a real browser**, not merely a passing test suite. The things layer one exists for — branding, legibility, contrast, narrow screens — are precisely the things a test-client assertion cannot see.

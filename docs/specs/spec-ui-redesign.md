## Problem Statement

Layer one shipped a correct, branded, motionless interface for the shell and
its apps. It still reads as a set of separate pages: hierarchy, spacing,
density and form treatment differ from app to app, and nothing responds to
hover or focus beyond browser defaults. The goal is a consistent, refined
interface **inside the existing Ishtar Gate identity**, with no change to what
any engine claims.

## Decisions (from grilling, 2026-10-08)

- **Scope:** refine within the current identity. The palette, fonts and
  information architecture stay.
- **Audience and mode:** researchers first, iGEM judges second. Operate mode
  throughout.
- **Layer two:** opened for **motion only**. This confirms the layer-one
  checkpoint in `spec-shared-frontend-layer-one.md`. The genome map, response
  surface and time-course chart stay out of scope.
- **Contract:** [DESIGN.md](../../DESIGN.md) holds the binding rules. Its
  section 1 non-negotiables override any design suggestion.
- **Process per ticket:** `/impeccable shape` → craft → `/impeccable polish`
  → `/impeccable audit` → `/code-review`. Run the Impeccable detector once
  over the changed files.

## Known gap to close

`StrictUndefined` is set in `engine2/rendering.py` and
`strain_comparison/rendering.py` but **not** in `engine1/app.py` or
`shell/app.py` (both use a bare `Jinja2Templates`). Ticket 1 closes this
before any template is redesigned, because an undefined variable would
otherwise render as an empty string without any error.

## Tickets

1. **Shell + shared tokens** (blocks 2–4). Add StrictUndefined to the shell
   and Engine 1. Add the spacing scale, tabular numerals, the focus ring and
   the current-page navigation cue. Refine the landing page. Add the
   disclosure-panel and Engine 1 notice components. Replace the no-motion test
   with the reduced-motion-scoped test. Refine the shared results-table
   styling (its markup contract does not change).
2. **Engine 1.** Grid form: cited bounds as visible labels, inline errors, a
   permanent notice. Results: ranking table, run notes, limitations and
   refusal pages, with citations kept beside the values.
3. **Engine 2.** Upload, checklist, contrast and reference-confirmation flow,
   plus the ranked-gene result. Catalogue-hit presence shows in the collapsed
   row, and the citation sits in a `<details>` element in the same row. Layer
   notes and provenance are permanent panels. ADR-0001 and ADR-0003 behaviour
   (blank checklist, no default contrast) is unchanged.
4. **Strain comparison.** Bring it into the shared component language. Keep
   the no-growth / no-data distinction, which is shown with more than colour.

## Acceptance (every ticket)

- Every DESIGN.md section 1 rule holds, checked by the reviewer against the
  rendered page.
- `pytest` passes with no existing test changed, except the no-motion test,
  which ticket 1 replaces.
- Checked in a real browser at 1280px and 360px, and with reduced motion on.
- `impeccable audit` reports no a11y failures.
- No new dependency. If one becomes necessary, `requirements.txt` is updated.

## Out of scope

Visualisations (layer two beyond motion), client-side sorting or filtering,
any change to engine computation, new copy that makes claims, and dark mode.

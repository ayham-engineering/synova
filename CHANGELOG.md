# Changelog

All notable changes to this project are recorded here, newest first. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The project has no numbered releases yet,
so entries are grouped by date under "Unreleased" until one is made.

## [Unreleased]

### 2026-10-19: Engine 1 retired, holding page in its place

Changed
- Engine 1 no longer serves the Ghose-Tyagi conditions engine. Its page is a holding page that makes
  no prediction, says why the earlier version was retired, and shows the retired engine's measured
  mass-accounting shortfall with its source. The replacement, a batch kinetics model to be ported
  from synova-v7 (the team's browser prototype), is not built yet. See `docs/adr/0008-replace-engine-1-with-the-batch-kinetics-model.md`.
- The landing page's Engine 1 card no longer draws a sparkline of the retired engine's output and says
  that no prediction is shown yet.
- Glossary (`docs/CONTEXT.md`): "Mechanistic yield model" is now **Batch kinetics model**, "Date-waste
  validation target" is now **Date-waste consistency check** (and its definition now lists only the
  conditions the published study itself reports), and **Relative ranking** and **Engine 1** are
  reworded. Added **Engine validation**, **Strain-condition simulation**, **Lab measurement** and
  **Modelling choice**.

Added
- `legacy/engine1/`: the retired engine's code, moved with its history, with its tests in
  `tests/legacy/`. No product code imports it (a test enforces this) and nothing in the shell mounts it.
- A characterisation test that re-derives the retired engine's mass accounting (45 to 60% of the
  consumed sugar's mass at 20 to 35 °C with 120 g/L sugar, 0.5 g/L yeast and 72 hours) and fails if
  the recorded finding stops matching it.
- `docs/adr/0008-replace-engine-1-with-the-batch-kinetics-model.md`, and cycle 22 of the engineering log.
- This changelog.

Removed
- The retired engine's pages from the website. Their visual and motion tests were kept: they run
  against a test-only stand-in mount, and their reference images were renamed with a `legacy-` prefix.

### Attribution
- Nothing has been ported from synova-v7 yet. Later entries list what each step ports.

## 2026-09-11 to 2026-10-09: before the Engine 1 rebuild (summary of earlier work)

This entry summarises the project's own work before the rebuild. Earlier history in the repository is
iGEM's yearly template releases. Details of each step are in `docs/ENGINEERING_v2.md`.

Added
- **Engine 2**, the measured-evidence gene-candidate tool: an input stage with explicit group
  confirmation and contrast selection, raw-count analysis with pydeseq2, and layers 0 to 4 (ranked
  significant genes, gene names and loci, Gene Ontology flags with their caveats, and a verified
  literature catalogue).
- **Engine 1**, the Ghose-Tyagi conditions engine with a grid sweep, run notes and a date-waste
  validation test. The test failed, the failure was recorded as a finding (cycles 19 and 20), and the
  engine was retired on 2026-10-19.
- **Strain comparison** of the 24 strains in Trivellin et al. (2023) across 29 conditions: average rank,
  robustness R, process profiles with sourced relevance hints, CSV export and shareable links, with a
  committed derived data table that `make reproduce` rebuilds from a pinned upstream commit.
- **The shell**: a landing page, shared navigation, evidence labels that keep measured and predicted
  evidence apart, and the design system with its motion rules.
- iGEM software requirements work: a Makefile, split pinned lockfiles for running and for development,
  the licence notice, mypy over the whole repository, and a requirements checklist.

Changed
- The user interface was redesigned from an approved prototype, with visual regression tests at two
  widths.

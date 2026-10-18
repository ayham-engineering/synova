# Issue tracker: local files

New specs and tickets for this repo are local Markdown files under
`.scratch/`, which `.gitignore` excludes. AI planning working files stay
out of the official repository, because the repository on iGEM GitLab
holds the project's source code and documentation, not drafts of the
plan that produced them.

The earlier GitLab issues (#1 to #49 on
`gitlab.igem.org/2026/software/al-nahrain-iraq/synova`) stay where they
are as the record of past work. Read them with the
[`glab`](https://gitlab.com/gitlab-org/cli) CLI, for example
`glab issue view <number> --comments`. No new issues are created there.

## Conventions

- **Spec**: `.scratch/<feature-slug>/spec.md`, one per feature.
- **Ticket**: `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, one ticket
  per file, numbered from `01` in dependency order (blockers first).
- **Blocking**: a `**Blocked by:**` line in each ticket naming the
  numbers and titles of the tickets that gate it, or "None (can start
  immediately)".
- **Status**: a `**Status:**` line in each ticket holding one of the
  labels in [triage-labels.md](triage-labels.md).
- **Comment**: append a dated `## Notes` entry to the ticket file.
- **Close**: set `**Status:** done` and add a dated note saying what
  closed it, such as the commit that delivered it.

## When a skill says "publish to the issue tracker"

Write the spec or ticket file under `.scratch/` as above. Do not create a
GitLab issue.

## When a skill says "fetch the relevant ticket"

Read the ticket file under `.scratch/`. A reference to a number at or
below #49 means a GitLab issue: run `glab issue view <number> --comments`.

## Wayfinding operations

Used by `/wayfinder`.

- **Map**: `.scratch/<effort>/map.md`, holding the Notes,
  Decisions-so-far and Fog sections.
- **Child ticket**: `.scratch/<effort>/issues/<NN>-<slug>.md`, starting
  with `Part of: map.md` and a `**Type:**` line (`research`, `prototype`,
  `grilling` or `task`).
- **Blocking**: the `**Blocked by:**` line. A ticket is unblocked when
  every ticket it names has status `done`.
- **Frontier query**: list the effort's ticket files and drop any with a
  blocker not yet `done` or with a `**Claimed by:**` line; the lowest
  number wins.
- **Claim**: add a `**Claimed by:**` line, as the session's first write.
- **Resolve**: add a dated note with the answer, set the status to
  `done`, then append a one-line pointer to the map's Decisions-so-far.

## Merge requests as a triage surface

**MRs as a request surface: no.**

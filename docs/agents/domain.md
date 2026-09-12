# Domain Docs

How the engineering skills should consume this repo's domain documentation when exploring the codebase.

## Before exploring, read these

- **`docs/CONTEXT.md`** — this repo's glossary. Note it lives under `docs/`, not at the repo root.
- **`docs/adr/`**: read ADRs that touch the area you're about to work in.

This repo is single-context; there is no `CONTEXT-MAP.md` and no per-context glossaries.

If any of these files don't exist, **proceed silently**. Don't flag their absence; don't suggest creating them upfront. The `/domain-modeling` skill (reached via `/grill-with-docs` and `/improve-codebase-architecture`) creates them lazily when terms or decisions actually get resolved.

## File structure

```
/
├── CLAUDE.md
├── README.md
├── docs/
│   ├── CONTEXT.md          ← glossary (not at repo root)
│   ├── ARCHITECTURE.md     ← Engine 2 design
│   ├── ENGINEERING_v2.md   ← Design-Build-Test-Learn log
│   ├── DATA.md             ← data layout and file descriptions
│   ├── agents/             ← this directory
│   └── adr/
│       ├── 0001-group-confirmation-never-infers.md
│       ├── 0002-normalized-de-table-seam.md
│       └── 0003-enumerating-choices-is-not-inferring.md
├── Data/
└── experiments/
```

## Use the glossary's vocabulary

When your output names a domain concept (in an issue title, a refactor proposal, a hypothesis, a test name), use the term as defined in `docs/CONTEXT.md`. Don't drift to synonyms the glossary explicitly avoids.

In particular, this project draws a hard line between **measured** evidence (Engine 2) and **predicted / simulated** evidence (Engine 1). Don't blur them, and don't introduce language that implies Engine 2 predicts a yield — it does not.

If the concept you need isn't in the glossary yet, that's a signal: either you're inventing language the project doesn't use (reconsider) or there's a real gap (note it for `/domain-modeling`).

## Flag ADR conflicts

If your output contradicts an existing ADR, surface it explicitly rather than silently overriding:

> _Contradicts ADR-0007 (event-sourced orders), but worth reopening because…_

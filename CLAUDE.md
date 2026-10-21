# Notes for AI assistants

Read **[README.md](README.md)** first — it explains what this repository is for,
how to install/use the tool, and the license.

## Project context
- [docs/CONTEXT.md](docs/CONTEXT.md) — domain glossary (Engine 1/2, key terms)
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — Engine 2 design (five layers,
  input handling, yeast-GEM placement)
- [docs/ENGINEERING_v2.md](docs/ENGINEERING_v2.md) — Design-Build-Test-Learn log
- [docs/DATA.md](docs/DATA.md) — data layout, file descriptions, pipeline notes
- [docs/adr/](docs/adr/) — architecture decision records

## Agent workflow
@.claude/workflow.md

## Hard constraints (never violate)
- All source code lives in this repo's main branch on iGEM GitLab.
- Large datasets, model weights and large artifacts never go into git (see .gitignore and ADR-0013); small, real, licensed, checksummed test fixtures and app constants may, each under 1 MB.
  Large datasets and model weights belong on Zenodo (the team's deposit is https://doi.org/10.5281/zenodo.23533297; the literature catalogue is not in it yet).
- Every dependency change updates the pinned lockfile (requirements.txt).
- Repo size stays under 50MB — check with `du -sh .git` before committing.
- Any AI model use must be disclosed in README.md: model, data source,
  evaluation, limitations.
- Never commit secrets, API keys, or .env files.

## Responsible & honest use
@.claude/RESPONSIBLE_AI_USE.md
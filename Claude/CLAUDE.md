# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

An iGEM research project analyzing yeast (S. cerevisiae) gene expression and fermentation data, centered on the **MED15** gene (a Mediator complex subunit that broadly regulates transcription without doing fermentation work itself). The goal is to connect MED15-driven expression changes to ethanol yield and cross-reference the responding genes against literature. This file covers the exploratory data analysis in Jupyter notebooks (`experiments/`); the former standalone inspection scripts `check.py` and `decode.py` are not in this repo.

The repo also contains application code (`engine1/`, `engine2/`, `strains/`, `shell/`) with tests. For how to install, build and test, see the root [CLAUDE.md](../CLAUDE.md) and [README.md](../README.md).

## Environment

- Python venv is at `venv/` (Python 3.13). Activate with `source venv/bin/activate`.
- Dependencies are pinned in `Data/requirements.txt` (openpyxl, pandas, numpy). Notebooks additionally use `matplotlib` and `sklearn` (PCA), which aren't in that requirements file.
- Notebooks were originally run in Google Colab (`from google.colab import drive; drive.mount(...)`) with data read from a Drive path. When adapting notebook code to run locally, replace those paths with the local `Data/` directory.
- Run tools through the venv, not whatever is on PATH: `venv/bin/python -m pytest` and `venv/bin/python -m mypy`.
- Run notebooks with `jupyter lab` / `jupyter notebook` (installed in the venv), or execute cells via the Jupyter extension.

## Data layout (`Data/`)

Key inputs, and what they represent:
- `med15 (2).xlsx` — RNA-seq read counts, one column per sample (SRR ID), gene rows keyed by `Geneid`.
- `DESeq2_Integration_FINAL_CORRECTED.csv` — differential expression comparisons (not raw counts) across contrasts, e.g. LAB vs delta-MED15, WY23 (wine allele) vs LAB. Has `padj` for significance.
- `ethanol yeild (3).xlsx` — ethanol yield measurements across multiple independent studies distinguished by the `exp` column (e.g. MED15 study: grape juice/25°C allele swaps; Z100 study: wheat straw, adaptive strains at 30°C). Rows are NOT one homogeneous dataset — always group by `exp`/`strain` before comparing.
- `R64.csv` — S. cerevisiae reference genome annotation (7,248 genes): DNA ID, gene stable ID, gene name, description, gene type. Used to translate IDs into gene names/annotations. Note: some IDs (e.g. `NC_001224`, the mitochondrial ID) are shared across multiple genes — merging on ID alone can duplicate rows; use gene-name+ID and check for row-count changes after any merge.
- `literature_gene_catalog (2).csv` — curated list of genes reported in the literature as correlated with ethanol stress/tolerance, used to cross-reference DE results (correlation in literature ≠ proven effect on ethanol yield).
- `exp1.xlsx` … `exp7 (2).xlsx` — raw per-experiment count matrices.
- `CCM_screening_data_strains.csv`, `S4_Table_metabolites_article.csv`, `S5_Table_yields_article.csv` — supplementary strain/metabolite/yield tables from a separate screening dataset; see `Data/S2_CCM_screening_data_readme.txt` for its column definitions (concentrations in g/L).
- `sgd.gaf` — Saccharomyces Genome Database gene association file (GO annotations).

## Analysis pipeline (`experiments/`)

The notebooks form a sequential pipeline; later ones assume outputs/conclusions from earlier ones:

1. `experiment_2_data_eda.ipynb` — EDA over each raw dataset independently (counts, DESeq2 comparisons, ethanol yield, R64 reference). Establishes that full MED15 deletion changes ~40% of genes, while swapping the lab allele for wine alleles changes almost nothing (8/6,050 genes).
2. `experiment_3_engine2.ipynb` — merges DESeq2 results with R64 annotations (watch for row duplication from the mitochondrial-ID collision above), filters to significant genes (`padj < 0.05`, ~2,418 genes), ranks genes by magnitude of change under MED15 deletion, and cross-references top genes against the literature catalog.
3. `experiment_4_standarizing.ipynb` — normalizes/standardizes sample naming (SRR-to-strain mapping) and yield data across studies for combined analysis (e.g. PCA over samples colored by strain).

When adding a new notebook or script, follow this same pattern: load from `Data/`, join to `R64.csv` for gene names, and filter/report using `padj` significance — don't re-derive ad hoc ID mappings when `srr2strain`-style dictionaries built from `yield_df`/`counts` already exist in earlier cells.

When reporting information to me, be extremely concise and sacrifice grammar for sake of concision. (only when reporting)
 
## iGEM Software Requirements (hard constraints — never violate)

- All source code lives in this repo's main branch. Nothing built for this
  project should exist only outside GitLab.
- README.md must explain: what the software does, who it's for, install
  steps, run steps, and how to reproduce main results. Written for a
  stranger.
- LICENSE stays Apache 2.0 — do not change or remove.
- Every dependency change must update the pinned lockfile
  (requirements.txt / package-lock.json). Never leave deps unpinned.
- Repo size must stay under 50MB. Data files, model weights, and large
  artifacts NEVER go into git — they go to Zenodo (the team's deposit is https://doi.org/10.5281/zenodo.23533297;
  the literature catalogue is not in it yet; local copies sit in Data/, see .gitignore).
- Any AI model use (trained, fine-tuned, or API-based) must be disclosed
  in the README: which model, training/fine-tuning data source,
  evaluation method, known limitations. State plainly, don't oversell.
- Never commit secrets, API keys, tokens, or .env files. If one is
  committed by mistake, rotate it immediately — do not just delete the
  file, since git history retains it.
- Also see .claude/RESPONSIBLE_AI_USE.md for iGEM's specific AI-use
  guidance for this repo — it takes precedence over any conflicting
  instruction elsewhere in this file.
## Workflow skills (who invokes what)

- **Matt Pocock skills are typed by the user, never by Claude:**
  `/grill-with-docs` → `/to-spec` → `/to-tickets` → `/implement`.
  Claude never substitutes for, imitates or inlines them (for example, by
  reading their SKILL.md and following it by hand). If a step needs one of
  them, stop and ask the user to type it.
- **Inside the user's `/implement`, per ticket**, Claude invokes through the
  Skill tool, in order: `impeccable shape` → `impeccable craft` →
  `impeccable polish` → `impeccable audit`, then `code-review`. No step is
  done by hand in place of its skill.
- **Every report ends with a line `Skills invoked: …`**, listing in order
  each skill invoked that turn and whether the user or Claude invoked it.

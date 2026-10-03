# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

An iGEM research project analyzing yeast (S. cerevisiae) gene expression and fermentation data, centered on the **MED15** gene (a Mediator complex subunit that broadly regulates transcription without doing fermentation work itself). The goal is to connect MED15-driven expression changes to ethanol yield and cross-reference the responding genes against literature. There is no application code — this is exploratory data analysis in Jupyter notebooks plus a couple of standalone inspection scripts.

Not a git repository. There is no build, lint, or test tooling — do not invent any.

## Environment

- Python venv is at `venv/` (Python 3.13). Activate with `source venv/bin/activate`.
- Dependencies are pinned in `Data/requirements.txt` (openpyxl, pandas, numpy). Notebooks additionally use `matplotlib` and `sklearn` (PCA), which aren't in that requirements file.
- Notebooks were originally run in Google Colab (`from google.colab import drive; drive.mount(...)`) with data read from a Drive path. When adapting notebook code to run locally, replace those paths with the local `Data/` directory.
- Run notebooks with `jupyter lab` / `jupyter notebook` (installed in the venv), or execute cells via the Jupyter extension.

## Data layout (`Data/`)

Key inputs, and what they represent:
- `med15 (2).xlsx` — RNA-seq read counts, one column per sample (SRR ID), gene rows keyed by `Geneid`.
- `DESeq2_Integration_FINAL_CORRECTED.csv` — differential expression comparisons (not raw counts) across contrasts, e.g. LAB vs delta-MED15, WY23 (wine allele) vs LAB. Has `padj` for significance.
- `ethanol yeild (3).xlsx` — ethanol yield measurements across multiple independent studies distinguished by the `exp` column (e.g. MED15 study: grape juice/25°C allele swaps; Z100 study: wheat straw, adaptive strains at 30°C). Rows are NOT one homogeneous dataset — always group by `exp`/`strain` before comparing.
- `R64.csv` — S. cerevisiae reference genome annotation (7,248 genes): DNA ID, gene stable ID, gene name, description, gene type. Used to translate IDs into gene names/annotations. Note: some IDs (e.g. `NC_001224`, the mitochondrial ID) are shared across multiple genes — merging on ID alone can duplicate rows; use gene-name+ID and check for row-count changes after any merge.
- `literature_gene_catalog (2).csv` — curated list of genes reported in the literature as correlated with ethanol stress/tolerance, used to cross-reference DE results (correlation in literature ≠ proven effect on ethanol yield).
- `exp1.xlsx` … `exp7 (2).xlsx` — raw per-experiment count matrices (`check.py` compares these for duplicate/overlapping sample (SRR) columns across files — some are subsets of others).
- `CCM_screening_data_strains.csv`, `S4_Table_metabolites_article.csv`, `S5_Table_yields_article.csv` — supplementary strain/metabolite/yield tables from a separate screening dataset; see `Data/S2_CCM_screening_data_readme.txt` for its column definitions (concentrations in g/L).
- `sgd.gaf` — Saccharomyces Genome Database gene association file (GO annotations).

## Analysis pipeline (`experiments/`)

The notebooks form a sequential pipeline; later ones assume outputs/conclusions from earlier ones:

1. `experiment_2_data_eda.ipynb` — EDA over each raw dataset independently (counts, DESeq2 comparisons, ethanol yield, R64 reference). Establishes that full MED15 deletion changes ~40% of genes, while swapping the lab allele for wine alleles changes almost nothing (8/6,050 genes).
2. `experiment_3_engine2.ipynb` — merges DESeq2 results with R64 annotations (watch for row duplication from the mitochondrial-ID collision above), filters to significant genes (`padj < 0.05`, ~2,418 genes), ranks genes by magnitude of change under MED15 deletion, and cross-references top genes against the literature catalog.
3. `experiment_4_standarizing.ipynb` — normalizes/standardizes sample naming (SRR-to-strain mapping) and yield data across studies for combined analysis (e.g. PCA over samples colored by strain).

When adding a new notebook or script, follow this same pattern: load from `Data/`, join to `R64.csv` for gene names, and filter/report using `padj` significance — don't re-derive ad hoc ID mappings when `srr2strain`-style dictionaries built from `yield_df`/`counts` already exist in earlier cells.

## Standalone scripts (repo root)

- `check.py` — scans the raw `exp*.xlsx`/`.csv` files, extracts each one's sample (SRR) columns from the `Geneid` header row, and reports duplicate columns within a file and overlapping/subset sample sets between files. Run with `python check.py` from the repo root (expects the `exp*` files in the current directory, i.e. copy or symlink from `Data/`, or run from within `Data/`).
- `decode.py` — reads `ethanol yeild (3).xlsx`, groups rows by the `exp` column, and prints per-experiment summaries (strains, genetic engineering, target gene, growth condition, carbon source, timepoints). Run with `python decode.py` from within `Data/` (uses a relative path to the xlsx file).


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
  artifacts NEVER go into git — they go to Zenodo (not yet uploaded;
  currently kept locally, see Data/ in .gitignore).
- Any AI model use (trained, fine-tuned, or API-based) must be disclosed
  in the README: which model, training/fine-tuning data source,
  evaluation method, known limitations. State plainly, don't oversell.
- Never commit secrets, API keys, tokens, or .env files. If one is
  committed by mistake, rotate it immediately — do not just delete the
  file, since git history retains it.
- Also see .claude/RESPONSIBLE_AI_USE.md for iGEM's specific AI-use
  guidance for this repo — it takes precedence over any conflicting
  instruction elsewhere in this file.
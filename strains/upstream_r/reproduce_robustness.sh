#!/usr/bin/env bash
# Regenerate the upstream robustness fixture (#33) by running Trivellin's own
# scripts/Preprocessing.Rmd and scripts/robusntess.Rmd (sic) unmodified.
#
# Usage: strains/upstream_r/reproduce_robustness.sh <upstream_dir> <out_dir> [trimmed|untrimmed]
#   upstream_dir  checkout of cectri/Robustness_Trade-offs at the pinned commit
#   input         which Preprocessing.Rmd output is fed to robusntess.Rmd as
#                 ~/data/data.rds (no upstream script writes that file):
#                 trimmed = df_strain_long_tr.rds (the committed fixture),
#                 untrimmed = df_strain_long.rds (sensitivity check only).
#
# Needs Rscript with rmarkdown, pandoc, tidyverse and the libraries both
# scripts load (naniar, rstatix, ggridges, ggpubr, ggsci, gghighlight,
# ggbeeswarm, uwot, GGally, vcmeta). The scripts hard-code ~/ paths, so they
# run under a throwaway HOME; the real home directory is never touched.
set -euo pipefail

upstream=$(realpath "$1")
out=$(realpath -m "$2")
input=${3:-trimmed}
case "$input" in
  trimmed) rds=df_strain_long_tr.rds ;;
  untrimmed) rds=df_strain_long.rds ;;
  *) echo "input must be trimmed or untrimmed" >&2; exit 2 ;;
esac

here=$(dirname "$(realpath "$0")")
fakehome=$(mktemp -d)
trap 'rm -rf "$fakehome"' EXIT
strains_dir="$fakehome/processed_data/phenomics_strains"
mkdir -p "$strains_dir" "$fakehome/data" "$out"
cp "$upstream"/processed_data/*_phenotype.csv "$strains_dir/"

# Preprocessing.Rmd lists file names relative to its working directory.
(cd "$strains_dir" && HOME="$fakehome" Rscript -e \
  "rmarkdown::render('$upstream/scripts/Preprocessing.Rmd', output_dir='$fakehome/render', intermediates_dir='$fakehome/render', knit_root_dir=getwd(), quiet=TRUE)")

cp "$strains_dir/$rds" "$fakehome/data/data.rds"
HOME="$fakehome" Rscript "$here/serialise_robustness.R" "$upstream" "$out" "$fakehome"

"""Compare upstream robustness R computed from two data.rds candidates.

Sensitivity check for #33: robusntess.Rmd (sic) reads ~/data/data.rds, which
no upstream script writes. Run reproduce_robustness.sh once with `trimmed`
and once with `untrimmed`, then:

    python -m strains.upstream_r.compare_robustness_inputs <trimmed_dir> <untrimmed_dir>

Prints, per phenotype, the largest absolute and relative change in R and
every strain whose robustness rank (1 = closest to zero) moves.
"""

import sys
from pathlib import Path

import pandas as pd

FIXTURE_NAME = "trivellin_robustness_upstream.csv"


def compare(trimmed: pd.DataFrame, untrimmed: pd.DataFrame) -> pd.DataFrame:
    both = trimmed.merge(untrimmed, on=["strain", "phenotype"], suffixes=("_tr", "_un"))
    both["abs_diff"] = (both.mean_R_un - both.mean_R_tr).abs()
    both["rel_diff"] = both.abs_diff / both.mean_R_tr.abs()
    for side in ("tr", "un"):
        both[f"rank_{side}"] = both.groupby("phenotype")[f"mean_R_{side}"].rank(
            ascending=False, method="min"
        )
    return both


def main(trimmed_dir: str, untrimmed_dir: str) -> None:
    both = compare(
        pd.read_csv(Path(trimmed_dir) / FIXTURE_NAME),
        pd.read_csv(Path(untrimmed_dir) / FIXTURE_NAME),
    )
    for phenotype, rows in both.groupby("phenotype"):
        moved = rows[rows.rank_tr != rows.rank_un]
        print(
            f"{phenotype}: max |dR| = {rows.abs_diff.max():.4g}, "
            f"max relative = {rows.rel_diff.max():.2%}, "
            f"strains whose rank moves: {len(moved)}"
        )
        for row in moved.sort_values("rank_tr").itertuples():
            print(f"  {row.strain}: rank {row.rank_tr:.0f} -> {row.rank_un:.0f}")


if __name__ == "__main__":
    main(*sys.argv[1:3])

"""Raw-counts input path: clean standard input parsing and the pydeseq2 run.

Golden path only (GitLab issue #3, "Raw-counts happy path"): that issue
explicitly defers validation and rejection of malformed input (non-integer
counts, duplicate IDs, unassigned samples, undersized groups) to a
follow-on ticket so this one stays reviewable in a single pass. See
ADR-0001 and docs/ARCHITECTURE.md ("Input handling") for what full
validation will eventually enforce.
"""

from __future__ import annotations

import io

import pandas as pd
from pydeseq2.dds import DeseqDataSet
from pydeseq2.ds import DeseqStats

from engine2.schemas import DERow, InputPath, NormalizedResult, ProvenanceRecord, SampleRole

LOW_COUNT_THRESHOLD = 10


def parse_clean_standard_input(raw_csv: bytes) -> pd.DataFrame:
    """Parse a clean-standard-input counts matrix into a genes-x-samples frame.

    `Geneid` plus one column per bare sample ID (docs/ARCHITECTURE.md).
    """
    return pd.read_csv(io.BytesIO(raw_csv), index_col="Geneid")


def run_raw_counts_deseq2(
    counts: pd.DataFrame, sample_roles: dict[str, SampleRole]
) -> NormalizedResult:
    """Run pydeseq2 on the confirmed two-group assignment.

    Excluded samples are dropped before pydeseq2 runs. The low-count drop
    (fewer than `LOW_COUNT_THRESHOLD` total reads) is applied here, on the
    raw-counts path, per ADR-0002.
    """
    kept_samples = [s for s, role in sample_roles.items() if role != SampleRole.EXCLUDED]
    kept_counts = counts[kept_samples]

    gene_totals = kept_counts.sum(axis=1)
    filtered_counts = kept_counts.loc[gene_totals >= LOW_COUNT_THRESHOLD]

    condition = pd.Series(
        {
            s: "reference" if sample_roles[s] == SampleRole.REFERENCE else "test"
            for s in kept_samples
        },
        name="condition",
    )
    metadata = condition.to_frame()

    dds = DeseqDataSet(
        counts=filtered_counts.T,
        metadata=metadata,
        design="~condition",
        quiet=True,
    )
    dds.deseq2()
    stats = DeseqStats(dds, contrast=["condition", "test", "reference"], quiet=True)
    stats.summary()
    results = stats.results_df

    de_table = [
        DERow(
            Geneid=str(gene_id),
            log2FoldChange=row.log2FoldChange,
            padj=None if pd.isna(row.padj) else row.padj,
            baseMean=row.baseMean,
            lfcSE=row.lfcSE,
            stat=row.stat,
            pvalue=None if pd.isna(row.pvalue) else row.pvalue,
        )
        for gene_id, row in results.iterrows()
    ]

    provenance = ProvenanceRecord(
        input_path=InputPath.RAW_COUNTS,
        reference_group="reference",
        test_group="test",
        contrast_label="test_vs_reference",
        sample_roles=sample_roles,
        filters_applied_by_us=["low_count_drop"],
        filters_unknown_upstream=[],
    )

    return NormalizedResult(de_table=de_table, provenance=provenance)

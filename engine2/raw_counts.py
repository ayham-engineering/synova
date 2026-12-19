"""Raw-counts input path: clean standard input parsing and the pydeseq2 run.

Validates the clean-standard-input shape and the confirmed group
assignment before anything reaches pydeseq2 (GitLab issue #5): non-integer
counts, duplicate sample IDs, a legacy group-hint-row shape, unassigned
samples, and undersized groups are all rejected outright, each naming the
specific column, sample, or group at fault. See ADR-0001 and
docs/ARCHITECTURE.md ("Input handling") / docs/CONTEXT.md ("Clean
standard input") for what this enforces and why.
"""

from __future__ import annotations

import csv
import io

import pandas as pd

from engine2.schemas import DERow, InputPath, NormalizedResult, ProvenanceRecord, SampleRole

LOW_COUNT_THRESHOLD = 10


class RawCountsValidationError(ValueError):
    """A clean-standard-input or checklist violation, message is user-facing."""


def parse_clean_standard_input(raw_csv: bytes) -> pd.DataFrame:
    """Parse and validate a clean-standard-input counts matrix into a genes-x-samples frame.

    `Geneid` plus one column per bare sample ID (docs/ARCHITECTURE.md).
    Rejects a legacy-format file (e.g. a merged group-hint row above the
    header, which shifts "Geneid" out of the header entirely) rather than
    letting pandas fail on it downstream with a confusing error, rejects
    duplicate sample IDs outright, and rejects non-integer count values
    (TPM/FPKM would otherwise silently run through a statistical test that
    assumes raw counts).
    """
    text = raw_csv.decode("utf-8-sig")
    header = next(csv.reader(io.StringIO(text)), [])

    if not header or header[0] != "Geneid":
        raise RawCountsValidationError(
            "file format not accepted: expected clean standard input (a "
            "'Geneid' column followed by bare sample IDs) - this looks "
            "like a legacy file, such as one with a group-hint row above "
            "the header"
        )

    sample_ids = header[1:]
    seen: set[str] = set()
    for sample_id in sample_ids:
        if sample_id in seen:
            raise RawCountsValidationError(f"duplicate sample ID: '{sample_id}'")
        seen.add(sample_id)

    counts = pd.read_csv(io.StringIO(text), index_col="Geneid")

    for column in counts.columns:
        numeric = pd.to_numeric(counts[column], errors="coerce")
        if numeric.isna().any() or not (numeric == numeric.astype("int64")).all():
            raise RawCountsValidationError(f"non-integer counts in column '{column}'")

    return counts.astype("int64")


def validate_sample_roles(samples: list[str], sample_roles: dict[str, SampleRole]) -> None:
    """Validate a submitted checklist before running pydeseq2.

    Every sample must have an assigned role - there is no default state,
    so a sample missing from `sample_roles` blocks submission - and each
    of the two groups needs at least two samples for pydeseq2 to estimate
    dispersion (docs/ARCHITECTURE.md, "Group confirmation").
    """
    for sample in samples:
        if sample not in sample_roles:
            raise RawCountsValidationError(f"sample '{sample}' has no assigned role")

    reference_count = sum(1 for role in sample_roles.values() if role == SampleRole.REFERENCE)
    test_count = sum(1 for role in sample_roles.values() if role == SampleRole.TEST)

    if reference_count < 2:
        raise RawCountsValidationError(
            f"reference/control group has fewer than two samples ({reference_count})"
        )
    if test_count < 2:
        raise RawCountsValidationError(
            f"test/treatment group has fewer than two samples ({test_count})"
        )


def run_raw_counts_deseq2(
    counts: pd.DataFrame, sample_roles: dict[str, SampleRole]
) -> NormalizedResult:
    """Run pydeseq2 on the confirmed two-group assignment.

    Excluded samples are dropped before pydeseq2 runs. The low-count drop
    (fewer than `LOW_COUNT_THRESHOLD` total reads) is applied here, on the
    raw-counts path, per ADR-0002.
    """
    # Imported here, not at the top: pydeseq2 and what it pulls in (scikit-learn,
    # matplotlib, anndata) take about 100 MB, and only this route needs them.
    # n_cpus=1 below: by default pydeseq2 starts one worker process per CPU it sees, which on a small
    # shared host (the hosted copy) costs more memory and time than it saves. It changes nothing in the result.
    from pydeseq2.dds import DeseqDataSet
    from pydeseq2.ds import DeseqStats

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
        n_cpus=1,  # pydeseq2 starts one worker process per CPU it sees; the result is the same with one
    )
    dds.deseq2()
    stats = DeseqStats(dds, contrast=["condition", "test", "reference"], quiet=True, n_cpus=1)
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

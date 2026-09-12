"""Layers 0, 1 and 2: significance filtering, identifier translation and
fold-change ranking.

Consumes the `NormalizedResult` seam the input stage produces and returns
the annotated gene table plus run-level layer notes plus the unchanged
provenance record. See docs/specs/spec-layers-0-4.md.
"""

from engine2.annotation import load_r64, r64_path, resolve_gene
from engine2.schemas import (
    AnalysisResult,
    Direction,
    LayerNotes,
    NormalizedResult,
    RankedGeneRow,
)

PADJ_THRESHOLD = 0.05
LOG2FC_THRESHOLD = 1.0
THRESHOLD_RATIONALE = (
    "padj < 0.05 and |log2FoldChange| > 1: the project's fixed significance "
    "rule for calling a gene a responder, chosen so that a candidate is both "
    "statistically supported and biologically meaningful in magnitude."
)


def _is_significant(padj: float, log2_fold_change: float) -> bool:
    return padj < PADJ_THRESHOLD and abs(log2_fold_change) > LOG2FC_THRESHOLD


def _filter_significant(result: NormalizedResult) -> tuple[list[RankedGeneRow], int, int]:
    """Layer 0: keep only significant genes, counting tested and not-testable ones."""
    tested_count = 0
    not_testable_count = 0
    rows: list[RankedGeneRow] = []

    for de_row in result.de_table:
        if de_row.padj is None:
            not_testable_count += 1
            continue

        tested_count += 1
        if not _is_significant(de_row.padj, de_row.log2FoldChange):
            continue

        rows.append(
            RankedGeneRow(
                Geneid=de_row.Geneid,
                log2FoldChange=de_row.log2FoldChange,
                direction=Direction.UP if de_row.log2FoldChange > 0 else Direction.DOWN,
                padj=de_row.padj,
                testable=True,
                rank=0,
            )
        )

    return rows, tested_count, not_testable_count


def _translate_identifiers(rows: list[RankedGeneRow]) -> list[RankedGeneRow]:
    """Layer 1: translate each Geneid to systematic name, common name and
    description, recording how (or whether) resolution happened.

    Row count is preserved: an identifier that resolves to neither form
    stays in the table, unannotated, rather than being dropped.
    """
    table = load_r64(r64_path())
    for row in rows:
        annotation, resolution = resolve_gene(row.Geneid, table)
        row.resolution = resolution
        if annotation is not None:
            row.systematic_name = annotation.systematic_name
            row.common_name = annotation.common_name
            row.description = annotation.description
    return rows


def _rank_by_fold_change_magnitude(rows: list[RankedGeneRow]) -> list[RankedGeneRow]:
    """Layer 2: order strongest responder first, assigning each row its rank."""
    ranked = sorted(rows, key=lambda row: abs(row.log2FoldChange), reverse=True)
    for rank, row in enumerate(ranked, start=1):
        row.rank = rank
    return ranked


def analyze(result: NormalizedResult) -> AnalysisResult:
    significant_rows, tested_count, not_testable_count = _filter_significant(result)
    translated_rows = _translate_identifiers(significant_rows)
    ranked_rows = _rank_by_fold_change_magnitude(translated_rows)

    layer_notes = LayerNotes(
        padj_threshold=PADJ_THRESHOLD,
        log2fc_threshold=LOG2FC_THRESHOLD,
        rationale=THRESHOLD_RATIONALE,
        tested_count=tested_count,
        not_testable_count=not_testable_count,
        passed_count=len(ranked_rows),
    )

    return AnalysisResult(
        rows=ranked_rows,
        layer_notes=layer_notes,
        provenance=result.provenance,
    )

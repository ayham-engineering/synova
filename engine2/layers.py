"""Layers 0 and 2: significance filtering and fold-change ranking.

Consumes the `NormalizedResult` seam the input stage produces and returns
the annotated gene table plus run-level layer notes plus the unchanged
provenance record. See docs/specs/spec-layers-0-4.md.
"""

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


def _rank_by_fold_change_magnitude(rows: list[RankedGeneRow]) -> list[RankedGeneRow]:
    """Layer 2: order strongest responder first, assigning each row its rank."""
    ranked = sorted(rows, key=lambda row: abs(row.log2FoldChange), reverse=True)
    for rank, row in enumerate(ranked, start=1):
        row.rank = rank
    return ranked


def analyze(result: NormalizedResult) -> AnalysisResult:
    significant_rows, tested_count, not_testable_count = _filter_significant(result)
    ranked_rows = _rank_by_fold_change_magnitude(significant_rows)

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

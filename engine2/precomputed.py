"""Pre-computed DESeq2 results input path: wide multi-contrast parsing.

Golden path from GitLab issue #4 ("Pre-computed happy path"), extended by
issue #6 to reject an upload with no recognisable contrast columns rather
than letting it through as an empty contrast list. See ADR-0003 and
docs/ARCHITECTURE.md ("Input") for the `log2FC_<X>_vs_<Y>` /
`padj_<X>_vs_<Y>` column-suffix convention.
"""

from __future__ import annotations

import io

import pandas as pd

from engine2.schemas import DERow, InputPath, NormalizedResult, ProvenanceRecord

_LOG2FC_PREFIX = "log2FC_"
_PADJ_PREFIX = "padj_"


class PrecomputedValidationError(ValueError):
    """A pre-computed-input violation, message is user-facing."""


def parse_wide_multicontrast_input(raw_csv: bytes) -> pd.DataFrame:
    """Parse a wide multi-contrast DESeq2 results file into a genes-x-columns frame."""
    return pd.read_csv(io.BytesIO(raw_csv), index_col="Geneid")


def enumerate_contrasts(table: pd.DataFrame) -> list[str]:
    """Enumerate the `X_vs_Y` contrast labels present, via column-suffix convention.

    A contrast counts as present only when both its `log2FC_` and `padj_`
    columns exist.
    """
    log2fc_labels = {
        col[len(_LOG2FC_PREFIX) :] for col in table.columns if col.startswith(_LOG2FC_PREFIX)
    }
    padj_labels = {
        col[len(_PADJ_PREFIX) :] for col in table.columns if col.startswith(_PADJ_PREFIX)
    }
    return sorted(log2fc_labels & padj_labels)


def validate_contrasts_found(contrasts: list[str]) -> None:
    """Reject an upload with no recognisable `X_vs_Y` contrast columns.

    An empty contrast list must fail visibly at upload time (GitLab issue
    #6) rather than being silently accepted and only surfacing later as an
    empty contrast-selection page or an "unknown contrast" rejection.
    """
    if not contrasts:
        raise PrecomputedValidationError(
            "no contrasts found: no columns matched the "
            "'log2FC_<X>_vs_<Y>' / 'padj_<X>_vs_<Y>' naming convention"
        )


def implied_reference_group(contrast: str) -> str:
    """The reference group implied by an `X_vs_Y` contrast label: `Y`."""
    # Splits on the last "_vs_", which assumes group names never contain
    # "_vs_" themselves. Group naming isn't constrained upstream, so this
    # is an unverified assumption about the convention, not a guarantee.
    return contrast.rsplit("_vs_", 1)[1]


def implied_test_group(contrast: str) -> str:
    """The test group implied by an `X_vs_Y` contrast label: `X`."""
    return contrast.rsplit("_vs_", 1)[0]


def extract_contrast(table: pd.DataFrame, contrast: str, reference_group: str) -> NormalizedResult:
    """Extract one confirmed contrast into a normalized DE table + provenance.

    The low-count drop is not applied here: on the pre-computed path it is
    whatever the upstream producer already did, unknown to us (ADR-0002,
    docs/ARCHITECTURE.md "Layer 0").
    """
    log2fc_col = f"{_LOG2FC_PREFIX}{contrast}"
    padj_col = f"{_PADJ_PREFIX}{contrast}"

    de_table = [
        DERow(
            Geneid=str(gene_id),
            log2FoldChange=row[log2fc_col],
            padj=None if pd.isna(row[padj_col]) else row[padj_col],
        )
        for gene_id, row in table.iterrows()
    ]

    provenance = ProvenanceRecord(
        input_path=InputPath.PRECOMPUTED,
        reference_group=reference_group,
        test_group=implied_test_group(contrast),
        contrast_label=contrast,
        sample_roles={},
        filters_applied_by_us=[],
        filters_unknown_upstream=["low_count_drop"],
    )

    return NormalizedResult(de_table=de_table, provenance=provenance)

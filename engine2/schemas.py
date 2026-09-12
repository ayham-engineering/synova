"""Shapes for the seam between the input stage and the analysis layers.

See docs/ARCHITECTURE.md ("Input" section) and ADR-0002.
"""

from enum import Enum

from pydantic import BaseModel, Field


class InputPath(str, Enum):
    RAW_COUNTS = "raw_counts"
    PRECOMPUTED = "precomputed"


class SampleRole(str, Enum):
    REFERENCE = "reference"
    TEST = "test"
    EXCLUDED = "excluded"


class DERow(BaseModel):
    """One gene's row in the normalized DE table.

    `padj` is `None` when the gene was not testable (DESeq2's NA for
    independent-filtered/outlier genes) - distinct from a numeric padj
    that was tested and found non-significant.
    """

    Geneid: str
    log2FoldChange: float
    padj: float | None = None
    baseMean: float | None = None
    lfcSE: float | None = None
    stat: float | None = None
    pvalue: float | None = None


class ProvenanceRecord(BaseModel):
    """Run-level record of how a normalized DE table was produced."""

    input_path: InputPath
    reference_group: str
    test_group: str
    contrast_label: str
    sample_roles: dict[str, SampleRole]
    filters_applied_by_us: list[str] = Field(default_factory=list)
    filters_unknown_upstream: list[str] = Field(default_factory=list)


class NormalizedResult(BaseModel):
    """What both input paths converge on: a DE table plus its provenance."""

    de_table: list[DERow]
    provenance: ProvenanceRecord


class Direction(str, Enum):
    UP = "up"
    DOWN = "down"


class ResolutionKind(str, Enum):
    """How Layer 1 translated a Geneid, so a real hit is distinguishable
    from a pass-through or a failure to resolve."""

    ACCESSION = "accession"
    SYSTEMATIC_NAME = "systematic_name"
    UNRESOLVED = "unresolved"


class RankedGeneRow(BaseModel):
    """A significant gene's row in the Layer 0/1/2 output.

    `testable` is `False` for a `None` padj (DESeq2's NA for
    independent-filtered/outlier genes) - such a gene never reaches this
    table, but the field travels with the row so later layers and callers
    can tell a genuine non-significant result from an untestable one.

    The translation fields are `None` when `resolution` is `UNRESOLVED` -
    translation failure shrinks annotation, never the result set.
    """

    Geneid: str
    log2FoldChange: float
    direction: Direction
    padj: float
    testable: bool = True
    rank: int
    systematic_name: str | None = None
    common_name: str | None = None
    description: str | None = None
    resolution: ResolutionKind = ResolutionKind.UNRESOLVED


class LayerNotes(BaseModel):
    """Run-level notes: the significance rule and how many genes it touched."""

    padj_threshold: float
    log2fc_threshold: float
    rationale: str
    tested_count: int
    not_testable_count: int
    passed_count: int


class AnalysisResult(BaseModel):
    """What the `/layers` endpoint returns: ranked genes, layer notes, provenance."""

    rows: list[RankedGeneRow]
    layer_notes: LayerNotes
    provenance: ProvenanceRecord


class ContrastSelection(BaseModel):
    """Body of a contrast-selection request."""

    contrast: str


class ContrastConfirmation(BaseModel):
    """Body of a reference-group confirmation request."""

    contrast: str
    confirmed: bool = False

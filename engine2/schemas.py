"""Shapes for the seam between the input stage and the analysis layers.

See docs/ARCHITECTURE.md ("Input" section) and ADR-0002.
"""

from enum import Enum
from typing import Literal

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


EVIDENCE_TYPE: Literal["measured"] = "measured"


class NormalizedResult(BaseModel):
    """What both input paths converge on: a DE table plus its provenance.

    `evidence_type` is always "measured" - Engine 2's counterpart to
    Engine 1's `RunResult.evidence_type` - and is read by the result
    template rather than hard-coded there (ADR-0005).
    """

    de_table: list[DERow]
    provenance: ProvenanceRecord
    evidence_type: Literal["measured"] = EVIDENCE_TYPE


class Direction(str, Enum):
    UP = "up"
    DOWN = "down"


class ResolutionKind(str, Enum):
    """How Layer 1 translated a Geneid, so a real hit is distinguishable
    from a pass-through or a failure to resolve."""

    ACCESSION = "accession"
    SYSTEMATIC_NAME = "systematic_name"
    UNRESOLVED = "unresolved"


class Strand(str, Enum):
    """Which of the two DNA strands a gene is read from. R64 records this
    as 1/-1; it is carried here in the +/- form genome browsers use."""

    FORWARD = "+"
    REVERSE = "-"


class Locus(BaseModel):
    """A gene's position on the genome, carried through from the R64
    annotation. Plain fact about where a gene sits - it is neither
    measured nor predicted evidence and never feeds the ranking.
    """

    chromosome: str
    start: int
    end: int
    strand: Strand


class CatalogStatus(str, Enum):
    """Whether a catalogue entry comes from the paper that ran the
    experiment, or is reported by a review citing another paper and
    marked as needing primary verification."""

    PRIMARY = "primary"
    SECONDARY = "secondary"


class CatalogHit(BaseModel):
    """A gene's match against the hand-built literature catalogue.

    Fields are carried through verbatim from the catalogue - the
    quantified effect is quoted, never paraphrased or recomputed.
    """

    intervention: str
    quantified_effect: str
    condition: str
    source: str
    doi: str
    status: CatalogStatus


class GoTermDefinition(BaseModel):
    """One of the project's fixed, stated set of GO terms checked in
    Layer 3, held as inspectable data rather than a scattered literal."""

    name: str
    go_id: str
    caveat: str | None = None


class GoMatch(BaseModel):
    """A gene's match against one of the project's chosen GO terms.

    `caveat` travels with the match itself (rather than being looked up
    separately) so it appears wherever the match is shown.
    """

    name: str
    go_id: str
    caveat: str | None = None


class RankedGeneRow(BaseModel):
    """A significant gene's row in the Layer 0/1/2 output.

    `testable` is `False` for a `None` padj (DESeq2's NA for
    independent-filtered/outlier genes) - such a gene never reaches this
    table, but the field travels with the row so later layers and callers
    can tell a genuine non-significant result from an untestable one.

    The translation fields are `None` when `resolution` is `UNRESOLVED` -
    translation failure shrinks annotation, never the result set. A
    resolved gene whose annotation row carries no coordinates also has
    `locus=None`; `resolution` is what distinguishes the two, so an
    unknown position is never read as a failure to resolve.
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
    locus: Locus | None = None
    resolution: ResolutionKind = ResolutionKind.UNRESOLVED
    go_matches: list[GoMatch] = Field(default_factory=list)
    go_match_note: str | None = None
    catalog_hit: CatalogHit | None = None
    catalog_note: str | None = None


class LayerNotes(BaseModel):
    """Run-level notes: the significance rule and how many genes it touched."""

    padj_threshold: float
    log2fc_threshold: float
    rationale: str
    tested_count: int
    not_testable_count: int
    passed_count: int
    go_terms_checked: list[GoTermDefinition] = Field(default_factory=list)
    go_scope_note: str = ""
    go_unindexable_note: str = ""
    catalog_size: int = 0
    catalog_inclusion_bar: str = ""
    comparison_note: str = ""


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

"""Layers 0-4: significance filtering, identifier translation, fold-change
ranking, GO-term matching and verified-catalogue cross-reference.

Consumes the `NormalizedResult` seam the input stage produces and returns
the annotated gene table plus run-level layer notes plus the unchanged
provenance record. See docs/specs/spec-layers-0-4.md.
"""

from engine2.annotation import (
    catalog_path,
    gaf_path,
    is_negating_qualifier,
    load_catalog,
    load_gaf,
    load_r64,
    r64_path,
    resolve_gene,
)
from engine2.schemas import (
    AnalysisResult,
    CatalogHit,
    Direction,
    GoMatch,
    GoTermDefinition,
    LayerNotes,
    NormalizedResult,
    ProvenanceRecord,
    RankedGeneRow,
)
from process_context import PROCESS_FRAMING

PADJ_THRESHOLD = 0.05
LOG2FC_THRESHOLD = 1.0
THRESHOLD_RATIONALE = (
    "padj < 0.05 and |log2FoldChange| > 1: padj < 0.05 caps the expected "
    "share of false positives among calls at 5%, the field's conventional "
    "false-discovery-rate cutoff; |log2FoldChange| > 1 additionally requires "
    "at least a two-fold change, since a statistically detectable but tiny "
    "shift in expression is unlikely to produce a phenotype worth building "
    "on. The two together separate a real, sizeable responder from noise or "
    "a technically significant but negligible change."
)

OSMOTIC_STRESS_CAVEAT = (
    "This term covers both salt and high-sugar (osmotic) stress and does "
    "not distinguish them - a match here must not be read as evidence "
    "specific to high-sugar fermentation."
)

GO_TERMS: list[GoTermDefinition] = [
    GoTermDefinition(name="Ethanol metabolic process", go_id="GO:0006067"),
    GoTermDefinition(name="Cellular response to ethanol", go_id="GO:0071361"),
    GoTermDefinition(name="Response to heat", go_id="GO:0009408"),
    GoTermDefinition(name="Hexose transport", go_id="GO:0008645"),
    GoTermDefinition(name="Hexose metabolic process", go_id="GO:0019318"),
    GoTermDefinition(
        name="Response to osmotic stress",
        go_id="GO:0006970",
        caveat=OSMOTIC_STRESS_CAVEAT,
    ),
]

CATALOG_INCLUSION_BAR = (
    "a published experiment manipulating the gene with a measured, cited "
    "outcome"
)

GO_SCOPE_NOTE = (
    "This list is deliberately narrow and curated for a high-sugar "
    "fermentation of glucose and fructose (after sucrose hydrolysis) - "
    f"{PROCESS_FRAMING} - not copied from a lignocellulosic paper: terms "
    "for pretreatment-inhibitor tolerance and pentose/xylose metabolism "
    "are excluded, since neither the sucrose medium nor date flesh needs "
    "a pretreatment step or supplies pentose sugars. This is per-gene "
    "term matching against a fixed set of terms, not a genome-wide GO "
    "enrichment analysis."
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
    """Layer 1: translate each Geneid to systematic name, common name,
    description and locus, recording how (or whether) resolution happened.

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
            row.locus = annotation.locus
    return rows


def _rank_by_fold_change_magnitude(rows: list[RankedGeneRow]) -> list[RankedGeneRow]:
    """Layer 2: order strongest responder first, assigning each row its rank."""
    ranked = sorted(rows, key=lambda row: abs(row.log2FoldChange), reverse=True)
    for rank, row in enumerate(ranked, start=1):
        row.rank = rank
    return ranked


def _match_go_terms(rows: list[RankedGeneRow]) -> tuple[list[RankedGeneRow], str]:
    """Layer 3: flag each gene against the project's fixed six-term GO
    list, joined on the systematic name Layer 1 resolved.

    A gene with no hit among the six terms keeps an empty `go_matches`
    list, but that absence is also stated in `go_match_note` - "no match
    among the terms checked" is never left to be inferred from silence,
    and is never read as a claim that the gene is irrelevant. A GAF row
    whose qualifier carries a negating "NOT" is not counted as a match.
    A gene matching the same term through more than one GAF row (e.g.
    two evidence codes) is counted once.

    Returns the rows alongside a run-level note stating how many GAF rows
    could not be indexed at all, because their synonym list held no
    unambiguous systematic name. Those rows' genes carry fewer
    annotations here than SGD actually records for them, so the number is
    stated rather than swallowed - otherwise an unindexable gene is
    indistinguishable in the output from a gene genuinely matching none
    of the six terms.
    """
    terms_by_id = {term.go_id: term for term in GO_TERMS}
    gaf = load_gaf(gaf_path())

    for row in rows:
        if row.systematic_name is None:
            row.go_match_note = "not checked - gene identifier not resolved to a systematic name"
            continue

        matched_go_ids: set[str] = set()
        for annotation in gaf.by_systematic_name.get(row.systematic_name, []):
            term = terms_by_id.get(annotation.go_id)
            if term is None:
                continue
            if is_negating_qualifier(annotation.qualifier):
                continue
            if term.go_id in matched_go_ids:
                continue
            matched_go_ids.add(term.go_id)
            row.go_matches.append(
                GoMatch(name=term.name, go_id=term.go_id, caveat=term.caveat)
            )

        if not row.go_matches:
            row.go_match_note = "no match among the terms checked"

    note = (
        f"{gaf.ambiguous_rows_skipped} GAF rows were not indexed because "
        f"their synonym list carried no unambiguous systematic name; any "
        f"gene they annotate is matched here against fewer annotations "
        f"than SGD records for it."
    )

    return rows, note


def _cross_reference_catalog(
    rows: list[RankedGeneRow],
) -> tuple[list[RankedGeneRow], int]:
    """Layer 4: attach a verified-catalogue hit, joined on the systematic
    name Layer 1 resolved, when the gene is one of the catalogue's small,
    hand-built set of entries.

    A gene not in the catalogue keeps `catalog_hit=None`, but that
    absence is also stated in `catalog_note` - naming the catalogue's
    size, so it reads as an absence from a small, sized list, never a
    claim that the gene is unstudied. Every field on a hit is copied
    verbatim from the catalogue; nothing here paraphrases or recomputes
    the quantified effect, and this evidence never feeds the ranking.
    Returns the catalogue's size alongside the rows so the layer notes
    can state it too.
    """
    catalog = load_catalog(catalog_path())
    catalog_size = len(catalog.by_systematic_name)

    for row in rows:
        if row.systematic_name is None:
            row.catalog_note = "not checked - gene identifier not resolved to a systematic name"
            continue

        entry = catalog.by_systematic_name.get(row.systematic_name)
        if entry is None:
            row.catalog_note = f"absent from the verified catalogue ({catalog_size}-entry list)"
            continue

        row.catalog_hit = CatalogHit(
            intervention=entry.intervention,
            quantified_effect=entry.quantified_effect,
            condition=entry.condition,
            source=entry.source,
            doi=entry.doi,
            status=entry.status,
        )

    return rows, catalog_size


def _comparison_note(provenance: ProvenanceRecord) -> str:
    """Restate the reference/test groups and what `direction` means for
    them, sourced from the provenance record already on hand (US31) - so
    a reader of the annotated output doesn't have to hold the contrast
    in their head or dig back into the upload to know which group a
    positive log2FoldChange favours."""
    return (
        f"Test: {provenance.test_group}, Reference: {provenance.reference_group} "
        f"— positive log2FoldChange means higher in {provenance.test_group}, "
        f"negative means higher in {provenance.reference_group}."
    )


def analyze(result: NormalizedResult) -> AnalysisResult:
    significant_rows, tested_count, not_testable_count = _filter_significant(result)
    translated_rows = _translate_identifiers(significant_rows)
    ranked_rows = _rank_by_fold_change_magnitude(translated_rows)
    go_annotated_rows, go_unindexable_note = _match_go_terms(ranked_rows)
    annotated_rows, catalog_size = _cross_reference_catalog(go_annotated_rows)

    layer_notes = LayerNotes(
        padj_threshold=PADJ_THRESHOLD,
        log2fc_threshold=LOG2FC_THRESHOLD,
        rationale=THRESHOLD_RATIONALE,
        tested_count=tested_count,
        not_testable_count=not_testable_count,
        passed_count=len(annotated_rows),
        go_terms_checked=GO_TERMS,
        go_scope_note=GO_SCOPE_NOTE,
        go_unindexable_note=go_unindexable_note,
        catalog_size=catalog_size,
        catalog_inclusion_bar=CATALOG_INCLUSION_BAR,
        comparison_note=_comparison_note(result.provenance),
    )

    return AnalysisResult(
        rows=annotated_rows,
        layer_notes=layer_notes,
        provenance=result.provenance,
    )

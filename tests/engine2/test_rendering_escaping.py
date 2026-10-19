"""Engine 2's page rendering escapes everything that comes from a file or a reference table.

The hostile strings below are test inputs by design: markup that must be shown as text, never run.
They are attached to the real SNF2 result row (a real gene, log2FC about -7.6, from Schurch et al.
2016, doi:10.1261/rna.053959.115) and to the real sample names of the real counts file, so no gene,
value or sample here is invented. Each hostile field is the one named defect of that test.
"""

from engine2.rendering import render_checklist_html, render_contrasts_html, render_result_html
from tests.engine2.real_fixtures import SAMPLES, SNF2, de_row
from engine2.schemas import (
    AnalysisResult,
    CatalogHit,
    CatalogStatus,
    DERow,
    Direction,
    InputPath,
    LayerNotes,
    NormalizedResult,
    ProvenanceRecord,
    RankedGeneRow,
    SampleRole,
)


def test_a_sample_name_containing_markup_is_escaped_not_rendered():
    html = render_checklist_html("upload-1", [SAMPLES[0], "<script>alert(1)</script>"])

    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_a_contrast_label_containing_markup_is_escaped_not_rendered():
    html = render_contrasts_html("upload-1", [("<img src=x onerror=alert(1)>", "WT")])

    assert "<img src=x onerror=alert(1)>" not in html
    assert "&lt;img" in html


def test_a_geneid_containing_markup_is_escaped_not_rendered():
    real = de_row(SNF2)
    result = NormalizedResult(
        de_table=[DERow(Geneid="<script>alert(1)</script>", log2FoldChange=real["log2FoldChange"], padj=real["padj"])],
        provenance=ProvenanceRecord(
            input_path=InputPath.RAW_COUNTS,
            reference_group="reference",
            test_group="test",
            contrast_label="test_vs_reference",
            sample_roles={SAMPLES[0]: SampleRole.REFERENCE, SAMPLES[3]: SampleRole.TEST},
        ),
    )
    analysis = AnalysisResult(
        rows=[
            RankedGeneRow(
                Geneid="<script>alert(1)</script>",
                log2FoldChange=real["log2FoldChange"],
                direction=Direction.DOWN,
                padj=real["padj"],
                rank=1,
            )
        ],
        layer_notes=LayerNotes(
            padj_threshold=0.05,
            log2fc_threshold=1.0,
            rationale="",
            tested_count=1,
            not_testable_count=0,
            passed_count=1,
        ),
        provenance=result.provenance,
    )

    html = render_result_html(result, analysis)

    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_a_catalog_field_containing_markup_is_escaped_not_rendered():
    """The catalogue-detail disclosure is the one cell built from a
    Jinja macro rather than the generic table cell path - this asserts
    its autoescaping holds for every one of the catalogue's own fields,
    not only the gene ID."""
    real = de_row(SNF2)
    result = NormalizedResult(
        de_table=[DERow(Geneid=SNF2, log2FoldChange=real["log2FoldChange"], padj=real["padj"])],
        provenance=ProvenanceRecord(
            input_path=InputPath.RAW_COUNTS,
            reference_group="reference",
            test_group="test",
            contrast_label="test_vs_reference",
            sample_roles={SAMPLES[0]: SampleRole.REFERENCE, SAMPLES[3]: SampleRole.TEST},
        ),
    )
    analysis = AnalysisResult(
        rows=[
            RankedGeneRow(
                Geneid=SNF2,
                log2FoldChange=real["log2FoldChange"],
                direction=Direction.DOWN,
                padj=real["padj"],
                rank=1,
                catalog_hit=CatalogHit(
                    intervention="<script>alert(1)</script>",
                    quantified_effect="<b>+9%</b>",
                    condition="<i>heat</i>",
                    source="<u>Test</u> et al.",
                    doi="10.1000/<script>",
                    status=CatalogStatus.SECONDARY,
                ),
            )
        ],
        layer_notes=LayerNotes(
            padj_threshold=0.05,
            log2fc_threshold=1.0,
            rationale="",
            tested_count=1,
            not_testable_count=0,
            passed_count=1,
        ),
        provenance=result.provenance,
    )

    html = render_result_html(result, analysis)

    assert "<script>alert(1)</script>" not in html
    assert "<b>+9%</b>" not in html
    assert "<i>heat</i>" not in html
    assert "<u>Test</u>" not in html
    assert "10.1000/<script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html

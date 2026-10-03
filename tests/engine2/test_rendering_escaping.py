from engine2.rendering import render_checklist_html, render_contrasts_html, render_result_html
from engine2.schemas import (
    AnalysisResult,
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
    html = render_checklist_html("upload-1", ["<script>alert(1)</script>"])

    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_a_contrast_label_containing_markup_is_escaped_not_rendered():
    html = render_contrasts_html("upload-1", [("<img src=x onerror=alert(1)>", "LAB")])

    assert "<img src=x onerror=alert(1)>" not in html
    assert "&lt;img" in html


def test_a_geneid_containing_markup_is_escaped_not_rendered():
    result = NormalizedResult(
        de_table=[DERow(Geneid="<script>alert(1)</script>", log2FoldChange=1.0, padj=0.01)],
        provenance=ProvenanceRecord(
            input_path=InputPath.RAW_COUNTS,
            reference_group="reference",
            test_group="test",
            contrast_label="test_vs_reference",
            sample_roles={"s1": SampleRole.REFERENCE, "s2": SampleRole.TEST},
        ),
    )
    analysis = AnalysisResult(
        rows=[
            RankedGeneRow(
                Geneid="<script>alert(1)</script>",
                log2FoldChange=1.0,
                direction=Direction.UP,
                padj=0.01,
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

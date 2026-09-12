"""Renders a normalized result as an HTML page for the browser.

Golden-path display only (docs/specs ticket #3) - no export API, no
persistence (spec: "Implementation Decisions").
"""

from __future__ import annotations

from html import escape

from engine2.schemas import NormalizedResult, SampleRole


def render_checklist_html(upload_id: str, samples: list[str]) -> str:
    """Render the blank three-state role checklist for a raw-counts upload.

    Nothing is pre-filled - every sample starts with no role selected
    (ADR-0001). Submission posts the chosen roles as JSON to
    `/uploads/{upload_id}/roles`.
    """
    rows = "\n".join(
        "<tr>"
        f"<td>{escape(sample)}</td>"
        f'<td><input type="radio" name="{escape(sample)}" value="reference"> Reference/control</td>'
        f'<td><input type="radio" name="{escape(sample)}" value="test"> Test/treatment</td>'
        f'<td><input type="radio" name="{escape(sample)}" value="excluded"> Excluded</td>'
        "</tr>"
        for sample in samples
    )

    return f"""<!doctype html>
<html>
<head><title>Engine 2 - assign sample roles</title></head>
<body>
<form id="checklist" data-upload-id="{escape(upload_id)}" \
data-action="/uploads/{escape(upload_id)}/roles">
<table id="sample-checklist">
<thead><tr><th>Sample</th><th>Reference/control</th><th>Test/treatment</th><th>Excluded</th></tr></thead>
<tbody>
{rows}
</tbody>
</table>
</form>
</body>
</html>
"""


def render_result_html(result: NormalizedResult) -> str:
    provenance = result.provenance

    excluded = sorted(
        sample
        for sample, role in provenance.sample_roles.items()
        if role == SampleRole.EXCLUDED
    )

    rows = "\n".join(
        "<tr>"
        f"<td>{escape(row.Geneid)}</td>"
        f"<td>{row.log2FoldChange}</td>"
        f"<td>{'' if row.padj is None else row.padj}</td>"
        "</tr>"
        for row in result.de_table
    )

    return f"""<!doctype html>
<html>
<head><title>Engine 2 result</title></head>
<body>
<section id="provenance">
<p>Input path: {escape(provenance.input_path.value)}</p>
<p>Reference group: {escape(provenance.reference_group)}</p>
<p>Test group: {escape(provenance.test_group)}</p>
<p>Contrast: {escape(provenance.contrast_label)}</p>
<p>Excluded samples: {escape(", ".join(excluded)) if excluded else "none"}</p>
<p>Filters applied by us: {escape(", ".join(provenance.filters_applied_by_us))}</p>
</section>
<table id="de-table">
<thead><tr><th>Geneid</th><th>log2FoldChange</th><th>padj</th></tr></thead>
<tbody>
{rows}
</tbody>
</table>
</body>
</html>
"""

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


def render_contrasts_html(upload_id: str, contrasts_with_reference: list[tuple[str, str]]) -> str:
    """Render the contrast-selection form for a pre-computed upload.

    Each contrast is shown alongside the reference group its `X_vs_Y`
    label implies, so the user can see what they are choosing between
    before selecting one (ADR-0003). Submission posts the chosen contrast
    to `/uploads/{upload_id}/contrast`, which states the reference back
    and asks for explicit confirmation before any result is produced.
    """
    rows = "\n".join(
        "<tr>"
        f'<td><input type="radio" name="contrast" value="{escape(contrast)}"> {escape(contrast)}</td>'
        f"<td>Implied reference group: {escape(reference_group)}</td>"
        "</tr>"
        for contrast, reference_group in contrasts_with_reference
    )

    return f"""<!doctype html>
<html>
<head><title>Engine 2 - select a contrast</title></head>
<body>
<form id="contrast-selection" data-upload-id="{escape(upload_id)}" \
data-action="/uploads/{escape(upload_id)}/contrast">
<table id="contrast-list">
<thead><tr><th>Contrast</th><th>Reference group</th></tr></thead>
<tbody>
{rows}
</tbody>
</table>
</form>
</body>
</html>
"""


def render_confirm_reference_html(
    upload_id: str, contrast: str, reference_group: str, test_group: str
) -> str:
    """Render the reference-group confirmation step for a selected contrast.

    The checkbox starts unchecked - nothing is pre-confirmed - so
    submitting without ticking it omits `confirmed` from the posted form
    entirely, mirroring ADR-0001's "nothing is pre-filled" for the
    raw-counts checklist. Submission posts to
    `/uploads/{upload_id}/contrast/confirm`.
    """
    return f"""<!doctype html>
<html>
<head><title>Engine 2 - confirm reference group</title></head>
<body>
<p>Contrast: {escape(contrast)}</p>
<p>Test group: {escape(test_group)}</p>
<p>Implied reference group: {escape(reference_group)}</p>
<form id="confirm-reference" data-upload-id="{escape(upload_id)}" \
data-action="/uploads/{escape(upload_id)}/contrast/confirm">
<input type="hidden" name="contrast" value="{escape(contrast)}">
<label><input type="checkbox" name="confirmed" value="true"> \
I confirm {escape(reference_group)} is the reference group</label>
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
<p>Filters unknown upstream: \
{escape(", ".join(provenance.filters_unknown_upstream)) if provenance.filters_unknown_upstream else "none"}</p>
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

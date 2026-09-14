"""Renders a normalized result as an HTML page for the browser.

Golden-path display only (docs/specs ticket #3) - no export API, no
persistence (spec: "Implementation Decisions").

Rendered through the shell's layout and branding via autoescaping Jinja2
templates (engine2/templates/, falling back to the shared templates/ at
the repo root) - autoescaping removes hand-escaping as a class of bug,
which matters here because gene descriptions and sample names come from
third-party reference data and uploads.
"""

from __future__ import annotations

from pathlib import Path

from fastapi.templating import Jinja2Templates

from engine2.schemas import NormalizedResult, SampleRole

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent

# The engine's own templates first, then the top-level `templates/`
# shared with the shell: a filesystem search path, not a Python import,
# so ADR-0005 (neither engine imports the shell) is untouched.
templates = Jinja2Templates(directory=[str(HERE / "templates"), str(REPO_ROOT / "templates")])


def render_index_html() -> str:
    """Engine 2's entry page, so that the shell's navigation reaches this
    engine at its own address rather than an empty one."""
    template = templates.get_template("index.html")
    return template.render()


def render_checklist_html(upload_id: str, samples: list[str]) -> str:
    """Render the blank three-state role checklist for a raw-counts upload.

    Nothing is pre-filled - every sample starts with no role selected
    (ADR-0001). Submission posts the chosen roles as JSON to
    `/uploads/{upload_id}/roles`.
    """
    template = templates.get_template("checklist.html")
    return template.render(upload_id=upload_id, samples=samples)


def render_contrasts_html(upload_id: str, contrasts_with_reference: list[tuple[str, str]]) -> str:
    """Render the contrast-selection form for a pre-computed upload.

    Each contrast is shown alongside the reference group its `X_vs_Y`
    label implies, so the user can see what they are choosing between
    before selecting one (ADR-0003). Submission posts the chosen contrast
    to `/uploads/{upload_id}/contrast`, which states the reference back
    and asks for explicit confirmation before any result is produced.
    """
    template = templates.get_template("contrasts.html")
    return template.render(upload_id=upload_id, contrasts_with_reference=contrasts_with_reference)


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
    template = templates.get_template("confirm_reference.html")
    return template.render(
        upload_id=upload_id,
        contrast=contrast,
        reference_group=reference_group,
        test_group=test_group,
    )


def render_result_html(result: NormalizedResult) -> str:
    provenance = result.provenance

    excluded = sorted(
        sample
        for sample, role in provenance.sample_roles.items()
        if role == SampleRole.EXCLUDED
    )

    template = templates.get_template("result.html")
    return template.render(
        evidence_type=result.evidence_type,
        input_path=provenance.input_path.value,
        reference_group=provenance.reference_group,
        test_group=provenance.test_group,
        contrast_label=provenance.contrast_label,
        excluded=excluded,
        filters_applied_by_us=provenance.filters_applied_by_us,
        filters_unknown_upstream=provenance.filters_unknown_upstream,
        de_table=result.de_table,
    )

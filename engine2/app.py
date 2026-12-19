"""Engine 2 app skeleton.

Runnable with: uvicorn engine2.app:app --reload
"""

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from engine2 import lab_genes as lab_genes_module
from engine2.annotation import ReferenceDataError
from engine2.layers import analyze
from engine2.precomputed import (
    PrecomputedValidationError,
    enumerate_contrasts,
    extract_contrast,
    implied_reference_group,
    implied_test_group,
    parse_wide_multicontrast_input,
    validate_contrasts_found,
)
from engine2.raw_counts import (
    RawCountsValidationError,
    parse_clean_standard_input,
    run_raw_counts_deseq2,
    validate_sample_roles,
)
import mountpoint
from engine2.rendering import (
    render_lab_genes_html,
    render_checklist_html,
    render_confirm_reference_html,
    render_contrasts_html,
    render_index_html,
    render_rejection_html,
    render_result_html,
    templates,
)
from engine2.schemas import (
    AnalysisResult,
    ContrastConfirmation,
    ContrastSelection,
    InputPath,
    NormalizedResult,
    SampleRole,
)
from engine2.store import UploadStore

app = FastAPI(title="Engine 2")
mountpoint.install(app, templates)

# Engine 2's pages load the shared stylesheet, the page scripts and the
# example files from /static. The shell serves them at its own /static;
# mounting the same directory here (a filesystem path, not an import, so
# ADR-0005 is untouched) keeps the engine's pages whole when it runs on
# its own.
app.mount(
    "/static",
    StaticFiles(directory=str(Path(__file__).resolve().parent.parent / "shell" / "static")),
    name="static",
)
uploads = UploadStore()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def index() -> Response:
    """Engine 2's entry page, so that the shell's navigation reaches this
    engine at its own address rather than an empty one. In presentation mode
    it opens on the ranked genes of the built-in example file instead."""
    if mountpoint.presenting():
        return _example_result()
    return HTMLResponse(render_index_html())


EXAMPLE_FILE = Path(__file__).resolve().parent.parent / "shell" / "static" / "examples" / "schurch2016_deseq2_snf2_vs_wt_200genes.csv"


def _example_result() -> HTMLResponse:
    """The built-in DESeq2 example taken through the same steps as the upload flow: read the file, take its one
    contrast, confirm the reference group the column name gives, rank. The page says it is example data."""
    table = parse_wide_multicontrast_input(EXAMPLE_FILE.read_bytes())
    contrasts = enumerate_contrasts(table)
    validate_contrasts_found(contrasts)
    contrast = contrasts[0]
    result = extract_contrast(table, contrast, implied_reference_group(contrast))
    try:
        analysis = analyze(result)
    except ReferenceDataError as exc:
        return HTMLResponse(render_rejection_html(500, str(exc)), status_code=500)
    return HTMLResponse(render_result_html(result, analysis, example=True))


@app.get("/lab-genes", response_class=HTMLResponse)
def lab_genes(request: Request) -> HTMLResponse:
    """Your lab's RT-qPCR fold changes, handed over by Lab data in the address, beside Engine 2's reference data for the same genes."""
    try:
        parsed = lab_genes_module.parse(list(request.query_params.multi_items()))
    except lab_genes_module.LabGenesError as exc:
        return HTMLResponse(render_lab_genes_html(None, None, 0, str(exc)), status_code=400)
    try:
        rows, size = lab_genes_module.rows(parsed)
    except ReferenceDataError as exc:
        return HTMLResponse(render_rejection_html(500, str(exc)), status_code=500)
    return HTMLResponse(render_lab_genes_html(parsed, rows, size, None))


@app.post("/uploads", status_code=201)
def create_upload(payload: dict[str, Any]) -> dict[str, str]:
    upload_id = uploads.put(payload)
    return {"upload_id": upload_id}


@app.get("/uploads/{upload_id}")
def get_upload(upload_id: str) -> dict[str, Any]:
    payload = uploads.get(upload_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="unknown upload id")
    return payload


def _analyze_or_500(result: NormalizedResult) -> AnalysisResult:
    try:
        return analyze(result)
    except ReferenceDataError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


def _render_result_or_rejection(result: NormalizedResult) -> HTMLResponse:
    """Analyze and render a result page, or a reference-data fault's
    rejection page at 500 - kept visibly distinct from a rejected
    upload's 400 page - if the reference data can't be loaded."""
    try:
        analysis = analyze(result)
    except ReferenceDataError as exc:
        return HTMLResponse(render_rejection_html(500, str(exc)), status_code=500)
    return HTMLResponse(render_result_html(result, analysis))


@app.post("/layers", response_model=AnalysisResult)
def layers(result: NormalizedResult) -> AnalysisResult:
    return _analyze_or_500(result)


@app.post("/uploads/raw-counts")
async def upload_raw_counts(file: UploadFile) -> Response:
    try:
        counts = parse_clean_standard_input(await file.read())
    except RawCountsValidationError as exc:
        return HTMLResponse(render_rejection_html(400, str(exc)), status_code=400)
    samples = list(counts.columns)
    upload_id = uploads.put({"kind": InputPath.RAW_COUNTS, "counts": counts})
    return JSONResponse({"upload_id": upload_id, "samples": samples}, status_code=201)


@app.get("/uploads/{upload_id}/checklist", response_class=HTMLResponse)
def get_checklist(upload_id: str) -> str:
    payload = uploads.get(upload_id)
    if payload is None or payload.get("kind") != InputPath.RAW_COUNTS:
        raise HTTPException(status_code=404, detail="unknown upload id")

    return render_checklist_html(upload_id, list(payload["counts"].columns))


@app.post("/uploads/{upload_id}/roles")
def submit_roles(upload_id: str, roles: dict[str, SampleRole]) -> Response:
    payload = uploads.get(upload_id)
    if payload is None or payload.get("kind") != InputPath.RAW_COUNTS:
        raise HTTPException(status_code=404, detail="unknown upload id")

    samples = list(payload["counts"].columns)
    try:
        validate_sample_roles(samples, roles)
    except RawCountsValidationError as exc:
        html = render_checklist_html(upload_id, samples, selected_roles=roles, error=str(exc))
        return HTMLResponse(html, status_code=400)

    result = run_raw_counts_deseq2(payload["counts"], roles)
    return _render_result_or_rejection(result)


@app.post("/uploads/precomputed", status_code=201)
async def upload_precomputed(file: UploadFile) -> dict[str, Any]:
    table = parse_wide_multicontrast_input(await file.read())
    contrasts = enumerate_contrasts(table)
    try:
        validate_contrasts_found(contrasts)
    except PrecomputedValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    upload_id = uploads.put({"kind": InputPath.PRECOMPUTED, "table": table})
    return {"upload_id": upload_id, "contrasts": contrasts}


def _get_precomputed_upload(upload_id: str) -> dict[str, Any]:
    payload = uploads.get(upload_id)
    if payload is None or payload.get("kind") != InputPath.PRECOMPUTED:
        raise HTTPException(status_code=404, detail="unknown upload id")
    return payload


@app.get("/uploads/{upload_id}/contrasts", response_class=HTMLResponse)
def get_contrasts(upload_id: str) -> str:
    payload = _get_precomputed_upload(upload_id)

    contrasts = enumerate_contrasts(payload["table"])
    contrasts_with_reference = [(c, implied_reference_group(c)) for c in contrasts]
    return render_contrasts_html(upload_id, contrasts_with_reference)


@app.post("/uploads/{upload_id}/contrast", response_class=HTMLResponse)
def select_contrast(upload_id: str, selection: ContrastSelection) -> str:
    payload = _get_precomputed_upload(upload_id)

    contrast = selection.contrast
    if contrast not in enumerate_contrasts(payload["table"]):
        raise HTTPException(status_code=400, detail="unknown contrast")

    return render_confirm_reference_html(
        upload_id, contrast, implied_reference_group(contrast), implied_test_group(contrast)
    )


@app.post("/uploads/{upload_id}/contrast/confirm")
def confirm_contrast(upload_id: str, confirmation: ContrastConfirmation) -> Response:
    payload = _get_precomputed_upload(upload_id)

    contrast = confirmation.contrast
    if contrast not in enumerate_contrasts(payload["table"]):
        raise HTTPException(status_code=400, detail="unknown contrast")
    if not confirmation.confirmed:
        raise HTTPException(status_code=400, detail="reference group not confirmed")

    result = extract_contrast(payload["table"], contrast, implied_reference_group(contrast))
    return _render_result_or_rejection(result)

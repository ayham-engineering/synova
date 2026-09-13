"""Engine 2 app skeleton.

Runnable with: uvicorn engine2.app:app --reload
"""

from typing import Any

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import HTMLResponse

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
from engine2.rendering import (
    render_checklist_html,
    render_confirm_reference_html,
    render_contrasts_html,
    render_result_html,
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
uploads = UploadStore()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    """Engine 2's entry page, so that the shell's navigation reaches this
    engine at its own address rather than an empty one. Deliberately bare:
    restyling this flow into the shell is later work, and nothing here
    states a claim on the engine's behalf."""
    return (
        "<!doctype html><html><head><title>Engine 2</title></head><body>"
        "<h1>Engine 2</h1>"
        "<p>Start by posting a file to <code>uploads/raw-counts</code> or "
        "<code>uploads/precomputed</code>.</p>"
        "</body></html>"
    )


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


@app.post("/layers", response_model=AnalysisResult)
def layers(result: NormalizedResult) -> AnalysisResult:
    try:
        return analyze(result)
    except ReferenceDataError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/uploads/raw-counts", status_code=201)
async def upload_raw_counts(file: UploadFile) -> dict[str, Any]:
    try:
        counts = parse_clean_standard_input(await file.read())
    except RawCountsValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    samples = list(counts.columns)
    upload_id = uploads.put({"kind": InputPath.RAW_COUNTS, "counts": counts})
    return {"upload_id": upload_id, "samples": samples}


@app.get("/uploads/{upload_id}/checklist", response_class=HTMLResponse)
def get_checklist(upload_id: str) -> str:
    payload = uploads.get(upload_id)
    if payload is None or payload.get("kind") != InputPath.RAW_COUNTS:
        raise HTTPException(status_code=404, detail="unknown upload id")

    return render_checklist_html(upload_id, list(payload["counts"].columns))


@app.post("/uploads/{upload_id}/roles", response_class=HTMLResponse)
def submit_roles(upload_id: str, roles: dict[str, SampleRole]) -> str:
    payload = uploads.get(upload_id)
    if payload is None or payload.get("kind") != InputPath.RAW_COUNTS:
        raise HTTPException(status_code=404, detail="unknown upload id")

    try:
        validate_sample_roles(list(payload["counts"].columns), roles)
    except RawCountsValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    result = run_raw_counts_deseq2(payload["counts"], roles)
    return render_result_html(result)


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


@app.post("/uploads/{upload_id}/contrast/confirm", response_class=HTMLResponse)
def confirm_contrast(upload_id: str, confirmation: ContrastConfirmation) -> str:
    payload = _get_precomputed_upload(upload_id)

    contrast = confirmation.contrast
    if contrast not in enumerate_contrasts(payload["table"]):
        raise HTTPException(status_code=400, detail="unknown contrast")
    if not confirmation.confirmed:
        raise HTTPException(status_code=400, detail="reference group not confirmed")

    result = extract_contrast(payload["table"], contrast, implied_reference_group(contrast))
    return render_result_html(result)

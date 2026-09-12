"""Engine 2 app skeleton.

Runnable with: uvicorn engine2.app:app --reload
"""

from typing import Any

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import HTMLResponse

from engine2.layers import stub_boundary
from engine2.raw_counts import parse_clean_standard_input, run_raw_counts_deseq2
from engine2.rendering import render_checklist_html, render_result_html
from engine2.schemas import InputPath, NormalizedResult, SampleRole
from engine2.store import UploadStore

app = FastAPI(title="Engine 2")
uploads = UploadStore()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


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


@app.post("/layers/stub", response_model=NormalizedResult)
def layers_stub(result: NormalizedResult) -> NormalizedResult:
    return stub_boundary(result)


@app.post("/uploads/raw-counts", status_code=201)
async def upload_raw_counts(file: UploadFile) -> dict[str, Any]:
    counts = parse_clean_standard_input(await file.read())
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

    result = run_raw_counts_deseq2(payload["counts"], roles)
    return render_result_html(result)

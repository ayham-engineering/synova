"""Engine 2 app skeleton.

Runnable with: uvicorn engine2.app:app --reload
"""

from typing import Any

from fastapi import FastAPI, HTTPException

from engine2.layers import stub_boundary
from engine2.schemas import NormalizedResult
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

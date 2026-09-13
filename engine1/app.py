"""Engine 1 app skeleton.

A separate FastAPI application object from Engine 2's (engine2/app.py) -
Engine 1 is the predicted-evidence counterpart to Engine 2's measured
evidence, and a shared app would be the first quiet step toward the
fusion ADR-0004 forbids.

Runnable with: uvicorn engine1.app:app --reload
"""

from fastapi import FastAPI

from engine1.notes import build_run_notes
from engine1.schemas import GridSpecification, RunResult

app = FastAPI(title="Engine 1")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/runs", response_model=RunResult)
def create_run(spec: GridSpecification) -> RunResult:
    return RunResult(notes=build_run_notes())

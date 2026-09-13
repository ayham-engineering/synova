"""Engine 1 app skeleton.

A separate FastAPI application object from Engine 2's (engine2/app.py) -
Engine 1 is the predicted-evidence counterpart to Engine 2's measured
evidence, and a shared app would be the first quiet step toward the
fusion ADR-0004 forbids.

Runnable with: uvicorn engine1.app:app --reload
"""

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse

from engine1.notes import build_run_notes
from engine1.schemas import GridSpecification, RunResult
from engine1.sweep import sweep
from engine1.validation import OutOfCitedBoundsError, validate_within_cited_bounds

app = FastAPI(title="Engine 1")


@app.exception_handler(RequestValidationError)
async def malformed_grid_specification(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """A missing variable, non-positive step, inverted bounds or missing
    horizon is the caller's request to fix, not a server fault - so this
    is a 400, not FastAPI's default 422."""
    return JSONResponse(status_code=400, content=jsonable_encoder({"detail": exc.errors()}))


@app.exception_handler(OutOfCitedBoundsError)
async def out_of_cited_bounds(request: Request, exc: OutOfCitedBoundsError) -> JSONResponse:
    """A request reaching outside the cited measurement range is the
    caller's request to fix, not a server-side configuration fault like
    Engine 2's ReferenceDataError - so this is a 400, not a 500."""
    return JSONResponse(
        status_code=400,
        content={
            "detail": str(exc),
            "variable": exc.variable,
            "low": exc.low,
            "high": exc.high,
        },
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    """Engine 1's entry page, so that the shell's navigation reaches this
    engine at its own address rather than an empty one. Deliberately bare:
    the grid-specification form, the ranking and its evidence label are
    later work, and nothing here states a claim on the engine's behalf -
    a result's evidence label is read from the engine's own response."""
    return (
        "<!doctype html><html><head><title>Engine 1</title></head><body>"
        "<h1>Engine 1</h1>"
        "<p>Post a grid specification to <code>runs</code>.</p>"
        "</body></html>"
    )


@app.post("/runs", response_model=RunResult)
def create_run(spec: GridSpecification) -> RunResult:
    validate_within_cited_bounds(spec)
    response_surface, ranking, time_course = sweep(spec)
    return RunResult(
        notes=build_run_notes(),
        response_surface=response_surface,
        ranking=ranking,
        time_course=time_course,
    )

"""Engine 1 app skeleton.

A separate FastAPI application object from Engine 2's (engine2/app.py) -
Engine 1 is the predicted-evidence counterpart to Engine 2's measured
evidence, and a shared app would be the first quiet step toward the
fusion ADR-0004 forbids.

Runnable with: uvicorn engine1.app:app --reload
"""

from pathlib import Path
from typing import Any

import pydantic
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from jinja2 import StrictUndefined

from legacy.engine1 import figures
from legacy.engine1.bounds import bounds_for
from legacy.engine1.notes import (
    MODELLING_CHOICE_ITEMS,
    VALIDATION_MEANING,
    VALIDATION_WHAT_FAILED,
    VALIDATION_WHY,
    build_run_notes,
)
from legacy.engine1.rendering import (
    RANKING_COLUMNS,
    RANKING_EMPTY_MESSAGE,
    ranking_rows,
    source_references,
    variable_form_fields,
)
from legacy.engine1.schemas import GridSpecification, RunResult, VariableGrid
from legacy.engine1.sweep import sweep
from legacy.engine1.validation import DECISION_VARIABLES, OutOfCitedBoundsError, validate_within_cited_bounds
import mountpoint
from typography import typeset

# The fieldsets a refusal can be shown inside; anything else is shown above
# the form.
FORM_FIELD_KEYS = (*DECISION_VARIABLES, "duration_hours")

HERE = Path(__file__).resolve().parent
# legacy/engine1/ sits two levels below the repository root.
REPO_ROOT = HERE.parent.parent

app = FastAPI(title="Engine 1")

# The pages load the shared stylesheet, fonts and page scripts from /static.
# The shell serves them at its own /static; mounting the same directory here
# (a filesystem path, not an import, so ADR-0005 is untouched) keeps this
# app's pages whole when it runs on its own.
app.mount(
    "/static",
    StaticFiles(directory=str(REPO_ROOT / "shell" / "static")),
    name="static",
)
# The engine's own templates first, then the top-level `templates/`
# shared with the shell: a filesystem search path, not a Python import,
# so ADR-0005 (neither engine imports the shell) is untouched.
templates = Jinja2Templates(directory=[str(HERE / "templates"), str(REPO_ROOT / "templates")])
# A missing template variable is a bug in the caller: fail loudly rather
# than render an empty string (DESIGN.md section 1).
templates.env.undefined = StrictUndefined
templates.env.filters["typeset"] = typeset
mountpoint.install(app, templates)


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


def _default_form_values() -> dict:
    values: dict = {
        field.key: {
            "low": field.default_low,
            "high": field.default_high,
            "step": field.default_step,
        }
        for field in variable_form_fields()
    }
    values["duration_hours"] = 72.0
    return values


def _form_context(
    *,
    values: dict,
    result: RunResult | None = None,
    error: str | None = None,
    error_field: str | None = None,
) -> dict:
    rows = ranking_rows(result.ranking) if result is not None else []
    return {
        "fields": variable_form_fields(),
        "values": values,
        "columns": RANKING_COLUMNS,
        "rows": rows,
        "empty_message": RANKING_EMPTY_MESSAGE,
        "result": result,
        "error": error,
        "error_field": error_field,
        "notice": {
            "failed": VALIDATION_WHAT_FAILED,
            "why": VALIDATION_WHY,
            "meaning": VALIDATION_MEANING,
            "choices": MODELLING_CHOICE_ITEMS,
        },
        "references": source_references(),
        "rulers": {
            field.key: figures.ruler(
                field.bounds,
                values[field.key]["low"],
                values[field.key]["high"],
                field.unit,
            )
            for field in variable_form_fields()
        },
        "count": figures.condition_count(values, list(DECISION_VARIABLES)),
        "horizon": values["duration_hours"],
        "heatmap": figures.heatmap(result.ranking) if result is not None else None,
        "tc": figures.time_course(result.time_course) if result is not None and result.time_course else None,
        "top": result.ranking[0] if result is not None and result.ranking else None,
    }


def _rejected_form(
    request: Request, values: dict, error: str, error_field: str | None
) -> HTMLResponse:
    """`error_field` is the decision variable (or the horizon) the refusal
    is about, so the page can state the reason next to that field."""
    return templates.TemplateResponse(
        request,
        "index.html",
        _form_context(values=values, error=error, error_field=error_field),
    )


def _run_sweep_or_500(spec: GridSpecification) -> RunResult:
    """Runs the sweep for a request that already passed validation and the
    cited-bounds check - so anything that fails past this point is this
    engine's own data or computation at fault, not the caller's, and is a
    500 rather than folded into the 400 refusals. The exception's own text
    is not echoed to the client, since it may carry internal detail."""
    try:
        response_surface, ranking, time_course = sweep(spec)
        return RunResult(
            notes=build_run_notes(),
            response_surface=response_surface,
            ranking=ranking,
            time_course=time_course,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Engine 1 could not complete this run due to an internal fault.",
        ) from exc


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    """Engine 1's entry page: the grid-specification form, pre-filled and
    clamped to the cited bounds, with an empty ranking table until a
    sweep has been run."""
    return templates.TemplateResponse(
        request, "index.html", _form_context(values=_default_form_values())
    )


@app.post("/", response_class=HTMLResponse)
def run_sweep_from_form(
    request: Request,
    temperature_c_low: float = Form(...),
    temperature_c_high: float = Form(...),
    temperature_c_step: float = Form(...),
    initial_sugar_g_per_100g_low: float = Form(...),
    initial_sugar_g_per_100g_high: float = Form(...),
    initial_sugar_g_per_100g_step: float = Form(...),
    inoculum_percent_low: float = Form(...),
    inoculum_percent_high: float = Form(...),
    inoculum_percent_step: float = Form(...),
    duration_hours: float = Form(...),
) -> HTMLResponse:
    """Runs a sweep from the submitted form and renders the ranking back
    in the shared table. The server's bounds check stays authoritative
    regardless of what the form's own `min`/`max` attributes permitted."""

    submitted_values: dict[str, Any] = {
        "temperature_c": {
            "low": temperature_c_low,
            "high": temperature_c_high,
            "step": temperature_c_step,
        },
        "initial_sugar_g_per_100g": {
            "low": initial_sugar_g_per_100g_low,
            "high": initial_sugar_g_per_100g_high,
            "step": initial_sugar_g_per_100g_step,
        },
        "inoculum_percent": {
            "low": inoculum_percent_low,
            "high": inoculum_percent_high,
            "step": inoculum_percent_step,
        },
        "duration_hours": duration_hours,
    }

    # Built one variable at a time so a malformed grid knows which
    # fieldset it belongs to.
    building = ""
    try:
        grids = {}
        for building in DECISION_VARIABLES:
            grids[building] = VariableGrid(**submitted_values[building])
        building = "duration_hours"
        spec = GridSpecification(**grids, duration_hours=duration_hours)
        validate_within_cited_bounds(spec)
    except pydantic.ValidationError as exc:
        first = exc.errors()[0]
        named = str(first["loc"][0]) if first["loc"] else building
        field = named if named in FORM_FIELD_KEYS else building or None
        reason = first["msg"].removeprefix("Value error, ")
        subject = ""
        if field in DECISION_VARIABLES:
            bounds = bounds_for(field)
            subject = f"{field}: "
            if bounds.status == "verified":
                reason += f" (permitted range {bounds.low}\u2013{bounds.high} {bounds.unit})"
        elif field:
            subject = f"{field}: "
        return _rejected_form(
            request,
            submitted_values,
            f"This grid specification could not be used: {subject}{reason}.",
            field,
        )
    except OutOfCitedBoundsError as exc:
        unit = bounds_for(exc.variable).unit
        return _rejected_form(
            request,
            submitted_values,
            f"{exc.variable} must fall within the cited measurement range "
            f"{exc.low}\u2013{exc.high} {unit}; the requested grid reaches outside it.",
            exc.variable,
        )

    result = _run_sweep_or_500(spec)
    return templates.TemplateResponse(
        request, "index.html", _form_context(values=submitted_values, result=result)
    )


@app.post("/runs", response_model=RunResult)
def create_run(spec: GridSpecification) -> RunResult:
    validate_within_cited_bounds(spec)
    return _run_sweep_or_500(spec)

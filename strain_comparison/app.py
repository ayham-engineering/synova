"""Strain comparison app.

Runnable with: uvicorn strain_comparison.app:app --reload
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, NamedTuple

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from strain_comparison.data import UnknownConditionError, compare
from strain_comparison.export import export_csv
from strain_comparison.gaps import compute_gaps
from strain_comparison.profiles import Profile, hints_for
import components
import mountpoint
from strain_comparison import lab_row
from strain_comparison.rendering import render_index_html, templates
from strain_comparison.schemas import (
    UNKNOWN_PROFILE_NOTICE,
    ComparisonRequest,
    ComparisonResult,
    Phenotype,
    ProcessInput,
    ProfileInput,
)
from strain_comparison.share import query_problem

app = FastAPI(title="Strain comparison")
mountpoint.install(app, templates)
components.install(templates)

# The pages load the shared stylesheet, fonts and page scripts from /static.
# The shell serves them at its own /static; mounting the same directory here
# (a filesystem path, not an import, so ADR-0005 is untouched) keeps this
# app's pages whole when it runs on its own.
app.mount(
    "/static",
    StaticFiles(directory=str(Path(__file__).resolve().parent.parent / "shell" / "static")),
    name="static",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/comparison", response_model=ComparisonResult)
def comparison(request: ComparisonRequest) -> ComparisonResult:
    try:
        result = compare(request.phenotype, request.condition_ids)
    except UnknownConditionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    result.gaps = compute_gaps(request)
    _apply_profile(result, request.profile)
    return result


def _apply_profile(result: ComparisonResult, profile: Profile) -> None:
    hints = hints_for(profile)
    result.profile = profile
    result.hints = {c.id: hints[c.id] for c in result.conditions if c.id in hints}


class _View(NamedTuple):
    """One request's inputs, read once and checked in one order for the
    page and the CSV alike."""

    phenotype: str | None
    conditions: list[str]
    process: ProcessInput
    profile: Profile
    error: str | None = None
    result: ComparisonResult | None = None
    notice: str | None = None
    lab: lab_row.LabRow | None = None



def _resolve(
    request: Request,
    phenotype: str | None,
    conditions: list[str],
    raw: dict[str, str | None],
    profile: str | None,
) -> _View:
    try:
        process: ProcessInput = ProcessInput.model_validate(raw)
        process_error = None
    except ValidationError as exc:
        # Unvalidated, only so the form echoes back what the user typed.
        process = ProcessInput.model_construct(None, **raw)
        process_error = _process_error(exc)
    # An unknown profile in a URL (for example one removed since the link
    # was shared) falls back to "none" with a notice; it is never an error.
    notice = None
    try:
        parsed_profile = ProfileInput.model_validate({"profile": (profile or "").strip() or Profile.none}).profile
    except ValidationError:
        parsed_profile = Profile.none
        notice = UNKNOWN_PROFILE_NOTICE.format(profile=(profile or "").strip()[:40])

    def answer(error: str | None = None, result: ComparisonResult | None = None) -> _View:
        return _View(phenotype, conditions, process, parsed_profile, error, result, notice, lab)

    lab: lab_row.LabRow | None = None
    try:
        lab = lab_row.parse(dict(request.query_params))
    except ValueError as exc:
        return answer(str(exc))
    # present=1 asks for presentation mode, a way of showing the page and not part of the view.
    view_items = [(name, value) for name, value in request.query_params.multi_items() if name != "present"]
    if problem := query_problem(view_items):
        return answer(problem)
    if not phenotype and not conditions and not process_error:
        return answer()
    if not phenotype:
        return answer("Choose a phenotype: there is no default.")
    try:
        parsed = Phenotype(phenotype)
    except ValueError:
        return answer(f"Unknown phenotype: {phenotype}")
    if not conditions:
        return answer("Choose at least one condition.")
    if process_error:
        return answer(process_error)
    try:
        result = compare(parsed, conditions)
    except UnknownConditionError as exc:
        return answer(str(exc))
    result.gaps = compute_gaps(process)
    _apply_profile(result, parsed_profile)
    return answer(result=result)


def _raw_process(
    sugar_type: str | None, sugar_g_per_l: str | None, process_temperature_c: str | None
) -> dict[str, str | None]:
    # An empty form field means "not given", not an invalid value.
    return {
        "sugar_type": (sugar_type or "").strip() or None,
        "sugar_g_per_l": (sugar_g_per_l or "").strip() or None,
        "process_temperature_c": (process_temperature_c or "").strip() or None,
    }


@app.get("/", response_class=HTMLResponse)
def index(
    request: Request,
    phenotype: str | None = None,
    condition: Annotated[list[str] | None, Query()] = None,
    sugar_type: str | None = None,
    sugar_g_per_l: str | None = None,
    process_temperature_c: str | None = None,
    profile: str | None = None,
) -> HTMLResponse:
    """The form, and - when it is submitted - the comparison below it."""
    view = _resolve(
        request,
        phenotype,
        condition or [],
        _raw_process(sugar_type, sugar_g_per_l, process_temperature_c),
        profile,
    )
    html = render_index_html(
        selected_phenotype=view.phenotype,
        selected_conditions=view.conditions,
        error=view.error,
        result=view.result,
        process=view.process,
        profile=view.profile,
        notice=view.notice,
        lab=view.lab,
    )
    return HTMLResponse(html, status_code=400 if view.error else 200)


@app.get("/comparison.csv")
def comparison_csv(
    request: Request,
    phenotype: str | None = None,
    condition: Annotated[list[str] | None, Query()] = None,
    sugar_type: str | None = None,
    sugar_g_per_l: str | None = None,
    process_temperature_c: str | None = None,
    profile: str | None = None,
) -> Response:
    """The same view as the page, as CSV with the caveats in header rows.
    Built for this request and sent; nothing is written to disk."""
    view = _resolve(
        request,
        phenotype,
        condition or [],
        _raw_process(sugar_type, sugar_g_per_l, process_temperature_c),
        profile,
    )
    if view.result is None:
        raise HTTPException(status_code=400, detail=view.error or "Choose a phenotype: there is no default.")
    return Response(
        export_csv(view.result),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="strain-comparison-{view.result.phenotype.value}.csv"'},
    )


PROCESS_FIELD_LABELS = {
    "sugar_type": "Sugar type",
    "sugar_g_per_l": "Sugar concentration (g/L)",
    "process_temperature_c": "Process temperature (°C)",
}


def _process_error(exc: ValidationError) -> str:
    """One readable line per problem with the process inputs."""
    messages = []
    for err in exc.errors():
        field = PROCESS_FIELD_LABELS.get(str(err["loc"][0]), "") if err["loc"] else ""
        msg = str(err["msg"]).removeprefix("Value error, ")
        messages.append(f"{field}: {msg}" if field else msg)
    return " ".join(messages)

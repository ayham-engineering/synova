"""Strain comparison app.

Runnable with: uvicorn strain_comparison.app:app --reload
"""

from __future__ import annotations

from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import ValidationError

from strain_comparison.data import UnknownConditionError, compare
from strain_comparison.gaps import compute_gaps
from strain_comparison.profiles import PROFILES, Profile, hints_for
from strain_comparison.rendering import render_index_html
from strain_comparison.schemas import (
    ComparisonRequest,
    ComparisonResult,
    Phenotype,
    ProcessInput,
    ProfileInput,
)

app = FastAPI(title="Strain comparison")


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
    result.profile_status = PROFILES[profile].status
    result.hints = {c.id: hints[c.id] for c in result.conditions if c.id in hints}


@app.get("/", response_class=HTMLResponse)
def index(
    phenotype: str | None = None,
    condition: Annotated[list[str] | None, Query()] = None,
    sugar_type: str | None = None,
    sugar_g_per_l: str | None = None,
    process_temperature_c: str | None = None,
    profile: str | None = None,
) -> HTMLResponse:
    """The form, and - when it is submitted - the comparison below it."""
    conditions = condition or []
    # An empty form field means "not given", not an invalid value.
    raw = {
        "sugar_type": (sugar_type or "").strip() or None,
        "sugar_g_per_l": (sugar_g_per_l or "").strip() or None,
        "process_temperature_c": (process_temperature_c or "").strip() or None,
    }
    try:
        process: ProcessInput = ProcessInput.model_validate(raw)
        process_error = None
    except ValidationError as exc:
        # Unvalidated, only so the form echoes back what the user typed.
        process = ProcessInput.model_construct(None, **raw)
        process_error = _process_error(exc)
    try:
        parsed_profile = ProfileInput.model_validate({"profile": (profile or "").strip() or Profile.none}).profile
        profile_error = None
    except ValidationError as exc:
        parsed_profile = Profile.none
        profile_error = _process_error(exc)
    if not phenotype and not conditions and not profile_error:
        return HTMLResponse(render_index_html(process=process, profile=parsed_profile))

    def reject(message: str) -> HTMLResponse:
        return HTMLResponse(
            render_index_html(
                selected_phenotype=phenotype,
                selected_conditions=conditions,
                error=message,
                process=process,
                profile=parsed_profile,
            ),
            status_code=400,
        )

    if profile_error:
        return reject(profile_error)
    if not phenotype:
        return reject("Choose a phenotype: there is no default.")
    try:
        parsed = Phenotype(phenotype)
    except ValueError:
        return reject(f"Unknown phenotype: {phenotype}")
    if not conditions:
        return reject("Choose at least one condition.")
    if process_error:
        return reject(process_error)
    try:
        result = compare(parsed, conditions)
    except UnknownConditionError as exc:
        return reject(str(exc))
    result.gaps = compute_gaps(process)
    _apply_profile(result, parsed_profile)
    return HTMLResponse(
        render_index_html(
            selected_phenotype=phenotype,
            selected_conditions=conditions,
            result=result,
            process=process,
            profile=parsed_profile,
        )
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

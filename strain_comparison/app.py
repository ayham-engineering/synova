"""Strain comparison app.

Runnable with: uvicorn strain_comparison.app:app --reload
"""

from __future__ import annotations

from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse

from strain_comparison.data import UnknownConditionError, compare
from strain_comparison.rendering import render_index_html
from strain_comparison.schemas import ComparisonRequest, ComparisonResult, Phenotype

app = FastAPI(title="Strain comparison")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/comparison", response_model=ComparisonResult)
def comparison(request: ComparisonRequest) -> ComparisonResult:
    try:
        return compare(request.phenotype, request.condition_ids)
    except UnknownConditionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/", response_class=HTMLResponse)
def index(
    phenotype: str | None = None,
    condition: Annotated[list[str] | None, Query()] = None,
) -> HTMLResponse:
    """The form, and - when it is submitted - the comparison below it."""
    conditions = condition or []
    if not phenotype and not conditions:
        return HTMLResponse(render_index_html())

    def reject(message: str) -> HTMLResponse:
        return HTMLResponse(
            render_index_html(
                selected_phenotype=phenotype, selected_conditions=conditions, error=message
            ),
            status_code=400,
        )

    if not phenotype:
        return reject("Choose a phenotype: there is no default.")
    try:
        parsed = Phenotype(phenotype)
    except ValueError:
        return reject(f"Unknown phenotype: {phenotype}")
    if not conditions:
        return reject("Choose at least one condition.")
    try:
        result = compare(parsed, conditions)
    except UnknownConditionError as exc:
        return reject(str(exc))
    return HTMLResponse(
        render_index_html(
            selected_phenotype=phenotype, selected_conditions=conditions, result=result
        )
    )

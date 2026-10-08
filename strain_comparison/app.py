"""Strain comparison app.

Runnable with: uvicorn strain_comparison.app:app --reload
"""

from __future__ import annotations

import math
from typing import Annotated, Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse

from strain_comparison.data import UnknownConditionError, compare
from strain_comparison.gaps import compute_gaps
from strain_comparison.rendering import render_index_html
from strain_comparison.schemas import ComparisonRequest, ComparisonResult, Phenotype, SugarType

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
    result.gaps = compute_gaps(
        request.sugar_type, request.sugar_g_per_l, request.process_temperature_c
    )
    return result


@app.get("/", response_class=HTMLResponse)
def index(
    phenotype: str | None = None,
    condition: Annotated[list[str] | None, Query()] = None,
    sugar_type: str | None = None,
    sugar_g_per_l: str | None = None,
    process_temperature_c: str | None = None,
) -> HTMLResponse:
    """The form, and - when it is submitted - the comparison below it."""
    conditions = condition or []
    sugar_type = sugar_type or None
    sugar_g_per_l = (sugar_g_per_l or "").strip() or None
    process_temperature_c = (process_temperature_c or "").strip() or None
    inputs: dict[str, Any] = {
        "selected_sugar_type": sugar_type,
        "selected_sugar_g_per_l": sugar_g_per_l,
        "selected_temperature": process_temperature_c,
    }
    if not phenotype and not conditions:
        return HTMLResponse(render_index_html(**inputs))

    def reject(message: str) -> HTMLResponse:
        return HTMLResponse(
            render_index_html(
                selected_phenotype=phenotype,
                selected_conditions=conditions,
                error=message,
                **inputs,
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
    sugar: SugarType | None = None
    conc: float | None = None
    temp: float | None = None
    try:
        if sugar_type:
            sugar = SugarType(sugar_type)
    except ValueError:
        return reject(f"Unknown sugar type: {sugar_type}")
    try:
        if sugar_g_per_l:
            conc = float(sugar_g_per_l)
        if process_temperature_c:
            temp = float(process_temperature_c)
    except ValueError:
        return reject("Concentration and temperature must be numbers.")
    if any(v is not None and not math.isfinite(v) for v in (conc, temp)):
        return reject("Concentration and temperature must be finite numbers.")
    if (sugar is None) != (conc is None):
        return reject("Give both a sugar type and a concentration, or neither.")
    if conc is not None and conc <= 0:
        return reject("Sugar concentration must be greater than 0 g/L.")
    try:
        result = compare(parsed, conditions)
    except UnknownConditionError as exc:
        return reject(str(exc))
    result.gaps = compute_gaps(sugar, conc, temp)
    return HTMLResponse(
        render_index_html(
            selected_phenotype=phenotype, selected_conditions=conditions, result=result, **inputs
        )
    )

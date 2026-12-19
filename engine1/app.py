"""Engine 1: the batch kinetics model.

Ported from synova-v7, the team's browser prototype. Copyright iGEM Team
Al-Nahrain-IRAQ 2026, licensed under Apache-2.0. The page predicts one batch
fermentation (biomass, sugar, ethanol and glycerol over time) under the
conditions the visitor sets, labels it predicted, and refuses an input the
model cannot run, with the reason beside the field. It never clips an input.

The retired engine that used to answer here is explained on the page, from
`retirement_findings.json`, which a test in tests/legacy re-derives from the
retired engine, so a number on the page cannot drift from the measurement it
reports.

Runnable on its own with: uvicorn engine1.app:app --reload
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import components
import mountpoint
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from jinja2 import StrictUndefined
from engine1 import example_cache, strain_view, view
from engine1 import strain_condition
from engine1.parameters import Refusal
from typography import typeset_keeping_identifiers

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
RECORDED_FINDING = HERE / "retirement_findings.json"
RECORDED_DATE_WASTE = HERE / "date_waste_consistency.json"
RECORDED_VALIDATION = HERE / "engine_validation.json"

app = FastAPI(title="Engine 1")

# The pages load the shared stylesheet, fonts and page scripts from /static.
# The shell serves them at its own /static; mounting the same directory here
# (a filesystem path, not an import, so ADR-0005 is untouched) keeps this
# app's page whole when it runs on its own.
app.mount("/static", StaticFiles(directory=str(REPO_ROOT / "shell" / "static")), name="static")
templates = Jinja2Templates(directory=[str(HERE / "templates"), str(REPO_ROOT / "templates")])
# A missing template variable is a bug in the caller: fail loudly rather
# than render an empty string (DESIGN.md section 1).
templates.env.undefined = StrictUndefined
templates.env.filters["typeset"] = typeset_keeping_identifiers
mountpoint.install(app, templates)
components.install(templates)


def retirement_findings() -> dict[str, Any]:
    """The retired engine's recorded shortfall, shaped for the page.

    Only runs that finished (sugar used up) are summarised, because a run
    that stalled with sugar left over would mix a second problem into the
    figures. Percentages are rounded to whole numbers for reading and yields
    to two decimals; the exact values stay in the recorded file.
    """
    recorded = json.loads(RECORDED_FINDING.read_text(encoding="utf-8"))
    finished = [run for run in recorded["runs"] if run["finished"]]
    accounted = [100.0 * run["sugar_mass_accounted_for"] for run in finished]
    yields = [run["ethanol_yield_g_per_g"] for run in finished]
    conditions = recorded["conditions"]
    return {
        "sugar": f"{conditions['initial_sugar_g_per_l']:g}",
        "yeast": f"{conditions['starting_yeast_g_per_l']:g}",
        "hours": f"{conditions['duration_hours']:g}",
        "t_low": f"{min(run['temperature_c'] for run in finished):g}",
        "t_high": f"{max(run['temperature_c'] for run in finished):g}",
        "accounted_low": f"{min(accounted):.0f}",
        "accounted_high": f"{max(accounted):.0f}",
        "unaccounted_low": f"{100.0 - max(accounted):.0f}",
        "unaccounted_high": f"{100.0 - min(accounted):.0f}",
        "yield_low": f"{min(yields):.2f}",
        "yield_high": f"{max(yields):.2f}",
        "cited_yield": f"{recorded['cited_ethanol_yield_g_per_g']:.2f}",
        "chemical_maximum": f"{recorded['chemical_maximum_ethanol_yield_g_per_g']:.2f}",
        "computed_on": recorded["computed_on"],
    }


def date_waste_check() -> dict[str, Any]:
    """The recorded result of the date-waste consistency check, shaped for the page.

    The file is written from the pre-registered sweep in tests/engine1/test_date_waste_consistency.py,
    and a test there confirms the file still matches a fresh run, so the page cannot drift from it.
    """
    recorded = json.loads(RECORDED_DATE_WASTE.read_text(encoding="utf-8"))
    rows = []
    for harvest in recorded["harvests"]:
        top = harvest["top"]
        if harvest["flat"]:
            best = "none named: the ethanol hardly changes across the 40 conditions"
        elif len(top) == 1:
            best = f"{top[0]['temperature_c']:g} °C with {top[0]['inoculum_percent']}% inoculum"
        else:
            temperatures = sorted({t["temperature_c"] for t in top})
            percents = sorted({t["inoculum_percent"] for t in top})
            best = (
                f"{len(top)} conditions tied, at {', '.join(f'{t:g}' for t in temperatures)} °C and "
                f"{percents[0]} to {percents[-1]}% inoculum"
            )
        rows.append(
            {
                "hours": f"{harvest['hours']}",
                "best": best,
                "ethanol": f"{harvest['highest_ethanol_g_per_l']:.1f}",
                "verdict": "Passed" if harvest["passed"] else "Failed",
            }
        )
    conditions = recorded["conditions"]
    return {
        "rows": rows,
        "sugar": f"{conditions['sugar_g_per_l']:g}",
        "seed": f"{conditions['seed_culture_g_per_l']:g}",
        "passed": all(h["passed"] for h in recorded["harvests"]),
    }


def engine_validation() -> dict[str, Any]:
    """The recorded engine-validation result, shaped for the page (see tests/engine1/test_engine_validation.py)."""
    r = json.loads(RECORDED_VALIDATION.read_text(encoding="utf-8"))
    m, o, e, c, i = r["measured"], r["model"], r["errors"], r["checks"], r["inputs"]
    rows = [
        {
            "what": f"Ethanol made by {i['read_ethanol_at_h']:g} h (g/L)",
            "measured": f"{m['ethanol_made_g_per_l']:.1f}",
            "model": f"{o['ethanol_made_g_per_l']:.1f}",
            "error": f"{e['ethanol_percent']:+.0f}%".replace("-", "−"),
            "band": f"{o['ethanol_band'][0]:.1f} to {o['ethanol_band'][1]:.1f}",
            "passed": c["ethanol_within_10_percent"] and c["measured_ethanol_in_band"],
        },
        {
            "what": "Time until the sugar is used up (h)",
            "measured": f"{m['depletion_time_h']:.1f}",
            "model": f"{o['depletion_time_h']:.1f}",
            "error": f"{e['depletion_percent']:+.0f}%".replace("-", "−"),
            "band": f"{o['depletion_band'][0]:.1f} to {o['depletion_band'][1]:.1f}",
            "passed": c["depletion_within_20_percent"] and c["measured_depletion_in_band"],
        },
    ]
    return {
        "rows": rows,
        "passed": r["passed"],
        "read_at": f"{i['read_ethanol_at_h']:g}",
        "sugar": f"{i['initial_sugar_g_per_l']:.1f}",
        "yeast": f"{i['initial_biomass_g_per_l']:.3f}",
        "carry_over": f"{i['carry_over_ethanol_g_per_l']:.2f}",
        "model_ethanol": f"{o['ethanol_made_g_per_l']:.1f}",
        "measured_ethanol": f"{m['ethanol_made_g_per_l']:.1f}",
        "ethanol_share": f"{100 * o['ethanol_made_g_per_l'] / m['ethanol_made_g_per_l']:.0f}",
        "model_depletion": f"{o['depletion_time_h']:.0f}",
        "measured_depletion": f"{m['depletion_time_h']:.0f}",
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _page(
    request: Request,
    values: dict[str, str],
    *,
    outcome: view.Run | None = None,
    searched: view.OptimizerRun | None = None,
    refusal: Refusal | None = None,
    searching: bool = False,
    stored_example: dict[str, Any] | None = None,
    strain_outcome: strain_condition.StrainRun | None = None,
    strain_values: dict[str, str] | None = None,
    strain_open: bool = False,
    lab: dict[str, Any] | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    values = {**view.DEFAULT_VALUES, **values}
    # The fixed example arrives already run (engine1/example_cache.py); any other run is read from `outcome`.
    parameters = stored_example["parameters"] if stored_example is not None else view.parameter_rows(outcome)
    environment = view.environment_rows()
    context: dict[str, Any] = {
        "finding": retirement_findings(),
        "datewaste": date_waste_check(),
        "validation": engine_validation(),
        "form": view.form_view(values),
        "parameters": parameters,
        "records_summary": view.records_summary(parameters + environment),
        "environment": environment,
        "result": stored_example["result"] if stored_example is not None else (view.result_view(outcome) if outcome is not None else None),
        "choices": view.modelling_choices(),
        "searching": searching,
        "opt": view.optimizer_form(),
        "optimum": view.optimizer_view(searched) if searched is not None else None,
        "sc": strain_view.form_view(strain_values or {}),
        "sc_result": strain_view.result_view(strain_outcome) if strain_outcome is not None else None,
        "sc_open": strain_open,
        "lab": lab,
        "refusal": refusal,
        "refusal_field": refusal.field if refusal is not None else None,
    }
    return templates.TemplateResponse(request, "index.html", context, status_code=status_code)


@app.get("/", response_class=HTMLResponse)
def index(
    request: Request, lab_name: str | None = None, lab_ratios: str | None = None, lab_reference_ratios: str | None = None
) -> HTMLResponse:
    """The form with its starting values and no result. A lab strain handed over by Lab data (an explicit transfer carried in the
    address) adds a card to the strain section."""
    try:
        lab = strain_view.lab_view(lab_name, lab_ratios, lab_reference_ratios)
    except Refusal as refusal:
        return _page(request, dict(view.DEFAULT_VALUES), refusal=refusal, strain_open=True, status_code=400)
    if mountpoint.presenting() and lab is None:
        # Presentation mode opens with the starting values already run (30 °C, 100 g/L sugar,
        # 0.1 g/L yeast, 72 h), so a presenter types nothing. Same run as pressing the button.
        # The result is stored (it never changes), so nothing is computed here; without the file the model runs as before.
        stored_example = example_cache.load()
        if stored_example is not None:
            return _page(request, stored_example["values"], stored_example=stored_example)
        example_values = dict(view.DEFAULT_VALUES)
        example_outcome = view.run(example_values)
        return _page(request, example_values, outcome=example_outcome)
    return _page(request, dict(view.DEFAULT_VALUES), lab=lab, strain_open=lab is not None)


@app.post("/", response_class=HTMLResponse)
def simulate(
    request: Request,
    temperature_c: str = Form(""),
    initial_sugar_g_per_l: str = Form(""),
    inoculum_g_per_l: str = Form(""),
    duration_hours: str = Form(""),
    ethanol_yield_g_per_g: str = Form(""),
    death_rate_per_h: str = Form(""),
    b_temperature_c: str = Form(""),
    b_initial_sugar_g_per_l: str = Form(""),
    b_inoculum_g_per_l: str = Form(""),
    b_duration_hours: str = Form(""),
    seed: str = Form(""),
    draws: str = Form(""),
) -> HTMLResponse:
    """Run one batch. A refused input comes back as the form again, with the
    reason beside the field and the values as typed, and status 400."""
    values = {
        "temperature_c": temperature_c,
        "initial_sugar_g_per_l": initial_sugar_g_per_l,
        "inoculum_g_per_l": inoculum_g_per_l,
        "duration_hours": duration_hours,
        "ethanol_yield_g_per_g": ethanol_yield_g_per_g,
        "death_rate_per_h": death_rate_per_h,
        "b_temperature_c": b_temperature_c,
        "b_initial_sugar_g_per_l": b_initial_sugar_g_per_l,
        "b_inoculum_g_per_l": b_inoculum_g_per_l,
        "b_duration_hours": b_duration_hours,
        "seed": seed,
        "draws": draws,
    }
    try:
        outcome = view.run(values)
    except Refusal as refusal:
        return _page(request, values, refusal=refusal, status_code=400)
    return _page(request, values, outcome=outcome)


@app.post("/optimize", response_class=HTMLResponse)
def optimize(
    request: Request,
    opt_objective: str = Form(""),
    opt_temperature_low: str = Form(""),
    opt_temperature_high: str = Form(""),
    opt_sugar_low: str = Form(""),
    opt_sugar_high: str = Form(""),
    opt_inoculum_low: str = Form(""),
    opt_inoculum_high: str = Form(""),
    opt_duration_hours: str = Form(""),
    opt_max_residual: str = Form(""),
    opt_seed: str = Form(""),
    opt_draws: str = Form(""),
) -> HTMLResponse:
    """Search for the best conditions. A refused input comes back as the page with the reason beside
    the field and the values as typed, and status 400; the answer comes back on the same page."""
    values = {
        "opt_objective": opt_objective,
        "opt_temperature_low": opt_temperature_low,
        "opt_temperature_high": opt_temperature_high,
        "opt_sugar_low": opt_sugar_low,
        "opt_sugar_high": opt_sugar_high,
        "opt_inoculum_low": opt_inoculum_low,
        "opt_inoculum_high": opt_inoculum_high,
        "opt_duration_hours": opt_duration_hours,
        "opt_max_residual": opt_max_residual,
        "opt_seed": opt_seed,
        "opt_draws": opt_draws,
    }
    try:
        searched = view.run_optimizer(values)
    except Refusal as refusal:
        return _page(request, values, refusal=refusal, searching=True, status_code=400)
    return _page(request, values, searched=searched)


@app.post("/strain-condition", response_class=HTMLResponse)
def strain_condition_run(
    request: Request,
    sc_strain: str = Form(""),
    sc_condition: str = Form(""),
    sc_temperature_c: str = Form(""),
    sc_initial_sugar_g_per_l: str = Form(""),
    sc_inoculum_g_per_l: str = Form(""),
    sc_duration_hours: str = Form(""),
    sc_seed: str = Form(""),
    sc_draws: str = Form(""),
) -> HTMLResponse:
    """Simulate one Trivellin strain under one condition. A refused input comes back as the page with the reason
    beside the field and the values as typed, and status 400."""
    values = {
        "sc_strain": sc_strain,
        "sc_condition": sc_condition,
        "sc_temperature_c": sc_temperature_c,
        "sc_initial_sugar_g_per_l": sc_initial_sugar_g_per_l,
        "sc_inoculum_g_per_l": sc_inoculum_g_per_l,
        "sc_duration_hours": sc_duration_hours,
        "sc_seed": sc_seed,
        "sc_draws": sc_draws,
    }
    try:
        outcome = strain_view.run(values)
    except Refusal as refusal:
        return _page(request, dict(view.DEFAULT_VALUES), refusal=refusal, strain_values=values, strain_open=True, status_code=400)
    return _page(request, dict(view.DEFAULT_VALUES), strain_outcome=outcome, strain_values=values, strain_open=True)


@app.post("/strain-lab", response_class=HTMLResponse)
def strain_lab_run(
    request: Request,
    lab_name: str = Form(""),
    lab_ratios: str = Form(""),
    lab_reference_ratios: str = Form(""),
    sc_temperature_c: str = Form(""),
    sc_initial_sugar_g_per_l: str = Form(""),
    sc_inoculum_g_per_l: str = Form(""),
    sc_duration_hours: str = Form(""),
    sc_seed: str = Form(""),
    sc_draws: str = Form(""),
) -> HTMLResponse:
    """Simulate the lab strain handed over by Lab data, with the same refusals and the same bands as a Trivellin strain."""
    values = {
        "lab_name": lab_name, "lab_ratios": lab_ratios, "lab_reference_ratios": lab_reference_ratios,
        "sc_temperature_c": sc_temperature_c, "sc_initial_sugar_g_per_l": sc_initial_sugar_g_per_l,
        "sc_inoculum_g_per_l": sc_inoculum_g_per_l, "sc_duration_hours": sc_duration_hours, "sc_seed": sc_seed, "sc_draws": sc_draws,
    }
    try:
        lab = strain_view.lab_view(lab_name, lab_ratios, lab_reference_ratios)
        outcome = strain_view.run_lab(values)
    except Refusal as refusal:
        return _page(request, dict(view.DEFAULT_VALUES), refusal=refusal, strain_values=values, strain_open=True, status_code=400)
    return _page(request, dict(view.DEFAULT_VALUES), strain_outcome=outcome, strain_values=values, strain_open=True, lab=lab)

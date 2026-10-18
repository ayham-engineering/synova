"""Engine 1's holding page.

The engine that used to answer here was retired because it failed its check
against the only published date-waste study and did not account for all the
sugar it consumed (docs/ENGINEERING_v2.md, cycles 19, 20 and 22). Its
replacement is being ported from synova-v7, the team's browser prototype.
Until that lands, this app serves one page that says so and shows the
retired engine's recorded shortfall. It runs no model.

The figures on the page are read from `retirement_findings.json`, which a
test in tests/legacy re-derives from the retired engine, so a number on the
page cannot drift from the measurement it reports.

Runnable on its own with: uvicorn engine1.app:app --reload
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import mountpoint
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from jinja2 import StrictUndefined
from typography import typeset

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
RECORDED_FINDING = HERE / "retirement_findings.json"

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
templates.env.filters["typeset"] = typeset
mountpoint.install(app, templates)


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
        "yield_low": f"{min(yields):.2f}",
        "yield_high": f"{max(yields):.2f}",
        "cited_yield": f"{recorded['cited_ethanol_yield_g_per_g']:.2f}",
        "chemical_maximum": f"{recorded['chemical_maximum_ethanol_yield_g_per_g']:.2f}",
        "computed_on": recorded["computed_on"],
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def holding_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "index.html", {"finding": retirement_findings()})

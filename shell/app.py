"""The shell application.

Mounts both engines, Strain comparison and Lab data under one origin without absorbing their routes: each
keeps its own application object, its own exception handlers and its own
test seam (ADR-0005). A mount is composition, not fusion - no view shows
both engines' results together, and every result carries the evidence
label naming the kind of claim it makes.

Runnable with: uvicorn shell.app:app --reload
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from jinja2 import StrictUndefined
from starlette.exceptions import HTTPException as StarletteHTTPException

from engine1.app import app as engine1_app
from engine1.bridge import simulate_course
from engine2.app import app as engine2_app
from labdata.app import app as labdata_app
from shell.landing import strain_counts
from strain_comparison.app import app as strain_comparison_app
import components
import mountpoint
from typography import typeset

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent

app = FastAPI(title="Al-Nahrain-IRAQ 2026")
# The shell's own templates first, then the top-level `templates/` shared
# with Engine 1: a filesystem search path, not a Python import, so
# ADR-0005 (neither engine imports the shell) is untouched.
templates = Jinja2Templates(directory=[str(HERE / "templates"), str(REPO_ROOT / "templates")])
# A missing template variable is a bug in the caller: fail loudly rather
# than render an empty string (DESIGN.md section 1).
templates.env.undefined = StrictUndefined
templates.env.filters["typeset"] = typeset
components.install(templates)
# The shell's own pages are always the shell: nothing is mounted under them.
templates.env.globals.update(mount=lambda: "", in_shell=lambda: True, presenting=mountpoint.presenting)

# Presentation mode (present=1 in the address) for the shell's own pages; each app records it for its own.
app.add_middleware(mountpoint.PresentMiddleware)

app.mount("/static", StaticFiles(directory=str(HERE / "static")), name="static")
app.mount("/engine1", engine1_app)
app.mount("/engine2", engine2_app)
app.mount("/strain-comparison", strain_comparison_app)
# The explicit, labelled transfer (ADR-0011): Lab data imports no engine, so the shell hands it Engine 1's simulation.
labdata_app.state.simulate = simulate_course
app.mount("/lab-data", labdata_app)


@app.get("/", response_class=HTMLResponse)
def landing(request: Request) -> HTMLResponse:
    """Names both engines and teaches measured versus predicted before a
    visitor reaches either engine's results."""
    return templates.TemplateResponse(
        request,
        "landing.html",
        {"counts": strain_counts()},
    )


@app.exception_handler(StarletteHTTPException)
async def branded_error_page(request: Request, exc: StarletteHTTPException) -> HTMLResponse:
    """A mistyped address leaves the visitor inside the tool: a branded
    page carrying the same navigation as every other page, rather than a
    bare JSON detail. Engine routes are unaffected - a mounted app handles
    its own exceptions."""
    return templates.TemplateResponse(
        request,
        "error.html",
        {"status_code": exc.status_code, "detail": exc.detail},
        status_code=exc.status_code,
    )

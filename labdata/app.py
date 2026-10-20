"""Lab data app: a lab's own measurements, labelled as such, and never changing a prediction.

Written for this repository by iGEM Team Al-Nahrain-IRAQ 2026 (licensed under Apache-2.0). It is a separate mounted app (ADR-0011):
it imports no engine and no other app. The simulation a fermentation run is compared with arrives as a function the shell attaches
to `app.state.simulate` (shell/lab_bridge wiring in shell/app.py), an explicit and labelled transfer; run on its own, the app says
the simulation is not available.

Runnable on its own with: uvicorn labdata.app:app --reload
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import components
import mountpoint
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from jinja2 import StrictUndefined
from labdata import growth, presets, qpcr, runs
from urllib.parse import urlencode
from typography import typeset

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
MAX_UPLOAD_BYTES = 1_000_000

app = FastAPI(title="Lab data")
app.state.simulate = None  # the shell attaches Engine 1's simulation here
app.mount("/static", StaticFiles(directory=str(REPO_ROOT / "shell" / "static")), name="static")
templates = Jinja2Templates(directory=[str(HERE / "templates"), str(REPO_ROOT / "templates")])
templates.env.undefined = StrictUndefined
templates.env.filters["typeset"] = typeset
mountpoint.install(app, templates)
components.install(templates)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _fmt(value: float, places: int = 2) -> str:
    return f"{value:.{places}f}".replace("-", "−")


def _context(request: Request) -> dict[str, Any]:
    return {
        "condition_fields": runs.CONDITION_FIELDS,
        "method_fields": runs.METHOD_FIELDS,
        "columns": [(v, label, required) for v, label, required in runs.VARIABLES],
        "simulation_available": request.app.state.simulate is not None,
        "result": None,
        "problem": None,
        "growth": None,
        "growth_problem": None,
        "qpcr": None,
        "qpcr_problem": None,
        "qpcr_preset": None,
        "qpcr_form": {"reference_genes": "", "calibrator": "", "max_replicate_sd": "", "max_ct": "", "min_control_gap": ""},
        "meta_fields": growth.META_FIELDS,
        "trivellin": [(growth.PROTOCOL_LABELS[k], v) for k, v in growth.TRIVELLIN_PROTOCOL_WORDS.items()],
    }


def _page(request: Request, context: dict[str, Any], status_code: int = 200) -> HTMLResponse:
    return templates.TemplateResponse(request, "index.html", context, status_code=status_code)


@app.get("/", response_class=HTMLResponse)
def index(request: Request, preset: str | None = None) -> HTMLResponse:
    context = _context(request)
    if preset is not None:
        if preset not in presets.PRESET_NAMES:
            context["qpcr_problem"] = f"There is no preset called \"{preset}\". The preset is \"team\"; or enter your own genes."
            return _page(request, context, 400)
        context["qpcr_preset"] = _preset_view(preset)
    return _page(request, context)


@app.get("/fermentation-run-template.csv")
def template_download() -> Response:
    return Response(
        runs.template_text(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="fermentation-run-template.csv"'},
    )


def _shape(comparison: runs.Comparison) -> dict[str, Any]:
    tables = []
    for v in comparison.variables:
        tables.append({
            "key": v.variable,
            "label": v.label,
            "mean_absolute_error": _fmt(v.mean_absolute_error),
            "n": len(v.points),
            "ethanol_offset": _fmt(v.ethanol_offset) if v.ethanol_offset else "",
            "points": [
                {
                    "t": _fmt(p.time_h, 2),
                    "measured": _fmt(p.measured),
                    "model": _fmt(p.model),
                    "error": ("+" if p.error > 0 else "") + _fmt(p.error),
                    "relative": "not defined (measured is zero)" if p.relative_error is None else ("+" if p.relative_error > 0 else "") + _fmt(100 * p.relative_error, 0) + "%",
                }
                for p in v.points
            ],
        })
    run = comparison.run
    return {
        "tables": tables,
        "hours": _fmt(comparison.run_hours, 2),
        "conditions": [(label, _fmt(run.conditions[key]), unit) for key, label, unit, _ in runs.CONDITION_FIELDS if key in run.conditions],
        "methods": [(key, run.methods[key]) for key, _, _, _ in runs.METHOD_FIELDS],
        "offset": _fmt(comparison.ethanol_offset) if comparison.ethanol_offset else "",
    }


@app.post("/fermentation-run", response_class=HTMLResponse)
async def fermentation_run(request: Request, file: UploadFile = File(...)) -> HTMLResponse:
    """Compare an uploaded run with a simulation of its own conditions. No fitting: the simulation is called once."""
    context = _context(request)
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > 2 * MAX_UPLOAD_BYTES:
        context["problem"] = f"The upload is larger than {2 * MAX_UPLOAD_BYTES // 1_000_000} MB, which is more than a run needs. Remove unused rows or split the run."
        return _page(request, context, 413)
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        context["problem"] = f"The file is larger than {MAX_UPLOAD_BYTES // 1_000_000} MB, which is more than a run needs. Remove unused rows or split the run."
        return _page(request, context, 400)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        context["problem"] = "The file is not plain text in UTF-8. Save it as CSV (UTF-8) from your spreadsheet program and upload it again."
        return _page(request, context, 400)
    try:
        run = runs.parse(text)
    except runs.TemplateError as error:
        context["problem"] = str(error)
        return _page(request, context, 400)
    simulate = request.app.state.simulate
    if simulate is None:
        context["result"] = {"available": False}
        return _page(request, context)
    try:
        comparison = runs.compare(run, simulate)
    except Exception as error:  # the simulation refuses an input it cannot run, saying why in `reasons`
        reasons = getattr(error, "reasons", None)
        if not reasons:
            raise  # anything else is a bug and must not be hidden behind a friendly sentence
        context["problem"] = " ".join(reasons)
        return _page(request, context, 400)
    context["result"] = {"available": True, **_shape(comparison)}
    return _page(request, context)


@app.get("/growth-curves-template.csv")
def growth_template_download() -> Response:
    return Response(
        growth.template_text(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="growth-curves-template.csv"'},
    )


def _group_view(group: growth.GroupResult) -> dict[str, Any]:
    return {
        "n": group.n,
        "k": group.k_no_growth,
        "mean": "none grew" if group.mean_mu_max is None else _fmt(group.mean_mu_max, 4) + " 1/h",
        "wells": [
            {
                "well": w.well,
                "mu": "could not be fitted" if w.mu_max is None else ("no growth" if w.no_growth else _fmt(w.mu_max, 4)),
                "r2": "" if w.r_squared is None else _fmt(w.r_squared, 4),
                "note": w.refused,
            }
            for w in group.wells
        ],
    }


def _transfer_links(run: growth.GrowthRun, outcome: growth.RatioOutcome, differences: list[str], eligible: bool) -> dict[str, str]:
    """Explicit, labelled hand-overs to Engine 1 and to Strain comparison, as links the visitor chooses to follow.

    Lab data names no engine: the links are plain addresses of pages the shell serves, and they carry only the numbers shown above."""
    if outcome.ratio is None or outcome.reference.mean_mu_max in (None, 0):
        return {}
    reference_mean = outcome.reference.mean_mu_max
    assert reference_mean is not None
    links: dict[str, str] = {}
    lab_ratios = [0.0 if w.no_growth or w.mu_max is None else w.mu_max / reference_mean for w in outcome.lab.wells]
    ref_ratios = [w.mu_max / reference_mean for w in outcome.reference.grew if w.mu_max is not None]
    name = run.meta["strain"][:60]
    if eligible:
        links["engine1"] = "/engine1/?" + urlencode({
            "lab_name": name,
            "lab_ratios": ",".join(f"{r:.6f}" for r in lab_ratios),
            "lab_reference_ratios": ",".join(f"{r:.6f}" for r in ref_ratios),
        }) + "#lab-strain"
    links["strain_comparison"] = "/strain-comparison/?" + urlencode({
        "lab_name": name,
        "lab_ratio": f"{outcome.ratio:.6f}",
        "lab_reference": run.meta["reference_strain"][:60],
        "lab_n": str(outcome.lab.n),
        "lab_k": str(outcome.lab.k_no_growth),
        "lab_differs": "1" if differences else "0",
    }) + "#lab-row"
    return links


def _growth_shape(run: growth.GrowthRun, request: Request) -> dict[str, Any]:
    outcomes = growth.compute(run)
    differences = growth.protocol_differences(run.meta)
    eligible = growth.reference_is_cenpk(run.meta)
    first = outcomes[0]
    return {
        "meta": [(label, run.meta[key]) for key, label, _ in growth.META_FIELDS],
        "outcomes": [
            {"label": o.label, "lab": _group_view(o.lab), "reference": _group_view(o.reference),
             "ratio": None if o.ratio is None else _fmt(o.ratio, 3), "reason": o.reason}
            for o in outcomes
        ],
        "both": len(outcomes) == 2,
        "differences": differences,
        "eligible": eligible,
        "reference": run.meta["reference_strain"],
        "strain": run.meta["strain"],
        "in_shell": mountpoint.in_shell(),
        "links": _transfer_links(run, first, differences, eligible) if mountpoint.in_shell() else {},
        "has_ratio": first.ratio is not None,
    }


@app.post("/growth-curves", response_class=HTMLResponse)
async def growth_curves(request: Request, file: UploadFile = File(...)) -> HTMLResponse:
    """The growth ratio of an uploaded plate, by the Trivellin method, with the protocol check."""
    context = _context(request)
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > 2 * MAX_UPLOAD_BYTES:
        context["growth_problem"] = f"The upload is larger than {2 * MAX_UPLOAD_BYTES // 1_000_000} MB, which is more than a plate needs. Remove unused wells or readings."
        return _page(request, context, 413)
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        context["growth_problem"] = f"The file is larger than {MAX_UPLOAD_BYTES // 1_000_000} MB, which is more than a plate needs. Remove unused wells or readings."
        return _page(request, context, 400)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        context["growth_problem"] = "The file is not plain text in UTF-8. Save it as CSV (UTF-8) from your spreadsheet program and upload it again."
        return _page(request, context, 400)
    try:
        run = growth.parse(text)
    except growth.GrowthTemplateError as error:
        context["growth_problem"] = str(error)
        return _page(request, context, 400)
    context["growth"] = _growth_shape(run, request)
    return _page(request, context)


def _preset_view(name: str) -> dict[str, Any]:
    genes = presets.preset_genes(name)
    return {
        "name": name,
        "genes": [{"symbol": g, "systematic": sid, "role": role} for g, sid, role in genes],
        "references": ", ".join(presets.reference_symbols()),
    }


@app.get("/qpcr-template.csv")
def qpcr_template_download(preset: str | None = None) -> Response:
    if preset is not None and preset not in presets.PRESET_NAMES:
        return Response(f"There is no preset called \"{preset}\".", status_code=400, media_type="text/plain")
    genes = presets.preset_genes(preset) if preset else ()
    return Response(
        qpcr.template_text(genes),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="rt-qpcr-template.csv"'},
    )


def _optional_number(text: str, name: str) -> float | None:
    if not text.strip():
        return None
    try:
        value = float(text)
    except ValueError:
        value = float("nan")
    if not (value == value) or value <= 0 or value == float("inf"):
        raise qpcr.QpcrError(f"The {name} must be a number above zero, but it reads \"{text}\". Enter a number, or leave the box empty to keep that check off.")
    return value


def _fold_text(value: float | None) -> str:
    return "not computed" if value is None else f"{value:.3g}"


def _qpcr_shape(run: qpcr.Run, analysis: qpcr.Analysis, request: Request) -> dict[str, Any]:
    settings = analysis.settings
    refs = list(settings.reference_genes)
    folds = []
    for f in analysis.folds:
        folds.append({
            "gene": f.gene, "sample": f.sample, "ddct": _fold_text(f.ddct), "pfaffl": _fold_text(f.pfaffl), "pfaffl_reason": f.pfaffl_reason,
            "normalised": _fold_text(f.normalised), "normalised_reason": f.normalised_reason,
        })
    cells = [
        {"sample": s, "gene": g, "mean": f"{c.mean:.2f}", "n": c.n, "sd": "one replicate" if c.sd is None else f"{c.sd:.2f}", "cv": "one replicate" if c.cv_percent is None else f"{c.cv_percent:.2f}%"}
        for (s, g), c in sorted(analysis.cells.items())
    ]
    controls = [
        {"gene": g, "kind": "no-RT" if k == "no_rt" else "no-template", "sample": s, "result": "; ".join("no signal" if c is None else f"Ct {c:.2f}" for c in cts)}
        for g, k, s, cts in analysis.controls
    ]
    links: dict[str, str] = {}
    if mountpoint.in_shell():
        ids = run.systematic_ids
        for sample in sorted({f.sample for f in analysis.folds}):
            pairs = []
            for f in analysis.folds:
                if f.sample != sample or f.gene not in ids:
                    continue
                value, method = (f.normalised, "normalised") if f.normalised is not None else (f.ddct, "ddct")
                if value is not None:
                    pairs.append((f.gene, ids[f.gene], value, method))
            if pairs and len({m for *_, m in pairs}) == 1:
                query = [("gene", f"{sid}:{value:.6g}") for _, sid, value, _ in pairs] + [("method", pairs[0][3]), ("sample", sample), ("calibrator", settings.calibrator)]
                links[sample] = "/engine2/lab-genes?" + urlencode(query)
    return {
        "reference_genes": ", ".join(refs),
        "calibrator": settings.calibrator,
        "folds": folds,
        "cells": cells,
        "controls": controls,
        "flags": [{"kind": f.kind, "where": f.where, "message": f.message} for f in analysis.flags],
        "off": analysis.off,
        "assumed": analysis.assumed_efficiency,
        "stability": [{"gene": g, "m": f"{analysis.stability[g]:.3f}", "rank": i + 1} for i, g in enumerate(analysis.stability_order)] if analysis.stability else [],
        "stability_reason": analysis.stability_reason,
        "v": [{"n": n, "v": f"{v:.3f}"} for n, v in analysis.v_values.items()],
        "efficiencies": [{"gene": g, "value": f"{e:g}", "origin": "your setting (a line in your file)"} for g, e in sorted(run.efficiencies.items())]
        + [{"gene": g, "value": "2", "origin": "assumed doubling: you gave none"} for g in sorted(analysis.assumed_efficiency)],
        "links": links,
        "in_shell": mountpoint.in_shell(),
        "no_ids": not run.systematic_ids,
        "has_folds": bool(folds),
    }


@app.post("/qpcr", response_class=HTMLResponse)
async def qpcr_run(
    request: Request,
    file: UploadFile = File(...),
    reference_genes: str = Form(""),
    calibrator: str = Form(""),
    max_replicate_sd: str = Form(""),
    max_ct: str = Form(""),
    min_control_gap: str = Form(""),
) -> HTMLResponse:
    """Fold changes from raw Ct values by the published methods, with the quality checks. Nothing changes a prediction."""
    context = _context(request)
    context["qpcr_form"] = {"reference_genes": reference_genes, "calibrator": calibrator, "max_replicate_sd": max_replicate_sd, "max_ct": max_ct, "min_control_gap": min_control_gap}
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > 2 * MAX_UPLOAD_BYTES:
        context["qpcr_problem"] = f"The upload is larger than {2 * MAX_UPLOAD_BYTES // 1_000_000} MB, which is more than an RT-qPCR run needs. Split the experiment into several files."
        return _page(request, context, 413)
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        context["qpcr_problem"] = f"The file is larger than {MAX_UPLOAD_BYTES // 1_000_000} MB, which is more than an RT-qPCR run needs. Split the experiment into several files."
        return _page(request, context, 400)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        context["qpcr_problem"] = "The file is not plain text in UTF-8. Save it as CSV (UTF-8) from your spreadsheet program and upload it again."
        return _page(request, context, 400)
    try:
        run = qpcr.parse(text)
        settings = qpcr.Settings(
            tuple(g.strip() for g in re.split(r"[,;\s]+", reference_genes) if g.strip()),
            calibrator.strip(),
            _optional_number(max_replicate_sd, "limit on replicate spread"),
            _optional_number(max_ct, "limit on the Ct"),
            _optional_number(min_control_gap, "limit on the gap to a control"),
        )
        analysis = qpcr.analyse(run, settings)
    except qpcr.QpcrError as error:
        context["qpcr_problem"] = str(error)
        return _page(request, context, 400)
    context["qpcr"] = _qpcr_shape(run, analysis, request)
    return _page(request, context)

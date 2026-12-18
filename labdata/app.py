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
from labdata.sequence import check as seq_check
from labdata.sequence import offtarget, reference as seq_reference
from labdata.sequence.fasta import IUPAC
from functools import lru_cache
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
        "seq": None,
        "seq_problem": None,
        "seq_unavailable": None,
        "seq_form": {"genes": "", "primers": "", "max_mismatches": ""},
        "reference_status": _reference_status(),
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


# ------------------------------------------------------------------ primers and sequences

PRIMER_MIN, PRIMER_MAX = 10, 60  # software limits on what the scan accepts, not biological claims
MAX_MISMATCHES_ALLOWED = 6
MAX_PRIMERS = 60


@lru_cache(maxsize=2)
def _load_reference_cached(path: str, mtime: float) -> tuple[seq_reference.CdsRecord, ...]:
    return tuple(seq_reference.load_reference(Path(path)))


@lru_cache(maxsize=2)
def _corpus(path: str, mtime: float) -> offtarget.Corpus:
    return offtarget.Corpus(list(_load_reference_cached(path, mtime)))


def _reference() -> tuple[str, float]:
    path = seq_reference.reference_path()
    if not path.is_file():
        raise seq_reference.ReferenceMissing(f"The Ensembl reference sequences are not installed (looked for {path}). {seq_reference.INSTALL_HINT}")
    return str(path), path.stat().st_mtime


def _reference_status() -> dict[str, Any]:
    try:
        path, mtime = _reference()
        records = _load_reference_cached(path, mtime)
    except seq_reference.ReferenceMissing as error:
        return {"installed": False, "message": str(error)}
    except seq_reference.ReferenceCorrupt as error:
        return {"installed": False, "message": str(error)}
    return {"installed": True, "count": len(records), "release": seq_reference.RELEASE, "assembly": seq_reference.ASSEMBLY, "sha": seq_reference.SHA256[:12], "path": path}


def _resolve_gene(name: str, records: tuple[seq_reference.CdsRecord, ...]) -> seq_reference.CdsRecord:
    wanted = name.strip().upper()
    for r in records:
        if r.systematic.upper() == wanted or (r.symbol and r.symbol.upper() == wanted):
            return r
    raise qpcr.QpcrError(f"The gene \"{name}\" is not in the Ensembl reference. Check its spelling; use its common name (for example ADH1) or its systematic name (for example YOL086C).")


def _parse_primers(text: str) -> list[tuple[str, str, str]]:
    rows = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip() or line.strip().startswith("#"):
            continue
        parts = [p.strip() for p in re.split(r"[,\t;]", line)]
        if number == 1 and parts[0].lower() == "gene":
            continue
        if len(parts) != 3:
            raise qpcr.QpcrError(f"Primer line {number} has {len(parts)} parts but needs three: gene, forward primer, reverse primer, separated by commas. Fix it, or delete the line.")
        gene, forward, reverse = parts[0], parts[1].upper().replace("U", "T"), parts[2].upper().replace("U", "T")
        for label, seq in (("forward", forward), ("reverse", reverse)):
            if not PRIMER_MIN <= len(seq) <= PRIMER_MAX or any(c not in IUPAC for c in seq):
                raise qpcr.QpcrError(f"The {label} primer on line {number} ({gene}) must be {PRIMER_MIN} to {PRIMER_MAX} letters from A, C, G, T or the standard ambiguity codes (W, R and so on), but it reads \"{seq[:70]}\". Correct it.")
        rows.append((gene, forward, reverse))
    if len(rows) > MAX_PRIMERS:
        raise qpcr.QpcrError(f"There are more than {MAX_PRIMERS} primer pairs. Split them into several checks.")
    return rows


def _verdict_words(verdict: str) -> str:
    return {
        "ok": "binds with no mismatch",
        "mismatch_3prime": "binds, with a mismatch near its 3′ end that may stop extension",
        "mismatch": "binds, with a mismatch away from its 3′ end",
        "site_disrupted": "its binding site is missing in the isolate",
        "site_not_in_region": "its site is not in the coding sequence",
        "site_ambiguous": "it binds more than one place in the gene",
    }.get(verdict, verdict)


WARNING_WORDS = {
    "likely_loss_of_function": "The protein is likely not functional: the change adds an early stop, shifts the reading frame (the way the letters are grouped in threes), or removes the start or the stop codon.",
    "protein_changed": "The protein sequence differs from the reference.",
    "primer_3prime_mismatch": "A primer has a mismatch within five bases of its 3′ end, or its site is missing, so it may not work on this isolate.",
    "primer_mismatch": "A primer has a mismatch away from its 3′ end; it will probably still work.",
    "primer_site_missing": "A primer site is not found in the coding sequence, or is found twice.",
    "low_identity": "The isolate sequence is under 90% identical to the reference gene over the part supplied; check it is the right gene.",
    "band_limited": "The alignment could not be widened enough to be sure of the best match.",
    "length_differs": "The isolate gene has a different length from the reference.",
    "partial_sequence": "Only part of the gene was supplied, so no protein claim is made.",
    "orf_not_found": "A stretch of your assembly matched the gene, but no reading frame could be read from it.",
}


def _seq_shape(
    records: tuple[seq_reference.CdsRecord, ...], genes: list[seq_reference.CdsRecord], primer_rows: list[tuple[str, str, str]],
    max_mismatches: int, corpus: offtarget.Corpus, isolate_text: str | None,
) -> dict[str, Any]:
    primers_out = []
    for gene_name, forward, reverse in primer_rows:
        target = _resolve_gene(gene_name, records)
        for direction, primer in (("forward", forward), ("reverse", reverse)):
            scan = corpus.scan(primer, max_mismatches)
            expected = "same" if direction == "forward" else "opposite"
            on_target = [h for h in scan.hits if h.systematic == target.systematic and h.orientation == expected]
            other = [h for h in scan.hits if not (h.systematic == target.systematic and h.orientation == expected)]
            best = on_target[0] if on_target else None
            primers_out.append({
                "gene": target.name, "systematic": target.systematic, "direction": direction, "primer": primer,
                "target": (
                    "no site within the mismatch limit" if best is None
                    else ("binds with no mismatch" if best.mismatches == 0 else f"binds with {best.mismatches} mismatch{'es' if best.mismatches != 1 else ''}")
                    + (f", of which {sum(1 for d in best.from_three_prime if d <= 5)} within five bases of the 3′ end" if best.mismatches and best.critical_3prime else "")
                    + f", starting at base {best.site_start} of the coding sequence"
                ),
                "target_ok": best is not None and best.mismatches == 0,
                "off_target_count": len(other),
                "off_target_critical": sum(1 for h in other if h.critical_3prime),
                "hits": [
                    {"gene": h.symbol or h.systematic, "systematic": h.systematic, "where": f"base {h.site_start}, {'same' if h.orientation == 'same' else 'opposite'} strand reading",
                     "mismatches": h.mismatches, "three": ", ".join(str(d) for d in h.from_three_prime) or "none", "critical": h.critical_3prime}
                    for h in other[:10]
                ],
                "truncated": scan.truncated,
            })
    isolate = None
    if isolate_text is not None:
        ref_genes = [seq_check.ReferenceGene(g.symbol or g.systematic, g.systematic, g.cds, g.intronless) for g in genes]
        ref_primers = []
        for gene_name, forward, reverse in primer_rows:
            t = _resolve_gene(gene_name, records)
            ref_primers.append(seq_check.ReferencePrimer(t.symbol or t.systematic, forward, reverse))
        result = seq_check.check_isolate(isolate_text, ref_genes, ref_primers)
        reports = []
        for r in sorted(result.reports, key=lambda x: x.gene):
            reports.append({
                "gene": r.gene, "systematic": r.systematic, "matched_by": {"header": "its name in the FASTA header", "sequence_similarity": "its sequence", "assembly_search": "a search of your assembly"}[r.matched_by],
                "record": r.source_record, "identity": f"{100 * r.identity:.1f}%", "coverage": f"{100 * r.coverage:.0f}%",
                "variants": [{"kind": v.kind, "pos": v.ref_pos, "ref": v.ref or "—", "alt": v.alt or "—"} for v in r.variants],
                "consequence": None if r.consequence is None else {
                    "kind": r.consequence.kind.replace("_", " "),
                    "changes": ", ".join(f"{c.from_}{c.pos}{c.to}" for c in r.consequence.changes) or "none listed",
                    "mw": f"{r.consequence.molecular_weight_da / 1000:.1f} kDa",
                },
                "primers": [{"direction": c.direction, "words": _verdict_words(c.verdict), "mismatches": ", ".join(f"base {m.primer_pos} ({m.from_three_prime} from the 3′ end)" for m in c.mismatches) or "none"} for c in r.primers],
                "warnings": [WARNING_WORDS.get(w, w) for w in r.warnings],
            })
        isolate = {
            "reports": reports,
            "missing": result.missing,
            "unmatched": [{"id": i, "length": n, "reason": "not a nucleotide sequence" if why == "not_nucleotide" else "no gene of your list was found in it"} for i, n, why in result.unmatched],
            "ghosts": [{"gene": g, "better": b} for g, b in result.paralogue_ghosts],
            "assembly": result.used_assembly_search,
        }
    return {"primers": primers_out, "max_mismatches": max_mismatches, "isolate": isolate, "genes": [g.name for g in genes]}


@app.post("/sequences", response_class=HTMLResponse)
async def sequences(
    request: Request,
    genes: str = Form(""),
    primers: str = Form(""),
    max_mismatches: str = Form(""),
    file: UploadFile | None = File(None),
) -> HTMLResponse:
    """Check primers against their target and against every coding sequence in the reference, and, if a FASTA is given, an isolate's genes."""
    context = _context(request)
    context["seq_form"] = {"genes": genes, "primers": primers, "max_mismatches": max_mismatches}
    reference_problem: str | None = None
    records: tuple[seq_reference.CdsRecord, ...] = ()
    corpus: offtarget.Corpus | None = None
    try:
        path, mtime = _reference()
        records = _load_reference_cached(path, mtime)
        corpus = _corpus(path, mtime)
    except (seq_reference.ReferenceMissing, seq_reference.ReferenceCorrupt) as error:
        # Without the reference genome nothing can be compared with it, but the
        # primer list and the mismatch limit can still be read, so a mistake in
        # them is still reported rather than hidden behind the missing file.
        # `seq_unavailable` then says which checks were not done and carries the
        # loader's own message, which names `make reference`.
        reference_problem = str(error)
    isolate_text: str | None = None
    try:
        primer_rows = _parse_primers(primers)
        try:
            limit = int(max_mismatches)
        except ValueError:
            limit = -1
        if not 0 <= limit <= MAX_MISMATCHES_ALLOWED:
            raise qpcr.QpcrError(f"The most mismatches to look for must be a whole number from 0 to {MAX_MISMATCHES_ALLOWED}, but it reads \"{max_mismatches}\". Enter a number such as 3; there is no built-in value, because the right limit depends on your reaction.")
        if reference_problem is not None:
            if not primer_rows:
                raise qpcr.QpcrError("Give at least one primer pair, one per line: gene, forward primer, reverse primer.")
            context["seq_unavailable"] = {
                "primers_read": 2 * len(primer_rows),
                "pairs": [{"gene": gene, "forward": forward, "reverse": reverse} for gene, forward, reverse in primer_rows],
                "message": reference_problem,
            }
            return _page(request, context)
        names = [g.strip() for g in re.split(r"[,;\s]+", genes) if g.strip()] or [p[0] for p in primer_rows]
        if not names:
            raise qpcr.QpcrError("Give at least one gene (in the gene list or in the primer list). Enter a common name such as ADH1 or a systematic name such as YOL086C.")
        assert corpus is not None  # set above whenever the reference is available
        gene_records = [_resolve_gene(n, records) for n in names]
        if file is not None and file.filename:
            raw = await file.read(MAX_UPLOAD_BYTES * 20 + 1)
            if len(raw) > MAX_UPLOAD_BYTES * 20:
                raise qpcr.QpcrError(f"The isolate file is larger than {MAX_UPLOAD_BYTES * 20 // 1_000_000} MB. Split the assembly, or upload only the genes you need.")
            try:
                isolate_text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                raise qpcr.QpcrError("The isolate file is not plain text in UTF-8. Save it as FASTA (UTF-8) and upload it again.") from None
        context["seq"] = _seq_shape(records, gene_records, primer_rows, limit, corpus, isolate_text)
    except qpcr.QpcrError as error:
        context["seq_problem"] = str(error)
        return _page(request, context, 400)
    return _page(request, context)

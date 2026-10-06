"""Renders Strain comparison pages through the shared layout."""

from __future__ import annotations

from pathlib import Path

from fastapi.templating import Jinja2Templates
from jinja2 import StrictUndefined
from markupsafe import Markup, escape

from strain_comparison.data import all_conditions
from strain_comparison.schemas import (
    DATASET_LIMITS,
    DOI,
    DOI_URL,
    EVIDENCE_LABEL,
    PHENOTYPE_LABELS,
    WEAK_SD_NOTE,
    Cell,
    ComparisonResult,
    Phenotype,
)

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent

templates = Jinja2Templates(directory=[str(HERE / "templates"), str(REPO_ROOT / "templates")])
templates.env.undefined = StrictUndefined

DIRECTION_ARROWS = {"lower_better": "↓ better", "higher_better": "↑ better"}


def condition_label(chemical: str, concentration: float, dose: str) -> str:
    """The upstream concentration always travels with the derived dose
    label (docs/DATA.md): "HMF 6 g/L (high)", never "high" alone."""
    return f"{chemical} {concentration:g} g/L ({dose})"


def _flag(label: str, title: str | None = None) -> Markup:
    tooltip = Markup(' title="{}"').format(title) if title else Markup("")
    return Markup(
        '<span class="status-label status-flagged"{}>'
        '<span class="status-mark" aria-hidden="true"></span>{}</span>'
    ).format(tooltip, label)


def render_cell(cell: Cell) -> Markup:
    if cell.status == "no_growth":
        return Markup('<span class="cell-no-growth">no growth</span>')
    if cell.status == "no_data":
        return Markup('<span class="cell-no-data">no data</span>')
    assert cell.mean is not None
    if cell.sd is None:
        text = Markup("{:.4g}").format(cell.mean)
    elif "weak_sd" in cell.flags:
        text = Markup('{:.4g} ± <span class="weak-sd" title="{}">{:.2g}</span>').format(
            cell.mean, WEAK_SD_NOTE, cell.sd
        )
    else:
        text = Markup("{:.4g} ± {:.2g}").format(cell.mean, cell.sd)
    out = Markup("{} <span class=\"cell-n\">n = {}</span>").format(text, cell.n)
    if "single_replicate" in cell.flags:
        out += Markup(" ") + _flag("n = 1: no SD")
    if "some_no_growth" in cell.flags:
        out += Markup(" ") + _flag(f"{cell.n_no_growth} replicate(s) no growth")
    return out


def _page(request_ctx: dict) -> str:
    context = {
        "evidence_label": EVIDENCE_LABEL,
        "doi": DOI,
        "doi_url": DOI_URL,
        "dataset_limits": DATASET_LIMITS,
        "phenotypes": [(p.value, PHENOTYPE_LABELS[p]) for p in Phenotype],
        "chemicals": _grouped_conditions(),
        "selected_phenotype": None,
        "selected_conditions": [],
        "error": None,
        "result": None,
        **request_ctx,
    }
    return templates.get_template("index.html").render(context)


def _grouped_conditions() -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for c in all_conditions():
        groups.setdefault(c.chemical, []).append(
            {
                "id": c.id,
                "label": condition_label(c.chemical, c.concentration_g_per_l, c.dose),
            }
        )
    return [{"chemical": chem, "conditions": items} for chem, items in groups.items()]


def render_index_html(
    *,
    selected_phenotype: str | None = None,
    selected_conditions: list[str] | None = None,
    error: str | None = None,
    result: ComparisonResult | None = None,
) -> str:
    ctx: dict = {
        "selected_phenotype": selected_phenotype,
        "selected_conditions": selected_conditions or [],
        "error": error,
    }
    if result is not None:
        columns = [
            {
                "id": c.id,
                "label": condition_label(c.chemical, c.concentration_g_per_l, c.dose),
            }
            for c in result.conditions
        ]
        ctx["result"] = {
            "phenotype_label": PHENOTYPE_LABELS[result.phenotype],
            "direction": DIRECTION_ARROWS[result.direction],
            "sorted_by_label": next(
                (col["label"] for col in columns if col["id"] == result.sorted_by), None
            ),
            "columns": columns,
            "rows": [
                {
                    "strain": escape(r.strain),
                    "category": r.strain_category,
                    "cells": [render_cell(r.cells[col["id"]]) for col in columns],
                }
                for r in result.strains
            ],
        }
    return _page(ctx)

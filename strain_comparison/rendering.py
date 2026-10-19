"""Renders Strain comparison pages through the shared layout.

Every column and row is built here; the template only lays them out
through the shared results table.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi.templating import Jinja2Templates
from jinja2 import StrictUndefined
from markupsafe import Markup

import pandas as pd

from strain_comparison.data import TABLE_PATH, all_conditions
from strain_comparison.gaps import SCREEN_NOTE
from strain_comparison.heatmap import heatmap_data
from strain_comparison.profiles import PROFILES, Profile, hint_label, hint_summary, hints_for, notes_for
from strain_comparison.schemas import (
    DATASET_LIMITS,
    DOI,
    DOI_URL,
    EVIDENCE_LABEL,
    FUTURE_WORK,
    LAG_GREW_ONLY_NOTE,
    NO_DATA_LABELS,
    NO_GROWTH_LABELS,
    NO_RESULT_LABEL,
    PHENOTYPE_LABELS,
    ROBUSTNESS_DIRECTION,
    REPLICATES_LABEL,
    ROBUSTNESS_PAPER_NOTE,
    SINGLE_REPLICATE_LABEL,
    SORT_NOTE,
    WEAK_SD_NOTE,
    Cell,
    CellFlag,
    CellStatus,
    ComparisonResult,
    Direction,
    Phenotype,
    ProcessInput,
    RobustnessEntry,
    SugarType,
    format_number,
)
from strain_comparison.share import view_query

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent

templates = Jinja2Templates(directory=[str(HERE / "templates"), str(REPO_ROOT / "templates")])
templates.env.undefined = StrictUndefined

DIRECTION_ARROWS = {Direction.LOWER_BETTER: "↓ better", Direction.HIGHER_BETTER: "↑ better"}

AVG_RANK_COLUMN_LABEL = "Average rank"
STATUS_COLUMN_LABEL = "Status"
AVG_RANK_LABEL = "avg rank ({k} of {n}): {avg:.2f}"
PARTIAL_STATUS_LABEL = "{k} of {n} conditions"


def _flag(label: str) -> Markup:
    """An ochre status, through the shared table's own status markup."""
    macro = templates.env.get_template("_results_table.html").module.status_label  # type: ignore[attr-defined]
    return Markup(macro({"label": label, "kind": "flagged"}))


def render_cell(cell: Cell, phenotype: Phenotype, *, sorted_on: bool = False) -> Markup:
    if cell.status is CellStatus.NO_GROWTH:
        return Markup('<span class="cell-no-growth">{}</span>').format(NO_GROWTH_LABELS[sorted_on])
    if cell.status is CellStatus.NO_DATA:
        return Markup('<span class="cell-no-data">{}</span>').format(NO_DATA_LABELS[sorted_on])
    assert cell.mean is not None
    mean = Markup("{:.4g}").format(cell.mean)
    if phenotype is Phenotype.lag:
        mean = Markup('<span class="cell-mean" title="{}">{}</span>').format(LAG_GREW_ONLY_NOTE, mean)
    if cell.sd is None:
        text = mean
    elif CellFlag.WEAK_SD in cell.flags:
        text = Markup('{} ± <span class="weak-sd" title="{}">{:.2g}</span>').format(
            mean, WEAK_SD_NOTE, cell.sd
        )
    else:
        text = Markup("{} ± {:.2g}").format(mean, cell.sd)
    out = Markup('{} <span class="cell-n">n = {}</span>').format(text, cell.n)
    if CellFlag.SINGLE_REPLICATE in cell.flags:
        out += Markup(" ") + _flag(SINGLE_REPLICATE_LABEL)
    if CellFlag.SOME_NO_GROWTH in cell.flags:
        out += Markup(" ") + _flag(f"{cell.n_no_growth} replicate(s) no growth")
    return out


def render_robustness(entry: RobustnessEntry, yp_ethanol_note: str | None) -> Markup:
    if entry.r is None:
        out = Markup('<span class="cell-undefined">{}</span>').format(entry.undefined_text)
    else:
        out = Markup("{:.3f}").format(entry.r)
        if entry.k < entry.n_replicates:
            out += Markup(' <span class="cell-n">{}</span>').format(
                REPLICATES_LABEL.format(k=entry.k, n=entry.n_replicates)
            )
    if yp_ethanol_note:
        out += Markup('<br><small class="cell-note">{}</small>').format(yp_ethanol_note)
    return out


def _grouped_conditions(profile: Profile) -> list[dict[str, Any]]:
    """Every condition, each with its profile hint if it has one."""
    hints = hints_for(profile)
    groups: dict[str, list[dict[str, Any]]] = {}
    for c in all_conditions():
        groups.setdefault(c.chemical, []).append(
            {
                "id": c.id,
                "label": c.condition_label,
                "hint": hints.get(c.id),
                "hint_label": hint_label(hints[c.id]) if c.id in hints else None,
            }
        )
    return [{"chemical": chem, "conditions": items} for chem, items in groups.items()]


def _profile_data() -> dict[str, Any]:
    """Every profile's hints, notes and wording, for the page's script to swap
    in when the profile changes. The server-rendered page carries the same
    text for the profile in the URL, so it works without the script."""
    return {
        p.value: {
            "status": PROFILES[p].status,
            "summary": hint_summary(p, live=True),
            "notes": [n.model_dump() for n in notes_for(p)],
            "hints": {
                cid: {"hint": h.hint, "rationale": h.rationale, "label": hint_label(h)}
                for cid, h in hints_for(p).items()
            },
        }
        for p in Profile
    }


def _result_view(result: ComparisonResult) -> dict[str, Any]:
    """The comparison as the shared results table takes it."""
    columns = [{"key": "strain", "label": "Strain"}] + [
        {"key": c.id, "label": c.condition_label} for c in result.conditions
    ]
    n = result.n_conditions
    # One condition is ordered by its mean, so only several get an average.
    with_average = n > 1
    if with_average:
        columns += [
            {"key": "avg_rank", "label": AVG_RANK_COLUMN_LABEL},
            {"key": "status", "label": STATUS_COLUMN_LABEL},
        ]
    if result.robustness.enabled:
        columns.append(
            {"key": "robustness", "label": f"{result.robustness.label} ({ROBUSTNESS_DIRECTION})"}
        )
    rows = []
    for r in result.strains:
        cells: dict[str, Any] = {
            "strain": f"{r.strain} ({r.strain_category})",
            **{
                cid: render_cell(cell, result.phenotype, sorted_on=cid == result.sorted_by)
                for cid, cell in r.cells.items()
            },
        }
        if with_average:
            cells["avg_rank"] = (
                AVG_RANK_LABEL.format(k=r.n_ranked, n=n, avg=r.avg_rank)
                if r.avg_rank is not None
                else NO_RESULT_LABEL.format(n=n)
            )
            if r.n_ranked < n:
                cells["status"] = {
                    "label": PARTIAL_STATUS_LABEL.format(k=r.n_ranked, n=n),
                    "kind": "flagged",
                }
        if result.robustness.enabled and r.robustness is not None:
            cells["robustness"] = render_robustness(r.robustness, result.robustness.yp_ethanol_note)
        rows.append({"cells": cells})
    sorted_condition = next((c for c in result.conditions if c.id == result.sorted_by), None)
    return {
        "phenotype_label": PHENOTYPE_LABELS[result.phenotype],
        "direction": DIRECTION_ARROWS[result.direction],
        "sort_note": SORT_NOTE.format(condition=sorted_condition.condition_label)
        if sorted_condition
        else None,
        "robustness_note": " ".join(
            [
                result.robustness.disabled_message
                or f"{result.robustness.label}: {ROBUSTNESS_DIRECTION}. {ROBUSTNESS_PAPER_NOTE}",
                *([result.robustness.yp_ethanol_note] if result.robustness.yp_ethanol_note else []),
            ]
        ),
        "columns": columns,
        "rows": rows,
    }


@lru_cache(maxsize=1)
def _counts() -> dict[str, str]:
    """The strain and condition counts the page states, read from the table."""
    table = pd.read_csv(TABLE_PATH)
    return {"strains": str(table["strain"].nunique()), "conditions": str(len(all_conditions()))}


def _form_value(value: object) -> str:
    """How a process input is echoed into its form field: 300.0 as "300"."""
    if value is None:
        return ""
    if isinstance(value, SugarType):
        return value.value
    if isinstance(value, float):
        return format_number(value)
    return str(value)


def render_index_html(
    *,
    selected_phenotype: str | None = None,
    selected_conditions: list[str] | None = None,
    error: str | None = None,
    result: ComparisonResult | None = None,
    process: ProcessInput | None = None,
    profile: Profile = Profile.none,
    notice: str | None = None,
    lab: Any = None,
) -> str:
    process = process or ProcessInput()
    return templates.get_template("index.html").render(
        {
            "evidence_label": EVIDENCE_LABEL,
            "heatmap": heatmap_data(),
            "counts": _counts(),
            "doi": DOI,
            "doi_url": DOI_URL,
            "dataset_limits": DATASET_LIMITS,
            "phenotypes": [(p.value, PHENOTYPE_LABELS[p]) for p in Phenotype],
            "chemicals": _grouped_conditions(profile),
            "profiles": [(p.value, PROFILES[p].label, PROFILES[p].status) for p in Profile],
            "selected_profile": profile.value,
            "profile_label": PROFILES[profile].label,
            "profile_status": PROFILES[profile].status,
            "profile_notes": notes_for(profile),
            "profile_hint_summary": hint_summary(profile),
            "profile_data": _profile_data(),
            "selected_phenotype": selected_phenotype,
            "selected_conditions": selected_conditions or [],
            "error": error,
            "notice": notice,
            "lab_row": lab,
            "future_work": FUTURE_WORK,
            "screen_note": SCREEN_NOTE,
            "sugar_types": [t.value for t in SugarType],
            "selected_sugar_type": _form_value(process.sugar_type),
            "selected_sugar_g_per_l": _form_value(process.sugar_g_per_l),
            "selected_temperature_c": _form_value(process.process_temperature_c),
            "gaps": result.gaps if result is not None else None,
            "result": _result_view(result) if result is not None else None,
            "share_query": view_query(
                result.phenotype, [c.id for c in result.conditions], result.profile, process
            )
            if result is not None
            else None,
        }
    )

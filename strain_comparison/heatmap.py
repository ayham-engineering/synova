"""The strain x condition overview: one median per cell, read from the
committed Trivellin table.

Every cell is computed from the table's own wells with the same rules the
comparison uses (strain_comparison.data): a cell with no wells, or whose
values all dropped out, is *no data*; a cell whose every well did not grow
is *no growth*, a real result written as such; and the one phenotype/
condition pair the table does not report (Yp under ethanol, where ethanol
is the stressor) is no data too. Nothing is modelled or filled in.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import pandas as pd

from strain_comparison.data import all_conditions, table as strain_table, yp_not_reported
from strain_comparison.schemas import PHENOTYPE_LABELS, Phenotype

RAMP_STEPS = 5
# Decimal places printed in a cell, chosen so every value is at most five
# characters and a column lines up digit for digit; the hover title
# carries four significant figures.
PLACES = {
    Phenotype.CDW: 3,
    Phenotype.Yx: 3,
    Phenotype.Yp: 3,
    Phenotype.umax: 3,
    Phenotype.lag: 1,
}


def _text(value: float, places: int) -> str:
    return f"{value:.{places}f}".replace("-", "\u2212")


def _precise(value: float) -> str:
    return f"{value:.4g}"


@lru_cache(maxsize=1)
def _wells() -> dict[tuple[str, str], pd.DataFrame]:
    table = strain_table()
    return {(str(strain), str(condition)): frame for (strain, condition), frame in table.groupby(["strain", "condition"])}


def _cell(strain: str, condition_id: str, phenotype: Phenotype, no_report: bool) -> dict[str, Any]:
    places = PLACES[phenotype]
    frame = _wells().get((strain, condition_id))
    if no_report or frame is None or frame.empty:
        return {"kind": "none", "text": "–", "title": f"{strain}, {condition_id}: no data"}
    n_wells = len(frame)
    n_no_growth = int(frame["no_growth"].sum())
    if n_no_growth == n_wells:
        return {
            "kind": "nogrowth",
            "text": "NG",
            "title": f"{strain}, {condition_id}: no growth in any of {n_wells} replicates",
        }
    values = frame[phenotype.value].dropna()
    if values.empty:
        return {"kind": "none", "text": "–", "title": f"{strain}, {condition_id}: no data"}
    median = float(values.median())
    note = f", {n_no_growth} of {n_wells} replicates did not grow" if n_no_growth else ""
    return {
        "kind": "value",
        "value": median,
        "text": _text(median, places),
        "title": f"{strain}, {condition_id}: median {_precise(median)} of {len(values)} replicates{note}",
    }


@lru_cache(maxsize=1)
def heatmap_data() -> dict[str, Any]:
    conditions = all_conditions()
    strains = sorted(strain_table()["strain"].unique())
    panels = []
    for phenotype in Phenotype:
        grid = [
            [
                _cell(str(strain), c.id, phenotype, yp_not_reported(phenotype, c))
                for c in conditions
            ]
            for strain in strains
        ]
        values = [cell["value"] for row in grid for cell in row if cell["kind"] == "value"]
        low, high = min(values), max(values)
        for row in grid:
            for cell in row:
                if cell["kind"] == "value":
                    if high == low:
                        cell["step"] = RAMP_STEPS // 2
                    else:
                        cell["step"] = min(
                            RAMP_STEPS - 1, int((cell["value"] - low) / (high - low) * RAMP_STEPS)
                        )
        panels.append({
            "phenotype": phenotype.value,
            "label": PHENOTYPE_LABELS[phenotype],
            "rows": [{"strain": str(s), "cells": cells} for s, cells in zip(strains, grid)],
            "low": _text(low, PLACES[phenotype]),
            "high": _text(high, PLACES[phenotype]),
            "places": PLACES[phenotype],
            "has_no_growth": any(cell["kind"] == "nogrowth" for row in grid for cell in row),
            "has_none": any(cell["kind"] == "none" for row in grid for cell in row),
        })
    return {
        "conditions": [c.id for c in conditions],
        "strains": [str(s) for s in strains],
        "panels": panels,
        "default": Phenotype.Yp.value,
    }

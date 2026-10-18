"""Builds the view models Engine 1's templates render.

Kept separate from `engine1/app.py` so the HTTP layer stays thin and this
module can be exercised without a request. Nothing here invents a number:
the form's defaults and clamps come straight from `engine1.bounds`, and a
run's ranking rows are read from the engine's own `RunResult` (issue #24).
"""

from __future__ import annotations

from dataclasses import dataclass

from legacy.engine1.bounds import DECISION_VARIABLE_BOUNDS, DecisionVariableBounds, bounds_for

# Table columns shared by every ranking table this engine ever renders,
# in display order. "status" is a reserved column key the shared table
# component (templates/_results_table.html) renders as a text label plus
# a colour, never a colour alone.
RANKING_COLUMNS = [
    {"key": "rank", "label": "Rank"},
    {"key": "temperature_c", "label": "Temperature (°C)"},
    {"key": "initial_sugar_g_per_100g", "label": "Initial sugar (g/100g)"},
    {"key": "inoculum_percent", "label": "Inoculum (% v/v)"},
    {"key": "titer_g_per_l", "label": "Titer (g/L)"},
    {"key": "yield_g_per_g", "label": "Yield (g ethanol/g sugar)"},
    {"key": "productivity_g_per_l_per_h", "label": "Productivity (g/L/h)"},
    {"key": "residual_sugar_g_per_l", "label": "Residual sugar (g/L)"},
    {"key": "status", "label": "Status"},
]

RANKING_EMPTY_MESSAGE = "No sweep has been run yet. Fill in the form above and submit it to see a condition ranking."


@dataclass(frozen=True)
class VariableFormField:
    """One decision variable's form fieldset: its cited bounds (or explicit
    gap), the citation shown alongside it, and the pre-filled defaults a
    reader can submit unchanged."""

    key: str
    label: str
    unit: str
    bounds: DecisionVariableBounds
    default_low: float
    default_high: float
    default_step: float


# Defaults used only where no cited bound exists to default from
# (`initial_sugar_g_per_100g`, an explicit gap - see engine1.bounds), or
# to give a starting step size. These are UI conveniences, not citations,
# and never override the server's own bounds check (ADR: "the server's
# bounds check remains authoritative regardless of what the form permits").
UNSOURCED_SUGAR_DEFAULT_LOW = 20.0
UNSOURCED_SUGAR_DEFAULT_HIGH = 60.0
UNSOURCED_SUGAR_DEFAULT_STEP = 10.0
DEFAULT_DURATION_HOURS = 72.0


def _default_step(low: float, high: float, divisions: int = 8) -> float:
    return (high - low) / divisions


def variable_form_fields() -> list[VariableFormField]:
    """The three decision-variable fieldsets, pre-filled and clamped to
    their cited bounds where one exists."""

    temperature = bounds_for("temperature_c")
    inoculum = bounds_for("inoculum_percent")
    sugar = bounds_for("initial_sugar_g_per_100g")

    assert temperature.low is not None and temperature.high is not None
    assert inoculum.low is not None and inoculum.high is not None

    return [
        VariableFormField(
            key="temperature_c",
            label="Temperature",
            unit=temperature.unit,
            bounds=temperature,
            default_low=temperature.low,
            default_high=temperature.high,
            default_step=_default_step(temperature.low, temperature.high),
        ),
        VariableFormField(
            key="initial_sugar_g_per_100g",
            label="Initial sugar",
            unit=sugar.unit,
            bounds=sugar,
            default_low=UNSOURCED_SUGAR_DEFAULT_LOW,
            default_high=UNSOURCED_SUGAR_DEFAULT_HIGH,
            default_step=UNSOURCED_SUGAR_DEFAULT_STEP,
        ),
        VariableFormField(
            key="inoculum_percent",
            label="Inoculum",
            unit=inoculum.unit,
            bounds=inoculum,
            default_low=inoculum.low,
            default_high=inoculum.high,
            default_step=_default_step(inoculum.low, inoculum.high),
        ),
    ]


def source_references() -> list[dict]:
    """The full reference behind each short citation shown beside an
    input, once each, in the order the variables appear. The form links
    to these so the full citation stays on the page."""

    seen: dict[str, str] = {}
    for bound in DECISION_VARIABLE_BOUNDS:
        seen.setdefault(bound.reference_id, bound.citation)
    return [{"id": key, "citation": citation} for key, citation in seen.items()]


def _fixed(value: float, places: int) -> str:
    """A fixed-point figure that never prints negative zero: a tiny
    negative residual from the solver reads "0.00", not "-0.00"."""
    return f"{round(value, places) + 0.0:.{places}f}"


def _status_cell(row: dict) -> dict | None:
    if row["stalled"]:
        return {"label": "Stalled", "kind": "flagged"}
    return None


def ranking_rows(ranking: list[dict]) -> list[dict]:
    """The ranking table's rows: titer, yield and productivity kept as
    three separate columns (ADR-0004), a stalled condition labelled as
    stalled in words with its residual sugar shown."""

    return [
        {
            "cells": {
                "rank": index + 1,
                "temperature_c": f"{row['temperature_c']:.1f}",
                "initial_sugar_g_per_100g": f"{row['initial_sugar_g_per_100g']:.1f}",
                "inoculum_percent": f"{row['inoculum_percent']:.1f}",
                "titer_g_per_l": _fixed(row["titer_g_per_l"], 2),
                "yield_g_per_g": _fixed(row["yield_g_per_g"], 3),
                "productivity_g_per_l_per_h": _fixed(row["productivity_g_per_l_per_h"], 3),
                "residual_sugar_g_per_l": _fixed(row["residual_sugar_g_per_l"], 2),
                "status": _status_cell(row),
            },
        }
        for index, row in enumerate(ranking)
    ]

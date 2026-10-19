"""Fermentation runs: a documented CSV template, its validation, and the comparison of a run with a simulation.

Written for this repository by iGEM Team Al-Nahrain-IRAQ 2026 (licensed under Apache-2.0). This module imports no engine. The
simulation comes from a function the shell hands in (see shell/lab_bridge.py), so what is compared is always labelled as a
prediction and this module never knows how it was made.

The template is a CSV with a block of `# key: value` lines for the conditions and methods, then a table of measurements.
Nothing in it is specific to one team: any strain, medium and instrument can be named. No fitting is done anywhere in this module:
the model is compared with the data and never changed by it.
"""

from __future__ import annotations

import csv
import io
import math
from dataclasses import dataclass, field
from typing import Callable

# (key, what it is, unit or format, required)
CONDITION_FIELDS = (
    ("temperature_c", "Temperature the culture was held at", "°C", True),
    ("initial_sugar_g_per_l", "Sugar in the culture at time 0", "g/L", True),
    ("initial_biomass_g_per_l", "Yeast in the culture at time 0, as dry weight (the mass of the yeast once dried, per litre of culture)", "g/L", True),
    ("initial_ethanol_g_per_l", "Ethanol already in the culture at time 0 (leave out if none)", "g/L", False),
)
METHOD_FIELDS = (
    ("strain", "The yeast strain", "text", True),
    ("medium", "The growth medium", "text", True),
    ("aeration", "Whether air was supplied (for example anaerobic, which means without air, or aerobic, with air)", "text", True),
    ("culture_mode", "How the culture was run (for example batch, which means filled once and left to ferment)", "text", True),
    ("ph", "The acidity the culture was held at (pH), or the word uncontrolled", "number or text", True),
    ("biomass_method", "How yeast was measured (for example dry weight, or optical density converted to dry weight)", "text", True),
    ("sugar_method", "How sugar was measured (for example HPLC, an instrument that separates the chemicals in a liquid and measures each)", "text", True),
    ("ethanol_method", "How ethanol was measured (for example HPLC, or by distilling the ethanol off and measuring it)", "text", True),
)
VARIABLES = (
    ("biomass_g_per_l", "Yeast", True),
    ("sugar_g_per_l", "Sugar", True),
    ("ethanol_g_per_l", "Ethanol", True),
    ("glycerol_g_per_l", "Glycerol", False),
)
TABLE_COLUMNS = ("time_h",) + tuple(v for v, _, _ in VARIABLES)
MAX_POINTS = 1000

Simulator = Callable[[float, float, float, float], dict[str, list[float]]]


class TemplateError(Exception):
    """An uploaded file that does not follow the template. The message is a full sentence saying what to fix."""


@dataclass(frozen=True)
class Run:
    conditions: dict[str, float]
    methods: dict[str, str]
    times: tuple[float, ...]
    values: dict[str, tuple[float | None, ...]]  # per variable; None where the lab left a cell empty


def template_text() -> str:
    """The blank template a lab downloads: every metadata key with its meaning, then the table header."""
    lines = ["# Fermentation run template. Replace each value after the colon; lines starting with # are read, not skipped."]
    for key, meaning, unit, required in CONDITION_FIELDS + METHOD_FIELDS:
        lines.append(f"# {key}:   ({meaning}; {unit}; {'required' if required else 'optional'})")
    lines.append(",".join(TABLE_COLUMNS))
    return "\n".join(lines) + "\n"


def _number(text: str, where: str, unit: str) -> float:
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not math.isfinite(value):
        raise TemplateError(f"{where} must be a number in {unit}, but it reads \"{text}\". Replace it with a number such as 20.")
    return value


def parse(text: str) -> Run:
    """The uploaded template as a Run, or a TemplateError naming the line or column and what to do."""
    meta: dict[str, str] = {}
    table_lines: list[str] = []
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            body = stripped[1:].strip()
            if ":" in body:
                key, value = body.split(":", 1)
                value = value.strip()
                if value.startswith("("):  # the template's own guidance, left unfilled
                    value = ""
                meta[key.strip()] = value
            continue
        table_lines.append(line)
    if not table_lines:
        raise TemplateError("The file has no table of measurements. Add a header line time_h,biomass_g_per_l,sugar_g_per_l,ethanol_g_per_l and one line per sample.")
    conditions: dict[str, float] = {}
    for key, meaning, unit, required in CONDITION_FIELDS:
        raw = meta.get(key, "")
        if not raw:
            if required:
                raise TemplateError(f"The line \"# {key}:\" is missing or empty. Add it with a number in {unit} ({meaning.lower()}).")
            continue
        conditions[key] = _number(raw, f"The line \"# {key}:\"", unit)
    if conditions["temperature_c"] < -5 or conditions["temperature_c"] > 80:
        raise TemplateError("The temperature must be between -5 and 80 °C. Check that it is in degrees Celsius.")
    for key in ("initial_sugar_g_per_l", "initial_biomass_g_per_l"):
        if conditions[key] <= 0:
            raise TemplateError(f"The line \"# {key}:\" must be greater than zero, in g/L, because the simulation cannot start without it.")
    methods: dict[str, str] = {}
    for key, meaning, _, required in METHOD_FIELDS:
        value = meta.get(key, "")
        if not value and required:
            raise TemplateError(f"The line \"# {key}:\" is missing or empty. Add it in words ({meaning.lower()}), because a comparison is only as useful as its methods are clear.")
        methods[key] = value
    reader = csv.reader(io.StringIO("\n".join(table_lines)))
    header = [h.strip() for h in next(reader)]
    if "time_h" not in header:
        raise TemplateError("The table needs a column called time_h, the time of each sample in hours. Add it to the header line.")
    unknown = [h for h in header if h not in TABLE_COLUMNS]
    if unknown:
        raise TemplateError(f"The column \"{unknown[0]}\" is not in the template. The columns are {', '.join(TABLE_COLUMNS)}; remove or rename it.")
    for variable, label, required in VARIABLES:
        if required and variable not in header:
            raise TemplateError(f"The table needs a column called {variable} ({label.lower()} in g/L). Add it to the header line.")
    times: list[float] = []
    columns: dict[str, list[float | None]] = {v: [] for v, _, _ in VARIABLES if v in header}
    for row_number, row in enumerate(reader, start=2):
        if not any(cell.strip() for cell in row):
            continue
        if len(row) != len(header):
            raise TemplateError(f"Table row {row_number} has {len(row)} cells but the header has {len(header)}. Make every row the same length as the header.")
        cells = dict(zip(header, (c.strip() for c in row)))
        if not cells["time_h"]:
            raise TemplateError(f"Table row {row_number} has no time_h. Every sample needs its time in hours.")
        times.append(_number(cells["time_h"], f"Table row {row_number}, time_h", "hours"))
        for variable, store in columns.items():
            store.append(_number(cells[variable], f"Table row {row_number}, {variable}", "g/L") if cells[variable] else None)
    if len(times) < 2:
        raise TemplateError("The table needs at least two samples, because a comparison with a time course needs more than one time.")
    if len(times) > MAX_POINTS:
        raise TemplateError(f"The table has {len(times)} samples, and at most {MAX_POINTS} are accepted. Remove samples or split the run.")
    if any(b <= a for a, b in zip(times, times[1:])):
        raise TemplateError("The times in time_h must increase from one row to the next. Sort the rows by time and remove repeated times.")
    if times[0] < 0:
        raise TemplateError("The first time in time_h must be zero or more. Times are hours since the start of the run.")
    for variable, store in columns.items():
        if any(v is not None and v < 0 for v in store):
            raise TemplateError(f"The column {variable} has a negative concentration. Concentrations in g/L cannot be below zero; check the sign or the blank correction.")
    return Run(conditions, methods, tuple(times), {k: tuple(v) for k, v in columns.items()})


@dataclass(frozen=True)
class Point:
    time_h: float
    measured: float
    model: float
    error: float  # model minus measured, g/L
    relative_error: float | None  # as a fraction of the measured value; None where the measured value is zero


@dataclass(frozen=True)
class VariableComparison:
    variable: str
    label: str
    points: tuple[Point, ...]
    mean_absolute_error: float
    ethanol_offset: float = 0.0


@dataclass(frozen=True)
class Comparison:
    run: Run
    variables: tuple[VariableComparison, ...]
    run_hours: float
    ethanol_offset: float
    notes: list[str] = field(default_factory=list)


def interpolate(times: list[float], values: list[float], at: float) -> float:
    """Straight-line interpolation; the model's own sample points are close enough that this adds no visible error."""
    if at <= times[0]:
        return values[0]
    if at >= times[-1]:
        return values[-1]
    low, high = 0, len(times) - 1
    while high - low > 1:
        mid = (low + high) // 2
        if times[mid] <= at:
            low = mid
        else:
            high = mid
    f = (at - times[low]) / (times[high] - times[low])
    return values[low] + f * (values[high] - values[low])


def compare(run: Run, simulator: Simulator) -> Comparison:
    """Simulate the run's own conditions and report model minus measured for each variable at each time point.

    Nothing is fitted: the simulator is called once with the conditions the lab gave and its answer is never adjusted. If the lab
    gave the ethanol already in the culture at time 0, it is taken off every measured ethanol first, because the model starts with
    none; the offset is returned so the page can say so.
    """
    hours = run.times[-1]
    course = simulator(run.conditions["temperature_c"], run.conditions["initial_sugar_g_per_l"], run.conditions["initial_biomass_g_per_l"], hours)
    offset = run.conditions.get("initial_ethanol_g_per_l", 0.0)
    variables: list[VariableComparison] = []
    for variable, label, _ in VARIABLES:
        if variable not in run.values:
            continue
        points: list[Point] = []
        for t, measured in zip(run.times, run.values[variable]):
            if measured is None:
                continue
            adjusted = measured - offset if variable == "ethanol_g_per_l" else measured
            model = interpolate(course["time_h"], course[variable], t)
            points.append(Point(t, adjusted, model, model - adjusted, None if adjusted == 0 else (model - adjusted) / adjusted))
        if not points:
            continue
        variables.append(
            VariableComparison(variable, label, tuple(points), sum(abs(p.error) for p in points) / len(points), offset if variable == "ethanol_g_per_l" else 0.0)
        )
    return Comparison(run, tuple(variables), hours, offset)

"""View models for Engine 1's figures and form furniture.

Pure presentation. Nothing here computes a result or invents a number: the
heatmap, the time course and their text alternatives are laid out from the
rows and points the engine already returned, and the ruler beside each
input is drawn from the cited bound and the values the reader typed.
"""

from __future__ import annotations

import math
from typing import Any

from legacy.engine1.bounds import DecisionVariableBounds
from legacy.engine1.schemas import VariableGrid
from legacy.engine1.sweep import grid_values

MINUS = "−"
RAMP_STEPS = 5
# A grid larger than this is left to the table: a heatmap of hundreds of
# cells prints values too small to read.
MAX_PANELS = 6
MAX_CELLS_PER_PANEL = 64


def _num(value: float, places: int = 1) -> str:
    return f"{round(value, places) + 0.0:.{places}f}".replace("-", MINUS)


# ---------------------------------------------------------------- heatmap


def heatmap(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Titer for every condition searched: panels by inoculum, rows by
    temperature, columns by initial sugar. Each cell prints its value and
    its rank; the colour only repeats the value."""
    if not rows:
        return None
    inocula = sorted({float(r["inoculum_percent"]) for r in rows})
    temps = sorted({float(r["temperature_c"]) for r in rows})
    sugars = sorted({float(r["initial_sugar_g_per_100g"]) for r in rows})
    if len(inocula) > MAX_PANELS or len(temps) * len(sugars) > MAX_CELLS_PER_PANEL:
        return None
    index = {
        (float(r["temperature_c"]), float(r["initial_sugar_g_per_100g"]), float(r["inoculum_percent"])): (i, r)
        for i, r in enumerate(rows)
    }
    titers = [float(r["titer_g_per_l"]) for r in rows]
    low, high = min(titers), max(titers)

    def step(value: float) -> int:
        if high == low:
            return RAMP_STEPS // 2
        return min(RAMP_STEPS - 1, int((value - low) / (high - low) * RAMP_STEPS))

    panels = []
    for inoculum in inocula:
        grid_rows = []
        for temp in temps:
            cells: list[dict[str, Any] | None] = []
            for sugar in sugars:
                found = index.get((temp, sugar, inoculum))
                if found is None:
                    cells.append(None)
                    continue
                rank, row = found[0] + 1, found[1]
                stalled = bool(row["stalled"])
                text = (
                    f"{_num(temp)} °C, {_num(sugar)} g/100 g, {_num(inoculum)}% inoculum: "
                    f"{_num(float(row['titer_g_per_l']), 2)} g/L, rank {rank}"
                )
                if stalled:
                    text += f", stalled with {_num(float(row['residual_sugar_g_per_l']), 1)} g/L sugar left"
                cells.append({
                    "rank": rank,
                    "value": _num(float(row["titer_g_per_l"])),
                    "step": step(float(row["titer_g_per_l"])),
                    "stalled": stalled,
                    "title": text,
                })
            grid_rows.append({"temperature": _num(temp, 0 if temp == int(temp) else 1), "cells": cells})
        panels.append({"inoculum": _num(inoculum, 0 if inoculum == int(inoculum) else 1), "rows": grid_rows})

    spread = None
    if len(inocula) > 1:
        groups: dict[tuple[float, float], list[float]] = {}
        for r in rows:
            groups.setdefault(
                (float(r["temperature_c"]), float(r["initial_sugar_g_per_100g"])), []
            ).append(float(r["titer_g_per_l"]))
        spread = max(max(v) - min(v) for v in groups.values())

    return {
        "panels": panels,
        "sugars": [_num(s, 0 if s == int(s) else 1) for s in sugars],
        "low": _num(low),
        "high": _num(high),
        "count": len(rows),
        "caption_spread": (
            f"Across the {len(rows)} conditions, predicted titer runs from {_num(low)} to "
            f"{_num(high)} g/L; within any temperature and sugar pair, changing the inoculum "
            f"moves it by at most {_num(spread, 2)} g/L."
            if spread is not None
            else f"Across the {len(rows)} conditions, predicted titer runs from {_num(low)} to {_num(high)} g/L."
        ),
        "stalled": any(bool(r["stalled"]) for r in rows),
    }


# ----------------------------------------------------------- time course

WIDTH = 800
PLOT_LEFT, PLOT_RIGHT = 56, 690
UPPER_TOP, UPPER_BOTTOM = 20, 290
LOWER_TOP, LOWER_BOTTOM = 330, 430
HEIGHT = 480
MARKER_EVERY = 4  # of the sample points, so 6 markers of 21

SERIES = {
    "sugar_g_per_l": {"name": "sugar", "label": "Sugar", "marker": "circle"},
    "ethanol_g_per_l": {"name": "ethanol", "label": "Ethanol", "marker": "square"},
    "biomass_g_per_l": {"name": "biomass", "label": "Biomass", "marker": "triangle"},
}

TWIN_COLUMNS = [
    {"key": "time_hours", "label": "Time (h)"},
    {"key": "sugar_g_per_l", "label": "Sugar (g/L)"},
    {"key": "ethanol_g_per_l", "label": "Ethanol (g/L)"},
    {"key": "biomass_g_per_l", "label": "Biomass (g/L)"},
]


def _axis(maximum: float) -> tuple[float, list[float]]:
    """A top and evenly spaced ticks that read cleanly (0, 100, ... 400)."""
    raw = maximum / 4 if maximum > 0 else 1
    magnitude = 10 ** math.floor(math.log10(raw))
    size = next(m * magnitude for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw)
    top = math.ceil(maximum / size - 1e-9) * size
    return top, [size * i for i in range(int(round(top / size)) + 1)]


def _tick(value: float) -> str:
    return f"{value:g}"


def time_course(points: list[dict[str, Any]]) -> dict[str, Any]:
    """The first-ranked condition's time course as a two-panel figure.

    The engine returns 100 points; every fifth and the last are the
    *sample points* the figure plots, the table lists and the readout
    steps through. No value between two sample points is ever shown."""
    sample = points[::5]
    if sample[-1] is not points[-1]:
        sample = [*sample, points[-1]]
    hours = [float(p["time_hours"]) for p in sample]
    duration = max(hours)
    upper_top, upper_ticks = _axis(
        max(max(float(p["sugar_g_per_l"]), float(p["ethanol_g_per_l"])) for p in sample)
    )
    lower_top, lower_ticks = _axis(max(float(p["biomass_g_per_l"]) for p in sample))

    def x_of(h: float) -> float:
        return PLOT_LEFT + (PLOT_RIGHT - PLOT_LEFT) * h / duration

    def build(keys: tuple[str, ...], top: float, ticks: list[float], y0: int, y1: int) -> dict[str, Any]:
        def y_of(v: float) -> float:
            return y1 - (y1 - y0) * v / top

        series = []
        for key in keys:
            xy = [(x_of(float(p["time_hours"])), y_of(float(p[key]))) for p in sample]
            last_x, last_y = xy[-1]
            series.append({
                **SERIES[key],
                "key": key,
                "path": " ".join(f"{'L' if i else 'M'}{x:.1f} {y:.1f}" for i, (x, y) in enumerate(xy)),
                "markers": [{"x": round(x, 1), "y": round(y, 1)} for x, y in xy[::MARKER_EVERY]],
                "end_y": round(last_y + 4, 1),
                "end_value": f"{float(sample[-1][key]):.1f}",
            })
        return {
            "series": series,
            "ticks": [{"y": round(y_of(v), 1), "text": _tick(v)} for v in ticks],
            "top": y0,
            "bottom": y1,
        }

    upper = build(("sugar_g_per_l", "ethanol_g_per_l"), upper_top, upper_ticks, UPPER_TOP, UPPER_BOTTOM)
    lower = build(("biomass_g_per_l",), lower_top, lower_ticks, LOWER_TOP, LOWER_BOTTOM)

    step = 12 if duration >= 48 else 6
    x_ticks = []
    hour = 0.0
    while hour <= duration + 1e-9:
        x_ticks.append({"x": round(x_of(hour), 1), "text": _tick(hour)})
        hour += step

    first, last = sample[0], sample[-1]
    summary = (
        f"Sugar falls from {float(first['sugar_g_per_l']):.1f} to {float(last['sugar_g_per_l']):.1f} g/L "
        f"and ethanol rises from {float(first['ethanol_g_per_l']):.1f} to {float(last['ethanol_g_per_l']):.1f} g/L "
        f"over {duration:g} hours. Biomass rises from {float(first['biomass_g_per_l']):.1f} to "
        f"{float(last['biomass_g_per_l']):.1f} g/L. These are model predictions, not measurements."
    )
    return {
        "width": WIDTH,
        "height": HEIGHT,
        "plot_left": PLOT_LEFT,
        "plot_right": PLOT_RIGHT,
        "clip_width": WIDTH - 50 - 10,
        "axis_y": LOWER_BOTTOM,
        "x_label_y": HEIGHT - 6,
        "upper": upper,
        "lower": lower,
        "x_ticks": x_ticks,
        "duration": duration,
        "summary": summary,
        "sample_count": len(sample),
        "twin_columns": TWIN_COLUMNS,
        "twin_rows": [
            {"cells": {c["key"]: f"{float(p[c['key']]):.1f}" for c in TWIN_COLUMNS}} for p in sample
        ],
        "final": {k["key"]: k for k in (*upper["series"], *lower["series"])},
        "final_time": f"{duration:.1f}",
    }


# ----------------------------------------------------------------- rulers

RULER_WIDTH = 420


def ruler(
    bounds: DecisionVariableBounds, low: float, high: float, unit: str
) -> dict[str, Any]:
    """A strip that sets the reader's requested range against the cited
    measurement range (or states that none exists)."""
    lo_sel, hi_sel = sorted((float(low), float(high)))
    cited = bounds.status == "verified" and bounds.low is not None and bounds.high is not None
    edges = [lo_sel, hi_sel] + ([float(bounds.low), float(bounds.high)] if cited else [])  # type: ignore[arg-type]
    span = (max(edges) - min(edges)) or 1.0
    domain_low, domain_high = min(edges) - span * 0.06, max(edges) + span * 0.06

    def x_of(v: float) -> float:
        return RULER_WIDTH * (v - domain_low) / (domain_high - domain_low)

    outside = cited and (lo_sel < float(bounds.low) or hi_sel > float(bounds.high))  # type: ignore[arg-type]
    mine = f"{_num(lo_sel)} to {_num(hi_sel)}" if (lo_sel < 0 or hi_sel < 0) else f"{_num(lo_sel)}–{_num(hi_sel)}"
    result: dict[str, Any] = {
        "cited": None,
        "mine_x": round(x_of(lo_sel), 1),
        "mine_w": round(max(x_of(hi_sel) - x_of(lo_sel), 2), 1),
        "mine_text": f"your grid {mine} {unit}" + ("" if cited else " (no cited range)"),
        "outside": bool(outside),
    }
    if cited:
        c_low, c_high = float(bounds.low), float(bounds.high)  # type: ignore[arg-type]
        result["cited"] = {
            "x": round(x_of(c_low), 1),
            "w": round(x_of(c_high) - x_of(c_low), 1),
            "text": f"cited {_num(c_low)}–{_num(c_high)} {unit}",
        }
        relation = "reaches outside" if outside else "lies inside"
        result["label"] = (
            f"Requested {mine} {unit} {relation} the cited {_num(c_low)} to {_num(c_high)} {unit} range."
        )
    else:
        result["label"] = f"Requested {mine} {unit}; no cited range exists to compare against."
    return result


def condition_count(values: dict[str, Any], keys: list[str]) -> dict[str, Any] | None:
    """How many conditions the typed grid would search, using the engine's
    own grid builder, or None when the typed grid is not a valid one."""
    try:
        sizes = [
            len(grid_values(VariableGrid(low=values[k]["low"], high=values[k]["high"], step=values[k]["step"])))
            for k in keys
        ]
    except Exception:
        return None
    total = 1
    for size in sizes:
        total *= size
    return {"expression": " × ".join(str(s) for s in sizes), "total": total}

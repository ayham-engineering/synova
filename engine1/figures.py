"""View model for Engine 1's time-course figure.

Pure presentation. Nothing here computes a result or invents a number: the
figure, its text alternative and its data table are laid out from the sample
points the simulation returned. The readout beside the chart only ever shows
one of those sample points, never a value between two of them.
"""

from __future__ import annotations

import math
from typing import Any

from engine1.simulate import TimeCourse
from engine1.uncertainty import Ensemble

WIDTH = 800
PLOT_LEFT, PLOT_RIGHT = 56, 690
UPPER_TOP, UPPER_BOTTOM = 20, 290
LOWER_TOP, LOWER_BOTTOM = 330, 430
HEIGHT = 480
MARKER_EVERY = 4
# Of the simulation's points, every this-many-th (and the last) is a sample
# point: the point the figure plots, the table lists and the readout shows.
SAMPLE_EVERY = 12

SERIES = {
    "sugar_g_per_l": {"name": "sugar", "label": "Sugar", "marker": "circle"},
    "ethanol_g_per_l": {"name": "ethanol", "label": "Ethanol", "marker": "square"},
    "glycerol_g_per_l": {"name": "glycerol", "label": "Glycerol", "marker": "plus"},
    "biomass_g_per_l": {"name": "biomass", "label": "Biomass", "marker": "triangle"},
}

TWIN_COLUMNS = [
    {"key": "time_hours", "label": "Time (h)"},
    {"key": "sugar_g_per_l", "label": "Sugar (g/L)"},
    {"key": "ethanol_g_per_l", "label": "Ethanol (g/L)"},
    {"key": "glycerol_g_per_l", "label": "Glycerol (g/L)"},
    {"key": "biomass_g_per_l", "label": "Biomass (g/L)"},
]


def sample_indices(count: int) -> list[int]:
    indices = list(range(0, count, SAMPLE_EVERY))
    if indices[-1] != count - 1:
        indices.append(count - 1)
    return indices


def sample_bands(ensemble: Ensemble) -> dict[str, list[tuple[float, float]]]:
    """The 5th to 95th percentile at the same sample points, keyed like the data table's columns."""
    indices = sample_indices(len(ensemble.t))
    names = {"sugar_g_per_l": "sugar", "ethanol_g_per_l": "ethanol", "glycerol_g_per_l": "glycerol", "biomass_g_per_l": "biomass"}
    bands = {}
    for key, name in names.items():
        low, _, high = ensemble.band(name)
        bands[key] = [(max(float(low[i]), 0.0), max(float(high[i]), 0.0)) for i in indices]
    return bands


def sample_points(tc: TimeCourse) -> list[dict[str, float]]:
    """The sample points, as rows keyed like the data table's columns."""
    indices = sample_indices(len(tc.t))
    return [
        {
            "time_hours": float(tc.t[i]),
            "sugar_g_per_l": max(float(tc.sugar[i]), 0.0),
            "ethanol_g_per_l": float(tc.ethanol[i]),
            "glycerol_g_per_l": float(tc.glycerol[i]),
            "biomass_g_per_l": float(tc.biomass[i]),
        }
        for i in indices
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


def _time_ticks(duration: float) -> list[float]:
    raw = duration / 6
    magnitude = 10 ** math.floor(math.log10(raw))
    size = next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw)
    count = int(duration / size + 1e-9)
    return [size * i for i in range(count + 1)]


def _decimals(key: str) -> int:
    return 2 if key == "glycerol_g_per_l" else 1


def time_course(points: list[dict[str, float]], bands: dict[str, list[tuple[float, float]]] | None = None) -> dict[str, Any]:
    """The run as a two-panel figure: sugar, ethanol and glycerol share the
    upper axis, biomass has its own below."""
    duration = points[-1]["time_hours"]
    upper_keys = ("sugar_g_per_l", "ethanol_g_per_l", "glycerol_g_per_l")
    bands = bands or {}

    def highest(key: str) -> float:
        return max([p[key] for p in points] + [high for _, high in bands.get(key, [])])

    upper_top, upper_ticks = _axis(max(highest(k) for k in upper_keys))
    lower_top, lower_ticks = _axis(highest("biomass_g_per_l"))

    def x_of(h: float) -> float:
        return PLOT_LEFT + (PLOT_RIGHT - PLOT_LEFT) * h / duration

    def build(keys: tuple[str, ...], top: float, ticks: list[float], y0: int, y1: int) -> dict[str, Any]:
        def y_of(v: float) -> float:
            return y1 - (y1 - y0) * v / top

        series: list[dict[str, Any]] = []
        for key in keys:
            xy = [(x_of(p["time_hours"]), y_of(p[key])) for p in points]
            band_path = ""
            if key in bands:
                upper_edge = [(x_of(p["time_hours"]), y_of(high)) for p, (_, high) in zip(points, bands[key], strict=True)]
                lower_edge = [(x_of(p["time_hours"]), y_of(low)) for p, (low, _) in zip(points, bands[key], strict=True)]
                ring = upper_edge + lower_edge[::-1]
                band_path = " ".join(f"{'L' if i else 'M'}{x:.1f} {y:.1f}" for i, (x, y) in enumerate(ring)) + " Z"
            series.append({
                **SERIES[key],
                "key": key,
                "band_path": band_path,
                "path": " ".join(f"{'L' if i else 'M'}{x:.1f} {y:.1f}" for i, (x, y) in enumerate(xy)),
                "markers": [{"x": round(x, 1), "y": round(y, 1)} for x, y in xy[::MARKER_EVERY]],
                "end_y": round(xy[-1][1] + 4, 1),
                "end_value": f"{points[-1][key]:.{_decimals(key)}f}",
            })
        # Labels at the right edge must not sit on top of one another: when
        # two end values are closer than a line of text, push the lower one down.
        series.sort(key=lambda s: float(s["end_y"]))
        for previous, current in zip(series, series[1:], strict=False):
            if float(current["end_y"]) - float(previous["end_y"]) < 16:
                current["end_y"] = round(float(previous["end_y"]) + 16, 1)
        return {
            "series": series,
            "ticks": [{"y": round(y_of(v), 1), "text": _tick(v)} for v in ticks],
            "top": y0,
            "bottom": y1,
        }

    upper = build(upper_keys, upper_top, upper_ticks, UPPER_TOP, UPPER_BOTTOM)
    lower = build(("biomass_g_per_l",), lower_top, lower_ticks, LOWER_TOP, LOWER_BOTTOM)

    first, last = points[0], points[-1]
    summary = (
        f"Sugar falls from {first['sugar_g_per_l']:.1f} to {last['sugar_g_per_l']:.1f} g/L and ethanol rises "
        f"from {first['ethanol_g_per_l']:.1f} to {last['ethanol_g_per_l']:.1f} g/L over {duration:g} hours. "
        f"Glycerol rises to {last['glycerol_g_per_l']:.2f} g/L and biomass from {first['biomass_g_per_l']:.1f} to "
        f"{last['biomass_g_per_l']:.1f} g/L. These are model predictions, not measurements."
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
        "x_ticks": [{"x": round(x_of(h), 1), "text": _tick(h)} for h in _time_ticks(duration)],
        "duration": duration,
        "summary": summary,
        "sample_count": len(points),
        "twin_columns": TWIN_COLUMNS,
        "twin_rows": [
            {"cells": {c["key"]: f"{p[c['key']]:.{_decimals(c['key'])}f}" for c in TWIN_COLUMNS}} for p in points
        ],
        "band_columns": [{"key": "time_hours", "label": "Time (h)"}] + [
            {"key": k, "label": f"{TWIN_COLUMNS[i + 1]['label'][:-6]} 5th to 95th percentile (g/L)"}
            for i, k in enumerate(("sugar_g_per_l", "ethanol_g_per_l", "glycerol_g_per_l", "biomass_g_per_l"))
        ],
        "band_rows": [
            {"cells": {"time_hours": f"{p['time_hours']:.1f}", **{
                k: f"{bands[k][i][0]:.{_decimals(k)}f} to {bands[k][i][1]:.{_decimals(k)}f}" for k in bands}}}
            for i, p in enumerate(points)
        ] if bands else [],
        "final": {s["key"]: s for panel in (upper, lower) for s in panel["series"]},
        "final_time": f"{duration:.1f}",
        "final_values": {k: f"{last[k]:.{_decimals(k)}f}" for k in SERIES},
    }

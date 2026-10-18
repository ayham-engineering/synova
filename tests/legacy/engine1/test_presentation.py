"""Engine 1's figures and furniture are laid out from the engine's own
output, and never print a number the engine did not return."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from legacy.engine1 import figures
from legacy.engine1.bounds import bounds_for
from legacy.engine1.rendering import ranking_rows
from legacy.engine1.schemas import GridSpecification, VariableGrid
from legacy.engine1.sweep import sweep
from tests.legacy.mounting import legacy_engine1_mounted_like_the_shell

app = legacy_engine1_mounted_like_the_shell()

SMALL_GRID = {
    "temperature_c_low": "25", "temperature_c_high": "35", "temperature_c_step": "5",
    "initial_sugar_g_per_100g_low": "20", "initial_sugar_g_per_100g_high": "40",
    "initial_sugar_g_per_100g_step": "10",
    "inoculum_percent_low": "10", "inoculum_percent_high": "30", "inoculum_percent_step": "10",
    "duration_hours": "72",
}


@pytest.fixture(scope="module")
def engine_output() -> tuple[list[dict], list[dict], list[dict]]:
    spec = GridSpecification(
        temperature_c=VariableGrid(low=25, high=35, step=5),
        initial_sugar_g_per_100g=VariableGrid(low=20, high=40, step=10),
        inoculum_percent=VariableGrid(low=10, high=30, step=10),
        duration_hours=72,
    )
    return sweep(spec)


def test_the_ranking_never_prints_negative_zero(engine_output) -> None:
    _, ranking, _ = engine_output
    assert any(r["residual_sugar_g_per_l"] < 0 for r in ranking), "the solver's tiny negatives are what this guards"
    for row in ranking_rows(ranking):
        for value in row["cells"].values():
            assert "-0.00" not in str(value) and "-0.0" != str(value)


def test_every_heatmap_cell_prints_the_titer_of_its_own_condition(engine_output) -> None:
    _, ranking, _ = engine_output
    heat = figures.heatmap(ranking)
    assert heat is not None and heat["count"] == 27
    printed = {
        (panel["inoculum"], row["temperature"], heat["sugars"][i]): cell
        for panel in heat["panels"]
        for row in panel["rows"]
        for i, cell in enumerate(row["cells"])
    }
    assert len(printed) == 27
    for rank, row in enumerate(ranking, start=1):
        key = (f"{row['inoculum_percent']:.0f}", f"{row['temperature_c']:.0f}", f"{row['initial_sugar_g_per_100g']:.0f}")
        cell = printed[key]
        assert cell["rank"] == rank
        assert cell["value"] == f"{row['titer_g_per_l']:.1f}"
        assert cell["stalled"] == bool(row["stalled"])


def test_the_spread_sentence_is_computed_from_the_rows(engine_output) -> None:
    _, ranking, _ = engine_output
    heat = figures.heatmap(ranking)
    assert heat is not None
    groups: dict[tuple, list[float]] = {}
    for r in ranking:
        groups.setdefault((r["temperature_c"], r["initial_sugar_g_per_100g"]), []).append(r["titer_g_per_l"])
    widest = max(max(v) - min(v) for v in groups.values())
    assert f"{widest:.2f}" in heat["caption_spread"]


def test_the_time_course_figure_plots_only_the_engines_sample_points(engine_output) -> None:
    _, _, course = engine_output
    figure = figures.time_course(course)
    assert figure["sample_count"] == 21
    twin = [row["cells"] for row in figure["twin_rows"]]
    assert twin[0]["time_hours"] == "0.0" and twin[-1]["time_hours"] == "72.0"
    assert twin[-1]["ethanol_g_per_l"] == f"{course[-1]['ethanol_g_per_l']:.1f}"
    assert twin[-1]["sugar_g_per_l"] == f"{course[-1]['sugar_g_per_l']:.1f}"


def test_a_range_outside_the_cited_one_is_drawn_and_worded_as_outside() -> None:
    bounds = bounds_for("temperature_c")
    inside = figures.ruler(bounds, 25, 35, "°C")
    outside = figures.ruler(bounds, -5, 35, "°C")
    assert not inside["outside"] and "inside" in inside["label"]
    assert outside["outside"] and "outside" in outside["label"]
    assert figures.ruler(bounds_for("initial_sugar_g_per_100g"), 20, 40, "g/100g")["cited"] is None


def test_the_condition_count_uses_the_engines_own_grid_builder() -> None:
    values = {k: {"low": 25, "high": 35, "step": 5} for k in ("a", "b", "c")}
    assert figures.condition_count(values, ["a", "b", "c"]) == {"expression": "3 × 3 × 3", "total": 27}
    assert figures.condition_count({"a": {"low": 5, "high": 1, "step": 1}}, ["a"]) is None


def test_the_page_carries_the_figures_their_twins_and_a_refusal_summary() -> None:
    client = TestClient(app)
    page = client.post("/engine1/", data=SMALL_GRID).text
    assert 'id="titer-heatmap"' in page and 'id="time-course-figure"' in page
    assert 'id="time-course-table"' in page and "Data behind Figure" in page
    assert re.search(r"<desc[^>]*>[^<]*not measurements", page)
    refused = client.post("/engine1/", data={**SMALL_GRID, "temperature_c_low": "-5"}).text
    assert 'class="refusal-summary"' in refused and 'id="run-error"' in refused
    assert 'aria-invalid="true"' in refused


def test_a_large_grid_still_gets_its_time_course_and_says_why_it_has_no_heatmap() -> None:
    """The default grid is the whole cited range (405 conditions): too many
    cells to print legibly, so the heatmap is left to the table, but the
    time course and its data table still render."""
    client = TestClient(app)
    form = client.get("/engine1/").text
    values = dict(re.findall(r'name="([a-z_0-9]+)"[^>]*value="([^"]*)"', form))
    page = client.post("/engine1/", data=values).text
    assert 'id="titer-heatmap"' not in page and 'id="heatmap-omitted"' in page
    assert 'id="time-course-figure"' in page and 'id="time-course-table"' in page

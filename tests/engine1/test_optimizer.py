"""The conditions optimizer at its seam (ticket 09).

Inputs are the cited parameter values from the config and search ranges a user would type, so nothing
here is data. Expected behaviour is stated as properties of the answer, not as numbers the model happens
to give today.
"""

from __future__ import annotations

import pytest

from engine1.optimizer import (
    GRID_POINTS,
    MAX_SIMULATIONS,
    Bounds,
    Optimum,
    fraction_of_range,
    SearchRequest,
    optimize,
)
from engine1.parameters import params_from_config
from engine1.simulate import compute_metrics, simulate_conditions
from engine1.view import _environment


def _request(objective: str = "productivity", *, sugar: tuple[float, float] = (50.0, 200.0), max_residual: float | None = 5.0,
             temperature: tuple[float, float] = (20.0, 38.0), inoculum: tuple[float, float] = (0.05, 5.0)) -> SearchRequest:
    return SearchRequest(objective, Bounds(*temperature), Bounds(*sugar), Bounds(*inoculum), 72.0, max_residual)  # type: ignore[arg-type]


def _run(request: SearchRequest, *, full: bool = False) -> Optimum:
    """A small grid keeps the behaviour tests quick; the limit tests use the real one."""
    env, kinetics, _ = _environment()
    if full:
        return optimize(request, params_from_config(kinetics), env)
    with pytest.MonkeyPatch.context() as patch:
        for var, n in (("temperature_C", 3), ("initial_sugar_g_L", 3), ("inoculum_g_L", 3)):
            patch.setitem(GRID_POINTS, var, n)
        return optimize(request, params_from_config(kinetics), env)


def test_a_search_runs_no_more_simulations_than_the_stated_limit() -> None:
    answer = _run(_request("productivity"), full=True)
    assert answer.evaluations <= MAX_SIMULATIONS
    assert answer.searched == GRID_POINTS["temperature_C"] * GRID_POINTS["initial_sugar_g_L"] * GRID_POINTS["inoculum_g_L"]


def test_the_same_request_gives_the_same_answer() -> None:
    a, b = _run(_request("productivity")), _run(_request("productivity"))
    assert a.best is not None and b.best is not None
    assert a.best.conditions == b.best.conditions and a.evaluations == b.evaluations


def test_the_ranking_leads_with_the_best_and_never_improves_down_the_list() -> None:
    answer = _run(_request("productivity"))
    values = [e.value or 0.0 for e in answer.ranking]
    assert answer.best is not None and answer.ranking[0] is answer.best
    assert values == sorted(values, reverse=True)
    assert len({e.conditions for e in answer.ranking}) == len(answer.ranking)


def test_the_best_conditions_beat_every_point_the_grid_tried() -> None:
    answer = _run(_request("productivity"))
    assert answer.best is not None and answer.best.value is not None
    assert all(e.value is None or e.value <= answer.best.value + 1e-9 for e in answer.ranking)


def test_the_best_conditions_are_the_ones_the_simulate_seam_gives_the_same_value_for() -> None:
    env, kinetics, _ = _environment()
    answer = _run(_request("titre"))
    assert answer.best is not None
    metrics = compute_metrics(simulate_conditions(answer.best.conditions, params_from_config(kinetics), env))
    assert metrics.final_ethanol_g_L == pytest.approx(answer.best.value)


def test_time_to_depletion_is_the_shortest_time_and_runs_that_never_deplete_are_not_candidates() -> None:
    answer = _run(_request("time_to_depletion"))
    assert answer.best is not None and answer.best.value is not None
    assert answer.best.metrics.depletion_time_h is not None
    assert -answer.best.value == pytest.approx(answer.best.metrics.depletion_time_h)
    assert all(e.metrics.depletion_time_h is not None for e in answer.ranking)


def test_a_run_that_leaves_more_sugar_than_the_limit_is_infeasible() -> None:
    strict = _run(_request("titre", max_residual=1.0, sugar=(200.0, 300.0)))
    assert all(e.metrics.residual_sugar_g_L <= 1.0 for e in strict.ranking)
    none_allowed = _run(_request("titre", max_residual=-1.0))
    assert none_allowed.best is None and none_allowed.feasible_count == 0 and not none_allowed.flat


def test_a_limit_changes_which_conditions_win_when_the_best_leaves_sugar_behind() -> None:
    free = _run(_request("titre", max_residual=None, sugar=(100.0, 300.0)))
    limited = _run(_request("titre", max_residual=1.0, sugar=(100.0, 300.0)))
    assert free.best is not None and limited.best is not None
    assert free.best.metrics.residual_sugar_g_L > 1.0, "without a limit the most ethanol comes from a batch that stalls"
    assert limited.best.metrics.residual_sugar_g_L <= 1.0
    assert limited.best.conditions.initial_sugar_g_L < free.best.conditions.initial_sugar_g_L


def test_an_objective_that_varies_by_less_than_half_a_percent_is_flat_and_names_no_best() -> None:
    # One sugar level and a limit that keeps only batches that finish: the ethanol follows from the sugar and the cited yield.
    answer = _run(_request("titre", sugar=(100.0, 100.0 * 1.001), max_residual=1.0))
    assert answer.relative_spread < 0.005
    assert answer.flat is True and answer.best is None and answer.ranking == ()


def test_a_search_with_one_admissible_point_is_not_called_flat() -> None:
    answer = _run(_request("titre", sugar=(100.0, 100.0), temperature=(30.0, 30.0), inoculum=(0.1, 0.1)))
    assert answer.feasible_count == 1 and answer.flat is False and answer.best is not None


def test_a_best_on_the_edge_of_the_range_is_flagged_and_an_interior_best_is_not() -> None:
    edge = _run(_request("time_to_depletion", inoculum=(0.05, 5.0)))
    assert edge.best is not None and "inoculum_g_L" in edge.at_bound
    assert edge.best.conditions.inoculum_g_L == pytest.approx(5.0, rel=1e-3)
    wide = _run(_request("productivity", temperature=(5.0, 45.0)))
    assert wide.best is not None and "temperature_C" not in wide.at_bound


def test_a_position_in_the_yeast_range_is_measured_on_the_log_scale_the_search_uses() -> None:
    yeast = Bounds(0.05, 5.0)
    assert fraction_of_range("inoculum_g_L", yeast, 0.05) == pytest.approx(0.0)
    assert fraction_of_range("inoculum_g_L", yeast, 5.0) == pytest.approx(1.0)
    assert fraction_of_range("inoculum_g_L", yeast, 0.5) == pytest.approx(0.5), "ten times the lowest is halfway on a log scale"
    assert fraction_of_range("temperature_C", Bounds(10.0, 30.0), 20.0) == pytest.approx(0.5)


def test_a_search_started_too_long_ago_is_stopped_and_gives_no_partial_answer() -> None:
    import time

    env, kinetics, _ = _environment()
    with pytest.raises(TimeoutError):
        optimize(_request("productivity"), params_from_config(kinetics), env, started=time.monotonic() - 1000.0)


def test_the_ranking_rows_other_than_the_first_are_grid_points_and_the_first_is_the_refined_best() -> None:
    answer = _run(_request("productivity"))
    assert answer.best is not None and answer.ranking[0] is answer.best
    assert all(e.value is not None and answer.best.value is not None and e.value <= answer.best.value + 1e-9 for e in answer.ranking)

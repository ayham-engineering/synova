"""Seeded Monte Carlo bands and the paired comparison, at the simulate seam (ticket 08).

Inputs are the cited parameter values and spreads from the config (real published
numbers) and conditions a user would type, so nothing here is data. Every expected
value is computed by a direct run of the simulate seam with the draw's own numbers and the draws' solver tolerances,
which is what a draw is defined to be, so the module cannot drift from the model.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from engine1.environment import CardinalTemps
from engine1.parameters import PARAM_KEYS, YPS_THEORETICAL_MAX, KineticParams, load_environment_config, load_kinetics_config, params_from_config
from engine1.simulate import DRAW_ATOL, DRAW_RTOL, Conditions, Environment, compute_metrics, simulate_conditions
from engine1.uncertainty import (
    MIN_DRAWS,
    Spread,
    SpreadPlan,
    compare,
    draw,
    draw_inputs,
    plan_from_config,
    run_ensemble,
    summarise,
)
from engine1.view import _environment

CONDITIONS = Conditions(temperature_C=30.0, initial_sugar_g_L=100.0, inoculum_g_L=0.1, duration_h=72.0)
# Enough draws to show a spread, few enough to keep each solve-heavy test to a second or two.
FEW = MIN_DRAWS


def _setup() -> tuple[KineticParams, Environment, SpreadPlan]:
    env, kinetics, env_config = _environment()
    return params_from_config(kinetics), env, plan_from_config(kinetics, env_config)


def test_the_plan_draws_what_has_a_published_spread_and_holds_the_rest_fixed() -> None:
    _, _, plan = _setup()
    parameters = load_kinetics_config()["parameters"]
    by_key = {s.key: s for s in plan.varied}

    assert set(by_key) == {"mu_max", "Ks", "Pmax_x", "Yxs", "Yps", "T_min", "T_opt", "T_max"}
    assert {h.key for h in plan.held_fixed} == {"Ki_S", "n_x", "m_s", "Pmax_p", "n_p", "Ygs", "kd"}
    # Every kinetic parameter is accounted for once: drawn or held fixed, never both and never neither.
    kinetic_varied = {k for k in by_key if k in PARAM_KEYS}
    assert kinetic_varied | {h.key for h in plan.held_fixed} == set(PARAM_KEYS)
    assert not kinetic_varied & {h.key for h in plan.held_fixed}
    # A published standard deviation is drawn as normal, a published range as uniform.
    assert by_key["mu_max"].kind == "normal" and by_key["mu_max"].mean == parameters["mu_max"]["value"] and by_key["mu_max"].sd == 0.02
    assert by_key["Ks"].kind == "uniform" and (by_key["Ks"].low, by_key["Ks"].high) == (11.4, 11.7)


def test_the_cardinal_temperatures_are_drawn_normally_with_the_standard_deviations_of_table_1() -> None:
    _, _, plan = _setup()
    env_config = load_environment_config()["temperature"]
    by_key = {s.key: s for s in plan.varied}

    for key in ("T_min", "T_opt", "T_max"):
        assert by_key[key].kind == "normal"
        assert by_key[key].mean == env_config[key]["value"]
        assert by_key[key].sd == env_config[key]["sd"]


def test_normal_draws_have_the_published_mean_and_spread_and_uniform_draws_stay_in_the_range() -> None:
    _, _, plan = _setup()
    n = 20000
    drawn = draw(plan, seed=7, n=n).values
    for spread in plan.varied:
        values = drawn[spread.key]
        assert values.shape == (n,)
        if spread.kind == "normal":
            assert spread.mean is not None and spread.sd is not None
            assert np.mean(values) == pytest.approx(spread.mean, abs=5 * spread.sd / np.sqrt(n))
            assert np.std(values) == pytest.approx(spread.sd, rel=0.05)
        else:
            assert spread.low is not None and spread.high is not None
            assert values.min() >= spread.low and values.max() <= spread.high
            assert values.mean() == pytest.approx((spread.low + spread.high) / 2, abs=0.01 * (spread.high - spread.low))


def test_the_same_seed_gives_the_identical_draws_and_the_identical_results() -> None:
    params, env, plan = _setup()

    first = run_ensemble(CONDITIONS, params, env, plan, seed=2026, n=FEW)
    second = run_ensemble(CONDITIONS, params, env, plan, seed=2026, n=FEW)

    assert first.seed == second.seed == 2026
    for key in first.draws.values:
        assert np.array_equal(first.draws.values[key], second.draws.values[key])
    for name in first.curves:
        assert np.array_equal(first.curves[name], second.curves[name])
    for name in first.metrics:
        assert np.array_equal(first.metrics[name], second.metrics[name], equal_nan=True)
    assert [r.draw for r in first.refused] == [r.draw for r in second.refused]


def test_a_different_seed_gives_different_draws() -> None:
    _, _, plan = _setup()
    a, b = draw(plan, seed=1, n=FEW), draw(plan, seed=2, n=FEW)

    assert not np.array_equal(a.values["mu_max"], b.values["mu_max"])


def test_a_parameter_held_fixed_has_the_same_value_in_every_draw() -> None:
    params, env, plan = _setup()
    drawn = draw(plan, seed=3, n=FEW)

    for i in range(FEW):
        used_params, used_cardinals = draw_inputs(params, env.cardinals, drawn, i)
        for held in plan.held_fixed:
            assert getattr(used_params, held.key) == getattr(params, held.key), held.key
        # And the drawn ones do vary.
        assert used_params.mu_max != params.mu_max
    # The drawn values are the only thing that changes: a held-fixed key is not in the draw set at all.
    assert not {h.key for h in plan.held_fixed} & set(drawn.values)


def test_a_value_the_user_typed_is_held_fixed_and_not_drawn() -> None:
    params, env, _ = _setup()
    kinetics, env_config = load_kinetics_config(), load_environment_config()
    plan = plan_from_config(kinetics, env_config, typed={"Yps", "kd"})
    typed = replace(params, Yps=0.40, kd=0.01)

    assert "Yps" not in {s.key for s in plan.varied}
    assert {h.key: h.reason for h in plan.held_fixed}["Yps"] == "typed"
    ensemble = run_ensemble(CONDITIONS, typed, env, plan, seed=5, n=FEW)
    for i in range(FEW):
        used, _ = draw_inputs(typed, env.cardinals, ensemble.draws, i)
        assert used.Yps == 0.40 and used.kd == 0.01


def test_each_draw_is_a_direct_run_of_the_model_with_that_draws_numbers() -> None:
    params, env, plan = _setup()
    ensemble = run_ensemble(CONDITIONS, params, env, plan, seed=11, n=FEW)

    assert len(ensemble.used) == FEW and not ensemble.refused
    for row, i in enumerate(ensemble.used):
        drawn_params, drawn_cardinals = draw_inputs(params, env.cardinals, ensemble.draws, i)
        direct = simulate_conditions(
            CONDITIONS, drawn_params, replace(env, cardinals=drawn_cardinals), rtol=DRAW_RTOL, atol=DRAW_ATOL
        )
        assert np.array_equal(ensemble.curves["ethanol"][row], direct.ethanol)
        assert np.array_equal(ensemble.curves["biomass"][row], direct.biomass)
        assert ensemble.metrics["final_ethanol_g_L"][row] == compute_metrics(direct).final_ethanol_g_L


def test_the_band_is_the_5th_to_95th_percentile_of_the_draws_at_each_time() -> None:
    params, env, plan = _setup()
    ensemble = run_ensemble(CONDITIONS, params, env, plan, seed=13, n=FEW)

    low, median, high = ensemble.band("ethanol")

    assert np.allclose(low, np.percentile(ensemble.curves["ethanol"], 5, axis=0))
    assert np.allclose(high, np.percentile(ensemble.curves["ethanol"], 95, axis=0))
    assert np.all(low <= median) and np.all(median <= high)
    assert high[-1] > low[-1]


def test_a_draw_the_model_refuses_is_counted_and_never_clipped() -> None:
    params, env, _ = _setup()
    # An ethanol yield spread wide enough that some draws pass the Gay-Lussac limit.
    plan = SpreadPlan(varied=(Spread("Yps", "normal", mean=0.43, sd=0.1),), held_fixed=())

    ensemble = run_ensemble(CONDITIONS, params, env, plan, seed=1, n=40)

    assert ensemble.refused, "with this spread some draws must pass the limit"
    assert len(ensemble.used) + len(ensemble.refused) == 40
    for refused in ensemble.refused:
        assert ensemble.draws.values["Yps"][refused.draw] > 0.43
        assert refused.reason.endswith(".")
    # Nothing that ran was moved to fit: every used draw is the number the generator produced.
    for row, i in enumerate(ensemble.used):
        assert ensemble.draws.values["Yps"][i] <= YPS_THEORETICAL_MAX
        assert ensemble.metrics["final_ethanol_g_L"][row] > 0


def test_cardinal_temperatures_that_swap_order_are_refused_not_sorted() -> None:
    params, env, _ = _setup()
    plan = SpreadPlan(varied=(Spread("T_opt", "normal", mean=30.03, sd=15.0),), held_fixed=())

    ensemble = run_ensemble(CONDITIONS, params, env, plan, seed=2, n=30)

    assert ensemble.refused
    for refused in ensemble.refused:
        value = ensemble.draws.values["T_opt"][refused.draw]
        assert not (env.cardinals.T_min < value < env.cardinals.T_max)


def test_the_paired_difference_is_worked_out_draw_by_draw() -> None:
    params, env, plan = _setup()
    a = CONDITIONS
    b = replace(CONDITIONS, temperature_C=35.0, initial_sugar_g_L=150.0)

    result = compare(a, b, params, env, plan, seed=17, n=FEW)

    assert len(result.used) == FEW
    for row, i in enumerate(result.used):
        drawn_params, drawn_cardinals = draw_inputs(params, env.cardinals, result.draws, i)
        scenario_env = replace(env, cardinals=drawn_cardinals)
        direct_a = compute_metrics(simulate_conditions(a, drawn_params, scenario_env, rtol=DRAW_RTOL, atol=DRAW_ATOL))
        direct_b = compute_metrics(simulate_conditions(b, drawn_params, scenario_env, rtol=DRAW_RTOL, atol=DRAW_ATOL))
        assert result.difference["final_ethanol_g_L"][row] == direct_b.final_ethanol_g_L - direct_a.final_ethanol_g_L
        assert result.a.metrics["final_ethanol_g_L"][row] == direct_a.final_ethanol_g_L
        assert result.b.metrics["final_ethanol_g_L"][row] == direct_b.final_ethanol_g_L
        if direct_a.depletion_time_h is not None and direct_b.depletion_time_h is not None:
            assert result.difference["depletion_time_h"][row] == direct_b.depletion_time_h - direct_a.depletion_time_h


def test_two_identical_scenarios_differ_by_exactly_zero_in_every_draw() -> None:
    """Independent draws for the two scenarios would not give this: it is what shows both saw the same draws."""
    params, env, plan = _setup()

    result = compare(CONDITIONS, CONDITIONS, params, env, plan, seed=19, n=FEW)

    for name, values in result.difference.items():
        assert np.all(values == 0.0), name
        low, median, high = summarise(values)
        assert (low, median, high) == (0.0, 0.0, 0.0)


def test_the_range_of_the_difference_is_narrower_than_subtracting_two_separate_bands() -> None:
    params, env, plan = _setup()
    b = replace(CONDITIONS, initial_sugar_g_L=150.0)

    result = compare(CONDITIONS, b, params, env, plan, seed=23, n=FEW)

    a_low, _, a_high = summarise(result.a.metrics["final_ethanol_g_L"])
    b_low, _, b_high = summarise(result.b.metrics["final_ethanol_g_L"])
    d_low, d_median, d_high = summarise(result.difference["final_ethanol_g_L"])
    assert d_low <= d_median <= d_high
    assert d_high - d_low < (b_high - a_low) - (b_low - a_high)


def test_a_draw_refused_in_either_scenario_is_dropped_from_both() -> None:
    params, env, _ = _setup()
    plan = SpreadPlan(varied=(Spread("Yps", "normal", mean=0.43, sd=0.1),), held_fixed=())

    result = compare(CONDITIONS, replace(CONDITIONS, initial_sugar_g_L=120.0), params, env, plan, seed=1, n=40)

    assert result.refused
    assert len(result.used) + len(result.refused) == 40
    assert len(result.a.used) == len(result.b.used) == len(result.used)
    assert list(result.a.used) == list(result.b.used) == list(result.used)


def test_a_depletion_time_is_compared_only_where_both_scenarios_reached_it() -> None:
    params, env, plan = _setup()
    # Scenario B is too short for the sugar to be used up in any draw.
    b = replace(CONDITIONS, duration_h=5.0)

    result = compare(CONDITIONS, b, params, env, plan, seed=29, n=FEW)

    assert np.all(np.isnan(result.difference["depletion_time_h"]))
    assert result.defined["depletion_time_h"] == 0
    assert result.defined["final_ethanol_g_L"] == FEW


def test_summarise_ignores_undefined_values_and_says_how_many_it_used() -> None:
    low, median, high = summarise(np.array([1.0, np.nan, 3.0, 5.0]))

    assert (low, median, high) == (np.percentile([1, 3, 5], 5), 3.0, np.percentile([1, 3, 5], 95))


def test_the_cardinals_used_by_a_draw_start_from_the_working_ones() -> None:
    params, env, plan = _setup()
    drawn = draw(plan, seed=31, n=3)

    _, cardinals = draw_inputs(params, env.cardinals, drawn, 0)

    assert isinstance(cardinals, CardinalTemps)
    assert cardinals.T_min == drawn.values["T_min"][0]
    assert cardinals.T_opt == drawn.values["T_opt"][0]
    assert cardinals.T_max == drawn.values["T_max"][0]


# Fixed before the loose tolerances were measured: with the draws at the looser tolerances, no band edge may
# move by this much against the same draws at the tight ones. 0.05 g/L is about a tenth of a percent of the
# smallest ethanol value on the page's bands, and 0.05 h is three minutes of a batch that takes about a day.
BAND_EDGE_LIMIT_G_L = 0.05
DEPLETION_EDGE_LIMIT_H = 0.05


def test_looser_solver_tolerances_for_the_draws_move_the_band_edges_by_less_than_the_stated_amount(monkeypatch: pytest.MonkeyPatch) -> None:
    params, env, plan = _setup()
    loose = run_ensemble(CONDITIONS, params, env, plan, 2026, 100)
    monkeypatch.setattr("engine1.uncertainty.DRAW_RTOL", 1e-8)
    monkeypatch.setattr("engine1.uncertainty.DRAW_ATOL", 1e-10)
    tight = run_ensemble(CONDITIONS, params, env, plan, 2026, 100)

    assert list(loose.used) == list(tight.used)
    for name in ("biomass", "sugar", "ethanol", "glycerol"):
        for edge_loose, edge_tight in zip(loose.band(name), tight.band(name), strict=True):
            assert float(np.max(np.abs(edge_loose - edge_tight))) < BAND_EDGE_LIMIT_G_L, name
    for name, limit in (("depletion_time_h", DEPLETION_EDGE_LIMIT_H), ("final_ethanol_g_L", BAND_EDGE_LIMIT_G_L), ("final_biomass_g_L", BAND_EDGE_LIMIT_G_L)):
        for a, b in zip(summarise(loose.metrics[name]), summarise(tight.metrics[name]), strict=True):
            assert abs(a - b) < limit, name


def test_the_as_run_prediction_keeps_the_tight_tolerances() -> None:
    params, env, _ = _setup()
    assert simulate_conditions(CONDITIONS, params, env).ethanol[-1] == simulate_conditions(CONDITIONS, params, env, rtol=1e-8, atol=1e-10).ethanol[-1]


def test_a_deadline_that_has_passed_stops_the_draws_and_gives_no_partial_bands() -> None:
    import time

    params, env, plan = _setup()
    with pytest.raises(TimeoutError):
        run_ensemble(CONDITIONS, params, env, plan, 2026, FEW, deadline=time.monotonic() - 1.0)

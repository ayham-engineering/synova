"""One-at-a-time sensitivity of the batch to the modelling choices (ticket 07).

Inputs are the cited parameter values from the config and conditions a user would type, so nothing here is data.
Each expected outcome is computed by a direct run of the simulate seam with the one value changed, which is
what the sensitivity is defined to be, so the module cannot drift from the model.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from engine1.parameters import KineticParams, load_kinetics_config, params_from_config
from engine1.sensitivity import CHOICES, SWING, analyse
from engine1.simulate import Conditions, Environment, compute_metrics, simulate_conditions
from engine1.view import _environment

CONDITIONS = Conditions(temperature_C=30.0, initial_sugar_g_L=100.0, inoculum_g_L=0.1, duration_h=72.0)


def _setup() -> tuple[KineticParams, Environment]:
    env, kinetics, _ = _environment()
    return params_from_config(kinetics), env


def _direct(params: KineticParams, env: Environment, conditions: Conditions = CONDITIONS) -> tuple[float | None, float, float]:
    course = simulate_conditions(conditions, params, env)
    metrics = compute_metrics(course)
    return metrics.depletion_time_h, metrics.final_ethanol_g_L, float(course.biomass[-1])


def test_the_swing_is_twenty_percent_and_the_four_choices_are_named() -> None:
    assert SWING == 0.2
    assert CHOICES == ("Ki_S", "n_x", "n_p", "kd")


@pytest.mark.parametrize("key", ["Ki_S", "n_x", "n_p"])
def test_a_choice_is_moved_down_and_up_by_twenty_percent_with_everything_else_held(key: str) -> None:
    params, env = _setup()
    result = analyse(CONDITIONS, params, env)
    row = next(r for r in result.rows if r.key == key)

    reference = getattr(params, key)
    assert row.reference == reference
    assert row.low_value == pytest.approx(reference * 0.8)
    assert row.high_value == pytest.approx(reference * 1.2)
    assert row.low is not None and row.high is not None
    for outcome, factor in ((row.low, 0.8), (row.high, 1.2)):
        depletion, ethanol, biomass = _direct(replace(params, **{key: reference * factor}), env)
        assert outcome.depletion_time_h == pytest.approx(depletion)
        assert outcome.final_ethanol_g_L == pytest.approx(ethanol)
        assert outcome.final_biomass_g_L == pytest.approx(biomass)


def test_the_baseline_is_the_run_with_the_values_as_given() -> None:
    params, env = _setup()
    depletion, ethanol, biomass = _direct(params, env)

    baseline = analyse(CONDITIONS, params, env).baseline

    assert baseline.depletion_time_h == pytest.approx(depletion)
    assert baseline.final_ethanol_g_L == pytest.approx(ethanol)
    assert baseline.final_biomass_g_L == pytest.approx(biomass)


def test_a_less_sharp_ethanol_slowing_of_growth_makes_the_batch_faster() -> None:
    """A direction the model's equations fix: the growth factor (1 - P/Pmax)^n falls as n rises, so a
    smaller nx slows growth less and the sugar is used up sooner."""
    params, env = _setup()
    row = next(r for r in analyse(CONDITIONS, params, env).rows if r.key == "n_x")

    assert row.low is not None and row.high is not None
    assert row.low.depletion_time_h is not None and row.high.depletion_time_h is not None
    assert row.low.depletion_time_h < row.high.depletion_time_h


def test_kd_at_zero_is_not_computed_and_the_reason_is_a_sentence() -> None:
    params, env = _setup()
    assert params.kd == 0.0

    row = next(r for r in analyse(CONDITIONS, params, env).rows if r.key == "kd")

    assert row.low is None and row.high is None
    assert row.low_value is None and row.high_value is None
    assert "20% of zero is zero" in row.not_computed_reason
    assert "enter a death rate" in row.not_computed_reason.lower()


def test_a_kd_the_user_enters_is_moved_by_twenty_percent_around_that_value() -> None:
    params, env = _setup()
    params = replace(params, kd=0.01)

    row = next(r for r in analyse(CONDITIONS, params, env).rows if r.key == "kd")

    assert row.not_computed_reason == ""
    assert row.low_value == pytest.approx(0.008) and row.high_value == pytest.approx(0.012)
    assert row.low is not None and row.high is not None
    assert row.low.depletion_time_h == pytest.approx(_direct(replace(params, kd=0.008), env)[0])
    assert row.high.depletion_time_h == pytest.approx(_direct(replace(params, kd=0.012), env)[0])


def test_the_base_run_with_a_death_rate_is_the_baseline_not_the_cited_values() -> None:
    params, env = _setup()
    with_death = replace(params, kd=0.01)

    baseline = analyse(CONDITIONS, with_death, env).baseline

    assert baseline.depletion_time_h == pytest.approx(_direct(with_death, env)[0])
    assert baseline.depletion_time_h != pytest.approx(_direct(params, env)[0])


def test_a_run_whose_sugar_is_not_used_up_has_no_depletion_time_and_still_reports() -> None:
    params, env = _setup()
    short = replace(CONDITIONS, duration_h=5.0)

    result = analyse(short, params, env)

    assert result.baseline.depletion_time_h is None
    for row in result.rows:
        if row.low is not None and row.high is not None:
            assert row.low.depletion_time_h is None and row.high.depletion_time_h is None


def test_the_config_still_holds_zero_for_kd_so_the_default_row_is_not_computed() -> None:
    assert load_kinetics_config()["parameters"]["kd"]["value"] == 0.0

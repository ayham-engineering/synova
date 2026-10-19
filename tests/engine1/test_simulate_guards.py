"""The simulate seam refuses what it cannot run, with a reason, and never clips.

Parameters come from the team's kinetics config (each value there carries its
source). The inputs below are deliberately impossible ones built from that
config, so the tests need no invented data.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from engine1.parameters import YPS_THEORETICAL_MAX, Refusal, load_kinetics_config, params_from_config
from engine1.simulate import DEPLETION_THRESHOLD_G_L, compute_metrics, simulate_batch

PARAMS = params_from_config(load_kinetics_config())


def _run(params=PARAMS, **overrides):
    arguments = {"S0": 100.0, "X0": 0.1, "t_end": 72.0, "params": params, **overrides}
    return simulate_batch(**arguments)


def test_a_yield_above_the_gay_lussac_limit_is_refused_with_the_limit_in_the_reason() -> None:
    with pytest.raises(Refusal) as refused:
        _run(replace(PARAMS, Yps=YPS_THEORETICAL_MAX + 0.01))
    assert "Gay-Lussac" in " ".join(refused.value.reasons)
    assert f"{YPS_THEORETICAL_MAX:.4f}" in " ".join(refused.value.reasons)


def test_yields_that_add_up_to_more_than_the_sugar_are_refused_not_scaled() -> None:
    too_much = replace(PARAMS, Yxs=0.6, Yps=0.5)
    with pytest.raises(Refusal) as refused:
        _run(too_much)
    assert "more than the sugar supplies" in " ".join(refused.value.reasons)


def test_with_growth_present_the_mass_balance_guard_binds_before_the_gay_lussac_limit() -> None:
    """Ethanol plus its CO2 already use all the sugar at the limit, so any biomass yield above zero is refused."""
    at_limit = replace(PARAMS, Yps=YPS_THEORETICAL_MAX, Ygs=0.0)
    with pytest.raises(Refusal):
        _run(at_limit)


@pytest.mark.parametrize(
    ("overrides", "field"),
    [({"S0": 0.0}, "initial_sugar_g_L"), ({"X0": -1.0}, "inoculum_g_L"), ({"t_end": 0.0}, "duration_h"), ({"t_end": 5000.0}, "duration_h")],
)
def test_a_batch_that_cannot_exist_is_refused_naming_the_input(overrides: dict[str, float], field: str) -> None:
    with pytest.raises(Refusal) as refused:
        _run(**overrides)
    assert refused.value.field == field
    assert refused.value.reasons


def test_the_ethanol_made_per_sugar_used_equals_the_yield_that_went_in() -> None:
    """Nothing is clipped on the way: ethanol grows by exactly Yps per gram of sugar consumed."""
    course = _run()
    made = course.ethanol[-1] - course.ethanol[0]
    used = course.sugar[0] - course.sugar[-1]
    assert made / used == pytest.approx(PARAMS.Yps, rel=1e-5)


def test_sugar_at_or_below_one_gram_per_litre_counts_as_depleted() -> None:
    assert DEPLETION_THRESHOLD_G_L == 1.0
    metrics = compute_metrics(_run())
    assert metrics.depletion_time_h is not None


def test_a_batch_that_starts_at_the_threshold_never_had_sugar_to_deplete() -> None:
    metrics = compute_metrics(_run(S0=1.0, t_end=10.0))
    assert metrics.depletion_time_h is None

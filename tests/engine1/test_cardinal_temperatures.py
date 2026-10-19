"""The temperature model uses CEN.PK113-7D's own cardinal temperatures, and the Rosso relation behaves at the seam.

The three temperatures and their standard deviations were read by hand on 2026-10-19 from Table 1 of Lip et al.
(2020), Biotechnol Rep 26:e00462, doi:10.1016/j.btre.2020.e00462, row CEN.PK113-7D: Tmax 41.21 ± 0.81, Tmin 3.08 ± 0.92,
Topt 30.03 ± 0.85 °C and µopt 0.368 ± 0.018 per hour, "obtained from three independent non-linear fits" (the table's
caption). They are the paper's numbers, not outputs of the engine. The simulate-seam tests use the model's own cited
parameter set; the cases are checked against the Rosso relation's definition, not against a value we computed.
"""

from __future__ import annotations

import math

import pytest

from engine1.environment import apply_temperature, cardinal_spreads, ctmi, working_cardinals
from engine1.parameters import load_environment_config, load_kinetics_config, params_from_config
from engine1.simulate import Conditions, Environment, simulate_batch, simulate_conditions


def _env() -> Environment:
    config = load_environment_config()
    reference = float(load_kinetics_config()["parameters"]["mu_max"]["reference_temperature_C"])
    return Environment(working_cardinals(config), reference)


def test_the_working_cardinal_temperatures_are_cen_pk113_7d_row_of_table_1() -> None:
    cardinals = working_cardinals(load_environment_config())

    assert (cardinals.T_min, cardinals.T_opt, cardinals.T_max) == (3.08, 30.03, 41.21)


def test_the_table_standard_deviations_are_kept_for_the_monte_carlo_draws() -> None:
    spreads = cardinal_spreads(load_environment_config())

    assert (spreads.T_min, spreads.T_opt, spreads.T_max) == (0.92, 0.85, 0.81)


def test_the_record_names_the_table_the_strain_and_the_plates_and_keeps_the_optimal_growth_rate_unused() -> None:
    temperature = load_environment_config()["temperature"]

    assert "Table 1, row CEN.PK113-7D" in temperature["location"]
    assert temperature["strain"] == "CEN.PK113-7D"
    assert temperature["mu_opt"] == {**temperature["mu_opt"], "value": 0.368, "sd": 0.018, "used": False}
    assert "three independent non-linear fits" in temperature["sd_meaning"] or "three independent" in temperature["sd_meaning"]
    assert "microtiter" in temperature["measured"]["culture_mode"] and "7.5 g/L glucose" in temperature["measured"]["medium"]
    assert temperature["status"] == "literature_measured"


def test_the_page_warning_gives_the_curve_values_next_to_the_papers_anaerobic_batch_rates() -> None:
    """The paper's Table 2 gives CEN.PK113-7D's anaerobic batch growth at 12, 30 and 39 °C as 0.051, 0.361 and 0.121 per
    hour; the warning says the plate-fitted curve (mu_opt 0.368 times the Rosso factor) gives 0.083 and 0.150 at 12 and 39."""
    temperature = load_environment_config()["temperature"]
    cardinals = working_cardinals(load_environment_config())
    mu_opt = temperature["mu_opt"]["value"]

    assert f"{mu_opt * ctmi(12.0, cardinals):.3f}" == "0.083" and f"{mu_opt * ctmi(39.0, cardinals):.3f}" == "0.150"
    assert "0.051 and 0.121" in temperature["mismatch"] and "0.083 and 0.150" in temperature["mismatch"]
    assert "outside the temperatures measured" in temperature["mismatch"]


def test_the_table_ranges_across_the_13_strains_are_the_min_and_max_of_its_rows() -> None:
    # The 13 Tmax values as printed in Table 1 (ADY1, ADY2, ADY3, ADY5, ADY6, ADY7, ADY8, ADY20, ADY21, ADY22, ADH30,
    # CEN.PK113-7D, Ethanol Red), read from the article's XML on Europe PMC (PMC7251540) on 2026-10-19.
    tmax_rows = [39.97, 41.58, 41.02, 40.61, 40.12, 39.98, 40.01, 39.97, 40.00, 39.98, 40.00, 41.21, 41.48]
    temperature = load_environment_config()["temperature"]

    assert temperature["T_max"]["range_across_13_strains_in_table_1"] == [min(tmax_rows), max(tmax_rows)]


def test_the_rosso_factor_is_one_at_the_optimum_and_zero_at_and_beyond_the_ends() -> None:
    cardinals = working_cardinals(load_environment_config())

    assert ctmi(cardinals.T_opt, cardinals) == pytest.approx(1.0, abs=1e-12)
    for outside in (cardinals.T_min, cardinals.T_max, cardinals.T_min - 5, cardinals.T_max + 5):
        assert ctmi(outside, cardinals) == 0.0
    assert 0.0 < ctmi(20.0, cardinals) < 1.0


def test_at_the_temperature_the_growth_rate_was_measured_the_batch_is_the_unscaled_batch() -> None:
    params = params_from_config(load_kinetics_config())
    env = _env()
    conditions = Conditions(env.mu_max_reference_T, 100.0, 0.1, 72.0)

    scaled = simulate_conditions(conditions, params, env)
    unscaled = simulate_batch(S0=100.0, X0=0.1, t_end=72.0, params=params, n_points=len(scaled.t))

    assert apply_temperature(params, env.mu_max_reference_T, env.cardinals, env.mu_max_reference_T).mu_max == params.mu_max
    assert scaled.ethanol == pytest.approx(unscaled.ethanol, abs=1e-12)
    assert scaled.mu[0] == pytest.approx(unscaled.mu[0], abs=1e-15)


def test_at_the_optimum_the_growth_rate_is_the_reference_rate_divided_by_the_factor_at_the_reference_temperature() -> None:
    params = params_from_config(load_kinetics_config())
    env = _env()

    at_optimum = simulate_conditions(Conditions(env.cardinals.T_opt, 100.0, 0.1, 72.0), params, env)
    at_reference = simulate_conditions(Conditions(env.mu_max_reference_T, 100.0, 0.1, 72.0), params, env)

    # The starting sugar and ethanol are the same, so the ratio of the two starting growth rates is the ratio of mu_max.
    assert at_optimum.mu[0] / at_reference.mu[0] == pytest.approx(1.0 / ctmi(env.mu_max_reference_T, env.cardinals), rel=1e-9)
    assert math.isclose(ctmi(env.cardinals.T_opt, env.cardinals), 1.0, abs_tol=1e-12)


def test_the_temperature_still_changes_only_growth_speed_with_the_strain_fit() -> None:
    params = params_from_config(load_kinetics_config())
    env = _env()

    cooler = simulate_conditions(Conditions(25.0, 100.0, 0.1, 168.0), params, env)
    optimum = simulate_conditions(Conditions(30.0, 100.0, 0.1, 168.0), params, env)

    assert cooler.ethanol[-1] == pytest.approx(optimum.ethanol[-1], rel=1e-3)
    assert cooler.mu[0] < optimum.mu[0]

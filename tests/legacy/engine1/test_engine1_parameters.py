"""Engine 1's cited kinetic parameter set - issues #13 and its follow-up.

A good test here asserts only on what the data module exposes: that every
parameter carries a citation, source location, strain, substrate and a
note; that a "gap" parameter (none remain as of this pass, but the
mechanism stays exercised) has no numeric value and says what was
searched; that a "verified" parameter carries either a fitted value or a
measured range; and that the date-waste validation target is present with
its citation and reported optimum. No test asserts on a chosen number
beyond what the research document verified, since those numbers may still
change if a source is later corrected.
"""

from legacy.engine1.parameters import (
    DATE_WASTE_VALIDATION_TARGET,
    ENGINE1_PARAMETERS,
    gaps,
    verified,
)

REQUIRED_PARAMETER_SYMBOLS = {
    "mu_max",
    "v_max",
    "Ks",
    "Ks_prime",
    "omega",
    "omega_prime",
    "P_crit_growth",
    "P_crit_production",
    "Yxs",
    "Yps",
    "T_min",
    "T_opt",
    "T_max",
}


def test_every_ghose_tyagi_and_cardinal_temperature_parameter_is_present():
    symbols = {p.symbol for p in ENGINE1_PARAMETERS}
    assert symbols == REQUIRED_PARAMETER_SYMBOLS


def test_every_parameter_carries_its_own_citation_and_provenance():
    for parameter in ENGINE1_PARAMETERS:
        assert parameter.citation, parameter.symbol
        assert parameter.source_location, parameter.symbol
        assert parameter.strain, parameter.symbol
        assert parameter.substrate, parameter.symbol
        assert parameter.note, parameter.symbol
        assert parameter.unit, parameter.symbol


def test_gap_parameters_have_no_numeric_value_and_name_what_was_searched():
    for parameter in gaps():
        assert parameter.value is None
        assert parameter.measured_range is None
        assert "GAP" in parameter.note


def test_verified_parameters_carry_a_fitted_value_or_a_measured_range():
    for parameter in verified():
        assert parameter.value is not None or parameter.measured_range is not None
        if parameter.measured_range is not None:
            low, high = parameter.measured_range
            assert low < high


def test_cardinal_temperatures_are_verified_as_a_range_not_a_fitted_value():
    verified_symbols = {p.symbol for p in verified()}
    assert {"T_min", "T_opt", "T_max"} <= verified_symbols
    for symbol in ("T_min", "T_opt", "T_max"):
        parameter = next(p for p in ENGINE1_PARAMETERS if p.symbol == symbol)
        assert parameter.value is None
        assert parameter.measured_range is not None


def test_ghose_tyagi_kinetics_are_verified_fitted_values_not_gaps():
    verified_symbols = {p.symbol for p in verified()}
    ghose_tyagi_symbols = {
        "mu_max",
        "v_max",
        "Ks",
        "Ks_prime",
        "omega",
        "omega_prime",
        "P_crit_growth",
        "P_crit_production",
        "Yxs",
        "Yps",
    }
    assert ghose_tyagi_symbols <= verified_symbols
    for symbol in ghose_tyagi_symbols:
        parameter = next(p for p in ENGINE1_PARAMETERS if p.symbol == symbol)
        assert parameter.value is not None


def test_no_parameter_note_claims_it_was_fitted_to_project_data():
    for parameter in ENGINE1_PARAMETERS:
        assert "our own yield" not in parameter.note
        assert "fitted to this project" not in parameter.note


def test_ghose_tyagi_parameters_state_the_strain_and_substrate_mismatch():
    for symbol in ("mu_max", "v_max", "Ks", "omega", "P_crit_growth", "Yxs", "Yps"):
        parameter = next(p for p in ENGINE1_PARAMETERS if p.symbol == symbol)
        assert "differ" in parameter.note
        assert "date" in parameter.note


def test_date_waste_validation_target_is_present_and_verified():
    target = DATE_WASTE_VALIDATION_TARGET
    assert target.doi == "10.1002/fsn3.2175"
    assert "Ahmad" in target.citation
    assert target.temperature_c == 30.0
    assert target.duration_range_hours == (36.0, 72.0)
    assert target.duration_hours in range(36, 73)


def test_validation_target_temperature_is_inside_the_cardinal_topt_range():
    topt = next(p for p in ENGINE1_PARAMETERS if p.symbol == "T_opt")
    assert topt.measured_range is not None
    low, high = topt.measured_range
    assert low <= DATE_WASTE_VALIDATION_TARGET.temperature_c <= high


def test_only_three_of_five_validation_conditions_are_independently_verified():
    target = DATE_WASTE_VALIDATION_TARGET
    assert target.independently_verified_fields() == {
        "temperature_c",
        "inoculum_percent",
        "duration_range_hours",
    }
    assert target.temperature_independently_verified is True
    assert target.inoculum_independently_verified is True
    assert target.duration_independently_verified is True


def test_ph_and_sugar_are_flagged_as_secondhand_azhar_citations_not_ahmads_own():
    target = DATE_WASTE_VALIDATION_TARGET
    assert target.ph_independently_verified is False
    assert target.initial_sugar_independently_verified is False
    assert "Azhar" in target.note

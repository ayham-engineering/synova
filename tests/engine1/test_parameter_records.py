"""Every parameter record holds the conditions it was measured under and how far it was checked.

The expected values below are what the sources say, read by hand from the primary text on 2026-10-19:
Pagliardini et al. (2010), Table 3 column WT (PMC2887396); Boender et al. (2009), abstract (PMID 19592533);
Zentou et al. (2021), Results (PMC7906595); Luong (1985) and Thatipamala et al. (1992), abstracts (PMIDs 18553670
and 18601115); Lip et al. (2020), section 3.1 (PMC7251540). They are not outputs of the engine, so a change to the
config that disagrees with the source fails here. A defect case is built inside a test from a real record with one
field removed.
"""

from __future__ import annotations

import copy
from typing import Any

import pytest

from engine1.parameters import (
    CONDITION_FIELDS,
    VERIFICATION_LEVELS,
    load_checked_kinetics_config,
    load_environment_config,
    load_kinetics_config,
    record_problems,
)

PAGLIARDINI = ("mu_max", "Pmax_x", "Yxs", "Yps", "Ygs")


def _records() -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = load_checked_kinetics_config()["parameters"]
    return records


def test_every_parameter_record_is_complete() -> None:
    config = load_kinetics_config()

    assert set(config["parameters"]) >= set(PAGLIARDINI) | {"Ks", "Ki_S", "m_s", "Pmax_p", "n_x", "n_p", "kd"}
    for key, spec in config["parameters"].items():
        assert record_problems(key, spec) == [], key
    assert load_checked_kinetics_config() is not None


def test_the_temperature_record_is_complete() -> None:
    temperature = load_environment_config()["temperature"]

    assert record_problems("temperature", {**temperature, "value": 0, "unit": "°C", "status": "x", "uncertainty": {}, "source": "x"}) == []


def test_a_record_with_a_missing_condition_is_refused_in_a_sentence() -> None:
    broken = copy.deepcopy(_records()["Ks"])
    broken["measured"]["pH"] = ""
    del broken["location"]

    problems = record_problems("Ks", broken) + record_problems("Ks", {**broken, "location": "x"})

    assert any("no 'location'" in p for p in problems)
    assert any("'pH' is empty" in p for p in problems)


def test_an_unknown_verification_level_is_refused() -> None:
    broken = copy.deepcopy(_records()["Ks"])
    broken["verification"]["level"] = "looked fine"

    assert any("verification level" in p for p in record_problems("Ks", broken))


def test_each_record_names_all_six_conditions_and_a_known_level() -> None:
    for key, spec in _records().items():
        assert tuple(spec["measured"]) == CONDITION_FIELDS, key
        assert spec["verification"]["level"] in VERIFICATION_LEVELS, key


@pytest.mark.parametrize(
    "key,value,spread",
    [("mu_max", 0.35, 0.02), ("Yxs", 0.093, 0.006), ("Yps", 0.43, 0.005), ("Pmax_x", 87.0, 3.0)],
)
def test_the_pagliardini_values_and_spreads_are_those_of_table_3_column_wt(key: str, value: float, spread: float) -> None:
    spec = _records()[key]

    assert spec["value"] == value
    assert spec["uncertainty"] == {"kind": "sd", "value": spread}
    assert "Table 3" in spec["location"] and "WT" in spec["location"]


def test_the_glycerol_yield_carries_no_spread_because_the_table_prints_an_impossible_one() -> None:
    spec = _records()["Ygs"]

    assert spec["value"] == 0.013
    assert spec["uncertainty"] == {"kind": "none"}
    assert "13 mg/g" in spec["location"] and "0.013 g/g" in spec["location"]


@pytest.mark.parametrize("key", PAGLIARDINI)
def test_every_pagliardini_value_says_it_came_from_an_aerated_fed_batch_and_warns_about_it(key: str) -> None:
    spec = _records()[key]

    assert "CEN.PK113-7D" in spec["measured"]["strain"]
    assert "Aerated" in spec["measured"]["aeration"]
    assert "Fed-batch" in spec["measured"]["culture_mode"]
    assert spec["measured"]["pH"].startswith("4") and spec["measured"]["temperature"] == "30 °C"
    assert "one closed batch with no air" in spec["mismatch"]
    assert spec["verification"]["level"] == "full_text"


def test_the_glycerol_yield_is_the_whole_run_value_and_the_yield_note_gives_the_phases() -> None:
    assert "not the growth phase" in _records()["Ygs"]["note"]
    assert "growth-phase value is 0.41" in _records()["Yps"]["mismatch"]


def test_the_maintenance_value_converts_the_published_millimoles_to_grams() -> None:
    spec = _records()["m_s"]

    assert spec["value"] == pytest.approx(0.50 * 180.156 / 1000, abs=5e-5)
    assert "0.50 mmol" in spec["location"]
    assert spec["verification"]["level"] == "abstract_only"
    assert "not read directly" in spec["measured"]["temperature"]


def test_sources_read_only_in_abstract_say_so_and_do_not_invent_their_conditions() -> None:
    for key, strain in (("Ki_S", "not stated"), ("Pmax_p", "ATCC 4126")):
        spec = _records()[key]
        assert spec["verification"]["level"] == "abstract_only", key
        assert strain in spec["measured"]["strain"], key
        assert spec["measured"]["pH"] == "Not stated in the abstract", key
        assert spec["measured"]["medium"] == "Not stated in the abstract", key


def test_the_exponents_are_supported_only_by_an_abstract_that_names_another_strain_and_kd_has_no_source() -> None:
    assert _records()["kd"]["verification"]["level"] == "no_source"
    for key in ("n_x", "n_p"):
        spec = _records()[key]
        assert spec["status"] == "assumption", key
        assert spec["verification"]["level"] == "abstract_only", key
        assert "refused access" in spec["verification"]["how"], key
        assert "NRRL-Y-132" in spec["measured"]["strain"], key
        assert "NRRL-Y-132" in spec["mismatch"], key
    assert "different quantity" in _records()["n_p"]["note"]


def test_the_four_modelling_choices_stay_assumptions_and_point_to_the_search_log() -> None:
    for key in ("Ki_S", "n_x", "n_p", "kd"):
        spec = _records()[key]
        assert spec["status"] == "assumption", key
        assert "docs/research/engine1-modelling-choices-source-search.md" in spec["note"], key


def test_the_cardinal_temperatures_were_measured_in_microtiter_plates_with_air_not_in_chemostats() -> None:
    temperature = load_environment_config()["temperature"]

    assert "microtiter" in temperature["measured"]["culture_mode"]
    assert temperature["measured"]["aeration"] == "Aerobic"
    assert temperature["measured"]["medium"] == "Synthetic medium with 7.5 g/L glucose"
    assert temperature["verification"]["level"] == "full_text"
    assert not any("measured on growth in chemostats" in item for item in temperature["limitations"])
    assert temperature["T_min"]["range_across_13_strains_in_table_1"] == [1.45, 7.78]
    assert temperature["T_opt"]["range_across_13_strains_in_table_1"] == [29.17, 35.26]
    assert temperature["T_max"]["range_across_13_strains_in_table_1"] == [39.97, 41.58]


def test_a_value_with_no_recorded_mismatch_has_conditions_that_are_not_applicable() -> None:
    for key, spec in _records().items():
        if spec["mismatch"] is None:
            assert spec["status"] == "assumption", key
            assert spec["measured"]["strain"].startswith("Not applicable"), key

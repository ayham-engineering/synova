"""Port fidelity: the Python port reproduces the prototype's reference output.

This is port fidelity and not validation. It shows that the Python port
computes what the team's earlier Python model (synova-platform, as carried into
the synova-v7 browser prototype) computed. It says nothing about whether
either matches a real fermentation; engine validation is a separate,
pre-registered comparison with an independent published fermentation.

Reference. prototype_reference_batch_72h.csv is the output of the team's
original Python model (simulate_batch with S0 = 100 g/L, X0 = 0.1 g/L, 72 h,
289 points, the prototype's default parameters, Radau), copied unchanged from
synova-v7's data/reference/fermentation_batch_simulation.csv. It is model
output, not measured data, and it is used here only as the value the port must
reproduce. Source and licence: the team's synova-v7, Apache-2.0. SHA-256
d4345ca1987e5192b0c27a36309d61ab3919d824828ef9d37a0ccfa19ff10f74.

Tolerances, fixed before the first run and never loosened: every one of the
289 points of every series must be within 1e-5 absolute (g/L) of the reference,
and the mass accounting must hold to 1e-6 relative. If Radau does not meet them
that is reported before any other method is tried.
"""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path

import numpy as np
import pytest

from engine1.parameters import load_kinetics_config, params_from_config
from engine1.simulate import SOLVER_METHOD, TimeCourse, simulate_batch

REFERENCE = Path(__file__).parent / "fixtures" / "prototype_reference_batch_72h.csv"
REFERENCE_SHA256 = "d4345ca1987e5192b0c27a36309d61ab3919d824828ef9d37a0ccfa19ff10f74"

ABSOLUTE_TOLERANCE = 1e-5
MASS_RELATIVE_TOLERANCE = 1e-6

# Reference column -> TimeCourse field.
SERIES = {
    "biomass_g_L": "biomass",
    "glucose_g_L": "sugar",
    "ethanol_g_L": "ethanol",
    "glycerol_g_L": "glycerol",
    "co2_cum_g": "co2",
    "glucose_consumed_cum_g": "sugar_consumed",
    "mu_h-1": "mu",
}


def _reference() -> dict[str, np.ndarray]:
    with REFERENCE.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    return {key: np.array([float(r[key]) for r in rows]) for key in rows[0]}


@pytest.fixture(scope="module")
def port() -> TimeCourse:
    params = params_from_config(load_kinetics_config())
    return simulate_batch(S0=100.0, X0=0.1, t_end=72.0, params=params, n_points=289)


def test_the_reference_file_is_the_one_the_tolerances_were_set_for() -> None:
    assert hashlib.sha256(REFERENCE.read_bytes()).hexdigest() == REFERENCE_SHA256
    assert len(_reference()["time_h"]) == 289


def test_port_fidelity_uses_the_solver_the_reference_was_made_with() -> None:
    assert SOLVER_METHOD == "Radau"


def test_port_fidelity_time_grid_matches_at_all_289_points(port: TimeCourse) -> None:
    assert np.max(np.abs(port.t - _reference()["time_h"])) < 1e-12


@pytest.mark.parametrize(("column", "field"), SERIES.items())
def test_port_fidelity_every_point_within_1e5_absolute(column: str, field: str, port: TimeCourse) -> None:
    difference = np.abs(getattr(port, field) - _reference()[column])
    assert difference.max() <= ABSOLUTE_TOLERANCE, (
        f"{column}: worst difference {difference.max():.3e} at t = {port.t[int(difference.argmax())]:g} h"
    )


def test_port_fidelity_mass_accounting_holds_to_1e6_relative(port: TimeCourse) -> None:
    """The sugar that left the broth equals the sugar the uptake integral
    counted, at every point after the start."""
    dropped = port.sugar[0] - port.sugar[1:]
    counted = port.sugar_consumed[1:]
    assert np.max(np.abs(counted - dropped) / dropped) <= MASS_RELATIVE_TOLERANCE
    reference = _reference()
    ref_dropped = reference["glucose_g_L"][0] - reference["glucose_g_L"][1:]
    assert np.max(np.abs(reference["glucose_consumed_cum_g"][1:] - ref_dropped) / ref_dropped) <= MASS_RELATIVE_TOLERANCE

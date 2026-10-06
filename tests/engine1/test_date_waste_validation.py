"""Date-waste validation test - issue #18.

Checks Engine 1's ranking against the one independent published result
for date-palm-waste fermentation: Ahmad et al. (2021), the paper behind
`engine1.parameters.DATE_WASTE_VALIDATION_TARGET`. This is Engine 1's
counterpart to checking a contrast's direction against a gene known to
be deleted (ENGINEERING_v2.md, cycle 11) - a pipeline is tested against a
known answer before it is trusted on an unknown one. Date waste is the
target application, not the team's tested process (a sucrose medium), so
this is a target-application check, not a check against the team's own data.

Per issue #13's second full-text read, only three of the paper's five
reported conditions are the paper's own independent result: temperature
(30 C), inoculum size (25%), and the 36-72 h active fermentation window.
pH and initial sugar concentration are Azhar et al. (2017) values cited
*inside* Ahmad 2021, never independently tested by Ahmad 2021 itself, and
are excluded here - see `DATE_WASTE_VALIDATION_TARGET.
independently_verified_fields()`.

This test must not be made to pass by tuning a kinetic parameter. Run
against the current, cited Ghose-Tyagi parameter set, the model's own
predicted optimum does not land near the published one (see
ENGINEERING_v2.md cycle 19 for the full finding) - a fact about the
parameter set, not a bug in this test. It is marked `xfail(strict=True)`
for exactly that reason: it must keep failing until a parameter change is
independently justified by a primary source, and an unexpected pass is a
signal to investigate (a parameter may have been tuned to force
agreement), not a result to welcome quietly.
"""

import pytest
from fastapi.testclient import TestClient

from engine1.parameters import DATE_WASTE_VALIDATION_TARGET as TARGET
from tests.engine1.conftest import VALID_GRID_SPECIFICATION

VERIFIED_FIELDS = TARGET.independently_verified_fields()


def _grid_with(**overrides) -> dict:
    grid = {k: dict(v) if isinstance(v, dict) else v for k, v in VALID_GRID_SPECIFICATION.items()}
    grid.update(overrides)
    return grid


def test_only_temperature_inoculum_and_duration_are_independently_verified():
    """Guards against this test (or a future edit to it) attributing pH
    or initial sugar concentration to Ahmad 2021 - those are Azhar et
    al. (2017)'s figures, cited inside Ahmad 2021 but never independently
    tested by it."""
    assert VERIFIED_FIELDS == {"temperature_c", "duration_range_hours", "inoculum_percent"}


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Genuine finding, not a test bug: the model's predicted optimum "
        "over the cited cardinal-temperature range does not land near "
        "Ahmad et al. (2021)'s published 30C/25% optimum - see "
        "ENGINEERING_v2.md cycle 19. Must not be resolved by tuning a "
        "kinetic parameter."
    ),
)
@pytest.mark.parametrize("duration_hours", TARGET.duration_range_hours)
def test_conditions_near_the_published_date_waste_optimum_rank_at_the_top(
    client: TestClient, duration_hours: float
):
    # Sugar concentration is not an independently-verified field of this
    # target, so it is held at a single fixed level rather than searched
    # or asserted on; only the three verified fields drive this check.
    grid = _grid_with(
        temperature_c={"low": 25.0, "high": 35.0, "step": 2.5},
        initial_sugar_g_per_100g={"low": 20.0, "high": 21.0, "step": 1.0},
        inoculum_percent={"low": 5.0, "high": 50.0, "step": 5.0},
        duration_hours=duration_hours,
    )
    body = client.post("/runs", json=grid).json()
    top = body["ranking"][0]

    assert abs(top["temperature_c"] - TARGET.temperature_c) <= 2.5
    assert abs(top["inoculum_percent"] - TARGET.inoculum_percent) <= 10.0

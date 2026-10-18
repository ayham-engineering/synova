"""A characterisation of the retired Engine 1's mass accounting.

This test records a finding about the retired engine: with 120 g/L of sugar,
0.5 g/L of starting yeast and 72 hours, the engine accounts for only about
45 to 60% of the sugar it consumes as yeast, ethanol and the carbon dioxide
made with that ethanol, at the temperatures where the fermentation finishes.
Its ethanol yield comes to 0.20 to 0.29 g/g, against the 0.47 g/g the engine
cites and the 0.511 g/g chemical maximum.

It exists so that the figures shown on Engine 1's holding page and written in
the engineering log (cycle 22) are re-derived from the retired engine itself
and cannot drift from it. It is never used to judge the replacement engine,
which has its own checks. If this test fails, the retired code has changed,
and the recorded file (engine1/retirement_findings.json) must be regenerated
with `python -m legacy.measure_closure` and the log updated with the reason.

The conditions (120 g/L, 0.5 g/L, 72 h) are the team's choice for the check,
not taken from a paper. The figures are model output, not measurements of a
real fermentation.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from legacy.measure_closure import RECORDED_FINDING, measure

# Both sides are rounded to four decimals, so a change in the last digit from
# a different numerical library version is not a change in the finding.
TOLERANCE = 5e-4


@pytest.fixture(scope="module")
def recorded() -> dict[str, Any]:
    return json.loads(RECORDED_FINDING.read_text(encoding="utf-8"))


def test_the_recorded_finding_still_matches_what_the_retired_engine_produces(recorded: dict[str, Any]) -> None:
    fresh = measure()

    assert fresh["conditions"] == recorded["conditions"]
    assert fresh["cited_ethanol_yield_g_per_g"] == recorded["cited_ethanol_yield_g_per_g"]
    assert len(fresh["runs"]) == len(recorded["runs"]) >= 4
    for now, then in zip(fresh["runs"], recorded["runs"], strict=True):
        assert now["temperature_c"] == then["temperature_c"]
        assert now["finished"] == then["finished"], now["temperature_c"]
        for key in (
            "sugar_left_g_per_l",
            "ethanol_g_per_l",
            "yeast_made_g_per_l",
            "ethanol_yield_g_per_g",
            "sugar_mass_accounted_for",
        ):
            assert now[key] == pytest.approx(then[key], abs=TOLERANCE), (now["temperature_c"], key)


def test_where_the_fermentation_finishes_the_retired_engine_loses_track_of_sugar(
    recorded: dict[str, Any],
) -> None:
    finished = [run for run in recorded["runs"] if run["finished"]]

    assert len(finished) >= 4, "the finding rests on at least four temperatures"
    for run in finished:
        assert run["sugar_mass_accounted_for"] < 0.65, run
        assert run["ethanol_yield_g_per_g"] < recorded["cited_ethanol_yield_g_per_g"], run


def test_at_the_hottest_temperature_the_fermentation_stalls_and_is_left_out_of_the_summary(
    recorded: dict[str, Any],
) -> None:
    stalled = [run for run in recorded["runs"] if not run["finished"]]

    assert [run["temperature_c"] for run in stalled] == [40.0]
    assert stalled[0]["sugar_left_g_per_l"] > 1.0

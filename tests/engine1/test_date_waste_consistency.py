"""Date-waste consistency check against Ahmad et al. 2021, at the HTTP seam.

A qualitative consistency check against the only published date-waste study
(Ahmad et al. 2021, Food Science & Nutrition 9(4):2066-2074, DOI
10.1002/fsn3.2175, open access). It is not validation. Its levels, modelling
choices and pass criterion were written in docs/ENGINEERING_v2.md (cycle 22,
"Pre-registration, step 10") and committed before this file was run; nothing
here may be edited after a result. Levels: temperatures 30, 35, 40 °C from the
paper's text and 25 °C read from the axis of its Fig. 1; inoculum 5 to 50% in
steps of 5 from its Table 2. Declared modelling choices: sugar 200 g/L, seed
culture 5 g/L. Licence: the paper is open access; its licence was not checked, and none of its data is copied, only the condition levels it reports. The recorded result file holds the model's own output. No data file is used: every input is a condition typed into the
page's form.

A temperature pass would not be independent evidence, because the ranking
mostly reflects the cardinal-temperature input (about 30 °C for CEN.PK113-7D).
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from functools import lru_cache

import pytest
from fastapi.testclient import TestClient

from shell.app import app
from tests.conftest import ENGINE2_REFERENCE_DATA_PATHS


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    mp = pytest.MonkeyPatch()
    for variable, path in ENGINE2_REFERENCE_DATA_PATHS.items():
        mp.setenv(variable, path)
    yield TestClient(app)
    mp.undo()


TEMPERATURES_C = (25.0, 30.0, 35.0, 40.0)
INOCULUM_PERCENT = tuple(range(5, 55, 5))
SUGAR_G_PER_L = 200.0
SEED_CULTURE_G_PER_L = 5.0
PUBLISHED_TEMPERATURE_C = 30.0
PUBLISHED_INOCULUM_PERCENT = 25.0
TEMPERATURE_TOLERANCE_C = 2.5
INOCULUM_TOLERANCE_POINTS = 10.0
FLAT_TOLERANCE = 0.005


def _ethanol_at_harvest(client: TestClient, temperature: float, percent: int, hours: int) -> float:
    reply = client.post(
        "/engine1/",
        data={
            "temperature_c": f"{temperature:g}",
            "initial_sugar_g_per_l": f"{SUGAR_G_PER_L:g}",
            "inoculum_g_per_l": f"{percent / 100 * SEED_CULTURE_G_PER_L:g}",
            "duration_hours": str(hours),
            "draws": "20",
        },
    )
    assert reply.status_code == 200, reply.text[:300]
    found = re.search(r'data-r="ethanol_g_per_l">([^<]+)<', reply.text)
    assert found, "the time-course readout has no ethanol value"
    return float(found.group(1))


_cache: dict[int, dict[tuple[float, int], float]] = {}


def _sweep(client: TestClient, hours: int) -> dict[tuple[float, int], float]:
    if hours not in _cache:
        _cache[hours] = {
            (t, p): _ethanol_at_harvest(client, t, p, hours) for t in TEMPERATURES_C for p in INOCULUM_PERCENT
        }
    return _cache[hours]


def _verdict(table: dict[tuple[float, int], float]) -> tuple[bool, str]:
    high, low = max(table.values()), min(table.values())
    if high <= 0 or (high - low) / high < FLAT_TOLERANCE:
        return False, "flat objective"
    top = [k for k, v in table.items() if v == high]
    ok = all(
        abs(t - PUBLISHED_TEMPERATURE_C) <= TEMPERATURE_TOLERANCE_C
        and abs(p - PUBLISHED_INOCULUM_PERCENT) <= INOCULUM_TOLERANCE_POINTS
        for t, p in top
    )
    return ok, f"top {len(top)} condition(s) at {high} g/L: {top}"


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Pre-registered consistency check (cycle 22, step 10). If this fails it is a finding, recorded in "
        "ENGINEERING_v2.md; no parameter, level or tolerance is changed to make it pass."
    ),
)
@pytest.mark.parametrize("hours", [36, 72])
def test_top_ranked_condition_is_near_the_published_date_waste_optimum(client: TestClient, hours: int) -> None:
    ok, why = _verdict(_sweep(client, hours))
    assert ok, why


def test_the_page_shows_the_recorded_result_and_the_record_matches_a_fresh_run(client: TestClient) -> None:
    """The Engine 1 page reads engine1/date_waste_consistency.json; this keeps that file equal to the sweep."""
    import json

    from engine1.app import RECORDED_DATE_WASTE

    recorded = json.loads(RECORDED_DATE_WASTE.read_text("utf-8"))
    for harvest in recorded["harvests"]:
        table = _sweep(client, harvest["hours"])
        ok, _ = _verdict(table)
        high = max(table.values())
        assert harvest["passed"] == ok
        assert harvest["highest_ethanol_g_per_l"] == high
        assert harvest["top"] == [
            {"temperature_c": t, "inoculum_percent": p} for (t, p), v in table.items() if v == high
        ]
    page = client.get("/engine1/").text
    assert 'id="date-waste-check"' in page
    assert "not validation" in page
    assert "11.4" in page and "15% v/v" in page

"""Engine 1's grid sweep, response surface, ranking and time-course -
issue #16.

Assertions are on what a caller posts and what comes back over HTTP: the
grid specification and the run's response surface, ranking and
time-course. Nothing here names the ODE, the integrator, the sweep, or
any internal function.
"""

from fastapi.testclient import TestClient

from tests.legacy.engine1.conftest import VALID_GRID_SPECIFICATION


def _grid_with(**overrides) -> dict:
    grid = {k: dict(v) if isinstance(v, dict) else v for k, v in VALID_GRID_SPECIFICATION.items()}
    grid.update(overrides)
    return grid


def test_the_response_surface_has_one_point_per_grid_combination(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    # 3 temperatures x 3 sugar levels x 3 inoculum sizes
    assert len(body["response_surface"]) == 27


def test_titer_yield_and_productivity_are_all_present_as_separate_numbers(
    client: TestClient,
):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    for point in body["response_surface"]:
        assert isinstance(point["titer_g_per_l"], (int, float))
        assert isinstance(point["yield_g_per_g"], (int, float))
        assert isinstance(point["productivity_g_per_l_per_h"], (int, float))


def test_no_point_in_the_surface_or_ranking_carries_a_weighted_composite_field(
    client: TestClient,
):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    known_fields = {
        "temperature_c",
        "initial_sugar_g_per_100g",
        "inoculum_percent",
        "titer_g_per_l",
        "yield_g_per_g",
        "productivity_g_per_l_per_h",
        "residual_sugar_g_per_l",
        "stalled",
    }
    for point in body["response_surface"] + body["ranking"]:
        assert set(point.keys()) == known_fields


def test_the_ranking_is_ordered_by_titer_descending(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    titers = [point["titer_g_per_l"] for point in body["ranking"]]
    assert titers == sorted(titers, reverse=True)


def test_the_ranking_contains_every_surface_point(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    assert len(body["ranking"]) == len(body["response_surface"])


def test_the_time_course_carries_sugar_biomass_and_ethanol_together(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    for row in body["time_course"]:
        assert "sugar_g_per_l" in row
        assert "biomass_g_per_l" in row
        assert "ethanol_g_per_l" in row
        assert "time_hours" in row


def test_the_time_course_is_for_the_top_ranked_point(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    top = body["ranking"][0]
    time_course = body["time_course"]
    assert time_course[0]["ethanol_g_per_l"] == 0.0
    assert time_course[-1]["ethanol_g_per_l"] == top["titer_g_per_l"]


def test_the_time_course_runs_to_the_fixed_horizon(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    assert body["time_course"][-1]["time_hours"] == VALID_GRID_SPECIFICATION["duration_hours"]


def test_a_longer_horizon_changes_the_top_ranked_titer(client: TestClient):
    short = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    long = client.post("/runs", json=_grid_with(duration_hours=120.0)).json()
    assert long["ranking"][0]["titer_g_per_l"] != short["ranking"][0]["titer_g_per_l"]


def test_two_runs_of_an_identical_request_return_identical_results(client: TestClient):
    first = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    second = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    assert first["response_surface"] == second["response_surface"]
    assert first["ranking"] == second["ranking"]
    assert first["time_course"] == second["time_course"]


def test_a_coarse_and_a_fine_grid_over_the_same_bounds_agree_on_the_top_region(
    client: TestClient,
):
    coarse = client.post(
        "/runs",
        json=_grid_with(
            temperature_c={"low": 25.0, "high": 35.0, "step": 10.0},
            initial_sugar_g_per_100g={"low": 20.0, "high": 40.0, "step": 20.0},
            inoculum_percent={"low": 10.0, "high": 30.0, "step": 20.0},
        ),
    ).json()
    fine = client.post(
        "/runs",
        json=_grid_with(
            temperature_c={"low": 25.0, "high": 35.0, "step": 2.5},
            initial_sugar_g_per_100g={"low": 20.0, "high": 40.0, "step": 5.0},
            inoculum_percent={"low": 10.0, "high": 30.0, "step": 5.0},
        ),
    ).json()

    coarse_top = coarse["ranking"][0]
    fine_top = fine["ranking"][0]
    assert coarse_top["temperature_c"] == fine_top["temperature_c"]
    assert coarse_top["initial_sugar_g_per_100g"] == fine_top["initial_sugar_g_per_100g"]
    assert coarse_top["inoculum_percent"] == fine_top["inoculum_percent"]


def test_the_notes_block_is_still_present_and_unchanged_in_shape(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    assert body["notes"]["parameters"]
    assert body["notes"]["enforced_bounds"]
    assert len(body["notes"]["limitations"]) == 5  # three model limitations + validation failure + modelling choices (#43)


def test_residual_sugar_is_summarised_at_every_grid_point(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    for point in body["response_surface"]:
        assert isinstance(point["residual_sugar_g_per_l"], (int, float))


def test_the_time_course_shows_whether_the_top_ranked_run_completed(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    assert "sugar_g_per_l" in body["time_course"][-1]


def test_a_completed_fermentation_is_not_reported_as_a_stall(client: TestClient):
    grid = _grid_with(
        initial_sugar_g_per_100g={"low": 5.0, "high": 6.0, "step": 1.0},
        inoculum_percent={"low": 20.0, "high": 21.0, "step": 1.0},
        temperature_c={"low": 30.0, "high": 31.0, "step": 1.0},
        duration_hours=72.0,
    )
    body = client.post("/runs", json=grid).json()
    point = next(
        p
        for p in body["response_surface"]
        if p["initial_sugar_g_per_100g"] == 5.0
        and p["inoculum_percent"] == 20.0
        and p["temperature_c"] == 30.0
    )
    assert point["stalled"] is False
    assert point["residual_sugar_g_per_l"] < 1.0


def test_a_high_sugar_condition_that_stalls_is_distinguishable_from_a_completed_run(
    client: TestClient,
):
    stalled_grid = _grid_with(
        initial_sugar_g_per_100g={"low": 80.0, "high": 81.0, "step": 1.0},
        inoculum_percent={"low": 20.0, "high": 21.0, "step": 1.0},
        temperature_c={"low": 30.0, "high": 31.0, "step": 1.0},
        duration_hours=96.0,
    )
    completed_grid = _grid_with(
        initial_sugar_g_per_100g={"low": 5.0, "high": 6.0, "step": 1.0},
        inoculum_percent={"low": 20.0, "high": 21.0, "step": 1.0},
        temperature_c={"low": 30.0, "high": 31.0, "step": 1.0},
        duration_hours=72.0,
    )

    def _first_point(body: dict) -> dict:
        return next(
            p
            for p in body["response_surface"]
            if p["inoculum_percent"] == 20.0 and p["temperature_c"] == 30.0
        )

    stalled_point = _first_point(client.post("/runs", json=stalled_grid).json())
    completed_point = _first_point(client.post("/runs", json=completed_grid).json())

    assert stalled_point["stalled"] is True
    assert stalled_point["residual_sugar_g_per_l"] > 0.4 * stalled_point["initial_sugar_g_per_100g"] * 10.0
    assert completed_point["stalled"] is False


def test_the_lumped_sugar_limitation_is_unchanged_and_phrased_as_an_absence_of_representation(
    client: TestClient,
):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    limitations = {item["key"]: item["statement"] for item in body["notes"]["limitations"]}
    statement = limitations["lumped_total_sugar"]
    assert "absence of representation" in statement
    assert "only ever mean ethanol" in statement


def test_a_run_over_the_full_bounded_grid_completes_quickly(client: TestClient):
    import time

    grid = _grid_with(
        temperature_c={"low": 5.0, "high": 39.0, "step": 2.0},
        initial_sugar_g_per_100g={"low": 20.0, "high": 40.0, "step": 5.0},
        inoculum_percent={"low": 5.0, "high": 50.0, "step": 5.0},
    )
    start = time.monotonic()
    response = client.post("/runs", json=grid)
    elapsed = time.monotonic() - start
    assert response.status_code == 200
    assert elapsed < 10.0

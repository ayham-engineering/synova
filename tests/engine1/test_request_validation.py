"""Engine 1 refuses requests it cannot support - issue #15.

Assertions are on the HTTP status code and response body only: no test
names an internal validator, schema class, or function.
"""

from fastapi.testclient import TestClient

VALID_GRID_SPECIFICATION = {
    "temperature_c": {"low": 25.0, "high": 35.0, "step": 5.0},
    "initial_sugar_g_per_100g": {"low": 20.0, "high": 40.0, "step": 10.0},
    "inoculum_percent": {"low": 10.0, "high": 30.0, "step": 10.0},
    "duration_hours": 72.0,
}


def _grid_with(**overrides) -> dict:
    grid = {k: dict(v) if isinstance(v, dict) else v for k, v in VALID_GRID_SPECIFICATION.items()}
    grid.update(overrides)
    return grid


def test_a_request_wholly_inside_the_bounds_succeeds_with_the_notes_block(client: TestClient):
    response = client.post("/runs", json=VALID_GRID_SPECIFICATION)
    assert response.status_code == 200
    body = response.json()
    assert body["notes"]["parameters"]
    assert body["notes"]["enforced_bounds"]
    assert body["notes"]["limitations"]


def test_temperature_reaching_outside_the_cited_range_is_rejected(client: TestClient):
    grid = _grid_with(temperature_c={"low": -10.0, "high": 35.0, "step": 5.0})
    response = client.post("/runs", json=grid)
    assert response.status_code == 400
    body = response.json()
    assert "temperature_c" in str(body)


def test_inoculum_reaching_outside_the_cited_range_is_rejected(client: TestClient):
    grid = _grid_with(inoculum_percent={"low": 1.0, "high": 60.0, "step": 10.0})
    response = client.post("/runs", json=grid)
    assert response.status_code == 400
    body = response.json()
    assert "inoculum_percent" in str(body)


def test_out_of_bounds_response_never_carries_a_success_status(client: TestClient):
    grid = _grid_with(temperature_c={"low": 100.0, "high": 200.0, "step": 5.0})
    response = client.post("/runs", json=grid)
    assert response.status_code == 400
    assert "response_surface" not in response.json()


def test_a_request_missing_a_required_variable_is_rejected_naming_it(client: TestClient):
    grid = _grid_with()
    del grid["inoculum_percent"]
    response = client.post("/runs", json=grid)
    assert response.status_code == 400
    assert "inoculum_percent" in str(response.json())


def test_a_request_missing_the_fixed_horizon_is_rejected_naming_it(client: TestClient):
    grid = _grid_with()
    del grid["duration_hours"]
    response = client.post("/runs", json=grid)
    assert response.status_code == 400
    assert "duration_hours" in str(response.json())


def test_a_non_positive_step_is_rejected(client: TestClient):
    grid = _grid_with(temperature_c={"low": 25.0, "high": 35.0, "step": 0.0})
    response = client.post("/runs", json=grid)
    assert response.status_code == 400


def test_inverted_bounds_are_rejected(client: TestClient):
    grid = _grid_with(temperature_c={"low": 35.0, "high": 25.0, "step": 5.0})
    response = client.post("/runs", json=grid)
    assert response.status_code == 400


def test_a_negative_fixed_horizon_is_rejected(client: TestClient):
    grid = _grid_with(duration_hours=-1.0)
    response = client.post("/runs", json=grid)
    assert response.status_code == 400

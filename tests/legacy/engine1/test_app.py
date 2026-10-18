"""Engine 1's HTTP surface - issue #14.

Assertions are on what a caller posts and what comes back over HTTP: the
grid specification and the run's notes block. Nothing here names an
internal function or the parameter table module directly - a reader who
never opens the repo should be able to follow these tests from the wire
format alone.
"""

from fastapi.testclient import TestClient

from tests.legacy.engine1.conftest import VALID_GRID_SPECIFICATION


def test_engine1_has_its_own_health_endpoint(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_posting_a_grid_specification_succeeds(client: TestClient):
    response = client.post("/runs", json=VALID_GRID_SPECIFICATION)
    assert response.status_code == 200


def test_response_surface_ranking_and_time_course_are_present(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    assert body["response_surface"]
    assert body["ranking"]
    assert body["time_course"]


def test_result_is_labelled_as_predicted_evidence(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    assert body["evidence_type"] == "predicted"


def test_every_kinetic_and_cardinal_temperature_parameter_is_echoed_with_a_citation(
    client: TestClient,
):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    parameters = body["notes"]["parameters"]

    expected_symbols = {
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
    assert {p["symbol"] for p in parameters} == expected_symbols
    for parameter in parameters:
        assert parameter["citation"], parameter["symbol"]


def test_enforced_bounds_for_all_three_decision_variables_are_present(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    bounds = body["notes"]["enforced_bounds"]

    variables = {b["variable"] for b in bounds}
    assert variables == {"temperature_c", "initial_sugar_g_per_100g", "inoculum_percent"}


def test_strain_mismatch_limitation_is_stated_in_full(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    limitations = {limitation["key"]: limitation["statement"] for limitation in body["notes"]["limitations"]}

    assert "strain_mismatch" in limitations
    assert "different strain" in limitations["strain_mismatch"]
    assert "relative ranking" in limitations["strain_mismatch"] or "rankings" in limitations["strain_mismatch"]


def test_temperature_independent_inhibition_limitation_is_stated_in_full(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    limitations = {limitation["key"]: limitation["statement"] for limitation in body["notes"]["limitations"]}

    statement = limitations["temperature_independent_inhibition"]
    # The earlier "molasses work found inhibition strengthens with
    # temperature" had no source in this repo (issue #43); the statement now
    # says only what the model does.
    assert "only the maximum specific growth rate varies" in statement
    assert "production rate does not vary with temperature" in statement


def test_lumped_sugar_limitation_is_phrased_as_an_absence_not_a_denial(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    limitations = {limitation["key"]: limitation["statement"] for limitation in body["notes"]["limitations"]}

    statement = limitations["lumped_total_sugar"]
    assert "cannot represent" in statement
    assert "not a claim that" in statement


def test_every_standing_limitation_is_present_on_every_run(client: TestClient):
    body = client.post("/runs", json=VALID_GRID_SPECIFICATION).json()
    keys = {limitation["key"] for limitation in body["notes"]["limitations"]}

    assert keys == {
        "validation_failure",
        "modelling_choices",
        "strain_mismatch",
        "temperature_independent_inhibition",
        "lumped_total_sugar",
    }

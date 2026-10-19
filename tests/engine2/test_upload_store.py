"""The pending-decision store, with the real sample names of the real counts file."""

from tests.engine2.real_fixtures import SAMPLES


def test_upload_then_fetch_round_trips_the_pending_decision(client):
    # Step 1 of the flow: parsing an upload leaves the user with a decision
    # still owed - here, a sample list awaiting role assignment.
    pending_decision = {"samples": SAMPLES[:5]}

    create_response = client.post("/uploads", json=pending_decision)
    assert create_response.status_code == 201
    upload_id = create_response.json()["upload_id"]

    # Step 2: a later request looks the decision back up by upload id.
    fetch_response = client.get(f"/uploads/{upload_id}")

    assert fetch_response.status_code == 200
    assert fetch_response.json() == pending_decision


def test_fetching_an_unknown_upload_id_is_a_404(client):
    response = client.get("/uploads/does-not-exist")

    assert response.status_code == 404


def test_each_upload_gets_a_distinct_id(client):
    first = client.post("/uploads", json={"samples": SAMPLES[:1]}).json()["upload_id"]
    second = client.post("/uploads", json={"samples": SAMPLES[1:2]}).json()["upload_id"]

    assert first != second

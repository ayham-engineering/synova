from pathlib import Path

FIXTURE = Path(__file__).parent / "fixtures" / "clean_standard_input_200x6.csv"


def _upload_fixture(client):
    with FIXTURE.open("rb") as f:
        return client.post(
            "/uploads/raw-counts",
            files={"file": ("counts.csv", f, "text/csv")},
        )


def test_uploading_raw_counts_returns_upload_id_and_full_sample_list(client):
    response = _upload_fixture(client)

    assert response.status_code == 201
    body = response.json()
    assert "upload_id" in body
    assert body["samples"] == ["s1", "s2", "s3", "s4", "s5", "s6"]


def test_checklist_renders_every_sample_with_no_role_pre_filled(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.get(f"/uploads/{upload_id}/checklist")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

    html = response.text
    for sample in ["s1", "s2", "s3", "s4", "s5", "s6"]:
        assert sample in html
    assert "checked" not in html.lower()


def test_submitting_a_valid_two_group_assignment_runs_deseq2_and_renders_html_table(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    roles = {
        "s1": "reference",
        "s2": "reference",
        "s3": "reference",
        "s4": "test",
        "s5": "test",
        "s6": "test",
    }

    response = client.post(f"/uploads/{upload_id}/roles", json=roles)

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

    html = response.text
    assert "<table" in html
    assert "YFIX001" in html
    assert "log2FoldChange" in html
    assert "Reference group: reference" in html
    assert "Test group: test" in html
    assert "test_vs_reference" in html
    assert "Filters applied by us: low_count_drop" in html


def test_excluded_samples_are_recorded_and_the_comparison_still_runs(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    roles = {
        "s1": "reference",
        "s2": "reference",
        "s3": "excluded",
        "s4": "test",
        "s5": "test",
        "s6": "excluded",
    }

    response = client.post(f"/uploads/{upload_id}/roles", json=roles)

    assert response.status_code == 200
    html = response.text
    assert "s3" in html
    assert "s6" in html


def test_rendered_table_has_one_row_per_gene(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    roles = {
        "s1": "reference",
        "s2": "reference",
        "s3": "reference",
        "s4": "test",
        "s5": "test",
        "s6": "test",
    }

    response = client.post(f"/uploads/{upload_id}/roles", json=roles)

    assert response.status_code == 200
    assert response.text.count("<tr>") == 201  # header row plus 200 gene rows


def test_submitting_to_an_unknown_upload_id_is_a_404(client):
    response = client.post(
        "/uploads/does-not-exist/roles",
        json={"s1": "reference", "s2": "test"},
    )

    assert response.status_code == 404

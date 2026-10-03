import re
from pathlib import Path

FIXTURE = Path(__file__).parent / "fixtures" / "clean_standard_input_200x6.csv"
DUPLICATE_IDS_FIXTURE = Path(__file__).parent / "fixtures" / "duplicate_sample_ids_2x3.csv"
NON_INTEGER_FIXTURE = Path(__file__).parent / "fixtures" / "non_integer_counts_2x2.csv"
LEGACY_FORMAT_FIXTURE = Path(__file__).parent / "fixtures" / "legacy_group_hint_2x3.csv"


def _upload_fixture(client, fixture: Path = FIXTURE):
    with fixture.open("rb") as f:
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
    assert 'id="ranked-genes"' in html
    assert "YFIX058" in html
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


def test_rendered_table_renders_the_ranked_gene_table(client):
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
    html = response.text
    assert 'id="ranked-genes"' in html
    # One row per gene passing the significance filter, each carrying a
    # real gene ID and a signed fold-change value - not merely a
    # container with no content.
    assert html.count("<tr>") == 34  # header row plus 33 significant genes
    assert "YFIX058" in html
    assert re.search(r"[+-]\d+\.\d\d \((up|down)\)", html)


def test_submitting_to_an_unknown_upload_id_is_a_404(client):
    response = client.post(
        "/uploads/does-not-exist/roles",
        json={"s1": "reference", "s2": "test"},
    )

    assert response.status_code == 404


def test_uploading_non_integer_counts_renders_a_readable_rejection_naming_the_column(client):
    response = _upload_fixture(client, NON_INTEGER_FIXTURE)

    assert response.status_code == 400
    assert "text/html" in response.headers["content-type"]
    html = response.text
    assert "rejected" in html.lower()
    assert "s1" in html


def test_uploading_duplicate_sample_ids_renders_a_readable_rejection_naming_the_duplicate(client):
    response = _upload_fixture(client, DUPLICATE_IDS_FIXTURE)

    assert response.status_code == 400
    assert "text/html" in response.headers["content-type"]
    assert "s1" in response.text


def test_uploading_a_legacy_format_file_renders_a_readable_rejection(client):
    response = _upload_fixture(client, LEGACY_FORMAT_FIXTURE)

    assert response.status_code == 400
    assert "text/html" in response.headers["content-type"]
    assert "not accepted" in response.text


def test_submitting_the_checklist_with_an_unassigned_sample_renders_a_readable_rejection(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    roles = {
        "s1": "reference",
        "s2": "reference",
        "s3": "test",
        "s4": "test",
        "s5": "test",
        # s6 left unassigned
    }

    response = client.post(f"/uploads/{upload_id}/roles", json=roles)

    assert response.status_code == 400
    assert "text/html" in response.headers["content-type"]
    assert "s6" in response.text


def test_checklist_rejection_preserves_the_roles_already_chosen(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    roles = {
        "s1": "reference",
        "s2": "reference",
        "s3": "test",
        "s4": "test",
        "s5": "test",
        # s6 left unassigned
    }

    response = client.post(f"/uploads/{upload_id}/roles", json=roles)

    html = response.text
    s1_row = html[html.index('name="s1"') : html.index('name="s2"')]
    assert 'value="reference" checked' in s1_row
    assert "checked" not in s1_row.replace('value="reference" checked', "", 1)
    s3_row = html[html.index('name="s3"') : html.index('name="s4"')]
    assert 'value="test" checked' in s3_row
    s6_row = html[html.index('name="s6"') :]
    assert "checked" not in s6_row


def test_submitting_a_checklist_with_an_undersized_reference_group_renders_a_readable_rejection(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    roles = {
        "s1": "reference",
        "s2": "excluded",
        "s3": "excluded",
        "s4": "test",
        "s5": "test",
        "s6": "test",
    }

    response = client.post(f"/uploads/{upload_id}/roles", json=roles)

    assert response.status_code == 400
    assert "text/html" in response.headers["content-type"]
    assert "reference" in response.text.lower()


def test_submitting_a_checklist_with_an_undersized_test_group_renders_a_readable_rejection(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    roles = {
        "s1": "reference",
        "s2": "reference",
        "s3": "reference",
        "s4": "test",
        "s5": "excluded",
        "s6": "excluded",
    }

    response = client.post(f"/uploads/{upload_id}/roles", json=roles)

    assert response.status_code == 400
    assert "text/html" in response.headers["content-type"]
    assert "test" in response.text.lower()

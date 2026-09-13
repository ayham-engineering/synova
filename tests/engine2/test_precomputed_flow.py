from pathlib import Path

FIXTURE = Path(__file__).parent / "fixtures" / "wide_multicontrast_5x2.csv"
NO_CONTRASTS_FIXTURE = Path(__file__).parent / "fixtures" / "no_recognisable_contrasts.csv"


def _upload_fixture(client, fixture: Path = FIXTURE):
    with fixture.open("rb") as f:
        return client.post(
            "/uploads/precomputed",
            files={"file": ("results.csv", f, "text/csv")},
        )


def test_uploading_precomputed_results_returns_upload_id_and_contrasts_found(client):
    response = _upload_fixture(client)

    assert response.status_code == 201
    body = response.json()
    assert "upload_id" in body
    assert body["contrasts"] == ["WY15_vs_LAB", "WY23_vs_LAB"]


def test_uploading_a_file_with_no_recognisable_contrasts_is_rejected(client):
    response = _upload_fixture(client, NO_CONTRASTS_FIXTURE)

    assert response.status_code == 400
    assert "no contrasts found" in response.json()["detail"]


def test_contrasts_page_lists_every_contrast_with_its_implied_reference(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.get(f"/uploads/{upload_id}/contrasts")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

    html = response.text
    assert "WY23_vs_LAB" in html
    assert "WY15_vs_LAB" in html
    assert html.count("Implied reference group: LAB") == 2


def test_selecting_a_contrast_states_the_implied_reference_and_asks_for_confirmation(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast",
        json={"contrast": "WY23_vs_LAB"},
    )

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

    html = response.text
    assert "Implied reference group: LAB" in html
    assert "Test group: WY23" in html
    assert 'type="checkbox"' in html
    assert "checked" not in html.lower()


def test_selecting_an_unknown_contrast_is_rejected(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast",
        json={"contrast": "NOPE_vs_LAB"},
    )

    assert response.status_code == 400


def test_confirming_the_reference_renders_the_de_table(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast/confirm",
        json={"contrast": "WY23_vs_LAB", "confirmed": True},
    )

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

    html = response.text
    assert "<table" in html
    assert "YFIX001" in html
    assert "log2FoldChange" in html
    assert "Reference group: LAB" in html
    assert "Test group: WY23" in html
    assert "WY23_vs_LAB" in html


def test_rendered_table_has_one_row_per_gene_and_preserves_undefined_padj(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast/confirm",
        json={"contrast": "WY23_vs_LAB", "confirmed": True},
    )

    assert response.status_code == 200
    assert response.text.count("<tr>") == 6  # header row plus 5 gene rows

    html = response.text
    row = html[html.index("YFIX003") : html.index("YFIX003") + 200]
    assert "<td></td>" in row  # undefined padj for YFIX003 on this contrast


def test_confirming_a_different_contrast_uses_its_own_reference_group(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast/confirm",
        json={"contrast": "WY15_vs_LAB", "confirmed": True},
    )

    assert response.status_code == 200
    html = response.text
    assert "Test group: WY15" in html


def test_confirming_without_ticking_the_confirmation_is_rejected(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast/confirm",
        json={"contrast": "WY23_vs_LAB", "confirmed": False},
    )

    assert response.status_code == 400


def test_confirming_an_unknown_contrast_is_rejected(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast/confirm",
        json={"contrast": "NOPE_vs_LAB", "confirmed": True},
    )

    assert response.status_code == 400


def test_submitting_a_contrast_for_an_unknown_upload_id_is_a_404(client):
    response = client.post(
        "/uploads/does-not-exist/contrast",
        json={"contrast": "WY23_vs_LAB"},
    )

    assert response.status_code == 404


def test_confirming_for_an_unknown_upload_id_is_a_404(client):
    response = client.post(
        "/uploads/does-not-exist/contrast/confirm",
        json={"contrast": "WY23_vs_LAB", "confirmed": True},
    )

    assert response.status_code == 404


def test_precomputed_and_raw_counts_results_share_the_same_output_shape(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast/confirm",
        json={"contrast": "WY23_vs_LAB", "confirmed": True},
    )

    html = response.text
    assert "Input path: precomputed" in html
    assert "Filters applied by us: " in html


def test_result_states_the_filters_unknown_upstream(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast/confirm",
        json={"contrast": "WY23_vs_LAB", "confirmed": True},
    )

    assert "Filters unknown upstream: low_count_drop" in response.text

from pathlib import Path

FIXTURE = Path(__file__).parent / "fixtures" / "wide_multicontrast_5x2.csv"
NO_CONTRASTS_FIXTURE = Path(__file__).parent / "fixtures" / "no_recognisable_contrasts.csv"
RANKED_GENES_FIXTURE = Path(__file__).parent / "fixtures" / "precomputed_ranked_genes_3x2.csv"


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
    assert 'id="ranked-genes"' in html
    assert "YFIX001" in html
    assert "+1.50 (up)" in html
    assert "Reference group: LAB" in html
    assert "Test group: WY23" in html
    assert "WY23_vs_LAB" in html


def test_rendered_table_renders_the_ranked_gene_table(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast/confirm",
        json={"contrast": "WY23_vs_LAB", "confirmed": True},
    )

    assert response.status_code == 200
    html = response.text
    assert 'id="ranked-genes"' in html
    # Only the genes passing the significance filter are ranked, each
    # with its own row and signed fold change - not merely a container.
    assert "YFIX001" in html
    assert "YFIX002" in html
    assert "YFIX004" in html
    assert "+1.50 (up)" in html
    assert "-2.30 (down)" in html
    assert "+3.00 (up)" in html
    assert html.count("<tr>") == 4  # header row plus 3 significant genes


def test_ranked_gene_table_renders_each_layers_evidence(client):
    """Drives the acceptance criteria for #26 end to end: rank and signed
    fold change, resolved-gene annotation, an unresolved gene, a locus, a
    GO match with its caveat, a resolved gene with no GO match, and a
    catalogue hit's presence with its status label."""
    upload_id = _upload_fixture(client, RANKED_GENES_FIXTURE).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast/confirm",
        json={"contrast": "TEST_vs_CTRL", "confirmed": True},
    )

    assert response.status_code == 200
    html = response.text

    # Rank and fold change with direction.
    assert "+2.00 (up)" in html
    assert "-3.00 (down)" in html

    # Resolved gene: systematic name, common name, description.
    assert "YAL001C" in html
    assert "TFC3" in html
    assert "Test gene one description" in html

    # Unresolved gene renders as unresolved, not as a gene without a name.
    assert "NOT_A_REAL_ID" in html
    assert "unresolved" in html

    # Locus renders for a resolved gene.
    assert "I:100-200 (-)" in html

    # A matched GO term name renders, with its caveat wherever it is the
    # basis of a match (the osmotic-stress ambiguity).
    assert "Response to osmotic stress" in html
    assert "covers both salt and high-sugar" in html

    # A resolved gene with no GO match renders as "no match among the
    # terms checked", not as a claim the gene is irrelevant.
    assert "no match among the terms checked" in html

    # The presence of a catalogue hit renders with its status label.
    assert "Verified catalogue hit (primary)" in html
    assert "Verified catalogue hit (secondary)" in html

    # Expanding a gene's row (the catalogue detail disclosure) reveals the
    # full entry: intervention, quantified effect, condition, source, DOI.
    assert "<details" in html
    assert "<summary>Catalogue detail</summary>" in html
    assert "overexpression" in html  # CRZ1's intervention, YAL001C
    assert "+9.58% ethanol conc. vs control at 43C" in html
    assert "heat stress" in html
    assert "Test et al. 2025 Test Journal 1:1" in html
    assert "10.1000/test.primary" in html

    # A secondary entry's lower confidence is a text label, not only colour.
    assert "Not independently verified" in html

    # Layer notes: thresholds and rationale, GO terms checked with scope
    # note, catalogue size and inclusion bar, and the three distinct counts.
    assert "padj &lt; 0.05" in html or "padj < 0.05" in html
    assert "false-discovery-rate" in html
    assert "Ethanol metabolic process" in html
    assert "This list is deliberately narrow" in html
    assert "2-entry catalogue" in html
    assert "a published experiment manipulating the gene" in html
    assert "genes tested" in html
    assert "not testable" in html
    assert "passed" in html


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

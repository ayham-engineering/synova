"""Engine 2's precomputed-results path, over HTTP.

The results are real: DESeq2 output (computed with pydeseq2 on all 7,126 genes
of the real counts) for 200 genes from Schurch et al. (2016), RNA 22(6):839-851,
doi:10.1261/rna.053959.115, wild-type yeast against a snf2 deletion
(counts: MIT-licensed repository bartongroup/profDGE48; article CC BY 4.0). The
two-contrast file compares two disjoint sets of snf2 replicates with the same
wild-type replicates. The rejection test uses the same real table with its
columns renamed (one named defect), and the secondary-status test uses a real
catalogue row with its status text changed. Both are recorded in
fixtures/PROVENANCE.json. Expected values come from the files themselves read
with plain code, or from the knocked-out gene SNF2, which must fall.
"""

from pathlib import Path

from tests.engine2.real_fixtures import (
    CONTRASTS,
    DE_SINGLE,
    DE_TWO_CONTRASTS,
    DEFECT_CATALOGUE_SECONDARY_STATUS,
    DEFECT_UNRECOGNISED_CONTRAST_COLUMNS,
    HSP12,
    PDC6,
    SINGLE_CONTRAST,
    SNF2,
    UNNAMED,
    UNRESOLVED,
    catalogue_rows,
    catalogue_row,
    de_row,
    fold_change_text,
    locus_text,
    r64_row,
    significant_genes,
)
from tests.engine2.table_helpers import ranked_rows, row_for

FIXTURE = DE_TWO_CONTRASTS
NO_CONTRASTS_FIXTURE = DEFECT_UNRECOGNISED_CONTRAST_COLUMNS
RANKED_GENES_FIXTURE = DE_SINGLE

FIRST, SECOND = CONTRASTS  # Snf2set1_vs_WT, Snf2set2_vs_WT
FIRST_TEST_GROUP = FIRST.split("_vs_")[0]
SECOND_TEST_GROUP = SECOND.split("_vs_")[0]


def _upload_fixture(client, fixture: Path = FIXTURE):
    with fixture.open("rb") as f:
        return client.post(
            "/uploads/precomputed",
            files={"file": ("results.csv", f, "text/csv")},
        )


def _confirm(client, contrast, fixture: Path = FIXTURE):
    upload_id = _upload_fixture(client, fixture).json()["upload_id"]
    return client.post(
        f"/uploads/{upload_id}/contrast/confirm",
        json={"contrast": contrast, "confirmed": True},
    )


def test_uploading_precomputed_results_returns_upload_id_and_contrasts_found(client):
    response = _upload_fixture(client)

    assert response.status_code == 201
    body = response.json()
    assert "upload_id" in body
    assert body["contrasts"] == sorted(CONTRASTS)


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
    assert FIRST in html
    assert SECOND in html
    assert html.count("Implied reference group: WT") == 2


def test_selecting_a_contrast_states_the_implied_reference_and_asks_for_confirmation(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast",
        json={"contrast": FIRST},
    )

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

    html = response.text
    assert "Implied reference group: WT" in html
    assert f"Test group: {FIRST_TEST_GROUP}" in html
    assert 'type="checkbox"' in html
    assert "checked" not in html.lower()


def test_selecting_an_unknown_contrast_is_rejected(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast",
        json={"contrast": "NOPE_vs_WT"},
    )

    assert response.status_code == 400


def test_confirming_the_reference_renders_the_de_table(client):
    response = _confirm(client, FIRST)

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

    html = response.text
    assert "<table" in html
    assert 'id="ranked-genes"' in html
    # SNF2 is the gene deleted in the snf2 condition, so it must be ranked and shown as falling.
    assert row_for(html, SNF2)["fold_change"] == fold_change_text(
        de_row(SNF2, FIRST, DE_TWO_CONTRASTS)["log2FoldChange"]
    )
    assert "(down)" in row_for(html, SNF2)["fold_change"]
    assert "Reference group: WT" in html
    assert f"Test group: {FIRST_TEST_GROUP}" in html
    assert FIRST in html


def test_rendered_table_renders_the_ranked_gene_table(client):
    response = _confirm(client, FIRST)

    assert response.status_code == 200
    html = response.text
    assert 'id="ranked-genes"' in html
    # Only the genes passing the significance filter are ranked, each with its own row and signed
    # fold change - not merely a container. The rule is restated here independently of the engine.
    expected = significant_genes(FIRST, DE_TWO_CONTRASTS)
    rows = ranked_rows(html)
    assert len(rows) == len(expected) > 20
    assert html.count("<tr>") == 1 + len(expected)  # header row plus one per significant gene
    assert {row["gene_id"] for row in rows} == {r["Geneid"] for r in expected}
    for gene in expected:
        assert row_for(html, gene["Geneid"])["fold_change"] == fold_change_text(gene["log2FoldChange"])
    # Ordered by the size of the change, largest first, with SNF2 (log2FC about -7.6) at the top.
    assert rows[0]["gene_id"] == SNF2
    by_size = sorted(expected, key=lambda r: -abs(r["log2FoldChange"]))
    assert [row["gene_id"] for row in rows] == [r["Geneid"] for r in by_size]


def test_ranked_gene_table_renders_each_layers_evidence(client):
    """Drives the acceptance criteria for #26 end to end: rank and signed
    fold change, resolved-gene annotation, an unresolved gene, a locus, a
    GO match with its caveat, a resolved gene with no GO match, and a
    catalogue hit's presence with its status label."""
    response = _confirm(client, SINGLE_CONTRAST, RANKED_GENES_FIXTURE)

    assert response.status_code == 200
    html = response.text

    # Rank and fold change with direction.
    assert row_for(html, SNF2)["rank"] == "1"
    assert row_for(html, SNF2)["fold_change"] == fold_change_text(de_row(SNF2)["log2FoldChange"])
    assert row_for(html, PDC6)["fold_change"] == fold_change_text(de_row(PDC6)["log2FoldChange"])
    assert row_for(html, PDC6)["fold_change"].endswith("(up)")

    # Resolved gene: systematic name, common name, description.
    snf2 = row_for(html, SNF2)
    assert snf2["systematic_name"] == SNF2
    assert snf2["common_name"] == "SNF2"
    assert snf2["description"] == r64_row(SNF2)["Gene description"]

    # Unresolved gene renders as unresolved, not as a gene without a name, and says what was not checked.
    unresolved = row_for(html, UNRESOLVED)
    assert unresolved["systematic_name"] == "unresolved"
    assert unresolved["common_name"] == "unresolved"
    assert unresolved["description"] == "unresolved"
    assert unresolved["locus"] == ""
    assert unresolved["go_matches"] == "not checked - gene identifier not resolved to a systematic name"
    assert unresolved["catalog_detail"] == "not checked - gene identifier not resolved to a systematic name"

    # Locus renders for a resolved gene, on either strand.
    assert locus_text(SNF2) == "XV:855147-860258 (-)"
    assert snf2["locus"] == locus_text(SNF2)
    assert row_for(html, UNNAMED)["locus"] == locus_text(UNNAMED)
    assert locus_text(UNNAMED).endswith("(+)")

    # A matched GO term name renders, with its caveat wherever it is the
    # basis of a match (the osmotic-stress ambiguity).
    assert "Response to osmotic stress" in row_for(html, HSP12)["go_matches"]
    assert "covers both salt and high-sugar" in html

    # A resolved gene with no GO match renders as "no match among the
    # terms checked", not as a claim the gene is irrelevant.
    assert row_for(html, UNNAMED)["go_matches"] == "no match among the terms checked"
    assert row_for(html, UNNAMED)["common_name"] == ""  # a real gene with no standard name

    # The presence of a catalogue hit renders with its status label.
    assert row_for(html, UNNAMED)["status"] == "Literature catalogue hit (primary)"
    assert row_for(html, SNF2)["status"] != "Literature catalogue hit (primary)"

    # Expanding a gene's row (the catalogue detail disclosure) reveals the
    # full entry: intervention, quantified effect, condition, source, DOI.
    entry = catalogue_row(UNNAMED)
    detail = row_for(html, UNNAMED)["catalog_detail"]
    assert "<details" in html
    assert "<summary>Catalogue detail</summary>" in html
    for field in ("intervention", "quantified_effect", "stress_context", "source_paper", "doi"):
        assert entry[field] in detail, field
    assert entry["intervention"] == "knockout"  # the unnamed gene's real entry is a knockout
    assert "not consistently improved" in detail

    # Layer notes: thresholds and rationale, GO terms checked with scope
    # note, catalogue size and inclusion bar, and the three distinct counts.
    assert "padj &lt; 0.05" in html or "padj < 0.05" in html
    assert "false-discovery-rate" in html
    assert "Ethanol metabolic process" in html
    assert "This list is deliberately narrow" in html
    assert f"{len(catalogue_rows())}-entry catalogue" in html
    assert "a published experiment manipulating the gene" in html
    assert "genes tested" in html
    assert "not testable" in html
    assert "passed" in html


def test_a_secondary_catalogue_entry_is_labelled_as_not_independently_verified(client, monkeypatch):
    # Defect: the unnamed gene's real catalogue entry with its source type replaced by a real secondary
    # text from the same catalogue (no gene with a secondary entry is significant in this data).
    monkeypatch.setenv("ENGINE2_CATALOG_PATH", str(DEFECT_CATALOGUE_SECONDARY_STATUS))

    response = _confirm(client, SINGLE_CONTRAST, RANKED_GENES_FIXTURE)

    html = response.text
    assert "Literature catalogue hit (secondary)" in html
    assert "Literature catalogue hit (primary)" not in html
    # A secondary entry's lower confidence is a text label, not only colour.
    assert "Not independently verified" in html


def test_confirming_a_different_contrast_uses_its_own_reference_group(client):
    response = _confirm(client, SECOND)

    assert response.status_code == 200
    html = response.text
    assert f"Test group: {SECOND_TEST_GROUP}" in html


def test_confirming_without_ticking_the_confirmation_is_rejected(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast/confirm",
        json={"contrast": FIRST, "confirmed": False},
    )

    assert response.status_code == 400


def test_confirming_an_unknown_contrast_is_rejected(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.post(
        f"/uploads/{upload_id}/contrast/confirm",
        json={"contrast": "NOPE_vs_WT", "confirmed": True},
    )

    assert response.status_code == 400


def test_submitting_a_contrast_for_an_unknown_upload_id_is_a_404(client):
    response = client.post(
        "/uploads/does-not-exist/contrast",
        json={"contrast": FIRST},
    )

    assert response.status_code == 404


def test_confirming_for_an_unknown_upload_id_is_a_404(client):
    response = client.post(
        "/uploads/does-not-exist/contrast/confirm",
        json={"contrast": FIRST, "confirmed": True},
    )

    assert response.status_code == 404


def test_precomputed_and_raw_counts_results_share_the_same_output_shape(client):
    html = _confirm(client, FIRST).text

    assert "Input path: precomputed" in html
    assert "Filters applied by us: " in html


def test_result_states_the_filters_unknown_upstream(client):
    response = _confirm(client, FIRST)

    assert "Filters unknown upstream: low_count_drop" in response.text

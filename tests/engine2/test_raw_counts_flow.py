"""Engine 2's raw-counts path, over HTTP.

The counts are real: 200 genes from Schurch et al. (2016), RNA 22(6):839-851,
doi:10.1261/rna.053959.115, three wild-type and three snf2-deletion replicates
(counts: MIT-licensed repository bartongroup/profDGE48; article CC BY 4.0). The
rejection tests use that same real data with exactly one named defect each
(a duplicated sample name, one count written as a decimal, a legacy group-hint
row), recorded in fixtures/PROVENANCE.json. The expected result of the
analysis was worked out at build time with pydeseq2 directly, following the
procedure Engine 2 documents, so the engine is compared with a result it did
not produce. The knocked-out gene SNF2 must fall: a check the data supplies.
"""

import json
import re
from pathlib import Path

from tests.engine2.real_fixtures import (
    COUNTS,
    DEFECT_DUPLICATE_SAMPLE_NAMES,
    DEFECT_LEGACY_GROUP_HINT_ROW,
    DEFECT_NON_INTEGER_COUNT,
    FIXTURES,
    SAMPLES,
    SNF2,
)

FIXTURE = COUNTS
DUPLICATE_IDS_FIXTURE = DEFECT_DUPLICATE_SAMPLE_NAMES
NON_INTEGER_FIXTURE = DEFECT_NON_INTEGER_COUNT
LEGACY_FORMAT_FIXTURE = DEFECT_LEGACY_GROUP_HINT_ROW

WT1, WT2, WT3, KO1, KO2, KO3 = SAMPLES

EXPECTED = json.loads((FIXTURES / "PROVENANCE.json").read_text(encoding="utf-8"))["files"][
    "tests/engine2/fixtures/schurch2016_counts_wt_vs_snf2_200genes.csv"
]["expected_raw_counts_run"]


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
    assert body["samples"] == SAMPLES


def test_checklist_renders_every_sample_with_no_role_pre_filled(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    response = client.get(f"/uploads/{upload_id}/checklist")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

    html = response.text
    for sample in SAMPLES:
        assert sample in html
    assert "checked" not in html.lower()


def test_submitting_a_valid_two_group_assignment_runs_deseq2_and_renders_html_table(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    roles = {
        WT1: "reference",
        WT2: "reference",
        WT3: "reference",
        KO1: "test",
        KO2: "test",
        KO3: "test",
    }

    response = client.post(f"/uploads/{upload_id}/roles", json=roles)

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

    html = response.text
    assert "<table" in html
    assert 'id="ranked-genes"' in html
    # The knocked-out gene is in the ranked table, and it is shown as falling.
    assert SNF2 in html
    snf2_row = html[html.index(SNF2) : html.index("</tr>", html.index(SNF2))]
    assert "(down)" in snf2_row
    assert "Reference group: reference" in html
    assert "Test group: test" in html
    assert "test_vs_reference" in html
    assert "Filters applied by us: low_count_drop" in html


def test_excluded_samples_are_recorded_and_the_comparison_still_runs(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    roles = {
        WT1: "reference",
        WT2: "reference",
        WT3: "excluded",
        KO1: "test",
        KO2: "test",
        KO3: "excluded",
    }

    response = client.post(f"/uploads/{upload_id}/roles", json=roles)

    assert response.status_code == 200
    html = response.text
    assert WT3 in html
    assert KO3 in html


def test_rendered_table_renders_the_ranked_gene_table(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    roles = {
        WT1: "reference",
        WT2: "reference",
        WT3: "reference",
        KO1: "test",
        KO2: "test",
        KO3: "test",
    }

    response = client.post(f"/uploads/{upload_id}/roles", json=roles)

    assert response.status_code == 200
    html = response.text
    assert 'id="ranked-genes"' in html
    # One row per gene passing the significance filter, each carrying a
    # real gene ID and a signed fold-change value - not merely a
    # container with no content.
    # The expected genes were worked out at build time with pydeseq2 directly (see PROVENANCE.json).
    significant = EXPECTED["significant_genes"]
    assert html.count("<tr>") == 1 + len(significant)  # header row plus one row per significant gene
    for gene in significant:
        assert gene in html, gene
    assert SNF2 in html
    assert re.search(r"[+-]\d+\.\d\d \((up|down)\)", html)


def test_submitting_to_an_unknown_upload_id_is_a_404(client):
    response = client.post(
        "/uploads/does-not-exist/roles",
        json={WT1: "reference", KO1: "test"},
    )

    assert response.status_code == 404


def test_uploading_non_integer_counts_renders_a_readable_rejection_naming_the_column(client):
    response = _upload_fixture(client, NON_INTEGER_FIXTURE)

    assert response.status_code == 400
    assert "text/html" in response.headers["content-type"]
    html = response.text
    assert "rejected" in html.lower()
    assert WT1 in html


def test_uploading_duplicate_sample_ids_renders_a_readable_rejection_naming_the_duplicate(client):
    response = _upload_fixture(client, DUPLICATE_IDS_FIXTURE)

    assert response.status_code == 400
    assert "text/html" in response.headers["content-type"]
    assert WT1 in response.text


def test_uploading_a_legacy_format_file_renders_a_readable_rejection(client):
    response = _upload_fixture(client, LEGACY_FORMAT_FIXTURE)

    assert response.status_code == 400
    assert "text/html" in response.headers["content-type"]
    assert "not accepted" in response.text


def test_submitting_the_checklist_with_an_unassigned_sample_renders_a_readable_rejection(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    roles = {
        WT1: "reference",
        WT2: "reference",
        WT3: "test",
        KO1: "test",
        KO2: "test",
        # KO3 left unassigned
    }

    response = client.post(f"/uploads/{upload_id}/roles", json=roles)

    assert response.status_code == 400
    assert "text/html" in response.headers["content-type"]
    assert KO3 in response.text


def test_checklist_rejection_preserves_the_roles_already_chosen(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    roles = {
        WT1: "reference",
        WT2: "reference",
        WT3: "test",
        KO1: "test",
        KO2: "test",
        # KO3 left unassigned
    }

    response = client.post(f"/uploads/{upload_id}/roles", json=roles)

    html = response.text
    first_row = html[html.index(f'name="{WT1}"') : html.index(f'name="{WT2}"')]
    assert 'value="reference" checked' in first_row
    assert "checked" not in first_row.replace('value="reference" checked', "", 1)
    third_row = html[html.index(f'name="{WT3}"') : html.index(f'name="{KO1}"')]
    assert 'value="test" checked' in third_row
    last_row = html[html.index(f'name="{KO3}"') :]
    assert "checked" not in last_row


def test_submitting_a_checklist_with_an_undersized_reference_group_renders_a_readable_rejection(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    roles = {
        WT1: "reference",
        WT2: "excluded",
        WT3: "excluded",
        KO1: "test",
        KO2: "test",
        KO3: "test",
    }

    response = client.post(f"/uploads/{upload_id}/roles", json=roles)

    assert response.status_code == 400
    assert "text/html" in response.headers["content-type"]
    assert "reference" in response.text.lower()


def test_submitting_a_checklist_with_an_undersized_test_group_renders_a_readable_rejection(client):
    upload_id = _upload_fixture(client).json()["upload_id"]

    roles = {
        WT1: "reference",
        WT2: "reference",
        WT3: "reference",
        KO1: "test",
        KO2: "excluded",
        KO3: "excluded",
    }

    response = client.post(f"/uploads/{upload_id}/roles", json=roles)

    assert response.status_code == 400
    assert "text/html" in response.headers["content-type"]
    assert "test" in response.text.lower()

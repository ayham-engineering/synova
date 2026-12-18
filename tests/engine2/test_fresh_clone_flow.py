"""Engine 2's example file goes all the way to the ranked genes on a fresh clone.

A fresh clone has no `Data/` folder. These tests run the whole pre-computed
path with the environment variables unset and the working directory empty, so
the loaders reach the bundled subsets, and check that each page answers and
carries the notice that the full annotation is not installed.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from engine2.app import app

EXAMPLE = Path(__file__).resolve().parents[2] / "shell" / "static" / "examples" / "schurch2016_deseq2_snf2_vs_wt_200genes.csv"
COUNTS_EXAMPLE = Path(__file__).resolve().parents[2] / "shell" / "static" / "examples" / "schurch2016_counts_wt_vs_snf2_200genes.csv"

NOTICE = "The full annotation is not installed"


@pytest.fixture
def fresh_clone(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> TestClient:
    """A client whose Engine 2 can see neither an `ENGINE2_*_PATH` nor a `Data/` folder."""
    for variable in ("ENGINE2_R64_PATH", "ENGINE2_GAF_PATH", "ENGINE2_CATALOG_PATH"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.chdir(tmp_path)
    return TestClient(app)


def test_the_entry_page_says_the_full_annotation_is_not_installed(fresh_clone: TestClient) -> None:
    response = fresh_clone.get("/")

    assert response.status_code == 200
    assert NOTICE in response.text


def test_the_example_file_reaches_the_ranked_genes_with_the_notice(fresh_clone: TestClient) -> None:
    upload = fresh_clone.post("/uploads/precomputed", files={"file": EXAMPLE.read_bytes()})
    assert upload.status_code == 201, upload.text
    upload_id = upload.json()["upload_id"]
    contrast = upload.json()["contrasts"][0]

    contrasts_page = fresh_clone.get(f"/uploads/{upload_id}/contrasts")
    assert contrasts_page.status_code == 200
    assert NOTICE in contrasts_page.text

    confirm_page = fresh_clone.post(f"/uploads/{upload_id}/contrast", json={"contrast": contrast})
    assert confirm_page.status_code == 200
    assert NOTICE in confirm_page.text

    result = fresh_clone.post(
        f"/uploads/{upload_id}/contrast/confirm", json={"contrast": contrast, "confirmed": True}
    )
    assert result.status_code == 200, result.text
    assert NOTICE in result.text
    assert "Rank" in result.text


def test_a_users_own_gene_outside_the_bundled_subset_is_labelled_unresolved_not_dropped(
    fresh_clone: TestClient,
) -> None:
    """A gene the bundled subset does not cover must still be ranked and shown,
    marked unresolved, and must not make the request fail."""
    from tests.engine2.real_fixtures import SNF2, de_row, layers_payload, with_identifier

    outside_the_subset = "YBR020W"  # GAL1: a real yeast gene, absent from the 199-gene subset
    payload = layers_payload([de_row(SNF2), with_identifier(de_row(SNF2), outside_the_subset)])

    response = fresh_clone.post("/layers", json=payload)

    assert response.status_code == 200, response.text
    rows = response.json()["rows"]
    assert {row["Geneid"] for row in rows} == {SNF2, outside_the_subset}
    unresolved = next(row for row in rows if row["Geneid"] == outside_the_subset)
    assert unresolved["resolution"] == "unresolved"
    assert unresolved["systematic_name"] is None
    resolved = next(row for row in rows if row["Geneid"] == SNF2)
    assert resolved["resolution"] != "unresolved"


def test_the_raw_counts_example_also_reaches_the_ranked_genes(fresh_clone: TestClient) -> None:
    upload = fresh_clone.post("/uploads/raw-counts", files={"file": COUNTS_EXAMPLE.read_bytes()})
    assert upload.status_code == 201, upload.text
    upload_id = upload.json()["upload_id"]
    samples = upload.json()["samples"]

    checklist = fresh_clone.get(f"/uploads/{upload_id}/checklist")
    assert checklist.status_code == 200
    assert NOTICE in checklist.text

    roles = {sample: ("reference" if sample.startswith("WT") else "test") for sample in samples}
    result = fresh_clone.post(f"/uploads/{upload_id}/roles", json=roles)

    assert result.status_code == 200, result.text
    assert NOTICE in result.text
    assert "unresolved" in result.text

def _result(de_table, **provenance_overrides):
    provenance = {
        "input_path": "raw_counts",
        "reference_group": "WT",
        "test_group": "MUT",
        "contrast_label": "MUT_vs_WT",
        "sample_roles": {
            "s1": "reference",
            "s2": "reference",
            "s3": "test",
            "s4": "test",
            "s5": "excluded",
        },
        "filters_applied_by_us": ["low_count_drop"],
        "filters_unknown_upstream": [],
    }
    provenance.update(provenance_overrides)
    return {"de_table": de_table, "provenance": provenance}


def test_gene_above_threshold_survives_and_below_it_is_dropped(client):
    payload = _result(
        [
            {"Geneid": "YAL001C", "log2FoldChange": -6.58, "padj": 0.001},
            {"Geneid": "YAL002W", "log2FoldChange": 0.2, "padj": 0.9},
        ]
    )

    response = client.post("/layers", json=payload)

    assert response.status_code == 200
    genes = [row["Geneid"] for row in response.json()["rows"]]
    assert genes == ["YAL001C"]


def test_undefined_padj_gene_is_excluded_but_counted_separately(client):
    payload = _result(
        [
            {"Geneid": "YAL001C", "log2FoldChange": 1.5, "padj": None},
            {"Geneid": "YAL002W", "log2FoldChange": 1.5, "padj": 0.9},
        ]
    )

    response = client.post("/layers", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert [row["Geneid"] for row in body["rows"]] == []
    notes = body["layer_notes"]
    assert notes["not_testable_count"] == 1
    assert notes["tested_count"] == 1
    assert notes["passed_count"] == 0


def test_threshold_and_rationale_appear_in_layer_notes(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    notes = response.json()["layer_notes"]
    assert notes["padj_threshold"] == 0.05
    assert notes["log2fc_threshold"] == 1.0
    assert notes["rationale"]


def test_tested_not_testable_and_passed_counts_appear_in_output(client):
    payload = _result(
        [
            {"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001},
            {"Geneid": "YAL002W", "log2FoldChange": 0.1, "padj": 0.9},
            {"Geneid": "YAL003C", "log2FoldChange": 1.5, "padj": None},
        ]
    )

    response = client.post("/layers", json=payload)

    notes = response.json()["layer_notes"]
    assert notes["tested_count"] == 2
    assert notes["not_testable_count"] == 1
    assert notes["passed_count"] == 1


def test_rows_are_ordered_by_fold_change_magnitude_with_direction_preserved(client):
    payload = _result(
        [
            {"Geneid": "YAL001C", "log2FoldChange": 1.5, "padj": 0.01},
            {"Geneid": "YAL002W", "log2FoldChange": -6.58, "padj": 0.001},
            {"Geneid": "YAL003C", "log2FoldChange": 3.0, "padj": 0.02},
        ]
    )

    response = client.post("/layers", json=payload)

    rows = response.json()["rows"]
    assert [row["Geneid"] for row in rows] == ["YAL002W", "YAL003C", "YAL001C"]
    by_gene = {row["Geneid"]: row for row in rows}
    assert by_gene["YAL002W"]["direction"] == "down"
    assert by_gene["YAL003C"]["direction"] == "up"
    assert by_gene["YAL001C"]["direction"] == "up"


def test_each_row_carries_an_explicit_rank(client):
    payload = _result(
        [
            {"Geneid": "YAL001C", "log2FoldChange": 1.5, "padj": 0.01},
            {"Geneid": "YAL002W", "log2FoldChange": -6.58, "padj": 0.001},
        ]
    )

    response = client.post("/layers", json=payload)

    rows = response.json()["rows"]
    ranks = {row["Geneid"]: row["rank"] for row in rows}
    assert ranks["YAL002W"] == 1
    assert ranks["YAL001C"] == 2


def test_provenance_is_returned_unchanged_including_unknown_upstream_note(client):
    payload = _result(
        [{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}],
        input_path="precomputed",
        filters_applied_by_us=[],
        filters_unknown_upstream=["low_count_drop"],
    )

    response = client.post("/layers", json=payload)

    assert response.json()["provenance"] == payload["provenance"]


def test_empty_result_when_nothing_passes_states_counts_and_threshold(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 0.2, "padj": 0.9}])

    response = client.post("/layers", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["rows"] == []
    notes = body["layer_notes"]
    assert notes["tested_count"] == 1
    assert notes["passed_count"] == 0
    assert notes["padj_threshold"] == 0.05


def test_de_table_row_requires_log2fc_and_geneid(client):
    payload = _result([{"Geneid": "YAL001C"}])

    response = client.post("/layers", json=payload)

    assert response.status_code == 422


def test_sample_role_must_be_one_of_the_three_canonical_states(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 1.0, "padj": 0.01}])
    payload["provenance"]["sample_roles"]["s1"] = "control"

    response = client.post("/layers", json=payload)

    assert response.status_code == 422

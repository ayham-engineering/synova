def _result(de_table):
    return {
        "de_table": de_table,
        "provenance": {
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
        },
    }


def test_stub_boundary_returns_de_table_and_provenance_unchanged(client):
    payload = _result(
        [
            {"Geneid": "YAL001C", "log2FoldChange": -6.58, "padj": 0.001},
            {"Geneid": "YAL002W", "log2FoldChange": 0.2, "padj": 0.9},
        ]
    )

    response = client.post("/layers/stub", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert [(row["Geneid"], row["log2FoldChange"], row["padj"]) for row in body["de_table"]] == [
        (row["Geneid"], row["log2FoldChange"], row["padj"]) for row in payload["de_table"]
    ]
    assert body["provenance"] == payload["provenance"]


def test_undefined_padj_is_distinguishable_from_non_significant(client):
    payload = _result(
        [
            {"Geneid": "YAL001C", "log2FoldChange": 1.5, "padj": None},
            {"Geneid": "YAL002W", "log2FoldChange": 1.5, "padj": 0.9},
        ]
    )

    response = client.post("/layers/stub", json=payload)

    assert response.status_code == 200
    rows = {row["Geneid"]: row["padj"] for row in response.json()["de_table"]}
    assert rows["YAL001C"] is None
    assert rows["YAL002W"] == 0.9
    assert rows["YAL001C"] is not rows["YAL002W"]


def test_filters_applied_by_us_are_kept_distinct_from_unknown_upstream_filters(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 1.0, "padj": 0.01}])
    payload["provenance"]["input_path"] = "precomputed"
    payload["provenance"]["filters_applied_by_us"] = []
    payload["provenance"]["filters_unknown_upstream"] = ["low_count_drop"]

    response = client.post("/layers/stub", json=payload)

    provenance = response.json()["provenance"]
    assert provenance["filters_applied_by_us"] == []
    assert provenance["filters_unknown_upstream"] == ["low_count_drop"]


def test_de_table_row_requires_log2fc_and_geneid(client):
    payload = _result([{"Geneid": "YAL001C"}])

    response = client.post("/layers/stub", json=payload)

    assert response.status_code == 422


def test_sample_role_must_be_one_of_the_three_canonical_states(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 1.0, "padj": 0.01}])
    payload["provenance"]["sample_roles"]["s1"] = "control"

    response = client.post("/layers/stub", json=payload)

    assert response.status_code == 422
